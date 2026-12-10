#!/usr/bin/env python3
"""Build the Caldova Sales business plugin through the Fabric Playbook REST API (preview).

plugin/plugin.json fixes the structure: sections, groups and each item's context name and logical source (a skill
file, a SharePoint file or site, a mail subject, a meeting subject, a person, a semantic model, a knowledge base or a
public page). The texts come from plugin/spec.md: the §1 description, the §2 section descriptions and each item's §3
Summary and When to use. Physical IDs are looked up at run time, read-only: Microsoft 365 items in the curator's own
mailbox, calendar, sites and directory through Microsoft Graph (the seeding app in .env), and Fabric items as the
signed-in Azure CLI user, who creates the plugin and becomes its curator.

  .venv/bin/python scripts/build_plugin.py --dry-run apply   # offline: what would be written, with placeholders
  .venv/bin/python scripts/build_plugin.py plan              # look up every source and diff against the plugin
  .venv/bin/python scripts/build_plugin.py apply             # create the plugin if needed, write what differs, verify
  .venv/bin/python scripts/build_plugin.py verify            # read it all back; exit 1 on any difference
  .venv/bin/python scripts/build_plugin.py deactivate --name "My first business plugin"   # your own preference
  .venv/bin/python scripts/build_plugin.py activate

Re-running is safe: apply writes only what differs. Sections, groups and items that the manifest doesn't list are
reported, and deleted only with --prune. The API can't set the endorsement, and this build sets no sensitivity label.
"""
from __future__ import annotations

import argparse
import base64
import io
import json
import os
import re
import sys
import time
import zipfile
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import quote

sys.path.insert(0, str(Path(__file__).resolve().parent))
from iq_js import load_items  # noqa: E402  (the one reader of plugin/spec.md §3)
from load_fabric import FABRIC_API, Client, FabricError, find_by_name, retry_after  # noqa: E402
from seed_m365 import Directory, Graph, GraphError, SeedError, core_subject, load_env, odata  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "plugin" / "plugin.json"
SPEC = ROOT / "plugin" / "spec.md"
CONTEXT_ROOT = "_context"
SUMMARY_LIMIT = 2048  # bytes, UTF-8
DESCRIPTION_LIMIT = 256  # characters
KINDS = ("skill", "file", "site", "mail", "meeting", "person", "semanticModel", "knowledgeBase", "web")
GRAPH_KINDS = {"file", "site", "mail", "meeting", "person"}
NOT_FOUND = {"SectionNotFound", "SectionGroupNotFound", "ContextNotFound", "ItemNotFound", "EntityNotFound"}


class BuildError(RuntimeError):
    """An expected, explainable failure: bad manifest, missing source, ambiguous match, refused call."""


@dataclass(frozen=True)
class Item:
    id: str
    name: str
    kind: str
    source: object
    section: str
    group: str


# ---------------------------------------------------------------------------------------------------------------------
# Manifest, spec texts and paths (offline)
# ---------------------------------------------------------------------------------------------------------------------
def load_manifest(path: Path = MANIFEST) -> dict:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise BuildError(f"can't read the manifest {path}: {exc}") from exc


def manifest_items(manifest: dict) -> list[Item]:
    """Every item in manifest order, checked: one source each, no '/' in names, no duplicate contexts."""
    items, paths = [], set()
    for section in manifest["sections"]:
        for group in section["groups"]:
            for raw in group["items"]:
                kinds = [k for k in KINDS if k in raw]
                if len(kinds) != 1:
                    raise BuildError(f"{raw.get('id', '?')}: give exactly one source ({', '.join(KINDS)})")
                for label in (section["name"], group["name"], raw["name"]):
                    if "/" in label or label != label.strip():
                        raise BuildError(f"{raw['id']}: '{label}' can't contain '/' or surrounding spaces")
                item = Item(raw["id"], raw["name"], kinds[0], raw[kinds[0]], section["name"], group["name"])
                path = context_path(manifest["name"], item)
                if path in paths:
                    raise BuildError(f"{item.id}: duplicate context {path}")
                paths.add(path)
                items.append(item)
    return items


