"""Trust boundaries and real computer-vision inference tests."""
import io
import json
import zipfile
import pytest
from test_app import c, account
from test_release_v07 import story


def review(path, headers, field, value, accepted=True):
    facts=c.get(path+'/intelligence',headers=headers).json()['facts']
    f=next(f for f in facts if f['field']==field and f['value']==value)
    payload={k:f[k] for k in ('source_id','field','value')}
    return c.post(path+'/intelligence/review',headers=headers,json=dict(payload,accepted=accepted))


def test_biography_requires_confirmed_facts_and_exact_source_spans():
    a=account('biography-owner@example.test'); p=story(a)
    for text in ['She was born in Pune in 1958.','She loved gardening.','Private unpublished letter']:
        kind='letter' if text.startswith('Private') else 'memory'
        assert c.post(p+'/memories',headers=a,json={'body':text,'kind':kind}).status_code==200
    assert c.get(p+'/biography',headers=a).json()['chapters']==[]
    assert review(p,a,'birth_year','1958').status_code==200
    assert review(p,a,'interest','gardening').status_code==200
    v=c.get(p+'/biography',headers=a).json()
    assert {ch['field'] for ch in v['chapters']}=={'birth_year','interest'}
    assert 'Pune' not in v['draft'] and 'Private' not in str(v)
    docs={d['id']:d['body'] for d in v['sources']}
    for ch in v['chapters']:
        for fact in ch['facts']:
            for cite in fact['citations']:
                assert cite['quote']==docs[cite['source_id']][cite['start']:cite['end']]
    assert c.get(p+'/biography').status_code==404
    c.post(p+'/publish',headers=a,json={'public':True})
    assert c.get(p+'/biography').json()==v


def test_biography_withholds_conflict_even_if_one_confirmed():
    a=account('bio-conflict@example.test');p=story(a)
    for body in ['Born in 1958.','Born in 1959.']:
        c.post(p+'/memories',headers=a,json={'body':body})
    review(p,a,'birth_year','1958')
    v=c.get(p+'/biography',headers=a).json()
    assert not v['chapters'] and 'birth_year' in v['unresolved_fields']
    review(p,a,'birth_year','1959',False)
    v=c.get(p+'/biography',headers=a).json()
    assert v['chapters'][0]['facts'][0]['value']=='1958'
    assert not v['unresolved_fields']
    review(p,a,'birth_year','1958',False)
    assert not c.get(p+'/biography',headers=a).json()['chapters']


def test_private_contributor_letter_is_not_visible_to_owner_or_export():
    a=account('letter-owner@example.test');b=account('letter-contributor@example.test');p=story(a)
    t=c.post(p+'/invite',headers=a).json()['token'];c.post('/api/join/'+t,headers=b)
    secret='Contributor-only private letter about a yellow submarine'
    mid=c.post(p+'/memories',headers=b,json={'body':secret,'kind':'letter'}).json()['id']
    assert any(x['id']==mid for x in c.get(p,headers=b).json()['memories'])
    assert secret not in c.get(p,headers=a).text
    c.post(p+'/approve/'+mid,headers=a)
    assert secret not in c.get(p+'/biography',headers=a).text
    with zipfile.ZipFile(io.BytesIO(c.get(p+'/export',headers=a).content)) as z:
        assert secret not in z.read('story.json').decode()
    c.post(p+'/publish',headers=a,json={'public':True})
    assert secret not in c.get(p).text
    assert secret not in c.post(p+'/ask',json={'question':'yellow submarine'}).text


def test_family_revocation_and_invite_revocation():
    a=account('revoke-owner@example.test');b=account('revoke-member@example.test');p=story(a)
    pending=c.post(p+'/invite',headers=a).json()['token']
    t=c.post(p+'/invite',headers=a).json()['token']; assert c.post('/api/join/'+t,headers=b).status_code==200
    v=c.get(p+'/collaboration',headers=a).json();assert v['pending_invites']==1 and len(v['members'])==1
    member=v['members'][0]['id']
    assert c.get(p+'/collaboration',headers=b).status_code==404
    assert c.delete(p+'/members/'+member,headers=b).status_code==404
    assert c.delete(p+'/invites',headers=b).status_code==404
    assert c.delete(p+'/invites',headers=a).status_code==200
    assert c.post('/api/join/'+pending,headers=b).status_code==404
    assert c.delete(p+'/members/'+member,headers=a).status_code==200
    assert c.get(p,headers=b).status_code==404
    assert c.post(p+'/memories',headers=b,json={'body':'unauthorized'}).status_code==404
    c.post(p+'/publish',headers=a,json={'public':True})
    assert not c.get(p,headers=b).json()['can_contribute']
    assert c.post(p+'/companion',headers=b,json={'question':'memories'}).status_code==404


