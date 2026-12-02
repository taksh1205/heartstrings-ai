/* HeartStrings workspace. Every value from the server is rendered with textContent (no HTML injection). */
'use strict';

let token = sessionStorage.getItem('hs-token') || '';
let current = '';
let state = null;
let previousCompanionQuestion = null;
let companionThread = [];
let objectUrls = [];
const $ = (id) => document.getElementById(id);
const params = new URLSearchParams(location.search);
const workspace = $('workspace');

const FIELD_LABELS = {
  birth_year: 'Birth year', birthplace: 'Birthplace', career: 'Work', interest: 'Loved doing', family: 'Family',
  education: 'Education', places: 'Places', personality: 'Personality', saying: 'Saying', tradition: 'Tradition',
  values: 'Values', favorites: 'Favourites', milestone: 'Proudest moments', challenges: 'Hard times', legacy: 'Legacy',
};
const STATUS = {
  answered: ['Answered from the archive', 'ok'],
  candidate_retrieval: ['Matching memories', 'info'],
  uncertain: ['Mentioned only with uncertainty', 'warn'],
  conflict: ['Family accounts differ', 'alert'],
  insufficient_evidence: ['Not in the archive', 'muted'],
  photo_results: ['Photos from the archive', 'ok'],
  needs_clarification: ['Needs clarification', 'muted'],
};

/* ---------- small helpers ---------- */
function h(tag, props = {}, ...children) {
  const el = document.createElement(tag);
  for (const [key, value] of Object.entries(props || {})) {
    if (value === undefined || value === null || value === false) continue;
    if (key === 'class') el.className = value;
    else if (key.startsWith('on')) el.addEventListener(key.slice(2), value);
    else if (key === 'text') el.textContent = value;
    else el.setAttribute(key, value === true ? '' : value);
  }
  for (const child of children.flat()) {
    if (child === null || child === undefined || child === false) continue;
    el.append(child instanceof Node ? child : document.createTextNode(String(child)));
  }
  return el;
}
const button = (label, onclick, cls = '') => h('button', { class: cls, onclick, type: 'button' }, label);
const badge = (label, tone) => h('span', { class: 'badge ' + tone }, label);
const fieldLabel = (f) => FIELD_LABELS[f] || String(f || '').replaceAll('_', ' ');

async function api(path, method = 'GET', body) {
  const headers = token ? { Authorization: 'Bearer ' + token } : {};
  if (body && !(body instanceof FormData)) { headers['Content-Type'] = 'application/json'; body = JSON.stringify(body); }
  const r = await fetch('/api' + path, { method, headers, body });
  if (!r.ok) {
    const e = await r.json().catch(() => ({}));
    throw Error(typeof e.detail === 'string' ? e.detail : 'Request failed: ' + r.status);
  }
  return r.json();
}
async function run(fn) {
  try { $('notice').textContent = ''; await fn(); } catch (e) { $('notice').textContent = e.message; }
}
async function blob(path) {
  const r = await fetch('/api' + path, { headers: token ? { Authorization: 'Bearer ' + token } : {} });
  if (!r.ok) throw Error('Unable to access file');
  const url = URL.createObjectURL(await r.blob());
  objectUrls.push(url);
  return url;
}
function setTitle(title, subtitle) {
  $('workspace-title').textContent = title;
  $('workspace-subtitle').textContent = subtitle || '';
}
function sourceLabel(sourceId) {
  const i = (state?.memories || []).findIndex((m) => m.id === sourceId);
  if (i < 0) return 'Source';
  const m = state.memories[i];
  return `Memory ${i + 1} · ${m.kind}`;
}
function highlighted(text, start, end) {
  const quote = h('span', { class: 'quote-text' });
  if (Number.isInteger(start) && Number.isInteger(end) && end > start && end <= text.length) {
    quote.append(text.slice(0, start), h('mark', {}, text.slice(start, end)), text.slice(end));
  } else quote.append(text);
  return quote;
}

/* ---------- authentication and dashboard ---------- */
function auth() {
  setTitle('Begin their story', 'Create a private StoryThread for someone you love. Use fictional details in this demo.');
  workspace.replaceChildren(h('div', { class: 'panel auth' },
    h('h2', {}, 'Welcome to HeartStrings'),
    h('label', {}, 'Email', h('input', { id: 'email', type: 'email', autocomplete: 'username' })),
    h('label', {}, 'Password (at least 10 characters)', h('input', { id: 'password', type: 'password', autocomplete: 'current-password' })),
    h('div', { class: 'actions' }, button('Create account', () => sign('register')), button('Sign in', () => sign('login'), 'secondary'))));
}
function sign(mode) {
  run(async () => {
    const r = await api('/' + mode, 'POST', { email: $('email').value, password: $('password').value });
    token = r.token; sessionStorage.setItem('hs-token', token); await start();
  });
}
async function dashboard() {
  setTitle('Your family’s stories', 'Each StoryThread is private until you choose to share it.');
  const list = await api('/stories');
  const cards = list.map((s) => h('div', { class: 'story-card' },
    h('div', { class: 'tag' }, 'In loving memory'),
    h('h3', {}, s.name),
    h('p', {}, s.relation || ' '),
    badge(s.public ? 'Public' : 'Private', s.public ? 'ok' : 'muted'),
    button('Open story', () => run(() => openStory(s.id)))));
  workspace.replaceChildren(
    h('div', { class: 'panel' }, h('h2', {}, 'Your StoryThreads'),
      cards.length ? h('div', { class: 'grid' }, cards) : h('p', { class: 'muted' }, 'No StoryThreads yet.')),
    h('div', { class: 'panel create' }, h('h2', {}, 'Create a StoryThread'),
      h('div', { class: 'grid two' },
        h('label', {}, 'Their name', h('input', { id: 'name', placeholder: 'e.g. Meera Anand' })),
        h('label', {}, 'Your relationship', h('input', { id: 'relation', placeholder: 'e.g. Grandmother' }))),
      button('Create a StoryThread', () => run(async () => {
        const s = await api('/stories', 'POST', { name: $('name').value, relation: $('relation').value });
        await openStory(s.id);
      }))));
}

