"""Export OpenTrace JSON manifests to spreadsheet-friendly CSV."""

from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Any


CSV_FIELDS = (
    "path",
    "extension",
    "size_bytes",
    "modified_utc",
    "sha256",
    "status",
    "error_type",
    "error",
)


def export_manifest_csv(manifest_path: Path, output_path: Path) -> int:
    """Write manifest file records to CSV and return the number of records.

    The JSON manifest is never modified. To prevent accidental data loss, the
    output path may not be the same file as the input manifest.
    """
    manifest_path = manifest_path.expanduser().resolve()
    output_path = output_path.expanduser().resolve()
    if manifest_path == output_path:
        raise ValueError("CSV output path must differ from the JSON manifest path")

    saved: Any = json.loads(manifest_path.read_text(encoding="utf-8"))
    if not isinstance(saved, dict) or not isinstance(saved.get("files"), list):
        raise ValueError("Invalid manifest: expected an object with a 'files' list")

    for record in saved["files"]:
        if not isinstance(record, dict) or not isinstance(record.get("path"), str):
            raise ValueError("Invalid manifest: each file entry must have a path")

    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", newline="", encoding="utf-8-sig") as stream:
        writer = csv.DictWriter(stream, fieldnames=CSV_FIELDS, extrasaction="ignore")
        writer.writeheader()
        for record in saved["files"]:
            writer.writerow({field: record.get(field, "") for field in CSV_FIELDS})

    return len(saved["files"])
