import os, secrets, hashlib, hmac, json, re, io
from pathlib import Path
from intelligence import extract
import time
from database import connect, ensure_expiration, DuplicateAccount, PostgresConnection
from fastapi import FastAPI, HTTPException, Request, UploadFile, File, Form
from fastapi.responses import FileResponse, StreamingResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
import qrcode
ROOT=Path(__file__).parent
DATA=Path(os.getenv('HEARTSTRINGS_DATA',str(ROOT/'data')))
DATA.mkdir(parents=True,exist_ok=True)
app=FastAPI(title='HeartStrings',version='0.21.0')
# Per-IP sliding-window limits for credential and public AI routes (HEARTSTRINGS_RATE_LIMIT=0 disables).
from collections import deque
from threading import Lock
RATE_LIMITS={'/api/login':(10,60),'/api/register':(5,60),'ask':(30,60),'companion':(30,60)}
_hits={}; _hits_lock=Lock()
def rate_limited(request):
    if os.getenv('HEARTSTRINGS_RATE_LIMIT','1')=='0' or request.method!='POST': return False
    path=request.url.path
    key=path if path in RATE_LIMITS else path.rsplit('/',1)[-1] if path.startswith('/api/stories/') else None
    if key not in RATE_LIMITS: return False
    limit,window=RATE_LIMITS[key]; now=time.monotonic()
    ident=(request.client.host if request.client else '?',key)
    with _hits_lock:
        q=_hits.setdefault(ident,deque())
        while q and now-q[0]>window: q.popleft()
        if len(q)>=limit: return True
        q.append(now)
    return False

@app.middleware('http')
async def privacy_headers(request, call_next):
    if rate_limited(request):
        return Response('{"detail":"Too many requests. Please wait a minute and try again."}',status_code=429,
                        media_type='application/json',headers={'Retry-After':'60'})
    response = await call_next(request)
    response.headers['Referrer-Policy'] = 'no-referrer'
    response.headers['X-Content-Type-Options'] = 'nosniff'
    response.headers['X-Frame-Options'] = 'DENY'
    if request.url.path.startswith('/api/'):
        response.headers['Cache-Control'] = 'private, no-store'
        response.headers['X-Content-Type-Options'] = 'nosniff'
    return response

def db():
    return connect(DATA)

def wait_for_database(attempts=30, delay=1.0):
    """Container start-up: the database (and its DNS name) may not be ready yet."""
    for attempt in range(attempts):
        try:
            with db() as c:
                c.execute('SELECT 1').fetchone()
            return
        except Exception:
            if attempt == attempts - 1:
                raise
            time.sleep(delay)
wait_for_database()
with db() as c:
    c.executescript('''CREATE TABLE IF NOT EXISTS users(id TEXT PRIMARY KEY,email TEXT UNIQUE,password TEXT); CREATE TABLE IF NOT EXISTS sessions(token TEXT PRIMARY KEY,user_id TEXT REFERENCES users(id)); CREATE TABLE IF NOT EXISTS stories(id TEXT PRIMARY KEY,owner TEXT REFERENCES users(id),name TEXT,relation TEXT,public INTEGER DEFAULT 0); CREATE TABLE IF NOT EXISTS members(story TEXT REFERENCES stories(id),user_id TEXT REFERENCES users(id),PRIMARY KEY(story,user_id)); CREATE TABLE IF NOT EXISTS invites(token TEXT PRIMARY KEY,story TEXT REFERENCES stories(id)); CREATE TABLE IF NOT EXISTS memories(id TEXT PRIMARY KEY,story TEXT REFERENCES stories(id),author TEXT REFERENCES users(id),kind TEXT,body TEXT,approved INTEGER DEFAULT 0); CREATE TABLE IF NOT EXISTS media(id TEXT PRIMARY KEY,story TEXT REFERENCES stories(id),author TEXT REFERENCES users(id),name TEXT,mime TEXT,approved INTEGER DEFAULT 0);''')
with db() as c:
    ensure_expiration(c, 'sessions')
    ensure_expiration(c, 'invites')
    c.execute('CREATE TABLE IF NOT EXISTS fact_reviews(story TEXT, source TEXT, field TEXT, value TEXT, accepted INTEGER, PRIMARY KEY(story,source,field,value))')
with db() as c:
    c.execute("CREATE TABLE IF NOT EXISTS interviews(story TEXT REFERENCES stories(id), participant TEXT REFERENCES users(id), skipped TEXT NOT NULL DEFAULT '[]', revision INTEGER NOT NULL DEFAULT 0, PRIMARY KEY(story,participant))")
    c.execute("CREATE TABLE IF NOT EXISTS interview_turns(story TEXT, participant TEXT, revision INTEGER, field TEXT, memory TEXT, PRIMARY KEY(story,participant,revision))")
    # StoryGuide's structured reading of each answer (verbatim spans + follow-up), computed once.
    # Photo understanding: CLIP embedding, suggested scene tags and EXIF date per image (JSON).
    c.execute("CREATE TABLE IF NOT EXISTS photo_index(media TEXT PRIMARY KEY, story TEXT, info TEXT)")
    c.execute("CREATE TABLE IF NOT EXISTS interview_insights(story TEXT, participant TEXT, revision INTEGER, memory TEXT, payload TEXT, PRIMARY KEY(story,participant,revision))")
with db() as c:
    if isinstance(c, PostgresConnection):
        c.execute("CREATE TABLE IF NOT EXISTS media_candidates(id TEXT PRIMARY KEY, story TEXT, media TEXT, locator TEXT, body TEXT, memory TEXT)")
        # PostgreSQL B-tree entries cannot index arbitrary 20k-character text directly.
        c.execute("CREATE UNIQUE INDEX IF NOT EXISTS media_candidate_dedup ON media_candidates(media,locator,md5(body))")
    else:
        c.execute("CREATE TABLE IF NOT EXISTS media_candidates(id TEXT PRIMARY KEY, story TEXT, media TEXT, locator TEXT, body TEXT, memory TEXT, UNIQUE(media,locator,body))")
