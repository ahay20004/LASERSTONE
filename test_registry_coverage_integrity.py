import unittest
from unittest.mock import patch
from registry_auto_builder import registry_coverage, compare_with_registry


class RegistryCoverageTests(unittest.TestCase):
    def test_overlap(self):
        r = registry_coverage(["a", "a", "b"], ["a", "c", "d"])
        self.assertEqual(r["coverage"], 50)
        self.assertEqual(r["missing"], ["b"])
        self.assertEqual(r["extra"], ["c", "d"])

    def test_complete(self):
        self.assertEqual(registry_coverage(["a"], ["a", "b"])["coverage"], 100)
        with patch("registry_auto_builder.discover_engines", return_value=["a"]), patch("registry_auto_builder.PROJECT_REGISTRY", {"a": {}}):
            compare_with_registry()

    def test_empty(self):
        self.assertEqual(registry_coverage([], ["a"])["coverage"], 0)

    def test_disjoint(self):
        self.assertEqual(registry_coverage(["a"], ["b"])["coverage"], 0)


if __name__ == "__main__":
    unittest.main()
