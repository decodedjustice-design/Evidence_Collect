"""Find source-linked statement pairs that merit human comparison.

This module does not determine that statements contradict each other. It groups
records explicitly assigned the same topic and emits review candidates.
"""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


def review_conflicts(input_path: Path) -> dict[str, Any]:
    """Return pairs of distinct statements sharing a user-assigned topic."""
    input_path = input_path.expanduser().resolve()
    try:
        data = json.loads(input_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ValueError(f"Invalid JSON in review input: {exc}") from exc

    if not isinstance(data, dict) or not isinstance(data.get("records"), list):
        raise ValueError("Review input must be a JSON object with a 'records' list")

    records: list[dict[str, Any]] = []
    required = ("record_id", "topic", "statement", "classification", "source_file", "source_ref")
    seen_ids: set[str] = set()
    for index, record in enumerate(data["records"]):
        label = f"records[{index}]"
        if not isinstance(record, dict):
            raise ValueError(f"{label} must be an object")
        for field in required:
            if not isinstance(record.get(field), str) or not record[field].strip():
                raise ValueError(f"{label}.{field} must be a non-empty string")
        record_id = record["record_id"].strip()
        if record_id in seen_ids:
            raise ValueError(f"Duplicate record_id: {record_id}")
        seen_ids.add(record_id)
        records.append({**record, **{
            field: record[field].strip()
            for field in required
        }})

    grouped: dict[str, list[dict[str, Any]]] = {}
    for record in records:
        grouped.setdefault(record["topic"], []).append(record)

    candidates: list[dict[str, Any]] = []
    for topic in sorted(grouped, key=str.casefold):
        group = grouped[topic]
        for left_index, left in enumerate(group):
            for right in group[left_index + 1:]:
                if left["statement"].casefold() == right["statement"].casefold():
                    continue
                candidates.append({
                    "topic": topic,
                    "record_a": {
                        "record_id": left["record_id"],
                        "statement": left["statement"],
                        "classification": left["classification"],
                        "source_file": left["source_file"],
                        "source_ref": left["source_ref"],
                    },
                    "record_b": {
                        "record_id": right["record_id"],
                        "statement": right["statement"],
                        "classification": right["classification"],
                        "source_file": right["source_file"],
                        "source_ref": right["source_ref"],
                    },
                    "review_status": "human_review_required",
                    "review_note": (
                        "Statements differ and share a user-assigned topic. "
                        "This is a comparison candidate, not a finding of contradiction."
                    ),
                })

    return {
        "schema_version": "1.0",
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "source_input": input_path.name,
        "method_note": (
            "Candidates are generated only from records explicitly assigned the same topic. "
            "Different wording may be consistent, refer to different times, or differ in scope. "
            "Read both source passages in context before drawing a conclusion."
        ),
        "candidate_count": len(candidates),
        "candidates": candidates,
    }


def write_conflict_review(input_path: Path, output_path: Path) -> dict[str, Any]:
    """Write a review report without overwriting its input."""
    input_resolved = input_path.expanduser().resolve()
    output_resolved = output_path.expanduser().resolve()
    if input_resolved == output_resolved:
        raise ValueError("Review output path must differ from the input path")
    result = review_conflicts(input_resolved)
    output_resolved.parent.mkdir(parents=True, exist_ok=True)
    output_resolved.write_text(
        json.dumps(result, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    return result
