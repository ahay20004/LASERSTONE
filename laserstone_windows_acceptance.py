"""Windows workstation acceptance evidence collector; never self-certifies GUI usability."""
from __future__ import annotations
import datetime as dt
import json
import argparse
from pathlib import Path
import platform
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
REPORT_DIR = ROOT / 'workstation_acceptance'

def run_check(name: str, args: list[str]) -> dict:
    try:
        result = subprocess.run(args, cwd=ROOT, capture_output=True, text=True,
                                timeout=180, check=False)
        return {"name": name, "status": "PASS" if result.returncode == 0 else "FAIL",
                "exit_code": result.returncode,
                "details": "Logs omitted to reduce accidental secret disclosure"}
    except (OSError, subprocess.TimeoutExpired) as exc:
        return {"name": name, "status": "ERROR", "error": type(exc).__name__}

def collect() -> dict:
    host_is_windows = platform.system() == "Windows"
    checks = []
    if host_is_windows:
        checks = [
            run_check("agent_council_tests",
                      [sys.executable, "-m", "unittest", "discover", "-s", "tests",
                       "-p", "test_agent_*.py", "-v"]),
            run_check("paper2_synthetic_tests",
                      [sys.executable, "-m", "unittest", "discover", "-s",
                       "projects/paper2/tests", "-p", "test_*.py", "-v"]),
            run_check("governance_catalog",
                      [sys.executable, "-m", "unittest", "discover", "-s", "tests", "-p", "test_governance_catalog.py", "-v"]),
            run_check("shared_engine_batch", [sys.executable, "-B", "engine_execution_audit.py"]),
            run_check("simulation_exchange_contract",
                      [sys.executable, "-B", "-m", "unittest", "test_g23_simulation_exchange_contract"]),
            run_check("local_research_workbench", [sys.executable, "-B", "-m", "unittest", "discover",
                      "-s", "tests", "-p", "test_local_research_workbench.py"]),
            run_check("unified_launcher", ["cmd.exe", "/d", "/c", "run_laserstone_unified_windows.bat", "--release-check"]),
        ]
    git = run_check("git_commit", ["git", "rev-parse", "HEAD"]) if host_is_windows else {
        "name": "git_commit", "status": "NOT_RUN"}
    all_passed = host_is_windows and git["status"] == "PASS" and all(x["status"] == "PASS" for x in checks)
    from local_unified_view import checkout_identity
    revision, checkout_state = checkout_identity(ROOT)
    return {
        "schema": 1, "created_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
        "host_os": platform.system(), "host_is_windows": host_is_windows,
        "python_version": platform.python_version(), "git": git,
        "source_revision": revision, "checkout_state": checkout_state,
        "checks": checks,
        "synthetic_software_checks_passed": all_passed,
        "gui_runtime_verified": False,
        "scientific_validation_verified": False,
        "agent_runtime_verified": False,
        "operational_readiness": "NOT_ESTABLISHED",
        "next_gate": "Human-observed GUI launch, real input integration and scientific evidence audit",
    }

def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description='Record workstation software acceptance evidence locally')
    parser.add_argument('--output-dir', type=Path, default=REPORT_DIR)
    output = parser.parse_args(argv).output_dir.resolve()
    if not output.is_relative_to(ROOT) or '.git' in {part.casefold() for part in output.relative_to(ROOT).parts}:
        parser.error('Acceptance evidence directory must be inside the active project')
    output.mkdir(parents=True, exist_ok=True)
    report = collect()
    from tempfile import NamedTemporaryFile
    with NamedTemporaryFile(mode="w", encoding="utf-8", prefix="laserstone_acceptance_", suffix=".json", dir=output, delete=False) as stream:
        json.dump(report, stream, ensure_ascii=False, indent=2)
        report_path = stream.name
    print("LASERSTONE workstation report:", report_path)
    print("Software checks:", "PASS" if report["synthetic_software_checks_passed"] else "NOT_PASSED")
    print("Operational readiness: NOT_ESTABLISHED (GUI and scientific gates remain)")
    return 0 if report["synthetic_software_checks_passed"] else 1

if __name__ == "__main__":
    raise SystemExit(main())
