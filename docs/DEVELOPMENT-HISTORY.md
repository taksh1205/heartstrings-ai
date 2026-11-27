> Historical README through v0.13. Status statements are historical; see the root README for current verification.

# HeartStrings

`v0.12.0` · Local-first portfolio release · 71 passing tests, 2 optional skips

**Evidence-grounded AI for digital legacy and collaborative family storytelling.**

HeartStrings combines a digital memorial product with a source-linked memory intelligence engine. Families create a StoryThread, contribute text and media, answer adaptive interview questions, review candidate facts, and explore the resulting archive through evidence-based search and a memory companion. Permanent QR identifiers connect physical keepsakes to the digital record.

This is a local-first portfolio application. All example people and memories in the repository are fictional. It is not a live service, and it does not recreate or impersonate a deceased person.

## Run in minutes

Requires Python 3.11–3.13 (verified locally on Python 3.13).

```bash
python -m venv .venv
source .venv/bin/activate       # Windows PowerShell: .venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app:app --reload
```

- **Homepage:** http://127.0.0.1:8000 — original React brand design and interactive sample.
- **Workspace:** http://127.0.0.1:8000/workspace — real account and StoryThread workflow.
- **API explorer:** http://127.0.0.1:8000/docs

Choose **Begin Their Story**, then **Create a StoryThread** to reach the workspace. Register with a fictional email address and password. Create a private StoryThread and try StoryGuide with the short answers `1942`, `Mysuru`, `Physics teacher`, and `Violin restoration`. Review the resulting candidate facts, search the archive, and inspect the source evidence. Invite a second fictional account to demonstrate moderation, then download a QR or export the archive.

### One-command engineering demonstration

```bash
python scripts/demo.py
```

This executes the real FastAPI routes in-process against a disposable database: two accounts, a complete interview, family collaboration, moderation, private-letter exclusion, fact extraction, graph construction, grounded search, QR generation, export, and public viewing. No model weights, API keys, or external service are required. The [recorded result](demo-results.json) is included.

## Engineering architecture

```mermaid
flowchart LR
  Marketing[React homepage] --> Workspace[Interactive workspace]
  Workspace --> API[FastAPI]
  API --> ACL[Session and story access checks]
  ACL --> DB[(SQLite or optional PostgreSQL)]
  ACL --> Vault[Local media vault]
  Vault --> Extract[PDF / OCR / optional speech extraction]
  Extract --> Review[Owner approval]
  Review --> DB
  DB --> Corpus[Approved non-letter corpus]
  Corpus --> Guide[Persistent interview planner]
  Corpus --> Facts[Candidate facts and review]
  Facts --> Graph[Evidence-linked graph]
  Facts --> Biography[Confirmed fact biography]
  Vault --> Scenes[OpenCV scene candidates]
  Corpus --> Passages[Exact passage slicing]
  Passages --> Retrieval[BM25 / character TF-IDF / RRF]
  Neural[Optional local transformer] -.-> Retrieval
  Vectors[(Optional pgvector cache)] -.-> Retrieval
  Retrieval --> Select[Optional local LLM selection]
  Select --> Validate[Strict index validation]
  Validate --> Evidence[Verbatim quotations and source offsets]
```

### Implemented capabilities

| Domain | Implementation |
|---|---|
| Product engineering | StoryThreads, family invitations, moderation, public/private visibility, QR links, media playback and archive export |
| Interview intelligence | Persistent per-contributor state, adaptive questions, short-answer context, conflict-first planning and revision checks |
| Knowledge extraction | Rule-based candidate facts, original source quotations, reviewable contradictions, human approval, evidence-linked graph and confirmed-fact biography |
| Retrieval | BM25, character n-gram TF-IDF and reciprocal rank fusion, exact passage offsets, abstention when no match, optional local transformer adapter |
| Memory companion | Evidence-only responses; optional local LLM chooses existing passage indices rather than writing unsupported personal claims |
| Multimodal ingestion | Real PDF text extraction, image OCR and OpenCV scene indexing; candidate review before indexing; optional local speech/video transcription adapter |
| Security | Salted scrypt credentials, expiring hashed bearer sessions, expiring single-use hashed invitations, revocable family membership, story-level authorization, author-only private letters and no-store API responses |
| Reproducibility | API tests, synthetic demonstration, retrieval comparison, Dockerfile and GitHub Actions workflows |

## Evaluation and reproducibility

```bash
pip install -r requirements-test-media.txt -r requirements-vision.txt
# Install Tesseract and DejaVu Sans on your OS for the real OCR test.
python -m pytest -q
python scripts/evaluate.py
python scripts/evaluate_retrieval.py
python scripts/evaluate_challenge.py
```

