import unittest
import csv
import tempfile
from pathlib import Path

from campaign_agent.agent import CampaignPlanningAgent
from campaign_agent.data_loader import load_dataset
from campaign_agent.evaluator import evaluate_all


DATA = {
    "campaigns": [
        {
            "campaign_id": "retailer",
            "budget": 1000,
            "primary_metric": "cost_per_fulfilled_order",
            "primary_direction": "lower",
            "protected_metric": "return_rate",
            "protected_limit": 0.08,
            "protected_direction": "lower",
            "minimum_sample_size": 100,
        }
    ],
    "performance": [
        {
            "campaign_id": "retailer",
            "ad_id": "ad-a",
            "placement": "feed",
            "creative_id": "creative-a",
            "primary_value": 20,
            "protected_value": 0.05,
            "sample_size": 500,
        },
        {
            "campaign_id": "retailer",
            "ad_id": "ad-b",
            "placement": "stories",
            "creative_id": "creative-b",
            "primary_value": 25,
            "protected_value": 0.07,
            "sample_size": 400,
        },
    ],
    "creatives": [
        {
            "campaign_id": "retailer",
            "ad_id": "ad-a",
            "creative_id": "creative-a",
            "format": "image",
            "comparison_available": True,
        }
    ],
}


class CampaignPlanningAgentTests(unittest.TestCase):
    def test_allocates_only_to_supported_evidence(self) -> None:
        plan = CampaignPlanningAgent(DATA).plan("retailer")

        self.assertEqual(plan["allocated_budget"], 1000)
        self.assertEqual(plan["unallocated_budget"], 0)
        self.assertEqual(len(plan["allocations"]), 2)
        self.assertTrue(
            all(item["protected_value"] <= 0.08 for item in plan["allocations"])
        )

    def test_keeps_budget_unallocated_when_evidence_is_missing(self) -> None:
        data = {
            **DATA,
            "performance": [
                {
                    "campaign_id": "retailer",
                    "ad_id": "ad-a",
                    "placement": "feed",
                    "creative_id": "creative-a",
                    "primary_value": None,
                    "protected_value": 0.05,
                    "sample_size": 500,
                }
            ],
        }
        plan = CampaignPlanningAgent(data).plan("retailer")

        self.assertEqual(plan["allocated_budget"], 0)
        self.assertEqual(plan["unallocated_budget"], 1000)
        self.assertIsNotNone(plan["test"])

    def test_keeps_budget_unallocated_when_protected_limit_fails(self) -> None:
        data = {
            **DATA,
            "performance": [
                {
                    "campaign_id": "retailer",
                    "ad_id": "ad-a",
                    "placement": "feed",
                    "creative_id": "creative-a",
                    "primary_value": 20,
                    "protected_value": 0.09,
                    "sample_size": 500,
                }
            ],
        }
        plan = CampaignPlanningAgent(data).plan("retailer")

        self.assertEqual(plan["allocated_budget"], 0)
        self.assertEqual(plan["unallocated_budget"], 1000)
        self.assertIsNotNone(plan["test"])

    def test_evaluator_passes_complete_plan(self) -> None:
        plan = CampaignPlanningAgent(DATA).plan("retailer")
        report = evaluate_all([plan])

        self.assertTrue(report["passed"])
        self.assertEqual(report["campaigns_passed"], 1)

    def test_loads_csv_dataset_and_local_media(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            with (root / "campaigns.csv").open(
                "w", encoding="utf-8", newline=""
            ) as stream:
                writer = csv.DictWriter(
                    stream,
                    fieldnames=[
                        "campaign_id",
                        "budget",
                        "primary_metric",
                        "primary_direction",
                        "protected_metric",
                        "protected_limit",
                    ],
                )
                writer.writeheader()
                writer.writerow(
                    {
                        "campaign_id": "retailer",
                        "budget": "1000",
                        "primary_metric": "cost_per_fulfilled_order",
                        "primary_direction": "lower",
                        "protected_metric": "return_rate",
                        "protected_limit": "0.08",
                    }
                )
            with (root / "performance.csv").open(
                "w", encoding="utf-8", newline=""
            ) as stream:
                writer = csv.DictWriter(
                    stream,
                    fieldnames=[
                        "campaign_id",
                        "ad_id",
                        "creative_id",
                        "placement",
                        "cost_per_fulfilled_order",
                        "return_rate",
                        "sample_size",
                    ],
                )
                writer.writeheader()
                writer.writerow(
                    {
                        "campaign_id": "retailer",
                        "ad_id": "ad-a",
                        "creative_id": "creative-a",
                        "placement": "feed",
                        "cost_per_fulfilled_order": "20",
                        "return_rate": "0.05",
                        "sample_size": "500",
                    }
                )
            with (root / "creatives.csv").open(
                "w", encoding="utf-8", newline=""
            ) as stream:
                writer = csv.DictWriter(
                    stream,
                    fieldnames=[
                        "campaign_id",
                        "ad_id",
                        "creative_id",
                        "format",
                        "copy",
                        "media_path",
                    ],
                )
                writer.writeheader()
                writer.writerow(
                    {
                        "campaign_id": "retailer",
                        "ad_id": "ad-a",
                        "creative_id": "creative-a",
                        "format": "image",
                        "copy": "Current creative",
                        "media_path": "creative-a.png",
                    }
                )
            (root / "creative-a.png").write_bytes(
                b"\x89PNG\r\n\x1a\n" + b"\x00" * 16
            )

            data = load_dataset(root)

        self.assertEqual(len(data["campaigns"]), 1)
        self.assertEqual(len(data["performance"]), 1)
        self.assertEqual(len(data["creatives"]), 1)
        self.assertEqual(data["creatives"][0]["media_name"], "creative-a.png")
        self.assertEqual(data["performance"][0]["primary_value"], 20)


if __name__ == "__main__":
    unittest.main()
