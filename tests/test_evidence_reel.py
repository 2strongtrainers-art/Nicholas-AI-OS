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
from retry_teaching_fixture import run as teaching_fixture
from structured_output_teaching_fixture import run as structured_output_fixture
from freshness_gate_teaching_fixture import run as freshness_gate_fixture
from public_job_allowlist_teaching_fixture import allowed_export, validate_export, run as public_job_allowlist_fixture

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


class IllustratedWorkflowTests(unittest.TestCase):
    def setUp(self):
        self.job=json.loads((ROOT/'jobs/faceless-timeout-trap-20261205.json').read_text())

    def test_trace_is_reproducible_and_graph_uses_actual_local_counts(self):
        self.assertEqual(self.job['evidence']['trace'],teaching_fixture())
        self.assertEqual(validate(self.job),34)
        changed=copy.deepcopy(self.job);changed['scenes'][3]['bars'][0]['value']=0
        with self.assertRaises(ValueError):validate(changed)

    def test_rejects_unlabeled_or_misrepresented_evidence(self):
        mutations=[
            lambda j:j.update(capture={'target':'trivalley-local-application'}),
            lambda j:j['evidence'].update(network_calls=1),
            lambda j:j['scenes'][3].update(evidence_label='ILLUSTRATION'),
            lambda j:j['evidence'].update(sources=['https://example.invalid/?token=private']),
            lambda j:j.update(story_type='unknown'),
            lambda j:j['scenes'][0].update(seconds=float('nan')),
            lambda j:j['scenes'][0].update(headline='W'*80),
            lambda j:j.update(output_filename='../escape.mp4'),
            lambda j:j.update(automatic_publish=True),
            lambda j:j.update(allow_paid_media=True),
        ]
        for mutate in mutations:
            with self.subTest(mutation=mutate):
                changed=copy.deepcopy(self.job);mutate(changed)
                with self.assertRaises(ValueError):validate(changed)

    def test_actual_entrypoint_renders_without_capture_or_audit_evidence(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td);job=p/'illustration.json'
            job.write_text(json.dumps(self.job))
            # No capture.json, browser, provider client or image-byte fields exist.
            subprocess.run([sys.executable,str(ROOT/'scripts/render_video.py'),str(job)],cwd=p,check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
            manifest=json.loads((p/'output/AI_With_Nick_Timeout_Trap_2026-12-05.manifest.json').read_text())
            self.assertEqual(manifest['qa'],'passed')
            self.assertFalse(manifest['capture']['performed'])
            self.assertFalse(manifest['render']['narration'])
            self.assertEqual(manifest['render']['duration_seconds'],34)
            self.assertEqual(len(manifest['sha256']),64)
            self.assertEqual(len(manifest['cover_sha256']),64)
            self.assertTrue((p/'output/evidence-illustration/contact-sheet.png').is_file())


class StructuredOutputIllustrationTests(unittest.TestCase):
    def setUp(self):
        self.job=json.loads((ROOT/'jobs/faceless-valid-json-20261208.json').read_text())

    def test_trace_is_reproducible_and_two_gate_chart_is_exact(self):
        self.assertEqual(self.job['evidence']['trace'],structured_output_fixture())
        self.assertEqual(validate(self.job),34)
        bars=self.job['scenes'][1]['bars']
        self.assertEqual(
            [bar['value'] for bar in bars],
            [self.job['evidence']['trace'][bar['trace_key']] for bar in bars],
        )

    def test_rejects_model_calls_or_unverified_graph_counts(self):
        changed=copy.deepcopy(self.job);changed['evidence']['model_calls']=1
        with self.assertRaises(ValueError):validate(changed)
        changed=copy.deepcopy(self.job);changed['scenes'][1]['bars'][1]['value']=1
        with self.assertRaises(ValueError):validate(changed)

    def test_actual_entrypoint_renders_private_text_led_film(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td);job=p/'valid-json.json'
            job.write_text(json.dumps(self.job))
            subprocess.run([sys.executable,str(ROOT/'scripts/render_video.py'),str(job)],cwd=p,check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
            manifest=json.loads((p/'output/AI_With_Nick_Valid_JSON_2026-12-08.manifest.json').read_text())
            self.assertEqual(manifest['qa'],'passed')
            self.assertFalse(manifest['capture']['performed'])
            self.assertFalse(manifest['render']['narration'])
            self.assertEqual(manifest['render']['duration_seconds'],34)
            self.assertEqual(len(manifest['sha256']),64)
            self.assertEqual(len(manifest['cover_sha256']),64)
            self.assertTrue((p/'output/evidence-valid-json/contact-sheet.png').is_file())


class FreshnessGateIllustrationTests(unittest.TestCase):
    def setUp(self):
        self.job=json.loads((ROOT/'jobs/faceless-audit-freshness-20261210.json').read_text())

    def test_trace_is_reproducible_and_freshness_chart_is_exact(self):
        self.assertEqual(self.job['evidence']['trace'],freshness_gate_fixture())
        self.assertEqual(validate(self.job),34)
        bars=self.job['scenes'][1]['bars']
        self.assertEqual(
            [bar['value'] for bar in bars],
            [self.job['evidence']['trace'][bar['trace_key']] for bar in bars],
        )

    def test_rejects_model_calls_or_unverified_graph_counts(self):
        changed=copy.deepcopy(self.job);changed['evidence']['model_calls']=1
        with self.assertRaises(ValueError):validate(changed)
        changed=copy.deepcopy(self.job);changed['scenes'][1]['bars'][1]['value']=2
        with self.assertRaises(ValueError):validate(changed)

    def test_actual_entrypoint_renders_private_text_led_film(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td);job=p/'audit-freshness.json'
            job.write_text(json.dumps(self.job))
            subprocess.run([sys.executable,str(ROOT/'scripts/render_video.py'),str(job)],cwd=p,check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
            manifest=json.loads((p/'output/AI_With_Nick_Audit_Freshness_2026-12-10.manifest.json').read_text())
            self.assertEqual(manifest['qa'],'passed')
            self.assertFalse(manifest['capture']['performed'])
            self.assertFalse(manifest['render']['narration'])
            self.assertEqual(manifest['render']['duration_seconds'],34)
            self.assertEqual(len(manifest['sha256']),64)
            self.assertEqual(len(manifest['cover_sha256']),64)
            self.assertTrue((p/'output/evidence-audit-freshness/contact-sheet.png').is_file())


class PublicJobAllowlistIllustrationTests(unittest.TestCase):
    def setUp(self):
        self.job=json.loads((ROOT/'jobs/faceless-public-job-allowlist-20261212.json').read_text())

    def test_filter_wide_input_then_reject_bad_output(self):
        expected = {'task': 'summarize', 'public_url': 'https://example.com/'}
        self.assertEqual(allowed_export({**expected, 'other': 1}), expected)
        validate_export(expected)
        for extra in ['customer_email', 'api_token', 'other', 'Task']:
            with self.subTest(extra=extra), self.assertRaises(ValueError):
                validate_export({**expected, extra: None})
        for invalid in [None, list(expected), {}, {'task': 'summarize'}, {'public_url': ''}]:
            with self.subTest(invalid=invalid):
                with self.assertRaises(ValueError):
                    validate_export(invalid)
                with self.assertRaises(ValueError):
                    allowed_export(invalid)

    def test_field_story_rejects_mislabeled_proof(self):
        for index, field, value in [(4, 'detail', 'PASS'), (2, 'title', 'email')]:
            changed = copy.deepcopy(self.job)
            changed['scenes'][index]['cards'][1][field] = value
            with self.subTest(scene=index), self.assertRaises(ValueError):
                validate(changed)

    def test_render_rechecks_evidence_independently(self):
        for key, value in [('extra_field_rejected', False), ('missing_field_rejected', False),
                           ('candidate_fields', 2), ('raw_export_fields', 7)]:
            changed=copy.deepcopy(self.job)
            changed['evidence']['trace'][key]=value
            if key=='raw_export_fields':
                changed['scenes'][1]['bars'][0]['value']=value
            with self.subTest(key=key), self.assertRaises(ValueError):
                validate(changed)

    def test_private_offline_only(self):
        for flag in ['automatic_publish', 'allow_paid_media', 'capture']:
            with self.subTest(flag=flag), self.assertRaises(ValueError):
                validate({**self.job, flag: True})

    def test_trace_is_reproducible_and_allowlist_chart_is_exact(self):
        self.assertEqual(self.job['evidence']['trace'],public_job_allowlist_fixture())
        self.assertEqual(validate(self.job),34)
        bars=self.job['scenes'][1]['bars']
        self.assertEqual(
            [bar['value'] for bar in bars],
            [self.job['evidence']['trace'][bar['trace_key']] for bar in bars],
        )

    def test_rejects_model_calls_or_unverified_graph_counts(self):
        changed=copy.deepcopy(self.job);changed['evidence']['model_calls']=1
        with self.assertRaises(ValueError):validate(changed)
        changed=copy.deepcopy(self.job);changed['scenes'][1]['bars'][1]['value']=3
        with self.assertRaises(ValueError):validate(changed)

    def test_actual_entrypoint_renders_private_text_led_film(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td);job=p/'public-job-allowlist.json'
            job.write_text(json.dumps(self.job))
            subprocess.run([sys.executable,str(ROOT/'scripts/render_video.py'),str(job)],cwd=p,check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
            manifest=json.loads((p/'output/AI_With_Nick_Public_Job_Allowlist_2026-12-12_v2.manifest.json').read_text())
            self.assertEqual(manifest['qa'],'passed')
            self.assertFalse(manifest['capture']['performed'])
            self.assertFalse(manifest['render']['narration'])
            self.assertEqual(manifest['render']['duration_seconds'],34)
            self.assertEqual(len(manifest['sha256']),64)
            self.assertEqual(len(manifest['cover_sha256']),64)
            self.assertTrue((p/'output/evidence-public-job-allowlist/contact-sheet.png').is_file())

if __name__=='__main__':unittest.main()

