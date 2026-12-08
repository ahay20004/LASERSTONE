# LASERSTONE workstation and mobile acceptance

Keep the candidate revision and its automated report together. Run from the isolated development checkout or a reviewed candidate checkout. The software checks leave operational and scientific acceptance for separate evidence.

| Gate | Procedure | Evidence to retain |
| --- | --- | --- |
| Candidate identity | Run `run_laserstone_unified_windows.bat --acceptance`. | JSON under `workstation_acceptance/` with Git revision, checkout state and per-check outcome. |
| Desktop workflow | Open the unified launcher. Exercise the scientific view, Council, economy studio, Research Studio V8 and research workbench. Use a synthetic DOCX for audit and draft export. Open saved synthetic SCAPS and MATLAB inputs and a narrow Raman fixture. Save a receipt, reopen the scientific memory and attach the reference to a Council review. | Record Windows and browser versions, entry points exercised, whether V8 stopped with the Council, and any errors. Use synthetic inputs when capturing screenshots. |
| Mobile browser | Use an approved local copy of the generated view on the target device. Check language switching, keyboard or touch navigation, the scientific workspace, and horizontal overflow in portrait and landscape. | Record device model, OS, browser, candidate revision, test results and independent presenter confirmation. Private services stay on their existing local boundaries. |
| MATLAB exchange | Use `g23_simulation_exchange_contract.py --run-matlab --executable matlab=ABSOLUTE_PATH` with an available licensed MATLAB runtime. The command uses its generated synthetic benchmark and fresh per-run files. | Save the process outcome and request/result hashes. Saved-data verification has its own scope. |
| SCAPS execution | Use `g23_simulation_exchange_contract.py --run-scaps-reference --executable scaps-1d=ABSOLUTE_PATH` on the installed bundle. Use `--check-scaps-reference FILE1 FILE2` with authorized copies in the active checkout for saved-data comparison. | Keep simulator and input hashes, process return code, version, curve count and arithmetic check. Give nonzero exits their recorded status. |
| Owner cockpit | Review the preserved [owner isolation contract](governance/OWNER_COCKPIT_ISOLATION.md) in the Council's document viewer. | Record the selected private runtime and authorized identity design before granting any access or establishing remote exposure. |
| Scientific acceptance | Compare against independent authorized measurements with provenance, units, uncertainty, calibration, and conditions recorded. | Keep measured evidence and simulation outputs distinct. Apply the existing publication and scientific-evidence gates. |

Keep raw manuscripts, data, credentials and real-device reports in owner-controlled local storage. Record only authorized metadata in the development evidence register.

Additional browser regression with an installed executable uses `python tests/run_browser_controls_smoke.py --chromium ABSOLUTE_PATH`. It exercises fragment navigation and interactive controls at 390 and 1200 CSS pixels. Real touch and handset behavior remain a separate gate.
