#!/usr/bin/env python3
"""Create or update the Foundry IQ knowledge base "caldova-sales-knowledge" from content/foundry-iq/*.md.

Target: the Azure AI Search service and resource group named by AZURE_SEARCH_SERVICE and AZURE_SEARCH_RESOURCE_GROUP
(.env or flags). The script reuses the model deployments that already exist in the Azure AI Services account named by
AZURE_AI_SERVICES_ACCOUNT: one embedding deployment and one chat deployment, both discovered through Azure Resource
Manager.

KNOWLEDGE-SOURCE APPROACH (chosen): a search index that this script populates itself, exposed to the knowledge base
through a `searchIndex` knowledge source.

Why:
- The user's accelerator (iq-template/infra/knowledge.tf) proves the `indexedOneLake` kind. That kind reads files from a
  Fabric lakehouse, and the Search identity needs workspace Contributor on it. The Caldova content is nine local
  Markdown files, and no lakehouse is wired to this Search service for them.
- An `azureBlob` source would need a storage account, a container, a blob-reader grant for the Search identity and an
  asynchronous indexer pipeline. That's new resources, RBAC propagation waits and a polling loop, for nine small files.
- A self-populated index needs nothing new in Azure. The script splits each file at its `##` headings (good citation
  units), embeds the chunks with the existing embedding deployment and uploads them. The content is searchable when
  the script finishes, with no indexer to watch. Reruns converge: PUT for every definition, the `upload` (upsert)
  action for documents, and deletion of chunks that no longer exist.

Reused as proven in iq-template/infra (main.tf, providers.tf, foundry.tf, knowledge.tf):
- API versions: Search data plane 2026-08-01-preview; Search management 2026-09-01-preview; Cognitive Services
  management 2025-06-01.
- The knowledge-base body: outputMode, answerInstructions, retrievalInstructions, knowledgeSources [{name}],
  models [{kind: azureOpenAI, azureOpenAIParameters: {resourceUri, deploymentId, modelName}}] and
  retrievalReasoningEffort {kind: low}. The resourceUri is https://<account>.openai.azure.com and carries no key:
  Search calls the models with its system-assigned identity, which the accelerator grants "Cognitive Services User"
  on the AI Services account. The index vectorizer uses the same identity and the same azureOpenAIParameters shape.
- Authentication: the admin key manages objects (read with `az search admin-key show`, never printed or written
  anywhere). Retrieval uses the signed-in user's token for https://search.azure.com, with the retrieve body
  {messages, knowledgeSourceParams: [{kind, knowledgeSourceName, includeReferences, includeReferenceSourceData}]}.

Modes:
  (default)       create or update the index and its documents, then the knowledge source and the knowledge base
  --verify        read-only test retrieval, by default as the signed-in user (needs Search Index Data Reader)
  --print-grants  print, without running, the role assignments that let the demo personas query as themselves
  --dry-run       print every planned az command, HTTP call and payload; needs no network access and no az

Configuration: CLI flags, then environment variables, then <project>/.env, then the defaults below. Run with
the project venv: .venv/bin/python (macOS/Linux) or .venv\\Scripts\\python (Windows).
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import textwrap
import time
import urllib.parse
from dataclasses import dataclass, field
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CONTENT_DIR = ROOT / "content" / "foundry-iq"
DEFAULT_ENV_FILE = ROOT / ".env"

SEARCH_API = "2026-08-01-preview"  # iq-template/infra/main.tf: search_api_version
SEARCH_MGMT_API = "2026-09-01-preview"  # iq-template/infra/main.tf: search_management_api_version
COGNITIVE_MGMT_API = "2025-06-01"  # iq-template/infra/foundry.tf
AUTHORIZATION_API = "2022-04-01"
OPENAI_DATA_API = "2024-10-21"  # Azure OpenAI data plane (GA), used only for the embeddings calls

ARM = "https://management.azure.com"
SEARCH_AUDIENCE = "https://search.azure.com"
COGNITIVE_AUDIENCE = "https://cognitiveservices.azure.com"

DEFAULT_QUESTION = "How should I respond when a customer cites a Merrocept offer?"
EXPECTED_FOR_DEFAULT_QUESTION = {"battlecard-caldenza-vs-merrocept.md", "objection-handling-guide.md"}

# Settings that can come from a flag, an environment variable or .env, in that order of precedence.
SETTINGS_ENV = {
    "subscription_id": "AZURE_SUBSCRIPTION_ID",
    "tenant_id": "AZURE_TENANT_ID",
    "resource_group": "AZURE_SEARCH_RESOURCE_GROUP",
    "search_service": "AZURE_SEARCH_SERVICE",
    "search_endpoint": "AZURE_SEARCH_ENDPOINT",
    "ai_account": "AZURE_AI_SERVICES_ACCOUNT",
    "chat_deployment": "AZURE_OPENAI_CHAT_DEPLOYMENT",
    "embedding_deployment": "AZURE_OPENAI_EMBEDDING_DEPLOYMENT",
    "kb_name": "FOUNDRY_IQ_KB_NAME",
}
SETTINGS_DEFAULT = {
    "subscription_id": None,
    "tenant_id": None,
    "resource_group": None,
    "search_service": None,
    "search_endpoint": None,
    "ai_account": None,
    "chat_deployment": None,
    "embedding_deployment": None,
    "kb_name": "caldova-sales-knowledge",
}

# The iq-template deployment names and models, assumed only by --dry-run. A real run discovers them through ARM.
ASSUMED_CHAT = ("chat", "gpt-5.4-mini")
ASSUMED_EMBEDDING = ("embedding", "text-embedding-3-small")

EMBEDDING_DIMENSIONS = {"text-embedding-3-small": 1536, "text-embedding-3-large": 3072, "text-embedding-ada-002": 1536}
EMBEDDING_PREFERENCE = ("text-embedding-3-small", "text-embedding-3-large", "text-embedding-ada-002")
# Knowledge-base models that the 2026-08-01-preview API supports, most preferred first.
CHAT_PREFERENCE = (
    "gpt-5.4-mini", "gpt-5-mini", "gpt-5.4", "gpt-5.5", "gpt-5.4-nano", "gpt-5-nano", "gpt-5.2", "gpt-5.1", "gpt-5",
    "gpt-5.6-luna", "gpt-5.6-terra", "gpt-5.6-sol", "gpt-4.1-mini", "gpt-4.1", "gpt-4o-mini", "gpt-4o", "gpt-4.1-nano",
)
# Built-in roles whose data actions let an identity call the model deployments on an AI Services account.
MODEL_ACCESS_ROLES = {
    "a97b65f3-24c7-4388-baec-2e87135dc908": "Cognitive Services User",
    "5e0bd9bd-7b93-4f28-af87-19fc36ad61bd": "Cognitive Services OpenAI User",
    "a001fd3d-188f-4b5d-821b-7da978bf7442": "Cognitive Services OpenAI Contributor",
    "53ca6127-db72-4b80-b1b0-d745d6d5456d": "Azure AI User",
    "64702f94-c441-49e6-a78b-ef80e0188fee": "Azure AI Developer",
}

SEMANTIC_CONFIG = "caldova-semantic"
VECTOR_ALGORITHM = "caldova-hnsw"
VECTOR_PROFILE = "caldova-vector-profile"
VECTORIZER = "caldova-embedding"
VECTOR_FIELD = "content_vector"
SOURCE_DATA_FIELDS = ("title", "section", "source_file", "doc_type", "products", "content")

EMBED_BATCH = 16
UPLOAD_BATCH = 100
MIN_PREAMBLE_CHARS = 300  # a shorter preamble (the text before the first ##) joins the first section's chunk
MIN_SECTION_CHARS = 250  # a shorter section, such as a list of related documents, joins the previous chunk
MAX_CHUNK_CHARS = 3500  # a longer section is split at paragraph breaks
NAME_PATTERN = re.compile(r"^[a-z0-9][a-z0-9-]{0,126}[a-z0-9]$")

# Document type and product tags for each file. A file not listed here is still indexed, as a "Reference".
DOC_METADATA = {
    "product-caldenza.md": ("Product sheet", ("Caldenza",)),
    "product-ostravir.md": ("Product sheet", ("Ostravir",)),
    "product-onvexa-pipeline.md": ("Pipeline status", ("Onvexa",)),
    "battlecard-caldenza-vs-merrocept.md": ("Battlecard", ("Caldenza", "Merrocept")),
    "battlecard-ostravir-vs-tellavir.md": ("Battlecard", ("Ostravir", "Tellavir")),
    "objection-handling-guide.md": ("Objection-handling guide", ("Caldenza", "Ostravir")),
    "case-study-lamna-healthcare-vmi.md": ("Case study", ("Caldenza",)),
    "case-study-northwind-health-ostravir.md": ("Case study", ("Ostravir",)),
    "customer-interaction-policy.md": ("Policy", ()),
}

# The same text as the Summary for item T-07 in plugin/spec.md and content/foundry-iq/README.md.
KB_DESCRIPTION = (
    "Caldova's product and competitive knowledge: product sheets for Caldenza, Ostravir and Onvexa (in registration, "
    "not approved); battlecards for Caldenza vs Merrocept and Ostravir vs Tellavir; an objection-handling guide; two "
    "case studies (Lamna Healthcare VMI; Northwind Health Ostravir onboarding); and the customer-interaction policy. "
    "It has no account data, customer-specific prices or approval rules. Agents should use it for talking points and "
    "objection handling, never promote Onvexa, and never make medical claims."
)
SOURCE_DESCRIPTION = (
    "Caldova sales documents, one chunk per section: product sheets (Caldenza, Ostravir and the Onvexa pipeline), "
    "battlecards (Caldenza vs Merrocept, Ostravir vs Tellavir), the objection-handling guide, case studies (Lamna "
    "Healthcare, Northwind Health) and the customer-interaction policy."
)
INDEX_DESCRIPTION = SOURCE_DESCRIPTION + " Commercial content only: no clinical claims, account data or floor prices."
RETRIEVAL_INSTRUCTIONS = (
    "Search the Caldova sales documents: product sheets (Caldenza, Ostravir, the Onvexa pipeline), battlecards "
    "(Caldenza vs Merrocept, Ostravir vs Tellavir), the objection-handling guide, case studies (Lamna Healthcare, "
    "Northwind Health) and the customer-interaction policy. For an objection or a competing offer, retrieve the "
    "matching battlecard and the objection-handling guide together."
)
ANSWER_INSTRUCTIONS = (
    "Answer questions from Caldova's commercial teams using only the retrieved Caldova documents, and cite each "
    "document you use. Give commercial guidance only: never make clinical, efficacy, safety or dosing claims. Never "
    "state or estimate floor prices, and never share another customer's prices or terms. Don't disparage competitors "
    "or make unverified claims about them. Onvexa is not approved: never promote it, quote a price, or commit to "
    "dates or supply, and refer partner inquiries to Business Development under a confidentiality agreement. When a "
    "question involves price or contract terms, remind the user that account-specific agreements override general "
    "guidance. If the documents don't answer the question, say so."
)

# Demo personas who use the Caldova Sales plugin (curators and members) and so query the knowledge base themselves.
PERSONAS = (
    ("Cassandra Dunn", "VP, Commercial Sales", "plugin curator"),
    ("David Power", "Director, Sales Enablement & Training", "plugin curator"),
    ("Daniella Booker", "Director, Key Accounts", "hero persona; curator of the Annterra Pharma section"),
    ("Kian Lambert", "Senior Director, Field Sales", "curator of the Kristos Pharma and Sabyn sections"),
    ("Serena Ribeiro", "Manager, Commercial Operations", "top-level member; RevOps deep dive"),
    ("Charlotte Waltson", "Director, Pricing & Contracting", "curator of the Deal desk section"),
    ("Katri Ahokas", "Chief Financial Officer", "member of the Deal desk section"),
)


class Fail(Exception):
    """A user-facing error. main() prints it and exits with code 1."""


def log(message: str = "") -> None:
    print(message, flush=True)


def heading(title: str) -> None:
    log(f"\n== {title}")


def warn(message: str) -> None:
    log(f"WARNING: {message}")


def shorten(text: str, limit: int) -> str:
    flat = " ".join(str(text).split())
    return flat if len(flat) <= limit else f"{flat[:limit]}… (+{len(flat) - limit} chars)"


def default_endpoint(service: str) -> str:
    return f"https://{service}.search.windows.net"


def read_env_file(path: Path) -> dict[str, str]:
    """Read KEY=VALUE lines from a dotenv file; python-dotenv isn't in requirements.txt."""
    values: dict[str, str] = {}
    if not path.is_file():
        return values
    for raw in path.read_text(encoding="utf-8-sig").splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("export "):
            line = line[len("export "):].lstrip()
        key, separator, value = line.partition("=")
        if not separator:
            continue
        value = value.strip()
        if len(value) >= 2 and value[0] in "'\"" and value[-1] == value[0]:
            value = value[1:-1]
        else:
            value = value.split(" #", 1)[0].rstrip()
        values[key.strip()] = value
    return values


