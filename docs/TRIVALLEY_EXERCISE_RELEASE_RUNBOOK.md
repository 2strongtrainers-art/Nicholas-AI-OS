# TriValley exercise artwork: incremental release

This is the established release route for the existing TriValley companion app. It does not authorize spending, generation, or publication beyond the owner's session approval. A manifest must identify the exact generated cards that passed visual review and were authorized for publication.

## Fixed application boundary

- Companion site: `d32a63dd-3244-4033-b1ac-7b1bfeab6651`.
- Public app: <https://headless-lukuteamnwo-1strongtrainer-140e.wix-site-host.com/>.
- Public receipt: <https://headless-lukuteamnwo-1strongtrainer-140e.wix-site-host.com/tv-release.json>.
- Main business site and its checkout are outside this release.
- Catalogue: 1,324 stable IDs; source data SHA-256 `82ff3a3cd10f8329a20eda3e860692a2fc48c53887a4661b4b4cff7bd3e5fd3d`.
- The December continuation contains exactly 411 originally unillustrated IDs. Its full target is **1,199 = 788 + 411** illustrated exercises. The earlier 125 private cards require their own acceptance and release; they are not included automatically.
- Source video, likeness crops, source GIFs, provider prompts, job receipts, private file paths and raw production manifests stay outside the public site and Git repository.

## 1. Reconcile before editing

Read `AGENTS.md`, `docs/PARALLEL_WORK_COORDINATION.md` and `apps/trivalley-opengym/README.md`. Fetch current `main`, the active artwork branch and any overlapping PRs. Reuse the authorized release worktree or create a separate branch; never replace another session's working tree.

Read the **actual** public `tv-release.json` and authenticated native site inventory. Record the native revision, runtime source commit, illustrated IDs and hashes, compiled entrypoints, and all seven coaching-file hashes. The ledger's last accepted observation may lag a publication that is still undergoing live acceptance; preserve that distinction.

The first December publication used runtime source `33a1c780429e3b66a15db29f35bb1f0c34195f64`, version `5.50.0`, with 86 new cards and 874 illustrated IDs. Its authenticated publication revision is `82627d5f2d39ef9041a9fb61e974e0004a5f34d5`. Consult the matching receipt for the latest acceptance status; a deployed file is not proof that every browser gate passed.

## 2. Stage only the new approved cards

Required private inputs are:

| Input | Required fields |
| --- | --- |
| Ready manifest | `count`, `assets[]`; each asset has four-digit string `id`, `source_png_path`, `sha256`, `name`, `type: generated_exercise_illustration`, and `publication_authorized: true` |
| Reviewed copy | Array of exact-ID records, each with three `steps`, two to four `phaseLabels`, optional `displayName`, and optional four-part reviewed `coaching` |
| Original queue | The complete original 411-ID queue, used to reject accidentally included older private cards |
| Current live receipt | Fresh public `tv-release.json` |
| Prior delivery receipts | All previously published owner-card rows with `master_sha256`, public `url`, delivery `sha256`, matching `cdn_verified_sha256`, and top-level `cdn_bytes_verified: true` |

Run the local-only staging helper from the repository root. Paths below are placeholders for private release working files; do not add those inputs or outputs to Git.

```sh
python scripts/trivalley/prepare_artwork_increment.py \
  --ready-manifest "$TRIVALLEY_RELEASE_DIR/deployment_ready.json" \
  --copy "$TRIVALLEY_RELEASE_DIR/app_copy.json" \
  --live-receipt "$TRIVALLEY_RELEASE_DIR/current_live_release.json" \
  --allowed-queue "$TRIVALLEY_RELEASE_DIR/remaining_411_with_instructions.json" \
  --previous-delivery "$TRIVALLEY_RELEASE_DIR/previous_verified_delivery.json" \
  --output-dir "$TRIVALLEY_RELEASE_DIR/new_delivery"
```

Repeat `--previous-delivery` for multiple receipts. The first 86 used two receipts, for 59 and 27 cards. A consolidated 411-card manifest against that baseline must stage **325 new uploads** and preserve the existing 86.

The helper verifies original PNG hashes, explicit authorization, IDs, reviewed copy, and published-master continuity. It creates pixel-identical lossless WebP derivatives, preserves masters, and emits `delivery_manifest.json`, `preserved_delivery_manifest.json`, `reviewed_app_copy.json` and `staging_summary.json`. It performs no network operation. A changed already-published master or copy is an explicit correction case and stops staging. Repeating the same invocation reuses identical checkpoints and does not rewrite different files.

