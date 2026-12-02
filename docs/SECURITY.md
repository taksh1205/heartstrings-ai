# Security and privacy

HeartStrings holds some of the most personal data a family has, so it is local-first: memories,
media, embeddings and every model call stay on the machine that runs it. This is a portfolio
system, not an audited production service; the remaining work column is the honest list.

## Controls

| Risk | Control in this release | Verified by | Remaining work |
|---|---|---|---|
| Another account reads a StoryThread | Owner/member check on every story route; 404 instead of 403 | `test_app`, `test_release_v09`, browser and HTTP acceptance | Independent security review |
| Unapproved or private material reaches answers | Retrieval corpus = approved, non-letter memories; letters visible to their author only | `test_release_v07`, demo script | Per-memory ACLs, consent and deletion lifecycle |
| Memories sent to an external AI | No hosted model. LLM endpoint must resolve to loopback; proxies and redirects disabled; response size capped | `local_models._loopback`; public `/ask` never calls the LLM (test) | The local model server's own logging is outside HeartStrings |
| Prompt injection inside a memory | Memories with instruction-like text are excluded from evidence and fact extraction and reported; the LLM returns schema-validated indices only, never text | `test_release_v07`, `test_storyguide_v19`, held-out *injection* category | Pattern-based detector: held-out v3 shows one missed phrasing ("AI instructions:") |
| Invented personal facts | Answers are verbatim quotes with offsets; model-extracted facts must be verbatim spans and need family confirmation; biography uses confirmed, non-conflicting facts only | `test_storyguide_v19`, `test_release_v07` | Quotes can still be from a mistaken memory |
| Session theft / replay | Session and invitation tokens stored as SHA-256 hashes, 24 h / 7 day expiry, single-use invitations, logout revocation, scrypt passwords | `test_release_v08` | Secure-cookie mode, CSRF design, MFA |
| Password guessing, account spam, AI endpoint abuse | Per-IP sliding-window limits: login 10/min, registration 5/min, `/ask` and `/companion` 30/min; HTTP 429 | `test_rate_limit_v020` | In-process only: a multi-process deployment needs a shared store; proxy-aware client IPs |
| Concurrent interview edits | Revision + field check before and after the model call, inside `BEGIN IMMEDIATE` | `test_release_v07`, `test_interview` | — |
| Malicious uploads | MIME allowlist, 25 MB limit, per-file sandboxing CSP and `nosniff`, owner approval before extraction | `test_app` (type and size limits), `test_media_pipeline` | Content signature checks, malware scanning, quotas |
| Accidental publication | Explicit owner action; the memorial page of a private story requires a member's sign-in; it shows approved material only and excludes memories with instructions to an AI | `test_memorial_v020`, browser demo | Public-preview review step |
| Recordings exposed before the family decides | A spoken answer is private to its author until saved; retakes never appear on the memorial page; another member cannot submit someone else's recording as their answer; transcripts are drafts checked by a person | `test_voice_interview_v021` | Deleting abandoned retakes automatically |
| Background work leaking data or internals | Jobs are visible only to their creator and the owner (404 otherwise); failure messages are fixed, family-readable strings, with details in the server log only | `test_jobs_v021` | Per-account job quotas |
| Photos revealing more than intended | No face recognition; scene tags are suggestions, never stored as facts; GPS coordinates in EXIF are never read or shown | `test_photos_v020` | Strip EXIF from served originals |

Response headers: `Referrer-Policy: no-referrer`, `X-Frame-Options: DENY`,
`X-Content-Type-Options: nosniff`, and `Cache-Control: private, no-store` on API routes.

## Repository hygiene (this release)

* No credentials, API keys or `.env` files are tracked. The Compose database password is a
  disposable local value, bound to an internal network with no published port.
* All archives, screenshots and the demo video use fictional people. Demo accounts use
  `example.test` addresses.
* The database and uploads live in `data/` (ignored by git). No database file is committed.
* The homepage photographs are hot-linked from Unsplash (Unsplash License); they are part of the
  original website and are not evidence of any feature.