import jobs as jobqueue
with db() as c:
    c.execute(jobqueue.SCHEMA)
    # Who narrated a memory ('self' = the remembered person, in their own voice) and, for spoken
    # StoryGuide answers, the recording and transcript timings that let "Hear it" play the exact words.
    c.execute("CREATE TABLE IF NOT EXISTS memory_sources(memory TEXT PRIMARY KEY, story TEXT, narrator TEXT, media TEXT, "
              "segments TEXT, edited INTEGER NOT NULL DEFAULT 0)")
    if isinstance(c, PostgresConnection):
        c.execute("ALTER TABLE interviews ADD COLUMN IF NOT EXISTS speaker TEXT NOT NULL DEFAULT 'family'")
    elif 'speaker' not in {r[1] for r in c.execute('PRAGMA table_info(interviews)')}:
        c.execute("ALTER TABLE interviews ADD COLUMN speaker TEXT NOT NULL DEFAULT 'family'")
runner=jobqueue.Runner(db)
if os.getenv('HEARTSTRINGS_PERSIST_VECTORS') == '1':
    if not os.getenv('HEARTSTRINGS_DATABASE_URL'):
        raise RuntimeError('Persistent vectors require HEARTSTRINGS_DATABASE_URL')
    from vector_store import setup
    with db() as c:
        setup(c)
def uid(): return secrets.token_urlsafe(18)
def digest(x): return hashlib.sha256(x.encode()).hexdigest()
def password(p,s): return hashlib.scrypt(p.encode(),salt=bytes.fromhex(s),n=16384,r=8,p=1).hex()
def user(r):
    auth=r.headers.get('Authorization','')
    if not auth.startswith('Bearer ') or not auth[7:]: raise HTTPException(401,'Sign in required')
    token=auth[7:]
    with db() as c: row=c.execute('SELECT user_id FROM sessions WHERE token=? AND expires>?',(digest(token),int(time.time()))).fetchone()
    if not row: raise HTTPException(401,'Sign in required')
    return row[0]
def access(c,s,u=None,write=False,owner=False):
    row=c.execute('SELECT * FROM stories WHERE id=?',(s,)).fetchone()
    if not row: raise HTTPException(404,'Story not found')
    if row['owner']==u: return row
    if not owner and u and c.execute('SELECT 1 FROM members WHERE story=? AND user_id=?',(s,u)).fetchone(): return row
    if not owner and not write and row['public']: return row
    raise HTTPException(404,'Story not found')
def optional(r):
    return user(r) if r.headers.get('Authorization') else None
class Credentials(BaseModel):
    email:str=Field(min_length=3,max_length=254); password:str=Field(min_length=10,max_length=128)
class Story(BaseModel):
    name:str=Field(min_length=1,max_length=120); relation:str=Field(default='',max_length=80)
class Memory(BaseModel):
    body:str=Field(min_length=1,max_length=20000); kind:str='memory'
class Question(BaseModel):
    question:str=Field(min_length=1,max_length=1000)
    previous_question:str|None=Field(default=None,max_length=1000)
class Publish(BaseModel): public:bool
@app.post('/api/register')
def register(v:Credentials):
    s=secrets.token_hex(16); u=uid()
    try:
        with db() as c: c.execute('INSERT INTO users VALUES(?,?,?)',(u,v.email.lower().strip(),s+':'+password(v.password,s)))
    except DuplicateAccount: raise HTTPException(409,'Account exists')
    return login(v)
@app.post('/api/login')
def login(v:Credentials):
    with db() as c:
        row=c.execute('SELECT * FROM users WHERE email=?',(v.email.lower().strip(),)).fetchone()
        if not row: raise HTTPException(401,'Invalid credentials')
        s,p=row['password'].split(':')
        if not hmac.compare_digest(password(v.password,s),p): raise HTTPException(401,'Invalid credentials')
        t=uid(); c.execute('INSERT INTO sessions(token,user_id,expires) VALUES(?,?,?)',(digest(t),row['id'],int(time.time())+86400))
    return {'token':t}
@app.post('/api/logout')
def logout(r:Request):
    user(r)
    with db() as c: c.execute('DELETE FROM sessions WHERE token=?',(digest(r.headers['Authorization'].removeprefix('Bearer ')),))
    return {'ok':True}
@app.get('/api/stories')
def stories(r:Request):
    u=user(r)
    with db() as c: return [dict(x) for x in c.execute('SELECT * FROM stories WHERE owner=? OR id IN (SELECT story FROM members WHERE user_id=?)',(u,u))]
@app.post('/api/stories')
def create(v:Story,r:Request):
    u=user(r); s=uid()
    with db() as c: c.execute('INSERT INTO stories VALUES(?,?,?,?,0)',(s,u,v.name,v.relation))
    return {'id':s}
@app.get('/api/stories/{s}')
def get(s:str,r:Request):
    u=optional(r)
    with db() as c:
        row=access(c,s,u); own=row['owner']==u
        contributor=bool(own or (u and c.execute('SELECT 1 FROM members WHERE story=? AND user_id=?',(s,u)).fetchone()))
        viewer=u if contributor else None
        pinfo=photo_info(c,s)
        answers={x[0] for x in c.execute("SELECT media FROM jobs WHERE story=? AND kind='voice_answer'",(s,))}
        return {'id':s,'name':row['name'],'relation':row['relation'],'public':bool(row['public']),'owner':own,'can_contribute':contributor,'memories':[dict(x) for x in c.execute('SELECT id,kind,body,approved FROM memories WHERE story=? AND (author=? OR (kind!=\'letter\' AND (approved=1 OR ?)))',(s,viewer,own))],'media':[dict(dict(x),photo=pinfo.get(x['id']),storyguide_answer=x['id'] in answers) for x in c.execute('SELECT id,name,mime,approved FROM media WHERE story=? AND (approved=1 OR author=? OR ?)',(s,viewer,own))]}
