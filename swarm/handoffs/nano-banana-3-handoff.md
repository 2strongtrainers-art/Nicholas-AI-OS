# Nano Banana 3 — Image Production Handoff for the Chief of Staff

**From:** Phil (Muse, Operator seat) · **To:** ChatGPT Chief of Staff (Chief seat) · **Owner:** Nick Kaplan
**Date:** 2026-12-08 · **Panel protocol:** `swarm/PANEL.md` · **Status:** wiring complete; execution pending OpenRouter credits (see §8)

This document lets the Chief produce image work **identical to Phil's** with Nano Banana 3. Follow it verbatim: same model, same API contract, same prompt rules, same brand standards, same QA gate. The Chief designs and specs; Phil executes; Nick approves spend and publishes.

---

## 1. What Nano Banana 3 is

- **Model:** Google DeepMind's image generation/editing model, released 2026-12-08. OpenRouter model ID: `google/gemini-nano-banana-3`.
- **Strengths (why we use it):**
  - **Exact text rendering** — best-in-class lettering in images (8/10 test posters letter-perfect).
  - **Spot editing** — tap-to-isolate edits, object cutouts, transparent PNGs, editable layers.
  - **Exact HEX brand colors** — specify `#C9A227` and it holds.
  - **Likeness consistency** across edits of a real photo.
  - **Up to 8K output**; ~7.6s median per 1K image.
- **When to use Nano Banana 3:** anything that ships — carousel slides with text, brand-color work, likeness-critical photo edits, reel covers, video title cards, comparison charts.
- **When to use free image tools instead:** quick drafts, throwaway visuals, mood exploration. Free tools garble text and drift on brand color; never ship their output for text-heavy or likeness work.

## 2. The exact API contract (Phil's execution spec)

Phil executes every generation through this contract. The Chief's task specs must match it exactly.

```
POST https://openrouter.ai/api/v1/chat/completions
Content-Type: application/json
Authorization: Bearer <key — Phil's secure storage only, see credential rule>

{
  "model": "google/gemini-nano-banana-3",
  "modalities": ["image", "text"],
  "image_config": { "image_size": "1K | 2K | 4K | 8K", "aspect_ratio": "4:5" },
  "messages": [ { "role": "user", "content": "<PROMPT>" } ]
}
```

- **Response:** image at `choices[0].message.images[].image_url.url` (base64 data URI); Phil decodes and saves the file. Usage/cost returned in `usage`.
- **Phil's command (for reference):** `openrouter.py image "<prompt>" --out PATH [--size 1K|2K|4K|8K] [--aspect 4:5]`
- **Aspect ratios by surface:** `4:5` carousel slides · `9:16` reel covers / stories · `16:9` video title cards · `1:1` square posts.
- **Credential rule (absolute):** the OpenRouter key lives in Phil's secure storage and is injected by surrogate exchange. The Chief never receives, requests, prints, or stores any API key. The Chief files task specs; Phil executes. ChatGPT Projects cannot run custom Actions, so there is no direct-call path — the panel pattern in §3 is the only route.

## 3. Panel execution pattern (how the Chief gets images made)

1. **Chief writes an image task file** in `swarm/tasks/` using this template:

```markdown
# Image task: <short title>
- Filed by: Chief · Date: YYYY-MM-DD
- Purpose: <where this image ships — e.g. "TriValley.fit carousel #10, slide 3 of 7">
- Model: google/gemini-nano-banana-3
- Size: 2K · Aspect: 4:5
- Reference image (edits only): <path, e.g. ~/workspace/instagram/references/ref-3.jpg — or "none, generation">
- Prompt (verbatim, final):
  "<exact prompt text>"
- Cost estimate: $<amount> (per §4) — Nick approval: <pending | approved YYYY-MM-DD>
- Acceptance criteria:
  - [ ] Text letter-perfect: "<exact strings>"
  - [ ] Brand gold #C9A227 on black; off-white type
  - [ ] Likeness = Nick (edits only); no slimming/retouching
  - [ ] Readable at 360px phone width
  - [ ] Claims verified (ledger ref: <...>)
- Output path: ~/workspace/<project>/<filename>.png
```

