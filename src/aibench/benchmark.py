"""Normalise submissions to the base currency, compute unit-cost KPIs and peer statistics.

Confidentiality rules (enforced here, not left to the report writer):
- a peer statistic is published only when at least `min_contributors` participants contribute to it;
- only P25, median and P75 are published, never a minimum, maximum or any single participant's value;
- a participant's own value appears only in that participant's own file.
"""
from __future__ import annotations

import re
import statistics

from .validate import validate

BANDS = ("below P25", "P25 to median", "median to P75", "above P75")


def totals_eur(sub: dict, rates: dict) -> dict:
    """Totals in EUR by tower and by nature. Assumes the submission passed validation."""
    rate = rates[sub["currency"]]
    by_tower: dict[str, float] = {}
    by_nature: dict[str, float] = {}
    for line in sub["cost_lines"]:
        eur = line["amount"] * rate
        by_tower[line["tower"]] = by_tower.get(line["tower"], 0.0) + eur
        by_nature[line["nature"]] = by_nature.get(line["nature"], 0.0) + eur
    return {
        "total": sum(by_tower.values()),
        "by_tower": by_tower,
        "by_nature": by_nature,
        "it_spend": sub["profile"]["it_spend"] * rate,
    }


def kpi_values(sub: dict, tot: dict) -> dict[str, float | None]:
    """Each KPI's value for one participant, or None when its denominator is missing or zero."""
    v = sub.get("volumes") or {}
    t = tot["by_tower"]
    total = tot["total"]
    employees = sub["profile"]["employees"]

    def div(a, b):
        return a / b if b else None

    mau = v.get("monthly_active_users") or 0
    seats = v.get("paid_seats") or 0
    requests = v.get("requests") or 0
    prod = v.get("use_cases_production") or 0
    delivery = sum(t.get(k, 0.0) for k in ("people", "consumption", "platform", "data", "assurance"))
    vals = {
        "K1": div(total * 100, tot["it_spend"]),
        "K2": div(total, employees),
        "K3": div((t.get("licences", 0.0) + t.get("consumption", 0.0)) / 12, mau),
        "K4": div(mau * 100, seats),
        "K5": div(t.get("consumption", 0.0) * 1000, requests),
        "K6": div(delivery, prod),
        "K7": div(t.get("assurance", 0.0) * 100, total),
        "K8": div(tot["by_nature"].get("run", 0.0) * 100, total),
    }
    return {k: (round(x, 2) if x is not None else None) for k, x in vals.items()}


def peer_stats(values: list[float], min_n: int) -> dict:
    n = len(values)
    if n < min_n:
        return {"status": "suppressed", "n": n, "reason": f"fewer than {min_n} contributors"}
    q = statistics.quantiles(values, n=4, method="inclusive")
    return {"status": "published", "n": n, "p25": round(q[0], 2), "median": round(q[1], 2), "p75": round(q[2], 2)}


def position(value: float | None, stats: dict) -> tuple[str | None, float | None]:
    if value is None or stats.get("status") != "published":
        return None, None
    p25, med, p75 = stats["p25"], stats["median"], stats["p75"]
    if value < p25:
        band = BANDS[0]
    elif value <= med:
        band = BANDS[1]
    elif value <= p75:
        band = BANDS[2]
    else:
        band = BANDS[3]
    diff = round((value - med) / med * 100, 1) if med else None
    return band, diff


def run(subs: list[dict], cfg: dict) -> dict:
    """Validate, normalise and benchmark. Returns the coordinator's full result."""
    bench = cfg["benchmark"]
    rates = cfg["fx"]["eur_per_unit"]
    min_n = bench["min_contributors"]
    towers = cfg["taxonomy"]["towers"]

    parts: dict[str, dict] = {}
    for i, sub in enumerate(subs, 1):
        raw = str(sub.get("participant", ""))
        pid = raw if re.fullmatch(r"PT-\d{2}", raw) else f"INVALID-{i:02d}"
        findings = validate(sub, cfg)
        if pid in parts:
            pid = f"{pid}-DUPLICATE-{i:02d}"
            findings.append({"level": "error", "code": "duplicate-participant",
                             "message": "Another submission already uses this participant code."})
        entry = {"status": "excluded" if any(f["level"] == "error" for f in findings) else "included",
                 "findings": findings, "file": sub.get("_file"), "notes": sub.get("notes", "")}
        if entry["status"] == "included":
            tot = totals_eur(sub, rates)
            entry["totals_eur"] = {
                "total": round(tot["total"], 0),
                "by_tower": {k: round(tot["by_tower"].get(k, 0.0), 0) for k in towers},
                "run": round(tot["by_nature"].get("run", 0.0), 0),
                "change": round(tot["by_nature"].get("change", 0.0), 0),
            }
            entry["kpis"] = kpi_values(sub, tot)
            entry["mix_pct"] = {k: round(tot["by_tower"].get(k, 0.0) * 100 / tot["total"], 2) if tot["total"] else None
                                for k in towers}
        parts[pid] = entry

    included = [p for p in parts.values() if p["status"] == "included"]
    kpi_stats = {}
    for k in cfg["kpis"]:
        vals = [p["kpis"][k["id"]] for p in included if p["kpis"][k["id"]] is not None]
        kpi_stats[k["id"]] = peer_stats(vals, min_n)
    mix_stats = {}
    for t in towers:
        vals = [p["mix_pct"][t] for p in included if p["mix_pct"][t] is not None]
        mix_stats[t] = peer_stats(vals, min_n)

    factor = bench["outlier_factor"]
    for pid, p in parts.items():
        if p["status"] != "included":
            continue
        p["positions"] = {}
        for k in cfg["kpis"]:
            kid = k["id"]
            value = p["kpis"][kid]
            stats = kpi_stats[kid]
            band, diff = position(value, stats)
            p["positions"][kid] = {"band": band, "diff_vs_median_pct": diff}
            if band and stats["p75"] and (value > stats["p75"] * factor or value < stats["p25"] / factor):
                p["findings"].append({"level": "warning", "code": f"outlier-{kid}",
                                      "message": f"{k['name']} is far outside the peer range: please confirm the figures behind it."})
    return {
        "cycle": bench["cycle"],
        "base_currency": bench["base_currency"],
        "fx_source": cfg["fx"]["source"],
        "min_contributors": min_n,
        "group": {"submitted": len(parts), "included": len(included), "excluded": len(parts) - len(included)},
        "kpi_stats": kpi_stats,
        "mix_stats": mix_stats,
        "participants": parts,
    }
