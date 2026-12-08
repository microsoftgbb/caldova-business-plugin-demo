#!/usr/bin/env python3
"""Render and compare the reviewed Foundry agent definitions in agents/.

Each variant directory holds agent.json (byte-identical across variants: the model settings, the optional Copilot
harness and the description), instructions.md (byte-identical: the shared instructions) and, for a variant with IQ,
tools/*.json: one MCP tool per IQ. A harness variant may also hold one built-in toolset in tools/ that turns the
harness's built-in tools off except those it names, and skills.json, naming the skills in the repository's skills/
directory that the agent references. `render` fills the {{placeholders}} from Terraform outputs into the exact agent
version body the deployment runner sends to Foundry Agent Service, with the body's sha256 in its metadata; a skill
counts by its files' sha256, not by the version Foundry gave it. It leaves out the optional tools it is told to omit,
such as Work IQ when Work IQ is disabled; `status` compares the digest with an agent's latest version. An MCP tool
holds exactly the fixed MCP keys, never headers, so no definition can carry a credential: tools authenticate through
their project connection. Nothing here calls Azure: deploy.py's agent phase does, with the deployer's token.

  python3 foundry_agent.py render --source agents/scenario-with-iq --variant with_iq --values values.json
  python3 foundry_agent.py render --source agents/scenario-with-iq --variant with_iq --values values.json \\
      --omit WorkIQ
  python3 foundry_agent.py validate
"""

import argparse
import hashlib
import io
import json
from pathlib import Path, PurePosixPath
import re
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[4]
API_VERSION = "v1"
VARIANTS = {"with_iq": "agents/scenario-with-iq", "without_iq": "agents/scenario-without-iq"}
# Tools a render may leave out, by file name without .json: Work IQ is opt-in (Terraform's work_iq_enabled).
OPTIONAL_TOOLS = frozenset({"WorkIQ"})
# The Copilot harness (preview): the only managed runtime a definition may select.
HARNESS = {"type": "microsoft_copilot_preview"}
TOOLSET = "microsoft_copilot_toolset_preview"
TOOLSET_KEYS = {"type", "default_config", "configs"}
BUILT_IN_TOOLS = frozenset({"filesystem_read", "filesystem_write", "shell", "web", "subagents"})
# Skills live once in the repository, as skills/<name>/SKILL.md plus any supporting files.
SKILLS_DIRECTORY = "skills"
SKILL_NAME = re.compile(r"^[a-z0-9](?:[a-z0-9-]{0,62}[a-z0-9])?$")
SKILL_VERSION = re.compile(r"^[A-Za-z0-9._-]{1,64}$")
# Foundry's preview opt-ins for harness agents and skills, sent with every agent and skill request.
FEATURES = "MicrosoftCopilot=V1Preview,Skills=V1Preview"
PLACEHOLDER = re.compile(r"\{\{([a-z_]+)\}\}")
# Every placeholder a definition may use; load and render fail on any other.
PLACEHOLDERS = frozenset({
    "agent_display_name", "agent_model_deployment", "agent_reasoning_effort",
    "knowledge_base_mcp_endpoint", "knowledge_base_connection", "public_context_mcp_endpoint",
    "public_context_connection", "fabric_iq_mcp_endpoint", "fabric_iq_connection",
    "work_iq_mail_mcp_endpoint", "work_iq_mail_connection",
})
SERVER_LABEL = re.compile(r"^[a-z][a-z0-9_]{1,62}$")
AGENT_NAME = re.compile(r"^[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?$")
TOOL_KEYS = {"type", "server_label", "server_description", "server_url", "project_connection_id", "allowed_tools",
             "require_approval"}
# Foundry stores at most 16 metadata pairs; these are the runner's.
DIGEST_KEY = "definition_sha256"


class DefinitionError(ValueError):
    pass


def _json(path):
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise DefinitionError(f"{path} is not valid JSON: {error}") from None
    if not isinstance(value, dict):
        raise DefinitionError(f"{path} must hold a JSON object.")
    return value


