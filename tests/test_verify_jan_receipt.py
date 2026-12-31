"""Local-only Jan receipt consistency tests with temporary public-safe fixtures."""
import hashlib
import importlib.util
import io
import json
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from datetime import datetime, timedelta, timezone
from pathlib import Path

spec = importlib.util.spec_from_file_location("checker", Path(__file__).resolve().parents[1] / "scripts" / "verify_jan_receipt.py")
checker = importlib.util.module_from_spec(spec)
spec.loader.exec_module(checker)

NOW = datetime(2026, 12, 28, 15, 30, 0, 123000, tzinfo=timezone.utc)
RUN = "7422775a-c28f-4898-933f-e50f27764ff4"


def stamp(t):
    return t.isoformat(timespec="milliseconds").replace("+00:00", "Z")


class ReceiptTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.adapter = Path(tmp.name) / "fixture.sh"
        self.adapter.write_bytes(b"exit 1\n")
        self.receipt = Path(tmp.name) / "receipt.json"

    def valid(self):
        return {
            "task_id": "local-qwen-evaluation-20261228", "status": "VERIFIED_SCOPE", "run_id": RUN,
            "adapter_sha256": hashlib.sha256(self.adapter.read_bytes()).hexdigest(),
            "observed_at_utc": stamp(NOW), "model": "Qwen3.5-9B-Q4_K_M", "owned_by": "llama.cpp",
            "endpoint": "http://127.0.0.1:1337/v1", "paid_provider_calls": 0, "outbound_actions": 0,
            "tool_execution": False, "production_deployment": False, "receiver_acknowledgment": "unobserved",
            "checks": [{"task": task, "accepted": True, "elapsed_seconds": 0,
                        "input_tokens": None, "output_tokens": 15}
                       for task in ("marker", "arithmetic", "format", "challenge")],
        }

    def check(self, obj, run=RUN):
        self.receipt.write_text(json.dumps(obj), encoding="utf-8")
        return checker.verify(self.receipt, self.adapter, run, now=NOW)

    def test_only_consistency_no_activation_or_auth_claim(self):
        doc = self.valid()
        doc["checks"][2].update(elapsed_seconds=300, input_tokens=0, output_tokens=None)
        result = self.check(doc)
        self.assertEqual(result["status"], "CONSISTENT")
        for key in ("authenticated", "inference_verified", "activated"):
            self.assertIs(result[key], False)

    def test_only_exact_known_keys(self):
        for where in ("receipt", "check"):
            for add in (False, True):
                doc = self.valid()
                target = doc if where == "receipt" else doc["checks"][0]
                if add:
                    target["unexpected"] = "private"
                else:
                    target.pop("model" if where == "receipt" else "input_tokens")
                with self.assertRaises(checker.ReceiptError):
                    self.check(doc)

    def test_reject_duplicate_fields_any_level_even_equal_values(self):
        raw = json.dumps(self.valid())
        for key in ('"status": "VERIFIED_SCOPE"', '"accepted": true'):
            self.receipt.write_text(raw.replace(key, key + ", " + key, 1), encoding="utf-8")
            with self.assertRaisesRegex(checker.ReceiptError, "duplicate_field"):
                checker.verify(self.receipt, self.adapter, RUN, now=NOW)

    def test_reject_malformed_input(self):
        for raw in (b"", b"[]", b"42", b"not json", b"\xff", b"{}{}", b"[" * 2000, b"x" * 65537):
            self.receipt.write_bytes(raw)
            with self.assertRaises(checker.ReceiptError):
                checker.verify(self.receipt, self.adapter, RUN, now=NOW)

    def test_exact_reviewed_adapter_digest(self):
        doc = self.valid()
        with self.assertRaises(checker.ReceiptError):
            self.check({**doc, "adapter_sha256": doc["adapter_sha256"].upper()})
        self.adapter.write_bytes(b"exit 0\n")
        with self.assertRaises(checker.ReceiptError):
            self.check(doc)
        self.adapter.write_bytes(b"")
        with self.assertRaises(checker.ReceiptError):
            self.check(self.valid())

    def test_uuid4_lowercase_rfc_variant_and_independent_binding(self):
        for value in (RUN.upper(), RUN.replace("-4", "-1"), RUN.replace("-9", "-0"),
                      RUN.rstrip("4"), "{" + RUN + "}", "random", None):
            with self.assertRaises(checker.ReceiptError):
                self.check({**self.valid(), "run_id": value}, run=value)
        with self.assertRaisesRegex(checker.ReceiptError, "run_id_mismatch"):
            self.check(self.valid(), "8422775a-c28f-4898-933f-e50f27764ff4")

    def test_timestamp_fresh_utc_milliseconds(self):
        self.check({**self.valid(), "observed_at_utc": stamp(NOW - timedelta(hours=24))})
        for value in (stamp(NOW - timedelta(hours=24, milliseconds=1)), stamp(NOW + timedelta(milliseconds=1)),
                      "2026-12-28T15:30:00Z", "2026-12-28T15:30:00.0Z", "2026-12-28T15:30:00.123+00:00",
                      "2026-12-27T15:30:00.123z", "2026-02-30T01:02:03.000Z", 123):
            with self.assertRaises(checker.ReceiptError):
                self.check({**self.valid(), "observed_at_utc": value})

    def test_local_model_only(self):
        for value in ("qwen3.5-9b", "QWEN3_5_9B-instruct.gguf"):
            self.check({**self.valid(), "model": value})
        for value in ("qwen3.5-2b", "Qwen3.5-9B-cloud", "remote/Qwen3.5-9B", "Qwen3.5-9B\n", None):
            with self.assertRaises(checker.ReceiptError):
                self.check({**self.valid(), "model": value})

    def test_no_coercion_on_status_or_scope(self):
        for field, value in (("status", "FAILED_QA"), ("task_id", "other"), ("owned_by", "remote"),
                             ("endpoint", "http://localhost:1337/v1"), ("tool_execution", 0),
                             ("production_deployment", True), ("paid_provider_calls", False),
                             ("paid_provider_calls", 1), ("outbound_actions", 0.0),
                             ("receiver_acknowledgment", "received")):
            with self.assertRaises(checker.ReceiptError):
                self.check({**self.valid(), field: value})

    def test_check_count_and_order(self):
        checks = self.valid()["checks"]
        for value in ([], checks[:3], checks[::-1], checks + [checks[0]], None, [checks[0]] * 4):
            with self.assertRaises(checker.ReceiptError):
                self.check({**self.valid(), "checks": value})

    def test_reject_failed_malformed_or_noninteger_case_data(self):
        for field, value in (("accepted", 1), ("accepted", False), ("elapsed_seconds", True),
                             ("elapsed_seconds", -1), ("elapsed_seconds", 301), ("elapsed_seconds", 0.5),
                             ("input_tokens", "0"), ("output_tokens", -1), ("input_tokens", False),
                             ("input_tokens", float("inf")), ("input_tokens", float("nan"))):
            doc = self.valid()
            doc["checks"][3][field] = value
            with self.assertRaises(checker.ReceiptError):
                self.check(doc)

    def test_cli_default_sibling_and_safe_errors(self):
        doc = self.valid()
        doc.update(observed_at_utc=stamp(datetime.now(timezone.utc)),
                   adapter_sha256=hashlib.sha256(checker.DEFAULT_ADAPTER.read_bytes()).hexdigest())
        self.receipt.write_text(json.dumps(doc))
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            self.assertEqual(checker.main([str(self.receipt), "--run-id", RUN]), 0)
            self.assertEqual(checker.main(["private-path", "--adapter", str(self.adapter), "--run-id", RUN]), 1)
            self.receipt.write_text("private-content")
            self.assertEqual(checker.main([str(self.receipt), "--run-id", RUN]), 1)
            with self.assertRaises(SystemExit):
                checker.main([str(self.receipt), "--run-id", RUN, "private-argument"])
        self.assertEqual(json.loads(out.getvalue())["status"], "CONSISTENT")
        self.assertNotIn("private-", err.getvalue())
        self.assertNotIn(RUN, out.getvalue() + err.getvalue())


if __name__ == "__main__":
    unittest.main()
