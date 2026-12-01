# Model verification

Every model below was run with real pretrained weights on CPU (4 cores, PyTorch 2.15.0+cpu,
Python 3.13.18). Nothing is mocked; a missing model or tool fails its check. Raw output:
[`results/model-verification.json`](results/model-verification.json). Reproduce with
`python scripts/verify_models.py` (CI runs every check except the local LLM on each push).

| Component | Model and revision | Role | Warm latency | Result |
|---|---|---|---:|---|
| Sentence embeddings | `sentence-transformers/all-MiniLM-L6-v2` @ `1110a243fdf4` | Dense retrieval, pgvector cache | 136 ms / 3 texts | PASS |
| Cross-encoder | `cross-encoder/ms-marco-MiniLM-L-6-v2` @ `233902d25c44` | Reranks candidate passages | 78 ms / 3 pairs | PASS |
| Extractive QA | `deepset/roberta-base-squad2` @ `adc3b06f79f7` | Answer span + no-answer margin | 40 ms | PASS |
| NLI | `cross-encoder/nli-deberta-v3-small` @ `fa2804872c3b` | Yes/no answers, contradictions | 554 ms / 3 pairs | PASS |
| Speech recognition | `Systran/faster-whisper-base.en` @ `3d3d5dee2648` (int8) | Audio and video transcription | 1.6 s WAV, 1.2 s MP4 (8 s of speech) | PASS, WER 13.6% |
| Local LLM | Qwen3-4B-Instruct-2507 Q4_K_M (GGUF SHA-256 `3605803b982cb64a…`), llama.cpp `c74c71a` | StoryGuide reading, companion judge | 14.6 s answer reading, 3.6 s judge | PASS |

## What each check showed

**Embeddings.** "Which flowers did she grow?" is closer to the gardening memory (cosine 0.73) than to the
fishing one (0.11). Output is 384-dimensional.

**Cross-encoder.** For "What did Teddy do for a living?", the typesetter passage scores 2.869; the two unrelated passages score -0.281 and -10.974.

**Extractive QA.** "Why did Leela move to Houston?" returns "her husband Joseph found work at a refinery" (margin
+11.0 over no-answer). "What was Leela's salary?" on the same passage has margin
-8.0, so the model prefers "no answer".

**NLI.**
* "She never ate meat, not even fish." → "She was vegetarian.": **entailment** (0.98)
* "He did not attend university; he left school at fifteen." → "He went to university.": **contradiction** (1.00)
* "Teddy was born in 1929 in Dundee." → "Teddy was born in 1930.": **contradiction** (0.99)

**Speech, audio and video.** espeak-ng speaks a fictional memory; ffmpeg wraps the same audio in an
MP4; Faster-Whisper transcribes both through the application's own media pipeline (the audio track
is decoded by FFmpeg). Reference: "My grandmother Ines kept bees on the hillside behind the farmhouse. Every Saturday she sold the honey at the market in Coimbra."

* WAV: "my grandmother in these kept me on the hillside behind the farmhouse. Every Saturday she sold the honey at the market in Coimbra." (WER 13.6%)
* MP4: "my grandmother in these kept me on the hillside behind the farmhouse. Every Saturday she sold the honey at the market in Coimbra." (WER 13.6%)

The errors are on the synthetic voice ("Ines kept bees" heard as "in these kept me"), a reminder that
transcripts are candidates the family must approve before they join the archive. During the demo
recording, Whisper also turned the synthetic "coconut barfi" into "coke a photography"; the demo
uses plainer wording, and this failure is reported here rather than hidden.

**Companion, neural tier, end to end.**
* "Where was Ines born?" → `answered`, source `a`, short answer "Coimbra" (886 ms)
* "What did Ines's brother do for work?" → `answered`, source `b`, short answer "ship's engineer" (268 ms)
* "Did Ines work as a nurse?" → `insufficient_evidence` (1379 ms)
* "Was Ines a film star?" → `insufficient_evidence` (253 ms)
* "When did Ines retire?" → `insufficient_evidence` (160 ms)

**Local LLM: StoryGuide.** Answer: "She was born in 1948 in a village near Pune, and later trained as a nurse in Bombay."
Facts kept (each value is a verbatim span): birth_year = "1948" (rules), birthplace = "a village near Pune" (rules), career = "trained as a nurse in Bombay" (local LLM).
Model facts dropped by validation: 1. Follow-up: "What was a favorite part of her time training as a nurse in Bombay?"

**Local LLM: companion judge.**
* "Where was Mira born?" → model status `answered`, indices [0], final `answered` (3.6 s)
* "Did Mira play the sitar?" → model status `uncertain`, indices [0], final `uncertain` (4.3 s)

## Configuration

```bash
pip install torch --index-url https://download.pytorch.org/whl/cpu
pip install -r requirements-neural.txt -r requirements-media.txt
export HEARTSTRINGS_EMBEDDING_MODEL=sentence-transformers/all-MiniLM-L6-v2
export HEARTSTRINGS_RERANK_MODEL=cross-encoder/ms-marco-MiniLM-L-6-v2
export HEARTSTRINGS_QA_MODEL=deepset/roberta-base-squad2
export HEARTSTRINGS_NLI_MODEL=cross-encoder/nli-deberta-v3-small
export HEARTSTRINGS_WHISPER_MODEL=Systran/faster-whisper-base.en
# Optional local LLM (either server):
export HEARTSTRINGS_LOCAL_LLM_MODEL=qwen3-4b-instruct-2507 HEARTSTRINGS_LLM_API=openai   # llama.cpp at 127.0.0.1:8080
# export HEARTSTRINGS_LOCAL_LLM_MODEL=qwen2.5:3b                                        # Ollama at 127.0.0.1:11434
```

Models load from local files only (`local_files_only`); download them once with
`huggingface-cli download <id>`. The LLM endpoint must resolve to a loopback address.
