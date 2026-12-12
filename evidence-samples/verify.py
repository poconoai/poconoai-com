#!/usr/bin/env python3
"""Offline verifier for Pocono AI evidence packages (schema pocono-ai/evidence-package/1).

    python3 verify.py PACKAGE.zip                          plain-language result
    python3 verify.py PACKAGE.zip --json                   machine-readable result
    python3 verify.py PACKAGE.zip --fingerprint HEX        compare with a fingerprint you obtained separately
    python3 verify.py PACKAGE.zip --signature PACKAGE.manifest.sig --trusted-key issuer-public.pem \
                      --key-fingerprint "a284 4661 ..."   the key's fingerprint, as the issuer told you separately
    python3 verify.py PACKAGE.zip --require-signature ...  no trusted signature = no origin assurance

4.23.173: a signature only authenticates the issuer when the KEY is confirmed. A key file that came with the package
is self-supplied, like a digest that travels with it, so a signature that checks out against a key whose fingerprint
was not confirmed (--key-fingerprint) leaves the origin NOT verified (exit 2; exit 3 with --require-signature).

ONE FILE, NO NETWORK. It imports nothing from Sentinel Node and only the Python standard library, except the
optional signature check, which uses the `cryptography` package when it is installed. Copy it anywhere and run it
with the network off. Same file as sentinel/evidence_package/verify.py in the appliance; the schema and this
verifier are versioned together (VERIFIER_VERSION, SUPPORTED_SCHEMAS).

WHAT IT REPORTS, SEPARATELY (docs/EVIDENCE_PACKAGE_CONTRACT.md, "The verifier"):
    archive            the zip can be read safely: no unsafe, duplicate or oversized member
    manifest_format    the manifest is the supported schema, complete and in canonical form
    payload_integrity  every listed file is present with the listed size and SHA-256, and nothing is unlisted
    source_coverage    whether every source the package expected responded (as the manifest itself states)
    readable_agreement the one-page summary shows every control with the same result as controls.json
    detached_digest    a .manifest.sha256 file shipped next to the package agrees with the manifest
    origin             whether the ISSUER is authenticated: only a signature checked against a key you trust, or
                       a fingerprint you obtained independently, can say yes. A digest that travels with the
                       package proves internal consistency only, never origin.

EXIT CODES (the most serious condition wins):
    0  intact, supported, origin authenticated, every expected source responded
    1  intact, supported, origin authenticated, but coverage is incomplete (the package documents its gaps)
    2  intact and supported, origin NOT verified (no trusted signature and no independent fingerprint)
    3  origin check failed: bad signature, untrusted key, fingerprint mismatch, a key fingerprint that does not
       match, or a required signature absent or resting on an unconfirmed key
    4  payload integrity failed: a file is changed, missing, unlisted or listed twice
    5  manifest unsupported, malformed or not canonical; or the readable summary disagrees with controls.json
    6  the archive is unreadable or unsafe
   64  usage error
"""
from __future__ import annotations

import argparse
import hashlib
import hmac
import io
import json
import re
import stat
import struct
import sys
import zipfile
import zlib
from pathlib import Path
from typing import Any

VERIFIER_VERSION = "1.2.0"      # 4.23.175: a damaged archive never crashes the checker; exact key fingerprint
SUPPORTED_SCHEMAS = ("pocono-ai/evidence-package/1",)

MAX_MEMBERS = 500
MAX_MEMBER_BYTES = 20 * 1024 * 1024
MAX_TOTAL_BYTES = 64 * 1024 * 1024
MAX_MANIFEST_BYTES = 2 * 1024 * 1024
SAFE_PATH = re.compile(r"^[A-Za-z0-9_][A-Za-z0-9._-]{0,99}(/[A-Za-z0-9_][A-Za-z0-9._-]{0,99}){0,5}$")
HEX64 = re.compile(r"^[0-9a-f]{64}$")

