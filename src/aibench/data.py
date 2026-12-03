"""Load configuration and submissions; generate a seeded synthetic peer group."""
from __future__ import annotations

import json
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CONFIG = ROOT / "config"


def load_json(path: Path | str) -> dict:
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def load_config(config_dir: Path | str = CONFIG) -> dict:
    d = Path(config_dir)
    return {
        "taxonomy": load_json(d / "taxonomy.json"),
        "kpis": load_json(d / "kpis.json")["kpis"],
        "benchmark": load_json(d / "benchmark.json"),
        "fx": load_json(d / "fx.json"),
    }


def load_submissions(folder: Path | str) -> list[dict]:
    """Every *.json in the folder is one submission. Unreadable files become error entries."""
    subs = []
    for path in sorted(Path(folder).glob("*.json")):
        try:
            sub = load_json(path)
            if not isinstance(sub, dict):
                raise ValueError("not a JSON object")
        except (OSError, ValueError) as exc:
            sub = {"participant": path.stem, "_load_error": f"unreadable file: {exc.__class__.__name__}"}
        sub["_file"] = path.name
        subs.append(sub)
    return subs


# ----------------------------------------------------------------------------- synthetic data

# Eight fictional participants. Each tuple: id, currency, employees, size of the AI programme (0-1),
# licence model (share of staff with seats), and a quirk that the example is meant to show.
PROFILES = [
    ("PT-01", "EUR", 4200, 0.55, 0.30, None),
    ("PT-02", "USD", 2600, 0.80, 0.45, None),
    ("PT-03", "EUR", 1800, 0.35, 0.20, "no-production-use-cases"),
    ("PT-04", "GBP", 3100, 0.60, 0.35, None),
    ("PT-05", "CHF", 950, 0.45, 0.60, "no-production-use-cases"),
    ("PT-06", "EUR", 5400, 0.90, 0.25, "outlier-consumption"),
    ("PT-07", "USD", 2200, 0.50, 0.40, "active-users-exceed-staff"),
    ("PT-08", "EUR", 1500, 0.40, 0.50, "no-production-use-cases"),
]


def _r(rng: random.Random, lo: float, hi: float) -> float:
    return rng.uniform(lo, hi)


def generate(seed: int = 2025, fiscal_year: int = 2025, fx: dict | None = None) -> list[dict]:
    """Return synthetic submissions. Amounts are in each participant's own currency."""
    rng = random.Random(seed)
    fx = fx or load_json(CONFIG / "fx.json")
    rates = fx["eur_per_unit"]
    subs = []
    for pid, cur, staff, scale, seat_share, quirk in PROFILES:
        to_local = 1.0 / rates[cur]
        seats = int(staff * seat_share)
        mau = int(seats * _r(rng, 0.55, 0.92))
        requests = int(mau * _r(rng, 900, 2400))
        uc_prod = 0 if quirk == "no-production-use-cases" else int(2 + scale * _r(rng, 4, 9))
        uc_pilot = int(3 + scale * _r(rng, 3, 10))
        fte = round(staff * scale * _r(rng, 0.0025, 0.0045), 1)
        eur = {
            ("people", "run"): fte * 0.55 * _r(rng, 88000, 112000),
            ("people", "change"): fte * 0.45 * _r(rng, 88000, 112000),
            ("licences", "run"): seats * _r(rng, 300, 380),
            ("consumption", "run"): requests * _r(rng, 0.0040, 0.0090),
            ("platform", "run"): staff * scale * _r(rng, 35, 70),
            ("platform", "change"): staff * scale * _r(rng, 15, 40),
            ("data", "change"): staff * scale * _r(rng, 10, 30),
            ("assurance", "run"): staff * scale * _r(rng, 6, 18),
            ("enablement", "change"): staff * _r(rng, 8, 22),
        }
        if quirk == "outlier-consumption":
            eur[("consumption", "run")] *= 6
        it_spend_eur = staff * _r(rng, 9000, 15000)
        lines = [
            {"tower": t, "nature": n, "amount": round(v * to_local, 0)}
            for (t, n), v in eur.items()
        ]
        sub = {
            "participant": pid,
            "fiscal_year": fiscal_year,
            "currency": cur,
            "profile": {"employees": staff, "it_spend": round(it_spend_eur * to_local, 0)},
            "volumes": {
                "paid_seats": seats,
                "monthly_active_users": mau,
                "requests": requests,
                "use_cases_production": uc_prod,
                "use_cases_pilot": uc_pilot,
            },
            "cost_lines": lines,
            "notes": "",
        }
        if quirk == "active-users-exceed-staff":
            sub["volumes"]["monthly_active_users"] = staff + 340
            sub["notes"] = "Active users counted from sign-in logs, including external partners."
        if quirk == "no-production-use-cases":
            sub["notes"] = "All AI use cases are still pilots this year."
        if quirk == "outlier-consumption":
            sub["notes"] = "Large document-processing batch in Q3 billed per token."
        subs.append(sub)
    return subs


def write_submissions(subs: list[dict], out: Path | str) -> None:
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    for sub in subs:
        (out / f"{sub['participant']}.json").write_text(
            json.dumps(sub, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
        )