The v0.8 release passed **48 tests** locally, preserving all 40 v0.7 tests and adding confirmed biography, private-letter isolation, membership and invitation revocation, strict session authorization, actual synthetic video scene indexing and rank fusion tests. The original retrieval smoke benchmark passed 6/6.

Two separately authored synthetic archives supply 60 queries (42 answerable and 18 unanswerable) across four retrieval methods, or 240 evaluations. These are development/challenge fixtures, not external or production validation.

| Retrieval method | Development top-1 | Challenge top-1 | Challenge recall@5 | Challenge negative abstention |
|---|---:|---:|---:|---:|
| BM25 | 77.3% | 65.0% | 62.5% | 50.0% |
| Character TF-IDF | 90.9% | 75.0% | 72.5% | 50.0% |
| Hybrid (default) | 77.3% | 65.0% | 62.5% | 50.0% |
| Reciprocal rank fusion | 90.9% | 75.0% | 72.5% | 50.0% |

All four methods abstained on the eight original negative cases. The harder near-neighbor negatives reveal that lexical relevance does not establish answerability. An exact quotation is not proof of a correct answer. RRF improves typo tolerance relative to the existing hybrid, but ties character TF-IDF on these fixtures; no general superiority claim is made. The established default is unchanged. See [development results](retrieval-comparison.json), [challenge results](retrieval-challenge.json), [smoke results](retrieval-results.json) and [verification](VERIFICATION.md).

### New in v0.9

- Explicit factual attribute evidence gates for birth/death years, compensation, graduation dates and brands. Typed queries expand relevant word forms before retrieval; unmatched attributes abstain. Untyped search returns candidates, not verified answers.
- Nine regression tests cover positive and negative attribute questions and cross-story media/fact isolation.
- Repaired the third-archive evaluation script (invalid `fusion` mode renamed to `rrf`).
- The existing challenge fixture now yields 70% negative abstention for the assistant, versus 50% for raw hybrid retrieval, with 65% positive top-1 for both. These rules were developed after viewing earlier challenge failures; this is not an unbiased generalization result. See [per-query evidence](answerability-results.json).
- The third synthetic archive adds 24 queries across four retrieval methods (96 executions). Character TF-IDF and RRF reach 88.9% positive top-1, versus 72.2% for BM25 and hybrid; all abstain on six negatives. See [results](generalization-results.json).

The gate is a narrow heuristic, not semantic entailment or entity verification. It can reject valid paraphrases and accept unrelated attributes; model-backed validation is still needed.

```bash
python scripts/evaluate_generalization.py
python scripts/evaluate_answerability.py
```

### New in v0.8

- Review candidate facts and open the biography: only confirmed, non-conflicting facts appear in its structured chapters, with exact source spans. Original accounts are retained separately.
- Owners can list family members, revoke their access, and revoke pending invitations. Invitations expire after seven days; unused invitations created before this migration must be reissued. Private letters are visible only to their author while they have story access, and are excluded from other users' exports and shared retrieval.
- Install `requirements-vision.txt` to use **Index scenes** on approved video. OpenCV samples the first 120 seconds at approximately 2 Hz and returns candidate scene-change timestamps; it does not identify people, events or spoken content.
- Set `HEARTSTRINGS_RETRIEVAL_MODE=rrf` to try reciprocal rank fusion, which combines independent BM25 and character rankings without treating their raw scores as comparable probabilities.

## Optional AI and media configuration

| Environment variable | Purpose |
|---|---|
| `HEARTSTRINGS_DATA` | Directory for SQLite and original uploads (default `data/`) |
| `PUBLIC_BASE_URL` | Stable QR base URL |
| `HEARTSTRINGS_RETRIEVAL_MODE` | Optional explicit ranking: `bm25`, `char`, `hybrid`, `rrf`, `hybrid-neural` |
| `HEARTSTRINGS_EMBEDDING_MODEL` | Local sentence-transformer path; requires `requirements-neural.txt` |
| `HEARTSTRINGS_WHISPER_MODEL` | Local Faster-Whisper model path; requires `requirements-media.txt` |
| `HEARTSTRINGS_LOCAL_LLM_MODEL` | Model name served by a local Ollama instance on port 11434 |

Install optional requirements and obtain model weights separately. The transformer and speech adapters use local weights only. Run `python scripts/evaluate_retrieval.py --neural` to evaluate the configured transformer; unavailable inference is explicitly recorded rather than scored as successful. The application reports a lexical fallback if configured embeddings cannot run.

Run `python scripts/verify_live_ai.py` after configuring all three local model services, or use `--component embeddings`, `--component speech` or `--component llm`. Missing models and incorrect results fail with a nonzero exit status. The [recorded probe results](live-ai-probes.json) document missing configuration in this environment, not successful inference.

