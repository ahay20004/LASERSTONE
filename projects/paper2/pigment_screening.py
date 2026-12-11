"""Reproduce Paper II from publisher-byte inputs, without network access."""
import argparse
import csv
from hashlib import sha256
from math import sqrt
from itertools import combinations, product
import json
from pathlib import Path
import re
from xml.etree import ElementTree

import numpy as np

from projects.paper2 import gate_g2, gate_g3, gate_g4

PCAD = {"NCHL001": ("acetone (Ace)", "Jeffrey, 1997"),
        "NCHL002": ("acetone (Ace)", "Kobayashi, 2013"),
        "NCHL008": ("methanol", "Kobayashi, 2013")}
PCAD_CASES = (
    ("NCHL001", "NCHL002", "same solvent, different sources"),
    ("NCHL002", "NCHL008", "solvent contrast, same cited source"),
    ("NCHL001", "NCHL008", "solvent and source differ"),
)
CW = (("publisher-mmc3.txt", "tbl1", 8), ("mmc2.txt", "tbl2", 22))
INTERVALS = {"blue": (450, 400, 550), "red": (660, 600, 700)}
TABLE_CHECK_MAX_DEVIATION = 0.05
TABLE1_ALIASES = {"Chlorophyll C3": "Chlorophyll-c3", "chlorophyll c2": "Chlorophyll-c2"}
TABLE2_ALIASES = {"B,e-carotene": "β,ε-carotene", "B,B-carotene": "β,β-carotene"}


def checksum(path):
    return sha256(path.read_bytes()).hexdigest()


def load_inputs(folder):
    sources = json.loads((folder / "retrieval.json").read_text(encoding="utf-8"))
    for name, entry in sources.items():
        if checksum(folder / name) != entry["sha256"]:
            raise ValueError(f"Source checksum mismatch: {name}")
    article = ElementTree.parse(folder / "pmc.xml")
    records = {}
    for name, (solvent, reference) in PCAD.items():
        artifact = f"{name}.absorption.txt"
        entry = sources[artifact]
        spectrum, digest = gate_g4.load(folder / artifact)
        if digest != entry["sha256"]:
            raise ValueError(f"PhotochemCAD checksum mismatch: {name}")
        records[name] = (spectrum, dict(id=name, compound="Chlorophyll-a",
            solvent=solvent, published_reference=reference, wavelength_unit="nm",
            signal_unit="unspecified in export; relative shape only", filename=artifact,
            series=entry["header"], study="PhotochemCAD", **entry))
    for filename, table, n_pigments in CW:
        entry = sources[filename]
        with (folder / filename).open(encoding="utf-8-sig", newline="") as stream:
            header, *rows = list(csv.reader(stream, delimiter="\t"))
        columns = header[1:n_pigments+1]
        first_peak_rows = []
        for row in article.findall(f".//table-wrap[@id='{table}']//tbody/tr"):
            cells = ["".join(x.itertext()).strip() for x in row.findall("td")]
            if len(cells) == 6:
                first_peak_rows.append(cells)
        if len(columns) != n_pigments or len(first_peak_rows) != n_pigments:
            raise ValueError(f"Pigment count mismatch for {filename}")
        values = []
        for row in rows:
            if not any(row):
                continue
            if len(row) < n_pigments + 1 or any(row[n_pigments+1:]):
                raise ValueError(f"Unexpected populated columns in {filename}")
            values.append(row[:n_pigments+1])
        matrix = np.asarray(values, dtype=float)
        if not np.all(np.diff(matrix[:, 0]) < 0) or not np.all(np.isfinite(matrix)):
            raise ValueError(f"Invalid measured grid in {filename}")
        matrix = matrix[::-1]
        aliases = TABLE1_ALIASES if table == "tbl1" else TABLE2_ALIASES
        for index, (column, meta) in enumerate(zip(columns, first_peak_rows), 1):
            compound, vendor, lot, solvent, peak, coefficient = meta
            tokenize = lambda s: re.sub(r"[^\w]", "", s.lower())
            if tokenize(aliases.get(column, column)) != tokenize(compound):
                raise ValueError(f"Table to file identity mismatch: {column} / {compound}")
            key = f"CW-{table[-1]}-{index:02d}"
            spectrum = matrix[:, [0, index]]
            estimate = float(np.interp(float(peak), spectrum[:, 0], spectrum[:, 1]))
            relative_difference = abs(estimate - float(coefficient)) / float(coefficient)
            records[key] = (spectrum, dict(id=key, compound=compound,
                wavelength_unit="nm", signal_unit="m² mg⁻¹ on article table scale",
                unit_note="Methods prose gives m² g⁻¹; publisher files have no unit row. "
                          "Compare first listed peak numerics against Tables 1–2.",
                filename=filename, series=column, vendor=vendor, lot=lot, solvent=solvent,
                published_first_peak_nm=float(peak),
                published_first_peak_m2_per_mg=float(coefficient),
                interpolated_at_table_peak=estimate, table_peak_relative_difference=relative_difference,
                absolute_screen_eligible=relative_difference <= TABLE_CHECK_MAX_DEVIATION,
                published_reference="Clementson and Wojtasiewicz, 2019", study="Clementson and Wojtasiewicz", **entry))
    return records


