# OpenTrace Evidence Toolkit

A local-first, open-source utility for creating traceable inventories of files used in research, investigations, records review, and digital evidence workflows.

> **Status:** Early prototype. Not a forensic certification tool, legal advice, or proof that a file is authentic or truthful.

## Current capabilities

- Create a JSON file manifest with relative paths, file sizes, extensions, UTC modification timestamps, SHA-256 digests, and errors.
- Compare a folder against a saved manifest to identify unchanged, modified, added, and missing files.
- Export manifest records to CSV for spreadsheet review.
- Extract text from supported files into JSON passages with source references and a SHA-256 hash of the original source file.
- Sort human-reviewed event records into a source-linked chronology while preserving explicit classifications and date precision.
- Produce human-review candidates for differing source-linked statements that share an explicitly assigned topic.

A matching SHA-256 digest can help detect whether a file has changed relative to a previously recorded digest. It does **not** independently prove authorship, origin, chain of custody, or truthfulness.

## Privacy by default

- Processing happens locally on the computer running the tool; files are not uploaded to a server or AI provider.
- Inventory manifests contain file metadata and hashes, not document text. The separate `extract` command deliberately writes extracted text into its JSON output.
- Filenames, directory structures, metadata, and extracted text can contain sensitive information. Review outputs before sharing or committing them.
- Do not commit private case materials, personal data, credentials, or sensitive generated reports to a public repository.
- Preserve original files and work from copies. This tool does not provide forensic certification or establish chain of custody.

## Requirements

- Python 3.10 or newer
- No third-party dependencies for inventory, verification, or CSV export
- Optional extraction dependencies: `pypdf` for PDF files and `python-docx` for DOCX files

## Quick start

Install the basic tool from the repository root:

```bash
python -m pip install -e .
```

For PDF and DOCX extraction, install the optional extraction dependencies:

```bash
python -m pip install -e ".[extract]"
```

For development and tests:

```bash
python -m pip install -e ".[dev,extract]"
pytest
```

## Commands

Create a manifest:

```bash
opentrace-evidence manifest ./evidence-folder --output evidence-manifest.json
```

Compare the current folder with the saved manifest:

```bash
opentrace-evidence verify ./evidence-folder --manifest evidence-manifest.json
```

The verification report classifies files as unchanged, modified, added, or missing. It returns a nonzero exit code when modifications, missing files, or processing errors are found. Save a report with `--output verification-report.json` if desired.

Export a manifest to CSV:

```bash
opentrace-evidence export-csv evidence-manifest.json --output evidence-manifest.csv
```

Extract text with line-level source references from a text file:

```bash
opentrace-evidence extract ./notes.txt --output extracted.json
```

Supported text formats are TXT, Markdown, LOG, and CSV. With the optional dependencies installed, PDF pages and DOCX paragraphs are also supported:

```bash
opentrace-evidence extract ./document.pdf --output extracted.json
opentrace-evidence extract ./document.docx --output extracted.json
```

Each extraction output identifies the source filename, SHA-256 digest, and source location for each passage (`line:`, `page:`, or `paragraph:`). This initial version does not perform OCR; scanned PDFs may produce no text. Text extraction can be incomplete, so compare it with the original document before relying on it.

Build a source-linked timeline from a human-reviewed JSON event list:

```bash
opentrace-evidence timeline events.json --output evidence-timeline.json
```

Each event must include `event_date` (`YYYY`, `YYYY-MM`, or `YYYY-MM-DD`), `statement`, `classification`, `source_file`, `source_ref`, and `date_basis`. Supported classifications are `source_statement`, `allegation`, `inference`, `disputed`, and `unknown`. The tool sorts entries chronologically and records date precision. It does not infer dates from document text or decide whether an event happened. For example, `source_statement` means only that the cited source contains the statement—not that the statement has been independently proven.

Example `events.json`:

```json
{
  "events": [
    {
      "event_date": "2025-03-17",
      "statement": "The case note records a placement change.",
      "classification": "source_statement",
      "source_file": "case-note.txt",
      "source_ref": "line:42",
      "date_basis": "Date printed in the cited case note"
    },
    {
      "event_date": "2025-03",
      "statement": "A person alleges that notice was not received.",
      "classification": "allegation",
      "source_file": "declaration.docx",
      "source_ref": "paragraph:8",
      "date_basis": "Month identified by the declarant; exact day unknown"
    }
  ]
}
```

Compare source-linked records that you have explicitly assigned to the same topic:

```bash
opentrace-evidence review-conflicts records.json --output conflict-review.json
```

Each record must contain a unique `record_id`, a `topic`, a `statement`, a `classification`, a `source_file`, and a `source_ref`. The tool pairs differing statements within each topic and includes both source references. It does not use semantic AI to decide whether statements are contradictory; different wording may describe compatible facts, different time periods, or different scopes. Every result is marked `human_review_required`. Check both original sources in context before drawing conclusions.

Example `records.json`:

```json
{
  "records": [
    {
      "record_id": "R1",
      "topic": "notice",
      "statement": "The case log records that a letter was mailed.",
      "classification": "source_statement",
      "source_file": "mail-log.txt",
      "source_ref": "line:8"
    },
    {
      "record_id": "R2",
      "topic": "notice",
      "statement": "The recipient states that no letter arrived.",
      "classification": "allegation",
      "source_file": "declaration.docx",
      "source_ref": "paragraph:4"
    }
  ]
}
```

## Project roadmap

1. **File inventory** — implemented recursive inventory with relative paths, metadata, SHA-256 digests, and recorded read errors.
2. **Verification** — implemented comparison against a saved manifest, including unchanged, modified, added, missing, and error states.
3. **CSV export** — implemented spreadsheet-friendly manifest export.
4. **Source-linked extraction** — implemented TXT/MD/LOG/CSV extraction and optional PDF/DOCX support, with line, page, or paragraph references.
5. **Timeline builder** — implemented chronological sorting of human-reviewed events while preserving classifications, source references, and date precision.
6. **Manifest audit** — implemented review of duplicate hashes, empty files, missing or invalid hashes, read errors, and extension counts.
7. **Conflict-review candidates** — implemented source-linked pairing of differing statements within an explicitly assigned topic; all candidates require human review.
8. **Next priorities** — improve input/schema validation, expand edge-case tests, publish reproducible release instructions, and evaluate additional formats only with clear limitations and test fixtures.

Roadmap status describes repository functionality, not forensic validation or proof that a record is authentic. Proposed features should preserve local-first processing and make uncertainty visible.
 
## Evidence and accuracy principles

- Preserve original files; work from copies.
- Keep source references with extracted information.
- Separate source facts, user assertions, inferences, and unresolved questions.
- Record tool errors rather than silently skipping files.
- Treat extracted timestamps as metadata, not automatically as proof of when an event occurred.
- Do not claim a hash alone establishes authenticity or chain of custody.

## Contributing

Bug reports, tests, documentation improvements, and focused feature proposals are welcome. See [CONTRIBUTING.md](CONTRIBUTING.md) for setup, testing, privacy, and pull request guidance. Please do not include real people's sensitive records in issues, pull requests, test fixtures, or screenshots. Use synthetic examples.

## License

MIT. See [LICENSE](LICENSE).
