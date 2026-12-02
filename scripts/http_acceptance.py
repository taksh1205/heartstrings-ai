"""Real HTTP acceptance against a disposable running server, not TestClient."""
import json, os, uuid
import httpx


def run(base_url):
    with httpx.Client(base_url=base_url,timeout=15,trust_env=False) as c:
        def call(method,path,headers=None,payload=None):
            r=c.request(method,path,headers=headers,json=payload);r.raise_for_status();return r.json()
        assert call('GET','/ready')['status']=='ready'
        assert c.get('/').status_code==200 and c.get('/workspace').status_code==200
        def register():
            token=call('POST','/api/register',payload={'email':uuid.uuid4().hex+'@example.test','password':'fictional-password-123'})['token']
            return {'Authorization':'Bearer '+token}
        owner, outsider=register(),register()
        story=call('POST','/api/stories',owner,{'name':'Synthetic HTTP acceptance'})['id'];p='/api/stories/'+story
        assert c.get(p,headers=outsider).status_code==404
        call('POST',p+'/memories',owner,{'body':'She repaired antique clocks.'})
        call('POST',p+'/memories',owner,{'body':'Secret private letter about a sapphire.','kind':'letter'})
        assert call('POST',p+'/ask',owner,{'question':'antique clocks'})['evidence'][0]['quote']=='She repaired antique clocks.'
        assert not call('POST',p+'/ask',owner,{'question':'sapphire'})['evidence']
        assert c.get(p+'/qr',headers=owner).content.startswith(b'\x89PNG')
        assert c.get(p+'/export',headers=owner).content.startswith(b'PK')
        # Background jobs: a file whose model is not installed is refused clearly and nothing is queued.
        m=c.post(p+'/media',headers=owner,files={'file':('letter.pdf',b'%PDF-1.4 fictional','application/pdf')}).json()['id']
        r=c.post(p+'/media/'+m+'/extract',headers=owner)
        assert r.status_code in (202,503), r.text
        if r.status_code==503: assert call('GET',p+'/jobs',owner)==[]
        # StoryGuide talks to the person themself when they answer.
        assert call('PUT',p+'/interview/speaker',owner,{'speaker':'self'})['question'].endswith('you born?')
        assert c.get(p+'/memorial',headers=outsider).status_code==404
        call('POST',p+'/publish',owner,{'public':True})
        assert all(m['kind']!='letter' for m in call('GET',p)['memories'])
        memorial=call('GET',p+'/memorial')
        assert [m['body'] for m in memorial['memories']]==['She repaired antique clocks.']
        assert 'memorial.js' in c.get('/memorial/'+story).text
        return {'status':'passed','transport':'HTTP over running server','scope':'fictional disposable data','checks':['readiness','homepage','workspace','registration','isolation','memory retrieval','private letter exclusion','QR','export','publication','memorial page (private 404, public approved-only)','background jobs (refused clearly without a model)','StoryGuide speaker']}

if __name__=='__main__':
    print(json.dumps(run(os.getenv('BASE_URL','http://127.0.0.1:8000')),indent=2))
