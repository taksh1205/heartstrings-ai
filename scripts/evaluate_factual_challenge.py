"""Frozen developer-authored challenge; no tuning after execution in v0.14."""
import hashlib
import json
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from memory_assistant import answer

DOCS = [
    {'id':'birth','body':'Mira was born in Colombo in 1952.'},
    {'id':'uncertain','body':'Perhaps Mira was born in 1951.'},
    {'id':'education','body':'She studied chemistry at the local college.'},
    {'id':'work','body':'She repaired clocks at a neighborhood workshop.'},
    {'id':'wages','body':'Her wages were probably 600 rupees.'},
    {'id':'family','body':'She had two children.'},
    {'id':'marriage','body':'She married Arun in 1978.'},
    {'id':'vehicle','body':'Her car brand was Toyota.'},
    {'id':'boat','body':'The fishing boat was called Blue Heron.'},
    {'id':'migration','body':'She did not move overseas in 1984.'},
    {'id':'hobby','body':'Mira played the mandolin and grew jasmine.'},
    {'id':'relative','body':'Her brother Dev graduated from Central University in 1980.'},
]
CASES = [
    ('Where was Mira born?', 'birth'),
    ('When was Mira born?', 'birth'),
    ('How many children did she have?', 'family'),
    ('Which brand was her car?', 'vehicle'),
    ('What was the boat called?', 'boat'),
    ('When did she marry?', 'marriage'),
    ('clock repairs','work'),
    ('what flowers did she grow','hobby'),
    ('What was her salary?',None),
    ('What year did she move overseas?',None),
    ('What university did Mira graduate from?',None),
    ('What year did Mira die?',None),
    ('What was her grandson named?',None),
    ('Which brand was her freezer?',None),
    ('What was her favorite song?',None),
    ('What was her brother’s birthday?',None),
]

def run():
    rows=[]
    source_by_id={d['id']:d['body'] for d in DOCS}
    for question,expected in CASES:
        response=answer(question,DOCS)
        evidence=response['evidence']
        ids=list(dict.fromkeys(e['source_id'] for e in evidence))
        exact=all(source_by_id[e['source_id']][e['start']:e['end']]==e['quote'] for e in evidence)
        rows.append({'question':question,'expected':expected,'retrieved':ids,
                     'exact_offsets':exact,'answerability':response['answerability']})
    pos=[r for r in rows if r['expected'] is not None]
    neg=[r for r in rows if r['expected'] is None]
    return {'scope':'previously inspected developer-authored synthetic regression; not independent validation',
            'fixture_sha256':hashlib.sha256(json.dumps([DOCS,CASES],sort_keys=True).encode()).hexdigest(),
            'positive_count':len(pos),'negative_count':len(neg),
            'correct_top1':sum(bool(r['retrieved'] and r['retrieved'][0]==r['expected']) for r in pos),
            'correct_abstention':sum(not r['retrieved'] for r in neg),
            'exact_offsets_all':all(r['exact_offsets'] for r in rows),'rows':rows}

if __name__=='__main__':
    print(json.dumps(run(),indent=2))
