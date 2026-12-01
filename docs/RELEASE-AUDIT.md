# Release audit: v0.19

**PASS** means the check was executed on this release and succeeded. Nothing is marked PASS
without a run. Evidence files are in [`evidence/`](evidence/), [`results/`](results/),
[`screenshots/`](screenshots/) and [`demo/`](demo/).

| # | Check | Verdict | Evidence |
|---:|---|---|---|
| 1 | Test suite, SQLite (Python 3.13) | **PASS**: 159 passed, 2 skipped (PostgreSQL-only) | `pytest -q`; CI job *Tests + frozen evaluation* |
| 2 | Test suite on PostgreSQL 16 + pgvector 0.6, required database tests enforced | **PASS**: all tests passed, 0 skipped | [`evidence/postgres-pgvector-tests.xml`](evidence/postgres-pgvector-tests.xml); CI job *PostgreSQL 16 + pgvector* |
| 3 | SQLite → PostgreSQL archive migration | **PASS** | `test_real_postgres_migration` in row 2 |
| 4 | Docker Compose (app + pgvector): build, health, 10 HTTP acceptance checks | **PASS**: 10/10 | [`evidence/compose-http-acceptance.json`](evidence/compose-http-acceptance.json) |
| 5 | Data and sessions survive a container restart | **PASS** | [`evidence/compose-restart.json`](evidence/compose-restart.json) |
| 6 | Real-model inference: embeddings, cross-encoder, QA, NLI, Whisper audio + MP4, neural companion, local LLM | **PASS**: 7/7 with pinned revisions | [`results/model-verification.json`](results/model-verification.json), [MODELS.md](MODELS.md) |
| 7 | Frozen held-out v3, four configurations, run once | **Measured**: 87.8% overall, 92.0% abstention (LLM tier); 81.7% / 92.0% with no models | [`results/heldout-v3-*.json`](results/), [EVALUATION.md](EVALUATION.md) |
| 8 | Held-out v2 at v0.19-rc, run once before becoming development data | **Measured**: 84.0% overall, 81.5% abstention (LLM tier) | [`results/heldout-v2-*.json`](results/) |
| 9 | Browser journey (Chromium): homepage → account → StoryThread → memories → StoryGuide (LLM) → voice upload + Whisper → fact review → graph → companion → QR | **PASS**: 0 page errors | [`demo/capture-manifest.json`](demo/capture-manifest.json), [`demo/heartstrings-demo.mp4`](demo/heartstrings-demo.mp4) |
| 10 | Mobile layout (390 px) | **PASS**: no horizontal overflow | `capture-manifest.json` (`mobile_horizontal_overflow: false`), [`screenshots/`](screenshots/) |
| 11 | Original React site builds from source; served bundle and logo unchanged | **PASS** | CI job *Original React site builds*; `test_release_v16`, `test_release_v07` |
| 12 | Secrets and personal data in the repository | **PASS**: no credentials, `.env` files, database files or real personal data; all people are fictional | Manual review; `git ls-files` |
| 13 | Hosted GitHub Actions: tests + frozen evaluations, real pretrained models, React build, Chromium, PostgreSQL + pgvector, Docker Compose with restart | **PASS**: 6/6 jobs; on GitHub's runner the neural tier reproduced 67/82 on held-out v3 and Whisper WER 13.6%, identical to the local run | [CI run 46704626219](https://github.com/taksh1205/heartstrings-ai/actions/runs/46704626219), [`.github/workflows/test.yml`](../.github/workflows/test.yml) |
| 14 | Local LLM in CI | **Not run in CI**: a 2.5 GB model on hosted runners is impractical; verified locally (row 6) | — |

## Defects found and fixed during this release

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
