"""Exercise the production selector and git index using only fictional inputs."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
GUARD = ROOT / 'scripts/ai_with_nick_guard.py'
WORKFLOW = (ROOT / '.github/workflows/render-video.yml').read_text()
JOB = Path('jobs/faceless-public-job-allowlist-20261212.json')


class RoutingTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.git('init', '-q')
        self.git('config', 'user.name', 'Offline check')
        self.git('config', 'user.email', 'check@example.invalid')
        self.git('commit', '--allow-empty', '-qm', 'before')
        self.path = self.root / JOB
        self.path.parent.mkdir()
        self.good = (ROOT / JOB).read_bytes()
        self.path.write_bytes(self.good)
        altered = json.loads(self.good)
        altered['evidence']['unexpected'] = 'OFFLINE_MARKER'
        self.bad = json.dumps(altered).encode()

    def git(self, *args):
        return subprocess.check_output(['git', *args], cwd=self.root, text=True, timeout=10).strip()

    def test_precommit_checks_staged_copy(self):
        def staged():
            return subprocess.run([sys.executable, GUARD, '--staged'], cwd=self.root,
                                  capture_output=True, text=True, timeout=10)
        self.path.write_bytes(self.bad)
        self.git('add', str(JOB))
        self.path.write_bytes(self.good)
        bad = staged()
        self.assertNotEqual(bad.returncode, 0)
        self.assertNotIn('OFFLINE_MARKER', bad.stdout + bad.stderr)
        self.git('add', str(JOB))
        self.path.write_bytes(self.bad)
        self.assertEqual(staged().returncode, 0)

    def test_real_selection_before_capture_render_and_upload(self):
        # Execute the workflow selector exactly as checked in.
        selector = WORKFLOW.split('      - name: Select job file\n', 1)[1]
        selector = selector.split('        run: |\n', 1)[1].split('\n      - name:', 1)[0]
        (self.root / 'scripts').symlink_to(ROOT / 'scripts', target_is_directory=True)
        self.git('add', str(JOB))
        self.git('commit', '-qm', 'maintenance\n\nAI-With-Nick: checks-only')
        output = self.root / 'outputs'

        def select(event):
            output.write_text('')
            env = dict(os.environ, GITHUB_EVENT_NAME=event, REQUESTED_JOB_PATH=str(JOB),
                       GITHUB_SHA=self.git('rev-parse', 'HEAD'), GITHUB_OUTPUT=str(output))
            result = subprocess.run(['bash', '-c', selector], cwd=self.root, env=env,
                                    capture_output=True, text=True, timeout=10)
            return result, output.read_text().splitlines()

        result, outputs = select('push')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(outputs, ['skip=true'])
        result, outputs = select('workflow_dispatch')
        self.assertEqual(result.returncode, 0, result.stderr)
        for line in ('mode=evidence_reel_v1', 'illustrated=true', 'capture=false', 'skip=false'):
            self.assertIn(line, outputs)
        self.path.write_bytes(self.bad)
        result, outputs = select('workflow_dispatch')
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(outputs, [])
        self.assertNotIn('OFFLINE_MARKER', result.stdout + result.stderr)
        self.assertIn('path: ${{ steps.delivery.outputs.files }}', WORKFLOW)
        self.assertIn("steps.job.outputs.illustrated != 'true'", WORKFLOW)
