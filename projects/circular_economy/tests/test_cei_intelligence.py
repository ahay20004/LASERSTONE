import unittest
import tempfile
from pathlib import Path

from projects.circular_economy.cei_intelligence import (
    mass_flow, economics, information_value,
    scenario_optimization, sensitivity_analysis,
    survey_intake
)

class IntelligenceTests(unittest.TestCase):

    def test_mass_balance(self):
        r = mass_flow(100, 300, 0.8)
        self.assertEqual(r["annual_kg"], 30000)
        self.assertEqual(r["recovered_kg"], 24000)
        self.assertEqual(r["residual_kg"], 6000)

    def test_invalid_mass(self):
        with self.assertRaises(ValueError):
            mass_flow(-1, 300, 0.8)

    def test_invalid_days(self):
        with self.assertRaises(ValueError):
            mass_flow(100, 400, 0.8)

    def test_invalid_recovery(self):
        with self.assertRaises(ValueError):
            mass_flow(100, 300, 1.2)

    def test_profit(self):
        self.assertEqual(
            economics(24000, 0.5, 8000)["profit"], 4000
        )

    def test_negative_profit(self):
        self.assertEqual(
            economics(100, 1, 200)["profit"], -100
        )

    def test_evsi(self):
        r = information_value(
            0.4, 0.9, 0.9,
            (500,-100), (200,100), 35
        )
        self.assertAlmostEqual(r["EVSI"], 96)
        self.assertAlmostEqual(r["NMV"], 61)

    def test_evpi(self):
        r = information_value(
            0.4, 1, 1, (500,-100), (200,100), 0
        )
        self.assertAlmostEqual(r["EVPI"], 120)
        self.assertAlmostEqual(r["EVSI"], 120)

    def test_no_information(self):
        r = information_value(
            0.4, 0.5, 0.5,
            (500,-100), (200,100), 0
        )
        self.assertAlmostEqual(r["EVSI"], 0)

    def test_bounds(self):
        for row in sensitivity_analysis():
            self.assertGreaterEqual(row["EVSI"], -1e-9)
            self.assertLessEqual(row["EVSI"], row["EVPI"]+1e-9)

    def test_sensitivity_count(self):
        self.assertEqual(len(sensitivity_analysis()), 24)

    def test_optimization(self):
        r = scenario_optimization([
            {"name":"S0","profit":100},
            {"name":"S1","profit":200}
        ])
        self.assertEqual(r["name"], "S1")

    def test_survey_intake(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)/"survey.csv"
            p.write_text(
                "SITE_ID,DAILY_KG,DAYS_YEAR\n"
                "A,10,300\n"
                "A,20,300\n"
                "B,,300\n",
                encoding="utf-8"
            )
            r = survey_intake(p)
            self.assertEqual(len(r["accepted"]), 1)
            self.assertEqual(len(r["rejected"]), 2)

if __name__ == "__main__":
    unittest.main()
