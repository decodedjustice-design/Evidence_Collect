# Contributing to OpenTrace Evidence Toolkit

Thank you for considering a contribution. OpenTrace is an early-stage, local-first utility for file inventories, source references, verification reports, timelines, and human-reviewed evidence analysis.

## Before opening a change

- For a substantial feature, open an issue first so the scope and expected behavior can be discussed.
- Keep pull requests focused. Prefer one behavior change or documentation improvement per pull request.
- Use synthetic files and invented names, dates, and statements in tests, examples, screenshots, and issue reports.
- Never commit real case files, personal information, confidential records, credentials, generated reports from real matters, or private directory paths.
- Do not describe a hash as proof of authenticity, authorship, origin, chain of custody, or truthfulness.
- Keep automated outputs framed as review aids. The tool must not silently promote an allegation, inference, or unverified statement into an established fact.

## Set up a development environment

Python 3.10 or newer is required. From the repository root:

```bash
python -m venv .venv
```

Activate the environment, then install the development and optional document-extraction dependencies:

```bash
python -m pip install -e ".[dev,extract]"
```

Run the test suite:

```bash
pytest -q
```

The GitHub Actions workflow runs the test suite on Python 3.10, 3.11, and 3.12. Please add or update tests for behavior changes and keep tests deterministic and offline; tests should not require access to real records or external services.

## Code and test expectations

- Follow the existing Python style and use clear names and focused functions.
- Use `pathlib.Path` for filesystem paths and UTF-8 for text files unless a format requires otherwise.
- Preserve source references, original date precision, and explicit record classifications.
- Handle malformed input and file-read failures explicitly rather than silently dropping records.
- Avoid destructive operations and refuse to overwrite source inputs when writing reports.
- Document limitations where output could be mistaken for a factual or forensic conclusion.
- Do not add a network service, telemetry, or AI-provider upload to this local-first tool without prior discussion and explicit design review.

## Pull request checklist

Before submitting, confirm:

- [ ] The change has a clear, limited purpose.
- [ ] Tests cover new behavior and relevant edge cases.
- [ ] `pytest -q` passes locally.
- [ ] Documentation and examples match the actual CLI behavior.
- [ ] Examples and fixtures contain only synthetic data.
- [ ] Privacy, source attribution, date precision, and uncertainty are preserved.
- [ ] The change does not claim forensic certification or conclusions the software cannot establish.

In the pull request description, explain the problem, the approach, the tests run, and any known limitations. If a test could not be run, say so directly.

## Reporting security or privacy concerns

Do not publish sensitive data or credentials in an issue. For a concern that could expose private information or compromise users, contact the repository maintainer privately through the GitHub profile rather than posting exploit details publicly.
