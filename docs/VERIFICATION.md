# v0.10.0 verification

- Exact v0.9 baseline: 57 passed. Extended suite: 61 passed. Four new fixture-based reranking tests cover reordering, provenance and invalid outputs.
- Browser smoke attempted: Chromium `net::ERR_BLOCKED_BY_ADMINISTRATOR` at loopback workspace.
- DNS resolution failed for huggingface.co and pypi.org. Docker, PostgreSQL and Ollama executables not present; pretrained weights not found. Real model probes failed with missing configuration, see JSON.
- Added opt-in real model workflow and normal CI browser job; remote execution not performed. No database migration or independent evaluation completed.
- No public deployment or GitHub push.

# Release verification — v0.9.0

- Reproduced exact v0.8 ZIP baseline: 48 passed.
- Extended suite: 57 passed, including 9 new regression cases.
- Disposable API demo and original retrieval smoke completed successfully.
- Fixed third-archive evaluation and ran all 96 method/query combinations.
- Existing challenge assistant negative abstention 70% vs raw hybrid 50%; positive top-1 unchanged at 65%. Development-set comparison only, not independent validation.
- Live-model probes exited nonzero: required model configuration unavailable. Docker and remote CI not executed; browser and clean React rebuild not verified in this pass.
- No GitHub push or public deployment. SQLite remains the local backend.

## Prior release evidence (v0.8)

# Release verification — v0.8.0

## Executed locally

- Reproduced v0.7 baseline: **40 passed**.
- Extended suite: **48 passed**, including actual PDF extraction, image OCR and synthetic MP4 scene-change detection (expected timestamps 0, 2 and 4 seconds).
- Original retrieval smoke: **6/6**.
- Two synthetic retrieval archives: 60 queries across four methods (240 executions). All individual predictions and failures are included. The new challenge has 20 answerable and 10 unanswerable queries. All four methods abstain on only five of the ten negatives; this is a documented limitation.
- Disposable end-to-end API demonstration: passed, including four confirmed biography sections, interviews, moderation, private-letter exclusion, graph, grounded answer, QR/export and public view.
- Workspace and packaged marketing JavaScript syntax checks: passed. Original homepage, workspace and route integration tested through FastAPI TestClient.

## Not executed / blocked

- Prior browser attempt (v0.7) was blocked by Chromium navigation policy (`net::ERR_BLOCKED_BY_ADMINISTRATOR`). Full browser workflows and visual correctness remain unverified.
- Prior `npm ci` timed out. Marketing snapshot remains the existing production build with the CTA patch and corresponding React source change. A clean source rebuild is required before claiming bundle parity.
- The real-model probes were executed and exited nonzero because embedding and speech model paths and an Ollama model were not configured. See `live-ai-probes.json`. Model adapter contracts are tested with fixtures; actual transformer, Whisper and local LLM inference is unverified.
- Docker executable unavailable; remote GitHub Actions not executed. No public deployment or repository push performed.
- SQLite/local files remain the deliberate reproducible portfolio backend. No PostgreSQL, pgvector, synthetic voice or production security certification is claimed.

## Reproduce

```bash
pip install -r requirements-test-media.txt -r requirements-vision.txt
python -m pytest -q
python scripts/demo.py
python scripts/evaluate.py
python scripts/evaluate_retrieval.py
python scripts/evaluate_challenge.py
# After installing and configuring optional local model dependencies and weights:
python scripts/verify_live_ai.py
```

Install Tesseract and DejaVu Sans for the real OCR test. See `test-results.txt` and the JSON evidence files in this directory. Dependency ranges are not a completely frozen environment. The development and challenge corpora are synthetic and author-created, not externally held-out validation.

## v0.11
See [current verification](V011-VERIFICATION.md).
