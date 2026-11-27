# HeartStrings AI

**Evidence-grounded multimodal memory intelligence for digital legacy and family storytelling.**

`v0.18.0` · Python / FastAPI · React · SQLite / optional PostgreSQL + pgvector

HeartStrings turns a family's contributed memories into a collaborative, searchable StoryThread. An adaptive interview engine captures personal history, a review pipeline extracts candidate facts, and a memory assistant retrieves exact source passages rather than inventing personal experiences. QR identifiers connect digital archives to physical keepsakes.

This is a **local-first engineering portfolio**, not a live memorial service. Demonstrations use fictional data only. The application does not impersonate deceased people or clone their voices.

The original React landing page, logo, animations and StoryThread preview remain byte-for-byte unchanged. The connected workspace adds private interview history, progress, evidence-linked reflection prompts and bounded conversational follow-ups. See [v0.18 verification](docs/V018-VERIFICATION.md).

## Recruiter-facing verification

- **141 local automated tests passed** (2 external database tests skipped); **10/10 real HTTP acceptance checks passed**.
- Fresh frozen synthetic evaluation across four fictional archives: **28/32 top-1 retrieval (87.5%)**, **22/32 correct abstention (68.75%)**. All emitted passages had exact source offsets. This larger evaluation reveals remaining unsupported-answer errors.
- Live pretrained models, real browser capture, PostgreSQL/pgvector and GitHub Actions require successful external runs. Seven live-model probes were unsuccessful locally; no successful browser screenshots or recording are claimed.
- [Final staging guide](docs/FINAL-STAGING.md) · [64-case evaluation](docs/portfolio-evaluation.json) · [Reviewer protocol](evaluations/README.md).

## Quick start

Python 3.11–3.13 is the intended range; this release was tested on Python 3.13.5.

```bash
python3 -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\Activate.ps1
pip install -r requirements.txt
python -m uvicorn app:app --host 127.0.0.1 --port 8000
```