The local LLM is only invoked by an authenticated contributor's explicit **Memory companion** action. It receives bounded approved passages and returns a strict list of indices. The application validates the indices and renders only original quotations. Provider failures or malformed responses trigger an extractive fallback with a visible warning. There is no external LLM integration in active routes. The local Ollama adapter is configured but has not been tested against a live model.

## Frontend, Docker and CI

The original React source is under `original-ui/`. `marketing/` contains the previously built branded site with its creation CTA wired to `/workspace`. The workspace itself uses browser JavaScript and the real API. The packaged marketing bundle was patched only to add that route; the matching source change is present in `original-ui/src/App.jsx`.

To rebuild the React frontend on a network-enabled machine:

```bash
cd original-ui
npm ci
npm run build
cd ..
# Replace marketing/ with original-ui/dist/ only after verifying the build.
```

The original design uses externally hosted sample photography and fonts; those require connectivity. Sample cards are illustrative, not real customer data.

```bash
docker build -t heartstrings .
docker run --rm -p 127.0.0.1:8000:8000 -v heartstrings-data:/app/data heartstrings
```

The Dockerfile and GitHub Actions workflow are configured; Docker and remote CI were not executed in the release environment. The browser smoke script can be run against a disposable local server after installing Playwright and Chromium:

```bash
pip install playwright
playwright install chromium
python scripts/browser_smoke.py
```

## Repository map

```text
app.py                    API and persistence
intelligence.py           Candidate extraction and contextual interview answers
interview.py              Adaptive interview planning
retrieval.py              Lexical and optional neural ranking
memory_assistant.py       Passage grounding and validated local LLM selection
memory_graph.py           Evidence graph and timeline candidates
biography.py              Confirmed fact chapters and source citations
video_index.py            Bounded OpenCV scene indexing
media_intelligence.py     Optional PDF, OCR and speech adapters
static/                   Functional workspace
original-ui/              React marketing source
marketing/                Integrated prebuilt marketing assets
tests/                    Regression, integration and trust-boundary tests
scripts/                  Demonstration, retrieval evaluation, browser smoke
docs/                    Architecture, evidence and limitations
.github/workflows/        Verification configuration
```

## Responsible AI and scope

Original memories remain original. Extracted facts are candidates until reviewed. A rejected fact does not erase the underlying memory; conflicting accounts can still be visible as original evidence. The biography uses only confirmed facts without unresolved contradictions, but the original evidence may still include conflicting accounts. The companion does not impersonate a person or generate synthetic speech. Approved non-letter memories and approved media become visible if their StoryThread is made public. Do not use real sensitive family information in this local prototype.

Unverified or future work: live transformer and speech inference, semantic visual scene understanding beyond OCR and scene-change detection, live local LLM evaluation, real PostgreSQL/pgvector execution and production object storage, rate limiting, production security review, complete browser execution, clean React rebuild, remote CI and Docker execution. Payments, physical ordering and public hosting are intentionally outside this portfolio release. See [architecture and threat model](ARCHITECTURE.md) and [verification](VERIFICATION.md).

### v0.10 release verification

61 local tests passed, including four cross-encoder contract tests using fixtures. The optional `neural-rerank` retrieval mode uses a local bi-encoder followed by a cross-encoder on a bounded candidate pool. Set `HEARTSTRINGS_RETRIEVAL_MODE=neural-rerank`, `HEARTSTRINGS_EMBEDDING_MODEL` and `HEARTSTRINGS_RERANK_MODEL` to local directories. Cross-encoder scores are ranking scores, not answer probabilities. No automatic weight download occurs in requests.

The manual **Optional live AI acceptance** workflow provisions public model weights and runs strict inference probes against fictional data. The normal CI workflow now includes a browser smoke job. Both workflows are configured, not executed here. Public model revisions in the manual workflow are not pinned; record resolved revisions before publishing reproducibility claims.

The local environment could not resolve PyPI or Hugging Face, and Chromium blocked loopback navigation. No real neural/Whisper/LLM inference, Docker build or remote CI success is claimed. At v0.10 PostgreSQL/pgvector were not implemented; see the v0.11 section for the new optional backend. Independent evaluation remains outstanding. See [verification](VERIFICATION.md).

## v0.11: PostgreSQL and persistent vector storage (optional)

SQLite remains the default and all previous workflows remain available without external services. The PostgreSQL adapter uses parameterized queries, portable upserts and explicit locking for multi-statement writes. The optional pgvector store persists approved passage embeddings scoped by archive, passage ID, content hash and explicit model revision. It performs exact cosine scoring only for the authorized corpus; it does not implement ANN search. Query vectors and raw passage text are not stored in the vector table.

Use a **new disposable** PostgreSQL 16 database with pgvector installed. The database administrator must provision `CREATE EXTENSION IF NOT EXISTS vector;`. The application initializes its tables on startup. Existing SQLite data is not automatically migrated; see the explicit offline migration utility in v0.12 below.

