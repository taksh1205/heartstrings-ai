"""Opt-in pgvector passage cache, scoped by archive and explicit model revision.

No question vectors or raw passage text are persisted. Exact cosine search is
limited to the already-authorized candidate corpus supplied by the application.
"""
import hashlib
import os
import numpy as np


def vector_literal(vector):
    vector = np.asarray(vector, dtype=np.float64)
    if vector.ndim != 1 or not len(vector) or not np.isfinite(vector).all() or np.linalg.norm(vector) == 0:
        raise ValueError('Expected a finite nonzero vector')
    return '[' + ','.join(format(float(x), '.9g') for x in vector) + ']'


def model_key(path):
    revision = os.environ['HEARTSTRINGS_EMBEDDING_REVISION'].strip()
    if not revision:
        raise ValueError('Set a nonempty embedding revision; change it when model weights change')
    return hashlib.sha256((path + '\0' + revision).encode()).hexdigest()


def passage_key(doc, text):
    return doc['id'], hashlib.sha256(text.encode()).hexdigest()


def setup(c):
    # Extension must be provisioned by a database administrator beforehand.
    c.execute('''CREATE TABLE IF NOT EXISTS passage_vectors (
      archive TEXT NOT NULL REFERENCES stories(id) ON DELETE CASCADE,
      model TEXT NOT NULL, passage TEXT NOT NULL, content_hash TEXT NOT NULL,
      embedding vector NOT NULL, PRIMARY KEY(archive,model,passage,content_hash))''')


def scores(question, texts, docs, model, path, archive):
    if not archive or not os.getenv('HEARTSTRINGS_DATABASE_URL'):
        raise ValueError('Persistent vectors require PostgreSQL and an authorized archive scope')
    import psycopg
    key = model_key(path)
    keys = [passage_key(d,t) for d,t in zip(docs,texts)]
    if len(set(keys)) != len(keys):
        raise ValueError('Duplicate passage cache keys')
    with psycopg.connect(os.environ['HEARTSTRINGS_DATABASE_URL'], connect_timeout=10) as c:
        cached = set(c.execute('SELECT passage,content_hash FROM passage_vectors WHERE archive=%s AND model=%s AND passage=ANY(%s)', (archive,key,[p for p,h in keys])).fetchall())
    misses = [i for i,k in enumerate(keys) if k not in cached]
    matrix = np.asarray(model.encode([question]+[texts[i] for i in misses], normalize_embeddings=True))
    if matrix.ndim != 2 or matrix.shape[0] != len(misses)+1 or not np.isfinite(matrix).all():
        raise ValueError('Invalid embedding matrix')
    query = vector_literal(matrix[0])
    with psycopg.connect(os.environ['HEARTSTRINGS_DATABASE_URL'], connect_timeout=10) as c:
        for i,v in zip(misses,matrix[1:]):
            p,h = keys[i]
            c.execute('INSERT INTO passage_vectors VALUES(%s,%s,%s,%s,%s::vector) ON CONFLICT DO NOTHING', (archive,key,p,h,vector_literal(v)))
        # Join exact passage/content pairs, never search another archive or obsolete content.
        rows = c.execute('''SELECT v.passage,v.content_hash,1-(v.embedding <=> %s::vector)
            FROM passage_vectors v JOIN unnest(%s::text[],%s::text[]) AS wanted(p,h)
            ON v.passage=wanted.p AND v.content_hash=wanted.h
            WHERE v.archive=%s AND v.model=%s''', (query,[p for p,h in keys],[h for p,h in keys],archive,key)).fetchall()
    lookup = {(p,h):score for p,h,score in rows}
    result = np.asarray([lookup[k] for k in keys],dtype=float)
    if not np.isfinite(result).all():
        raise ValueError('Invalid pgvector cosine scores')
    return result
