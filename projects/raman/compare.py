"""Compare local Raman spectra on a caller-provided common wavenumber grid."""

import argparse
from decimal import Decimal, InvalidOperation, localcontext
import json
from math import fsum, sqrt
from pathlib import Path

from .reference_check import read_spectrum

ORIGINS = ('SYNTHETIC', 'PUBLISHED_EXPERIMENTAL_REFERENCE', 'PROJECT_MEASUREMENT',
           'DIGITIZED_MANUSCRIPT_FIGURE')


def _finite(value):
    try:
        number = Decimal(str(value))
    except InvalidOperation as error:
        raise ValueError('Expected a finite numeric parameter') from error
    if not number.is_finite() or number.copy_abs() > Decimal('1e100'):
        raise ValueError('Expected a finite numeric parameter within comparison range')
    return number


def _matches(reference, subject, tolerance):
    # With a common tolerance on sorted axes, the earliest eligible pair can
    # replace a later pair in a maximum matching without losing any matches.
    first = second = total = 0
    while first < len(reference) and second < len(subject):
        delta = reference[first] - subject[second]
        if abs(delta) <= tolerance:
            first += 1
            second += 1
            total += 1
        elif delta < 0:
            first += 1
        else:
            second += 1
    return total


def _cosine(reference, subject):
    left = max(map(abs, reference))
    right = max(map(abs, subject))
    if not left or not right:
        return None
    a = [float(value / left) for value in reference]
    b = [float(value / right) for value in subject]
    similarity = fsum(x * y for x, y in zip(a, b)) / sqrt(
        fsum(x * x for x in a) * fsum(y * y for y in b))
    return max(-1.0, min(1.0, similarity))


def peak_match_summary(reference, subject, tolerance):
    """Directional and matched-union fractions for one-to-one peak matches."""
    left = sorted(set(map(_finite, reference)))
    right = sorted(set(map(_finite, subject)))
    bound = _finite(tolerance)
    if bound < 0:
        raise ValueError("Peak tolerance must be nonnegative")
    matched = _matches(left, right, bound)
    union = len(left) + len(right) - matched
    return {"matched": matched, "reference": len(left), "subject": len(right),
            "directional": matched / len(left) if left else None,
            "symmetric": matched / union if union else None}


def bounded_cosine(reference, subject, maximum_lag_samples):
    """Use a common interior for fixed and lag-optimized waveform comparison."""
    if type(maximum_lag_samples) is not int or not 0 <= maximum_lag_samples <= 32:
        raise ValueError("Use an integer bounded lag from 0 to 32 samples")
    left, right = tuple(map(_finite, reference)), tuple(map(_finite, subject))
    cut = maximum_lag_samples
    if len(left) != len(right) or len(left) - 2 * cut < 3:
        raise ValueError("Use the same grid with at least three interior samples")
    stop = len(left) - cut
    scores = [(lag, _cosine(left[cut:stop], right[cut + lag:stop + lag]))
              for lag in range(-cut, cut + 1)]
    available = [(lag, value) for lag, value in scores if value is not None]
    best = max(available, key=lambda pair: (pair[1], -abs(pair[0]), -pair[0])) if available else (None, None)
    return {"fixed": scores[cut][1], "optimized": best[1], "lag_samples": best[0],
            "interior_points": stop - cut, "shift_cause_identified": False}


def _marker(axis, values, numerator, denominator, radius, floor, minimum_height):
    heights = []
    for center in (numerator, denominator):
        indices = [i for i, x in enumerate(axis) if abs(x - center) <= radius]
        if len(indices) < 3:
            return {'status': 'WINDOW_INSUFFICIENT', 'value': None}
        highest = max(values[i] for i in indices)
        maxima = [i for i in indices if values[i] == highest]
        if len(maxima) != 1 or maxima[0] in (indices[0], indices[-1]):
            return {'status': 'PEAK_AMBIGUOUS_OR_AT_WINDOW_EDGE', 'value': None}
        heights.append(highest)
    num, den = heights
    if den <= floor:
        return {'status': 'DENOMINATOR_BELOW_OR_AT_FLOOR', 'value': None}
    if num < minimum_height:
        return {'status': 'MARKER_BELOW_MINIMUM_HEIGHT', 'value': None}
    with localcontext() as context:
        context.prec = 28
        return {'status': 'COMPUTED', 'value': str(num / den)}


