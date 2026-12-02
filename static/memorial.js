/* Public memorial page: the page a QR keepsake opens. Read-only; renders with textContent only. */
'use strict';
const storyId = location.pathname.split('/').filter(Boolean).pop();
const token = sessionStorage.getItem('hs-token') || '';
const root = document.getElementById('memorial');
const auth = token ? { Authorization: 'Bearer ' + token } : {};

function h(tag, props = {}, ...children) {
  const el = document.createElement(tag);
  for (const [k, v] of Object.entries(props || {})) {
    if (v === undefined || v === null || v === false) continue;
    if (k === 'class') el.className = v;
    else if (k.startsWith('on')) el.addEventListener(k.slice(2), v);
    else el.setAttribute(k, v === true ? '' : v);
  }
  for (const c of children.flat()) if (c !== null && c !== undefined && c !== false) el.append(c instanceof Node ? c : String(c));
  return el;
}
async function api(path, method = 'GET', body) {
  const headers = { ...auth };
  if (body) { headers['Content-Type'] = 'application/json'; body = JSON.stringify(body); }
  const r = await fetch('/api/stories/' + storyId + path, { method, headers, body });
  if (!r.ok) throw Object.assign(Error('Request failed'), { status: r.status });
  return r.json();
}
const mediaCache = {};
async function mediaUrl(id) {
  if (!mediaCache[id]) {
    const r = await fetch('/api/stories/' + storyId + '/media/' + id, { headers: auth });
    if (!r.ok) throw Error('media');
    mediaCache[id] = URL.createObjectURL(await r.blob());
  }
  return mediaCache[id];
}
const SECONDS = /([\d.]+)\s*[–-]\s*([\d.]+)\s*s/;
let player;
async function playMoment(mediaId, locator, button) {
  const m = SECONDS.exec(locator || '');
  if (!m) return;
  const [start, end] = [parseFloat(m[1]), parseFloat(m[2])];
  if (player) player.pause();
  player = new Audio(await mediaUrl(mediaId));
  player.currentTime = start;
  button.classList.add('playing');
  player.ontimeupdate = () => { if (player.currentTime >= end) { player.pause(); button.classList.remove('playing'); } };
  player.onpause = () => button.classList.remove('playing');
  player.play();
}
const hearButton = (mediaId, locator) => SECONDS.test(locator || '') ? h('button', {
  class: 'hear', type: 'button', onclick: (e) => playMoment(mediaId, locator, e.currentTarget),
  'aria-label': 'Play this moment of the recording' }, '▶ Hear it') : null;

function quote(text, cite) { return h('blockquote', {}, h('p', {}, '“' + text + '”'), cite ? h('cite', {}, cite) : null); }

