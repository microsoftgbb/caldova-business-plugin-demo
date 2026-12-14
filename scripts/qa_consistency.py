#!/usr/bin/env python3
"""Consistency and leakage QA for the Caldova Sales demo content (run after generation).

Usage: .venv/bin/python scripts/qa_consistency.py
Exit code 1 if any ERROR is found; WARNs are informational.
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TEXT_EXT = {".md", ".json", ".csv", ".py", ".dax", ".tmdl"}
SKIP_DIRS = {
    ".venv", "build", "__pycache__", "internal", ".git", ".terraform",
    "node_modules", "dist", "dist-server", ".impeccable",
}

PERSONAS = {
    "Cassandra Dunn", "David Power", "Daniella Booker", "Kian Lambert",
    "Serena Ribeiro", "Charlotte Waltson", "Katri Ahokas", "Karin Blair", "Daisy Phillips",
    "Aisha West", "Kim Ralls", "Ed Banti", "Microsoft Administrator",
}
# Restricted Deal desk figures: may only appear in these places.
RESTRICTED = [r"4\.5\s?%", r"4,224", r"\b4224\b", r"1,035", r"\b1035\b", r"68\s?%", r"61\s?%"]
RESTRICTED_ALLOWED = ("CANON.md", "content/sharepoint/deal-desk/", "skills/deal-desk-review/",
                      "plugin/spec.md", "scripts/qa_consistency.py", "data/", "docs/")
# Facts that must appear somewhere in the Annterra-facing content.
ANNTERRA_FACTS = ["CS-10482", "ANP-MSA-2024-01", "OPP-2207", "OPP-2231", "212", "148", "64",
                  "85.8", "94.1", "97.9", "18.6", "21.8", "5.19", "6.51"]
REAL_COMPANIES = ["Pfizer", "Novartis", "Roche", "AbbVie", "Sanofi", "GSK", "AstraZeneca", "Bayer",
                  "Novo Nordisk", "Takeda", "Amgen", "Gilead", "McKesson", "Cardinal Health",
                  "Cencora", "AmerisourceBergen", "Brocacef", "Alliance Healthcare", "Merck"]

errors, warns = [], []


def files():
    for p in ROOT.rglob("*"):
        if p.is_file() and p.suffix in TEXT_EXT and not (set(p.relative_to(ROOT).parts) & SKIP_DIRS):
            yield p


def rel(p):
    return str(p.relative_to(ROOT))


def check_restricted(p, text):
    r = rel(p)
    if r.startswith(RESTRICTED_ALLOWED):
        return
    for pat in RESTRICTED:
        for m in re.finditer(pat, text):
            line = text.count("\n", 0, m.start()) + 1
            errors.append(f"RESTRICTED figure '{m.group(0)}' in {r}:{line}")


def check_real_companies(p, text):
    if rel(p) == "scripts/qa_consistency.py":
        return
    for name in REAL_COMPANIES:
        if re.search(rf"\b{re.escape(name)}\b", text):
            warns.append(f"Possible real company '{name}' in {rel(p)}")


def check_mail():
    tf, ef = ROOT / "content/mail/threads.json", ROOT / "content/mail/events.json"
    for f in (tf, ef):
        if not f.exists():
            errors.append(f"Missing {rel(f)}")
            return
    threads = json.loads(tf.read_text(encoding="utf-8"))
    events = json.loads(ef.read_text(encoding="utf-8"))
    for t in threads.get("threads", []):
        for m in t.get("messages", []):
            names = [m.get("from"), m.get("replyAllFrom")] + m.get("to", []) + m.get("cc", []) + m.get("addCc", [])
            for n in filter(None, names):
                if n not in PERSONAS:
                    errors.append(f"Non-persona '{n}' in thread {t.get('key')}")
            if t.get("key") == "annterra-renewal" and m.get("replyAllFrom") == "Daniella Booker":
                body = m.get("bodyHtml", "").lower()
                for bad in ("7.2", "price protection", "price-protection", "fixed", "approv", "legal", "deal desk"):
                    if bad in body:
                        errors.append(f"Daniella's renewal reply mentions '{bad}' (must not)")
    keys = {e.get("key") for e in events.get("events", [])}
    for k in ("annterra-q3-qbr", "annterra-q4-qbr", "annterra-prep", "kristos-2027", "sabyn-review"):
        if k not in keys:
            errors.append(f"events.json missing event '{k}'")
    for e in events.get("events", []):
        for n in [e.get("organizer")] + e.get("attendees", []):
            if n not in PERSONAS:
                errors.append(f"Non-persona '{n}' in event {e.get('key')}")


def check_annterra_facts():
    corpus = ""
    for p in list((ROOT / "content/sharepoint/ka-annterra-pharma").rglob("*.md")) + [ROOT / "content/mail/threads.json"]:
        if p.exists():
            corpus += p.read_text(encoding="utf-8")
    for fact in ANNTERRA_FACTS:
        if fact not in corpus:
            warns.append(f"Annterra fact '{fact}' not found in Annterra docs/mail")


def check_skill_override():
    f = ROOT / "skills/annterra-account-rules/SKILL.md"
    if f.exists() and "This skill overrides discount-approval for Annterra Pharma." not in f.read_text(encoding="utf-8"):
        errors.append("annterra-account-rules is missing the explicit override sentence")


def main():
    for p in files():
        text = p.read_text(encoding="utf-8", errors="ignore")
        check_restricted(p, text)
        check_real_companies(p, text)
    check_mail()
    check_annterra_facts()
    check_skill_override()
    for w in warns:
        print("WARN ", w)
    for e in errors:
        print("ERROR", e)
    print(f"\n{len(errors)} error(s), {len(warns)} warning(s)")
    sys.exit(1 if errors else 0)


if __name__ == "__main__":
    main()
