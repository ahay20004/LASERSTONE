import math
import csv
import json
from pathlib import Path

def nonnegative(*values):
    if not all(math.isfinite(v) and v >= 0 for v in values):
        raise ValueError("Invalid nonnegative input")

def probability(value):
    if not 0 <= value <= 1:
        raise ValueError("Invalid probability")

def mass_flow(daily_kg, days, recovery):
    nonnegative(daily_kg, days)
    probability(recovery)
    if days > 366:
        raise ValueError("Invalid operating days")
    total = daily_kg * days
    recovered = total * recovery
    return {
        "annual_kg": total,
        "recovered_kg": recovered,
        "residual_kg": total - recovered
    }

def economics(mass, price, costs, avoided=0):
    nonnegative(mass, price, costs, avoided)
    revenue = mass * price
    return {
        "revenue": revenue,
        "cost": costs,
        "avoided_cost": avoided,
        "profit": revenue + avoided - costs
    }

def information_value(prior, sensitivity, specificity,
                      payoff_a, payoff_b, cost):
    for value in (prior, sensitivity, specificity):
        probability(value)
    nonnegative(cost)

    if len(payoff_a) != 2 or len(payoff_b) != 2:
        raise ValueError("Two quality states required")

    if not all(math.isfinite(x)
               for x in (*payoff_a, *payoff_b)):
        raise ValueError("Invalid payoff")

    actions = [payoff_a, payoff_b]
    q = 1 - prior

    baseline = max(
        prior*a[0] + q*a[1] for a in actions
    )

    high = max(
        prior*sensitivity*a[0] +
        q*(1-specificity)*a[1] for a in actions
    )

    low = max(
        prior*(1-sensitivity)*a[0] +
        q*specificity*a[1] for a in actions
    )

    perfect = (
        prior*max(a[0] for a in actions) +
        q*max(a[1] for a in actions)
    )

    evsi = high + low - baseline
    evpi = perfect - baseline

    return {
        "baseline": baseline,
        "EVSI": evsi,
        "EVPI": evpi,
        "NMV": evsi-cost,
        "break_even_cost": evsi
    }

def scenario_optimization(scenarios):
    if not scenarios:
        raise ValueError("No scenarios")
    if not all(math.isfinite(s["profit"]) for s in scenarios):
        raise ValueError("Invalid scenario profit")
    return max(scenarios, key=lambda s: s["profit"])

def sensitivity_analysis():
    rows = []
    for accuracy in (0.5, 0.6, 0.7, 0.8, 0.9, 1.0):
        for cost in (0, 35, 70, 120):
            result = information_value(
                0.4, accuracy, accuracy,
                (500, -100), (200, 100), cost
            )
            rows.append({
                "sensitivity": accuracy,
                "specificity": accuracy,
                "measurement_cost": cost,
                **result,
                "evidence": "SYNTHETIC_ONLY"
            })
    return rows

def survey_intake(path):
    required = {"SITE_ID", "DAILY_KG", "DAYS_YEAR"}
    seen = set()
    accepted = []
    rejected = []

    with open(path, encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)

        if not required.issubset(reader.fieldnames or []):
            raise ValueError("Missing standardized columns")

        for number, row in enumerate(reader, 2):
            try:
                site = row["SITE_ID"].strip()
                if not site or site in seen:
                    raise ValueError("Invalid or duplicate ID")

                daily = float(row["DAILY_KG"])
                days = float(row["DAYS_YEAR"])
                result = mass_flow(daily, days, 0)

                accepted.append({
                    "SITE_ID": site,
                    "annual_kg": result["annual_kg"],
                    "evidence": "SELF_REPORTED"
                })
                seen.add(site)

            except (ValueError, TypeError, AttributeError) as e:
                rejected.append({
                    "row": number,
                    "reason": str(e)
                })

    return {"accepted": accepted, "rejected": rejected}

def export_demo():
    folder = Path("reports/circular_economy")
    folder.mkdir(parents=True, exist_ok=True)

    rows = sensitivity_analysis()

    with (folder/"cei_sensitivity.csv").open(
            "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)

    report = {
        "evidence": "SYNTHETIC_ONLY",
        "scientific_validation": False,
        "mass_flow": mass_flow(100, 300, 0.8),
        "economics": economics(24000, 0.5, 8000),
        "information_value": information_value(
            0.4, 0.9, 0.9,
            (500, -100), (200, 100), 35
        ),
        "sensitivity_cases": len(rows)
    }

    (folder/"cei_report.json").write_text(
        json.dumps(report, indent=2), encoding="utf-8"
    )

    print(json.dumps(report, indent=2))

if __name__ == "__main__":
    export_demo()
