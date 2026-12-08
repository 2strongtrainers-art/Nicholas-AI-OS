# Phil work order — verify one coaching application reaches review

Task ID `intake-receipt-20261208`. Assigned by the owner-authorized interactive Chief workflow to Phil (Muse). Return the same ID to the Chief. Source baseline [`9ea317f6`](https://github.com/2strongtrainers-art/Nicholas-AI-OS/commit/9ea317f6f1ea21650ce240734611af416944f08a). Existing tracking [issue #170](https://github.com/2strongtrainers-art/Nicholas-AI-OS/issues/170).

## Symptom and target

The former cloud instance paused the workflow. The existing private n8n instance is the intended host. There is no current receipt here that connects a Wix form submission to its n8n execution and stored review row. Work on the canonical **TriValley Wix Coaching Intake / Review** only. The public checkout and the two legacy staging workflows are separate.

## Execution

1. Acknowledge this task ID on the panel thread or in the result path below. Inspect the existing authorized VM and same n8n project. Record the actual n8n version, workflow revision and state, table schema and baseline row count privately. Export a rollback copy of the workflow and back up its rows. Reconcile the existing credential, table and Wix relay bindings in their native systems. If custody or backup of the original rows cannot be established, run only the isolated staging test and return the specific blocker.
2. Use the reviewed intake restore instructions in `workflows/n8n/README.md`. Use the existing inactive candidate with its approved staging webhook, table and credentials. From the authorized staging Wix form, send one synthetic confirmed submission with explicit consent and a second with the box unchecked. Match Wix receipt, n8n execution and table decision on each synthetic inquiry ID. Expect `draft-for-review` and `hold-for-consent`, respectively, with an empty draft for the hold.
3. Replay the first ID. Verify exactly one row for that ID. On the isolated test webhook only, verify wrong authentication and an extra field cause zero writes. Record the status and actual row counts. Keep the editor private and use an existing approved relay. If the host is reachable only on loopback, return **external delivery blocked** with the last passing stage.
4. Keep the current customer-facing route in place. A production cutover, any new endpoint and contacting real applicants are outside this test. Disarm test triggers and reconcile the saved staging revision and activation state after the test. If a staging edit fails, restore the private pre-test revision and bindings. Continue monitoring applications in native Wix Forms & Submissions.

## Return receipt

Place public-safe results in `swarm/results/intake-receipt-20261208/RESULT.md` through the existing review route and link the receipt from issue #170. Include task ID, UTC time, source and observed target revision, outcome per test, independent receiver acknowledgment or pending, and rollback outcome. Keep native execution IDs, private links, synthetic inquiry identifiers and any queue details in the owner-private receipt. Acknowledge privately with enough detail for the Chief to match the execution IDs. Do not include secrets or applicant records here. Check for an existing receipt before repeating a run.

The Chief will read the same-ID result and record what actually reached the table. A local test, a GitHub check or this task file establishes no VM execution.
