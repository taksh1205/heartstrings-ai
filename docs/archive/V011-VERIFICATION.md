# v0.11 release evidence

- Exact v0.10 baseline: 61 passed.
- SQLite regression suite: 67 passed, 1 skipped (requires PostgreSQL/pgvector).
- Disposable API demo: passed; HTTP server health endpoint: passed.
- PostgreSQL adapter, bounded SQL parameters, duplicate account and concurrent invite consumption, vector validation/revision and long document deduplication covered locally. Real pgvector cache integration requires an external database; the CI service job is configured but not executed.
- Browser smoke attempted against a running loopback server; Chromium returned `ERR_BLOCKED_BY_ADMINISTRATOR`. No browser workflow success claimed.
- Live AI probes executed and exited 1: embedding, reranking, speech and LLM configuration/weights absent. No genuine neural or speech inference claimed.
- Docker, clean React rebuild and GitHub-hosted CI not executed. No repository push or public deployment.
- SQLite remains the default. PostgreSQL is an optional fresh-database backend, not an automatic SQLite migration. pgvector exact scoring is not an ANN index. The existing rule-based answerability gate remains unchanged. Independent third-party evaluation remains outstanding.
