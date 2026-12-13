"""Offline teaching fixture: export only fields a public AI job requires.

This is not a live customer-data export or provider test. It uses one
fictional record to demonstrate an explicit field allowlist without a model,
network request, payment, secret, or real customer data.
"""
import json


ALLOWED_FIELDS = ("task", "public_url")
SENSITIVE_FIELDS = ("customer_name", "customer_email", "api_token")


def validate_export(candidate):
    """Require exactly these outgoing keys. Values need a separate review."""
    if not isinstance(candidate, dict) or candidate.keys() != set(ALLOWED_FIELDS):
        raise ValueError("Unexpected or missing export fields")


def allowed_export(record):
    """Project a wider source record, then check the outgoing object."""
    if not isinstance(record, dict):
        raise ValueError("Expected a record")
    candidate = {key: record[key] for key in ALLOWED_FIELDS if key in record}
    validate_export(candidate)
    return candidate


def _must_reject(candidate):
    try:
        validate_export(candidate)
    except ValueError:
        return True
    raise RuntimeError("The teaching example accepted an invalid export")


def run():
    record = {
        "task": "summarize public homepage headings",
        "public_url": "https://example.com/",
        "customer_name": "FICTIONAL CUSTOMER",
        "customer_email": "fictional@example.invalid",
        "api_token": "FICTIONAL_TOKEN_NOT_A_SECRET",
    }
    filtered = allowed_export(record)
    extra = "customer_email"
    contaminated = {**filtered, extra: record[extra]}
    trace = {
        "kind": "local_public_job_allowlist_fixture",
        "fields_received": len(record),
        "raw_export_fields": len(record),
        "allowlist_export_fields": len(filtered),
        "sensitive_fields_removed": len(set(record) & set(SENSITIVE_FIELDS)),
        "allowed_fields": list(ALLOWED_FIELDS),
        "contains_sensitive_field_after_filter": bool(set(filtered) & set(SENSITIVE_FIELDS)),
        "network_calls": 0,
        "model_calls": 0,
        "payment_attempts": 0,
        "real_customer_data": False,
        "removed_fields": [k for k in record if k not in filtered],
        "added_field": extra,
        "candidate_fields": len(contaminated),
        "extra_field_rejected": _must_reject(contaminated),
        "missing_field_rejected": _must_reject({"task": filtered["task"]}),
        "limitations": [
            "not a live customer-data export",
            "not an AI provider or GitHub test",
            "fictional fields and placeholder values",
            "only top-level keys checked, values require separate review",
        ],
    }
    if (len(record) != 5 or len(filtered) != 2
            or set(trace["removed_fields"]) != set(SENSITIVE_FIELDS)
            or trace["contains_sensitive_field_after_filter"]):
        raise RuntimeError("Unexpected field counts in the teaching example")
    return trace


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
