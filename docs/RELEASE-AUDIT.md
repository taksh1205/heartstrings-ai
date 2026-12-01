# Release audit: v0.20

**PASS** means the check was executed on this release and succeeded. Nothing is marked PASS
without a run. Evidence files are in [`evidence/`](evidence/), [`results/`](results/),
[`screenshots/`](screenshots/) and [`demo/`](demo/).

| # | Check | Verdict | Evidence |
|---:|---|---|---|
| 1 | Test suite, SQLite (Python 3.13) | **PASS**: 187 passed, 2 skipped (PostgreSQL-only) | `pytest -q`; CI job *Tests + frozen evaluation* |
| 2 | Test suite on PostgreSQL 16 + pgvector 0.6, required database tests enforced | **PASS**: 189 passed, 0 skipped | [`evidence/postgres-pgvector-tests.xml`](evidence/postgres-pgvector-tests.xml); CI job *PostgreSQL 16 + pgvector* |
| 3 | SQLite → PostgreSQL archive migration | **PASS** | `test_real_postgres_migration` in row 2 |
| 4 | Docker Compose (app + pgvector): build, health, 11 HTTP acceptance checks including the memorial page | **PASS**: 11/11 | [`evidence/compose-http-acceptance.json`](evidence/compose-http-acceptance.json) |
| 5 | Data, sessions and the public memorial page survive a container restart | **PASS** | [`evidence/compose-restart.json`](evidence/compose-restart.json) |
| 6 | Real-model inference: embeddings, cross-encoder, QA, NLI, Whisper audio + MP4, neural companion, CLIP photo search (14/14 queries), local LLM | **PASS**: 8/8 with pinned revisions | [`results/model-verification.json`](results/model-verification.json), [MODELS.md](MODELS.md) |
| 7 | Frozen held-out v4 (first-person narration), v0.19 and v0.20, run once per configuration | **Measured**: v0.20 lexical 47/72 (v0.19: 36), neural 46/72 (v0.19: 37), LLM 48/72; lexical abstention fell 16 → 12 of 18 | [`results/heldout-v4-*.json`](results/), [EVALUATION.md](EVALUATION.md) |
| 8 | Earlier frozen sets as regression guards (v0.18, v2, v3, v4 lexical; v3 and v4 neural) | **PASS**: no regression below the guard values in CI | [`.github/workflows/test.yml`](../.github/workflows/test.yml) |
| 9 | Browser journey (Chromium): homepage → account → StoryThread with relationship → first-person memories → StoryGuide (LLM) → voice + photos → fact review → graph → companion (titles, ▶ Hear it, photo search, conflict, abstention) → publish → QR → memorial page and public ask | **PASS**: 0 page errors | [`demo/capture-manifest.json`](demo/capture-manifest.json), [`demo/heartstrings-demo.mp4`](demo/heartstrings-demo.mp4) |
| 10 | Mobile layout (390 px): memorial page, the page a QR code opens on a phone | **PASS**: no horizontal overflow | `capture-manifest.json` (`mobile_horizontal_overflow: false`), [`screenshots/`](screenshots/) |
| 11 | Rate limits on login, registration, ask and companion | **PASS**: HTTP 429 after the limit | `test_rate_limit_v020` |
| 12 | Original React site builds from source; served bundle and logo unchanged | **PASS** | CI job *Original React site builds*; `test_release_v16`, `test_release_v07` |
| 13 | Secrets and personal data in the repository | **PASS**: no credentials, `.env` files, database files or real personal data; all people are fictional | Manual review; `git ls-files` |
| 14 | Hosted GitHub Actions: tests + frozen evaluations, real pretrained models with CLIP, React build, Chromium, PostgreSQL + pgvector, Docker Compose with restart | **PASS**: 6/6 jobs; on GitHub's runner all 7 CPU model checks passed (photo search included), and the neural tier reproduced 69/82 on v3 and 67/72 on v4, identical to the local runs | [CI run 46750023273](https://github.com/taksh1205/heartstrings-ai/actions/runs/46750023273), [`.github/workflows/test.yml`](../.github/workflows/test.yml) |
| 15 | Local LLM in CI | **Not run in CI**: a 2.5 GB model on hosted runners is impractical; verified locally (row 6) | — |
| 16 | Background processing of large media | **Not implemented**: extraction runs inside the request | Limitation in the README |

