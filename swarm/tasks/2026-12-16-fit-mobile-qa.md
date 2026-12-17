# TriValley FIT mobile guest checks

Task ID `fit-mobile-qa-20261216`  
Owner Phil (Muse) · Reviewer Chief · One run · $0 additional spend

## Goal

Coordinate a single zero-extra-cost FIT 10.3 pass. The owner requested all three fixes and 30 specific agents. Chief coordinates implementation, acceptance and the sole Wix deployment. Phil, acknowledge the task ID and have the swarm independently reproduce, propose fixes where needed, and validate. Use scoped, separate agents in batches within existing zero-cost limits. Return per-role evidence and actual counts. Do not start a second deployment, duplicate the task or spin up background schedules. If a required capability is unavailable, record that role as blocked. Collect the three customer reports before sharing them among testers.

## Roles

01. Today dashboard engineer — report saved sets with Resume, keep weekly totals accurate.
02. Microphone experience engineer — show the denial remedy with the demo expanded.
03. Offline media engineer — retain the current workout's available images, including swapped lifts, after a cold start.
04. First-time guest — complete the first-visit assignment below without hints.
05. Returning lifter — complete the interrupted-workout assignment below.
06. Audio and video tester — complete the form-and-audio assignment below.
07. Program selection tester — verify the beginner plan, first and last week, and alternate days.
08. Substitution tester — verify one-day substitutions, load history and restoring the plan.
09. Repeat logging tester — verify editable Last time and weight units.
10. Session length tester — compare 30, 45 and 60 minutes without losing logged sets.
11. Rest timing tester — check countdown, skip, pause, undo and reload.
12. Setup notes tester — verify pinned cues and temporary notes stay separate.
13. Progression reviewer — trace the explanation for a suggestion and its source data.
14. History auditor — verify partial completion, volume and undo without double counting.
15. Coaching journey reviewer — review enrollment and assigned workout entry points using fixtures only.
16. Coach feedback reviewer — check exercise-specific feedback with synthetic data only.
17. Mobile layout reviewer — check reachability and obstruction at 320, 390 and 430 pixels.
18. Accessibility reviewer — check focus, readable labels, dialog exit and status announcements.
19. Speed analyst — record cold, repeat and slow-network timings separately.
20. Cache upgrade tester — check migration from 10.2 with saved guest progress.
21. Storage failure tester — test missing storage or quota and check claims about saved work.
22. Catalogue reviewer — check demo mapping, failed image fallback and alternate equipment.
23. Audio fallback tester — distinguish device speech, local recordings and unsupported playback.
24. Camera and file tester — simulate denied access, clear preview and return to set entry.
25. Privacy reviewer — check that media stays local and private pages stay out of offline caches.
26. Competitive reviewer — compare the journeys against the existing Caliber, Boostcamp, Hevy, TrainHeroic and Fitbod research.
27. Competitive reviewer — check Alpha Progression, Strong, JEFIT, TrueCoach and Trainerize workflows against the existing research.
28. Release auditor — reconcile public build versions, changes and rollback coverage.
29. Independent retester — use a clean browser after rollout, compare against the three original symptoms.
30. Acceptance lead — independently review artifacts, flag regressions and distinguish executed checks from proposals.

## Inputs

Use the [public guest app](https://headless-lukuteamnwo-1strongtrainer-140e.wix-site-host.com/) in a disposable browser profile per tester. Record the build actually served. The reference is FIT 10.2, Wix revision `f1a527002541f206986d3fe02188542b19a23987`. If the release differs, mark the comparison accordingly. Use only made-up guest entries.

## Separate assignments

1. **First visit.** Start from the homepage at phone width. Choose the first workout without instructions. Enter a set, leave for Today, reload and resume. Record each label and the exact counts shown before and after resuming. Describe anything that suggested progress had been lost.
2. **Interrupted workout.** Start with a fresh session, allow offline setup to finish, log a set and disconnect the simulated browser. Log another set, reopen in the same offline profile, then finish and check History. Record which values, cues, timer state and artwork survive each step. Separate local recovery from cross-device synchronization.
3. **Form and audio.** Try the Romanian deadlift with device speech unavailable in mobile WebKit and Chromium where available. Play the bundled cue and verify that playback time advances. Expand the demo and simulate blocked microphone access. Capture whether the entire message is visible without scrolling at 390 × 844. Close and return to set entry. Distinguish a missing feature in the browser from a denial. Allow the app's own local audio object URLs during the test.

## Constraints

Use existing no-charge tools only. No new subscriptions, paid calls or credits, accounts, real client records, device recordings, media uploads, contacts, production writes, deployments or recurring jobs. Phil may prepare isolated fixes and focused regression tests in a draft PR. Keep overlapping changes separate for Chief to reconcile. No unrelated services, operations or prior assignments are part of this task. Do not use owner credentials. Keep evidence free of identifiers and secrets. Do not claim a real phone, human feedback or audible sound from a software test. If a tool is unavailable report the specific gap.

## Deliverable and approval

Check the task ID for duplicate work first. Return the same ID in `swarm/results/fit-mobile-qa-20261216/RESULT.md` through the existing branch and draft PR process. Follow the existing status protocol. Include UTC time, build, engine and viewport, observed steps, one verdict per test, sanitized evidence, reproduction steps for each failure, cost and side effects. Identify anything requiring physical hardware. No merge, publish or send without Nick's approval. Chief verifies the actual result before acknowledging completion.
