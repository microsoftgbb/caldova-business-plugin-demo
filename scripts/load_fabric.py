#!/usr/bin/env python3
"""Load the Caldova commercial extract (data/csv) into Microsoft Fabric.

Idempotent steps (safe to re-run):
  1. Find the capacity by display name (--capacity, or FABRIC_CAPACITY in the environment or .env).
  2. Create or get the workspace "Caldova Sales Data" and assign it to that capacity.
  3. Create or get the lakehouse "CaldovaCommercial" (created without schemas: the Load Table API needs that).
  4. Upload data/csv/*.csv to Files/csv/ through the OneLake DFS endpoint (create, append, flush).
  5. Load each CSV into a Delta table with the Lakehouse Load Table API (Overwrite, CSV, header) and poll.
  6. --semantic-model: create or update the Direct Lake model "Caldova Commercial" from data/model/tmdl.
  7. --grant: add workspace Viewer role assignments (optionally Build on the model with --build-permission).

Authentication uses Azure CLI tokens at run time (run `az login` first); nothing is stored on disk.
--dry-run prints the planned calls and validates local inputs without network access or az.

Examples:
  .venv/bin/python scripts/load_fabric.py --dry-run --semantic-model --grant "Daniella Booker,Kian Lambert"
  .venv/bin/python scripts/load_fabric.py
  .venv/bin/python scripts/load_fabric.py --skip-upload --skip-load --semantic-model
  .venv/bin/python scripts/load_fabric.py --grant "Daniella Booker,Kian Lambert,Serena Ribeiro"
"""
from __future__ import annotations

import argparse
import base64
import csv
import json
import logging
import os
import re
import shutil
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).resolve().parents[1]
CSV_DIR = ROOT / "data" / "csv"
ENV_FILE = ROOT / ".env"
TMDL_DIR = ROOT / "data" / "model" / "tmdl"
MEASURES_DAX = ROOT / "data" / "model" / "measures.dax"
TABLES = ["accounts", "products", "opportunities", "revenue_monthly", "contracts", "service_cases",
          "delivery_performance"]

FABRIC_API = "https://api.fabric.microsoft.com/v1"
POWERBI_API = "https://api.powerbi.com/v1.0/myorg"
GRAPH_API = "https://graph.microsoft.com/v1.0"
ONELAKE_GLOBAL = "https://onelake.dfs.fabric.microsoft.com"
RESOURCE_FABRIC = "https://api.fabric.microsoft.com"
RESOURCE_STORAGE = "https://storage.azure.com"
RESOURCE_POWERBI = "https://analysis.windows.net/powerbi/api"
RESOURCE_GRAPH = "https://graph.microsoft.com"
DFS_HEADERS = {"x-ms-version": "2023-11-03"}
GUID = re.compile(r"^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$")

# Spark/Delta column types (from the Delta log) mapped to semantic model data types.
SPARK_TO_MODEL = {"string": "string", "integer": "int64", "long": "int64", "short": "int64", "byte": "int64",
                  "double": "double", "float": "double", "boolean": "boolean", "date": "dateTime",
                  "timestamp": "dateTime", "timestamp_ntz": "dateTime"}

log = logging.getLogger("load_fabric")


class FabricError(RuntimeError):
    """A Fabric, OneLake, Graph or Azure CLI call failed."""


def retry_after(resp, default: float) -> float:
    try:
        return max(1.0, float(resp.headers.get("Retry-After", default)))
    except (TypeError, ValueError):
        return default


def short(body) -> str:
    text = json.dumps(body, ensure_ascii=False)
    return text if len(text) <= 300 else text[:297] + "..."