EPILOG = """\
examples:
  .venv/bin/python scripts/create_kb.py --dry-run         show every planned call and payload; runs nothing
  .venv/bin/python scripts/create_kb.py                   create or update the knowledge base
  .venv/bin/python scripts/create_kb.py --verify          test retrieval as the signed-in user
  .venv/bin/python scripts/create_kb.py --print-grants    print the persona role-assignment commands

access needed (Azure CLI sign-in, Caldova tenant):
  create, --auth key   Reader on the resource group; Contributor on the Search service, to read its admin key;
                       a role with model data access on the AI Services account (for example Azure AI User),
                       to compute embeddings
  create, --auth aad   as above, but Search Service Contributor and Search Index Data Contributor on the
                       Search service instead of its admin key
  --verify             Search Index Data Reader on the Search service (with --auth key: the admin key instead)

environment variables (flags win; then the environment; then .env):
  AZURE_SUBSCRIPTION_ID  AZURE_TENANT_ID  AZURE_SEARCH_RESOURCE_GROUP  AZURE_SEARCH_SERVICE  AZURE_SEARCH_ENDPOINT
  AZURE_AI_SERVICES_ACCOUNT  AZURE_OPENAI_CHAT_DEPLOYMENT  AZURE_OPENAI_EMBEDDING_DEPLOYMENT  FOUNDRY_IQ_KB_NAME
"""


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="create_kb.py",
        description=(
            "Create or update the Foundry IQ knowledge base caldova-sales-knowledge from content/foundry-iq/*.md: "
            "a self-populated search index (section chunks plus embeddings), a searchIndex knowledge source and the "
            "knowledge base. Every write is an idempotent PUT or upsert."
        ),
        epilog=EPILOG,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--verify", action="store_true",
                      help="run a read-only test retrieval instead of creating anything")
    mode.add_argument("--print-grants", action="store_true",
                      help="print, without running, the az role assignment commands that give the demo personas "
                           "Search Index Data Reader")
    parser.add_argument("--dry-run", action="store_true",
                        help="print every planned az command, HTTP call and payload, and execute nothing "
                             "(needs no network access and no az)")
    parser.add_argument("--question", default=DEFAULT_QUESTION,
                        help=f"question for --verify (default: {DEFAULT_QUESTION!r})")

    targets = parser.add_argument_group("Azure targets")
    targets.add_argument("--subscription-id", help="subscription of the resource group (default: az account show)")
    targets.add_argument("--tenant-id", help="Entra tenant for az tokens (default: the az default)")
    targets.add_argument("--resource-group", help="resource group of the search service (default: "
                                                  "AZURE_SEARCH_RESOURCE_GROUP)")
    targets.add_argument("--search-service", help="Azure AI Search service (default: AZURE_SEARCH_SERVICE)")
    targets.add_argument("--search-endpoint",
                         help="default: read from ARM when creating; https://<service>.search.windows.net "
                              "for --verify")
    targets.add_argument("--ai-account", help="AI Services account with the model deployments "
                                              "(default: AZURE_AI_SERVICES_ACCOUNT)")
    targets.add_argument("--chat-deployment",
                         help="deployment for query planning and answers (default: discovered; prefers 'chat')")
    targets.add_argument("--embedding-deployment",
                         help="deployment for embeddings (default: discovered; prefers 'embedding')")
    targets.add_argument("--env-file", type=Path, default=DEFAULT_ENV_FILE,
                         help="dotenv file to read (default: <project>/.env)")

    knowledge = parser.add_argument_group("Knowledge base")
    knowledge.add_argument("--kb-name", help=f"default: {SETTINGS_DEFAULT['kb_name']}")
    knowledge.add_argument("--index-name", help="default: <kb-name>-index")
    knowledge.add_argument("--source-name", help="default: <kb-name>-source")
    knowledge.add_argument("--output-mode", choices=("answerSynthesis", "extractiveData"), default="answerSynthesis",
                           help="answerSynthesis (default, as iq-template) returns a cited answer; extractiveData "
                                "returns the matching passages")
    knowledge.add_argument("--reasoning-effort", choices=("minimal", "low", "medium"), default="low",
                           help="retrieval reasoning effort (default: low, as iq-template). minimal runs no model "
                                "and needs --output-mode extractiveData. Pass the same value to --verify")
    knowledge.add_argument("--content-dir", type=Path, default=DEFAULT_CONTENT_DIR,
                           help="folder of Markdown documents; README.md isn't indexed (default: content/foundry-iq)")
    knowledge.add_argument("--skip-embeddings", action="store_true",
                           help="index without vectors (keyword plus semantic ranking only). Going back from "
                                "vectors to no vectors needs --recreate")
    knowledge.add_argument("--recreate", action="store_true",
                           help="delete this script's knowledge base, knowledge source and index first, for "
                                "schema changes that an update can't apply")

    auth = parser.add_argument_group("Authentication")
    auth.add_argument("--auth", choices=("key", "aad"),
                      help="Search authentication. key: the admin key from az search admin-key show (default when "
                           "creating). aad: your Entra token from az account get-access-token (default for --verify)")
    return parser


