# Hermes: shared ChatGPT and Muse runbook

Owner-authorized continuation, December 4, 2026 (Pacific). This is the single
operational record for both assistants. Record observed results here. Prepared
source, health and queued jobs are separate milestones from acceptance. Never
record secret values, private host addresses or client data.

## Existing configuration

| Component | Configuration and boundary |
| --- | --- |
| Repository | `2strongtrainers-art/Nicholas-AI-OS`, trusted `main` |
| API | `https://nicholas-ai-switchboard.2strongtrainers.workers.dev` |
| Worker | `nicholas-ai-switchboard`; root Wrangler config targets a separate ElevenLabs bridge |
| Queue | Existing Workers KV binding `HERMES_JOBS`; preserve its active namespace |
| Executor | One authorized Linux Hermes runner; a MacBook is not required for this route |
| Provider/model | Runner uses `openrouter`, `openrouter/free`; no paid fallback |
| Profile | Only `research_readonly`, explicitly search-only; maintenance unavailable |
| Retention | Seven days; retain public-safe acceptance metadata here before expiry |

KV is eventually consistent. This is a single-runner queue, not a distributed
exactly-once mechanism. Inspect recent jobs after an ambiguous submission before
creating another. Do not start a duplicate runner to make a demonstration pass.

## Credential boundaries

| Secret | Holder and scope |
| --- | --- |
| `SWITCHBOARD_API_KEY` | Existing NK / ChatGPT Action bearer; preserve it and existing integrations |
| `MUSE_HERMES_KEY` | Separate Muse credential; public Hermes create/list/get only |
| `HERMES_WORKER_KEY` | Runner-only internal claim/create/get/update; never give it to an assistant |
| `OPENROUTER_API_KEY` | Existing approved provider secret store |
| `CLOUDFLARE_API_TOKEN` | Existing scoped GitHub environment deployment credential |

An unset Muse secret fails closed. The worker key is rejected on public job
routes. Muse is rejected on internal worker routes and unrelated Switchboard
model/tool routes. Both public assistant keys may read jobs in the same owner's
queue by exact ID; this is shared owner access, not per-agent job isolation.
Send public research tasks only.

Provision `MUSE_HERMES_KEY` only if absent or proven unusable. Generate a distinct,
high-entropy value in an approved secure flow. Save it as an encrypted secret
on the existing Worker and in Muse's supported secure credential store. Never
paste it in chat, issues, source, workflow inputs or logs. Do not rotate working
NK, worker or provider keys. New browser credential entry requires owner interaction.

## Deployment and rollback

