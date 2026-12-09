"""Quality checks for an existing OpenTrace file manifest."""

from __future__ import annotations

import json
import re
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

_SHA256_RE = re.compile(r"^[0-9a-fA-F]{64}$")


def audit_manifest(manifest_path: Path) -> dict[str, Any]:
    """Summarize duplicate hashes, empty files, missing hashes, and read errors.

    This audits manifest metadata only. It does not inspect document contents or
    determine whether a file is relevant, authentic, complete, or trustworthy.
    """
    manifest_path = manifest_path.expanduser().resolve()
    data = json.loads(manifest_path.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or not isinstance(data.get("files"), list):
        raise ValueError("Invalid manifest: expected an object with a 'files' list")

    records = data["files"]
    by_hash: dict[str, list[str]] = defaultdict(list)
    empty_files: list[str] = []
    unhashed_files: list[str] = []
    errors: list[dict[str, str]] = []
    extensions: Counter[str] = Counter()

    for index, record in enumerate(records):
        if not isinstance(record, dict) or not isinstance(record.get("path"), str):
            raise ValueError(f"Invalid manifest: file entry {index + 1} must have a path")

        path = record["path"]
        extension = record.get("extension")
        if not isinstance(extension, str) or not extension:
            extension = Path(path).suffix.lower() or "[no extension]"
        extensions[extension.lower()] += 1

        if record.get("status") == "error":
            errors.append({
                "path": path,
                "error": str(record.get("error") or record.get("error_type") or "File could not be read"),
            })

        size = record.get("size_bytes")
        if isinstance(size, int) and not isinstance(size, bool) and size == 0:
            empty_files.append(path)

        digest = record.get("sha256")
        if record.get("status") == "ok" and isinstance(digest, str) and _SHA256_RE.fullmatch(digest):
            by_hash[digest.lower()].append(path)
        else:
            unhashed_files.append(path)

    duplicate_groups = [
        {"sha256": digest, "paths": sorted(paths, key=str.casefold), "file_count": len(paths)}
        for digest, paths in by_hash.items()
        if len(paths) > 1
    ]
    duplicate_groups.sort(key=lambda item: item["paths"][0].casefold())

    return {
        "schema_version": "1.0",
        "source_manifest": manifest_path.name,
        "summary": {
            "file_count": len(records),
            "hashed_file_count": sum(len(paths) for paths in by_hash.values()),
            "duplicate_groups": len(duplicate_groups),
            "duplicate_file_count": sum(group["file_count"] for group in duplicate_groups),
            "empty_files": len(empty_files),
            "unhashed_files": len(unhashed_files),
            "error_files": len(errors),
        },
        "duplicate_groups": duplicate_groups,
        "empty_files": sorted(empty_files, key=str.casefold),
        "unhashed_files": sorted(unhashed_files, key=str.casefold),
        "errors": sorted(errors, key=lambda item: item["path"].casefold()),
        "extension_counts": dict(sorted(extensions.items())),
        "limitations": [
            "Duplicate hashes indicate identical file bytes, not whether copies are redundant or relevant.",
            "An empty file may be intentional; review it in context.",
            "A hash only supports comparison with a recorded digest and does not prove authorship, origin, authenticity, or truthfulness.",
            "This report checks manifest metadata only and does not reopen or validate the source files.",
        ],
    }


def write_audit_report(manifest_path: Path, output_path: Path) -> dict[str, Any]:
    """Write an audit report without overwriting the input manifest."""
    source = manifest_path.expanduser().resolve()
    output = output_path.expanduser().resolve()
    if source == output:
        raise ValueError("Output path must differ from the input manifest")
    report = audit_manifest(source)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return report
