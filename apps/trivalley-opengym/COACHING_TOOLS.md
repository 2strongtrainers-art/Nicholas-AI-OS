# Coaching, quick logging and saved-file checks

The layer in `upgrade_coaching_tools.py` is applied after `upgrade_learning.py`.
It reuses the existing workout engine and backup parser; it creates no new
account, pricing, cloud database, third-party analytics or automatic send path.

- Today → Connect my training to coaching: capability-focused coaching copy,
  local training focus, an editable seven-day summary, and existing website and
  pilot-portal destinations. Copying is explicit; the draft excludes raw notes,
  measurements, client names and individual exercise logs by default.
- Workout → Use quick logging: one performed set at a time, existing rest and
  finish behavior, superset round order, reviewed numeric values and explicit
  logging. Copying previous values never completes a set. Show all exercises
  restores the original editing/correction view.
- Settings → Check a saved backup: selects an exported file and uses the same
  structure/checksum validator as restore. It returns a content inventory without
  writing training state or declaring cross-device disaster recovery verified.

## REA provenance and scope

- Official project: <https://github.com/morluto/rea>; MIT license.
- Source inspected: `364ae752f1963732f974a05d225e1aa89fc28c69`.
- Executed tool: separately distributed `rea-agents@7.0.0`, installed in an
  isolated scratch runtime with lifecycle scripts disabled. No account/MCP
  configuration or external model provider was needed or changed.
- Actual CLI operation: `analyze-javascript-application`, selected source paths
  `WorkoutPoster.jsx`, `TrainingCompanion.jsx`, `tv-backup.mjs`,
  `tv-device-storage.mjs`, with retained Evidence and summary output.
- Parent Evidence: `ev_eecdeced64235e5fb6eaba445fdf529c190cdc75a50a38438032ead1efca840b`.
- Static inspection covers selected source only. REA explicitly left 102 other
  inventoried files outside analysis; it did not execute the app, prove runtime
  equivalence, analyze a WHOOP device, or reconstruct any proprietary service.
  The app changes are original code tested separately against the existing engine.

## Validation

`tv-quick-log.test.mjs`, `tv-backup-check.test.mjs` and
`tv-coaching-summary.test.mjs` cover ordering, performed-set validation, privacy
of the generated draft and valid/corrupt backup handling. The existing backup
and weekly-progress regressions remain applicable.

`coaching_tools_smoke.mjs` exercises the compiled app with synthetic browser
storage, checks persistent actual set values, copying versus completion,
correction through the original controls, valid/corrupt file checks without
state replacement, mobile/desktop reflow, accessibility and absence of network
writes. Physical iPhone, iOS Files and human usability acceptance remain separate.

## Reversal and deployment

Keep the previous immutable entry assets, release manifest, root HTML and service
worker off-host before replacing the entry point. A release must retain all
current illustrations and the separate existing coaching portal files. The
existing coaching enrollment and sync release controls remain authoritative.

The feature is reversible: users can leave quick mode at any time; removing the
layer leaves workout state compatible with the preceding release. The new
optional focus and quick-mode preference also round-trip through existing JSON
backups. Neither version migrates or uploads private client records.
