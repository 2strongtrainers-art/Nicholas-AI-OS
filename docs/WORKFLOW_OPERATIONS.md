# Nicholas AI OS workflow operations

The existing GitHub control plane now enforces bounded execution and distinguishes
successful workflow execution from completed business work. Start at
[Actions](https://github.com/2strongtrainers-art/Nicholas-AI-OS/actions), then open
**Automation Backbone Watchdog** and its latest run summary. Download the
`workflow-health-<run>-<attempt>` artifact for the same report as JSON and Markdown.

## The layers and their owners

| Layer | Existing owner | Implemented behavior |
| --- | --- | --- |
| Intent and context | ChatGPT, `WORKFLOW_ROUTER.md`, `capabilities.yaml` | Select the smallest capable toolchain; private records remain in their original services. |
| Reusable execution | GitHub Actions, scripts, existing n8n handoffs | Keep deterministic work in code and retain existing domain workflows and approval guards. |
| Quality | Domain CI plus Workflow control QA | Validate every workflow's permission map, runtime bounds, YAML uniqueness and scheduled monitor contract. |
| Operations | Existing Automation Backbone Watchdog | Collect scoped main-branch execution evidence, job/step completion, freshness and required artifacts. |
| Review and learning | Existing Chief of Staff | Read the report, rank exceptions and request the decisive missing check. Never infer delivery or acknowledgment from green CI. |

These are extensions of the existing router and Chief. The health configuration
is a monitor contract, not a second tool registry, job executor or agent service.
No new paid provider, always-on server, Codespace or ChatGPT schedule is introduced.

## What changed

- All workflow files declare a default permission map. Existing publishing jobs
  retain their explicit job-level write permissions. New report jobs need only
  `contents: read` and `actions: read`.
- Every executable job has a timeout of at most 60 minutes. Previously unbounded
  jobs receive a 30-minute ceiling; the watchdog is bounded to five minutes.
- Independent CI workflows cancel superseded checks for the same PR or branch.
  Production and serialized workflows retain their existing ordering policies.
- Twenty-one historical operational workflows no longer launch merely because
  their own YAML file changed. Their job/script triggers, manual dispatches and
  workflow-completion triggers remain where present. The one-time legacy patch
  workflow is now manual. CI still runs on configuration edits.
- The existing watchdog runs at minute 13 hourly, with a single concurrency group.
  This reduces configured scheduled invocations from 96 to 24 per day (75%).
  Actual GitHub scheduling can be delayed; runtime and billed savings are not measured.
- Its independent read-only health job monitors all six scheduled workflows.
  Adding or deleting a schedule without updating the monitor contract fails CI.
- Market Desk checks for its independent GitHub credentials before the coverage
  step. Missing credentials visibly skip that step, which the monitor classifies
  as `BLOCKED`. The job summary states the cause. Existing no-order policy remains.
- New report-path actions are pinned to verified upstream commit SHAs. Other
  mutable action references are inventoried for staged review; this change does
  not claim every dependency in the repository is pinned.

## Evidence states

| State | Meaning | Decisive next check |
| --- | --- | --- |
| `RUN_VERIFIED` | Required jobs/steps passed and any required evidence artifact is present and unexpired. | Read the stated scope and business-specific output before claiming an end-to-end result. |
| `BLOCKED` | Workflow disabled, required job/step skipped or absent, or evidence artifact missing. | Inspect the linked run and restore the missing prerequisite. |
| `FAILED` | Latest main schedule/push failed or was cancelled. | Inspect that exact attempt; do not substitute an older green run. |
| `PENDING` | Latest main execution has not completed. | Recheck the linked run. |
| `STALE` | Latest eligible execution exceeds the workflow's configured freshness window. | Check schedule/runner availability, then obtain a new valid execution. |
| `MISSING` | No eligible main schedule/push was observed in the latest 100 runs. | Inspect workflow registration and execution history. |
| `UNKNOWN` | API evidence unavailable or timestamp invalid. | Repair read access/API availability; the health job fails rather than inferring success. |

Manual and pull-request runs cannot clear a failed main scheduled execution.
The monitor excludes its currently executing watchdog run and uses each selected
run's exact attempt. Pagination of jobs/artifacts is bounded and fails explicitly
if completeness cannot be established. Raw logs and API exception strings are
never copied into reports. No model calls, provider secrets, outbound messages or
GitHub mutations occur in the new health reader.

`RUN_VERIFIED` is deliberately narrow. The Mac watchdog can execute successfully
while reporting a stale worker in the existing Automation Health issue. Its monitor
asserts the completed watchdog job only: the GitHub API was observed returning a
successful completed job while leaving its github-script step marked in progress.
Worker health must still be read from the existing issue; no heartbeat success is
inferred from the job result. Provider
configuration checks do not prove model responses. A content artifact proves draft
generation, not social publication. Global Intel evidence does not prove claim
accuracy or Chief receipt. Market coverage may still reject source data. Browser
QA does not establish physical iPhone acceptance. These scopes appear in each report.

Health observations are evidence in artifacts and the run summary. They do not
auto-retry failed production jobs, enable vendors, send alerts outside GitHub,
change credentials, trade, publish content or close project issues.

## Chief of Staff review

Use the existing Chief workflow. Read the newest watchdog report and the linked
domain run, preserve each state and observation time, then rank the next one to
three actions by owner impact. Read the existing Mac Automation Health issue
alongside the report. Keep credential setup, rendering, deployment, provider
responses and destination acknowledgment as separate acceptance checks.

Reports are ready for the Chief to read; automated Chief delivery and receiver
acknowledgment are not established by this repository change.

## Local verification and rollback

```sh
python3 -m pip install PyYAML==6.0.3
python3 -m unittest discover -s tests -p 'test_workflow_ops.py' -v
python3 scripts/workflow_ops.py audit --output /tmp/workflow-inventory.json
# Read-only live metadata, with a separately provisioned GitHub token:
python3 scripts/workflow_ops.py health --output /tmp/workflow-health.json
```

`GITHUB_TOKEN` is required only for live health and must never be committed.
Inventory parsing is the only PyYAML dependency; hosted health uses the standard
library. All output must remain public-safe because this repository is public.
GitHub compute remains subject to account quota and billing settings; no account
billing change or claim of guaranteed free compute is made.

Rollback by reverting this change's merge commit. That restores previous YAML,
schedule, CI and trigger behavior without modifying provider or client data.

## Design sources

This implementation applies public ideas, not either person's private setup or
endorsement. Peter Yang describes mapping manual steps, building reusable skills,
chaining them and improving them from edits. SpaceX describes questioning
requirements, deleting unnecessary steps, simplifying, accelerating and then
automating proven processes. Here that means reusing existing tools, removing
accidental launches, bounding costs and measuring real execution before adding
more agents.

- [Peter Yang: three-step workflow system](https://creatoreconomy.so/p/my-3-step-system-to-automate-90-of)
- [SpaceX: engineering responsibilities and process](https://job-boards.greenhouse.io/spacex/jobs/8952403002)
- [GitHub: secure workflow design](https://docs.github.com/en/actions/reference/security/secure-use)
- [GitHub: workflow concurrency](https://docs.github.com/en/actions/concepts/workflows-and-actions/concurrency)

Source review: December 3, 2026 Pacific. Deployment claims require the actual
merged commit, main-branch runs and their preserved evidence artifacts.
