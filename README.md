# Campaign Planning Agent

An offline, dependency-free Python agent that creates evidence-based campaign
budgets and evaluates the complete plan.

## Run

```powershell
python -m campaign_agent input-folder output.csv --eval evaluation.json --schema problem_statement.md
```

The input can be a folder containing campaign, performance, and creative CSV
files plus local image/video files. JSON input remains supported for
backward compatibility.

## Input schema

The input is a JSON object containing `campaigns`, `performance`, and
`creatives`.

```json
{
  "campaigns": [
    {
      "campaign_id": "retailer",
      "budget": 1000,
      "primary_metric": "cost_per_fulfilled_order",
      "primary_direction": "lower",
      "protected_metric": "return_rate",
      "protected_limit": 0.08,
      "protected_direction": "lower",
      "minimum_sample_size": 100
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
      "evidence_status": "complete"
    }
  ],
  "creatives": [
    {
      "campaign_id": "retailer",
      "ad_id": "ad-a",
      "creative_id": "creative-a",
      "format": "image",
      "copy": "Current creative copy",
      "comparison_available": true
    }
  ]
}
```

`primary_direction` and `protected_direction` accept `higher` or `lower`.
The agent only allocates to complete evidence that satisfies the protected
limit. Missing or insufficient evidence produces a test proposal and leaves
the corresponding budget unallocated.

## Optional model-assisted reasoning

Set `CAMPAIGN_MODEL_URL` to an OpenAI-compatible chat-completions endpoint.
Optional variables are `CAMPAIGN_MODEL_API_KEY` and `CAMPAIGN_MODEL_NAME`.
When a URL is configured, the agent sends structured evidence and local
image data to the endpoint. If the endpoint is unavailable, the agent uses
the deterministic evidence checks as a safe fallback.

## Tests

```powershell
python -m unittest discover -s tests
```