def spec_texts(spec: Path = SPEC) -> tuple[str, dict[str, str], dict[str, dict]]:
    """The plugin description (§1), the section descriptions (§2) and each item's texts (§3) from plugin/spec.md."""
    text = spec.read_text(encoding="utf-8")
    found = re.search(r"\*\*Description\*\*[^\n]*\n\n> (.+)", text)
    if not found:
        raise BuildError(f"{spec}: no §1 Description quote")
    sections = {}
    table = text.split("**Section descriptions**", 1)[-1].split("\n\n", 2)
    for line in (table[1] if len(table) > 1 else "").splitlines():
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if len(cells) == 2 and cells[0] != "Section" and set(cells[0]) - {"-"}:
            sections[cells[0]] = cells[1]
    return found.group(1).strip(), sections, load_items()


def summary_markdown(texts: dict, subject: str | None = None) -> str:
    """One Markdown summary holding both portal fields, exactly as the portal stores them. A mail item also states its
    message's exact subject, so an agent can find the message by subject instead of copying its long ID."""
    subject_line = f"\n\nMail subject: {subject}" if subject else ""
    return f"## Summary\n\n{texts['summary']}{subject_line}\n\n## When to use\n\n{texts['when']}\n"


def section_path(root: str, section: str) -> str:
    return f"{root}/{section}" if section else root


def group_path(root: str, section: str, group: str) -> str:
    return f"{section_path(root, section)}/{CONTEXT_ROOT}/{group}"


def context_path(root: str, item: Item) -> str:
    return f"{group_path(root, item.section, item.group)}/{item.name}.md"


def encoded(path: str) -> str:
    return "/".join(quote(segment, safe="") for segment in path.split("/"))


def skill_bytes(name: str) -> bytes:
    path = ROOT / "skills" / name / "SKILL.md"
    if not path.is_file():
        raise BuildError(f"skill file not found: {path.relative_to(ROOT)}")
    return path.read_bytes()


def spo_file_id(site_id: str, list_id: str, drive_item_id: str) -> str:
    """Work IQ's ID of a SharePoint file, as the portal stores it: SPO_<base64url(collection,web,list)>_<drive item>."""
    _host, collection, web = site_id.split(",")
    packed = base64.urlsafe_b64encode(f"{collection},{web},{list_id}".encode()).decode().rstrip("=")
    return f"SPO_{packed}_{drive_item_id}"


def latest_message(messages: list[dict], subject: str) -> dict | None:
    """The newest message of a thread (the original or a reply), skipping drafts; replies quote the original."""
    thread = [m for m in messages if core_subject(m.get("subject")) == subject and not m.get("isDraft")]
    return max(thread, key=lambda m: m.get("receivedDateTime") or "", default=None)


def stored_markdown(content: dict | None) -> bytes | None:
    """The one file in a stored context package (uploaded Markdown is kept as a ZIP)."""
    if not content or content.get("type") != "application/zip":
        return None
    with zipfile.ZipFile(io.BytesIO(base64.b64decode(content["data"]))) as package:
        names = package.namelist()
        return package.read(names[0]) if len(names) == 1 else None


def clean(value):
    if isinstance(value, dict):
        return {k: clean(v) for k, v in value.items() if v not in (None, "", {}, [])}
    return value


