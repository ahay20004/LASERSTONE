import os

from project_registry import PROJECT_REGISTRY


def discover_engines(root_dir="."):

    engines = []

    for folder, _, files in os.walk(root_dir):

        if "__pycache__" in folder:
            continue

        for file in files:

            if file.endswith("_engine.py"):

                engine_name = file.replace(
                    ".py",
                    ""
                )

                engines.append(
                    engine_name
                )

    return sorted(set(engines))


def show_discovered_engines():

    engines = discover_engines()

    print(
        "\n=== LASERSTONE AUTO REGISTRY ===\n"
    )

    for index, engine in enumerate(
        engines,
        start=1
    ):

        print(
            f"{index}. {engine}"
        )

    print("\n----------------------------")

    print(
        f"Total Engines Found: {len(engines)}"
    )


def registry_coverage(discovered, registered):
    """Measure name registration, not runtime or scientific readiness."""
    discovered = set(discovered)
    registered = set(registered)
    matched = discovered & registered
    return {
        "discovered": len(discovered),
        "registered": len(registered),
        "matched": len(matched),
        "missing": sorted(discovered - registered),
        "extra": sorted(registered - discovered),
        "coverage": round(100 * len(matched) / len(discovered), 2) if discovered else 0,
    }


def compare_with_registry():
    report = registry_coverage(discover_engines(), PROJECT_REGISTRY)
    total_discovered = report["discovered"]
    total_registered = report["registered"]
    missing_engines = report["missing"]
    extra_registered = report["extra"]
    total_missing = len(missing_engines)
    coverage = report["coverage"]

    print(
        "\n=== REGISTRY COVERAGE REPORT ===\n"
    )

    print(
        f"Discovered Engines: {total_discovered}"
    )

    print(
        f"Registered Engines: {total_registered}"
    )

    print(
        f"Missing Engines: {total_missing}"
    )
    print(
    f"Registered But Not Discovered: {len(extra_registered)}")

    print(
        f"Registry Coverage: {coverage}%"
    )

    print(
        "\n=== MISSING ENGINES ===\n"
    )

    if not missing_engines:

        print("All discovered engines are registered.")

    else:

        for index, engine in enumerate(
            missing_engines,
            start=1
        ):

            print(
                f"{index}. {engine}"
            )

def suggest_missing_registry_entries():

    discovered_engines = discover_engines()
    registered_engines = list(PROJECT_REGISTRY.keys())

    missing_engines = []

    for engine in discovered_engines:

        if engine not in registered_engines:
            missing_engines.append(engine)

    print("\n=== SUGGESTED REGISTRY ENTRIES ===\n")

    for engine in missing_engines:

        print(f'"{engine}": {{')
        print('    "status": "PENDING_VALIDATION",')
        suggested_category = suggest_category(engine)
        print(
            f'    "category": "{suggested_category}",'
        )
        print('    "standardized": False,')
        print('    "dashboard_visible": False,')
        print('    "inputs": [')
        print('        # Populate from verified engine interface')
        print('    ],')
        print('    "outputs": [')
        print('        # Populate from verified engine interface')
        print('    ]')
        print('},\n')


def category_report():

    category_counts = {}

    for engine_name, info in PROJECT_REGISTRY.items():

        category = info.get(
            "category",
            "Unclassified"
        )

        if category not in category_counts:
            category_counts[category] = 0

        category_counts[category] += 1

    print("\n=== CATEGORY ANALYSIS REPORT ===\n")

    for category, count in sorted(category_counts.items()):

        print(
            f"{category}: {count}"
        )

    print("\n----------------------------")

    print(
        f"Total Categories: {len(category_counts)}"
    )

    print(
        f"Total Registered Engines: {len(PROJECT_REGISTRY)}"
    )
    
def suggest_category(engine_name):

    engine_name = engine_name.lower()

    if "audit" in engine_name:
        return "System Audit"

    elif "dashboard" in engine_name:
        return "User Interface"

    elif "gui" in engine_name:
        return "User Interface"

    elif "laser" in engine_name:
        return "Laser Engineering"

    elif "prediction" in engine_name:
        return "Scientific Prediction"

    elif "recommendation" in engine_name:
        return "Decision Support"

    elif "health" in engine_name:
        return "System Health"

    elif "runtime" in engine_name:
        return "Runtime Monitoring"

    elif "mission" in engine_name:
        return "Mission Control"

    elif "evolution" in engine_name:
        return "Evolution Analysis"

    elif "control" in engine_name:
        return "System Control"

    elif "beam" in engine_name:
        return "Laser Engineering"
    elif "efficiency" in engine_name:
        return "Performance Analysis"

    elif "dependency" in engine_name:
        return "Infrastructure Intelligence"

    elif "export" in engine_name:
        return "Data Export"

    elif "snapshot" in engine_name:
        return "System Monitoring"

    elif "discovery" in engine_name:
         return "Artificial Intelligence"
    
    else:
        return "Unclassified"

if __name__ == "__main__":

    show_discovered_engines()
    compare_with_registry()
    category_report()
    suggest_missing_registry_entries()