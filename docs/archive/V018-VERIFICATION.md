# v0.18 verification: ordered release priorities

Base: v0.17 (126 passing local tests, two PostgreSQL skips). The original React source and served marketing bundle are unchanged. No GitHub push or deployment.

| Priority | Implemented / evidence | Outstanding |
|---|---|---|
| StoryGuide | Optional loopback LLM selects same-field approved questions using the participant's own recent history. Strict schema and deterministic fallback; model runs outside database transaction. | Actual Ollama inference, richer open-ended planning. |
| Neural entailment | Optional extractive QA and NLI on explicit birth questions, exact span check, fail-closed when configured. | Pretrained inference, threshold calibration, more relation types. |
| Audio/video | Real-model probe for generated speech and an MP4 containing speech. | Whisper weights and dependencies missing; neither probe passed here. |
| Conversation | Bounded marriage, graduation and overseas-move follow-up resolution. Unrecognized ellipses still clarify. | General conversational reasoning. |
| Evaluation | Frozen new fictional 16-case holdout: 7/8 top-1, 8/8 abstention, exact offsets. Previous two regressions unchanged. Reviewer-supplied fixture CLI. | Independent external reviewer evaluation. |
| Browser/frontend | HTTP acceptance 10/10; workspace JS syntax check. Browser test extended to homepage and workspace. | Chromium blocked navigation; clean React rebuild not performed. |
| PostgreSQL/pgvector/Docker | Existing CI and Compose checks preserved. | PostgreSQL server, psycopg and Docker absent; 2 tests skipped. |
| Screenshots/demo | Capture workflow writes actual screenshots and video only on successful browser execution. | Browser navigation blocked, recording ffmpeg bundle absent. No screenshots/video claimed. |

Real-model checks: see `live-ai-probes-v018.json` (7 failures due to absent configuration/models/services). The QA/NLI and StoryGuide unit tests use fixtures and are not real inference evidence. The new benchmark was not tuned after execution. The new neural mode is optional, narrow in scope, and not a claim of calibrated accuracy. The candidate-retrieval mode returns evidence candidates, not verified factual answers.

## Reproduce

```bash
python -m pytest -q
python scripts/evaluate_v018_holdout.py
python scripts/evaluate_external.py /path/to/reviewer-fictional-fixture.json
python scripts/verify_live_ai.py
# On a machine with Playwright Chromium and its recording ffmpeg installed:
HEARTSTRINGS_BROWSER_EVIDENCE=browser-evidence python scripts/browser_smoke.py
```

Configure local model paths before running real-model probes. See INTEGRATIONS.md. Run browser script against a disposable local server (BASE_URL). Use synthetic data only. Do not publish any artifact of a private family archive.