/* ---------- StoryThread ---------- */
async function openStory(id) {
  if (current !== id) { previousCompanionQuestion = null; companionThread = []; }
  current = id;
  state = await api('/stories/' + id);
  objectUrls.forEach(URL.revokeObjectURL); objectUrls = [];
  renderStory();
}
function renderStory() {
  const s = state;
  setTitle(s.name, (s.relation ? s.relation + ' · ' : '') + (s.public ? 'Public memorial' : 'Private StoryThread'));
  const approved = s.memories.filter((m) => m.approved).length;
  const header = h('div', { class: 'panel story-hero' },
    h('div', {},
      token ? button('← All StoryThreads', () => run(dashboard), 'link') : null,
      h('div', { class: 'tag' }, 'In loving memory'),
      h('h2', {}, s.name),
      h('p', { class: 'muted' }, `${s.memories.length} ${s.memories.length === 1 ? 'memory' : 'memories'} · ${approved} approved · ${s.media.length} ${s.media.length === 1 ? 'file' : 'files'} in the vault`),
      h('div', { class: 'actions' },
        s.owner ? button(s.public ? 'Make private' : 'Publish publicly', () => run(async () => {
          await api('/stories/' + current + '/publish', 'POST', { public: !state.public }); await openStory(current);
        })) : null,
        s.owner ? button('Invite family', invite, 'secondary') : null,
        s.owner ? button('Manage family', manageFamily, 'secondary') : null,
        s.owner ? button('Export archive', () => downloadFile('/export', 'story.zip'), 'secondary') : null,
        button('QR memorial', showQr, 'secondary'),
        h('a', { class: 'button-link', href: '/memorial/' + current, target: '_blank', rel: 'noopener' }, 'View memorial page ↗')),
      h('div', { id: 'familyManagement' })),
    h('div', { id: 'qrPanel', class: 'qr-panel' }));
  const memories = h('div', { class: 'panel', id: 'life-memories' }, h('h2', {}, 'Life & memories'),
    s.memories.length ? s.memories.map((m, i) => h('article', { class: 'memory' },
      h('div', { class: 'memory-meta' }, h('span', {}, `Memory ${i + 1}`), badge(m.kind, 'info'),
        m.approved ? null : badge(m.kind === 'letter' ? 'Private letter' : 'Pending review', 'warn')),
      h('p', {}, m.body),
      s.owner && !m.approved && m.kind !== 'letter' ? button('Approve', () => approve(m.id), 'small') : null))
      : h('p', { class: 'muted' }, 'No memories yet. Share one below or start a StoryGuide interview.'));
  const vault = h('div', { class: 'panel', id: 'memory-vault' }, h('h2', {}, 'Memory Vault'),
    h('p', { class: 'muted' }, 'Photos, letters, recordings and videos. Text and speech are extracted locally and need your approval before they join the archive.'),
    s.media.length ? s.media.map((m) => h('div', { class: 'media-row' },
      m.mime.startsWith('image/') ? h('img', { class: 'thumb', 'data-media': m.id, alt: m.name }) : null,
      h('div', { class: 'media-info' }, h('strong', {}, m.name), ' ', badge(m.storyguide_answer ? 'StoryGuide answer' : m.mime.split('/')[0], 'info'),
        m.approved ? null : badge('Pending', 'warn'),
        m.photo?.taken ? h('small', { class: 'muted' }, ' · taken ' + m.photo.taken) : null,
        m.photo?.suggested_tags?.length ? h('div', { class: 'chips small' }, m.photo.suggested_tags.map((t) =>
          h('span', { class: 'chip suggestion', title: 'Suggested by the vision model, not a fact' }, t.label))) : null),
      h('div', { class: 'actions' },
        button('Open', () => showMedia(m.id, m.mime), 'secondary small'),
        s.owner && m.approved && !m.storyguide_answer ? button('Extract memories', () => extractMedia(m.id), 'small') : null,
        s.owner && m.approved && m.mime.startsWith('video/') ? button('Index scenes', () => sceneIndex(m.id), 'secondary small') : null,
        s.owner && !m.approved ? button('Approve', () => approve(m.id), 'small') : null)))
      : h('p', { class: 'muted' }, 'The vault is empty.'),
    h('div', { id: 'mediaView' }));
  const share = s.can_contribute ? h('div', { class: 'panel', id: 'share-memory' }, h('h2', {}, 'Share a memory'),
    h('div', { class: 'grid share' },
      h('div', {},
        h('label', {}, 'Type', h('select', { id: 'kind' }, ['memory', 'tribute', 'interview', 'timeline', 'letter'].map((k) => h('option', {}, k)))),
        h('textarea', { id: 'memory', rows: 4, placeholder: 'Tell us about them in your own words', 'aria-label': 'Memory text' }),
        h('div', { class: 'actions' }, button('Save memory', () => run(async () => {
          await api('/stories/' + current + '/memories', 'POST', { kind: $('kind').value, body: $('memory').value }); await openStory(current);
        })), button('Record voice', record, 'secondary'), button('Stop recording', stopRecord, 'secondary'))),
      h('div', { class: 'upload' },
        h('label', {}, 'Add a photo, PDF, recording or video', h('input', { id: 'upload', type: 'file', accept: 'image/*,audio/*,video/*,application/pdf' })),
        button('Upload to vault', upload, 'secondary'),
        h('p', { id: 'uploadStatus', class: 'muted small', 'aria-live': 'polite' })))) : null;
  const guidePanel = s.can_contribute ? h('div', { class: 'panel', id: 'story-guide' },
    h('div', { class: 'panel-head' }, h('h2', {}, 'StoryGuide'), h('span', { class: 'muted' }, 'An interviewer that listens')),
    h('p', { class: 'muted' }, 'StoryGuide asks about what is still missing, reads your answers into reviewable facts and asks follow-up questions. Answers can be typed or spoken, by you or by them; the words are always saved exactly as given.'),
    h('div', { class: 'actions' }, button('Start / resume interview', guide), button('Review extracted facts', facts, 'secondary'),
      button('Explore memory graph', graphView, 'secondary'), button('Draft biography', bio, 'secondary')),
    h('div', { id: 'interview' }), h('div', { id: 'facts' }), h('div', { id: 'graph' }), h('div', { id: 'guide' })) : null;
  const companionPanel = h('div', { class: 'panel', id: 'ask-memories' },
    h('div', { class: 'panel-head' }, h('h2', {}, 'Memory Companion'), h('span', { class: 'muted' }, 'Answers only from the archive')),
    h('p', { class: 'muted' }, 'Ask a question. Answers are quotations with their exact source; if the archive does not say, the companion says so.'),
    h('div', { id: 'answer', 'aria-live': 'polite', class: 'thread' }),
    h('div', { class: 'ask-row' },
      h('input', { id: 'question', placeholder: 'e.g. Where was she born?', onkeydown: (e) => { if (e.key === 'Enter') ask(s.can_contribute); } }),
      button('Search memories', () => ask(false), 'secondary'),
      s.can_contribute ? button('Memory companion', () => ask(true)) : null));
  const nav = h('nav', { class: 'story-nav', 'aria-label': 'StoryThread sections' },
    [['life-memories', 'Life & memories'], ['memory-vault', 'Memory Vault'], ['share-memory', 'Share a memory'],
     ['story-guide', 'StoryGuide'], ['ask-memories', 'Memory Companion']]
      .filter(([id]) => id !== 'share-memory' && id !== 'story-guide' || s.can_contribute)
      .map(([id, label]) => h('a', { href: '#' + id }, label)));
  workspace.replaceChildren(header, nav, h('div', { class: 'grid two' }, memories, vault), share, guidePanel, companionPanel);
  renderThread();
  loadThumbnails(workspace);
  if (s.can_contribute) resumeJobs(current).catch(() => {});
}

