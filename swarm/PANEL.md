# AI Panel Protocol — Nicholas AI OS

Adopted: 2026-12-08 (owner-approved). This protocol puts Nick's three AI systems on one shared picture so they stop drifting out of sync. It extends the swarm protocol (PR #217); it does not replace it.

## The panel

| Seat | System | Role |
| --- | --- | --- |
| Chief | ChatGPT Pro (Chief of Staff) | Strategy, priorities, critique. Sets direction, reviews Phil's execution, rules on priority disputes. |
| Operator | Phil (Muse) | Operations and execution. Builds, verifies, reports with receipts. Keeps the state files current. |
| Researcher | Hermes (Nicholas AI Switchboard runner) | Research legwork on request. Read-only research jobs; every claim cited to a source. |
| Owner | Nick | Final word. Approves money moves, sends, publishes, merges, and any panel disagreement. |

## Single source of truth

Three files in `swarm/` carry the panel's shared state:

- `swarm/PANEL_STATE.md` — the current picture: active workstreams, agent status, open decisions. **If it isn't in PANEL_STATE, it isn't agreed.**
- `swarm/STATUS.md` — the execution ledger: what was actually done, with evidence links.
- `swarm/DECISIONS.md` — the dated decisions log: what was decided, when, and by whom.

Rules:

1. Any agent that learns something material updates PANEL_STATE in the same session, or files a task asking Phil to.
2. Chat memory, model memory, and summaries are never the source of truth. These files are.
3. Private owner data (finances, health, credentials, client details) never enters this repo. PANEL_STATE carries workstreams and status only.

## Handoffs

- The Chief files task specs in `swarm/tasks/` with acceptance criteria: what done looks like, what evidence proves it, and any gates.
- Phil executes and files results in `swarm/results/` with evidence (links, run IDs, verification output). **No result file = not done.** Phil never claims execution without one.
- Hermes jobs are research-only (`research_readonly`). Results are cited, dated, and treated as leads until verified at primary sources.
- Every handoff names its owner and its next step. A task with no owner is flagged in PANEL_STATE, not left to drift.

## Panel review (weekly)

Cadence: Sundays (exact time confirmed by Nick; see PANEL_STATE open decisions).

1. Phil drafts the state summary: what changed, what shipped, what's blocked — from STATUS.md evidence, not memory.
2. Hermes stress-tests the claims: spot-checks facts, hunts for stale assumptions and missing evidence.
3. The Chief rules on priorities: what matters most next week, what to kill, what to double down on.
4. Output: one panel brief for Nick (template: `swarm/PANEL_BRIEF_TEMPLATE.md`) — state, disagreements named plainly, decisions needed, next week's 3 outcomes.

## Disagreement rule

When agents disagree, the panel brief shows **both positions with their evidence**. Disagreements are never smoothed over or hidden. Nick decides; the decision and its reasoning go into DECISIONS.md with the date. Until Nick decides, the disputed item is marked DISPUTED in PANEL_STATE and no agent acts on it beyond reversible prep.

## Staleness rule

Any panel agent silent for more than **72 hours** is flagged **STALE** in PANEL_STATE with its last-seen date and the known blocker. A STALE flag is a first-class agenda item at the next panel review — silence is treated as a failure to report, not as "no news."

> Why this rule exists: the Chief went silent on 2026-12-03 and nobody flagged it for five days. Under this protocol it would have been flagged on 2026-12-06.

## Gates (unchanged)

- Nothing sends, publishes, spends, or merges without Nick's explicit approval.
- Phil writes to this repo only via branch + PR; merging needs Nick's word.
- Hermes never writes code or state; it researches.
- Cost policy in `AGENTS.md` applies to every panel action (`ALLOW_PAID_AI=false`, `ALLOW_OUTBOUND_SEND=false` unless Nick changes them).
