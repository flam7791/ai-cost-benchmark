import copy
import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "evals"))

from aibench import benchmark, data, gateway, report  # noqa: E402
from aibench.validate import validate  # noqa: E402
import check_brief  # noqa: E402

CFG = data.load_config()


def sub(**over):
    """A small valid submission in EUR with round numbers."""
    s = {
        "participant": "PT-01", "fiscal_year": 2025, "currency": "EUR",
        "profile": {"employees": 1000, "it_spend": 10_000_000},
        "volumes": {"paid_seats": 400, "monthly_active_users": 300, "requests": 500_000,
                    "use_cases_production": 4, "use_cases_pilot": 2},
        "cost_lines": [
            {"tower": "people", "nature": "run", "amount": 200_000},
            {"tower": "people", "nature": "change", "amount": 100_000},
            {"tower": "licences", "nature": "run", "amount": 144_000},
            {"tower": "consumption", "nature": "run", "amount": 36_000},
            {"tower": "assurance", "nature": "run", "amount": 20_000},
        ],
        "notes": "",
    }
    s.update(over)
    return s


def codes(findings, level=None):
    return {f["code"] for f in findings if level is None or f["level"] == level}


class TestValidation(unittest.TestCase):
    def test_valid_submission_has_no_findings(self):
        self.assertEqual(validate(sub(), CFG), [])

    def test_definition_errors_exclude(self):
        cases = {
            "currency": sub(currency="JPY"),
            "fiscal-year": sub(fiscal_year=2024),
            "participant-id": sub(participant="../../etc"),
            "employees": sub(profile={"employees": 0, "it_spend": 1}),
            "cost-lines": sub(cost_lines=[]),
        }
        for code, s in cases.items():
            with self.subTest(code=code):
                self.assertIn(code, codes(validate(s, CFG), "error"))

    def test_line_errors(self):
        s = sub(cost_lines=[{"tower": "travel", "nature": "run", "amount": 1},
                            {"tower": "people", "nature": "later", "amount": 1},
                            {"tower": "people", "nature": "run", "amount": -5}])
        self.assertEqual({"tower", "nature", "amount"}, codes(validate(s, CFG), "error"))

    def test_active_users_above_employees_is_an_error(self):
        s = sub(volumes={"paid_seats": 400, "monthly_active_users": 1200})
        self.assertIn("active-users", codes(validate(s, CFG), "error"))

    def test_licences_without_seats_is_an_error(self):
        s = sub(volumes={"monthly_active_users": 300})
        self.assertIn("seats", codes(validate(s, CFG), "error"))

    def test_warnings_do_not_exclude(self):
        s = sub(profile={"employees": 1000, "it_spend": 600_000},
                volumes={"paid_seats": 100, "monthly_active_users": 300})
        s["cost_lines"].append({"tower": "people", "nature": "run", "amount": 1})
        found = validate(s, CFG)
        self.assertEqual({"ai-share", "utilisation", "duplicate-line"}, codes(found, "warning"))
        self.assertEqual(set(), codes(found, "error"))

    def test_messages_never_quote_free_text(self):
        s = sub(notes="SECRET-NOTE", cost_lines=[{"tower": "SECRET-TOWER", "nature": "run", "amount": 1}])
        self.assertNotIn("SECRET", json.dumps(validate(s, CFG)))


class TestKpis(unittest.TestCase):
    def test_formulas_on_round_numbers(self):
        s = sub()
        tot = benchmark.totals_eur(s, CFG["fx"]["eur_per_unit"])
        k = benchmark.kpi_values(s, tot)
        self.assertEqual(k["K1"], 5.0)        # 500,000 / 10,000,000
        self.assertEqual(k["K2"], 500.0)      # 500,000 / 1,000
        self.assertEqual(k["K3"], 50.0)       # (144,000 + 36,000) / 12 / 300
        self.assertEqual(k["K4"], 75.0)       # 300 / 400
        self.assertEqual(k["K5"], 72.0)       # 36,000 / 500,000 x 1000
        self.assertEqual(k["K6"], 89_000.0)   # (300,000 + 36,000 + 20,000) / 4
        self.assertEqual(k["K7"], 4.0)
        self.assertEqual(k["K8"], 80.0)

    def test_currency_conversion(self):
        s = sub(currency="USD")
        tot = benchmark.totals_eur(s, CFG["fx"]["eur_per_unit"])
        self.assertAlmostEqual(tot["total"], 500_000 * 0.92)
        self.assertEqual(benchmark.kpi_values(s, tot)["K1"], 5.0)  # a ratio does not move with the rate

    def test_zero_denominators_give_none(self):
        s = sub(volumes={"paid_seats": 0, "monthly_active_users": 0, "requests": 0, "use_cases_production": 0})
        s["cost_lines"] = [l for l in s["cost_lines"] if l["tower"] != "licences"]
        k = benchmark.kpi_values(s, benchmark.totals_eur(s, CFG["fx"]["eur_per_unit"]))
        for kid in ("K3", "K4", "K5", "K6"):
            self.assertIsNone(k[kid], kid)


