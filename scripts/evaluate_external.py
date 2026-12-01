"""Run a reviewer-supplied fictional archive without changing its labels.
Input JSON: {"documents":[{"id":"1","body":"..."}],"cases":[{"question":"...","expected":"1"} or {"question":"...","expected":null}]}
Use fictional, non-sensitive data only. The fixture hash identifies the exact input.
"""
import argparse, hashlib, json, sys, time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from memory_assistant import answer


def evaluate(path):
    raw=Path(path).read_bytes(); fixture=json.loads(raw); docs=fixture['documents']; cases=fixture['cases']
    by_id={d['id']:d['body'] for d in docs}
    if not docs or len(by_id)!=len(docs) or not cases: raise ValueError('Unique document IDs and nonempty cases required')
    if any(c['expected'] is not None and c['expected'] not in by_id for c in cases): raise ValueError('Unknown expected source')
    rows=[]
    for case in cases:
        start=time.perf_counter(); result=answer(case['question'],docs); elapsed=time.perf_counter()-start
        ev=result['evidence']; ids=list(dict.fromkeys(e['source_id'] for e in ev)); expected=case['expected']
        rows.append(dict(case,retrieved=ids,correct=(not ids if expected is None else bool(ids and ids[0]==expected)),exact_offsets=all(by_id[e['source_id']][e['start']:e['end']]==e['quote'] for e in ev),latency_seconds=round(elapsed,6),mode=result['mode'],tier=result['tier'],answerability=result['answerability'],warning=result['warning'],retrieval_backends=sorted({e['retrieval_backend'] for e in ev})))
    pos=[r for r in rows if r['expected'] is not None]; neg=[r for r in rows if r['expected'] is None]
    return {'fixture_sha256':hashlib.sha256(raw).hexdigest(),'positive_count':len(pos),'negative_count':len(neg),'correct_top1':sum(r['correct'] for r in pos),'correct_abstention':sum(r['correct'] for r in neg),'exact_offsets_all':all(r['exact_offsets'] for r in rows),'rows':rows}

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('fixture');args=parser.parse_args();print(json.dumps(evaluate(args.fixture),indent=2))
