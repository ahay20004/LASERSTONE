import unittest
import tempfile
from pathlib import Path
from xml.etree import ElementTree

from projects.circular_economy.research_intelligence import (
    survey_summary, compare_measurements, demo_report,
    sensitivity_svg, inject_panel
)

class ResearchIntelligenceTests(unittest.TestCase):

    def test_comparison(self):
        r = compare_measurements(
            0.4,(0.7,0.7,10),(0.9,0.9,35),
            (500,-100),(200,100)
        )
        self.assertAlmostEqual(r["incremental_net_value"],23)

    def test_identical_measurements(self):
        r = compare_measurements(
            0.4,(0.9,0.9,35),(0.9,0.9,35),
            (500,-100),(200,100)
        )
        self.assertAlmostEqual(r["incremental_net_value"],0)

    def test_evidence_boundary(self):
        r = demo_report()
        self.assertEqual(r["evidence"],"SYNTHETIC_ONLY")
        self.assertFalse(r["scientific_validation"])
        self.assertFalse(r["release_authorized"])

    def test_svg(self):
        root = ElementTree.fromstring(sensitivity_svg())
        self.assertTrue(root.tag.endswith("svg"))

    def test_ui_integration(self):
        html = inject_panel("<main>Original UI</main>")
        self.assertIn("Original UI",html)
        self.assertIn('id="ls-cei-research"',html)
        self.assertIn("SYNTHETIC ONLY",html)

    def test_invalid_layout(self):
        with self.assertRaises(ValueError):
            inject_panel("<html></html>")

    def test_duplicate_panel(self):
        with self.assertRaises(ValueError):
            inject_panel(inject_panel("<main></main>"))

    def test_survey_summary(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)/"sample.csv"
            p.write_text(
                "SITE_ID,DAILY_KG,DAYS_YEAR\n"
                "A,10,300\nB,20,300\nC,,300\n",
                encoding="utf-8"
            )
            r = survey_summary(p)
            self.assertEqual(r["accepted"],2)
            self.assertEqual(r["rejected"],1)
            self.assertEqual(r["mean_kg"],4500)
            self.assertEqual(r["annual_kg_sample_total"],9000)

if __name__ == "__main__":
    unittest.main()
