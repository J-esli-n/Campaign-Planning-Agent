from __future__ import annotations

import json
from pathlib import Path


DEFAULT_SCHEMA = [
    "campaign_id",
    "budget",
    "primary_metric",
    "primary_direction",
    "protected_metric",
    "protected_limit",
    "protected_direction",
    "allocations_json",
    "allocated_budget",
    "unallocated_budget",
    "rationale",
    "test_json",
    "creative_edit",
    "change_condition",
]


def load_output_schema(path: Path) -> list[str]:
    if not path.exists():
        return DEFAULT_SCHEMA

    text = path.read_text(encoding="utf-8")
    for block in text.split("```json"):
        if "```" not in block:
            continue
        payload = block.split("```", 1)[0].strip()
        try:
            parsed = json.loads(payload)
        except json.JSONDecodeError:
            continue
        schema = parsed.get("output_schema") if isinstance(parsed, dict) else parsed
        if isinstance(schema, list) and all(isinstance(item, str) for item in schema):
            return schema
    return DEFAULT_SCHEMA
