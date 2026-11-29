import json
import unittest
from g23_spectral_evidence_hub import analyze_record
from g23_evidence_registry import EvidenceRegistry, EvidenceConflictError

class HubTests(unittest.TestCase):
    def setUp(self):
        self.raw = dict(photochemcad_id="synthetic", name="synthetic",
                        source_url="https://example.org", lambda_abs_nm=476,
                        lambda_em_nm=510, epsilon_M_cm=56200, phi_f=0.1)

    def test_complete_workflow(self):
        result = analyze_record(self.raw)
        self.assertEqual(result["trace"]["derived"]["stokes_shift_nm"], 34)
        self.assertFalse(any(result["decision"]["advanced_claims"].values()))
        self.assertEqual(result["evidence"]["evidence_key"], "PhotochemCAD:synthetic")
        json.dumps(result, allow_nan=False)

    def test_missing_evidence(self):
        result = analyze_record(dict(self.raw, lambda_em_nm=None, epsilon_M_cm=None))
        self.assertIsNone(result["output"]["derived_frequency_hz"])
        self.assertIsNone(result["trace"]["derived"]["sigma_a_cm2"])

    def test_shared_registry_conflict(self):
        registry = EvidenceRegistry()
        analyze_record(self.raw, registry)
        with self.assertRaises(EvidenceConflictError):
            analyze_record(dict(self.raw, phi_f=0.2), registry)
        self.assertEqual(registry.statistics()["total_records"], 1)
