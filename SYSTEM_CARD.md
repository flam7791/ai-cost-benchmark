# System card: ai-cost-benchmark

| | |
|---|---|
| Type | Peer benchmark of AI unit costs with confidentiality rules in code |
| Model | The code is deterministic, has no dependencies, makes no model or network call and runs offline. The optional Claude skill `agent/benchmark-brief` drafts a one-minute brief from a single file. |
| Stage | Prototype on synthetic data; [OPERATIONS.md](OPERATIONS.md) is a sample operating model |

## Intended use

Let organisations compare AI unit costs on shared definitions without any of them being exposed.

## Out of scope

- Ranking, praising or blaming a participant
- Publishing a figure with fewer than five contributors, or any minimum or maximum
- Auditing what participants submit

## Data

Eight synthetic submissions. Real submissions are commercially sensitive: the coordinator's file,
the peer file and each participant's file are written separately, so the skill never sees more than
one scope.

## How it can fail

- **A participant is identified without being named.** The checker cannot see a hint in words; the
  review's test brief A14 shows how. The coordinator reads every brief.
- **Two correct figures are swapped.** The checker does not catch A15, where a participant's value
  and the median change places.
- **Definitions drift between participants.** Definition errors exclude a submission; warnings go
  back for confirmation.

## Evaluation

28 unit tests, a reproducible end-to-end run and a check that no participant code reaches the peer
file, all in CI. Brief: 11 of 11 must-pass cases, model-run with Claude; 14 of the independent
review's 16 rule-breaking briefs are caught.

## Human oversight

The coordinator confirms exclusions, reviews each brief and decides what is sent to whom.

## Running without a commercial API

The code never needs one. The skill's instructions are plain text and can be given to a local
open-weight model, but they have been evaluated with Claude only: run the twelve cases in
`evals/EVALS.md` on the model you choose, and screen its output with `evals/check_brief.py`, before
relying on it.
