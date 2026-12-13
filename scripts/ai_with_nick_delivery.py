"""Verify the five files for one illustrated job before logging or uploading."""
import hashlib
import json
import os
import re
import sys
from pathlib import Path

from ai_with_nick_guard import canonical, check_job, load_job


def srt_bytes(scenes):
    def stamp(t):
        ms = round(t * 1000)
        return f'{ms//3600000:02}:{ms//60000%60:02}:{ms//1000%60:02},{ms%1000:03}'

    def add(start, end, copy):
        cues.append(f'{len(cues)+1}\n{stamp(start)} --> {stamp(end)}\n{copy}\n')

    cues, start = [], 0
    field_demo = (len(scenes) == 6 and
                  [b.get('trace_key') for b in scenes[1].get('bars', [])] ==
                  ['raw_export_fields', 'allowlist_export_fields'])
    for i, scene in enumerate(scenes):
        end = start + scene['seconds']
        if field_demo and i == 4:
            # BLOCKED appears on frame 77 of this scene at 30 frames per second.
            reveal = start + 77 / 30
            add(start, reveal, 'Two fields pass the local check.')
            add(reveal, end, 'Adding customer_email as a third field\nblocks the handoff in this test.')
        elif field_demo and i == 5:
            add(start, end-3, 'Ask to see the test that blocks\nan extra field.')
            add(end-3, end, 'It checks names only.\nA URL can hide a token.')
        else:
            add(start, end, f'{scene["headline"]}\n{scene["body"]}')
        start = end
    return '\n'.join(cues).encode('utf-8')


def _cloud():
    patterns = {'GITHUB_SHA': '[0-9a-f]{40}', 'GITHUB_RUN_ID': '[1-9][0-9]*',
                'GITHUB_RUN_ATTEMPT': '[1-9][0-9]*', 'GITHUB_WORKFLOW': 'Render AI OS Video'}
    cloud = {key: os.getenv(key) for key in patterns}
    if os.getenv('GITHUB_ACTIONS') == 'true' or any(v is not None for v in cloud.values()):
        if not all(re.fullmatch(patterns[k], v or '') for k, v in cloud.items()):
            raise ValueError('Incomplete or unexpected workflow identity')
    return cloud


def _regular(path):
    if path.resolve(strict=True) != path.absolute() or not path.is_file() or path.stat().st_nlink != 1:
        raise ValueError('Expected an unlinked regular file')


def _unique(pairs):
    data = dict(pairs)
    if len(data) != len(pairs):
        raise ValueError('Duplicate receipt field')
    return data


def verify_delivery(job_path: Path, output: Path) -> list[Path]:
    """Return literal paths only. Never scan the output directory or accept globs."""
    job_path, output = Path(job_path), Path(output)
    _regular(job_path)
    job = load_job(job_path)
    evidence = check_job(job)  # Pins the complete job, including its output filename.
    if (evidence is None or not re.fullmatch(r'[A-Za-z0-9_-][A-Za-z0-9_.-]*\.json', job_path.name)
            or not re.fullmatch(r'[A-Za-z0-9_-][A-Za-z0-9_.-]*\.mp4', job['output_filename'])):
        raise ValueError('Expected a named illustrated job')

    video = output / job['output_filename']
    cover = output / (video.stem + '_Cover.png')
    cues = video.with_suffix('.srt')
    sheet = output / ('evidence-' + job_path.stem) / 'contact-sheet.png'
    manifest = video.with_suffix('.manifest.json')
    paths = [video, cover, cues, sheet, manifest]
    for path in paths:
        _regular(path)
    if cues.read_bytes() != srt_bytes(job['scenes']):
        raise ValueError('Subtitles differ from the job')
    with video.open('rb') as stream:
        if stream.read(8)[4:] != b'ftyp':
            raise ValueError('Expected MP4')
    for path, height in ((cover, 1920), (sheet, 1280)):
        with path.open('rb') as stream:
            if stream.read(24) != b'\x89PNG\r\n\x1a\n\0\0\0\rIHDR' + (1080).to_bytes(4, 'big') + height.to_bytes(4, 'big'):
                raise ValueError('Unexpected image format or dimensions')

    expected = {
        'workflow_id': job['workflow_id'], 'visual_mode': 'evidence_reel_v1',
        'story_type': 'illustrated_workflow_v1', 'automatic_publish': False,
        'allow_paid_media': False, 'paid_media_calls': 0, 'qa': 'passed',
        'render': {'output': 'output/' + video.name, 'width': 1080, 'height': 1920, 'fps': 30,
                   'duration_seconds': float(sum(s['seconds'] for s in job['scenes'])),
                   'has_video': True, 'has_audio': True, 'narration': False,
                   'audio': 'Original synthesized score and edit cues'},
        'capture': {'performed': False, 'reason': 'Offline illustration; no website or provider API access',
                    'formSubmitted': False, 'hasPrivateData': False},
        'source': evidence['sources'], 'evidence': evidence, 'cloud': _cloud(),
        'limitations': ['Not yet viewed on a physical iPhone.', 'No social account or public post created.',
                        'Automated media checks do not replace editorial review.'],
    }
    for key, path in [('sha256', video), ('cover_sha256', cover), ('srt_sha256', cues), ('contact_sheet_sha256', sheet)]:
        expected[key] = hashlib.sha256(path.read_bytes()).hexdigest()
    receipt = json.loads(manifest.read_text(encoding='utf-8'), object_pairs_hook=_unique)
    # Compare typed values too. Python dict equality alone would accept 0 for false.
    if canonical(receipt) != canonical(expected):
        raise ValueError('Unexpected delivery metadata or file digest')
    return paths


if __name__ == '__main__':
    try:
        _, job_file = sys.argv
        files = verify_delivery(Path(job_file), Path('output'))
    except Exception:
        sys.exit('Delivery verification failed')
    print(*files, sep='\n')
