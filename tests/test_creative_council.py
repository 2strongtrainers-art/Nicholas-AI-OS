import copy
import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from chief_of_staff.creative_council import WEIGHTS, preflight, final_review

def packet():
    return {
        "schema": "creative-council-v2", "job_id": "synthetic-01",
        "paid_media_allowed": False, "automatic_publish": False,
        "audience": "Synthetic audience", "objective": "Explain a demo",
        "brand": "Synthetic brand", "route": "fast_reel",
        "budget": {"max_revisions": 2, "max_tool_calls": 12}, "revision": 0,
        "claims": [{"id": "c1", "claim": "Synthetic demonstration only",
                    "source": "fixture", "observed_at": "2026-12-01",
                    "scope": "synthetic", "status": "supported"}],
        "concepts": [
            {"id": str(i), "hook": hook, "narrative": narrative,
             "visual_strategy": visual, "audio_direction": "original tone",
             "payoff": "Demo", "claim_ids": ["c1"]}
            for i, (hook, narrative, visual) in enumerate([
                ("Reveal", "Before and after", "Split screen"),
                ("Question", "Problem and solution", "Cursor walkthrough"),
                ("Challenge", "Three-step test", "Animated diagram")])],
        "selected": "0", "chief_role": 1, "selection_reason": "Best proof",
        "concept_review": {"role": 19, "concept_id": "0", "verdict": "pass",
                           "reviewer_ref": "synthetic-review", "objections_and_resolution": "Fixture"},
        "shots": [{"purpose": "Evidence", "visual": "Synthetic diagram",
                   "source": "fixture", "rights": "original", "edit": "cut",
                   "claim_ids": ["c1"]}]
    }

def review(digest):
    return {
        "job_id": "synthetic-01", "concept_id": "0", "artifact_sha256": digest,
        "role": 19, "reviewer_ref": "fixture-reviewer", "producer_ref": "fixture-producer",
        "actual_artifact_inspected": True, "inspection_notes": "Synthetic structural test, not an editorial assessment",
        "checks": {k: "pass" for k in ("facts", "rights", "privacy", "readability",
                                       "technical", "audio_review", "mobile_review")},
        "scores": {k: {"score": v, "observation": "Synthetic fixture"} for k, v in WEIGHTS.items()}
    }

class CreativeCouncilTests(unittest.TestCase):
    def test_preflight(self):
        self.assertEqual(preflight(packet())["status"], "eligible_for_preview")

    def test_policy_and_budget_fail_closed(self):
        for key, value in [("automatic_publish", True), ("paid_media_allowed", True),
                           ("revision", 3), ("selected", "missing")]:
            p = packet()
            p[key] = value
            with self.subTest(key=key), self.assertRaises(ValueError):
                preflight(p)

    def test_duplicate_concepts_and_unknown_claim(self):
        p = packet()
        p["concepts"][1]["hook"] = " reveal "
        with self.assertRaises(ValueError):
            preflight(p)
        p = packet()
        p["shots"][0]["claim_ids"] = ["invented"]
        with self.assertRaises(ValueError):
            preflight(p)

    def test_rights_and_unresolved_claims_block(self):
        p = packet()
        p["shots"][0]["rights"] = "unknown"
        with self.assertRaises(ValueError):
            preflight(p)
        p = packet()
        p["claims"][0]["status"] = "unverified"
        with self.assertRaises(ValueError):
            preflight(p)

    def test_real_file_binding_and_review_gate(self):
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "demo.bin"
            path.write_bytes(b"synthetic artifact")
            r = review(hashlib.sha256(path.read_bytes()).hexdigest())
            self.assertEqual(final_review(packet(), path, r)["status"], "owner_review_required")
            self.assertFalse(final_review(packet(), path, r)["automatic_publish"])
            r["scores"]["hook"]["score"] = 8
            self.assertEqual(final_review(packet(), path, r)["status"], "revision_required")
            for key, value in [("reviewer_ref", r["producer_ref"]), ("artifact_sha256", "wrong"),
                               ("actual_artifact_inspected", False), ("concept_id", "2")]:
                bad = copy.deepcopy(r)
                bad[key] = value
                with self.subTest(key=key), self.assertRaises(ValueError):
                    final_review(packet(), path, bad)
            bad = copy.deepcopy(r)
            bad["checks"]["privacy"] = "fail"
            with self.assertRaises(ValueError):
                final_review(packet(), path, bad)
            path.write_bytes(b"changed cut")
            with self.assertRaises(ValueError):
                final_review(packet(), path, r)

    def test_cli_reports_blocked_on_invalid_input(self):
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "bad.json"
            path.write_text("{}")
            result = subprocess.run([sys.executable, "-m", "chief_of_staff.creative_council", str(path)],
                                    capture_output=True, text=True)
            self.assertEqual(result.returncode, 2)
            self.assertEqual(json.loads(result.stdout)["status"], "blocked")

if __name__ == "__main__":
    unittest.main()
