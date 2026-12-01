"""Run a complete disposable synthetic StoryThread workflow; no server or API key required."""
import json
import os
import sys
import tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))


def run():
    with tempfile.TemporaryDirectory(prefix='heartstrings-demo-') as temp:
        os.environ['HEARTSTRINGS_DATA']=temp
        os.environ.pop('HEARTSTRINGS_DATABASE_URL',None)
        os.environ.pop('HEARTSTRINGS_PERSIST_VECTORS',None)
        os.environ.pop('HEARTSTRINGS_EMBEDDING_MODEL',None)
        os.environ.pop('HEARTSTRINGS_LOCAL_LLM_MODEL',None)
        from app import app
        from fastapi.testclient import TestClient
        with TestClient(app) as c:
            def call(method, path, headers=None, payload=None):
                r=c.request(method,path,headers=headers,json=payload)
                r.raise_for_status();return r.json()
            def signup(email):
                v=call('POST','/api/register',payload={'email':email,'password':'demo-only-password-123'})
                return {'Authorization':'Bearer '+v['token']}
            owner=signup('owner@example.test'); relative=signup('relative@example.test')
            sid=call('POST','/api/stories',owner,{'name':'Leena (fictional)','relation':'Grandparent'})['id']; p='/api/stories/'+sid
            for field,value in [('birth_year','1942'),('birthplace','Mysuru'),('career','Physics teacher'),('interest','Violin restoration')]:
                state=call('GET',p+'/interview',owner)
                assert state['field']==field
                state=call('POST',p+'/interview',owner,{'revision':state['revision'],'field':field,'answer':value})
            assert state['core_complete']
            invite=call('POST',p+'/invite',owner)['token']; call('POST','/api/join/'+invite,relative)
            pending=call('POST',p+'/memories',relative,{'body':'She played chamber music with her neighbors.'})['id']
            assert not call('POST',p+'/ask',owner,{'question':'chamber music'})['sources']
            call('POST',p+'/approve/'+pending,owner)
            call('POST',p+'/memories',owner,{'body':'Confidential note about a blue notebook.','kind':'letter'})
            assert not call('POST',p+'/ask',owner,{'question':'blue notebook'})['sources']
            profile=call('GET',p+'/intelligence',owner)
            for fact in profile['facts']:
                call('POST',p+'/intelligence/review',owner,dict({k:fact[k] for k in ('source_id','field','value')},accepted=True))
            biography=call('GET',p+'/biography',owner)
            assert len(biography['chapters'])==4
            graph=call('GET',p+'/graph',owner)
            hit=call('POST',p+'/companion',owner,{'question':'chamber music'})
            assert hit['evidence'][0]['quote']=='She played chamber music with her neighbors.'
            assert c.get(p+'/qr',headers=owner).content.startswith(b'\x89PNG')
            assert c.get(p+'/export',headers=owner).content.startswith(b'PK')
            call('POST',p+'/publish',owner,{'public':True})
            public=call('GET',p); assert all(m['kind']!='letter' for m in public['memories'])
            return {'status':'passed','data':'fictional, temporary SQLite archive deleted after run',
                    'interview_complete':True,'facts':[{'field':f['field'],'value':f['value']} for f in profile['facts']],
                    'verified_biography_chapters':len(biography['chapters']),'graph_nodes':len(graph['nodes']),'graph_edges':len(graph['edges']),
                    'pending_contribution_excluded_before_approval':True,'private_letter_excluded':True,
                    'answer':hit['answer'],'answer_mode':hit['mode'],'qr_and_export_verified':True,'public_view_verified':True}

if __name__=='__main__': print(json.dumps(run(),indent=2))
