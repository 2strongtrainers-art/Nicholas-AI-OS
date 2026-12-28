# Qwen 3.5 9B — on-Mac evaluation lane

Status: adapter source and mocked tests only until the owner provides a real Mac receipt. This complements the canonical [workflow router](../WORKFLOW_ROUTER.md), [capabilities](../capabilities.yaml), and [swarm protocol](../swarm/PANEL.md). It does not change the live Switchboard, existing remote model aliases, Hermes VM runner, schedules, credentials, or any production workflow.

## Install using the existing Jan application

1. Plug the Mac into power. Confirm sufficient storage (aim for at least 12 GB free, plus space for normal OS operation) before starting. Keep the existing 2B installation.
2. In Jan Hub search for `unsloth/Qwen3.5-9B-GGUF`. Choose `Qwen3.5-9B-Q4_K_M.gguf` (5.68 GB) under llama.cpp. Text-only is sufficient; no image projector is needed for this lane. Do not select a remote model or a cloud provider. The [publisher's pinned file](https://huggingface.co/unsloth/Qwen3.5-9B-GGUF/blob/3885219b6810b007914f3a7950a8d1b469d598a5/Qwen3.5-9B-Q4_K_M.gguf) lists SHA-256 `03b74727a860a56338e042c4420bb3f04b2fec5734175f4cb9fa853daf52b7e8`. If the Hub offers a different revision, verify its own publisher hash rather than assuming the hash above. For a downloaded GGUF, use `shasum -a 256 /path/to/file.gguf`; a mismatch blocks evaluation.
3. Select 9B in a new chat, disable web search, shell, MCP/other tools and reasoning where available. Start with 4,096 context tokens; close other memory-heavy apps if necessary.
4. Verify one simple text response. In Activity Monitor check memory pressure; stop if pressure becomes severe or the Mac is excessively hot. Jan should use the local llama.cpp/Metal engine.

## Enable the private API on the same Mac

In Jan **Settings → Local API Server** choose the verified local 9B model. Stop any other loaded model first; Jan may otherwise reuse it. Configure host `127.0.0.1`, port `1337`, prefix `/v1`. Generate a unique local key (e.g. `openssl rand -hex 24`), put it into Jan's API-key setting and keep it private. Disable CORS and server-side tool execution. Start Server; verify:

```sh
lsof -nP -iTCP:1337 -sTCP:LISTEN
```

Only the loopback address should listen. Stop immediately if it listens on other interfaces. No tunnels, LAN exposure, cloud gateway, port forwarding, background agent or second Hermes worker. See [Jan's API server guide](https://docs.jan.ai/desktop/api-server).

## Call the registered adapter on the Mac

Use a reviewed copy of this repository, or download just the adapter from the reviewed branch. **Prefer the Mac-native adapter when Python is absent.** It relies on macOS system Bash, curl, lsof and JavaScript for Automation via osascript. No Xcode, Homebrew, Python, other runtime, or package install is required. Live JXA acceptance on the owner's Mac is pending; development tests use a mocked Foundation read.

```sh
/bin/bash scripts/jan_local_qwen_mac.sh --list-models
/bin/bash scripts/jan_local_qwen_mac.sh --smoke
printf '%s\n' 'Summarize this fictional task: prepare a two-sentence draft for review.' | /bin/bash scripts/jan_local_qwen_mac.sh --ask
```

The Mac-native script checks all reported listeners, permitting IPv4 and optional IPv6 loopback only, and requires an unauthenticated 401/403 response before requesting the key. It uses private temporary files, clears the key variable, rejects remote redirects and tool output, and deletes its temporary data on exit. If the listener is absent, check Jan in the foreground; if its host/port differs, restore the declared local configuration instead of opening it to the LAN.

On machines with working Python 3.9+, the alternative adapter remains available with no pip dependencies.

```sh
python3 --version
python3 scripts/jan_local_qwen.py --list-models
python3 scripts/jan_local_qwen.py --smoke
printf '%s\n' 'Summarize this fictional task: prepare a two-sentence draft for review.' | python3 scripts/jan_local_qwen.py --ask
```

The CLI prompts for the local key without displaying it. An owner-scoped noninteractive process may inject `JAN_LOCAL_API_KEY` from its private credential store; never commit, print, screenshot or paste the key into a remote conversation. If multiple candidates appear, pass `--model` with the exact verified local ID. The model ID and API metadata are not weight-authenticity proof: the local Jan selection and file check above are required.

The adapter sends only bounded text to the fixed loopback endpoint, with no tool definitions, proxies, redirects, retries, provider fallback, file writes or external actions. It rejects differing response model IDs, tool calls, incomplete output, and transport/auth failures. A mismatch may require an adapter compatibility fix rather than disabling the gate. Output is an untrusted draft and must not be executed as a command. Jan may retain chats/logs locally; review its data handling before sending any owner-private text. Evaluation uses public-safe synthetic text only. A cloud agent cannot access this Mac's loopback.

## Swarm acceptance (single existing operator, opt-in)

- Chief supplies one bounded public-safe task with explicit scope and reviews output. Phil (Muse) owns same-Mac execution only if his runtime can actually reach the local adapter; otherwise owner-present execution is required. No autonomous or unattended routing before acceptance/approval.
- Run the three-case smoke once. Compare QA evidence and elapsed time with the 2B model if desired, recording hardware and settings; do not fabricate benchmark numbers. `scripts/model_cost_compare.py` can compare accepted tasks and caller-observed token usage at zero local provider rates.
- Record only sanitized metadata in the corresponding swarm result: task ID, UTC timestamp, source SHA, model ID, exact scope, QA outcome, elapsed time, cost, no side effects, receiver acknowledgment (or unobserved). Keep prompts/results and any owner-private information outside this public repo.
- The existing Chief/Phil/Hermes seats are unchanged; Qwen is a proposed on-Mac inference adapter, not an autonomous agent, a public service, or an alternative queue runner.
- If the model is unavailable, stop or route back to Chief for manual review. Do not silently call any remote model or claim a local job completed.
- Stop the Jan API server to roll back runtime availability; retain 2B. Do not modify hosted routes.

## Evidence levels

`BUILT` = code exists. `TESTED_LOCAL` = mocked HTTP contract tests ran in development, not on Mac. `VERIFIED_SCOPE` = real selected model responds to the synthetic acceptance checks on Mac. `END_TO_END` = the same task output is independently acknowledged by Chief/Phil. Default remains evaluation-only until those gates pass and the owner approves.

Development checks: `python3 -m unittest discover -s tests -p 'test_jan_local_qwen.py' -v`, `bash -n scripts/jan_local_qwen_mac.sh`, and `node --test tests/test_jan_local_qwen_mac.mjs` (mocked Foundation/JSON logic; does not validate actual Apple JXA). No provider calls or credentials.