```bash
pip install -r requirements-postgres.txt -r requirements-neural.txt
export HEARTSTRINGS_DATABASE_URL='postgresql://USER:PASSWORD@127.0.0.1:5432/heartstrings_test'
export HEARTSTRINGS_PERSIST_VECTORS=1
export HEARTSTRINGS_EMBEDDING_MODEL=/absolute/path/to/local/model
export HEARTSTRINGS_EMBEDDING_REVISION=your-model-revision
export HEARTSTRINGS_RETRIEVAL_MODE=hybrid-neural
uvicorn app:app
```

Change the revision whenever the embedding weights change. Persisted embeddings are sensitive derived data; protect the database and backups accordingly. Do not expose the database publicly. Older cached versions are not automatically pruned; production retention/deletion tooling is future work.

The `postgres-and-vector` CI job provisions a fresh pgvector service, runs the full suite against PostgreSQL and exercises real vector storage and cosine scoring with deterministic test embeddings. It does not establish real transformer inference. The live-model workflow is separate. Run the tests only against a disposable database; they create fictional records. The default Dockerfile remains SQLite-only; v0.12 adds a PostgreSQL-enabled build argument and Compose configuration.

**Verification:** 67 local tests passed, one pgvector integration test skipped because the service was unavailable. The new database adapter and vector integration are not yet validated against a running PostgreSQL instance. Browser navigation remains blocked by administrator policy, and live transformer, speech and Ollama services are unavailable. No public deployment or GitHub push has occurred.

## v0.12: Portable archive migration and release acceptance

71 local tests passed; two real-database tests skipped. The [actual HTTP acceptance](http-acceptance.json) passed against a disposable running SQLite-backed Uvicorn server, in addition to the existing API demo. `/ready` verifies database access and the vector table when enabled; `/health` remains a liveness probe.

### PostgreSQL + pgvector via Docker Compose

On a Docker-capable machine, run:

```bash
docker compose up --build --wait
python scripts/http_acceptance.py  # requires httpx; creates fictional records only
```

Open http://127.0.0.1:8000. This starts the application and a private pgvector database with disposable local credentials. No pretrained models are provisioned by Compose. Neural inference requires separate optional model configuration. `docker compose down` stops the services; adding `-v` destroys the demonstration volumes. Never use this disposable configuration with real family data. The new Compose CI job is configured but has not been executed locally.

### Offline migration from a v0.11 SQLite archive

Stop every application writer and back up the entire original data directory first. Keep that directory and its original media files in place. Initialize an empty PostgreSQL target using the v0.12 application, then stop it before migration. Do not use a production or nonempty target. Set `HEARTSTRINGS_DATABASE_URL` to that target and install `requirements-postgres.txt`.

```bash
python scripts/migrate_sqlite.py --data /absolute/path/to/data
python scripts/migrate_sqlite.py --data /absolute/path/to/data --apply
```

The default is dry-run. The apply step verifies source integrity, references, original media hashes, an empty destination, and copied values within one transaction. User records, password hashes, stories, contributions, private letters, media metadata, interviews and reviewed facts are preserved. Sessions and invitations are intentionally invalidated; sign in again and reissue invitations. Vectors are rebuilt on demand. Original uploads stay in the existing directory; this is not a cloud-media transfer tool. Preserve the source backup for rollback. The migration contract passed on SQLite; real PostgreSQL migration awaits the optional integration test.

The [release holdout](release-holdout.json) adds a new fixed fictional archive (12 positive and eight near-neighbor negative questions across four rankers and the assistant), without post-evaluation tuning. Results are not external validation and expose remaining answerability weaknesses. The live model workflow now records resolved public model revisions. See [v0.12 verification](V012-VERIFICATION.md) for exactly what did and did not execute.

## v0.13: Relation-specific evidence validation

The memory assistant now checks additional factual relations, including birthplace, migration year, object-specific brand, graduation institution, names, ownership and family size. Unsupported questions in these categories abstain instead of returning merely related passages. Unrecognized question types remain candidate retrieval, not verified factual answers. The gate is deterministic and does not establish neural entailment, identity resolution or negation understanding.

Run `python scripts/evaluate_release_holdout.py` and `python scripts/evaluate_relation_gate.py` to reproduce the results. The unchanged v0.12 fixture has the same SHA-256 fingerprint; assistant top-1 accuracy remains 10/12 and negative abstention improves from 4/8 to 8/8. This fixture was previously inspected and is now a development regression set, not an independent holdout. A separate developer-authored relation challenge is reported in `docs/relation-gate-v013.json`; it checks the gate itself rather than retrieval. No general accuracy guarantee follows from either small synthetic set.

85 local tests passed, two external database tests skipped. The API demo passed. See `docs/V013-VERIFICATION.md` for release scope and outstanding external verification.
