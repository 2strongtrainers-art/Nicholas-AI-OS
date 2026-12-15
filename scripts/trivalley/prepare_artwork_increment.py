#!/usr/bin/env python3
"""Stage approved exercise images locally, preserving already published cards.

This command has no network calls and cannot generate images or publish files.
Its inputs and output directory are private release working files, not Git assets.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import re
from PIL import Image, ImageChops


def read_json(path):
    return json.loads(Path(path).read_text())


def require(condition, message):
    if not condition:
        raise ValueError(message)


def unique_rows(rows, label):
    result = {}
    for row in rows:
        ident = row.get('id')
        require(isinstance(ident, str) and re.fullmatch(r'\d{4}', ident), f'{label}: invalid ID')
        require(ident not in result, f'{label}: duplicate ID {ident}')
        result[ident] = row
    return result


def write_json(path, data):
    text = json.dumps(data, indent=2) + '\n'
    if path.exists():
        require(path.read_text() == text, f'Refusing to overwrite different checkpoint: {path.name}')
    else:
        temporary = path.with_suffix(path.suffix + '.tmp')
        temporary.write_text(text)
        temporary.replace(path)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--ready-manifest', required=True)
    parser.add_argument('--copy', required=True)
    parser.add_argument('--live-receipt', required=True)
    parser.add_argument('--allowed-queue', required=True)
    parser.add_argument('--previous-delivery', action='append', default=[])
    parser.add_argument('--output-dir', required=True)
    args = parser.parse_args()
    approved = read_json(args.ready_manifest)
    ready = unique_rows(approved['assets'], 'Approved manifest')
    require(approved['count'] == len(ready), 'Approved manifest count mismatch')
    copy = unique_rows(read_json(args.copy), 'Movement copy')
    live = read_json(args.live_receipt)
    live_art = unique_rows(live['movementIllustrations'], 'Published receipt')
    require(live['catalogueIllustrated'] == len(live_art), 'Published illustration count mismatch')
    require(live['catalogueQueued'] + len(live_art) == 1324, 'Published catalogue total mismatch')
    allowed_input = read_json(args.allowed_queue)
    allowed_rows = allowed_input if isinstance(allowed_input, list) else allowed_input['exercises']
    allowed = unique_rows(allowed_rows, 'Original approved queue')
    require(len(allowed) == 411, 'This continuation must use the original 411-ID queue')
    require(set(ready) <= set(allowed), 'Manifest includes an ID outside the approved continuation')
    previous = {}
    for filename in args.previous_delivery:
        delivery = read_json(filename)
        require(delivery.get('cdn_bytes_verified') is True, 'Prior CDN receipt is not verified')
        for ident, row in unique_rows(delivery['assets'], 'Prior delivery').items():
            require(ident not in previous, f'Duplicate prior delivery {ident}')
            require(row['sha256'] == row['cdn_verified_sha256'], f'Prior CDN hash mismatch: {ident}')
            require(ident in live_art and live_art[ident]['sha256'] == row['sha256'], f'Prior delivery is not the published asset: {ident}')
            require(live_art[ident].get('url') == row['url'], f'Prior CDN URL changed: {ident}')
            previous[ident] = row
    live_owner_ids = {ident for ident, row in live_art.items() if row.get('releaseBatch') == 'owner-20261214'}
    require(live_owner_ids == set(previous), 'Provide delivery receipts for every already published owner card')
    for ident, row in ready.items():
        require(row.get('publication_authorized') is True, f'Publication is not authorized: {ident}')
        require(row.get('type') == 'generated_exercise_illustration', f'Unexpected asset class: {ident}')
        require(re.fullmatch(r'[0-9a-f]{64}', row['sha256']), f'Invalid master hash: {ident}')
        master = Path(row['source_png_path'])
        require(master.is_file(), f'Approved master is unavailable: {ident}')
        require(hashlib.sha256(master.read_bytes()).hexdigest() == row['sha256'], f'Approved master bytes changed: {ident}')
        require(ident in copy, f'Reviewed movement copy is missing: {ident}')
        text = copy[ident]
        require(len(text.get('steps', [])) == 3 and all(isinstance(x, str) and x.strip() for x in text['steps']), f'Expected three reviewed steps: {ident}')
        require(2 <= len(text.get('phaseLabels', [])) <= 4 and all(isinstance(x, str) and x.strip() for x in text['phaseLabels']), f'Expected two to four phase labels: {ident}')
        if ident in live_art:
            require(ident in previous, f'Refusing to replace earlier catalogue artwork: {ident}')
            require(previous[ident]['master_sha256'] == row['sha256'], f'Published master changed; handle as an explicit correction: {ident}')
            for key in ('steps', 'phaseLabels'):
                require(live_art[ident][key] == text[key], f'Published movement copy changed; handle explicitly: {ident}/{key}')
            require(live_art[ident].get('displayName') == text.get('displayName'), f'Published display name changed: {ident}')
    output = Path(args.output_dir)
    output.mkdir(parents=True, exist_ok=True)
    new_rows = [row for ident, row in ready.items() if ident not in live_art]

    def convert(row):
        ident = row['id']
        image = Image.open(row['source_png_path']).convert('RGB')
        require(image.size == (1024, 688), f'Unexpected approved card dimensions: {ident}')
        target = output / f'tv-exercise-{ident}-20261214.webp'
        if not target.exists():
            temporary = target.with_suffix('.tmp.webp')
            image.save(temporary, 'WEBP', lossless=True, method=4)
            delivered = Image.open(temporary).convert('RGB')
            require(delivered.size == image.size and ImageChops.difference(image, delivered).getbbox() is None, f'Conversion changed pixels: {ident}')
            temporary.replace(target)
        else:
            delivered = Image.open(target).convert('RGB')
            require(delivered.size == image.size and ImageChops.difference(image, delivered).getbbox() is None, f'Existing derivative differs from approved master: {ident}')
        data = target.read_bytes()
        return {
            'id': ident, 'name': row['name'], 'path': str(target.resolve()),
            'width': image.width, 'height': image.height, 'bytes': len(data),
            'sha256': hashlib.sha256(data).hexdigest(), 'master_sha256': row['sha256'],
            'conversion': 'pixel-identical lossless WebP'
        }

    with ThreadPoolExecutor(max_workers=4) as pool:
        assets = list(pool.map(convert, new_rows))
    staged = {
        'count': len(assets), 'assets': assets,
        'raw_masters_preserved': True,
        'total_bytes': sum(row['bytes'] for row in assets),
        'source_manifest_sha256': hashlib.sha256(Path(args.ready_manifest).read_bytes()).hexdigest()
    }
    summary = {
        'approved_input_count': len(ready), 'already_live_owner_cards_preserved': len(previous),
        'new_cards_to_upload': len(assets), 'prior_live_count': len(live_art),
        'target_live_count': len(live_art) + len(assets),
        'target_queued_count': 1324 - len(live_art) - len(assets),
        'existing_private_125_remain_outside_this_continuation': True,
        'private_source_media_included': False,
        'no_network_calls_or_publication': True
    }
    require(summary['target_live_count'] <= 1199, 'Continuation exceeds 788 + 411 approved exercise IDs')
    write_json(output / 'delivery_manifest.json', staged)
    write_json(output / 'preserved_delivery_manifest.json', {'count': len(previous), 'assets': list(previous.values()), 'cdn_bytes_verified': True})
    write_json(output / 'reviewed_app_copy.json', [copy[row['id']] for row in new_rows])
    write_json(output / 'staging_summary.json', summary)
    print(json.dumps(summary, indent=2))


if __name__ == '__main__':
    main()
