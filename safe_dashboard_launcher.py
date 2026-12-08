import os
import sys
import traceback
from copy import deepcopy

ROOT_DIR = os.path.abspath(os.path.dirname(__file__))
CORE_DIR = os.path.join(ROOT_DIR, "core")
DATABASE_DIR = os.path.join(ROOT_DIR, "database")

for path in [ROOT_DIR, CORE_DIR, DATABASE_DIR]:
    if path not in sys.path:
        sys.path.insert(0, path)

from entry_gateway import open_entry_gateway

def load_plants():
    try:
        from plants_data import plants
        return plants

    except Exception as error:
        print("PLANTS LOAD ERROR:")
        print(error)
        return []


def load_dashboard():
    try:
        from dashboard import launch_dashboard
        return launch_dashboard

    except Exception as error:
        print("DASHBOARD LOAD ERROR:")
        print(error)
        return None
def prepare_dashboard_plants(plants):

    try:
        from main import analyze_plant
        from global_ranking_engine import rank_plants

    except Exception as error:
        print("DASHBOARD PREPARATION IMPORT ERROR:")
        print(error)
        return []

    analyzed_plants = []

    for plant in plants:

        try:
            analyzed_plant = analyze_plant(deepcopy(plant))

            if analyzed_plant.get("valid") is True and analyzed_plant.get("evidence_decision", {}).get("decision") == "HOLD":
                analyzed_plants.append(analyzed_plant)

        except Exception as error:
            print("PLANT ANALYSIS ERROR:")
            print(plant.get("name", "Unknown") if isinstance(plant, dict) else "Invalid record")
            print(error)

    if not analyzed_plants:
        return []

    try:
        return rank_plants(analyzed_plants)

    except Exception as error:
        print("RANKING ERROR:")
        print(error)
        return []


def prepare_scientific_batch(records):
    """Prepare the shared read-only dashboard, city and local workspace payload."""
    from audit_engine import audit_plant
    from autonomous_discovery_engine import discover_high_potential_patterns
    from executive_summary_engine import generate_executive_summary
    from hybrid_material_engine import generate_hybrid_candidates
    from laser_architecture_engine import recommend_laser_architecture
    from laser_output_engine import predict_laser_output
    from mission_control_engine import generate_mission_control_summary
    from network_intelligence_engine import build_material_network
    from scientific_visualization_preparer import prepare_visualization_data

    ranked = prepare_dashboard_plants(records)
    for record in ranked:
        audit = audit_plant(record)
        record['audit_status'] = audit['status']
        record['audit_issues'] = audit['issues']
        record['laser_output'] = predict_laser_output(record)
        record['laser_architecture'] = recommend_laser_architecture(record)
        record['mission_control'] = generate_mission_control_summary(record)
        record['executive_summary'] = generate_executive_summary(record)
    return {
        'ranked': ranked,
        'discoveries': discover_high_potential_patterns(ranked),
        'hybrid_candidates': generate_hybrid_candidates(ranked),
        'material_network': build_material_network(ranked),
        'visualization': prepare_visualization_data(ranked),
    }


def open_dashboard_after_approval():

    plants = load_plants()

    if not plants:
        print("No plants loaded.")
        return

    launch_dashboard = load_dashboard()

    if launch_dashboard is None:
        print("Dashboard could not be loaded.")
        return

    try:
        dashboard_plants = prepare_scientific_batch(plants)['ranked']
        if not dashboard_plants:
            print('HOLD: no evidence-audited plants available.')
            return
        launch_dashboard(dashboard_plants)

    except Exception:
        print("DASHBOARD RUNTIME ERROR:")
        traceback.print_exc()

def open_city_after_approval():

    try:
        plants = load_plants()

        if not plants:
            print("No plants loaded for Scientific City.")
            return

        from dashboard_city import launch_dashboard

        city_plants = prepare_scientific_batch(plants)['ranked']

        if not city_plants:
            print('HOLD: no evidence-audited plants available.')
            return
        launch_dashboard(city_plants)

    except Exception:
        print("SCIENTIFIC CITY RUNTIME ERROR:")
        traceback.print_exc()
def main():

    print("\n===================================")
    print("LASERSTONE SAFE DASHBOARD LAUNCHER")
    print("===================================")

    open_entry_gateway(
        open_dashboard_after_approval,
        open_city_after_approval
   )


if __name__ == "__main__":
    main()
