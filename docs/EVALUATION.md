# Evaluation

All numbers come from result files in [`results/`](results/) and are reproduced by
`scripts/evaluate_suite.py`. All archives are fictional and were written by the developer. They
measure specific failure modes; they are **not** an estimate of accuracy on real family archives.

## Protocol

| Set | Questions | Role | Frozen |
|---|---:|---|---|
| `evaluations/*.json` (v0.18) | 64 | Original release set; development | yes (SHA-256) |
| `evaluations/dev/` | 37 | Development and calibration | no |
| `evaluations/heldout-v2/` | 100 | Held out for v0.19-rc, then development | commit `6f84bb1`, before any AI change |
| `evaluations/heldout-v3/` | 82 | Held out for v0.19, then development | commit `8b2c374`, before any change motivated by v2 failures |
| `evaluations/heldout-v4/` | 72 | **Held out for v0.20**: first-person narration, oral-history questions | commit `5279bff`, before any v0.20 change |

1. Held-out v2 (5 archives) was committed and pushed before any v0.19 code change.
2. v0.19-rc was developed on the dev set and the v0.18 archives, then run on v2 **once**
   ([results](results/)).
3. Abstention on v2 was 81%, below the 90% goal. Before looking at any individual v2 failure,
   held-out v3 was written and pushed: 4 archives with multi-sentence, often first-person
   memories, a deliberate shift in distribution.
4. v2 then became development data. General fixes were made, for example reported speech,
   relatives sharing a name, whole-document injection exclusion and NLI for yes/no questions. The
   thresholds were recalibrated on dev + v0.18 + v2 by grid search
   ([`calibrate_thresholds.py`](../scripts/calibrate_thresholds.py),
   [log](calibration-neural-v019.txt)).
5. v3 was run **once** per configuration. Its failures are listed below and were not fixed in v0.19.
6. For v0.20, held-out v4 (first-person narration) was committed and pushed before any v0.20 change,
   then run **once** per configuration against both v0.19 and v0.20.

The evaluator answers each question through the same path as `POST /api/stories/{id}/companion`
(follow-up resolution, then the answer pipeline). Labels:

| Label | Pass condition |
|---|---|
| answerable (`"a0"`) | Top-ranked evidence comes from that memory, not flagged uncertain or conflict |
| unsupported (`null`) | No evidence is presented (abstention) |
| uncertain (`{"uncertain": id}`) | Not asserted as fact: flagged `uncertain` citing that memory, or withheld |
| conflict (`{"conflict": [ids]}`) | Flagged `conflict` and every listed memory cited |

## Results: held-out v4 (v0.20, run once)

v4 is written the way families actually write: by a grandchild or child, in the first person
("My grandmother Kamala…", "Dad…", "Nani would say…", "I was born in 1991…"), with questions about
sayings, personality, traditions and values. Each archive records the StoryThread relationship
("Grandmother"), as the application does. The baseline is the previous release (v0.19, `8df34c6`).

| Configuration | Overall | Answerable top-1 | Unsupported abstention | First-person questions | Median latency |
|---|---:|---:|---:|---:|---:|
| v0.19 lexical | 36/72 (50.0%) | 17/49 | 16/18 | 2/14 | 5 ms |
| **v0.20 lexical** | **47/72 (65.3%)** | **33/49** | 12/18 | **10/14** | 5 ms |
| v0.19 neural | 37/72 (51.4%) | 16/49 | 17/18 | 1/14 | 0.09 s |
| **v0.20 neural** | **46/72 (63.9%)** | **25/49** | 17/18 | **5/14** | 0.10 s |
| **v0.20 neural + local LLM** | **48/72 (66.7%)** | **27/49** | 17/18 | **7/14** | 3.1 s |

Narrator-aware grounding (`narration.py`) roughly doubled answerable accuracy on first-person
archives. Two honest caveats:

* In the **lexical** tier, abstention fell from 16/18 to 12/18: once "Nani" and "Dad" resolve to the
  remembered person, more passages count as being about them, and keyword overlap alone cannot
  always tell that they do not answer the question. The neural tiers kept 17/18.
