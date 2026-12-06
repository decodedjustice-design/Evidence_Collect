import csv
import hashlib
import json
from pathlib import Path

import pytest

from opentrace_evidence.cli import main
from opentrace_evidence.csv_export import export_manifest_csv
from opentrace_evidence.manifest import build_manifest, sha256_file
from opentrace_evidence.verify import verify_manifest


def test_sha256_file_matches_standard_digest(tmp_path: Path) -> None:
    source = tmp_path / "example.txt"
    source.write_bytes(b"OpenTrace test")
    assert sha256_file(source) == hashlib.sha256(b"OpenTrace test").hexdigest()


def test_manifest_lists_files_and_ignores_symlinks(tmp_path: Path) -> None:
    root = tmp_path / "evidence"
    root.mkdir()
    (root / "a.txt").write_text("alpha", encoding="utf-8")
    nested = root / "nested"
    nested.mkdir()
    (nested / "b.PDF").write_bytes(b"pdf bytes")

    manifest = build_manifest(root)
    assert manifest["summary"]["file_count"] == 2
    assert manifest["summary"]["hashed_count"] == 2
    assert [item["path"] for item in manifest["files"]] == [
        "a.txt",
        "nested/b.PDF",
    ]
    assert manifest["files"][1]["extension"] == ".pdf"
    assert len(manifest["files"][0]["sha256"]) == 64


def test_manifest_excludes_output_path(tmp_path: Path) -> None:
    root = tmp_path / "evidence"
    root.mkdir()
    (root / "source.txt").write_text("source", encoding="utf-8")
    output = root / "manifest.json"
    output.write_text("old output", encoding="utf-8")

    manifest = build_manifest(root, exclude={output})
    assert [item["path"] for item in manifest["files"]] == ["source.txt"]


def test_cli_writes_json_manifest(tmp_path: Path, monkeypatch) -> None:
    root = tmp_path / "evidence"
    root.mkdir()
    (root / "record.txt").write_text("hello", encoding="utf-8")
    output = tmp_path / "result.json"

    monkeypatch.setattr(
        "sys.argv",
        ["opentrace-evidence", "manifest", str(root), "--output", str(output)],
    )
    assert main() == 0
    data = json.loads(output.read_text(encoding="utf-8"))
    assert data["summary"]["file_count"] == 1
    assert data["files"][0]["path"] == "record.txt"


def test_verify_manifest_detects_modified_added_and_missing_files(tmp_path: Path) -> None:
    root = tmp_path / "evidence"
    root.mkdir()
    (root / "keep.txt").write_text("same", encoding="utf-8")
    (root / "change.txt").write_text("before", encoding="utf-8")
    (root / "remove.txt").write_text("will be removed", encoding="utf-8")
    manifest_path = tmp_path / "manifest.json"
    manifest_path.write_text(json.dumps(build_manifest(root)), encoding="utf-8")

    (root / "change.txt").write_text("after", encoding="utf-8")
    (root / "remove.txt").unlink()
    (root / "new.txt").write_text("new file", encoding="utf-8")

    report = verify_manifest(root, manifest_path)
    assert report["unchanged"] == ["keep.txt"]
    assert report["modified"] == ["change.txt"]
    assert report["added"] == ["new.txt"]
    assert report["missing"] == ["remove.txt"]
    assert report["summary"]["errors"] == 0


def test_verify_manifest_rejects_invalid_manifest(tmp_path: Path) -> None:
    root = tmp_path / "evidence"
    root.mkdir()
    manifest_path = tmp_path / "invalid.json"
    manifest_path.write_text('{"not_files": []}', encoding="utf-8")

    with pytest.raises(ValueError, match="files"):
        verify_manifest(root, manifest_path)


def test_export_manifest_csv_is_spreadsheet_friendly(tmp_path: Path) -> None:
    root = tmp_path / "evidence"
    root.mkdir()
    (root / "record.txt").write_text("hello", encoding="utf-8")
    manifest_path = tmp_path / "manifest.json"
    manifest_path.write_text(json.dumps(build_manifest(root)), encoding="utf-8")
    output = tmp_path / "reports" / "manifest.csv"

    assert export_manifest_csv(manifest_path, output) == 1
    with output.open(encoding="utf-8-sig", newline="") as stream:
        rows = list(csv.DictReader(stream))

    assert rows[0]["path"] == "record.txt"
    assert len(rows[0]["sha256"]) == 64
    assert rows[0]["status"] == "ok"


def test_export_manifest_csv_refuses_to_overwrite_manifest(tmp_path: Path) -> None:
    manifest_path = tmp_path / "manifest.json"
    manifest_path.write_text('{"files": []}', encoding="utf-8")

    with pytest.raises(ValueError, match="must differ"):
        export_manifest_csv(manifest_path, manifest_path)


