#!/usr/bin/env python3
"""Seed the Caldova demo tenant through Microsoft Graph with app-only credentials.

Subcommands (first run: in this order):
  groups   create or reuse the Microsoft 365 groups/team sites (CANON §8), add owners and
           members, then wait until each group's SharePoint document library exists
  files    upload build/office/<folder>/* to each group's document library (overwrites)
  mail     send the CANON §7 threads from content/mail/threads.json, with real reply-alls
  events   create the CANON §6 meetings from content/mail/events.json, or move them if they exist
  verify   print groups and members, file counts, mail threads and meetings found
  all      groups, files, mail, events, verify

Credentials come from .env (TENANT_ID, CLIENT_ID, CLIENT_SECRET), written by
scripts/setup_seeding_app.sh. --dry-run prints the planned Graph calls and needs neither
network access nor .env. Every step is idempotent, so re-running is safe.

Examples:
  .venv/bin/python scripts/seed_m365.py --dry-run all
  .venv/bin/python scripts/seed_m365.py groups
  .venv/bin/python scripts/seed_m365.py files --only ka-annterra-pharma
  .venv/bin/python scripts/seed_m365.py events --date 2026-12-07
"""
from __future__ import annotations

import argparse
import html
import json
import os
import re
import sys
import time
from collections import Counter
from dataclasses import dataclass, field
from datetime import date, datetime, time as dtime, timedelta, timezone
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).resolve().parent.parent
GRAPH = "https://graph.microsoft.com/v1.0"
DEFAULT_TZ = "Europe/Stockholm"
POLL_SECONDS = 20
MAX_ATTEMPTS = 6

# Events are computed in the IANA zone (Europe/Stockholm) but written with the equivalent Windows
# zone name: Graph's calendar API documents Windows names plus a short IANA list that doesn't
# include Europe/Stockholm, so create/update could reject it.
WINDOWS_TZ = {
    "Europe/Stockholm": "W. Europe Standard Time",
    "Europe/Amsterdam": "W. Europe Standard Time",
    "Europe/Berlin": "W. Europe Standard Time",
    "Europe/Copenhagen": "Romance Standard Time",
    "Europe/Oslo": "W. Europe Standard Time",
    "Europe/Rome": "W. Europe Standard Time",
    "Europe/Vienna": "W. Europe Standard Time",
    "Europe/Zurich": "W. Europe Standard Time",
    "Europe/Brussels": "Romance Standard Time",
    "Europe/Paris": "Romance Standard Time",
    "Europe/Madrid": "Romance Standard Time",
    "Europe/Warsaw": "Central European Standard Time",
    "Europe/Prague": "Central Europe Standard Time",
    "Europe/Budapest": "Central Europe Standard Time",
    "Europe/Helsinki": "FLE Standard Time",
    "Europe/London": "GMT Standard Time",
    "UTC": "UTC",
}
WEEKDAYS = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"]
CONTENT_TYPES = {
    ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    ".pptx": "application/vnd.openxmlformats-officedocument.presentationml.presentation",
    ".xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    ".pdf": "application/pdf",
    ".md": "text/markdown",
    ".txt": "text/plain",
}
_REPLY_PREFIX = re.compile(r"^\s*(?:(?:re|aw|sv|vs|antw|rif|res|r|wg|fw|fwd|tr)\s*:\s*)+", re.I)


class SeedError(RuntimeError):
    """An expected, explainable failure (missing input, missing group, timeout, ...)."""


def log(section: str, message: str) -> None:
    print(f"[{section}] {message}", flush=True)


def show(path: Path) -> str:
    try:
        return str(Path(path).resolve().relative_to(Path.cwd()))
    except ValueError:
        return str(path)


def odata(value: str) -> str:
    """Escape a value for an OData string literal."""
    return value.replace("'", "''")


def core_subject(subject: str | None) -> str:
    """Subject without reply/forward prefixes (RE:, AW:, SV:, ...)."""
    return _REPLY_PREFIX.sub("", subject or "").strip()


def load_env(path: Path) -> None:
    """Minimal .env reader (KEY=VALUE lines). Real environment variables take precedence."""
    if not path.is_file():
        return
    for line in path.read_text(encoding="utf-8-sig").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        if key.startswith("export "):
            key = key[len("export "):].strip()
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "'\"":
            value = value[1:-1]
        os.environ.setdefault(key, value)


def load_json(path: Path, what: str) -> dict:
    if not path.is_file():
        raise SeedError(f"{what} file not found: {show(path)}")
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise SeedError(f"{show(path)} is not valid JSON: {exc}") from exc


# --------------------------------------------------------------------------- #
# Dates and time zones
# --------------------------------------------------------------------------- #
def resolve_tz(from_file: str | None = None) -> str:
    return os.environ.get("TIMEZONE") or from_file or DEFAULT_TZ


def today_in(tz_name: str, override: str | None = None) -> date:
    if override:
        return date.fromisoformat(override)
    try:
        from zoneinfo import ZoneInfo

        return datetime.now(ZoneInfo(tz_name)).date()
    except Exception:  # unknown zone or no tz database: fall back to local date
        return date.today()


def _hhmm(value: str) -> dtime:
    hours, minutes = value.strip().split(":")[:2]
    return dtime(int(hours), int(minutes))


def relative_slot(rel: dict, today: date, week_offset: int | None = None) -> tuple[datetime, datetime]:
    """Weekday + time in the week `weekOffset` weeks after the current (Monday-based) week."""
    offset = int(rel.get("weekOffset", 1) if week_offset is None else week_offset)
    name = str(rel["weekday"]).strip().lower()
    matches = [i for i, d in enumerate(WEEKDAYS) if d.startswith(name[:3])]
    if len(name) < 3 or not matches:
        raise SeedError(f"unknown weekday '{rel['weekday']}'")
    monday = today - timedelta(days=today.weekday())
    day = monday + timedelta(weeks=offset, days=matches[0])
    start = datetime.combine(day, _hhmm(rel["start"]))
    if "durationMinutes" in rel:
        end = start + timedelta(minutes=int(rel["durationMinutes"]))
    elif "end" in rel:
        end = datetime.combine(day, _hhmm(rel["end"]))
    else:
        end = start + timedelta(hours=1)
    return start, end


