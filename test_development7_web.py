import json
import unittest
from g23_evidence_web import PAGE, analyze_payload
from g23_spectral_evidence_hub import analyze_record

class WebTests(unittest.TestCase):
    def test_shared_backend(self):
        raw = dict(photochemcad_id="synthetic", name="synthetic", source_url="https://example.org", lambda_abs_nm=476, lambda_em_nm=510)
        self.assertEqual(json.loads(analyze_payload(json.dumps(raw))), json.loads(json.dumps(analyze_record(raw))))
    def test_invalid_payload(self):
        with self.assertRaises(ValueError):
            analyze_payload("{")
    def test_responsive_markup(self):
        self.assertIn("width=device-width", PAGE)
        self.assertIn("textContent", PAGE)
