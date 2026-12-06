"""Extract text from supported documents with stable source references."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .manifest import sha256_file


def extract_document(source_path: Path) -> dict[str, Any]:
    """Extract text from TXT, PDF, or DOCX without modifying the source.

    PDF passages are identified by page number, DOCX passages by paragraph
    number, and plain-text passages by line number. PDF and DOCX support use
    optional dependencies installed with the ``extract`` extra.
    """
    source_path = source_path.expanduser().resolve()
    if not source_path.is_file():
        raise FileNotFoundError(f"Source file does not exist: {source_path}")

    suffix = source_path.suffix.lower()
    passages: list[dict[str, Any]] = []

    if suffix in {".txt", ".md", ".log", ".csv"}:
        text = source_path.read_text(encoding="utf-8-sig")
        for line_number, line in enumerate(text.splitlines(), start=1):
            if line.strip():
                passages.append({"source_ref": f"line:{line_number}", "text": line})
        file_type = "text"
    elif suffix == ".pdf":
        try:
            from pypdf import PdfReader
        except ImportError as exc:
            raise RuntimeError(
                "PDF extraction requires the optional dependency. Install with: "
                "python -m pip install -e '.[extract]'"
            ) from exc
        reader = PdfReader(str(source_path))
        for page_number, page in enumerate(reader.pages, start=1):
            page_text = page.extract_text() or ""
            if page_text.strip():
                passages.append({"source_ref": f"page:{page_number}", "text": page_text})
        file_type = "pdf"
    elif suffix == ".docx":
        try:
            from docx import Document
        except ImportError as exc:
            raise RuntimeError(
                "DOCX extraction requires the optional dependency. Install with: "
                "python -m pip install -e '.[extract]'"
            ) from exc
        document = Document(str(source_path))
        for paragraph_number, paragraph in enumerate(document.paragraphs, start=1):
            if paragraph.text.strip():
                passages.append({
                    "source_ref": f"paragraph:{paragraph_number}",
                    "text": paragraph.text,
                })
        file_type = "docx"
    else:
        raise ValueError(
            f"Unsupported file type '{suffix or '(no extension)'}'. "
            "Supported types: .txt, .md, .log, .csv, .pdf, .docx"
        )

    return {
        "schema_version": "1.0",
        "extracted_utc": datetime.now(timezone.utc).isoformat(),
        "source": {
            "filename": source_path.name,
            "sha256": sha256_file(source_path),
            "file_type": file_type,
        },
        "extraction_note": (
            "Text extraction is a convenience, not a guarantee of completeness. "
            "Scanned PDFs may require OCR, which this version does not perform."
        ),
        "passages": passages,
    }
