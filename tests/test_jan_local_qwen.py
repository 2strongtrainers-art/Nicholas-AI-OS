"""Mocked HTTP contract tests; no real Jan or external model calls."""
import importlib.util
import json
import os
from pathlib import Path
import unittest
from unittest.mock import MagicMock, patch

spec = importlib.util.spec_from_file_location("jan_local_qwen", Path(__file__).resolve().parents[1] / "scripts" / "jan_local_qwen.py")
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)
MODEL = "unsloth/Qwen3.5-9B-GGUF"
KEY = "local-test-key"


def complete(text="LOCAL_QWEN_OK", model=MODEL, reason="stop"):
    return {"model": model, "choices": [{"finish_reason": reason, "message": {"content": text}}],
            "usage": {"prompt_tokens": 10, "completion_tokens": 4}}


class AdapterTests(unittest.TestCase):
    def setUp(self):
        self.client = mod.Jan(KEY)

    def response(self, payload, status=200):
        response = MagicMock()
        response.__enter__.return_value = response
        response.status = status
        response.read.return_value = json.dumps(payload).encode()
        return response

    def test_loopback_and_bearer_no_proxy(self):
        with patch.dict(os.environ, {"HTTP_PROXY": "http://untrusted.invalid:80", "OPENAI_BASE_URL": "https://untrusted.invalid"}):
            with patch.object(mod.http.client, "HTTPConnection") as conn:
                con = conn.return_value
                con.getresponse.return_value = self.response({"data": [{"id": MODEL}]})
                self.assertEqual(self.client.select(), MODEL)
                conn.assert_called_once_with("127.0.0.1", 1337, timeout=120)
                con.request.assert_called_once()
                args, kwargs = con.request.call_args
                self.assertEqual(args, ("GET", "/v1/models"))
                self.assertEqual(kwargs["headers"]["Authorization"], "Bearer " + KEY)
                con.close.assert_called_once()

    def test_redirect_and_auth_denied_no_retry(self):
        for status in (302, 401, 403, 429, 500):
            with self.subTest(status=status), patch.object(mod.http.client, "HTTPConnection") as conn:
                con = conn.return_value
                con.getresponse.return_value = self.response({"error": KEY}, status)
                with self.assertRaises(mod.LocalError) as caught:
                    self.client.models()
                self.assertNotIn(KEY, str(caught.exception))
                self.assertEqual(con.request.call_count, 1)

    def test_connection_failure_no_fallback(self):
        with patch.object(mod.http.client, "HTTPConnection") as conn:
            conn.return_value.request.side_effect = OSError(KEY)
            with self.assertRaises(mod.LocalError) as caught:
                self.client.models()
            self.assertNotIn(KEY, str(caught.exception))
            self.assertEqual(conn.call_count, 1)

    def test_model_candidates(self):
        rows = [{"id": MODEL}, {"id": "Qwen3.5-2B"}, {"id": "gpt-4"}, {"id": MODEL}]
        with patch.object(self.client, "request", return_value={"data": rows}):
            self.assertEqual(self.client.models(), [MODEL])
            with self.assertRaises(mod.LocalError):
                self.client.select("Qwen3.5-2B")

    def test_ambiguous_or_missing_models_block(self):
        for models in ([], [MODEL, "Qwen3.5-9B-Q4_K_M"]):
            with patch.object(self.client, "models", return_value=models):
                with self.assertRaises(mod.LocalError):
                    self.client.select()

    def test_prompt_bounds(self):
        with patch.object(self.client, "request") as req:
            for prompt in ("", "   ", "x" * 12001):
                with self.assertRaises(mod.LocalError):
                    self.client.complete(MODEL, prompt)
            for budget in (0, 513, True):
                with self.assertRaises(mod.LocalError):
                    self.client.complete(MODEL, "test", budget)
            req.assert_not_called()

    def test_text_only_payload(self):
        with patch.object(self.client, "request", return_value=complete()) as req:
            text, meta = self.client.complete(MODEL, "test")
            self.assertEqual(text, "LOCAL_QWEN_OK")
            self.assertEqual(meta["output_tokens"], 4)
            route, payload = req.call_args.args
            self.assertEqual(route, "/v1/chat/completions")
            self.assertEqual(payload["model"], MODEL)
            self.assertNotIn("tools", payload)
            self.assertNotIn("functions", payload)
            self.assertFalse(payload["stream"])
            self.assertEqual(payload["max_tokens"], 512)

    def test_reject_mismatch_truncation_tool_calls(self):
        tool = complete()
        tool["choices"][0]["message"]["tool_calls"] = [{"function": {"name": "send"}}]
        for result in (complete(model="Qwen3.5-2B"), complete(reason="length"), tool, complete(text=""), {}):
            with patch.object(self.client, "request", return_value=result):
                with self.assertRaises(mod.LocalError):
                    self.client.complete(MODEL, "test")

    def test_smoke_receipt_no_prompt_or_secret(self):
        with patch.object(self.client, "complete", side_effect=[(expected, {}) for _, _, expected in mod.CASES]):
            receipt = mod.smoke(self.client, MODEL)
            self.assertEqual(receipt["status"], "VERIFIED_SCOPE")
            self.assertEqual(receipt["paid_provider_calls"], 0)
            self.assertEqual(receipt["receiver_acknowledgment"], "unobserved")
            self.assertNotIn(KEY, json.dumps(receipt))
            self.assertNotIn("Return exactly", json.dumps(receipt))
        with patch.object(self.client, "complete", return_value=("wrong", {})):
            self.assertEqual(mod.smoke(self.client, MODEL)["status"], "FAILED_QA")

    def test_key_validation_and_endpoint_allowlist(self):
        for bad in ("", "bad\r\nheader", "x y"):
            with self.assertRaises(mod.LocalError):
                mod.Jan(bad)
        with patch.object(mod.http.client, "HTTPConnection") as conn:
            with self.assertRaises(mod.LocalError):
                self.client.request("https://api.example.com/v1/chat")
            conn.assert_not_called()


if __name__ == "__main__":
    unittest.main()
