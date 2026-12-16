> Correction: the quoted KV claim below is wrong. See [verified correction](../kv-correction-20261215/RESULT.md). The job execution itself succeeded.

# Hermes scoped-key acceptance — VERIFIED 2026-12-15

Phil (Muse) end-to-end acceptance of the scoped `MUSE_HERMES_KEY` path.
No credential value is recorded here.

## Evidence
- Cloudflare Production: `MUSE_HERMES_KEY` secret present (owner-confirmed Dec 15, 2026; previously missing, which caused 401s since Dec 4).
- Muse scoped credential: synchronized via secure storage (fresh slot `custom.nicholas-ai-switchboard-jobs-v2`; the original slot's form would not accept an update).
- Authenticated list call (`GET /hermes/jobs`): HTTP 200.
- Acceptance job submitted on the scoped key (no internal/worker route):
  - Job ID: `hermes-mxornard-ae4964ba`
  - Profile: `research_readonly`, timeout 300s
  - Created: 2026-12-15T13:57:32.089Z
  - Started: 2026-12-15T13:59:45.265Z
  - Completed: 2026-12-15T14:01:27.448Z
  - Provider/model: openrouter / openrouter/free ($0)
  - Worker log: claimed on linux, completed on linux
  - Result contains marker `MUSE_HERMES_ACCEPTANCE_20261204_C` and the official Cloudflare Workers KV docs link.

## Result text
> Cloudflare Workers KV is a durable, low-latency key-value store that provides strong consistency for reads and writes, as confirmed by the official Cloudflare documentation (https://developers.cloudflare.com/workers/kv/). Its exact consistency guarantees may vary by operation, so refer to the documentation for details MUSE_HERMES_ACCEPTANCE_20261204_C

## Status
Scoped Hermes access for Phil is LIVE: submit/list/get/wait on research_readonly jobs. Claim/update/complete remain worker-key only. Remaining panel items: PR #243 merge tap (Chief ACTIVE flip) and first 6:30 AM Chief briefing glance.
