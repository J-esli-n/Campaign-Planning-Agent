from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from .models import CampaignBrief, Creative, PerformanceEvidence


@dataclass(frozen=True)
class ToolCall:
    tool: str
    campaign_id: str
    arguments: dict[str, Any]


class CampaignDataStore:
    def __init__(self, data: dict[str, Any]):
        self.briefs = {
            str(item["campaign_id"]): CampaignBrief.from_dict(item)
            for item in data.get("campaigns", [])
        }
        self.performance = [
            PerformanceEvidence.from_dict(item)
            for item in data.get("performance", [])
        ]
        self.creatives = [
            Creative.from_dict(item)
            for item in data.get("creatives", [])
        ]

    def brief(self, campaign_id: str) -> CampaignBrief:
        if campaign_id not in self.briefs:
            raise KeyError(f"Unknown campaign: {campaign_id}")
        return self.briefs[campaign_id]

    def performance_for(self, campaign_id: str) -> list[PerformanceEvidence]:
        return [
            evidence
            for evidence in self.performance
            if evidence.campaign_id == campaign_id
        ]

    def creatives_for(self, campaign_id: str) -> list[Creative]:
        return [
            creative
            for creative in self.creatives
            if creative.campaign_id == campaign_id
        ]


class RetrievalTools:
    def __init__(self, store: CampaignDataStore):
        self.store = store
        self.calls: list[ToolCall] = []

    def retrieve_brief(self, campaign_id: str) -> CampaignBrief:
        self.calls.append(
            ToolCall("retrieve_brief", campaign_id, {"campaign_id": campaign_id})
        )
        return self.store.brief(campaign_id)

    def query_performance(self, campaign_id: str) -> list[PerformanceEvidence]:
        self.calls.append(
            ToolCall("query_performance", campaign_id, {"campaign_id": campaign_id})
        )
        return self.store.performance_for(campaign_id)

    def inspect_creatives(self, campaign_id: str) -> list[Creative]:
        self.calls.append(
            ToolCall("inspect_creatives", campaign_id, {"campaign_id": campaign_id})
        )
        return self.store.creatives_for(campaign_id)
