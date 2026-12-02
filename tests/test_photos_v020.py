"""v0.20 photo understanding: semantic search over the family's own photos, EXIF dates, privacy."""
import io
import numpy as np
import pytest
from PIL import Image
from test_app import c, account, finish
import photos

COLOURS = {'kitchen': (200, 30, 30), 'garden': (30, 200, 30), 'snow': (240, 240, 250)}


def fake_encode(items):
    """Deterministic stand-in for CLIP: images by dominant colour, text by keyword."""
    out = []
    for item in items:
        v = np.zeros(4, dtype='float32')
        if isinstance(item, str):
            for i, key in enumerate(COLOURS):
                if key in item:
                    v[i] = 1
            if not v.any():
                v[3] = 1
        else:
            r, g, b = np.asarray(item.resize((1, 1))).reshape(3)
            v[0 if r > 150 and g < 100 else 1 if g > 150 and r < 100 else 2 if r > 200 else 3] = 1
        out.append(v / np.linalg.norm(v))
    return np.asarray(out)


@pytest.fixture
def clip(monkeypatch):
    monkeypatch.setenv('HEARTSTRINGS_CLIP_MODEL', 'fixture')
    monkeypatch.setattr(photos, '_encode', fake_encode)
    photos._scene_vectors.cache_clear()
    yield
    photos._scene_vectors.cache_clear()


def jpeg(colour, taken=None):
    im = Image.new('RGB', (64, 48), colour)
    buf = io.BytesIO()
    if taken:
        exif = Image.Exif()
        exif.get_ifd(0x8769)[36867] = taken
        im.save(buf, 'JPEG', exif=exif)
    else:
        im.save(buf, 'JPEG')
    return buf.getvalue()


def test_query_text_strips_request_words():
    assert photos.query_text("Show me photos of Grandma Kamala's garden", ['Kamala']) == 'Grandma garden'


def test_exif_capture_date(clip, tmp_path):
    p = tmp_path / 'p.jpg'
    p.write_bytes(jpeg(COLOURS['garden'], '1978:06:21 10:00:00'))
    assert photos.analyze(p)['taken'] == '1978-06-21'


def test_photo_search_and_privacy(clip):
    owner = account('v20-photos-owner@example.test'); relative = account('v20-photos-relative@example.test')
    p = '/api/stories/' + c.post('/api/stories', headers=owner, json={'name': 'Meera Anand'}).json()['id']
    invite = c.post(p + '/invite', headers=owner).json()['token']; c.post('/api/join/' + invite, headers=relative)
    kitchen = c.post(p + '/media', headers=owner, files={'file': ('kitchen.jpg', jpeg(COLOURS['kitchen'], '1985:12:25 09:00:00'), 'image/jpeg')}).json()
    assert kitchen['photo'] is None and kitchen['job']['kind'] == 'photo'  # understood in the background
    job = finish(p, kitchen['job'], owner)
    assert job['result']['photo']['taken'] == '1985-12-25' and 'embedding' not in job['result']['photo']
    garden = c.post(p + '/media', headers=relative, files={'file': ('garden.jpg', jpeg(COLOURS['garden']), 'image/jpeg')}).json()
    assert finish(p, garden['job'], relative)['status'] == 'done'
    v = c.post(p + '/companion', headers=owner, json={'question': 'Show me photos of her kitchen'}).json()
    assert v['answerability'] == 'photo_results' and [x['media_id'] for x in v['photos']] == [kitchen['id']]
    assert c.post(p + '/companion', headers=owner, json={'question': 'Any wedding pictures?'}).json()['photos'] == []
    c.post(p + '/publish', headers=owner, json={'public': True})
    # The relative's garden photo is not approved yet: the public cannot find it, the owner can.
    assert c.post(p + '/ask', json={'question': 'photos of the garden'}).json()['photos'] == []
    assert [x['media_id'] for x in c.post(p + '/companion', headers=owner, json={'question': 'photos of the garden'}).json()['photos']] == [garden['id']]
    story = c.get(p, headers=owner).json()
    assert {m['id']: (m['photo'] or {}).get('taken') for m in story['media']}[kitchen['id']] == '1985-12-25'


def test_photo_question_without_model_says_so(monkeypatch):
    monkeypatch.delenv('HEARTSTRINGS_CLIP_MODEL', raising=False)
    a = account('v20-photos-nomodel@example.test')
    p = '/api/stories/' + c.post('/api/stories', headers=a, json={'name': 'Meera'}).json()['id']
    v = c.post(p + '/companion', headers=a, json={'question': 'Show me photos of her garden'}).json()
    assert v['answerability'] == 'insufficient_evidence' and v['warning']
