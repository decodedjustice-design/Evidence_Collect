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
