"""Portable relational persistence. PostgreSQL is opt-in via HEARTSTRINGS_DATABASE_URL.

Only application-owned SQL is translated; values always use driver parameters.
SQLite remains the zero-configuration default.
"""
import os
import sqlite3
from contextlib import contextmanager


class IndexedRow(dict):
    def __getitem__(self, key):
        return tuple(self.values())[key] if isinstance(key, int) else super().__getitem__(key)


def indexed_rows(cursor):
    names = [col.name for col in cursor.description] if cursor.description else []
    return lambda values: IndexedRow(zip(names, values))


class DuplicateAccount(Exception):
    pass


class PostgresConnection:
    def __init__(self, connection):
        self.connection = connection

    def execute(self, sql, params=()):
        if sql == 'BEGIN IMMEDIATE':
            # Serialize multi-statement writes with ordinary DML, while allowing reads.
            # Fixed table order prevents inconsistent lock ordering among these paths.
            return self.connection.execute('LOCK TABLE invites, interviews, interview_turns, media, media_candidates, members, memories, stories IN SHARE ROW EXCLUSIVE MODE')
        return self.connection.execute(sql.replace('?', '%s'), params)

    def executescript(self, script):
        for statement in script.split(';'):
            if statement.strip():
                self.execute(statement)


@contextmanager
def connect(data):
    url = os.getenv('HEARTSTRINGS_DATABASE_URL')
    if not url:
        c = sqlite3.connect(data / 'heartstrings.db', timeout=15)
        c.row_factory = sqlite3.Row
        c.execute('PRAGMA foreign_keys=ON')
        try:
            yield c
            c.commit()
        except sqlite3.IntegrityError as exc:
            c.rollback()
            if 'users.email' in str(exc):
                raise DuplicateAccount from exc
            raise
        finally:
            c.close()
    else:
        import psycopg
        with psycopg.connect(url, row_factory=indexed_rows, connect_timeout=10) as c:
            c.execute("SET LOCAL lock_timeout = '15s'")
            try:
                yield PostgresConnection(c)
            except psycopg.errors.UniqueViolation as exc:
                if exc.diag.constraint_name == 'users_email_key':
                    raise DuplicateAccount from exc
                raise


def ensure_expiration(c, table):
    if table not in ('sessions', 'invites'):
        raise ValueError('Unknown expiration table')
    if isinstance(c, PostgresConnection):
        c.execute(f'ALTER TABLE {table} ADD COLUMN IF NOT EXISTS expires BIGINT NOT NULL DEFAULT 0')
    elif 'expires' not in {r[1] for r in c.execute(f'PRAGMA table_info({table})')}:
        c.execute(f'ALTER TABLE {table} ADD COLUMN expires INTEGER NOT NULL DEFAULT 0')
