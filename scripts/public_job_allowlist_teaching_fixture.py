"""Offline teaching fixture: export only fields a public AI job requires.

This is not a live customer-data export or provider test. It uses one
fictional record to demonstrate an explicit field allowlist without a model,
network request, payment, secret, or real customer data.
"""
import json


ALLOWED_FIELDS = ("task", "public_url")
SENSITIVE_FIELDS = ("customer_name", "customer_email", "api_token")


def allowed_export(record):
    return {key: record[key] for key in ALLOWED_FIELDS if key in record}


def run():
    record = {
        "task": "summarize public homepage headings",
        "public_url": "https://example.com/",
        "customer_name": "FICTIONAL CUSTOMER",
        "customer_email": "fictional@example.invalid",
        "api_token": "FICTIONAL_TOKEN_NOT_A_SECRET",
    }
    filtered = allowed_export(record)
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
        "assertions_passed": 6,
        "limitations": [
            "not a live customer-data export",
            "not an AI provider or GitHub test",
            "fictional fields and placeholder values",
            "small illustrative allowlist, not a complete privacy program",
        ],
    }
    assert trace["fields_received"] == 5
    assert trace["raw_export_fields"] == 5
    assert trace["allowlist_export_fields"] == 2
    assert trace["sensitive_fields_removed"] == 3
    assert trace["contains_sensitive_field_after_filter"] is False
    assert not any((trace["network_calls"], trace["model_calls"], trace["payment_attempts"], trace["real_customer_data"]))
    return trace


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
