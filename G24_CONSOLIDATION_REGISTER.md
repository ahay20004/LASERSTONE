# G24 consolidation register — 2026-11-29

Candidate inspected: 47e7c3f62338743962c6e873ab5c78de25d8f4a0
Council source: faff1c01ef4fc95350f40eb444174f9262caa094
Main baseline: 27a57fe4f5afbe8f9a44dda9e35971b25c8c457a

Exact Git blob comparison: 73 identical, 12 differing, 7 absent, total 92. Source parity is not operational acceptance. Dispositions are engineering decisions, not release approval.

Verified LRI regression: https://github.com/ahay20004/LASERSTONE/actions/runs/46300173029 (success). Later changes require verification.

| Path | Status |
|---|---|
| `.github/workflows/agent-council.yml` | SUPERSEDED — central G24 workflow; verify complete test coverage |
| `.github/workflows/codata-reference.yml` | DIFFERENT — review/verify reconciliation |
| `.gitignore` | DIFFERENT — review/verify reconciliation |
| `AGENT_COUNCIL.md` | IDENTICAL |
| `BLOCKER_RESOLUTION_REGISTER.md` | IDENTICAL |
| `INTEGRATION_STABILITY_GATE.md` | IDENTICAL |
| `RESOURCE_ACCEPTANCE_REPORT.md` | IDENTICAL |
| `RESOURCE_AVAILABILITY_STANDARD.md` | IDENTICAL |
| `SCIENTIFIC_EDUCATIONAL_CHARTER.md` | IDENTICAL |
| `SCIENTIFIC_VISUALIZATION_STANDARD.md` | IDENTICAL |
| `SESSION_CLOSURE_AUDIT.md` | IDENTICAL |
| `agent_confidentiality.py` | IDENTICAL |
| `agent_consultation.py` | IDENTICAL |
| `agent_council.py` | IDENTICAL |
| `agent_local_inventory.py` | DIFFERENT — review/verify reconciliation |
| `agent_repair_gate.py` | IDENTICAL |
| `agent_review_provenance.py` | IDENTICAL |
| `codata_catalog.py` | IDENTICAL |
| `codata_local_import.py` | IDENTICAL |
| `dashboard.py` | DIFFERENT — review/verify reconciliation |
| `equation_domain_gate.py` | IDENTICAL |
| `equation_registry.py` | IDENTICAL |
| `equation_sensitivity.py` | IDENTICAL |
| `fetch_codata_reference.py` | IDENTICAL |
| `laserstone_windows_acceptance.py` | DIFFERENT — review/verify reconciliation |
| `local_scientific_bridge.py` | DIFFERENT — review/verify reconciliation |
| `local_scientific_view.py` | SUPERSEDED — local_unified_view.py; regression parity pending |
| `local_unified_site/i18n.js` | IDENTICAL |
| `local_unified_site/icon.svg` | DIFFERENT — review/verify reconciliation |
| `local_unified_site/index.html` | IDENTICAL |
| `local_unified_site/manifest.webmanifest` | IDENTICAL |
| `local_unified_site/style.css` | IDENTICAL |
| `local_unified_view.py` | DIFFERENT — review/verify reconciliation |
| `measurement_uncertainty.py` | IDENTICAL |
| `physical_constants.py` | IDENTICAL |
| `physical_quantities.py` | IDENTICAL |
| `physics_consistency_engine.py` | DIFFERENT — review/verify reconciliation |
| `quantity_relationships.py` | IDENTICAL |
| `reference_data/codata2022_extracted.txt` | SUPERSEDED — original NIST bytes required; acquisition pending |
| `release_checkpoint.py` | IDENTICAL |
| `release_launch.py` | IDENTICAL |
| `release_selection.py` | IDENTICAL |
| `release_staging.py` | IDENTICAL |
| `resource_catalog.py` | IDENTICAL |
| `resource_integrity.py` | IDENTICAL |
| `resource_preflight.py` | IDENTICAL |
| `resource_recovery.py` | IDENTICAL |
| `run_agent_inventory_windows.bat` | SUPERSEDED — unified --inventory |
| `run_laserstone_acceptance_windows.bat` | SUPERSEDED — unified --acceptance |
| `run_laserstone_local_view_windows.bat` | SUPERSEDED — unified scientific portal; visual acceptance pending |
| `run_laserstone_unified_windows.bat` | DIFFERENT — review/verify reconciliation |
| `scientific_charter_gate.py` | IDENTICAL |
| `scientific_knowledge.py` | IDENTICAL |
| `scientific_pathways.py` | IDENTICAL |
| `scientific_result_format.py` | IDENTICAL |
| `scientific_uncertainty_bridge.py` | IDENTICAL |
| `scientific_workspace.py` | IDENTICAL |
| `tests/test_agent_confidentiality.py` | IDENTICAL |
| `tests/test_agent_consultation.py` | IDENTICAL |
| `tests/test_agent_council.py` | IDENTICAL |
| `tests/test_agent_local_inventory.py` | DIFFERENT — review/verify reconciliation |
| `tests/test_agent_repair_gate.py` | IDENTICAL |
| `tests/test_agent_review_provenance.py` | IDENTICAL |
| `tests/test_codata_catalog.py` | IDENTICAL |
| `tests/test_codata_local_import.py` | IDENTICAL |
| `tests/test_equation_domain_gate.py` | IDENTICAL |
| `tests/test_equation_registry.py` | IDENTICAL |
| `tests/test_local_scientific_bridge.py` | IDENTICAL |
| `tests/test_local_scientific_view.py` | OPEN — migrate assertions to unified view |
| `tests/test_local_unified_view.py` | DIFFERENT — review/verify reconciliation |
| `tests/test_measurement_uncertainty.py` | IDENTICAL |
| `tests/test_metrology.py` | IDENTICAL |
| `tests/test_physical_constants.py` | IDENTICAL |
| `tests/test_release_checkpoint.py` | IDENTICAL |
| `tests/test_release_launch.py` | IDENTICAL |
| `tests/test_release_selection.py` | IDENTICAL |
| `tests/test_release_staging.py` | IDENTICAL |
| `tests/test_resource_catalog.py` | IDENTICAL |
| `tests/test_resource_integrity.py` | IDENTICAL |
| `tests/test_resource_lifecycle.py` | IDENTICAL |
| `tests/test_resource_preflight.py` | IDENTICAL |
| `tests/test_resource_recovery.py` | IDENTICAL |
| `tests/test_scientific_charter_gate.py` | IDENTICAL |
| `tests/test_scientific_knowledge.py` | IDENTICAL |
| `tests/test_scientific_pathways.py` | IDENTICAL |
| `tests/test_scientific_result_format.py` | IDENTICAL |
| `tests/test_scientific_uncertainty_bridge.py` | IDENTICAL |
| `tests/test_scientific_workspace.py` | IDENTICAL |
| `tests/test_unified_scientific_engine.py` | IDENTICAL |
| `tests/test_windows_acceptance.py` | IDENTICAL |
| `unified_scientific_engine.py` | IDENTICAL |
| `unit_conversion.py` | IDENTICAL |

## Release gates
HOLD: final reconciliation, official CODATA provenance and pinning, integrated leadership UI, physical Windows acceptance, latest main verification, public payload review and owner release approval. No confidential data or credentials in public repository. No external AI execution authorized.
