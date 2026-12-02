"""Exercise the emitted n8n Global Intel snapshot with the real Chief consumer."""

import copy
import json
from pathlib import Path
import subprocess
import tempfile
import unittest

from chief_of_staff.brief import briefing, normalize


ROOT = Path(__file__).resolve().parents[1]
REVIEW_TIME = "2026-12-02T18:00:00.000Z"
SOURCE_TIME = "2026-12-02T17:58:00.000Z"
GITHUB_SOURCE = "https://github.com/2strongtrainers-art/Nicholas-AI-OS/tree/main/intel-desk"
PUBLIC_EVIDENCE = "https://2strongtrainers-art.github.io/Nicholas-AI-OS/data/events.json"
NODE_REVIEW = r"""
import {readFileSync} from 'node:fs';
import vm from 'node:vm';
const input = JSON.parse(readFileSync(0, 'utf8'));
const flow = JSON.parse(readFileSync('workflows/n8n/global-intel-readonly-handoff.json', 'utf8'));
const code = flow.nodes.find(node => node.name === 'Build safe evidence receipt').parameters.jsCode;
const now = Date.parse(input.review_time);
class ReviewDate extends Date {
  constructor(...args) { super(...(args.length ? args : [now])); }
  static now() { return now; }
}
const result = vm.runInNewContext('(function(){' + code + '\n})()', {
  Date: ReviewDate,
  $input: {first: () => ({json: input.snapshot})},
  $execution: {id: input.execution_id},
}, {timeout: 1000});
process.stdout.write(JSON.stringify(result[0].json));
"""


def source_snapshot(**updates):
    result = {
        "schema": "trivalley.global-intel.v1",
        "generated_at": SOURCE_TIME,
        "status": "OK",
        "source_health": [
            {"name": "USGS", "state": "ok", "count": 2},
            {"name": "NASA EONET", "state": "ok", "count": 1},
        ],
        "events": [],
        "connections": [],
    }
    result.update(updates)
    return result


def review(snapshot, review_time=REVIEW_TIME, execution_id="1122"):
    process = subprocess.run(
        ["node", "--input-type=module", "-e", NODE_REVIEW],
        input=json.dumps({
            "snapshot": snapshot,
            "review_time": review_time,
            "execution_id": execution_id,
        }),
        cwd=ROOT, text=True, capture_output=True, check=True, timeout=10,
    )
    return json.loads(process.stdout)


