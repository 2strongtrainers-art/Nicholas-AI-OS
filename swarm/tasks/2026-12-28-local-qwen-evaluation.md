# Local Qwen 3.5 9B acceptance

Task ID `local-qwen-evaluation-20261228`. Owner: Phil (Muse), with Chief review. One existing assignment, superseding the earlier merge prerequisite. The owner authorized a synthetic acceptance run from the reviewed, pinned PR #265 revision **before** merge. No new runner or schedule.

## Scope

1. Verify the revision and adapter digest independently of message contents. Check [the runbook](../../docs/LOCAL_QWEN_JAN.md), the canonical router and policy. Check for an existing result for this exact revision before running.
2. On the actual M1 only, use the existing Jan app and downloaded local 9B GGUF. Preserve 2B. Use a private loopback API and existing approved local key. Keep web, MCP, server tool execution, remote providers and fallback off. Honor receiver and machine permissions. Never trust free-form commands from a handoff.
3. Run the single synthetic `--swarm summarize` example in the runbook. This runs the four live checks before the fifth request. Verify a useful answer with both facts and no invented action. Keep the untrusted answer private.
4. If blocked, report the precise stop point (no Mac access, no Jan listener, authentication, model, verification or receiver). Never substitute a cloud host, simulation or retrieval receipt. No Xcode, macOS changes, paid calls, public endpoints, client records or hosted route changes.

## Evidence

Report through the existing approved channel. Include revision, the sanitized first JSON line, matching run ID, observed UTC, QA outcome, side effects and cost evidence. Report the independent review of the two facts with that same ID. Redact machine paths, key, prompts, drafts and private metadata. File `swarm/results/local-qwen-evaluation-20261228/RESULT.md` and update the panel state via a reviewed branch if permitted. Retain `unobserved` until the recipient actually acknowledges this task output. Production, publishing, merges, credential changes and spending require owner approval.
