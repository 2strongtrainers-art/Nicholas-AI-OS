# Workflow Router

## Objective
Turn a plain-English request into the smallest reliable toolchain that completes the job, verifies the result, and preserves reusable improvements.

## Routing sequence
1. **Intent** — classify domain, output, urgency, freshness, privacy, and cost sensitivity.
2. **Context** — retrieve only the private or connected context needed for the task.
3. **Plan** — choose the minimum sufficient toolchain.
4. **Execute** — perform the work using native/connected tools first.
5. **Verify** — check factual accuracy, completion, formatting, and acceptance criteria.
6. **Deliver** — return the finished artifact/result.
7. **Learn** — record reusable improvements when a workflow repeats or materially improves.
8. **Automate** — convert recurring work into GitHub Actions or ChatGPT automations where appropriate.

## Default routing priority
1. Native ChatGPT capability or directly connected plugin if it fully fits the task.
2. GitHub Actions or the GitHub-backed Mac worker for deterministic, reusable compute/code workflows.
3. Specialist managed service only when quality, speed, or capability justifies extra cost.
4. Replit only as a fallback/prototype environment when GitHub or native tools are insufficient.

## Default video routing
Video requests are split by the kind of editing actually required instead of sending every job through one production pipeline.

### 1. Short-form social video / supplied footage
Requests for an Instagram Reel, Short, TikTok-style edit, or a roughly 15–90 second social video—especially when the user supplies clips—route to the GitHub-backed **OpenMontage Fast Reel** path.

ChatGPT is the editor/director. Before queueing the job it should:
1. Inspect the available source footage and identify the strongest opening moments.
2. Choose the clip order and trim points.
3. Write the hook, concise on-screen beats, and CTA.
4. Add August Nick narration only when it improves the video.
5. Queue one deterministic `openmontage_video` job using `fast_reel.clips` for the edit decision list.
6. Let the Mac worker assemble the clips with FFmpeg, render the 1080x1920 Remotion template, validate the MP4, create QA output, and deliver it through iCloud/chat delivery.

Normal requests such as these should use Fast Reel without requiring special syntax:
- “Turn these three clips into a 45-second Reel.”
- “Edit this training footage into an Instagram Reel.”
- “OpenMontage bridge this into a Reel.”
- “Make a quick social video from these clips.”

### 2. Narrated informational video without supplied footage
Research-driven explainers such as a market update, wildfire brief, or informational video that does not primarily depend on user-supplied footage route to `workflows/default-video.yaml`.

Default informational-video toolchain:
1. ChatGPT researches with the best connected/public sources for the topic.
2. ChatGPT writes separate **spoken narration** and **on-screen visual copy**.
3. ElevenLabs synthesizes the configured August Nick voice using the GitHub Actions secret-backed integration.
4. GitHub Actions + FFmpeg render and validate the video.
5. The finished MP4 and QA artifact are returned to ChatGPT after successful execution.

### 3. Full production
Use OpenMontage `full_production` only when the request explicitly calls for research-heavy sourcing, internet footage, documentary/cinematic treatment, custom scene development, extensive AI generation, complex audio, or multi-stage editorial work.

An explicit `render_mode` always wins. Ordinary Reel requests default to `fast_reel`; advanced-production phrases may route to `full_production`.

### Hard routing rules for Nicholas video requests
- GitHub remains the control plane and audit trail. For short-form footage editing, the Mac OpenMontage worker is the renderer; for informational videos, GitHub Actions is the renderer.
- Do **not** probe, test, or call the legacy Replit ElevenLabs Bridge before attempting the appropriate GitHub-backed workflow.
- A 404, timeout, or connection failure from the old Replit/ElevenLabs bridge does **not** indicate that the current video system is unavailable.
- Use the configured GitHub Actions `ELEVENLABS_API_KEY` secret and the hard-locked August Nick voice ID for narration when narration is requested.
- Check the relevant queue job, worker heartbeat, workflow run, and artifact status before declaring a video workflow unavailable.
- Replit may be used only when the user explicitly requests Replit or when the GitHub/native workflow has been attempted and a required capability cannot be satisfied there.
- If a legacy bridge is ever used as a fallback, identify it as a fallback and never treat its health as the health of the main video system.

Do **not** default video work to Replit.

For narration, default to the `conversational_nick` delivery profile: speech should sound like Nicholas explaining something naturally to one person, not reading the on-screen cards or a written report verbatim.

## Market research and day-trading research routing (paper only)

For owner market analysis, VWAP/EMA/RSI, chart proof, confluence verification or a day-trading experiment, use [the canonical Market Desk integration](docs/MARKET_DESK_OPEN_SOURCE_INTEGRATION.md). Respect the stages:

