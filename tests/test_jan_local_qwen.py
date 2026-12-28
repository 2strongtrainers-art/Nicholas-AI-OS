"""Offline Python diagnostics tests. Every network request uses a mock."""
import importlib.util
import io
import json
import os
from pathlib import Path
import sys
import unittest
from unittest.mock import MagicMock, patch

spec = importlib.util.spec_from_file_location("jan_local_qwen", Path(__file__).resolve().parents[1] / "scripts" / "jan_local_qwen.py")
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)
MODEL = "Qwen3.5-9B-Q4_K_M"
KEY = "local-test-key"
MODEL_PATH = "/Users/private-user/Library/Application Support/Jan/llamacpp/models/" + MODEL + "/model.gguf"


def row(model=MODEL, owner="llama.cpp"):
    return {"id": model, "owned_by": owner}


def complete(text="LOCAL_QWEN_OK", model=MODEL, reason="stop"):
    return {"id": "chatcmpl-123", "model": model, "object": "chat.completion.chunk",
        "choices": [{"index": 0, "finish_reason": reason, "delta": {
        "role": "assistant", "content": text, "tool_calls": []}}],
        "usage": {"prompt_tokens": 10, "completion_tokens": 4}}


def sse(*chunks, done=True):
    events = [b": keepalive"]
    for chunk in chunks:
        events.append(b"data: " + (chunk if isinstance(chunk, bytes) else json.dumps(chunk).encode()))
    if done:
        events.append(b"data: [DONE]")
    return b"\r\n\r\n".join(events + [b""])


