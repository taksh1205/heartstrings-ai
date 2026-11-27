# v0.14 verification

Baseline: exact v0.13 ZIP SHA-256 `486c2f421da5bfbd42b4f8874e78cf6ae2394592559a9ddbdcc61d72465b6813`. Baseline run: 85 passed, 2 skipped.

Changes: conservative explicit negation/uncertainty filtering for recognized factual relations; referrer and frame protection; consistent OpenAPI version; strict required PostgreSQL test report validation; explicit shell pipe failure behavior for live-model CI; corrected old holdout labeling; concise README, separate integration guide and release checklist.

Current run (Python 3.13.5): 103 passed, 2 external database tests skipped. API demo and running HTTP acceptance (10 checks) passed. Workspace inline JS and bundled marketing JS syntax passed with Node. The PostgreSQL-required report check intentionally failed when applied to the local report, proving skipped mandatory cases are not silently accepted. See `test-results-v014.txt`, `demo-v014.json`, `http-acceptance-v014.json`.

The known 20-case regression fixture retained 10/12 positive top-1 and 8/8 negative abstention. A fresh developer-authored 16-case challenge produced 5/8 positive top-1 and 6/8 negative abstention; every returned quotation matched its offsets. No post-run tuning was done on this new challenge. It exposes a wrong-subject graduation answer, unrelated birthday candidate and missed paraphrases. The new negation gate may discard valid compound sentences; it is deliberately conservative and not a semantic entailment model. See the full per-query JSON files.

Actual model probe: all four checks failed due to missing configuration/weights or absent Ollama service. `sentence_transformers`, `faster_whisper` and `psycopg` are not installed in this execution environment; PostgreSQL and Docker executables are unavailable. Chromium navigation on the running local service returned `net::ERR_BLOCKED_BY_ADMINISTRATOR`. No browser success, clean React rebuild, real PostgreSQL/pgvector, Docker or remote CI success is claimed. No attempt was made to bypass environment policy. The existing integrated React bundle is preserved. No external independent evaluation has occurred.

No GitHub push, public deployment, commercial launch or license assignment was performed. This is a strong local-first portfolio candidate, not a fully verified multimodal neural production release.
