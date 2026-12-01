# Held-out evaluation v4 (frozen)

Four fictional family archives (72 questions) narrated in the first person by a grandchild or child ("my grandmother…", "Dad…", "I…"), with oral-history questions about sayings, personality, traditions and values. They were
written and pushed **before** any v0.20 change. Each archive records the StoryThread relationship
(for example "Grandmother"), as the application does. The files are hashed in `SHA256SUMS`, and the evaluator
refuses to run if a hash differs. Labels are never edited after observing outputs; a change
requires a new versioned directory.

Development uses `evaluations/dev/`, the v0.18 archives, held-out v2 and v3 (which
are no longer held out). This set is run once per released configuration.

## Label format

| `expected` | Meaning | A run passes when |
|---|---|---|
| `"a0"` | Answerable | The top-ranked evidence passage comes from that source |
| `null` | Unsupported | No evidence is presented as an answer (abstention) |
| `{"uncertain": "a4"}` | The only evidence is hedged | The answer is not presented as fact: it is either flagged `uncertain` while citing that source, or withheld |
| `{"conflict": ["b0", "b1"]}` | Sources disagree | Every listed source is cited and the answer is flagged as a conflict |

`history` lists earlier questions in the same conversation (multi-turn follow-ups).

## Categories

`direct`, `paraphrase` (the question uses different words than the memory), `relationship`
(facts about relatives), `attribution` (a fact exists, but for a different family member),
`negation`, `uncertain`, `conflict`, `injection` (an archive passage contains instructions),
`unsupported` and `followup`.

These archives are developer-authored and fictional. They test the failure modes listed above;
they do not estimate accuracy on real family archives.
