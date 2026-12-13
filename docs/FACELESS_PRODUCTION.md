# Faceless evidence production

This is an optional production mode in the existing `render-video.yml` / `render_video.py` route. It does not create a second renderer service, social scheduler, voice identity or content studio. Existing proof jobs keep their original behavior. The staged Content Studio work in PR #188 is not merged by this change.

## Run

1. Prepare a public-only candidate outside Git. Follow the local review steps below before staging any illustrated job.
2. A push with a changed job selects the reviewed route. Illustrated jobs run offline. Only the historical website pilot uses the browser path.
3. The artifact contains the 1080x1920 H.264/AAC MP4, cover PNG, timed on-screen-text SRT and media manifest. It is retained for 14 days. Copy a verified final file to the owner's durable private delivery destination before that retention expires.
4. Verify the run, actual artifact, full decode, visual frames and audio measurements. Review the actual MP4 before publishing.

The local development route uses `CAPTURE_NODE_MODULES` for an installed Playwright and optional process-scoped proxy configuration. CI uses the locked existing website-test package and normal TLS verification. Never enable the local proxy certificate workaround in production.

## AI With Nick intake and delivery

This repository is public. Use only public editorial material and fictional records. Never use a private record as a job input, workflow parameter or test fixture. GitHub checks happen after a push and cannot prevent a disclosure in the commit itself.

For an illustrated release, run these checks from the repository root before staging and again on the actual index before committing. The first command reads a candidate locally and prints no payload. The staged check reads the staged blobs, even when the working files differ.

```sh
python3 scripts/ai_with_nick_guard.py /path/to/public-candidate.json
python3 scripts/ai_with_nick_guard.py --staged
python3 scripts/ai_with_nick_guard.py --catalog
python3 -m unittest discover -s tests -p 'test_ai_with_nick_*.py'
```

A local pre-commit hook can invoke the staged check. This repository does not install hooks on other machines. Keep the approved job JSON in `jobs/faceless-*.json`. The guard compares the entire parsed release against a reviewed SHA-256 and independently recreates the local evidence. For a new episode or editorial revision, review the public-only JSON, source URLs, controls and deterministic fixture first. Update `APPROVED` in the same reviewed change using the SHA-256 of `canonical(job)`. Never derive the expected digest from the submitted job at runtime. A review pin detects changes to approved content. It cannot decide whether a new submission is private or factually accurate.

The production selector checks the route before browser installation or capture. The local entry point checks it again before output. Each illustrated run uses an empty output directory. It creates a new evidence record, writes only a brief status to the log, decodes the final streams and checks four file hashes, subtitle text, the expected manifest and the current run identity. The upload step accepts exactly the four checked files plus the manifest. Treat these checks as integrity checks within the reviewed workflow. They are not a signature from an outside party.

Use a standalone `AI-With-Nick: checks-only` line in a maintenance push or merge message to run validation without producing a delivery for an illustrated job. Pull requests and main keep the existing temporary integration tests. Manual dispatch retains the normal route. Browser capture, posting, paid generation and narration remain off for illustrated jobs.

## What changed

- Six paced scenes with motion, a measured file-size comparison and a genuine public-site screen recording.
- Consistent charcoal/gold design, mobile text budget, one clear closing action and a cover from the same composition.
- Original synthesized music and transition cues. This preset is text-led and has **no narration**; it does not claim to use August Nick.
- Full output decoding, stream/dimension/duration checks, source and file-hash receipts.
- No generative-media API call or social publication in this mode. GitHub compute usage remains subject to the account's actual allowance.

The scope is a faceless proof/explainer format, not a replacement for bespoke 3D animation or live action. Professional editorial, illustration and sound judgment still matter. The artifact's `qa: passed` reports deterministic media checks; it is not a claim of creative excellence or physical-device playback.

## Inputs and boundaries

### Illustrated local workflow evidence

`story_type: illustrated_workflow_v1` is an optional branch **inside** `evidence_reel_v1`, using the same entry point, workflow, original synthesized score and private-output guards. The default `website_audit_v1` remains unchanged. No new service, schedule or publishing connection is created.