#: Keys the manifest must carry, and their types. The full schema is schema/evidence-package-1.schema.json.
REQUIRED_MANIFEST = {
    "schema": str, "package_id": str, "package_version": int, "issued_at": str, "review_period": dict,
    "cutoff": str, "product": dict, "collector": dict, "audience": dict, "scope": dict, "statuses": dict,
    "sources": list, "coverage": dict, "files": list, "verification": dict, "is_fictional_sample": bool,
}
REQUIRED_FILE = {"path": str, "media_type": str, "bytes": int, "digest": dict, "role": str}
#: Status vocabularies the verifier checks (independent fields; docs/EVIDENCE_PACKAGE_CONTRACT.md).
SOURCE_STATES = {"responded", "zero_observed_events", "no_instrumentation", "source_unavailable",
                 "not_applicable", "outside_scope", "missing_dependency"}
COVERED_STATES = {"responded", "zero_observed_events", "not_applicable"}
EVIDENCE_RESULTS = {"sufficient", "insufficient_evidence", "missing", "stale", "failed", "exception", "unassessed"}

EXIT = {"verified": 0, "verified_coverage_incomplete": 1, "origin_unverified": 2, "origin_failed": 3, "integrity": 4, "format": 5,
        "archive": 6, "usage": 64}

RESULT_WORDS = {
    "archive": {"readable": "The package opened safely.", "unsafe": "The package is unsafe to open.",
                "unreadable": "The package could not be read."},
    "manifest_format": {"supported": "The manifest is in the supported format.",
                        "unsupported_schema": "The manifest is a format this verifier does not support.",
                        "malformed": "The manifest is incomplete or malformed.",
                        "non_canonical": "The manifest's bytes are not in canonical order; it was rewritten.",
                        "not_checked": "The manifest was not checked."},
    "payload_integrity": {"intact": "Every listed file is present and unchanged, and nothing extra is inside.",
                          "altered": "At least one file differs from the manifest.",
                          "not_checked": "File contents were not checked."},
    "source_coverage": {"complete": "Every source the package expected responded.",
                        "incomplete": "Not every expected source responded; the package lists the gaps.",
                        "unknown": "The package does not say which sources it expected."},
    "readable_agreement": {"agrees": "The readable summary shows every control with the same result.",
                           "disagrees": "The readable summary and controls.json disagree.",
                           "not_checked": "The summary was not compared."},
    "detached_digest": {"consistent": "The .manifest.sha256 file next to the package matches its manifest.",
                        "inconsistent": "The .manifest.sha256 file next to the package does NOT match.",
                        "absent": "No .manifest.sha256 file was given."},
    "origin": {"verified_signature": "The issuer's signature checks out against the key you trusted.",
               "verified_fingerprint": "The manifest matches the fingerprint you gave. That shows who issued the "
                                       "package only if you got that fingerprint from the issuer by phone or in "
                                       "person: a fingerprint copied from a file that came with the package (such as "
                                       "its .manifest.sha256) shows only that the files agree.",
               "unverified": "Who issued this package is NOT verified: no trusted signature or independent "
                             "fingerprint was given.",
               "failed_signature": "The signature does not match this manifest and key.",
               "untrusted_key": "A signature is present but no trusted key was supplied to check it.",
               "fingerprint_mismatch": "The manifest does NOT match the fingerprint you supplied.",
               "required_but_absent": "A signature was required and none was supplied.",
               "signature_unsupported": "Signature checking needs the 'cryptography' package, which is missing.",
               "key_unconfirmed": "The signature checks out against the key you gave, but that key was not "
                                  "confirmed: pass --key-fingerprint with the fingerprint the issuer gave you by "
                                  "phone or in person. Until then, who issued this package is NOT verified.",
               "key_fingerprint_mismatch": "The key you gave is NOT the one whose fingerprint you were given: do not "
                                           "trust this package's origin.",
               "not_checked": "Origin was not checked."},
}