function render(d) {
  document.title = d.name + ' | HeartStrings';
  const years = [d.born.birth_year, d.born.birthplace].filter(Boolean).join(' · ');
  const cover = d.photos.find((p) => (p.photo?.suggested_tags || []).some((t) => /portrait|group|family/.test(t.label))) || d.photos[0];
  const hero = h('section', { class: 'hero' },
    h('div', { class: 'hero-bg', id: 'heroBg' }),
    h('div', { class: 'hero-text' },
      h('div', { class: 'eyebrow' }, 'In loving memory'),
      h('h1', {}, d.name),
      years ? h('p', { class: 'years' }, years) : null,
      h('p', { class: 'tagline' }, 'Every life leaves a HeartString.')));
  if (cover) mediaUrl(cover.id).then((u) => { document.getElementById('heroBg').style.backgroundImage = `url("${u}")`; }).catch(() => {});

  const bio = d.biography;
  const story = h('section', { class: 'block', id: 'story' }, h('h2', {}, 'Their story'),
    bio.chapters.length ? (bio.sections || []).map((section) => h('div', { class: 'chapter' }, h('h3', {}, section),
      bio.chapters.filter((ch) => ch.section === section).map((ch) => h('div', { class: 'fact' },
        h('div', { class: 'fact-label' }, ch.title),
        ch.facts.map((f) => h('div', {}, h('p', { class: 'fact-value' }, f.value),
          f.citations.slice(0, 1).map((c) => quote(c.quote, 'From a family memory' + (c.locator ? ' · ' + c.locator : '')))))))))
      : h('p', { class: 'muted' }, 'The family is still confirming the details of this story.'));

  const timeline = d.timeline.length ? h('section', { class: 'block' }, h('h2', {}, 'Moments in time'),
    h('ol', { class: 'timeline' }, d.timeline.map((t) => h('li', {}, h('span', { class: 'year' }, String(t.year)), h('span', {}, t.quote))))) : null;

  const gallery = d.photos.length ? h('section', { class: 'block' }, h('h2', {}, 'Photographs'),
    h('div', { class: 'gallery' }, d.photos.map((p) => {
      const img = h('img', { alt: p.name, loading: 'lazy' });
      mediaUrl(p.id).then((u) => { img.src = u; }).catch(() => img.remove());
      return h('figure', {}, img, p.photo?.taken ? h('figcaption', {}, p.photo.taken) : null);
    }))) : null;

  const voices = d.voices.length ? h('section', { class: 'block' }, h('h2', {}, 'In their own voice'),
    d.voices.map((v) => {
      const audio = h('audio', { controls: true, preload: 'none' });
      mediaUrl(v.id).then((u) => { audio.src = u; }).catch(() => {});
      const title = v.question ? (v.narrator === 'self' ? 'Asked: ' : 'Family answer: ') + v.question : v.name;
      return h('div', { class: 'voice' }, h('div', { class: 'voice-head' },
        h('div', {}, v.narrator === 'self' ? h('span', { class: 'own-voice' }, 'Their own voice') : null, h('strong', {}, title)), audio),
        v.segments.map((s) => h('div', { class: 'segment' }, hearButton(v.id, s.locator),
          h('span', { class: 'locator' }, s.locator), h('span', {}, s.text))));
    })) : null;

  const memories = d.memories.length ? h('section', { class: 'block' }, h('h2', {}, 'Memories from family'),
    h('div', { class: 'cards' }, d.memories.map((m) => h('article', { class: 'card' }, h('span', { class: 'kind' }, m.kind), h('p', {}, m.body))))) : null;

  const answer = h('div', { id: 'askAnswer' });
  const input = h('input', { id: 'askInput', placeholder: 'e.g. What did she love doing?', 'aria-label': 'Ask about them' });
  const ask = async () => {
    const question = input.value.trim();
    if (!question) return;
    answer.replaceChildren(h('p', { class: 'muted' }, 'Looking through the family’s memories…'));
    try {
      const v = await api('/ask', 'POST', { question });
      const label = { answered: 'From the family’s memories', uncertain: 'Mentioned only with uncertainty',
        conflict: 'Family accounts differ', photo_results: 'Photographs', candidate_retrieval: 'Related memories' }[v.answerability];
      const photos = (v.photos || []).map((p) => { const img = h('img', { alt: p.name }); mediaUrl(p.media_id).then((u) => { img.src = u; }); return img; });
      answer.replaceChildren(h('div', { class: 'answer' },
        h('div', { class: 'answer-label' + (label ? '' : ' none') }, label || 'Not in the archive'),
        v.short_answer ? h('p', { class: 'short' }, v.short_answer) : null,
        photos.length ? h('div', { class: 'gallery small' }, photos) : null,
        (v.evidence || []).length ? v.evidence.map((e) => h('div', { class: 'evidence' }, h('p', {}, '“' + e.quote + '”'),
          h('div', { class: 'evidence-meta' }, e.locator ? h('span', {}, e.locator) : null, e.media_id ? hearButton(e.media_id, e.locator) : null)))
          : (photos.length ? null : h('p', {}, 'No memory in this StoryThread answers that yet. The family can add it.'))));
    } catch { answer.replaceChildren(h('p', { class: 'muted' }, 'Something went wrong. Please try again.')); }
  };
  input.addEventListener('keydown', (e) => { if (e.key === 'Enter') ask(); });
  const askBlock = h('section', { class: 'block ask' }, h('h2', {}, 'Ask about them'),
    h('p', { class: 'muted' }, 'Answers are quoted from memories the family shared, never invented.'),
    h('div', { class: 'ask-row' }, input, h('button', { type: 'button', onclick: ask }, 'Ask')), answer);

  const qr = h('img', { class: 'qr', alt: 'QR code for this memorial' });
  fetch('/api/stories/' + storyId + '/qr', { headers: auth }).then((r) => r.blob()).then((b) => { qr.src = URL.createObjectURL(b); });
  const share = h('section', { class: 'block share' }, qr, h('div', {}, h('h2', {}, 'Visit from anywhere'),
    h('p', { class: 'muted' }, 'This code is engraved on their keepsake. Scan it to return to their story.')));

  root.replaceChildren(hero, h('div', { class: 'content' }, story, askBlock, gallery, voices, timeline, memories, share));
}

(async () => {
  if (token) document.getElementById('workspaceLink').href = '/workspace?story=' + storyId;
  try { render(await api('/memorial')); }
  catch (e) {
    root.replaceChildren(h('section', { class: 'private' }, h('h1', {}, 'This StoryThread is private'),
      h('p', {}, 'Only family members invited by its owner can open it. If you were invited, sign in from the family workspace.'),
      h('a', { href: '/workspace' }, 'Sign in')));
  }
})();