@dataclass
class Settings:
    mode: str  # create | verify | grants
    dry_run: bool
    question: str
    subscription_id: str | None
    tenant_id: str | None
    resource_group: str
    search_service: str
    search_endpoint: str | None
    ai_account: str
    chat_deployment: str | None
    embedding_deployment: str | None
    kb_name: str
    index_name: str
    source_name: str
    output_mode: str
    reasoning_effort: str
    content_dir: Path
    skip_embeddings: bool
    recreate: bool
    auth: str
    origins: dict[str, str] = field(default_factory=dict)


def resolve_settings(args: argparse.Namespace) -> Settings:
    if args.env_file != DEFAULT_ENV_FILE and not args.env_file.is_file():
        raise Fail(f"--env-file {args.env_file} doesn't exist.")
    dotenv = read_env_file(args.env_file)
    values: dict[str, str | None] = {}
    origins: dict[str, str] = {}
    for key, env_name in SETTINGS_ENV.items():
        flag = getattr(args, key)
        if flag:
            values[key], origins[key] = flag, "flag"
        elif os.environ.get(env_name):
            values[key], origins[key] = os.environ[env_name], f"${env_name}"
        elif dotenv.get(env_name):
            values[key], origins[key] = dotenv[env_name], f".env {env_name}"
        else:
            values[key], origins[key] = SETTINGS_DEFAULT[key], "default"

    missing = [f"{SETTINGS_ENV[key]} (--{key.replace('_', '-')})"
               for key in ("resource_group", "search_service", "ai_account") if not values[key]]
    if missing:
        raise Fail("Name your Azure targets: set " + ", ".join(missing) + " in .env (see .env.example) or pass "
                   "the flags.")
    mode = "verify" if args.verify else "grants" if args.print_grants else "create"
    kb_name = values["kb_name"]
    index_name = args.index_name or f"{kb_name}-index"
    source_name = args.source_name or f"{kb_name}-source"
    origins["index_name"] = "flag" if args.index_name else "from the knowledge base name"
    origins["source_name"] = "flag" if args.source_name else "from the knowledge base name"
    for label, name in (("knowledge base", kb_name), ("index", index_name), ("knowledge source", source_name)):
        if not NAME_PATTERN.match(name or "") or "--" in name:
            raise Fail(f"Invalid {label} name {name!r}: use 2-128 lowercase letters, digits and single dashes.")
    if args.reasoning_effort == "minimal" and args.output_mode == "answerSynthesis":
        raise Fail("Minimal reasoning effort runs no model, so it can't synthesize answers. "
                   "Add --output-mode extractiveData.")
    endpoint = values["search_endpoint"]
    if endpoint:
        endpoint = endpoint.rstrip("/")
        if not endpoint.startswith("https://"):
            raise Fail(f"The Search endpoint must be an https:// URL, not {endpoint!r}.")

    return Settings(
        mode=mode,
        dry_run=args.dry_run,
        question=args.question,
        subscription_id=values["subscription_id"],
        tenant_id=values["tenant_id"],
        resource_group=values["resource_group"],
        search_service=values["search_service"],
        search_endpoint=endpoint,
        ai_account=values["ai_account"],
        chat_deployment=values["chat_deployment"],
        embedding_deployment=values["embedding_deployment"],
        kb_name=kb_name,
        index_name=index_name,
        source_name=source_name,
        output_mode=args.output_mode,
        reasoning_effort=args.reasoning_effort,
        content_dir=args.content_dir,
        skip_embeddings=args.skip_embeddings,
        recreate=args.recreate,
        auth=args.auth or ("aad" if mode == "verify" else "key"),
        origins=origins,
    )


# ---------------------------------------------------------------------------------------------------------------------
# Markdown -> chunks
# ---------------------------------------------------------------------------------------------------------------------

H1_RE = re.compile(r"^#\s+(.+?)\s*$")
H2_RE = re.compile(r"^##\s+(.+?)\s*$")
FENCE_RE = re.compile(r"^\s*(```|~~~)")


@dataclass
class Chunk:
    key: str
    source_file: str
    title: str
    section: str
    content: str
    chunk_index: int
    doc_type: str
    products: list[str]

    def embedding_input(self) -> str:
        return f"{self.title}\n\n{self.content}"

    def document(self, vector: list[float] | str | None = None) -> dict:
        doc = {
            "@search.action": "upload",
            "id": self.key,
            "title": self.title,
            "section": self.section,
            "content": self.content,
            "source_file": self.source_file,
            "doc_type": self.doc_type,
            "products": self.products,
            "chunk_index": self.chunk_index,
        }
        if vector is not None:
            doc[VECTOR_FIELD] = vector
        return doc


def split_sections(text: str) -> tuple[str | None, list[tuple[str | None, str]]]:
    """Return the H1 title and (H2 heading, text) pairs. The first pair (heading None) is the preamble."""
    title = None
    sections: list[tuple[str | None, list[str]]] = [(None, [])]
    in_fence = False
    for line in text.splitlines():
        if FENCE_RE.match(line):
            in_fence = not in_fence
        elif not in_fence:
            h1 = H1_RE.match(line) if title is None else None
            if h1:
                title = h1.group(1)
                continue
            h2 = H2_RE.match(line)
            if h2:
                sections.append((h2.group(1), [line]))
                continue
        sections[-1][1].append(line)
    return title, [(name, "\n".join(lines).strip()) for name, lines in sections]


def split_long(section: str, content: str) -> list[tuple[str, str]]:
    if len(content) <= MAX_CHUNK_CHARS:
        return [(section, content)]
    parts: list[str] = []
    current = ""
    for paragraph in re.split(r"\n\s*\n", content):
        candidate = f"{current}\n\n{paragraph}" if current else paragraph
        if current and len(candidate) > MAX_CHUNK_CHARS:
            parts.append(current)
            current = paragraph
        else:
            current = candidate
    if current:
        parts.append(current)
    continued = f"{section} (continued)"
    return [(section, parts[0])] + [(continued, f"## {continued}\n\n{part}") for part in parts[1:]]


def chunk_document(path: Path) -> list[Chunk]:
    title, sections = split_sections(path.read_text(encoding="utf-8"))
    title = title or path.stem.replace("-", " ").capitalize()
    preamble = sections[0][1]
    body = [(name, text) for name, text in sections[1:] if text]
    if preamble:
        if body and len(preamble) < MIN_PREAMBLE_CHARS:
            first_name, first_text = body[0]
            body[0] = (first_name, f"{preamble}\n\n{first_text}")
        else:
            body.insert(0, ("Overview", preamble))
    merged: list[tuple[str, str]] = []
    for name, text in body:
        if merged and len(text) < MIN_SECTION_CHARS:
            previous_name, previous_text = merged[-1]
            merged[-1] = (f"{previous_name}; {name}", f"{previous_text}\n\n{text}")
        else:
            merged.append((name, text))
    pieces = [piece for name, text in merged for piece in split_long(name, text)]
    doc_type, products = DOC_METADATA.get(path.name, ("Reference", ()))
    slug = re.sub(r"[^a-z0-9_-]+", "-", path.stem.lower()).strip("-") or "document"
    return [
        Chunk(key=f"{slug}--{index:02d}", source_file=path.name, title=title, section=name, content=text,
              chunk_index=index, doc_type=doc_type, products=list(products))
        for index, (name, text) in enumerate(pieces)
    ]


