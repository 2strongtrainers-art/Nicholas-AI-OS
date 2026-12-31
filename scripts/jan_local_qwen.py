#!/usr/bin/env python3
"""Jan loopback diagnostics only. This tool never enables or runs swarm jobs."""
from __future__ import annotations

import argparse
import getpass
import http.client
import json
import os
import re
import sys
import time
import warnings
from datetime import datetime, timezone

HOST = "127.0.0.1"
PORT = 1337
MAX_RESPONSE = 1024 * 1024
MODEL_PATTERN = re.compile(
    r"^qwen3[._-]5[-_ ]9b(?:[-_. ](?:gguf|q4[_-]k[_-]m|instruct))*(?:\.gguf)?$",
    re.ASCII | re.IGNORECASE,
)
SYSTEM = "Answer the supplied diagnostic exactly. No tools are available. Return only the answer."
CASES = (
    ("marker", "Return exactly LOCAL_QWEN_OK and nothing else.", "LOCAL_QWEN_OK"),
    ("arithmetic", "Return only the integer answer: 37 + 58 - 12.", "83"),
    ("format", "Return exactly the comma-separated integers from 1 to 40 with no other text.",
     ",".join(map(str, range(1, 41)))),
)


class LocalError(RuntimeError):
    """Safe errors never include prompts, keys, server responses or exception text."""


def is_candidate(model_id):
    return isinstance(model_id, str) and len(model_id) <= 200 and bool(MODEL_PATTERN.fullmatch(model_id))


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise LocalError("Duplicate JSON field.")
        result[key] = value
    return result


def reject_constant(_):
    raise LocalError("Invalid JSON number.")


def _no_tools(obj):
    if (not isinstance(obj, dict) or "error" in obj or obj.get("refusal") is not None
            or obj.get("tool_calls") not in (None, []) or obj.get("function_call") is not None
            or obj.get("tool_call_id") is not None or "message" in obj):
        raise LocalError("Invalid Jan stream or forbidden tool response.")


def _matches_model(alias, model):
    # Jan can report the local GGUF path instead of its registry ID. Never log it.
    return isinstance(alias, str) and (alias == model or (
        alias.startswith("/") and alias.isprintable() and not re.search(r"/\.{1,2}/", alias)
        and alias.endswith("/llamacpp/models/" + model + "/model.gguf")
    ))


def _completion(raw, model):
    """Validate one bounded SSE response before accepting any diagnostic text."""
    identity = None
    fragments = []
    role = stopped = done = False
    usage = {}
    for line in raw.decode("utf-8").split("\n"):
        line = line.removesuffix("\r")
        if "\r" in line:
            raise LocalError("Malformed Jan event.")
        if not line.strip(" \t") or line.startswith(":"):
            continue
        if done or not line.startswith("data:"):
            raise LocalError("Unexpected Jan event.")
        data = line[5:].strip(" \t")
        if data == "[DONE]":
            if not stopped:
                raise LocalError("Missing Jan stop event.")
            done = True
            continue
        event = json.loads(data, object_pairs_hook=unique_object, parse_constant=reject_constant)
        _no_tools(event)
        event_id, alias, choices = event.get("id"), event.get("model"), event.get("choices")
        if (event.get("object") != "chat.completion.chunk" or not isinstance(event_id, str)
                or not event_id.strip() or not event_id.isprintable() or not isinstance(choices, list)
                or not _matches_model(alias, model)):
            raise LocalError("Unexpected Jan stream identity or format.")
        if identity is None:
            identity = (event_id, alias)
        if identity != (event_id, alias):
            raise LocalError("Jan stream identity changed.")
        if event.get("usage") is not None:
            usage = event["usage"]
            if not isinstance(usage, dict):
                raise LocalError("Invalid Jan usage.")
            for field in ("prompt_tokens", "completion_tokens"):
                count = usage.get(field)
                if count is not None and (type(count) is not int or count < 0):
                    raise LocalError("Invalid Jan usage.")
        if not choices and stopped and event.get("usage") is not None:
            continue
        if stopped or len(choices) != 1:
            raise LocalError("Unexpected Jan choices.")
        choice = choices[0]
        _no_tools(choice)
        if (type(choice.get("index")) is not int or choice["index"] != 0
                or choice.get("finish_reason") not in (None, "stop")):
            raise LocalError("Invalid Jan choice or finish reason.")
        delta = choice.get("delta")
        _no_tools(delta)
        if delta.get("role") is not None:
            if delta["role"] != "assistant":
                raise LocalError("Unexpected Jan role.")
            role = True
        if delta.get("content") is not None:
            if not isinstance(delta["content"], str):
                raise LocalError("Invalid Jan text chunk.")
            fragments.append(delta["content"])
        stopped = choice.get("finish_reason") == "stop"
    output = "".join(fragments)
    if (not role or not done or not stopped or not output.strip() or len(output) > 12000
            or not output.isascii() or not output.isprintable()):
        raise LocalError("Incomplete or invalid Jan diagnostic output.")
    return output.strip(), usage.get("prompt_tokens"), usage.get("completion_tokens")


