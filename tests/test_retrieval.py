from retrieval import retrieve
import pytest

DOCS=[{'id':'a','body':'She taught mathematics at a village school.'},{'id':'b','body':'He enjoyed gardening and growing roses.'},{'id':'c','body':'They moved to Toronto in 1985.'}]
@pytest.mark.parametrize('question,expected',[('mathematics','a'),('gardening','b'),('Toronto','c'),('roses','b'),('village school','a')])
def test_rank(question,expected):
    assert retrieve(question,DOCS)[0]['id']==expected
@pytest.mark.parametrize('question',['spaceship','quantum','the',''])
def test_abstention(question):
    assert retrieve(question,DOCS)==[]
def test_evidence():
    for hit in retrieve('school',DOCS):
        assert hit['body']==next(d['body'] for d in DOCS if d['id']==hit['id'])
