"""Compare gates on a separate synthetic, developer-authored relation fixture."""
import json,sys,hashlib
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from answerability import filter_evidence as old
from evidence_gate import filter_evidence as new
CASES=[
 ('Where was he born?', 'He was born in Nairobi.', True),
 ('Where was he born?', 'He worked in Nairobi.', False),
 ('Which brand was his radio?', 'His radio brand was Zenith.', True),
 ('Which brand was his radio?', 'His shoes were made by Adidas.', False),
 ('What year did he move abroad?', 'He moved abroad in 1973.', True),
 ('What year did he move abroad?', 'He moved to another neighborhood in 1973.', False),
 ('How many children did he have?', 'He had four children.', True),
 ('How many children did he have?', 'He taught children at school.', False),
 ('What university did he graduate from?', 'He graduated from Makerere University.', True),
 ('What university did he graduate from?', 'He attended Makerere University.', False),
 ('What was his dog called?', 'His dog was called Jasper.', True),
 ('What was his dog called?', 'He walked his dog every morning.', False),
 ('When did he marry?', 'They married in 1978.', True),
 ('When did he marry?', 'They met in 1978.', False),
]
def run():
    rows=[]
    for question,quote,expected in CASES:
        entry=[{'quote':quote}]
        rows.append(dict(question=question,quote=quote,expected=expected,legacy=bool(old(question,entry)[0]),current=bool(new(question,entry)[0])))
    return dict(scope='Developer-authored relation unit challenge, not end-to-end retrieval or independent validation',fixture_sha256=hashlib.sha256(json.dumps(CASES).encode()).hexdigest(),rows=rows,legacy_correct=sum(r['legacy']==r['expected'] for r in rows),current_correct=sum(r['current']==r['expected'] for r in rows))
if __name__=='__main__': print(json.dumps(run(),indent=2))
