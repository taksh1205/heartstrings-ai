# Release audit: v0.21

**PASS** means the check was executed on this release and succeeded. Nothing is marked PASS
without a run. Evidence files are in [`evidence/`](evidence/), [`results/`](results/),
[`screenshots/`](screenshots/) and [`demo/`](demo/).

| # | Check | Verdict | Evidence |
|---:|---|---|---|
| 1 | Test suite, SQLite (Python 3.13) | **PASS**: 198 passed, 2 skipped (PostgreSQL-only) | `pytest -q`; CI job *Tests + frozen evaluation* |
| 2 | Test suite on PostgreSQL 16 + pgvector 0.6, required database tests enforced | **PASS**: 200 passed, 0 skipped | [`evidence/postgres-pgvector-tests.xml`](evidence/postgres-pgvector-tests.xml); CI job *PostgreSQL 16 + pgvector* |
| 3 | SQLite → PostgreSQL migration, now including narrators, recordings, photo index and StoryGuide readings | **PASS** | `test_release_v12`, `test_real_postgres_migration` in row 2 |
| 4 | Docker Compose (app + pgvector): build, health, 13 HTTP acceptance checks | **PASS**: 13/13 | [`evidence/compose-http-acceptance.json`](evidence/compose-http-acceptance.json) |
| 5 | Data, sessions and the public memorial page survive a container restart | **PASS** | [`evidence/compose-restart.json`](evidence/compose-restart.json) |
| 6 | Real-model inference, including a spoken StoryGuide answer end to end through the API | **PASS**: 9/9 with pinned revisions | [`results/model-verification.json`](results/model-verification.json), [MODELS.md](MODELS.md) |
| 7 | Frozen held-out v5 (spoken self-narration, abstention traps), v0.20 and v0.21, run once per configuration | **Measured**: no models 43 → 59 of 79, neural 53 → 68, local LLM 55 → 71 | [`results/heldout-v5-*.json`](results/), [EVALUATION.md](EVALUATION.md) |
| 8 | Earlier frozen sets as regression guards | **PASS**: v0.18 61, v2 94, v3 68, v4 54 without models; v3 69, v4 67 neural | [`.github/workflows/test.yml`](../.github/workflows/test.yml) |
| 9 | Background jobs: 202 + progress, deduplication, permissions, readable failures, restart recovery, atomic claiming | **PASS** | `test_jobs_v021` |
| 10 | Browser journey (Chromium) with a fake microphone: the grandmother answers StoryGuide out loud, background transcription, saved answer, companion answer from her recording with ▶ Hear it, publish, memorial page | **PASS**: 0 page errors | [`demo/capture-manifest.json`](demo/capture-manifest.json), [`demo/heartstrings-demo.mp4`](demo/heartstrings-demo.mp4) |
| 11 | Mobile layout (390 px): memorial page | **PASS**: no horizontal overflow | `capture-manifest.json` |
| 12 | Original React site builds from source; served bundle and logo unchanged | **PASS** | CI job *Original React site builds* |
| 13 | Secrets and personal data in the repository | **PASS**: no credentials or real personal data; all people and voices are fictional or synthetic | Manual review; `git ls-files` |
| 14 | Hosted GitHub Actions: tests + frozen evaluations, real pretrained models (CLIP and a spoken answer included), React build, Chromium, PostgreSQL + pgvector, Docker Compose with restart | **PASS**: 6/6 jobs; on GitHub's runner all 8 CPU model checks passed and the neural tier reproduced 68/79 on v5, 67/72 on v4 and 69/82 on v3, identical to the local runs | [CI run 46808988876](https://github.com/taksh1205/heartstrings-ai/actions/runs/46808988876), [`.github/workflows/test.yml`](../.github/workflows/test.yml) |
| 15 | Local LLM in CI | **Not run in CI**: verified locally (row 6) | — |

## Defects found and fixed during v0.21

| Defect | Found by | Fix |
|---|---|---|
| "We" (and "It", "You") learned as people's names, so "We married in 1962" attributed the event wrongly | Development archive of recorded answers | Pronouns are never names; "we" follows the memory's narrator |
| Occupation pattern required a prefix, so "was a nurse" or "was a seamstress" never counted as a job | Development archive | Explicit occupation words matched |
| Whisper omitted full stops, so a quote spanned two sentences and played the whole recording | `verify_models.py` spoken-interview check | Recognised pauses end passages |
| "…in Mysuru He taught me" (no full stop) made "Mysuru" a person and hid the birthplace | Demo recording | A name followed by a pronoun is not a person |
| "My father was a headmaster", answered to the education question, became Nani's education; "He taught me" became her legacy | Demo screenshot review | In the person's own words "he"/"she" is someone else; question context cannot attribute another person's sentence |
| StoryGuide's instant reading took a relative's "I was born in 1991" as the grandparent's birth year | Unit test | Reading uses the StoryThread's subject and relationship |
| Migration skipped photo index and StoryGuide readings (since v0.20) | Code review for v0.21 | Migrated, with older archives supported |
| Documented llama-server command used the full 262k context (about 14 GB) and was killed | Held-out run set-up | Documentation sets `-c 8192` |
| A hung apt mirror stalled CI indefinitely | CI | Each attempt is time-limited |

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