def _naive_local(value: str, tz_name: str) -> datetime:
    dt = datetime.fromisoformat(value)
    if dt.tzinfo is not None:
        from zoneinfo import ZoneInfo

        dt = dt.astimezone(ZoneInfo(tz_name)).replace(tzinfo=None)
    return dt


def event_slot(ev: dict, today: date, tz_name: str, week_offset: int | None = None) -> tuple[datetime, datetime]:
    if "relative" in ev:
        return relative_slot(ev["relative"], today, week_offset)
    return _naive_local(ev["start"], tz_name), _naive_local(ev["end"], tz_name)


def graph_tz(tz_name: str) -> str:
    return WINDOWS_TZ.get(tz_name, tz_name)


def graph_time(dt: datetime, tz_name: str) -> dict:
    return {"dateTime": dt.strftime("%Y-%m-%dT%H:%M:%S"), "timeZone": graph_tz(tz_name)}


def fmt_slot(start: datetime, end: datetime) -> str:
    return f"{start:%a %d %b %Y %H:%M}–{end:%H:%M}"


def utc_now() -> datetime:
    return datetime.now(timezone.utc).replace(microsecond=0)


def iso_z(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


# --------------------------------------------------------------------------- #
# Microsoft Graph client (app-only, msal client credentials)
# --------------------------------------------------------------------------- #
class GraphError(RuntimeError):
    def __init__(self, status: int, code: str, message: str, method: str, path: str, request_id: str = ""):
        self.status, self.code, self.message = status, code, message
        self.method, self.path, self.request_id = method, path, request_id
        super().__init__(str(self))

    def __str__(self) -> str:
        rid = f" (request-id {self.request_id})" if self.request_id else ""
        return f"{self.method} {self.path.split('?')[0]} -> {self.status} {self.code}: {self.message}{rid}"


def _brief(value, limit: int = 70):
    """Shorten long strings (HTML bodies) for dry-run output."""
    if isinstance(value, dict):
        return {k: _brief(v, limit) for k, v in value.items()}
    if isinstance(value, list):
        return [_brief(v, limit) for v in value]
    if isinstance(value, str) and len(value) > limit:
        return value[:limit] + f"…({len(value)} chars)"
    return value


class Graph:
    def __init__(self, dry_run: bool, tenant_id: str = "", client_id: str = "", client_secret: str = ""):
        self.dry_run = dry_run
        self._token = ""
        if dry_run:
            return
        import msal
        import requests

        self._requests = requests
        self.session = requests.Session()
        self._app = msal.ConfidentialClientApplication(
            client_id,
            authority=f"https://login.microsoftonline.com/{tenant_id}",
            client_credential=client_secret,
        )
        self._acquire()

    def _acquire(self) -> None:
        result = self._app.acquire_token_for_client(scopes=["https://graph.microsoft.com/.default"])
        if "access_token" not in result:
            detail = (result.get("error_description") or "").splitlines()[0:1]
            raise SeedError(f"token request failed: {result.get('error')}: {' '.join(detail)}")
        self._token = result["access_token"]

    @staticmethod
    def _url(path: str, params: dict | None) -> str:
        url = path if path.startswith("http") else GRAPH + path
        if params:
            query = "&".join(f"{k}={quote(str(v), safe=chr(39) + '(),:@$')}" for k, v in params.items())
            url += ("&" if "?" in url else "?") + query
        return url

    def request(self, method: str, path: str, *, params: dict | None = None, body=None,
                data: bytes | None = None, headers: dict | None = None):
        if self.dry_run:
            shown = path + ("?" + "&".join(f"{k}={v}" for k, v in params.items()) if params else "")
            extra = f"  {json.dumps(_brief(body), ensure_ascii=False)}" if body is not None else ""
            extra += f"  <{len(data):,} bytes>" if data is not None else ""
            print(f"    DRY-RUN {method} {shown}{extra}", flush=True)
            return None
        url = self._url(path, params)
        for attempt in range(1, MAX_ATTEMPTS + 1):
            hdrs = {"Authorization": f"Bearer {self._token}"}
            hdrs.update(headers or {})
            try:
                resp = self.session.request(method, url, json=body, data=data, headers=hdrs, timeout=120)
            except self._requests.RequestException as exc:
                if attempt == MAX_ATTEMPTS:
                    raise GraphError(0, "NetworkError", str(exc), method, path) from exc
                wait = min(2 ** attempt, 60)
                print(f"    network error ({type(exc).__name__}); retrying in {wait}s", flush=True)
                time.sleep(wait)
                continue
            if resp.status_code in (429, 503, 504) and attempt < MAX_ATTEMPTS:
                try:
                    wait, why = max(1, min(int(float(resp.headers.get("Retry-After", ""))), 300)), "Retry-After"
                except ValueError:
                    wait, why = min(2 ** attempt, 60), "backoff"
                print(f"    {resp.status_code} from Graph; waiting {wait}s ({why}) before retrying", flush=True)
                time.sleep(wait)
                continue
            if resp.status_code == 401 and attempt == 1:
                self._acquire()
                continue
            if resp.ok:
                return resp
            try:
                err = resp.json().get("error", {})
            except ValueError:
                err = {}
            raise GraphError(resp.status_code, err.get("code", resp.reason), err.get("message", resp.text[:200]),
                             method, path, resp.headers.get("request-id", ""))
        raise GraphError(0, "RetriesExhausted", "gave up after retries", method, path)

    def get(self, path: str, params: dict | None = None, headers: dict | None = None):
        resp = self.request("GET", path, params=params, headers=headers)
        return None if resp is None else resp.json()

    def get_all(self, path: str, params: dict | None = None, headers: dict | None = None, max_pages: int = 20) -> list:
        data = self.get(path, params, headers)
        if data is None:
            return []
        items = list(data.get("value", []))
        pages = 1
        while data.get("@odata.nextLink") and pages < max_pages:
            data = self.get(data["@odata.nextLink"], headers=headers)
            items.extend(data.get("value", []))
            pages += 1
        return items

    def post(self, path: str, body: dict, headers: dict | None = None):
        resp = self.request("POST", path, body=body, headers=headers)
        if resp is None or not resp.content:
            return None
        return resp.json()

    def patch(self, path: str, body: dict, headers: dict | None = None):
        resp = self.request("PATCH", path, body=body, headers=headers)
        return None if resp is None or not resp.content else resp.json()

    def put_bytes(self, path: str, data: bytes, content_type: str):
        resp = self.request("PUT", path, data=data, headers={"Content-Type": content_type})
        return None if resp is None else resp.json()

    def delete(self, path: str) -> None:
        self.request("DELETE", path)


class Directory:
    """Resolve tenant users by exact displayName (cached)."""

    def __init__(self, graph: Graph):
        self.graph = graph
        self.cache: dict[str, dict] = {}

    def user(self, name: str) -> dict:
        if name in self.cache:
            return self.cache[name]
        if self.graph.dry_run:
            user = {"id": f"<{name}>", "displayName": name, "mail": f"<{name}>", "userPrincipalName": f"<{name}>"}
        else:
            found = self.graph.get_all("/users", {
                "$filter": f"displayName eq '{odata(name)}'",
                "$select": "id,displayName,mail,userPrincipalName",
            })
            exact = [u for u in found if u.get("displayName") == name] or found
            if not exact:
                raise SeedError(f"user '{name}' not found (exact displayName); check the tenant against CANON §2")
            if len(exact) > 1:
                raise SeedError(f"user '{name}' is ambiguous: {len(exact)} users have that displayName")
            user = exact[0]
            if not user.get("mail"):
                log("users", f"! {name} has no mail address; using {user['userPrincipalName']}")
        self.cache[name] = user
        return user

    def address(self, name: str) -> str:
        user = self.user(name)
        return user.get("mail") or user["userPrincipalName"]

    def recipient(self, name: str) -> dict:
        return {"emailAddress": {"address": self.address(name), "name": self.user(name)["displayName"]}}


@dataclass
class Context:
    args: argparse.Namespace
    graph: Graph
    directory: Directory
    config: dict
    errors: int = 0
    only: set[str] = field(default_factory=set)

    def fail(self, section: str, message: str) -> None:
        self.errors += 1
        log(section, f"ERROR {message}")

    def pause(self) -> None:
        if not self.graph.dry_run and self.args.pause > 0:
            time.sleep(self.args.pause)


# --------------------------------------------------------------------------- #
# groups
# --------------------------------------------------------------------------- #
def selected_sites(ctx: Context) -> list[dict]:
    return [s for s in ctx.config["sites"] if not ctx.only or s["folder"] in ctx.only]


def find_group(graph: Graph, site: dict) -> dict | None:
    select = "id,displayName,mailNickname,groupTypes,visibility"
    found = graph.get_all("/groups", {"$filter": f"mailNickname eq '{odata(site['mailNickname'])}'", "$select": select})
    if not found:
        found = [g for g in graph.get_all("/groups", {
            "$filter": f"displayName eq '{odata(site['displayName'])}'", "$select": select,
        }) if "Unified" in (g.get("groupTypes") or [])]
    if len(found) > 1:
        log("groups", f"! {len(found)} groups match '{site['displayName']}'; using {found[0]['id']}")
    return found[0] if found else None


def _unique(users: list[dict]) -> list[dict]:
    seen, result = set(), []
    for user in users:
        if user["id"] not in seen:
            seen.add(user["id"])
            result.append(user)
    return result


def sync_membership(ctx: Context, group_id: str, owners: list[dict], members: list[dict]) -> None:
    graph = ctx.graph
    for relation, wanted in (("owners", owners), ("members", members)):
        current = {o["id"]: o.get("displayName") or o["id"]
                   for o in graph.get_all(f"/groups/{group_id}/{relation}", {"$select": "id,displayName"})}
        for user in wanted:
            if user["id"] in current:
                continue
            ref = f"{GRAPH}/users/{user['id']}" if relation == "owners" else f"{GRAPH}/directoryObjects/{user['id']}"
            try:
                graph.post(f"/groups/{group_id}/{relation}/$ref", {"@odata.id": ref})
                log("groups", f"    + {relation[:-1]} {user['displayName']}")
            except GraphError as exc:
                if exc.status != 400 or "already exist" not in exc.message:
                    raise
        wanted_ids = {u["id"] for u in wanted}
        extra = {oid: name for oid, name in current.items() if oid not in wanted_ids}
        if extra and ctx.args.prune:
            for oid, name in extra.items():
                graph.delete(f"/groups/{group_id}/{relation}/{oid}/$ref")
                log("groups", f"    - {relation[:-1]} {name}")
        elif extra:
            log("groups", f"    ! unexpected {relation}: {', '.join(sorted(extra.values()))} (--prune removes them)")


def wait_for_drives(ctx: Context, pending: dict[str, str]) -> None:
    graph = ctx.graph
    if graph.dry_run:
        for group_id in pending.values():
            graph.request("GET", f"/groups/{group_id}/drive", params={"$select": "id,webUrl"})
        log("groups", f"would poll every {POLL_SECONDS}s (up to {ctx.args.wait_minutes} min) until each site's library exists")
        return
    started = time.monotonic()
    deadline = started + ctx.args.wait_minutes * 60
    next_note = started + 60
    remaining, last_error = dict(pending), {}
    while remaining:
        for folder, group_id in list(remaining.items()):
            try:
                drive = graph.get(f"/groups/{group_id}/drive", {"$select": "id,webUrl"})
            except GraphError as exc:  # 404 (and sometimes 400/403) until the site is provisioned
                last_error[folder] = f"{exc.status} {exc.code}"
                continue
            log("groups", f"{folder}: site ready ({drive.get('webUrl') or drive['id']})")
            del remaining[folder]
        if not remaining:
            return
        now = time.monotonic()
        if now >= deadline:
            for folder in remaining:
                ctx.fail("groups", f"{folder}: SharePoint site not ready after {ctx.args.wait_minutes} min "
                                   f"(last: {last_error.get(folder)}); re-run 'groups' later")
            return
        if now >= next_note:
            log("groups", f"waiting for {len(remaining)} SharePoint site(s): {', '.join(remaining)} "
                          f"({int((now - started) // 60)} min elapsed)")
            next_note += 60
        time.sleep(POLL_SECONDS)


def cmd_groups(ctx: Context) -> None:
    graph, users = ctx.graph, ctx.directory
    pending: dict[str, str] = {}
    for site in selected_sites(ctx):
        folder = site["folder"]
        try:
            owners = [users.user(n) for n in site["owners"]]
            members = _unique(owners + [users.user(n) for n in site.get("members", [])])
            group = find_group(graph, site)
            if group is None:
                body = {
                    "displayName": site["displayName"],
                    "description": site.get("description", ""),
                    "mailNickname": site["mailNickname"],
                    "groupTypes": ["Unified"],
                    "mailEnabled": True,
                    "securityEnabled": False,
                    "visibility": site.get("visibility", "Private"),
                    "resourceBehaviorOptions": ["WelcomeEmailDisabled"],
                    # Owners must be set at creation: app-only groups without owners get no site.
                    "owners@odata.bind": [f"{GRAPH}/users/{u['id']}" for u in owners],
                    "members@odata.bind": [f"{GRAPH}/users/{u['id']}" for u in members],
                }
                created = graph.post("/groups", body)
                group_id = created["id"] if created else f"<group:{folder}>"
                log("groups", f"{folder}: created '{site['displayName']}' ({group_id}); "
                              f"owners {', '.join(site['owners'])}; {len(members)} members")
            else:
                group_id = group["id"]
                log("groups", f"{folder}: exists '{group['displayName']}' ({group_id})")
                if group.get("visibility") and group["visibility"] != site.get("visibility", "Private"):
                    log("groups", f"    ! visibility is {group['visibility']}, expected {site.get('visibility', 'Private')}")
                sync_membership(ctx, group_id, owners, members)
            pending[folder] = group_id
        except (GraphError, SeedError) as exc:
            ctx.fail("groups", f"{folder}: {exc}")
    if pending and not ctx.args.no_wait:
        wait_for_drives(ctx, pending)


# --------------------------------------------------------------------------- #
# files
# --------------------------------------------------------------------------- #
def group_drive_id(ctx: Context, site: dict) -> str:
    graph = ctx.graph
    group = find_group(graph, site)
    if group is None:
        if not graph.dry_run:
            raise SeedError(f"group '{site['displayName']}' not found; run 'groups' first")
        group = {"id": f"<group:{site['folder']}>"}
    if graph.dry_run:
        graph.request("GET", f"/groups/{group['id']}/drive", params={"$select": "id"})
        return f"<drive:{site['folder']}>"
    try:
        return graph.get(f"/groups/{group['id']}/drive", {"$select": "id"})["id"]
    except GraphError as exc:
        raise SeedError(f"the SharePoint site for '{site['displayName']}' isn't ready ({exc.status} {exc.code}); "
                        "re-run 'groups' to wait for it") from exc


def cmd_files(ctx: Context) -> None:
    build = Path(ctx.args.build_dir)
    if not build.is_dir() or not any(p.is_dir() for p in build.iterdir()):
        raise SeedError(f"{show(build)} is missing or empty. Build the Office files first:\n"
                        "    .venv/bin/python scripts/build_office.py --src content/sharepoint --out build/office")
    known = {s["folder"] for s in ctx.config["sites"]}
    for extra in sorted(p.name for p in build.iterdir() if p.is_dir() and p.name not in known):
        log("files", f"! {show(build / extra)} is not a site in seed_config.json; skipped")
    for site in selected_sites(ctx):
        folder = site["folder"]
        source = build / folder
        files = sorted(p for p in source.iterdir() if p.is_file() and not p.name.startswith((".", "~$"))) \
            if source.is_dir() else []
        if not files:
            ctx.fail("files", f"{folder}: nothing to upload in {show(source)}")
            continue
        missing = [n for n in site.get("expectedFiles", []) if not (source / n).is_file()]
        if missing:
            log("files", f"{folder}: ! expected but not built: {', '.join(missing)}")
        try:
            drive_id = group_drive_id(ctx, site)
            for path in files:
                content_type = CONTENT_TYPES.get(path.suffix.lower(), "application/octet-stream")
                data = path.read_bytes()
                ctx.graph.put_bytes(f"/drives/{drive_id}/root:/{quote(path.name, safe='')}:/content", data, content_type)
                log("files", f"{folder}: uploaded {path.name} ({len(data) / 1024:,.0f} KB)")
        except (GraphError, SeedError) as exc:
            ctx.fail("files", f"{folder}: {exc}")


# --------------------------------------------------------------------------- #
# mail
# --------------------------------------------------------------------------- #
def has_subject(graph: Graph, user: dict, subject: str) -> bool:
    """True if the user's mailbox (any folder) already holds a message with exactly this subject."""
    return bool(graph.get_all(f"/users/{user['id']}/messages", {
        "$filter": f"subject eq '{odata(subject)}'", "$select": "id", "$top": "1",
    }, max_pages=1))


def _when(value: str | None) -> datetime | None:
    return datetime.fromisoformat(value.replace("Z", "+00:00")) if value else None


def latest_original(graph: Graph, user: dict, subject: str) -> datetime | None:
    """When the newest copy of the thread's first message (exact subject) reached or left the user's mailbox."""
    items = graph.get_all(f"/users/{user['id']}/messages", {
        "$filter": f"subject eq '{odata(subject)}'", "$select": "receivedDateTime,sentDateTime", "$top": "25",
    }, max_pages=2)
    stamps = [_when(i.get("receivedDateTime") or i.get("sentDateTime")) for i in items]
    return max((t for t in stamps if t), default=None)


def count_sent_replies(graph: Graph, user: dict, subject: str, since: datetime | None = None) -> int:
    """Replies (RE:/AW:/SV: ...) to `subject` in the user's Sent Items (newest 200), optionally only those sent
    at or after `since`, so a thread that was sent again counts only the replies to its newest copy."""
    items = graph.get_all(f"/users/{user['id']}/mailFolders/sentitems/messages", {
        "$select": "subject,sentDateTime", "$orderby": "sentDateTime desc", "$top": "50",
    }, max_pages=4)
    return sum(1 for i in items
               if core_subject(i.get("subject")) == subject and (i.get("subject") or "").strip() != subject
               and (since is None or (_when(i.get("sentDateTime")) or since) >= since))


def wait_for_message(ctx: Context, user: dict, subject: str, sender: dict, since: datetime | None) -> dict:
    """Poll the user's Inbox (newest first) until a message with this subject from `sender` arrives."""
    graph = ctx.graph
    path = f"/users/{user['id']}/mailFolders/inbox/messages"
    params = {"$select": "id,subject,from,toRecipients,ccRecipients,receivedDateTime",
              "$orderby": "receivedDateTime desc", "$top": "50"}
    if since is not None:
        params["$filter"] = f"receivedDateTime ge {iso_z(since - timedelta(minutes=5))}"
    if graph.dry_run:
        graph.request("GET", path, params=params)
        log("mail", f"    (would poll {user['displayName']}'s Inbox until '{subject}' from {sender['displayName']} arrives)")
        return {"id": "<message-id>", "ccRecipients": []}
    senders = {(sender.get("mail") or "").lower(), (sender.get("userPrincipalName") or "").lower()} - {""}
    deadline = time.monotonic() + ctx.args.mail_timeout
    while True:
        for item in graph.get_all(path, params, max_pages=4):
            address = ((item.get("from") or {}).get("emailAddress") or {}).get("address", "").lower()
            if core_subject(item.get("subject")) == subject and address in senders:
                return item
        if time.monotonic() >= deadline:
            raise SeedError(f"'{subject}' from {sender['displayName']} hasn't reached {user['displayName']}'s Inbox "
                            f"after {ctx.args.mail_timeout}s; re-run 'mail' to resume")
        time.sleep(10)


def quoted_history(ctx: Context, user: dict, message_id: str, tz_name: str) -> str:
    """Outlook-style header plus the original body, appended under the reply text."""
    full = ctx.graph.get(f"/users/{user['id']}/messages/{message_id}",
                         {"$select": "subject,from,toRecipients,ccRecipients,sentDateTime,body"})
    if not full:
        return ""

    def people(recipients) -> str:
        return "; ".join(html.escape((r.get("emailAddress") or {}).get("name") or
                                     (r.get("emailAddress") or {}).get("address", "")) for r in recipients or [])

    sent = full.get("sentDateTime", "")
    try:
        from zoneinfo import ZoneInfo

        local = datetime.fromisoformat(sent.replace("Z", "+00:00")).astimezone(ZoneInfo(tz_name))
        sent = f"{local:%A, %B} {local.day}, {local.year} {local.hour % 12 or 12}:{local:%M %p}"
    except Exception:
        pass
    body = (full.get("body") or {}).get("content", "")
    inner = re.search(r"<body[^>]*>(.*)</body>", body, re.S | re.I)
    cc = people(full.get("ccRecipients"))
    return (
        '<hr style="display:inline-block;width:98%" tabindex="-1">'
        '<div id="divRplyFwdMsg" dir="ltr"><font face="Calibri, sans-serif" style="font-size:11pt">'
        f"<b>From:</b> {people([full.get('from')])}<br><b>Sent:</b> {html.escape(sent)}<br>"
        f"<b>To:</b> {people(full.get('toRecipients'))}<br>"
        + (f"<b>Cc:</b> {cc}<br>" if cc else "")
        + f"<b>Subject:</b> {html.escape(full.get('subject') or '')}</font><div>&nbsp;</div></div>"
        + (inner.group(1) if inner else body)
    )


def seed_thread(ctx: Context, thread: dict, tz_name: str) -> None:
    graph, users = ctx.graph, ctx.directory
    key, subject = thread["key"], thread["subject"]
    messages = sorted(thread["messages"], key=lambda m: m.get("seq", 0))
    first, replies = messages[0], messages[1:]
    if not first.get("from") or not first.get("to"):
        raise SeedError("the first message (lowest seq) needs 'from' and at least one 'to'")
    sender = users.user(first["from"])
    to_names, cc_names = first["to"], first.get("cc") or []
    recipients = [users.user(n) for n in to_names + cc_names]
    lacking = [r["displayName"] for r in recipients if not has_subject(graph, r, subject)]

    sent_at: datetime | None = None
    if not lacking:
        log("mail", f"{key}: #{first.get('seq', 1)} already in every recipient's mailbox; not re-sent")
    else:
        if len(lacking) < len(recipients):
            log("mail", f"{key}: sending again because {', '.join(lacking)} doesn't have it yet "
                        f"(the other recipients get a second copy)")
        graph.post(f"/users/{sender['id']}/sendMail", {
            "message": {
                "subject": subject,
                "body": {"contentType": "HTML", "content": first["bodyHtml"]},
                "toRecipients": [users.recipient(n) for n in to_names],
                "ccRecipients": [users.recipient(n) for n in cc_names],
            },
            "saveToSentItems": True,
        })
        sent_at = utc_now()
        cc_text = f" (cc {', '.join(cc_names)})" if cc_names else ""
        log("mail", f"{key}: #{first.get('seq', 1)} sent {first['from']} -> {', '.join(to_names)}{cc_text}")
        ctx.pause()

    previous = sender
    replies_by: Counter = Counter()
    for message in replies:
        name = message.get("replyAllFrom")
        if not name:
            raise SeedError(f"message seq {message.get('seq')} needs 'replyAllFrom'")
        replier = users.user(name)
        replies_by[replier["id"]] += 1
        anchor = sent_at or latest_original(graph, replier, subject)
        if count_sent_replies(graph, replier, subject, anchor) >= replies_by[replier["id"]]:
            log("mail", f"{key}: #{message.get('seq')} reply-all from {name} already sent; skipped")
            previous, sent_at = replier, None
            continue
        target = wait_for_message(ctx, replier, subject, previous, anchor)
        content = message["bodyHtml"]
        if not ctx.args.no_quote:
            content += "<br>" + quoted_history(ctx, replier, target["id"], tz_name)
        body: dict = {"message": {"body": {"contentType": "HTML", "content": content}}}
        add_cc = message.get("addCc") or []
        if add_cc:
            own = {(replier.get("mail") or "").lower(), (replier.get("userPrincipalName") or "").lower()}
            cc = [r for r in target.get("ccRecipients") or []
                  if (r.get("emailAddress") or {}).get("address", "").lower() not in own]
            known = {(r.get("emailAddress") or {}).get("address", "").lower() for r in cc}
            cc += [users.recipient(n) for n in add_cc if users.address(n).lower() not in known]
            body["message"]["ccRecipients"] = cc
        graph.post(f"/users/{replier['id']}/messages/{target['id']}/replyAll", body)
        sent_at, previous = utc_now(), replier
        added = f" (adding cc {', '.join(add_cc)})" if add_cc else ""
        log("mail", f"{key}: #{message.get('seq')} reply-all sent by {name}{added}")
        ctx.pause()


def cmd_mail(ctx: Context) -> None:
    data = load_json(Path(ctx.args.threads), "mail threads")
    tz_name = resolve_tz(data.get("timezone"))
    threads = [t for t in data.get("threads", []) if not ctx.only or t.get("key") in ctx.only]
    if not threads:
        log("mail", "no threads selected")
    for thread in threads:
        try:
            seed_thread(ctx, thread, tz_name)
        except (GraphError, SeedError, KeyError) as exc:
            ctx.fail("mail", f"{thread.get('key')}: {exc}")


# --------------------------------------------------------------------------- #
# events
# --------------------------------------------------------------------------- #
def find_events(graph: Graph, user: dict, subject: str, tz_name: str) -> list[dict]:
    return graph.get_all(f"/users/{user['id']}/events", {
        "$filter": f"subject eq '{odata(subject)}'",
        "$select": "id,subject,start,end,isOnlineMeeting,attendees",
        "$top": "10",
    }, headers={"Prefer": f'outlook.timezone="{graph_tz(tz_name)}"'}, max_pages=2)


def upsert_event(ctx: Context, ev: dict, tz_name: str, today: date, week_offset: int | None = None,
                 create: bool = True) -> str:
    """Create the event as its organizer, or move an existing one (same subject) to the computed slot."""
    graph, users = ctx.graph, ctx.directory
    key, subject = ev.get("key", ev["subject"]), ev["subject"]
    start, end = event_slot(ev, today, tz_name, week_offset)
    organizer = users.user(ev["organizer"])
    when = f"{fmt_slot(start, end)} ({tz_name})"
    existing = find_events(graph, organizer, subject, tz_name)
    if existing:
        if len(existing) > 1:
            log("events", f"{key}: ! {len(existing)} events named '{subject}' in {ev['organizer']}'s calendar; updating the first")
        current = existing[0]
        same = (current["start"]["dateTime"][:16] == start.strftime("%Y-%m-%dT%H:%M")
                and current["end"]["dateTime"][:16] == end.strftime("%Y-%m-%dT%H:%M"))
        have = {((a.get("emailAddress") or {}).get("address") or "").lower() for a in current.get("attendees") or []}
        missing = [n for n in ev.get("attendees", []) if users.address(n).lower() not in have]
        update: dict = {} if same else {"start": graph_time(start, tz_name), "end": graph_time(end, tz_name)}
        if missing:
            # Graph replaces the whole attendee list, so send everyone (existing attendees keep their place).
            keep = [{"emailAddress": a.get("emailAddress"), "type": a.get("type") or "required"}
                    for a in current.get("attendees") or []
                    if ((a.get("emailAddress") or {}).get("address") or "").lower()
                    not in {users.address(n).lower() for n in missing}]
            update["attendees"] = keep + [{**users.recipient(n), "type": "required"} for n in missing]
        if not update:
            log("events", f"{key}: already at {when}")
            return "unchanged"
        graph.patch(f"/users/{organizer['id']}/events/{current['id']}", update)
        done = ([] if same else [f"moved to {when}"]) + ([f"added {', '.join(missing)}"] if missing else [])
        log("events", f"{key}: {'; '.join(done)}")
        return "moved" if not same else "updated"
    if not create:
        if graph.dry_run:
            graph.request("PATCH", f"/users/{organizer['id']}/events/<event:{key}>",
                          body={"start": graph_time(start, tz_name), "end": graph_time(end, tz_name)})
            log("events", f"{key}: would move to {when}")
            return "moved"
        raise SeedError(f"'{subject}' not found in {ev['organizer']}'s calendar; run 'seed_m365.py events' first")

    body = {
        "subject": subject,
        "body": {"contentType": "HTML", "content": ev.get("bodyHtml", "")},
        "start": graph_time(start, tz_name),
        "end": graph_time(end, tz_name),
        "location": {"displayName": ev.get("location", "")},
        "attendees": [{**users.recipient(n), "type": "required"} for n in ev.get("attendees", [])],
        "isOnlineMeeting": bool(ev.get("isOnlineMeeting")),
        "allowNewTimeProposals": True,
    }
    if body["isOnlineMeeting"]:
        body["onlineMeetingProvider"] = "teamsForBusiness"
    path = f"/users/{organizer['id']}/events"
    try:
        graph.post(path, body)
    except GraphError as exc:
        if not (body["isOnlineMeeting"] and exc.status == 400):
            raise
        log("events", f"{key}: ! Teams meeting not allowed ({exc.code}); creating it without a join link")
        body["isOnlineMeeting"] = False
        body.pop("onlineMeetingProvider")
        graph.post(path, body)
    log("events", f"{key}: created by {ev['organizer']} for {when} with {', '.join(ev.get('attendees', []))}")
    return "created"


def cmd_events(ctx: Context) -> None:
    data = load_json(Path(ctx.args.events), "events")
    tz_name = resolve_tz(data.get("timezone"))
    today = today_in(tz_name, ctx.args.date)
    shift = "each event's weekOffset" if ctx.args.week_offset is None else f"{ctx.args.week_offset} week(s) ahead"
    log("events", f"today is {today:%a %d %b %Y} ({tz_name}); relative meetings use {shift}")
    events = [e for e in data.get("events", []) if not ctx.only or e.get("key") in ctx.only]
    for ev in events:
        try:
            upsert_event(ctx, ev, tz_name, today, ctx.args.week_offset)
        except (GraphError, SeedError, KeyError, ValueError) as exc:
            ctx.fail("events", f"{ev.get('key')}: {exc}")


# --------------------------------------------------------------------------- #
# verify
# --------------------------------------------------------------------------- #
def _names(graph: Graph, path: str) -> list[str]:
    return sorted(o.get("displayName") or o["id"] for o in graph.get_all(path, {"$select": "id,displayName"}))


def cmd_verify(ctx: Context) -> None:
    graph, users = ctx.graph, ctx.directory
    issues = 0

    def problem(text: str) -> None:
        nonlocal issues
        issues += 1
        print(f"      ! {text}", flush=True)

    print("Groups, members and files", flush=True)
    for site in selected_sites(ctx):
        folder = site["folder"]
        try:
            group = find_group(graph, site)
            if group is None and not graph.dry_run:
                print(f"  {folder:<20} MISSING group '{site['displayName']}'", flush=True)
                issues += 1
                continue
            group = group or {"id": f"<group:{folder}>", "displayName": site["displayName"], "visibility": "?"}
            owners = _names(graph, f"/groups/{group['id']}/owners")
            members = _names(graph, f"/groups/{group['id']}/members")
            print(f"  {folder:<20} {group['displayName']} ({group.get('visibility')})", flush=True)
            print(f"      owners : {', '.join(owners) or '-'}", flush=True)
            print(f"      members: {', '.join(members) or '-'}", flush=True)
            if not graph.dry_run:
                want_owners = set(site["owners"])
                want_members = want_owners | set(site.get("members", []))
                for label, have, want in (("owner", set(owners), want_owners), ("member", set(members), want_members)):
                    for name in sorted(want - have):
                        problem(f"missing {label}: {name}")
                    for name in sorted(have - want):
                        problem(f"unexpected {label}: {name}")
            if graph.dry_run:
                graph.request("GET", f"/groups/{group['id']}/drive", params={"$select": "id"})
                graph.request("GET", f"/drives/<drive:{folder}>/root/children", params={"$select": "name,file"})
                continue
            try:
                drive = graph.get(f"/groups/{group['id']}/drive", {"$select": "id"})
            except GraphError as exc:
                problem(f"document library not available yet ({exc.status} {exc.code})")
                continue
            children = graph.get_all(f"/drives/{drive['id']}/root/children", {"$select": "name,file", "$top": "200"})
            names = {c["name"] for c in children if "file" in c}
            expected = site.get("expectedFiles", [])
            print(f"      files  : {len(names)} in library ({len(set(expected) & names)}/{len(expected)} expected)", flush=True)
            for name in expected:
                if name not in names:
                    problem(f"missing file: {name}")
        except (GraphError, SeedError) as exc:
            problem(f"{folder}: {exc}")

    print("Mail threads", flush=True)
    try:
        threads = load_json(Path(ctx.args.threads), "mail threads").get("threads", [])
    except SeedError as exc:
        threads = []
        problem(str(exc))
    for thread in threads:
        if ctx.only and thread.get("key") not in ctx.only:
            continue
        try:
            messages = sorted(thread["messages"], key=lambda m: m.get("seq", 0))
            recipient = users.user(messages[0]["to"][0])
            found = has_subject(graph, recipient, thread["subject"])
            wanted = Counter(m["replyAllFrom"] for m in messages[1:] if m.get("replyAllFrom"))
            done = sum(min(count_sent_replies(graph, users.user(n), thread["subject"]), c) for n, c in wanted.items())
            if graph.dry_run:
                print(f"  {thread['key']:<20} '{thread['subject']}'", flush=True)
                continue
            state = "found" if found else "MISSING"
            print(f"  {thread['key']:<20} '{thread['subject']}': original {state} "
                  f"({recipient['displayName']}), replies {done}/{sum(wanted.values())}", flush=True)
            if not found or done < sum(wanted.values()):
                issues += 1
        except (GraphError, SeedError, KeyError, IndexError) as exc:
            problem(f"{thread.get('key')}: {exc}")

    print("Meetings", flush=True)
    try:
        data = load_json(Path(ctx.args.events), "events")
    except SeedError as exc:
        data = {}
        problem(str(exc))
    tz_name = resolve_tz(data.get("timezone"))
    for ev in data.get("events", []):
        if ctx.only and ev.get("key") not in ctx.only:
            continue
        try:
            found = find_events(graph, users.user(ev["organizer"]), ev["subject"], tz_name)
            if graph.dry_run:
                print(f"  {ev.get('key', ''):<20} '{ev['subject']}'", flush=True)
                continue
            if not found:
                print(f"  {ev.get('key', ''):<20} MISSING '{ev['subject']}' ({ev['organizer']})", flush=True)
                issues += 1
                continue
            first = found[0]
            start = datetime.fromisoformat(first["start"]["dateTime"][:19])
            end = datetime.fromisoformat(first["end"]["dateTime"][:19])
            extra = f" (+{len(found) - 1} duplicate)" if len(found) > 1 else ""
            print(f"  {ev.get('key', ''):<20} '{ev['subject']}': {fmt_slot(start, end)} {tz_name}, "
                  f"organizer {ev['organizer']}{extra}", flush=True)
        except (GraphError, SeedError, KeyError) as exc:
            problem(f"{ev.get('key')}: {exc}")

    if graph.dry_run:
        log("verify", "dry run: queries listed above")
    else:
        log("verify", "all checks passed" if not issues else f"{issues} issue(s) found")
    ctx.errors += issues


# --------------------------------------------------------------------------- #
# CLI
# --------------------------------------------------------------------------- #
COMMANDS = {
    "groups": "create or reuse the Microsoft 365 groups, add owners and members, wait for the sites",
    "files": "upload build/office/<folder>/* to each group's document library",
    "mail": "send the threads and reply-alls in content/mail/threads.json",
    "events": "create the meetings in content/mail/events.json, or move existing ones",
    "verify": "print groups and members, file counts, threads and meetings found",
    "all": "groups, files, mail, events, verify",
}
STEPS = {"groups": cmd_groups, "files": cmd_files, "mail": cmd_mail, "events": cmd_events, "verify": cmd_verify}
DEFAULTS = {
    "dry_run": False,
    "only": "",
    "config": ROOT / "scripts" / "seed_config.json",
    "env_file": ROOT / ".env",
    "build_dir": ROOT / "build" / "office",
    "threads": ROOT / "content" / "mail" / "threads.json",
    "events": ROOT / "content" / "mail" / "events.json",
    "date": None,
    "week_offset": None,
    "pause": 5.0,
    "mail_timeout": 300,
    "wait_minutes": 15,
    "no_wait": False,
    "prune": False,
    "no_quote": False,
}


def _add_options(parser: argparse.ArgumentParser) -> None:
    """Options are accepted before or after the subcommand (SUPPRESS keeps either from overwriting the other)."""
    s = argparse.SUPPRESS
    parser.add_argument("--dry-run", action="store_true", default=s,
                        help="print the planned Graph calls; needs no network access or .env")
    parser.add_argument("--only", metavar="KEYS", default=s,
                        help="comma-separated site folders, thread keys or event keys to limit the run to")
    parser.add_argument("--config", type=Path, default=s, help="site definitions (default: scripts/seed_config.json)")
    parser.add_argument("--env-file", type=Path, default=s, help="credentials file (default: .env)")
    parser.add_argument("--build-dir", type=Path, default=s, help="built Office files (default: build/office)")
    parser.add_argument("--threads", type=Path, default=s, help="mail threads (default: content/mail/threads.json)")
    parser.add_argument("--events", type=Path, default=s, help="meetings (default: content/mail/events.json)")
    parser.add_argument("--date", metavar="YYYY-MM-DD", default=s,
                        help="treat this date as today when placing relative meetings")
    parser.add_argument("--week-offset", type=int, default=s,
                        help="weeks ahead for relative meetings (default: each event's weekOffset, normally 1)")
    parser.add_argument("--pause", type=float, default=s, help="seconds to pause after each sent message (default: 5)")
    parser.add_argument("--mail-timeout", type=int, default=s,
                        help="seconds to wait for a message to arrive before replying to it (default: 300)")
    parser.add_argument("--wait-minutes", type=int, default=s,
                        help="minutes to wait for SharePoint site provisioning (default: 15)")
    parser.add_argument("--no-wait", action="store_true", default=s, help="'groups': don't wait for the sites")
    parser.add_argument("--prune", action="store_true", default=s,
                        help="'groups': remove owners/members that aren't in seed_config.json")
    parser.add_argument("--no-quote", action="store_true", default=s,
                        help="'mail': don't quote the earlier message under each reply-all")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="seed_m365.py",
        description="Seed the Caldova demo tenant (groups/sites, files, mail, meetings) through Microsoft Graph "
                    "with app-only credentials from .env.",
        epilog="Run 'groups' first (site provisioning takes minutes), then files, mail, events and verify. "
               "Every step is idempotent.",
    )
    _add_options(parser)
    sub = parser.add_subparsers(dest="command", metavar="COMMAND", required=True)
    for name, text in COMMANDS.items():
        _add_options(sub.add_parser(name, help=text, description=text))
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    for key, value in DEFAULTS.items():
        if not hasattr(args, key):
            setattr(args, key, value)
    if args.date:
        try:
            date.fromisoformat(args.date)
        except ValueError:
            parser.error("--date must be YYYY-MM-DD")
    load_env(Path(args.env_file))
    try:
        config = load_json(Path(args.config), "site config")
        for site in config.get("sites", []):
            missing = [k for k in ("folder", "displayName", "mailNickname", "owners") if not site.get(k)]
            if missing:
                raise SeedError(f"{show(Path(args.config))}: site {site.get('folder', '?')} lacks {', '.join(missing)}")
        if args.dry_run:
            print("DRY RUN: nothing is sent to Microsoft Graph; values in <angle brackets> are placeholders.", flush=True)
            graph = Graph(dry_run=True)
        else:
            missing = [k for k in ("TENANT_ID", "CLIENT_ID", "CLIENT_SECRET") if not os.environ.get(k)]
            if missing:
                raise SeedError(f"{', '.join(missing)} not set. Run scripts/setup_seeding_app.sh, which writes "
                                f"{show(Path(args.env_file))} (see .env.example), or use --dry-run.")
            graph = Graph(False, os.environ["TENANT_ID"], os.environ["CLIENT_ID"], os.environ["CLIENT_SECRET"])
        only = {k.strip() for k in args.only.split(",") if k.strip()}
        ctx = Context(args, graph, Directory(graph), config, only=only)
        steps = list(STEPS) if args.command == "all" else [args.command]
        for step in steps:
            if len(steps) > 1:
                print(f"== {step} ==", flush=True)
            STEPS[step](ctx)
    except SeedError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    except KeyboardInterrupt:
        print("interrupted", file=sys.stderr)
        return 130
    if ctx.errors:
        print(f"Finished with {ctx.errors} error(s)/issue(s); see the messages above. Re-running is safe.")
        return 1
    print("Done." if not args.dry_run else "Dry run complete.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