let player;
async function playMoment(mediaId, locator, btn) {
  const m = /([\d.]+)\s*[–-]\s*([\d.]+)\s*s/.exec(locator);
  if (!m) return;
  if (player) player.pause();
  player = new Audio(await blob('/stories/' + current + '/media/' + mediaId));
  player.currentTime = parseFloat(m[1]);
  btn.textContent = '❚❚ Playing';
  player.ontimeupdate = () => { if (player.currentTime >= parseFloat(m[2])) player.pause(); };
  player.onpause = () => { btn.textContent = '▶ Hear it'; };
  player.play();
}
function loadThumbnails(root) {
  root.querySelectorAll('img[data-media]:not([src])').forEach((img) => {
    blob('/stories/' + current + '/media/' + img.dataset.media).then((url) => { img.src = url; }).catch(() => img.remove());
  });
}
function approve(id) { run(async () => { await api('/stories/' + current + '/approve/' + id, 'POST'); await openStory(current); }); }
function invite() {
  run(async () => {
    const v = await api('/stories/' + current + '/invite', 'POST');
    $('notice').textContent = 'One-time invitation (expires in 7 days): ' + location.origin + '/?invite=' + v.token;
  });
}
function manageFamily() {
  run(async () => {
    const id = current;
    const v = await api('/stories/' + id + '/collaboration');
    if (current !== id) return;
    $('familyManagement').replaceChildren(h('div', { class: 'family' },
      h('p', {}, 'Pending invitations: ' + v.pending_invites, ' ', button('Revoke all pending invitations', () => run(async () => {
        await api('/stories/' + id + '/invites', 'DELETE'); manageFamily();
      }), 'secondary small')),
      v.members.length ? v.members.map((m) => h('p', {}, m.email, ' ', button('Remove access', () => run(async () => {
        await api('/stories/' + id + '/members/' + m.id, 'DELETE'); manageFamily();
      }), 'secondary small'))) : h('p', { class: 'muted' }, 'No family members have joined yet.')));
  });
}
function downloadFile(suffix, name) {
  run(async () => {
    const url = await blob('/stories/' + current + suffix);
    const a = h('a', { href: url, download: name }); a.click();
  });
}
function showQr() {
  run(async () => {
    const url = await blob('/stories/' + current + '/qr');
    const link = location.origin + '/?story=' + current;
    $('qrPanel').replaceChildren(h('div', { class: 'qr-card' },
      h('img', { src: url, alt: 'QR code linking to this StoryThread', width: 200, height: 200 }),
      h('div', {}, h('h3', {}, 'QR memorial'),
        h('p', { class: 'muted' }, state.public ? 'Anyone who scans this code can view the published memorial.' : 'This StoryThread is private: only invited family members who sign in can open it.'),
        h('code', {}, link),
        h('div', { class: 'actions' }, button('Download QR', () => downloadFile('/qr', 'heartstrings-qr.png'), 'secondary')))));
  });
}