2. **Nick approves the spend** (cost stated first — §4). No approval, no execution.
3. **Phil executes** via §2 and files a result in `swarm/results/`: image path, actual cost from `usage`, and the QA checklist (§7) with pass/fail per item. **No result file = not done.**
4. **Chief reviews** the image against the acceptance criteria. Pass → ready for Nick's publish tap. Fail → Chief files a revision task naming the exact defect (e.g. "gold drifted orange; re-run with HEX restated"), Phil re-runs. Each re-run is a new paid call — restate cost.

## 4. Pricing and the paid-model rule

| Size | Cost per image |
| --- | --- |
| 1K | $0.0336 |
| 2K | $0.0504 |
| 4K | $0.113 |
| 8K | $0.3402 |

Plus ~$0.003 text-token cost per call. Reference batch: **8-slide carousel at 2K ≈ $0.40**.

**Nick's paid-model rule:** state the cost and get Nick's explicit approval **before** any batch. Single approved images may proceed under an approved batch. Log actual spend in the result file. Default size: **2K** for shipped work, 1K for drafts, 4K only when print/zoom demands it.

## 5. Nick's visual rules (verbatim standards — never relax)

**Nick Style 3 / Chief of Staff premium standard v1.0 (carousels):**
- Black background, warm gold **#C9A227**, off-white typography.
- Dramatic athletic photography; restrained Celtic Trinity knot watermark; Nick's Trinity knot TriValley.fit logo on carousels.
- 6–8 slides, **ONE takeaway per slide**, mobile-first, readable at ~360×450.
- Claim ledger + accuracy gate **before** generation; 9/10 design bar; entertaining, not lecture; persuasive, positive-connotation copy.
- Text carousels: giant gold numbers/keywords + a relevant photo background per slide.
- Comparison format: gold `COMPARISON` header, spec table, `TRIVALLEY.FIT PICK` badges.

**Workout cards:** match the '38 STRONG' card format verbatim — black + gold, same layout, motto **WE RISE BY LIFTING OTHERS**. Exercise demonstrations use Nick's actual photo, never caricatures or AI illustrations of movements.

**Likeness rules (absolute):**
- Always **edit Nick's actual photos** (authorized refs: `~/workspace/instagram/references/` ref-1..8; profile reference `~/workspace/profile-images/user-profile-reference.jpg`).
- **Never generate a fake Nick.** If it doesn't look like him, it doesn't ship (bone-carousel lesson, 2026-11-13).
- **Never slim or retouch.** Face polish = lighting and skin tone only, no reshaping.
- Educational posts use his own photos, not generic illustrations.

**Boundaries:**
- **HYROX:** never invent coaching credentials, race participation, or affiliation; never imply Nick or TriValley.fit is officially affiliated with HYROX.
- **AI label:** avatar/AI-generated content carries the AI-generated label (and spoken disclosure on avatar reels). Real-performance and graphics posts do not.
- Nothing publishes without Nick's tap. Phil publishes on approval; the Chief never publishes directly.

## 6. Prompt templates (verbatim — fill in the blanks)

**Prompt-writing rules (apply to every prompt):**
1. Quote every text string exactly, e.g. `text reading exactly: WE RISE BY LIFTING OTHERS`.
2. Specify HEX colors (`warm gold #C9A227`), never just "gold".
3. End with `no other text` whenever text appears — prevents stray lettering.
4. One focal element per image; describe layout top-to-bottom.
5. State style anchors: `pure black background`, `clean, premium, minimal, high contrast`.
6. Match aspect to surface (§2). For edits, name what must NOT change (`keep the face, body, and clothing exactly as in the reference photo`).

**Worked example — Phil's smoke-test prompt (verbatim):**
> Professional fitness poster on a pure black background. A dramatic gold Trinity Celtic knot emblem centered at top. Below it, large bold off-white text reading exactly: WE RISE BY LIFTING OTHERS. Below that, smaller warm gold text reading exactly: TRIVALLEY.FIT. Clean, premium, minimal, high contrast, no other text.
> (Size 1K, aspect 4:5 — chosen to prove exact text rendering + brand gold.)

