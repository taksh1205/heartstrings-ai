# Architecture and trust boundaries

## Request and data flow

1. The React landing page routes users to the browser workspace. Historic QR links and invitation routes still load the workspace; unused pre-v0.8 invitations must be reissued due to the expiry migration.
2. FastAPI verifies bearer sessions and story access before retrieving archive records. Anonymous access is limited to published stories and approved content.
3. The database corpus query selects only approved non-letter memories and attaches media provenance and interview-question context. Pending contributions and private letters do not enter shared retrieval. Letters are author-only within a story; revocation removes private story access.
4. Extraction produces reviewable facts; source quotes and IDs are preserved. Fact review does not rewrite original material. The knowledge graph represents candidate or confirmed facts and excludes rejected candidates. The biography includes only confirmed facts whose fields have no unresolved conflict, with exact source offsets.
5. Interview state is maintained per participant. A transaction verifies revision and (for current clients) the displayed question field, records the original answer and advances state. Short answers use persisted question context. Owner reviews are reflected in conflict planning. Candidate extraction is deterministic, not a live LLM interview.
6. Retrieval slices original text into bounded passages, with Python character offsets (`start` inclusive, `end` exclusive). BM25, character TF-IDF, hybrid scoring and reciprocal rank fusion rank passages. Optional neural inference uses local sentence-transformer weights. Exact source text remains unchanged; interview field metadata aids retrieval.
7. An optional local LLM may select only indices of retrieved passages. Its output is checked against an exact JSON schema, bounds, types and duplicate indices. It cannot create source IDs or write archive data. Responses contain original quotations, not model-authored personal facts. An invalid or unavailable model triggers a visible fallback.
8. Media extraction is owner-only and requires approved media. PDF and OCR candidates are verified by a human before indexing. Speech/video transcription is an optional, unverified adapter. Accepted segments preserve the media ID and page/time locator. An owner-only OpenCV endpoint proposes visual scene-change timestamps from the first 120 seconds of approved video; these are not inferred personal events.

## Threat model

| Risk | Implemented control | Remaining work |
|---|---|---|
| Cross-story access | Session and story-level checks; integration tests | Broader independent security audit |
| Private material in AI responses | Approved non-letter corpus; pending material excluded | Granular per-memory ACL, deletion and consent lifecycle; confirmed facts can still be inaccurate |
| Session theft | Hashed tokens, 24-hour expiry, logout revocation | Secure cookie mode, CSRF design, account recovery, MFA |
| Invite replay | Hashed, single-use, seven-day invitation tokens; owner revocation | Per-recipient invitations and delivery verification |
| Stale interview submission | Revision + displayed field check in current client | Mandatory field in future breaking API version |
| Prompt injection | Model limited to evidence indices; strict validation; no tools/writes | Live adversarial model evaluation; irrelevant selection still possible |
| Invented facts | Verbatim quotations; exact offsets; human fact review | Semantic entailment/relevance evaluation, semantic contradiction resolution beyond supported fields |
| Media abuse | MIME allowlist, size limit, access checks, sandboxed response | Content signature verification, malware scanning, resource quotas, streaming limits |
| Data durability | Local persistent SQLite and archive export | Encrypted storage, migration strategy, backups, restoration drills |
| Accidental public disclosure | Explicit owner publish action | Fine-grained consent and public-preview review |

No synthetic voice cloning is implemented. The optional local LLM endpoint is fixed to loopback, disables proxies and redirects, and only runs on an explicit authenticated companion request. A locally configured model service is itself a trust boundary: its own logging and retention are not controlled by HeartStrings. No public route invokes that model. The bundled sample website contains external image/font references, but the archive processing path does not transmit memories to those websites.

## Implementation limits

SQLite and local files simplify the reproducible portfolio experience; they are not a production multi-tenant deployment. Retrieval rebuilds its ranking corpus per request; an optional pgvector cache stores embeddings and performs exact cosine scoring, not an ANN index. Rule-based extraction covers four fact fields and can misinterpret ambiguous answers. Quotation grounding prevents fabricated quotations, not irrelevant retrieval or incorrect underlying family accounts. The fresh v0.14 challenge shows 6/8 negative abstentions and 5/8 positive top-1 results; answerability and subject resolution remain known limitations. The application must not be described as production-ready.
