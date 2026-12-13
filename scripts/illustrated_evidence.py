"""Bounded, job-driven diagrams inside evidence_reel_v1. No network or APIs."""
import json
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
    if evidence['kind'] == 'local_public_job_allowlist_fixture':
        from public_job_allowlist_teaching_fixture import run
        trace = run()
        # A stored trace and a chart can agree with each other and both be wrong.
        if json.dumps(trace, sort_keys=True) != json.dumps(evidence.get('trace'), sort_keys=True):
            raise ValueError('Field counts and rejection tests must match the offline fixture')
        scenes = job['scenes']
        if [s['kind'] for s in scenes] != ['action', 'comparison'] + ['action'] * 4:
            raise ValueError('Expected the six reviewed field-check scenes')
        if [b.get('trace_key') for b in scenes[1]['bars']] != ['raw_export_fields', 'allowlist_export_fields']:
            raise ValueError('Unexpected field comparison')
        if scenes[4]['cards'] != [
                {'title': f"{trace['allowlist_export_fields']} fields", 'detail': 'PASS'},
                {'title': f"{trace['candidate_fields']} fields", 'detail': 'BLOCKED'}]:
            raise ValueError('The pass and block labels must match the verified example')
        if ([c['title'] for c in scenes[2]['cards']] != trace['allowed_fields']
                or [s['evidence_label'] for s in scenes[1:5]] != ['LOCAL SIMULATION'] * 4):
            raise ValueError('Keep the demonstrated keys and local evidence labels')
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
    if job['evidence']['kind'] == 'local_public_job_allowlist_fixture':
        _field_story(d, job, index, local, t)
        return image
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



def _field_story(d, job, index, local, t):
    """Keep the working example and its proof inside the central phone area."""
    from render_evidence_reel import EDGE, GOLD, MUTED, WHITE, font, lines, text
    scene = job['scenes'][index]
    trace = job['evidence']['trace']
    cards = scene.get('cards')
    width = 860
    left, right = 90, 950

    def write(copy, x, y, size, color=WHITE, bold=True, limit=width, count=1):
        wrapped = lines(d, copy, size, limit, bold)
        if len(wrapped) > count or any(d.textlength(r, font=font(size, bold)) > limit for r in wrapped):
            raise ValueError('Copy exceeds the field example layout')
        text(d, copy, (x, y), size, color, limit, bold, 9)

    def reveal(delay):
        return 1 - (1 - min(1, max(0, (local-delay)/.42))) ** 3

    def panel(y, height, accent=False):
        d.rounded_rectangle((left, y, right, y+height), radius=28, fill='#1B232C',
                            outline=GOLD if accent else EDGE, width=3)

    write(job['brand'], left, 170, 34, GOLD)
    write(f'{index+1:02} / 06', 805, 170, 32, MUTED)
    d.line((left, 242, right, 242), fill=EDGE, width=4)
    progress = t / sum(s['seconds'] for s in job['scenes'])
    d.line((left, 242, left+round(width*progress), 242), fill=GOLD, width=5)
    y = 383 if index == 0 else 335
    # Keep the emphasis phrase together on small screens.
    headline = lines(d, scene['headline'], 84, 735 if index in (0, 1) else width)
    if index == 0 and scene['headline'].endswith(' too much.'):
        headline = lines(d, scene['headline'][:-len(' too much.')], 84, width) + ['too much.']
    if len(headline) > 3:
        raise ValueError('Too many title lines')
    for row, copy in enumerate(headline):
        color = GOLD if row == len(headline)-1 and row else WHITE
        write(copy, left, y+row*94+round(14*(1-reveal(0))), 84, color)
    body_y = 720 if index == 0 else 485 + (len(headline)-1)*94
    write(scene['body'], left, body_y, 53, WHITE, False, count=3)
    write(scene['evidence_label'] + '   /   ' + job['case_label'], left, 1540, 30, GOLD)
    if index == 0:
        for i, (name, key) in enumerate(zip(cards, ('fields_received','allowlist_export_fields'))):
            x = left + i*510
            write(str(trace[key]), x+16, 937, 212, GOLD if i else WHITE)
            write(name['title'].upper(), x+5, 1205, 38, MUTED)
        end = 320 + round(176*reveal(.18))
        d.line((320, 1070, end, 1070), fill=GOLD, width=10)
        d.line((end-33,1037,end,1070,end-33,1103), fill=GOLD, width=10)
    elif index == 1:
        maximum = max(b['value'] for b in scene['bars'])
        for i, bar in enumerate(scene['bars']):
            y = 905 + 240*i
            write(bar['label'], left, y, 48, WHITE, False)
            write(str(bar['value']), 866, y-12, 60, GOLD if i else WHITE)
            d.rounded_rectangle((left,y+88,right,y+162), radius=10, fill=EDGE)
            length = round(width*bar['value']/maximum*reveal(.16+i*.38))
            if length > 1:
                d.rounded_rectangle((left,y+88,left+length,y+162), radius=min(10,length//2),
                                    fill=GOLD if i else MUTED)
        write(scene['unit'] + '   /   ' + scene['note'].upper(), left, 1380, 34, MUTED)
    elif index == 2:
        for i, card in enumerate(cards):
            y = 877 + 265*i + round(38*(1-reveal(.2+i*.5)))
            panel(y, 232, True)
            write(card['title'], 130, y+28, 54, GOLD)
            write(card['detail'], 130, y+119, 44, WHITE, False, 782)
    elif index == 3:
        for i, key in enumerate(trace['removed_fields']):
            y = 917 + 150*i
            f = reveal(.25+i*.62)
            write(key, 187, y, 51, MUTED if f == 1 else WHITE)
            if f:
                for sign in (-1, 1):
                    d.line((100, y+31-19*sign, 100+38*f, y+31+(38*f-19)*sign), fill=GOLD, width=6)
        write(scene['note'], left, 1410, 42, GOLD, False)
    elif index == 4:
        for i, card in enumerate(cards):
            if i and local < 1.65:
                continue
            y = 886 + 265*i + round(35*(1-reveal(1.65 if i else 0)))
            panel(y, 238, bool(i))
            label = '+ ' + trace['added_field'] if i else ' + '.join(trace['allowed_fields'])
            write(label, 130, y+30, 46, WHITE, False, 780)
            write(card['title'].upper(), 130, y+128, 37, MUTED)
            if not i or local >= 2.55:
                write(card['detail'], 563, y+102, 62, GOLD if i else WHITE, True, 360)
    else:
        panel(949, 368, True)
        for i, card in enumerate(cards):
            y = 987 + 146*i
            write(card['title'].upper(), 130, y, 32, GOLD)
            write(card['detail'], 130, y+45, 49, WHITE, False, 785)
        d.line((130,1115,900,1115), fill=EDGE, width=3)
