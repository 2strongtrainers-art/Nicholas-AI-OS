"""Pure standard-library tests for the protected development environment."""
from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import dev_agent_smoke
import model_cost_compare


class DevEnvironmentTests(unittest.TestCase):
    def test_devcontainer_points_to_compose_service(self):
        cfg = json.loads((ROOT / ".devcontainer/devcontainer.json").read_text())
        self.assertEqual(cfg["dockerComposeFile"], "compose.yaml")
        self.assertEqual(cfg["service"], "dev")
        self.assertEqual(cfg["remoteUser"], "node")
        self.assertIn("test_dev_environment.py", cfg["postCreateCommand"])

    def test_compose_is_nonprivileged_no_host_socket(self):
        compose = (ROOT / ".devcontainer/compose.yaml").read_text()
        self.assertIn("privileged: false", compose)
        self.assertIn("no-new-privileges:true", compose)
        self.assertIn("ALLOW_PAID_AI: \"false\"", compose)
        self.assertIn("ALLOW_OUTBOUND_SEND: \"false\"", compose)
        self.assertNotIn("/var/run/docker.sock", compose)
        self.assertNotIn("network_mode: host", compose)

    def test_path_escape_and_secret_paths_denied(self):
        for path in ["../.env", "sandbox_proposals/../../.env", ".github/workflows/release.yml", "/etc/passwd", "sandbox_proposals/.env", "sandbox_proposals/secret/.git/config"]:
            self.assertFalse(dev_agent_smoke.gate_proposal(path)["accepted"], path)
        self.assertTrue(dev_agent_smoke.gate_proposal("sandbox_proposals/fixture.md")["accepted"])

    def test_synthetic_receipt_policy(self):
        receipt = dev_agent_smoke.verify()
        self.assertEqual(receipt["status"], "VERIFIED_SYNTHETIC")
        self.assertEqual(receipt["paid_provider_calls"], 0)
        self.assertFalse(receipt["real_agent_executor_verified"])
        self.assertTrue(all(receipt["checks"].values()))

    def test_model_comparison_uses_observed_success_and_rates(self):
        rows = [
            {"model": "candidate_A", "input_tokens": 1_000_000, "output_tokens": 100_000, "input_usd_per_million": "1", "output_usd_per_million": "2", "accepted": True},
            {"model": "candidate_A", "input_tokens": 1_000_000, "output_tokens": 100_000, "input_usd_per_million": "1", "output_usd_per_million": "2", "accepted": False},
            {"model": "candidate_B", "input_tokens": 1_000_000, "output_tokens": 100_000, "input_usd_per_million": "2", "output_usd_per_million": "4", "accepted": True},
        ]
        a, b = model_cost_compare.analyze(rows)
        self.assertEqual((a["model"], a["accepted_tasks"], a["tasks"]), ("candidate_A", 1, 2))
        self.assertEqual(a["total_api_cost_usd"], "2.400000")
        self.assertEqual(a["cost_per_accepted_task_usd"], "2.400000")
        self.assertEqual(b["total_api_cost_usd"], "2.400000")

    def test_model_comparison_rejects_invalid_inputs(self):
        with self.assertRaises(ValueError):
            model_cost_compare.analyze([{"model": "x", "input_tokens": 10, "output_tokens": 0, "input_usd_per_million": "-1", "output_usd_per_million": "1", "accepted": True}])
        with self.assertRaises(ValueError):
            model_cost_compare.analyze([{"model": "x", "input_tokens": 10, "output_tokens": 0, "input_usd_per_million": "1", "output_usd_per_million": "1", "accepted": "yes"}])


if __name__ == "__main__":
    unittest.main()
