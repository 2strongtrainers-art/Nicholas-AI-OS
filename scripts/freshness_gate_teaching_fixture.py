"""Offline teaching fixture: an audit result needs an age check before reuse.

This is not an HTTP cache implementation or a live website/AI audit. It uses
three fictional audit records and an illustrative 24-hour policy to make one
workflow principle reproducible without a model, network, customer data, or
paid call.
"""
from datetime import datetime, timezone
import json


REFERENCE_TIME = datetime(2026, 12, 10, 15, 0, tzinfo=timezone.utc)
MAX_AGE_HOURS = 24


def parse_utc(value):
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.tzinfo is None:
        raise ValueError("checked_at must include a time zone")
    return parsed.astimezone(timezone.utc)


def is_fresh(record):
    age_hours = (REFERENCE_TIME - parse_utc(record["checked_at"])).total_seconds() / 3600
    return 0 <= age_hours <= MAX_AGE_HOURS


def run():
    records = [
        {"status": "pass", "checked_at": "2026-12-10T14:30:00Z"},
        {"status": "pass", "checked_at": "2026-12-08T15:00:00Z"},
        {"status": "pass", "checked_at": "2026-12-01T15:00:00Z"},
    ]
    status_only = [record["status"] == "pass" for record in records]
    freshness_gate = [status and is_fresh(record) for record, status in zip(records, status_only)]
    trace = {
        "kind": "local_freshness_gate_fixture",
        "records_evaluated": len(records),
        "status_only_accepts": status_only.count(True),
        "freshness_gate_accepts": freshness_gate.count(True),
        "stale_records_rejected": freshness_gate.count(False),
        "max_age_hours": MAX_AGE_HOURS,
        "reference_time": REFERENCE_TIME.isoformat().replace("+00:00", "Z"),
        "network_calls": 0,
        "model_calls": 0,
        "payment_attempts": 0,
        "real_customer_data": False,
        "assertions_passed": 6,
        "limitations": [
            "not a live website or AI audit",
            "not an HTTP cache implementation",
            "fictional records and timestamps",
            "24 hours is an illustrative local policy, not a universal rule",
        ],
    }
    assert trace["records_evaluated"] == 3
    assert trace["status_only_accepts"] == 3
    assert trace["freshness_gate_accepts"] == 1
    assert trace["stale_records_rejected"] == 2
    assert trace["max_age_hours"] == 24
    assert not any((trace["network_calls"], trace["model_calls"], trace["payment_attempts"], trace["real_customer_data"]))
    return trace


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
