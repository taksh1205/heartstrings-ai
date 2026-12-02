"""Offline SQLite -> freshly initialized PostgreSQL migration.

Keep the existing HEARTSTRINGS_DATA directory (including original uploads).
Stop every application writer before running. Sessions and outstanding invitations
are deliberately revoked at cutover; no passage embeddings are copied (they are rebuilt).
Background jobs are not copied: finish or cancel processing before migrating.
"""
import hashlib
import re
import sqlite3
from pathlib import Path

# Explicit allowlist and dependency order; no source-controlled SQL identifiers.
TABLES = {
    'users': ('id','email','password'),
    'stories': ('id','owner','name','relation','public'),
    'members': ('story','user_id'),
    'memories': ('id','story','author','kind','body','approved'),
    'media': ('id','story','author','name','mime','approved'),
    'fact_reviews': ('story','source','field','value','accepted'),
    'interviews': ('story','participant','skipped','revision','speaker'),
    'interview_turns': ('story','participant','revision','field','memory'),
    'media_candidates': ('id','story','media','locator','body','memory'),
    'interview_insights': ('story','participant','revision','memory','payload'),
    'photo_index': ('media','story','info'),
    'memory_sources': ('memory','story','narrator','media','segments','edited'),
}
# Columns and tables added by later releases, with the value an older archive implies.
DEFAULTS = {('interviews', 'speaker'): "'family'"}


def _select(db, table, cols):
    """Rows of ``table`` from an archive created by any earlier release."""
    present = {r[1] for r in db.execute(f'PRAGMA table_info({table})')}
    if not present:
        return []  # table introduced after this archive was created
    exprs = [c if c in present else DEFAULTS[(table, c)] for c in cols]
    return db.execute(f'SELECT {",".join(exprs)} FROM {table}').fetchall()


def inspect_source(source, data):
    """Read a consistent SQLite snapshot; validate original media and references."""
    source, data = Path(source).resolve(), Path(data).resolve()
    with sqlite3.connect(source.as_uri()+'?mode=ro', uri=True) as db:
        db.execute('BEGIN')
        if db.execute('PRAGMA integrity_check').fetchall() != [('ok',)]:
            raise ValueError('SQLite integrity check failed')
        if db.execute('PRAGMA foreign_key_check').fetchone():
            raise ValueError('SQLite foreign key check failed')
        rows = {t: _select(db, t, cols) for t, cols in TABLES.items()}
    stories = {r[0] for r in rows['stories']}
    users = {r[0] for r in rows['users']}
    memories = {r[0]:r[1] for r in rows['memories']}
    media = {r[0]:r[1] for r in rows['media']}
    for story, source_id, *_ in rows['fact_reviews']:
        if story not in stories or memories.get(source_id) != story:
            raise ValueError('Invalid fact review reference')
    for story, participant, _, _, memory in rows['interview_turns']:
        if story not in stories or participant not in users or (memory is not None and memories.get(memory) != story):
            raise ValueError('Invalid interview turn reference')
    for _, story, media_id, _, _, memory in rows['media_candidates']:
        if media.get(media_id) != story or (memory is not None and memories.get(memory) != story):
            raise ValueError('Invalid media candidate reference')
    for story, _, _, memory, _ in rows['interview_insights']:
        if story not in stories or (memory is not None and memories.get(memory) != story):
            raise ValueError('Invalid interview insight reference')
    for media_id, story, _ in rows['photo_index']:
        if media.get(media_id) != story:
            raise ValueError('Invalid photo index reference')
    for memory, story, _, media_id, _, _ in rows['memory_sources']:
        if memories.get(memory) != story or (media_id is not None and media.get(media_id) != story):
            raise ValueError('Invalid memory source reference')
    manifest = {}
    for media_id in media:
        if not re.fullmatch(r'[A-Za-z0-9_-]+', media_id):
            raise ValueError('Unsafe media identifier')
        path = data/media_id
        if path.is_symlink() or not path.is_file():
            raise ValueError('Missing or unsafe original media file')
        with path.open('rb') as f:
            manifest[media_id] = hashlib.file_digest(f,'sha256').hexdigest()
    return rows, manifest


def copy_rows(target, rows, *, postgres=True):
    """Copy within caller-owned transaction, rejecting nonempty targets.

    SQLite mode exists only to test the migration contract without PostgreSQL.
    """
    all_tables = (*TABLES, 'sessions', 'invites')
    if postgres:
        target.execute('LOCK TABLE '+', '.join(sorted(all_tables))+' IN ACCESS EXCLUSIVE MODE')
    for table in all_tables:
        if target.execute(f'SELECT COUNT(*) FROM {table}').fetchone()[0]:
            raise ValueError('Target must be empty')
    marker = '%s' if postgres else '?'
    for table, cols in TABLES.items():
        sql = f'INSERT INTO {table} ({",".join(cols)}) VALUES ({",".join([marker]*len(cols))})'
        for row in rows[table]:
            target.execute(sql,row)
        actual = target.execute(f'SELECT {",".join(cols)} FROM {table}').fetchall()
        if sorted(map(repr,actual)) != sorted(map(repr,rows[table])):
            raise ValueError('Target verification failed: '+table)
    return {table:len(rows[table]) for table in TABLES}
