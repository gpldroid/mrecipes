#!/usr/bin/env python3
"""Verify Phase 2 source files against the immutable Git blob baseline.

Run from the repository root:
    python3 scripts/validate-phase-2-baseline.py

This validator checks that every file tracked at the Phase 2 baseline commit
still exists and has exactly the same Git blob SHA-1. New files are permitted.
It deliberately does not require the current checkout to have the baseline
commit as HEAD; it validates file bytes, which is useful on migration branches.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "migration" / "phase-2-baseline.json"


def git_blob_sha1(data: bytes) -> str:
    header = f"blob {len(data)}\\0".encode("ascii")
    return hashlib.sha1(header + data).hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, default=MANIFEST)
    parser.add_argument("--quiet", action="store_true")
    args = parser.parse_args()

    manifest = json.loads(args.manifest.read_text(encoding="utf-8"))
    entries = manifest.get("trackedFiles", [])
    if not entries:
        print("ERROR: baseline manifest contains no tracked files.", file=sys.stderr)
        return 2

    missing: list[str] = []
    changed: list[tuple[str, str, str]] = []
    for entry in entries:
        rel = entry["path"]
        path = ROOT / rel
        if not path.is_file():
            missing.append(rel)
            continue
        actual = git_blob_sha1(path.read_bytes())
        expected = entry["gitBlobSha"]
        if actual != expected:
            changed.append((rel, expected, actual))

    if missing or changed:
        print(f"Phase 2 baseline FAILED: {len(missing)} missing, {len(changed)} changed, {len(entries)} checked.")
        for rel in missing[:50]:
            print(f"MISSING  {rel}")
        for rel, expected, actual in changed[:50]:
            print(f"CHANGED  {rel}\\n  expected: {expected}\\n  actual:   {actual}")
        if len(missing) > 50 or len(changed) > 50:
            print("Additional differences omitted; inspect the full manifest.")
        return 1

    if not args.quiet:
        print(
            "Phase 2 baseline PASS: "
            f"{len(entries)} original tracked files are present and byte-identical "
            f"to {manifest['baselineCommit']}."
        )
        print("New migration files are allowed; baseline files are never silently rewritten.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
