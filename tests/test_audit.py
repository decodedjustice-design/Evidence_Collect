import json
from pathlib import Path

import pytest

from opentrace_evidence.audit import audit_manifest, write_audit_report


def _write_manifest(path: Path, records: list[dict]) -> None:
    path.write_text(json.dumps({"files": records}), encoding="utf-8")


def test_audit_groups_duplicate_hashes_and_flags_empty_or_unhashed_files(tmp_path: Path) -> None:
    manifest = tmp_path / "manifest.json"
    digest = "a" * 64
    _write_manifest(manifest, [
        {"path": "copy-a.txt", "extension": ".txt", "size_bytes": 4, "sha256": digest, "status": "ok"},
        {"path": "folder/copy-b.txt", "extension": ".txt", "size_bytes": 4, "sha256": digest.upper(), "status": "ok"},
        {"path": "empty.pdf", "extension": ".pdf", "size_bytes": 0, "status": "ok"},
        {"path": "failed.docx", "extension": ".docx", "status": "error", "error": "Permission denied"},
    ])

    report = audit_manifest(manifest)
    assert report["summary"]["file_count"] == 4
    assert report["summary"]["duplicate_groups"] == 1
    assert report["summary"]["duplicate_file_count"] == 2
    assert report["duplicate_groups"][0]["paths"] == ["copy-a.txt", "folder/copy-b.txt"]
    assert report["empty_files"] == ["empty.pdf"]
    assert report["unhashed_files"] == ["empty.pdf", "failed.docx"]
    assert report["errors"] == [{"path": "failed.docx", "error": "Permission denied"}]
    assert report["extension_counts"] == {".docx": 1, ".pdf": 1, ".txt": 2}


def test_audit_rejects_invalid_manifest_shape(tmp_path: Path) -> None:
    manifest = tmp_path / "bad.json"
    manifest.write_text('{"not_files": []}', encoding="utf-8")
    with pytest.raises(ValueError, match="files"):
        audit_manifest(manifest)


def test_write_audit_report_refuses_to_overwrite_input(tmp_path: Path) -> None:
    manifest = tmp_path / "manifest.json"
    _write_manifest(manifest, [])
    with pytest.raises(ValueError, match="must differ"):
        write_audit_report(manifest, manifest)


def test_write_audit_report_writes_json(tmp_path: Path) -> None:
    manifest = tmp_path / "manifest.json"
    output = tmp_path / "reports" / "audit.json"
    _write_manifest(manifest, [
        {"path": "one.txt", "extension": ".txt", "size_bytes": 1, "sha256": "b" * 64, "status": "ok"}
    ])
    report = write_audit_report(manifest, output)
    saved = json.loads(output.read_text(encoding="utf-8"))
    assert saved == report
    assert saved["summary"]["file_count"] == 1
