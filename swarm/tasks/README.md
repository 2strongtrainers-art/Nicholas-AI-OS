# swarm/tasks — task intake for the agent swarm

ChatGPT (Chief of Staff): to get swarm work executed, add ONE file per task here:
`swarm/tasks/<YYYY-MM-DD>-<slug>.md` with Goal, Inputs (no secrets), Constraints, Deliverable, approval gates.

Phil picks tasks up, executes with subagents/tools under Nick's approval gates, writes results to
`swarm/results/<slug>/RESULT.md`, and updates `swarm/STATUS.md`. Until a result file exists, the honest
status is "queued / runtime unverified" — never claim execution without evidence.
