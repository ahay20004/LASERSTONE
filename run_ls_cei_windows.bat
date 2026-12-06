@echo off
setlocal
cd /d "%~dp0"

echo ========================================
echo LASERSTONE - LS-CEI AUTOMATED GATE
echo ========================================

git branch --show-current | findstr /x /c:"development12/circular-economy-intelligence" >nul
if errorlevel 1 goto fail

python --version
if errorlevel 1 goto fail

if not exist "projects\circular_economy\tests" goto fail

if not exist "reports\circular_economy" mkdir "reports\circular_economy"

python -m unittest discover -s projects/circular_economy/tests -v > "reports\circular_economy\validation.txt" 2>&1
if errorlevel 1 goto fail

python -m projects.circular_economy.demo > "reports\circular_economy\simulation.txt" 2>&1
if errorlevel 1 goto fail

type "reports\circular_economy\validation.txt"
type "reports\circular_economy\simulation.txt"

echo.
echo LS-CEI AUTOMATED GATE: PASS
pause
exit /b 0

:fail
echo.
echo LS-CEI AUTOMATED GATE: FAIL
echo Check environment and validation reports.
pause
exit /b 1
