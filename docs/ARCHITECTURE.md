# Architecture

HeartStrings is a FastAPI service with two front ends: the original React marketing site
(`original-ui/`, built into `marketing/`) and the family workspace (`static/`). All AI runs on the
same machine as the archive. No memory is sent to a hosted model.

```mermaid
flowchart TB
    subgraph Browser
      Site[Original React site<br/>Begin Their Story · Create a StoryThread]
      WS[Workspace<br/>StoryGuide · Vault · Fact review · Graph · Companion · QR]
    end
    Site --> WS
    WS -->|bearer session| API[FastAPI<br/>story-level access checks]
    API --> DB[(SQLite or PostgreSQL + pgvector)]
    API --> Files[Original media files]
    API --> SG[StoryGuide<br/>interview.py]
    API --> MC[Memory Companion<br/>memory_assistant.py]
    API --> MV[Memory Vault<br/>media_intelligence.py]
    SG --> LLM[(Local LLM<br/>loopback only)]
    MC --> G[Grounding checks<br/>grounding.py]
    MC --> NM[Reranker · QA · NLI<br/>neural_evidence.py]
    MC --> LLM
    MV --> W[Faster-Whisper · Tesseract OCR · OpenCV]
```

## Memory Companion

```mermaid
flowchart LR
    Q[Question + previous question] --> R[conversation.resolve<br/>ellipsis, pronouns, 'what about her mother?']
    R --> A[grounding.analyze<br/>who is it about? what kind of value?]
    A --> P[Approved, non-letter memories<br/>split into passages with offsets]
    P --> X{Instruction-like<br/>memory?}
    X -->|yes| Drop[Excluded, reported]
    X -->|no| C[Candidates<br/>BM25 + char TF-IDF + MiniLM, cross-encoder top 8]
    C --> Gt[Deterministic gates<br/>subject/kinship · event subject · value type · attribute type]
    Gt --> T{Tier}
    T -->|lexical| L[content overlap + verb]
    T -->|neural| N[SQuAD2 no-answer margin<br/>NLI for yes/no]
    T -->|llm| J[Local LLM judge<br/>indices + status only<br/>+ neural acceptance]
    L & N & J --> S[Status<br/>answered · uncertain · conflict · not in archive]
    S --> Out[Verbatim quotes, exact offsets,<br/>media locator, short extractive answer]
```

1. **Follow-up resolution** (`conversation.py`). "And when?" after "Where was Ines born?" becomes
   "When was Ines born?". "What about her mother?" becomes "Where was Leela's mother born?".
   Pronouns are resolved against the previous question, with gender agreement for relatives.
   A follow-up whose only reference is an ambiguous pronoun asks for clarification.
2. **Question analysis** (`grounding.analyze`). Finds the target person: a named person, a
   relative ("Kwame's grandson", "her mother"), or the remembered person by default. Also finds the
   kind of value asked for (place, time, count, person, yes/no).
3. **Archive people and kinship** (`grounding.archive_people`). Names and aliases come from the
   archive text itself: "Leela's mother, Annamma" makes Annamma an alias of "mother". The
   StoryThread's name is the default subject.
4. **Passage topics** (`grounding.topics`). For each clause: who it is about, after removing
   reported speech ("Clara recalls that…") and time adverbials. A passage is rejected for the wrong
   subject only when another person is clearly its topic.
5. **Gates applied in every tier.** Subject and kinship match; the subject of a birth, death or
   marriage event; value type (a "when" question needs a time expression); attribute type (a
   brand, name or colour must be stated). Memories containing instructions to an AI are excluded
   as a whole.
6. **Tier decision.**
   * *Lexical*: concept overlap (a small, general English lexicon), plus the question's main verb.
   * *Neural*: `deepset/roberta-base-squad2` span with its margin over the no-answer score.
     Yes/no questions use NLI against the question turned into a statement ("Was Leela
     vegetarian?" becomes "Leela was vegetarian."). A contradiction only counts when the passage
     is about the same thing.
   * *LLM*: Qwen3-4B on llama.cpp returns `{"indices": [...], "status": ...}` under a JSON
     schema. Validation rejects any other shape. Passages the neural tier accepts stay accepted,
     so the model can add evidence or flag uncertainty and conflict, but cannot silence a confident
     extractive answer.
7. **Status.** A hedged-only answer ("might have", "nobody can confirm") is `uncertain`. Relatives
   disagreeing, or passages with different years or places for the same event, give `conflict`.
   Nothing relevant gives `insufficient_evidence`.

**Invariant: no model writes text shown as a memory.** Answers are quotations with exact
character offsets into the stored memory. The short answer is an extractive span inside a quoted
passage, or "Yes/No, according to this memory" from NLI.

## StoryGuide

1. `interview.plan` picks the next topic: conflicts first, then missing core topics (birth year,
   birthplace, work, interests).
2. When an answer is saved, `interview.understand` reads it once, *outside* the database write
   transaction (a slow model never holds a lock). The revision is checked again before writing.
3. The local LLM proposes facts and a follow-up question. `validate_understanding` keeps a fact
   only if its value is a verbatim span of the answer and correctly typed. It keeps the follow-up
   only if it introduces no names that are not already in the conversation or archive. Certainty
   is decided from the text (hedge detection), not by the model.
4. The answer is stored unchanged. Extracted facts join the rule-based candidates and need a
   family member to confirm them. Conflicting values (1942 vs 1943) become the next interview
   question and a review banner.

## Data and access model

* Sessions and invitations are stored as SHA-256 hashes with expiry. Passwords use scrypt.
* Every story route checks ownership or membership. Public stories expose approved content only.
* Private letters are visible to their author only and never enter retrieval or exports for others.
* Contributions from invited relatives wait for owner approval before entering shared retrieval.
* Media is size-limited, type-allowlisted, and served with a sandboxing CSP. Extracted text is a
  candidate until the owner accepts it. Each accepted passage keeps its page or timestamp locator.
* PostgreSQL mode stores the same schema. pgvector caches embeddings per archive and model
  revision, with exact cosine scoring over authorised passages.

## Repository map

| Path | Role |
|---|---|
| `app.py` | Routes, access checks, persistence, interview transactions |
| `grounding.py` | Question analysis, kinship aliases, topics, hedge/conflict/instruction detection |
| `memory_assistant.py` | Memory Companion tiers and output contract |
| `neural_evidence.py` | Cross-encoder, extractive QA and NLI wrappers (local files only) |
| `local_models.py` | Loopback-only JSON-schema LLM transport (Ollama or llama.cpp) |
| `conversation.py` | Follow-up resolution |
| `interview.py`, `intelligence.py` | StoryGuide planning, answer understanding, fact extraction |
| `retrieval.py`, `vector_store.py` | BM25 / TF-IDF / dense retrieval, pgvector cache |
| `media_intelligence.py`, `video_index.py` | PDF/OCR, Faster-Whisper (audio and video), scene cuts |
| `memory_graph.py`, `biography.py` | Evidence-linked graph and confirmed-fact biography |
| `database.py`, `migration.py` | SQLite / PostgreSQL adapter, archive migration |