Use [Deploy AI Switchboard on GitHub](https://github.com/2strongtrainers-art/Nicholas-AI-OS/actions/workflows/deploy-ai-switchboard-hosted.yml)
from `main` in the existing `switchboard-production` environment. Its account
variable and scoped token stay in GitHub. Do not create another Worker, KV
namespace, Codespace or paid model route.

1. Review current main, overlapping work and CI. Do not run competing legacy
   deployment workflows.
2. Run the existing workflow with **preflight_only=true**. It reads the active
   version and binding metadata, verifies public health/schema/auth, and confirms
   the version did not change. The receipt reports the live `hermes_namespace_id`
   and binding names without secret values. It also inspects the latest uploaded version, source commit tags and whether its binding metadata matches production. Secret values remain opaque. It never uploads, moves traffic,
   rolls back or calls a model.
3. Review the receipt. Deploy with **preflight_only=false**, supplying the verified
   existing namespace ID. Blank inherits the active association; it does not
   remove it. An explicit different association is rejected.
4. Deployment inherits active secrets/variables, copies KV associations and checks
   the staged binding manifest before moving traffic. It rejects concurrent
   production changes or an unrelated newer staged version. Preserve cost guards.
5. Record the successful run, source commit, previous/candidate versions and 100%
   traffic confirmation below. Health must identify this Worker and report both
   queue and worker credential configured.

### Recover when latest contains an unpublished credential change

After reviewing the exact staged version, the same workflow accepts paired
`active_version_id` and `reviewed_latest_version_id` inputs. Both must be exact
UUIDs matching the live account state. A changed active deployment or a different
new upload stops the run. The normal staged-version guard remains unchanged
when these recovery inputs are omitted.

Recovery builds the same reviewed TypeScript entry and text imports tested in
CI, then stages it on the existing Worker with `deploy=false` through Cloudflare's
[Workers Versions API](https://developers.cloudflare.com/api/resources/workers/subresources/beta/subresources/workers/subresources/versions/methods/create/).
Every existing binding uses `type=inherit` and the exact active version UUID;
secret values never leave Cloudflare. The only extra bindings permitted are
verified missing KV restoration and previously missing repository model defaults.
The candidate's manifest, active deployment and latest-version identity must all
pass checks before the existing promotion/rollback code runs. The scoped API
token stays in the same encrypted GitHub environment. No Worker, KV namespace,
credential or host is created by this recovery.

On promotion or verification failure, the script restores and verifies the prior
version only if its candidate is still active. It leaves another operator's newer
version alone. Manual recovery uses existing Cloudflare version history and the
recorded previous version. Recheck bindings and health. Never replace KV to roll
back code. Reversing scoped-key code disables Muse access while retaining NK.

## Assistant operation and acceptance

Use the existing [NK GPT](https://chatgpt.com/g/g-6a8f2b9dee108191ac6f6706ed0596e0-nk)
with its saved bearer. Preserve owner-specific instructions. Refresh its existing
Action from `/openapi.json`, without changing its authentication. Seven operations:
`switchboardHealth`, `switchboardModels`, `switchboardAsk`, `routeNicholasTool`,
`createHermesJob`, `listHermesJobs`, `getHermesJob`. Internal worker routes remain
absent from the public schema.

| Operation | Contract |
| --- | --- |
| Submit | `POST /hermes/jobs`: JSON task, profile `research_readonly`, timeout 60–1200 seconds |
| Recover ambiguous submission | `GET /hermes/jobs?limit=20`, optionally status-filtered; summaries omit prompts/results |
| Retrieve | `GET /hermes/jobs/{job_id}` until completed/failed; retain the same ID |

Each assistant uses its own secure Bearer connection. ChatGPT permissions, a
repository link or an operator's curl call cannot establish independent Muse access.

After confirming the deployed release:

1. ChatGPT submits a public two-sentence Cloudflare KV explanation with a unique
   ChatGPT marker and retrieves completion, timestamps, profile, provider/model,
   result and Linux worker log lines.
2. Muse independently submits a different public research task with a Muse marker
   through its own scoped key and retrieves completion in its own environment.
3. Muse retrieves ChatGPT's exact job ID; ChatGPT retrieves Muse's exact ID.
   Check identical completion metadata and markers in both receipts.
4. In an authorized operator test path, verify unauthenticated requests and Muse
   calls to internal claim/create/get/update fail. Use nonexistent IDs for negative
   tests; never forge a real completion.
5. Record both IDs, UTC/Pacific observation times, result hashes or public results,
   Linux logs, source links and recipient acknowledgments below. One assistant's
   generic report cannot replace the other's actual receipt.

`openrouter/free` identifies a route, not necessarily the underlying responding
model or exact cost. Leave unavailable fields unknown.

## Linux administration and upgrade gate

Inspect the actual running host through authorized administration. See
[Linux recovery](../../docs/HERMES_PORTABLE_RECOVERY.md) for example systemd units
and paths; Git source does not prove those units are installed. Never use a
research prompt to bypass the search-only profile.

Check the real executable's version, installation method/revision, service user,
enabled timer/service or container restart policy, persistent data volume, worker
script revision and single-claimant status. Confirm the old Mac claimant is
stopped. A temporary workspace or GitHub-hosted job is not persistent hosting.
Verify continued polling and a completed job after a controlled service restart
only once its identity and restart effects are known. Do not reboot for demonstration.

On December 4 the official latest stable API returned **v0.23.6**, published
December 2 at 05:35:59 UTC (notes dated December 1), source commit
`a6d60eda2aa6d0bf59189a79647ca8e35600a141`.
[Official release](https://github.com/NousResearch/hermes-agent/releases/tag/v0.23.6)
· [Official update guidance](https://hermes-agent.nousresearch.com/docs/getting-started/updating).
Recheck before an update. This release changes some plugin packaging and removes
ByteRover/RetainDB providers. Inspect installed dependencies/configuration first.
Keep the current executable/profile/revision for rollback, test the exact oneshot
and search flags in isolation, retain stable releases, and repeat both assistants'
acceptance afterward. Do not upgrade merely because a newer tag exists. The
installed version remains **UNKNOWN** until host administration verifies it.

## Verified record and open gates

| Check | Observed evidence | Status |
| --- | --- | --- |
| Muse source | [PR #228](https://github.com/2strongtrainers-art/Nicholas-AI-OS/pull/228), reviewed head `7ad3c43ec9b9e8d47083333b0fbfc47369520c42`, merge `faf47e255e4693a5424b37d552f4b43cf5b98541` | MERGED |
| Switchboard CI | [run 47408593208](https://github.com/2strongtrainers-art/Nicholas-AI-OS/actions/runs/47408593208), relevant steps executed successfully | PASS |
| Bridge/Hermes CI | [run 47408592981](https://github.com/2strongtrainers-art/Nicholas-AI-OS/actions/runs/47408592981), relevant steps executed successfully | PASS |
| Local PR validation | Typecheck, 15 Switchboard tests and 30 existing Python tests passed | PASS, synthetic/local scope |
| Production health | December 4 browser: correct Worker, v1.2.0, queue and worker key configured | PASS, availability only |
| Prior Linux completion | `hermes-mx9e6zo1-8a9f984e`; NK independently retrieved it in this continuation. Created 19:44:23.569Z, started 19:46:00.033Z, completed 19:47:17.129Z; research_readonly, openrouter/free, Linux logs | VERIFIED_SCOPE, prior release |
| Live NK update | Existing Action refreshed: seven operations including list; Mac execution wording removed; bearer/owner additions preserved | UPDATED |
| Fresh ChatGPT acceptance | `hermes-mx9eyfqr-855e745d`; created 20:05:44.115Z, started 20:06:26.400Z, completed 20:07:09.175Z. Returned the expected `CHATGPT_HERMES_ACCEPTANCE_20261204_A` marker, public KV explanation and official docs; Linux logs, research_readonly, openrouter/free. Same ID retrieved independently after completion | PASS against prior production release |
| Read-only production preflight | [run 47415720776](https://github.com/2strongtrainers-art/Nicholas-AI-OS/actions/runs/47415720776), receipt at 20:10:06.719Z / 12:10:06 p.m. PST; active version `ab37ed7b-90fd-45bb-b268-2aeba9652f0a`, namespace verified, production_mutated=false | PASS |
| Earlier hosted release attempt | [run 47415948793](https://github.com/2strongtrainers-art/Nicholas-AI-OS/actions/runs/47415948793), source `54d510dc0cec8d368cb7f58515828ab2d91147d7`; exact verified namespace supplied. Stopped at 20:11:17.465Z because a newer staged version needs review, before upload/promotion | STOPPED SAFELY; resolved by verified active-binding release below |
| Staged-version inspection | [run 47417097753](https://github.com/2strongtrainers-art/Nicholas-AI-OS/actions/runs/47417097753), verified at 20:18:14.474Z / 12:18:14 p.m. PST; active version remains `ab37ed7b-90fd-45bb-b268-2aeba9652f0a`. Latest uploaded version `b3ea9be4-f510-4a62-8d7c-91df6023bb25`, created 19:10:19.163567Z, is not active and has no source SHA/tag. Binding metadata matches production, but secret values are opaque | PASS, read-only; provenance subsequently verified in dashboard |
| Active-binding recovery CI | [PR #231](https://github.com/2strongtrainers-art/Nicholas-AI-OS/pull/231), reviewed head `53935f6adeca60b4bfe8101acb832384d836d9ff`; Switchboard [run 47429988347](https://github.com/2strongtrainers-art/Nicholas-AI-OS/actions/runs/47429988347), Bridge/Hermes and workflow checks passed. 39 Python tests passed locally; CI ran 15 Switchboard tests, typecheck and bundle build | PASS; merged `677bba1196eab0af243070bd606347cc08c56467` |
| Hosted production deployment | [run 47430303526](https://github.com/2strongtrainers-art/Nicholas-AI-OS/actions/runs/47430303526), verified 21:37:10.406Z / 1:37:10 p.m. PST. Source `677bba1196eab0af243070bd606347cc08c56467`; version `79347d63-baea-422d-bd16-85996721af51`; Cloudflare dashboard independently shows 100% traffic. Every existing binding inherited server-side from active `ab37ed7b-90fd-45bb-b268-2aeba9652f0a`; unpublished `b3ea9be4-f510-4a62-8d7c-91df6023bb25` explicitly reviewed. Public verification passed; model probe skipped | DEPLOYED; rollback `ab37ed7b-90fd-45bb-b268-2aeba9652f0a` retained |
| Post-deployment ChatGPT acceptance | `hermes-mx9iaoxc-ba741008`; created 21:39:14.736Z, started 21:42:18.450Z, completed 21:42:57.769Z / 1:42:57 p.m. PST. `research_readonly`, provider `openrouter`, model `openrouter/free`, error null. Exact marker `CHATGPT_HERMES_DEPLOYED_20261204_B` and public KV explanation returned. Same ID retrieved to completion in [NK conversation](https://chatgpt.com/g/g-6a8f2b9dee108191ac6f6706ed0596e0-nk/c/6b131bbe-2e88-83e8-b8fe-66b9b076acbc); Linux logs below. One submission; no duplicate or paid fallback | PASS against deployed release |
| Muse key and independent jobs | Dashboard confirms MUSE_HERMES_KEY absent. Prepared Production secret form: name filled, Secret checked, value empty for owner entry. Existing email verification led to new-account birthday/terms onboarding; stopped before creating any account or accepting terms. Existing Phil conversation not reached | BLOCKED on existing-account authentication and secure provisioning |
| Cloudflare owner authentication and staged-key provenance | Owner completed sign-in. Dashboard history identifies unpublished `b3ea9be4` as “Updated secret: HERMES_WORKER_KEY” at 19:10:19 UTC; active `ab37ed7b` remains at 100%. Preserve the active binding through explicit version inheritance | VERIFIED; active credentials preserved in successful release below |
| Cross-agent retrieval | Both assistants' own receipts required after deployment | NOT VERIFIED |
| Linux persistence/version | Host administrative endpoint and service evidence unavailable; completed Linux job alone is insufficient | UNKNOWN |

### Latest deployment receipt and remaining owner-access boundary

PRs [#229](https://github.com/2strongtrainers-art/Nicholas-AI-OS/pull/229)
and [#230](https://github.com/2strongtrainers-art/Nicholas-AI-OS/pull/230)
added read-only inspection and documentation corrections. The original guard
stopped the first deployment before upload or traffic change. Owner sign-in
then exposed the unpublished worker-key change in Cloudflare history.
Cloudflare uploads normally inherit from the latest upload, so matching secret
names alone cannot establish matching secret values.
[Official inheritance behavior](https://developers.cloudflare.com/workers/observability/errors/#inherit-binding-errors-10057).

Reviewed and merged PR #231 retains that guard and provides the exact-version
inheritance recovery described above. Hosted run **47430303526** successfully
deployed the PR #228 integration. Its nonsecret receipts are:

```text
SWITCHBOARD_BINDINGS_INHERITED_FROM_ACTIVE version=ab37ed7b-90fd-45bb-b268-2aeba9652f0a reviewed_latest=b3ea9be4-f510-4a62-8d7c-91df6023bb25
SWITCHBOARD_DEPLOY_VERIFIED commit=677bba1196eab0af243070bd606347cc08c56467 version=79347d63-baea-422d-bd16-85996721af51 rollback_version=ab37ed7b-90fd-45bb-b268-2aeba9652f0a model_probe=skipped
```

The fresh ChatGPT job above completed after this deployment. Actual returned logs:

```text
Worker claimed job; host=linux; profile=research_readonly
Completed on linux with profile=research_readonly
```

Queue wait was 183.714 seconds and execution 39.319 seconds. Three immediate
queued reads were not a failure; a later retrieval of the same ID completed.
The result linked official Cloudflare KV consistency documentation. The free
route and Linux execution are recorded; underlying responding model and actual
billing are not independently verified.

No existing credential was rotated, no duplicate infrastructure was created,
and no paid model fallback was used. The Muse credential remains absent and
therefore disabled. Owner must enter and submit a distinct strong secret in
Cloudflare's prepared encrypted-secret form, keep it privately, and configure
the same value in the existing Muse account's supported secure credential store.
Never send the value through chat or publish it here.

The existing Muse email is owner-confirmed, but the earlier verification opened
new-account birthday/terms onboarding rather than Phil; no new account was
created and no terms were accepted. Resolve the existing account session, then
run Muse's own job and both cross-agent retrievals. Obtain the actual Linux
host's authorized administrative access to verify service persistence and
installed version; do not install another runner or enable maintenance to work
around missing access. No Hermes upgrade has been performed.

Do not call this rollout complete until both assistants' jobs and cross-agent
retrieval pass against the deployed release and persistent non-Mac operation is verified.
