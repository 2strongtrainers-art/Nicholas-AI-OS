from datetime import datetime, timezone, timedelta
from pathlib import Path
import tempfile
import unittest

from scripts.panel_health import audit, freshness

NOW = datetime(2026, 12, 15, 13, tzinfo=timezone.utc)


class PanelHealthTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.write("swarm/PANEL_STATE.md", """## Agent status
| Agent | Status | Last seen | Notes |
| --- | --- | --- | --- |
| Phil (Muse) | ACTIVE | 2026-12-08 | Old claim |
| Hermes | ACTIVE (partial) | 2026-12-08 | Old claim |
| Chief (ChatGPT) | Interactive | 2026-12-14 | Review |
## Workstreams
""")
        self.write("swarm/tasks/intake.md", "Task ID `intake-receipt-20261208`.\nReturn `swarm/results/intake-receipt-20261208/RESULT.md`.")

    def write(self, path, content):
        file = self.root / path
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(content, encoding="utf-8")

    def test_dates_do_not_infer_liveness(self):
        report = audit(self.root, NOW)
        self.assertEqual([a["report_freshness"] for a in report["agents"]],
                         ["STALE", "STALE", "RECENT_REPORT"])
        self.assertTrue(all(a["live_runtime"] == "UNVERIFIED" for a in report["agents"]))

    def test_72_hour_boundary_and_date_precision(self):
        self.assertEqual(freshness((NOW-timedelta(hours=72)).isoformat(), NOW), "RECENT_REPORT")
        self.assertEqual(freshness((NOW-timedelta(hours=72, seconds=1)).isoformat(), NOW), "STALE")
        self.assertEqual(freshness("2026-12-12", NOW), "AGE_UNCERTAIN")

    def test_bad_and_future_dates(self):
        for value in ["", "2026-12-99", "2026-12-16", "2026-12-15T10:00:00"]:
            self.assertEqual(freshness(value, NOW), "UNKNOWN")

    def test_missing_receipt(self):
        r = audit(self.root, NOW)
        self.assertEqual(r["handoffs"][0]["status"], "RESULT_MISSING")
        self.assertEqual(r["end_to_end"], "UNVERIFIED")

    def test_wrong_id(self):
        self.write("swarm/results/intake-receipt-20261208/RESULT.md", "intake-receipt-202612080")
        self.assertEqual(audit(self.root, NOW)["handoffs"][0]["status"], "RESULT_ID_MISMATCH")

    def test_matching_receipt_never_proves_delivery(self):
        self.write("swarm/results/intake-receipt-20261208/RESULT.md", "intake-receipt-20261208 completed")
        handoff = audit(self.root, NOW)["handoffs"][0]
        self.assertEqual(handoff["status"], "RESULT_PRESENT_REVIEW_REQUIRED")
        self.assertEqual(handoff["downstream_acknowledgment"], "UNVERIFIED")

    def test_duplicate_id_fails(self):
        self.write("swarm/tasks/duplicate.md", "Task ID `intake-receipt-20261208`.")
        with self.assertRaises(ValueError):
            audit(self.root, NOW)

    def test_untracked_legacy_task_is_not_guessed(self):
        self.write("swarm/tasks/legacy.md", "Old task with no explicit ID.")
        self.assertEqual(len(audit(self.root, NOW)["handoffs"]), 1)

    def test_plain_path_must_be_exact(self):
        ident = "intake-receipt-20261208"
        rel = f"swarm/results/{ident}/RESULT.md"
        self.write(rel, ident)
        for path, expected in [(rel, "RESULT_PRESENT_REVIEW_REQUIRED"),
                               (rel + ".bak", "EXACT_RESULT_PATH_UNSPECIFIED"),
                               ("other/" + rel, "EXACT_RESULT_PATH_UNSPECIFIED")]:
            self.write("swarm/tasks/intake.md", f"Task ID `{ident}`. File {path} via branch.")
            self.assertEqual(audit(self.root, NOW)["handoffs"][0]["status"], expected)

    def test_missing_seat_unknown(self):
        self.write("swarm/PANEL_STATE.md", "## Agent status\n")
        self.assertTrue(all(a["report_freshness"] == "UNKNOWN" for a in audit(self.root, NOW)["agents"]))


if __name__ == "__main__":
    unittest.main()