@app.post('/api/stories/{s}/memories')
def add(s:str,v:Memory,r:Request):
    u=user(r); m=uid()
    if v.kind not in ('memory','tribute','interview','timeline','letter'): raise HTTPException(422,'Invalid kind')
    with db() as c:
        row=access(c,s,u,write=True); c.execute('INSERT INTO memories VALUES(?,?,?,?,?,?)',(m,s,u,v.kind,v.body,int(row['owner']==u and v.kind!='letter')))
    return {'id':m}
@app.post('/api/stories/{s}/approve/{m}')
def approve(s:str,m:str,r:Request):
    with db() as c:
        access(c,s,user(r),owner=True); c.execute('UPDATE memories SET approved=1 WHERE story=? AND id=? AND kind!=\'letter\'',(s,m)); c.execute('UPDATE media SET approved=1 WHERE story=? AND id=?',(s,m))
    return {'ok':True}
@app.post('/api/stories/{s}/publish')
def publish(s:str,v:Publish,r:Request):
    with db() as c: access(c,s,user(r),owner=True); c.execute('UPDATE stories SET public=? WHERE id=?',(int(v.public),s))
    return {'public':v.public}
@app.post('/api/stories/{s}/invite')
def invite(s:str,r:Request):
    t=uid()
    with db() as c: access(c,s,user(r),owner=True); c.execute('INSERT INTO invites(token,story,expires) VALUES(?,?,?)',(digest(t),s,int(time.time())+7*86400))
    return {'token':t,'expires_in_seconds':7*86400}
@app.get('/api/stories/{s}/collaboration')
def collaboration(s:str,r:Request):
    with db() as c:
        access(c,s,user(r),owner=True)
        return {'members':[dict(x) for x in c.execute('SELECT users.id,users.email FROM members JOIN users ON users.id=members.user_id WHERE members.story=? ORDER BY users.email',(s,))], 'pending_invites':c.execute('SELECT COUNT(*) FROM invites WHERE story=? AND expires>?',(s,int(time.time()))).fetchone()[0]}
@app.delete('/api/stories/{s}/members/{member}')
def revoke_member(s:str,member:str,r:Request):
    with db() as c:
        access(c,s,user(r),owner=True)
        c.execute('DELETE FROM members WHERE story=? AND user_id=?',(s,member))
    return {'ok':True}
@app.delete('/api/stories/{s}/invites')
def revoke_invites(s:str,r:Request):
    with db() as c:
        access(c,s,user(r),owner=True)
        c.execute('DELETE FROM invites WHERE story=?',(s,))
    return {'ok':True}
@app.post('/api/join/{t}')
def join(t:str,r:Request):
    u=user(r)
    with db() as c:
        c.execute('BEGIN IMMEDIATE'); row=c.execute('SELECT story FROM invites WHERE token=? AND expires>?',(digest(t),int(time.time()))).fetchone()
        if not row: raise HTTPException(404,'Invalid invitation')
        c.execute('INSERT INTO members VALUES(?,?) ON CONFLICT(story,user_id) DO NOTHING',(row[0],u)); c.execute('DELETE FROM invites WHERE token=?',(digest(t),))
    return {'id':row[0]}
@app.post('/api/stories/{s}/media')
async def upload(s:str,r:Request,file:UploadFile=File(...)):
    u=user(r); m=uid(); mime=file.content_type or ''
    allowed={'image/jpeg','image/png','image/webp','audio/mpeg','audio/wav','audio/webm','audio/mp4','video/mp4','video/webm','application/pdf'}
    if mime not in allowed: raise HTTPException(415,'Unsupported media')
    with db() as c: row=access(c,s,u,write=True)
    content=await file.read(25*1024*1024+1)
    if not content: raise HTTPException(422,'Empty media file')
    if len(content)>25*1024*1024: raise HTTPException(413,'Maximum 25 MB')
    try:
        with db() as c:
            c.execute('BEGIN IMMEDIATE')
            row=access(c,s,u,write=True)
            (DATA/m).write_bytes(content)
            c.execute('INSERT INTO media VALUES(?,?,?,?,?,?)',(m,s,u,Path(file.filename or 'media').name,mime,int(row['owner']==u)))
    except Exception:
        (DATA/m).unlink(missing_ok=True)
        raise
    import photos
    job=None
    if mime.startswith('image/') and photos.configured():
        # Photo understanding (local CLIP) runs in the background; the upload returns at once.
        job=jobqueue.view(runner.enqueue(s,u,'photo',media=m))
    return {'id':m,'photo':None,'job':job}

@jobqueue.handler('photo')
def photo_job(job,progress):
    """Embed an image for semantic search, with scene suggestions and EXIF date."""
    import photos
    s,m=job['story'],job['media']
    progress(0.1,'Looking at the photo')
    info=photos.analyze(DATA/m)
    with db() as c:
        if not c.execute('SELECT 1 FROM media WHERE story=? AND id=?',(s,m)).fetchone(): raise jobqueue.JobError('The photo was removed.')
        c.execute('INSERT INTO photo_index VALUES(?,?,?) ON CONFLICT(media) DO UPDATE SET info=excluded.info',(m,s,json.dumps(info)))
    return {'photo':{k:v for k,v in info.items() if k!='embedding'}}

