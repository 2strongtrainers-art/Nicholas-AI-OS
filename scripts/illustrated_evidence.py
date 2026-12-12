"""Bounded, job-driven diagrams inside evidence_reel_v1. No network or APIs."""
import math
from urllib.parse import urlsplit

from PIL import Image, ImageDraw


def checked_text(value, maximum, name):
    if not isinstance(value, str) or not value.strip() or len(value) > maximum:
        raise ValueError(f'Invalid {name}')
    if any(ord(c) < 32 for c in value):
        raise ValueError(f'Control character in {name}')


def validate(job):
    from render_evidence_reel import font, lines
    if job.get('capture') or job.get('evidence', {}).get('before_image_bytes'):
        raise ValueError('Illustrations cannot claim a website capture or image saving')
    evidence = job.get('evidence', {})
    allowed_kinds = {
        'local_teaching_fixture_not_provider_test',
        'local_structured_output_validation_fixture',
        'local_freshness_gate_fixture',
        'local_public_job_allowlist_fixture',
    }
    if evidence.get('kind') not in allowed_kinds:
        raise ValueError('This illustrated template requires an allowlisted local teaching fixture')
    if evidence.get('network_calls') != 0 or evidence.get('payment_attempts') != 0 or evidence.get('real_customer_data') is not False:
        raise ValueError('Only offline, fictional teaching evidence is supported')
    if evidence.get('kind') in ('local_structured_output_validation_fixture', 'local_freshness_gate_fixture', 'local_public_job_allowlist_fixture') and evidence.get('model_calls') != 0:
        raise ValueError('The local illustration must remain model-free')
    sources = evidence.get('sources', [])
    if not isinstance(sources, list) or not 1 <= len(sources) <= 4:
        raise ValueError('Primary sources are required')
    for source in sources:
        url = urlsplit(source)
        if url.scheme != 'https' or not url.hostname or url.username or url.password or url.query or url.fragment:
            raise ValueError('Sources must be public HTTPS URLs without credentials or query strings')
    checked_text(job.get('brand'), 30, 'brand')
    checked_text(job.get('case_label'), 65, 'case label')
    duration = 0
    if not 4 <= len(job['scenes']) <= 8:
        raise ValueError('Expected four to eight edited scenes')
    draw = ImageDraw.Draw(Image.new('RGB', (1080, 1920)))
    for scene in job['scenes']:
        seconds = scene['seconds']
        if isinstance(seconds, bool) or not isinstance(seconds, (float, int)) or not math.isfinite(seconds) or not 1 <= seconds <= 12:
            raise ValueError('Invalid scene duration')
        duration += seconds
        for field, limit, size, max_lines in [('headline', 80, 84, 3), ('body', 130, 42, 3), ('note', 100, 30, 3), ('source_label', 60, 26, 2)]:
            checked_text(scene.get(field), limit, field)
            wrapped = lines(draw, scene[field], size, 890, field == 'headline')
            if len(wrapped) > max_lines or any(draw.textlength(line, font=font(size, field == 'headline')) > 890 for line in wrapped):
                raise ValueError(f'{field} does not fit the reviewed layout')
        if scene.get('evidence_label') not in ('ILLUSTRATION', 'LOCAL SIMULATION'):
            raise ValueError('Each scene needs an honest visible evidence label')
        kind = scene.get('kind')
        if kind in ('request_reply', 'converge', 'action'):
            cards = scene.get('cards', [])
            if not isinstance(cards, list) or len(cards) != (3 if kind == 'converge' else 2):
                raise ValueError('Wrong card count')
            for card in cards:
                checked_text(card.get('title'), 28, 'card title')
                checked_text(card.get('detail'), 32, 'card detail')
                width = 370 if kind in ('converge', 'request_reply') else 780
                for field in ('title', 'detail'):
                    wrapped = lines(draw, card[field], 33, width, field == 'title')
                    if len(wrapped) > 2 or any(draw.textlength(line, font=font(33, field == 'title')) > width for line in wrapped):
                        raise ValueError('Card text does not fit')
        elif kind == 'comparison':
            if scene['evidence_label'] != 'LOCAL SIMULATION':
                raise ValueError('Simulation graph must be explicitly labeled')
            bars = scene.get('bars', [])
            if len(bars) != 2:
                raise ValueError('Comparison needs two bars')
            for bar in bars:
                checked_text(bar.get('label'), 18, 'bar label')
                value = bar.get('value')
                if type(value) is not int or not 0 <= value <= 10:
                    raise ValueError('Graph requires bounded integer counts')
            checked_text(scene.get('unit'), 24, 'graph unit')
            trace = evidence.get('trace', {})
            if any('trace_key' in bar for bar in bars):
                if not all(isinstance(bar.get('trace_key'), str) and bar['trace_key'].replace('_','').isalnum() for bar in bars):
                    raise ValueError('Comparison trace keys are invalid')
                expected = [trace.get(bar['trace_key']) for bar in bars]
            else:
                expected = [trace.get('objects_after_same_key_retry'), trace.get('objects_with_different_keys')]
            if [bar['value'] for bar in bars] != expected:
                raise ValueError('Graph must match the supplied local trace')
        elif kind == 'window':
            checked_text(scene.get('value'), 10, 'window value')
            checked_text(scene.get('caption'), 45, 'window caption')
        else:
            raise ValueError('Unsupported illustrated scene kind')
    if not 25 <= duration <= 40:
        raise ValueError('Illustrated reels must be 25 to 40 seconds')
    return duration


