"""Build a source-linked, human-reviewed chronology from event records."""

from __future__ import annotations

import json
import re
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any

CLASSIFICATIONS = {
    "source_statement",
    "allegation",
    "inference",
    "disputed",
    "unknown",
}
_DATE_PATTERN = re.compile(r"^(\d{4})(?:-(\d{2})(?:-(\d{2}))?)?$")


def _date_sort_key(value: str) -> tuple[int, int, int]:
    """Sort year, month, and day precision without pretending missing precision exists."""
    match = _DATE_PATTERN.fullmatch(value)
    if not match:
        raise ValueError(
            f"Invalid event_date {value!r}; use YYYY, YYYY-MM, or YYYY-MM-DD"
        )
    year, month, day = match.groups()
    month_num = int(month or 1)
    day_num = int(day or 1)
    try:
        date(int(year), month_num, day_num)
    except ValueError as exc:
        raise ValueError(f"Invalid event_date {value!r}") from exc
    return (int(year), month_num, day_num)


def build_timeline(input_path: Path) -> dict[str, Any]:
    """Validate and chronologically sort human-authored event records."""
    input_path = input_path.expanduser().resolve()
    try:
        data = json.loads(input_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ValueError(f"Invalid JSON in timeline input: {exc}") from exc

    if not isinstance(data, dict) or not isinstance(data.get("events"), list):
        raise ValueError("Timeline input must be a JSON object with an 'events' list")

    validated: list[dict[str, Any]] = []
    required = ("event_date", "statement", "classification", "source_file", "source_ref", "date_basis")
    for index, event in enumerate(data["events"]):
        label = f"events[{index}]"
        if not isinstance(event, dict):
            raise ValueError(f"{label} must be an object")
        for field in required:
            if not isinstance(event.get(field), str) or not event[field].strip():
                raise ValueError(f"{label}.{field} must be a non-empty string")
        sort_key = _date_sort_key(event["event_date"])
        classification = event["classification"].strip().lower()
        if classification not in CLASSIFICATIONS:
            choices = ", ".join(sorted(CLASSIFICATIONS))
            raise ValueError(f"{label}.classification must be one of: {choices}")
        normalized = dict(event)
        normalized["classification"] = classification
        normalized["date_precision"] = (
            "day" if len(event["event_date"]) == 10
            else "month" if len(event["event_date"]) == 7
            else "year"
        )
        normalized["_sort_key"] = sort_key
        normalized["_input_order"] = index
        validated.append(normalized)

    validated.sort(key=lambda item: (item["_sort_key"], item["_input_order"]))
    for event in validated:
        event.pop("_sort_key")
        event.pop("_input_order")

    return {
        "schema_version": "1.0",
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "source_input": input_path.name,
        "classification_note": (
            "Labels are review categories, not judicial findings. "
            "'source_statement' means the cited source contains the statement; "
            "it does not independently establish that the statement is true. "
            "Inferences must remain distinct from allegations and disputed entries."
        ),
        "events": validated,
        "summary": {
            "event_count": len(validated),
            "classifications": {
                classification: sum(
                    1 for event in validated
                    if event["classification"] == classification
                )
                for classification in sorted(CLASSIFICATIONS)
            },
        },
    }


def write_timeline(input_path: Path, output_path: Path) -> dict[str, Any]:
    """Build and write a timeline JSON report, refusing to overwrite the input."""
    input_resolved = input_path.expanduser().resolve()
    output_resolved = output_path.expanduser().resolve()
    if input_resolved == output_resolved:
        raise ValueError("Timeline output path must differ from the input path")
    result = build_timeline(input_resolved)
    output_resolved.parent.mkdir(parents=True, exist_ok=True)
    output_resolved.write_text(
        json.dumps(result, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    return result