def photo_info(c,s):
    return {row['media']:{k:v for k,v in json.loads(row['info']).items() if k!='embedding'}
            for row in c.execute('SELECT media,info FROM photo_index WHERE story=?',(s,))}

def photo_answer(c,s,row,question,viewer,owner):
    """'Show me photos of her garden': the answer is the matching photos themselves."""
    import photos
    if not photos.PHOTO_QUESTION.search(question): return None
    base={'evidence':[],'sources':[],'short_answer':None,'llm_judgement':None,'excluded_passages':[],
          'notice':'Photos are matched by visual similarity (local CLIP); suggested tags are not facts.',
          'question_analysis':{'kind':'photo','about':row['name']},'latency_seconds':0}
    if not photos.configured():
        return dict(base,answer='Photo search needs the local vision model (HEARTSTRINGS_CLIP_MODEL).',
                    answerability='insufficient_evidence',photos=[],mode='photo search unavailable',tier='photo',warning='Vision model not configured.')
    visible=[dict(json.loads(x['info']),id=x['media'],name=x['name'],mime=x['mime']) for x in c.execute(
        'SELECT p.media,p.info,m.name,m.mime FROM photo_index p JOIN media m ON m.id=p.media WHERE p.story=? AND (m.approved=1 OR m.author=? OR ?)',
        (s,viewer,owner))]
    names=[w for w in re.findall(r"[A-Z][a-z]+",row['name'])]
    started=time.perf_counter()
    text,hits=photos.search(question,visible,names)
    found=[{'media_id':h['id'],'name':h['name'],'mime':h['mime'],'score':h['score'],'taken':h.get('taken'),
            'suggested_tags':h.get('suggested_tags',[])} for h in hits]
    return dict(base,answer=(f'{len(found)} photo(s) match “{text}”.' if found else f'No photo in the archive matches “{text}”.'),
                answerability='photo_results' if found else 'insufficient_evidence',photos=found,
                mode='photo search (local CLIP)',tier='photo',warning=None,latency_seconds=round(time.perf_counter()-started,4))
@app.get('/api/stories/{s}/media/{m}')
def media(s:str,m:str,r:Request):
    u=optional(r)
    with db() as c:
        row=access(c,s,u); f=c.execute('SELECT * FROM media WHERE story=? AND id=?',(s,m)).fetchone()
        member=bool(u and c.execute('SELECT 1 FROM members WHERE story=? AND user_id=?',(s,u)).fetchone())
        if not f or not (f['approved'] or (member and f['author']==u) or row['owner']==u): raise HTTPException(404,'Media not found')
    return FileResponse(DATA/m,media_type=f['mime'],headers={'X-Content-Type-Options':'nosniff','Cache-Control':'private, no-store','Content-Security-Policy':"default-src 'none'; sandbox"})
@app.get('/api/stories/{s}/qr')
def qr(s:str,r:Request):
    with db() as c: access(c,s,optional(r))
    # New QR codes open the public memorial page; older codes (/?story=) still open the workspace.
    base=os.getenv('PUBLIC_BASE_URL',str(r.base_url).rstrip('/')); b=io.BytesIO(); qrcode.make(base+'/memorial/'+s).save(b,format='PNG'); return Response(b.getvalue(),media_type='image/png')
@app.get('/api/stories/{s}/export')
def export(s:str,r:Request):
    import zipfile
    u=user(r); b=io.BytesIO()
    with db() as c:
        access(c,s,u,owner=True); data=get(s,r)
        with zipfile.ZipFile(b,'w',zipfile.ZIP_DEFLATED) as z:
            z.writestr('story.json',json.dumps(data,indent=2));
            for f in data['media']: z.write(DATA/f['id'],'media/'+f['id'])
    return Response(b.getvalue(),media_type='application/zip',headers={'Content-Disposition':'attachment; filename=story.zip'})
MEMORY_COLUMNS=("m.id,m.body,m.kind,COALESCE(mc.media,ms.media) AS media_id,mc.locator,it.field AS interview_field,"
                "ms.narrator,ms.segments FROM memories m LEFT JOIN media_candidates mc ON mc.memory=m.id "
                "LEFT JOIN interview_turns it ON it.memory=m.id LEFT JOIN memory_sources ms ON ms.memory=m.id")
def memory_docs(rows):
    out=[]
    for x in rows:
        d={k:v for k,v in dict(x).items() if v is not None or k in ('media_id','locator','interview_field')}
        if d.get('segments'): d['segments']=json.loads(d['segments'])
        else: d.pop('segments',None)
        if d.get('media_id') and not d.get('locator') and d.get('segments'):
            d['locator']=f"{d['segments'][0]['start']:.2f}–{d['segments'][-1]['end']:.2f}s"
        out.append(d)
    return out
def corpus(c,s): return memory_docs(c.execute(f"SELECT {MEMORY_COLUMNS} WHERE m.story=? AND m.approved=1 AND m.kind!='letter'",(s,)))
from memory_assistant import answer as memory_answer

@app.post('/api/stories/{s}/ask')
def ask(s:str,v:Question,r:Request):
    with db() as c:
        row=access(c,s,optional(r)); docs=corpus(c,s)
        found=photo_answer(c,s,row,v.question,None,False)  # public search: approved photos only
    if found: return found
    return memory_answer(v.question,docs,archive=s,subject=row['name'],relation=row['relation'])

