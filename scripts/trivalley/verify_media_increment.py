#!/usr/bin/env python3
"""Verify successful CDN uploads and emit a deduplicated queue of unuploaded files."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import datetime
import glob
import hashlib
import json
from pathlib import Path
import re
import urllib.request


def require(condition, message):
    if not condition:
        raise ValueError(message)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--delivery-manifest', action='append', required=True)
    parser.add_argument('--upload-pairs', action='append', required=True, help='Path or quoted local glob; each record has asset and result.')
    parser.add_argument('--output-dir', required=True)
    args = parser.parse_args()
    target = Path(args.output_dir)
    target.mkdir(parents=True, exist_ok=True)
    assets = {}
    for filename in args.delivery_manifest:
        data = json.loads(Path(filename).read_text())
        require(data['count'] == len(data['assets']), 'Delivery count mismatch')
        for row in data['assets']:
            ident = row['id']
            require(ident not in assets, f'Duplicate staged ID: {ident}')
            assets[ident] = row
    successful = {}
    attempt_files = sorted({filename for pattern in args.upload_pairs for filename in glob.glob(pattern)})
    for filename in attempt_files:
        for pair in json.loads(Path(filename).read_text()):
            row = pair['asset']; result = pair['result']; ident = row['id']
            require(ident in assets and assets[ident]['sha256'] == row['sha256'] and assets[ident]['master_sha256'] == row['master_sha256'], f'Upload attempt does not match selected delivery: {ident}')
            if not result.get('success') or result.get('operationStatus') != 'READY':
                continue
            require(re.fullmatch(r'https://static\.wixstatic\.com/media/[A-Za-z0-9_~.-]+\.webp', result['url']), f'Unexpected CDN URL: {ident}')
            if ident in successful:
                require(successful[ident]['url'] == result['url'], f'Duplicate successful upload needs reconciliation: {ident}')
            successful[ident] = {**assets[ident], 'url': result['url'], 'media_id': result['id']}
    checkpoint = target / 'verified_cdn_manifest.json'
    previous = {}
    if checkpoint.exists():
        data = json.loads(checkpoint.read_text())
        require(data.get('cdn_bytes_verified') is True, 'Previous checkpoint was not verified')
        previous = {row['id']: row for row in data['assets']}
    # Import prior verified subsets when supplied as an initial checkpoint externally.
    def verify(row):
        old = previous.get(row['id'])
        if old:
            require(all(old[key] == row[key] for key in ('url', 'sha256', 'master_sha256')), f'Previously verified delivery changed: {row["id"]}')
            return old
        with urllib.request.urlopen(row['url'], timeout=40) as response:
            require(response.status == 200, f'CDN HTTP status: {row["id"]}')
            data = response.read()
        digest = hashlib.sha256(data).hexdigest()
        require(len(data) == row['bytes'] and digest == row['sha256'], f'CDN byte mismatch: {row["id"]}')
        return {**row, 'cdn_verified_sha256': digest}
    with ThreadPoolExecutor(max_workers=6) as executor:
        verified = list(executor.map(verify, successful.values()))
    pending = [row for ident, row in assets.items() if ident not in successful]
    report = {
        'count': len(verified), 'assets': verified, 'cdn_bytes_verified': True,
        'staged_count': len(assets), 'remaining_to_upload': len(pending),
        'verified_at_utc': datetime.datetime.now(datetime.timezone.utc).isoformat(),
        'upload_attempt_files': attempt_files
    }
    checkpoint.write_text(json.dumps(report, indent=2) + '\n')
    (target / 'pending_upload_manifest.json').write_text(json.dumps({'count': len(pending), 'assets': pending}, indent=2) + '\n')
    print(json.dumps({'staged': len(assets), 'verified_cdn': len(verified), 'pending_uploads': len(pending)}))


if __name__ == '__main__':
    main()
