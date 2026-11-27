"""Separate synthetic archive, frozen before ranker changes; not independent validation."""
import json,sys,time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from memory_assistant import evidence_for
from retrieval import NeuralUnavailable
DOCS=[{'id':str(i),'body':s} for i,s in enumerate([
'Marta repaired bicycles in a workshop in Porto. She donated spare parts to a youth club.',
'In 1966 Marta sailed to Madeira with her sister Ines.',
'Her favorite dessert was almond cake, baked every December.',
'She learned astronomy from her uncle and watched eclipses through a telescope.',
'Marta kept a diary of her recovery after a broken ankle.',
'She played the clarinet at the neighborhood festival.',
'Her son Tomas studied marine biology in Lisbon.',
'She volunteered to teach literacy at the public library.',
'She adopted a greyhound named Olive in 2008.',
'Marta embroidered floral patterns on linen tablecloths.' ])]
CASES=[('bicycle repair workshop','0'),('Porto youth club','0'),('Madeira voyage','1'),('sister Ines','1'),('almond dessert','2'),('December baking','2'),('astronomy telescope','3'),('solar eclipse observations','3'),('ankle injury diary','4'),('clarinet festival','5'),('marine biology Lisbon','6'),('literacy volunteering','7'),('greyhound Olive','8'),('linen embroidery','9'),('bicyle repairs','0'),('clarnet','5'),('what musical instrument did she play','5'),('what dog did she adopt','8'),('spacecraft engineering',None),('stock market portfolio',None),('Olympic medals',None),('heart surgery',None),('university graduation date',None),('political party membership',None)]
def evaluate(mode):
 rows=[]
 for q,expected in CASES:
  t=time.perf_counter(); hits=evidence_for(q,DOCS,mode=mode); ids=list(dict.fromkeys(x['source_id'] for x in hits)); rank=ids.index(expected)+1 if expected in ids else None
  rows.append({'query':q,'expected':expected,'retrieved':ids,'rank':rank,'latency_ms':round((time.perf_counter()-t)*1000,3)})
 pos=[r for r in rows if r['expected'] is not None]; neg=[r for r in rows if r['expected'] is None]
 return {'mode':mode,'top1':sum(r['rank']==1 for r in pos)/len(pos),'recall_at_5':sum(r['rank'] is not None for r in pos)/len(pos),'negative_abstention':sum(not r['retrieved'] for r in neg)/len(neg),'rows':rows}
if __name__=='__main__':
 modes=['bm25','char','hybrid','rrf']+(['hybrid-neural'] if '--neural' in sys.argv else [])
 results=[]
 for mode in modes:
  try: results.append(evaluate(mode))
  except NeuralUnavailable: results.append({'mode':mode,'status':'unavailable'})
 print(json.dumps({'dataset':'second synthetic archive; frozen before fusion implementation; not independently authored','positive':18,'negative':6,'results':results},indent=2))