- [Branded homepage](http://127.0.0.1:8000/) — original React design and StoryThread preview.
- [Workspace](http://127.0.0.1:8000/workspace) — create a fictional account and archive.
- [OpenAPI documentation](http://127.0.0.1:8000/docs) — interactive API explorer.

### Reproduce the engineering demonstration

```bash
python scripts/demo.py
```

The demonstration executes real API routes on a disposable database: registration, adaptive interviews, family invitations, moderation, factual review, knowledge graph, source-grounded search, private-letter exclusion, QR, export and publication. No credentials or model downloads are needed in default mode. See [recorded demonstration](docs/demo-v017.json).

For a manual demo, create a private StoryThread, enter `1942`, `Mysuru`, `Physics teacher`, and `Violin restoration` when prompted by StoryGuide, review the facts, and ask about the remembered profession. The workspace preserves the original answers and displays source-linked evidence. Invite another fictional account, moderate a contribution, then export the archive or inspect its QR code.

## Architecture

```mermaid
flowchart LR
    UI[React homepage + workspace] --> API[FastAPI + access checks]
    API --> DB[(SQLite / PostgreSQL)]
    API --> Media[Original media vault]
    Media --> Extract[PDF / OCR / scene indexing / optional ASR]
    Extract --> Review[Human review]
    Review --> DB
    DB --> Guide[Persistent adaptive interviews]
    DB --> Facts[Fact extraction + conflict review]
    Facts --> Graph[Evidence-linked graph + biography]
    DB --> Corpus[Approved non-letter corpus]
    Corpus --> Rank[BM25 / TF-IDF / RRF]
    Neural[Optional transformer + cross-encoder] -.-> Rank
    Vectors[(Optional pgvector cache)] -.-> Rank
    Rank --> Gate[Relation and uncertainty checks]
    Gate --> Select[Optional local LLM index selection]
    Select --> Evidence[Verbatim evidence + offsets]
```

| Component | Engineering approach |
|---|---|
| StoryThread | Persistent archives, role checks, expiring invitations, moderation, QR and export |
| StoryGuide | Per-contributor interview state, revision checks, adaptive deterministic planning, contextual short answers, private recent history and grounded reflection prompts |
| Knowledge intelligence | Candidate extraction, conflict detection, explicit fact review, graph and confirmed-fact biography |
| Memory Vault | PDF text extraction, embedded scanned-page OCR, Tesseract OCR, bounded OpenCV scene indexing; optional local speech adapter |
| Retrieval | BM25, character TF-IDF, rank fusion, exact source offsets, optional neural embeddings and cross-encoder reranking |
| Memory Companion | Evidence-only answers, conservative factual gates, bounded birth-event follow-ups, optional schema-validated local LLM selection |
| Persistence | SQLite default; optional PostgreSQL and exact pgvector cosine scoring; offline archive migration |
| Security | Scrypt passwords, hashed expiring sessions/invites, membership revocation, approved corpus, private-letter isolation |

## Try the new conversational workflow

1. In StoryGuide, enter `Maybe 1948`. It preserves your words, but asks again without treating speculation as a fact. Answer with a confirmed year or skip.
2. Complete the core topics. The workspace shows recent answers, progress and a reflection prompt linked to a collected memory.
3. Add a memory such as `Mira was born in Pune in 1948.` In Memory Companion ask `When was Mira born?`, then `And where?`. The second question is resolved to `Where was Mira born?` and retrieves the archive again. Unsupported elliptical follow-ups request clarification.
4. Upload an image-only scanned PDF, extract text, approve the extracted passage and search for its contents. The evidence includes the original page and image locator.

These are bounded deterministic conversation features, not a general-purpose LLM conversational agent. The original marketing site is unchanged.

## v0.18 model-assisted features

Optional local Ollama selection personalizes approved same-topic interview prompts without changing the authoritative field. An optional extractive QA / NLI gate checks explicit birth questions, preserving exact archive quotations. Neither new model path has been verified with pretrained weights here. A new frozen fictional holdout achieved 7/8 top-1 and 8/8 abstention; [full results](docs/holdout-v018.json). The [external evaluation CLI](scripts/evaluate_external.py) accepts an independent reviewer-supplied fixture. Browser CI can capture real screenshots and a video when its smoke test succeeds. See [verification](docs/V018-VERIFICATION.md) for limitations.

## Evidence, not claims

| Check | v0.18 result |
|---|---|
| Local automated tests | **141 passed, 2 skipped** (external PostgreSQL cases) |
| Running HTTP server | 10 acceptance checks passed |
| API workflow | Passed |
| JavaScript syntax | Updated workspace JavaScript passed Node syntax check |
| Prior synthetic retrieval regression | Assistant 10/12 top-1, 8/8 negative abstention |
| Known synthetic factual challenge | 8/8 top-1, 8/8 negative abstention; all returned offsets exact |
| Real transformer, cross-encoder, QA/NLI, Whisper, Ollama | Not verified; required models/services absent |
| PostgreSQL, pgvector, Docker, remote CI | Configured, not verified locally |
| Browser workflow | Attempted; Chromium policy blocked loopback navigation |

The v0.14 challenge exposed paraphrase and wrong-subject errors; v0.15 adds bounded query expansion, explicit named-subject checks, birthday relation checks and wider candidate retrieval before filtering. The same challenge now passes 8/8 positive and 8/8 negative cases. Both benchmarks are known development regressions, not independent validation. Exact quotations are not proof of factual relevance. Subject checks are conservative heuristics, not general coreference or entailment. No production accuracy or live-model success is claimed. [Before](docs/factual-challenge-v014.json) · [After](docs/factual-challenge-v015.json) · [Regression results](docs/release-regression-v015.json) · [Full verification record](docs/V015-VERIFICATION.md).

```bash
# Install OS Tesseract and DejaVu fonts for OCR tests.
pip install -r requirements-test-media.txt -r requirements-vision.txt
python -m pytest -q --junitxml=tests.xml
python scripts/check_test_report.py tests.xml
python scripts/evaluate_factual_challenge.py
python scripts/evaluate_release_holdout.py
```

The v0.17 run preserves both known retrieval regression results ([factual challenge](docs/factual-challenge-v017.json), [release regression](docs/release-regression-v017.json)). New targeted tests cover uncertainty during fact extraction, wrong-subject relations, private interview history, follow-up resolution, empty media and real scanned-PDF OCR.

## Optional integrations

Install only the features required for your demo. The default application does not download pretrained weights at request time.

| Profile | Setup |
|---|---|
| PDF / OCR / OpenCV | `requirements-test-media.txt`, `requirements-vision.txt`, OS Tesseract |
| Embeddings and reranker | `requirements-neural.txt`; local model directories |
| Speech transcription | `requirements-media.txt`; local Faster-Whisper weights |
| Local LLM | Ollama on `127.0.0.1:11434`; explicit contributor action |
| PostgreSQL + pgvector | `requirements-postgres.txt` and a disposable database with vector extension |

See [integration configuration and migration instructions](docs/INTEGRATIONS.md). For actual inference, run `python scripts/verify_live_ai.py` after configuring models. Missing prerequisites fail the probe; fixture tests are not a substitute for inference.

### Docker and CI

```bash
docker compose up --build --wait
python scripts/http_acceptance.py
```

The Compose profile uses disposable local database credentials and binds the service to loopback. It does not provision models or all media dependencies. Use only fictional data. `docker compose down -v` deletes demo volumes.

The repository includes standard CI for API, media, frontend build, browser, container and PostgreSQL verification, plus a manually triggered live-model workflow. PostgreSQL CI explicitly fails if its required database tests are skipped. The workflows have not been executed remotely for this release. Follow [the release checklist](docs/RELEASE-CHECKLIST.md) before publishing verified integration claims.

## Repository layout

```text
app.py                  API routes and persistence
intelligence.py         Candidate fact extraction
interview.py            Stateful interview planning
retrieval.py            Lexical and optional neural retrieval
memory_assistant.py      Evidence selection and provenance
evidence_gate.py         Factual relation and uncertainty checks
memory_graph.py         Evidence-linked graph
biography.py            Confirmed fact biography
media_intelligence.py   PDF, OCR and speech adapters
video_index.py          Scene timestamp proposals
database.py             SQLite / PostgreSQL adapter
vector_store.py         Optional pgvector cache
migration.py            Archive migration contract
original-ui/            React marketing source
marketing/              Integrated prebuilt React bundle
static/                 Interactive workspace
tests/                  API, security and AI regression tests
scripts/                Demo, evaluations and release checks
docs/                   Architecture and verification evidence
.github/workflows/      CI definitions
```

## Responsible AI and limitations

Original material is untrusted evidence. The companion quotes it with source offsets, and optional LLM output can only select existing passages. Reviewed facts may still be wrong; the evidence gate is deterministic, not a general entailment model. The local service does not implement production rate limiting, malware scanning, secure cookie authentication, full consent/deletion lifecycle, cloud backups or payment processing. Approved shared memories and media become visible upon publication; private letters remain excluded. Use fictional data only.

[Architecture and threat model](docs/ARCHITECTURE.md) · [Integration guide](docs/INTEGRATIONS.md) · [Release checklist](docs/RELEASE-CHECKLIST.md) · [Development history](docs/DEVELOPMENT-HISTORY.md)
