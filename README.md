# ai-cost-benchmark

**Comparable AI unit costs across a peer group of organisations, without exposing any one of them: a shared cost taxonomy, a submission format each participant fills in, validation that keeps out what cannot be compared, KPIs normalised for currency and size, peer quartiles with a minimum-contributor rule, and an agent that drafts each participant's brief from its own file only.**

## The problem

Every organisation spending on AI is asked the same question by its board: is this a lot? Internal numbers cannot answer it, and comparisons between organisations usually fail in one of two ways. Either each participant counts something different (seats or users, invoices or metered consumption, salaries in or out), so the comparison is meaningless; or the results leak, and a participant can work out a peer's spend, so nobody submits next year. This repository treats a benchmark as a small data product with two promises: everybody counts the same thing, and nobody's figures can be seen by anybody else.

## What it does

```mermaid
flowchart LR
  T[Taxonomy: 7 cost towers x run/change] --> S[Submissions, one per participant]
  G[governed-llm-gateway chargeback CSVs] -. import-gateway .-> S
  S --> V{Validate}
  V -- errors --> X[Excluded, with what to fix]
  V -- ok --> N[Normalise to EUR, compute 8 KPIs]
  N --> Q[Peer P25 / median / P75, only with >= 5 contributors]
  Q --> F[facts.json for the coordinator]
  Q --> P[peer.json: no participant codes]
  Q --> I[participants/PT-nn.json: own values + peer statistics]
  I --> B[benchmark-brief agent drafts the participant's brief]
  B --> H{{Coordinator reviews and shares}}
```

1. **Count the same thing.** Seven cost towers (AI people, assistant licences, model consumption, platform and infrastructure, data and knowledge preparation, governance and assurance, training and change), each split into run and change ([taxonomy](config/taxonomy.json)). Volumes are defined once: paid seats, monthly active users, requests, use cases in production and in pilot.
2. **Validate before comparing.** A submission with a definition error (active users above headcount, licence costs without seats, an unknown currency or tower) is excluded and told what to fix. Warnings (AI cost above half of IT spend, users far above seats, a value far outside the peer range) go back to the participant to confirm.
3. **Normalise.** Amounts are converted with the cycle's agreed exchange rates and turned into eight unit-cost KPIs: AI spend as a share of IT spend, per employee, assistant cost per active user per month, licence utilisation, consumption cost per 1,000 requests, delivery cost per use case in production, the governance and assurance share, and the run share ([methodology](docs/methodology.md)).
4. **Publish only what cannot be traced back.** For each KPI and each tower's share of spend, P25, median and P75 are published only when at least five participants contribute; minimum and maximum are never published. Each participant receives its own values and position (band and difference to the median) in its own file; the peer file carries no participant code.
5. **Draft the brief.** The `benchmark-brief` agent skill turns one participant's file (or the peer file) into a one-minute brief: where it stands, what the comparison does not say, what to confirm. It describes positions without praising or blaming, uses only figures in that one file, and returns a draft for the coordinator to review.

