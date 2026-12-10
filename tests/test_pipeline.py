import csv
import json
import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import build_analysis  # noqa: E402


class PricingPipelineTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        build_analysis.main()
        cls.summary = json.loads((ROOT / "outputs" / "summary.json").read_text())
        with (ROOT / "data" / "processed" / "order_lines.csv").open() as handle:
            cls.rows = list(csv.DictReader(handle))

    def test_expected_row_count_and_unique_ids(self):
        self.assertEqual(len(self.rows), build_analysis.ORDER_LINES)
        self.assertEqual(len({row["order_line_id"] for row in self.rows}), len(self.rows))

    def test_dates_and_rates_are_bounded(self):
        self.assertEqual(self.summary["metadata"]["period_start"], "2024-01-01")
        self.assertEqual(self.summary["metadata"]["period_end"], "2025-12-01")
        self.assertTrue(all(0 <= float(row["discount_rate"]) <= 0.31 for row in self.rows))
        self.assertTrue(all(float(row["revenue"]) > 0 for row in self.rows))

    def test_contribution_reconciles(self):
        sample = self.rows[::997]
        for row in sample:
            expected = float(row["revenue"]) - float(row["unit_cost"]) * int(row["quantity"]) - float(row["freight"])
            self.assertAlmostEqual(float(row["contribution"]), expected, places=2)

    def test_opportunity_only_exists_above_guardrail(self):
        for row in self.rows[::521]:
            opportunity = float(row["recoverable_opportunity"])
            if int(row["below_guardrail"]) == 0:
                self.assertEqual(opportunity, 0)
            else:
                self.assertGreaterEqual(opportunity, 0)

    def test_grouped_revenue_reconciles(self):
        total = self.summary["headline"]["revenue"]
        for dimension in ("by_category", "by_segment", "by_region", "by_channel"):
            grouped = sum(item["revenue"] for item in self.summary[dimension])
            self.assertAlmostEqual(grouped, total, places=2)

    def test_price_volume_mix_reconciles(self):
        pvm = self.summary["price_volume_mix"]
        self.assertAlmostEqual(
            pvm["price_effect"] + pvm["volume_effect"] + pvm["mix_effect"],
            pvm["change"],
            places=2,
        )


if __name__ == "__main__":
    unittest.main()

