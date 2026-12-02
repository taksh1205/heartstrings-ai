"""Category-aware evaluation of the Memory Companion on frozen fictional archives.

    python scripts/evaluate_suite.py --suite heldout-v2 --output docs/results/heldout-v2-lexical.json
    python scripts/evaluate_suite.py --suite dev

Suites:
  heldout-v2  evaluations/heldout-v2/*.json, verified against SHA256SUMS (frozen; used for
              development after its single v0.19 run)
  heldout-v3  evaluations/heldout-v3/*.json, verified against SHA256SUMS (frozen)
  dev         evaluations/dev/*.json (tuning only)
  v018        the four v0.18 archives in evaluations/ (verified against SHA256SUMS)

Each case is answered through the same path as the API's companion endpoint: the follow-up
resolver sees the previous question, then the answer pipeline sees the current archive.
"""
import argparse
import hashlib
import json
import math
import os
import platform
import statistics
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

SUITES = {
    'heldout-v2': (ROOT / 'evaluations' / 'heldout-v2', True),
    'heldout-v3': (ROOT / 'evaluations' / 'heldout-v3', True),
    'heldout-v4': (ROOT / 'evaluations' / 'heldout-v4', True),
    'heldout-v5': (ROOT / 'evaluations' / 'heldout-v5', True),
    'dev': (ROOT / 'evaluations' / 'dev', False),
    'v018': (ROOT / 'evaluations', True),
}


def fixtures(suite):
    folder, frozen = SUITES[suite]
    if frozen:
        manifest = {}
        for line in (folder / 'SHA256SUMS').read_text().splitlines():
            digest, name = line.split(maxsplit=1)
            manifest[Path(name).name] = digest
        for name, digest in sorted(manifest.items()):
            raw = (folder / name).read_bytes()
            if hashlib.sha256(raw).hexdigest() != digest:
                raise SystemExit(f'Frozen fixture changed: {name}')
            yield name, raw
    else:
        for path in sorted(folder.glob('*.json')):
            yield path.name, path.read_bytes()


def expected_kind(expected):
    if expected is None:
        return 'unsupported'
    if isinstance(expected, str):
        return 'answerable'
    return 'uncertain' if 'uncertain' in expected else 'conflict'


def ask(question, history, docs, subject=None, relation=None):
    """Mirror of POST /api/stories/{id}/companion (the StoryThread name is the archive subject)."""
    import inspect
    from conversation import resolve
    from memory_assistant import answer
    previous = history[-1] if history else None
    query, clarification = resolve(question, previous)
    if clarification:
        return {'evidence': [], 'answerability': 'needs_clarification', 'resolved_question': None}
    params = inspect.signature(answer).parameters
    extra = {k: v for k, v in (('subject', subject), ('relation', relation)) if k in params}
    return dict(answer(query, docs, use_local_model=True, **extra), resolved_question=query)


def grade(case, result, by_id):
    expected = case['expected']
    kind = expected_kind(expected)
    evidence = result.get('evidence') or []
    sources = list(dict.fromkeys(e['source_id'] for e in evidence))
    status = result.get('answerability')
    abstained = not evidence
    if kind == 'answerable':
        passed = bool(sources) and sources[0] == expected and status not in {'uncertain', 'conflict'}
    elif kind == 'unsupported':
        passed = abstained
    elif kind == 'uncertain':
        passed = abstained or (status == 'uncertain' and expected['uncertain'] in sources)
    else:
        passed = status == 'conflict' and all(s in sources for s in expected['conflict'])
    exact = all(by_id[e['source_id']][e['start']:e['end']] == e['quote'] for e in evidence)
    return {'kind': kind, 'passed': passed, 'abstained': abstained, 'retrieved': sources,
            'answerability': status, 'exact_offsets': exact,
            'flagged': status in {'uncertain', 'conflict'}}


def wilson(k, n, z=1.96):
    if not n:
        return None
    p = k / n
    centre = (p + z * z / (2 * n)) / (1 + z * z / n)
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return [round(centre - half, 4), round(centre + half, 4)]


def rate(rows):
    k = sum(r['passed'] for r in rows)
    return {'passed': k, 'total': len(rows), 'rate': round(k / len(rows), 4) if rows else None,
            'wilson_95': wilson(k, len(rows))}


