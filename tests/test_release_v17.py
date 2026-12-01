import io
import shutil
import pytest
from test_app import c, account
from intelligence import extract

@pytest.mark.parametrize('body', [
    'She was not born in Pune in 1948.',
    'Perhaps she was born in 1948.',
    'I think she was born in 1948.',
    'She never worked as a teacher.',
    'I am unsure whether she enjoyed gardening.',
])
def test_uncertain_facts_are_not_candidates(body):
    assert not extract([{'id':'m','body':body}])['facts']

def test_unknown_context_does_not_become_fact():
    assert not extract([{'id':'m','body':"I don't remember",'interview_field':'birthplace'}])['facts']

def test_affirmative_sentence_preserved():
    result=extract([{'id':'m','body':'Maybe she was born in 1948. She worked as a teacher.'}])
    assert [(x['field'],x['value']) for x in result['facts']]==[('career','teacher')]

def test_interview_history_privacy_and_reflection():
    a=account('v17-owner@example.test'); b=account('v17-relative@example.test')
    p='/api/stories/'+c.post('/api/stories',headers=a,json={'name':'Fictional person'}).json()['id']
    invite=c.post(p+'/invite',headers=a).json()['token'];c.post('/api/join/'+invite,headers=b)
    route=p+'/interview'
    v=c.post(route,headers=b,json={'revision':0,'answer':'Maybe 1948'}).json()
    assert v['field']=='birth_year' and 'leave this unknown' in v['question']
    assert v['history']==[{'revision':0,'field':'birth_year','answer':'Maybe 1948'}]
    assert not c.get(route,headers=a).json()['history']
    for revision, value in enumerate(['1948','Pune','Teacher','Gardening']):
        v=c.post(route,headers=a,json={'revision':revision,'answer':value}).json()
    assert v['core_complete'] and len(v['progress']['core_covered'])==4 and v['progress']['total']==15
    assert v['reflection']['quote']=='Gardening'
    assert c.get(route,headers=a).json()['history']==v['history']
    assert c.get(route,headers=b).json()['history'][0]['answer']=='Maybe 1948'

def test_empty_media_rejected():
    a=account('v17-empty@example.test');p='/api/stories/'+c.post('/api/stories',headers=a,json={'name':'Fictional'}).json()['id']
    assert c.post(p+'/media',headers=a,files={'file':('empty.png',b'','image/png')}).status_code==422

@pytest.mark.skipif(not shutil.which('tesseract'),reason='Tesseract missing')
def test_scanned_pdf_end_to_end():
    pytest.importorskip('pypdf');pytest.importorskip('pytesseract')
    from PIL import Image,ImageDraw,ImageFont
    from reportlab.pdfgen import canvas
    from reportlab.lib.utils import ImageReader
    img=Image.new('RGB',(1100,220),'white');ImageDraw.Draw(img).text((30,60),'She restored antique harps.',font=ImageFont.truetype('DejaVuSans.ttf',55),fill='black')
    buf=io.BytesIO();pdf=canvas.Canvas(buf);pdf.drawImage(ImageReader(img),30,500,width=550,height=110);pdf.save()
    a=account('v17-scan@example.test');p='/api/stories/'+c.post('/api/stories',headers=a,json={'name':'Fictional'}).json()['id']
    m=c.post(p+'/media',headers=a,files={'file':('scan.pdf',buf.getvalue(),'application/pdf')}).json()['id']
    route=p+'/media/'+m
    r=c.post(route+'/extract',headers=a);assert r.status_code==200,r.text
    seg=r.json()['segments'][0];assert 'antique harps' in seg['text'].lower() and 'page 1 embedded image OCR' in seg['locator']
    assert not c.post(p+'/ask',headers=a,json={'question':'harps'}).json()['evidence']
    assert c.post(route+'/candidates/'+seg['id']+'/accept',headers=a).status_code==200
    e=c.post(p+'/ask',headers=a,json={'question':'harps'}).json()['evidence'][0]
    assert e['locator']==seg['locator'] and e['media_id']==m

@pytest.mark.parametrize('question,body', [
    ('Where was Mira born?', 'Mira visited Pune where her sister was born.'),
    ('When did Mira die?', 'Mira remembered that her father died in 1980.'),
])
def test_explicit_named_subject_relation(question,body):
    from memory_assistant import answer
    assert not answer(question,[{'id':'m','body':body}])['evidence']

def test_followup_context_and_isolation():
    a=account('v17-followup@example.test');b=account('v17-followup-stranger@example.test')
    p='/api/stories/'+c.post('/api/stories',headers=a,json={'name':'Fictional Mira'}).json()['id']
    c.post(p+'/memories',headers=a,json={'body':'Mira was born in Pune in 1948.'})
    q={'question':'And where?','previous_question':'When was Mira born?'}
    v=c.post(p+'/companion',headers=a,json=q).json()
    assert v['resolved_question']=='Where was Mira born?' and v['evidence'][0]['quote']=='Mira was born in Pune in 1948.'
    assert c.post(p+'/companion',headers=b,json=q).status_code==404
    v=c.post(p+'/companion',headers=a,json={'question':'And where?'}).json()
    assert v['answerability']=='needs_clarification' and not v['evidence']
    v=c.post(p+'/companion',headers=a,json={'question':'And when?','previous_question':'Where did she work?'}).json()
    assert v['answerability']=='needs_clarification'
