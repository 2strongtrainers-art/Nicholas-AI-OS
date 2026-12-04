import copy
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from scripts.workflow_ops import EvidenceError, GitHub, audit, evaluate, health, markdown


NOW = datetime(2026, 12, 4, 2, tzinfo=timezone.utc)
MONITOR = {"max_age_hours": 24, "jobs": ["produce"], "steps": ["Generate output"],
           "artifact_prefix": "evidence-", "scope": "Generation only; delivery unobserved"}
RUN = {"id": 123, "run_attempt": 2, "head_branch": "main", "event": "schedule",
       "head_sha": "a" * 40, "created_at": (NOW - timedelta(hours=1)).isoformat(),
       "status": "completed", "conclusion": "success"}
JOBS = [{"name": "produce", "conclusion": "success", "steps": [
    {"name": "Generate output", "conclusion": "success"}]}]
ARTIFACTS = [{"name": "evidence-123-2", "expired": False, "size_in_bytes": 100}]


class ExecutionEvidenceTests(unittest.TestCase):
    def result(self, run=None, jobs=None, artifacts=None):
        return evaluate(MONITOR, [run or RUN], JOBS if jobs is None else jobs,
                        ARTIFACTS if artifacts is None else artifacts, NOW)

    def test_green_run_is_scoped_and_never_claims_acknowledgment(self):
        result = self.result()
        self.assertEqual(result["state"], "RUN_VERIFIED")
        self.assertEqual(result["attempt"], 2)
        self.assertEqual(result["downstream_acknowledgment"], "unobserved")
        self.assertIn("Generation only", result["assertion"])

    def test_skipped_required_work_cannot_be_cleared_by_green_wrapper(self):
        jobs = copy.deepcopy(JOBS)
        jobs[0]["steps"][0]["conclusion"] = "skipped"
        self.assertEqual(self.result(jobs=jobs)["state"], "BLOCKED")

    def test_missing_and_skipped_jobs_fail_evidence(self):
        self.assertEqual(self.result(jobs=[])["state"], "BLOCKED")
        self.assertEqual(self.result(jobs=[{"name": "produce", "conclusion": "skipped"}])["state"], "BLOCKED")

    def test_required_artifact_must_exist_be_nonempty_and_unexpired(self):
        for artifacts in ([], [{"name": "different", "size_in_bytes": 100}],
                          [dict(ARTIFACTS[0], expired=True)], [dict(ARTIFACTS[0], size_in_bytes=0)]):
            with self.subTest(artifacts=artifacts):
                self.assertEqual(self.result(artifacts=artifacts)["state"], "BLOCKED")

    def test_pr_and_manual_green_cannot_mask_failed_main_schedule(self):
        failed = dict(RUN, conclusion="failure")
        green_pr = dict(RUN, id=124, event="pull_request", created_at=NOW.isoformat())
        green_manual = dict(green_pr, event="workflow_dispatch")
        green_branch = dict(green_pr, event="push", head_branch="feature")
        result = evaluate(MONITOR, [green_pr, failed, green_manual, green_branch], JOBS, ARTIFACTS, NOW)
        self.assertEqual(result["state"], "FAILED")
        self.assertEqual(result["run_id"], 123)

    def test_latest_failed_or_running_attempt_does_not_use_older_green(self):
        for state, conclusion, expected in [("completed", "failure", "FAILED"),
                                            ("in_progress", None, "PENDING")]:
            recent = dict(RUN, id=125, created_at=NOW.isoformat(), status=state, conclusion=conclusion)
            self.assertEqual(evaluate(MONITOR, [RUN, recent], JOBS, ARTIFACTS, NOW)["state"], expected)

    def test_old_green_is_stale(self):
        result = self.result(run=dict(RUN, created_at=(NOW-timedelta(hours=25)).isoformat()))
        self.assertEqual(result["state"], "STALE")

    def test_invalid_naive_and_future_timestamps_are_unknown(self):
        for value in ("invalid", "2026-12-04T01:00:00", (NOW+timedelta(hours=1)).isoformat()):
            self.assertEqual(self.result(run=dict(RUN, created_at=value))["state"], "UNKNOWN")

    def test_no_production_run_is_missing(self):
        self.assertEqual(evaluate(MONITOR, [], [], [], NOW)["state"], "MISSING")


class LiveReaderTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.root = Path(self.directory.name)
        (self.root / ".github").mkdir()
        (self.root / ".github/workflow-health.json").write_text(json.dumps({"monitors": {"produce.yml": MONITOR}}))

    def test_no_private_api_exception_or_token_is_emitted(self):
        class Broken:
            def get(self, path):
                raise EvidenceError("credential=PRIVATE")
        report = health(self.root, Broken(), NOW)
        self.assertEqual(report["checks"][0]["state"], "UNKNOWN")
        self.assertNotIn("PRIVATE", json.dumps(report))
        self.assertEqual(report["mutations"], 0)

    def test_disabled_workflow_is_blocked(self):
        class Disabled:
            def get(self, path):
                return {"state": "disabled_manually"}
        self.assertEqual(health(self.root, Disabled(), NOW)["checks"][0]["state"], "BLOCKED")

    def test_current_monitor_execution_is_excluded_and_attempt_is_exact(self):
        calls = []
        class Client:
            def get(self, path):
                calls.append(path)
                if "/runs?" in path:
                    return {"workflow_runs": [dict(RUN, id=124, created_at=NOW.isoformat()), RUN]}
                return {"state": "active"}
            def pages(self, path, field):
                calls.append(path)
                return JOBS if field == "jobs" else ARTIFACTS
        report = health(self.root, Client(), NOW, "124")
        self.assertEqual(report["checks"][0]["run_id"], 123)
        self.assertIn("actions/runs/123/attempts/2/jobs", calls)
        self.assertEqual(report["checks"][0]["state"], "RUN_VERIFIED")

    def test_pagination_does_not_silently_truncate(self):
        client = GitHub("owner/repo", "private")
        with patch.object(client, "get", return_value={"jobs": [{}] * 100}):
            with self.assertRaisesRegex(EvidenceError, "pagination_limit"):
                client.pages("actions/runs/123/jobs", "jobs")

    def test_invalid_repository_rejected(self):
        for name in ("https://evil.test", "owner/repo?token=x", "../repository", "owner/repo/extra"):
            with self.assertRaises(EvidenceError):
                GitHub(name, "private")

    def test_report_has_execution_links_and_scoped_status(self):
        report = {"kind": "live_workflow_health", "checks": [dict(self_report(), workflow="produce.yml")]}
        rendered = markdown(report, "owner/repo")
        self.assertIn("https://github.com/owner/repo/actions/runs/123", rendered)
        self.assertIn("require separate evidence", rendered)


def self_report():
    return evaluate(MONITOR, [RUN], JOBS, ARTIFACTS, NOW)


class PolicyTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.root = Path(self.directory.name)
        (self.root / ".github/workflows").mkdir(parents=True)
        (self.root / ".github/workflow-health.json").write_text('{"monitors": {}}')

    def workflow(self, text):
        (self.root / ".github/workflows/test.yml").write_text(text)
        return audit(self.root)

    def test_no_implicit_token_permissions_and_no_unbounded_jobs(self):
        report = self.workflow("name: Test\non: push\njobs:\n  test:\n    runs-on: ubuntu-latest\n    steps: []\n")
        self.assertEqual(len(report["errors"]), 2)

    def test_duplicate_yaml_key_is_rejected(self):
        report = self.workflow("on: push\non: pull_request\njobs: {}\npermissions: {}\n")
        self.assertTrue(report["errors"])

    def test_new_schedule_requires_a_monitor(self):
        report = self.workflow("on:\n  schedule:\n    - cron: '0 1 * * *'\npermissions: {}\njobs: {}\n")
        self.assertIn("scheduled workflows must exactly match monitored workflows", report["errors"])

    def test_real_repository_every_workflow_obeys_runtime_and_permission_policy(self):
        report = audit(Path(__file__).resolve().parents[1])
        self.assertEqual(report["errors"], [])
        self.assertGreater(report["workflows"], 100)

    def test_no_scheduled_health_report_can_invoke_models_or_write(self):
        import yaml
        root = Path(__file__).resolve().parents[1]
        data = yaml.safe_load((root/".github/workflows/automation-backbone-watchdog.yml").read_text())
        job = data["jobs"]["workflow-health"]
        self.assertEqual(job["permissions"], {"contents": "read", "actions": "read"})
        self.assertEqual(job["env"]["ALLOW_PAID_AI"], "false")
        self.assertEqual(job["env"]["ALLOW_OUTBOUND_SEND"], "false")


if __name__ == "__main__":
    unittest.main()