# ---------------------------------------------------------------------------------------------------------------------
# Fabric Playbook API
# ---------------------------------------------------------------------------------------------------------------------
class Playbooks:
    def __init__(self, client: Client, workspace_id: str):
        self.c, self.ws = client, workspace_id
        self.base = f"{FABRIC_API}/workspaces/{workspace_id}/playbooks"

    def find(self, name: str) -> dict | None:
        return find_by_name(self.c.list_all(self.base), name)

    def send(self, method: str, url: str, **kwargs):
        """One call. Idempotent calls are retried after a network error or timeout; the create (POST) isn't."""
        from requests import RequestException

        for attempt in range(1, 5):
            try:
                return self.c.call(method, url, **kwargs)
            except RequestException as exc:
                if method == "POST" or attempt == 4:
                    raise FabricError(f"{method} {url.split('?')[0]}: {type(exc).__name__}: {exc}") from exc
                print(f"  {type(exc).__name__} on {method}; retrying", flush=True)
                time.sleep(5 * attempt)

    def create(self, name: str, description: str) -> dict:
        # A name freed by a rename or delete stays reserved for a few minutes (409 ItemDisplayNameNotAvailableYet).
        deadline = time.time() + self.c.timeout
        while True:
            resp = self.send("POST", self.base, json_body={"displayName": name, "description": description},
                             ok=(201, 202), allow=(409,))
            if resp.status_code != 409:
                return self.c.wait(resp, f"create plugin {name}")
            body = resp.json() if resp.content else {}
            if not body.get("isRetriable") or time.time() > deadline:
                raise FabricError(f"create plugin {name} -> HTTP 409 {body.get('errorCode')}: {body.get('message')}")
            wait = retry_after(resp, 30)
            print(f"  {body.get('errorCode')}: the name isn't free yet; retrying in {wait:.0f}s", flush=True)
            time.sleep(wait)

    def update(self, playbook_id: str, body: dict) -> None:
        self.send("PATCH", f"{self.base}/{playbook_id}", json_body=body, ok=(200,))

    def url(self, playbook_id: str, path: str, kind: str, include: str = "") -> str:
        return (f"{self.base}/{playbook_id}/sections/{encoded(path)}?resource={kind}"
                + (f"&include={include}" if include else ""))

    def get(self, playbook_id: str, path: str, kind: str, include: str = "") -> dict | None:
        resp = self.send("GET", self.url(playbook_id, path, kind, include), ok=(200,), allow=(400, 404))
        if resp.status_code == 200:
            return resp.json()
        code = error_code(resp)
        if code in NOT_FOUND:
            return None
        raise FabricError(f"GET {kind} {path} -> HTTP {resp.status_code} {code}: {resp.text[:300]}")

    def put(self, playbook_id: str, path: str, kind: str, body: dict) -> int:
        url = self.url(playbook_id, path, kind)
        for attempt in range(1, 7):
            resp = self.send("PUT", url, json_body=body, ok=(200, 201), allow=(409,))
            if resp.status_code != 409:
                return resp.status_code
            time.sleep(3 * attempt)  # another operation on this plugin is still running
        raise FabricError(f"PUT {kind} {path}: the plugin stayed busy (HTTP 409)")

    def delete(self, playbook_id: str, path: str, kind: str) -> None:
        self.send("DELETE", self.url(playbook_id, path, kind), ok=(200, 204))

    def preference(self, playbook_id: str, active: bool | None = None) -> dict:
        url = f"{self.base}/{playbook_id}/userPreference"
        if active is None:
            return self.send("GET", url, ok=(200,)).json()
        return self.send("PATCH", url, json_body={"active": active}, ok=(200,)).json()

    def tree(self, playbook_id: str, root: str) -> tuple[dict[str, str], set[str], set[str]]:
        """Existing sections (with descriptions), groups and contexts, by full path."""
        sections, groups, contexts = {}, set(), set()

        def walk(path: str, kind: str) -> None:
            node = self.get(playbook_id, path, kind)
            if node is None:
                return
            if kind == "section":
                sections[path] = node.get("description", "")
            elif kind == "group":
                groups.add(path)
            for child in (node.get("children") or {}).get("value", []):
                if child["type"] == "context":
                    contexts.add(child["path"])
                else:
                    walk(child["path"], child["type"])

        walk(root, "section")
        return sections, groups, contexts


def error_code(resp) -> str:
    try:
        return resp.json().get("errorCode", "")
    except ValueError:
        return ""


