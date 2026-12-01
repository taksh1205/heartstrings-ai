"""Compare retrieval methods on a fixed, synthetic archive. Not held-out evidence."""
import argparse
import json
import os
import sys
import time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from memory_assistant import evidence_for
from retrieval import NeuralUnavailable

DOCS = [
    {'id':'d1','body':'Leena was born in Mysuru in 1942. Her mother sold handwoven textiles.'},
    {'id':'d2','body':'She taught physics at a rural secondary school for thirty years. She ran a science club.'},
    {'id':'d3','body':'Every Sunday she prepared tamarind rice for the whole family.'},
    {'id':'d4','body':'She restored old violins and played chamber music with her neighbors.'},
    {'id':'d5','body':'In 1987 she moved to Vancouver with her daughter.'},
    {'id':'d6','body':'Her brother Arun built model trains and collected postage stamps.'},
    {'id':'d7','body':'On her retirement the students planted a jacaranda tree outside the library.'},
    {'id':'d8','body':'She volunteered at the animal shelter, fostering kittens during winter.'},
    {'id':'d9','body':'She wrote a handwritten letter about a monsoon flood in 1973.','media_id':'synthetic-pdf','locator':'page 3'},
    {'id':'d10','body':'Pottery','interview_field':'interest'},
    {'id':'d11','body':'1975','interview_field':'birth_year'}, # deliberate conflict, both original accounts retained
]
CASES = [
    ('birth year',{'d1','d11'}),('Mysuru',{'d1'}),('handwoven textiles',{'d1'}),
    ('physics school',{'d2'}),('science club',{'d2'}),('tamarind rice',{'d3'}),
    ('Sunday cooking',{'d3'}),('violin restoration',{'d4'}),('chamber music',{'d4'}),
    ('Vancouver relocation',{'d5'}),('model trains',{'d6'}),('postage stamps',{'d6'}),
    ('jacaranda retirement',{'d7'}),('animal shelter',{'d8'}),('winter kittens',{'d8'}),
    ('monsoon flood',{'d9'}),('favorite hobby',{'d10'}),('pottery',{'d10'}),
    ('Vancuver',{'d5'}),('volunteering with cats',{'d8'}),
    ('What was her occupation?',{'d2'}),('What instrument did she play?',{'d4'}),
    ('astronaut mission',set()),('quantum computing',set()),('ski resort',set()),
    ('cryptocurrency investments',set()),('nuclear submarine',set()),('clinical surgery',set()),
    ('Which university did she attend?',set()),('What other recipes did she write?',set()),
]

def evaluate(mode):
    rows=[]
    started=time.perf_counter()
    for question, expected in CASES:
        t=time.perf_counter(); hits=evidence_for(question,DOCS,limit=5,mode=mode)
        ids=list(dict.fromkeys(h['source_id'] for h in hits)); found=set(ids)
        rank=next((i+1 for i,s in enumerate(ids) if s in expected),None)
        rows.append({'query':question,'expected':sorted(expected),'retrieved':ids,
                     'top1_correct':bool(ids and ids[0] in expected) if expected else not ids,
                     'recall_at_5':len(found & expected)/len(expected) if expected else None,
                     'reciprocal_rank':(1/rank if rank else 0) if expected else None,
                     'abstained':not ids,'latency_ms':round((time.perf_counter()-t)*1000,3)})
    positives=[x for x in rows if x['expected']]; negatives=[x for x in rows if not x['expected']]
    return {'mode':mode,'status':'completed','cases':len(rows),
            'positive_top1_accuracy':round(sum(x['top1_correct'] for x in positives)/len(positives),4),
            'mean_recall_at_5':round(sum(x['recall_at_5'] for x in positives)/len(positives),4),
            'mrr':round(sum(x['reciprocal_rank'] for x in positives)/len(positives),4),
            'negative_abstention_rate':round(sum(x['abstained'] for x in negatives)/len(negatives),4),
            'elapsed_seconds':round(time.perf_counter()-started,3),'details':rows}

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--neural',action='store_true');args=parser.parse_args()
    modes=['bm25','char','hybrid','rrf']+(['hybrid-neural'] if args.neural else [])
    results=[]
    for mode in modes:
        try: results.append(evaluate(mode))
        except NeuralUnavailable: results.append({'mode':mode,'status':'unavailable','reason':'Local embedding model could not load or run'})
    print(json.dumps({'dataset':'fixed synthetic development benchmark (not held-out)', 'positive_cases':22,'negative_cases':8,
                      'results':results},indent=2))
