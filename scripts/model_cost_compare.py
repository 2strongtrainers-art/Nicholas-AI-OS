#!/usr/bin/env python3
"""Compare provider-neutral model costs from user-supplied prices and test results.

This never contacts any model provider. No quality scores are invented: pass/fail
and token counts must come from separately collected, reproducible test runs.
"""
from __future__ import annotations

import argparse
import json
from decimal import Decimal, InvalidOperation
from pathlib import Path


def analyze(records: list[dict]) -> list[dict]:
    groups: dict[str, dict] = {}
    for item in records:
        model = str(item["model"]).strip()
        if not model:
            raise ValueError("model must not be blank")
        input_tokens = int(item["input_tokens"])
        output_tokens = int(item["output_tokens"])
        attempts = int(item.get("attempts", 1))
        if min(input_tokens, output_tokens) < 0 or attempts < 1:
            raise ValueError("token counts must be nonnegative, attempts >= 1")
        if not isinstance(item["accepted"], bool):
            raise ValueError("accepted must be a boolean result of an actual QA test")
        try:
            in_rate = Decimal(str(item["input_usd_per_million"]))
            out_rate = Decimal(str(item["output_usd_per_million"]))
        except (InvalidOperation, ValueError) as e:
            raise ValueError("rates must be numeric USD per million tokens") from e
        if in_rate < 0 or out_rate < 0:
            raise ValueError("rates cannot be negative")
        cost = (Decimal(input_tokens) * in_rate + Decimal(output_tokens) * out_rate) / Decimal(1_000_000)
        g = groups.setdefault(model, {"model": model, "tasks": 0, "accepted_tasks": 0, "cost_usd": Decimal(0), "attempts": 0})
        g["tasks"] += 1
        g["accepted_tasks"] += int(item["accepted"])
        g["cost_usd"] += cost
        g["attempts"] += attempts
    out = []
    for name in sorted(groups):
        g = groups[name]
        accepted = g["accepted_tasks"]
        out.append({
            "model": name,
            "tasks": g["tasks"],
            "accepted_tasks": accepted,
            "pass_rate": round(accepted / g["tasks"], 4),
            "total_api_cost_usd": str(g["cost_usd"].quantize(Decimal("0.000001"))),
            "cost_per_accepted_task_usd": str((g["cost_usd"] / accepted).quantize(Decimal("0.000001"))) if accepted else None,
            "attempts": g["attempts"],
            "source": "caller-provided observations; no model executions performed by this tool",
        })
    return out


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("observations_json", type=Path, help="Private JSON file with a top-level observations array")
    args = p.parse_args()
    data = json.loads(args.observations_json.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or not isinstance(data.get("observations"), list):
        raise ValueError("Expected {observations: [...]}")
    print(json.dumps({"results": analyze(data["observations"]), "actual_model_test_performed": False}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
