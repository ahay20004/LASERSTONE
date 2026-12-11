from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from projects.raman.compare import bounded_cosine, compare_spectra, peak_match_summary


class RamanRobustnessTests(unittest.TestCase):
    def test_extra_peaks_and_reversed_reference(self):
        result = peak_match_summary([100, 110, 110], [100, 110, 120], 1)
        self.assertEqual(result["directional"], 1)
        self.assertEqual(result["symmetric"], 2 / 3)
        reverse = peak_match_summary([100, 110, 120], [100, 110], 1)
        self.assertEqual(reverse["symmetric"], result["symmetric"])
        self.assertEqual(reverse["directional"], 2 / 3)
        self.assertIsNone(peak_match_summary([], [], 1)["symmetric"])

    def test_bounded_alignment_uses_equal_interior_and_does_not_classify_cause(self):
        result = bounded_cosine([0, 0, 1, 2, 1, 0, 0], [0, 0, 0, 1, 2, 1, 0], 1)
        self.assertEqual(result["interior_points"], 5)
        self.assertEqual(result["lag_samples"], 1)
        self.assertAlmostEqual(result["optimized"], 1)
        self.assertLess(result["fixed"], result["optimized"])
        self.assertFalse(result["shift_cause_identified"])
        self.assertIsNone(bounded_cosine([0] * 5, [0] * 5, 1)["optimized"])
        with self.assertRaises(ValueError):
            bounded_cosine([0] * 5, [0] * 5, 2)

    def test_opt_in_comparison_reports_shift_units_and_rejects_irregular_spacing(self):
        with TemporaryDirectory() as folder:
            reference = Path(folder) / 'reference.txt'
            subject = Path(folder) / 'subject.txt'
            pairs = ((0, 0, 1, 2, 1, 0, 0), (0, 0, 0, 1, 2, 1, 0))

            def write_pair(axis):
                for path, intensities in zip((reference, subject), pairs):
                    path.write_text('\n'.join(f'{x} {y}' for x, y in zip(axis, intensities)),
                                    encoding='utf-8')

            options = dict(reference_kind='SYNTHETIC', subject_kind='SYNTHETIC',
                           tolerance='2', minimum_height='1')
            write_pair(range(100, 114, 2))
            self.assertNotIn('bounded_cosine', compare_spectra(reference, subject, **options))
            report = compare_spectra(reference, subject, maximum_lag_samples=1, **options)
            self.assertEqual(report['bounded_cosine']['lag_cm_inverse'], '2')
            write_pair((100, 102, 104, 106, 108, 110, 113))
            with self.assertRaisesRegex(ValueError, 'constant wavenumber spacing'):
                compare_spectra(reference, subject, maximum_lag_samples=1, **options)
