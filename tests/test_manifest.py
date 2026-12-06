import hashlib
import json
from pathlib import Path

from opentrace_evidence.cli import main
from opentrace_evidence.manifest import build_manifest, sha256_file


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
