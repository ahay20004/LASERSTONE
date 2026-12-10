# Initial LASERSSTONE V1 inventory

Audit date: 2026-12-08. The inventory describes the original workspace before the independent development checkout was created.

## Git worktrees and preserved sources

| Worktree | HEAD | Assignment | Modified tracked | Untracked |
| --- | --- | --- | ---: | ---: |
| `project 1` | `b5ed4f2` | `g23/stage13-integration` | 2 | 39 |
| `LASERSTONE_Acceptance` | `c61af39` | Optical UI acceptance snapshot | 0 | 0 |
| `LASERSTONE_CE_Development` | `63aa925` | `development12/circular-economy-intelligence` | 0 | 17 |
| `LASERSTONE_D8_Acceptance` | `cb42a0a` | D8 accepted engine chain and Windows shortcut | 0 | 6 |
| `LASERSTONE_D9_Validation` | `a8260cd` | D9 historical SCAPS exchange | 0 | 7 |
| `LASERSTONE_Icon_Integration` | `4d37a6a` | Desktop and mobile assets | 0 | 0 |
| `LASERSTONE_PREVIEW` | `875972d` | Isolated bilingual Chromium preview | 0 | 0 |
| `LASERSTONE_Validated` | `a2c6da2` | G24 and resource-governance snapshot | 0 | 7 |

Other local branch tips were `main` at `ff4193b` and `g23/stage13-safety` at `4409462`. The locally recorded integrated main tip was `ecdfd2e`. No files were staged.

## Historical and integration assets

- City Gateway June snapshot, Scientific City 7z archive, Grand Hall August backup, Alpha 1.3 folder, and `project 1.zip` with an embedded archived Git `main`.
- G23 foundation, initial audit, implemented stage archives 1–9 and 11–14, and the unified candidate. The three Stage 13 ZIP distributions share the same archive hash. The D9 Git bundle carries `development9/scaps-legacy-exchange` at `a8260cd`.
- Private V8 overlay ZIP, independent V8 ZIP, extracted December V8 overlay, and the five-file Majlis bridge. These overlap with the offline Agent Council, local unified view, and V8 workflow without establishing an accepted common release.
- `LS_CEI_Foundation.zip` and branch D12 for economy modelling, research intelligence and desktop studio. Paper II gate packages and the separate HASABO pilot were preserved at their sources.
- Desktop and mobile branding assets, public isolated preview, public welcome/resonator branches, existing launcher and mobile manifests.

## Module families

Counts below are for expanded folders and ZIP packages before recovery. Within the Scientific City 7z, 67 additional matching modules had the same normalized source content as their June City Gateway ZIP copies, including 58 engine/hub entries. Duplicate names with distinct content represent versions. Dependencies, caches and tests are excluded from this table.