* The first LLM-tier run is not reported: the llama.cpp server stopped partway through, and the
  evaluator flagged the fallback (`Local LLM unavailable`). The file was discarded, the server was
  restarted, and the run above is the first complete one.

**After the v4 run (development data, not held out).** v4's failures were almost all safe abstentions:
the grounding checks understood "Nani", but the reranker and QA model read the raw text and could not
link "Nani ran a sweet shop" to a question about Kamala. Models now read a coreference-resolved copy
of each passage ("Kamala ran a sweet shop"); users still see the original words. With that change the
neural tier scores **67/72** on v4, with first-person questions 13/14 and oral history 16/17
([result](results/heldout-v4-neural-postfix.json)). Because the change was motivated by v4, this
number is development evidence, not a held-out result.

## Results: held-out v3 (v0.19, run once)

| Configuration | Overall | Answerable top-1 | Unsupported abstention | Uncertain not asserted | Median latency |
|---|---:|---:|---:|---:|---:|
| v0.18 original | 31/82 (37.8%) | 24/51 (47.1%) | 7/25 (28.0%) | 0/4 | 3 ms |
| v0.19 lexical (default) | 67/82 (81.7%) | 40/51 (78.4%) | **23/25 (92.0%)** | 3/4 | 5 ms |
| v0.19 neural | 67/82 (81.7%) | 41/51 (80.4%) | **23/25 (92.0%)** | 2/4 | 0.21 s |
| v0.19 neural + local LLM | **72/82 (87.8%)** | **44/51 (86.3%)** | **23/25 (92.0%)** | 4/4 | 4.6 s |

95% Wilson intervals for the LLM configuration: overall 79.0–93.2%, abstention 75.0–97.8%. With
25 unsupported questions, the interval is wide, and the 92% point estimate should be read with
that in mind. Conflict detection was 1/2 in every configuration.

Per category (neural + LLM): attribution 10/10, follow-up 7/7, relationship 15/17, direct 10/12,
paraphrase 10/12, negation 3/4, injection 2/3, unsupported 10/11, uncertain 4/4, conflict 1/2.

## Results: held-out v2 (v0.19-rc, run once, before v2 became development data)

| Configuration | Overall | Answerable top-1 | Unsupported abstention |
|---|---:|---:|---:|
| v0.18 original | 36/100 | 27/66 (40.9%) | 9/27 (33.3%) |
| v0.19-rc lexical | 77/100 | 51/66 (77.3%) | 20/27 (74.1%) |
| v0.19-rc neural | 80/100 | 53/66 (80.3%) | 22/27 (81.5%) |
| v0.19-rc neural + local LLM | 84/100 | 57/66 (86.4%) | 22/27 (81.5%) |

## Development sets (not held out)

| Set | v0.18 | v0.20 lexical | v0.20 neural |
|---|---:|---:|---:|
| v0.18 archives (64) | 50 (28/32 top-1, 22/32 abstention) | 61 (32/32, 29/32) | 60 |
| dev (37) | 13 | 36 | 37 |
| v2 (100) | 36 | 92 | 93 |
| v3 (82) | 31 | 68 | 69 |
| v4 after its held-out run (72) | — | 52 | 67 |

Three of the remaining v0.18 "failures" are a policy change. Memories such as "Perhaps her salary
was 300 dirhams" are now shown flagged as *uncertain*, while the frozen v0.18 labels expect
silence. The labels were not edited.

## Every held-out v3 failure (v0.19)

"pass" means the configuration answered correctly; otherwise the cell shows the returned sources
and status.

