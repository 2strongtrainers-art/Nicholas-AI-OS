"""Offline teaching fixture: output shape and value evidence are separate gates.

This is not an OpenAI API test or a JSON Schema conformance suite. It uses
fictional records and a deliberately small shape check to make one workflow
principle reproducible without a model, network, customer data, or paid call.
"""
import json


REQUIRED = {"status": str, "amount": int, "source_id": str}
ALLOWED_STATUS = {"complete", "needs_review"}
FICTIONAL_SOURCES = {"quote-001": {"amount": 90}}


def shape_valid(record):
    return (
        set(record) == set(REQUIRED)
        and all(type(record[key]) is expected for key, expected in REQUIRED.items())
        and record["status"] in ALLOWED_STATUS
    )


def evidence_valid(record):
    source = FICTIONAL_SOURCES.get(record.get("source_id"))
    return bool(source and source["amount"] == record.get("amount"))


def run():
    records = [
        {"status": "complete", "source_id": "quote-001"},
        {"status": "complete", "amount": 900, "source_id": "quote-001"},
        {"status": "complete", "amount": 90, "source_id": "quote-001"},
    ]
    shape_results = [shape_valid(record) for record in records]
    two_gate_results = [shape and evidence_valid(record) for record, shape in zip(records, shape_results)]
    trace = {
        "kind": "local_structured_output_validation_fixture",
        "records_evaluated": len(records),
        "shape_only_rejections": shape_results.count(False),
        "two_gate_rejections": two_gate_results.count(False),
        "approved_records": two_gate_results.count(True),
        "unsupported_value_rejected": shape_results[1] and not two_gate_results[1],
        "network_calls": 0,
        "model_calls": 0,
        "payment_attempts": 0,
        "real_customer_data": False,
        "assertions_passed": 6,
        "limitations": [
            "not an OpenAI API test",
            "not a JSON Schema conformance suite",
            "fictional records and source values",
            "small illustrative shape and evidence checks",
        ],
    }
    assert trace["records_evaluated"] == 3
    assert trace["shape_only_rejections"] == 1
    assert trace["two_gate_rejections"] == 2
    assert trace["approved_records"] == 1
    assert trace["unsupported_value_rejected"] is True
    assert not any((trace["network_calls"], trace["model_calls"], trace["payment_attempts"], trace["real_customer_data"]))
    return trace


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
