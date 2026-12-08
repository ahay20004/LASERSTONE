"""Reproduce an observed sample maximum and compare it with published metrology."""

import argparse
from decimal import Decimal, InvalidOperation
from hashlib import sha256
import json
from pathlib import Path

REFERENCE_DOI = '10.1002/jrs.6003'
REFERENCE_SHIFT = Decimal('520.45')
REFERENCE_EXPANDED_UNCERTAINTY = Decimal('0.28')
MAX_INPUT_BYTES = 2 * 1024 * 1024


def read_spectrum(path):
    """Return the original digest and finite points in file order."""
    with Path(path).open('rb') as stream:
        data = stream.read(MAX_INPUT_BYTES + 1)
    if len(data) > MAX_INPUT_BYTES:
        raise ValueError('Spectrum exceeds local reference input size')
    points = []
    for line in data.decode('utf-8-sig').splitlines():
        if not line.strip() or line.lstrip().startswith('#'):
            continue
        values = line.split()
        if len(values) != 2:
            raise ValueError('Expected Raman shift and intensity columns')
        try:
            x, y = map(Decimal, values)
        except InvalidOperation as error:
            raise ValueError('Invalid spectrum number') from error
        if not x.is_finite() or not y.is_finite():
            raise ValueError('Non-finite spectrum number')
        points.append((x, y))
    steps = [right[0] - left[0] for left, right in zip(points, points[1:])]
    if not steps or not (all(step > 0 for step in steps) or all(step < 0 for step in steps)):
        raise ValueError('Raman shift axis must be strictly monotonic')
    return sha256(data).hexdigest(), points


def inspect_spectrum(path, *, input_kind, minimum='510', maximum='530'):
    if input_kind not in ('SYNTHETIC', 'PUBLISHED_EXPERIMENTAL_REFERENCE', 'PROJECT_MEASUREMENT'):
        raise ValueError('Declare the spectrum origin')
    low, high = Decimal(minimum), Decimal(maximum)
    if not low.is_finite() or not high.is_finite() or low >= high:
        raise ValueError('Invalid comparison window')
    digest, points = read_spectrum(path)
    window = sorted((x, y) for x, y in points if low <= x <= high)
    if len(window) < 3:
        raise ValueError('Too few samples in the comparison window')
    best = max(y for _, y in window)
    maxima = [index for index, (_, y) in enumerate(window) if y == best]
    if len(maxima) != 1 or maxima[0] in (0, len(window) - 1):
        raise ValueError('The sampled maximum is ambiguous or at the window edge')
    index = maxima[0]
    observed = window[index][0]
    return {
        'scope': 'SAMPLED_PEAK_COMPARISON', 'input_kind': input_kind,
        'sha256': digest, 'points': len(points), 'window_points': len(window),
        'window_cm_inverse': [str(low), str(high)], 'sampled_maximum_cm_inverse': str(observed),
        'neighbor_spacing_cm_inverse': [str(observed - window[index - 1][0]), str(window[index + 1][0] - observed)],
        'published_reference': {'doi': REFERENCE_DOI, 'material': 'NMIJ CRM 5606-a undoped silicon',
                                'shift_cm_inverse': str(REFERENCE_SHIFT), 'expanded_uncertainty_cm_inverse': str(REFERENCE_EXPANDED_UNCERTAINTY),
                                'coverage_factor': 2},
        'difference_cm_inverse': str(observed - REFERENCE_SHIFT),
        'sampled_maximum_within_reported_reference_interval': abs(observed - REFERENCE_SHIFT) <= REFERENCE_EXPANDED_UNCERTAINTY,
        'scope_limit': 'No peak fit, material identity check, calibration, or uncertainty for the input spectrum',
        'project_independent_physical_validation': 'NOT_ESTABLISHED',
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('spectrum', type=Path)
    parser.add_argument('--input-kind', required=True)
    parser.add_argument('--minimum', default='510')
    parser.add_argument('--maximum', default='530')
    args = parser.parse_args()
    print(json.dumps(inspect_spectrum(args.spectrum, input_kind=args.input_kind,
                                     minimum=args.minimum, maximum=args.maximum), indent=2))


if __name__ == '__main__':
    main()