**(a) Carousel slide (4:5, 2K):**
> Instagram carousel slide on a pure black background. [Photo element: dramatic athletic photo of <subject>, dark moody lighting, occupying the lower half / full-bleed background with dark gradient]. At top, a giant warm gold #C9A227 number reading exactly: <NUMBER>. Below it, bold off-white headline text reading exactly: <HEADLINE>. Below that, smaller off-white body text reading exactly: <ONE TAKEAWAY, max 12 words>. Small restrained Celtic Trinity knot watermark in the bottom corner. Clean, premium, minimal, high contrast, readable on a phone, no other text.

**(b) Text poster / quote card (4:5 or 1:1, 2K):**
> Professional poster on a pure black background. A dramatic gold #C9A227 Trinity Celtic knot emblem centered at top. Below it, large bold off-white text reading exactly: <MAIN LINE>. Below that, smaller warm gold #C9A227 text reading exactly: <SUBLINE>. Clean, premium, minimal, high contrast, no other text.

**(c) Likeness photo edit — background swap / cutout (match source aspect, 2K):**
> Edit the reference photo: keep the man's face, body, clothing, and pose exactly as in the reference photo — do not slim, reshape, or retouch. Replace only the background with <new background: pure black studio backdrop with dramatic warm gold #C9A227 rim light>. Natural skin tones, realistic lighting matched to the subject, photorealistic. No text.

**(d) Video title card / reel cover (16:9 or 9:16, 2K):**
> Bold video title card on a pure black background. [Focal element: <one dramatic visual>]. Large bold off-white text reading exactly: <TITLE, max 6 words>. Below it, smaller warm gold #C9A227 text reading exactly: <SUBTITLE / TRIVALLEY.FIT>. Small Trinity Celtic knot emblem in the top corner. Cinematic, premium, high contrast, readable as a thumbnail, no other text.

**(e) Comparison chart slide (4:5, 2K):**
> Comparison chart slide on a pure black background. At top, a gold #C9A227 header band with black text reading exactly: COMPARISON. Below, a clean two-column spec table with off-white text: left column header reading exactly: <OPTION A>, right column header reading exactly: <OPTION B>. Rows reading exactly: <ROW 1> | <ROW 2> | <ROW 3>. A gold #C9A227 badge reading exactly: TRIVALLEY.FIT PICK on the <winning> column. Clean, premium, minimal, high contrast, readable on a phone, no other text.

## 7. QA checklist (every image, before it ships)

- [ ] **Text letter-perfect** — every string matches the spec character-for-character; no stray text.
- [ ] **Brand exact** — gold is #C9A227 (not orange/yellow drift), black background, off-white type.
- [ ] **Likeness = Nick** — edits only: face/body unchanged, no slimming, no retouching beyond lighting/skin tone.
- [ ] **Phone-readable** — legible at 360px width; one takeaway per slide.
- [ ] **Claims verified** — every number/claim checked against the claim ledger before generation; no invented credentials or HYROX affiliation.
- [ ] **Cost logged** — actual spend from `usage` recorded in the result file; batch total vs approved estimate noted.
- [ ] **AI label** — applied where required (avatar/AI-generated content).

Any fail = revision task (§3 step 4), never a silent ship.

## 8. Status (2026-12-08)

- Phil's wiring is complete: `image` subcommand live in the OpenRouter helper, contract per §2, smoke-test prompt ready (§6).
- **Execution is pending OpenRouter credits.** The account is free-tier with $0 purchased credits (key limit ≠ balance); Nick is adding ~$10. Until credits land, the Chief may draft prompts and file task specs, but no generation runs. Phil will confirm in `swarm/PANEL_STATE.md` when the smoke test passes.
- Direct-Google route (Gemini API Batch at −50%) exists as a later option; OpenRouter parity pricing is the standing route.

---

*Panel reminder: this handoff extends `swarm/PANEL.md`. If anything here conflicts with PANEL_STATE or a dated DECISIONS.md entry, the state files win — flag the conflict in the next panel brief.*