class ChiefHandoffTest(unittest.TestCase):
    def test_actual_producer_output_is_consumable_without_promoting_evidence(self):
        cases = [
            (source_snapshot(), "READY_FOR_HUMAN_REVIEW"),
            (source_snapshot(status="DEGRADED"), "DEGRADED_SOURCE_COVERAGE"),
            (source_snapshot(generated_at="2026-12-02T09:00:00.000Z"), "BLOCKED_STALE"),
            (source_snapshot(generated_at="2099-01-01T00:00:00.000Z"), "BLOCKED_STALE"),
        ]
        for source, expected in cases:
            with self.subTest(expected=expected, generated_at=source["generated_at"]):
                output = review(source)
                run_id, as_of, coverage, items = normalize(output["chief_snapshot"])
                self.assertEqual(output["state"], expected)
                self.assertEqual(output["source_generated_at"], source["generated_at"])
                self.assertEqual(output["evidence_url"], PUBLIC_EVIDENCE)
                self.assertEqual(output["github_source"], GITHUB_SOURCE)
                self.assertEqual(items[0]["url"], GITHUB_SOURCE)
                self.assertLessEqual(items[0]["observed_at"], as_of)
                self.assertLessEqual(len(run_id), 80)
                self.assertEqual(coverage["github"], "partial")
                self.assertEqual(output["approval_state"], "REVIEW_REQUIRED")
                self.assertEqual(output["candidate_classification"], "CANDIDATE_ONLY_NOT_CAUSATION")
                self.assertEqual(output["chief_delivery"],
                                 "normalized_output_prepared; acknowledgment_not_observed")
                self.assertEqual(output["outbound_actions"], 0)
                self.assertEqual(output["money_spent_usd"], 0)
                self.assertEqual(output["n8n_execution_id"], "1122")

    def test_exact_replay_and_later_review_use_the_existing_sqlite_contract(self):
        first = review(source_snapshot())
        replay = review(source_snapshot(), execution_id="1123")
        later = review(source_snapshot(), review_time="2026-12-02T18:01:00.000Z",
                       execution_id="1124")
        self.assertEqual(first["receipt_key"], later["receipt_key"])
        self.assertEqual(first["chief_snapshot"], replay["chief_snapshot"])
        self.assertNotEqual(first["chief_snapshot"]["run_id"], later["chief_snapshot"]["run_id"])
        self.assertEqual(first["chief_snapshot"]["items"][0]["version"],
                         later["chief_snapshot"]["items"][0]["version"])
        with tempfile.TemporaryDirectory() as directory:
            state = Path(directory) / "chief.sqlite"
            saved = briefing(first["chief_snapshot"], state)
            self.assertEqual(briefing(replay["chief_snapshot"], state), saved)
            self.assertEqual(len(json.loads(saved)["priorities"]), 1)
            later_brief = json.loads(briefing(later["chief_snapshot"], state))
            self.assertEqual(later_brief["priorities"], [])
            altered = copy.deepcopy(first["chief_snapshot"])
            altered["items"][0]["title"] = "Changed input must not reuse the saved run"
            with self.assertRaisesRegex(ValueError, "Run ID already used for different input"):
                briefing(altered, state)

    def test_future_clock_skew_keeps_original_time_and_bounds_chief_observation(self):
        for source_time, expected in [
            ("2026-12-02T18:00:30.000Z", "READY_FOR_HUMAN_REVIEW"),
            ("2026-12-02T18:02:00.000Z", "READY_FOR_HUMAN_REVIEW"),
            ("2026-12-02T18:02:00.001Z", "BLOCKED_STALE"),
        ]:
            with self.subTest(source_time=source_time):
                output = review(source_snapshot(generated_at=source_time))
                self.assertEqual(output["state"], expected)
                self.assertEqual(output["source_generated_at"], source_time)
                self.assertEqual(output["chief_snapshot"]["as_of"], REVIEW_TIME)
                self.assertEqual(output["chief_snapshot"]["items"][0]["observed_at"], REVIEW_TIME)
                normalize(output["chief_snapshot"])
                with tempfile.TemporaryDirectory() as directory:
                    result = json.loads(briefing(output["chief_snapshot"],
                                                 Path(directory) / "chief.sqlite"))
                self.assertEqual(len(result["priorities"]), 1)

    def test_later_staleness_resurfaces_the_same_receipt_as_blocked(self):
        first = review(source_snapshot())
        stale = review(source_snapshot(), review_time="2026-12-03T03:00:00.000Z")
        self.assertEqual(first["receipt_key"], stale["receipt_key"])
        self.assertEqual(stale["state"], "BLOCKED_STALE")
        self.assertEqual(stale["reason_code"], "snapshot_outside_8h_window")
        self.assertEqual(stale["chief_snapshot"]["items"][0]["priority"], "high")
        with tempfile.TemporaryDirectory() as directory:
            state = Path(directory) / "chief.sqlite"
            briefing(first["chief_snapshot"], state)
            result = json.loads(briefing(stale["chief_snapshot"], state))
        self.assertEqual(len(result["priorities"]), 1)
        self.assertIn("BLOCKED_STALE", result["priorities"][0]["version"])

    def test_source_precision_cannot_overflow_the_chief_run_id(self):
        source = source_snapshot(generated_at="2026-12-02T17:58:00." + "1" * 80 + "Z")
        with self.assertRaises(subprocess.CalledProcessError) as caught:
            review(source)
        self.assertIn("GLOBAL_INTEL_SCHEMA_INVALID", caught.exception.stderr)


if __name__ == "__main__":
    unittest.main()