| Module | In folders | In ZIP packages | Distinct source contents |
| --- | ---: | ---: | ---: |
| `advanced.py` | 1 | 2 | 1 |
| `agent_council.py` | 4 | 1 | 2 |
| `assessment.py` | 1 | 2 | 1 |
| `audit_engine.py` | 10 | 4 | 2 |
| `autonomous_discovery_engine.py` | 10 | 4 | 1 |
| `beam_quality_engine.py` | 10 | 4 | 1 |
| `cavity_optimizer.py` | 10 | 4 | 1 |
| `cei_intelligence.py` | 1 | 0 | 1 |
| `chart_recommendation_engine.py` | 10 | 4 | 1 |
| `color_predictor.py` | 10 | 4 | 1 |
| `council_workspace.py` | 3 | 1 | 1 |
| `dashboard_layout_engine.py` | 10 | 4 | 1 |
| `data_standardization_engine.py` | 10 | 4 | 1 |
| `data_validator.py` | 10 | 4 | 2 |
| `dependency_mapping_engine.py` | 10 | 4 | 1 |
| `economics.py` | 1 | 1 | 1 |
| `efficiency_engine.py` | 10 | 4 | 1 |
| `equation_registry.py` | 3 | 0 | 1 |
| `executive_summary_engine.py` | 9 | 4 | 1 |
| `experimental_prediction_engine.py` | 10 | 4 | 1 |
| `export_engine.py` | 10 | 4 | 1 |
| `feasibility_engine.py` | 10 | 4 | 1 |
| `final_decision_engine.py` | 10 | 4 | 2 |
| `final_snapshot_engine.py` | 10 | 4 | 1 |
| `g23_checked_laser_physics.py` | 3 | 0 | 1 |
| `g23_checked_physics_consistency.py` | 3 | 0 | 1 |
| `g23_evidence_interpretation_engine.py` | 3 | 0 | 1 |
| `g23_evidence_output_engine.py` | 3 | 0 | 1 |
| `g23_evidence_trace_engine.py` | 3 | 0 | 1 |
| `g23_guarded_reporting.py` | 1 | 4 | 1 |
| `g23_registry_contract_view.py` | 3 | 0 | 1 |
| `g23_scientific_input_gate.py` | 3 | 0 | 1 |
| `g23_simulation_exchange_contract.py` | 4 | 0 | 3 |
| `g23_spectral_evidence_hub.py` | 3 | 0 | 1 |
| `gain_analysis.py` | 10 | 4 | 1 |
| `gain_ranking_engine.py` | 10 | 4 | 1 |
| `gates.py` | 1 | 2 | 1 |
| `global_ranking_engine.py` | 10 | 4 | 2 |
| `gui_readiness_engine.py` | 10 | 4 | 1 |
| `hybrid_material_engine.py` | 10 | 4 | 1 |
| `integration_gate.py` | 1 | 6 | 1 |
| `intelligence_hub.py` | 10 | 4 | 1 |
| `interpretation_engine.py` | 10 | 4 | 1 |
| `laser_architecture_engine.py` | 10 | 4 | 2 |
| `laser_evolution_engine.py` | 10 | 4 | 1 |
| `laser_output_engine.py` | 10 | 4 | 2 |
| `laser_physics_engine.py` | 9 | 4 | 2 |
| `laser_scientific_basis_engine.py` | 9 | 4 | 1 |
| `lri_engine.py` | 10 | 4 | 1 |
| `ls_sei.py` | 1 | 2 | 1 |
| `lsi_engine.py` | 10 | 4 | 1 |
| `material_score_engine.py` | 10 | 4 | 1 |
| `measurement_uncertainty.py` | 3 | 0 | 1 |
| `mission_control_engine.py` | 10 | 4 | 1 |
| `network_intelligence_engine.py` | 10 | 4 | 1 |
| `operation_mode_engine.py` | 10 | 4 | 1 |
| `patent_potential_engine.py` | 10 | 4 | 1 |
| `photobleaching_engine.py` | 10 | 4 | 1 |
| `photochemcad_evidence_adapter.py` | 3 | 0 | 1 |
| `photochemcad_integration_gate.py` | 3 | 0 | 1 |
| `physical_spectral_evidence_engine.py` | 3 | 0 | 1 |
| `physics_consistency_engine.py` | 10 | 4 | 2 |
| `physics_evidence_engine.py` | 9 | 4 | 2 |
| `physics_model.py` | 10 | 4 | 1 |
| `platform_evolution_engine.py` | 10 | 4 | 1 |
| `project_audit_engine.py` | 10 | 4 | 3 |
| `project_diagnostic_engine.py` | 9 | 4 | 1 |
| `project_health_engine.py` | 10 | 4 | 1 |
| `project_status_engine.py` | 9 | 4 | 1 |
| `publication_export_gate.py` | 1 | 5 | 1 |
| `pump_predictor.py` | 10 | 4 | 1 |
| `qfactor_engine.py` | 10 | 4 | 2 |
| `recommendation_engine.py` | 10 | 4 | 1 |
| `research_audit.py` | 1 | 2 | 1 |
| `research_intelligence.py` | 1 | 0 | 1 |
| `research_novelty_engine.py` | 10 | 4 | 1 |
| `resonator_engine.py` | 10 | 4 | 1 |
| `run_g23_matlab.m` | 3 | 0 | 2 |
| `runtime_monitor_engine.py` | 10 | 4 | 2 |
| `safe_refactor_engine.py` | 10 | 4 | 1 |
| `scientific_confidence_engine.py` | 10 | 4 | 2 |
| `scientific_knowledge.py` | 3 | 0 | 1 |
| `scientific_pathways.py` | 3 | 0 | 1 |
| `scientific_recommendation_engine.py` | 10 | 4 | 1 |
| `scientific_result_format.py` | 3 | 0 | 1 |
| `scientific_trace_engine.py` | 9 | 4 | 2 |
| `scientific_uncertainty_bridge.py` | 3 | 0 | 1 |
| `scientific_visualization_preparer.py` | 10 | 4 | 1 |
| `scientific_workspace.py` | 3 | 0 | 1 |
| `self_optimization_engine.py` | 10 | 4 | 1 |
| `solvent_engine.py` | 10 | 4 | 1 |
| `spectral_analysis.py` | 10 | 4 | 1 |
| `spectral_quality_engine.py` | 10 | 4 | 1 |
| `spectral_region.py` | 10 | 4 | 1 |
| `startup_diagnostic_engine.py` | 9 | 4 | 2 |
| `strategic_advisor_engine.py` | 10 | 4 | 1 |
| `studio.py` | 1 | 2 | 1 |
| `system_health_engine.py` | 10 | 4 | 2 |
| `system_integrity_engine.py` | 10 | 4 | 1 |
| `system_memory_engine.py` | 10 | 4 | 1 |
| `thermal_engine.py` | 10 | 4 | 1 |
| `unified_scientific_engine.py` | 3 | 0 | 1 |
| `unit_conversion.py` | 3 | 0 | 1 |
| `workflow.py` | 1 | 2 | 1 |