def test_cli_exports_csv(tmp_path: Path, monkeypatch) -> None:
    root = tmp_path / "evidence"
    root.mkdir()
    (root / "record.txt").write_text("hello", encoding="utf-8")
    manifest_path = tmp_path / "manifest.json"
    manifest_path.write_text(json.dumps(build_manifest(root)), encoding="utf-8")
    output = tmp_path / "manifest.csv"

    monkeypatch.setattr(
        "sys.argv",
        ["opentrace-evidence", "export-csv", str(manifest_path), "--output", str(output)],
    )
    assert main() == 0
    assert "record.txt" in output.read_text(encoding="utf-8-sig")



def test_extract_text_preserves_line_references_and_source_hash(tmp_path: Path) -> None:
    from opentrace_evidence.extract import extract_document

    source = tmp_path / "notes.txt"
    source.write_text("First line\n\nSecond line\n", encoding="utf-8")
    result = extract_document(source)

    assert result["source"]["filename"] == "notes.txt"
    assert result["source"]["sha256"] == sha256_file(source)
    assert result["passages"] == [
        {"source_ref": "line:1", "text": "First line"},
        {"source_ref": "line:3", "text": "Second line"},
    ]


def test_extract_docx_uses_paragraph_references(tmp_path: Path) -> None:
    from docx import Document
    from opentrace_evidence.extract import extract_document

    source = tmp_path / "notes.docx"
    document = Document()
    document.add_paragraph("Opening paragraph")
    document.add_paragraph("")
    document.add_paragraph("Second paragraph")
    document.save(source)

    result = extract_document(source)
    assert result["source"]["file_type"] == "docx"
    assert result["passages"] == [
        {"source_ref": "paragraph:1", "text": "Opening paragraph"},
        {"source_ref": "paragraph:3", "text": "Second paragraph"},
    ]


def test_extract_rejects_unsupported_file_type(tmp_path: Path) -> None:
    from opentrace_evidence.extract import extract_document

    source = tmp_path / "archive.zip"
    source.write_bytes(b"not extracted")
    with pytest.raises(ValueError, match="Supported types"):
        extract_document(source)


def test_cli_extract_writes_json(tmp_path: Path, monkeypatch) -> None:
    source = tmp_path / "source.txt"
    source.write_text("A sourced passage", encoding="utf-8")
    output = tmp_path / "extracted.json"

    monkeypatch.setattr(
        "sys.argv",
        ["opentrace-evidence", "extract", str(source), "--output", str(output)],
    )
    assert main() == 0
    result = json.loads(output.read_text(encoding="utf-8"))
    assert result["passages"][0]["source_ref"] == "line:1"



def test_timeline_sorts_events_and_preserves_classifications_and_sources(tmp_path: Path) -> None:
    from opentrace_evidence.timeline import build_timeline

    source = tmp_path / "events.json"
    source.write_text(json.dumps({"events": [
        {
            "event_date": "2024-03",
            "statement": "A witness reported a meeting.",
            "classification": "allegation",
            "source_file": "interview.txt",
            "source_ref": "line:14",
            "date_basis": "Date stated by the witness; not independently verified",
        },
        {
            "event_date": "2024-02-10",
            "statement": "The record contains an entry.",
            "classification": "source_statement",
            "source_file": "log.txt",
            "source_ref": "line:3",
            "date_basis": "Timestamp printed in the source record",
        },
        {
            "event_date": "2024",
            "statement": "Possible relationship between entries.",
            "classification": "inference",
            "source_file": "analysis.md",
            "source_ref": "paragraph:2",
            "date_basis": "Analyst inference; exact date unknown",
        },
    ]}), encoding="utf-8")

    result = build_timeline(source)
    assert [event["event_date"] for event in result["events"]] == [
        "2024", "2024-02-10", "2024-03"
    ]
    assert result["events"][0]["date_precision"] == "year"
    assert result["events"][1]["source_ref"] == "line:3"
    assert result["events"][2]["classification"] == "allegation"
    assert result["summary"]["event_count"] == 3
    assert "does not independently establish" in result["classification_note"]


def test_timeline_rejects_missing_source_reference(tmp_path: Path) -> None:
    from opentrace_evidence.timeline import build_timeline

    source = tmp_path / "events.json"
    source.write_text(json.dumps({"events": [{
        "event_date": "2024-02-30",
        "statement": "Entry",
        "classification": "source_statement",
        "source_file": "record.txt",
        "date_basis": "unknown",
    }]}), encoding="utf-8")

    with pytest.raises(ValueError, match="source_ref"):
        build_timeline(source)


def test_timeline_rejects_invalid_date_and_classification(tmp_path: Path) -> None:
    from opentrace_evidence.timeline import build_timeline

    source = tmp_path / "events.json"
    event = {
        "event_date": "2024-02-30",
        "statement": "Entry",
        "classification": "fact",
        "source_file": "record.txt",
        "source_ref": "line:1",
        "date_basis": "unknown",
    }
    source.write_text(json.dumps({"events": [event]}), encoding="utf-8")
    with pytest.raises(ValueError, match="Invalid event_date"):
        build_timeline(source)

    event["event_date"] = "2024-02-20"
    source.write_text(json.dumps({"events": [event]}), encoding="utf-8")
    with pytest.raises(ValueError, match="classification"):
        build_timeline(source)


