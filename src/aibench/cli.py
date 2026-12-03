"""aibench command line: generate, validate, run, import-gateway."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import benchmark, data, gateway, report
from .validate import validate


def _cfg(args):
    return data.load_config(args.config)


def cmd_generate(args) -> int:
    cfg = _cfg(args)
    subs = data.generate(seed=args.seed, fiscal_year=cfg["benchmark"]["fiscal_year"], fx=cfg["fx"])
    data.write_submissions(subs, args.out)
    print(f"Wrote {len(subs)} synthetic submissions to {args.out}")
    return 0


def cmd_validate(args) -> int:
    cfg = _cfg(args)
    subs = data.load_submissions(args.submissions)
    if not subs:
        print(f"No submissions found in {args.submissions}")
        return 1
    errors = 0
    for sub in subs:
        found = validate(sub, cfg)
        n_err = sum(f["level"] == "error" for f in found)
        errors += n_err
        label = "EXCLUDED" if n_err else "ok"
        print(f"{sub.get('_file')}: {label} ({n_err} error(s), {len(found) - n_err} warning(s))")
        for f in found:
            print(f"  {f['level']}: {f['code']}: {f['message']}")
    return 1 if errors and args.strict else 0


def cmd_run(args) -> int:
    cfg = _cfg(args)
    subs = data.load_submissions(args.submissions)
    if not subs:
        print(f"No submissions found in {args.submissions}")
        return 1
    result = benchmark.run(subs, cfg)
    report.write_all(result, cfg, args.out)
    g = result["group"]
    published = sum(s["status"] == "published" for s in result["kpi_stats"].values())
    print(f"{g['included']} of {g['submitted']} submissions included; {published} of {len(cfg['kpis'])} KPIs published. "
          f"Reports in {args.out}")
    return 0


def cmd_import_gateway(args) -> int:
    cfg = _cfg(args)
    sub = data.load_json(args.submission)
    if sub.get("currency") not in cfg["fx"]["eur_per_unit"]:
        print("The submission's currency is not in the exchange-rate table.")
        return 1
    try:
        usage = gateway.read_chargeback(args.csv)
    except (OSError, gateway.ImportError_) as exc:
        print(f"Import failed: {exc}")
        return 1
    new = gateway.apply(sub, usage, cfg["fx"]["eur_per_unit"])
    out = args.out or args.submission
    Path(out).write_text(json.dumps(new, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Consumption from {usage['files']} file(s): {usage['requests']} requests, USD {usage['cost_usd']:,.2f}. Wrote {out}")
    if usage["files"] != 12:
        print("Note: a full fiscal year needs 12 monthly files.")
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="aibench", description=__doc__)
    ap.add_argument("--config", default=str(data.CONFIG), help="configuration folder")
    sp = ap.add_subparsers(dest="cmd", required=True)

    g = sp.add_parser("generate", help="write a seeded synthetic peer group")
    g.add_argument("--out", default="data/sample/submissions")
    g.add_argument("--seed", type=int, default=2025)
    g.set_defaults(fn=cmd_generate)

    v = sp.add_parser("validate", help="check submissions against the definitions")
    v.add_argument("--submissions", default="data/sample/submissions")
    v.add_argument("--strict", action="store_true", help="exit 1 if any submission has an error")
    v.set_defaults(fn=cmd_validate)

    r = sp.add_parser("run", help="validate, normalise, benchmark and write the three report scopes")
    r.add_argument("--submissions", default="data/sample/submissions")
    r.add_argument("--out", default="reports/latest")
    r.set_defaults(fn=cmd_run)

    i = sp.add_parser("import-gateway", help="set consumption from governed-llm-gateway chargeback CSVs")
    i.add_argument("--submission", required=True)
    i.add_argument("--csv", nargs="+", required=True, help="one chargeback CSV per month")
    i.add_argument("--out", help="write here instead of overwriting the submission")
    i.set_defaults(fn=cmd_import_gateway)

    args = ap.parse_args(argv)
    return args.fn(args)


if __name__ == "__main__":
    sys.exit(main())
