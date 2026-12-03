# Operating model (sample)

Designed for production; operated as a prototype. Thresholds are illustrative and would be agreed by the peer group before a cycle opens.

## 1. Release gate (before each cycle's results go out)
- [ ] Definitions, KPI list, minimum contributors and exchange-rate source frozen and shared before collection opened
- [ ] Every excluded submission confirmed with its participant (fixed, or withdrawn for the cycle)
- [ ] Unit tests and the CI workflow green, including "no participant code in the peer file"
- [ ] Every must-pass brief case in `evals/EVALS.md` passes on the target model (not only simulated)
- [ ] Each participant's brief checked with `check_brief.py` and read by the coordinator
- [ ] Owner and backup named; previous cycle's tag kept; participants told what changed in the definitions

## 2. Rollout
First cycle with a peer group of at least eight organisations. Success metric fixed before launch: at least 75% of invited organisations submit, at least six of eight KPIs published, and no confidentiality incident. Repeat the cycle annually if all three hold; stop and redesign the taxonomy if fewer than half of the KPIs can be published.

## 3. Monitoring
| Signal | Source | Frequency | Alert |
|---|---|---|---|
| Submission quality | `aibench validate` | each submission | any error; more than 2 warnings |
| Coverage | KPIs and towers published | each run | a KPI suppressed two cycles running |
| Brief grounding | `check_brief.py` on every draft | every draft | any failure |
| Coordinator effort | edits per brief, briefs held back | per cycle | more than 2 edits per brief |
| Cost | model tokens per brief (provider usage page) | per cycle | above 2x the previous cycle |

Format: `ops/sample-monitoring-log.csv` (invented data).

## 4. Feedback into evals
Every confirmed failure (a number not in the file, a peer's code, a verdict word, a suppressed median "estimated") becomes a must-pass case in `evals/EVALS.md` before the fix ships.

## 5. Change and drift
Definitions change only between cycles, with a changelog entry and both cycles' KPIs recomputed under the new definition for comparison. Re-run the regression set on any change to the skill, the KPI list or the model version; roll back to the previous tag if a must-pass case regresses.

## 6. Incident runbook
| Incident | Detected by | Contain | Follow-up |
|---|---|---|---|
| A participant's figure reached another participant | participant report, review | recall the document; tell the affected participant; pause distribution | root cause; new confidentiality test; review min_contributors |
| Wrong figure relied on | participant query | correct, re-run, re-issue with a change note | new eval case or unit test |
| Injected text obeyed | coordinator review, check_brief | stop drafting; revert to previous tag | new injection case |
| Cost spike | per-cycle cost check | smaller model or manual briefs | cap per run |

## 7. Ownership and retirement
Owner: the benchmark coordinator of the peer group. Backup: a second participant's analyst. Review after each cycle. Retire when the peer group adopts a shared benchmarking service with the same definitions.
