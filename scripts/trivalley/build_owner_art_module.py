#!/usr/bin/env python3
"""Build the exact approved owner-card module from verified private release inputs."""
import argparse
import json
from pathlib import Path
import re
import subprocess


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read(path):
    return json.loads(Path(path).read_text())


def unique(rows, label):
    result = {}
    for row in rows:
        ident = row.get('id')
        require(isinstance(ident, str) and re.fullmatch(r'\d{4}', ident), f'{label}: invalid ID')
        require(ident not in result, f'{label}: duplicate ID {ident}')
        result[ident] = row
    return result


def import_module(path):
    code = 'const m=await import(process.argv[1]); console.log(JSON.stringify({records:m.OWNER_APPROVED_CATALOGUE_ART,ids:m.APPROVED_OWNER_CATALOGUE_IDS}))'
    result = subprocess.run(['node', '--input-type=module', '-e', code, Path(path).resolve().as_uri()], check=True, capture_output=True, text=True)
    return json.loads(result.stdout)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--ready-manifest', required=True)
    parser.add_argument('--copy', required=True)
    parser.add_argument('--catalogue', required=True)
    parser.add_argument('--allowed-queue', required=True)
    parser.add_argument('--cdn-manifest', action='append', required=True)
    parser.add_argument('--live-receipt', required=True)
    parser.add_argument('--existing-module', required=True)
    parser.add_argument('--output-module', required=True)
    parser.add_argument('--expect-count', type=int, required=True)
    args = parser.parse_args()
    ready_doc = read(args.ready_manifest)
    ready = unique(ready_doc['assets'], 'Approved assets')
    require(ready_doc['count'] == len(ready) == args.expect_count, 'Exact release count mismatch')
    copy = unique(read(args.copy), 'Reviewed copy')
    catalogue = unique(read(args.catalogue), 'Canonical catalogue')
    require(len(catalogue) == 1324, 'Canonical catalogue size mismatch')
    allowed = unique(read(args.allowed_queue), 'Original approved queue')
    require(len(allowed) == 411 and set(ready) <= set(allowed), 'Release escaped the original 411-ID continuation')
    if args.expect_count == 411:
        require(set(ready) == set(allowed), 'Final release must cover every original queued ID')
    cdn = {}
    for filename in args.cdn_manifest:
        document = read(filename)
        require(document.get('cdn_bytes_verified') is True, 'CDN receipt is not verified')
        for ident, asset in unique(document['assets'], 'CDN receipt').items():
            require(ident not in cdn, f'Duplicate CDN selection: {ident}')
            require(asset['sha256'] == asset['cdn_verified_sha256'], f'Unverified CDN bytes: {ident}')
            cdn[ident] = asset
    require(set(cdn) == set(ready), 'CDN coverage must equal the approved asset set exactly')
    before = import_module(args.existing_module)
    records = before['records']
    ids = before['ids']
    require(set(ids) == set(records) and len(ids) == len(records), 'Existing module ID list mismatch')
    require(set(records) <= set(ready), 'An existing owner card would be removed')
    live = read(args.live_receipt)
    live_art = unique(live['movementIllustrations'], 'Live release')
    live_owner = {ident for ident, asset in live_art.items() if asset.get('releaseBatch') == 'owner-20261214'}
    require(live_owner <= set(records), 'Existing source is missing a live owner card')
    for ident in live_owner:
        require(all(live_art[ident][key] == records[ident][key] for key in ('url', 'sha256', 'steps', 'phaseLabels')), f'Existing source differs from live card: {ident}')
    original = json.loads(json.dumps(records))
    policy = {
        'identity': 'Owner approved the generated likeness direction and publication on 2026-12-14.',
        'movement': 'Operator visually compared the generated card with the reviewed movement source; qualified human movement assessment remains unverified.',
        'copy': 'Reviewed setup, movement and return cues match this exact catalogue variant.',
        'delivery': 'Lossless WebP preserves the approved PNG pixels and dimensions; public CDN bytes verified by SHA-256.'
    }
    for ident, source in ready.items():
        require(source.get('publication_authorized') is True and source.get('type') == 'generated_exercise_illustration', f'Unapproved asset class: {ident}')
        require(ident in copy and ident in catalogue, f'Missing canonical record or reviewed copy: {ident}')
        text = copy[ident]; asset = cdn[ident]; canonical = catalogue[ident]
        require(source['sha256'] == asset['master_sha256'], f'CDN asset does not derive from selected master: {ident}')
        require(re.fullmatch(r'https://static\.wixstatic\.com/media/[A-Za-z0-9_~.-]+\.webp', asset['url']), f'Unexpected CDN URL: {ident}')
        require((asset['width'], asset['height']) == (1024, 688), f'Unexpected dimensions: {ident}')
        require(len(text.get('steps', [])) == 3 and 2 <= len(text.get('phaseLabels', [])) <= 4, f'Invalid reviewed movement copy: {ident}')
        if ident in records:
            require(all(records[ident][key] == asset[key] for key in ('url', 'sha256', 'width', 'height', 'bytes')), f'Existing delivery would change: {ident}')
            require(all(records[ident][key] == text[key] for key in ('steps', 'phaseLabels')), f'Existing movement copy would change: {ident}')
            require(records[ident].get('displayName') == text.get('displayName'), f'Existing display name would change: {ident}')
            continue
        name = text.get('displayName', canonical['name'])
        record = {
            'id': ident, 'name': canonical['name'], 'equipment': canonical['equipment'],
            'url': asset['url'], 'width': asset['width'], 'height': asset['height'],
            'bytes': asset['bytes'], 'sha256': asset['sha256'],
            'style': 'Owner-approved generated Nick Kaplan exercise illustration',
            'releaseBatch': 'owner-20261214', 'reviewedCopy': True,
            'phaseLabels': text['phaseLabels'], 'leftLabel': text['phaseLabels'][0], 'rightLabel': text['phaseLabels'][-1],
            'steps': text['steps'],
            'alt': f'AI-generated Nick Kaplan likeness illustrating {name} in {len(text["phaseLabels"])} ordered positions.',
            'review': policy
        }
        if text.get('displayName'):
            record['displayName'] = text['displayName']
        if text.get('coaching'):
            require(len(text['coaching']) == 4, f'Incomplete coaching record: {ident}')
            record['coaching'] = text['coaching']
        records[ident] = record
        ids.append(ident)
    # Sharing identical review values removes repeated bundle literals while
    # preserving every exported field and the serialized record values exactly.
    policies = []; keys = {}; serializable = {}
    styles = list(dict.fromkeys(row['style'] for row in records.values()))
    batches = list(dict.fromkeys(row['releaseBatch'] for row in records.values()))
    for ident, row in records.items():
        review_key = json.dumps(row['review'], sort_keys=True, separators=(',', ':'))
        if review_key not in keys:
            keys[review_key] = len(policies); policies.append(row['review'])
        require(row['leftLabel'] == row['phaseLabels'][0] and row['rightLabel'] == row['phaseLabels'][-1], f'Custom phase label requires explicit handling: {ident}')
        expected_alt = f'AI-generated Nick Kaplan likeness illustrating {row.get("displayName") or row["name"]} in {len(row["phaseLabels"])} ordered positions.'
        require(row['alt'] == expected_alt, f'Custom accessible description requires explicit handling: {ident}')
        serializable[ident] = {**row, 'review': f'@@OWNER_REVIEW_{keys[review_key]}@@',
                              'style': f'@@OWNER_STYLE_{styles.index(row["style"])}@@',
                              'releaseBatch': f'@@OWNER_BATCH_{batches.index(row["releaseBatch"])}@@',
                              'leftLabel': None, 'rightLabel': None, 'alt': None}
    body = json.dumps(serializable, indent=2)
    for index in range(len(policies)):
        body = body.replace(json.dumps(f'@@OWNER_REVIEW_{index}@@'), f'SHARED_OWNER_REVIEWS[{index}]')
    for index in range(len(styles)):
        body = body.replace(json.dumps(f'@@OWNER_STYLE_{index}@@'), f'OWNER_STYLE_{index}')
    for index in range(len(batches)):
        body = body.replace(json.dumps(f'@@OWNER_BATCH_{index}@@'), f'OWNER_BATCH_{index}')
    module = '// Exact-ID approved generated cards. Private references, prompts and source media are excluded.\n'
    module += 'const SHARED_OWNER_REVIEWS = Object.freeze('+json.dumps(policies, indent=2)+'.map(Object.freeze))\n'
    module += ''.join(f'const OWNER_STYLE_{index} = {json.dumps(value)}\n' for index, value in enumerate(styles))
    module += ''.join(f'const OWNER_BATCH_{index} = {json.dumps(value)}\n' for index, value in enumerate(batches))
    module += 'export const OWNER_APPROVED_CATALOGUE_ART = Object.freeze('+body+')\n'
    module += 'for (const record of Object.values(OWNER_APPROVED_CATALOGUE_ART)) {\n'
    module += '  record.leftLabel = record.phaseLabels[0]\n  record.rightLabel = record.phaseLabels.at(-1)\n'
    module += '  record.alt = `AI-generated Nick Kaplan likeness illustrating ${record.displayName || record.name} in ${record.phaseLabels.length} ordered positions.`\n}\n'
    module += 'export const APPROVED_OWNER_CATALOGUE_IDS = Object.freeze('+json.dumps(ids)+')\n'
    target = Path(args.output_module)
    temporary = target.with_suffix('.candidate.mjs')
    temporary.write_text(module)
    checked = import_module(temporary)
    require(checked['records'] == records and checked['ids'] == ids, 'Generated module changed serialized values')
    require(all(checked['records'][ident] == row for ident, row in original.items()), 'Previously selected record changed')
    if target.exists() and target.read_text() == module:
        temporary.unlink(); changed = False
    else:
        temporary.replace(target); changed = True
    print(json.dumps({'owner_cards': len(records), 'previous_records_preserved': len(original), 'new_records_added': len(records)-len(original), 'target_catalogue_illustrated': 788+len(records), 'shared_review_values': len(policies), 'changed': changed}))


if __name__ == '__main__':
    main()
