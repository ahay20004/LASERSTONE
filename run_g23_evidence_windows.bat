@echo off
cd /d "%~dp0"
where py >nul 2>nul
if errorlevel 1 (
  python -m g23_evidence_web
) else (
  py -3.12 -m g23_evidence_web
)
if errorlevel 1 pause
