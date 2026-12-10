"""Evidence checks for reported scores and sparse digitized Raman traces."""

from collections import Counter, defaultdict
import csv
from decimal import Decimal, ROUND_HALF_UP
from hashlib import sha256
from itertools import product
from math import ceil, comb, isfinite
from pathlib import Path


def score_resolution(values, maximum_reference_count=120):
    scores = [Decimal(value) for value in values]
    if not scores or any(not score.is_finite() or not 0 <= score <= 100 for score in scores):
        raise ValueError("Require finite scores in percentage units")
    histogram = Counter(scores)
    candidates = []
    for total in range(1, maximum_reference_count + 1):
        lookup = {(Decimal(100) * matched / total).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP)
                  for matched in range(total + 1)}
        if histogram.keys() <= lookup:
            candidates.append(total)
    return {"samples": len(scores), "histogram": {str(score): count for score, count in sorted(histogram.items())},
            "ties": sum(comb(count, 2) for count in histogram.values()), "pairs": comb(len(scores), 2),
            "compatible_reference_counts": candidates, "actual_reference_count_verified": False}


def coverage_screen(series, bands, *, pixel_step, windows=(15, 25, 40)):
    if not isfinite(pixel_step) or pixel_step <= 0 or len(bands) != 2:
        raise ValueError("Expect two bands and a positive figure scale")
    passes = Counter()
    rejected = Counter()
    for points, width, shift, strict in product(series, windows, (-pixel_step, 0, pixel_step), (False, True)):
        if abs(bands[0] - bands[1]) <= 2 * width:
            rejected["overlapping"] += 1
            continue
        selected = [point for point in points if not strict or point[2]]
        for band in bands:
            center = band + shift
            window = sorted((column, x) for column, x, _ in selected if abs(x - center) <= width)
            if (len(window) < max(3, ceil(0.7 * (2 * width / pixel_step)))
                    or not window[0][1] < center < window[-1][1]
                    or any(b[0] - a[0] > 2 for a, b in zip(window, window[1:]))):
                rejected["coverage"] += 1
                break
        else:
            passes["strict" if strict else "all"] += 1
    return {"tested": sum(passes.values()) + sum(rejected.values()), "passed": dict(passes),
            "rejected": dict(rejected), "origin": "DIGITIZED_MANUSCRIPT_FIGURE"}


def ratio_error_bounds(relative_band_error):
    error = float(relative_band_error)
    if not isfinite(error) or not 0 <= error < 1:
        raise ValueError("Require a relative band error below one")
    return [100 * ((1 - error) / (1 + error) - 1), 100 * ((1 + error) / (1 - error) - 1)]


def assess_claims(evidence, requirements):
    missing = {claim: [item for item in needed if evidence.get(item) is not True]
               for claim, needed in requirements.items()}
    return {claim: {"status": "HOLD" if absent else "READY_FOR_HUMAN_REVIEW", "missing": absent}
            for claim, absent in missing.items()}


def review_project(directory):
    """Read the approved working document and figure traces via fixed, local paths."""
    from io import BytesIO
    from docx import Document

    directory = Path(directory)
    if directory.resolve() != directory:
        raise ValueError("Redirected research directory")
    document_path = directory / "final" / "LS-RAMAN-01.docx"
    figure_path = directory / "raman-figure-2-digitized.csv"
    for path in (document_path, figure_path):
        if path.resolve() != path or not path.is_file() or path.stat().st_size > 8 * 1024 * 1024:
            raise ValueError("Research artifact is unavailable or outside the bounded input")
    doc_bytes = document_path.read_bytes()
    csv_bytes = figure_path.read_bytes()
    document = Document(BytesIO(doc_bytes))
    table = document.tables[0]
    if [cell.text.strip() for cell in table.rows[0].cells][:2] != ["Oil Sample", "Similarity Score (%)"]:
        raise ValueError("Unexpected score table")
    scores = score_resolution(row.cells[1].text for row in table.rows[1:])
    series = defaultdict(list)
    for row in csv.DictReader(csv_bytes.decode("utf-8-sig").splitlines()):
        coordinate = float(row["approx_raman_shift_cm_inverse"])
        if not isfinite(coordinate):
            raise ValueError("Nonfinite figure coordinate")
        series[row["plot_series"]].append((int(row["image_x_pixel"]), coordinate,
                                          row["strict_color_support"].casefold() == "true"))
    if not series:
        raise ValueError("No digitized figure traces")
    return {
        "source": "projects.raman.evidence_review",
        "scope": "LOCAL_FIGURE_AND_SCORE_AUDIT",
        "input_sha256": [sha256(data).hexdigest() for data in (doc_bytes, csv_bytes)],
        "reported_scores": scores,
        "trace_points": sum(map(len, series.values())),
        "candidate_coverage": {name: coverage_screen(series.values(), bands, pixel_step=6.4892)
                               for name, bands in {"UI": (1655, 1440), "MBI": (3010, 2855)}.items()},
        "illustrative_ratio_error_percent": ratio_error_bounds(0.05),
        "claim_gates": assess_claims({}, {
            "classification": ("instrument_export", "calibration", "independent_batches"),
            "oxidation": ("instrument_export", "calibration", "independent_oxidation_assay"),
            "SAI": ("author_confirmed_definition", "instrument_export"),
            "originality": ("documented_production_routes", "independent_batches", "baseline_comparison"),
        }),
        "scientific_status": "HOLD",
        "verified": True,
    }