class Client:
    """Thin REST client: Azure CLI tokens, retries on 429/5xx, Fabric long-running operations, dry-run printing."""

    def __init__(self, dry_run: bool, timeout: int):
        self.dry_run = dry_run
        self.timeout = timeout
        self._tokens: dict[str, tuple[str, float]] = {}
        self.session = None
        if not dry_run:
            import requests  # imported lazily so --help and --dry-run need no third-party packages

            self.session = requests.Session()

    # ---- auth ---------------------------------------------------------------------------
    def token(self, resource: str) -> str:
        cached = self._tokens.get(resource)
        if cached and cached[1] - 300 > time.time():
            return cached[0]
        # shutil.which finds az.cmd on Windows, which subprocess can't resolve from a bare "az".
        cmd = [shutil.which("az") or "az", "account", "get-access-token", "--resource", resource, "-o", "json"]
        try:
            out = subprocess.run(cmd, check=True, capture_output=True, text=True).stdout
        except FileNotFoundError as exc:
            raise FabricError("Azure CLI (az) not found. Install it and run 'az login'.") from exc
        except subprocess.CalledProcessError as exc:
            raise FabricError(f"'az account get-access-token --resource {resource}' failed: "
                              f"{exc.stderr.strip()[:500]} (run 'az login')") from exc
        data = json.loads(out)
        if data.get("expires_on"):
            expires = float(data["expires_on"])
        elif data.get("expiresOn"):
            expires = datetime.strptime(data["expiresOn"][:19], "%Y-%m-%d %H:%M:%S").timestamp()
        else:
            expires = time.time() + 1800
        self._tokens[resource] = (data["accessToken"], expires)
        return data["accessToken"]

    # ---- requests -----------------------------------------------------------------------
    def call(self, method: str, url: str, *, resource: str = RESOURCE_FABRIC, json_body=None, data: bytes | None = None,
             headers: dict | None = None, ok=(200, 201, 202), allow=(), plan: str | None = None):
        """Send one request (retrying 429/5xx). Dry-run: print the planned call and return None."""
        if self.dry_run:
            line = f"  DRY-RUN {method:<6} {url}"
            if json_body is not None:
                line += f"\n          body: {short(json_body)}"
            if data is not None:
                line += f"\n          body: <{len(data):,} bytes>"
            if plan:
                line += f"\n          -> {plan}"
            print(line, flush=True)
            return None
        hdrs = {"Authorization": f"Bearer {self.token(resource)}"}
        hdrs.update(headers or {})
        for attempt in range(1, 7):
            resp = self.session.request(method, url, json=json_body, data=data, headers=hdrs, timeout=120)
            log.debug("%s %s -> %s", method, url, resp.status_code)
            if resp.status_code in ok or resp.status_code in allow:
                return resp
            if resp.status_code in (429, 500, 502, 503, 504) and attempt < 6:
                wait = retry_after(resp, min(2 ** attempt, 60))
                log.warning("%s %s -> HTTP %s; retrying in %.0fs", method, url, resp.status_code, wait)
                time.sleep(wait)
                continue
            raise FabricError(f"{method} {url} -> HTTP {resp.status_code}: {resp.text[:800]}")
        raise FabricError(f"{method} {url}: retries exhausted")

    def list_all(self, url: str, *, resource: str = RESOURCE_FABRIC, plan: str | None = None) -> list[dict]:
        """GET a Fabric collection, following continuationUri pages."""
        items: list[dict] = []
        while url:
            resp = self.call("GET", url, resource=resource, ok=(200,), plan=plan)
            if resp is None:
                return items
            body = resp.json()
            items.extend(body.get("value", []))
            url = body.get("continuationUri")
        return items

    def wait(self, resp, what: str):
        """Follow a Fabric long-running operation (202 + Location / x-ms-operation-id) to completion."""
        if resp is None:
            return None
        if resp.status_code != 202:
            return resp.json() if resp.content else None
        op_id = resp.headers.get("x-ms-operation-id")
        location = resp.headers.get("Location") or (f"{FABRIC_API}/operations/{op_id}" if op_id else None)
        if not location:
            return None
        deadline, delay = time.time() + self.timeout, retry_after(resp, 5)
        while True:
            time.sleep(min(delay, 30))
            poll = self.call("GET", location, ok=(200, 201, 202))
            body = poll.json() if poll.content else {}
            status = body.get("status", body.get("Status"))
            status = {1: "NotStarted", 2: "Running", 3: "Succeeded", 4: "Failed"}.get(status, status)
            pct = body.get("percentComplete", body.get("PercentComplete"))
            progress = f" ({pct}%)" if pct is not None else ""
            log.info("    %s: %s%s", what, status or f"HTTP {poll.status_code}", progress)
            if status in ("Succeeded", "Completed"):
                if op_id:
                    result = self.call("GET", f"{FABRIC_API}/operations/{op_id}/result", ok=(200,),
                                       allow=(400, 403, 404, 409))  # some operations have no result
                    if result.status_code == 200 and result.content:
                        return result.json()
                return body
            if status in ("Failed", "Cancelled", "Canceled"):
                error = body.get("error") or body.get("Error") or body
                raise FabricError(f"{what} failed: {json.dumps(error)[:800]}")
            if status is None and poll.status_code in (200, 201):
                return body
            if time.time() > deadline:
                raise FabricError(f"{what}: still running after {self.timeout}s (raise --timeout)")
            delay = retry_after(poll, delay)


def find_by_name(items: list[dict], name: str) -> dict | None:
    for item in items:
        if item.get("displayName", "").casefold() == name.casefold():
            return item
    return None


# ======================================================================================
# Steps 1-3: capacity, workspace, lakehouse
# ======================================================================================
def find_capacity(c: Client, name: str) -> str:
    log.info("Step 1: find capacity %r", name)
    caps = c.list_all(f"{FABRIC_API}/capacities", plan=f"pick the capacity whose displayName is {name!r}")
    if c.dry_run:
        return "{capacityId}"
    cap = find_by_name(caps, name)
    if cap is None:
        visible = ", ".join(sorted(x.get("displayName", "?") for x in caps)) or "none"
        raise FabricError(f"Capacity {name!r} not found. Capacities visible to this account: {visible}. "
                          "Check 'az account show' and that you are a capacity admin or contributor.")
    log.info("  capacity %s (sku %s, region %s, state %s)", cap["id"], cap.get("sku"), cap.get("region"),
             cap.get("state"))
    if cap.get("state") != "Active":
        log.warning("  capacity is %s: resume it in the Azure portal, or later steps will fail", cap.get("state"))
    return cap["id"]


