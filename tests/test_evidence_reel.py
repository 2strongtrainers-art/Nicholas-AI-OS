import copy
import json
import subprocess
import sys
import tempfile
import unittest
import re
import os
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

    def test_workflow_selects_an_added_job_on_a_merge_commit(self):
        workflow=(ROOT/'.github/workflows/render-video.yml').read_text()
        assignment=re.search(r'JOB_PATH=\$\(git [\s\S]+?\|\| true\)',workflow).group(0)
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)
            def git(*args):
                return subprocess.check_output(['git','-C',td,*args],text=True).strip()
            git('init','-q','-b','main');git('config','user.name','Selector test');git('config','user.email','selector@example.invalid')
            (p/'base').write_text('base');git('add','.');git('commit','-qm','base')
            git('checkout','-qb','feature');(p/'jobs').mkdir();(p/'jobs/case.json').write_text('{}')
            git('add','.');git('commit','-qm','job');git('checkout','-q','main');git('merge','--no-ff','-qm','merge','feature')
            result=subprocess.check_output(['bash','-c',assignment+'\nprintf "%s" "$JOB_PATH"'],cwd=td,env={**os.environ,'GITHUB_SHA':git('rev-parse','HEAD')},text=True)
            self.assertEqual(result,'jobs/case.json')

if __name__=='__main__':unittest.main()
