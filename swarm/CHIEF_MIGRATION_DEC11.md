# Chief of Staff — Custom GPT Retirement Migration (Dec 11, 2026)

**Standard retirement date is Friday, December 11, 2026.** Check the notice in the account that owns the GPT. The panel's readiness target is December 10. Nick owns the account decision. See [OpenAI’s migration FAQ](https://help.openai.com/en/articles/20001519-custom-gpt-retirement-and-migration-faq).

## What moves
- If offered to the creator, **Migrate to plugin** copies the published instructions, knowledge and connected apps into a private plugin. The original becomes read-only. Review any unpublished edits first. A ChatGPT Project with the repository instructions and verified knowledge files is a separate continuity option. Test the chosen home from the owner account.
- Inspect the existing schedules by stable task ID, enabled state and recent execution before changing anything. Preserve paused work and reuse existing enabled tasks. Verify the next expected run and delivery for each task that should run. The Sunday panel time is an owner decision.
- The "NK" Switchboard GPT's custom **Action** (`/hermes`, `/tool` routing) cannot move to Projects. Interim route: Chief files a scoped task in `swarm/tasks/`; Phil returns a same-ID result in `swarm/results/`. Until a result is retrieved, record operator acceptance as pending. The switchboard Worker and its `/openapi.json` stay live unchanged.

## What does not move (already safe)
- All prompt/skill sources live in this repo (`.agents/skills/trivalley-chief-of-staff/`, `services/ai-switchboard/`).
- Panel protocol + state (`swarm/PANEL.md`, `swarm/PANEL_STATE.md`, merged Dec 8 via PR #238).
- Phil-side automation (morning direction card, Gmail/Bark watch, TLDR pipeline, KGS sweeps) and the Hermes runner — independent of ChatGPT.

## Migration pack (Phil's workspace: `~/workspace/chief-migration-dec11/`)
- `INVENTORY.md` — every component, where it lives, where it lands, risk if missed
- `project-instructions.md` — paste-ready Project instructions
- `scheduled-tasks.md` — paste-ready task prompts + cadences
- `knowledge-files.md` — 13 files to attach + pre-Dec-11 rescue check
- `NICK-STEPS.md` — Nick's 8 numbered steps (~20 min total)
- `VERIFICATION.md` — Phil's post-migration checks + Dec 11 fallback (Phil covers Chief duties from repo state; panel continues with Chief seat marked VACANT, never silently)

## Sequence
1. Nick: review the account notice, published instructions, knowledge files and any essential unpublished edits. Check the available migration option and its effect on the original. In the chosen private home, run a familiar briefing, read `swarm/PANEL_STATE.md`, and exercise a tool-dependent handoff. Compare existing schedule IDs and their states. The [interactive Chief response](results/2026-12-08-chief-panel-input/RESULT.md) records what already passed.
2. Phil: verify panel input filed, first briefing fires, PANEL_STATE/STATUS/DECISIONS updated; Dec 11 sweep confirms nothing stranded.

## Risks
- **HIGH**: missing or duplicate delivery. Compare pre- and post-change schedules, verify the intended recipients actually receive the expected output, and retain the existing prompts for recovery.
- **HIGH**: custom Actions do not migrate automatically. Test the replacement integration separately. A GitHub task is an asynchronous fallback. Claim only the operations actually exercised and acknowledged.
- **MEDIUM**: GPT-only knowledge uploads or chats not in this repo → Nick's 2-minute rescue check (Step 2) before Dec 11.
