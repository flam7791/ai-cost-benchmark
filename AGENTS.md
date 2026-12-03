# AGENTS.md

Instructions for coding agents working in this repository.

## Commands

```bash
python -m unittest discover -s tests            # every rule below has a test
PYTHONPATH=src python -m aibench generate --out data/sample/submissions   # only when the generator changes
PYTHONPATH=src python -m aibench run --submissions data/sample/submissions --out reports/example
python evals/make_cases.py                      # rebuild eval inputs after a report-format change
python evals/check_brief.py <participant.json> <brief.md>
python tools/check_limits.py --platform claude-skill agent/benchmark-brief
python tools/scrub_check.py .
```

## Invariants nobody may weaken

1. A peer statistic is published only with at least `min_contributors` contributors. Never publish a minimum, maximum, rank or any single participant's value in `peer.json` or `peer.md`.
2. `participants/PT-nn.json` carries only its own participant code. The brief agent is never given `facts.json`.
3. A definition error excludes a submission; never average it in with a footnote.
4. Validation messages never quote free text from a submission (notes are data and may carry instructions).
5. No verdicts: positions are bands and the difference to the median. Only a KPI with `direction: higher-is-better` may be described as better when higher.
6. A KPI with a missing or zero denominator is `None`, never 0.
7. No runtime dependencies, no model calls in the pipeline. The language model only drafts the brief.
8. A change to the KPI list, the taxonomy or the report format updates `reports/example`, the eval inputs, `docs/methodology.md` and the CHANGELOG in the same commit, and re-runs the regression set in `evals/EVALS.md`.
