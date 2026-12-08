import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from projects.paper2.research_project_registry import validate_registry
from projects.raman.compare import compare_spectra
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


class RamanPairTests(unittest.TestCase):
    def compare(self, first, second, *, reverse=False, marker=None, floor=None):
        with TemporaryDirectory() as folder:
            paths = [Path(folder) / name for name in ('reference.txt', 'subject.txt')]
            for path, values in zip(paths, (first, second)):
                rows = [f'{100 + index} {value}' for index, value in enumerate(values)]
                path.write_text('\n'.join(reversed(rows) if reverse and path == paths[1] else rows),
                                encoding='utf-8')
            return compare_spectra(*paths, reference_kind='SYNTHETIC',
                                   subject_kind='DIGITIZED_MANUSCRIPT_FIGURE',
                                   tolerance='1', minimum_height='1', marker=marker,
                                   minimum_denominator=floor)

    def test_extra_peaks_reduce_symmetric_score_and_are_not_double_matched(self):
        report = self.compare([0, 3, 0, 0, 0, 4, 0, 0, 0],
                              [0, 3, 0, 2, 0, 4, 0, 2, 0], reverse=True)
        self.assertEqual(report['matched_peak_count'], 2)
        self.assertEqual(report['directional_fraction'], 1)
        self.assertEqual(report['matched_union_fraction'], 0.5)
        self.assertLess(report['fixed_grid_cosine'], 1)
        self.assertEqual(report['source']['subject']['kind'], 'DIGITIZED_MANUSCRIPT_FIGURE')
        close_peaks = self.compare([0, 3, 0, 4, 0, 0], [0, 0, 4, 0, 0, 0])
        self.assertEqual(close_peaks['matched_peak_count'], 1)

    def test_marker_requires_readable_peaks_and_safe_denominator(self):
        report = self.compare([0, 4, 0, 0, 0, 2, 0], [0, 4, 0, 0, 0, 1, 0],
                              marker=('101', '105', '1'), floor='1')
        self.assertEqual(report['marker']['reference'], {'status': 'COMPUTED', 'value': '2'})
        self.assertEqual(report['marker']['subject'],
                         {'status': 'DENOMINATOR_BELOW_OR_AT_FLOOR', 'value': None})
        ambiguous = self.compare([0, 4, 4, 0, 0, 2, 0], [0, 4, 0, 0, 0, 2, 0],
                                 marker=('101', '105', '1'), floor='1')
        self.assertEqual(ambiguous['marker']['reference']['status'], 'PEAK_AMBIGUOUS_OR_AT_WINDOW_EDGE')

    def test_empty_signals_and_different_grids(self):
        no_peaks = self.compare([0, 0, 0], [0, 0, 0])
        self.assertIsNone(no_peaks['directional_fraction'])
        self.assertIsNone(no_peaks['matched_union_fraction'])
        self.assertIsNone(no_peaks['fixed_grid_cosine'])
        with self.assertRaisesRegex(ValueError, 'same Raman-shift grid'):
            self.compare([0, 2, 0], [0, 2, 0, 0])
