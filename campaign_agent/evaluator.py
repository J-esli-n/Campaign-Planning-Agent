from __future__ import annotations

from typing import Any


def evaluate_plan(plan: dict[str, Any]) -> dict[str, Any]:
    failures: list[str] = []
    budget = float(plan["budget"])
    allocated = float(plan["allocated_budget"])
    unallocated = float(plan["unallocated_budget"])

    if abs(allocated + unallocated - budget) > 0.01:
        failures.append("allocated_budget + unallocated_budget must equal budget")
    if allocated > budget + 0.01:
        failures.append("allocated_budget exceeds campaign budget")
    if any(float(item["amount"]) < 0 for item in plan["allocations"]):
        failures.append("allocation amounts must be non-negative")

    protected_limit = float(plan["protected_limit"])
    protected_direction = plan.get("protected_direction", "lower")
    for item in plan["allocations"]:
        protected_value = float(item["protected_value"])
        limit_failed = (
            protected_value < protected_limit
            if protected_direction == "higher"
            else protected_value > protected_limit
        )
        if limit_failed:
            failures.append(
                f"allocation for {item['ad_id']} exceeds protected metric limit"
            )

    tools = {call["tool"] for call in plan.get("tool_calls", [])}
    required_tools = {
        "retrieve_brief",
        "query_performance",
        "inspect_creatives",
    }
    missing_tools = required_tools - tools
    if missing_tools:
        failures.append(
            "missing required tool calls: " + ", ".join(sorted(missing_tools))
        )

    if not plan.get("change_condition"):
        failures.append("plan must explain what would change the recommendation")
    if not plan.get("rationale"):
        failures.append("plan must contain a rationale")

    if not plan["allocations"] and unallocated != budget:
        failures.append("unsupported spending must remain unallocated")

    return {
        "campaign_id": plan["campaign_id"],
        "passed": not failures,
        "failures": failures,
    }


def evaluate_all(plans: list[dict[str, Any]]) -> dict[str, Any]:
    reports = [evaluate_plan(plan) for plan in plans]
    return {
        "passed": all(report["passed"] for report in reports),
        "campaigns_evaluated": len(reports),
        "campaigns_passed": sum(report["passed"] for report in reports),
        "reports": reports,
    }