def ensure_workspace(c: Client, name: str, capacity_id: str) -> str:
    log.info("Step 2: create or get workspace %r", name)
    ws = find_by_name(c.list_all(f"{FABRIC_API}/workspaces", plan=f"look for workspace {name!r}"), name)
    if ws is None:
        resp = c.call("POST", f"{FABRIC_API}/workspaces", ok=(200, 201),
                      json_body={"displayName": name, "capacityId": capacity_id,
                                 "description": "Caldova sales demo: commercial data for Fabric IQ (fictional)."},
                      plan="only if the workspace is missing (created directly on the capacity)")
        if c.dry_run:
            c.call("POST", f"{FABRIC_API}/workspaces/{{workspaceId}}/assignToCapacity",
                   json_body={"capacityId": capacity_id}, plan="only if an existing workspace is on another capacity")
            return "{workspaceId}"
        ws = resp.json()
        log.info("  created workspace %s", ws["id"])
    else:
        log.info("  workspace exists: %s", ws["id"])
    if str(ws.get("capacityId", "")).casefold() != capacity_id.casefold():
        log.info("  assigning workspace to capacity %s", capacity_id)
        resp = c.call("POST", f"{FABRIC_API}/workspaces/{ws['id']}/assignToCapacity",
                      json_body={"capacityId": capacity_id}, ok=(200, 202))
        c.wait(resp, "assign to capacity")
    return ws["id"]


def ensure_lakehouse(c: Client, ws_id: str, name: str) -> tuple[str, dict]:
    log.info("Step 3: create or get lakehouse %r", name)
    url = f"{FABRIC_API}/workspaces/{ws_id}/lakehouses"
    lh = find_by_name(c.list_all(url, plan=f"look for lakehouse {name!r}"), name)
    if lh is None:
        resp = c.call("POST", url, ok=(201, 202), plan="only if missing; no creationPayload, so no schemas",
                      json_body={"displayName": name,
                                 "description": "Caldova commercial extract (fictional demo data)."})
        result = c.wait(resp, "create lakehouse")
        if c.dry_run:
            c.call("GET", f"{url}/{{lakehouseId}}", plan="read properties (SQL analytics endpoint, defaultSchema)")
            return "{lakehouseId}", {}
        lh = result if result and result.get("id") else find_by_name(c.list_all(url), name)
        if lh is None:
            raise FabricError(f"lakehouse {name!r} was not found after creation")
        log.info("  created lakehouse %s", lh["id"])
    else:
        log.info("  lakehouse exists: %s", lh["id"])
    props = c.call("GET", f"{url}/{lh['id']}", ok=(200,)).json().get("properties", {})
    if props.get("defaultSchema"):
        log.warning("  lakehouse is schema-enabled (default schema %r): using the schema-scoped Load Table endpoint "
                    "(beta). Prefer a lakehouse without schemas.", props["defaultSchema"])
    return lh["id"], props


# ======================================================================================
# Steps 4-5: upload CSVs to OneLake and load them into Delta tables
# ======================================================================================
def csv_files(csv_dir: Path) -> list[Path]:
    files = sorted(csv_dir.glob("*.csv"))
    names = {f.stem for f in files}
    missing = [t for t in TABLES if t not in names]
    if missing:
        raise FabricError(f"missing CSVs in {csv_dir}: {', '.join(missing)} (run data/generate.py)")
    for extra in sorted(names - set(TABLES)):
        log.warning("  %s.csv is uploaded but not loaded into a table", extra)
    for f in files:
        with f.open(encoding="utf-8", newline="") as handle:
            rows = sum(1 for _ in csv.reader(handle)) - 1
        log.info("  %-26s %5d rows  %8d bytes", f.name, rows, f.stat().st_size)
    return files


def upload_csvs(c: Client, ws_id: str, lh_id: str, files: list[Path], endpoint: str) -> None:
    log.info("Step 4: upload %d CSV files to Files/csv/ via %s", len(files), endpoint)
    base = f"{endpoint}/{ws_id}/{lh_id}/Files/csv"
    c.call("PUT", f"{base}?resource=directory", resource=RESOURCE_STORAGE, headers=DFS_HEADERS, ok=(200, 201),
           allow=(409,), plan="create Files/csv (no-op if it exists)")
    for f in files:
        payload = f.read_bytes()
        url = f"{base}/{quote(f.name)}"
        c.call("PUT", f"{url}?resource=file", resource=RESOURCE_STORAGE, headers=DFS_HEADERS, ok=(200, 201),
               plan="create or overwrite the file")
        c.call("PATCH", f"{url}?action=append&position=0", resource=RESOURCE_STORAGE, data=payload,
               headers={**DFS_HEADERS, "Content-Type": "application/octet-stream"}, ok=(200, 202))
        c.call("PATCH", f"{url}?action=flush&position={len(payload)}", resource=RESOURCE_STORAGE,
               headers=DFS_HEADERS, ok=(200,))
        if not c.dry_run:
            log.info("  uploaded Files/csv/%s (%d bytes)", f.name, len(payload))


