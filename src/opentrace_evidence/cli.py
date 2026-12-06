"""Command-line interface for OpenTrace Evidence."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .manifest import build_manifest


def main() -> int:
    parser = argparse.ArgumentParser(
        prog="opentrace-evidence",
        description="Create a local JSON inventory with SHA-256 file hashes.",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    manifest_parser = subparsers.add_parser(
        "manifest", help="inventory files in a folder"
    )
    manifest_parser.add_argument("folder", type=Path, help="folder to inventory")
    manifest_parser.add_argument(
        "--output",
        type=Path,
        default=Path("evidence-manifest.json"),
        help="JSON output path (default: evidence-manifest.json)",
    )

    args = parser.parse_args()
    try:
        output = args.output.expanduser().resolve()
        inventory = build_manifest(args.folder, exclude={output})
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(
            json.dumps(inventory, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )
    except (OSError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    summary = inventory["summary"]
    print(f"Manifest written: {output}")
    print(
        f"Files: {summary['file_count']} | "
        f"Hashed: {summary['hashed_count']} | "
        f"Errors: {summary['error_count']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
