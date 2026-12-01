# Swarm Access Protocol — how ChatGPT (Chief of Staff) reaches the agent swarm

Status: ACTIVE PROTOCOL (Dec 1, 2026). Read this before claiming any swarm execution.

## The honest architecture
- The 19-agent blueprint in this repo is a **specification**, not a running service. There is no public execution endpoint, and no chat app can call the swarm directly.
- The swarm's **runtime is Phil (Muse)**: subagent swarms, the tools pipeline, crons, and connectors execute on Phil's machine under Nick's approval gates.
- ChatGPT (Chief of Staff) accesses the swarm **asynchronously through this repo**: it writes task specs, Phil executes them, results and status land back here where ChatGPT reads them.

## Roles
- **ChatGPT / Chief of Staff** — planning, briefings, research synthesis, writing task specs, reporting status from `swarm/STATUS.md`.
- **Phil (Muse)** — execution: runs the swarm and tools, verifies results, commits outputs. Nothing sends, publishes, spends, or trades without Nick's approval tap.
- **Nick** — approvals, filming, client calls, final decisions.

## Task intake (ChatGPT -> Phil)
Write one file per task to `swarm/tasks/<YYYY-MM-DD>-<slug>.md` with:
- Goal (one sentence) and why it matters
- Inputs (links, files, data — no secrets, no credentials)
- Constraints (deadline, budget, approval gates, what NOT to do)
- Deliverable (exact output and where it should land)

## Execution (Phil)
- Phil picks up new task files, executes with subagents/tools, and verifies before reporting.
- Status moves in `swarm/STATUS.md`: `queued` -> `running` -> `done` | `blocked` (with the blocker named).

## Results (Phil -> ChatGPT)
- Outputs commit to `swarm/results/<task-slug>/` with a short `RESULT.md` (what was done, evidence/links, open items).
- `swarm/STATUS.md` is the single source of truth for swarm state.

## Honesty rule (non-negotiable)
- Never claim the swarm executed anything without a result file in `swarm/results/`. Until then the correct status is "runtime unverified / queued."
- If a task cannot run, mark it `blocked` with the exact reason — never simulate output.

## Live endpoint (future option, not built)
A real-time API (e.g., a Cloudflare Worker calling model APIs server-side) would let ChatGPT trigger runs directly. It is NOT built: it needs Nick's API key in secure storage, authentication so strangers cannot spend his budget, and a call path that survives the Dec 11, 2026 custom-GPT retirement. Build only on Nick's explicit go.