## 3. Upload and verify delivery bytes

Use the Wix **UploadImageToWixSite** tool directly for Media Manager uploads, with the exact companion `siteId` and every newly staged WebP path in its `image` array. Do not use ExecuteWixAPI for media uploads. Do not upload the preserved 86 again. Save the returned per-file results immediately.

Every selected image must return `success: true` and `operationStatus: READY`. Download each returned public URL and verify the served bytes against the staged WebP SHA-256. Bind responses back to exact IDs using the ordered staged manifest and verified bytes. Save a combined verified-delivery manifest. Never infer success solely from a returned URL.

If an upload call is interrupted, first reconcile Media Manager by the exact unique filenames and verify the candidate bytes. Do not repeat an unknown-outcome upload blindly.

During the December 14 continuation, a 295-file bulk request produced 60 READY results followed by 235 explicit HTTP 429 failures. Recovery preserved those 60 IDs and retried only failures in batches of at most 50, with at least 60 seconds after the previous call completed. Every recovery batch completed without another upload failure; the final delivery set contains 325 additional byte-verified files and the preserved initial 86. This is an observed conservative recovery policy, not a claim about a universal Wix quota. No Retry-After interval was supplied in the upload errors. Honor a longer Retry-After value if the provider supplies one. Keep every attempt and hash receipt, and do not repeat successful uploads.

`scripts/trivalley/verify_media_increment.py` accepts repeated `--delivery-manifest` and `--upload-pairs` inputs and an `--output-dir`. Each upload-pair row binds the exact staged `asset` to its corresponding returned `result`. It preserves previously verified checkpoints, verifies only newly READY CDN bytes, and emits an exact pending-upload queue. Pass literal quoted glob paths for several attempt files. A successful receipt must report zero pending uploads before integration.

## 4. Integrate source and reviewed movement copy

The owner-card mapping is `apps/trivalley-opengym/tv-catalogue-art-owner-20261214.mjs`. Preserve every already-published record's URL, hash, dimensions and movement copy. Add exact-ID records from the verified delivery and reviewed copy, using the established public field allowlist. Keep canonical IDs/names/equipment from the source catalogue; a reviewed alias belongs in `displayName`.

The existing integration supports two, three or four phases and a two-by-two layout for four phases. Keep the complete image and phase order. `reviewedCopy: true` routes these cards' reviewed cues into the detail UI; original catalogue data stays unchanged on disk. English reviewed cues take priority over contradictory inherited translated instructions and are labelled accordingly.

Build the module with `scripts/trivalley/build_owner_art_module.py`, passing `--ready-manifest`, `--copy`, `--catalogue`, `--allowed-queue`, each `--cdn-manifest`, `--live-receipt`, `--existing-module`, `--output-module`, and `--expect-count`. The final count of 411 requires equality with the complete original queue. The helper requires exact CDN coverage, selected-master hashes, canonical metadata and unchanged existing values. It imports its candidate module and checks serialized value equivalence before replacing the target. Compact repeated constants preserve exported data and keep the native snapshot within its 20 MiB limit.

Update the deliberately pinned release expectations together:

1. `check_dist.py`: owner-card count and version. It emits the exact live ID list, matching reviewed-copy list, source commit and compiled hashes.
2. `core_art_smoke.mjs`: expected cumulative owner-card count. Preserve its all-card image decoding/hash/phase checks.
   `tv-movement-illustrations.test.mjs` also pins the cumulative count and URL/hash uniqueness.
3. `upgrade_first_use.py`: total illustrated count displayed to users.
4. `artwork-progress.json`: candidate IDs/count, approval, delivery verification and target coverage. Keep prior private batch states unchanged. Final live status comes only after live acceptance.

The original one-time scratch integration script added imports and UI support and is **not** an incremental command. Do not rerun it against the updated source.

## 5. Build the exact source and obtain its artifact

Push source to the isolated release branch with an expected-head lease. Run the existing `trivalley-opengym-free.yml` workflow; all four jobs must pass: pinned build, all 1,324 exercise detail routes, Chromium and WebKit client-value checks. Retain failed attempts and their resolution. Do not remove preservation or host-integrity assertions to obtain a pass.

