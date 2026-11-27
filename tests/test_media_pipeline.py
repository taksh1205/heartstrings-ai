import io
import pytest
from test_app import account,c

def test_real_pdf_pipeline():
    pytest.importorskip('pypdf')
    from reportlab.pdfgen import canvas
    b=io.BytesIO(); pdf=canvas.Canvas(b);pdf.drawString(60,700,'She collected antique violins.');pdf.save()
    a=account('pdf-real@example.test'); other=account('pdf-other@example.test')
    s=c.post('/api/stories',headers=a,json={'name':'Synthetic archive'}).json()['id'];p='/api/stories/'+s
    m=c.post(p+'/media',headers=a,files={'file':('memory.pdf',b.getvalue(),'application/pdf')}).json()['id']; route=p+'/media/'+m
    v=c.post(route+'/extract',headers=a);assert v.status_code==200,v.text
    seg=v.json()['segments'][0];assert 'antique violins' in seg['text']
    assert not c.post(p+'/ask',headers=a,json={'question':'violins'}).json()['sources']
    accept=route+'/candidates/'+seg['id']+'/accept'
    assert c.post(accept,headers=other).status_code==404
    first=c.post(accept,headers=a).json();assert first==c.post(accept,headers=a).json()
    hits=c.post(p+'/ask',headers=a,json={'question':'violins'}).json()['sources'];assert hits[0]['media_id']==m and hits[0]['locator']=='page 1'
    assert len(c.post(route+'/extract',headers=a).json()['segments'])==1

def test_real_ocr():
    import shutil
    if not shutil.which('tesseract'):pytest.skip('Tesseract missing')
    pytest.importorskip('pytesseract')
    from PIL import Image,ImageDraw,ImageFont
    from media_intelligence import process
    import tempfile
    from pathlib import Path
    im=Image.new('RGB',(900,180),'white');ImageDraw.Draw(im).text((20,40),'Family garden memories',fill='black',font=ImageFont.truetype('DejaVuSans.ttf',48))
    with tempfile.TemporaryDirectory() as d:
        p=Path(d)/'sample.png';im.save(p);assert 'garden' in process(p,'image/png')[0]['text'].lower()
