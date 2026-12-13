"""Delivery contract tests using temporary headers only. No rendering."""
import hashlib
import json
import os
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from ai_with_nick_delivery import srt_bytes, verify_delivery

JOB = ROOT / 'jobs/faceless-public-job-allowlist-20261212.json'
CLOUD = dict(GITHUB_SHA='a'*40, GITHUB_RUN_ID='1234', GITHUB_RUN_ATTEMPT='1',
             GITHUB_WORKFLOW='Render AI OS Video')


def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


class DeliveryTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        env = patch.dict(os.environ, CLOUD, GITHUB_ACTIONS='true')
        env.start()
        self.addCleanup(env.stop)
        self.output = out = Path(temp.name).resolve() / 'output'
        job = json.loads(JOB.read_text())
        video = out / job['output_filename']
        cover, cues = out / (video.stem + '_Cover.png'), video.with_suffix('.srt')
        sheet = out / ('evidence-' + JOB.stem) / 'contact-sheet.png'
        self.manifest = video.with_suffix('.manifest.json')
        self.files = [video, cover, cues, sheet, self.manifest]
        sheet.parent.mkdir(parents=True)
        video.write_bytes(b'\0\0\0\x20ftypisom')
        for path, height in ((cover, 1920), (sheet, 1280)):
            path.write_bytes(b'\x89PNG\r\n\x1a\n\0\0\0\rIHDR' + struct.pack('>II', 1080, height))
        cues.write_bytes(srt_bytes(job['scenes']))
        self.receipt = {
            'workflow_id': job['workflow_id'], 'visual_mode': job['visual_mode'], 'story_type': job['story_type'],
            'automatic_publish': False, 'allow_paid_media': False, 'paid_media_calls': 0, 'qa': 'passed',
            'render': dict(output='output/'+video.name, width=1080, height=1920, fps=30, duration_seconds=34.0,
                           has_video=True, has_audio=True, narration=False, audio='Original synthesized score and edit cues'),
            'capture': dict(performed=False, reason='Offline illustration; no website or provider API access',
                            formSubmitted=False, hasPrivateData=False),
            'source': job['evidence']['sources'], 'evidence': job['evidence'], 'cloud': CLOUD,
            'limitations': ['Not yet viewed on a physical iPhone.', 'No social account or public post created.',
                            'Automated media checks do not replace editorial review.'],
            'sha256': digest(video), 'cover_sha256': digest(cover), 'srt_sha256': digest(cues),
            'contact_sheet_sha256': digest(sheet),
        }
        self.manifest.write_text(json.dumps(self.receipt))

    def cli(self):
        return subprocess.run([sys.executable, ROOT/'scripts/ai_with_nick_delivery.py', JOB],
                              cwd=self.output.parent, capture_output=True, text=True)

    def test_exact_five_paths_and_timed_cues(self):
        (self.output / 'unrelated.mp4').write_bytes(b'stale')
        self.assertEqual(verify_delivery(JOB, self.output), self.files)
        result = self.cli()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.splitlines(), [str(p.relative_to(self.output.parent)) for p in self.files])
        text = self.files[2].read_text()
        self.assertIn('00:00:20,000 --> 00:00:22,567\nTwo fields pass', text)
        self.assertIn('00:00:22,567 --> 00:00:28,000\nAdding customer_email', text)
        self.assertIn('00:00:31,000 --> 00:00:34,000\nIt checks names only.\nA URL can hide a token.', text)

    def test_changed_bytes_and_rehashed_wrong_subtitles(self):
        for path in self.files[:-1]:
            original = path.read_bytes()
            path.write_bytes(original+b'!')
            with self.subTest(path=path.name), self.assertRaises(ValueError):
                verify_delivery(JOB, self.output)
            path.write_bytes(original)
        self.files[2].write_text('incorrect captions')
        self.manifest.write_text(json.dumps(dict(self.receipt, srt_sha256=digest(self.files[2]))))
        with self.assertRaises(ValueError):
            verify_delivery(JOB, self.output)

    def test_extra_nested_missing_duplicate_or_wrongly_typed_fields(self):
        r = self.receipt
        for change in [dict(extra='unexpected'), dict(evidence=dict(r['evidence'], extra=True)),
                       dict(cloud=dict(CLOUD, GITHUB_RUN_ID='4321')), dict(automatic_publish=0),
                       dict(render=dict(r['render'], narration=True)), dict(allow_paid_media=True)]:
            self.manifest.write_text(json.dumps(dict(r, **change)))
            with self.subTest(key=list(change)), self.assertRaises(ValueError):
                verify_delivery(JOB, self.output)
        self.manifest.write_text('{"qa":"hidden-data",' + json.dumps(r)[1:])
        result = self.cli()
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(result.stdout, '')
        self.assertEqual(result.stderr.strip(), 'Delivery verification failed')

    def test_missing_digest_and_symlink_even_to_identical_bytes(self):
        original = self.manifest.read_bytes()
        del self.receipt['srt_sha256']
        self.manifest.write_text(json.dumps(self.receipt))
        with self.assertRaises(ValueError):
            verify_delivery(JOB, self.output)
        self.manifest.write_bytes(original)
        sheet = self.files[3]
        old = sheet.parent.rename(self.output / 'another-job')
        sheet.parent.symlink_to(old, target_is_directory=True)
        with self.assertRaises(ValueError):
            verify_delivery(JOB, self.output)

    def test_cloud_fields_cannot_be_erased(self):
        with patch.dict(os.environ, {'GITHUB_ACTIONS': 'true'}, clear=True):
            with self.assertRaises(ValueError):
                verify_delivery(JOB, self.output)
        self.receipt['cloud'] = dict.fromkeys(CLOUD)
        self.manifest.write_text(json.dumps(self.receipt))
        with patch.dict(os.environ, clear=True):
            self.assertEqual(verify_delivery(JOB, self.output), self.files)