def load_chunks(content_dir: Path) -> tuple[list[Path], list[Chunk]]:
    if not content_dir.is_dir():
        raise Fail(f"Content folder not found: {content_dir}")
    files = sorted(path for path in content_dir.glob("*.md") if path.name.lower() != "readme.md")
    if not files:
        raise Fail(f"No Markdown documents in {content_dir}.")
    for name in sorted(set(DOC_METADATA) - {path.name for path in files}):
        warn(f"Expected document missing from {content_dir.name}/: {name}")
    chunks = [chunk for path in files for chunk in chunk_document(path)]
    if len({chunk.key for chunk in chunks}) != len(chunks):
        raise Fail("Two documents produce the same chunk keys; rename one of the files.")
    return files, chunks


# ---------------------------------------------------------------------------------------------------------------------
# Payloads (shapes follow iq-template/infra/knowledge.tf and the Search 2026-08-01-preview contract)
# ---------------------------------------------------------------------------------------------------------------------

@dataclass
class Models:
    resource_uri: str
    chat_deployment: str
    chat_model: str
    embedding_deployment: str | None
    embedding_model: str | None
    embedding_dimensions: int


def index_definition(s: Settings, models: Models) -> dict:
    text = {"type": "Edm.String", "searchable": True, "retrievable": True, "filterable": False, "sortable": False,
            "facetable": False, "analyzer": "en.microsoft"}
    fields = [
        {"name": "id", "type": "Edm.String", "key": True, "searchable": False, "retrievable": True,
         "filterable": True, "sortable": True, "facetable": False},
        {"name": "title", **text},
        {"name": "section", **text},
        {"name": "content", **text},
        {"name": "source_file", "type": "Edm.String", "searchable": False, "retrievable": True, "filterable": True,
         "sortable": True, "facetable": True},
        {"name": "doc_type", "type": "Edm.String", "searchable": True, "retrievable": True, "filterable": True,
         "sortable": False, "facetable": True},
        {"name": "products", "type": "Collection(Edm.String)", "searchable": True, "retrievable": True,
         "filterable": True, "sortable": False, "facetable": True},
        {"name": "chunk_index", "type": "Edm.Int32", "searchable": False, "retrievable": True, "filterable": True,
         "sortable": True, "facetable": False},
    ]
    definition = {
        "name": s.index_name,
        "description": INDEX_DESCRIPTION,
        "fields": fields,
        "semantic": {
            "defaultConfiguration": SEMANTIC_CONFIG,
            "configurations": [{
                "name": SEMANTIC_CONFIG,
                "prioritizedFields": {
                    "titleField": {"fieldName": "title"},
                    "prioritizedContentFields": [{"fieldName": "content"}],
                    "prioritizedKeywordsFields": [{"fieldName": "section"}, {"fieldName": "doc_type"},
                                                  {"fieldName": "products"}],
                },
            }],
        },
    }
    if not s.skip_embeddings:
        fields.append({"name": VECTOR_FIELD, "type": "Collection(Edm.Single)", "searchable": True,
                       "retrievable": False, "stored": False, "dimensions": models.embedding_dimensions,
                       "vectorSearchProfile": VECTOR_PROFILE})
        definition["vectorSearch"] = {
            "algorithms": [{"name": VECTOR_ALGORITHM, "kind": "hnsw",
                            "hnswParameters": {"metric": "cosine", "m": 4, "efConstruction": 400, "efSearch": 500}}],
            "profiles": [{"name": VECTOR_PROFILE, "algorithm": VECTOR_ALGORITHM, "vectorizer": VECTORIZER}],
            # No apiKey or authIdentity: Search calls the deployment with its system-assigned identity.
            "vectorizers": [{"name": VECTORIZER, "kind": "azureOpenAI", "azureOpenAIParameters": {
                "resourceUri": models.resource_uri,
                "deploymentId": models.embedding_deployment,
                "modelName": models.embedding_model,
            }}],
        }
    return definition


def knowledge_source_definition(s: Settings) -> dict:
    return {
        "name": s.source_name,
        "kind": "searchIndex",
        "description": SOURCE_DESCRIPTION,
        "searchIndexParameters": {
            "searchIndexName": s.index_name,
            "semanticConfigurationName": SEMANTIC_CONFIG,
            "sourceDataFields": [{"name": name} for name in SOURCE_DATA_FIELDS],
        },
    }


def knowledge_base_definition(s: Settings, models: Models) -> dict:
    body: dict = {"name": s.kb_name, "description": KB_DESCRIPTION, "outputMode": s.output_mode}
    if s.output_mode == "answerSynthesis":
        body["answerInstructions"] = ANSWER_INSTRUCTIONS
    if s.reasoning_effort != "minimal":
        body["retrievalInstructions"] = RETRIEVAL_INSTRUCTIONS
    body["knowledgeSources"] = [{"name": s.source_name}]
    body["models"] = [{"kind": "azureOpenAI", "azureOpenAIParameters": {
        "resourceUri": models.resource_uri,
        "deploymentId": models.chat_deployment,
        "modelName": models.chat_model,
    }}]
    body["retrievalReasoningEffort"] = {"kind": s.reasoning_effort}
    return body


def retrieve_body(s: Settings) -> dict:
    params = [{"kind": "searchIndex", "knowledgeSourceName": s.source_name,
               "includeReferences": True, "includeReferenceSourceData": True}]
    if s.reasoning_effort == "minimal":
        # Minimal effort takes semantic intents and rejects messages.
        return {"intents": [{"type": "semantic", "search": s.question}], "knowledgeSourceParams": params}
    return {"messages": [{"role": "user", "content": [{"type": "text", "text": s.question}]}],
            "knowledgeSourceParams": params}


# ---------------------------------------------------------------------------------------------------------------------
# Runtime: az, tokens and HTTP. In --dry-run every call is printed instead of executed.
# ---------------------------------------------------------------------------------------------------------------------

RETRY_STATUS = {408, 429, 500, 502, 503, 504}
MAX_ATTEMPTS = 6


def show_plan(action: str, detail: str | None = None, body: object = None) -> None:
    log(f"[plan] {action}")
    if detail:
        log(f"       {detail}")
    if body is not None:
        text = body if isinstance(body, str) else json.dumps(body, indent=2, ensure_ascii=False)
        log(textwrap.indent(text, "       "))


def retry_delay(response: requests.Response, attempt: int) -> float:
    for name in ("retry-after-ms", "x-ms-retry-after-ms"):
        value = response.headers.get(name)
        if value:
            try:
                return min(float(value) / 1000, 60.0)
            except ValueError:
                pass
    value = response.headers.get("Retry-After")
    if value:
        try:
            return min(float(value), 60.0)
        except ValueError:
            pass
    return float(min(2 ** attempt, 30))


def describe_error(response: requests.Response) -> str:
    message = ""
    try:
        data = response.json()
    except ValueError:
        data = None
    if isinstance(data, dict) and isinstance(data.get("error"), dict):
        error = data["error"]
        message = " ".join(str(part) for part in (error.get("code"), error.get("message")) if part)
    if not message:
        message = shorten(response.text or "", 600)
    request_id = response.headers.get("request-id") or response.headers.get("x-ms-request-id")
    return f"{message} (request-id {request_id})" if request_id else message


