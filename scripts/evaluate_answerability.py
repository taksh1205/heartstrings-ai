"""Compare raw hybrid retrieval and the actual assistant on fixed synthetic cases."""
import json
from evaluate_challenge import DOCS, CASES
from memory_assistant import answer, evidence_for

def run():
    rows=[]
    for q, expected in CASES:
        raw=evidence_for(q,DOCS,mode='hybrid')
        result=answer(q,DOCS)
        rows.append({'query':q,'expected':sorted(expected),'raw_sources':[e['source_id'] for e in raw], 'assistant_sources':[e['source_id'] for e in result['evidence']], 'answerability':result['answerability']})
    metrics={}
    for key in ('raw_sources','assistant_sources'):
        pos=[r for r in rows if r['expected']]; neg=[r for r in rows if not r['expected']]
        metrics[key]={'positive_top1':sum(bool(r[key] and r[key][0] in r['expected']) for r in pos)/len(pos),'negative_abstention':sum(not r[key] for r in neg)/len(neg)}
    return {'scope':'existing development challenge, not independent validation; rules developed after inspecting prior results','metrics':metrics,'rows':rows}
if __name__=='__main__':
    print(json.dumps(run(),indent=2))
