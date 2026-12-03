# Design decisions

| # | Decision | Alternatives considered | Why |
|---|---|---|---|
| D1 | A definition error excludes the submission; a warning only asks | Accept everything and footnote it | A comparison with one participant counting differently is wrong for everybody, and a footnote is not read |
| D2 | Publish P25, median and P75 with at least five contributors | Means; min and max; ranks | Means move with one outlier, min and max are one participant's figure, ranks invite league-table readings. Five is a common floor in cost benchmarking and statistical disclosure practice; it is a setting |
| D3 | Three output scopes written separately (coordinator, peer, participant) | One file filtered by the agent | An agent cannot leak what it is never given; the confidentiality rule lives in code and is tested |
| D4 | Bands and difference to median, no verdicts | "Efficient" / "high cost" labels | Scope differs between organisations; the benchmark starts a conversation, it does not end one. Only utilisation has a direction |
| D5 | Seven towers with a run/change split | A finer chart of accounts | Participants can fill seven towers from their ledgers in an afternoon; a finer split lowers response rates more than it adds insight |
| D6 | Consumption imported from gateway metering when available | Invoices only | Metered requests and cost are consistent with the K5 denominator; invoices often bundle months and services |
| D7 | No dependencies, no model calls in the pipeline | A notebook or a BI tool | Runs anywhere, reproducible in CI; the language model is used only to draft the brief, where language helps |
| D8 | The brief agent returns a draft for the coordinator | Send briefs automatically | Results go to other organisations; a person checks every brief before it leaves |
