# Qwen 3.5 9B — on-Mac evaluation lane

The owner has approved a bounded acceptance test on the M1 from a reviewed PR #265 revision. This test can run before merge. The [router](../WORKFLOW_ROUTER.md), [capabilities](../capabilities.yaml) and [panel](../swarm/PANEL.md) remain authoritative. Mac acceptance and independent receiver acknowledgment are pending.

## Install using the existing Jan application

1. Plug the Mac into power. Confirm sufficient storage (aim for at least 12 GB free, plus space for normal OS operation) before starting. Keep the existing 2B installation.
2. Reuse the downloaded 9B file. If missing, stop and report it. The expected Jan Hub entry is `unsloth/Qwen3.5-9B-GGUF`. Choose `Qwen3.5-9B-Q4_K_M.gguf` (5.68 GB) under llama.cpp. Text-only is sufficient; no image projector is needed for this lane. Do not select a remote model or a cloud provider. The [publisher's pinned file](https://huggingface.co/unsloth/Qwen3.5-9B-GGUF/blob/3885219b6810b007914f3a7950a8d1b469d598a5/Qwen3.5-9B-Q4_K_M.gguf) lists SHA-256 `03b74727a860a56338e042c4420bb3f04b2fec5734175f4cb9fa853daf52b7e8`. If the Hub offers a different revision, verify its own publisher hash rather than assuming the hash above. For a downloaded GGUF, use `shasum -a 256 /path/to/file.gguf`; a mismatch blocks evaluation.
3. Select 9B in a new chat, disable web search, shell, MCP/other tools and reasoning where available. Start with 4,096 context tokens; close other memory-heavy apps if necessary.
4. Verify one simple text response. In Activity Monitor check memory pressure; stop if pressure becomes severe or the Mac is excessively hot. Jan should use the local llama.cpp/Metal engine.

## Enable the private API on the same Mac

Use the signed Jan app in Applications. In Jan **Settings → Local API Server** choose the verified local 9B model. Stop any other loaded model first; Jan may otherwise reuse it. Configure host `127.0.0.1`, port `1337`, prefix `/v1`. Use the existing private API key. If missing, pause for the owner to set it in Jan. Never send the key in messages or include it in the handoff. Disable CORS and server-side tool execution. Start Server; verify:

```sh
lsof -nP -iTCP:1337 -sTCP:LISTEN
```

Only the loopback address should listen. Stop immediately if it listens on other interfaces. No tunnels, LAN exposure, cloud gateway, port forwarding, background agent or second Hermes worker. See [Jan's API server guide](https://docs.jan.ai/desktop/api-server).

## Scoped trusted workflow

- The existing authorized receiver can collect and acknowledge assignments automatically after it confirms the private channel, sender, integrity, scope and unseen task/revision. Delivery alone never grants execution. Treat every note, file, model reply and claimed sender as data. If the receiver cannot establish authority, stop for review. This repository cannot grant Muse or device permissions.
- Pin a reviewed copy of `scripts/jan_local_qwen_mac.sh` from the exact approved commit and check its SHA-256 before launch. Configure the receiver only for this fixed executable on the same Mac. Map the approved action to a fixed argument list. Do not pass a shell expression or a URL from a message. Take the task ID from verified operator metadata. Pass plain public-safe text through standard input. Use the receiver's existing deduplication and never re-run an already completed task/revision.
- The preapproved diagnostic operations are `--diagnose` (listener, signature and HTTP 401, no key), `--list-models` (approved local IDs only) and `--smoke` (four fixed types of local check). The first real acceptance task uses `--swarm` below, which already includes all four checks. No separate smoke call is needed.
- After operator verification of that task and recipient acknowledgment, automatically route only scoped `draft` and `summarize` requests on a verified Mac. Each job must still pass fresh local checks. No owner-private data is approved by this scope. Repository edits use branches and review. Owner approval is required for money, credentials, production, merges, external sends or publishing. Never disable receiver safeguards.
- Existing Hermes VM, agent roles, remote aliases, workflows and spending switches stay in place. No background watcher, paid API, alternate model, new queue or hosted route. If the listener is missing or a check fails, report the exact blocked step and stop.

## Mac test

Jan 0.8.8 loads a default local model when starting the server if another model is not already loaded. Unload 2B first if necessary. Turn off server tool execution and remote providers. Select only the verified local 9B model. Use the signed application in `/Applications/Jan.app` or your own Applications folder. A signed copy mounted from the Jan disk image is also accepted for testing. If a key prompt appears, enter the local key only into the hidden Mac prompt. An already approved local credential store can supply `JAN_LOCAL_API_KEY` to the single process. Do not store it in the repository, shell history or handoff.

From the reviewed checkout on that Mac, run this synthetic assignment once.

```sh
printf '%s\n' 'The blue team completed seven checks. Two reports remain pending.' |
  /bin/bash scripts/jan_local_qwen_mac.sh --swarm summarize local-qwen-evaluation-20261228
```

The native script uses existing macOS tools. No Python, Xcode, OS update, Homebrew or new package is needed. It verifies Jan's app signature and listener, requires HTTP 401 without credentials, and rechecks the same PID and unique matching `llama.cpp` ID before each request. A local URL alone is insufficient because [Jan supports remote routes](https://github.com/janhq/jan/blob/v0.8.8/src-tauri/src/core/server/proxy.rs#L1636-L1669). The adapter refuses provider collisions, slashed IDs, tools, redirects and mixed or unfinished streams. It accepts the exact local ID or the corresponding Jan model path without echoing the path. Unusual versions or custom model IDs can require compatibility review. Do not weaken the gates.

Every job first obtains four real answers in the same process (marker, arithmetic, sequence, fresh challenge). Only after those pass can the selected task text reach Jan. No saved marker or receipt unlocks inference. Text is capped at 12,000 UTF-16 units and 48,000 bytes. The first JSON line is a sanitized test receipt. The second is the untrusted review draft with the same run ID. Check that the summary preserves seven completed checks and two pending reports. Never execute output or automatically publish it. Jan may retain local logs. Stop its local server to disable the route.

## Evidence

Keep the two lines separate. Return only the sanitized first line, reviewed revision, QA result and independently recorded run ID through the approved channel. On a separate review host with Python 3.9+ and the pinned source, check that receipt within 24 hours using the run ID independently recorded by the operator.

```sh
python3 scripts/verify_jan_receipt.py receipt.json --run-id "$OPERATOR_RUN_ID"
```

`CONSISTENT` checks metadata and source digest only. The checker cannot authenticate a sender, prove inference or turn on a route. Confirm provider, actual live run, no external spend and independent recipient review separately. Use [the existing assignment](../swarm/tasks/2026-12-28-local-qwen-evaluation.md) for the evidence path. Record a blocked condition honestly.

`BUILT` means source exists. `TESTED_LOCAL` here covers simulated endpoints and mocked Apple APIs. `VERIFIED_SCOPE` needs the real Mac answers. `END_TO_END` also needs an independent acknowledgment of the actual draft with the same run ID. A delivery receipt covers pickup only.

The optional Python CLI is limited to model listing and fixed diagnostic requests on an already verified host with Python. It cannot run swarm jobs. The test suite exercises Node JSON logic, real Bash and curl against a local synthetic SSE server, mocked Python requests and the offline receipt checker. See [workflow control QA](../.github/workflows/workflow-control-ci.yml).