## Defects found and fixed during v0.20

| Defect | Found by | Fix |
|---|---|---|
| First-person memories ("My grandmother…", "Nani…", "I was born…") were not linked to the remembered person: 2/14 first-person questions on held-out v4 | Held-out v4 | Narrator model (`narration.py`) driven by the StoryThread relationship |
| "our" inside "four" matched as a narrator kin word | Unit test | Word boundaries |
| "Grandpa Hiroshi" made "Hiroshi" a surname | Unit test | Titles followed by a name are title + given name |
| A title in a question ("Where was Nani born?") was treated as answer content, creating a false conflict | Demo run | Titles map to the subject and are excluded from content |
| Models could not connect "Nani ran a sweet shop" to a question about Kamala (safe abstentions) | Held-out v4 failures | Models read a coreference-resolved copy; people see the original |
| The memorial page could show a memory containing instructions to an AI | Demo screenshot review | Instruction-like memories excluded from the memorial |
| The memorial endpoint used `ORDER BY rowid`, which exists only in SQLite: the page returned HTTP 500 on PostgreSQL | PostgreSQL test run (row 2) | Removed; ordering matches the other memory queries |
| A stale server process answered with old code during the demo | Demo review | The recorder restarts the server after code changes |

## Defects found and fixed during v0.19


| Defect | Found by | Fix |
|---|---|---|
| Subject check required "Name was born" literally: "Milan Novak was born" failed (dev baseline 13/37) | New dev set | Question/passage topic analysis with kinship aliases |
| `transformers` 5 removed the QA pipeline; the v0.18 QA/NLI gate could not run on a current install | First real-model run | Direct span decoding with no-answer margin |
| PyAV 15+ breaks Faster-Whisper's decoder; audio transcription failed on a fresh install | `verify_models.py` | Decode audio/video tracks with FFmpeg |
| Container crashed on start-up (`grounding.py` not copied; database DNS race) | Docker Compose run | `COPY *.py`, start-up database retry |
| Injected memories became extracted facts and graph nodes | Demo screenshot review | Instruction-like memories excluded from fact extraction |
| A full interview sentence was stored as a "birthplace" value | Demo screenshot review | Context fallback limited to short answers; birthplace pattern accepts "born in 1942 in Mysuru" |
| Keyword search over-matched through concept expansion ("chamber music" → "violin") | `scripts/demo.py` | Concept expansion only for questions |
| Workspace `ask` button called a shadowed variable | Browser smoke test | Renamed |
| `original-ui/package-lock.json` resolved all 129 packages from a private build-time mirror, so `npm ci` could not run anywhere else | First CI run | Repointed to registry.npmjs.org with unchanged integrity hashes; rebuilt CSS matches the shipped bundle |
| CI could not load pinned models offline (no `refs/main` for commit-pinned downloads) | First CI run | Workflow writes `refs/main` to the pinned commit |
| Held-out v2 failure classes (two subjects, reported speech, relatives sharing a name, multi-sentence injection, yes/no paraphrase) | Held-out v2 run | General fixes, then a new frozen set v3 |

## History note

On 2026-12-01 the repository history was rewritten once, before any external contributor or fork
existed. The first commit was re-attributed to its author, and the npm lockfile's private
build-time registry address was replaced with registry.npmjs.org in every commit. Commit hashes
cited in these documents and in `results/*.json` were mapped to their rewritten equivalents; the
file trees are otherwise identical. The freeze order of the held-out sets is unchanged:
v2 (`6f84bb1`) precedes all v0.19 code, and v3 (`8b2c374`) precedes the v2-motivated changes.
