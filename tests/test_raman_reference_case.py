import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from projects.paper2.research_project_registry import validate_registry
from projects.raman.reference_check import inspect_spectrum


class RamanReferenceCaseTests(unittest.TestCase):
    def test_registration_is_for_intake_only(self):
        root = Path(__file__).resolve().parents[1]
        descriptor = json.loads((root / 'projects/raman/case.json').read_text())
        self.assertEqual(validate_registry(descriptor)['status'], 'PASS')
        self.assertEqual(descriptor['projects'][0]['gate_reports']['publication'], 'HOLD')

    def test_reports_the_observed_point_without_fitting_or_claiming_measurement(self):
        with TemporaryDirectory() as folder:
            fixture = Path(folder) / 'synthetic.txt'
            fixture.write_text('521.0 1\n520.7 8\n520.2 6\n519.5 1\n', encoding='utf-8')
            result = inspect_spectrum(fixture, input_kind='SYNTHETIC')
        self.assertEqual(result['sampled_maximum_cm_inverse'], '520.7')
        self.assertEqual(result['neighbor_spacing_cm_inverse'], ['0.5', '0.3'])
        self.assertEqual(result['project_independent_physical_validation'], 'NOT_ESTABLISHED')

    def test_rejects_ambiguous_peak_and_nonmonotonic_grid(self):
        with TemporaryDirectory() as folder:
            fixture = Path(folder) / 'synthetic.txt'
            for data in ('519 1\n520 9\n521 9\n522 1\n', '520 9\n519 1\n522 4\n'):
                with self.subTest(data=data):
                    fixture.write_text(data, encoding='utf-8')
                    with self.assertRaises(ValueError):
                        inspect_spectrum(fixture, input_kind='SYNTHETIC')
