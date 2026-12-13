from __future__ import annotations

import json
import os
from typing import Any
from urllib.request import Request, urlopen


class ModelReasoner:
    def __init__(self) -> None:
        self.url = os.getenv("CAMPAIGN_MODEL_URL")
        self.api_key = os.getenv("CAMPAIGN_MODEL_API_KEY")
        self.model = os.getenv("CAMPAIGN_MODEL_NAME", "campaign-planner")

    def available(self) -> bool:
        return bool(self.url)

    def reason(self, evidence: dict[str, Any]) -> dict[str, Any] | None:
        if not self.available():
            return None
        media_urls = [
            creative["media_data_url"]
            for creative in evidence.get("creatives", [])
            if creative.get("media_data_url")
        ]
        text_content = json.dumps(evidence, separators=(",", ":"))
        user_content: Any = text_content
        if media_urls:
            user_content = [
                {"type": "text", "text": text_content},
                *[
                    {
                        "type": "image_url",
                        "image_url": {"url": media_url},
                    }
                    for media_url in media_urls
                ],
            ]
        payload = {
            "model": self.model,
            "messages": [
                {
                    "role": "system",
                    "content": (
                        "Return only JSON with keys rationale, allocation_scores, "
                        "test_hypothesis, creative_edit, and change_condition."
                    ),
                },
                {
                    "role": "user",
                    "content": user_content,
                },
            ],
            "temperature": 0,
        }
        headers = {"Content-Type": "application/json"}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        request = Request(
            self.url,
            data=json.dumps(payload).encode("utf-8"),
            headers=headers,
            method="POST",
        )
        try:
            with urlopen(request, timeout=30) as response:
                result = json.loads(response.read().decode("utf-8"))
            content = result["choices"][0]["message"]["content"]
            return json.loads(content)
        except (OSError, KeyError, IndexError, json.JSONDecodeError):
            return None
