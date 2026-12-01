"""Photo understanding for the Memory Vault: semantic photo search, scene suggestions and EXIF dates.

A local CLIP model (``HEARTSTRINGS_CLIP_MODEL``, e.g. sentence-transformers/clip-ViT-B-32) embeds
each photo once. Families can then ask "Show me photos from her garden" and get the matching
photos themselves as the answer: the evidence is the photo, not a model's description of it.

Scene tags ("kitchen", "snow", "group photo") are zero-shot suggestions shown as such; they are
never stored as facts about anyone. Capture dates come from the camera's own EXIF metadata.
"""
from __future__ import annotations

import os
import re
from functools import lru_cache

SCENES = ['a wedding', 'a birthday party', 'a graduation ceremony', 'a family gathering', 'a group photo',
          'a baby', 'a portrait of a person', 'a kitchen', 'a garden', 'a beach', 'snow', 'mountains',
          'a city street', 'a living room', 'a bedroom', 'a restaurant meal', 'festival lights',
          'a religious ceremony', 'a school', 'a sports game', 'a cat', 'a dog', 'a car',
          'a musical instrument', 'a famous landmark', 'a river', 'a farm', 'an office', 'toys']
PHOTO_QUESTION = re.compile(r"\b(?:photos?|pictures?|pics?|images?|snapshots?|snaps?)\b", re.I)
MATCH_FLOOR = float(os.getenv('HEARTSTRINGS_PHOTO_MATCH', '0.24'))
MATCH_BAND = 0.035  # results must also be close to the best match


def configured():
    return bool(os.getenv('HEARTSTRINGS_CLIP_MODEL'))


@lru_cache(maxsize=1)
def _model(path):
    from sentence_transformers import SentenceTransformer
    return SentenceTransformer(path, device='cpu', local_files_only=True)


def _encode(items):
    import numpy as np
    vectors = _model(os.environ['HEARTSTRINGS_CLIP_MODEL']).encode(items, normalize_embeddings=True,
                                                                     show_progress_bar=False)
    return np.asarray(vectors, dtype='float32')


@lru_cache(maxsize=1)
def _scene_vectors():
    return _encode([f'a photo of {s}' for s in SCENES])


def exif(image):
    """Capture date, camera and whether GPS is present, from the file's own metadata."""
    out = {}
    try:
        data = image.getexif()
        sub = data.get_ifd(0x8769) if hasattr(data, 'get_ifd') else {}
        taken = sub.get(36867) or data.get(306)
        if taken:
            m = re.match(r'(\d{4}):(\d{2}):(\d{2})', str(taken))
            if m:
                out['taken'] = f'{m.group(1)}-{m.group(2)}-{m.group(3)}'
        if data.get(271) or data.get(272):
            out['camera'] = ' '.join(str(x).strip() for x in (data.get(271), data.get(272)) if x)
        out['has_gps'] = bool(data.get_ifd(0x8825)) if hasattr(data, 'get_ifd') else False
    except Exception:  # noqa: BLE001 - metadata is optional
        pass
    return out


def analyze(path):
    """Embedding, scene suggestions and EXIF for one photo."""
    import numpy as np
    from PIL import Image, ImageOps
    with Image.open(path) as im:
        meta = exif(im)
        if im.width * im.height > 40_000_000:
            raise ValueError('Image too large')
        image = ImageOps.exif_transpose(im).convert('RGB')
        meta.update(width=image.width, height=image.height)
    vector = _encode([image])[0]
    logits = 100.0 * (_scene_vectors() @ vector)
    probs = np.exp(logits - logits.max())
    probs /= probs.sum()
    order = np.argsort(-probs)[:3]
    tags = [{'label': SCENES[i].removeprefix('a ').removeprefix('an '), 'confidence': round(float(probs[i]), 3)}
            for i in order if probs[i] >= 0.30]
    return {'embedding': [round(float(x), 6) for x in vector], 'suggested_tags': tags, **meta,
            'model': os.environ['HEARTSTRINGS_CLIP_MODEL']}


def query_text(question, subject_names=()):
    """'Show me photos of Grandma's garden' -> 'garden'."""
    q = PHOTO_QUESTION.sub(' ', question)
    q = re.sub(r"\b(?:show|find|see|give|get|look|me|us|any|some|all|the|a|an|of|from|with|at|in|on|her|his|"
               r"their|our|my|do|does|did|you|we|have|is|are|was|were|there|please|where|which|that|taken|"
               r"photographs?)\b", ' ', q, flags=re.I)
    for name in subject_names:
        q = re.sub(rf"\b{re.escape(name)}(?:'s|’s)?\b", ' ', q)
    q = re.sub(r"[^\w\s'-]", ' ', q)
    return ' '.join(q.split())


def search(question, photos, subject_names=()):
    """Rank indexed photos for a natural-language request. ``photos``: [{'id', 'embedding', ...}]."""
    import numpy as np
    text = query_text(question, subject_names)
    if not text or not photos:
        return text, []
    q = _encode([f'a photo of {text}'])[0]
    matrix = np.asarray([p['embedding'] for p in photos], dtype='float32')
    scores = matrix @ q
    best = float(scores.max())
    ranked = sorted(zip(photos, scores.tolist()), key=lambda x: -x[1])
    hits = [dict({k: v for k, v in p.items() if k != 'embedding'}, score=round(s, 4))
            for p, s in ranked if s >= MATCH_FLOOR and s >= best - MATCH_BAND]
    return text, hits[:6]
