# v0.12 release evidence

- Exact v0.11 baseline: 67 passed, 1 skipped.
- Current local regression suite: 71 passed, 2 skipped (real PostgreSQL/vector cache and PostgreSQL migration).
- SQLite migration contract: round-trip, missing original rejection, rollback, session/invitation revocation. PostgreSQL target integration is configured, not executed locally.
- Actual HTTP acceptance against disposable Uvicorn/SQLite server: passed, see `http-acceptance.json`. In-process API demonstration also passed.
- New frozen, author-created synthetic holdout: 20 questions, five modes, 100 executions. No retrieval code or thresholds changed in response to these results. Not an independently authored or externally validated dataset. See `release-holdout.json` including failures.
- Browser attempt: `Page.goto: net::ERR_BLOCKED_BY_ADMINISTRATOR` on the loopback workspace URL. No browser success claimed.
- Live-model probes: all four failed; model configuration/weights and Ollama service unavailable. DNS lookup for public model/package hosts did not resolve in the available environment.
- Docker/Compose and remote CI were not run: Docker unavailable and no repository push performed. PostgreSQL and pgvector service not available locally. Clean React rebuild not performed.
- Compose setup includes disposable local credentials, private database networking, pgvector initialization, persistent data volumes and a readiness probe. This is local portfolio infrastructure, not production hosting.
- Remaining work: real pretrained embeddings/reranking/speech/LLM, actual PostgreSQL and Compose, actual browser and remote CI, independent external evaluation, and broader semantic answerability. No claim of v1.0 sign-off.
