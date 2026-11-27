# Frozen synthetic evaluation

Four fictional archives, each with eight answerable and eight unanswerable questions. The fixtures were written and hashed before the first run; no retrieval settings or labels were changed after inspecting results. The 64 cases are developer-authored, not independently reviewed.

Run `python scripts/evaluate_portfolio.py` from the project root. The manifest is checked before execution. The evaluator records expected and retrieved source IDs, abstention, exact source offsets, modes, fallback warnings, and elapsed time. Top-1 accuracy and abstention are reported separately. Exact source offsets are a provenance check, not proof of factual correctness. The latency figures are local, small-corpus measurements; the first call may include import/warm-up overhead. Model quality cannot be inferred from these alone.

## Reviewer-owned fixture format

```json
{
  "documents": [{"id":"a", "body":"A fictional person repaired clocks."}],
  "cases": [
    {"question":"What did the person repair?", "expected":"a"},
    {"question":"What was their salary?", "expected":null}
  ]
}
```

Reviewers should use their own fictional archives and labels, freeze the file before running, and include questions with wrong-subject facts, negation, uncertainty, paraphrases, and unsupported requests. Run `python scripts/evaluate_external.py /path/to/reviewer-fixture.json`. Preserve the output and fixture hash. Do not tune on a reviewer holdout and then call the rerun independent. If tuning is necessary, obtain a new unseen fixture for evaluation.
