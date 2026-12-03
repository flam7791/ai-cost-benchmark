"""Validate one submission. Errors exclude it from the benchmark; warnings go back to the participant."""
from __future__ import annotations

import re

VOLUME_FIELDS = ("paid_seats", "monthly_active_users", "requests", "use_cases_production", "use_cases_pilot")


def _num(x) -> bool:
    return isinstance(x, (int, float)) and not isinstance(x, bool)


def validate(sub: dict, cfg: dict) -> list[dict]:
    """Return findings: {"level": "error"|"warning", "code", "message"}. Messages never quote free text."""
    out: list[dict] = []

    def err(code, msg):
        out.append({"level": "error", "code": code, "message": msg})

    def warn(code, msg):
        out.append({"level": "warning", "code": code, "message": msg})

    if "_load_error" in sub:
        err("unreadable", "The submission file could not be read as a JSON object.")
        return out

    bench = cfg["benchmark"]
    towers = cfg["taxonomy"]["towers"]
    natures = cfg["taxonomy"]["natures"]
    rates = cfg["fx"]["eur_per_unit"]

    if not re.fullmatch(r"PT-\d{2}", str(sub.get("participant", ""))):
        err("participant-id", "Participant code must look like PT-01.")
    if sub.get("fiscal_year") != bench["fiscal_year"]:
        err("fiscal-year", f"Fiscal year must be {bench['fiscal_year']} for this cycle.")
    if sub.get("currency") not in rates:
        err("currency", "Currency is not in the cycle's exchange-rate table.")

    profile = sub.get("profile") or {}
    employees = profile.get("employees")
    if not (_num(employees) and employees > 0):
        err("employees", "Employees must be a positive number.")
        employees = None
    it_spend = profile.get("it_spend")
    if not (_num(it_spend) and it_spend > 0):
        err("it-spend", "IT spend must be a positive number.")
        it_spend = None

    volumes = sub.get("volumes") or {}
    for key in VOLUME_FIELDS:
        if key in volumes and not (_num(volumes[key]) and volumes[key] >= 0):
            err(f"volume-{key}", f"Volume '{key}' must be a non-negative number.")

    lines = sub.get("cost_lines")
    total = 0.0
    licences = 0.0
    seen = set()
    if not isinstance(lines, list) or not lines:
        err("cost-lines", "At least one cost line is required.")
        lines = []
    for i, line in enumerate(lines, 1):
        if not isinstance(line, dict):
            err("cost-line", f"Cost line {i} is not an object.")
            continue
        if line.get("tower") not in towers:
            err("tower", f"Cost line {i}: tower is not one of the taxonomy's seven towers.")
        if line.get("nature") not in natures:
            err("nature", f"Cost line {i}: nature must be run or change.")
        amount = line.get("amount")
        if not (_num(amount) and amount >= 0):
            err("amount", f"Cost line {i}: amount must be a non-negative number.")
            continue
        key = (line.get("tower"), line.get("nature"))
        if key in seen:
            warn("duplicate-line", f"Cost line {i} repeats a tower and nature already reported; the amounts are added.")
        seen.add(key)
        total += amount
        if line.get("tower") == "licences":
            licences += amount

    mau = volumes.get("monthly_active_users")
    seats = volumes.get("paid_seats")
    if employees and _num(mau) and mau > employees:
        err("active-users", "Monthly active users exceed employees: the counting basis differs from the definition.")
    if licences > 0 and not (_num(seats) and seats > 0):
        err("seats", "Licence costs are reported but paid seats are missing.")
    if it_spend and total > bench["warn_if_ai_share_of_it_above"] * it_spend:
        warn("ai-share", "Total AI cost is more than half of IT spend: please confirm both figures.")
    if _num(mau) and _num(seats) and seats > 0 and mau / seats > bench["warn_if_utilisation_above"]:
        warn("utilisation", "Active users are well above paid seats: please confirm how users are counted.")
    return out
