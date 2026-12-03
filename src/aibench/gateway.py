"""Import model consumption from governed-llm-gateway chargeback CSVs into a submission.

`llmgw report --month YYYY-MM --csv chargeback.csv` writes one row per team and model with
`requests` and `cost_usd` (https://github.com/flam7791/governed-llm-gateway). Twelve monthly files
give the year's consumption line and request volume, so the benchmark's consumption figures come
from the metering itself rather than from an invoice split by hand.
"""
from __future__ import annotations

import csv
from pathlib import Path

REQUIRED = {"team", "model", "requests", "cost_usd"}


class ImportError_(ValueError):
    pass


def read_chargeback(paths: list[Path | str]) -> dict:
    """Sum requests and cost_usd across files. Months are counted from the files given."""
    requests = 0
    cost = 0.0
    for path in paths:
        with open(path, newline="", encoding="utf-8") as fh:
            reader = csv.DictReader(fh)
            missing = REQUIRED - set(reader.fieldnames or [])
            if missing:
                raise ImportError_(f"{Path(path).name}: not a gateway chargeback CSV (missing {', '.join(sorted(missing))})")
            for row in reader:
                try:
                    requests += int(row["requests"] or 0)
                    cost += float(row["cost_usd"] or 0)
                except ValueError as exc:
                    raise ImportError_(f"{Path(path).name}: non-numeric requests or cost_usd") from exc
    return {"files": len(paths), "requests": requests, "cost_usd": round(cost, 4)}


def apply(sub: dict, usage: dict, rates: dict) -> dict:
    """Replace the submission's run consumption line and request volume with the gateway's figures."""
    cur = sub["currency"]
    amount = round(usage["cost_usd"] * rates["USD"] / rates[cur], 2)
    lines = [l for l in sub.get("cost_lines", []) if not (l.get("tower") == "consumption" and l.get("nature") == "run")]
    lines.append({"tower": "consumption", "nature": "run", "amount": amount,
                  "source": f"governed-llm-gateway chargeback, {usage['files']} monthly file(s)"})
    sub = {**sub, "cost_lines": lines, "volumes": {**(sub.get("volumes") or {}), "requests": usage["requests"]}}
    return sub