def _http(key=None, payload=None):
    """Only two fixed paths. A keyless call is always the unauthenticated GET."""
    if key is None and payload is not None:
        raise LocalError("An authenticated local model is required.")
    headers = {"Accept": "application/json"}
    if key is not None:
        headers["Authorization"] = "Bearer " + key
    body = None
    method, path = "GET", "/v1/models"
    if payload is not None:
        if payload.get("stream") is not True or not is_candidate(payload.get("model")):
            raise LocalError("Only streaming local Qwen diagnostics are supported.")
        body = json.dumps(payload).encode("utf-8")
        headers["Content-Type"] = "application/json"
        headers["Accept"] = "text/event-stream"
        method, path = "POST", "/v1/chat/completions"
    # Literal host/port, no proxy settings, redirects, retries or fallback.
    conn = http.client.HTTPConnection(HOST, PORT, timeout=120 if body else 10)
    try:
        conn.request(method, path, body=body, headers=headers)
        with conn.getresponse() as response:
            if key is None:
                if response.status != 401:
                    raise LocalError("Jan must return HTTP 401 without a key. Check local authentication.")
                return None
            if response.status != 200:
                raise LocalError("Authenticated Jan request failed (HTTP %d)." % response.status)
            if payload is not None:
                mime = response.getheader("Content-Type", "").split(";", 1)[0].strip().lower()
                if mime != "text/event-stream":
                    raise LocalError("Jan must return a server-sent event stream.")
            raw = response.read(MAX_RESPONSE + 1)
            if len(raw) > MAX_RESPONSE:
                raise LocalError("Jan response exceeded the safety limit.")
        if payload is not None:
            return _completion(raw, payload["model"])
        value = json.loads(raw.decode("utf-8"), object_pairs_hook=unique_object, parse_constant=reject_constant)
        if not isinstance(value, dict) or "error" in value:
            raise LocalError("Unexpected Jan response.")
        return value
    except (OSError, http.client.HTTPException, ValueError, RecursionError):
        raise LocalError("Local Jan request failed. Check the server and key.") from None
    finally:
        conn.close()


def _local_key():
    key = os.environ.get("JAN_LOCAL_API_KEY")
    if not key:
        # Refuse getpass's echoing fallback on a host without a protected terminal.
        with warnings.catch_warnings():
            warnings.simplefilter("error", getpass.GetPassWarning)
            try:
                key = getpass.getpass("Local Jan API key (hidden): ")
            except (getpass.GetPassWarning, EOFError, OSError):
                raise LocalError("Missing protected local Jan key entry.") from None
    if not isinstance(key, str) or not re.fullmatch(r"[!-~]{1,512}", key):
        raise LocalError("Set a valid local Jan API key.")
    return key


class Jan:
    def __init__(self):
        self._key = None

    def models(self):
        # Do this before even prompting for a secret, including on later checks.
        _http()
        if self._key is None:
            self._key = _local_key()
        rows = _http(self._key).get("data")
        if not isinstance(rows, list):
            raise LocalError("Unexpected model list.")
        seen = set()
        candidates = []
        for row in rows:
            if not isinstance(row, dict):
                raise LocalError("Malformed model record.")
            name, owner = row.get("id"), row.get("owned_by")
            if any(not isinstance(v, str) or not v.strip() or not v.isprintable() or v != v.strip()
                   for v in (name, owner)):
                raise LocalError("Invalid model name or provider.")
            # Count collisions across *all* providers before applying the local filter.
            folded = name.casefold()
            if folded in seen and is_candidate(folded):
                raise LocalError("Ambiguous local model ID across Jan records.")
            seen.add(folded)
            if owner == "llama.cpp" and is_candidate(name):
                candidates.append(name)
        return sorted(candidates)

    def select(self, requested=None):
        candidates = self.models()
        if requested is not None:
            if requested not in candidates:
                raise LocalError("Exact Qwen3.5-9B llama.cpp ID missing from local Jan.")
            return requested
        if len(candidates) != 1:
            raise LocalError("Choose one local 9B ID with --model from --list-models.")
        return candidates[0]

    def diagnostic(self, model, case):
        if not is_candidate(model) or case not in CASES:
            raise LocalError("Only fixed Qwen3.5-9B diagnostics are supported.")
        _, prompt, _ = case
        payload = {
            "model": model,
            "messages": [{"role": "system", "content": SYSTEM}, {"role": "user", "content": prompt}],
            # Stay on Jan's streaming route, outside its non-streaming tool loop.
            "stream": True, "stream_options": {"include_usage": False},
            "max_tokens": 512, "temperature": 0,
            "chat_template_kwargs": {"enable_thinking": False},
        }
        # A loaded provider can change between probes. Revalidate right before each POST.
        self.select(model)
        now = time.monotonic()
        output, input_tokens, output_tokens = _http(self._key, payload)
        elapsed = round(time.monotonic() - now, 3)
        return output, {"elapsed_seconds": elapsed, "input_tokens": input_tokens,
                        "output_tokens": output_tokens}


def smoke(client, model):
    checks = []
    for case in CASES:
        name, _, expected = case
        answer, stats = client.diagnostic(model, case)
        accepted = re.sub(r" *, *", ",", answer) == expected if name == "format" else answer == expected
        checks.append({"task": name, "accepted": accepted, **stats})
    return {
        "status": "VERIFIED_SCOPE" if all(item["accepted"] for item in checks) else "FAILED_QA",
        "observed_at_utc": datetime.now(timezone.utc).isoformat(),
        "scope": "Python diagnostics only. Three synthetic loopback requests. No swarm activation.",
        "model": model, "owned_by": "llama.cpp", "endpoint": "http://127.0.0.1:1337/v1",
        "checks": checks, "paid_provider_calls": 0, "outbound_actions": 0, "tool_execution": False,
        "production_deployment": False, "receiver_acknowledgment": "unobserved",
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--list-models", action="store_true")
    mode.add_argument("--smoke", action="store_true")
    parser.add_argument("--model", help="Exact local model ID returned by --list-models.")
    args = parser.parse_args()
    try:
        client = Jan()
        if args.list_models:
            print(json.dumps(client.models(), indent=2))
            return 0
        receipt = smoke(client, client.select(args.model))
        print(json.dumps(receipt, indent=2))
        return 0 if receipt["status"] == "VERIFIED_SCOPE" else 1
    except LocalError as exc:
        print(str(exc), file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
