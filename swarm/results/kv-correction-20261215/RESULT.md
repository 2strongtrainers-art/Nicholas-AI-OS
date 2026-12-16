# kv-correction-20261215 — RESULT

Task ID: `kv-correction-20261215`
Source task: `swarm/tasks/2026-12-15-kv-correction.md` at main `903bf1b7e7e97c43e2a7116ab9b273d807d17800`
Source report: PR #249, original job `hermes-mxornard-ae4964ba`

## Discovery
**Manual.** Nick relayed the assignment 2026-12-15T14:51Z; Phil did not discover it independently. Acknowledged on PR #249 (comment 7739004786). Existing-work check first: no branch, result, or prior job under this ID. Original acceptance job not repeated.

## Verification job (exactly one)
- Job ID: `hermes-mxotl9me-d2308a53`, scoped Muse access, `research_readonly`
- Provider/model: openrouter / openrouter/free — cost $0, no paid fallback
- Created 2026-12-15T14:51:56.534Z; started 14:54:02.168Z; completed 14:55:08.804Z
- Marker `KV_RECHECK_20261215` present; retrieved by ID; claimed/completed on linux

## Hermes answer (summary)
KV is **eventually consistent**, not strongly consistent. Immediate visibility is not guaranteed even at the write location. Remote locations can return a cached prior value (including cached negative lookups) until cache TTL expires — default 60s, documented lag up to 60 seconds or more. Sources: https://developers.cloudflare.com/kv/concepts/how-kv-works and https://developers.cloudflare.com/kv/reference/faq

## Phil's independent check
Official consistency section read directly 2026-12-15: "KV achieves high performance by being eventually-consistent... usually immediately visible... However, this is not guaranteed... up to 60 seconds or more to be visible." Hermes matches the primary source.

## Correction
The original quoted claim — "provides strong consistency for reads and writes" — is **factually wrong**, preserved in PR #249 only as historical evidence. Corrected: Workers KV is eventually consistent; a stale read within the cache window is expected and is not by itself reason to resubmit a job.

## Verdicts
- Execution (scoped transport): **PASS**
- Factual (original KV claim): **FAIL / corrected**

## Panel communication (owner-authorized 2026-12-15)
Automatic pickup was missing; Phil implemented `swarm-tasks-watch` hook (5-min main-SHA poll via git ls-remote, wake only on change, dedupe ledger before execution, approval gates preserved, $0).

Chief acknowledgment: **pending** independent review.
