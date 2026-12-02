"""Durable background jobs for slow, local AI work: transcription, OCR and photo understanding.

A 40-minute interview recording takes minutes to transcribe on a CPU. Instead of holding an HTTP
request open, the API records a job and returns ``202 Accepted``; the browser polls the job for
progress and picks up the result when it is ready.

* Jobs live in the database (``jobs`` table), so a restart never loses them: jobs that were
  running when the process stopped are queued again, and give up after ``MAX_ATTEMPTS``.
* Claiming is a conditional ``UPDATE ... WHERE status='queued'``, so two workers can never run the
  same job, on SQLite or PostgreSQL.
* Workers are threads in the API process (``HEARTSTRINGS_JOB_WORKERS``, default 1: the models are
  CPU-bound, so one job at a time is usually fastest). They start on the first job, or at start-up
  when interrupted jobs are waiting.
"""
from __future__ import annotations

import json
import logging
import os
import secrets
import threading
import time

log = logging.getLogger('heartstrings.jobs')
MAX_ATTEMPTS = 3
HANDLERS = {}
SCHEMA = ("CREATE TABLE IF NOT EXISTS jobs(id TEXT PRIMARY KEY, story TEXT, created_by TEXT, kind TEXT, "
          "media TEXT, payload TEXT, status TEXT NOT NULL, progress REAL NOT NULL DEFAULT 0, message TEXT, "
          "error TEXT, result TEXT, attempts INTEGER NOT NULL DEFAULT 0, created REAL, updated REAL)")


class JobError(Exception):
    """A failure whose message is safe and useful to show to the family."""


def handler(kind):
    def register(fn):
        HANDLERS[kind] = fn
        return fn
    return register


class Runner:
    def __init__(self, db):
        self.db = db
        self.wake = threading.Event()
        self.lock = threading.Lock()
        self.threads = []

    # ---------------------------------------------------------------- lifecycle
    def ensure_started(self):
        with self.lock:
            self.threads = [t for t in self.threads if t.is_alive()]
            for _ in range(max(1, int(os.getenv('HEARTSTRINGS_JOB_WORKERS', '1'))) - len(self.threads)):
                t = threading.Thread(target=self._loop, name='heartstrings-job-worker', daemon=True)
                t.start()
                self.threads.append(t)

    def recover(self):
        """Requeue jobs interrupted by a restart; fail those interrupted too often."""
        now = time.time()
        with self.db() as c:
            c.execute("UPDATE jobs SET status='failed', error=?, updated=? WHERE status='running' AND attempts>=?",
                      ('Processing was interrupted repeatedly. Please try again.', now, MAX_ATTEMPTS))
            c.execute("UPDATE jobs SET status='queued', message=?, updated=? WHERE status='running'",
                      ('Resuming after a restart', now))
            waiting = c.execute("SELECT count(*) FROM jobs WHERE status='queued'").fetchone()[0]
        if waiting:
            self.ensure_started()
        return waiting

    # ---------------------------------------------------------------- API side
    def enqueue(self, story, created_by, kind, media=None, payload=None):
        """Queue a job, or return the identical job that is already queued or running."""
        if kind not in HANDLERS:
            raise ValueError(f'Unknown job kind {kind}')
        now = time.time()
        with self.db() as c:
            c.execute('BEGIN IMMEDIATE')
            existing = c.execute("SELECT * FROM jobs WHERE story=? AND kind=? AND media=? "
                                 "AND status IN ('queued','running') ORDER BY created DESC LIMIT 1",
                                 (story, kind, media)).fetchone() if media else None
            if existing:
                job = dict(existing)
            else:
                job = {'id': secrets.token_urlsafe(12), 'story': story, 'created_by': created_by, 'kind': kind,
                       'media': media, 'payload': json.dumps(payload or {}), 'status': 'queued', 'progress': 0.0,
                       'message': 'Waiting to start', 'error': None, 'result': None, 'attempts': 0,
                       'created': now, 'updated': now}
                c.execute('INSERT INTO jobs VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)', tuple(job.values()))
        self.ensure_started()
        self.wake.set()
        return job

    def get(self, c, story, job_id):
        row = c.execute('SELECT * FROM jobs WHERE story=? AND id=?', (story, job_id)).fetchone()
        return dict(row) if row else None

    # ---------------------------------------------------------------- worker side
    def _claim(self):
        for _ in range(5):
            with self.db() as c:
                row = c.execute("SELECT id FROM jobs WHERE status='queued' ORDER BY created LIMIT 1").fetchone()
                if not row:
                    return None
                now = time.time()
                claimed = c.execute("UPDATE jobs SET status='running', attempts=attempts+1, message=?, updated=? "
                                    "WHERE id=? AND status='queued'", ('Starting', now, row[0])).rowcount
                if claimed == 1:
                    return dict(c.execute('SELECT * FROM jobs WHERE id=?', (row[0],)).fetchone())
        return None

    def _update(self, job_id, **fields):
        fields['updated'] = time.time()
        cols = ', '.join(f'{k}=?' for k in fields)
        with self.db() as c:
            c.execute(f'UPDATE jobs SET {cols} WHERE id=?', (*fields.values(), job_id))

    def run_one(self):
        """Claim and run one queued job. Returns the job id, or None if nothing was queued."""
        job = self._claim()
        if not job:
            return None
        last = [0.0]

        def progress(fraction, message=None):
            now = time.monotonic()
            if now - last[0] >= 0.5 or fraction >= 1:
                last[0] = now
                self._update(job['id'], progress=round(max(0.0, min(1.0, float(fraction))), 3),
                             message=message)
        try:
            result = HANDLERS[job['kind']](dict(job, payload=json.loads(job['payload'] or '{}')), progress)
            self._update(job['id'], status='done', progress=1.0, message='Done', result=json.dumps(result))
        except JobError as exc:
            self._update(job['id'], status='failed', message=None, error=str(exc))
        except (ImportError, KeyError):
            self._update(job['id'], status='failed', message=None,
                         error='Install the optional media dependencies and configure a local model.')
        except Exception:  # noqa: BLE001 - never kill the worker; the family sees a short error
            log.exception('Job %s (%s) failed', job['id'], job['kind'])
            self._update(job['id'], status='failed', message=None, error='Processing failed.')
        return job['id']

    def _loop(self):
        while True:
            try:
                if self.run_one():
                    continue
            except Exception:  # noqa: BLE001 - database briefly unavailable
                log.exception('Job worker error')
                time.sleep(2)
            self.wake.wait(timeout=2.0)
            self.wake.clear()


def view(job, include_result=True):
    """The public shape of a job (no payload, no internal ids beyond the media)."""
    out = {k: job[k] for k in ('id', 'kind', 'media', 'status', 'progress', 'message', 'error', 'created', 'updated')}
    out['result'] = json.loads(job['result']) if include_result and job.get('result') else None
    return out