class Runtime:
    def __init__(self, s: Settings):
        self.s = s
        self.session = requests.Session()
        self.subscription_id = s.subscription_id
        self.search_endpoint = s.search_endpoint
        self._tokens: dict[str, str] = {}
        self._admin_key: str | None = None

    # --- Azure CLI ---------------------------------------------------------------------------------------------------

    def az(self, args: list[str], label: str) -> str:
        if self.s.dry_run:
            raise AssertionError("az must never run in --dry-run")
        executable = shutil.which("az")
        if not executable:
            raise Fail("The Azure CLI (az) isn't on PATH. Install it, run az login, then rerun.")
        try:
            result = subprocess.run([executable, *args], capture_output=True, text=True, timeout=180, check=False)
        except subprocess.TimeoutExpired:
            raise Fail(f"{label}: az didn't finish within 180 seconds.") from None
        if result.returncode != 0:
            lines = [line.strip() for line in (result.stderr or "").splitlines() if line.strip()]
            detail = " ".join(lines[-3:]) or f"exit code {result.returncode}"
            raise Fail(f"{label} failed: {detail}\n"
                       "Sign in with az login as a user in the Caldova tenant, then rerun.")
        value = result.stdout.strip()
        if not value:
            raise Fail(f"{label}: az returned nothing.")
        return value

    def token_selector(self) -> list[str]:
        if self.s.tenant_id:
            return ["--tenant", self.s.tenant_id]
        # A persona running --verify may have no access to the subscription, so only create mode selects by it.
        if self.s.mode == "create" and self.subscription_id:
            return ["--subscription", self.subscription_id]
        return []

    def token_command(self, resource: str) -> list[str]:
        return ["account", "get-access-token", "--resource", resource, *self.token_selector(),
                "--query", "accessToken", "--output", "tsv"]

    def token(self, resource: str) -> str:
        if resource not in self._tokens:
            self._tokens[resource] = self.az(self.token_command(resource), f"Getting a token for {resource}")
        return self._tokens[resource]

    def subscription(self) -> str:
        if not self.subscription_id:
            command = ["account", "show", "--query", "id", "--output", "tsv"]
            if self.s.dry_run:
                show_plan("az " + " ".join(command),
                          "reads the subscription for ARM calls (set AZURE_SUBSCRIPTION_ID to skip it)")
                self.subscription_id = "<subscription-id>"
            else:
                self.subscription_id = self.az(command, "Reading the current subscription")
        return self.subscription_id

    def search_resource_id(self) -> str:
        return (f"/subscriptions/{self.subscription()}/resourceGroups/{self.s.resource_group}"
                f"/providers/Microsoft.Search/searchServices/{self.s.search_service}")

    def admin_key_command(self) -> list[str]:
        return ["search", "admin-key", "show", "--service-name", self.s.search_service,
                "--resource-group", self.s.resource_group, "--subscription", self.subscription(),
                "--query", "primaryKey", "--output", "tsv"]

    def admin_key(self) -> str:
        if self._admin_key is None:
            try:
                self._admin_key = self.az(self.admin_key_command(), "Reading the Search admin key")
            except Fail as error:
                warn(f"{error}\nTrying the ARM listAdminKeys action instead.")
                url = f"{ARM}{self.search_resource_id()}/listAdminKeys?api-version={SEARCH_MGMT_API}"
                response = self.request("POST", url, auth="arm", label="Reading the Search admin key through ARM",
                                        ok=(200,))
                key = (response.json() or {}).get("primaryKey") if response is not None else None
                if not key:
                    raise Fail("ARM returned no admin key for the Search service.") from None
                self._admin_key = key
        return self._admin_key

    def prepare_search_auth(self) -> None:
        """Get the Search credential before any write, so that a sign-in problem changes nothing."""
        if self.s.dry_run:
            if self.s.auth == "key":
                show_plan("az " + " ".join(self.admin_key_command()),
                          "the admin key stays in memory and is never printed or saved "
                          "(fallback: POST <search resource>/listAdminKeys through ARM)")
            else:
                show_plan("az " + " ".join(self.token_command(SEARCH_AUDIENCE)),
                          "your Entra token for Search, kept in memory")
            return
        self.search_headers()
        log("[ok] admin key read; it isn't printed or saved" if self.s.auth == "key" else "[ok] Search token acquired")

    def search_headers(self) -> dict[str, str]:
        if self.s.auth == "aad":
            return {"Authorization": f"Bearer {self.token(SEARCH_AUDIENCE)}"}
        return {"api-key": self.admin_key()}

    def auth_headers(self, auth: str) -> dict[str, str]:
        if auth == "arm":
            return {"Authorization": f"Bearer {self.token(ARM)}"}
        if auth == "openai":
            return {"Authorization": f"Bearer {self.token(COGNITIVE_AUDIENCE)}"}
        if auth == "search":
            return self.search_headers()
        raise ValueError(f"unknown auth {auth!r}")

    def auth_note(self, auth: str) -> str:
        if auth == "search" and self.s.auth == "key":
            return "header api-key: <admin key from az search admin-key show; never printed>"
        resource = {"arm": ARM, "openai": COGNITIVE_AUDIENCE, "search": SEARCH_AUDIENCE}[auth]
        return f"header Authorization: Bearer <token from: az {' '.join(self.token_command(resource))}>"

    # --- HTTP --------------------------------------------------------------------------------------------------------

    def request(self, method: str, url: str, *, auth: str, label: str, body: object = None, display: object = None,
                ok: tuple[int, ...] = (200, 201, 204), allow: tuple[int, ...] = (),
                denied_hint: str | None = None) -> requests.Response | None:
        """Send one call, retrying throttling and transient errors. In --dry-run, print it and return None."""
        if self.s.dry_run:
            show_plan(f"{method} {url}", self.auth_note(auth), display if display is not None else body)
            return None
        headers = {"Content-Type": "application/json", **self.auth_headers(auth)}
        for attempt in range(1, MAX_ATTEMPTS + 1):
            try:
                response = self.session.request(method, url, headers=headers, json=body, timeout=(15, 180))
            except requests.RequestException as error:
                if attempt == MAX_ATTEMPTS:
                    raise Fail(f"{label}: {type(error).__name__} calling {url.split('?')[0]}") from None
                time.sleep(min(2 ** attempt, 30))
                continue
            if response.status_code in RETRY_STATUS and attempt < MAX_ATTEMPTS:
                delay = retry_delay(response, attempt)
                log(f"       {label}: HTTP {response.status_code}; retrying in {delay:.0f}s")
                time.sleep(delay)
                continue
            if response.status_code in ok or response.status_code in allow:
                return response
            hint = f"\n{denied_hint}" if denied_hint and response.status_code in (401, 403) else ""
            raise Fail(f"{label}: HTTP {response.status_code} {describe_error(response)}{hint}")
        raise Fail(f"{label}: no usable response after {MAX_ATTEMPTS} attempts.")

    def search_url(self, path: str) -> str:
        return f"{self.search_endpoint}{path}?api-version={SEARCH_API}"

    def search_denied_hint(self) -> str:
        if self.s.auth == "key":
            return "The admin key was refused. Check that key-based (local) authentication is enabled on the service."
        if self.s.mode == "verify":
            return ("Your account needs Search Index Data Reader on the Search service (see --print-grants). Role "
                    "changes can take up to 10 minutes to apply. If az is signed in to several tenants, pass "
                    "--tenant-id.")
        return ("With --auth aad, your account needs Search Service Contributor and Search Index Data Contributor "
                "on the Search service. Or rerun with --auth key.")


# ---------------------------------------------------------------------------------------------------------------------
# Create or update
# ---------------------------------------------------------------------------------------------------------------------

def pick_deployment(deployments: list[dict], requested: str | None, preferred_name: str, ranking: tuple[str, ...],
                    kind: str) -> tuple[str, str]:
    usable = []
    for deployment in deployments:
        props = deployment.get("properties") or {}
        model = ((props.get("model") or {}).get("name") or "").lower()
        if deployment.get("name") and props.get("provisioningState", "Succeeded") == "Succeeded":
            usable.append((deployment["name"], model))
    if requested:
        for name, model in usable:
            if name == requested:
                return name, model
        found = ", ".join(f"{name} ({model})" for name, model in usable) or "none"
        raise Fail(f"No ready deployment named {requested!r} on the AI Services account. Found: {found}.")
    candidates = [(name, model) for name, model in usable if model in ranking]
    if not candidates:
        found = ", ".join(f"{name} ({model})" for name, model in usable) or "none"
        raise Fail(f"No {kind} deployment with a supported model on the AI Services account (found: {found}). "
                   f"Deploy one, or pass --{kind}-deployment.")
    for name, model in candidates:
        if name == preferred_name:
            return name, model
    return min(candidates, key=lambda candidate: ranking.index(candidate[1]))


