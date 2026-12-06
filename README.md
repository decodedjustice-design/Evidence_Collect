# OpenTrace Evidence Toolkit

A local-first, open-source utility for creating traceable inventories of files used in research, investigations, records review, and digital evidence workflows.

> **Status:** Early prototype. Not a forensic certification tool, legal advice, or proof that a file is authentic or truthful.

## Current capabilities

The command-line tool creates a JSON manifest for files in a folder, compares the folder against a saved manifest, and exports manifest records to spreadsheet-friendly CSV. For each file, the manifest records:

- Relative file path
- File size in bytes
- File extension
- Last-modified timestamp in UTC
- SHA-256 digest
- Any read or hashing error encountered

The manifest helps document which bytes were present when the inventory was created. A matching SHA-256 digest can help detect whether a file has changed relative to a previously recorded digest. It does **not** independently prove authorship, origin, chain of custody, or truthfulness.

## Privacy by default

- Processing happens locally on the computer running the tool.
- No files are uploaded to a server or AI provider.
- The tool records file metadata and hashes, not document contents.
- Review the output before sharing it: filenames and directory structure can themselves contain sensitive information.
- Do not commit private case materials, personal data, credentials, or generated manifests containing sensitive paths to a public repository.

## Requirements

- Python 3.10 or newer
- No third-party runtime dependencies

## Quick start

Install the project from the repository root:

```bash
python -m pip install -e .
```

Create a JSON manifest:

```bash
opentrace-evidence manifest ./sample-folder --output manifest.json
```

The command writes a JSON file containing the inventory and a summary. Use a destination outside the folder being inventoried where practical.

Run tests:

```bash
python -m pip install -e ".[dev]"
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

Export a manifest to CSV for spreadsheet review:

```bash
opentrace-evidence export-csv evidence-manifest.json --output evidence-manifest.csv
```

The CSV includes each file's path, extension, size, modification timestamp, SHA-256 digest, status, and any recorded error. The exporter refuses to overwrite the source JSON manifest.

## Project roadmap

1. **File inventory** — local SHA-256 hashing and metadata manifest.
2. **Verification** — implemented initial comparison of current files against a saved manifest.
3. **CSV export** — implemented spreadsheet-friendly manifest export.
4. **Document extraction** — optional text and metadata extraction with explicit source references.
5. **Timeline builder** — events linked to exact source files and page/line references.
6. **Review assistance** — flag possible inconsistencies for human verification; never silently convert AI output into established fact.

## Evidence and accuracy principles

- Preserve original files; work from copies.
- Keep source references with extracted information.
- Separate source facts, user assertions, inferences, and unresolved questions.
- Record tool errors rather than silently skipping files.
- Treat extracted timestamps as metadata, not automatically as proof of when an event occurred.
- Do not claim a hash alone establishes authenticity or chain of custody.

## Contributing

Bug reports, tests, documentation improvements, and focused feature proposals are welcome. Please do not include real people's sensitive records in issues, pull requests, test fixtures, or screenshots. Use synthetic examples.

## License

MIT. See [LICENSE](LICENSE).
