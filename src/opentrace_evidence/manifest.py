"""Create a local file inventory with SHA-256 hashes and metadata."""

from __future__ import annotations

import hashlib
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


def _utc_timestamp(timestamp: float) -> str:
    return datetime.fromtimestamp(timestamp, tz=timezone.utc).isoformat()


def sha256_file(path: Path, chunk_size: int = 1024 * 1024) -> str:
    """Return the SHA-256 digest of a file without loading it all into memory."""
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        while chunk := stream.read(chunk_size):
            digest.update(chunk)
    return digest.hexdigest()


def build_manifest(root: Path, *, exclude: set[Path] | None = None) -> dict[str, Any]:
    """Inventory regular files below root, recording errors instead of hiding them.

    Symlinks are not followed. Paths in the manifest are relative to root.
    """
    root = root.expanduser().resolve()
    if not root.exists():
        raise FileNotFoundError(f"Folder does not exist: {root}")
    if not root.is_dir():
        raise NotADirectoryError(f"Expected a folder: {root}")

    excluded = {p.expanduser().resolve() for p in (exclude or set())}
    entries: list[dict[str, Any]] = []

    for current, dirs, filenames in os.walk(root, followlinks=False):
        current_path = Path(current)
        dirs[:] = sorted(
            name for name in dirs
            if not (current_path / name).is_symlink()
        )
        for filename in sorted(filenames):
            path = current_path / filename
            if path.is_symlink() or path.resolve() in excluded:
                continue

            relative = path.relative_to(root).as_posix()
            record: dict[str, Any] = {
                "path": relative,
                "extension": path.suffix.lower(),
            }
            try:
                stat = path.stat()
                record["size_bytes"] = stat.st_size
                record["modified_utc"] = _utc_timestamp(stat.st_mtime)
                record["sha256"] = sha256_file(path)
                record["status"] = "ok"
            except OSError as exc:
                record["status"] = "error"
                record["error_type"] = type(exc).__name__
                record["error"] = str(exc)

            entries.append(record)

    entries.sort(key=lambda item: item["path"].casefold())
    ok_count = sum(item["status"] == "ok" for item in entries)
    return {
        "schema_version": "1.0",
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "root_label": root.name or str(root),
        "summary": {
            "file_count": len(entries),
            "hashed_count": ok_count,
            "error_count": len(entries) - ok_count,
        },
        "files": entries,
    }
