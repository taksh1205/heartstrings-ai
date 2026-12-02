import os,tempfile
os.environ['HEARTSTRINGS_DATA']=tempfile.mkdtemp()
os.environ.pop('OPENAI_API_KEY',None)
from app import app
from fastapi.testclient import TestClient
c=TestClient(app)
def account(email):
    r=c.post('/api/register',json={'email':email,'password':'secure-password-123'}); assert r.status_code==200;return {'Authorization':'Bearer '+r.json()['token']}
def finish(p,resp,headers,timeout=120):
    """Wait for a background job (202 response) and return its final state."""
    import time
    if isinstance(resp,dict): job=resp
    else:
        assert resp.status_code==202,resp.text
        job=resp.json()
    end=time.time()+timeout
    while job['status'] not in ('done','failed'):
        assert time.time()<end,'job did not finish'
        time.sleep(0.05); job=c.get(p+'/jobs/'+job['id'],headers=headers).json()
    return job
def extracted(p,m,headers):
    job=finish(p,c.post(p+'/media/'+m+'/extract',headers=headers),headers)
    assert job['status']=='done',job
    return job['result']
def test_workflow():
    a=account('owner@example.test'); b=account('relative@example.test'); outsider=account('other@example.test')
    s=c.post('/api/stories',headers=a,json={'name':'Example Person','relation':'Grandparent'}).json()['id']; p='/api/stories/'+s
    assert c.get(p).status_code==404
    assert c.get(p,headers=outsider).status_code==404
    assert c.post(p+'/memories',headers=outsider,json={'body':'bad'}).status_code==404
    assert c.post(p+'/memories',headers=a,json={'body':'She was born in Ahmedabad and loved gardening.'}).status_code==200
    assert c.post(p+'/memories',headers=a,json={'body':'private letter secret','kind':'letter'}).status_code==200
    t=c.post(p+'/invite',headers=a).json()['token']; assert c.post('/api/join/'+t,headers=b).status_code==200; assert c.post('/api/join/'+t,headers=outsider).status_code==404
    m=c.post(p+'/memories',headers=b,json={'body':'She taught mathematics.'}).json()['id']
    assert c.post(p+'/approve/'+m,headers=b).status_code==404
    assert c.post(p+'/approve/'+m,headers=a).status_code==200
    assert c.get(p+'/guide',headers=a).json()['question']
    assert c.post(p+'/ask',headers=a,json={'question':'gardening'}).json()['sources']
    assert not c.post(p+'/ask',headers=a,json={'question':'private letter secret'}).json()['sources']
    assert c.get(p+'/qr',headers=a).content.startswith(b'\x89PNG')
    assert c.get(p+'/export',headers=a).content.startswith(b'PK')
    assert c.post(p+'/publish',headers=b,json={'public':True}).status_code==404
    assert c.post(p+'/publish',headers=a,json={'public':True}).status_code==200
    assert len(c.get(p).json()['memories'])==2
    assert c.post(p+'/memories',headers=outsider,json={'body':'bad'}).status_code==404
    assert c.post('/api/logout',headers=a).status_code==200
    assert c.get('/api/stories',headers=a).status_code==401

def test_media():
    a=account('media@example.test'); s=c.post('/api/stories',headers=a,json={'name':'Media example'}).json()['id']; p='/api/stories/'+s
    assert c.post(p+'/media',headers=a,files={'file':('bad.html',b'<html>','text/html')}).status_code==415
    m=c.post(p+'/media',headers=a,files={'file':('test.wav',b'RIFFtest','audio/wav')}).json()['id']
    assert c.get(p+'/media/'+m).status_code==404
    assert c.get(p+'/media/'+m,headers=a).content==b'RIFFtest'

def test_health():
    assert c.get('/health').json()=={'status':'ok'}
    assert c.get('/').status_code==200

def test_fact_review_and_conflict():
    a=account('facts@example.test'); b=account('facts-outsider@example.test')
    s=c.post('/api/stories',headers=a,json={'name':'Example'}).json()['id']; p='/api/stories/'+s
    for body in ['She was born in Ahmedabad in 1958.','She was born in Ahmedabad in 1959.']:
        assert c.post(p+'/memories',headers=a,json={'body':body}).status_code==200
    v=c.get(p+'/intelligence',headers=a).json()
    assert any(x['field']=='birth_year' for x in v['conflicts'])
    assert c.get(p+'/intelligence',headers=b).status_code==404
    f=v['facts'][0]; payload={k:f[k] for k in ('source_id','field','value')};payload['accepted']=True
    assert c.post(p+'/intelligence/review',headers=b,json=payload).status_code==404
    assert c.post(p+'/intelligence/review',headers=a,json=payload).status_code==200
    assert c.get(p+'/intelligence',headers=a).json()['facts'][0]['status']=='confirmed'
    payload['value']='invented'; assert c.post(p+'/intelligence/review',headers=a,json=payload).status_code==404

def test_expired_session():
    from app import db,digest
    a=account('expired@example.test')
    with db() as conn:conn.execute('UPDATE sessions SET expires=0 WHERE token=?',(digest(a['Authorization'].split()[1]),))
    assert c.get('/api/stories',headers=a).status_code==401
