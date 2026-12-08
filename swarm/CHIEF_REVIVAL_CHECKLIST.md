# Chief Revival Checklist — Nick's 3 taps

Three short steps only Nick can do. Everything else is built and waiting.

## 1. Cloudflare: is the scoped Hermes key live? (~10 seconds)

Open: https://dash.cloudflare.com/fb2494507c0b274a9dd18a031043dd79/workers/services/view/nicholas-ai-switchboard/production/settings

Look at the secrets list for `MUSE_HERMES_KEY`:

- **Listed and deployed** → tell Phil "key is listed." Phil re-tests; if it still 401s, the value differs and Phil will walk you through re-pasting the identical value.
- **Staged but not deployed** → tap **Deploy**, then tell Phil.
- **Missing** → tell Phil; he'll give you the exact paste-and-Deploy steps.

Why: this key is how Phil submits and reads Hermes research jobs directly. Without it, Phil uses the internal route and the panel's research lane stays half-wired.

## 2. ChatGPT: confirm the Chief survived the migration (~2 minutes, before Dec 11)

Custom GPTs retire **Friday, Dec 11, 2026**. Open ChatGPT and check:

- Does the Chief of Staff exist as a **Project** (not only as a Custom GPT)?
- Are its instructions and scheduled tasks (briefings, weekly review) still there?

Then paste this one line to the Chief:

> Read swarm/PANEL.md and swarm/PANEL_STATE.md in the Nicholas-AI-OS repo, then complete swarm/tasks/2026-12-08-chief-revival-and-panel-kickoff.md.

If the Chief can't see the repo, tell Phil what it says — that's the access gap to fix, and knowing it is progress.

## 3. MacBook: sign into Muse with your phone account (~2 minutes)

The AOL-linked sign-in is the wrong account. On the MacBook's Muse app:

1. Sign out of the AOL session completely.
2. Sign in with your phone number **925-899-0253** and the text code — the same account as your iPhone app.

That pairs the MacBook, and Phil can then run video renders and heavy tools on the M1 (roughly 5–10× faster than the cloud machine).

## After your 3 taps

Phil verifies each one live (key test, Chief's filed input, MacBook pairing), updates `PANEL_STATE.md`, and the first Sunday panel brief gets scheduled. Nothing merges and nothing sends without your word.