def load_tables(c: Client, ws_id: str, lh_id: str, schema: str | None) -> None:
    log.info("Step 5: load %d tables with the Load Table API (Overwrite, CSV, header)", len(TABLES))
    for table in TABLES:
        if schema:
            url = f"{FABRIC_API}/workspaces/{ws_id}/lakehouses/{lh_id}/schemas/{schema}/tables/{table}/load?beta=true"
        else:
            url = f"{FABRIC_API}/workspaces/{ws_id}/lakehouses/{lh_id}/tables/{table}/load"
        body = {"relativePath": f"Files/csv/{table}.csv", "pathType": "File", "mode": "Overwrite",
                "recursive": False, "formatOptions": {"format": "Csv", "header": True, "delimiter": ","}}
        resp = c.call("POST", url, json_body=body, ok=(200, 202), plan="202 + Location; poll until Succeeded")
        c.wait(resp, f"load {table}")
        if not c.dry_run:
            log.info("  loaded table %s", table)


# ======================================================================================
# Step 6: semantic model "Caldova Commercial" (Direct Lake) from data/model/tmdl
# ======================================================================================
def normalize(expression: str) -> str:
    return " ".join(expression.split())


def dax_measures(text: str) -> dict[tuple[str, str], str]:
    """MEASURE table[name] = expression blocks from measures.dax (comments ignored)."""
    measures, current, buf = {}, None, []
    for line in text.splitlines() + ["EVALUATE"]:
        stripped = line.strip()
        match = re.match(r"MEASURE\s+'?([\w ]+?)'?\[(.+?)\]\s*=\s*(.*)$", stripped)
        if match or stripped.startswith("EVALUATE"):
            if current:
                measures[current] = normalize("\n".join(buf))
            if not match:
                break
            current, buf = (match.group(1), match.group(2)), [match.group(3)]
        elif current and not stripped.startswith("//"):
            buf.append(line)
    return measures


def tmdl_measures(table_texts: dict[str, str]) -> dict[tuple[str, str], str]:
    """measure blocks from the TMDL table files (expression lines are indented 3+ tabs)."""
    measures = {}
    for table, text in table_texts.items():
        current, buf = None, []
        for line in text.splitlines() + ["\tEND"]:
            match = re.match(r"^\tmeasure ('(?:[^']|'')+'|[^ =]+) =(.*)$", line)
            if current and (match or not (line.startswith("\t\t\t") or line.strip() == "")):
                measures[current] = normalize("\n".join(buf))
                current = None
            if match:
                current, buf = (table, match.group(1).strip("'").replace("''", "'")), [match.group(2)]
            elif current:
                buf.append(line)
    return measures


def check_measure_parity(table_texts: dict[str, str]) -> None:
    in_dax, in_tmdl = dax_measures(MEASURES_DAX.read_text(encoding="utf-8")), tmdl_measures(table_texts)
    problems = [f"only in measures.dax: {k[0]}[{k[1]}]" for k in sorted(in_dax.keys() - in_tmdl.keys())]
    problems += [f"only in TMDL: {k[0]}[{k[1]}]" for k in sorted(in_tmdl.keys() - in_dax.keys())]
    problems += [f"expression differs: {k[0]}[{k[1]}]" for k in sorted(in_dax.keys() & in_tmdl.keys())
                 if in_dax[k] != in_tmdl[k]]
    if problems:
        raise FabricError("measures.dax and the TMDL definition disagree:\n    " + "\n    ".join(problems))
    log.info("  measure parity OK: %d measures identical in measures.dax and TMDL", len(in_dax))


def onelake_expression(ws_id: str, lh_id: str) -> str:
    return ("expression DatabaseQuery =\n\t\tlet\n\t\t\tSource = AzureStorage.DataLake(\"" + ONELAKE_GLOBAL +
            f"/{ws_id}/{lh_id}\", [HierarchicalNavigation = true])\n\t\tin\n\t\t\tSource\n")


def apply_column_types(text: str, table: str, spark_types: dict[str, str]) -> str:
    """Align TMDL column dataType with the Delta schema that Load Table actually produced."""
    out, column, seen = [], None, set()
    for line in text.splitlines():
        if re.match(r"^\tcolumn ", line):
            column = line.split(" ", 1)[1].strip().strip("'")
            seen.add(column)
        elif re.match(r"^\t[^\t]", line):
            column = None
        model_type = SPARK_TO_MODEL.get(spark_types.get(column, ""), None)
        if column and model_type:
            match = re.match(r"^\t\tdataType: (\w+)$", line)
            if match and match.group(1) != model_type:
                log.warning("  %s.%s: TMDL %s -> %s (Delta type %s)", table, column, match.group(1), model_type,
                            spark_types[column])
                if match.group(1) == "dateTime":
                    log.warning("  date column loaded as %s: date-based measures will fail until it is a date "
                                "(see data/model/README.md, 'If dates load as text')", spark_types[column])
                line = f"\t\tdataType: {model_type}"
            if model_type == "string" and re.match(r"^\t\tsummarizeBy: (?!none)", line):
                line = "\t\tsummarizeBy: none"
        out.append(line)
    missing = sorted(seen - spark_types.keys())
    if missing:
        raise FabricError(f"table {table}: columns missing in the Delta table: {', '.join(missing)}")
    return "\n".join(out) + "\n"


