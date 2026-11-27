# v0.15 verification

Baseline exact v0.14 archive SHA-256: `e3bd80858373cd0487fd2839dd5d1076beeda7b519aa617bc8bde8a32ae176f8`. Reproduced 103 passed, 2 skipped.

Changes: transparent word-variant expansion in the assistant; bounded 30-passage retrieval before factual filtering, with at most five returned; named-subject matching for factual queries (stricter graduation predicate); birthday relation and relative checks. Nine additional regression cases. No changes to base retrieval algorithms or frontend.

Results: 112 passed, 2 external database cases skipped; API demo passed; running HTTP acceptance 10 checks passed. Known 16-query challenge improved from 5/8 to 8/8 positive top-1 and 6/8 to 8/8 correct negative abstention; all quotation offsets exact. Older 20-query regression remains 10/12 positive and 8/8 negative. Results are development regressions after examining failures; no claim of independent generalization. Explicit-name checks can reject valid pronoun references and cannot reliably resolve complex clauses or indirect relationships. Word expansion is limited; broader paraphrase handling remains unsolved.

External neural, ASR, Ollama, PostgreSQL/pgvector, browser, Docker and remote CI validation not executed this pass; prior v0.14 blockers remain unresolved. No public deployment or GitHub push. No synthetic voice functionality.
