"""Command-line interface for OpenTrace Evidence."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .csv_export import export_manifest_csv
from .conflicts import write_conflict_review
from .extract import extract_document
from .manifest import build_manifest
from .timeline import write_timeline
from .verify import verify_manifest


def main() -> int:
    parser = argparse.ArgumentParser(
        prog="opentrace-evidence",
        description="Create, verify, and review local evidence inventories.",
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

    verify_parser = subparsers.add_parser(
        "verify", help="compare a folder with a saved manifest"
    )
    verify_parser.add_argument("folder", type=Path, help="folder to verify")
    verify_parser.add_argument(
        "--manifest",
        type=Path,
        default=Path("evidence-manifest.json"),
        help="previously generated JSON manifest",
    )
    verify_parser.add_argument(
        "--output",
        type=Path,
        default=None,
        help="optional path to save the verification report as JSON",
    )

    export_parser = subparsers.add_parser(
        "export-csv", help="export a saved JSON manifest to CSV"
    )
    export_parser.add_argument(
        "manifest", type=Path, help="previously generated JSON manifest"
    )
    export_parser.add_argument(
        "--output",
        type=Path,
        default=Path("evidence-manifest.csv"),
        help="CSV output path (default: evidence-manifest.csv)",
    )

    extract_parser = subparsers.add_parser(
        "extract", help="extract source-linked text from a supported document"
    )
    extract_parser.add_argument(
        "file", type=Path, help="TXT, MD, LOG, CSV, PDF, or DOCX file"
    )
    extract_parser.add_argument(
        "--output",
        type=Path,
        default=None,
        help="optional JSON output path (defaults to stdout)",
    )

    timeline_parser = subparsers.add_parser(
        "timeline", help="sort human-reviewed, source-linked event records"
    )
    timeline_parser.add_argument(
        "events", type=Path, help="JSON file containing an 'events' list"
    )
    timeline_parser.add_argument(
        "--output",
        type=Path,
        default=Path("evidence-timeline.json"),
        help="JSON output path (default: evidence-timeline.json)",
    )

    conflicts_parser = subparsers.add_parser(
        "review-conflicts", help="find source-linked statement pairs for human review"
    )
    conflicts_parser.add_argument(
        "records", type=Path, help="JSON file containing a 'records' list"
    )
    conflicts_parser.add_argument(
        "--output",
        type=Path,
        default=Path("conflict-review.json"),
        help="JSON output path (default: conflict-review.json)",
    )

    args = parser.parse_args()
    try:
        if args.command == "manifest":
            output = args.output.expanduser().resolve()
            inventory = build_manifest(args.folder, exclude={output})
            output.parent.mkdir(parents=True, exist_ok=True)
            output.write_text(
                json.dumps(inventory, indent=2, ensure_ascii=False) + "\n",
                encoding="utf-8",
            )
            summary = inventory["summary"]
            print(f"Manifest written: {output}")
            print(
                f"Files: {summary['file_count']} | "
                f"Hashed: {summary['hashed_count']} | "
                f"Errors: {summary['error_count']}"
            )
            return 0 if summary["error_count"] == 0 else 1

        if args.command == "export-csv":
            count = export_manifest_csv(args.manifest, args.output)
            print(f"CSV written: {args.output.expanduser().resolve()}")
            print(f"Rows: {count}")
            return 0

        if args.command == "review-conflicts":
            report = write_conflict_review(args.records, args.output)
            print(f"Review report written: {args.output.expanduser().resolve()}")
            print(f"Candidate pairs: {report['candidate_count']}")
            return 0

        if args.command == "timeline":
            report = write_timeline(args.events, args.output)
            print(f"Timeline written: {args.output.expanduser().resolve()}")
            print(f"Events: {report['summary']['event_count']}")
            return 0

        if args.command == "extract":
            result = extract_document(args.file)
            rendered = json.dumps(result, indent=2, ensure_ascii=False) + "\n"
            if args.output:
                output = args.output.expanduser().resolve()
                output.parent.mkdir(parents=True, exist_ok=True)
                output.write_text(rendered, encoding="utf-8")
                print(f"Extraction written: {output}")
                print(f"Passages: {len(result['passages'])}")
            else:
                print(rendered, end="")
            return 0

        report = verify_manifest(args.folder, args.manifest)
        rendered = json.dumps(report, indent=2, ensure_ascii=False) + "\n"
        if args.output:
            output = args.output.expanduser().resolve()
            output.parent.mkdir(parents=True, exist_ok=True)
            output.write_text(rendered, encoding="utf-8")
            print(f"Verification report written: {output}")
        else:
            print(rendered, end="")
        summary = report["summary"]
        print(
            "Verification summary: "
            f"unchanged={summary['unchanged']}, "
            f"modified={summary['modified']}, "
            f"added={summary['added']}, "
            f"missing={summary['missing']}, "
            f"errors={summary['errors']}",
            file=sys.stderr,
        )
        return 1 if summary["modified"] or summary["missing"] or summary["errors"] else 0
    except (OSError, ValueError, RuntimeError, json.JSONDecodeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