/* ---------- Memory Vault ---------- */
function showMedia(id, mime) {
  run(async () => {
    const url = await blob('/stories/' + current + '/media/' + id);
    const kind = mime.startsWith('image/') ? 'img' : mime.startsWith('audio/') ? 'audio' : mime.startsWith('video/') ? 'video' : 'a';
    const el = h(kind, kind === 'a' ? { href: url, download: 'document.pdf' } : { src: url, controls: true });
    if (kind === 'a') el.textContent = 'Download document';
    $('mediaView').replaceChildren(h('div', { class: 'media-view' }, el));
  });
}
function sceneIndex(id) {
  run(async () => {
    const story = current;
    const v = await api('/stories/' + story + '/media/' + id + '/scenes');
    if (current !== story) return;
    $('mediaView').replaceChildren(h('div', { class: 'media-view' }, h('p', { class: 'muted' }, v.notice),
      v.scenes.map((cut) => h('p', {}, `Scene candidate at ${cut.timestamp_seconds}s · change ${cut.change_score}`))));
  });
}
/* ---------- background jobs: transcription, OCR and photo understanding ---------- */
async function waitForJob(story, job, onProgress) {
  while (job.status === 'queued' || job.status === 'running') {
    onProgress?.(job);
    await new Promise((resolve) => setTimeout(resolve, 700));
    if (current !== story) return null;
    job = await api('/stories/' + story + '/jobs/' + job.id);
  }
  onProgress?.(job);
  if (job.status === 'failed') throw Error(job.error || 'Processing failed');
  return job;
}
function progressView(job, label) {
  const pct = Math.round((job.progress || 0) * 100);
  return h('div', { class: 'job-progress', role: 'status', 'aria-live': 'polite' },
    h('div', { class: 'job-label' }, h('strong', {}, label), h('span', { class: 'muted' }, job.message || job.status)),
    h('progress', { max: 100, value: pct, 'aria-label': label + ' ' + pct + '%' }),
    h('p', { class: 'muted small' }, 'This runs in the background on this computer. You can keep working or reload the page.'));
}
function showCandidates(story, id, v) {
  $('mediaView').replaceChildren(h('div', { class: 'media-view' },
    h('h3', {}, 'Extracted candidates'),
    h('p', { class: 'muted' }, 'Nothing is added to the archive until you accept it.'),
    v.segments.length ? v.segments.map((seg) => h('div', { class: 'candidate' },
      h('div', { class: 'memory-meta' }, badge(seg.locator, 'info')),
      h('p', {}, seg.text),
      button(seg.memory ? 'Already accepted' : 'Accept into archive', () => run(async () => {
        await api('/stories/' + story + '/media/' + id + '/candidates/' + seg.id + '/accept', 'POST'); await openStory(story);
      }), 'small'))) : h('p', {}, 'No text extracted.')));
  $('mediaView').querySelectorAll('button').forEach((b) => { if (b.textContent === 'Already accepted') b.disabled = true; });
}
async function followExtraction(story, id, job) {
  const done = await waitForJob(story, job, (j) => {
    if (current === story && $('mediaView')) $('mediaView').replaceChildren(progressView(j, 'Extracting text and speech locally'));
  });
  if (done && current === story) showCandidates(story, id, done.result);
}
function extractMedia(id) {
  run(async () => {
    const story = current;
    const job = await api('/stories/' + story + '/media/' + id + '/extract', 'POST');
    await followExtraction(story, id, job);
  });
}
async function followPhotos(story, jobs) {
  if (!jobs.length) return;
  const status = $('uploadStatus');
  if (status) status.textContent = `Understanding ${jobs.length} photo${jobs.length > 1 ? 's' : ''} in the background…`;
  await Promise.all(jobs.map((j) => waitForJob(story, j).catch(() => null)));
  if (current === story) await openStory(story);
}
async function resumeJobs(story) {
  // After a reload, pick up work that is still running on the server.
  const jobs = (await api('/stories/' + story + '/jobs')).filter((j) => j.status === 'queued' || j.status === 'running');
  const extraction = jobs.find((j) => j.kind === 'extract');
  if (extraction) followExtraction(story, extraction.media, extraction).catch((e) => { $('notice').textContent = e.message; });
  followPhotos(story, jobs.filter((j) => j.kind === 'photo')).catch(() => {});
}
function upload() {
  run(async () => {
    const f = $('upload').files[0];
    if (!f) throw Error('Choose a file');
    const d = new FormData(); d.append('file', f);
    const story = current;
    const v = await api('/stories/' + story + '/media', 'POST', d);
    await openStory(story);
    if (v.job) await followPhotos(story, [v.job]);
  });
}
let recorder;
function record() {
  run(async () => {
    if (recorder && recorder.state === 'recording') return;
    const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
    const chunks = []; const id = current;
    recorder = new MediaRecorder(stream);
    recorder.ondataavailable = (e) => chunks.push(e.data);
    recorder.onstop = () => {
      stream.getTracks().forEach((t) => t.stop());
      run(async () => {
        const d = new FormData();
        d.append('file', new Blob(chunks, { type: recorder.mimeType.split(';')[0] }), 'voice.webm');
        await api('/stories/' + id + '/media', 'POST', d); await openStory(id);
      });
    };
    recorder.start();
    $('notice').textContent = 'Recording… press Stop recording when finished.';
  });
}
function stopRecord() { if (recorder?.state === 'recording') recorder.stop(); }