def test_bearer_scheme_and_sensitive_cache_headers():
    a=account('auth-scheme@example.test');p=story(a)
    assert c.get(p,headers={'Authorization':a['Authorization'][7:]}).status_code==401
    for response in [c.get(p,headers=a),c.get(p),c.get('/api/stories',headers=a)]:
        assert response.headers['cache-control']=='private, no-store'
        assert response.headers['x-content-type-options']=='nosniff'


def test_real_video_scene_index_and_access(tmp_path):
    cv2=pytest.importorskip('cv2');import numpy as np
    path=tmp_path/'synthetic.mp4';writer=cv2.VideoWriter(str(path),cv2.VideoWriter_fourcc(*'mp4v'),10,(160,90))
    assert writer.isOpened()
    for color in [(0,0,255),(255,0,0),(0,255,0)]:
        for _ in range(20):
            writer.write(np.full((90,160,3),color,dtype=np.uint8))
    writer.release()
    a=account('scene-owner@example.test'); b=account('scene-stranger@example.test');p=story(a)
    m=c.post(p+'/media',headers=a,files={'file':('synthetic.mp4',path.read_bytes(),'video/mp4')}).json()['id']
    route=p+'/media/'+m+'/scenes'
    assert c.get(route,headers=b).status_code==404
    v=c.get(route,headers=a);assert v.status_code==200,v.text
    timestamps=[x['timestamp_seconds'] for x in v.json()['scenes']]
    assert timestamps==[0.0,2.0,4.0]
    assert 'identities' in v.json()['notice']
    assert not c.get(p,headers=a).json()['memories']
    c.post(p+'/publish',headers=a,json={'public':True})
    assert c.get(route).status_code==401
    assert c.get(route,headers=b).status_code==404


def test_invite_expiration_and_revoked_member_pending_content():
    from app import db,digest
    a=account('expiry-owner@example.test');b=account('expiry-member@example.test');p=story(a)
    expired=c.post(p+'/invite',headers=a).json()
    assert expired['expires_in_seconds']==7*86400
    with db() as conn:
        conn.execute('UPDATE invites SET expires=0 WHERE token=?',(digest(expired['token']),))
    assert c.post('/api/join/'+expired['token'],headers=b).status_code==404
    t=c.post(p+'/invite',headers=a).json()['token'];c.post('/api/join/'+t,headers=b)
    mid=c.post(p+'/memories',headers=b,json={'body':'Unapproved private contribution'}).json()['id']
    media=c.post(p+'/media',headers=b,files={'file':('sample.wav',b'RIFFtest','audio/wav')}).json()['id']
    member=c.get(p+'/collaboration',headers=a).json()['members'][0]['id']
    c.delete(p+'/members/'+member,headers=a);c.post(p+'/publish',headers=a,json={'public':True})
    assert not any(x['id']==mid for x in c.get(p,headers=b).json()['memories'])
    assert c.get(p+'/media/'+media,headers=b).status_code==404


def test_rrf_recovers_typo_without_changing_original_quote(monkeypatch):
    from retrieval import retrieve
    docs=[{'id':'a','body':'She moved to Vancouver in 1987.'},{'id':'b','body':'She grew orchids.'}]
    assert not retrieve('Vancuver',docs,mode='hybrid')
    hits=retrieve('Vancuver',docs,mode='rrf')
    assert hits and hits[0]['id']=='a' and hits[0]['body']==docs[0]['body']
    assert not retrieve('quantum spaceship',docs,mode='rrf')
    monkeypatch.setenv('HEARTSTRINGS_RETRIEVAL_MODE','rrf')
    assert retrieve('Vancuver',docs)[0]['retrieval_backend']=='rrf'