class AdapterTests(unittest.TestCase):
    def setUp(self):
        env = patch.dict(os.environ, {"JAN_LOCAL_API_KEY": KEY, "HTTP_PROXY": "http://proxy.invalid",
                                      "OPENAI_BASE_URL": "https://provider.invalid"})
        env.start()
        self.addCleanup(env.stop)
        http = patch.object(mod.http.client, "HTTPConnection")
        self.connect = http.start()
        self.addCleanup(http.stop)
        self.conn = self.connect.return_value
        self.client = mod.Jan()

    @staticmethod
    def response(data=None, status=200, mime="application/json"):
        response = MagicMock()
        response.__enter__.return_value = response
        response.status = status
        response.getheader.return_value = mime
        response.read.return_value = data if isinstance(data, bytes) else json.dumps(data).encode()
        return response

    def stream(self, *events):
        return self.response(sse(*events), mime="text/event-stream; charset=utf-8")

    def discovery(self, *rows):
        return [self.response(status=401), self.response({"data": list(rows)})]

    def replay(self, *responses):
        self.conn.reset_mock()
        self.conn.getresponse.side_effect = iter(responses)

    def routes(self):
        return [r.args for r in self.conn.request.call_args_list]

    def test_loopback_no_proxy_key_only_after_unauthenticated_401(self):
        self.replay(*self.discovery(row()))
        self.assertEqual(self.client.select(), MODEL)
        self.assertEqual(self.routes(), [("GET", "/v1/models")] * 2)
        for call in self.connect.call_args_list:
            self.assertEqual(call.args, ("127.0.0.1", 1337))
            self.assertEqual(call.kwargs["timeout"], 10)
        probe, listing = self.conn.request.call_args_list
        self.assertNotIn("Authorization", probe.kwargs["headers"])
        self.assertEqual(listing.kwargs["headers"]["Authorization"], "Bearer " + KEY)
        self.assertEqual(self.conn.close.call_count, 2)

    def test_non401_preflight_never_retrieves_or_sends_secret(self):
        with patch.object(mod, "_local_key") as key:
            for status in (200, 204, 301, 302, 403, 404, 429, 500):
                with self.subTest(status=status):
                    self.replay(self.response({"error": KEY}, status))
                    with self.assertRaises(mod.LocalError) as caught:
                        self.client.models()
                    self.assertNotIn(KEY, str(caught.exception))
                    self.assertEqual(self.conn.request.call_count, 1)
                    self.assertNotIn("Authorization", self.conn.request.call_args.kwargs["headers"])
            key.assert_not_called()

    def test_authenticated_get_and_post_only_200(self):
        for status in (201, 204, 206, 302, 401, 403, 429, 500):
            for post in (False, True):
                with self.subTest(status=status, post=post):
                    setup = self.discovery(row()) if post else [self.response(status=401)]
                    self.replay(*setup, self.response({"error": KEY}, status))
                    with self.assertRaises(mod.LocalError) as caught:
                        self.client.diagnostic(MODEL, mod.CASES[0])
                    self.assertNotIn(KEY, str(caught.exception))
                    self.assertEqual(self.conn.request.call_count, len(setup) + 1)

    def test_connection_failure_no_fallback(self):
        self.conn.request.side_effect = OSError(KEY)
        with self.assertRaises(mod.LocalError) as caught:
            self.client.models()
        self.assertNotIn(KEY, str(caught.exception))
        self.assertEqual(self.connect.call_count, 1)

    def test_exact_local_model_allowlist(self):
        for model in (MODEL, "qwen3.5-9b", "Qwen3_5_9B-Instruct.gguf", "Qwen3-5 9B-Q4-K-M"):
            self.assertTrue(mod.is_candidate(model))
        for model in ("unsloth/Qwen3.5-9B-GGUF", "Qwen3.5-9B/cloud", "qwen3.5-9b-cloud",
                      "Qwen3.5-9B-mlx", "Qwen3.5-9B:remote", "Qwen3.5-9B-Q8_0", "Qwen3.5-2B",
                      "Qwen3.5-9B\n", "Qwen3.5-9B\x1b[32m", "Qwen3.5-9B–GGUF", None, False):
            self.assertFalse(mod.is_candidate(model))
        self.replay(*self.discovery(row(), row("Qwen3.5-2B"), row("Qwen3.5-9B", "remote")))
        self.assertEqual(self.client.models(), [MODEL])

    def test_owner_missing_malformed_or_remote(self):
        for item in (None, {}, {"id": MODEL}, row(owner="LLAMA.CPP"), row(owner="mlx"),
                     row(owner="openrouter"), row(owner=None), row(owner=[]), row(model=0)):
            self.replay(*self.discovery(item))
            with self.assertRaises(mod.LocalError):
                self.client.select(MODEL)
            self.assertNotIn(("POST", "/v1/chat/completions"), self.routes())

    def test_casefold_collisions_any_provider_block(self):
        for conflict in (row(), row(MODEL.lower()), row(MODEL.swapcase(), "remote"), row(owner="remote")):
            for records in ((row(), conflict), (conflict, row())):
                self.replay(*self.discovery(*records))
                with self.assertRaises(mod.LocalError):
                    self.client.diagnostic(MODEL, mod.CASES[0])
                self.assertEqual(len(self.routes()), 2)

    def test_multiple_candidates_need_exact_selection(self):
        for args in ((), (row(), row("Qwen3.5-9B"))):
            self.replay(*self.discovery(*args))
            with self.assertRaises(mod.LocalError):
                self.client.select()
        self.replay(*self.discovery(row(), row("Qwen3.5-9B")))
        self.assertEqual(self.client.select(MODEL), MODEL)
        self.replay(*self.discovery(row()))
        with self.assertRaises(mod.LocalError):
            self.client.select(MODEL.lower())

    def test_revalidate_before_each_post_on_registry_change(self):
        self.replay(*self.discovery(row()), self.stream(complete()),
                    *self.discovery(row(), row(MODEL.lower(), "remote")))
        with self.assertRaises(mod.LocalError):
            mod.smoke(self.client, MODEL)
        self.assertEqual(self.routes(), [("GET", "/v1/models")] * 2 + [("POST", "/v1/chat/completions")]
                         + [("GET", "/v1/models")] * 2)

    def test_only_fixed_prompts_and_local_models(self):
        for name, case in ((MODEL, ("marker", "other task", "test")), ("Qwen3.5-2B", mod.CASES[0])):
            with self.assertRaises(mod.LocalError):
                self.client.diagnostic(name, case)
        self.connect.assert_not_called()

    def test_fixed_diagnostic_payload(self):
        self.replay(*self.discovery(row()), self.stream(complete()))
        answer, stats = self.client.diagnostic(MODEL, mod.CASES[0])
        self.assertEqual(answer, "LOCAL_QWEN_OK")
        self.assertEqual(stats["output_tokens"], 4)
        self.assertEqual(self.conn.request.call_args.args, ("POST", "/v1/chat/completions"))
        payload = json.loads(self.conn.request.call_args.kwargs["body"])
        self.assertEqual(payload["model"], MODEL)
        self.assertEqual(payload["messages"][1]["content"], mod.CASES[0][1])
        self.assertNotIn("tools", payload)
        self.assertNotIn("functions", payload)
        self.assertIs(payload["stream"], True)
        self.assertEqual(payload["stream_options"], {"include_usage": False})
        self.assertEqual(self.conn.request.call_args.kwargs["headers"]["Accept"], "text/event-stream")
        self.assertEqual(payload["max_tokens"], 512)
        self.assertIs(payload["chat_template_kwargs"]["enable_thinking"], False)

    def test_reject_untrusted_and_malformed_outputs(self):
        bad = [complete(model="Qwen3.5-2B"), complete(reason="length"), {}, [], b"invalid", b'{"model":"x","model":"y"}',
               b'{"usage":NaN}', b"x" * (mod.MAX_RESPONSE + 1), {**complete(), "error": "invalid"},
               {**complete(), "choices": complete()["choices"] * 2}, {**complete(), "usage": "corrupt"},
               {**complete(), "usage": {"prompt_tokens": True}}, {**complete(), "tool_calls": [{"name": "send"}]}]
        for field, value in (("role", "tool"), ("tool_calls", [{}]), ("tool_calls", {}),
                             ("function_call", {}), ("tool_call_id", "action"), ("content", None),
                             ("content", ""), ("content", "\x1b[31mLOCAL_QWEN_OK"), ("content", "83\r\n"),
                             ("content", "83\x00"), ("content", "83\u202e")):
            result = complete()
            result["choices"][0]["delta"][field] = value
            bad.append(result)
        for result in bad:
            self.replay(*self.discovery(row()), self.stream(result))
            with self.assertRaises(mod.LocalError):
                self.client.diagnostic(MODEL, mod.CASES[0])

    def test_stream_only_no_nonstream_fallback(self):
        for value in (None, False, 1, "true"):
            with self.assertRaises(mod.LocalError):
                mod._http(KEY, {"model": MODEL, "stream": value})
        self.connect.assert_not_called()
        for reply in (self.response(sse(complete())), self.response(complete(), mime="text/event-stream"),
                      self.response({"choices": [{"message": {"content": "LOCAL_QWEN_OK"}}]})):
            self.replay(*self.discovery(row()), reply)
            with self.assertRaises(mod.LocalError):
                self.client.diagnostic(MODEL, mod.CASES[0])
            self.assertEqual(len(self.routes()), 3)

    def test_valid_multichunk_id_or_gguf_path_with_optional_usage(self):
        for model in (MODEL, MODEL_PATH):
            first = complete("", model, None)
            middle = complete("LOCAL_", model, None)
            last = complete("QWEN_OK", model)
            for event in (first, middle, last):
                event.pop("usage")
            for event in (middle, last):
                event["choices"][0]["delta"].pop("role")
            usage = {**complete(model=model), "choices": []}
            for tail in ([], [usage]):
                self.replay(*self.discovery(row()), self.stream(first, middle, last, *tail))
                answer, stats = self.client.diagnostic(MODEL, mod.CASES[0])
                self.assertEqual(answer, "LOCAL_QWEN_OK")
                self.assertEqual(stats["input_tokens"], 10 if tail else None)
                self.assertEqual(stats["output_tokens"], 4 if tail else None)
                self.assertNotIn("private-user", json.dumps(stats))

    def test_reject_alias_changes_and_path_disclosure(self):
        first = complete("LOCAL_", MODEL_PATH, None)
        for invalid in (MODEL.lower(), MODEL_PATH.lower(), MODEL_PATH[1:], MODEL_PATH + "/other",
                        MODEL_PATH.replace("Jan", ".."), MODEL_PATH.replace("Jan", "."),
                        MODEL_PATH.replace("Jan", "\x1b"), MODEL_PATH.replace("models", "remote"),
                        MODEL_PATH.replace(MODEL, "Qwen3.5-2B"), "https://provider" + MODEL_PATH, None):
            self.replay(*self.discovery(row()), self.stream(complete(model=invalid)))
            with self.assertRaises(mod.LocalError) as caught:
                self.client.diagnostic(MODEL, mod.CASES[0])
            self.assertNotIn("private-user", str(caught.exception))
        for last in (complete("QWEN_OK"), {**complete("QWEN_OK", MODEL_PATH), "id": "changed"}):
            self.replay(*self.discovery(row()), self.stream(first, last))
            with self.assertRaises(mod.LocalError) as caught:
                self.client.diagnostic(MODEL, mod.CASES[0])
            self.assertNotIn("private-user", str(caught.exception))

    def test_reject_stream_shape_tools_or_incomplete_framing(self):
        partial = complete("LOCAL_", MODEL, None)
        no_role = complete()
        del no_role["choices"][0]["delta"]["role"]
        tool = complete("LOCAL_", MODEL, None)
        tool["choices"][0]["tool_calls"] = [{"name": "send"}]
        tail = complete("QWEN_OK")
        bad = [sse(), sse(complete(), done=False), sse(partial), sse(complete(), complete()),
               sse(complete(), b"[DONE]"), sse(no_role), sse(tool, tail), sse({**complete(), "choices": []}),
               sse({**complete(), "object": "chat.completion"}), sse({**complete(), "id": ""}),
               sse(complete(), {**complete(), "choices": [], "usage": None}),
               b"event: error\n" + sse(complete()), sse(complete()) + b"unexpected\n",
               sse(complete()).replace(b"\r\n", b"\r"), sse(b"\xff")]
        for field, value in (("index", False), ("index", 1), ("finish_reason", "tool_calls"),
                             ("delta", []), ("delta", {"role": "assistant", "content": 42}),
                             ("function_call", {}), ("message", {"role": "assistant"})):
            chunk = complete()
            chunk["choices"][0][field] = value
            bad.append(sse(chunk))
        for raw in bad:
            self.replay(*self.discovery(row()), self.response(raw, mime="text/event-stream"))
            with self.assertRaises(mod.LocalError):
                self.client.diagnostic(MODEL, mod.CASES[0])

    def test_smoke_three_realistic_http_sequences_and_redacted_receipt(self):
        replies = []
        for _, _, expected in mod.CASES:
            replies.extend([*self.discovery(row()), self.stream(complete(expected, MODEL_PATH))])
        self.replay(*replies)
        receipt = mod.smoke(self.client, MODEL)
        self.assertEqual(self.routes(), [("GET", "/v1/models"), ("GET", "/v1/models"),
                                        ("POST", "/v1/chat/completions")] * 3)
        self.assertEqual(receipt["status"], "VERIFIED_SCOPE")
        self.assertEqual(receipt["paid_provider_calls"], 0)
        self.assertEqual(receipt["receiver_acknowledgment"], "unobserved")
        self.assertFalse(receipt["production_deployment"])
        for item in (KEY, "Return exactly", "LOCAL_QWEN_OK", "private-user"):
            self.assertNotIn(item, json.dumps(receipt))
        with patch.object(self.client, "diagnostic", return_value=("wrong", {})):
            self.assertEqual(mod.smoke(self.client, MODEL)["status"], "FAILED_QA")

    def test_ask_and_abbreviated_flags_rejected_offline(self):
        for arg in ("--ask", "--sm"):
            with patch.object(sys, "argv", ["diagnostic", arg]), patch.object(sys, "stderr", io.StringIO()):
                with self.assertRaises(SystemExit):
                    mod.main()
        self.connect.assert_not_called()

    def test_invalid_or_unprotected_key_rejected(self):
        for key in ("bad\r\nheader", "x y", "z" * 513):
            with patch.dict(os.environ, {"JAN_LOCAL_API_KEY": key}):
                self.replay(self.response(status=401))
                with self.assertRaises(mod.LocalError):
                    self.client.models()
                self.assertEqual(len(self.routes()), 1)
        with patch.dict(os.environ, {"JAN_LOCAL_API_KEY": ""}), patch.object(
                mod.getpass, "getpass", side_effect=mod.getpass.GetPassWarning()):
            self.replay(self.response(status=401))
            with self.assertRaises(mod.LocalError):
                self.client.models()
            self.assertEqual(len(self.routes()), 1)


if __name__ == "__main__":
    unittest.main()