Download `trivalley-opengym-wix-build` from that exact successful run. Record run ID, artifact ID, archive SHA-256, source commit and version. Verify the complete artifact and its `tv-release.json`. Derive a frontend-only ZIP, preserving literal relative paths and excluding exactly these current coaching files:

```text
coach-client.html
coach-client.mjs
coach-login-client.mjs
coach-login-wix.mjs
coach-login.html
coach-offline-backup.mjs
coach-offline-queue.mjs
```

Every included byte must remain identical to the tested CI artifact. Excluding coaching files prevents a frontend artifact from overwriting newer authenticated host files.

## 6. Capture rollback and plan quota-safe publication

Read current Wix publishing documentation before each publication. Download the full authenticated native ZIP, hash every actual file, and verify it against the fresh authenticated inventory. Save the rollback archive durably **before deleting any bundle**. The generated `wix.config.json` is tracked for identity/size but is not uploaded as an application file.

Compute the merged result: current native files, explicit obsolete deletions, then exact frontend artifact replacements. The total including generated config must remain below **20 MiB (20,971,520 bytes)**. Artwork belongs on Media Manager/CDN and is not bundled into the static site.

Retain the current and previous tested JS/CSS families, including dynamically imported and reverse-dependent optional SDK chunks, alongside the incoming family. Derive obsolete candidates from authenticated source receipts and dependency scans. Scan every retained and incoming text file for each proposed deleted basename. Never delete by age or filename resemblance alone.

For the first 86-card release, eight obsolete 5.48.0 files were removed after a complete durable rollback; 5.49.1 and 5.49.0 families remained. Do not reuse that deletion list for a later release. A full 411-card build needs a fresh size calculation. Compact JSON serialization is a possible semantic-preserving size reduction if measured output exceeds the limit; any such build change must pass the same tests.

The exact Wix 522-byte loader insertion is handled only by the strict documented byte/hash/location gate. Do not strip arbitrary scripts, normalize unexpected HTML, relax CSP checks, or claim that the loader inserted before meta CSP never executes.

## 7. Publish once and verify within the same invocation

Use `wix.headless.files.patch` on the existing companion site with exact frontend entries and the reviewed explicit `deletePaths`. Never use a legacy flattening uploader or replace the entire site with the frontend-only ZIP.

The guarded invocation must:

1. Recheck native revision and every native prepublication hash against the saved snapshot.
2. Verify incoming ZIP and every included file against the CI artifact receipt.
3. Verify the current live ID/hash pairs remain in the new receipt and that no protected coaching file enters replacements or deletions.
4. Recalculate the exact merged file map and size; recheck the native revision immediately before patching. Serialize all publishers for this site.
5. Patch once, then download fresh authenticated native bytes in the same invocation and verify the entire merged map, all seven protected files, deleted-file absence, source identity and counts.
6. Save the publication result immediately. An interrupted or ambiguous result requires a read-only reconciliation, not another publication attempt.

The first release's guarded code and complete exact plan are retained in its private release working package. The code intentionally pins its source, counts, artifact and rollback receipt; update those pins from fresh verified evidence for a later release rather than changing a single count.

## 8. Require public read-back and actual live acceptance

Independently download every resulting public application file. Require exact native bytes, with only the precisely known provider insertion in the three HTML files. Verify the public receipt's complete ID/hash mapping, previous artwork preservation, new reviewed-copy coverage and all seven coaching files.

Update `trivalley-opengym-live.yml` to the **deployed runtime source**, exact compiled script/hash, version and counts. That control commit may differ from the runtime commit. Run its existing live Chromium and WebKit suites, all exercise routes, image hashes, accessibility, persistence, offline restart and UI assertions.

Live acceptance is serialized and paced to respect the hosting request budget. If the host sends HTTP 429, capture status, content type, request ID and `Retry-After` when present; honor its cooldown. Do not parse a challenge page as JSON, bypass bot protection, change identities, or remove assertions. Persistent provider challenges are a documented acceptance hold, not a green release.

Only after all required live gates pass, update the ledger's new rows and live observation, append the release history, add the exact receipt and reconcile/merge the PR. Report the real live URL, runtime source, build and live run IDs, artifact hash, native revision, coverage and limitations. Automated WebKit is not physical iPhone/VoiceOver acceptance or qualified movement certification.
