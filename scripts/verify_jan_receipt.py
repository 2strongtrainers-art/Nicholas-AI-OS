#!/usr/bin/env python3
"""Offline consistency check for a native Jan smoke receipt. No inference or activation.

Use a trusted copy of the reviewed adapter and a run ID obtained independently
from the operator. Matching metadata does not authenticate a sender or prove
that any model ran. The checker reads files only. It never executes the adapter.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

DEFAULT_ADAPTER = Path(__file__).resolve().with_name("jan_local_qwen_mac.sh")
MAX_BYTES = 65536
TASKS = ("marker", "arithmetic", "format", "challenge")
CHECK_KEYS = {"task", "accepted", "elapsed_seconds", "input_tokens", "output_tokens"}
EXPECTED = {
    "status": "VERIFIED_SCOPE",
    "task_id": "local-qwen-evaluation-20261228",
    "owned_by": "llama.cpp",
    "endpoint": "http://127.0.0.1:1337/v1",
    "paid_provider_calls": 0,
    "outbound_actions": 0,
    "tool_execution": False,
    "production_deployment": False,
    "receiver_acknowledgment": "unobserved",
}
ALL_KEYS = set(EXPECTED) | {"run_id", "adapter_sha256", "observed_at_utc", "model", "checks"}
UUID4 = re.compile(r"[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}")
UTC_MS = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}\.[0-9]{3}Z")
MODEL = re.compile(
    r"qwen3[._-]5[-_ ]9b(?:[-_. ](?:gguf|q4[_-]k[_-]m|instruct))*(?:\.gguf)?",
    re.ASCII | re.IGNORECASE,
)


class ReceiptError(ValueError):
    """A disclosure-safe validation category, never the rejected data."""


def _unique(pairs):
    result = {}
    for field, value in pairs:
        if field in result:
            raise ReceiptError("duplicate_field")
        result[field] = value
    return result


def _invalid_number(_):
    raise ReceiptError("non_integer")


def _read(path):
    if not path.is_file():
        raise ReceiptError("missing_receipt")
    with path.open("rb") as stream:
        data = stream.read(MAX_BYTES + 1)
    if not data or len(data) > MAX_BYTES:
        raise ReceiptError("receipt_size")
    try:
        return json.loads(data.decode("utf-8"), object_pairs_hook=_unique,
                          parse_float=_invalid_number, parse_constant=_invalid_number)
    except ReceiptError:
        raise
    except (ValueError, RecursionError):
        raise ReceiptError("malformed_json") from None


def _adapter_digest(path):
    if not path.is_file():
        raise ReceiptError("missing_adapter")
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(65536), b""):
            digest.update(block)
        if stream.tell() == 0:
            raise ReceiptError("empty_adapter")
    return digest.hexdigest()


def verify(receipt_path, adapter_path, run_id, *, now=None):
    """Validate only the consistency of local files and an independent run ID."""
    if type(run_id) is not str or not UUID4.fullmatch(run_id):
        raise ReceiptError("invalid_independent_run_id")
    doc = _read(Path(receipt_path))
    if type(doc) is not dict or set(doc) != ALL_KEYS:
        raise ReceiptError("receipt_shape")
    for field, expected in EXPECTED.items():
        if type(doc[field]) is not type(expected) or doc[field] != expected:
            raise ReceiptError("scope_or_status_mismatch")
    if doc["run_id"] != run_id:
        raise ReceiptError("run_id_mismatch")
    if doc["adapter_sha256"] != _adapter_digest(Path(adapter_path)):
        raise ReceiptError("adapter_digest_mismatch")
    model = doc["model"]
    if type(model) is not str or len(model) > 200 or not MODEL.fullmatch(model):
        raise ReceiptError("invalid_local_model")
    stamp = doc["observed_at_utc"]
    if type(stamp) is not str or not UTC_MS.fullmatch(stamp):
        raise ReceiptError("invalid_timestamp")
    try:
        observed = datetime.fromisoformat(stamp[:-1] + "+00:00")
    except ValueError:
        raise ReceiptError("invalid_timestamp") from None
    current = datetime.now(timezone.utc) if now is None else now
    if not timedelta(0) <= current - observed <= timedelta(hours=24):
        raise ReceiptError("stale_or_future_timestamp")
    checks = doc["checks"]
    if type(checks) is not list or len(checks) != len(TASKS):
        raise ReceiptError("check_count")
    for check, task in zip(checks, TASKS):
        if type(check) is not dict or set(check) != CHECK_KEYS:
            raise ReceiptError("check_shape")
        if check["task"] != task or check["accepted"] is not True:
            raise ReceiptError("failed_or_unexpected_check")
        duration = check["elapsed_seconds"]
        if type(duration) is not int or not 0 <= duration <= 300:
            raise ReceiptError("invalid_duration")
        for field in ("input_tokens", "output_tokens"):
            count = check[field]
            if count is not None and (type(count) is not int or count < 0):
                raise ReceiptError("invalid_token_count")
    return {"status": "CONSISTENT", "scope": "offline receipt consistency only",
            "authenticated": False, "inference_verified": False, "activated": False}


class _Parser(argparse.ArgumentParser):
    def error(self, message):
        # Never echo unexpected arguments or private filenames.
        self.print_usage(sys.stderr)
        self.exit(2, "Invalid diagnostic arguments.\n")


def main(argv=None):
    parser = _Parser(description=__doc__, allow_abbrev=False)
    parser.add_argument("receipt", type=Path, help="Native --smoke JSON receipt")
    parser.add_argument("--adapter", type=Path, default=DEFAULT_ADAPTER,
                        help="Reviewed native adapter, default sibling jan_local_qwen_mac.sh")
    parser.add_argument("--run-id", required=True, help="Canonical UUIDv4 from independent operator result")
    args = parser.parse_args(argv)
    try:
        report = verify(args.receipt, args.adapter, args.run_id)
    except ReceiptError as exc:
        print(json.dumps({"status": "REJECTED", "reason": str(exc)}), file=sys.stderr)
        return 1
    except (OSError, ValueError):
        print('{"status":"REJECTED","reason":"file_read_error"}', file=sys.stderr)
        return 1
    print(json.dumps(report))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
