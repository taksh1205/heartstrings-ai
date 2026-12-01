"""Frozen author-created release holdout; no ranking changes based on these results."""
import hashlib,json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from memory_assistant import answer,evidence_for
DOCS=[{'id':str(i),'body':text} for i,text in enumerate([
    'Hana maintained a greenhouse of heirloom tomatoes in Sapporo.',
    'In 1984 Hana moved from Sapporo to Sendai with her younger brother Kenji.',
    'She repaired antique radios at a cooperative workshop.',
    'Her grandson remembers making buckwheat noodles together every spring.',
    'She played the cello at a municipal music club.',
    'Hana kept a notebook recording migratory cranes near the river.',
    'She volunteered at a neighborhood food pantry on Wednesdays.',
    'Her daughter Emi studied architecture in Kyoto.',
    'A family album documents a ferry trip to Hakodate in 1971.',
    'She received a community service certificate in 2002.'
])]
CASES=[('heirloom tomatoes','0'),('which city did she move to','1'),('antique radio repairs','2'),('buckwheat noodles','3'),('which instrument did she play','4'),('migratory birds notebook','5'),('food pantry volunteering','6'),('architecture Kyoto','7'),('Hakodate ferry trip','8'),('community service certificate','9'),('Sapporro greenhouse','0'),('what did her grandson cook with her','3'),('what was her salary at the workshop',None),('which brand of radio did she repair',None),('what year did Hana die',None),('what was the ferry called',None),('what university did Emi graduate from',None),('which tomato varieties did she grow',None),('what was the name of the music club',None),('what was her grandson named',None)]

def run():
    results=[]
    for mode in ['bm25','char','hybrid','rrf','assistant']:
        rows=[]
        for query,expected in CASES:
            evidence=answer(query,DOCS)['evidence'] if mode=='assistant' else evidence_for(query,DOCS,mode=mode)
            ids=list(dict.fromkeys(e['source_id'] for e in evidence))
            rows.append({'query':query,'expected':expected,'retrieved':ids})
        pos=[r for r in rows if r['expected'] is not None]; neg=[r for r in rows if r['expected'] is None]
        results.append({'mode':mode,'positive_top1':sum(bool(r['retrieved'] and r['retrieved'][0]==r['expected']) for r in pos)/len(pos),'negative_abstention':sum(not r['retrieved'] for r in neg)/len(neg),'rows':rows})
    return {'scope':'previously inspected synthetic regression fixture; not independent validation','fixture_sha256':hashlib.sha256(json.dumps([DOCS,CASES],sort_keys=True).encode()).hexdigest(),'positive':12,'negative':8,'results':results}
if __name__=='__main__': print(json.dumps(run(),indent=2))
