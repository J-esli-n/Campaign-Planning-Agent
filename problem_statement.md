# Campaign Planning Challenge

## Task

Build an evidence-based campaign planning agent that reads local CSV datasets
and media files, recommends budget allocations, and evaluates the complete
plan.

## Output Schema

The exact output CSV schema is:

```json
{
  "output_schema": [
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
    "change_condition"
  ]
}
```
