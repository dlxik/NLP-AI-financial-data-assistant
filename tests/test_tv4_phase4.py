"""Public synthetic checks. No private files needed for CI."""
import json
import unittest
from collections import Counter

from scripts.build_tv4_phase4 import BASE, ITEM, ROOT, read_csv, solve


class Phase4Dev(unittest.TestCase):
    def setUp(self):
        self.index = {("AAA", 2025, ITEM[key]): {"value": str(value)}
                      for key, value in dict(T=100, P=60, N=0).items()}
        self.task = dict(id="example", ticker="AAA", year=2025, family_id="synthetic",
                         status="ok", formula="P0/T0-1", unit="pp")

    def test_pp(self):
        result = solve(self.task, self.index)
        self.assertEqual(result["gold"]["value"], -0.4)
        self.assertEqual(result["display_pp"], -40)
        self.assertEqual(result["steps"][0]["value"], 0.6)

    def test_times(self):
        rows = read_csv(BASE / "tasks.csv")
        self.assertEqual({r["id"] for r in rows if r["unit"] == "times"}, {"D415", "D427"})
        result = solve(dict(self.task, formula="T0/P0", unit="times"), self.index)
        self.assertEqual(result["gold"]["unit"], "times")
        self.assertEqual(result["steps"][-1]["unit"], "times")
        self.assertEqual(result["gold"]["value"], 100 / 60)
        self.assertIsNone(result["display_pp"])

    def test_missing_and_zero_are_different(self):
        with self.assertRaises(ZeroDivisionError):
            solve(dict(self.task, formula="T0/N0"), self.index)
        task = dict(self.task, formula="T0/T1", status="missing_data")
        result = solve(task, self.index)
        self.assertEqual(result["cells"]["T1"]["fiscal_year"], 2024)
        self.assertIsNone(result["gold"]["value"])
        with self.assertRaises(ValueError):
            solve(dict(task, status="ok"), self.index)

    def test_clarify(self):
        r = solve(dict(self.task, formula="", status="needs_clarification"), {})
        self.assertEqual(r["gold"]["required_candidates"], ["roe_ttm", "roe_total"])
        self.assertEqual(r["gold"]["period"], "FY2025")
        self.assertFalse(r["cells"])

    def test_reject_invalid_expressions(self):
        for f in ("P0+1", "unknown", "abs(P0)", "P0**2", "P0"):
            with self.subTest(formula=f), self.assertRaises(ValueError):
                solve(dict(self.task, formula=f), self.index)

    def test_dev_design(self):
        rows = read_csv(BASE / "tasks.csv")
        self.assertEqual(len(rows), 27)
        self.assertEqual(set(Counter(r["family_id"] for r in rows).values()), {3})
        old = json.loads((ROOT / "benchmark/dev/phase2/real-cases.json").read_bytes())
        self.assertEqual(len(old), 38)
        self.assertEqual(len({r["id"] for r in old + rows}), 65)
        self.assertEqual(len({r["question"] for r in old + rows}), 65)
        for r in rows:
            self.assertIn(r["ticker"], r["question"])
            self.assertIn(r["year"], r["question"])
            idx = {(r["ticker"], int(r["year"]) - offset, code):
                   dict(value=str(200 - 7 * offset + 10 * k))
                   for k, code in enumerate(ITEM.values()) for offset in range(3)
                   if not (r["status"] == "missing_data" and code == ITEM["L"])}
            self.assertEqual(solve(r, idx)["gold"]["status"], r["status"])