def _toolset_problems(tool, harness):
    problems = []
    if set(tool) != TOOLSET_KEYS:
        problems.append(f"keys must be exactly {', '.join(sorted(TOOLSET_KEYS))}")
    if harness is None:
        problems.append("a built-in toolset needs the Copilot harness in agent.json")
    # Off by default, so a new built-in tool never reaches the agent without review.
    if tool.get("default_config") != {"enabled": False}:
        problems.append('default_config must be {"enabled": false}; name each built-in tool the agent needs')
    configs = tool.get("configs")
    names = [config.get("name") for config in configs if isinstance(config, dict)] if isinstance(configs, list) else []
    if not (isinstance(configs, list) and len(names) == len(configs) and len(set(names)) == len(names)
            and all(set(config) == {"name", "enabled"} and config["enabled"] is True for config in configs)
            and set(names) <= BUILT_IN_TOOLS):
        problems.append("configs must enable distinct built-in tools from " + ", ".join(sorted(BUILT_IN_TOOLS)))
    return problems


def skill_files(root, name):
    """The files of skills/<name> as (relative POSIX path, bytes), SKILL.md first, after checking its front matter."""
    directory = Path(root) / SKILLS_DIRECTORY / name
    manifest = directory / "SKILL.md"
    if not manifest.is_file():
        raise DefinitionError(f"{SKILLS_DIRECTORY}/{name}/SKILL.md is missing.")
    front = re.match(r"---\r?\n(.*?)\r?\n---\r?\n", manifest.read_text(encoding="utf-8"), re.S)
    if not (front and re.search(rf"(?m)^name:[ \t]*['\"]?{re.escape(name)}['\"]?[ \t]*$", front.group(1))
            and re.search(r"(?m)^description:[ \t]*\S", front.group(1))):
        raise DefinitionError(f"{SKILLS_DIRECTORY}/{name}/SKILL.md needs front matter with name: {name} and a "
                              "description.")
    paths = sorted((path for path in directory.rglob("*") if path.is_file()),
                   key=lambda path: (path != manifest, path.relative_to(directory).as_posix()))
    files = []
    for path in paths:
        relative = path.relative_to(directory).as_posix()
        if not any(part.startswith(".") for part in relative.split("/")):
            files.append((relative, path.read_bytes()))
    return files


def skill_digest(files):
    """sha256 of a skill's files: each relative path with its content's sha256, in order."""
    listing = [[relative, hashlib.sha256(data).hexdigest()] for relative, data in files]
    return hashlib.sha256(json.dumps(listing, separators=(",", ":")).encode()).hexdigest()


def _skills(source, harness):
    path = source / "skills.json"
    if not path.exists():
        return []
    manifest = _json(path)
    names = manifest.get("skills")
    if not (set(manifest) == {"skills"} and isinstance(names, list) and names and len(set(map(str, names))) == len(names)
            and all(isinstance(name, str) and SKILL_NAME.fullmatch(name) for name in names)):
        raise DefinitionError(f"{path} must hold exactly skills: distinct skill names of lowercase letters, digits and "
                              "hyphens.")
    if harness is None:
        raise DefinitionError(f"{path}: skills need the Copilot harness in agent.json.")
    # agents/<variant> -> the repository root, where skills/ lives once for every variant.
    return [(name, skill_files(source.parents[1], name)) for name in names]


