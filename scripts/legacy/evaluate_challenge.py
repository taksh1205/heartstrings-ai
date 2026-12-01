"""Separate fixed synthetic archive challenge; no threshold tuning to these labels.

This is author-created, not an independent external dataset. Includes near-neighbor
negatives sharing vocabulary with the archive, paraphrases and misspellings.
"""
import json
import sys
import time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from memory_assistant import evidence_for

DOCS = [
    {'id':'r1','body':'Nadia was born in Alexandria in 1936. She grew up beside the harbor.'},
    {'id':'r2','body':'She became a maritime radio operator and worked night shifts.'},
    {'id':'r3','body':'In 1968 the family relocated to Marseille.'},
    {'id':'r4','body':'She repaired clocks and collected brass pocket watches.'},
    {'id':'r5','body':'Her sister Sofia designed costumes for a theater.'},
    {'id':'r6','body':'Nadia kept a handwritten recipe for lentil soup with cumin.'},
    {'id':'r7','body':'In 1998 she won a community award for teaching adult literacy.'},
    {'id':'r8','body':'Her son Elias remembers weekend fishing trips on a small sailboat.'},
    {'id':'r9','body':'She taught her granddaughter to read Arabic poetry.'},
    {'id':'r10','body':'Glass painting','interview_field':'interest'},
    {'id':'r11','body':'Cairo','interview_field':'birthplace'},
    {'id':'r12','body':'A photo album records a winter visit to a botanical garden in 1976.','media_id':'fictional-album','locator':'page 4'},
]
CASES = [
    ('Alexandria harbor',{'r1'}),('maritime radio operator',{'r2'}),('Marseille relocation',{'r3'}),
    ('pocket watches',{'r4'}),('costume designer',{'r5'}),('lentil soup cumin',{'r6'}),
    ('adult literacy award',{'r7'}),('weekend fishing',{'r8'}),('Arabic poetry',{'r9'}),
    ('favorite hobby',{'r10'}),('birthplace',{'r1','r11'}),('botanical garden',{'r12'}),
    ('Marselle',{'r3'}),('horbor',{'r1'}),('radio work at night',{'r2'}),
    ('what was she employed as?',{'r2'}),('which city did they move to?',{'r3'}),
    ('what did she do with timepieces?',{'r4'}),('what dish did she cook?',{'r6'}),
    ('what did she teach her granddaughter?',{'r9'}),
    ('space telescope',set()),('basketball league',set()),('surgical residency',set()),
    ('what year did she die?',set()),('which school did she attend?',set()),
    ('where was the theater located?',set()),('what was her salary as a radio operator?',set()),
    ('which brand were her pocket watches?',set()),('what was the sailboat called?',set()),
    ('which neighborhood in Marseille?',set()),
]


def evaluate(mode):
    rows=[]
    for q,expected in CASES:
        start=time.perf_counter()
        hits=evidence_for(q,DOCS,limit=5,mode=mode)
        ids=list(dict.fromkeys(h['source_id'] for h in hits))
        rank=next((i+1 for i,x in enumerate(ids) if x in expected),None)
        rows.append({'query':q,'expected':sorted(expected),'retrieved':ids,'top1_correct':bool(ids and ids[0] in expected) if expected else not ids,
                     'recall_at_5':len(set(ids)&expected)/len(expected) if expected else None,
                     'reciprocal_rank':(1/rank if rank else 0) if expected else None,
                     'abstained':not ids,'latency_ms':round((time.perf_counter()-start)*1000,3)})
    p=[r for r in rows if r['expected']];n=[r for r in rows if not r['expected']]
    return {'mode':mode,'positive_top1_accuracy':round(sum(r['top1_correct'] for r in p)/len(p),4),
            'mean_recall_at_5':round(sum(r['recall_at_5'] for r in p)/len(p),4),
            'mrr':round(sum(r['reciprocal_rank'] for r in p)/len(p),4),
            'negative_abstention_rate':round(sum(r['abstained'] for r in n)/len(n),4), 'details':rows}

if __name__=='__main__':
    print(json.dumps({'dataset':'separate author-created synthetic archive challenge; not external validation',
                      'positive_cases':20,'negative_cases':10,'results':[evaluate(m) for m in ['bm25','char','hybrid','rrf']]},indent=2))