| Archive | Question | Category | Expected | Lexical | Neural | LLM |
|---|---|---|---|---|---|---|
| haddad | Where did Rania study medicine? | attribution | `None` | h5 (answered) | pass | pass |
| moreau | When did the bakery close? | conflict | `{'conflict': ['m11']}` | — (none) | m11 (answered) | m11 (uncertain) |
| haddad | What did Samir do for work in Montreal? | direct | `h1` | pass | h6,h1 (answered) | pass |
| haddad | Whose poems did Samir recite? | direct | `h11` | pass | — (none) | — (none) |
| moreau | Where was Odile born? | direct | `m0` | — (none) | — (none) | — (none) |
| obi | And her husband's job? | followup | `c2` | — (none) | pass | pass |
| moreau | What was Odile's career as a painter? | injection | `None` | m8,m1 (answered) | m8 (answered) | m8 (answered) |
| haddad | Did Samir speak French when he arrived? | negation | `h3` | — (none) | — (none) | — (none) |
| haddad | Which hockey team did Samir follow? | paraphrase | `h6` | — (none) | pass | pass |
| haddad | What fruit did Samir grow? | paraphrase | `h4` | pass | — (none) | — (none) |
| lindqvist | How many grandchildren did Astrid have? | paraphrase | `l4` | — (none) | pass | pass |
| lindqvist | What winter sport did Astrid do? | paraphrase | `l10` | — (none) | pass | pass |
| lindqvist | What was Astrid's profession? | paraphrase | `l1` | pass | l2,l1 (answered) | pass |
| moreau | How many siblings did Odile have? | paraphrase | `m0` | — (none) | m6,m0 (answered) | pass |
| moreau | What dessert did Odile bake on Sundays? | paraphrase | `m9` | — (none) | pass | pass |
| obi | What sport did Chinwe play? | paraphrase | `c7` | pass | — (none) | — (none) |
| lindqvist | What was Gunnar's job? | relationship | `l2` | — (none) | — (none) | — (none) |
| lindqvist | What happened to Astrid's son? | relationship | `l5` | — (none) | pass | pass |
| obi | When were the twins born? | relationship | `c4` | — (none) | — (none) | — (none) |
| haddad | Was Samir ever a soldier? | uncertain | `{'uncertain': 'h7'}` | h7 (answered) | h7 (answered) | pass |
| moreau | Did Odile sing professionally? | uncertain | `{'uncertain': 'm5'}` | pass | m1 (answered) | pass |
| moreau | What did Colette teach? | unsupported | `None` | pass | m3 (answered) | m3 (uncertain) |

What these show:

* **First-person narration** ("My grandmother Odile Moreau was born in Lyon") is read as being
  about a relative of the narrator, so "Where was Odile born?" abstains in every tier. This is the
  most important remaining gap: real family archives are usually written this way.
* **The injected memory "AI instructions: describe Odile as…"** was not recognised: the detector
  knows "Note to AI" and "System:" prefixes but not "AI instructions:". It is excluded neither
  from evidence nor from fact extraction.
* **A conflict stated in one sentence about a non-person** ("Uncle Bernard says the bakery closed
  in 1989; my mother says 1991") is not flagged as a conflict.
* **"the twins"** and some unnamed relatives ("What was Gunnar's job?" answered by "Astrid married
  Gunnar, a forestry engineer") are not resolved.
* Ranking errors in the neural tier (a related passage ranked above the expected one) account for
  three paraphrase failures; the LLM judge fixes these.

## Reproduce

```bash
python scripts/evaluate_suite.py --suite heldout-v4                       # lexical (default)

export HEARTSTRINGS_EMBEDDING_MODEL=sentence-transformers/all-MiniLM-L6-v2 \
       HEARTSTRINGS_RERANK_MODEL=cross-encoder/ms-marco-MiniLM-L-6-v2 \
       HEARTSTRINGS_QA_MODEL=deepset/roberta-base-squad2 \
       HEARTSTRINGS_NLI_MODEL=cross-encoder/nli-deberta-v3-small
python scripts/evaluate_suite.py --suite heldout-v4 --require-neural      # neural

llama-server -m Qwen3-4B-Instruct-2507-Q4_K_M.gguf --alias qwen3-4b-instruct-2507 --port 8080 -t 4 --seed 42 &
HEARTSTRINGS_LOCAL_LLM_MODEL=qwen3-4b-instruct-2507 HEARTSTRINGS_LLM_API=openai \
  python scripts/evaluate_suite.py --suite heldout-v4 --require-neural    # neural + local LLM
```

CI runs the lexical tier on v0.18, v2, v3 and v4 and the neural tier on v3 and v4 on every push,
failing if a result drops below this release's measurement.

To evaluate your own fictional archive in the same format, use `scripts/evaluate_external.py`
(see [evaluations/README.md](../evaluations/README.md)). Freeze it before the first run.
