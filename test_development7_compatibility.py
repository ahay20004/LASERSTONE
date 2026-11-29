import unittest
from photochemcad_evidence_adapter import normalize_photochemcad_record
from g23_engine_compatibility_audit import audit_engine_compatibility, ENGINE_REQUIREMENTS

class CompatibilityTests(unittest.TestCase):
    def setUp(self):
        self.record = normalize_photochemcad_record(dict(
            photochemcad_id="synthetic", name="synthetic", source_url="https://example.org",
            lambda_abs_nm=476, lambda_em_nm=510, epsilon_M_cm=56200, phi_f=0.1))

    def test_spectral_utilities_allowed_with_both_peaks(self):
        result = audit_engine_compatibility(self.record)
        for engine in ("spectral_analysis", "spectral_region", "color_predictor"):
            self.assertIn(engine, result["ready_engines"])

    def test_external_scores_cannot_unlock_advanced_engines(self):
        external = {field: 1 for spec in ENGINE_REQUIREMENTS.values()
                    for field in spec["external_dependencies"]}
        result = audit_engine_compatibility(self.record, external)
        for engine in ("material_score_engine", "final_decision_engine",
                       "laserstone_governor", "efficiency_engine", "gain_analysis"):
            self.assertIn(engine, result["blocked_engines"])

    def test_missing_emission_blocks_spectral_utilities(self):
        record = dict(self.record, lambda_em_nm=None)
        record["field_evidence"] = dict(record["field_evidence"], lambda_em_nm="MISSING")
        result = audit_engine_compatibility(record)
        self.assertIn("spectral_analysis", result["blocked_engines"])
        self.assertIn("color_predictor", result["blocked_engines"])
