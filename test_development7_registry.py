import unittest
from g23_evidence_registry import EvidenceRegistry, EvidenceConflictError
from photochemcad_evidence_adapter import normalize_photochemcad_record

class RegistryTests(unittest.TestCase):
    def setUp(self):
        self.registry = EvidenceRegistry()
        self.raw = dict(photochemcad_id="synthetic", name="synthetic",
                        source_url="https://example.org", lambda_abs_nm=476,
                        epsilon_M_cm=56200)
        self.record = normalize_photochemcad_record(self.raw)

    def test_empty_registry(self):
        self.assertIsNone(self.registry.statistics()["mean_evidence_completeness"])

    def test_duplicate_is_idempotent(self):
        self.registry.add(self.record)
        self.registry.add(self.record)
        self.assertEqual(self.registry.statistics()["total_records"], 1)

    def test_conflicting_duplicate_is_rejected(self):
        self.registry.add(self.record)
        changed = normalize_photochemcad_record(dict(self.raw, epsilon_M_cm=1))
        with self.assertRaises(EvidenceConflictError):
            self.registry.add(changed)
        self.assertEqual(self.registry.get("PhotochemCAD:synthetic")["normalized_record"]["epsilon_M_cm"], 56200)

    def test_copies_are_isolated(self):
        envelope = self.registry.add(self.record)
        envelope["normalized_record"]["epsilon_M_cm"] = 1
        self.record["epsilon_M_cm"] = 2
        snapshot = self.registry.snapshot()
        snapshot.clear()
        self.assertEqual(self.registry.get("PhotochemCAD:synthetic")["normalized_record"]["epsilon_M_cm"], 56200)

    def test_completeness_statistics(self):
        self.registry.add(self.record)
        self.assertEqual(self.registry.statistics()["mean_evidence_completeness"], 50.0)
        self.assertEqual(self.registry.statistics()["partial_core_records"], 1)
