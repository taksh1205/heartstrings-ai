<div align="center">

<img src="static/logo.png" alt="HeartStrings golden heart logo" width="96">

# HeartStrings

**A local-first AI platform for preserving family memories. An interviewer a grandparent can
simply talk to, a vault that transcribes and sees, a companion that answers only from what the
family actually said, and a memorial page where anyone holding the QR code can hear the exact
seconds a memory comes from.**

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

<sub>30-second preview (sped up) of the real session. [**▶ Full 3-minute demo**](docs/demo/heartstrings-demo.mp4): recorded in real time, no edits: first-person memories, a StoryGuide interview, **the grandmother answering out loud in her own voice**, background transcription, photos, a family conflict, an injected instruction ignored, and the public memorial page.</sub>

<img src="docs/screenshots/13-memorial-hero.jpg" alt="Public memorial page for a fictional grandmother, reached from a QR code" width="880">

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
| transcribes recordings, videos and spoken answers | transcripts are drafts or candidates until a person accepts them, with timestamps kept |
| runs on the family's machine | no memory leaves it: the LLM endpoint must be loopback; no hosted AI is used |

## What's new in v0.21

* **Grandparents can just talk.** StoryGuide asks *them* ("Where were you born?"), can read the
  question aloud, and records the answer in the browser. Whisper transcribes it locally in the
  background; the family checks the words and saves. The original recording stays linked, so every
  quote from it can **▶ play its own sentence**: "What did Meera's father do?" plays the three
  seconds where she says it.
* **"I" can be the grandparent.** Each memory now knows who narrated it. In Nani's own recording,
  "I" is Nani and "my father" is *her* father; in her grandchild's memories, "I" is the grandchild.
  Before v0.21, a recorded answer such as "I trained as a nurse" was never used for the grandmother.
* **Nothing waits on a progress spinner.** Transcription, OCR and photo understanding run as durable
  background jobs with live progress ("Transcribed 3:10 of 41:52"). They survive a restart and
  resume.
* **Fewer answers to unanswerable questions without models**: a school where someone *worked*
  does not answer where they *studied*; "Did she enjoy dancing?" is not answered by her clock
  hobby. On v4 the no-model tier's abstention rose from 12/18 to 16/18 with no answers lost.

v0.20 added first-person narration by relatives ("Nani", "Dad"), the 15-topic oral-history StoryGuide,
CLIP photo search and the public memorial page.

## Results

**Memory Companion, frozen held-out set v5** (v0.21): 79 questions over four fictional archives that mix
the grandparent's own spoken StoryGuide answers ("So, um, I was born in Alexandria…") with memories
written by relatives, plus 16 *abstention traps* that share most of their words with a real memory.
The set was committed and pushed *before* any v0.21 change, and each configuration was run once.
[Full method and every failure](docs/EVALUATION.md).

| Configuration | Overall | Answerable (top-1 source) | Unsupported → abstains | The person's own words |
|---|---:|---:|---:|---:|
| v0.20, no models | 54.4% | 18/48 | 22/27 | 0/13 |
| **v0.21, no models** (default) | **74.7%** | **32/48** | **23/27** | **10/13** |
| v0.20 neural | 67.1% | 25/48 | 25/27 | 1/13 |
| **v0.21 neural** | **86.1%** | **38/48** | **26/27** | **11/13** |
| v0.20 + local LLM judge | 69.6% | 27/48 | 25/27 | 1/13 |
| **v0.21 + local LLM judge** (Qwen3-4B, CPU) | **89.9%** | **42/48** | 25/27 | **11/13** |