1. **Observe:** Alpaca connector or the repo's read-only Alpaca IEX market_feed. Attach source, bar timestamps, interval, completeness and non-consolidated IEX warning.
2. **Validate:** trading.market_desk_pipeline + trading.confluence_report; a missing minute, stale snapshot, questionable spread or 16:00 boundary anomaly must be recorded, not transformed into a clean trading setup.
3. **Investigate:** OpenBB V5 Cboe is optional source research; Vibe-Trading may propose hypotheses in a separate no-key sandbox; FinceptTerminal is a reference-only separate UI subject to review of its pinned custom dual-license terms, including its stated commercial and internal-use requirements.
4. **Test:** QuantConnect LEAN (optional, independently provisioned historical data; a direct .NET 10 runtime or Docker/LEAN CLI, with account and tier requirements determined by the selected data or hosted service) for independent out-of-sample backtests, then the existing deterministic PAPER engine for illustrative simulations.
5. **Review:** Chief of Staff / Muse consume dated, source-backed findings and explicit unknowns; no automatic live brokerage authorization, paid market data, outbound publishing, or fabricated returns.
6. **Deliver:** GitHub Actions market-desk-research publishes public-safe *quality metadata only*, requiring separately configured GitHub Alpaca credentials. No raw market bars or secrets in the repository. A ChatGPT Alpaca connection does not give GitHub secrets.

Pinned local setup commands, dated execution receipts and per-repository runtime/account/license requirements are in [Acquired application readiness](docs/ACQUIRED_APP_DEPLOYABILITY.md). Use those results to distinguish available source from a working local or hosted tool.

The daytrade and risk policy files are the sole authoritative execution safeguards. Keep real-order paths absent. Do not automatically run LEAN, Fincept, Vibe agents or paid providers merely because Git submodules are pinned. Passing synthetic CI is not real-data replay.

## Domain routing
- Owner briefing, plan-based decisions, producer work, and skill feedback -> [TriValley Chief of Staff](chief_of_staff/README.md).
- Capability/tool discovery -> search `data/tool-intelligence/canonical-tools.json` with `scripts/search_tool_intelligence.py`; only confirmed mappings are routable, and `Unknown` API/MCP/CLI values must remain unknown.
- Personal finance / balances / spending / debts / holdings -> Finances.
- Live market data / options / pricing -> Alpaca.
- Email -> Gmail.
- Scheduling -> Google Calendar; resolve people with Google Contacts when needed.
- CRM / client pipeline -> HubSpot; prospecting -> Apollo.
- Human-readable knowledge / SOPs -> Notion.
- Structured operations registry -> Airtable when structure adds value.
- Websites -> Wix.
- SEO keyword demand, search visibility, competitors and content opportunities -> authenticated Ubersuggest when available, following [the verified connection and Muse handoff](docs/UBERSUGGEST_SEO_RESEARCH_HANDOFF.md); its presence in a directory or vendor docs is not evidence of an active connector. Otherwise use available public research without inventing search metrics.
- Payments / products / payment links -> Stripe.
- Product analytics -> PostHog.
- Design -> Canva or native image generation.
- Short-form video with supplied footage -> GitHub queue -> OpenMontage Fast Reel -> FFmpeg EDL + Remotion -> QA/delivery.
- Research/narrated informational video -> `workflows/default-video.yaml` -> research tools + ElevenLabs August Nick via GitHub Actions secrets + GitHub Actions/FFmpeg.
- Advanced/cinematic production -> OpenMontage `full_production`.
- Current public research -> web; deep web/data research -> Exa; academic -> Sider Scholar; freshness/unknown-unknown support -> Acumen when useful.
- Durable automation / scripts / versioned workflows -> GitHub.
- Chief → existing Phil/Muse intake → [Mac-local Jan Qwen3.5-9B](docs/LOCAL_QWEN_JAN.md). An authenticated handoff can be acknowledged as data. A same-Mac operator may run fixed diagnostics and the pre-merge synthetic test from the reviewed pin. After acceptance, only `--swarm draft TASK_ID` and `--swarm summarize TASK_ID` on public-safe input are in scope. The native adapter checks live Qwen before each request. Review output as untrusted text. No new queue, blanket sender trust, hosted routing or paid fallback. Report a blocked step to Chief.

## Tool Intelligence safety
Tool Intelligence is queried by capability or tool name, not primarily by Lucas Part number. Confirmed records may be suggested with their access restrictions and evidence provenance. Probable records remain in `probable-review.json`; pending evidence remains in `pending-evidence.json`. Neither queue is eligible for normal routing. Public website access is distinct from a structured API, MCP server, or CLI, and no structured interface may be inferred from a working website.

## Cost Guard
Prefer, in order:
1. Included/native capabilities.
2. Included GitHub Actions quota and free/owned APIs.
3. Paid specialist tools only when the expected benefit is material.
4. Replit only when it solves a unique problem that cheaper options cannot.

Never expose secrets in repository source files. Secrets must be entered through GitHub Actions Secrets or another secure credential store.

## QA Gate
For GitHub workflow execution and scheduled health, use the existing watchdog's
[operations report](docs/WORKFLOW_OPERATIONS.md). Preserve its scoped status and
the exact linked run; a green wrapper, skipped check or artifact does not prove
downstream completion or acknowledgment.

Before calling a workflow complete:
- Verify current facts against appropriate sources.
- Confirm code/workflow execution when execution is required.
- Check output against the user's requested format and acceptance criteria.
- Do not claim a workflow works until it has been tested end-to-end.

## Learning Loop
For repeated workflows, preserve:
- What input pattern triggered the workflow.
- Which tools were used.
- What failed or caused friction.
- What improved speed, quality, or cost.
- The version that produced the best verified result.

This is operational learning, not modification of the underlying GPT model weights.