def delta_schema(c: Client, endpoint: str, ws_id: str, lh_id: str, table: str, schema: str | None) -> dict[str, str]:
    """Read the latest metaData.schemaString from the table's Delta log in OneLake."""
    log_dir = f"{lh_id}/Tables/{schema + '/' if schema else ''}{table}/_delta_log"
    resp = c.call("GET", f"{endpoint}/{ws_id}?resource=filesystem&recursive=false&directory={quote(log_dir)}",
                  resource=RESOURCE_STORAGE, headers=DFS_HEADERS, ok=(200,), allow=(404,))
    if resp.status_code == 404:
        raise FabricError(f"Delta table {table} not found in the lakehouse (did step 5 run?)")
    commits = sorted(p["name"] for p in resp.json().get("paths", []) if p["name"].endswith(".json"))
    schema_string = None
    for name in commits:
        text = c.call("GET", f"{endpoint}/{ws_id}/{quote(name)}", resource=RESOURCE_STORAGE, headers=DFS_HEADERS,
                      ok=(200,)).text
        for line in text.splitlines():
            if '"metaData"' in line:
                schema_string = json.loads(line)["metaData"]["schemaString"]
    if not schema_string:
        raise FabricError(f"no schema found in the Delta log of {table}")
    fields = json.loads(schema_string)["fields"]
    return {f["name"]: (f["type"] if isinstance(f["type"], str) else "complex").split("(")[0] for f in fields}


def build_parts(c: Client, direct_lake: str, ws_id: str, lh_id: str, lh_props: dict, endpoint: str,
                sync_types: bool) -> list[dict]:
    files = {p.relative_to(TMDL_DIR).as_posix(): p.read_text(encoding="utf-8")
             for p in sorted(TMDL_DIR.rglob("*")) if p.is_file() and p.suffix in (".tmdl", ".pbism")}
    tables = {path.split("/")[-1][:-5]: text for path, text in files.items() if path.startswith("definition/tables/")}
    if sorted(tables) != sorted(TABLES):
        raise FabricError(f"TMDL tables {sorted(tables)} do not match the CSV tables {sorted(TABLES)}")
    check_measure_parity(tables)
    schema = lh_props.get("defaultSchema")
    if direct_lake == "sql":
        sql = lh_props.get("sqlEndpointProperties") or {}
        files["definition/expressions.tmdl"] = (
            files["definition/expressions.tmdl"]
            .replace("{{SQL_ENDPOINT_CONNECTION_STRING}}", sql.get("connectionString", "{sqlEndpointConnectionString}"))
            .replace("{{SQL_ENDPOINT_ID}}", sql.get("id", "{sqlEndpointId}")))
    else:
        files["definition/expressions.tmdl"] = onelake_expression(ws_id, lh_id)
        if not schema:  # Direct Lake on OneLake over a lakehouse without schemas: no schemaName
            for path in list(files):
                if path.startswith("definition/tables/"):
                    files[path] = re.sub(r"(?m)^\t\t\tschemaName: .*\n", "", files[path])
    if sync_types:
        log.info("  reading Delta schemas from OneLake to align column data types")
        for table in TABLES:
            path = f"definition/tables/{table}.tmdl"
            files[path] = apply_column_types(files[path], table, delta_schema(c, endpoint, ws_id, lh_id, table, schema))
    if "{{" in files["definition/expressions.tmdl"]:
        raise FabricError("unresolved placeholder in expressions.tmdl")
    for path, text in files.items():
        log.debug("  part %s (%d bytes)", path, len(text.encode("utf-8")))
    log.info("  definition: %d parts (%s)", len(files), ", ".join(sorted(files)))
    return [{"path": path, "payload": base64.b64encode(text.encode("utf-8")).decode("ascii"),
             "payloadType": "InlineBase64"} for path, text in sorted(files.items())]


def wait_for_sql_endpoint(c: Client, ws_id: str, lh_id: str, props: dict) -> dict:
    deadline = time.time() + c.timeout
    while (props.get("sqlEndpointProperties") or {}).get("provisioningStatus") != "Success":
        if time.time() > deadline:
            raise FabricError("the lakehouse SQL analytics endpoint is not provisioned yet; re-run later")
        log.info("  waiting for the SQL analytics endpoint to be provisioned...")
        time.sleep(15)
        props = c.call("GET", f"{FABRIC_API}/workspaces/{ws_id}/lakehouses/{lh_id}", ok=(200,)).json()["properties"]
    return props