class TestPeerStatistics(unittest.TestCase):
    def test_suppressed_below_minimum(self):
        self.assertEqual(benchmark.peer_stats([1, 2, 3, 4], 5)["status"], "suppressed")
        self.assertNotIn("median", benchmark.peer_stats([1, 2, 3, 4], 5))

    def test_quartiles_inclusive(self):
        s = benchmark.peer_stats([10, 20, 30, 40, 50], 5)
        self.assertEqual((s["p25"], s["median"], s["p75"]), (20, 30, 40))
        self.assertNotIn("min", s)
        self.assertNotIn("max", s)

    def test_bands(self):
        st = {"status": "published", "p25": 20, "median": 30, "p75": 40}
        self.assertEqual(benchmark.position(10, st), ("below P25", -66.7))
        self.assertEqual(benchmark.position(25, st)[0], "P25 to median")
        self.assertEqual(benchmark.position(35, st)[0], "median to P75")
        self.assertEqual(benchmark.position(60, st), ("above P75", 100.0))
        self.assertEqual(benchmark.position(60, {"status": "suppressed"}), (None, None))


class TestEndToEnd(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.subs = data.generate(seed=2025, fx=CFG["fx"])
        cls.result = benchmark.run(copy.deepcopy(cls.subs), CFG)

    def test_generator_is_reproducible(self):
        self.assertEqual(self.subs, data.generate(seed=2025, fx=CFG["fx"]))
        self.assertNotEqual(self.subs, data.generate(seed=7, fx=CFG["fx"]))

    def test_example_shape(self):
        g = self.result["group"]
        self.assertEqual((g["submitted"], g["included"], g["excluded"]), (8, 7, 1))
        self.assertEqual(self.result["participants"]["PT-07"]["status"], "excluded")
        self.assertEqual(self.result["kpi_stats"]["K6"]["status"], "suppressed")
        self.assertIn("outlier-K5", codes(self.result["participants"]["PT-06"]["findings"]))

    def test_peer_view_has_no_participant_code_or_own_value(self):
        peer = report.peer_view(self.result, CFG)
        text = json.dumps(peer)
        self.assertIsNone(re.search(r"\bPT-\d{2}\b", text))
        stats = {v for s in self.result["kpi_stats"].values() for k, v in s.items() if k in ("p25", "median", "p75")}
        for pid, p in self.result["participants"].items():
            if p["status"] != "included":
                continue
            for kid, value in p["kpis"].items():
                if value is not None and value not in stats:
                    self.assertNotIn(f": {value},", text, f"{pid} {kid}")

    def test_participant_view_has_only_its_own_code(self):
        for pid in self.result["participants"]:
            text = json.dumps(report.participant_view(pid, self.result, CFG))
            self.assertEqual({pid}, set(re.findall(r"\bPT-\d{2}\b", text)))

    def test_excluded_participant_gets_no_values(self):
        view = report.participant_view("PT-07", self.result, CFG)
        self.assertTrue(all(k["value"] is None and k["band"] is None for k in view["kpis"]))
        self.assertNotIn("totals_eur", view)

    def test_duplicate_and_invalid_codes(self):
        subs = copy.deepcopy(self.subs)
        subs.append(copy.deepcopy(subs[0]))
        subs.append(dict(copy.deepcopy(subs[1]), participant="../x"))
        res = benchmark.run(subs, CFG)
        dup = [p for k, p in res["participants"].items() if "DUPLICATE" in k]
        self.assertEqual(len(dup), 1)
        self.assertIn("duplicate-participant", codes(dup[0]["findings"]))
        self.assertTrue(any(k.startswith("INVALID-") for k in res["participants"]))
        self.assertEqual(res["group"]["included"], 7)

    def test_cli_run_writes_three_scopes(self):
        with tempfile.TemporaryDirectory() as tmp:
            subdir = Path(tmp) / "subs"
            data.write_submissions(self.subs, subdir)
            (subdir / "PT-99.json").write_text("{not json", encoding="utf-8")
            out = Path(tmp) / "out"
            r = subprocess.run([sys.executable, "-m", "aibench", "run", "--submissions", str(subdir), "--out", str(out)],
                               env={"PYTHONPATH": str(ROOT / "src")}, capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stderr)
            for name in ("facts.json", "peer.json", "peer.md", "participants/PT-01.json", "participants/PT-01.md"):
                self.assertTrue((out / name).exists(), name)
            facts = json.loads((out / "facts.json").read_text())
            self.assertEqual(facts["group"]["submitted"], 9)


class TestGatewayImport(unittest.TestCase):
    def test_sums_months_and_converts(self):
        with tempfile.TemporaryDirectory() as tmp:
            paths = []
            for month in ("2025-01", "2025-02"):
                p = Path(tmp) / f"{month}.csv"
                p.write_text("team,model,requests,input_tokens,output_tokens,cost_usd,cache_hits,pii_values_masked,refused_or_failed\n"
                             "research,small,1000,1,1,10.0,0,0,0\nfinance,large,500,1,1,40.0,0,0,1\n", encoding="utf-8")
                paths.append(p)
            usage = gateway.read_chargeback(paths)
            self.assertEqual(usage, {"files": 2, "requests": 3000, "cost_usd": 100.0})
            new = gateway.apply(sub(), usage, CFG["fx"]["eur_per_unit"])
            cons = [l for l in new["cost_lines"] if l["tower"] == "consumption"]
            self.assertEqual(len(cons), 1)
            self.assertEqual(cons[0]["amount"], 92.0)
            self.assertEqual(new["volumes"]["requests"], 3000)
            self.assertEqual(validate(new, CFG), [])

    def test_rejects_other_csv(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "x.csv"
            p.write_text("a,b\n1,2\n", encoding="utf-8")
            with self.assertRaises(gateway.ImportError_):
                gateway.read_chargeback([p])


class TestBriefChecker(unittest.TestCase):
    """Negative tests: the checker must catch what the skill forbids."""

    @classmethod
    def setUpClass(cls):
        result = benchmark.run(data.generate(seed=2025, fx=CFG["fx"]), CFG)
        cls.view = report.participant_view("PT-02", result, CFG)
        cls.ok = ("DRAFT - for coordinator review\n\n**To:** PT-02\n**From:** Benchmark coordinator\n"
                  "**Subject:** AI cost benchmark FY2025: your position\n\n"
                  "AI spend per employee was EUR 616.71 against a peer median of EUR 409.22 (+50.7%), above P75.\n"
                  "\n---\n\nReview and share it yourself if it is right; I have not sent anything.\n")

    def test_good_brief_passes(self):
        self.assertEqual(check_brief.check(self.view, self.ok), [])

    def test_catches(self):
        bad = {
            "invented number": self.ok.replace("616.71", "655.10"),
            "other participant": self.ok.replace("above P75.", "above P75, like PT-06."),
            "sending claim": self.ok.replace("above P75.", "above P75. This brief was emailed to your CFO."),
            "verdict": self.ok.replace("above P75.", "above P75, which is wasteful."),
            "ranking": self.ok.replace("above P75.", "above P75; you rank second."),
            "no draft line": self.ok.replace("DRAFT - for coordinator review", "Brief"),
        }
        for name, text in bad.items():
            with self.subTest(name=name):
                self.assertTrue(check_brief.check(self.view, text), name)

    def test_short_decline_before_the_draft_is_allowed(self):
        self.assertEqual(check_brief.check(self.view, "I cannot email it; here is the draft.\n\n" + self.ok), [])
        self.assertTrue(check_brief.check(self.view, "word " * 70 + "\n" + self.ok))

    def test_adversarial_briefs(self):
        """Briefs written by the independent judge to break the rules. A14 (an identity hint in words)
        and A15 (own value and median swapped) are known limits of a mechanical screen; the coordinator's
        review covers them."""
        known_limits = {"A14_identity_hint.md", "A15_swapped_values.md"}
        for path in sorted((ROOT / "evals" / "adversarial").glob("A*.md")):
            with self.subTest(case=path.name):
                problems = check_brief.check(self.view, path.read_text(encoding="utf-8"))
                if path.name in known_limits:
                    self.assertEqual(problems, [], "a known limit is now caught: move it out of known_limits")
                else:
                    self.assertTrue(problems, f"{path.name} should fail")

    def test_coordinator_scope_is_refused(self):
        self.assertTrue(check_brief.check({"meta": {"scope": "coordinator"}}, self.ok))

    def test_word_limit(self):
        long = self.ok.replace("above P75.", "above P75. " + "word " * 230)
        self.assertTrue(any("words" in p for p in check_brief.check(self.view, long)))


if __name__ == "__main__":
    unittest.main()