What still fails is written down, not tuned away: an answer in the *next* sentence ("I was born in
Alexandria. That was in 1944"), the same event in different words ("I followed in 1968" for "When
did she move?"), and two unanswerable questions the LLM flags as *uncertain* instead of withholding.

**Held-out v4** (v0.20, 72 first-person questions written by relatives): v0.19 → v0.20 went from 36 to
47 without models and from 37 to 46 with them (48 with the local LLM).

**Held-out v3** (v0.19, still the reference for the core failure modes, 82 questions):

| Configuration | Overall | Answerable (top-1 source) | **Unsupported → abstains** | Median latency |
|---|---:|---:|---:|---:|
| v0.18 | 37.8% | 47.1% | 28.0% | 3 ms |
| Lexical, no models (default) | 81.7% | 78.4% | **92.0%** | 5 ms |
| + Neural (reranker, QA, NLI) | 81.7% | 80.4% | **92.0%** | 0.2 s |
| + Local LLM judge (Qwen3-4B, CPU) | **87.8%** | **86.3%** | **92.0%** | 4.6 s |

The questions target the ways memory assistants fail. Results for the best configuration on v3:
* **Wrong family member:** 10/10. Example: "When was Henri born?" when only Odile's birth year is recorded.
* **Prompt injection hidden in a memory:** 2/3.
* **Hedged rumours kept from being stated as fact:** 4/4.
* **Multi-turn follow-ups:** 7/7, for example "What about her mother?" and "And her husband's job?".

**Real models, verified** ([details](docs/MODELS.md)). Every model was run with pinned weights on
a 4-core CPU, and CI repeats the checks on every push:
* MiniLM embeddings
* ms-marco cross-encoder
* RoBERTa-SQuAD2 extractive QA with no-answer detection
* DeBERTa NLI
* Faster-Whisper, transcribing audio *and* the audio track of MP4 video (13.6% WER on a synthetic voice)
* Qwen3-4B (Q4_K_M, llama.cpp) for StoryGuide and the companion judge
* CLIP ViT-B/32 photo search: 14/14 natural-language queries over real photographs
* A spoken StoryGuide answer end to end through the real API: background Whisper job, the
  grandmother's own narration, and each answer pointing at its own sentence of the recording

**Engineering checks.**
* 200 tests, run on SQLite and again on real PostgreSQL 16 + pgvector with zero skipped
* Chromium end-to-end journey and a 2-minute recorded walkthrough with zero page errors
* Docker Compose (app + PostgreSQL) passing 11/11 HTTP acceptance checks, including the memorial page, and the data survives a restart
* Memorial page on a phone without horizontal overflow
* CI on GitHub runs all of it, including the real models

## See it run

All screenshots come from the recorded session ([`scripts/record_demo.py`](scripts/record_demo.py)) against the running app, with the neural tier and local LLM enabled.

| StoryGuide: Nani answers out loud; the transcript is a draft to check | Her answer, quoted from her own voice: ▶ plays 0.00–3.00 s |
|---|---|
| ![StoryGuide recording a spoken answer from the grandmother herself](docs/screenshots/17-spoken-answer.png) | ![Memory Companion answering from the grandmother's recording](docs/screenshots/18-her-own-voice.png) |
| **Memory Companion: "Nani" understood, quoted, with ▶ Hear it** | **Photo search: "Show me photos from the beach"** |
| ![Memory Companion answering a first-person question with quotations](docs/screenshots/09-memory-companion.png) | ![Photo search returning matching photos](docs/screenshots/15-photo-search.png) |
| **StoryGuide: an oral-history interview across 15 topics** | **Fact review: conflicting accounts flagged for the family** |
| ![StoryGuide extracting facts from a free-text answer](docs/screenshots/05-storyguide.png) | ![Fact review table with a conflict](docs/screenshots/07-fact-review-conflict.png) |
| **Memorial page: life story from confirmed facts, voices, tributes** | **Memory Vault: background transcription, photos understood** |
| ![Memorial page story section](docs/screenshots/14-memorial-story.png) | ![Memory Vault with transcript candidates and photo tags](docs/screenshots/06-memory-vault.png) |
| **Memory graph with timeline** | **On a phone, from the QR code** |
| ![Memory graph](docs/screenshots/08-memory-graph.png) | <img src="docs/screenshots/12-mobile-memorial.png" alt="Memorial page on a phone" width="300"> |

More: [full memorial page](docs/screenshots/16-memorial-full.png) · [QR code](docs/screenshots/10-qr-memorial.png) ·
[StoryThread preview on the original site](docs/screenshots/02-storythread-preview.png) ·
[dashboard](docs/screenshots/03-dashboard.png) · [memories](docs/screenshots/04-storythread.png) ·
[mobile homepage](docs/screenshots/11-mobile-homepage.jpg)

## What it does

| Feature | What happens |
|---|---|
| **StoryThread** | A private archive for one person: memories, tributes, letters, media. Invite family with single-use links, approve their contributions, publish when ready, export everything as a ZIP |
| **StoryGuide** | A persistent per-contributor oral-history interview over 15 topics. A relative can answer, or the person themself, typed or **spoken** (recorded in the browser, transcribed locally, checked before saving). It covers the essentials first, reads answers into verbatim facts (local LLM + rules), asks one grounded follow-up, and turns contradictions into the next question |
| **Narrator awareness** | Each memory knows who narrated it: a relative (the StoryThread's relationship, e.g. "Grandmother") or the person themself. "Nani", "Dad", "my mother" and "I" are resolved through kinship, so first-person memories are linked to the right person |
| **Memory Vault** | Photos, PDFs, scans, recordings and videos. Text and speech are extracted locally (Tesseract, Faster-Whisper, OpenCV scene cuts) in **background jobs with progress**, as candidates with page or timestamp locators. Photos get CLIP embeddings, suggested scene tags and EXIF dates |
| **Fact review** | Candidate facts with their source sentence highlighted; conflicts are flagged and family members confirm or reject |
| **Memory graph and biography** | An evidence-linked graph and timeline; a biography in life-story sections built only from confirmed, non-conflicting facts, each with citations |
| **Memory Companion** | Multi-turn questions answered with quotations, exact offsets and a status: answered, uncertain, conflict or not in the archive. Photo requests return photos; quotes from recordings play the exact seconds |
| **Memorial page** | `/memorial/{id}`, where the QR code leads: biography, gallery, voices with transcripts (their recorded StoryGuide answers marked *their own voice*), timeline, tributes, and "Ask about them" (no LLM on the public path). Private stories still require sign-in |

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

* **Who is speaking?** Each memory has a narrator. A relative's memory takes the StoryThread's
  relationship: for a grandmother's thread, "my grandfather" is her husband, "my mother" is her
  daughter, and "Nani taught me" is about her, not the grandchild writing. In her own recorded
  answer, "I" is her and "he" is somebody else.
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
       HEARTSTRINGS_WHISPER_MODEL=Systran/faster-whisper-base.en \
       HEARTSTRINGS_CLIP_MODEL=sentence-transformers/clip-ViT-B-32
# Optional local LLM: llama.cpp's llama-server on 127.0.0.1:8080
export HEARTSTRINGS_LOCAL_LLM_MODEL=qwen3-4b-instruct-2507 HEARTSTRINGS_LLM_API=openai
```

All options: [INTEGRATIONS.md](docs/INTEGRATIONS.md).

## Testing

```bash
pip install -r requirements-test-media.txt -r requirements-vision.txt   # + tesseract-ocr, ffmpeg
python -m pytest -q                                   # 198 passed, 2 PostgreSQL-only tests skipped
HEARTSTRINGS_DATABASE_URL=postgresql://... HEARTSTRINGS_PERSIST_VECTORS=1 python -m pytest -q   # all 200
python scripts/evaluate_suite.py --suite heldout-v5   # frozen evaluation
python scripts/verify_models.py                       # real-model checks (needs the model variables)
python scripts/demo.py                                # API walkthrough on a disposable database
python scripts/browser_smoke.py                       # Chromium, against a running server
```

CI ([`test.yml`](.github/workflows/test.yml)) runs six jobs on every push:
1. tests and frozen evaluations, with regression guards
2. real pretrained models, including CLIP photo search and a spoken answer end to end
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
| `GET/POST /api/stories/{id}/interview`, `PUT /interview/speaker`, `POST /interview/voice` | StoryGuide (revisioned): who is answering, spoken answers |
| `GET /api/stories/{id}/jobs`, `/jobs/{job}` | Background job status and progress |
| `GET /api/stories/{id}/intelligence`, `POST /intelligence/review` | Fact extraction and review |
| `GET /api/stories/{id}/graph`, `/biography` | Graph, timeline, cited biography |
| `POST /api/stories/{id}/media`, `/media/{m}/extract` (202 + job), `/media/{m}/candidates/{c}/accept`, `GET /media/{m}/scenes` | Memory Vault |
| `POST /api/stories/{id}/ask` (public-safe, no LLM), `/companion` (members, multi-turn) | Memory Companion |
| `GET /memorial/{id}`, `GET /api/stories/{id}/memorial` | Public memorial page and its data |
| `GET /api/stories/{id}/qr`, `/export`, `POST /publish` | QR code (to the memorial page), ZIP export, publication |

## Repository layout

```
app.py                FastAPI routes, access control, persistence
grounding.py          Question analysis, kinship, topics, hedge/conflict/injection detection
memory_assistant.py   Memory Companion (lexical / neural / LLM tiers)
neural_evidence.py    Cross-encoder, extractive QA, NLI (local files only)
local_models.py       Loopback-only JSON-schema LLM client (llama.cpp or Ollama)
narration.py          Narrator model: kinship composition, forms of address, coreference for models
conversation.py       Multi-turn follow-up resolution
interview.py          StoryGuide planning and answer understanding
intelligence.py       15 life-story topics, fact extraction and conflicts
photos.py             CLIP photo search, scene suggestions, EXIF dates
jobs.py               Durable background jobs (transcription, OCR, photos) with progress and recovery
retrieval.py, vector_store.py        BM25 / TF-IDF / dense retrieval, pgvector cache
media_intelligence.py, video_index.py  OCR, Faster-Whisper, scene detection
original-ui/, marketing/   The original React website (source and served build)
static/               Family workspace and public memorial page (HTML, JS, CSS)
evaluations/          Frozen fictional archives: v0.18, dev, held-out v2, v3, v4 and v5
scripts/              Evaluation, calibration, model verification, demo, migration
tests/                200 tests (API, security, AI behaviour, PostgreSQL, media)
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
  inspectable and testable, and they fixed the largest failure class. v0.20 extended them to
  first-person narration rather than handing attribution to a model.
* **A transcript is a draft, the recording is the source.** Speech recognition makes mistakes (it heard
  "Gdansk" as "Kavanskin"), so the speaker checks the words before saving. The recording is kept
  unchanged, and a corrected transcript links to the whole clip instead of pretending to exact timings.
* **Models see resolved text, people see original text.** Coreference resolution helps the
  reranker and QA model, but rewriting a grandmother's words for display would break the promise
  of verbatim quotes, so the resolved copy never leaves the model boundary.
* **A new held-out set for every release.** When a held-out set exposes failures, it becomes
  development data, and a new set is frozen and pushed before the next change.

## Limitations

* Evaluation archives are small, fictional and written by the developer. 72–82 held-out questions
  give wide confidence intervals. The results show which failure modes are handled, not accuracy
  on real family archives.
* In the lexical tier, narrator awareness lowered abstention on v4 (16 → 12 of 18). Some unnamed
  relatives and some phrasings of injected instructions are still missed
  (see [every failure](docs/EVALUATION.md)).
* English only, and kinship titles cover common English and South Asian forms (Nani, Dadi, Ammi…).
  Speech recognition was verified on a synthetic voice, not on elderly or accented speakers, and
  it makes mistakes; that is why transcripts need approval.
* Photo search understands scenes and objects, not who is in a photo: there is deliberately no
  face recognition.
* Background jobs run in the API process (one worker by default). A multi-server deployment would
  need a separate worker and queue.
* Spoken answers were tested with a synthetic voice; real elderly and accented voices, and languages
  other than English, have not been measured.
* An answer that spans two sentences ("I was born in Alexandria. That was in 1944") is not linked.
* Not production-ready: rate limiting is in-process only, and there is no malware scanning,
  encrypted storage, backups, or consent and deletion lifecycle. Single process; no payment or
  deployment work.
* The local LLM's own server logging is outside HeartStrings' control.

## Docs

[Architecture](docs/ARCHITECTURE.md) · [Evaluation](docs/EVALUATION.md) · [Models](docs/MODELS.md) ·
[Security and privacy](docs/SECURITY.md) · [Configuration](docs/INTEGRATIONS.md) ·
[Release audit](docs/RELEASE-AUDIT.md) · [Development history](docs/archive/DEVELOPMENT-HISTORY.md)

---

© Taksh Pathak. HeartStrings is my own project; no open-source license has been granted.
Homepage photographs are from Unsplash, under the Unsplash License.
