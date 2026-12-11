"""Numerically cross-check registered output by a separate formulation."""
from bisect import bisect_left
from csv import DictReader
from math import exp, fsum, isclose, log, sqrt
import json


def rows(path):
    with path.open(encoding="utf-8", newline="") as stream:
        yield from DictReader(stream)


def signal(path):
    lines = path.read_text(encoding="utf-8-sig").splitlines()
    return sorted(tuple(map(float,line.split())) for line in lines[1:] if line.strip())


def sampled(points,wavelength):
    i = bisect_left(points,(wavelength,))
    if i < len(points) and points[i][0] == wavelength:
        return points[i][1]
    if not 0 < i < len(points):
        raise ValueError("Independent comparison would extrapolate")
    x,a = points[i-1]
    y,b = points[i]
    return ((y - wavelength)*a + (wavelength - x)*b)/(y-x)


def check(numerical,source):
    analysis = json.loads((numerical/"analysis.json").read_text(encoding="utf-8"))
    cases = analysis["pcad_comparisons"]
    for case in cases:
        raw = [signal(source/f"{case[name]}.absorption.txt") for name in ("left","right")]
        low = max(points[0][0] for points in raw)
        high = min(points[-1][0] for points in raw)
        n = int(high-low)+1
        if n != case["points"]:
            raise ValueError("Independent grid count differs")
        normalized = []
        for points in raw:
            values = [sampled(points,low+i) for i in range(n)]
            normalized.append([(v-min(values))/(max(values)-min(values)) for v in values])
        a,b = normalized
        ma,mb = fsum(a)/n,fsum(b)/n
        centered = list(zip((x-ma for x in a),(y-mb for y in b)))
        p = fsum(x*y for x,y in centered)/sqrt(fsum(x*x for x,_ in centered)*fsum(y*y for _,y in centered))
        err = sqrt(fsum((x-y)**2 for x,y in zip(a,b))/n)
        lower = list(map(min,zip(a,b)))
        upper = list(map(max,zip(a,b)))
        integrate = lambda v: fsum(v[1:-1])+(v[0]+v[-1])/2
        for key,value in (("rmse",err),("pearson",p),("area_overlap",integrate(lower)/integrate(upper))):
            if not isclose(value,case[key],rel_tol=1e-10,abs_tol=1e-12):
                raise ValueError(f"Independent shape calculation disagrees for {key}")
        for band,start,end in (("blue",380,500),("red",600,700)):
            peaks = [max((point for point in data if start<=point[0]<=end),key=lambda row:row[1])[0] for data in raw]
            if peaks != [case[band]["left_nm"],case[band]["right_nm"]]:
                raise ValueError("Independent native peak calculation differs")
    grouped = {}
    for row in rows(numerical/"spectra_long.csv"):
        grouped.setdefault(row["id"],[]).append((float(row["wavelength_nm"]),float(row["published_signal"])))
    groups = {}
    for row in rows(numerical/"screening_scores.csv"):
        key = row["solvent"], row["band"], int(row["center_nm"]), int(row["fwhm_nm"])
        groups.setdefault(key,[]).append(row)
    if len(groups) != len(analysis["screening_scenarios"]):
        raise ValueError("Independent scenario count differs")
    differences = 0
    weighted_checks = 0
    for s in analysis["screening_scenarios"]:
        key = s["solvent"],s["band"],s["center_nm"],s["fwhm_nm"]
        _,band,center,width = key
        lo,hi = (400,550) if band=="blue" else (600,700)
        weighted, baseline = {},{}
        for row in groups[key]:
            data = grouped[row["id"]]
            grid = [lo+i/2 for i in range(2*(hi-lo)+1)]
            weights = [exp(-4*log(2)*((x-center)/width)**2) for x in grid]
            weights[0] /= 2
            weights[-1] /= 2
            value = fsum(sampled(data,x)*w for x,w in zip(grid,weights))/fsum(weights)
            if not isclose(value,float(row["weighted_absorption_m2_per_mg"]),rel_tol=1e-10,abs_tol=1e-12):
                raise ValueError("Independent weighted integral differs")
            weighted[row["compound"]] = value
            peak = max((x for x in data if lo<=x[0]<=hi),key=lambda x:x[1])[0]
            baseline[row["compound"]] = abs(center-peak)
            weighted_checks += 1
        first = max(weighted,key=weighted.get)
        ties = {x for x,v in baseline.items() if v==min(baseline.values())}
        if first != s["weighted_best"] or ties != set(s["peak_only_best"]):
            raise ValueError("Independent scenario ranking differs")
        differences += int(first not in ties)
    claims = analysis["claims_gate"]["claims"]
    unsupported = ["optical_gain","laser_threshold","stimulated_emission","spectral_similarity_repeatability"]
    if not all(claims[k]["status"]=="NOT_SUPPORTED" for k in unsupported):
        raise ValueError("Absorption-only claims boundary failed")
    return {"status":"PASS","origin":"LOCAL_INDEPENDENT_CALCULATION",
            "shape_cases":len(cases),"scenario_count":len(groups),"weighted_integrals":weighted_checks,
            "different_first_choices":differences,"unsupported_claims":unsupported,
            "independent_physical_validation":False,"independent_human_review":False}
