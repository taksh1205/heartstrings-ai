from test_app import c, account

def test_persistent_interview():
    a=account('interview@example.test'); b=account('interview-other@example.test')
    p='/api/stories/'+c.post('/api/stories',headers=a,json={'name':'Synthetic person'}).json()['id']
    route=p+'/interview'
    assert c.get(route,headers=b).status_code==404
    assert c.get(route,headers=a).json()['field']=='birth_year'
    v=c.post(route,headers=a,json={'revision':0,'answer':'She was born in Pune in 1948.'})
    assert v.status_code==200 and v.json()['field']=='career'
    assert c.post(route,headers=a,json={'revision':0,'answer':'duplicate'}).status_code==409
    assert c.post(route,headers=a,json={'revision':1,'skip':True}).json()['field']=='interest'
    assert c.get(route,headers=a).json()['revision']==2
    assert c.post(route,headers=a,json={'revision':2,'answer':'She loved gardening.'}).json()['core_complete']
    assert len(c.get(p,headers=a).json()['memories'])==2

def test_interview_contributor_isolation():
    a=account('interview-owner2@example.test'); b=account('interview-member2@example.test')
    p='/api/stories/'+c.post('/api/stories',headers=a,json={'name':'Synthetic person'}).json()['id']
    t=c.post(p+'/invite',headers=a).json()['token']; c.post('/api/join/'+t,headers=b)
    assert c.post(p+'/interview',headers=b,json={'revision':0,'answer':'Born in 1955.'}).status_code==200
    assert c.get(p+'/interview',headers=a).json()['revision']==0
    assert not c.post(p+'/ask',headers=a,json={'question':'1955'}).json()['sources']
    assert c.post(p+'/interview',headers=b,json={'revision':1,'skip':True,'answer':'invalid'}).status_code==422