def deploy_model(c: Client, ws_id: str, name: str, parts: list[dict]) -> str:
    url = f"{FABRIC_API}/workspaces/{ws_id}/semanticModels"
    existing = find_by_name(c.list_all(url, plan=f"look for semantic model {name!r}"), name)
    definition = {"format": "TMDL", "parts": parts}
    plan_parts = f"definition parts: {', '.join(p['path'] for p in parts)}"
    if existing:
        log.info("  model exists (%s): updating its definition", existing["id"])
        resp = c.call("POST", f"{url}/{existing['id']}/updateDefinition", json_body={"definition": definition},
                      ok=(200, 202))
        c.wait(resp, "update model definition")
        return existing["id"]
    body = {"displayName": name, "definition": definition,
            "description": "Caldova commercial data: revenue vs target, pipeline, renewals, service cases, delivery."}
    if c.dry_run:
        c.call("POST", url, json_body={**body, "definition": {"format": "TMDL", "parts": "<base64 parts>"}},
               plan=f"create if missing, else POST {url}/{{modelId}}/updateDefinition; {plan_parts}")
        return "{modelId}"
    result = c.wait(c.call("POST", url, json_body=body, ok=(201, 202)), "create semantic model")
    model = result if result and result.get("id") else find_by_name(c.list_all(url), name)
    if model is None:
        raise FabricError(f"semantic model {name!r} was not found after creation")
    log.info("  created semantic model %s", model["id"])
    return model["id"]


def deploy_model_from_tables(c: Client, ws_id: str, lh_id: str, name: str, schema: str | None) -> str:
    """Fallback: Direct Lake on OneLake model from table URLs only (add relationships and measures.dax in the UI)."""
    url = f"{FABRIC_API}/workspaces/{ws_id}/semanticModels"
    existing = find_by_name(c.list_all(url, plan=f"look for semantic model {name!r}"), name)
    if existing:
        log.info("  model exists (%s): leaving it unchanged", existing["id"])
        return existing["id"]
    custom_schema = schema if schema and schema.casefold() != "dbo" else None  # dbo tables use Tables/<name>
    prefix = f"{ONELAKE_GLOBAL}/{ws_id}/{lh_id}/Tables/{custom_schema + '/' if custom_schema else ''}"
    body = {"displayName": name, "creationPayload": {"oneLakeTables": [prefix + t for t in TABLES]}}
    resp = c.call("POST", url, json_body=body, ok=(201, 202), plan="Direct Lake on OneLake model, tables only")
    result = c.wait(resp, "create semantic model from tables")
    if c.dry_run:
        return "{modelId}"
    model = result if result and result.get("id") else find_by_name(c.list_all(url), name)
    if model is None:
        raise FabricError(f"semantic model {name!r} was not found after creation")
    log.warning("  created %s from table URLs only: add relationships and paste data/model/measures.dax "
                "(see data/model/README.md)", model["id"])
    return model["id"]


def refresh_model(c: Client, ws_id: str, model_id: str) -> None:
    """Direct Lake refresh (framing) through the Power BI REST API. Best effort."""
    try:
        c.call("POST", f"{POWERBI_API}/groups/{ws_id}/datasets/{model_id}/refreshes", resource=RESOURCE_POWERBI,
               json_body={"notifyOption": "NoNotification"}, ok=(200, 202), plan="Direct Lake framing (best effort)")
        if not c.dry_run:
            log.info("  refresh (framing) requested")
    except FabricError as exc:
        log.warning("  could not request a refresh: %s", exc)


VERIFY_QUERY = """EVALUATE
SUMMARIZECOLUMNS (
    accounts[account_name],
    TREATAS ( { "Annterra Pharma", "Kristos Pharma", "Sabyn" }, accounts[account_name] ),
    "RevenueYTD", [Revenue YTD],
    "TargetYTD", [Target YTD],
    "AtRisk", [At-Risk Renewal]
)"""
EXPECTED = {"Annterra Pharma": (18_600_000, 21_800_000, "At risk"), "Kristos Pharma": (8_700_000, 8_200_000, "OK"),
            "Sabyn": (1_100_000, 1_200_000, "OK")}


def verify_model(c: Client, ws_id: str, model_id: str) -> None:
    """Query the model (Power BI executeQueries) and compare with the CANON anchors. Best effort."""
    log.info("  verifying the model against the CANON anchors")
    for attempt in range(1, 5):
        try:
            resp = c.call("POST", f"{POWERBI_API}/groups/{ws_id}/datasets/{model_id}/executeQueries",
                          resource=RESOURCE_POWERBI, plan="Annterra, Kristos, Sabyn: Revenue YTD, Target YTD, At-Risk",
                          json_body={"queries": [{"query": VERIFY_QUERY}],
                                     "serializerSettings": {"includeNulls": True}})
            if c.dry_run:
                return
            rows = resp.json()["results"][0]["tables"][0]["rows"]
            break
        except (FabricError, KeyError, IndexError) as exc:
            if attempt == 4:
                log.warning("  could not query the model (check the semantic model in the portal): %s", exc)
                return
            time.sleep(20)
    for row in rows:
        name = row.get("accounts[account_name]")
        got = (row.get("[RevenueYTD]"), row.get("[TargetYTD]"), row.get("[AtRisk]"))
        want = EXPECTED.get(name)
        if want and got[:2] == want[:2] and got[2] == want[2]:
            log.info("    %-16s OK  revenue YTD %s vs %s, %s", name, f"{got[0]:,.0f}", f"{got[1]:,.0f}", got[2])
        else:
            log.warning("    %-16s got %s, expected %s (At-Risk depends on today's date)", name, got, want)