@app.post('/api/stories/{s}/companion')
def companion(s:str,v:Question,r:Request):
    # External generation is never invoked by a public memorial read.
    with db() as c:
        u=user(r); row=access(c,s,u,write=True); docs=corpus(c,s)
        found=photo_answer(c,s,row,v.question,u,row['owner']==u)
    if found: return dict(found,resolved_question=v.question)
    from conversation import resolve
    query, clarification=resolve(v.question,v.previous_question)
    if clarification:
        return {'answer':clarification,'sources':[],'evidence':[],'mode':'clarification','answerability':'needs_clarification','warning':None,'notice':'No archive facts were inferred.','resolved_question':None}
    return dict(memory_answer(query,docs,use_local_model=True,archive=s,subject=row['name'],relation=row['relation']),resolved_question=query)

@app.get('/api/stories/{s}/guide')
def guide(s:str,r:Request):
    with db() as c: access(c,s,user(r),write=True); docs=corpus(c,s)
    text=' '.join(d['body'] for d in docs).lower(); fields={'birth':r'\bborn\b|birth','career':r'teacher|worked|career|profession','family':r'married|children|family','interests':r'loved|hobby|favorite','qualities':r'kind|generous|patient|personality'}
    questions={'birth':'Where and when were they born?','career':'What did they do for work or study?','family':'Who were the important people in their life?','interests':'What did they enjoy doing?','qualities':'What qualities made them special?'}
    missing=[k for k,p in fields.items() if not re.search(p,text)]; q=[questions[k] for k in missing] or ['What is a memory you hope future generations will know?']; generated=None
    return {'missing':missing,'question':generated or q[0],'mode':'llm' if generated else 'heuristic'}
@app.get('/api/stories/{s}/memorial')
def memorial_data(s:str,r:Request):
    """Everything the public memorial page shows. Approved, non-letter material and confirmed facts only."""
    from biography import build_biography
    from grounding import is_instruction
    from memory_graph import build_graph
    with db() as c:
        row=access(c,s,optional(r)); docs=corpus(c,s)
        reviewed=reviewed_facts(c,s,docs)
        pinfo=photo_info(c,s)
        media=[dict(x) for x in c.execute('SELECT id,name,mime FROM media WHERE story=? AND approved=1',(s,))]
        segments=[dict(x) for x in c.execute(
            'SELECT mc.media,mc.locator,mc.memory,m.body FROM media_candidates mc JOIN memories m ON m.id=mc.memory '
            'WHERE mc.story=? AND m.approved=1 ORDER BY mc.media,mc.locator',(s,))]
        memories=[dict(x) for x in c.execute(
            "SELECT id,kind,body FROM memories WHERE story=? AND approved=1 AND kind!='letter'",(s,))]
        spoken=[dict(x) for x in c.execute(
            "SELECT ms.memory,ms.media,ms.narrator,ms.segments,m.body,it.field FROM memory_sources ms "
            "JOIN memories m ON m.id=ms.memory LEFT JOIN interview_turns it ON it.memory=m.id "
            "WHERE ms.story=? AND ms.media IS NOT NULL AND m.approved=1",(s,))]
        # Recordings made for StoryGuide but never saved as an answer (a retake) stay private.
        drafts={x[0] for x in c.execute("SELECT media FROM jobs WHERE story=? AND kind='voice_answer'",(s,))}
    bio=build_biography(docs,reviewed)
    confirmed={f['field']:f['value'] for f in reviewed['facts'] if f['status']=='confirmed'}
    timeline=build_graph(s,row['name'],reviewed['facts'],docs)['timeline']
    by_media={}
    for seg in segments: by_media.setdefault(seg['media'],[]).append({'locator':seg['locator'],'text':seg['body'],'memory':seg['memory']})
    # Spoken StoryGuide answers: each transcript sentence plays its own seconds of the recording.
    from interview import question_for
    answered={}
    for x in spoken:
        if is_instruction(x['body']): continue
        answered[x['media']]={'question':question_for(x['field'],x['narrator']) if x['field'] else None,'narrator':x['narrator']}
        for g in json.loads(x['segments'] or '[]'):
            by_media.setdefault(x['media'],[]).append({'locator':f"{g['start']:.2f}–{g['end']:.2f}s",'text':x['body'][g['char_start']:g['char_end']],'memory':x['memory']})
    transcribed={x['memory'] for x in segments}
    return {'id':s,'name':row['name'],'public':bool(row['public']),
            'born':{k:confirmed.get(k) for k in ('birth_year','birthplace')},
            'biography':bio,
            'timeline':[{'year':t['year'],'quote':t['quote'],'source_id':t['source_id']} for t in timeline],
            'photos':[dict(m,photo=pinfo.get(m['id'])) for m in media if m['mime'].startswith('image/')],
            'voices':[dict(m,segments=by_media.get(m['id'],[]),**answered.get(m['id'],{})) for m in media
                      if m['mime'].startswith(('audio/','video/')) and (m['id'] in answered or m['id'] not in drafts)],
            # Memories containing instructions to an AI are never shown on the public page.
            'memories':[m for m in memories if m['id'] not in transcribed and m['kind']!='interview' and not is_instruction(m['body'])],
            'interview_answers':len([m for m in memories if m['kind']=='interview'])}

@app.get('/memorial/{s}')
def memorial_page(s:str):
    return FileResponse(ROOT/'static/memorial.html')

@app.get('/api/stories/{s}/biography')
def bio(s:str,r:Request):
    # Public reads never transmit archive content to an external provider.
    from biography import build_biography
    with db() as c:
        access(c,s,optional(r)); docs=corpus(c,s)
        return build_biography(docs,reviewed_facts(c,s,docs))
class FactReview(BaseModel):
    source_id:str
    field:str
    value:str
    accepted:bool
@app.get('/api/stories/{s}/intelligence')
def intelligence(s:str,r:Request):
    with db() as c:
        access(c,s,user(r),write=True)
        return reviewed_facts(c,s,corpus(c,s))
