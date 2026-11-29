#!/usr/bin/env python3
"""Verify Phase 2 source files against the immutable Git blob baseline.

Run from the repository root:
    python3 scripts/validate-phase-2-baseline.py

All baseline files must remain present. Their Git blob SHA-1 must match the
baseline, except for explicitly documented append-only updates in the
manifest's allowedChanges map. Newly added files are permitted.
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
    header = f"blob {len(data)}\0".encode("ascii")
    return hashlib.sha1(header + data).hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, default=MANIFEST)
    parser.add_argument("--quiet", action="store_true")
    args = parser.parse_args()

    manifest = json.loads(args.manifest.read_text(encoding="utf-8"))
    entries = manifest.get("trackedFiles", [])
    allowed = manifest.get("allowedChanges", {})
    if not entries:
        print("ERROR: baseline manifest contains no tracked files.", file=sys.stderr)
        return 2

    missing: list[str] = []
    changed: list[tuple[str, str, str]] = []
    allowed_ok: list[str] = []
    for entry in entries:
        rel = entry["path"]
        path = ROOT / rel
        if not path.is_file():
            missing.append(rel)
            continue
        actual = git_blob_sha1(path.read_bytes())
        expected = entry["gitBlobSha"]
        if actual == expected:
            continue
        exception = allowed.get(rel)
        if exception and actual == exception.get("expectedGitBlobSha"):
            allowed_ok.append(rel)
        else:
            changed.append((rel, expected, actual))

    route_map_path = ROOT / "migration" / "phase-2-route-map.json"
    route_errors: list[str] = []
    if route_map_path.is_file():
        route_map = json.loads(route_map_path.read_text(encoding="utf-8"))
        routes = route_map.get("routes", [])
        html_paths = {entry["path"] for entry in entries if entry["path"].lower().endswith(".html")}
        mapped_paths = [route.get("sourcePath") for route in routes]
        if len(mapped_paths) != len(set(mapped_paths)):
            route_errors.append("duplicate sourcePath entries in route map")
        if set(mapped_paths) != html_paths:
            route_errors.append(
                f"route map coverage mismatch: {len(html_paths - set(mapped_paths))} missing, "
                f"{len(set(mapped_paths) - html_paths)} unexpected"
            )
        for route in routes:
            if route.get("publicPath") != route.get("targetHugoPermalink"):
                route_errors.append(f"permalink changed for {route.get('sourcePath')}")
                break
    else:
        route_errors.append("migration/phase-2-route-map.json is missing")

    if missing or changed or route_errors:
        print(
            "Phase 2 baseline FAILED: "
            f"{len(missing)} missing, {len(changed)} unexpected changes, "
            f"{len(route_errors)} route-map errors, {len(entries)} files checked."
        )
        for rel in missing[:50]:
            print(f"MISSING  {rel}")
        for rel, expected, actual in changed[:50]:
            print(f"CHANGED  {rel}\n  expected: {expected}\n  actual:   {actual}")
        for error in route_errors:
            print(f"ROUTE    {error}")
        return 1

    if not args.quiet:
        unchanged = len(entries) - len(allowed_ok)
        print(
            "Phase 2 baseline PASS: "
            f"{unchanged} original files byte-identical; "
            f"{len(allowed_ok)} documented append-only update(s); "
            f"{len(entries)} baseline files checked."
        )
        print(f"Route map PASS: all {len(mapped_paths)} HTML paths covered; no permalink changes.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