# ---------------------------------------------------------------------------------------------------------------------
# Source lookup (read-only)
# ---------------------------------------------------------------------------------------------------------------------
class Resolver:
    def __init__(self, client: Client, graph: Graph | None, mailbox: str, tenant_id: str, search_service: str | None):
        self.c, self.graph, self.mailbox, self.tenant_id = client, graph, mailbox, tenant_id
        self.search_service = search_service
        self.directory = Directory(graph) if graph else None
        self.sites: dict[str, dict] = {}
        self.subjects: dict[str, str] = {}
        self.workspaces: list[dict] | None = None

    def reference(self, item: Item) -> dict:
        try:
            ref = getattr(self, "_" + item.kind)(item.source)
        except (GraphError, SeedError, FabricError) as exc:
            raise BuildError(f"{item.id} {item.name}: {exc}") from exc
        return {"sourceType": ref[0], "itemType": ref[1], "identifiers": ref[2]}

    def subject(self, item: Item) -> str | None:
        """The exact subject of the message a mail item references (a reply keeps its RE: prefix)."""
        return self.subjects.get(item.source) if item.kind == "mail" else None

    def _site_info(self, nickname: str) -> dict:
        if nickname not in self.sites:
            groups = self.graph.get_all("/groups", {"$filter": f"mailNickname eq '{odata(nickname)}'", "$select": "id"})
            if len(groups) != 1:
                raise BuildError(f"{len(groups)} Microsoft 365 groups have mailNickname '{nickname}'")
            gid = groups[0]["id"]
            drive = self.graph.get(f"/groups/{gid}/drive", {"$select": "id"})["id"]
            self.sites[nickname] = {
                "site": self.graph.get(f"/groups/{gid}/sites/root", {"$select": "id"})["id"],
                "drive": drive,
                "list": self.graph.get(f"/drives/{drive}/list", {"$select": "id"})["id"],
            }
        return self.sites[nickname]

    def _file(self, source: dict):
        site = self._site_info(source["site"])
        item = self.graph.get(f"/drives/{site['drive']}/root:/{quote(source['path'], safe='')}", {"$select": "id"})
        extension = source["path"].rsplit(".", 1)[-1]
        return "WorkIQ", "File", {"itemId": spo_file_id(site["site"], site["list"], item["id"]),
                                  "fileExtension": extension}

    def _site(self, nickname: str):
        return "WorkIQ", "Site", {"siteId": self._site_info(nickname)["site"]}

    def _mail(self, subject: str):
        found = []
        for candidate in (subject, f"RE: {subject}"):
            found += self.graph.get_all(f"/users/{quote(self.mailbox, safe='@')}/messages", {
                "$filter": f"subject eq '{odata(candidate)}'", "$select": "id,subject,receivedDateTime,isDraft",
                "$top": "25"})
        message = latest_message(found, subject)
        if not message:
            raise BuildError(f"no message '{subject}' in {self.mailbox}'s mailbox")
        self.subjects[subject] = message["subject"]
        return "WorkIQ", "Mail", {"itemId": message["id"]}

    def _meeting(self, subject: str):
        events = [e for e in self.graph.get_all(f"/users/{quote(self.mailbox, safe='@')}/events", {
            "$filter": f"subject eq '{odata(subject)}'", "$select": "subject,iCalUId,organizer,type,isCancelled"})
            if not e.get("isCancelled")]
        if len(events) != 1:
            raise BuildError(f"{len(events)} meetings '{subject}' in {self.mailbox}'s calendar (need exactly one)")
        event = events[0]
        ids = {"organizerAddress": event["organizer"]["emailAddress"]["address"], "iCalUId": event["iCalUId"]}
        if event.get("type") == "seriesMaster":
            ids["isSeries"] = True
        return "WorkIQ", "Meeting", ids

    def _person(self, name: str):
        return "WorkIQ", "Person", {"personId": f"{self.directory.user(name)['id']}@{self.tenant_id}"}

    def _semanticModel(self, source: dict):
        if self.workspaces is None:
            self.workspaces = self.c.list_all(f"{FABRIC_API}/workspaces")
        workspace = find_by_name(self.workspaces, source["workspace"])
        if not workspace:
            raise BuildError(f"Fabric workspace '{source['workspace']}' not found or not shared with you")
        model = find_by_name(self.c.list_all(f"{FABRIC_API}/workspaces/{workspace['id']}/semanticModels"),
                             source["name"])
        if not model:
            raise BuildError(f"semantic model '{source['name']}' not found in '{source['workspace']}'")
        return "FabricIQ", "SemanticModel", {"workspaceId": workspace["id"], "itemId": model["id"]}

    def _knowledgeBase(self, source: dict):
        service = self.search_service or source.get("service")
        if not service:
            raise BuildError("name the knowledge base's search service: set AZURE_SEARCH_SERVICE in .env or pass "
                             "--search-service")
        return "FoundryIQ", "KnowledgeBase", {"foundryIQService": service,
                                              "knowledgeBaseName": source["name"], "api-version": source["apiVersion"]}

    def _web(self, url: str):
        return "WebIQ", "WebIQItem", {"url": url}


