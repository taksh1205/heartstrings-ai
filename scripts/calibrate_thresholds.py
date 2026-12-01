"""Grid-search the neural tier's two thresholds on development data only.

    python scripts/calibrate_thresholds.py

Uses evaluations/dev, the four v0.18 archives and held-out v2 (development data after its single
v0.19 run). The held-out v3 set is never loaded. Model
outputs are cached, so each configuration re-runs only the deterministic decision logic.
"""
import functools
import itertools
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / 'scripts'))
import memory_assistant  # noqa: E402
import neural_evidence  # noqa: E402
from evaluate_suite import run  # noqa: E402

rerank = functools.lru_cache(maxsize=None)(lambda q, texts: neural_evidence.rerank(q, list(texts)))
neural_evidence_rerank = neural_evidence.rerank
neural_evidence.rerank = lambda q, texts: rerank(q, tuple(texts))
neural_evidence.answer_span = functools.lru_cache(maxsize=None)(neural_evidence.answer_span)
neural_evidence.nli = functools.lru_cache(maxsize=None)(neural_evidence.nli)
rerank = functools.lru_cache(maxsize=None)(lambda q, texts: neural_evidence_rerank(q, list(texts)))

results = []
for margin, confident, overlap, decisive in itertools.product([1.0, 2.0, 3.0], [2.0, 3.0, float('inf')],
                                                             [0.0, 2.0, 4.0], [0.5, 0.6, 0.8]):
    memory_assistant.QA_MARGIN, memory_assistant.CONFIDENT_RERANK = margin, confident
    memory_assistant.OVERLAP_WEIGHT, memory_assistant.NLI_DECISIVE = overlap, decisive
    floor = memory_assistant.RERANK_FLOOR
    passed = total = 0
    for suite in ('dev', 'v018', 'heldout-v2'):
        s = run(suite)['summary']['overall']
        passed += s['passed']
        total += s['total']
    results.append({'qa_margin': margin, 'confident_rerank': confident, 'overlap_weight': overlap,
                    'nli_decisive': decisive,
                    'passed': passed, 'total': total})
    print(json.dumps(results[-1]), flush=True)
best = max(results, key=lambda r: (r['passed'], -abs(r['qa_margin'] - 2.0), -r['overlap_weight']))
print('BEST', json.dumps(best))
