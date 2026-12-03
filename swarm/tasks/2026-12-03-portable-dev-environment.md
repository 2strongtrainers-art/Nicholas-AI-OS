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
