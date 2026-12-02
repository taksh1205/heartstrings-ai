# Configuration and integrations

Everything is optional except the base install. Use fictional data and disposable databases.

## Base

```bash
pip install -r requirements.txt
python -m uvicorn app:app --port 8000
```

| Variable | Purpose |
|---|---|
| `HEARTSTRINGS_DATA` | Directory for uploads and the SQLite database (default `./data`) |
| `PUBLIC_BASE_URL` | Stable base URL encoded in QR codes (they point to `/memorial/{id}`) |
| `HEARTSTRINGS_JOB_WORKERS` | Background job threads for transcription, OCR and photo understanding (default 1; the models are CPU-bound) |
| `HEARTSTRINGS_RATE_LIMIT=0` | Disable the per-IP rate limits (login 10/min, registration 5/min, ask and companion 30/min each). On by default |
| `HEARTSTRINGS_DATABASE_URL` | Use PostgreSQL instead of SQLite |
| `HEARTSTRINGS_PERSIST_VECTORS=1` | Cache embeddings in pgvector (requires PostgreSQL) |

## Memory Companion tiers

| Tier | Enable with | Adds |
|---|---|---|
| Lexical (default) | — | BM25 + character TF-IDF, deterministic grounding |
| Neural | `HEARTSTRINGS_RERANK_MODEL` and `HEARTSTRINGS_QA_MODEL` (+ `HEARTSTRINGS_NLI_MODEL`, `HEARTSTRINGS_EMBEDDING_MODEL`) | Cross-encoder ranking, extractive answers with no-answer detection, NLI for yes/no and contradictions |
| Local LLM | `HEARTSTRINGS_LOCAL_LLM_MODEL` (companion requests only) | LLM judge of evidence, status flags; StoryGuide answer reading and follow-ups |

Calibrated thresholds can be overridden for experiments: `HEARTSTRINGS_QA_MARGIN` (2.0),
`HEARTSTRINGS_CONFIDENT_RERANK` (2.0), `HEARTSTRINGS_OVERLAP_WEIGHT` (2.0),
`HEARTSTRINGS_NLI_DECISIVE` (0.6), `HEARTSTRINGS_LLM_POLICY` (`assist` or `judge`). See
[MODELS.md](MODELS.md) for exact model revisions.

If a configured model cannot load, the companion returns no factual answer and says why. It
never silently answers with a weaker configuration, except for embeddings, where it falls back
to lexical retrieval with a visible warning.

### Local LLM servers

```bash
# llama.cpp (used for the published results)
llama-server -m Qwen3-4B-Instruct-2507-Q4_K_M.gguf --alias qwen3-4b-instruct-2507 --host 127.0.0.1 --port 8080 \
  -c 8192 --parallel 1 -t 4 --seed 42
# -c 8192 matters: without it llama.cpp reserves the model's full 262k-token context (about 14 GB).
export HEARTSTRINGS_LOCAL_LLM_MODEL=qwen3-4b-instruct-2507 HEARTSTRINGS_LLM_API=openai
# HEARTSTRINGS_LLM_URL defaults to http://127.0.0.1:8080/v1 and must resolve to loopback.

# or Ollama
export HEARTSTRINGS_LOCAL_LLM_MODEL=qwen2.5:3b   # Ollama at 127.0.0.1:11434
```

## Memory Vault media

```bash
sudo apt-get install tesseract-ocr ffmpeg
pip install -r requirements-test-media.txt -r requirements-vision.txt -r requirements-media.txt
export HEARTSTRINGS_WHISPER_MODEL=Systran/faster-whisper-base.en   # or a local directory
```

Extraction runs as a **background job**: `POST /api/stories/{id}/media/{m}/extract` returns `202 Accepted`
with a job, and `GET /api/stories/{id}/jobs/{job}` reports `status`, `progress` (0–1), a message such as
"Transcribed 3:10 of 41:52", and the candidates when done. Jobs are stored in the database; jobs
interrupted by a restart resume, and give up after three interruptions. If the model a file needs is
not configured, the request fails with `503` and nothing is queued.

PDF text and scanned pages (Tesseract) are extracted. Audio and video are transcribed by Faster-Whisper:
FFmpeg decodes the audio track, so any container FFmpeg reads works. OpenCV proposes scene-change
timestamps for video. Every extracted segment is a candidate that the owner accepts or ignores.

### Spoken StoryGuide answers

With `HEARTSTRINGS_WHISPER_MODEL` set, StoryGuide shows **Record answer**. The browser records
(WebM/Opus, Ogg or MP4 audio), `POST /api/stories/{id}/interview/voice` stores the original and queues
a `voice_answer` job, and the transcript comes back as a draft to check. Saving the answer
(`POST /interview` with `voice_media`) keeps the recording linked to it. Questions can be read aloud
with the browser's built-in speech synthesis; nothing is sent to a speech service.

`PUT /api/stories/{id}/interview/speaker` with `{"speaker": "self"}` tells StoryGuide that the
remembered person is answering: questions are asked to them ("Where were you born?") and "I" in their
answers refers to them. `{"speaker": "family"}` (the default) is a relative answering about them.

### Photo search

```bash
pip install -r requirements-neural.txt   # sentence-transformers + Pillow
export HEARTSTRINGS_CLIP_MODEL=sentence-transformers/clip-ViT-B-32   # or a local directory
```

Photos uploaded while the variable is set are embedded once (about 0.1 s each on CPU). The
companion and the public `/ask` route then answer requests such as "Show me photos from the
garden" with the matching photos. `HEARTSTRINGS_PHOTO_MATCH` (default 0.24) sets the minimum
similarity. Without the variable, photos are stored and shown as before, without search or tags.

## PostgreSQL and pgvector

```bash
pip install -r requirements-postgres.txt
# in the database: CREATE EXTENSION IF NOT EXISTS vector;
export HEARTSTRINGS_DATABASE_URL=postgresql://USER:PASSWORD@127.0.0.1:5432/heartstrings
export HEARTSTRINGS_PERSIST_VECTORS=1
```

The schema is created on start-up (the app waits up to 30 s for the database). The vector cache
is keyed by archive and model revision and uses exact cosine scoring over authorised passages.

### Moving an existing SQLite archive

Stop the app, back up `data/`, start with an empty PostgreSQL database, then:

```bash
python scripts/migrate_sqlite.py --data /absolute/path/to/data           # dry run
python scripts/migrate_sqlite.py --data /absolute/path/to/data --apply
```

The migration validates integrity, references and media hashes and copies everything in one
transaction. Sessions and invitations are revoked at cutover. Tested against PostgreSQL 16 +
pgvector 0.6 (`test_real_postgres_migration`).

## Original React site

```bash
cd original-ui && npm ci && npm run build
```

The served bundle is in `marketing/` and is unchanged apart from the original "Create a
StoryThread" route to `/workspace`.

## Behind a TLS-inspecting proxy (Docker)

The Dockerfile accepts an optional BuildKit secret, `extra_ca`, for pip; it does nothing when the
secret is not supplied. Pass it with a Compose override file that you keep outside the repository.