/* ---------- StoryGuide ---------- */
function guide() {
  run(async () => {
    const id = current;
    const v = await api('/stories/' + id + '/interview');
    if (current !== id) return;
    renderInterview(v, id);
  });
}
function renderInterview(v, id) {
  const covered = v.progress?.covered.length || 0;
  const total = v.progress?.total || 15;
  const coreDone = v.progress?.core_covered?.length || 0;
  const box = $('interview');
  const turns = (v.history || []).slice(-6).map((turn) => h('div', { class: 'turn' },
    h('div', { class: 'bubble guide' }, h('small', {}, fieldLabel(turn.field))),
    h('div', { class: 'bubble you' }, turn.answer ?? 'Skipped')));
  const understood = v.understood?.facts?.length ? h('div', { class: 'understood' },
    h('small', {}, 'From your last answer, StoryGuide noted (for family review):'),
    h('div', { class: 'chips' }, v.understood.facts.map((f) => h('span', { class: 'chip' + (f.certainty === 'uncertain' ? ' uncertain' : '') },
      h('b', {}, fieldLabel(f.field) + ': '), f.value, f.certainty === 'uncertain' ? ' (uncertain)' : '')))) : null;
  const follow = v.follow_up ? h('div', { class: 'follow-up' },
    h('small', {}, 'Follow-up from StoryGuide'), h('p', {}, v.follow_up),
    h('textarea', { rows: 2, id: 'followUpAnswer', placeholder: 'Optional: share this memory', 'aria-label': 'Follow-up answer' }),
    button('Add this memory', () => run(async () => {
      const text = $('followUpAnswer').value.trim();
      if (!text) throw Error('Write a memory first');
      await api('/stories/' + id + '/memories', 'POST', { kind: 'interview', body: text });
      await openStory(id); renderInterview(await api('/stories/' + id + '/interview'), id);
    }), 'secondary small')) : null;
  const content = [
    h('div', { class: 'progress' }, h('div', { class: 'bar' }, h('span', { style: `width:${Math.round(100 * covered / total)}%` })),
      h('p', { class: 'interview-progress' }, `${covered} of ${total} life-story topics · core ${coreDone}/${v.progress?.core_total || 4}`
        + (v.phase === 'oral history' ? ' · now: oral history' : ''))),
    h('small', { class: 'muted' }, [v.mode, v.understood?.mode ? 'answer reading: ' + v.understood.mode : null,
      v.warning, v.understanding_warning].filter(Boolean).join(' · ')),
    turns.length ? h('div', { class: 'conversation' }, turns) : null,
    understood, follow,
    h('div', { class: 'bubble guide current' }, v.question)];
  if (v.reflection && !v.complete) {
    content.splice(content.length - 1, 0, h('div', { class: 'follow-up' }, h('small', {}, 'From your memories'),
      h('blockquote', {}, v.reflection.quote), h('p', {}, v.reflection.question)));
  }
  if (v.complete) {
    if (v.reflection) {
      content.push(h('blockquote', {}, v.reflection.quote), h('p', {}, v.reflection.question),
        button('Share another memory', () => { $('memory').focus(); $('memory').scrollIntoView({ behavior: 'smooth', block: 'center' }); }));
    }
    box.replaceChildren(...content.filter(Boolean));
    return;
  }
  const input = h('textarea', { rows: 3, placeholder: v.speaker === 'self' ? 'Speak your answer, or type it here.' : 'Answer in your own words. Full sentences are welcome.', 'aria-label': 'Interview answer' });
  const voice = { media: null };
  const voiceBox = h('div', { class: 'voice-answer', 'aria-live': 'polite' });
  const buttons = [false, true].map((skip) => button(skip ? 'Skip question' : 'Save answer', () => run(async () => {
    if (!skip && !input.value.trim()) throw Error('Enter a memory or skip the question');
    buttons.forEach((b) => { b.disabled = true; });
    if (!skip) box.append(h('p', { class: 'muted thinking' }, 'StoryGuide is reading your answer…'));
    try {
      const next = await api('/stories/' + id + '/interview', 'POST', { revision: v.revision, field: v.field, answer: skip ? '' : input.value, skip,
        voice_media: skip ? null : voice.media });
      if (current !== id) return;
      await openStory(id); renderInterview(next, id);
    } finally { buttons.forEach((b) => { b.disabled = false; }); }
  }), skip ? 'secondary' : ''));
  const recordButton = button('● Record answer', () => recordAnswer(id, v, input, voice, voiceBox, recordButton), 'record');
  content.splice(content.length - 1, 0, speakerSwitch(v, id));
  content.push(h('div', { class: 'actions' }, button('🔊 Read question aloud', () => speak(v.question), 'secondary small'), recordButton),
    voiceBox, input, h('div', { class: 'actions' }, buttons));
  box.replaceChildren(...content.filter(Boolean));
  if (v.speaker === 'self' && autoRead) speak(v.question);
}