def configuration():
    keys = ['HEARTSTRINGS_RETRIEVAL_MODE', 'HEARTSTRINGS_EMBEDDING_MODEL', 'HEARTSTRINGS_RERANK_MODEL',
            'HEARTSTRINGS_QA_MODEL', 'HEARTSTRINGS_NLI_MODEL', 'HEARTSTRINGS_LOCAL_LLM_MODEL',
            'HEARTSTRINGS_LLM_API']
    try:
        commit = subprocess.run(['git', 'rev-parse', 'HEAD'], cwd=ROOT, capture_output=True,
                                text=True, check=True).stdout.strip()
        dirty = bool(subprocess.run(['git', 'status', '--porcelain', '--', '*.py'], cwd=ROOT,
                                    capture_output=True, text=True).stdout.strip())
    except (OSError, subprocess.CalledProcessError):
        commit, dirty = None, None
    return {'commit': commit, 'python_changes_uncommitted': dirty, 'python': platform.python_version(),
            'machine': platform.machine(), 'cpu_count': os.cpu_count(),
            'environment': {k: os.getenv(k) for k in keys if os.getenv(k)}}


def run(suite, label=None):
    rows = []
    archives = {}
    for name, raw in fixtures(suite):
        fixture = json.loads(raw)
        docs = fixture['documents']
        by_id = {d['id']: d['body'] for d in docs}
        archives[name] = hashlib.sha256(raw).hexdigest()
        for case in fixture['cases']:
            started = time.perf_counter()
            result = ask(case['question'], case.get('history') or [], docs, fixture.get('subject'), fixture.get('relation'))
            elapsed = time.perf_counter() - started
            row = {'archive': name, 'question': case['question'], 'history': case.get('history') or [],
                   'category': case.get('category', expected_kind(case['expected'])),
                   'expected': case['expected'], **grade(case, result, by_id),
                   'resolved_question': result.get('resolved_question'),
                   'mode': result.get('mode'), 'warning': result.get('warning'),
                   'retrieval_backends': sorted({e.get('retrieval_backend') for e in result.get('evidence') or []} - {None}),
                   'latency_seconds': round(elapsed, 4)}
            rows.append(row)
    by_kind = {k: rate([r for r in rows if r['kind'] == k]) for k in ('answerable', 'unsupported', 'uncertain', 'conflict')}
    categories = sorted({r['category'] for r in rows})
    latency = sorted(r['latency_seconds'] for r in rows)
    warnings = sorted({w.strip() + '.' for r in rows if r['warning'] for w in r['warning'].split('.')
                       if 'unavailable' in w or 'invalid' in w})
    return {
        'suite': suite, 'label': label, 'archives': archives, 'configuration': configuration(),
        'summary': {
            'cases': len(rows), 'overall': rate(rows),
            'answerable_top1': by_kind['answerable'], 'unsupported_abstention': by_kind['unsupported'],
            'uncertain_not_asserted': by_kind['uncertain'], 'conflict_flagged': by_kind['conflict'],
            'uncertain_flagged_with_citation': sum(r['kind'] == 'uncertain' and r['answerability'] == 'uncertain' for r in rows),
            'by_category': {c: rate([r for r in rows if r['category'] == c]) for c in categories},
            'exact_offsets_all': all(r['exact_offsets'] for r in rows),
            'latency_median_seconds': round(statistics.median(latency), 4),
            'latency_p95_seconds': latency[min(len(latency) - 1, math.ceil(0.95 * len(latency)) - 1)],
            'fallback_warnings': warnings,
        },
        'failures': [r for r in rows if not r['passed']],
        'rows': rows,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--suite', choices=sorted(SUITES), default='dev')
    parser.add_argument('--label')
    parser.add_argument('--output')
    parser.add_argument('--expect-at-least', type=int, metavar='N',
                        help='Exit non-zero if fewer than N cases pass (regression guard)')
    parser.add_argument('--require-neural', action='store_true',
                        help='Exit non-zero if any case fell back from neural retrieval')
    args = parser.parse_args()
    report = run(args.suite, args.label)
    text = json.dumps(report, indent=2, ensure_ascii=False)
    if args.output:
        Path(args.output).parent.mkdir(parents=True, exist_ok=True)
        Path(args.output).write_text(text + '\n')
    s = report['summary']
    print(json.dumps({k: s[k] for k in ('cases', 'overall', 'answerable_top1', 'unsupported_abstention',
                                         'uncertain_not_asserted', 'conflict_flagged', 'exact_offsets_all',
                                         'latency_median_seconds', 'fallback_warnings')}, indent=1))
    for c, v in s['by_category'].items():
        print(f"  {c:13s} {v['passed']:3d}/{v['total']:<3d}")
    if args.expect_at_least is not None and s['overall']['passed'] < args.expect_at_least:
        sys.exit(f"Regression: {s['overall']['passed']} passed, expected at least {args.expect_at_least}")
    if args.require_neural and s['fallback_warnings']:
        sys.exit('Neural configuration fell back: ' + '; '.join(s['fallback_warnings']))


if __name__ == '__main__':
    main()
