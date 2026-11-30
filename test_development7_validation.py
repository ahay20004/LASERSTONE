import unittest
from photochemcad_evidence_adapter import normalize_photochemcad_record
from physical_spectral_evidence_engine import analyze_physical_spectral_evidence

class ValidationTests(unittest.TestCase):
    def test_invalid_normalized_values(self):
        record = normalize_photochemcad_record(dict(photochemcad_id="synthetic", name="synthetic", source_url="https://example.org", lambda_abs_nm=476, lambda_em_nm=510, epsilon_M_cm=56200, phi_f=0.1))
        for field, value in [("lambda_abs_nm", 0), ("lambda_em_nm", 1e-320), ("phi_f", float("nan")), ("phi_f", 1.1), ("sigma_a_cm2", 1), ("epsilon_M_cm", -1)]:
            with self.subTest(field=field, value=value):
                with self.assertRaises(ValueError):
                    analyze_physical_spectral_evidence(dict(record, **{field:value}))
        with self.assertRaises(ValueError):
            analyze_physical_spectral_evidence(dict(record, field_evidence=dict(record["field_evidence"], phi_f="MISSING")))
