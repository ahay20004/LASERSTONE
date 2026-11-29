import unittest
from photochemcad_evidence_adapter import normalize_photochemcad_record
from g23_evidence_decision_gate import assess_evidence_decision_gate
from g23_evidence_trace_engine import generate_evidence_trace
from g23_unit_contracts import mapping_assessment, unresolved_legacy_contracts

class DecisionTests(unittest.TestCase):
    def setUp(self):
        self.record = normalize_photochemcad_record(dict(
            photochemcad_id="synthetic", name="synthetic", source_url="https://example.org",
            lambda_abs_nm=476, lambda_em_nm=510, epsilon_M_cm=56200, phi_f=0.1))

    def test_complete_evidence_does_not_authorize_advanced_claims(self):
        result = assess_evidence_decision_gate(self.record)
        self.assertEqual(result["evidence_completeness_score"], 100)
        self.assertFalse(any(result["advanced_claims"].values()))
        self.assertTrue(result["allowed_actions"]["derive_stokes_shift"])

    def test_missing_emission_blocks_stokes(self):
        record = dict(self.record, lambda_em_nm=None)
        record["field_evidence"] = dict(record["field_evidence"], lambda_em_nm="MISSING")
        self.assertFalse(assess_evidence_decision_gate(record)["allowed_actions"]["derive_stokes_shift"])

    def test_unit_contracts_block_legacy_sigma(self):
        self.assertFalse(mapping_assessment("sigma_a_cm2", "sigma_a")["allowed"])
        self.assertEqual(set(unresolved_legacy_contracts()), {"tau", "sigma_a", "eta", "knr"})

    def test_trace_preserves_identity_and_decision(self):
        trace = generate_evidence_trace(self.record)
        self.assertEqual(trace["identity"]["source_url"], "https://example.org")
        self.assertEqual(trace["derived"]["stokes_shift_nm"], 34)
        self.assertFalse(any(trace["decision_gate"]["advanced_claims"].values()))
        self.assertEqual(trace["prototype_decision"], "NOT_AUTHORIZED_FROM_THIS_EVIDENCE")