def load(source):
    """The reviewed definition in `source`: agent.json, instructions.md, tools/*.json by file name and its skills."""
    source = Path(source)
    agent = _json(source / "agent.json")
    if set(agent) != {"description", "definition"} or not isinstance(agent["definition"], dict):
        raise DefinitionError(f"{source}/agent.json must hold exactly description and definition.")
    definition = agent["definition"]
    if definition.get("kind") != "prompt" or not isinstance(definition.get("model"), str):
        raise DefinitionError(f"{source}/agent.json must define a prompt agent with a model.")
    if "instructions" in definition or "tools" in definition or "skills" in definition:
        raise DefinitionError(f"{source}/agent.json must not inline instructions, tools or skills; they have their own "
                              "files.")
    harness = definition.get("harness")
    if harness is not None and harness != HARNESS:
        raise DefinitionError(f"{source}/agent.json harness must be exactly {json.dumps(HARNESS)}.")
    instructions = (source / "instructions.md").read_text(encoding="utf-8")
    if not instructions.strip():
        raise DefinitionError(f"{source}/instructions.md is empty.")
    parts = [(source / "agent.json", agent), (source / "instructions.md", instructions)]
    tools = []
    directory = source / "tools"
    for path in sorted(directory.glob("*.json")) if directory.is_dir() else ():
        tool = _json(path)
        if tool.get("type") == TOOLSET:
            problems = _toolset_problems(tool, harness)
            if problems:
                raise DefinitionError(f"{path}: " + "; ".join(problems) + ".")
            tools.append((path.stem, tool))
            parts.append((path, tool))
            continue
        problems = []
        # Headers or any other key could carry a credential; tools authenticate through their connection.
        if set(tool) != TOOL_KEYS:
            problems.append(f"keys must be exactly {', '.join(sorted(TOOL_KEYS))}")
        if tool.get("type") != "mcp":
            problems.append(f"type must be mcp (or {TOOLSET} for the harness's built-in tools)")
        if not SERVER_LABEL.fullmatch(str(tool.get("server_label", ""))):
            problems.append("server_label must be lowercase letters, digits and underscores")
        allowed = tool.get("allowed_tools")
        # An empty list would allow every tool the server offers.
        if not (isinstance(allowed, list) and allowed and all(isinstance(name, str) and name for name in allowed)):
            problems.append("allowed_tools must name at least one tool")
        if tool.get("require_approval") != "never":
            problems.append("require_approval must be never: the app has no approval step")
        description = tool.get("server_description")
        if not (isinstance(description, str) and 0 < len(description) <= 1024):
            problems.append("server_description must be 1 to 1,024 characters")
        if problems:
            raise DefinitionError(f"{path}: " + "; ".join(problems) + ".")
        tools.append((path.stem, tool))
        parts.append((path, tool))
    if sum(tool["type"] == TOOLSET for _, tool in tools) > 1:
        raise DefinitionError(f"{source}: at most one built-in toolset.")
    if harness is not None and not any(tool["type"] == TOOLSET for _, tool in tools):
        # Without one, every built-in tool, shell and web included, is on.
        raise DefinitionError(f"{source}: a harness agent needs a built-in toolset in tools/ naming the built-in "
                              "tools it may use.")
    labels = [tool["server_label"] for _, tool in tools if tool["type"] == "mcp"]
    if len(set(labels)) != len(labels):
        raise DefinitionError(f"{source}: every tool needs its own server_label.")
    # Every file, so a tool that a render omits is still checked.
    for path, value in parts:
        for name in PLACEHOLDER.findall(json.dumps(value, ensure_ascii=False)):
            if name not in PLACEHOLDERS:
                raise DefinitionError(f"Unknown placeholder {{{{{name}}}}} in {path}.")
    return {"agent": agent, "instructions": instructions, "tools": tools, "skills": _skills(source, harness)}


def _fill(value, values, used):
    if isinstance(value, str):
        def replace(match):
            name = match.group(1)
            if name not in PLACEHOLDERS:
                raise DefinitionError(f"Unknown placeholder {{{{{name}}}}}.")
            if values.get(name) in (None, ""):
                raise DefinitionError(f"No value for {{{{{name}}}}}.")
            used.add(name)
            return str(values[name])
        return PLACEHOLDER.sub(replace, value)
    if isinstance(value, list):
        return [_fill(item, values, used) for item in value]
    if isinstance(value, dict):
        return {key: _fill(item, values, used) for key, item in value.items()}
    return value


