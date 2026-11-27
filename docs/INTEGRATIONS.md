# Integration setup

Use fictional records and disposable local resources. All integrations below require external verification unless the release report states otherwise.

## Model profiles

```bash
pip install -r requirements-neural.txt -r requirements-media.txt
export HEARTSTRINGS_EMBEDDING_MODEL=/absolute/path/to/embedding
export HEARTSTRINGS_RERANK_MODEL=/absolute/path/to/reranker
export HEARTSTRINGS_WHISPER_MODEL=/absolute/path/to/whisper
export HEARTSTRINGS_RETRIEVAL_MODE=neural-rerank
export HEARTSTRINGS_LOCAL_LLM_MODEL=qwen2.5:0.5b
python scripts/verify_live_ai.py
```

Use compatible local SentenceTransformer, CrossEncoder and Faster-Whisper model directories; start Ollama separately and obtain the configured model. The CI workflow resolves and records public model revisions. The speech probe requires espeak-ng or espeak. The local LLM receives approved passages on explicit companion calls only; its logging is outside HeartStrings' control. Run `--component embeddings`, `reranking`, `speech`, or `llm` to isolate a probe.

## Database

```bash
pip install -r requirements-postgres.txt
export HEARTSTRINGS_DATABASE_URL='postgresql://USER:PASSWORD@127.0.0.1:5432/heartstrings_test'
export HEARTSTRINGS_PERSIST_VECTORS=1
export HEARTSTRINGS_EMBEDDING_REVISION=your-model-revision
python -m uvicorn app:app
```

Provision `CREATE EXTENSION IF NOT EXISTS vector;` first. Use a fresh disposable database. The application initializes schema on startup. Change the embedding revision whenever weights change; old cached versions are not automatically pruned. The vector cache uses exact cosine scoring scoped to authorized passages rather than an ANN index. Protect embeddings as sensitive derived data.

### Existing SQLite archives

Stop every writer, back up the source directory and original media, initialize an empty PostgreSQL target, stop the application, then run:

```bash
python scripts/migrate_sqlite.py --data /absolute/path/to/data
python scripts/migrate_sqlite.py --data /absolute/path/to/data --apply
```

The first call is dry-run. The apply step validates integrity, reference and media hashes, copies records transactionally and checks values. Sessions/invites are revoked at cutover; vectors rebuild on demand. Original media stays in the source directory; this is not a cloud-media migration. Preserve the backup for rollback. The SQLite contract has passed; actual PostgreSQL migration still requires execution.

## Frontend

```bash
cd original-ui
npm ci
npm run build
```

The checked-in marketing bundle contains a minimal CTA route patch matching the source. Replace it with a freshly built `dist` only after testing. Sample marketing images/fonts require connectivity. Workspace JS is separate from the React landing page.

Run `pip install playwright && playwright install chromium` then `python scripts/browser_smoke.py` against a disposable running server. `BASE_URL` can override the default loopback address.

## Configuration

`HEARTSTRINGS_DATA` selects the original upload/SQLite directory; `PUBLIC_BASE_URL` sets stable QR destinations. `HEARTSTRINGS_RETRIEVAL_MODE` accepts `bm25`, `char`, `hybrid`, `rrf`, `hybrid-neural`, `neural-rerank`. See `.github/workflows/` for concrete verification setup. Use a fixed trusted public base URL before any nonlocal deployment.

## v0.18 optional neural evidence and interview profiles

Set `HEARTSTRINGS_LOCAL_LLM_MODEL` to an installed Ollama model, listening on loopback port 11434. StoryGuide sends only the current participant's four recent bounded answers and a short set of approved question options. The model cannot change the authoritative interview field, write facts, or access tools. Clear the variable to use the deterministic mode.

Set both `HEARTSTRINGS_QA_MODEL` and `HEARTSTRINGS_NLI_MODEL` to local model directories (the CI provisioning job uses deepset/minilm-uncased-squad2 and cross-encoder/nli-deberta-v3-small). Install requirements-neural.txt. For explicit birth questions only, the optional gate checks an exact extracted span and entailment with fixed, uncalibrated thresholds. If configured but unavailable, it returns no evidence for that question. Other question types retain the deterministic checks; no general neural accuracy is claimed.

Run `python scripts/verify_live_ai.py` to check embeddings, reranking, LLM selection, audio, interview selection, entailment and video audio. Each missing dependency or model fails its probe. For independent accuracy testing, ask a reviewer to supply an unseen fictional archive and labeled queries using `scripts/evaluate_external.py`'s documented JSON format. Do not modify the fixture or tune thresholds using its results if it is intended as a holdout.
