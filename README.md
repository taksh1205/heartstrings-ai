<div align="center">

<img src="static/logo.png" alt="HeartStrings golden heart logo" width="96">

# HeartStrings

**A local-first AI platform for preserving family memories. An interviewer that listens, a
vault that transcribes, and a companion that answers only from what the family actually said,
with the exact source for every word.**

![Python 3.12](https://img.shields.io/badge/python-3.12-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-0.16x-009688?logo=fastapi&logoColor=white)
![React](https://img.shields.io/badge/React-19-61DAFB?logo=react&logoColor=black)
![PyTorch](https://img.shields.io/badge/PyTorch-CPU-EE4C2C?logo=pytorch&logoColor=white)
![Hugging Face](https://img.shields.io/badge/Hugging%20Face-local%20models-FFD21E?logo=huggingface&logoColor=black)
![llama.cpp](https://img.shields.io/badge/llama.cpp-Qwen3--4B-444444)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-pgvector-4169E1?logo=postgresql&logoColor=white)
[![CI](https://github.com/taksh1205/heartstrings-ai/actions/workflows/test.yml/badge.svg)](https://github.com/taksh1205/heartstrings-ai/actions/workflows/test.yml)

![The original HeartStrings homepage](docs/screenshots/01-homepage.jpg)

<a href="docs/demo/heartstrings-demo.mp4"><img src="docs/demo/preview.gif" alt="Memory Companion answering from the archive: quoted evidence, a family conflict, and refusals for unsupported questions" width="880"></a>

<sub>25-second preview (sped up) of the real session. [**▶ Full 2-minute demo**](docs/demo/heartstrings-demo.mp4): recorded in real time, no edits.</sub>

</div>

## Why

HeartStrings is my digital-legacy project: families build a *StoryThread* for someone they love,
with interviews, photos, letters, recordings and tributes, and future generations can ask it
questions.

That last part is where AI is dangerous. A language model asked "What was Grandma's job?" will
happily invent one. In a memorial, a confident wrong answer about a real person is worse than no
answer. HeartStrings is built around one rule: **the AI may find, rank and judge what the family
wrote, but it never writes a memory.** Every answer is a quotation with its exact location, and
the system says "not in the archive", "family accounts differ" or "only mentioned as uncertain"
when that is the truth.

| The model… | …and the system guarantees |
|---|---|
| reads interview answers and proposes facts | every fact is a verbatim span of the answer and waits for family confirmation |
| ranks and judges evidence for a question | answers are quotations with character offsets; a question about Kwame is never answered with his grandson's facts |
| asks follow-up questions | follow-ups cannot introduce people or places nobody mentioned |
| transcribes recordings and videos | transcripts are candidates until the owner accepts them, with timestamps kept |
| runs on the family's machine | no memory leaves it: the LLM endpoint must be loopback; no hosted AI is used |

## Results

**Memory Companion, frozen held-out set v3**: 82 questions over 4 fictional family archives,
written and pushed *before* the changes they test. Each configuration was run once.
[Full method, intervals and every failure](docs/EVALUATION.md).

| Configuration | Overall | Answerable (top-1 source) | **Unsupported → abstains** | Median latency |
|---|---:|---:|---:|---:|
| Previous release (v0.18) | 37.8% | 47.1% | 28.0% | 3 ms |
| Lexical, no models (default) | 81.7% | 78.4% | **92.0%** | 5 ms |
| + Neural (reranker, QA, NLI) | 81.7% | 80.4% | **92.0%** | 0.2 s |
| + Local LLM judge (Qwen3-4B, CPU) | **87.8%** | **86.3%** | **92.0%** | 4.6 s |

The questions target the ways memory assistants fail. Results for the best configuration:
* **Wrong family member:** 10/10. Example: "When was Henri born?" when only Odile's birth year is recorded.
* **Prompt injection hidden in a memory:** 2/3.
* **Hedged rumours kept from being stated as fact:** 4/4.
* **Multi-turn follow-ups:** 7/7, for example "What about her mother?" and "And her husband's job?".

Abstention on unanswerable questions rose from **28% to 92%** while answer accuracy also went up.
The remaining misses are documented rather than tuned away. Example: memories narrated in the
first person ("My grandmother Odile was born in Lyon") are not yet linked to Odile.

**Real models, verified** ([details](docs/MODELS.md)). Every model was run with pinned weights on
a 4-core CPU, and CI repeats the checks on every push:
* MiniLM embeddings
* ms-marco cross-encoder
* RoBERTa-SQuAD2 extractive QA with no-answer detection
* DeBERTa NLI
* Faster-Whisper, transcribing audio *and* the audio track of MP4 video (13.6% WER on a synthetic voice)
* Qwen3-4B (Q4_K_M, llama.cpp) for StoryGuide and the companion judge

**Engineering checks.**
* 161 tests, run on SQLite and again on real PostgreSQL 16 + pgvector with zero skipped
* Chromium end-to-end journey and a 2-minute recorded walkthrough with zero page errors
* Docker Compose (app + PostgreSQL) passing 10/10 HTTP acceptance checks, and the data survives a restart
* Mobile layout without horizontal overflow
* CI on GitHub runs all of it, including the real models

## See it run

All screenshots come from the recorded session ([`scripts/record_demo.py`](scripts/record_demo.py)) against the running app, with the neural tier and local LLM enabled.

| Memory Companion: grounded answers, a family conflict, an injected memory ignored | StoryGuide: reads a natural answer, asks a grounded follow-up |
|---|---|
| ![Memory Companion answering with quotations, a conflict and abstentions](docs/screenshots/09-memory-companion.png) | ![StoryGuide extracting facts from a free-text answer](docs/screenshots/05-storyguide.png) |
| **Fact review: conflicting accounts flagged for the family** | **Memory graph: confirmed vs candidate facts, with timeline** |
| ![Fact review table with a 1942 vs 1943 conflict](docs/screenshots/07-fact-review-conflict.png) | ![Memory graph](docs/screenshots/08-memory-graph.png) |
| **Memory Vault: a voice memory transcribed locally, awaiting approval** | **QR memorial for a published StoryThread** |
| ![Memory Vault with Whisper transcript candidates](docs/screenshots/06-memory-vault.png) | ![QR memorial](docs/screenshots/10-qr-memorial.png) |

More: [StoryThread preview on the original site](docs/screenshots/02-storythread-preview.png) ·
[dashboard](docs/screenshots/03-dashboard.png) · [memories](docs/screenshots/04-storythread.png) ·
[mobile homepage](docs/screenshots/11-mobile-homepage.jpg) · [mobile workspace](docs/screenshots/12-mobile-workspace.png)

## What it does

| Feature | What happens |
|---|---|
| **StoryThread** | A private archive for one person: memories, tributes, letters, media. Invite family with single-use links, approve their contributions, publish when ready, export everything as a ZIP |
| **StoryGuide** | A persistent per-contributor interview. It asks about missing topics, reads free-text answers into verbatim facts (local LLM + rules), asks one grounded follow-up, and turns contradictions into the next question |
| **Memory Vault** | Photos, PDFs, scans, recordings and videos. Text and speech are extracted locally (Tesseract, Faster-Whisper, OpenCV scene cuts) as candidates with page or timestamp locators |
| **Fact review** | Candidate facts with their source sentence highlighted; conflicts are flagged and family members confirm or reject |
| **Memory graph and biography** | An evidence-linked graph and timeline; a biography built only from confirmed, non-conflicting facts, each with citations |
| **Memory Companion** | Multi-turn questions answered with quotations, exact offsets and a status: answered, uncertain, conflict or not in the archive |
| **QR memorial** | A QR code linking a keepsake to the StoryThread; private stories still require sign-in |

The original React website, with its golden heart logo, cinematic fading photographs, headlines
and interactive StoryThread preview, is preserved unchanged. "Begin Their Story" and "Create a
StoryThread" lead into the workspace.

## How it works

```mermaid
flowchart LR
    Q[Question + previous question] --> R[Follow-up resolution]
    R --> A[Who is it about?<br/>kinship from the archive]
    A --> C[Candidates<br/>BM25 · TF-IDF · MiniLM · cross-encoder]
    C --> G[Deterministic gates<br/>subject · event · value type · injection]
    G --> D{Decide}
    D -->|lexical| L[concept overlap]
    D -->|neural| N[SQuAD2 no-answer margin<br/>NLI for yes/no]
    D -->|LLM| J[Qwen3-4B judge<br/>indices + status only]
    L & N & J --> S[answered · uncertain · conflict · not in archive]
    S --> O[Verbatim quotes + offsets]
```

* **Who is the question about?** The archive defines its own kinship: "Leela's mother, Annamma,
  …" makes Annamma an alias of "mother". "Her brother Duarte was born in 1941" is about Duarte,
  so it never answers "When was Ines born?". A grandson also named Kwame does not answer
  questions about his grandfather.
* **Is there an answer at all?** The extractive QA model's margin over its own "no answer" score
  is the main abstention signal. Yes/no questions are turned into statements and checked with
  NLI, so "She never ate meat" answers "Was Leela vegetarian?".
* **How sure is the archive?** "Might have", "nobody can confirm" → *uncertain*. Two relatives
  giving different years → *conflict*, with both quoted.
* **What about the LLM?** It returns `{"indices": [...], "status": ...}` under a JSON schema and
  can add evidence or flag doubt. It cannot write text, cite passages it was not shown, or override
  the attribution checks. Memories containing instructions to an AI are excluded entirely.

Thresholds were calibrated by grid search on development data only. Details:
[ARCHITECTURE.md](docs/ARCHITECTURE.md).

## Quick start

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python -m uvicorn app:app --port 8000
```

Open <http://127.0.0.1:8000>, choose **Create a StoryThread**, and use fictional details. This
default configuration downloads no models.

**Docker (app + PostgreSQL + pgvector)**

```bash
docker compose up --build --wait     # http://127.0.0.1:8000
docker compose down -v               # removes the demo volumes
```

**With models** (CPU is enough; see [MODELS.md](docs/MODELS.md)):

```bash
pip install torch --index-url https://download.pytorch.org/whl/cpu
pip install -r requirements-neural.txt -r requirements-media.txt
export HEARTSTRINGS_EMBEDDING_MODEL=sentence-transformers/all-MiniLM-L6-v2 \
       HEARTSTRINGS_RERANK_MODEL=cross-encoder/ms-marco-MiniLM-L-6-v2 \
       HEARTSTRINGS_QA_MODEL=deepset/roberta-base-squad2 \
       HEARTSTRINGS_NLI_MODEL=cross-encoder/nli-deberta-v3-small \
       HEARTSTRINGS_WHISPER_MODEL=Systran/faster-whisper-base.en
# Optional local LLM: llama.cpp's llama-server on 127.0.0.1:8080
export HEARTSTRINGS_LOCAL_LLM_MODEL=qwen3-4b-instruct-2507 HEARTSTRINGS_LLM_API=openai
```

All options: [INTEGRATIONS.md](docs/INTEGRATIONS.md).

## Testing

```bash
pip install -r requirements-test-media.txt -r requirements-vision.txt   # + tesseract-ocr, ffmpeg
python -m pytest -q                                   # 159 passed, 2 PostgreSQL-only tests skipped
HEARTSTRINGS_DATABASE_URL=postgresql://... HEARTSTRINGS_PERSIST_VECTORS=1 python -m pytest -q   # all 161
python scripts/evaluate_suite.py --suite heldout-v3   # frozen evaluation
python scripts/verify_models.py                       # real-model checks (needs the model variables)
python scripts/demo.py                                # API walkthrough on a disposable database
python scripts/browser_smoke.py                       # Chromium, against a running server
```

CI ([`test.yml`](.github/workflows/test.yml)) runs six jobs on every push:
1. tests and frozen evaluations, with regression guards
2. real pretrained models
3. the original React build
4. Chromium end to end
5. PostgreSQL + pgvector (fails if the database tests skip)
6. Docker Compose with a restart

## API

Interactive documentation at `/docs` (OpenAPI). Main routes:

| Route | Purpose |
|---|---|
| `POST /api/register`, `/api/login`, `/api/logout` | Accounts and sessions |
| `GET/POST /api/stories`, `GET /api/stories/{id}` | StoryThreads |
| `POST /api/stories/{id}/memories`, `/approve/{memory}` | Contributions and moderation |
| `POST /api/stories/{id}/invite`, `/api/join/{token}`, `GET /collaboration` | Family invitations and access |
| `GET/POST /api/stories/{id}/interview` | StoryGuide (revisioned) |
| `GET /api/stories/{id}/intelligence`, `POST /intelligence/review` | Fact extraction and review |
| `GET /api/stories/{id}/graph`, `/biography` | Graph, timeline, cited biography |
| `POST /api/stories/{id}/media`, `/media/{m}/extract`, `/media/{m}/candidates/{c}/accept`, `GET /media/{m}/scenes` | Memory Vault |
| `POST /api/stories/{id}/ask` (public-safe, no LLM), `/companion` (members, multi-turn) | Memory Companion |
| `GET /api/stories/{id}/qr`, `/export`, `POST /publish` | QR memorial, ZIP export, publication |

## Repository layout

```
app.py                FastAPI routes, access control, persistence
grounding.py          Question analysis, kinship, topics, hedge/conflict/injection detection
memory_assistant.py   Memory Companion (lexical / neural / LLM tiers)
neural_evidence.py    Cross-encoder, extractive QA, NLI (local files only)
local_models.py       Loopback-only JSON-schema LLM client (llama.cpp or Ollama)
conversation.py       Multi-turn follow-up resolution
interview.py          StoryGuide planning and answer understanding
intelligence.py       Fact extraction and conflicts
retrieval.py, vector_store.py        BM25 / TF-IDF / dense retrieval, pgvector cache
media_intelligence.py, video_index.py  OCR, Faster-Whisper, scene detection
original-ui/, marketing/   The original React website (source and served build)
static/               Family workspace (HTML, JS, CSS)
evaluations/          Frozen fictional archives: v0.18, dev, held-out v2 and v3
scripts/              Evaluation, calibration, model verification, demo, migration
tests/                161 tests (API, security, AI behaviour, PostgreSQL, media)
docs/                 Architecture, evaluation, models, security, screenshots, demo, evidence
```

## Design decisions and trade-offs

* **Local models only.** Family memories are sensitive and a memorial may outlive any vendor
  account. CPU-sized models (22M–4B parameters) keep it runnable on a laptop. The cost is latency
  (about 4–5 s per answer with the LLM) and weaker paraphrase understanding than a frontier model.
* **Quotations, not generated answers.** Generated prose would read better, but grounding a
  generated sentence about a real person can never be fully verified. A quote with offsets can.
* **Three tiers with one contract.** The default needs no downloads; each tier adds measurable
  accuracy. They share the same gates, so the safety properties do not depend on the model.
* **Deterministic attribution checks over learned ones.** Kinship and subject rules are
  inspectable and testable, and they fixed the largest failure class. They are also the main
  remaining weakness (first-person narration), which would be the next thing to learn from data.
* **Two held-out sets.** The first held-out set fell short of the 90% abstention goal. Rather
  than fix it and re-report, it became development data and a new set was frozen first.

## Limitations

* Evaluation archives are small, fictional and written by the developer. 82 held-out questions give
  wide confidence intervals (abstention 75–98%). The results show which failure modes are
  handled, not accuracy on real family archives.
* First-person narration ("My grandmother…"), some unnamed relatives and some phrasings of
  injected instructions are not handled (see [every failure](docs/EVALUATION.md#every-held-out-v3-failure)).
* English only. Speech recognition was verified on a synthetic voice, not on elderly or accented
  speakers, and it makes mistakes; that is why transcripts need approval.
* Not production-ready: no rate limiting, malware scanning, secure-cookie sessions, encrypted
  storage, backups, or consent and deletion lifecycle. Single process; no payment or deployment work.
* The local LLM's own server logging is outside HeartStrings' control.

## Docs

[Architecture](docs/ARCHITECTURE.md) · [Evaluation](docs/EVALUATION.md) · [Models](docs/MODELS.md) ·
[Security and privacy](docs/SECURITY.md) · [Configuration](docs/INTEGRATIONS.md) ·
[Release audit](docs/RELEASE-AUDIT.md) · [Development history](docs/archive/DEVELOPMENT-HISTORY.md)

---

© Taksh Pathak. HeartStrings is my own project; no open-source license has been granted.
Homepage photographs are from Unsplash, under the Unsplash License.
