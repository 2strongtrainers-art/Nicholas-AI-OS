# Muscle heatmap — additive private coaching candidate

**Draft only, not deployed.** This is a narrowly scoped change on the existing
private coaching branch (PR #191), not a replacement for the current public FIT
guest app or website. No real clients, production records, provider billing,
account settings, release controls or public routes were changed.

## Existing stack and deliberate differences from the brief

The verified source of the authenticated coaching client/coach portals is
`apps/trivalley-coaching-m2`, existing Wix member OAuth and a private Supabase
Postgres/Edge store (see PR #191). The free guest FIT app is the existing
OpenGym-derived React build on Wix Headless, most recently updated separately.
No Cloudflare Pages/D1 Hub source was found in the connected repositories.
Do not fork or redeploy that guest app, change its artwork, or invent a D1
migration. The user explicitly asked to follow the existing stack on conflicts.
The draft PR targets `feat/trivalley-m2-coaching-20261117` instead of main.

This change adds a Nick Style 3 black/gold panel to the existing client
logging card and an additive coach view inside Needs Attention, leaving existing
navigation, workouts, check-ins, exports, release gates and other styling intact.
The selected assigned program is called today's selected workout: the M2 source
has assignments but no authoritative day-by-day calendar. No fabricated schedule.
Set pills mark and undo instantly **before saving**; saved workouts continue
to use the existing idempotent offline queue and immutable record contract.
They are not silently edited or deleted. Start another session explicitly.
Only real positive-repetition sets contribute to the score.

## Data and algorithm

The deterministic catalogue has 1,324 distinct IDs matching the existing FIT
artifact ledger and source pinned to OpenGym commit
`678bf5bf10446e8997a77d43e89c9b2721d8d0fc`. The generator uses only existing
catalogue identifiers, factual names and derived muscle categories; no
instructions, images, GIFs or third-party body art are redistributed. Preserve
the [existing upstream notice](https://github.com/alexpcosta/opengym/blob/678bf5bf10446e8997a77d43e89c9b2721d8d0fc/NOTICE.md)
and dataset acknowledgement. Derived classifications are estimates for general
training exposure, not a biomechanics or medical validation. 85 non-strength
and 15 outside-map entries intentionally accrue no strength heat; 91 ambiguous
entries are marked review-required, and all entries can be corrected by the owner.
No hip-adductor, hip-abductor, neck or cardio muscle is fabricated to fit the
specified 17-region model.

Primary set weight 1.0, secondary 0.4; one set cannot credit the same muscle
twice. Rolling seven **Pacific calendar days**, weights 1, .85, .72, .61, .52,
.44, .38; normalized heat = min(1, decay-weighted sets / target), default
14 weighted sets, owner-editable integer 1–100. Unweighted age-adjusted display
is avoided: the details show weight-adjusted raw sets/target and last trained
date; colours reflect decayed weighted sets. Zero-rep, future, duplicate session,
unknown or non-strength entries do not increase muscle heat. A bright region
means its configured exposure target was met, not recovered or medically safe.
Do not imply that every muscle needs exactly 14 sets or that a skipped muscle is
an injury risk. Swap alternatives must share a primary muscle and belong to the
existing coach-approved exercise catalogue; this does not claim exact movement
equivalence. The real coaching seed currently permits 16 IDs, while the map
covers the full public library. Unknown alternatives remain unavailable; no
new program-assignment rights silently introduced.

Daily score: **60% workout completion + 10% each water, protein, sleep,
steps, each capped at 100% of the personal goal.** A missing goal/actual or no
selected program leaves the score unset. Habit cards accept real entered
totals/goals, not health measurements inferred from other accounts. Optional
habits did not exist in this private M2 schema: explicit, separate opt-in
is required before saving them to the existing protected snapshot, which
includes them in client export, owner-encrypted backup and deletion processing.
Coach heatmap does not return habit values. Logging remains subject to the
existing release/sync gate. UI drafts are local before saving; queued workouts
are deduplicated by session ID against acknowledged records.

## Schema and routes

Postgres already uses serializable, tenant-scoped JSONB snapshots + audit and
recovery records. Additive optional fields `heatmapConfig` (targets + per-ID
primary/secondary mappings) and `habitEntries` (org + authenticated member +
Pacific date, values, explicit consent version) default to empty when decoding
legacy snapshots. No structural SQL migration is required or executed. Encode,
validate, backup, restore validation, synthetic SQLite fixture and erasure
updated together. No new public table, grant, service or credential. Old data
must not be overwritten, and all existing release approvals stay intact.
The next code release must review updated optional-habit consent copy and
backup/delete acceptance before any real-client use.

- GET /v1/me/heatmap: own authenticated aggregate, minimal recent session set
  IDs for queue reconciliation, current settings, permitted exercise IDs and own
  optional daily habits.
- POST /v1/me/habits: existing client sync gate, explicit optional-habit consent,
  bounded numeric values / goals, today Pacific, idempotent date key.
- GET /v1/coach/clients/:id/heatmap: only an actively assigned authorized coach;
  private aggregate, no raw recent sets or habits, limited to coach's own logs.
- GET/POST /v1/coach/heatmap-settings: canonical verified owner only, bounded targets
  and one catalogue override per edit. Existing snapshot and audit machinery.
- Existing /v1/me/workouts supports optional plannedExerciseId; server validates
  selected assigned slot and same-primary, coach-permitted swap. Replay retains
  old field ordering for unswapped sets. If assignment or mapping validation
  changes, pending data is preserved for review, never discarded.

## File/install scope

New `src/heatmap.mjs`, `src/heatmap-catalog.mjs`, `scripts/build-heatmap-catalog.mjs`
and original clean-room SVG geometry / scoped CSS in
`supabase/companion/coach-heatmap.mjs` and `coach-heatmap.css`.
Client and owner portal files are updated additively. Domain/HTTP/Edge, offline
queue and backup, SQLite test persistence and backup/deletion validation are updated.
Tests include deterministic logic, service/privacy tests and a local synthetic
browser acceptance test of the actual two companion screens, with a fixture
OAuth adapter and local HTTP core; no production comms.

Future authorized paired deployment: the existing Edge bundle needs
`domain.mjs`, `heatmap.mjs`, `heatmap-catalog.mjs`, and updated backup/deletion
modules beside the Edge entrypoint. The existing Wix private portal assets need
the updated four HTML/JS files, updated `coach-offline-queue.mjs` /
`coach-offline-backup.mjs`, plus `coach-heatmap.mjs`, `coach-heatmap.css`,
`heatmap.mjs`, `heatmap-catalog.mjs`. Do not publish a stale guest FIT artifact
or overwrite current coaching files; add the four new heatmap files to the
existing guest-release preserve-file list before any future guest publication.
Reconcile current native revisions and SHA hashes, owner review, rollback and
two-member physical iPhone checks. No backend migration, Wix publication,
or release-gate change has been made. Rollback is simply leaving this draft
unmerged; after future deployment, roll back coordinated portal/Edge files
without deleting snapshots. Never downgrade an active backend that would discard
the new optional snapshot fields.

## Verification commands

- `NODE_ENV=test npm test` (existing + new unit/service tests)
- `python3 -m unittest discover -s test -p 'test_*.py'` (existing DB contracts)
- `PUPPETEER_DIR=<existing puppeteer-core install> CHROME_PATH=<Chromium> NODE_ENV=test node test/heatmap-browser.mjs <private proof directory>`
- Existing workflow packages the original synthetic preview plus the two new
  shared modules and runs the added two-portal browser acceptance. Browser
  screenshots/test account are fictional; exact live Wix OAuth and actual
  Supabase client read/write plus physical iPhone remain release requirements.
