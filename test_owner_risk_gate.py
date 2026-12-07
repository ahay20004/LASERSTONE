import unittest
from cloud.governance.risk_gate import classify

class OwnerGateTests(unittest.TestCase):
    def test_all_require_owner(self):
        for paths in ([], ["cloud/site/index.html"], ["main.py"], [".github/workflows/check.yml"]):
            report = classify(paths)
            self.assertTrue(report["owner_decision_required"])
            self.assertFalse(report["auto_publish"])
            self.assertEqual(report["recommended_decision"], "REVIEW_REQUIRED")

    def test_high_risk(self):
        self.assertEqual(classify(["main.py"])["risk_level"], "HIGH")

    def test_deduplication(self):
        self.assertEqual(classify(["main.py", "main.py"])["high_risk_paths"], ["main.py"])
