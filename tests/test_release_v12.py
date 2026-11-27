"""Migration contract with real SQLite archive and optional real PostgreSQL target."""
import os
import sqlite3
import subprocess
import sys
from pathlib import Path
import pytest
from migration import TABLES, inspect_source, copy_rows

ROOT=Path(__file__).resolve().parents[1]

@pytest.fixture(scope='module')
def archive(tmp_path_factory):
    data=tmp_path_factory.mktemp('migration-source')
    env={**os.environ,'HEARTSTRINGS_DATA':str(data)}
    for key in ('HEARTSTRINGS_DATABASE_URL','HEARTSTRINGS_PERSIST_VECTORS'):
        env.pop(key,None)
    subprocess.run([sys.executable,'-c', '''
from app import app
from fastapi.testclient import TestClient
c=TestClient(app)
def account(email):
    r=c.post('/api/register',json={'email':email,'password':'fictional-pass-123'})
    assert r.status_code==200
    return {'Authorization':'Bearer '+r.json()['token']}
a=account('migration-owner@example.test'); b=account('migration-relative@example.test')
s=c.post('/api/stories',headers=a,json={'name':'Fictional Person'}).json()['id']; p='/api/stories/'+s
invite=c.post(p+'/invite',headers=a).json()['token']; assert c.post('/api/join/'+invite,headers=b).status_code==200
assert c.post(p+'/invite',headers=a).status_code==200
assert c.post(p+'/memories',headers=a,json={'body':'She was born in 1948.'}).status_code==200
assert c.post(p+'/memories',headers=b,json={'body':'Private letter','kind':'letter'}).status_code==200
assert c.post(p+'/media',headers=a,files={'file':('example.wav',b'RIFFtest','audio/wav')}).status_code==200
state=c.get(p+'/interview',headers=a).json()
assert c.post(p+'/interview',headers=a,json={'revision':state['revision'],'skip':True}).status_code==200
'''],cwd=ROOT,env=env,check=True)
    return data


def empty_sqlite(source, target):
    with sqlite3.connect(source) as conn:
        schema=conn.execute("SELECT sql FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'").fetchall()
    db=sqlite3.connect(target)
    db.executescript(';'.join(row[0] for row in schema)+';')
    db.execute('PRAGMA foreign_keys=ON')
    return db


def test_migration_preserves_archive_and_revokes_tokens(archive,tmp_path):
    rows, manifest=inspect_source(archive/'heartstrings.db',archive)
    assert len(rows['users'])==2 and len(rows['members'])==1 and len(manifest)==1
    assert any(r[3]=='letter' for r in rows['memories'])
    with empty_sqlite(archive/'heartstrings.db',tmp_path/'target.db') as db:
        counts=copy_rows(db,rows,postgres=False)
        assert counts['memories']==2
        assert db.execute('SELECT count(*) FROM sessions').fetchone()[0]==0
        assert db.execute('SELECT count(*) FROM invites').fetchone()[0]==0
        with pytest.raises(ValueError,match='empty'):
            copy_rows(db,rows,postgres=False)
    after, after_manifest=inspect_source(tmp_path/'target.db',archive)
    assert after==rows and after_manifest==manifest


def test_missing_original_media_blocks_migration(archive,tmp_path):
    with pytest.raises(ValueError,match='Missing or unsafe'):
        inspect_source(archive/'heartstrings.db',tmp_path)


def test_failed_copy_rolls_back(archive,tmp_path):
    rows,_=inspect_source(archive/'heartstrings.db',archive)
    rows['media'].append(rows['media'][0])
    db=empty_sqlite(archive/'heartstrings.db',tmp_path/'target.db')
    with pytest.raises(sqlite3.IntegrityError):
        with db:
            copy_rows(db,rows,postgres=False)
    assert db.execute('SELECT count(*) FROM users').fetchone()[0]==0
    db.close()


@pytest.mark.skipif(not os.getenv('HEARTSTRINGS_DATABASE_URL'),reason='Requires real PostgreSQL')
def test_real_postgres_migration(archive):
    import psycopg
    rows,_=inspect_source(archive/'heartstrings.db',archive)
    with psycopg.connect(os.environ['HEARTSTRINGS_DATABASE_URL']) as db:
        # Temp tables shadow application tables only in this connection.
        for table in (*TABLES,'sessions','invites'):
            db.execute(f'CREATE TEMP TABLE {table} (LIKE {table} INCLUDING ALL) ON COMMIT DROP')
        assert copy_rows(db,rows)['users']==2
        assert db.execute('SELECT count(*) FROM sessions').fetchone()[0]==0
        assert db.execute('SELECT count(*) FROM invites').fetchone()[0]==0


def test_readiness_checks_database(monkeypatch):
    import app
    from test_app import c
    assert c.get('/ready').json()=={'status':'ready'}
    def unavailable():
        raise RuntimeError('secret connection string')
    monkeypatch.setattr(app,'db',unavailable)
    response=c.get('/ready')
    assert response.status_code==503
    assert response.json()=={'status':'unavailable'}
    assert 'secret' not in response.text