def test_cli_timeline_writes_sorted_report(tmp_path: Path, monkeypatch) -> None:
    events_path = tmp_path / "events.json"
    output = tmp_path / "timeline.json"
    base = {
        "statement": "A record entry",
        "classification": "source_statement",
        "source_file": "record.txt",
        "source_ref": "line:1",
        "date_basis": "Date printed in source",
    }
    events_path.write_text(json.dumps({"events": [
        {**base, "event_date": "2025-01"},
        {**base, "event_date": "2024-12-31"},
    ]}), encoding="utf-8")

    monkeypatch.setattr(
        "sys.argv",
        ["opentrace-evidence", "timeline", str(events_path), "--output", str(output)],
    )
    assert main() == 0
    result = json.loads(output.read_text(encoding="utf-8"))
    assert result["events"][0]["event_date"] == "2024-12-31"
    assert result["summary"]["event_count"] == 2


def test_timeline_refuses_to_overwrite_input(tmp_path: Path) -> None:
    from opentrace_evidence.timeline import write_timeline

    source = tmp_path / "events.json"
    source.write_text('{"events": []}', encoding="utf-8")
    with pytest.raises(ValueError, match="must differ"):
        write_timeline(source, source)



def test_conflict_review_pairs_different_statements_under_same_topic(tmp_path: Path) -> None:
    from opentrace_evidence.conflicts import review_conflicts

    source = tmp_path / "records.json"
    source.write_text(json.dumps({"records": [
        {
            "record_id": "R1",
            "topic": "notice",
            "statement": "The letter was mailed on Monday.",
            "classification": "source_statement",
            "source_file": "mail-log.txt",
            "source_ref": "line:8",
        },
        {
            "record_id": "R2",
            "topic": "notice",
            "statement": "The recipient says no letter arrived.",
            "classification": "allegation",
            "source_file": "declaration.docx",
            "source_ref": "paragraph:4",
        },
        {
            "record_id": "R3",
            "topic": "notice",
            "statement": "The letter was mailed on Monday.",
            "classification": "source_statement",
            "source_file": "second-copy.txt",
            "source_ref": "line:2",
        },
        {
            "record_id": "R4",
            "topic": "school",
            "statement": "The student attended on Tuesday.",
            "classification": "source_statement",
            "source_file": "attendance.csv",
            "source_ref": "line:5",
        },
    ]}), encoding="utf-8")

    result = review_conflicts(source)
    assert result["candidate_count"] == 2
    assert all(item["topic"] == "notice" for item in result["candidates"])
    assert all(item["review_status"] == "human_review_required" for item in result["candidates"])
    assert all("not a finding of contradiction" in item["review_note"] for item in result["candidates"])
    assert result["candidates"][0]["record_a"]["source_ref"] == "line:8"


def test_conflict_review_validates_required_fields_and_unique_ids(tmp_path: Path) -> None:
    from opentrace_evidence.conflicts import review_conflicts

    source = tmp_path / "records.json"
    base = {
        "record_id": "R1",
        "topic": "topic",
        "statement": "A statement",
        "classification": "unknown",
        "source_file": "source.txt",
        "source_ref": "line:1",
    }
    source.write_text(json.dumps({"records": [base, base]}), encoding="utf-8")
    with pytest.raises(ValueError, match="Duplicate record_id"):
        review_conflicts(source)

    missing = {key: value for key, value in base.items() if key != "source_ref"}
    source.write_text(json.dumps({"records": [missing]}), encoding="utf-8")
    with pytest.raises(ValueError, match="source_ref"):
        review_conflicts(source)


def test_cli_review_conflicts_writes_report(tmp_path: Path, monkeypatch) -> None:
    source = tmp_path / "records.json"
    output = tmp_path / "review.json"
    base = {
        "topic": "timeline",
        "classification": "unknown",
        "source_file": "record.txt",
        "source_ref": "line:1",
    }
    source.write_text(json.dumps({"records": [
        {**base, "record_id": "A", "statement": "Entry A"},
        {**base, "record_id": "B", "statement": "Entry B"},
    ]}), encoding="utf-8")
    monkeypatch.setattr(
        "sys.argv",
        ["opentrace-evidence", "review-conflicts", str(source), "--output", str(output)],
    )
    assert main() == 0
    report = json.loads(output.read_text(encoding="utf-8"))
    assert report["candidate_count"] == 1
    assert report["candidates"][0]["record_b"]["record_id"] == "B"


def test_conflict_review_refuses_to_overwrite_input(tmp_path: Path) -> None:
    from opentrace_evidence.conflicts import write_conflict_review

    source = tmp_path / "records.json"
    source.write_text('{"records": []}', encoding="utf-8")
    with pytest.raises(ValueError, match="must differ"):
        write_conflict_review(source, source)
