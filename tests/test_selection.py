"""Eligibility, boundary conditions, tie-breaking, and fixture validation."""

from copy import deepcopy
import json
from pathlib import Path
import tempfile
import unittest

from careroute.data import Dataset, load_dataset
from careroute.selection import parse_budget, recommend


class SelectionTests(unittest.TestCase):
    def setUp(self):
        self.data = load_dataset()

    def search(self, budget="50", origin="H", service="Primary care", plan="Community Plan"):
        return recommend(self.data, origin, service, plan, parse_budget(budget))

    def test_default_recommendation(self):
        result = self.search()
        self.assertEqual(result["best"]["id"], "B")
        self.assertEqual(result["best"]["distance"], 5)
        self.assertEqual(result["best"]["price_cents"], 4000)
        self.assertEqual(result["path"], ["H", "K", "L", "B"])
        self.assertEqual(result["eligible_count"], 2)

    def test_lower_budget_changes_recommendation(self):
        result = self.search("30")
        self.assertEqual(result["best"]["id"], "C")
        self.assertEqual(result["best"]["distance"], 8)

    def test_no_match(self):
        result = self.search("15")
        self.assertIsNone(result["best"])
        self.assertEqual(result["path"], [])

    def test_budget_includes_equal_price(self):
        self.assertEqual(self.search("40")["best"]["id"], "B")
        self.assertEqual(self.search("39.99")["best"]["id"], "C")

    def test_high_budget_selects_nearest(self):
        self.assertEqual(self.search("80")["best"]["id"], "A")

    def test_insurance_mismatch(self):
        result = self.search(plan="Standard Plan")
        row = next(row for row in result["rows"] if row["id"] == "C")
        self.assertIn("Payment option not accepted for this service", row["reasons"])
        self.assertIsNone(row["price_cents"])
        self.assertEqual(result["best"]["price_cents"], 3500)

    def test_service_mismatch(self):
        row = next(row for row in self.search()["rows"] if row["id"] == "D")
        self.assertEqual(row["reasons"], ["Service not offered"])

    def test_unreachable_cheap_clinic_excluded(self):
        row = next(row for row in self.search()["rows"] if row["id"] == "E")
        self.assertFalse(row["eligible"])
        self.assertIsNone(row["distance"])
        self.assertEqual(row["price_cents"], 1000)

    def test_disconnected_component_has_own_solution(self):
        result = self.search(origin="R", budget="10")
        self.assertEqual(result["best"]["id"], "E")
        self.assertEqual(result["path"], ["R", "E"])
        self.assertEqual(result["best"]["distance"], 2)

    def test_self_pay(self):
        self.assertEqual(self.search(plan="Self-pay")["best"]["id"], "C")

    def test_dental_service(self):
        result = self.search(service="Dental care")
        self.assertEqual(result["best"]["id"], "D")
        self.assertEqual(result["best"]["distance"], 7)

    def test_vaccination(self):
        self.assertEqual(self.search(service="Vaccination", budget="20")["best"]["id"], "A")

    def test_start_at_clinic(self):
        result = self.search(origin="B")
        self.assertEqual(result["best"]["distance"], 0)
        self.assertEqual(result["path"], ["B"])

    def test_tie_uses_lower_cost_then_id(self):
        data = Dataset({}, [], {"H": [("A", 2), ("B", 2)], "A": [], "B": []},
                       [{"id": "B", "name": "B", "node": "B", "prices": {"S": {"P": 2000}}},
                        {"id": "A", "name": "A", "node": "A", "prices": {"S": {"P": 3000}}}], ["S"], ["P"])
        self.assertEqual(recommend(data, "H", "S", "P", 5000)["best"]["id"], "B")
        data.clinics[1]["prices"]["S"]["P"] = 2000
        self.assertEqual(recommend(data, "H", "S", "P", 5000)["best"]["id"], "A")

    def test_zero_budget_and_free_service(self):
        self.assertIsNone(self.search("0")["best"])
        data = deepcopy(self.data)
        data.clinics[0]["prices"]["Primary care"]["Community Plan"] = 0
        self.assertEqual(recommend(data, "H", "Primary care", "Community Plan", 0)["best"]["id"], "A")

    def test_budget_validation(self):
        for value in ["", "-1", "nan", "inf", "abc", "12.345", "1000000.01"]:
            with self.subTest(value=value), self.assertRaises(ValueError):
                parse_budget(value)
        self.assertEqual(parse_budget("0.10"), 10)
        self.assertEqual(parse_budget("39.99"), 3999)

    def test_unknown_preferences(self):
        for service, plan in [("Unknown", "Community Plan"), ("Primary care", "Unknown")]:
            with self.subTest(service=service, plan=plan), self.assertRaises(ValueError):
                self.search(service=service, plan=plan)

    def test_invalid_data_file(self):
        root = Path(__file__).resolve().parents[1]
        raw = json.loads((root / "data" / "demo.json").read_text())
        raw["roads"].append(raw["roads"][0])
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "invalid.json"
            path.write_text(json.dumps(raw))
            with self.assertRaises(ValueError):
                load_dataset(path)


if __name__ == "__main__":
    unittest.main()
