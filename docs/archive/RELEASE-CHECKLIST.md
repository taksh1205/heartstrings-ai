# Release checklist

## Local evidence

- [x] Run all SQLite tests including available real media dependencies.
- [x] Run API demo and real HTTP acceptance.
- [x] Validate JavaScript syntax.
- [x] Preserve original retrieval regression and record new challenge failures.
- [x] Record blocked live-model probes separately from passing contract tests.

## Private GitHub staging (not yet executed)

1. Create a private repository and commit the extracted source. Do not commit real family data, keys, model weights or local database files.
2. Run **Portfolio verification** on the commit. Require every job to pass, including the actual PostgreSQL/pgvector tests, container/Compose and browser. Save artifacts and commit SHA. Do not treat a skipped database check as a pass.
3. Run **Optional live AI acceptance** manually on the same SHA. Confirm all four actual inference probes pass and retain resolved model revisions. This is functional verification, not a general model-quality evaluation.
4. Review dependency and source licenses before choosing a public repository license. No new license has been assigned without owner direction.
5. Run a clean installation, capture real homepage/workspace screenshots and a short demo video, and confirm links work.
6. Have another reviewer author unfamiliar evaluation cases covering subject disambiguation, negation, ambiguity and paraphrases. Publish failures and denominators. Avoid tuning and then labeling the same data independent.
7. Fix actual integration failures and rerun the affected tests. Only then claim verified integrations on the public repository. Production deployment is a separate project.

A passing CI workflow does not certify safety or production readiness. The current portfolio can be demonstrated with the default local profile, with optional integration limitations clearly disclosed.
