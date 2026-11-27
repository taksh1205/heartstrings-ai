"""Persistence contracts and opt-in real PostgreSQL/pgvector integration."""
import os
from concurrent.futures import ThreadPoolExecutor
from types import SimpleNamespace
import numpy as np
import pytest
from database import IndexedRow, indexed_rows, PostgresConnection
from vector_store import vector_literal, passage_key, model_key
from test_app import account, c


def test_indexed_rows_keep_names_and_positions():
    row = indexed_rows(SimpleNamespace(description=[SimpleNamespace(name='id'), SimpleNamespace(name='email')]))(('a','a@example.test'))
    assert row[0] == row['id'] == 'a'
    assert dict(row) == {'id':'a','email':'a@example.test'}


def test_postgres_adapter_uses_bound_values():
    class Connection:
        def execute(self, sql, params=()): return sql, params
    conn = PostgresConnection(Connection())
    assert conn.execute('SELECT * FROM users WHERE email=?',("x' OR 1=1 --",)) == ('SELECT * FROM users WHERE email=%s',("x' OR 1=1 --",))
    assert 'LOCK TABLE' in conn.execute('BEGIN IMMEDIATE')[0]


def test_duplicate_email_is_conflict():
    account('v11-duplicate@example.test')
    assert c.post('/api/register',json={'email':'v11-duplicate@example.test','password':'secure-password-123'}).status_code == 409


def test_concurrent_invite_consumption():
    owner=account('v11-concurrent-owner@example.test')
    a=account('v11-concurrent-a@example.test'); b=account('v11-concurrent-b@example.test')
    sid=c.post('/api/stories',headers=owner,json={'name':'Fictional archive'}).json()['id']
    path='/api/stories/'+sid
    invite=c.post(path+'/invite',headers=owner).json()['token']
    with ThreadPoolExecutor(max_workers=2) as pool:
        results=list(pool.map(lambda h:c.post('/api/join/'+invite,headers=h).status_code, [a,b]))
    assert sorted(results)==[200,404]
    assert len(c.get(path+'/collaboration',headers=owner).json()['members'])==1


def test_vector_validation_and_revision(monkeypatch):
    assert vector_literal([1,0])=='[1,0]'
    for v in [[],[0,0],[float('nan')],[float('inf')],[[1,2]]]:
        with pytest.raises(ValueError): vector_literal(v)
    assert passage_key({'id':'a'},'text') != passage_key({'id':'a'},'changed')
    monkeypatch.setenv('HEARTSTRINGS_EMBEDDING_REVISION','r1')
    first=model_key('model')
    monkeypatch.setenv('HEARTSTRINGS_EMBEDDING_REVISION','r2')
    assert model_key('model')!=first


@pytest.mark.skipif(not os.getenv('HEARTSTRINGS_DATABASE_URL') or os.getenv('HEARTSTRINGS_PERSIST_VECTORS')!='1', reason='Requires disposable PostgreSQL with pgvector enabled')
def test_real_pgvector_cache_scoping(monkeypatch):
    import psycopg
    from vector_store import scores
    owner=account('v11-vector-owner@example.test')
    a=c.post('/api/stories',headers=owner,json={'name':'Archive A'}).json()['id']
    b=c.post('/api/stories',headers=owner,json={'name':'Archive B'}).json()['id']
    monkeypatch.setenv('HEARTSTRINGS_EMBEDDING_REVISION','fixture-v1')
    class Encoder:
        def __init__(self): self.calls=[]
        def encode(self,texts,**kwargs):
            self.calls.append(texts)
            return np.array([[1.,0.] if 'orchid' in t else [0.,1.] for t in texts])
    model=Encoder(); docs=[{'id':'same-id'}]
    assert scores('orchid',['orchid garden'],docs,model,'fixture',a)[0]==pytest.approx(1)
    assert scores('orchid',['orchid garden'],docs,model,'fixture',a)[0]==pytest.approx(1)
    assert model.calls[-1]==['orchid']
    assert scores('orchid',['workshop'],docs,model,'fixture',b)[0]==pytest.approx(0)
    assert model.calls[-1]==['orchid','workshop']
    assert scores('orchid',['workshop'],docs,model,'fixture',a)[0]==pytest.approx(0)
    with psycopg.connect(os.environ['HEARTSTRINGS_DATABASE_URL']) as conn:
        assert conn.execute('SELECT count(*) FROM passage_vectors WHERE archive=%s',(a,)).fetchone()[0]==2
        assert conn.execute('SELECT count(*) FROM passage_vectors WHERE archive=%s',(b,)).fetchone()[0]==1


def test_long_media_candidate_deduplication(monkeypatch):
    import media_intelligence
    owner=account('v11-long-media@example.test')
    sid=c.post('/api/stories',headers=owner,json={'name':'Long document archive'}).json()['id']
    path='/api/stories/'+sid
    mid=c.post(path+'/media',headers=owner,files={'file':('fictional.pdf',b'%PDF-test','application/pdf')}).json()['id']
    body=''.join(chr(65+(i*7)%26)+str(i) for i in range(3000))[:18000]
    monkeypatch.setattr(media_intelligence,'process',lambda *_:[{'locator':'page 1','text':body}])
    first=c.post(path+'/media/'+mid+'/extract',headers=owner)
    second=c.post(path+'/media/'+mid+'/extract',headers=owner)
    assert first.status_code==second.status_code==200
    assert len(first.json()['segments'])==1
    assert first.json()['segments']==second.json()['segments']
