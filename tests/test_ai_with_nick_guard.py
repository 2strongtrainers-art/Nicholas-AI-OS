"""Offline checks for the AI With Nick job boundary. No positive media runs."""
import copy
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from ai_with_nick_guard import check_job, load_job

ILLUSTRATED = (
    "faceless-timeout-trap-20261205.json",
    "faceless-valid-json-20261208.json",
    "faceless-audit-freshness-20261210.json",
    "faceless-public-job-allowlist-20261212.json",
)
MARKER = "UNREVIEWED_TEST_MARKER"


class AIWithNickGuardTests(unittest.TestCase):
    def setUp(self):
        self.path = ROOT / "jobs" / ILLUSTRATED[-1]
        self.job = json.loads(self.path.read_text(encoding="utf-8"))

    def reject(self, job):
        with self.assertRaises(ValueError) as error:
            check_job(job)
        self.assertNotIn(MARKER, str(error.exception))

    def test_reviewed_jobs_return_detached_evidence(self):
        for filename in ILLUSTRATED:
            with self.subTest(filename=filename):
                path = ROOT / "jobs" / filename
                expected = json.loads(path.read_text(encoding="utf-8"))
                job = load_job(path)
                self.assertEqual(job, expected)
                clean = check_job(job)
                self.assertEqual(clean, expected["evidence"])
                for key in ("trace", "sources"):
                    self.assertIsNot(clean[key], job["evidence"][key])
                job["evidence"]["trace"]["extra"] = MARKER
                self.assertEqual(clean, expected["evidence"])
                self.reject(job)

    def test_unknown_fields_at_every_job_level(self):
        for path in ((), ("evidence",), ("evidence", "trace"), ("scenes", 0),
                     ("scenes", 0, "cards", 0), ("scenes", 1, "bars", 0)):
            with self.subTest(path=path):
                job = copy.deepcopy(self.job)
                target = job
                for part in path:
                    target = target[part]
                target[MARKER] = "unreviewed"
                self.reject(job)

    def test_wrong_types_sources_copy_and_trace(self):
        changes = {
            "id": lambda j: j.update(workflow_id="ai-with-nick-" + MARKER),
            "filename": lambda j: j.update(output_filename=MARKER + ".mp4"),
            "copy": lambda j: j["scenes"][0].update(body=MARKER),
            "source": lambda j: j["evidence"].update(sources=["https://example.org/" + MARKER]),
            "source type": lambda j: j["evidence"].update(sources=MARKER),
            "count": lambda j: j["evidence"].update(network_calls=False),
            "boolean": lambda j: j["evidence"].update(real_customer_data=0),
            "trace": lambda j: j["evidence"]["trace"].update(fields_received=6),
            "card": lambda j: j["scenes"][0]["cards"][0].update(detail=MARKER),
            "mode": lambda j: j.update(visual_mode="proof"),
            "capture": lambda j: j.update(capture={}),
            "publish": lambda j: j.update(automatic_publish=True),
            "paid": lambda j: j.update(allow_paid_media=True),
        }
        for name, mutate in changes.items():
            with self.subTest(change=name):
                job = copy.deepcopy(self.job)
                mutate(job)
                self.reject(job)

    def test_required_fields_cannot_fall_back_to_other_routes(self):
        for key in ("workflow_id", "visual_mode", "story_type", "automatic_publish",
                    "allow_paid_media", "evidence"):
            with self.subTest(missing=key):
                job = copy.deepcopy(self.job)
                del job[key]
                self.reject(job)

    def test_duplicate_keys_rejected_before_json_can_overwrite_them(self):
        original = json.dumps(self.job)
        with tempfile.TemporaryDirectory() as td:
            candidate = Path(td) / self.path.name
            for key in ("visual_mode", "kind", "headline"):
                with self.subTest(key=key):
                    prefix = json.dumps(key) + ":"
                    duplicate = prefix + json.dumps(MARKER) + "," + prefix
                    candidate.write_text(original.replace(prefix, duplicate, 1), encoding="utf-8")
                    with self.assertRaises(ValueError) as error:
                        load_job(candidate)
                    self.assertNotIn(MARKER, str(error.exception))

    def test_legacy_proof_and_website_pilot_pass_through_without_capture(self):
        pilot = ROOT / "jobs" / "faceless-trivalley-audit-20261130.json"
        expected = json.loads(pilot.read_text(encoding="utf-8"))
        self.assertIsNone(check_job(expected))
        self.assertEqual(load_job(pilot), expected)
        proof = {"workflow_id": "legacy-proof", "request": "offline proof",
                 "created_at": "2026-11-30",
                 "scenes": [{"headline": "Proof", "body": "Example", "seconds": 1}]}
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "legacy.json"
            path.write_text(json.dumps(proof), encoding="utf-8")
            self.assertIsNone(check_job(proof))
            self.assertEqual(load_job(path), proof)

    def test_real_entrypoint_rejects_extras_before_output_or_logging(self):
        self.job["evidence"]["unexpected"] = MARKER
        with tempfile.TemporaryDirectory() as td:
            folder = Path(td)
            path = folder / self.path.name
            path.write_text(json.dumps(self.job), encoding="utf-8")
            # Even a regression cannot start a real encoder in this subprocess.
            for name in ("ffmpeg", "ffprobe"):
                stub = folder / name
                stub.write_text("#!/bin/sh\n: > media_started\nexit 1\n", encoding="utf-8")
                stub.chmod(0o700)
            result = subprocess.run(
                [sys.executable, str(ROOT / "scripts/render_video.py"), str(path)],
                cwd=td, env={**os.environ, "PATH": td}, timeout=10,
                capture_output=True, text=True,
            )
            self.assertNotEqual(result.returncode, 0)
            self.assertNotIn(MARKER, result.stdout + result.stderr)
            self.assertNotIn("ModuleNotFoundError", result.stderr)
            self.assertFalse((folder / "output").exists())
            self.assertFalse((folder / "media_started").exists())


if __name__ == "__main__":
    unittest.main()