def describe_models(rt: Runtime, models: Models, assumed: bool) -> None:
    tag = "  (assumed)" if assumed else ""
    log(f"       search endpoint    {rt.search_endpoint}{tag}")
    log(f"       model endpoint     {models.resource_uri}{tag}")
    log(f"       chat deployment    {models.chat_deployment} ({models.chat_model}){tag}")
    if rt.s.skip_embeddings:
        log("       embedding          skipped (--skip-embeddings)")
    else:
        log(f"       embedding          {models.embedding_deployment} ({models.embedding_model}, "
            f"{models.embedding_dimensions} dimensions){tag}")


def check_identity_access(rt: Runtime, account_id: str, principal: str) -> None:
    """Warn if the Search identity can't call the models; the vectorizer and the knowledge base depend on it."""
    query = urllib.parse.quote(f"principalId eq '{principal}'")
    url = (f"{ARM}{account_id}/providers/Microsoft.Authorization/roleAssignments"
           f"?api-version={AUTHORIZATION_API}&$filter={query}")
    response = rt.request("GET", url, auth="arm", ok=(200,), allow=(403,),
                          label="Checking the Search identity's roles on the AI Services account")
    if response is None:
        return
    if response.status_code == 403:
        warn("You can't read role assignments, so the Search identity's access to the models isn't confirmed.")
        return
    role_ids = {str((item.get("properties") or {}).get("roleDefinitionId", "")).rsplit("/", 1)[-1].lower()
                for item in response.json().get("value") or []}
    granted = sorted({MODEL_ACCESS_ROLES[role] for role in role_ids if role in MODEL_ACCESS_ROLES})
    if granted:
        log(f"[ok] the Search identity can call the models ({', '.join(granted)})")
    else:
        warn("The Search identity has no model-access role on the AI Services account, so vector queries and the "
             "knowledge base's model calls will fail. An Owner can grant it:\n"
             f'  az role assignment create --role "Cognitive Services OpenAI User" --assignee-object-id {principal} '
             f"--assignee-principal-type ServicePrincipal --scope {account_id}")


def discover(rt: Runtime) -> Models:
    s = rt.s
    heading("Discover the Search service and the model deployments (ARM)")
    group = f"/subscriptions/{rt.subscription()}/resourceGroups/{s.resource_group}"
    account_id = f"{group}/providers/Microsoft.CognitiveServices/accounts/{s.ai_account}"
    hint = f"Your account needs at least Reader on the resource group {s.resource_group}."
    service = rt.request("GET", f"{ARM}{rt.search_resource_id()}?api-version={SEARCH_MGMT_API}", auth="arm",
                         ok=(200,), label="Reading the Search service", denied_hint=hint)
    account = rt.request("GET", f"{ARM}{account_id}?api-version={COGNITIVE_MGMT_API}", auth="arm",
                         ok=(200,), label="Reading the AI Services account", denied_hint=hint)
    deployments = rt.request("GET", f"{ARM}{account_id}/deployments?api-version={COGNITIVE_MGMT_API}", auth="arm",
                             ok=(200,), label="Listing the model deployments", denied_hint=hint)

    if s.dry_run:
        check_identity_access(rt, account_id, "<search-identity-principal-id>")
        rt.search_endpoint = rt.search_endpoint or default_endpoint(s.search_service)
        embedding = None if s.skip_embeddings else ASSUMED_EMBEDDING
        models = Models(
            resource_uri=f"https://{s.ai_account}.openai.azure.com",
            chat_deployment=s.chat_deployment or ASSUMED_CHAT[0],
            chat_model=ASSUMED_CHAT[1],
            embedding_deployment=None if embedding is None else (s.embedding_deployment or embedding[0]),
            embedding_model=None if embedding is None else embedding[1],
            embedding_dimensions=0 if embedding is None else EMBEDDING_DIMENSIONS[embedding[1]],
        )
        log("       Dry run: these iq-template values are assumed; a real run reads them from the responses above.")
        describe_models(rt, models, assumed=True)
        return models

    service_body = service.json()
    props = service_body.get("properties") or {}
    arm_endpoint = (props.get("endpoint") or "").rstrip("/") or default_endpoint(s.search_service)
    if rt.search_endpoint and rt.search_endpoint != arm_endpoint:
        warn(f"Using the configured Search endpoint {rt.search_endpoint}; ARM reports {arm_endpoint}.")
    rt.search_endpoint = rt.search_endpoint or arm_endpoint
    log(f"[ok] Search service {s.search_service}: {(service_body.get('sku') or {}).get('name')} tier, "
        f"{service_body.get('location')}; semantic ranker {props.get('semanticSearch')}, "
        f"knowledge retrieval {props.get('knowledgeRetrieval')}")
    if props.get("semanticSearch") == "disabled":
        warn("The semantic ranker is disabled on the Search service, and agentic retrieval needs it.")
    if s.auth == "key" and props.get("disableLocalAuth"):
        raise Fail("Key-based authentication is disabled on the Search service. Rerun with --auth aad.")
    principal = (service_body.get("identity") or {}).get("principalId")
    if not principal:
        warn("The Search service has no system-assigned identity. The index vectorizer and the knowledge base call "
             "the model deployments with it, so retrieval will fail until it's enabled.")

    account_props = account.json().get("properties") or {}
    resource_uri = ((account_props.get("endpoints") or {}).get("OpenAI Language Model Instance API") or "").rstrip("/")
    if not resource_uri:
        resource_uri = f"https://{account_props.get('customSubDomainName') or s.ai_account}.openai.azure.com"
    items = deployments.json().get("value") or []
    chat_deployment, chat_model = pick_deployment(items, s.chat_deployment, ASSUMED_CHAT[0], CHAT_PREFERENCE, "chat")
    if chat_model not in CHAT_PREFERENCE:
        warn(f"{chat_model!r} isn't on the {SEARCH_API} list of knowledge-base models, so Search may reject it.")
    embedding_deployment = embedding_model = None
    dimensions = 0
    if not s.skip_embeddings:
        embedding_deployment, embedding_model = pick_deployment(
            items, s.embedding_deployment, ASSUMED_EMBEDDING[0], EMBEDDING_PREFERENCE, "embedding")
        if embedding_model not in EMBEDDING_DIMENSIONS:
            raise Fail(f"Deployment {embedding_deployment!r} runs {embedding_model!r}, but the Search vectorizer "
                       f"supports {', '.join(EMBEDDING_PREFERENCE)}. Pick another deployment or use --skip-embeddings.")
        dimensions = EMBEDDING_DIMENSIONS[embedding_model]
    models = Models(resource_uri, chat_deployment, chat_model, embedding_deployment, embedding_model, dimensions)
    describe_models(rt, models, assumed=False)
    if principal:
        check_identity_access(rt, account_id, principal)
    return models


def embed(rt: Runtime, models: Models, chunks: list[Chunk]) -> dict[str, list[float]]:
    heading(f"Embed {len(chunks)} chunks with the deployment {models.embedding_deployment}")
    url = (f"{models.resource_uri}/openai/deployments/{models.embedding_deployment}/embeddings"
           f"?api-version={OPENAI_DATA_API}")
    hint = (f"Your account needs a role with model data access on {rt.s.ai_account}, such as Azure AI User or "
            "Cognitive Services OpenAI User. Or rerun with --skip-embeddings.")
    vectors: dict[str, list[float]] = {}
    for start in range(0, len(chunks), EMBED_BATCH):
        batch = chunks[start:start + EMBED_BATCH]
        body = {"input": [chunk.embedding_input() for chunk in batch]}
        display = {"input": [f"<{chunk.key}: title and section text, {len(chunk.embedding_input())} chars>"
                             for chunk in batch]}
        response = rt.request("POST", url, auth="openai", body=body, display=display, ok=(200,),
                              label=f"Embedding chunks {start + 1}-{start + len(batch)}", denied_hint=hint)
        if response is None:
            continue
        data = sorted(response.json().get("data") or [], key=lambda item: item.get("index", 0))
        if len(data) != len(batch):
            raise Fail(f"The embedding deployment returned {len(data)} vectors for {len(batch)} inputs.")
        for chunk, item in zip(batch, data):
            vector = item.get("embedding") or []
            if len(vector) != models.embedding_dimensions:
                raise Fail(f"Expected {models.embedding_dimensions}-dimension vectors from {models.embedding_model}, "
                           f"got {len(vector)}.")
            vectors[chunk.key] = vector
    if not rt.s.dry_run:
        log(f"[ok] {len(vectors)} vectors, {models.embedding_dimensions} dimensions each")
    return vectors