def sample(spectrum, grid):
    if not (spectrum[0, 0] <= grid[0] and grid[-1] <= spectrum[-1, 0]):
        raise ValueError("Extrapolation is outside the study domain")
    return np.interp(grid, *spectrum.T)


def normalized(signal):
    return (signal - signal.min()) / np.ptp(signal)


def shape_pair(a, b, step=1.0, limits=None):
    check = gate_g2.validate(a, b, step)
    if check["status"] != "PASS":
        raise ValueError(check["errors"])
    low, high = max(a[0, 0], b[0, 0]), min(a[-1, 0], b[-1, 0])
    if limits:
        low, high = max(limits[0], low), min(limits[1], high)
    grid = np.arange(low, high + 1e-10, step)
    if len(grid) < 6:
        raise ValueError("Insufficient common grid")
    na, nb = (normalized(sample(x, grid)) for x in (a, b))
    integrate = np.trapezoid
    result = dict(start_nm=float(grid[0]), last_grid_nm=float(grid[-1]), points=len(grid),
                  rmse=float(np.sqrt(np.mean((na - nb)**2))),
                  pearson=float(np.corrcoef(na, nb)[0, 1]),
                  area_overlap=float(integrate(np.minimum(na,nb),grid)
                                     / integrate(np.maximum(na,nb),grid)))
    return result, (grid, na, nb)


def sampled_peak(spectrum, low, high):
    selected = spectrum[(spectrum[:, 0] >= low) & (spectrum[:, 0] <= high)]
    return float(selected[selected[:, 1].argmax(), 0])


def pump_score(spectrum, center, fwhm, low, high):
    # Spectral weighting is an explicit computational scenario, not a pump measurement.
    grid = np.arange(low, high + .01, .5)
    signal = sample(spectrum, grid)
    weights = np.exp(-4*np.log(2)*((grid-center)/fwhm)**2)
    return float(np.trapezoid(signal * weights, grid) / np.trapezoid(weights, grid))


def tau_b(a, b):
    i, j = np.triu_indices(len(a), 1)
    da, db = np.sign(a[i] - a[j]), np.sign(b[i] - b[j])
    scale = sqrt(int(np.count_nonzero(da)) * int(np.count_nonzero(db)))
    return float(np.dot(da,db) / scale) if scale else None


def archive_audit(source):
    def numeric(filename):
        with (source / filename).open(encoding="utf-8-sig", newline="") as stream:
            rows = csv.reader(stream, delimiter="\t")
            next(rows)
            return np.asarray([row[:9] for row in rows if any(row)], dtype=float)
    archive = numeric("archive-mmc3.txt")
    publisher = numeric("publisher-mmc3.txt")
    shared = archive[:len(publisher)]
    if not np.array_equal(shared[:, 0], publisher[:, 0]):
        raise ValueError("Publisher archive audit needs a common measured grid")
    return dict(archive_rows=len(archive), publisher_rows=len(publisher),
        archive_c2_equals_c3_rows=int((archive[:, 7] == archive[:, 8]).sum()),
        publisher_c2_equals_c3_rows=int((publisher[:, 7] == publisher[:, 8]).sum()),
        maximum_abs_difference_by_pigment=np.max(np.abs(shared[:, 1:]-publisher[:, 1:]),axis=0).tolist(),
        selected="publisher-mmc3.txt",
        rationale="Publisher c2 is distinct; published Tables 1–2 anchor identity and magnitude.")


