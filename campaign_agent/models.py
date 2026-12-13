from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class CampaignBrief:
    campaign_id: str
    budget: float
    primary_metric: str
    primary_direction: str
    protected_metric: str
    protected_limit: float
    protected_direction: str = "lower"
    minimum_sample_size: int = 1

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "CampaignBrief":
        return cls(
            campaign_id=str(data["campaign_id"]),
            budget=float(data["budget"]),
            primary_metric=str(data["primary_metric"]),
            primary_direction=str(data["primary_direction"]).lower(),
            protected_metric=str(data["protected_metric"]),
            protected_limit=float(data["protected_limit"]),
            protected_direction=str(data.get("protected_direction", "lower")).lower(),
            minimum_sample_size=int(data.get("minimum_sample_size", 1)),
        )


@dataclass(frozen=True)
class PerformanceEvidence:
    campaign_id: str
    ad_id: str
    placement: str
    creative_id: str
    primary_value: float | None
    protected_value: float | None
    sample_size: int
    evidence_status: str = "complete"

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "PerformanceEvidence":
        primary = data.get("primary_value")
        protected = data.get("protected_value")
        return cls(
            campaign_id=str(data["campaign_id"]),
            ad_id=str(data["ad_id"]),
            placement=str(data["placement"]),
            creative_id=str(data["creative_id"]),
            primary_value=None if primary is None else float(primary),
            protected_value=None if protected is None else float(protected),
            sample_size=int(data.get("sample_size", 0)),
            evidence_status=str(data.get("evidence_status", "complete")).lower(),
        )


@dataclass(frozen=True)
class Creative:
    campaign_id: str
    ad_id: str
    creative_id: str
    format: str
    copy: str
    comparison_available: bool = False
    media_path: str | None = None
    media_name: str | None = None
    media_type: str | None = None
    media_size_bytes: int | None = None
    width: int | None = None
    height: int | None = None
    media_data_url: str | None = None

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Creative":
        return cls(
            campaign_id=str(data["campaign_id"]),
            ad_id=str(data["ad_id"]),
            creative_id=str(data["creative_id"]),
            format=str(data.get("format", "unknown")),
            copy=str(data.get("copy", "")),
            comparison_available=bool(data.get("comparison_available", False)),
            media_path=data.get("media_path"),
            media_name=data.get("media_name"),
            media_type=data.get("media_type"),
            media_size_bytes=data.get("media_size_bytes"),
            width=data.get("width"),
            height=data.get("height"),
            media_data_url=data.get("media_data_url"),
        )
