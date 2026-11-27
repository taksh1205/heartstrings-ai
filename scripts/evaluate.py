"""Small synthetic retrieval smoke benchmark; not a generalization claim."""
import json,sys,time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from retrieval import retrieve
D=[{'id':'1','body':'Mira taught chemistry in Pune for twenty years.'},{'id':'2','body':'Mira grew orchids and roses in her garden.'},{'id':'3','body':'Mira moved to Seattle in 1998.'},{'id':'4','body':'Her favorite recipe was mango pickle.'}]
Q=[('chemistry teacher','1'),('orchids','2'),('Seattle relocation','3'),('mango recipe','4'),('astronaut mission',None),('quantum computing',None)]
rows=[]
for q,w in Q:
 t=time.perf_counter();h=retrieve(q,D);got=h[0]['id'] if h else None;rows.append(dict(query=q,expected=w,actual=got,passed=got==w,latency_ms=round((time.perf_counter()-t)*1000,2)))
print(json.dumps({'dataset':'synthetic smoke cases','passed':sum(r['passed'] for r in rows),'total':len(rows),'cases':rows},indent=2))