def screening(records, include_flagged=False):
    eligible = {key: item for key,item in records.items() if key.startswith("CW-")}
    solvents = sorted({meta["solvent"] for _, meta in eligible.values()})
    scores, summaries = [], []
    cases = product(solvents, INTERVALS.items(), (-5,0,5), (10,20,30))
    for solvent, (band,(nominal,low,high)), offset, width in cases:
        # At red wavelengths only the chlorophyll set supplies the bands of interest.
        if band == "red" and solvent != "90% acetone":
            continue
        center = nominal + offset
        cohort = {key:item for key,item in eligible.items() if item[1]["solvent"] == solvent
                  and (include_flagged or item[1]["absolute_screen_eligible"])}
        block = []
        for key,(spectrum,meta) in cohort.items():
            peak = sampled_peak(spectrum, low, high)
            block.append(dict(solvent=solvent, band=band, center_nm=center, fwhm_nm=width,
                id=key, compound=meta["compound"], peak_nm=peak, peak_distance_nm=abs(center-peak),
                weighted_absorption_m2_per_mg=pump_score(spectrum, center,width,low,high)))
        scores.extend(block)
        distance = np.array([row["peak_distance_nm"] for row in block])
        intensity = np.array([row["weighted_absorption_m2_per_mg"] for row in block])
        baseline_best = [row["compound"] for row,value in zip(block,distance) if value == distance.min()]
        weighted_best = block[int(intensity.argmax())]["compound"]
        tau = tau_b(-distance,intensity)
        summaries.append(dict(solvent=solvent, band=band, center_nm=center, fwhm_nm=width,
            candidates=len(block), peak_only_best=baseline_best, weighted_best=weighted_best,
            weighted_best_in_peak_only_set=weighted_best in baseline_best,
            kendall_tau_b=tau))
    return scores,summaries


def write_rows(path, rows):
    with path.open("w",encoding="utf-8",newline="") as f:
        writer = csv.DictWriter(f,fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def run(source, output):
    output.mkdir(parents=True,exist_ok=True)
    records = load_inputs(source)
    matched = []
    cad = []
    for left,right,design in PCAD_CASES:
        a,b = records[left][0],records[right][0]
        result,values = shape_pair(a,b)
        result.update(left=left,right=right,condition=design,g4=gate_g4.compute(a,b))
        for band, lo, hi in (("blue",380,500),("red",600,700)):
            pa,pb = (sampled_peak(x,lo,hi) for x in (a,b))
            result[band] = dict(left_nm=pa,right_nm=pb,delta_right_minus_left_nm=pb-pa)
        write_rows(output / f"{left}-{right}.csv", [dict(wavelength_nm=x,a=y,b=z)
                   for x,y,z in zip(*values)])
        cad.append(result)
    for (left,(a,meta)),(right,(b,other)) in combinations(records.items(),2):
        if not left.startswith("CW-") or not right.startswith("CW-") or meta["solvent"] != other["solvent"]:
            continue
        result,_ = shape_pair(a,b,limits=(350.5,800))
        peak_a,peak_b=(sampled_peak(x,350.5,800) for x in (a,b))
        matched.append(dict(left=left,right=right,solvent=meta["solvent"],
            peak_a_nm=peak_a,peak_b_nm=peak_b,delta_nm=peak_b-peak_a,**result))
    scores,summaries=screening(records)
    additional_scores,additional_summaries=screening(records,include_flagged=True)
    flagged_solvents = {meta["solvent"] for _,meta in records.values()
                        if meta.get("absolute_screen_eligible") is False}
    sensitivity_scores = [row for row in additional_scores if row["solvent"] in flagged_solvents]
    sensitivity_scenarios = [row for row in additional_summaries if row["solvent"] in flagged_solvents]
    if sensitivity_scores:
        write_rows(output/"screening_flagged_scores.csv",sensitivity_scores)
        write_rows(output/"screening_flagged_scenarios.csv",sensitivity_scenarios)
    write_rows(output/"matched_solvent_pairs.csv",matched)
    write_rows(output/"screening_scores.csv",scores)
    write_rows(output/"screening_scenarios.csv",summaries)
    meta = [dict(item,points=len(a),min_nm=float(a[0,0]),max_nm=float(a[-1,0]),
                 negative_points=int((a[:,1]<0).sum())) for a,item in records.values()]
    write_rows(output/"spectra_long.csv", [dict(id=key,wavelength_nm=x,published_signal=y)
               for key,(a,_) in records.items() for x,y in a])
    report=dict(records=meta, matched_solvent_pairs=len(matched), pcad_comparisons=cad,
        screening_scenarios=summaries, flagged_inclusion_sensitivity=sensitivity_scenarios,
        table_check_max_relative_deviation=TABLE_CHECK_MAX_DEVIATION, archive_audit=archive_audit(source), claims_gate=gate_g3.evaluate(["absorption"]))
    (output/"analysis.json").write_text(json.dumps(report,ensure_ascii=False,indent=2,allow_nan=False),
                                        encoding="utf-8")
    return report


if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source",type=Path)
    parser.add_argument("output",type=Path)
    args=parser.parse_args()
    run(args.source,args.output)
