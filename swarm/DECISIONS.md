# Panel Decisions Log

Dated record of decisions the panel operates under. Newest first. A decision is binding until Nick replaces it; replacements are appended, never edited in place.

## 2026-12-08 — AI panel system adopted
Nick approved building the panel system: one shared state (`PANEL_STATE.md`), weekly Sunday panel review, disagreement and staleness rules per `PANEL.md`. Trigger: the Chief's five-day silence (2026-12-03 → 12-08) went unflagged, and the three systems had drifted out of sync.

## 2026-12-07 — Morning direction card
Nick: "not having direction eats my time up." Daily 7:00 AM PT card: one highest-impact action from the $100K path (clients → content → money admin) with the exact next move attached, max 3 batched taps, one automatic line, fixed points; Sundays add the week's 3 outcomes. Success measures: direction clarity, automation coverage, dollars toward $100K (hours saved secondary). When Nick asks "what do I do now," the answer is the card's one action.

## 2026-12-06 — Inbound over chasing (client acquisition)
Nick declined distant in-person leads needing several sessions/week and asked for inbound requests over paying Bark credits to chase. Lead work defaults to inbound setup; Bark replies remain Nick-pasted.

## 2026-12-04 — Hermes: VM runner is the single live runner
Nick: "My Mac runner is stopped — switch Hermes on." The VM runner polls the switchboard queue every 2 minutes and is the only live runner; no Mac-side runner may be started (it would race the queue). Scoped Muse access (`MUSE_HERMES_KEY`, submit/read only) was built and deployed the same day; the key itself still returns 401 pending a Cloudflare-side check.

## 2026-12-01 — AI With Nick operating model and $125/hr offer
Phil runs AI With Nick operations end-to-end (content, funnel, DM prep, tracking); Nick approves (taps), films, and takes setup calls. Offer: $125/hr done-for-you AI setup, DM SETUP qualifier, no income promises. Targets: 1,000 followers + 5 booked setup calls by 2027-01-30.

## 2026-12-01 — Swarm protocol
ChatGPT writes task specs to `swarm/tasks/`; Phil executes; results land in `swarm/results/`; `swarm/STATUS.md` is the execution truth. No result file = not executed. (PR #217.)
