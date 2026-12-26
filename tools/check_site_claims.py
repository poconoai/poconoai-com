#!/usr/bin/env python3
"""Two checks for poconoai.com, run before every publish (v420; compliance evidence session 5, gates A11 and the
"no customer material on the site" check). Standard library only.

    python3 tools/check_site_claims.py                    # both checks; exit 1 on a problem
    python3 tools/check_site_claims.py --inventory ../claims.csv   # also list every assurance statement (write it OUTSIDE
                                                          # the site: with .nojekyll every file here is public)

1. CLAIMS. Every page a visitor can open is read as a visitor reads it (scripts, styles and comments dropped; the
   meta description kept, because search engines show it). A PROHIBITED phrase (Marc's list: "HIPAA compliant",
   "HIPAA certified", "guarantees privilege", "eliminates liability", "audit-proof", and the like) fails the check
   unless the sentence negates it ("we do not claim ... tamper-proof") or quotes it (a change note quoting old copy).
   Assurance words (tamper-evident, signed, encrypted, verified, nothing leaves, ...) are not failures: they are
   listed, page by page, in the inventory, for the claims owner to bound by product, evidence, build and period.
2. EVIDENCE ASSETS. Only the curated fictional samples may be served: every file under evidence-samples/ must be
   listed in evidence-samples/SAMPLES.json with the same SHA-256, every sample zip must say it is a fictional
   sample, and nowhere in the site may there be a private key, a database file, a log, or an evidence package that
   is not on that list.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import html
import io
import json
import re
import sys
import zipfile
from pathlib import Path

SITE = Path(__file__).resolve().parents[1]
SKIP_DIRS = {".git", "achive", "archive", "node_modules", "tools", "partials", "docs"}

PROHIBITED = [
    r"hipaa[- ]compliant", r"hipaa[- ]certified", r"hipaa certification", r"guarantee[sd]? privilege",
    r"eliminates? liability", r"audit[- ]proofs?\b", r"tamper[- ]proof", r"unhackable", r"100% secure",
    r"soc ?2 (?:certified|compliant)", r"certified (?:secure|compliant)", r"breach[- ]proof",
    # W-453: the program never removes an audit entry, and its record has been hash-chained since November 2026
    r"90[- ]day (?:on-device |append-only |reviewable |immutable |local )*(?:retention|audit)", r"tamper-evident: stage 2",
    r"hash[- ]chain(?:ed|ing)?: stage 2",
]
ASSURANCE = [
    "tamper-evident", "hash-chained", "hash chain", "signed", "signature", "encrypted", "encryption", "verified",
    "verifiable", "immutable", "nothing leaves", "zero exfiltration", "zero telemetry", "air-gapped", "air gap",
    "hipaa", "soc 2", "compliant", "compliance", "certified", "guarantee", "secure", "audit-ready", "offline",
]
NEGATION = re.compile(r"\b(not|never|no|nothing|don[’']t|do not|does not|isn[’']t|is not|cannot|without|nor|neither|"
                      r"instead of|rather than|avoid|prohibited|banned|replaced|asserted|formerly|prior copy|"
                      r"used to)\b|→", re.I)
QUOTES = re.compile(r"[“\"‘][^”\"’]{0,160}[”\"’]")
SENTENCE = re.compile(r"(?<=[.!?])\s+")


def pages() -> list[Path]:
    out = []
    for p in sorted(SITE.rglob("*.html")):
        rel = p.relative_to(SITE)
        if rel.parts[0] in SKIP_DIRS or any(part.startswith(".") for part in rel.parts):
            continue
        out.append(p)
    return out


def visible_text(raw: str) -> str:
    desc = " ".join(re.findall(r'<meta name="description" content="([^"]*)"', raw))
    body = re.sub(r"<script\b.*?</script>|<style\b.*?</style>|<!--.*?-->", " ", raw, flags=re.S | re.I)
    body = re.sub(r"<[^>]+>", " ", body)
    return re.sub(r"\s+", " ", html.unescape(desc + ". " + body)).strip()


def check_claims(inventory: Path | None) -> list[str]:
    problems, rows = [], []
    for page in pages():
        text = visible_text(page.read_text(encoding="utf-8", errors="replace"))
        rel = page.relative_to(SITE).as_posix()
        for sentence in SENTENCE.split(text):
            low = sentence.lower()
            unquoted = QUOTES.sub(" ", sentence)
            question = sentence.rstrip().endswith("?")     # an FAQ question is not a claim; its answer is read
            for pat in PROHIBITED:
                if not question and re.search(pat, low) and re.search(pat, unquoted.lower()) and not NEGATION.search(unquoted):
                    problems.append(f"{rel}: prohibited claim ({pat}): {sentence[:220]}")
            for term in ASSURANCE:
                if term in low:
                    rows.append({"page": rel, "term": term, "negated": bool(NEGATION.search(unquoted)),
                                 "statement": sentence[:300]})
    if inventory:
        with inventory.open("w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=["page", "term", "negated", "statement"])
            w.writeheader()
            w.writerows(rows)
    return problems


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def check_assets() -> list[str]:
    problems = []
    folder = SITE / "evidence-samples"
    allowed: dict[str, str] = {}
    if folder.is_dir():
        try:
            m = json.loads((folder / "SAMPLES.json").read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            return [f"evidence-samples/SAMPLES.json unreadable: {exc}"]
        allowed[m["signing_key"]["file"]] = m["signing_key"]["sha256"]
        allowed[m["checker"]["file"]] = m["checker"]["sha256"]
        for s in m["samples"]:
            if s.get("is_fictional_sample") is not True:
                problems.append(f"SAMPLES.json: {s.get('package_id')} is not marked fictional")
            for f in s["files"].values():
                allowed[f["name"]] = f["sha256"]
        for p in sorted(folder.iterdir()):
            if p.name == "SAMPLES.json":
                continue
            if p.name not in allowed:
                problems.append(f"evidence-samples/{p.name}: not on the allowlist (SAMPLES.json)")
            elif _sha(p) != allowed[p.name]:
                problems.append(f"evidence-samples/{p.name}: SHA-256 differs from SAMPLES.json")
            if p.suffix == ".zip":
                with zipfile.ZipFile(p) as z:
                    root = z.namelist()[0].split("/")[0]
                    manifest = json.loads(z.read(f"{root}/manifest.json"))
                if manifest.get("is_fictional_sample") is not True:
                    problems.append(f"evidence-samples/{p.name}: the package does not say it is a fictional sample")
    for p in SITE.rglob("*"):
        rel = p.relative_to(SITE)
        if not p.is_file() or rel.parts[0] == ".git":
            continue
        name = p.name.lower()
        if name.endswith((".key", ".sqlite", ".sqlite3", ".db", ".log", ".pgdump")) or name in {"current.key", ".env"}:
            problems.append(f"{rel}: a key, database, log or settings file must never be on the site")
        if p.suffix.lower() in {".pem", ".txt", ".json", ".js", ".html", ".md"} and p.stat().st_size < 5_000_000:
            body = p.read_text(encoding="utf-8", errors="replace")
            for block in re.findall(r"-----BEGIN ([A-Z ]*)PRIVATE KEY-----\s*[A-Za-z0-9+/=\s]{40,}", body):
                problems.append(f"{rel}: holds a private key")
        # v427 (simulation round 1): investor material is never served. A data room, a deck or a forecast at the
        # site's root (or in private/, which GitHub Pages serves like any other folder) is downloadable by anyone.
        if rel.parts[0] == "private" or re.search(r"(data[_ -]?room|investor[_ -]?deck|financial[_ -]?forecast|"
                                                  r"cap[_ -]?table|term[_ -]?sheet)", name):
            problems.append(f"{rel}: investor material must never be on the site (it is served to anyone)")
        if p.suffix.lower() == ".zip" and rel.parts[0] != "evidence-samples":
            try:
                with zipfile.ZipFile(p) as z:
                    if any(n.endswith("/manifest.json") for n in z.namelist()) and any(
                            b'"schema":"pocono-ai/evidence-package' in z.read(n) for n in z.namelist()
                            if n.endswith("/manifest.json")):
                        problems.append(f"{rel}: an evidence package outside evidence-samples/ (never on the site)")
            except zipfile.BadZipFile:
                pass
    return problems


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--inventory", default=None, help="write every assurance statement found to this CSV")
    args = ap.parse_args(argv)
    problems = check_claims(Path(args.inventory) if args.inventory else None) + check_assets()
    for p in problems:
        print(p)
    print(f"{len(pages())} pages read; {len(problems)} problem(s).")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