@app.post('/api/stories/{s}/intelligence/review')
def review_fact(s:str,v:FactReview,r:Request):
    with db() as c:
        access(c,s,user(r),owner=True)
        if not any((f['source_id'],f['field'],f['value'])==(v.source_id,v.field,v.value) for f in extract(corpus(c,s))['facts']):raise HTTPException(404,'Candidate not found')
        c.execute('INSERT INTO fact_reviews VALUES(?,?,?,?,?) ON CONFLICT(story,source,field,value) DO UPDATE SET accepted=excluded.accepted',(s,v.source_id,v.field,v.value,int(v.accepted)))
    return {'ok':True}

@app.get('/api/stories/{s}/graph')
def graph(s:str,r:Request):
    from memory_graph import build_graph
    with db() as c:
        row=access(c,s,user(r),write=True)
        docs=corpus(c,s)
    return build_graph(s,row['name'],intelligence(s,r)['facts'],docs)

@app.get('/api/stories/{s}/media/{m}/scenes')
def video_scenes(s:str,m:str,r:Request):
    from video_index import index_scenes
    with db() as c:
        access(c,s,user(r),owner=True)
        f=c.execute('SELECT * FROM media WHERE story=? AND id=? AND approved=1',(s,m)).fetchone()
        if not f: raise HTTPException(404,'Approved media not found')
        if not f['mime'].startswith('video/'): raise HTTPException(422,'Video required')
    try:
        return index_scenes(DATA/m)
    except ImportError:
        raise HTTPException(503,'Install optional vision dependencies')
    except Exception:
        raise HTTPException(422,'Video indexing failed')

@app.post('/api/stories/{s}/media/{m}/extract',status_code=202)
def extract_media(s:str,m:str,r:Request):
    """Queue local text/speech extraction. Poll GET /api/stories/{s}/jobs/{job} for progress."""
    import media_intelligence
    u=user(r)
    with db() as c:
        access(c,s,u,owner=True)
        f=c.execute('SELECT * FROM media WHERE story=? AND id=? AND approved=1',(s,m)).fetchone()
        if not f: raise HTTPException(404,'Approved media not found')
    reason=media_intelligence.unavailable(f['mime'])
    if reason: raise HTTPException(503,reason)
    return jobqueue.view(runner.enqueue(s,u,'extract',media=m))

@jobqueue.handler('extract')
def extract_job(job,progress):
    import media_intelligence
    s,m=job['story'],job['media']
    with db() as c:
        f=c.execute('SELECT * FROM media WHERE story=? AND id=? AND approved=1',(s,m)).fetchone()
    if not f: raise jobqueue.JobError('The media is no longer available.')
    try:
        segments=media_intelligence.process(DATA/m,f['mime'],progress)
    except (ImportError,KeyError): raise
    except Exception as exc:
        raise jobqueue.JobError('Media extraction failed.') from exc
    # Candidates only: explicit human approval is required before indexing.
    with db() as c:
        if not c.execute('SELECT 1 FROM media WHERE story=? AND id=? AND approved=1',(s,m)).fetchone(): raise jobqueue.JobError('The media is no longer available.')
        for seg in segments:
            c.execute('INSERT INTO media_candidates VALUES(?,?,?,?,?,NULL) ON CONFLICT DO NOTHING',(uid(),s,m,seg['locator'],seg['text']))
        candidates=[dict(x) for x in c.execute('SELECT id,locator,body AS text,memory FROM media_candidates WHERE story=? AND media=?',(s,m))]
    return {'media_id':m,'segments':candidates,'status':'review_required'}

@app.get('/api/stories/{s}/jobs/{j}')
def job_status(s:str,j:str,r:Request):
    u=user(r)
    with db() as c:
        row=access(c,s,u)
        job=runner.get(c,s,j)
    if not job or (job['created_by']!=u and row['owner']!=u): raise HTTPException(404,'Job not found')
    return jobqueue.view(job)

@app.get('/api/stories/{s}/jobs')
def job_list(s:str,r:Request):
    """This person's recent jobs in the StoryThread, newest first (to resume progress after a reload)."""
    u=user(r)
    with db() as c:
        access(c,s,u)
        rows=[dict(x) for x in c.execute('SELECT * FROM jobs WHERE story=? AND created_by=? ORDER BY created DESC LIMIT 20',(s,u))]
    return [jobqueue.view(x,include_result=False) for x in rows]

@app.get('/api/stories/{s}/media/{m}/candidates')
def media_candidates(s:str,m:str,r:Request):
    with db() as c:
        access(c,s,user(r),owner=True)
        return [dict(x) for x in c.execute('SELECT id,locator,body AS text,memory FROM media_candidates WHERE story=? AND media=?',(s,m))]

@app.post('/api/stories/{s}/media/{m}/candidates/{candidate}/accept')
def accept_candidate(s:str,m:str,candidate:str,r:Request):
    u=user(r)
    with db() as c:
        c.execute('BEGIN IMMEDIATE')
        access(c,s,u,owner=True)
        row=c.execute('SELECT * FROM media_candidates WHERE story=? AND media=? AND id=?',(s,m,candidate)).fetchone()
        if not row: raise HTTPException(404,'Candidate not found')
        if row['memory']: return {'id':row['memory']}
        mid=uid()
        c.execute('INSERT INTO memories VALUES(?,?,?,?,?,1)',(mid,s,u,'memory',row['body']))
        c.execute('UPDATE media_candidates SET memory=? WHERE id=?',(mid,candidate))
        return {'id':mid}

class InterviewTurn(BaseModel):
    revision:int=Field(ge=0)
    field:str|None=None
    answer:str=Field(default='',max_length=20000)
    skip:bool=False
    voice_media:str|None=Field(default=None,max_length=64)   # a recording from POST /interview/voice