def frame(job, t):
    from render_evidence_reel import BACKGROUND, EDGE, GOLD, MUTED, WHITE, font, scene_at, text
    image = BACKGROUND.copy()
    d = ImageDraw.Draw(image)
    index, scene, local, start = scene_at(job, t)
    shift = round(18 * math.exp(-local * 8))
    text(d, job['brand'], (90, 94), 30, GOLD)
    d.line((90, 165, 990, 165), fill=EDGE, width=2)
    d.line((90, 165, 90 + round(900 * min(1, t / sum(s['seconds'] for s in job['scenes']))), 165), fill=GOLD, width=4)
    text(d, scene['headline'], (90, 245 + shift), 84, WHITE, 890, True, 10)
    text(d, scene['body'], (90, 580), 42, MUTED, 890, False, 10)
    text(d, scene['evidence_label'], (90, 790), 28, GOLD)

    def card(box, data, accent=False):
        x, y, right, bottom = box
        d.rounded_rectangle(box, radius=24, fill='#1B232C', outline=GOLD if accent else '#44505D', width=2)
        text(d, data['title'], (x+24, y+28), 33, GOLD if accent else WHITE, right-x-48)
        text(d, data['detail'], (x+24, y+115), 33, MUTED, right-x-48, False)

    def arrow(points):
        d.line(points, fill=GOLD, width=5)
        x, y = points[-1]
        before_x, before_y = points[-2]
        if y > before_y:
            d.line((x-10,y-17,x,y,x+10,y-17), fill=GOLD, width=5)
        else:
            d.line((x-17,y-10,x,y,x-17,y+10), fill=GOLD, width=5)

    kind = scene['kind']
    if kind == 'request_reply':
        card((90, 930, 510, 1150), scene['cards'][0])
        card((570, 930, 990, 1150), scene['cards'][1], True)
        arrow([(520, 1030), (560, 1030)])
        d.line((780,1168,780,1320,585,1320), fill=MUTED, width=4)
        d.line((480,1320,300,1320,300,1168), fill=MUTED, width=4)
        d.line((510,1290,550,1350), fill=GOLD, width=6)
        d.line((550,1290,510,1350), fill=GOLD, width=6)
        text(d, 'REPLY LOST', (365, 1400), 40, WHITE, 600)
    elif kind == 'converge':
        card((90, 900, 510, 1125), scene['cards'][0])
        card((570, 900, 990, 1125), scene['cards'][1])
        arrow([(300,1140),(300,1200),(540,1200),(540,1240)])
        arrow([(780,1140),(780,1200),(540,1200),(540,1240)])
        card((280, 1260, 800, 1490), scene['cards'][2], True)
    elif kind == 'comparison':
        text(d, scene['unit'], (90, 880), 32, MUTED, 890, False)
        maximum = max(2, max(b['value'] for b in scene['bars']))
        baseline, scale = 1410, 400/maximum
        for value in range(maximum+1):
            y = baseline-value*scale
            d.line((170,y,990,y), fill=EDGE, width=2)
            text(d, str(value), (105,y-22), 30, MUTED, 60, False)
        grow = min(1, max(0, local/1.3))
        for i, bar in enumerate(scene['bars']):
            x = 240+i*410
            height = round(bar['value']*scale*grow)
            if height:
                d.rounded_rectangle((x,baseline-height,x+240,baseline), radius=12, fill=GOLD if i==0 else '#777F89')
            text(d, str(bar['value']), (x+95,baseline-height-65), 48, WHITE, 150)
            text(d, bar['label'], (x-15,1450), 30, MUTED, 350, False)
    elif kind == 'window':
        d.arc((290, 900, 790, 1400), 285, 635, fill=GOLD, width=13)
        value = scene['value']
        width = d.textlength(value, font=font(112, True))
        text(d, value, ((1080-width)/2,1065), 112, WHITE, 700)
        text(d, scene['caption'], (125,1450), 34, GOLD, 830, False)
    else:
        card((90, 940, 990, 1160), scene['cards'][0], True)
        arrow([(540,1180),(540,1260)])
        card((90, 1290, 990, 1510), scene['cards'][1])
    text(d, scene['note'], (90,1605), 30, MUTED, 890, False, 7)
    text(d, scene['source_label'], (90,1730), 26, GOLD, 890, False, 5)
    text(d, f"{index+1:02} / {len(job['scenes']):02}  ·  {job['case_label']}", (90,1800), 23, MUTED, 900, False)
    return image