def delete_objects(rt: Runtime) -> None:
    s = rt.s
    heading("Delete this script's knowledge base, knowledge source and index (--recreate)")
    # Search refuses to delete a knowledge source that a knowledge base still references, hence this order.
    for path, label in ((f"/knowledgebases/{s.kb_name}", f"knowledge base {s.kb_name}"),
                        (f"/knowledgesources/{s.source_name}", f"knowledge source {s.source_name}"),
                        (f"/indexes/{s.index_name}", f"index {s.index_name}")):
        response = rt.request("DELETE", rt.search_url(path), auth="search", ok=(200, 204), allow=(404,),
                              label=f"Deleting the {label}", denied_hint=rt.search_denied_hint())
        if response is not None:
            log(f"[ok] {label}: {'not found' if response.status_code == 404 else 'deleted'}")


def put_object(rt: Runtime, path: str, body: dict, label: str) -> None:
    response = rt.request("PUT", rt.search_url(path), auth="search", body=body, ok=(200, 201, 204),
                          label=f"Writing the {label}", denied_hint=rt.search_denied_hint())
    if response is not None:
        log(f"[ok] {label} {'created' if response.status_code == 201 else 'updated'} (HTTP {response.status_code})")


def upload_documents(rt: Runtime, models: Models, chunks: list[Chunk], vectors: dict[str, list[float]]) -> None:
    s = rt.s
    url = rt.search_url(f"/indexes/{s.index_name}/docs/index")
    placeholder = None if s.skip_embeddings else (
        f"<{models.embedding_dimensions} floats from {models.embedding_deployment}>")
    for start in range(0, len(chunks), UPLOAD_BATCH):
        batch = chunks[start:start + UPLOAD_BATCH]
        label = f"Uploading chunks {start + 1}-{start + len(batch)}"
        if s.dry_run:
            rows = []
            for chunk in batch:
                doc = chunk.document(placeholder)
                doc["content"] = shorten(doc["content"], 110)
                rows.append("  " + json.dumps(doc, ensure_ascii=False))
            display = ('{"value": [\n' + ",\n".join(rows) + "\n]}\n"
                       "(content is shortened here; the real payload carries each chunk's full text)")
            rt.request("POST", url, auth="search", display=display, label=label)
            continue
        body = {"value": [chunk.document(vectors.get(chunk.key)) for chunk in batch]}
        response = rt.request("POST", url, auth="search", body=body, ok=(200, 207), label=label,
                              denied_hint=rt.search_denied_hint())
        failed = [item for item in response.json().get("value") or [] if not item.get("status")]
        if failed:
            details = "; ".join(f"{item.get('key')}: {item.get('errorMessage')}" for item in failed[:5])
            raise Fail(f"{len(failed)} chunk(s) failed to index: {details}")
    if not s.dry_run:
        log(f"[ok] {len(chunks)} chunks uploaded (the upload action inserts or replaces)")


def remove_stale_chunks(rt: Runtime, chunks: list[Chunk]) -> None:
    s = rt.s
    query = {"search": "*", "select": "id", "top": 1000, "count": True}
    response = rt.request("POST", rt.search_url(f"/indexes/{s.index_name}/docs/search"), auth="search", body=query,
                          ok=(200,), label="Listing the indexed chunk keys", denied_hint=rt.search_denied_hint())
    if response is None:
        log("       then, only for keys that no longer exist locally: POST .../docs/index with "
            '{"value": [{"@search.action": "delete", "id": "<key>"}]}')
        return
    result = response.json()
    if (result.get("@odata.count") or 0) > 1000:
        warn("The index holds more than 1,000 chunks; only the first 1,000 were checked for stale keys.")
    current = {chunk.key for chunk in chunks}
    stale = sorted(key for key in (item.get("id") for item in result.get("value") or []) if key and key not in current)
    if not stale:
        log("[ok] no stale chunks")
        return
    rt.request("POST", rt.search_url(f"/indexes/{s.index_name}/docs/index"), auth="search", ok=(200, 207),
               body={"value": [{"@search.action": "delete", "id": key} for key in stale]},
               label="Deleting stale chunks", denied_hint=rt.search_denied_hint())
    log(f"[ok] deleted {len(stale)} stale chunk(s): {', '.join(stale)}")


def wait_for_count(rt: Runtime, expected: int) -> None:
    url = rt.search_url(f"/indexes/{rt.s.index_name}/docs/$count")
    if rt.s.dry_run:
        rt.request("GET", url, auth="search", label="Counting the indexed chunks")
        log(f"       repeated every 2 s, for up to 60 s, until the count is {expected}")
        return
    deadline = time.monotonic() + 60
    while True:
        response = rt.request("GET", url, auth="search", ok=(200,), label="Counting the indexed chunks",
                              denied_hint=rt.search_denied_hint())
        try:
            count = int(response.text.strip().lstrip("\ufeff"))
        except ValueError:
            warn(f"Unexpected document-count response: {shorten(response.text, 80)}")
            return
        if count == expected:
            log(f"[ok] {count} chunks searchable")
            return
        if time.monotonic() > deadline:
            warn(f"The index reports {count} chunks, not {expected}. Indexing can lag; check again shortly.")
            return
        time.sleep(2)


def banner(s: Settings) -> None:
    log(f"{'Verify' if s.mode == 'verify' else 'Create or update'} the Foundry IQ knowledge base {s.kb_name}")
    if s.dry_run:
        log("DRY RUN: every planned az command, HTTP call and payload is printed, and nothing is executed. "
            "Values marked (assumed) come from ARM in a real run.")
    o = s.origins
    rows = [
        ("subscription", s.subscription_id or "(az account show)", o.get("subscription_id")),
        ("tenant", s.tenant_id or "(az default)", o.get("tenant_id")),
        ("resource group", s.resource_group, o.get("resource_group")),
        ("search service", s.search_service, o.get("search_service")),
        ("search endpoint", s.search_endpoint or ("(from ARM)" if s.mode == "create"
                                                  else default_endpoint(s.search_service)), o.get("search_endpoint")),
    ]
    if s.mode == "create":
        rows += [
            ("AI Services account", s.ai_account, o.get("ai_account")),
            ("chat deployment", s.chat_deployment or "(discover)", o.get("chat_deployment")),
            ("embedding deployment", "(skipped)" if s.skip_embeddings else s.embedding_deployment or "(discover)",
             o.get("embedding_deployment")),
        ]
    rows += [
        ("knowledge base", s.kb_name, o.get("kb_name")),
        ("knowledge source", s.source_name, o.get("source_name")),
        ("index", s.index_name, o.get("index_name")),
        ("output / effort", f"{s.output_mode} / {s.reasoning_effort}", None),
        ("Search auth", "admin key" if s.auth == "key" else "Entra token (aad)", None),
    ]
    if s.mode == "create":
        rows.append(("content", str(s.content_dir), None))
    for label, value, origin in rows:
        log(f"  {label:<21} {value}" + (f"  [{origin}]" if origin else ""))


def followup_flags(s: Settings, endpoint: str | None) -> str:
    """Flags that a later --verify needs when this run used non-default names or settings."""
    flags = []
    if s.origins.get("kb_name") == "flag":
        flags.append(f"--kb-name {s.kb_name}")
    if s.source_name != f"{s.kb_name}-source":
        flags.append(f"--source-name {s.source_name}")
    if s.reasoning_effort != "low":
        flags.append(f"--reasoning-effort {s.reasoning_effort}")
    if endpoint and not s.search_endpoint and endpoint != default_endpoint(s.search_service):
        flags.append(f"--search-endpoint {endpoint}")
    return "".join(f" {flag}" for flag in flags)


