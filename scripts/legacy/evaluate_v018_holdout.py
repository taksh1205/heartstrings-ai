"""Fresh developer-authored synthetic holdout; frozen before first execution.
Not an independent external evaluation. Do not tune on these rows.
"""
import sys, json, hashlib
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from memory_assistant import answer
DOCS=[{'id':str(i),'body':s} for i,s in enumerate([
 'Leela was born in Mysuru in 1939.', 'She repaired sewing machines in a cooperative workshop.',
 'She played the sitar at community concerts.', 'Her husband Ravi graduated from a college in 1961.',
 'She grew marigolds and basil in clay pots.', 'Leela married Ravi in 1965.',
 'She was not born in Kochi.', 'Perhaps her salary was 500 rupees.',
 'Her son called his boat Morning Star.', 'She had three children.',
 'Every October she volunteered at a neighborhood food bank.', 'Leela visited Canada in 1991.'
])]
CASES=[('Where was Leela born?','0'),('When was Leela born?','0'),('sewing machine repair','1'),('What musical instrument did she play?','2'),('what flowers did she grow','4'),('When did Leela marry?','5'),('How many children did she have?','9'),('food bank volunteering','10'),('when did Leela graduate',None),('What was her salary?',None),('What year did Leela die?',None),('Which brand was her sewing machine?',None),('What was her favorite song?',None),('What year did she move overseas?',None),('What was the name of her school?',None),('What was her grandson named?',None)]

def run():
    rows=[]; by_id={d['id']:d['body'] for d in DOCS}
    for q,expected in CASES:
        ev=answer(q,DOCS)['evidence'];ids=list(dict.fromkeys(e['source_id'] for e in ev))
        rows.append({'question':q,'expected':expected,'retrieved':ids,'exact_offsets':all(by_id[e['source_id']][e['start']:e['end']]==e['quote'] for e in ev)})
    pos=[r for r in rows if r['expected'] is not None]; neg=[r for r in rows if r['expected'] is None]
    return {'scope':__doc__,'fixture_sha256':hashlib.sha256(json.dumps([DOCS,CASES],sort_keys=True).encode()).hexdigest(),'positive_count':len(pos),'negative_count':len(neg),'correct_top1':sum(bool(r['retrieved'] and r['retrieved'][0]==r['expected']) for r in pos),'correct_abstention':sum(not r['retrieved'] for r in neg),'exact_offsets_all':all(r['exact_offsets'] for r in rows),'rows':rows}
if __name__=='__main__': print(json.dumps(run(),indent=2))