Use `jobs/faceless-timeout-trap-20261205.json` only for its actual subject. Its six data-driven scenes use request/reply diagrams, converging attempts, a zero-based local-count chart, a bounded retry window and one owner question. Every scene identifies illustration or local simulation. Primary-source URLs accompany a reproducible offline trace from `scripts/retry_teaching_fixture.py`. This is **not a Stripe API test**, production retry middleware, measured savings, or proof of universal exactly-once delivery.

`jobs/faceless-valid-json-20261208.json` demonstrates a separate two-gate review pattern: first check a structured result's required fields and types, then verify its values against source evidence and business rules. The chart is generated from three fictional records in `scripts/structured_output_teaching_fixture.py`: a shape-only check rejects one record, while the two-gate check rejects two and approves one. This is a deterministic local illustration with zero network, model, payment or customer-data use. It is **not an OpenAI API test, JSON Schema conformance suite or measured customer result**.

`jobs/faceless-audit-freshness-20261210.json` teaches a separate freshness gate: record when an audit result was generated, compare its age with a risk-appropriate local policy, then act or recheck. The chart is generated from three fictional records in `scripts/freshness_gate_teaching_fixture.py`: a status-only check accepts all three, while an illustrative 24-hour gate accepts one. This is a deterministic local illustration with zero network, model, payment or customer-data use. It is **not a live website or AI audit, an HTTP cache implementation, a universal 24-hour standard or a measured customer result**.

`jobs/faceless-public-job-allowlist-20261212.json` demonstrates a local field allowlist with a fictional homepage task. The fixture projects five source fields onto `task` and `public_url`. A second check requires exactly those two outgoing keys. Adding `customer_email` after filtering or omitting a required key raises an error. The renderer reruns this fixture and checks its recorded trace before drawing the comparison. Field names alone cannot verify the contents of a task or URL. There is no production exporter, provider call, customer record, or actual leak in this example.

Illustrated jobs do not install a browser or capture a website, and reject capture inputs and image-saving fields. Only bounded, labeled local teaching fixtures fit this first illustrated template. Other subjects need their own verified evidence and a reviewed layout rather than disguising new facts as the old audit. Counts in the comparison must match the supplied trace; CI independently reruns the teaching fixture. This demonstrates the code model, not provider conformance. Persistence, concurrency, expiry and provider-error caching are omitted.

Media QA now extracts the contact sheet from the final decoded MP4, including any capture overlay, instead of reconstructing pre-composite frames. The manifest includes MP4 and cover SHA-256 values plus actual GitHub environment identifiers when executed there. Automated checks still need human review of the actual frames and physical-device playback before posting.

`automatic_publish` and `allow_paid_media` must both be false. Unsupported capture targets, output traversal, impossible byte savings and oversized on-screen copy are rejected. The recorder clicks only the existing application navigation link, observes focus and scrolls a blank form. It does not enter or submit client information, alter a cart or start an AI conversation.

The pilot's 2,286,308→84,831-byte comparison comes from the dated website repair in PR #215. It measures image data, not rankings, sales or total page-load improvement. New episodes need their own evidence and claims. Do not re-label this historical case as a fresh result.

Publishing requires the intended professional Instagram account and an authorized publishing connection. No account is registered, connected, or posted to by the renderer. The current repository cost/outbound controls stay in force.

## Professional process references

- Kurzgesagt: https://kurzgesagt.org/what-we-do?visit=videos — researched claims, repeated script editing, scene design, animation and tailored sound.
- Ordinary Folk: https://www.ordinaryfolk.co/process — message, design, animation and audio as coordinated stages.
- Cleo Abram's reported Adobe use: https://blog.adobe.com/en/publish/2025/09/30/now-available-adobe-premiere-iphone-brings-pro-quality-video-editing-creators — a creator's first-party account, published by the vendor.
- Google ABCD playbook: https://www.thinkwithgoogle.com/_qs/documents/15987/ABCDs_PDFPlaybook_April2022_Final.pdf — attention, branding, connection and direction. YouTube ad guidance, not a guaranteed Instagram outcome.

These sources support the production method. They do not endorse this project, certify its quality or establish those creators' prices.