/* ---------- spoken interviews ---------- */
let autoRead = false;
function speak(text) {
  // The browser's own speech synthesis: nothing is sent anywhere.
  if (!('speechSynthesis' in window)) return;
  speechSynthesis.cancel();
  const u = new SpeechSynthesisUtterance(text);
  u.rate = 0.9;
  speechSynthesis.speak(u);
}
function speakerSwitch(v, id) {
  const name = (state?.name || 'them').split(' ')[0];
  const choice = (speaker, label) => h('button', { type: 'button', class: 'seg' + (v.speaker === speaker ? ' on' : ''),
    'aria-pressed': String(v.speaker === speaker),
    onclick: () => run(async () => {
      if (v.speaker === speaker) return;
      autoRead = speaker === 'self';
      renderInterview(await api('/stories/' + id + '/interview/speaker', 'PUT', { speaker }), id);
    }) }, label);
  return h('div', { class: 'speaker-switch', role: 'group', 'aria-label': 'Who is answering?' },
    h('small', { class: 'muted' }, 'Who is answering?'),
    choice('family', 'I am, about ' + name), choice('self', name + ' is answering'));
}
let answerRecorder;
function recordAnswer(id, v, input, voice, voiceBox, btn) {
  run(async () => {
    if (answerRecorder && answerRecorder.state === 'recording') { answerRecorder.stop(); return; }
    if (!navigator.mediaDevices?.getUserMedia) throw Error('This browser cannot record audio.');
    const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
    const chunks = [];
    const type = ['audio/webm;codecs=opus', 'audio/webm', 'audio/ogg', 'audio/mp4'].find((t) => window.MediaRecorder?.isTypeSupported?.(t)) || '';
    answerRecorder = new MediaRecorder(stream, type ? { mimeType: type } : undefined);
    const started = Date.now();
    const timer = setInterval(() => {
      const s = Math.round((Date.now() - started) / 1000);
      btn.textContent = `■ Stop recording (${Math.floor(s / 60)}:${String(s % 60).padStart(2, '0')})`;
    }, 500);
    btn.classList.add('recording'); btn.textContent = '■ Stop recording (0:00)';
    voiceBox.replaceChildren(h('p', { class: 'muted small' }, 'Recording… take your time. Press stop when you have finished.'));
    answerRecorder.ondataavailable = (e) => { if (e.data.size) chunks.push(e.data); };
    answerRecorder.onstop = () => run(async () => {
      clearInterval(timer); stream.getTracks().forEach((t) => t.stop());
      btn.classList.remove('recording'); btn.textContent = '● Record again';
      const blobType = (answerRecorder.mimeType || 'audio/webm').split(';')[0];
      const audio = new Blob(chunks, { type: blobType });
      const form = new FormData();
      form.append('file', audio, 'answer.' + (blobType.split('/')[1] || 'webm'));
      const playback = h('audio', { controls: true, src: URL.createObjectURL(audio) });
      const job = await api('/stories/' + id + '/interview/voice', 'POST', form);
      const done = await waitForJob(id, job, (j) => voiceBox.replaceChildren(progressView(j, 'Transcribing your answer on this computer')));
      if (!done || current !== id) return;
      voice.media = done.result.media_id;
      input.value = done.result.transcript;
      voiceBox.replaceChildren(h('div', { class: 'voice-ready' }, playback,
        h('p', { class: 'small' }, 'Check the words below, then save. The recording is kept exactly as spoken, and quotes from it can be played back.')));
      input.focus();
    });
    answerRecorder.start();
  });
}
function facts() {
  run(async () => {
    const v = await api('/stories/' + current + '/intelligence');
    const rows = v.facts.map((f) => {
      const tone = f.status === 'confirmed' ? 'ok' : f.status === 'rejected' ? 'muted' : 'info';
      const at = f.quote.indexOf(f.value);
      return h('tr', {},
        h('td', {}, fieldLabel(f.field)),
        h('td', {}, h('strong', {}, f.value)),
        h('td', {}, badge(f.status, tone), f.extractor ? h('small', { class: 'muted' }, ' · ' + f.extractor) : null),
        h('td', { class: 'source' }, highlighted(f.quote, at, at >= 0 ? at + f.value.length : -1), h('small', {}, ' — ' + sourceLabel(f.source_id))),
        h('td', {}, state.owner ? h('div', { class: 'actions' }, [true, false].map((accepted) => button(accepted ? 'Confirm' : 'Reject', () => run(async () => {
          await api('/stories/' + current + '/intelligence/review', 'POST', { source_id: f.source_id, field: f.field, value: f.value, accepted }); facts();
        }), accepted ? 'small' : 'secondary small'))) : null));
    });
    $('facts').replaceChildren(h('div', { class: 'subpanel' },
      h('h3', {}, 'Fact review'),
      v.conflicts.length ? h('div', { class: 'conflict-banner' }, h('strong', {}, 'Conflicting accounts need family review. '),
        v.conflicts.map((c) => `${fieldLabel(c.field)}: ${[...new Set(c.candidates.map((x) => x.value))].join(' vs ')}`).join('; '))
        : h('p', { class: 'muted' }, 'Candidate facts extracted from approved memories. Confirm or reject each one.'),
      v.facts.length ? h('div', { class: 'table-wrap' }, h('table', { class: 'facts' },
        h('thead', {}, h('tr', {}, ['Topic', 'Value', 'Status', 'Source (verbatim)', ''].map((t) => h('th', {}, t)))),
        h('tbody', {}, rows))) : h('p', {}, 'No facts extracted yet.'),
      h('small', { class: 'muted' }, v.mode)));
  });
}
function graphView() {
  run(async () => {
    const v = await api('/stories/' + current + '/graph');
    const W = 760, H = 380, cx = W / 2, cy = H / 2;
    const ns = 'http://www.w3.org/2000/svg';
    const svg = document.createElementNS(ns, 'svg');
    svg.setAttribute('viewBox', `0 0 ${W} ${H}`); svg.setAttribute('role', 'img');
    svg.setAttribute('aria-label', 'Memory graph: the remembered person connected to evidence-linked facts');
    const add = (tag, attrs, text) => {
      const el = document.createElementNS(ns, tag);
      for (const [k, val] of Object.entries(attrs)) el.setAttribute(k, val);
      if (text !== undefined) el.textContent = text;
      svg.append(el); return el;
    };
    const facts = v.edges.map((e) => ({ edge: e, node: v.nodes.find((n) => n.id === e.target) }));
    const unique = [...new Map(facts.map((f) => [f.node.id, f])).values()];
    unique.forEach((f, i) => {
      const angle = (2 * Math.PI * i) / Math.max(unique.length, 1) - Math.PI / 2;
      const x = cx + 280 * Math.cos(angle), y = cy + 135 * Math.sin(angle);
      add('line', { x1: cx, y1: cy, x2: x, y2: y, class: 'edge ' + f.edge.status });
      add('text', { x: (cx + x) / 2, y: (cy + y) / 2 - 4, class: 'edge-label', 'text-anchor': 'middle' }, fieldLabel(f.edge.relation));
      add('rect', { x: x - 78, y: y - 17, width: 156, height: 34, rx: 17, class: 'node ' + f.edge.status });
      add('text', { x, y: y + 5, 'text-anchor': 'middle', class: 'node-label' }, f.node.label.length > 22 ? f.node.label.slice(0, 21) + '…' : f.node.label);
    });
    add('circle', { cx, cy, r: 54, class: 'center' });
    add('text', { x: cx, y: cy + 5, 'text-anchor': 'middle', class: 'center-label' }, state.name.length > 16 ? state.name.split(' ')[0] : state.name);
    $('graph').replaceChildren(h('div', { class: 'subpanel' }, h('h3', {}, 'Memory graph'),
      h('p', { class: 'muted' }, 'Solid lines are family-confirmed facts; dashed lines are candidates. Every fact links to the memory it came from.'),
      unique.length ? svg : h('p', {}, 'No facts yet.'),
      v.timeline.length ? h('div', { class: 'timeline' }, h('h4', {}, 'Timeline (years mentioned in memories)'),
        v.timeline.map((t) => h('div', { class: 'timeline-row' }, h('b', {}, String(t.year)), h('span', {}, t.quote)))) : null));
  });
}
function bio() {
  run(async () => {
    const id = current;
    const v = await api('/stories/' + id + '/biography');
    if (current !== id) return;
    const citation = (f, c) => {
      const at = c.quote.indexOf(f.value);
      return h('blockquote', {}, highlighted(c.quote, at, at >= 0 ? at + f.value.length : -1),
        h('small', {}, ' — ' + sourceLabel(c.source_id) + (c.locator ? ', ' + c.locator : '')));
    };
    const chapter = (ch) => h('div', {}, h('h5', {}, ch.title),
      ch.facts.map((f) => h('div', {}, h('p', {}, h('strong', {}, f.value)), f.citations.map((c) => citation(f, c)))));
    const sections = (v.sections && v.sections.length ? v.sections : [null]).map((section) =>
      h('section', { class: 'bio-section' }, section ? h('h4', { class: 'bio-heading' }, section) : null,
        v.chapters.filter((ch) => !section || ch.section === section).map(chapter)));
    $('guide').replaceChildren(h('div', { class: 'subpanel biography' }, h('h3', {}, 'Biography draft'),
      h('p', { class: 'muted' }, v.notice),
      v.chapters.length ? sections : h('p', {}, v.draft),
      v.unresolved_fields.length ? h('p', { class: 'warn-text' }, 'Withheld until the family resolves conflicting accounts: '
        + v.unresolved_fields.map(fieldLabel).join(', ')) : null));
  });
}

