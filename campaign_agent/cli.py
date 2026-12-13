from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path
from typing import Any

from .agent import CampaignPlanningAgent
from .data_loader import load_dataset
from .evaluator import evaluate_all
from .schema import load_output_schema


def _csv_row(
    plan: dict[str, Any],
    schema: list[str],
) -> dict[str, Any]:
    values = {
        "campaign_id": plan["campaign_id"],
        "budget": plan["budget"],
        "primary_metric": plan["primary_metric"],
        "primary_direction": plan["primary_direction"],
        "protected_metric": plan["protected_metric"],
        "protected_limit": plan["protected_limit"],
        "protected_direction": plan["protected_direction"],
        "allocations_json": json.dumps(plan["allocations"], separators=(",", ":")),
        "allocated_budget": plan["allocated_budget"],
        "unallocated_budget": plan["unallocated_budget"],
        "rationale": plan["rationale"],
        "test_json": json.dumps(plan["test"], separators=(",", ":")),
        "creative_edit": plan["creative_edit"] or "",
        "change_condition": plan["change_condition"],
    }
    return {
        field: values.get(field, "")
        for field in schema
    }


def run(
    input_path: Path,
    output_path: Path,
    eval_path: Path | None = None,
    schema_path: Path | None = None,
) -> None:
    data = load_dataset(input_path, exclude_paths=[output_path])
    agent = CampaignPlanningAgent(data)
    plans = agent.plan_all()
    schema = load_output_schema(
        schema_path or Path(__file__).resolve().parents[1] / "problem_statement.md"
    )

    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8", newline="") as output:
        writer = csv.DictWriter(output, fieldnames=schema)
        writer.writeheader()
        writer.writerows(_csv_row(plan, schema) for plan in plans)

    if eval_path is not None:
        eval_path.parent.mkdir(parents=True, exist_ok=True)
        eval_path.write_text(
            json.dumps(evaluate_all(plans), indent=2),
            encoding="utf-8",
        )


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the campaign planning agent")
    parser.add_argument("input", type=Path, help="Input JSON dataset")
    parser.add_argument("output", type=Path, help="Output CSV")
    parser.add_argument("--eval", type=Path, help="Optional evaluation JSON report")
    parser.add_argument(
        "--schema",
        type=Path,
        default=Path(__file__).resolve().parents[1] / "problem_statement.md",
        help="Problem statement containing the output schema",
    )
    args = parser.parse_args()
    run(args.input, args.output, args.eval, args.schema)


if __name__ == "__main__":
    main()
