# Agent swarm task: portable development and Hermes runner acceptance

**Date:** December 3, 2026 · **Owner authorization:** requested full development workflow, live deployment and testing; no spending or credential disclosures authorized.

## Goal
Have Phil/Muse adopt the reviewed portable Dev Container and demonstrate one safe, actual Hermes research-only agent job through the existing Nicholas-AI-OS Switchboard, without creating a second orchestration system.

## Inputs
- Repository current `main` after PR merge.
- `docs/DEV_ENVIRONMENT.md`
- `docs/HERMES_PORTABLE_RECOVERY.md`
- `AGENTS.md`
- `swarm/STATUS.md`

## Constraints and approval gates
- Preserve existing Chief, Hermes, Cloudflare, n8n, Codespaces and production architecture. No unapproved sends, publishing, purchases, provider credits, credentials or live client data.
- Verify host availability and current queue state before attempting work. The Mac heartbeat is stale; do not assume a Mac runner exists.
- No free-form agent shell access to production; code changes through branch, tests and PR.
- Keep token spend disabled; use a genuinely available free/authorized model only after checking quota and provider terms.
- Do not install or start an unattended/persistent service on an unverified host.

## Deliverables
1. CI evidence for Dev Container build and isolated tests, with exact run ID and receipt.
2. A verified VS Code or Codespaces startup only if an authorized host/session exists; otherwise name blocker.
3. A true Hermes queue → worker claim → terminal research result → same-job receiving acknowledgment, or report the precise missing component.
4. A small, private two-model comparison using identical *approved nonsensitive* coding tasks and observed pass/fail and token costs; do not claim results from synthetic fixtures.
5. A `swarm/results/portable-dev-environment/RESULT.md` record with links, timestamps, cost and next actions. Update `swarm/STATUS.md` from real evidence only.

**Initial status:** queued for the Phil/Muse runtime; execution and delivery unverified.

## Owner-requested follow-up — December 3 Pacific

Nick asked ChatGPT to report the finished findings to the Chief of Staff and ask him to fix remaining issues. Read `swarm/results/portable-dev-environment/CODESPACES_ACCEPTANCE_2026-12-03.md` and PR #222 first. The existing turbo palm-tree Codespace has been repaired and tested; crispy sniffle is stopped and preserved. Do not create another Codespace or repeat the original owner's create-a-Codespace step.

Chief / Phil: acknowledge receipt, review the verified repair, identify an existing authorized persistent host, complete the missing Hermes CLI/secure-credential/provider/Mac-retirement gates, and prove one actual research_readonly job by its terminal result and receiving acknowledgment. Preserve all spending and production gates. If blocked, return the single concrete owner decision needed; do not hand Nick programming tutorials or infer that a task file was executed. Update the existing result and STATUS after actual evidence.
