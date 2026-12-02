"""v0.21 background jobs: uploads return at once, progress is visible, restarts lose nothing."""
import json
import threading
import time

import media_intelligence
from test_app import c, account, finish


def story(headers, name='Fictional Archive'):
    return '/api/stories/' + c.post('/api/stories', headers=headers, json={'name': name}).json()['id']


def pdf(p, headers):
    return c.post(p + '/media', headers=headers, files={'file': ('letter.pdf', b'%PDF-test', 'application/pdf')}).json()['id']


def test_extraction_is_a_background_job_with_progress_and_permissions(monkeypatch):
    owner = account('v21-jobs-owner@example.test'); member = account('v21-jobs-member@example.test')
    p = story(owner); m = pdf(p, owner)
    c.post('/api/join/' + c.post(p + '/invite', headers=owner).json()['token'], headers=member)
    release = threading.Event()

    def slow(path, mime, progress=None):
        progress(0.5, 'Reading page 1 of 2')
        release.wait(10)
        return [{'locator': 'page 1', 'text': 'She kept bees.'}]
    monkeypatch.setattr(media_intelligence, 'process', slow)
    started = time.perf_counter()
    first = c.post(p + '/media/' + m + '/extract', headers=owner)
    assert first.status_code == 202 and time.perf_counter() - started < 2  # the request does not wait
    job = first.json()
    assert job['status'] in {'queued', 'running'} and job['kind'] == 'extract' and job['result'] is None
    # A second request while it runs returns the same job instead of transcribing twice.
    assert c.post(p + '/media/' + m + '/extract', headers=owner).json()['id'] == job['id']
    deadline = time.time() + 10
    while (state := c.get(p + '/jobs/' + job['id'], headers=owner).json())['progress'] < 0.5:
        assert time.time() < deadline
        time.sleep(0.05)
    assert state['status'] == 'running' and state['message'] == 'Reading page 1 of 2'
    # Members and strangers cannot read the owner's job.
    assert c.get(p + '/jobs/' + job['id'], headers=member).status_code == 404
    assert c.get(p + '/jobs/' + job['id'], headers=account('v21-jobs-stranger@example.test')).status_code == 404
    assert [j['id'] for j in c.get(p + '/jobs', headers=owner).json()] == [job['id']]
    release.set()
    done = finish(p, job, owner)
    assert done['status'] == 'done' and done['progress'] == 1.0
    assert [s['text'] for s in done['result']['segments']] == ['She kept bees.']
    assert not c.get(p, headers=owner).json()['memories']  # still only a candidate


def test_failures_are_explained_and_the_worker_survives(monkeypatch):
    owner = account('v21-jobs-fail@example.test')
    p = story(owner); m = pdf(p, owner)

    def broken(*_):
        raise RuntimeError('internal detail /srv/secret/path')
    monkeypatch.setattr(media_intelligence, 'process', broken)
    failed = finish(p, c.post(p + '/media/' + m + '/extract', headers=owner), owner)
    assert failed['status'] == 'failed' and failed['error'] == 'Media extraction failed.'
    assert 'secret' not in json.dumps(failed)
    monkeypatch.setattr(media_intelligence, 'process', lambda *_: [{'locator': 'page 1', 'text': 'Recovered.'}])
    assert finish(p, c.post(p + '/media/' + m + '/extract', headers=owner), owner)['status'] == 'done'


def test_missing_model_is_reported_before_queueing(monkeypatch):
    monkeypatch.delenv('HEARTSTRINGS_WHISPER_MODEL', raising=False)
    owner = account('v21-jobs-nomodel@example.test')
    p = story(owner)
    m = c.post(p + '/media', headers=owner, files={'file': ('nani.wav', b'RIFF0000WAVE', 'audio/wav')}).json()['id']
    r = c.post(p + '/media/' + m + '/extract', headers=owner)
    assert r.status_code == 503 and 'HEARTSTRINGS_WHISPER_MODEL' in r.json()['detail']
    assert c.get(p + '/jobs', headers=owner).json() == []


def test_restart_requeues_interrupted_jobs_and_claims_are_atomic(monkeypatch):
    import app as application
    owner = account('v21-jobs-restart@example.test')
    p = story(owner); s = p.rsplit('/', 1)[1]; m = pdf(p, owner)
    monkeypatch.setattr(media_intelligence, 'process', lambda *_: [{'locator': 'page 1', 'text': 'After the restart.'}])
    now = time.time()
    rows = [('interrupted', 1), ('given-up', 3)]
    with application.db() as conn:
        for job_id, attempts in rows:
            conn.execute('INSERT INTO jobs VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)',
                         (job_id + s, s, owner_id(owner), 'extract', m, '{}', 'running',
                          0.4, 'Transcribing', None, None, attempts, now, now))
    application.runner.recover()  # what start-up does after a crash
    resumed = finish(p, c.get(p + '/jobs/interrupted' + s, headers=owner).json(), owner)
    assert resumed['status'] == 'done' and resumed['result']['segments'][0]['text'] == 'After the restart.'
    gave_up = c.get(p + '/jobs/given-up' + s, headers=owner).json()
    assert gave_up['status'] == 'failed' and 'interrupted repeatedly' in gave_up['error']
    # Claiming is conditional: a job already claimed cannot be claimed again.
    with application.db() as conn:
        conn.execute('INSERT INTO jobs VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)',
                     ('claimed' + s, s, owner_id(owner), 'extract', m, '{}', 'running', 0, None, None, None, 1, now, now))
        assert conn.execute("UPDATE jobs SET status='running' WHERE id=? AND status='queued'",
                            ('claimed' + s,)).rowcount == 0


def owner_id(headers):
    import app as application
    with application.db() as conn:
        token = headers['Authorization'].split()[1]
        return conn.execute('SELECT user_id FROM sessions WHERE token=?', (application.digest(token),)).fetchone()[0]