def summary(rt: Runtime, models: Models, files: list[Path], chunks: list[Chunk]) -> None:
    s = rt.s
    heading("Dry run complete: nothing was executed" if s.dry_run else "Done")
    vectors = ("none (--skip-embeddings)" if s.skip_embeddings
               else f"{models.embedding_deployment} ({models.embedding_model})")
    log(f"Knowledge base     {s.kb_name}: {s.output_mode}, reasoning effort {s.reasoning_effort}, "
        f"model {models.chat_deployment} ({models.chat_model})")
    log(f"Knowledge source   {s.source_name}: searchIndex over {s.index_name}")
    log(f"Index              {s.index_name}: {len(chunks)} chunks from {len(files)} files; vectors: {vectors}")
    log(f"MCP endpoint       {rt.search_endpoint}/knowledgebases/{s.kb_name}/mcp?api-version={SEARCH_API}")
    log("Next:")
    if s.dry_run:
        log("  .venv/bin/python scripts/create_kb.py            # run it for real")
    log(f"  .venv/bin/python scripts/create_kb.py --verify{followup_flags(s, rt.search_endpoint)}")
    log("  .venv/bin/python scripts/create_kb.py --print-grants")


def run_create(s: Settings) -> int:
    rt = Runtime(s)
    banner(s)
    heading(f"Read and chunk the documents in {s.content_dir}")
    files, chunks = load_chunks(s.content_dir)
    for path in files:
        sections = [chunk.section for chunk in chunks if chunk.source_file == path.name]
        log(f"  {path.name}: {len(sections)} chunks ({'; '.join(sections)})")
    models = discover(rt)
    vectors = {} if s.skip_embeddings else embed(rt, models, chunks)
    heading("Search credentials")
    rt.prepare_search_auth()
    if s.recreate:
        delete_objects(rt)
    heading(f"Index {s.index_name}")
    put_object(rt, f"/indexes/{s.index_name}", index_definition(s, models), f"index {s.index_name}")
    upload_documents(rt, models, chunks, vectors)
    remove_stale_chunks(rt, chunks)
    wait_for_count(rt, len(chunks))
    heading(f"Knowledge source {s.source_name}")
    put_object(rt, f"/knowledgesources/{s.source_name}", knowledge_source_definition(s),
               f"knowledge source {s.source_name}")
    heading(f"Knowledge base {s.kb_name}")
    put_object(rt, f"/knowledgebases/{s.kb_name}", knowledge_base_definition(s, models), f"knowledge base {s.kb_name}")
    summary(rt, models, files, chunks)
    return 0


# ---------------------------------------------------------------------------------------------------------------------
# Verify
# ---------------------------------------------------------------------------------------------------------------------

def reference_file(reference: dict) -> str:
    data = reference.get("sourceData") or {}
    if data.get("source_file"):
        return str(data["source_file"])
    key = str(reference.get("docKey") or "")
    return f"{key.rsplit('--', 1)[0]}.md" if "--" in key else key or "?"


def describe_activity(entry: dict) -> str:
    parts = [str(entry.get("type") or "activity")]
    if entry.get("knowledgeSourceName"):
        parts.append(str(entry["knowledgeSourceName"]))
    if entry.get("count") is not None:
        parts.append(f"{entry['count']} results")
    if entry.get("inputTokens") is not None or entry.get("outputTokens") is not None:
        parts.append(f"tokens in {entry.get('inputTokens')} / out {entry.get('outputTokens')}")
    if entry.get("elapsedMs") is not None:
        parts.append(f"{entry['elapsedMs']} ms")
    if entry.get("error"):
        parts.append("ERROR " + shorten(json.dumps(entry["error"], ensure_ascii=False), 300))
    return ", ".join(parts)


def answer_text(body: dict) -> str:
    parts = [content.get("text") or "" for message in body.get("response") or []
             for content in message.get("content") or [] if content.get("type") == "text"]
    return "\n".join(part for part in parts if part).strip()


def run_verify(s: Settings) -> int:
    rt = Runtime(s)
    banner(s)
    rt.search_endpoint = s.search_endpoint or default_endpoint(s.search_service)
    heading(f"Test retrieval from {s.kb_name}")
    log(f"Question: {s.question}")
    rt.prepare_search_auth()
    response = rt.request("POST", rt.search_url(f"/knowledgebases/{s.kb_name}/retrieve"), auth="search",
                          body=retrieve_body(s), ok=(200,), allow=(206,), label="Retrieving",
                          denied_hint=rt.search_denied_hint())
    if response is None:
        heading("Dry run complete: nothing was executed")
        return 0

    body = response.json()
    activity = body.get("activity") or []
    references = body.get("references") or []
    own = [reference for reference in references if reference.get("type") == "searchIndex"]
    log(f"HTTP {response.status_code}")
    log("Activity:")
    for entry in activity:
        log(f"  - {describe_activity(entry)}")
    log(f"References ({len(references)}):")
    for reference in references:
        section = (reference.get("sourceData") or {}).get("section") or reference.get("docKey")
        score = reference.get("rerankerScore")
        log(f"  [{reference.get('id')}] {reference_file(reference)}: {section}"
            + (f" (reranker score {score:.2f})" if isinstance(score, (int, float)) else ""))
    text = answer_text(body)
    log("Response:")
    log(textwrap.indent(text[:3000] + ("…" if len(text) > 3000 else ""), "  ") if text else "  (empty)")

    problems = []
    if response.status_code == 206:
        problems.append("partial content (HTTP 206): a source or model step failed")
    errors = [entry for entry in activity if entry.get("error")]
    if errors:
        problems.append(f"{len(errors)} activity error(s)")
    if not own:
        problems.append(f"no references from the knowledge source {s.source_name}")
    if problems:
        log(f"\nResult: FAIL ({'; '.join(problems)})")
        return 1
    if s.question == DEFAULT_QUESTION and not {reference_file(r) for r in own} & EXPECTED_FOR_DEFAULT_QUESTION:
        warn("Neither the Merrocept battlecard nor the objection-handling guide is among the references.")
    log(f"\nResult: PASS ({len(own)} references from {s.source_name}, no activity errors)")
    return 0


# ---------------------------------------------------------------------------------------------------------------------
# Persona grants (printed, never run)
# ---------------------------------------------------------------------------------------------------------------------

def run_print_grants(s: Settings) -> int:
    subscription = (f'SUBSCRIPTION_ID="{s.subscription_id}"' if s.subscription_id
                    else 'SUBSCRIPTION_ID="$(az account show --query id --output tsv)"')
    scope = (f"/subscriptions/${{SUBSCRIPTION_ID}}/resourceGroups/{s.resource_group}"
             f"/providers/Microsoft.Search/searchServices/{s.search_service}")
    lines = [
        f"# Search Index Data Reader on {s.search_service} for the demo personas, so each of them can query the",
        f"# Foundry IQ knowledge base {s.kb_name} as themselves. Printed by scripts/create_kb.py --print-grants;",
        "# nothing was executed. Run these as an Owner or User Access Administrator on the Search service, signed in",
        "# to the Caldova tenant. Customer contacts (Aisha West, Kim Ralls, Ed Banti) get no access by design.",
        "",
        subscription,
        f'SCOPE="{scope}"',
        "",
    ]
    for name, title, role in PERSONAS:
        lookup = f"$(az ad user list --filter \"displayName eq '{name}'\" --query \"[0].id\" --output tsv)"
        lines += [
            f"# {name}, {title} ({role})",
            'az role assignment create --role "Search Index Data Reader" --scope "$SCOPE" '
            "--assignee-principal-type User \\",
            f'  --assignee-object-id "{lookup}"',
            "",
        ]
    lines += [
        "# Check the assignments. Role changes can take up to 10 minutes to apply.",
        'az role assignment list --scope "$SCOPE" --role "Search Index Data Reader" '
        '--query "[].principalName" --output tsv',
        "",
        "# Then each persona can test their own access, after az login:",
        "#   .venv/bin/python scripts/create_kb.py --verify",
    ]
    log("\n".join(lines))
    return 0


def main(argv: list[str] | None = None) -> int:
    # A Windows console code page can't print every character in a synthesized answer; replace, don't crash.
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(errors="replace")
    args = build_parser().parse_args(argv)
    try:
        settings = resolve_settings(args)
        if settings.mode == "grants":
            return run_print_grants(settings)
        if settings.mode == "verify":
            return run_verify(settings)
        return run_create(settings)
    except Fail as error:
        print(f"\nERROR: {error}", file=sys.stderr, flush=True)
        return 1
    except KeyboardInterrupt:
        print("\nInterrupted.", file=sys.stderr)
        return 130


if __name__ == "__main__":
    sys.exit(main())
