# v0.17 verification

Base: exact v0.16 release, 113 passed / 2 skipped before editing. The original-ui and marketing directories are unchanged. The workspace is updated, not replaced.

## Changes
- Candidate fact extraction checks sentence-level uncertainty and negation; uncertain contextual short answers remain in the archive without becoming candidate facts.
- Named birth/death questions require direct subject-to-relation evidence in the covered patterns.
- StoryGuide returns up to 50 recent turns belonging only to the authenticated participant, progress, non-pressuring clarification and a source-linked optional reflection prompt.
- Memory Companion resolves bounded birth-event when/where follow-ups using the previous question as context, not evidence. Unsupported elliptical follow-ups ask for clarification. Browser context is reset when changing stories.
- Image-only PDF pages can use OCR on embedded raster images. Limits: first 100 pages, at most 3 images per page and 12 per document; 25 megapixels per image and 30-second per-image OCR timeout. This is not full-page rendering or handwriting recognition. Audio processing caps consumed segments at 1000.
- Empty uploads rejected; approved media rechecked after extraction before storing candidates. Workspace prevents duplicate interview clicks while saving and adds accessible answer labeling.

## Reproduced checks
- `python -m pytest -q`: 126 passed, 2 skipped (external database cases). [Output](test-results-v017.txt)
- `python scripts/demo.py`: [output](demo-v017.json).
- Running Uvicorn HTTP acceptance: [10 checks passed](http-acceptance-v017.json).
- `node --check` on extracted workspace JavaScript: passed.
- Known 16-question factual regression: 8/8 correct top-1, 8/8 abstention, exact offsets. [Results](factual-challenge-v017.json)
- Known 20-question release regression: assistant 10/12 top-1, 8/8 abstention. [Results](release-regression-v017.json)
- Real embedded-image PDF OCR, moderation, retrieval and page citation exercised by an automated integration test.

## Limitations
No independent accuracy evaluation in this pass. Deterministic language checks can over-abstain or miss complex relations and paraphrases. Follow-up resolution covers birth events only; StoryGuide remains deterministic and the reflection prompt does not create an extra interview turn. Scanned PDF OCR is bounded to embedded images on pages without text; mixed-layout and vector-only scans are not supported. No actual pretrained transformer, Whisper or Ollama inference, PostgreSQL/pgvector, Docker, browser, clean React rebuild or remote CI verification in this pass. The local environment lacks the required model packages and services. No GitHub push or public deployment. Use fictional data for demos.
