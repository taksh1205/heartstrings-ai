import pytest
from memory_assistant import answer
from test_app import c, account
from test_release_v07 import story

@pytest.mark.parametrize('question,body', [
    ('What was her salary as a librarian?', 'She worked as a librarian.'),
    ('What year did he die?', 'He was born in 1941.'),
    ('What was the graduation date?', 'She attended a university.'),
    ('Which brand were her shoes?', 'She wore red shoes.'),
])
def test_related_passage_does_not_answer_attribute(question, body):
    r = answer(question, [{'id':'one','body':body}])
    assert not r['evidence']
    assert r['answerability'] == 'insufficient_attribute_evidence'

@pytest.mark.parametrize('question,body', [
    ('What was her salary?', 'Her salary was $1200 per month.'),
    ('When did she die?', 'She died in 2010.'),
    ('What year did she graduate?', 'She graduated in 1988.'),
])
def test_attribute_evidence_preserves_quote(question, body):
    r = answer(question, [{'id':'one','body':body}])
    assert r['evidence'][0]['quote'] == body
    assert r['answerability'] == 'attribute_evidence'


def test_untyped_search_is_labeled_candidate():
    r = answer('violin', [{'id':'one','body':'She played violin.'}])
    assert r['answerability'] == 'candidate_retrieval'
    assert r['evidence']


def test_cross_story_media_and_fact_isolation():
    a=account('v09-owner@example.test'); b=account('v09-other@example.test')
    pa=story(a); pb=story(b)
    mid=c.post(pa+'/memories',headers=a,json={'body':'Born in 1942.'}).json()['id']
    media=c.post(pa+'/media',headers=a,files={'file':('a.wav',b'RIFFexample','audio/wav')}).json()['id']
    assert c.get(pb+'/media/'+media,headers=b).status_code==404
    assert c.post(pb+'/intelligence/review',headers=b,json={'source_id':mid,'field':'birth_year','value':'1942','accepted':True}).status_code==404
    assert not c.post(pb+'/ask',headers=b,json={'question':'birth year'}).json()['evidence']
