#!/usr/bin/env python3
"""Regenerate Phase 2 route/content inventories without changing public URLs.

Usage:
  python3 scripts/update-content-inventory.py --check
  python3 scripts/update-content-inventory.py --write --reason "Correct recipe copy"
"""
from __future__ import annotations
import argparse, json, subprocess, sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ROUTE = ROOT / "migration/phase-2-route-map.json"
CONTENT = ROOT / "migration/content-manifest.json"
BASELINE = ROOT / "migration/phase-2-baseline.json"

def read(path):
    return json.loads(path.read_text(encoding="utf-8"))

def dump(value):
    return json.dumps(value, ensure_ascii=False, indent=2) + "\n"

def blob(path):
    return subprocess.run(["git", "hash-object", "--", path], cwd=ROOT, check=True,
                          capture_output=True, text=True).stdout.strip()

def build(reason):
    route, content, baseline = read(ROUTE), read(CONTENT), read(BASELINE)
    baseline_entries = {item["path"]: item for item in baseline.get("trackedFiles", [])}
    allowed = baseline.setdefault("allowedChanges", {})
    route_by_path = {item["sourcePath"]: item for item in route["routes"]}
    pages_by_path = {item["path"]: item for item in content["pages"]}
    if len(route_by_path) != len(route["routes"]):
        raise ValueError("Route map contains duplicate sourcePath values")
    if len(pages_by_path) != len(content["pages"]):
        raise ValueError("Content manifest contains duplicate page paths")
    public_routes = [r for r in route["routes"]
                     if not r["sourcePath"].startswith(("hugo-site/", "."))]
    if set(pages_by_path) != {r["sourcePath"] for r in public_routes}:
        raise ValueError("Public route set changed; route additions/removals require a separate migration review")
    for record in route["routes"]:
        path = record["sourcePath"]
        source = ROOT / path
        if not source.is_file():
            raise ValueError(f"Missing source file: {path}")
        if record["publicPath"] != record["targetHugoPermalink"]:
            raise ValueError(f"Refusing to change public permalink: {path}")
        current = blob(path)
        original = baseline_entries.get(path, {}).get("gitBlobSha")
        if original and current != original:
            existing = allowed.get(path, {})
            if (existing.get("expectedGitBlobSha") == current
                and existing.get("reason", "").strip()):
                pass
            elif path.lower().endswith(".html") and reason:
                allowed[path] = {
                    "expectedGitBlobSha": current,
                    "reason": reason,
                    "updatedAt": date.today().isoformat()
                }
            else:
                raise ValueError(f"{path} changed; add an exact, reasoned allowedChanges entry or rerun --write --reason for an approved HTML edit")
        elif path in allowed and original and current == original:
            del allowed[path]
        record["bytes"] = source.stat().st_size
        record["gitBlobSha"] = current
        if path in pages_by_path:
            page = pages_by_path[path]
            page["sizeBytes"] = source.stat().st_size
            page["blobSha"] = current
    return {
        ROUTE: dump(route),
        CONTENT: dump(content),
        BASELINE: dump(baseline),
    }

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--check", action="store_true")
    mode.add_argument("--write", action="store_true")
    parser.add_argument("--reason", help="Required when tracked public HTML content changed")
    args = parser.parse_args()
    try:
        generated = build(args.reason)
        stale = [str(path.relative_to(ROOT)) for path, text in generated.items()
                 if not path.exists() or path.read_text(encoding="utf-8") != text]
        if args.check:
            if stale:
                print("Inventory files are stale: " + ", ".join(stale), file=sys.stderr)
                return 1
            print("Route map, content manifest and Phase 2 baseline are synchronized.")
            return 0
        baseline_data = json.loads(generated[BASELINE])
        baseline_data["generatedAt"] = date.today().isoformat()
        generated[BASELINE] = dump(baseline_data)
        for path, text in generated.items():
            path.write_text(text, encoding="utf-8")
        print("Updated: " + ", ".join(stale or ["no changes"]))
        return 0
    except (OSError, ValueError, KeyError, subprocess.CalledProcessError) as exc:
        print(f"Inventory update failed: {exc}", file=sys.stderr)
        return 2

if __name__ == "__main__":
    raise SystemExit(main())