def compare_spectra(reference, subject, *, reference_kind, subject_kind,
                    tolerance, minimum_height, marker=None, minimum_denominator=None,
                    maximum_lag_samples=None):
    """Return descriptive scores and an optional guarded peak-height ratio."""
    if reference_kind not in ORIGINS or subject_kind not in ORIGINS:
        raise ValueError('Declare the origin of both spectra')
    tolerance, minimum_height = _finite(tolerance), _finite(minimum_height)
    if tolerance < 0 or minimum_height <= 0:
        raise ValueError('Require nonnegative tolerance and positive minimum height')
    if (marker is None) != (minimum_denominator is None):
        raise ValueError('A marker and its positive denominator floor are required together')
    if marker is not None:
        numerator, denominator, radius = map(_finite, marker)
        floor = _finite(minimum_denominator)
        if radius <= 0 or floor <= 0 or abs(numerator - denominator) <= 2 * radius:
            raise ValueError('Require positive, nonoverlapping marker windows and a positive floor')

    reference_hash, left = read_spectrum(reference)
    subject_hash, right = read_spectrum(subject)
    axis, a = zip(*sorted(left))
    other_axis, b = zip(*sorted(right))
    if axis != other_axis or len(axis) < 3:
        raise ValueError('Use the same Raman-shift grid with at least three points')
    peaks = [
        [axis[i] for i in range(1, len(axis) - 1)
         if values[i] >= minimum_height and values[i - 1] < values[i] > values[i + 1]]
        for values in (a, b)
    ]
    counts = peak_match_summary(peaks[0], peaks[1], tolerance)
    result = {
        'scope': 'DESCRIPTIVE_LOCAL_SPECTRAL_COMPARISON',
        'source': {'reference': {'kind': reference_kind, 'sha256': reference_hash},
                   'subject': {'kind': subject_kind, 'sha256': subject_hash}},
        'grid_points': len(axis),
        'tolerance_cm_inverse': str(tolerance), 'minimum_height': str(minimum_height),
        'reference_peak_count': len(peaks[0]), 'subject_peak_count': len(peaks[1]),
        'matched_peak_count': counts['matched'],
        'directional_fraction': counts['directional'],
        'matched_union_fraction': counts['symmetric'],
        'fixed_grid_cosine': _cosine(a, b),
        'project_independent_physical_validation': 'NOT_ESTABLISHED',
    }
    if marker is not None:
        result['marker'] = {
            'numerator_cm_inverse': str(numerator), 'denominator_cm_inverse': str(denominator),
            'half_window_cm_inverse': str(radius), 'minimum_denominator': str(floor),
            'reference': _marker(axis, a, numerator, denominator, radius, floor, minimum_height),
            'subject': _marker(axis, b, numerator, denominator, radius, floor, minimum_height),
        }
    if maximum_lag_samples is not None:
        grid_step = axis[1] - axis[0]
        if any(right - left != grid_step for left, right in zip(axis, axis[1:])):
            raise ValueError('Bounded alignment requires constant wavenumber spacing')
        alignment = bounded_cosine(a, b, maximum_lag_samples)
        lag = alignment['lag_samples']
        alignment['lag_cm_inverse'] = str(lag * grid_step) if lag is not None else None
        result['bounded_cosine'] = alignment
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('reference', type=Path)
    parser.add_argument('subject', type=Path)
    parser.add_argument('--reference-kind', choices=ORIGINS, required=True)
    parser.add_argument('--subject-kind', choices=ORIGINS, required=True)
    parser.add_argument('--tolerance', required=True, metavar='CM_INVERSE')
    parser.add_argument('--minimum-height', required=True)
    parser.add_argument('--marker', nargs=3, metavar=('NUMERATOR', 'DENOMINATOR', 'HALF_WINDOW'))
    parser.add_argument('--minimum-denominator')
    parser.add_argument('--maximum-lag-samples', type=int,
                        help='Opt in to alignment diagnostics on a uniform common grid')
    try:
        report = compare_spectra(**vars(parser.parse_args()))
    except (OSError, ValueError, ArithmeticError) as error:
        parser.error(str(error))
    print(json.dumps(report, indent=2, allow_nan=False))


if __name__ == '__main__':
    main()
