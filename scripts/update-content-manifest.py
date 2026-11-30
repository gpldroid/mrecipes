#!/usr/bin/env python3
"""Refresh canonical public HTML blob hashes after intentional image synchronization."""
from __future__ import annotations

import hashlib
import json
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "migration" / "content-manifest.json"
BASELINE = ROOT / "migration" / "phase-2-baseline.json"


def git_blob_sha1(data: bytes) -> str:
    return hashlib.sha1(f"blob {len(data)}\\0".encode("ascii") + data).hexdigest()


def main() -> int:
    if not MANIFEST.is_file() or not BASELINE.is_file():
        raise SystemExit("Canonical content manifest or Phase 2 baseline is missing.")

    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    pages = manifest.get("pages", [])
    if not pages:
        raise SystemExit("Canonical content manifest has no public pages.")

    changed = []
    for page in pages:
        rel = page.get("path", "")
        source = ROOT / rel
        if not rel or not source.is_file():
            raise SystemExit(f"Cannot refresh manifest hash; source file is missing: {rel}")
        data = source.read_bytes()
        blob_sha = git_blob_sha1(data)
        size = len(data)
        if page.get("blobSha") != blob_sha or page.get("sizeBytes") != size:
            page["blobSha"] = blob_sha
            page["sizeBytes"] = size
            changed.append(rel)

    if not changed:
        print(f"Canonical content manifest is already current ({len(pages)} public HTML files).")
        return 0

    manifest["generatedAt"] = date.today().isoformat()
    MANIFEST.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\\n", encoding="utf-8")

    baseline = json.loads(BASELINE.read_text(encoding="utf-8"))
    allowed = baseline.setdefault("allowedChanges", {})
    allowed["migration/content-manifest.json"] = {
        "expectedGitBlobSha": git_blob_sha1(MANIFEST.read_bytes()),
        "reason": "Refresh public HTML blob hashes after licensed recipe-photo import and cross-locale hero-image synchronization; route paths and Hugo permalinks remain unchanged."
    }
    BASELINE.write_text(json.dumps(baseline, ensure_ascii=False, indent=2) + "\\n", encoding="utf-8")

    print(f"Refreshed {len(changed)} HTML blob hash(es) in the canonical manifest; public route and permalink inventory unchanged.")
    for rel in changed[:30]:
        print("UPDATED " + rel)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