class Speaker(BaseModel):
    speaker:str=Field(pattern='^(family|self)$')

def model_facts(c,s,docs):
    """Validated StoryGuide extractions for memories in this view (verbatim values only)."""
    visible={d['id']:d for d in docs}; out=[]
    for row in c.execute('SELECT memory,payload FROM interview_insights WHERE story=?',(s,)):
        doc=visible.get(row['memory'])
        if not doc: continue
        for f in json.loads(row['payload']).get('facts',[]):
            if f.get('certainty')=='stated' and f.get('extractor')=='local LLM' and f['value'] in doc['body']:
                out.append({'field':f['field'],'value':f['value'],'source_id':doc['id'],'quote':doc['body'],'extractor':'local LLM'})
    return out

def reviewed_facts(c,s,docs):
    story=c.execute('SELECT name,relation FROM stories WHERE id=?',(s,)).fetchone()
    result=extract(docs,model_facts(c,s,docs),subject=story['name'] if story else None,relation=story['relation'] if story else None)
    reviews={(x['source'],x['field'],x['value']):x['accepted'] for x in c.execute('SELECT * FROM fact_reviews WHERE story=?',(s,))}
    for f in result['facts']:
        v=reviews.get((f['source_id'],f['field'],f['value']))
        if v is not None: f['status']='confirmed' if v else 'rejected'
    result['conflicts'] = [dict(x,candidates=[f for f in x['candidates'] if f['status']!='rejected']) for x in result['conflicts']]
    result['conflicts'] = [x for x in result['conflicts'] if len({f['value'].casefold() for f in x['candidates']})>1]
    return result

def interview_state(c,s,u):
    from interview import plan, enrich
    row=c.execute('SELECT * FROM interviews WHERE story=? AND participant=?',(s,u)).fetchone()
    skipped=json.loads(row['skipped']) if row else []
    revision=row['revision'] if row else 0
    speaker=row['speaker'] if row else 'family'
    docs=memory_docs(c.execute(f"SELECT {MEMORY_COLUMNS} WHERE m.story=? AND m.kind!='letter' AND (m.approved=1 OR m.author=?)",(s,u)))
    result=reviewed_facts(c,s,docs)
    history=[dict(x) for x in c.execute('SELECT it.revision,it.field,m.body AS answer FROM interview_turns it LEFT JOIN memories m ON m.id=it.memory WHERE it.story=? AND it.participant=? ORDER BY it.revision DESC LIMIT 50',(s,u))]
    history.reverse()
    state=dict(plan(docs,skipped,result,speaker),revision=revision,skipped=skipped,speaker=speaker,mode='deterministic interview planner')
    state=enrich(state,history,result['facts'])
    latest=c.execute('SELECT revision,payload FROM interview_insights WHERE story=? AND participant=? ORDER BY revision DESC LIMIT 1',(s,u)).fetchone()
    state['understood']=None; state['follow_up']=None
    if latest and latest['revision']==revision-1:
        insight=json.loads(latest['payload'])
        state['understood']={'facts':insight.get('facts',[]),'mode':insight.get('mode')}
        state['follow_up']=insight.get('follow_up')
        if insight.get('warning'): state['understanding_warning']=insight['warning']
    return state

@app.get('/api/stories/{s}/interview')
def interview_get(s:str,r:Request):
    u=user(r)
    with db() as c:
        access(c,s,u,write=True)
        state=interview_state(c,s,u)
    from interview import model_plan
    return model_plan(state)

@app.put('/api/stories/{s}/interview/speaker')
def interview_speaker(s:str,v:Speaker,r:Request):
    """Who is answering: a relative ('family') or the remembered person themself ('self')."""
    u=user(r)
    with db() as c:
        c.execute('BEGIN IMMEDIATE')
        access(c,s,u,write=True)
        c.execute("INSERT INTO interviews(story,participant,skipped,revision,speaker) VALUES(?,?,'[]',0,?) "
                  "ON CONFLICT(story,participant) DO UPDATE SET speaker=excluded.speaker",(s,u,v.speaker))
        state=interview_state(c,s,u)
    from interview import model_plan
    return model_plan(state)

@app.post('/api/stories/{s}/interview/voice',status_code=202)
async def interview_voice(s:str,r:Request,file:UploadFile=File(...)):
    """A spoken answer: stored as an original recording, transcribed locally in the background.
    The transcript comes back as a draft the speaker can check before saving it as the answer."""
    import media_intelligence
    u=user(r); mime=(file.content_type or '').split(';')[0]
    if mime not in {'audio/webm','audio/ogg','audio/wav','audio/mpeg','audio/mp4','video/webm'}: raise HTTPException(415,'Unsupported recording')
    reason=media_intelligence.unavailable('audio/'+mime.split('/')[1])
    if reason: raise HTTPException(503,reason)
    content=await file.read(25*1024*1024+1)
    if not content: raise HTTPException(422,'Empty recording')
    if len(content)>25*1024*1024: raise HTTPException(413,'Maximum 25 MB')
    m=uid()
    with db() as c:
        c.execute('BEGIN IMMEDIATE')
        row=access(c,s,u,write=True)
        field=interview_state(c,s,u)['field'] or 'memory'
        (DATA/m).write_bytes(content)
        from intelligence import LABELS
        name=f"StoryGuide answer – {LABELS.get(field,'memory')}.{ {'audio/webm':'webm','video/webm':'webm','audio/ogg':'ogg','audio/wav':'wav','audio/mpeg':'mp3','audio/mp4':'m4a'}[mime] }"
        c.execute('INSERT INTO media VALUES(?,?,?,?,?,?)',(m,s,u,name,'audio/webm' if mime=='video/webm' else mime,int(row['owner']==u)))
    return jobqueue.view(runner.enqueue(s,u,'voice_answer',media=m,payload={'field':field}))