class Placeholders:
    """Offline stand-in for Resolver (--dry-run): shows which source each reference would come from."""

    def reference(self, item: Item) -> dict:
        source = item.source if isinstance(item.source, str) else "/".join(str(v) for v in item.source.values())
        return {"sourceType": "?", "itemType": item.kind, "identifiers": {"lookup": f"<{source}>"}}

    def subject(self, item: Item) -> str | None:
        return item.source if item.kind == "mail" else None


# ---------------------------------------------------------------------------------------------------------------------
# Plan, apply and verify
# ---------------------------------------------------------------------------------------------------------------------
@dataclass
class Change:
    action: str  # create, update, extra
    kind: str  # plugin, section, group, context
    path: str
    detail: str = ""
    body: dict | None = None


@dataclass
class Desired:
    root: str
    description: str
    sections: dict[str, str]  # path -> description
    groups: list[str]
    contexts: dict[str, tuple[Item, dict]]  # path -> (item, body)


def desired_state(manifest: dict, resolver) -> Desired:
    description, section_texts, texts = spec_texts()
    root = manifest["name"]
    if len(description) > DESCRIPTION_LIMIT:
        raise BuildError(f"the plugin description has {len(description)} characters (limit {DESCRIPTION_LIMIT})")
    sections, groups, contexts = {}, [], {}
    for section in manifest["sections"]:
        if section["name"]:
            if section["name"] not in section_texts:
                raise BuildError(f"spec §2 has no description for section '{section['name']}'")
            sections[section_path(root, section["name"])] = section_texts[section["name"]]
        groups += [group_path(root, section["name"], g["name"]) for g in section["groups"]]
    for item in manifest_items(manifest):
        if not (texts.get(item.id) or {}).get("summary") or not texts[item.id].get("when"):
            raise BuildError(f"spec §3 has no Summary and When to use for {item.id}")
        if item.kind == "skill":
            source = {"content": {"type": "text/markdown",
                                  "data": base64.b64encode(skill_bytes(item.source)).decode()}}
        else:
            source = {"reference": resolver.reference(item)}
        body = {"summary": summary_markdown(texts[item.id], resolver.subject(item)), **source}
        if len(body["summary"].encode()) > SUMMARY_LIMIT:
            raise BuildError(f"{item.id}: the summary is over {SUMMARY_LIMIT} bytes")
        contexts[context_path(root, item)] = (item, body)
    return Desired(root, description, sections, groups, contexts)


