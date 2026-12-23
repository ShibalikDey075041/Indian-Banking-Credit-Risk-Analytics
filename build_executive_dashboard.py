"""Build a standalone executive dashboard from the Atlas-verified seed.

Run from the repository root: python build_executive_dashboard.py
No credentials, web requests, or third-party front-end dependencies required.
"""
import argparse
import hashlib
import json
from pathlib import Path

def build(root, output):
    seed_path = root / 'mongo_seed.json'
    evidence = json.loads((root / 'mongo_live_verification.json').read_text())
    seed = json.loads(seed_path.read_text())
    digest = hashlib.sha256(seed_path.read_bytes()).hexdigest()
    counts = {k: len(v) for k, v in seed.items()}
    assert evidence['status'] == 'live_verified'
    assert evidence['seed_sha256'] == digest
    assert evidence['counts'] == counts and sum(counts.values()) == 119
    assert evidence['queries_matched'] == evidence['query_count'] == 7
    assert evidence['indexes_verified'] and evidence['record_verification']['all_matched']
    data = {'seed': seed, 'evidence': {
        'verified_date': evidence['verified_date'], 'total': evidence['total'],
        'query_count': evidence['query_count'], 'queries_matched': evidence['queries_matched'],
        'index_count': len(evidence['indexes']), 'seed_sha256': digest,
        'queries': evidence['query_results']}}
    template = (root / 'executive_dashboard_template.html').read_text()
    assert template.count('__PORTFOLIO_DATA__') == 1
    payload = json.dumps(data, ensure_ascii=False, separators=(',', ':'), allow_nan=False).replace('<', '\\u003c')
    output.write_text(template.replace('__PORTFOLIO_DATA__', payload), encoding='utf-8')
    print(f'Wrote {output.name} from {sum(counts.values())} verified records ({output.stat().st_size:,} bytes)')

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=Path(__file__).resolve().parent)
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    build(args.root, args.output or args.root / 'index.html')