@jobqueue.handler('voice_answer')
def voice_answer_job(job,progress):
    import media_intelligence
    progress(0.05,'Listening')
    segments=media_intelligence.transcribe(DATA/job['media'],progress)
    transcript=''; timed=[]
    for seg in segments:
        if transcript: transcript+=' '
        timed.append({'start':seg['start'],'end':seg['end'],'char_start':len(transcript),'char_end':len(transcript)+len(seg['text'])})
        transcript+=seg['text']
    if not transcript: raise jobqueue.JobError('No speech was heard in the recording. Please try again closer to the microphone.')
    return {'media_id':job['media'],'transcript':transcript,'segments':timed}

def voice_transcript(c,s,u,media_id):
    """The finished transcript of this person's own recorded answer, or a 4xx."""
    f=c.execute('SELECT * FROM media WHERE story=? AND id=? AND author=?',(s,media_id,u)).fetchone()
    if not f or not f['mime'].startswith('audio/'): raise HTTPException(404,'Recording not found')
    job=c.execute("SELECT * FROM jobs WHERE story=? AND media=? AND kind='voice_answer' AND status='done' ORDER BY updated DESC LIMIT 1",(s,media_id)).fetchone()
    if not job: raise HTTPException(409,'The recording is still being transcribed')
    if c.execute('SELECT 1 FROM memory_sources WHERE media=?',(media_id,)).fetchone(): raise HTTPException(409,'This recording is already an answer')
    return json.loads(job['result'])

@app.post('/api/stories/{s}/interview')
def interview_turn(s:str,v:InterviewTurn,r:Request):
    u=user(r)
    if v.skip == bool(v.answer.strip()): raise HTTPException(422,'Provide an answer or skip, not both')
    if v.skip and v.voice_media: raise HTTPException(422,'A skipped question has no recording')
    # Read the current question, then understand the answer outside any write transaction:
    # a slow local model must never hold the database lock.
    with db() as c:
        row=access(c,s,u,write=True)
        state=interview_state(c,s,u)
        if state['revision']!=v.revision or (v.field is not None and v.field!=state['field']): raise HTTPException(409,'Interview changed; refresh before answering')
        if state['complete']: raise HTTPException(409,'Interview complete')
        if v.voice_media: voice_transcript(c,s,u,v.voice_media)
    insight=None
    if not v.skip:
        from interview import understand
        insight=understand(v.answer.strip(),state['field'],state['history'],[row['name']],state['speaker'],row['relation'])
    with db() as c:
        c.execute('BEGIN IMMEDIATE')
        row=access(c,s,u,write=True)
        state=interview_state(c,s,u)
        if state['revision']!=v.revision or (v.field is not None and v.field!=state['field']): raise HTTPException(409,'Interview changed; refresh before answering')
        if state['complete']: raise HTTPException(409,'Interview complete')
        skipped=state['skipped']; m=None
        if v.skip: skipped.append(state['field'])
        else:
            m=uid(); answer=v.answer.strip()
            c.execute('INSERT INTO memories VALUES(?,?,?,?,?,?)',(m,s,u,'interview',answer,int(row['owner']==u)))
            c.execute('INSERT INTO interview_insights VALUES(?,?,?,?,?)',(s,u,v.revision,m,json.dumps(insight)))
            if v.voice_media or state['speaker']=='self':
                voice=voice_transcript(c,s,u,v.voice_media) if v.voice_media else None
                # Timings stay exact only if the words were kept as heard; a corrected transcript
                # still links to the whole recording.
                edited=bool(voice) and answer!=voice['transcript'].strip()
                segments=json.dumps(voice['segments']) if voice and not edited else None
                if voice and edited:
                    segments=json.dumps([{'start':voice['segments'][0]['start'],'end':voice['segments'][-1]['end'],'char_start':0,'char_end':len(answer)}])
                c.execute('INSERT INTO memory_sources VALUES(?,?,?,?,?,?)',(m,s,state['speaker'],v.voice_media,segments,int(edited)))
        c.execute("INSERT INTO interviews(story,participant,skipped,revision,speaker) VALUES(?,?,?,?,?) ON CONFLICT(story,participant) DO UPDATE SET skipped=excluded.skipped, revision=excluded.revision",(s,u,json.dumps(skipped),v.revision+1,state['speaker']))
        c.execute('INSERT INTO interview_turns VALUES(?,?,?,?,?)',(s,u,v.revision,state['field'],m))
        updated=interview_state(c,s,u)
    from interview import model_plan
    return model_plan(updated)

@app.get('/health')
def health():return {'status':'ok'}
@app.get('/ready')
def readiness():
    # Do not disclose connection strings or backend error details to clients.
    try:
        with db() as c:
            c.execute('SELECT 1 FROM stories LIMIT 1').fetchone()
            if os.getenv('HEARTSTRINGS_PERSIST_VECTORS') == '1':
                c.execute('SELECT 1 FROM passage_vectors LIMIT 1').fetchone()
    except Exception:
        return Response(content='{"status":"unavailable"}',media_type='application/json',status_code=503)
    return {'status':'ready'}
app.mount('/static',StaticFiles(directory=ROOT/'static'),name='static')
app.mount('/assets',StaticFiles(directory=ROOT/'marketing/assets'),name='marketing-assets')
@app.get('/workspace')
def workspace(): return FileResponse(ROOT/'static/index.html')
@app.get('/')
def home(r:Request):
    # Preserve previously generated QR codes and invitation links.
    if 'story' in r.query_params or 'invite' in r.query_params:
        return workspace()
    return FileResponse(ROOT/'marketing/index.html')

# Jobs interrupted by a restart resume now.
runner.recover()
