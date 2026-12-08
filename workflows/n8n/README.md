# Restore the Wix coaching intake queue

For the separate manual GitHub verification → n8n → Chief evidence handoff, see
[ARGUS verification handoff](../../docs/ARGUS_VERIFICATION_HANDOFF.md) and import
[`argus-verification-handoff.json`](argus-verification-handoff.json). It reads
public run metadata, accepts an optional authenticated-reader-reviewed sanitized
artifact, and keeps blocked/unverified states explicit. It does not change the
production coaching queue described below.

The inactive n8n export and Wix Velo relay template describe the TriValley.fit coaching review queue. Use Wix Forms & Submissions to review confirmed applications and their current contact permission while queue delivery is being restored.

1. On the authorized n8n instance, identify the existing coaching workflow, its revision and activation state, its Header Auth binding, and its review table in the same project. Back up the native workflow and table rows privately. Record the pre-change row count and the current Wix relay revision and target. A workflow JSON export contains neither table rows nor credential secrets.
2. Rebind **Save decision for review** to the recovered table and verify its columns against `coaching-draft-review-schema.csv` and its upsert key `inquiry_id`. If the historical table or its backup is unavailable, keep production cutover on hold and review new submissions in Wix. An empty table is suitable only for an isolated staging test. Keep the staged workflow inactive between tests and use a separate staging webhook, table and credential.
3. Reuse the authorized Header Auth binding for `x-trivalley-intake-key` and its matching Wix Secrets Manager entry `TRIVALLEY_N8N_COACHING_INTAKE`. Resolve the form ID, consent field ID, UTC cutover and approved HTTPS webhook privately in the intended environment. Reconcile the existing Velo handlers in `wix-backend-events.js` before changing the relay. Keep credential values and client records in their respective systems.
4. Through the staging Wix relay, submit synthetic confirmed applications with distinct IDs. Explicit consent must return `draft-for-review`; an unchecked box must return `hold-for-consent` with empty draft fields in the table. Replay the first ID and verify its row count stays at one. At the staging webhook, verify a wrong credential is rejected and an authenticated payload with an extra field returns 400. Both rejections must leave the table unchanged. Record execution IDs, status and row-count changes only. The relay sends only the submission UUID, service and consent.
5. Before switching, verify Wix can reach the intended authenticated route from outside the host. A loopback test alone cannot verify Wix delivery. Preserve a single production webhook and the existing queue, then confirm a controlled synthetic submission through the normal Wix form reaches the intended n8n workflow and table. If cutover fails, restore the recorded workflow revision, bindings and activation state, and restore the previous Wix target only if it still passes a delivery check. Otherwise continue reviewing submissions in Wix. Reconcile affected IDs privately against the current Wix consent state before any replay.

The queue prepares a draft for human review. Check consent in Wix before any reply. To test validation and relay behavior without running n8n or touching a live endpoint, run `node --experimental-vm-modules --test tests/test_trivalley_intake.mjs` from the repository root.
