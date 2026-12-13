from __future__ import annotations

import csv
from pathlib import Path
from typing import Any

from .media import media_index


ALIASES = {
    "campaign_id": ("campaign_id", "client_id", "campaign", "campaign_name"),
    "budget": ("budget", "fixed_budget", "client_budget", "campaign_budget"),
    "primary_metric": ("primary_metric", "objective", "goal", "primary_result"),
    "primary_direction": ("primary_direction", "objective_direction"),
    "protected_metric": ("protected_metric", "second_metric", "guardrail_metric"),
    "protected_limit": (
        "protected_limit",
        "second_metric_limit",
        "guardrail_limit",
        "limit",
    ),
    "protected_direction": ("protected_direction", "guardrail_direction"),
    "ad_id": ("ad_id", "ad", "ad_name"),
    "placement": ("placement", "placement_name", "site", "channel"),
    "creative_id": ("creative_id", "creative", "creative_name", "asset_id"),
    "primary_value": ("primary_value", "result_value", "performance_value"),
    "protected_value": ("protected_value", "guardrail_value"),
    "sample_size": ("sample_size", "samples", "impressions", "observations"),
    "media_path": ("media_path", "file_path", "asset_path", "local_media"),
    "format": ("format", "creative_format", "asset_type"),
    "copy": ("copy", "creative_copy", "ad_copy", "text"),
    "comparison_available": (
        "comparison_available",
        "has_comparison",
        "comparison_ready",
    ),
}


def _normalise_key(value: str) -> str:
    return value.strip().lower().replace(" ", "_").replace("-", "_")


def _find(row: dict[str, str], canonical: str) -> str | None:
    normalised = {_normalise_key(key): value for key, value in row.items()}
    for alias in ALIASES[canonical]:
        if alias in normalised:
            return normalised[alias]
    return None


def _to_float(value: str | None) -> float | None:
    if value is None or not value.strip():
        return None
    try:
        return float(value)
    except ValueError:
        return None


def _to_int(value: str | None) -> int:
    parsed = _to_float(value)
    return int(parsed) if parsed is not None else 0


def _read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def _campaign_row(row: dict[str, str]) -> dict[str, Any] | None:
    campaign_id = _find(row, "campaign_id")
    budget = _to_float(_find(row, "budget"))
    primary_metric = _find(row, "primary_metric")
    protected_metric = _find(row, "protected_metric")
    protected_limit = _to_float(_find(row, "protected_limit"))
    if not campaign_id or budget is None or not primary_metric:
        return None
    return {
        "campaign_id": campaign_id,
        "budget": budget,
        "primary_metric": primary_metric,
        "primary_direction": _find(row, "primary_direction") or "higher",
        "protected_metric": protected_metric or "protected_metric",
        "protected_limit": protected_limit if protected_limit is not None else 0,
        "protected_direction": _find(row, "protected_direction") or "lower",
        "minimum_sample_size": 1,
    }


def _performance_row(
    row: dict[str, str],
    campaign: dict[str, Any],
) -> dict[str, Any] | None:
    campaign_id = _find(row, "campaign_id")
    ad_id = _find(row, "ad_id")
    if not campaign_id or not ad_id:
        return None
    primary_value = _to_float(_find(row, "primary_value"))
    protected_value = _to_float(_find(row, "protected_value"))
    if primary_value is None:
        primary_value = _to_float(
            row.get(campaign["primary_metric"])
            or row.get(campaign["primary_metric"].lower())
        )
    if protected_value is None:
        protected_value = _to_float(
            row.get(campaign["protected_metric"])
            or row.get(campaign["protected_metric"].lower())
        )
    return {
        "campaign_id": campaign_id,
        "ad_id": ad_id,
        "placement": _find(row, "placement") or "unspecified",
        "creative_id": _find(row, "creative_id") or ad_id,
        "primary_value": primary_value,
        "protected_value": protected_value,
        "sample_size": _to_int(_find(row, "sample_size")),
        "evidence_status": "complete",
    }


def _creative_row(
    row: dict[str, str],
    media: dict[str, dict[str, Any]],
) -> dict[str, Any] | None:
    campaign_id = _find(row, "campaign_id")
    creative_id = _find(row, "creative_id")
    if not campaign_id or not creative_id:
        return None
    if not any(
        (
            _find(row, "media_path"),
            _find(row, "copy"),
            _find(row, "format"),
            _find(row, "comparison_available"),
        )
    ):
        return None
    media_path = _find(row, "media_path")
    media_metadata: dict[str, Any] = {}
    if media_path:
        media_metadata = media.get(Path(media_path).stem.lower(), {})
    if not media_metadata:
        media_metadata = media.get(creative_id.lower(), {})
    return {
        "campaign_id": campaign_id,
        "ad_id": _find(row, "ad_id") or creative_id,
        "creative_id": creative_id,
        "format": _find(row, "format") or media_metadata.get("media_type", "unknown"),
        "copy": _find(row, "copy") or "",
        "comparison_available": bool(
            _find(row, "comparison_available")
            and _find(row, "comparison_available").lower() in {"true", "yes", "1"}
        ),
        **media_metadata,
    }


def load_dataset(
    input_path: Path,
    exclude_paths: list[Path] | None = None,
) -> dict[str, Any]:
    if input_path.is_file() and input_path.suffix.lower() == ".json":
        import json

        return json.loads(input_path.read_text(encoding="utf-8"))

    input_dir = input_path if input_path.is_dir() else input_path.parent
    media = media_index(input_dir)
    excluded = {
        path.resolve()
        for path in (exclude_paths or [])
    }
    csv_paths = sorted(
        path
        for path in input_dir.glob("*.csv")
        if path.resolve() not in excluded
    )
    rows = [(path, _read_csv(path)) for path in csv_paths]

    campaigns: list[dict[str, Any]] = []
    performance: list[dict[str, Any]] = []
    creatives: list[dict[str, Any]] = []

    all_rows = [row for _, csv_rows in rows for row in csv_rows]
    for row in all_rows:
        campaign = _campaign_row(row)
        if campaign:
            campaigns.append(campaign)

    campaign_lookup = {item["campaign_id"]: item for item in campaigns}
    for row in all_rows:
        creative = _creative_row(row, media)
        if creative:
            creatives.append(creative)
            continue
        campaign_id = _find(row, "campaign_id")
        campaign = campaign_lookup.get(campaign_id)
        if campaign:
            performance_row = _performance_row(row, campaign)
            if performance_row:
                performance.append(performance_row)

    return {
        "campaigns": campaigns,
        "performance": performance,
        "creatives": creatives,
    }