def diff(api: Playbooks | None, playbook: dict | None, want: Desired) -> list[Change]:
    if playbook is None:
        changes = [Change("create", "plugin", want.root, body={"description": want.description})]
        changes += [Change("create", "section", p, body={"description": d}) for p, d in want.sections.items()]
        changes += [Change("create", "group", p, body={}) for p in want.groups]
        return changes + [Change("create", "context", p, item.kind, body) for p, (item, body) in want.contexts.items()]
    changes = []
    if (playbook.get("description") or "") != want.description:
        changes.append(Change("update", "plugin", want.root, "description", {"description": want.description}))
    sections, groups, contexts = api.tree(playbook["id"], want.root)
    for path, text in want.sections.items():
        if path not in sections:
            changes.append(Change("create", "section", path, body={"description": text}))
        elif sections[path] != text:
            changes.append(Change("update", "section", path, "description", {"description": text}))
    changes += [Change("create", "group", p, body={}) for p in want.groups if p not in groups]
    for path, (item, body) in want.contexts.items():
        if path not in contexts:
            changes.append(Change("create", "context", path, item.kind, body))
            continue
        have = api.get(playbook["id"], path, "context", "content" if item.kind == "skill" else "") or {}
        differs = [] if have.get("summary") == body["summary"] else ["summary"]
        if item.kind == "skill":
            if stored_markdown(have.get("content")) != base64.b64decode(body["content"]["data"]):
                differs.append("content")
        elif clean(have.get("reference")) != clean(body["reference"]):
            differs.append("reference")
        if differs:
            changes.append(Change("update", "context", path, ", ".join(differs), body))
    wanted_sections = set(want.sections) | {want.root}
    changes += [Change("extra", "context", p) for p in sorted(contexts - set(want.contexts))]
    changes += [Change("extra", "group", p) for p in sorted(groups - set(want.groups))]
    changes += [Change("extra", "section", p) for p in sorted(set(sections) - wanted_sections)]
    return changes


def show(changes: list[Change], root: str) -> None:
    if not changes:
        print("  no differences", flush=True)
    for change in changes:
        path = change.path[len(root) + 1:] if change.path.startswith(root + "/") else change.path
        detail = f"  ({change.detail})" if change.detail else ""
        print(f"  {change.action:<7}{change.kind:<8}{path}{detail}", flush=True)


def apply(api: Playbooks, playbook: dict | None, root: str, changes: list[Change], prune: bool) -> dict:
    for change in changes:
        if change.kind == "plugin":
            if change.action == "create":
                playbook = api.create(root, change.body["description"])
                print(f"  created plugin {root}", flush=True)
            else:
                api.update(playbook["id"], change.body)
                print("  updated the plugin description", flush=True)
    order = {"section": 0, "group": 1, "context": 2}
    for change in sorted((c for c in changes if c.action in ("create", "update") and c.kind in order),
                         key=lambda c: order[c.kind]):
        status = api.put(playbook["id"], change.path, change.kind, change.body)
        print(f"  {'created' if status == 201 else 'updated'} {change.kind} {change.path[len(root) + 1:]}", flush=True)
    if prune:
        for change in sorted((c for c in changes if c.action == "extra"), key=lambda c: -order[c.kind]):
            api.delete(playbook["id"], change.path, change.kind)
            print(f"  deleted {change.kind} {change.path[len(root) + 1:]}", flush=True)
    return playbook


def counts(want: Desired) -> str:
    per = {}
    for item, _ in want.contexts.values():
        per[item.section or "top level"] = per.get(item.section or "top level", 0) + 1
    return ", ".join(f"{k} {v}" for k, v in per.items()) + f": {len(want.contexts)} items"


# ---------------------------------------------------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------------------------------------------------
def token_claims(client: Client) -> dict:
    payload = client.token("https://api.fabric.microsoft.com").split(".")[1]
    return json.loads(base64.urlsafe_b64decode(payload + "=" * (-len(payload) % 4)))


def workspace_id(client: Client, wanted: str) -> str:
    if re.fullmatch(r"[0-9a-fA-F-]{36}", wanted):
        return wanted
    workspace = find_by_name(client.list_all(f"{FABRIC_API}/workspaces"), wanted)
    if not workspace:
        raise BuildError(f"Fabric workspace '{wanted}' not found or not shared with you")
    return workspace["id"]


