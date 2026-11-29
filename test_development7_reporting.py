import unittest
from photochemcad_evidence_adapter import normalize_photochemcad_record
from g23_evidence_interpretation_engine import generate_evidence_interpretation
from g23_evidence_output_engine import generate_evidence_output

class ReportingTests(unittest.TestCase):
    def record(self, **kwargs):
        return normalize_photochemcad_record(dict(
            photochemcad_id="synthetic", name="synthetic",
            source_url="https://example.org", lambda_abs_nm=476, **kwargs))

    def test_photon_energy_and_frequency(self):
        result = generate_evidence_output(self.record(lambda_em_nm=510))
        self.assertAlmostEqual(result["derived_photon_energy_ev"], 2.4310627143764757)
        self.assertAlmostEqual(result["derived_frequency_hz"]/1e12, 587.8283490196078)

    def test_missing_emission_stays_missing(self):
        result = generate_evidence_output(self.record())
        self.assertIsNone(result["derived_photon_energy_ev"])
        self.assertIsNone(result["derived_frequency_hz"])

    def test_no_unsupported_laser_output(self):
        result = generate_evidence_output(self.record(lambda_em_nm=510))
        self.assertIsNone(result["estimated_laser_power"])
        self.assertIsNone(result["laser_safety_class"])
        self.assertEqual(result["laser_output_claim"], "NOT_ESTABLISHED")

    def test_interpretation_reports_limits(self):
        statements = generate_evidence_interpretation(self.record())
        self.assertTrue(any("Emission peak is not available" in s for s in statements))
        self.assertTrue(any("does not by itself establish optical gain" in s for s in statements))
