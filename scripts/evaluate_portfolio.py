"""Evaluate frozen fictional archives without modifying the fixtures or model settings."""
import argparse, json, statistics, hashlib, sys
from pathlib import Path
from evaluate_external import evaluate
ROOT = Path(__file__).resolve().parents[1]

def run():
    folder = ROOT / 'evaluations'
    manifest = {}
    for line in (folder/'SHA256SUMS').read_text().splitlines():
        digest, name = line.split(maxsplit=1)
        manifest[Path(name).name] = digest
    results = {}
    for name, digest in sorted(manifest.items()):
        p = folder/name
        if hashlib.sha256(p.read_bytes()).hexdigest() != digest:
            raise ValueError(f'Frozen fixture changed: {name}')
        results[name] = evaluate(p)
    rows = [row for report in results.values() for row in report['rows']]
    latency = sorted(r['latency_seconds'] for r in rows)
    total = {k:sum(report[k] for report in results.values()) for k in ('positive_count','negative_count','correct_top1','correct_abstention')}
    return {'scope':'Developer-authored frozen synthetic evaluation; not independent external validation.', 'archives':len(results), 'total_cases':len(rows), **total, 'exact_offsets_all':all(r['exact_offsets'] for r in rows), 'latency_median_seconds':statistics.median(latency), 'latency_max_seconds':max(latency), 'results':results}

if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--require-neural', action='store_true')
    args=parser.parse_args()
    report=run()
    print(json.dumps(report,indent=2))
    if args.require_neural:
        rows=[r for v in report['results'].values() for r in v['rows']]
        if not any(r['retrieval_backends'] for r in rows) or any(r['warning'] or any(b!='neural-rerank' for b in r['retrieval_backends']) for r in rows):
            sys.exit('Required neural evaluation failed or used fallback')
