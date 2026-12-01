# v0.13 verification

- Source baseline: exact v0.12 archive.
- Local pytest: 85 passed, 2 skipped (external PostgreSQL integrations).
- API demo: `docs/demo-v013.json`.
- Frozen previous fixture comparison: `docs/release-holdout.json` versus `docs/release-holdout-v013.json`. Both fixture fingerprints match. The assistant retrieves the expected first source for 10/12 positive cases and abstains on 8/8 negative cases (previously 4/8). This is development-set regression evidence.
- New developer-authored relation-only checks: `docs/relation-gate-v013.json`. Not an end-to-end or independent benchmark.
- Docker source-copy list and CI evaluation commands updated.

The deterministic gate is limited to selected relations and may reject paraphrases or accept negated statements and coincidental same-passage terms. It is not a general factual verification model. PostgreSQL, pgvector, real pretrained-model inference, browser execution, Docker and remote CI have not been verified in this run. No GitHub push or public deployment was performed. Use the existing CI workflows on a disposable private staging repository before claiming these integrations are verified. Do not use real family data in tests.
