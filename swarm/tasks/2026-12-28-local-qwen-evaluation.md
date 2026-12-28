# One local Qwen 3.5 9B evaluation

Task ID `local-qwen-evaluation-20261228`. Owner: Phil (Muse), with Chief review. Activate only after owner approves merging the reviewed branch and confirms the 9B installation. This is not authorization for a new runner or schedule.

## Goal

Verify one bounded local inference route through the existing Jan runtime on the owner's Mac. Adopt the candidate only after the owner reviews a real receipt. Preserve the existing single hosted Hermes runner and all model aliases.

## Inputs

Read `docs/LOCAL_QWEN_JAN.md`, `capabilities.yaml`, `WORKFLOW_ROUTER.md`, `scripts/jan_local_qwen_mac.sh` (or `scripts/jan_local_qwen.py`), and the existing swarm policy. Use only synthetic text. Confirm verified local 9B model, loopback binding, local authentication, disabled tools, and a working Mac-native script or Python runtime. No Xcode installation is required for the Mac-native route. Do not request any key via an insecure channel.

## Constraints

No paid provider calls, remote fallback, publication, outbound sends, client records, credential changes outside the owner-present local Jan setup, public server, new Hermes runner, unattended watcher, schedules or hosted deployment. If Phil has no same-Mac execution access, report the blocker and ask the owner to run the smoke locally. Do not claim the result based on mocked tests or on another runtime.

## Deliverable

One result at `swarm/results/local-qwen-evaluation-20261228/RESULT.md` with exact task ID, observed UTC, source SHA, model ID, synthetic test outcomes, elapsed time, sanitized evidence, zero API spend and no side effects. Update the canonical state through the existing branch/review protocol. Stop at owner approval. Chief checks the actual result and records an independent acknowledgment; otherwise END_TO_END remains unverified.
