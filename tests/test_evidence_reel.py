import copy
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from render_evidence_reel import validate,frame

class EvidenceReelTests(unittest.TestCase):
    def setUp(self):
        self.job=json.loads((ROOT/'jobs/faceless-trivalley-audit-20261130.json').read_text())

    def test_publication_and_paid_media_remain_off(self):
        for key in ['automatic_publish','allow_paid_media']:
            changed=copy.deepcopy(self.job);changed[key]=True
            with self.assertRaises(ValueError):validate(changed)

    def test_rejects_non_owner_capture_and_output_traversal(self):
        changed=copy.deepcopy(self.job);changed['capture']['target']='arbitrary-site'
        with self.assertRaises(ValueError):validate(changed)
        changed=copy.deepcopy(self.job);changed['output_filename']='../elsewhere.mp4'
        with self.assertRaises(ValueError):validate(changed)

    def test_rejects_false_byte_saving_and_unreadable_text(self):
        changed=copy.deepcopy(self.job);changed['evidence']['after_image_bytes']=changed['evidence']['before_image_bytes']+1
        with self.assertRaises(ValueError):validate(changed)
        changed=copy.deepcopy(self.job);changed['scenes'][0]['headline']='x'*81
        with self.assertRaises(ValueError):validate(changed)

    def test_all_review_frames_have_correct_mobile_dimensions(self):
        self.assertEqual(validate(self.job),32.0)
        for time in [1,6,13,20,25,30]:
            self.assertEqual(frame(self.job,time).size,(1080,1920))

    def test_existing_proof_jobs_still_render_without_evidence_fields(self):
        with tempfile.TemporaryDirectory() as td:
            path=Path(td);job=path/'legacy.json'
            job.write_text(json.dumps({'workflow_id':'backcompat-test','request':'offline proof','created_at':'2026-11-30','scenes':[{'headline':'Legacy proof','body':'No external APIs.','seconds':.5}]}))
            subprocess.run([sys.executable,str(ROOT/'scripts/render_video.py'),str(job)],cwd=path,check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
            manifest=json.loads((path/'output/legacy.manifest.json').read_text())
            self.assertTrue(manifest['proof_mode']);self.assertEqual(manifest['qa'],'passed')

if __name__=='__main__':unittest.main()
