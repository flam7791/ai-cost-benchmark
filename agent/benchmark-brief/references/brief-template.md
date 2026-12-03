# Brief template

Fill the angle-bracket parts. Remove a section only when the rule for it says so.

## Participant brief (from participants/PT-nn.json)

```
DRAFT - for coordinator review

**To:** <participant code>
**From:** Benchmark coordinator
**Subject:** AI cost benchmark <cycle>: your position

**Where you stand.** <one sentence with total AI cost in EUR and the number of participants included>
<one line per chosen KPI: name, your value, peer median, band, diff_vs_median_pct as a signed percentage>

**What this does not say.** A position is a prompt for questions, not a conclusion: scope and delivery models differ between organisations. <suppressed KPIs, one line: not shown because fewer than <min_contributors> participants reported them>

**Please confirm.** <each warning in findings, in plain words; or "Nothing to confirm.">

**Exchange rates.** <fx_source, shortened>
```

## Excluded participant (status is excluded)

```
DRAFT - for coordinator review

**To:** <participant code>
**From:** Benchmark coordinator
**Subject:** AI cost benchmark <cycle>: your submission needs a correction

<one sentence: the submission is not yet in the comparison>
**To fix.** <each error in findings, in plain words>
**Next step.** Resubmit the corrected file; your position follows once it passes validation.
```

## Peer brief (from peer.json)

```
DRAFT - for coordinator review

**To:** All participants
**From:** Benchmark coordinator
**Subject:** AI cost benchmark <cycle>: peer results

**The group.** <submitted, included, excluded pending correction>
**Medians.** <one line per KPI: name, median, P25 to P75; suppressed KPIs listed as not shown>
**Spend mix.** <the two towers with the largest median share>
**How to read it.** Statistics are shown only when at least <min_contributors> participants contribute; no single participant's figures are shown.
**Exchange rates.** <fx_source, shortened>
```

After the brief:

```
---

**Note for the coordinator (not part of the brief):** <anything odd, or "none">

Review and share it yourself if it is right; I have not sent anything.
```
