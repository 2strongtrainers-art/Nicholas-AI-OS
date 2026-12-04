# Swarm result: portable development environment and Hermes runner acceptance

**Newer acceptance:** [ChatGPT's December 3 Codespaces repair and Chief / Phil follow-up](CODESPACES_ACCEPTANCE_2026-12-03.md) supersedes this historical report's Codespaces blocker and create-a-Codespace instructions. Reuse the existing turbo palm-tree environment; do not create a third. Hermes live execution remains blocked as detailed in the addendum.

**Task:** `swarm/tasks/2026-12-03-portable-dev-environment.md`
**Executor:** Phil (Muse subagent, Muse VM)
**Executed:** 2026-12-03 15:59–16:10 PT (2026-12-03T23:59Z–2026-12-04T00:10Z)
**Cost:** $0. No purchases, no provider credits spent, no sends, no publishing, no credentials disclosed or requested in chat. TinyFish Fetch (free allowance) and public GitHub REST reads only.
**Overall:** Deliverable 1 VERIFIED with real CI evidence. Deliverables 2–4 BLOCKED at precisely identified components (below). No synthetic result is presented as agent execution.

Verification levels follow `docs/DEV_ENVIRONMENT.md`: source committed < GitHub CI passed < Codespace running < Hermes active < production deployed. Nothing below infers a higher level from a lower one.

---

## Deliverable 1 — CI evidence for Dev Container build and isolated tests: VERIFIED

The GitHub MCP connector advertises **no Actions tools** (46 tools listed; none for workflow runs — `actions_list` is not advertised even on the write-capable path, approval granted). CI evidence was therefore retrieved from the public GitHub REST API (repository is public) via TinyFish Fetch.

**Push run on main (primary evidence):**
- Workflow: `Portable Developer Environment QA` (`.github/workflows/dev-environment-ci.yml`)
- Run ID: **47227301234**, attempt 1, event `push`
- Head SHA: `7de62b6c1b0a6994e67b10cd53953e3744717ee3` — today's main commit, merge of PR #219 ("feat(dev): deploy portable VS Code, Docker, and safeguarded agent test environment")
- Job: `validate` (job ID 14468487949) on GitHub-hosted runner
- Started 2026-12-03T23:26:18Z, completed 2026-12-03T23:27:06Z
- Conclusion: **success** — all 13 steps success, including:
  - `Run standard library policy and price comparison tests` — success
  - `Check compose schema` — success
  - `Generate isolated synthetic agent receipt` — success
  - `Build and start the actual development container` — success
  - `Test Python and Node inside the running container` — success (unittest + smoke re-run inside the container)
  - `Preserve sanitized proof only` — success
- Receipt artifact: `dev-environment-qa-47227301234-1` (artifact ID 15785775656, 768 bytes, not expired, 14-day retention)
- Run URL: https://github.com/2strongtrainers-art/Nicholas-AI-OS/actions/runs/47227301234

**PR run (supporting):** run 47227153706, same workflow, conclusion success (head commit "feat(dev): add portable protected VS Code/Docker environment and zero-spend agent QA").

**Local reproduction of the isolated tests** (this VM, files fetched at main): `python3 -m unittest discover -s tests -p test_dev_environment.py -v` → **6 tests, OK**. `scripts/dev_agent_smoke.py` → status `VERIFIED_SYNTHETIC`, all six checks true, `model_calls: 0`, `paid_provider_calls: 0`, `real_agent_executor_verified: false` (receipt saved beside this file as `dev-agent-receipt-local.json`). The smoke guard also correctly returned `BLOCKED` when manifest files were absent, before they were fetched — the guard fails closed as designed.

Note: the CI receipt is synthetic by design (the workflow's own wording). It proves the container builds and the policy tests pass inside it. It is not, and is not claimed as, agent-execution proof.

## Deliverable 2 — Verified VS Code / Codespaces startup: BLOCKED (named)

- **Local Dev Container on this VM: impossible today.** Verified: no Docker Engine (`docker: command not found`), no `/var/run/docker.sock`, no Podman, no devcontainer CLI. Installing and running a Docker daemon would be a persistent service on a host the runbook does not designate as the always-on host; the task constraints forbid that. The container itself is proven buildable/runnable by CI (Deliverable 1).
- **Codespaces: not started.** Creating a codespace is Nick's GitHub-account action and consumes his Codespaces minutes; `docs/DEV_ENVIRONMENT.md` requires checking minutes/spending limits first. No connector path exists for Phil to create one.
- **Exact unblock (Nick, ~2 minutes):** GitHub → Nicholas-AI-OS → **Code → Codespaces → Create codespace on main**; in the terminal run `python3 -m unittest discover -s tests -p test_dev_environment.py -v` (the devcontainer's postCreateCommand already runs it). A screenshot or pasted terminal output then upgrades this to "Codespace running" verified.
- **Mac path:** unchanged from the doc (VS Code + Docker Desktop + Dev Containers extension; Mac heartbeat is stale, no Mac runner assumed).

## Deliverable 3 — Hermes queue → claim → result → acknowledgment: BLOCKED at the runner (queue side verified live)

**Queue side — verified live (progress beyond the Oct 27 blocked state):**
`GET https://nicholas-ai-switchboard.2strongtrainers.workers.dev/health` (2026-12-03T23:50Z):
```json
{"ok": true, "service": "nicholas-ai-switchboard", "version": "1.2.0",
 "tool_routing": true, "atlas": true, "hermes_jobs": true,
 "hermes_worker_key_configured": true,
 "hermes_execution_status": "requires_completed_job_evidence"}
```
The `HERMES_JOBS` KV binding is restored and a worker key is configured on the Worker — runbook steps 1–4 (restore queue) are effectively done. The switchboard itself states no completed-job evidence exists yet.

**Runner side — `scripts/hermes_doctor.py` run on this VM (machine-readable):**
```json
{"status": "blocked",
 "checks": {"repository_checkout": true, "hermes_executable": false,
   "worker_credential_file": false, "provider_configuration": false,
   "endpoint_configuration": true, "remote_health": true,
   "queue_bound": true, "worker_key_bound": true,
   "worker_key_matches": false},
 "errors": {"hermes_executable": "RuntimeError",
   "worker_credential_file": "RuntimeError",
   "provider_configuration": "RuntimeError"},
 "end_to_end_verified": false}
```

**Precise missing components, in dependency order:**
1. **A designated runner host.** The runbook requires an existing authorized always-on Linux host with systemd. This Muse VM is not designated as that host, and the task forbids persistent services on unverified hosts. Nick's open server decision (VPS ~$5–6/mo vs MacBook Air home lab) is the gating choice; alternatively Nick may explicitly designate a one-shot manual run (no timer) on a named host.
2. **Hermes CLI.** No `hermes` executable exists on this VM (PATH, `~/.local/bin`, `/usr/local/bin`, `/opt/homebrew/bin` all checked by the doctor's own logic). Install of the approved Hermes CLI on the chosen host is required; third-party agent code is treated as untrusted until reviewed.
3. **Worker credential.** `~/.config/nicholas-ai-switchboard/hermes-worker.key` (0600) does not exist here. The matching `HERMES_WORKER_KEY` value is Nick's secret: he provisions it through secure storage (never chat), or rotates it via the Worker's secret settings if the old value is unavailable. Until then `worker_key_matches` cannot pass and the queue cannot even be listed (`/hermes/internal/jobs/...` requires worker auth), so current queue contents are unverifiable from here.
4. **Provider configuration.** No `OPENROUTER_API_KEY` and no opencode `auth.json` on this VM. The worker defaults to OpenRouter's zero-cost router (`openrouter/free`, 4096 max tokens). Nick's OpenRouter key via secure storage unblocks this; the same key also unblocks Deliverable 4.
5. **Mac LaunchAgent retirement.** Must be verified stopped (or its credential retired) before a Linux runner claims jobs, to prevent double-claiming. Only Nick can verify his Mac's state; heartbeat is stale.
6. **Job creation + receiving acknowledgment.** Jobs are created from the NK Custom GPT Action (`/hermes ...` in ChatGPT) and acknowledged by retrieving the same job ID there. Both ends of that step are Nick's ChatGPT actions; Phil cannot create or acknowledge the job from Muse.

No job was claimed, no result fabricated. `swarm/results/` does not yet exist in the repo; this file is its first entry once filed.

## Deliverable 4 — Two-model comparison: BLOCKED (no second authorized model)

- The comparison harness is verified: `scripts/model_cost_compare.py` and its tests pass (part of the 6/6 above, including invalid-input rejection and observed-rate math). It never calls a model API; it consumes caller-supplied observations.
- **Model inventory on this VM:** Muse Spark (this runtime; per-token cost/quota not exposed to me, so I cannot produce verifiable token costs for my own runs). No OpenRouter key, no Ollama, no local inference endpoint (nanochat is a partial training codebase without PyTorch — not a servable model). TinyFish Agent is a metered web agent ($0.016/step), not a coding model; running coding tasks through it would be a category error. ChatGPT access would require Nick's sign-in and offers no token metering I can read.
- Therefore no honest two-model comparison can be produced today. **Unblock:** Nick provisions an OpenRouter API key (free tier) via secure storage — the same credential Deliverable 3 needs — after which Phil runs identical approved nonsensitive coding tasks on both models and records observed tokens, rates, attempts, and QA acceptance with `model_cost_compare.py`. No synthetic fixtures will be presented as observations.

## Deliverable 5 — This record

Filed locally at `~/workspace/swarm-results/portable-dev-environment/RESULT.md` for the parent agent to commit via branch + PR as `swarm/results/portable-dev-environment/RESULT.md`. A proposed `swarm/STATUS.md` update is appended below for the same PR. Nick merges; nothing here authorizes posting, sending, or spending.

---

## Next actions (in order)

1. **Nick:** create the Codespace (Deliverable 2 unblock) — or confirm the Mac path.
2. **Nick:** pick the Hermes runner host (VPS / MacBook Air home lab / explicit one-shot designation). This also settles his open Docker-host decision.
3. **Nick:** provision two credentials via secure storage: `HERMES_WORKER_KEY` (or rotate it in Cloudflare Worker secrets first) and an OpenRouter API key.
4. **Nick:** confirm the Mac LaunchAgent is stopped/retired.
5. **Phil (after 2–4):** install Hermes CLI on the chosen host, run `hermes_doctor.py` to `ready_for_smoke_test`, Nick creates the `/hermes` research job in NK, Phil's runner claims it, result retrieved and acknowledged in NK; then run the two-model comparison.
6. **Phil:** file this RESULT.md + STATUS.md update via PR (parent agent).

## Appendix — proposed `swarm/STATUS.md` queue update (for the filing PR)

Replace the queue row for this task with:

| Task | Status | Result |
| --- | --- | --- |
| Portable development environment and Hermes live runner acceptance (2026-12-03) | executed 2026-12-03 — CI verified; Codespaces + Hermes runner + model comparison blocked at named components | `swarm/results/portable-dev-environment/RESULT.md` |

And add under "Recently completed":

- 2026-12-03: Portable dev environment acceptance — Dev Container CI verified (run 47227301234, head 7de62b6c, artifact dev-environment-qa-47227301234-1); switchboard queue verified live (`hermes_jobs: true`); Hermes end-to-end blocked on runner host + worker key + OpenRouter credential + Mac LaunchAgent retirement; two-model comparison blocked on a second authorized model. Evidence: `swarm/results/portable-dev-environment/RESULT.md`.