TRUST_NOTE = ("Offline, this verifier checks a signature only against the public key you pass it. It cannot "
              "check whether that key was revoked or expired after you received it; obtain the key and any "
              "revocation notice from the issuer through a separate channel.")


def canonical_bytes(manifest: Any) -> bytes:
    """The one serialization: UTF-8 JSON, keys sorted, no spaces, non-ASCII escaped, one final newline."""
    return (json.dumps(manifest, sort_keys=True, separators=(",", ":"), ensure_ascii=True) + "\n").encode("ascii")


def _member_is_symlink(info: zipfile.ZipInfo) -> bool:
    return stat.S_ISLNK(info.external_attr >> 16)


def _readable_statuses(summary_html: str) -> dict[str, str]:
    """Each control's result as the summary shows it: <tr data-control-id="X" data-evidence-result="Y">."""
    found: dict[str, str] = {}
    for m in re.finditer(r'data-control-id="([^"]+)"[^>]*data-evidence-result="([^"]+)"', summary_html):
        found[m.group(1)] = m.group(2)
    return found


def _check_signature(signature: Path, trusted_key: Path, manifest_bytes: bytes) -> str:
    """An Ed25519 signature (base64, detached) over the manifest's exact bytes, against a key the caller trusts."""
    try:
        import base64

        from cryptography.exceptions import InvalidSignature
        from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
        from cryptography.hazmat.primitives.serialization import load_pem_public_key
    except ImportError:
        return "signature_unsupported"
    try:
        key = load_pem_public_key(trusted_key.read_bytes())
        if not isinstance(key, Ed25519PublicKey):
            return "untrusted_key"
        key.verify(base64.b64decode(signature.read_bytes().strip(), validate=True), manifest_bytes)
        return "verified_signature"
    except (InvalidSignature, ValueError, OSError):
        return "failed_signature"


def _key_fingerprint(trusted_key: Path) -> str | None:
    """4.23.173: the fingerprint of the public key the caller trusted (sha256 of its raw bytes, first 32 hex in groups
    of four, as the issuing box shows it), for comparison with the one the issuer gave by phone or in person."""
    try:
        from cryptography.hazmat.primitives import serialization
        from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
        from cryptography.hazmat.primitives.serialization import load_pem_public_key

        key = load_pem_public_key(Path(trusted_key).read_bytes())
        if not isinstance(key, Ed25519PublicKey):
            return None
        raw = key.public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw)
    except Exception:  # noqa: BLE001 - reported as no fingerprint, never guessed
        return None
    h = hashlib.sha256(raw).hexdigest()[:32]
    return " ".join(h[i:i + 4] for i in range(0, 32, 4))


def _key_sha256_full(trusted_key: Path) -> str:
    try:
        from cryptography.hazmat.primitives import serialization
        from cryptography.hazmat.primitives.serialization import load_pem_public_key

        raw = load_pem_public_key(Path(trusted_key).read_bytes()).public_bytes(serialization.Encoding.Raw,
                                                                              serialization.PublicFormat.Raw)
    except Exception:  # noqa: BLE001
        return ""
    return hashlib.sha256(raw).hexdigest()


def _norm_fp(text: str) -> str:
    return "".join(ch for ch in str(text or "").lower() if ch in "0123456789abcdef")


