# Final recruiter-facing staging checklist

Based on v0.18. This package intentionally does not change application behavior, the original React website, or its served marketing bundle. It adds evidence and verification tooling rather than another product feature release.

## Actual local results

- 141 automated tests passed; two real PostgreSQL tests skipped.
- 10 HTTP acceptance checks passed against a disposable running Uvicorn server.
- Frozen evaluation: 64 questions across four fictional archives. 28/32 (87.5%) answerable queries retrieved the labeled source first; 22/32 (68.75%) unsupported queries abstained. All emitted passages had exact source offsets. The lower abstention result is an important known weakness, not hidden or tuned away. These are developer-authored, synthetic cases, not independent validation.
- Seven real-model probes were attempted; all failed because required local model configuration/weights or services are unavailable. Model downloading is blocked by DNS in this environment.
- Chromium was attempted and returned `ERR_BLOCKED_BY_ADMINISTRATOR`. The new recorder also failed at browser-context initialization because Playwright’s recording FFmpeg binary is missing. No screenshots or video from a successful browser session were generated here.
- PostgreSQL/pgvector, Docker, clean frontend rebuild, and GitHub workflow execution are not verified in this pass.

Evidence: [test log](test-results-final-staging.txt), [HTTP report](http-acceptance-final-staging.json), [model probes](live-ai-final-staging.json), [browser attempt](browser-final-staging.txt), [full evaluation](portfolio-evaluation.json). Original v0.18 historical evidence remains available.

## 1. Private staging repository

Create a private, empty `HeartStrings-AI` repository on GitHub (no initial README). From the extracted project root, verify the files, ensure no real family data, personal credentials, or secrets are present, and run:

```bash
git init -b main
git add .
git status --short
git commit -m "Prepare HeartStrings AI portfolio release"
git remote add origin https://github.com/YOUR-USERNAME/HeartStrings-AI.git
git push -u origin main
```

The regular **Portfolio verification** workflow should run automatically. It verifies the default application, media processing, retrieval benchmarks, React source build, container, browser, PostgreSQL/pgvector and Compose. Investigate failures; do not display a passing badge until the actual run passes. The browser job publishes genuine screenshot/MP4 artifacts only after the complete recorded workflow succeeds.

## 2. Live AI

From the repository's Actions tab, choose **Optional live AI acceptance**, select `main`, and choose **Run workflow**. It provisions model weights, records resolved revisions, starts Ollama, runs seven strict probes and executes the frozen 64-query neural benchmark. Compare its full output to the default benchmark; do not claim improved performance unless supported. No lexical fallback is accepted by the neural benchmark guard. The neural evaluation does not enable the optional LLM passage selector; it exercises neural retrieval and the scoped QA/NLI gate. The separate LLM probes exercise model-assisted selection. If a job fails, inspect logs and preserve its failure evidence before changing code.

## 3. Local screenshots and recording on a permitted machine

In a disposable test environment:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt playwright
python -m playwright install chromium
# Install FFmpeg and ffprobe using your OS package manager.
HEARTSTRINGS_DATA="$(mktemp -d)" python -m uvicorn app:app --host 127.0.0.1 --port 8000
```

In a second terminal, using the same virtual environment:

```bash
python scripts/browser_smoke.py
python scripts/record_demo.py
```

The recorder produces seven viewport screenshots, an approximately two-minute silent MP4 of actual UI actions, and a timing manifest under `demo-evidence/`. It verifies the browser interactions, rejects JS errors and checks the video duration. Capture requires a permitted browser, internet access for the original remote marketing photographs, and fictional data only. The recorder does not generate illustrative screenshots or alter the original site. The new browser script has passed syntax validation; its attempted execution failed before navigation because Playwright’s recording FFmpeg binary is missing. The ordinary Chromium run was separately blocked by policy. Review all generated visuals before adding selected screenshots to the public README. Add captions or your own narration using the guide below.

### Suggested narration

- 0:00–0:12: HeartStrings is a local-first digital legacy application. Its original branded homepage introduces StoryThreads.
- 0:12–0:30: A family member registers and creates a private archive. This demonstration uses fictional data.
- 0:30–0:47: A memory is preserved in its original wording and stored in the family's archive.
- 0:47–1:08: StoryGuide asks for missing facts and tracks progress across interview sessions.
- 1:08–1:24: Extracted facts retain their source and can be confirmed or rejected by the family.
- 1:24–1:43: The Memory Companion retrieves source-linked evidence instead of freely generating personal facts.
- 1:43–2:00: If the requested information is not in the archive, the assistant should abstain. Broader accuracy and optional neural modes are documented separately.

## 4. Independent review

An independent reviewer should prepare new fictional documents, label answerable queries with the expected source ID, and label unsupported queries with `null`. Do not share the existing benchmark labels as the reviewer's test set. Freeze the reviewer's file before execution and report its SHA-256. Use:

```bash
python scripts/evaluate_external.py /path/to/reviewer-fixture.json > reviewer-results.json
```

See `evaluations/README.md` for the JSON schema and evaluation protocol. Ask the reviewer to include cross-subject facts, negation, uncertainty, dates, paraphrases and unavailable information. Record incorrect positive and negative cases and exact source offsets. A reviewer must author and validate their own labels; this repository cannot claim independent evaluation until that has actually happened.

## Public release gates

- Actual GitHub workflow results inspected and passing for the advertised configuration.
- Real model probes and neural quality results recorded, with model revisions and any weaknesses disclosed.
- Genuine screenshots and demo recording reviewed, with no private information.
- Independent evaluation results available, or clearly disclose that only synthetic development evaluations exist.
- Asset permissions and dependency licenses reviewed before public release. The original homepage references external Unsplash images; do not imply ownership or permanent availability of external imagery.
- README claims restricted to what the evidence supports.

No GitHub repository was created or pushed as part of this local pass. No commercial deployment or public publication was performed.