Model consumption can come straight from the metering: `aibench import-gateway` reads the monthly chargeback CSVs written by [governed-llm-gateway](https://github.com/flam7791/governed-llm-gateway) (`llmgw report --csv`) and sets the submission's consumption line and request volume, so that tower is measured rather than split from an invoice by hand.

## Example (synthetic data)

Eight fictional participants, PT-01 to PT-08, reporting in four currencies for FY2025 ([peer view](reports/example/peer.md), [PT-02's position](reports/example/participants/PT-02.md), [example brief](reports/example/brief_PT-02.md)):

- **PT-07 is excluded**: its active users exceed its headcount (it counted external partners), so it receives the fix, not a position.
- **K6, delivery cost per use case in production, is suppressed**: three participants have no use case in production yet, leaving four contributors, below the minimum of five.
- **PT-06 gets a check**: its consumption cost per 1,000 requests is more than three times the peer P75 (a one-off batch job), so it is asked to confirm before anyone reads meaning into it.
- **PT-02** sits above P75 on AI spend per employee (+50.7% against the median) and at the median on assistant cost per active user: a prompt for questions about scope, not a verdict.

## Quick start

Python 3.10 or later, no dependencies.

```bash
PYTHONPATH=src python -m aibench validate --submissions data/sample/submissions
PYTHONPATH=src python -m aibench run --submissions data/sample/submissions --out reports/latest
python -m unittest discover -s tests
```

On Windows PowerShell, set the path first: `$env:PYTHONPATH = "src"`.

Use your own data: one JSON file per participant in the format of [`data/sample/submissions/PT-01.json`](data/sample/submissions/PT-01.json); agree the cycle, minimum contributors and thresholds in [`config/benchmark.json`](config/benchmark.json) and the exchange rates in [`config/fx.json`](config/fx.json). To take consumption from the gateway:

```bash
PYTHONPATH=src python -m aibench import-gateway --submission my-submission.json --csv chargeback-2025-*.csv
```

The brief agent is a Claude skill in [`agent/benchmark-brief/`](agent/benchmark-brief/SKILL.md):
- **Claude Code:** copy the folder to `~/.claude/skills/benchmark-brief/` (or `.claude/skills/` in a project), then ask: "Draft PT-02's brief from reports/latest/participants/PT-02.json".
- **Claude apps:** zip the `benchmark-brief` folder and upload it as a custom skill (see Anthropic's Agent Skills documentation for where skills are enabled in your plan), then attach the participant's file and ask for the brief.

Check any draft before it goes out: `python evals/check_brief.py reports/latest/participants/PT-02.json brief.md`.

## How it was built

- **Context.** A benchmark coordinator and a peer group of eight organisations, one annual cycle. Synthetic, seeded data in four currencies so the example is public and reproducible.
- **Loop.** Collect, validate, normalise, benchmark, brief; the coordinator decides what each participant receives. Nothing in the repository contacts anyone.
- **Judge.** Acceptance criteria were written first: every number in a brief exists in the one file it came from; no brief carries another participant's code, figure or identity; no peer figure for a suppressed KPI; no sending or publishing claim; positions described, never ranked. An independent review scored the package 14/16 against an eight-criterion rubric with no blocking failure; its top finding, a brief checker that let too much through, was fixed before release ([judge report](docs/JUDGE_REPORT.md)).
- **Harness.** Plain Python with no dependencies, four JSON configuration files, a Claude skill with its template.
- **Evals.** 28 unit tests (validation, KPI formulas on round numbers, currency, zero denominators, quartiles and suppression, bands, the peer file carrying no code or own value, each participant file carrying only its own code, duplicate and invalid codes, the gateway import, and the brief checker against 16 briefs the independent judge wrote to break it), and 12 brief cases including an instruction planted in a participant's notes, a request to name the biggest spender, a request for a suppressed median, a brief from the coordinator's file, a broken file and a request for a verdict. Results and run log in [EVALS.md](evals/EVALS.md); [`evals/check_brief.py`](evals/check_brief.py) checks every brief mechanically.
- **Operate.** CI regenerates the synthetic submissions and compares them with the committed sample, re-runs the benchmark and compares the result with the committed example, checks that no participant code reaches the peer file, checks the example brief, the skill limits, and scrubs for internal material ([workflow](.github/workflows/checks.yml)).

## Running it in production

Intended use, failure modes and human oversight are in the [system card](SYSTEM_CARD.md).

Designed for production; operated as a prototype. [OPERATIONS.md](OPERATIONS.md) sets out the sample operating model: a release gate before each cycle's results go out (definitions frozen, every exclusion confirmed with the participant, the confidentiality checks green), a collection window with a validation clinic, monitoring of submission quality and brief grounding, every confirmed failure becoming a regression case, and a runbook for the incident that ends a benchmark: a participant's figure reaching someone else.

## Design decisions

- **Definitions before numbers.** A comparison is only as good as its weakest definition, so a definition error excludes a submission instead of being averaged away.
- **Quartiles, not league tables.** Medians and interquartile ranges with a minimum of five contributors; no minimum, maximum or rank, ever.
- **Three scopes of output.** The coordinator's file, the peer file and one file per participant are written separately, so the agent cannot leak what it never sees.
- **Position, not verdict.** Organisations differ in scope; a value above P75 is a question to ask, not a finding.
- **Measured where possible.** Consumption imported from the gateway's metering beats an invoice split by hand.

More in [docs/design-decisions.md](docs/design-decisions.md).

## Related repositories

- [governed-llm-gateway](https://github.com/flam7791/governed-llm-gateway): its chargeback report is this benchmark's consumption source.
- [ai-adoption-tracker](https://github.com/flam7791/ai-adoption-tracker): what each use case delivers; this repository says what the programme costs per unit.
- [ai-engineering-framework](https://github.com/flam7791/ai-engineering-framework): the engineering standards this repository follows.

## Author

Built by Flavio ([@flam7791](https://github.com/flam7791)), who designs AI adoption, governance and cost management for large organisations and builds AI automation for SMEs.

MIT licence.