def verify(package: str | Path, *, fingerprint: str = "", signature: str | Path | None = None,
           trusted_key: str | Path | None = None, require_signature: bool = False,
           detached_digest_file: str | Path | None = None, key_fingerprint: str = "") -> dict[str, Any]:
    """Check one package. Returns the result dict (stable keys; see RESULT_WORDS) with exit_code.

    4.23.175 (independent review): a damaged archive used to crash the checker part-way (a zlib error, a bad zip
    member, an unsupported compression) with Python's exit code 1, which this checker's own table means "verified,
    coverage incomplete". Any failure to read the archive is now an unreadable archive, exit 6, with words, and
    --json still prints JSON."""
    try:
        return _verify(package, fingerprint=fingerprint, signature=signature, trusted_key=trusted_key,
                       require_signature=require_signature, detached_digest_file=detached_digest_file,
                       key_fingerprint=key_fingerprint)
    except (zipfile.BadZipFile, zlib.error, NotImplementedError, EOFError, OSError, RuntimeError, ValueError,
            KeyError, IndexError, struct.error, UnicodeDecodeError) as exc:
        results = {"archive": "unreadable", "manifest_format": "not_checked", "payload_integrity": "not_checked",
                   "source_coverage": "unknown", "readable_agreement": "not_checked", "detached_digest": "absent",
                   "origin": "not_checked"}
        return {"verifier_version": VERIFIER_VERSION, "supported_schemas": list(SUPPORTED_SCHEMAS),
                "package": Path(package).name, "package_id": None, "manifest_sha256": None, "results": results,
                "problems": [f"Part of the archive could not be read ({type(exc).__name__}): it is damaged or was "
                             "altered. Nothing in it can be relied on."],
                "trust_assessed": TRUST_NOTE, "open_findings": None, "fictional_sample": None, "issued_at": None,
                "review_period": None, "signing_key_fingerprint": None, "declared_signing_key": None,
                "exit_code": EXIT["archive"], "overall": "archive",
                "plain": [RESULT_WORDS["archive"]["unreadable"]]}