def parse_args(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("command", choices=("plan", "apply", "verify", "activate", "deactivate"))
    parser.add_argument("--manifest", type=Path, default=MANIFEST, help="default: plugin/plugin.json")
    parser.add_argument("--workspace", help="Fabric workspace name or ID (default: the manifest's workspace)")
    parser.add_argument("--name", help="plugin name (default: the manifest's name)")
    parser.add_argument("--mailbox", help="whose mail and calendar to reference (default: the signed-in az user)")
    parser.add_argument("--search-service", help="search service of the knowledge base (default: AZURE_SEARCH_SERVICE)")
    parser.add_argument("--env-file", type=Path, default=ROOT / ".env", help="seeding app credentials (default: .env)")
    parser.add_argument("--prune", action="store_true", help="apply: also delete what the manifest doesn't list")
    parser.add_argument("--dry-run", action="store_true", help="offline: show what would be written; no calls")
    parser.add_argument("--timeout", type=int, default=600, help="seconds to wait for long-running operations")
    args = parser.parse_args(argv)
    if args.dry_run and args.command not in ("plan", "apply"):
        parser.error("--dry-run works with plan and apply")
    return args


def run(args: argparse.Namespace) -> int:
    manifest = load_manifest(args.manifest)
    root = args.name or manifest["name"]
    manifest = {**manifest, "name": root}
    if args.dry_run:
        want = desired_state(manifest, Placeholders())
        print(f"DRY RUN: nothing is sent. Plugin '{root}' in '{args.workspace or manifest['workspace']}'; "
              f"{counts(want)}.", flush=True)
        show(diff(None, None, want), root)
        return 0

    client = Client(dry_run=False, timeout=args.timeout)
    claims = token_claims(client)
    caller = claims.get("upn") or claims.get("unique_name") or claims.get("oid")
    api = Playbooks(client, workspace_id(client, args.workspace or manifest["workspace"]))
    playbook = api.find(root)
    if args.command in ("activate", "deactivate"):
        if not playbook:
            raise BuildError(f"no plugin '{root}' in this workspace")
        state = api.preference(playbook["id"], args.command == "activate")
        print(f"{root}: active={state.get('active')} ({state.get('lockState')}) for {caller}", flush=True)
        return 0

    graph = None
    if any(item.kind in GRAPH_KINDS for item in manifest_items(manifest)):
        load_env(args.env_file)
        missing = [k for k in ("TENANT_ID", "CLIENT_ID", "CLIENT_SECRET") if not os.environ.get(k)]
        if missing:
            raise BuildError(f"{', '.join(missing)} not set: run scripts/setup_seeding_app.sh (writes .env)")
        if os.environ["TENANT_ID"] != claims.get("tid"):
            raise BuildError("the seeding app in .env and the signed-in az user are in different tenants")
        graph = Graph(False, os.environ["TENANT_ID"], os.environ["CLIENT_ID"], os.environ["CLIENT_SECRET"])
    print(f"Plugin '{root}' as {caller}; looking up {len(manifest_items(manifest))} sources...", flush=True)
    resolver = Resolver(client, graph, args.mailbox or caller, claims.get("tid"),
                        args.search_service or os.environ.get("AZURE_SEARCH_SERVICE"))
    want = desired_state(manifest, resolver)
    print(f"{'Found' if playbook else 'No'} plugin '{root}'; {counts(want)}.", flush=True)
    changes = diff(api, playbook, want)
    show(changes, root)
    if args.command == "plan":
        return 0
    if args.command == "verify":
        if playbook:
            state = api.preference(playbook["id"])
            print(f"  active for {caller}: {state.get('active')}", flush=True)
        return 1 if changes or not playbook else 0
    pending = [c for c in changes if c.action != "extra" or args.prune]
    if pending:
        print("Applying...", flush=True)
        playbook = apply(api, playbook, root, pending, args.prune)
    print("Verifying...", flush=True)
    remaining = diff(api, playbook, want)
    show(remaining, root)
    return 1 if [c for c in remaining if c.action != "extra" or args.prune] else 0


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    try:
        return run(args)
    except (BuildError, FabricError, SeedError, GraphError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    except KeyboardInterrupt:
        print("interrupted", file=sys.stderr)
        return 130


if __name__ == "__main__":
    sys.exit(main())