def digest(body, skills=None):
    """sha256 of the body without its metadata, in canonical JSON.

    A skill reference counts by its files' sha256 (`skills`, by name), not by the version Foundry assigned it, so the
    digest follows the reviewed files and stays the same in every environment.
    """
    content = json.loads(json.dumps({key: value for key, value in body.items() if key != "metadata"}))
    definition = content.get("definition") if isinstance(content.get("definition"), dict) else {}
    if definition.get("skills"):
        names = [reference.get("name") for reference in definition["skills"]]
        if skills is None or any(name not in skills for name in names):
            raise DefinitionError("The digest of a definition with skills needs each skill's sha256.")
        definition["skills"] = [{"name": name, "sha256": skills[name]} for name in names]
    return hashlib.sha256(json.dumps(content, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()).hexdigest()


def skill_set(source):
    """The skills `source` references, by name: their files and sha256, in manifest order."""
    return {name: {"files": files, "sha256": skill_digest(files)} for name, files in load(source)["skills"]}


def render(source, values, variant, omit=frozenset()):
    """The agent version body for `source`, filled from `values`, with its digest in metadata.

    `omit` names optional tools in `source`, by file name without .json, to leave out of the body; their placeholders
    need no values. The digest covers the body, so omitting a tool, or no longer omitting it, changes it. Skills are
    referenced by name only; `pin_skills` adds the versions that hold their files before the runner publishes.
    """
    loaded = load(source)
    if isinstance(omit, str):
        raise DefinitionError("omit takes a set of tool names, not a string.")
    omit = frozenset(omit)
    if not omit <= OPTIONAL_TOOLS:
        raise DefinitionError(f"Only an optional tool ({', '.join(sorted(OPTIONAL_TOOLS))}) can be omitted, not "
                              f"{', '.join(sorted(omit - OPTIONAL_TOOLS))}.")
    absent = omit - {name for name, _ in loaded["tools"]}
    if absent:
        raise DefinitionError(f"{source} has no {', '.join(sorted(absent))} tool to omit.")
    values = dict(values)
    agent = json.loads(json.dumps(loaded["agent"]))
    definition = agent["definition"]
    # A model without reasoning takes no reasoning setting.
    if values.get("agent_reasoning_effort") is None and isinstance(definition.get("reasoning"), dict):
        if definition["reasoning"] != {"effort": "{{agent_reasoning_effort}}"}:
            raise DefinitionError(f"{source}/agent.json reasoning must hold only the effort placeholder.")
        definition.pop("reasoning")
    used = set()
    definition["instructions"] = loaded["instructions"]
    definition["tools"] = [tool for name, tool in loaded["tools"] if name not in omit]
    skills = {name: skill_digest(files) for name, files in loaded["skills"]}
    if skills:
        definition["skills"] = [{"name": name} for name in skills]
    body = _fill({"description": agent["description"], "definition": definition}, values, used)
    if PLACEHOLDER.search(json.dumps(body)):
        raise DefinitionError(f"{source} still has a placeholder after rendering.")
    body["metadata"] = {DIGEST_KEY: digest(body, skills), "source": str(Path(source).as_posix()).rsplit("agents/", 1)[-1],
                        "variant": variant}
    return body


def pin_skills(body, versions):
    """A copy of `body` whose skill references name the Foundry versions that hold their reviewed files."""
    pinned = json.loads(json.dumps(body))
    references = pinned["definition"].get("skills") or []
    missing = [reference["name"] for reference in references
               if not SKILL_VERSION.fullmatch(str(versions.get(reference["name"]) or ""))]
    if missing:
        raise DefinitionError(f"No published version of skill {', '.join(missing)}.")
    if references:
        pinned["definition"]["skills"] = [{"name": reference["name"], "version": str(versions[reference["name"]])}
                                          for reference in references]
    return pinned


def status(agent, body):
    """missing, current or changed: the live agent's latest version against a rendered body."""
    if agent is None:
        return "missing"
    latest = ((agent.get("versions") or {}).get("latest") or {}) if isinstance(agent, dict) else {}
    recorded = (latest.get("metadata") or {}).get(DIGEST_KEY)
    return "current" if recorded and recorded == body["metadata"][DIGEST_KEY] else "changed"


def agent_url(endpoint, name=None, versions=False):
    if name is not None and not AGENT_NAME.fullmatch(name):
        raise DefinitionError(f"{name!r} is not a valid Foundry agent name.")
    path = "/agents" + (f"/{name}" if name else "") + ("/versions" if versions else "")
    return f"{endpoint.rstrip('/')}{path}?api-version={API_VERSION}"


def skill_url(endpoint, name, version=None, versions=False, content=False):
    if not SKILL_NAME.fullmatch(str(name)):
        raise DefinitionError(f"{name!r} is not a valid skill name.")
    if version is not None and not SKILL_VERSION.fullmatch(str(version)):
        raise DefinitionError(f"{version!r} is not a valid skill version.")
    path = f"/skills/{name}" + ("/versions" if versions or version is not None else "")
    path += (f"/{version}" if version is not None else "") + ("/content" if content else "")
    return f"{endpoint.rstrip('/')}{path}?api-version={API_VERSION}"


def skill_upload(files):
    """The multipart/form-data content type and body that create a skill version from `files`, as its default."""
    boundary = "skill-" + skill_digest(files)[:32]
    if any(boundary.encode() in data for _, data in files):
        raise DefinitionError("A skill file holds the multipart boundary.")
    body = b""
    for relative, data in files:
        kind = "text/markdown" if relative.endswith(".md") else "application/octet-stream"
        body += (f'--{boundary}\r\nContent-Disposition: form-data; name="files"; filename="{relative}"\r\n'
                 f"Content-Type: {kind}\r\n\r\n").encode() + data + b"\r\n"
    body += f'--{boundary}\r\nContent-Disposition: form-data; name="default"\r\n\r\ntrue\r\n--{boundary}--\r\n'.encode()
    return f"multipart/form-data; boundary={boundary}", body


def skill_matches(archive, files):
    """Whether a version's content ZIP holds exactly `files`, with or without one top-level folder around them."""
    try:
        with zipfile.ZipFile(io.BytesIO(archive)) as bundle:
            entries = {info.filename: bundle.read(info) for info in bundle.infolist() if not info.is_dir()}
    except (zipfile.BadZipFile, OSError, ValueError):
        return False
    tops = {PurePosixPath(name).parts[0] for name in entries}
    if len(tops) == 1 and all(len(PurePosixPath(name).parts) > 1 for name in entries):
        entries = {PurePosixPath(*PurePosixPath(name).parts[1:]).as_posix(): data for name, data in entries.items()}
    return entries == dict(files)


def validate(root=ROOT):
    """Every variant loads, including its optional tools and skills, and the shared files are byte-identical."""
    loaded = {variant: load(Path(root) / source) for variant, source in VARIANTS.items()}
    for name in ("agent.json", "instructions.md"):
        contents = {(Path(root) / source / name).read_bytes() for source in VARIANTS.values()}
        if len(contents) != 1:
            raise DefinitionError(f"{name} must be byte-identical in all variants.")
    return {variant: {"tools": [name for name, _ in entry["tools"]], "skills": [name for name, _ in entry["skills"]]}
            for variant, entry in loaded.items()}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    commands = parser.add_subparsers(dest="command", required=True)
    rendering = commands.add_parser("render", help="print the agent version body the runner would send")
    rendering.add_argument("--source", required=True, help="the variant directory, such as agents/scenario-with-iq")
    rendering.add_argument("--values", required=True, type=Path, help="a JSON object of placeholder values")
    rendering.add_argument("--variant", choices=tuple(VARIANTS), required=True)
    rendering.add_argument("--omit", action="append", default=[], choices=sorted(OPTIONAL_TOOLS),
                           help="an optional tool to leave out, as the runner does when Work IQ is disabled "
                                "(repeatable)")
    commands.add_parser("validate", help="check every variant's reviewed definition offline")
    args = parser.parse_args(argv)
    try:
        if args.command == "render":
            values = json.loads(args.values.read_text(encoding="utf-8"))
            body = render(args.source, values, args.variant, omit=frozenset(args.omit))
            print(json.dumps(body, indent=2, ensure_ascii=False))
        else:
            print(json.dumps(validate(), indent=2))
    except (OSError, ValueError) as error:
        print(f"Agent definition error: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
