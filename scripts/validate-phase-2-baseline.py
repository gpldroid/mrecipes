#!/usr/bin/env python3
"""Verify Phase 2 files against the immutable Git blob baseline.

Controlled HTML content edits are permitted only when migration/phase-2-baseline.json
contains an allowedChanges entry with the exact current Git blob SHA and a reason.
Route additions, removals and permalink changes remain migration-reviewed operations.
"""
from __future__ import annotations
import argparse, hashlib, json, sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
MANIFEST=ROOT/"migration/phase-2-baseline.json"

def git_blob_sha1(data: bytes) -> str:
    return hashlib.sha1(f"blob {len(data)}\0".encode("ascii")+data).hexdigest()

def main() -> int:
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest",type=Path,default=MANIFEST)
    parser.add_argument("--quiet",action="store_true")
    args=parser.parse_args()
    manifest=json.loads(args.manifest.read_text(encoding="utf-8"))
    entries=manifest.get("trackedFiles",[]); allowed=manifest.get("allowedChanges",{})
    generated_files=manifest.get("generatedFiles",[])
    tracked_paths={entry["path"] for entry in entries}
    generated_paths=set(); generated_missing=[]; route_errors=[]
    for artifact in generated_files:
        rel=artifact["path"] if isinstance(artifact,dict) else artifact
        if rel in generated_paths:
            route_errors.append(f"duplicate generatedFiles entry: {rel}")
            continue
        generated_paths.add(rel)
        if rel in tracked_paths:
            route_errors.append(f"{rel} cannot be both immutable and generated")
        if not (ROOT/rel).is_file():
            generated_missing.append(rel)
        if isinstance(artifact,dict) and artifact.get("validator"):
            validator=ROOT/artifact["validator"]
            if not validator.is_file():
                route_errors.append(f"{rel}: generated-file validator missing: {artifact['validator']}")
    if not entries: print("ERROR: empty baseline manifest",file=sys.stderr); return 2
    missing=[]; changed=[]; allowed_ok=[]
    for entry in entries:
        rel=entry["path"]; path=ROOT/rel
        if not path.is_file(): missing.append(rel); continue
        actual=git_blob_sha1(path.read_bytes()); expected=entry["gitBlobSha"]
        if actual==expected: continue
        exception=allowed.get(rel)
        if (exception and exception.get("expectedGitBlobSha")==actual
            and exception.get("reason","").strip()):
            allowed_ok.append(rel)
        else: changed.append((rel,expected,actual))
    route_path=ROOT/"migration/phase-2-route-map.json"
    mapped_paths=[]
    if route_path.is_file():
        routes=json.loads(route_path.read_text(encoding="utf-8")).get("routes",[])
        if len([r.get("sourcePath") for r in routes])!=len(set(r.get("sourcePath") for r in routes)): route_errors.append("duplicate sourcePath entries")
        public_routes=[r for r in routes if not str(r.get("sourcePath", "")).startswith("hugo-site/")]
        mapped_paths=[r.get("sourcePath") for r in public_routes]
        html_paths={e["path"] for e in entries if e["path"].lower().endswith(".html") and not e["path"].startswith("hugo-site/")}
        if set(mapped_paths)!=html_paths: route_errors.append(f"coverage mismatch: {len(html_paths-set(mapped_paths))} missing, {len(set(mapped_paths)-html_paths)} unexpected")
        for route in public_routes:
            if route.get("publicPath")!=route.get("targetHugoPermalink"):
                route_errors.append(f"permalink changed for {route.get('sourcePath')}"); break
    else: route_errors.append("route map missing")
    stale_allow=[p for p in allowed if p not in {e["path"] for e in entries}]
    if stale_allow: route_errors.append("allowedChanges references unknown paths: "+", ".join(stale_allow[:10]))
    missing.extend(generated_missing)
    if missing or changed or route_errors:
        print(f"Phase 2 baseline FAILED: {len(missing)} missing, {len(changed)} unexpected changes, {len(route_errors)} route errors.")
        for p in missing[:40]: print("MISSING",p)
        for p,old,new in changed[:40]: print(f"CHANGED {p}\n expected: {old}\n actual:   {new}")
        for e in route_errors: print("ROUTE",e)
        return 1
    if not args.quiet:
        print(f"Phase 2 baseline PASS: {len(entries)-len(allowed_ok)} immutable files unchanged; {len(allowed_ok)} documented changes; {len(entries)} files checked.")
        print(f"Generated artifacts PASS: {len(generated_paths)} files exist and are delegated to their semantic validators.")
        print(f"Route map PASS: {len(mapped_paths)} HTML paths covered; no permalink changes.")
    return 0
if __name__=="__main__": raise SystemExit(main())
