# Held-out evaluation v5 (frozen)

Four fictional family archives (79 questions) that mix two kinds of memory:

* **Spoken interview transcripts** in which the remembered person answers StoryGuide out loud
  (`"narrator": "self"`): "So, um, I was born in Alexandria…". Here "I" *is* the person, and
  "my father" is *their* father. Transcripts keep the hesitations, repetitions and code-switching
  that speech recognition produces.
* **Memories written by relatives** in the first person, as in v4 ("Grandpa Yusuf taught all of us…").

It also contains 16 **abstention traps**: unanswerable questions that share most of their words
with a real memory ("What was the name of Rosa's first school?" when the archive only says she
loved it), plus 11 other unsupported, injection and attribution questions.

The set was written and pushed **before** any v0.21 change. The files are hashed in `SHA256SUMS`,
and the evaluator refuses to run if a hash differs. Labels are never edited after observing
outputs; a change requires a new versioned directory. It is run once per released configuration.
Development uses `evaluations/dev/`, the v0.18 archives and held-out v2, v3 and v4 (no longer held out).

## Label format

| `expected` | Meaning | A run passes when |
|---|---|---|
| `"a0"` | Answerable | The top-ranked evidence passage comes from that source |
| `null` | Unsupported | No evidence is presented as an answer (abstention) |
| `{"uncertain": "a4"}` | The only evidence is hedged | The answer is not presented as fact: it is either flagged `uncertain` while citing that source, or withheld |
| `{"conflict": ["b0", "b1"]}` | Sources disagree | Every listed source is cited and the answer is flagged as a conflict |

`narrator` on a document is the narrator recorded by the application for that memory (`self` for
the person's own voice interview); documents without it are narrated by the StoryThread owner.

`history` lists earlier questions in the same conversation (multi-turn follow-ups).

## Categories

`direct`, `paraphrase` (the question uses different words than the memory), `relationship`
(facts about relatives), `attribution` (a fact exists, but for a different family member),
`self_narration` (the person speaking about themself), `spoken` (disfluent transcript wording),
`abstention_trap` (unanswerable, high word overlap), `first_person`, `oral_history`, `negation`, `uncertain`, `conflict`, `injection` (an archive passage contains instructions),
`unsupported` and `followup`.

These archives are developer-authored and fictional. They test the failure modes listed above;
they do not estimate accuracy on real family archives.
