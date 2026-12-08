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
    from runtime_monitor_engine import start_runtime_monitor

    started = start_runtime_monitor()
    ranked = prepare_dashboard_plants(records)
    for record in ranked:
        audit = audit_plant(record)
        record['audit_status'] = audit['status']
        record['audit_issues'] = audit['issues']
        record['laser_output'] = predict_laser_output(record)
        record['laser_architecture'] = recommend_laser_architecture(record)
        record['mission_control'] = generate_mission_control_summary(record)
        record['executive_summary'] = generate_executive_summary(record)
    batch = {
        'ranked': ranked,
        'discoveries': discover_high_potential_patterns(ranked),
        'hybrid_candidates': generate_hybrid_candidates(ranked),
        'material_network': build_material_network(ranked),
        'visualization': prepare_visualization_data(ranked),
    }
    batch['operations'] = prepare_batch_operations(ranked, batch['visualization'], started)
    return batch


def prepare_batch_operations(ranked, visualization, started):
    from chart_recommendation_engine import recommend_scientific_charts
    from dashboard_layout_engine import generate_dashboard_layout
    from final_snapshot_engine import generate_final_snapshot
    from gui_readiness_engine import evaluate_gui_readiness
    from platform_evolution_engine import evaluate_platform_evolution
    from project_registry import PROJECT_REGISTRY
    from recommendation_engine import generate_recommendations
    from runtime_monitor_engine import generate_runtime_report, stop_runtime_monitor
    from self_optimization_engine import generate_self_optimization_report
    from strategic_advisor_engine import generate_strategic_advice
    from system_constants_validator import run_configuration_validation
    from system_health_engine import generate_system_health_summary
    from system_memory_engine import generate_system_memory

    configuration = run_configuration_validation()
    optimization = generate_self_optimization_report()
    runtime = generate_runtime_report(stop_runtime_monitor(started), len(ranked), len(PROJECT_REGISTRY))
    runtime['registry_entries'] = runtime.pop('engines_active')
    health = generate_system_health_summary(ranked, configuration, optimization, runtime)
    evolution = evaluate_platform_evolution(ranked)
    charts = recommend_scientific_charts(visualization)
    layout = generate_dashboard_layout()
    return {
        'memory': generate_system_memory(ranked),
        'configuration': configuration,
        'optimization': optimization,
        'runtime': runtime,
        'health': health,
        'evolution': evolution,
        'snapshot': generate_final_snapshot(ranked, runtime, health, evolution),
        'advice': generate_strategic_advice(ranked),
        'recommendations': generate_recommendations(ranked),
        'charts': charts,
        'layout': layout,
        'gui_heuristic': evaluate_gui_readiness(visualization, charts, layout, runtime, health),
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