# ======================================================================================
# Step 7: workspace Viewer role assignments (and optional Build permission on the model)
# ======================================================================================
def resolve_user(c: Client, who: str) -> tuple[str, str]:
    """Return (object id, UPN) for a GUID, a UPN or an exact display name."""
    select = "$select=id,displayName,userPrincipalName"
    if GUID.match(who):
        url = f"{GRAPH_API}/users/{who}?{select}"
    elif "@" in who:
        url = f"{GRAPH_API}/users/{quote(who)}?{select}"
    else:
        flt = quote(f"displayName eq '{who.replace(chr(39), chr(39) * 2)}'")
        url = f"{GRAPH_API}/users?$filter={flt}&{select}"
    resp = c.call("GET", url, resource=RESOURCE_GRAPH, ok=(200,), allow=(404,), plan=f"resolve {who!r} to an object id")
    if c.dry_run:
        return "{" + who + " objectId}", who if "@" in who else "{" + who + " UPN}"
    body = resp.json() if resp.status_code == 200 else {}
    users = body.get("value", [body] if body.get("id") else [])
    if len(users) != 1:
        raise FabricError(f"could not resolve {who!r} to exactly one user (found {len(users)})")
    return users[0]["id"], users[0].get("userPrincipalName", who)


def grant_viewers(c: Client, ws_id: str, people: list[str], model_id: str | None, build: bool) -> None:
    log.info("Step 7: grant workspace Viewer to %s", ", ".join(people))
    url = f"{FABRIC_API}/workspaces/{ws_id}/roleAssignments"
    existing = {ra["principal"]["id"]: ra["role"] for ra in c.list_all(url, plan="existing role assignments")}
    for who in people:
        object_id, upn = resolve_user(c, who)
        if object_id in existing:
            log.info("  %s already has workspace role %s; unchanged", who, existing[object_id])
        else:
            c.call("POST", url, json_body={"principal": {"id": object_id, "type": "User"}, "role": "Viewer"},
                   ok=(200, 201), plan="only if the user has no workspace role yet")
            if not c.dry_run:
                log.info("  %s: Viewer", who)
        if build and model_id:
            c.call("POST", f"{POWERBI_API}/groups/{ws_id}/datasets/{model_id}/users", resource=RESOURCE_POWERBI,
                   json_body={"identifier": upn, "principalType": "User", "datasetUserAccessRight": "ReadExplore"},
                   ok=(200,), plan="Read + Build on the semantic model")
            if not c.dry_run:
                log.info("  %s: Build on the semantic model", who)


# ======================================================================================
# CLI
# ======================================================================================
def env_setting(name: str, env_file: Path = ENV_FILE) -> str | None:
    """A setting from the environment, else from the ignored .env file (KEY=value lines)."""
    if os.environ.get(name):
        return os.environ[name]
    if env_file.is_file():
        for line in env_file.read_text(encoding="utf-8").splitlines():
            key, sep, value = line.partition("=")
            if sep and key.strip() == name and value.strip():
                return value.strip()
    return None


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Load data/csv into a Fabric lakehouse and (optionally) deploy the 'Caldova Commercial' "
                    "Direct Lake semantic model. Idempotent; uses Azure CLI tokens (run 'az login' first).",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter)
    parser.add_argument("--dry-run", action="store_true",
                        help="print the planned calls and validate local files; no network access or az needed")
    parser.add_argument("--capacity", default=env_setting("FABRIC_CAPACITY"),
                        help="capacity display name (default: FABRIC_CAPACITY in the environment or .env)")
    parser.add_argument("--workspace", default="Caldova Sales Data", help="workspace display name")
    parser.add_argument("--lakehouse", default="CaldovaCommercial", help="lakehouse display name")
    parser.add_argument("--csv-dir", type=Path, default=CSV_DIR, help="folder with the generated CSV files")
    parser.add_argument("--skip-upload", action="store_true", help="skip step 4 (OneLake upload)")
    parser.add_argument("--skip-load", action="store_true", help="skip step 5 (Load Table)")
    parser.add_argument("--semantic-model", action="store_true",
                        help="step 6: create or update the semantic model from data/model/tmdl")
    parser.add_argument("--model-name", default="Caldova Commercial", help="semantic model display name")
    parser.add_argument("--direct-lake", choices=("sql", "onelake"), default="sql",
                        help="Direct Lake on the SQL analytics endpoint (works for workspace Viewers with SSO) "
                             "or Direct Lake on OneLake (Viewers then need ReadAll or a fixed-identity connection)")
    parser.add_argument("--model-source", choices=("tmdl", "tables"), default="tmdl",
                        help="'tables' = fallback: create a tables-only model from OneLake table URLs, then add "
                             "relationships and measures.dax in the web UI")
    parser.add_argument("--no-type-sync", action="store_true",
                        help="deploy TMDL column types as written instead of aligning them with the Delta schemas")
    parser.add_argument("--no-refresh", action="store_true", help="skip the refresh and verification after step 6")
    parser.add_argument("--grant", default="",
                        help="step 7: comma-separated users (display names, UPNs or object ids) to add as Viewers")
    parser.add_argument("--build-permission", action="store_true",
                        help="with --grant: also give Read + Build on the semantic model (Power BI REST API)")
    parser.add_argument("--onelake-endpoint", default=ONELAKE_GLOBAL,
                        help="OneLake DFS endpoint, e.g. https://swedencentral-onelake.dfs.fabric.microsoft.com")
    parser.add_argument("--timeout", type=int, default=900, help="seconds to wait for each long-running operation")
    parser.add_argument("-v", "--verbose", action="store_true", help="debug logging")
    args = parser.parse_args(argv)
    if not args.capacity:
        parser.error("name the Fabric capacity: set FABRIC_CAPACITY in .env (see .env.example) or pass --capacity")
    return args


