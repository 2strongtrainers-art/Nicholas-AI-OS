# Chief of Staff — Custom GPT Retirement Migration (Dec 11, 2026)

**Deadline: Fri Dec 11, 2026** (OpenAI retires Custom GPTs). **Target: migration complete Dec 10.** Owner: Nick (paste/tap steps only). Prepared by Phil, Dec 8, 2026.

## What moves
- Chief of Staff workflows (briefing, weekly review, Advisor/Council, Producer, revenue pilot, skill editor) → a ChatGPT **Project** ("Chief of Staff — TriValley") with paste-ready instructions + 13 attached knowledge files from this repo.
- ChatGPT scheduled tasks → recreated inside the Project (daily briefing, weekly review, monthly Advisor, Sunday panel input).
- The "NK" Switchboard GPT's custom **Action** (`/hermes`, `/tool` routing) cannot move to Projects. Replacement: Chief files swarm task files; Phil executes Hermes/tool work and returns cited results in `swarm/results/`. The switchboard Worker and its `/openapi.json` stay live unchanged.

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
1. Nick: rescue check on old GPT knowledge (before Dec 11) → create Project → paste instructions → attach files → verify GitHub connector reads `swarm/PANEL_STATE.md` → recreate 4 scheduled tasks → run `swarm/tasks/2026-12-08-chief-revival-and-panel-kickoff.md`.
2. Phil: verify panel input filed, first briefing fires, PANEL_STATE/STATUS/DECISIONS updated; Dec 11 sweep confirms nothing stranded.

## Risks
- **HIGH**: scheduled tasks not recreated → Chief stays silent (already silent since Dec 3). Mitigated by paste-ready prompts + verification.
- **HIGH**: Action loss → mitigated by the swarm-task replacement path (one extra hop, no capability lost).
- **MEDIUM**: GPT-only knowledge uploads or chats not in this repo → Nick's 2-minute rescue check (Step 2) before Dec 11.
