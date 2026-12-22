# Changelog

## v0.1.1 - 2026-12-22

No behaviour change.

- System card: intended use, what is out of scope, how it can fail, evaluation and human oversight.
- `aief check --strict` in CI, so the repository is held to the portfolio's engineering standards.

## v0.1.0 - 2026-12-03
- First public version: `aibench` (seven-tower AI cost taxonomy with run/change, submission validation with errors and warnings, currency normalisation, eight unit-cost KPIs, peer P25/median/P75 with a minimum-contributor rule, three output scopes, Markdown and JSON reports, seeded synthetic peer group).
- `aibench import-gateway`: consumption and requests from governed-llm-gateway chargeback CSVs.
- `benchmark-brief` Claude skill v0.1.0: drafts a participant or peer brief from one file, DRAFT only.
- 28 unit tests, 12 brief eval cases, 16 adversarial briefs from the independent review, CI workflow.
