"""Compare a folder with a previously generated OpenTrace manifest."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .manifest import build_manifest


def verify_manifest(root: Path, manifest_path: Path) -> dict[str, Any]:
    """Compare current files with a saved manifest using relative paths and hashes."""
    root = root.expanduser().resolve()
    manifest_path = manifest_path.expanduser().resolve()
    saved = json.loads(manifest_path.read_text(encoding="utf-8"))

    if not isinstance(saved, dict) or not isinstance(saved.get("files"), list):
        raise ValueError("Invalid manifest: expected an object with a 'files' list")

    expected: dict[str, dict[str, Any]] = {}
    for record in saved["files"]:
        if not isinstance(record, dict) or not isinstance(record.get("path"), str):
            raise ValueError("Invalid manifest: each file entry must have a path")
        expected[record["path"]] = record

    current_manifest = build_manifest(root, exclude={manifest_path})
    current = {
        record["path"]: record
        for record in current_manifest["files"]
    }

    unchanged: list[str] = []
    modified: list[str] = []
    added: list[str] = []
    missing: list[str] = []
    errors: list[dict[str, str]] = []

    for path in sorted(expected.keys() & current.keys(), key=str.casefold):
        old_hash = expected[path].get("sha256")
        new_hash = current[path].get("sha256")
        if current[path].get("status") != "ok":
            errors.append({"path": path, "error": current[path].get("error", "Unable to read file")})
        elif old_hash is None:
            errors.append({"path": path, "error": "Saved manifest has no SHA-256 hash"})
        elif old_hash == new_hash:
            unchanged.append(path)
        else:
            modified.append(path)

    for path in sorted(current.keys() - expected.keys(), key=str.casefold):
        if current[path].get("status") == "ok":
            added.append(path)
        else:
            errors.append({"path": path, "error": current[path].get("error", "Unable to read file")})

    for path in sorted(expected.keys() - current.keys(), key=str.casefold):
        missing.append(path)

    return {
        "schema_version": "1.0",
        "manifest_path": manifest_path.name,
        "root_label": root.name or str(root),
        "summary": {
            "unchanged": len(unchanged),
            "modified": len(modified),
            "added": len(added),
            "missing": len(missing),
            "errors": len(errors),
        },
        "unchanged": unchanged,
        "modified": modified,
        "added": added,
        "missing": missing,
        "errors": errors,
    }
