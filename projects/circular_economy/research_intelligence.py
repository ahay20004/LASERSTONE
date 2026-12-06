import csv
import json
import math
import statistics
import webbrowser
from pathlib import Path
from html import escape

from projects.circular_economy.cei_intelligence import (
    information_value, survey_intake,
    sensitivity_analysis
)

ROOT = Path(__file__).resolve().parents[2]
REPORTS = ROOT / "reports" / "circular_economy"

def survey_summary(path):
    data = survey_intake(path)
    values = [r["annual_kg"] for r in data["accepted"]]
    n = len(values)
    rejected = len(data["rejected"])
    total = n + rejected

    return {
        "accepted": n,
        "rejected": rejected,
        "acceptance_rate": n/total if total else None,
        "annual_kg_sample_total": sum(values) if n else None,
        "mean_kg": statistics.mean(values) if n else None,
        "median_kg": statistics.median(values) if n else None,
        "sd_kg": statistics.stdev(values) if n > 1 else None,
        "evidence": "SELF_REPORTED",
        "scientific_validation": False
    }

def compare_measurements(prior, conventional, laser,
                         payoff_a, payoff_b):
    c = information_value(
        prior, conventional[0], conventional[1],
        payoff_a, payoff_b, conventional[2]
    )
    l = information_value(
        prior, laser[0], laser[1],
        payoff_a, payoff_b, laser[2]
    )
    return {
        "conventional_NMV": c["NMV"],
        "laser_NMV": l["NMV"],
        "incremental_net_value": l["NMV"]-c["NMV"],
        "incremental_information_value": l["EVSI"]-c["EVSI"],
        "unit": "SAR/tonne"
    }

def demo_report():
    result = compare_measurements(
        0.4, (0.7,0.7,10), (0.9,0.9,35),
        (500,-100), (200,100)
    )
    return {
        "comparison": result,
        "sensitivity": sensitivity_analysis(),
        "evidence": "SYNTHETIC_ONLY",
        "scientific_validation": False,
        "release_authorized": False
    }

def sensitivity_svg():
    rows = sensitivity_analysis()
    parts = [
        '<svg xmlns="http://www.w3.org/2000/svg" '
        'viewBox="0 0 520 350" role="img" '
        'aria-label="Synthetic economic sensitivity">',
        '<rect width="520" height="350" fill="white"/>',
        '<text x="260" y="25" text-anchor="middle" '
        'font-size="15">Net information value (SAR/tonne)</text>'
    ]

    costs = [0,35,70,120]
    rates = [0.5,0.6,0.7,0.8,0.9,1.0]

    for i,cost in enumerate(costs):
        parts.append(
            f'<text x="{150+i*100}" y="55" '
            f'text-anchor="middle">{cost}</text>'
        )

    for j,rate in enumerate(rates):
        parts.append(
            f'<text x="80" y="{90+j*38}" '
            f'text-anchor="end">{rate:.0%}</text>'
        )

    for row in rows:
        i = costs.index(row["measurement_cost"])
        j = rates.index(row["sensitivity"])
        v = row["NMV"]
        x,y = 103+i*100,65+j*38
        color = "#c9e8d2" if v > 1e-9 else (
            "#f3caca" if v < -1e-9 else "#dddddd"
        )
        parts.append(
            f'<rect x="{x}" y="{y}" width="94" '
            f'height="34" fill="{color}"/>'
            f'<text x="{x+47}" y="{y+22}" '
            f'text-anchor="middle">{v:.1f}</text>'
        )

    parts.append(
        '<text x="300" y="320" text-anchor="middle">'
        'Measurement cost (SAR/tonne)</text>'
        '<text x="260" y="343" text-anchor="middle" '
        'font-size="11">SYNTHETIC ONLY</text></svg>'
    )
    return "".join(parts)

def export_research():
    REPORTS.mkdir(parents=True, exist_ok=True)
    report = demo_report()

    (REPORTS/"research_report.json").write_text(
        json.dumps(report, indent=2, allow_nan=False),
        encoding="utf-8"
    )

    rows = report["sensitivity"]

    with (REPORTS/"research_table.csv").open(
        "w", newline="", encoding="utf-8"
    ) as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)

    (REPORTS/"economic_sensitivity.svg").write_text(
        sensitivity_svg(), encoding="utf-8"
    )

    return report

def research_panel():
    report = demo_report()
    c = report["comparison"]

    rows = "".join(
        f"<tr><td>{escape(k)}</td><td>{v:.2f}</td></tr>"
        for k,v in c.items() if isinstance(v,(int,float))
    )

    return f"""
<section id="ls-cei-research" class="section"
style="background:#102b47;color:#effaff;
border:1px solid #267b9b;border-radius:16px;
padding:20px;margin:24px auto;max-width:1100px">
<h2>LASERSTONE &mdash; Circular Economy Research</h2>
<p lang="ar" dir="rtl">
&#1575;&#1604;&#1575;&#1602;&#1578;&#1589;&#1575;&#1583;
&#1575;&#1604;&#1583;&#1575;&#1574;&#1585;&#1610;
</p>
<p>SYNTHETIC ONLY - NOT FIELD VALIDATION</p>
<h3>Conventional versus laser measurement</h3>
<p>Unit: SAR/tonne</p>
<div style="overflow-x:auto">
<table>{rows}</table>
</div>
<div style="max-width:760px;margin:auto;color:black">
{sensitivity_svg()}
</div>
<p>Scientific validation: NOT ESTABLISHED</p>
<p>Public release: NOT AUTHORIZED</p>
</section>
"""

def inject_panel(html):
    if html.count("</main>") != 1:
        raise ValueError("Unexpected UI layout")
    if 'id="ls-cei-research"' in html:
        raise ValueError("Duplicate CE panel")
    return html.replace(
        "</main>", research_panel()+"</main>", 1
    )

def build_research_studio():
    from local_unified_view import build

    export_research()
    original = build()
    html = original.read_text(encoding="utf-8")

    target = original.parent / "circular_economy.html"
    target.write_text(inject_panel(html), encoding="utf-8")
    return target

if __name__ == "__main__":
    page = build_research_studio()
    print("CE RESEARCH STUDIO:", page)
    webbrowser.open(page.as_uri())