def run(args: argparse.Namespace) -> None:
    c = Client(args.dry_run, args.timeout)
    endpoint = args.onelake_endpoint.rstrip("/")
    if args.dry_run:
        print("DRY-RUN: no network calls and no az. {placeholders} are resolved at run time.", flush=True)
    log.info("Validating local inputs")
    files = csv_files(args.csv_dir)
    if args.semantic_model and args.model_source == "tmdl" and args.dry_run:
        build_parts(c, args.direct_lake, "{workspaceId}", "{lakehouseId}", {}, endpoint, sync_types=False)

    capacity_id = find_capacity(c, args.capacity)
    ws_id = ensure_workspace(c, args.workspace, capacity_id)
    lh_id, lh_props = ensure_lakehouse(c, ws_id, args.lakehouse)
    schema = lh_props.get("defaultSchema")

    if args.skip_upload:
        log.info("Step 4: skipped (--skip-upload)")
    else:
        upload_csvs(c, ws_id, lh_id, files, endpoint)
    if args.skip_load:
        log.info("Step 5: skipped (--skip-load)")
    else:
        load_tables(c, ws_id, lh_id, schema)

    model_id = None
    if args.semantic_model:
        log.info("Step 6: semantic model %r (%s, Direct Lake on %s)", args.model_name, args.model_source,
                 "OneLake" if args.direct_lake == "onelake" or args.model_source == "tables" else "SQL")
        if args.model_source == "tables":
            model_id = deploy_model_from_tables(c, ws_id, lh_id, args.model_name, schema)
        else:
            if args.direct_lake == "sql" and not c.dry_run:
                lh_props = wait_for_sql_endpoint(c, ws_id, lh_id, lh_props)
            if args.direct_lake == "sql":
                sql_id = (lh_props.get("sqlEndpointProperties") or {}).get("id", "{sqlEndpointId}")
                resp = c.call("POST", f"{FABRIC_API}/workspaces/{ws_id}/sqlEndpoints/{sql_id}/refreshMetadata",
                              json_body={}, ok=(200, 202), plan="sync the new tables into the SQL analytics endpoint")
                synced = c.wait(resp, "refresh SQL endpoint metadata") or {}
                for status in synced.get("value", []):
                    log.info("    SQL endpoint table %s: %s", status.get("tableName"), status.get("status"))
            if c.dry_run:
                if not args.no_type_sync:
                    print(f"  DRY-RUN GET    {endpoint}/{{workspaceId}}?resource=filesystem&directory="
                          f"{{lakehouseId}}/Tables/<table>/_delta_log (x{len(TABLES)})"
                          "\n          -> read each Delta schema and align TMDL column data types", flush=True)
                parts = [{"path": p.relative_to(TMDL_DIR).as_posix()} for p in sorted(TMDL_DIR.rglob("*"))
                         if p.is_file() and p.suffix in (".tmdl", ".pbism")]
            else:
                parts = build_parts(c, args.direct_lake, ws_id, lh_id, lh_props, endpoint,
                                    sync_types=not args.no_type_sync)
            model_id = deploy_model(c, ws_id, args.model_name, parts)
        if not args.no_refresh:
            refresh_model(c, ws_id, model_id)
            if args.model_source == "tmdl":
                verify_model(c, ws_id, model_id)

    people = [p.strip() for p in args.grant.split(",") if p.strip()]
    if people:
        if args.build_permission and not model_id:
            found = find_by_name(c.list_all(f"{FABRIC_API}/workspaces/{ws_id}/semanticModels",
                                            plan=f"look for semantic model {args.model_name!r}"), args.model_name)
            model_id = found["id"] if found else ("{modelId}" if c.dry_run else None)
            if not model_id:
                log.warning("  --build-permission: model %r not found; granting Viewer only", args.model_name)
        grant_viewers(c, ws_id, people, model_id, args.build_permission)

    log.info("Done%s. Workspace %s, lakehouse %s%s.", " (dry run)" if args.dry_run else "", ws_id, lh_id,
             f", semantic model {model_id}" if model_id else "")


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    logging.basicConfig(level=logging.DEBUG if args.verbose else logging.INFO,
                        format="%(asctime)s %(levelname)-7s %(message)s", datefmt="%H:%M:%S", stream=sys.stdout)
    try:
        run(args)
    except FabricError as exc:
        log.error("%s", exc)
        return 1
    except KeyboardInterrupt:
        log.error("interrupted")
        return 130
    return 0


if __name__ == "__main__":
    sys.exit(main())