/* ---------- Memory Companion ---------- */
function ask(companion = false) {
  run(async () => {
    const id = current;
    const question = $('question').value.trim();
    if (!question) throw Error('Type a question first');
    const v = await api('/stories/' + id + (companion ? '/companion' : '/ask'), 'POST',
      { question, ...(companion ? { previous_question: previousCompanionQuestion } : {}) });
    if (current !== id) return;
    if (companion && v.resolved_question) previousCompanionQuestion = v.resolved_question;
    companionThread.push({ question, companion, result: v });
    companionThread = companionThread.slice(-6);
    $('question').value = '';
    renderThread();
  });
}
function renderThread() {
  const box = $('answer');
  if (!box) return;
  box.replaceChildren(...companionThread.map(({ question, companion, result: v }) => {
    const [label, tone] = STATUS[v.answerability] || ['Result', 'info'];
    const resolved = v.resolved_question && v.resolved_question !== question ? h('small', { class: 'muted' }, 'Understood as: ' + v.resolved_question) : null;
    const evidence = (v.evidence || []).map((e) => h('div', { class: 'evidence' },
      highlighted(e.quote, e.answer_span?.start, e.answer_span?.end),
      h('div', { class: 'evidence-meta' },
        h('span', {}, 'Evidence: ' + sourceLabel(e.source_id)),
        h('span', {}, `characters ${e.start}–${e.end}`),
        e.locator ? h('span', {}, e.locator) : null,
        e.interview_field ? h('span', {}, 'interview: ' + fieldLabel(e.interview_field)) : null,
        e.media_id && /[\d.]+\s*[–-]\s*[\d.]+\s*s/.test(e.locator || '') ? button('▶ Hear it', (ev) => playMoment(e.media_id, e.locator, ev.currentTarget), 'secondary small') : null)));
    const photoGrid = (v.photos || []).length ? h('div', { class: 'photo-grid' }, v.photos.map((p) => h('figure', {},
      h('img', { 'data-media': p.media_id, alt: p.name }),
      h('figcaption', {}, p.taken ? p.taken + ' · ' : '', 'match ' + p.score.toFixed(2),
        p.suggested_tags?.length ? h('div', { class: 'chips small' }, p.suggested_tags.map((t) =>
          h('span', { class: 'chip suggestion' }, t.label))) : null)))) : null;
    const empty = !(v.evidence || []).length && !photoGrid;
    return h('div', { class: 'exchange' },
      h('div', { class: 'bubble you' }, question, resolved ? h('br') : null, resolved),
      h('div', { class: 'answer-card ' + tone },
        h('div', { class: 'answer-head' }, badge(label, tone), h('small', { class: 'muted' }, companion ? 'Memory companion' : 'Search')),
        v.short_answer ? h('p', { class: 'short-answer' }, v.short_answer) : null,
        photoGrid ? h('p', {}, v.answer) : null, photoGrid,
        empty ? h('p', {}, v.answer) : evidence,
        v.excluded_passages?.length ? h('small', { class: 'warn-text' }, `${v.excluded_passages.length} passage(s) with instruction-like text were ignored.`) : null,
        h('small', { class: 'muted footnote' }, [v.mode, v.tier && v.tier !== 'search' ? 'tier: ' + v.tier : null,
          v.latency_seconds !== undefined ? `${v.latency_seconds}s` : null,
          ...(v.warning || '').split('. ').filter((w) => w && !w.includes('instruction-like'))].filter(Boolean).join(' · '))));
  }));
  loadThumbnails(box);
  if (companionThread.length) box.lastElementChild.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
}

/* ---------- start ---------- */
async function start() {
  $('logout').hidden = !token;
  if (token && params.has('invite')) {
    const v = await api('/join/' + params.get('invite'), 'POST');
    history.replaceState({}, '', '/workspace'); params.delete('invite'); await openStory(v.id);
  } else if (params.has('story')) await openStory(params.get('story'));
  else if (token) await dashboard();
  else auth();
}
$('logout').onclick = () => run(async () => {
  await api('/logout', 'POST'); sessionStorage.removeItem('hs-token'); token = ''; location.href = '/';
});
run(start);