Historical Git-only names observed by the audit include `g23_data_standardization_engine.py` and `g23_intelligence_hub.py`. See [DEVELOPMENT_EVIDENCE.md](DEVELOPMENT_EVIDENCE.md) for acceptance scope.

## Cycle 02 reconciliations

- The running scientific batch at `77a68cb` covers 41 of 50 registry entries. Eighteen registration records were added for existing modules and their actual ports. Module execution, lack of observed calls, and registry presence are listed independently in the [runtime inventory](development_evidence/cycle-02/engine-execution.json).
- Six G24 test files were recovered byte-for-byte from the `a2c6da2` worktree for agent inventory, metrology, resource catalog and recovery, and Windows acceptance. The owner cockpit isolation contract matches historical blob `6f831579e02f3dee557badc1ef213d888588e08e` and is now in the local governance catalogue.
- The historical SCAPS/G23 corpus remains in its original locations. The two inspected filenames represent only two distinct archived curves after deduplication. The installed bundled CdTe run is recorded separately from those archives. The JSON report lists fingerprints and summary checks without including raw curves.

## Cycle 04 runtime reconciliation

- The 57-entry registry includes 53 entries observed in the seven-record batch, including Intelligence Hub and scientific memory. Separate local checks exercised the dependency map, project health and synthetic report export. The remaining entry, `laser_sources`, is a static catalog with five entries.
- Local Research Studio and the native workbench share the bounded DOCX workflow. Intake and draft assembly run in memory. The mobile browser package uses the unified view in synthetic-only mode and excludes registered research records and private service routes.
- [Cycle 04 evidence](development_evidence/cycle-04/) preserves the installed SCAPS binary hash, raw exit values and normalized curve fingerprint. The two MATLAB exchange pairs and the historical SCAPS curves retain their earlier evidence scope.
- The Git-only G23 standardization and intelligence prototypes remain traceable at `f0c902e` and `62b90bd`. Replacing the active implementations would require comparison of rejection behavior and a review of any scientific effect. They were retained as historical candidates.

## Cycle 03 historical matching and dispositions

The [normalized source inventory](development_evidence/cycle-03/historical-capabilities.json) compares 155 filename families at `c7d0596`, including agents, evidence, simulation, research and memory modules. Filenames with multiple contents retain all observed hashes and locations. Its 11 historical-only names have these dispositions.

| Preserved source | Current path or remaining review |
| --- | --- |
| `g23_checked_laser_physics.py`, `g23_checked_physics_consistency.py`, `g23_scientific_input_gate.py` | The active uncertainty and evidence route remains G24. Compare G23 and G24 rejection behavior before porting any different scientific guard. |
| `g23_guard.py`, `g23_guarded_reporting.py` | Retained in the foundation and reviewed stage packages. Existing evidence and editorial gates cover the current review workflow. Legacy report behavior has not been certified equivalent. |
| `g23_integration_callpath_audit.py`, `g23_registry_contract_view.py` | The current audit observes actual calls and lists registration gaps. The historical static contract remains available for comparison. |
| `parameter_registry.py`, `registry_auto_builder_before_rebuild.py` | Preserved parameter-registry and auto-builder versions. Current registry and metrology code remain the active sources. |
| `simulator_orchestrator.py` | Preserved Stage 14 pilot. Existing explicit G23 adapters retain solver availability and numerical verification as separate evidence. |
| `unified_research.py` | Preserved V8 overlay. Its local navigation and V8 lifecycle are connected through the current Council and launcher. |

The cycle reused 12 operational modules in the shared batch, registered 7 previously unregistered modules in that path, and removed a shadowed definition from the active registry file. The original registry versions remain in the historical trees and Git. The workbench reuses the original V8 manuscript and simulation processing, with an explicitly saved metadata-only evidence memory and a Council reference check.

On 2026-12-11, all 11 historical-only names matched a saved source fingerprint in the recorded folders or ZIP packages. The runtime trace still observed 53 of 57 registrations and processed seven of seven records. These are source recovery and batch observations. The historical files retain the dispositions above. [Overnight release and inventory evidence](OVERNIGHT_SCIENTIFIC_PRODUCTION_REPORT.md)
