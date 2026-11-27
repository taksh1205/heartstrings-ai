from memory_graph import build_graph
from test_app import account,c


def test_graph_evidence_and_rejection():
    facts=[{'field':'birth_year','value':'1958','source_id':'m1','status':'confirmed'}, {'field':'birth_year','value':'1959','source_id':'m2','status':'rejected'}]
    result=build_graph('s','Example',facts,[{'id':'m1','body':'Born in 1958.'}])
    assert len(result['edges'])==1
    assert result['edges'][0]['evidence']=='m1'
    assert result['timeline'][0]['year']==1958


def test_graph_access_and_private_exclusion():
    a=account('graph@example.test'); b=account('graph-other@example.test')
    s=c.post('/api/stories',headers=a,json={'name':'Example'}).json()['id']; p='/api/stories/'+s
    c.post(p+'/memories',headers=a,json={'body':'Born in 1958.'})
    c.post(p+'/memories',headers=a,json={'body':'Born in 1999.','kind':'letter'})
    assert c.get(p+'/graph',headers=b).status_code==404
    assert [x['year'] for x in c.get(p+'/graph',headers=a).json()['timeline']]==[1958]


def test_media_extraction_permissions(monkeypatch):
    import media_intelligence
    a=account('extract@example.test'); b=account('extract-other@example.test')
    s=c.post('/api/stories',headers=a,json={'name':'Example'}).json()['id']; p='/api/stories/'+s
    m=c.post(p+'/media',headers=a,files={'file':('test.pdf',b'%PDF-test','application/pdf')}).json()['id']
    monkeypatch.setattr(media_intelligence,'process',lambda *args:[{'locator':'page 1','text':'Born in 1958.'}])
    assert c.post(p+'/media/'+m+'/extract',headers=b).status_code==404
    assert c.post(p+'/media/'+m+'/extract',headers=a).json()['status']=='review_required'
    assert not c.get(p,headers=a).json()['memories']
