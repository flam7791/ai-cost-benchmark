# Methodology

## Scope of "AI cost"

Everything an organisation spends to deliver, run, govern and adopt AI in the fiscal year, in seven towers ([config/taxonomy.json](../config/taxonomy.json)). Each cost line is also tagged **run** (operating what is in production) or **change** (building or piloting something new). People are counted at loaded cost (salary, social charges, overhead) for the share of their time spent on AI. Licences for AI features bundled in wider suites are counted only when they are priced separately.

## Volumes

| Field | Definition |
|---|---|
| employees | Headcount (FTE) at fiscal year end |
| it_spend | Total IT operating and capital spend in the fiscal year, in the submission currency |
| paid_seats | AI assistant seats paid for at fiscal year end |
| monthly_active_users | Average over the year of distinct employees who used an AI assistant or AI application in a month. Externals are excluded, so it can never exceed employees |
| requests | Model requests in the year (from the gateway or provider metering) |
| use_cases_production / use_cases_pilot | Distinct AI use cases in production or in pilot at fiscal year end |

## KPIs

| ID | KPI | Formula | Unit |
|---|---|---|---|
| K1 | AI spend as a share of IT spend | total AI cost / IT spend x 100 | % |
| K2 | AI spend per employee | total AI cost / employees | EUR |
| K3 | Assistant cost per active user per month | (licences + consumption) / monthly active users / 12 | EUR |
| K4 | Licence utilisation | monthly active users / paid seats x 100 | % |
| K5 | Consumption cost per 1,000 requests | consumption / requests x 1000 | EUR |
| K6 | Delivery cost per use case in production | (people + consumption + platform + data + assurance) / use cases in production | EUR |
| K7 | Governance and assurance share | assurance / total AI cost x 100 | % |
| K8 | Run share | run cost / total AI cost x 100 | % |

A KPI whose denominator is missing or zero is not computed for that participant; it is not treated as zero.

## Currency

Amounts are converted to EUR with one rate per currency for the cycle ([config/fx.json](../config/fx.json)). The sample rates are placeholders; a real cycle agrees a source (for example central-bank annual averages) before collection opens. Ratios (K1, K4, K7, K8) do not depend on the rate.

## Statistics and confidentiality

- Quartiles use inclusive linear interpolation (Python `statistics.quantiles(..., method="inclusive")`).
- A statistic is published only when at least `min_contributors` (default 5) participants contribute to it.
- Only P25, median and P75 are published. Minimum, maximum, ranks and individual values are never published.
- With an odd number of contributors the median equals one participant's value. With at least five contributors and no participant codes in the peer file, it cannot be attributed.
- Each participant's file contains its own values and the peer statistics, and no other participant's code.

## Validation

Errors exclude a submission until it is corrected: unreadable file, participant code, fiscal year, currency, employees, IT spend, cost lines (tower, nature, amount), volumes, active users above employees, licence costs without seats, duplicate participant code. Warnings keep it in and ask the participant to confirm: AI cost above half of IT spend, active users above 1.2 times seats, a repeated tower and nature, and any KPI more than three times the peer P75 or below a third of P25.
