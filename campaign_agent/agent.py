from __future__ import annotations

import math
from typing import Any

from .models import CampaignBrief, PerformanceEvidence
from .reasoner import ModelReasoner
from .tools import CampaignDataStore, RetrievalTools


def _passes_limit(value: float, limit: float, direction: str) -> bool:
    if direction == "higher":
        return value >= limit
    return value <= limit


def _primary_rank(value: float, direction: str) -> float:
    if direction == "higher":
        return value
    return 1.0 / max(value, 1e-9)


class CampaignPlanningAgent:
    def __init__(
        self,
        data: dict[str, Any],
        reasoner: ModelReasoner | None = None,
    ):
        self.store = CampaignDataStore(data)
        self.tools = RetrievalTools(self.store)
        self.reasoner = reasoner or ModelReasoner()

    def plan(self, campaign_id: str) -> dict[str, Any]:
        brief = self.tools.retrieve_brief(campaign_id)
        performance = self.tools.query_performance(campaign_id)
        creatives = self.tools.inspect_creatives(campaign_id)

        supported: list[PerformanceEvidence] = []
        incomplete: list[PerformanceEvidence] = []
        protected_failures: list[PerformanceEvidence] = []

        for evidence in performance:
            missing = (
                evidence.primary_value is None
                or evidence.protected_value is None
                or evidence.evidence_status != "complete"
                or evidence.sample_size < brief.minimum_sample_size
            )
            if missing:
                incomplete.append(evidence)
                continue

            if not _passes_limit(
                evidence.protected_value,
                brief.protected_limit,
                brief.protected_direction,
            ):
                protected_failures.append(evidence)
                continue

            supported.append(evidence)

        model_result = self.reasoner.reason(
            {
                "campaign": {
                    "campaign_id": brief.campaign_id,
                    "budget": brief.budget,
                    "primary_metric": brief.primary_metric,
                    "primary_direction": brief.primary_direction,
                    "protected_metric": brief.protected_metric,
                    "protected_limit": brief.protected_limit,
                    "protected_direction": brief.protected_direction,
                },
                "supported": [
                    {
                        "ad_id": item.ad_id,
                        "creative_id": item.creative_id,
                        "placement": item.placement,
                        "primary_value": item.primary_value,
                        "protected_value": item.protected_value,
                        "sample_size": item.sample_size,
                    }
                    for item in supported
                ],
                "incomplete": [
                    {
                        "ad_id": item.ad_id,
                        "creative_id": item.creative_id,
                        "placement": item.placement,
                        "primary_value": item.primary_value,
                        "protected_value": item.protected_value,
                        "sample_size": item.sample_size,
                    }
                    for item in incomplete
                ],
                "protected_failures": [
                    {
                        "ad_id": item.ad_id,
                        "creative_id": item.creative_id,
                        "placement": item.placement,
                        "primary_value": item.primary_value,
                        "protected_value": item.protected_value,
                    }
                    for item in protected_failures
                ],
                "creatives": [
                    {
                        "ad_id": item.ad_id,
                        "creative_id": item.creative_id,
                        "format": item.format,
                        "copy": item.copy,
                        "comparison_available": item.comparison_available,
                        "media_path": item.media_path,
                        "media_name": item.media_name,
                        "media_type": item.media_type,
                        "media_size_bytes": item.media_size_bytes,
                        "width": item.width,
                        "height": item.height,
                        "media_data_url": item.media_data_url,
                    }
                    for item in creatives
                ],
            }
        )

        allocations: list[dict[str, Any]] = []
        if supported:
            ranks = [
                _primary_rank(evidence.primary_value, brief.primary_direction)
                for evidence in supported
            ]
            if model_result and isinstance(
                model_result.get("allocation_scores"), dict
            ):
                model_scores = model_result["allocation_scores"]
                try:
                    model_ranks = [
                        float(model_scores.get(evidence.ad_id, rank))
                        for evidence, rank in zip(supported, ranks)
                    ]
                except (TypeError, ValueError):
                    model_ranks = []
                if all(
                    math.isfinite(score) and score >= 0
                    for score in model_ranks
                ) and sum(model_ranks) > 0:
                    ranks = model_ranks
            rank_total = sum(ranks)
            for evidence, rank in zip(supported, ranks):
                amount = brief.budget * rank / rank_total
                allocations.append(
                    {
                        "ad_id": evidence.ad_id,
                        "creative_id": evidence.creative_id,
                        "placement": evidence.placement,
                        "amount": round(amount, 2),
                        "primary_value": evidence.primary_value,
                        "protected_value": evidence.protected_value,
                        "evidence_status": "supported",
                    }
                )

        allocated = round(sum(item["amount"] for item in allocations), 2)
        unallocated = round(brief.budget - allocated, 2)

        test_candidates = incomplete + protected_failures
        test = None
        if test_candidates:
            candidate = test_candidates[0]
            test = {
                "ad_id": candidate.ad_id,
                "creative_id": candidate.creative_id,
                "placement": candidate.placement,
                "hypothesis": (
                    model_result.get("test_hypothesis")
                    if model_result and model_result.get("test_hypothesis")
                    else
                    "A controlled creative or placement test will provide enough "
                    "evidence to compare the primary and protected metrics."
                ),
                "success_criterion": (
                    f"{brief.primary_metric} improves while "
                    f"{brief.protected_metric} remains within "
                    f"{brief.protected_limit}."
                ),
            }

        creative_edit = None
        comparison_ready = any(
            creative.comparison_available
            and creative.campaign_id == campaign_id
            for creative in creatives
        )
        if comparison_ready and not supported:
            creative_edit = (
                model_result.get("creative_edit")
                if model_result and model_result.get("creative_edit")
                else
                "Create a controlled creative variant and compare it against "
                "the current version before allocating budget."
            )

        return {
            "campaign_id": campaign_id,
            "budget": brief.budget,
            "primary_metric": brief.primary_metric,
            "primary_direction": brief.primary_direction,
            "protected_metric": brief.protected_metric,
            "protected_limit": brief.protected_limit,
            "protected_direction": brief.protected_direction,
            "allocations": allocations,
            "allocated_budget": allocated,
            "unallocated_budget": unallocated,
            "rationale": (
                model_result.get("rationale")
                if model_result and model_result.get("rationale")
                else
                "Allocate only to evidence-complete placements that satisfy the "
                "protected metric limit."
                if supported
                else "No placement has enough supported evidence; keep the budget unallocated."
            ),
            "test": test,
            "creative_edit": creative_edit,
            "change_condition": (
                model_result.get("change_condition")
                if model_result and model_result.get("change_condition")
                else
                f"Reallocate when a placement has sufficient evidence that "
                f"{brief.primary_metric} improves and "
                f"{brief.protected_metric} remains within "
                f"{brief.protected_limit}."
            ),
            "tool_calls": [
                {
                    "tool": call.tool,
                    "campaign_id": call.campaign_id,
                    "arguments": call.arguments,
                }
                for call in self.tools.calls
                if call.campaign_id == campaign_id
            ],
        }

    def plan_all(self) -> list[dict[str, Any]]:
        return [self.plan(campaign_id) for campaign_id in self.store.briefs]