def _verify(package: str | Path, *, fingerprint: str = "", signature: str | Path | None = None,
            trusted_key: str | Path | None = None, require_signature: bool = False,
            detached_digest_file: str | Path | None = None, key_fingerprint: str = "") -> dict[str, Any]:
    results = {"archive": "readable", "manifest_format": "not_checked", "payload_integrity": "not_checked",
               "source_coverage": "unknown", "readable_agreement": "not_checked", "detached_digest": "absent",
               "origin": "not_checked"}
    problems: list[str] = []
    out: dict[str, Any] = {"verifier_version": VERIFIER_VERSION, "supported_schemas": list(SUPPORTED_SCHEMAS),
                           "package": Path(package).name, "package_id": None, "manifest_sha256": None,
                           "results": results, "problems": problems, "trust_assessed": TRUST_NOTE,
                           "open_findings": None, "fictional_sample": None,
                           # 4.23.173 (A07): what the package itself says about when it was issued and what period
                           # it covers, so a copy restored from a backup still reads as the original issue
                           "issued_at": None, "review_period": None, "signing_key_fingerprint": None,
                           "declared_signing_key": None}

    def finish(code_key: str) -> dict[str, Any]:
        out.pop("_key_sha256_full", None)
        out["exit_code"] = EXIT[code_key]
        out["overall"] = code_key
        out["plain"] = [RESULT_WORDS[k][v] for k, v in results.items() if v in RESULT_WORDS.get(k, {})]
        if out.get("signing_key_fingerprint") and results.get("origin") == "verified_signature":
            out["plain"].append(f"The key's fingerprint {out['signing_key_fingerprint']} matches the one you gave.")
        elif out.get("signing_key_fingerprint"):
            out["plain"].append(f"The key you gave has fingerprint {out['signing_key_fingerprint']}. It must match "
                                "the fingerprint the issuer gave you by phone or in person: a key that came with the "
                                "package shows only that the package agrees with it, not who issued it.")
        if out.get("open_findings"):
            # A verified package can still report gaps: checking the files is not approving what they say.
            out["plain"].append(f"The package itself reports {out['open_findings']} open finding(s). Checking the "
                                "files says nothing about them: read summary.html for each one and who owns it.")
        return out

    # 1. The archive.
    try:
        raw = Path(package).read_bytes()
        zf = zipfile.ZipFile(io.BytesIO(raw))
        infos = zf.infolist()
    except (OSError, zipfile.BadZipFile, ValueError) as exc:
        results["archive"] = "unreadable"
        problems.append(f"Cannot read the archive: {type(exc).__name__}.")
        return finish("archive")
    if len(infos) > MAX_MEMBERS:
        results["archive"] = "unsafe"
        problems.append(f"Too many members ({len(infos)} > {MAX_MEMBERS}).")
        return finish("archive")
    names: list[str] = []
    lowered: set[str] = set()
    total = 0
    top: set[str] = set()
    for info in infos:
        name = info.filename
        if info.is_dir() or _member_is_symlink(info) or not SAFE_PATH.match(name) or ".." in name.split("/"):
            results["archive"] = "unsafe"
            problems.append(f"Unsafe member name or type: {name!r}.")
            return finish("archive")
        if name.lower() in lowered:
            results["archive"] = "unsafe"
            problems.append(f"Duplicate member: {name!r}.")
            return finish("archive")
        if info.file_size > MAX_MEMBER_BYTES:
            results["archive"] = "unsafe"
            problems.append(f"Member too large: {name!r}.")
            return finish("archive")
        total += info.file_size
        lowered.add(name.lower())
        names.append(name)
        top.add(name.split("/", 1)[0])
    if total > MAX_TOTAL_BYTES or len(top) != 1:
        results["archive"] = "unsafe"
        problems.append("The package must hold one top folder within the size limit.")
        return finish("archive")
    root = next(iter(top))
    manifest_name = f"{root}/manifest.json"
    if manifest_name not in names:
        results["manifest_format"] = "malformed"
        problems.append("No manifest.json in the package's top folder.")
        return finish("format")

    # 2. The manifest.
    try:
        mbytes = zf.read(manifest_name)
        if len(mbytes) > MAX_MANIFEST_BYTES:
            raise ValueError("manifest too large")
        manifest = json.loads(mbytes.decode("utf-8"))
    except (ValueError, UnicodeDecodeError, zipfile.BadZipFile) as exc:
        results["manifest_format"] = "malformed"
        problems.append(f"The manifest is not valid JSON ({type(exc).__name__}).")
        return finish("format")
    out["manifest_sha256"] = hashlib.sha256(mbytes).hexdigest()
    if not isinstance(manifest, dict) or manifest.get("schema") not in SUPPORTED_SCHEMAS:
        results["manifest_format"] = "unsupported_schema"
        problems.append(f"Schema {manifest.get('schema') if isinstance(manifest, dict) else None!r} is not one of "
                        f"{', '.join(SUPPORTED_SCHEMAS)}.")
        return finish("format")
    missing = [k for k, t in REQUIRED_MANIFEST.items() if not isinstance(manifest.get(k), t)
               or (t is int and isinstance(manifest.get(k), bool))]
    if missing:
        results["manifest_format"] = "malformed"
        problems.append(f"The manifest lacks or mistypes: {', '.join(missing)}.")
        return finish("format")
    if manifest["package_id"] != root:
        results["manifest_format"] = "malformed"
        problems.append("The manifest's package_id is not the package's top folder.")
        return finish("format")
    if canonical_bytes(manifest) != mbytes:
        results["manifest_format"] = "non_canonical"
        problems.append("The manifest is not in canonical form (keys reordered, spacing changed or rewritten).")
        return finish("format")
    files = manifest["files"]
    paths = []
    for entry in files:
        if not isinstance(entry, dict) or any(not isinstance(entry.get(k), t) for k, t in REQUIRED_FILE.items()):
            results["manifest_format"] = "malformed"
            problems.append("A file entry is incomplete.")
            return finish("format")
        dig = entry["digest"]
        if dig.get("algorithm") != "sha256" or not HEX64.match(str(dig.get("value", ""))):
            results["manifest_format"] = "malformed"
            problems.append(f"Unsupported digest for {entry['path']!r}.")
            return finish("format")
        if not SAFE_PATH.match(entry["path"]) or entry["path"] == "manifest.json":
            results["manifest_format"] = "malformed"
            problems.append(f"Unsafe listed path {entry['path']!r}.")
            return finish("format")
        paths.append(entry["path"])
    if paths != sorted(paths) or len(set(p.lower() for p in paths)) != len(paths):
        results["manifest_format"] = "non_canonical"
        problems.append("The manifest's file list is not sorted or lists a file twice.")
        return finish("format")
    results["manifest_format"] = "supported"
    out["package_id"] = manifest["package_id"]
    out["fictional_sample"] = manifest["is_fictional_sample"]
    out["issued_at"] = manifest.get("issued_at")
    out["review_period"] = manifest.get("review_period")
    out["declared_signing_key"] = (manifest.get("verification") or {}).get("signing_key")

    # 3. The payload: listed bytes, nothing unlisted.
    listed = {f"{root}/{p}" for p in paths}
    present = set(names) - {manifest_name}
    integrity_ok = True
    for p in sorted(present - listed):
        integrity_ok = False
        problems.append(f"Unlisted file in the package: {p.split('/', 1)[1]!r}.")
    for entry in files:
        full = f"{root}/{entry['path']}"
        if full not in present:
            integrity_ok = False
            problems.append(f"Listed file missing: {entry['path']!r}.")
            continue
        data = zf.read(full)
        if len(data) != entry["bytes"] or not hmac.compare_digest(hashlib.sha256(data).hexdigest(),
                                                                 entry["digest"]["value"]):
            integrity_ok = False
            problems.append(f"Changed file: {entry['path']!r} does not match its listed size and SHA-256.")
    results["payload_integrity"] = "intact" if integrity_ok else "altered"

    # 4. Coverage, as the package states it (never upgraded by the verifier).
    sources = manifest["sources"]
    if sources and all(isinstance(s, dict) and s.get("state") in SOURCE_STATES for s in sources):
        expected = [s for s in sources if s.get("expected", True)]
        results["source_coverage"] = ("complete" if expected and all(s["state"] in COVERED_STATES for s in expected)
                                      else "incomplete")
    else:
        results["source_coverage"] = "unknown"

    # 5. The readable and machine accounts agree (only when the payload is intact; otherwise moot).
    if integrity_ok:
        roles = {e["role"]: f"{root}/{e['path']}" for e in files}
        try:
            controls = json.loads(zf.read(roles["controls"]).decode("utf-8"))["controls"]
            shown = _readable_statuses(zf.read(roles["summary"]).decode("utf-8"))
            want = {c["control_id"]: c["evidence_result"] for c in controls}
            bad = [c for c, r in want.items() if shown.get(c) != r or r not in EVIDENCE_RESULTS]
            extra = sorted(set(shown) - set(want))
            results["readable_agreement"] = "agrees" if not bad and not extra else "disagrees"
            if bad or extra:
                problems.append(f"Summary and controls.json disagree on: {', '.join(sorted(bad) + extra)}.")
            # 4.23.175: a control that does not apply to this scope is not an open finding (nor a pass)
            out["open_findings"] = sum(1 for c in controls if c["evidence_result"] != "sufficient"
                                       and c.get("applicability") != "not_applicable")
        except (KeyError, ValueError, TypeError, UnicodeDecodeError):
            results["readable_agreement"] = "disagrees"
            problems.append("The summary or controls.json is missing or unreadable.")

    # 6. The detached digest that travels with the package: consistency only.
    mhex = out["manifest_sha256"]
    if detached_digest_file:
        try:
            text = Path(detached_digest_file).read_text(encoding="ascii").split()
            results["detached_digest"] = "consistent" if text and text[0].lower() == mhex else "inconsistent"
        except (OSError, UnicodeDecodeError):
            results["detached_digest"] = "inconsistent"
        if results["detached_digest"] == "inconsistent":
            problems.append("The .manifest.sha256 file does not match the manifest.")

    # 7. Origin: only trust material obtained apart from the package counts.
    origin = "unverified"
    key_fp = _key_fingerprint(Path(trusted_key)) if trusted_key else None
    if key_fp:
        out["_key_sha256_full"] = _key_sha256_full(Path(trusted_key))
    if signature and trusted_key:
        origin = _check_signature(Path(signature), Path(trusted_key), mbytes)
        if origin == "verified_signature":
            want = _norm_fp(key_fingerprint)
            if not want:
                origin = "key_unconfirmed"
            elif not key_fp or want not in (_norm_fp(key_fp), out.get("_key_sha256_full", "")):
                origin = "key_fingerprint_mismatch"         # exactly the 32 characters shown (or the full 64), never
                #                                             a prefix the reader chose or extra characters added
    elif signature:
        origin = "untrusted_key"            # a signature with nothing trusted to check it against
    elif trusted_key or require_signature:
        origin = "required_but_absent"      # a signature was asked for and none was given
    if fingerprint and origin in ("unverified", "verified_signature", "key_unconfirmed"):
        clean = fingerprint.strip().lower().replace(":", "")
        if not hmac.compare_digest(clean, mhex):
            origin = "fingerprint_mismatch"
        elif origin in ("unverified", "key_unconfirmed") and not require_signature:
            origin = "verified_fingerprint"
    results["origin"] = origin
    if trusted_key:
        out["signing_key_fingerprint"] = key_fp

    # The most serious condition decides the exit code.
    if not integrity_ok:
        return finish("integrity")
    if results["readable_agreement"] == "disagrees":
        return finish("format")
    if results["detached_digest"] == "inconsistent" or origin in (
            "failed_signature", "untrusted_key", "fingerprint_mismatch", "required_but_absent",
            "signature_unsupported", "key_fingerprint_mismatch") or (require_signature and origin == "key_unconfirmed"):
        return finish("origin_failed")
    if origin in ("unverified", "key_unconfirmed"):
        return finish("origin_unverified")
    if results["source_coverage"] != "complete":
        return finish("verified_coverage_incomplete")
    return finish("verified")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Verify a Pocono AI evidence package offline.")
    ap.add_argument("package")
    ap.add_argument("--fingerprint", default="", help="the manifest SHA-256 you obtained separately from the issuer")
    ap.add_argument("--digest-file", default=None, help="the .manifest.sha256 file delivered with the package")
    ap.add_argument("--signature", default=None, help="a detached Ed25519 signature file (base64)")
    ap.add_argument("--trusted-key", default=None, help="the issuer's Ed25519 public key (PEM) you trust")
    ap.add_argument("--key-fingerprint", default="", help="the signing key's fingerprint, as the issuer gave it to "
                                                          "you separately (by phone or in person)")
    ap.add_argument("--require-signature", action="store_true")
    ap.add_argument("--json", action="store_true")
    try:
        args = ap.parse_args(argv)
    except SystemExit:
        return EXIT["usage"]
    res = verify(args.package, fingerprint=args.fingerprint, signature=args.signature,
                 trusted_key=args.trusted_key, require_signature=args.require_signature,
                 detached_digest_file=args.digest_file, key_fingerprint=args.key_fingerprint)
    if args.json:
        print(json.dumps(res, indent=2, sort_keys=True))
    else:
        print(f"Package: {res['package_id'] or res['package']}  (verifier {VERIFIER_VERSION})")
        if res.get("fictional_sample"):
            print("FICTIONAL SAMPLE: built from invented records; not a customer's evidence.")
        if res.get("issued_at"):
            period = res.get("review_period") or {}
            print(f"Issued {res['issued_at']}, covering {period.get('start', '?')} to {period.get('end', '?')} "
                  "(as the package says; a signature or fingerprint is what shows who issued it).")
        for line in res["plain"]:
            print(f"  - {line}")
        for p in res["problems"]:
            print(f"  ! {p}")
        if res["manifest_sha256"]:
            print(f"Manifest SHA-256: {res['manifest_sha256']}")
            print("Compare it with the fingerprint the issuer gave you separately (not one inside this package).")
        print(f"Result: {res['overall']} (exit {res['exit_code']})")
    return res["exit_code"]


if __name__ == "__main__":
    sys.exit(main())
