@echo off
cd /d "%~dp0"

if not exist reports\circular_economy mkdir reports\circular_economy

python -m unittest projects.circular_economy.tests.test_research_intelligence -v > reports\circular_economy\research_tests.txt 2>&1
set CODE=%ERRORLEVEL%
type reports\circular_economy\research_tests.txt
if not "%CODE%"=="0" exit /b 1

findstr /c:"Ran 8 tests" reports\circular_economy\research_tests.txt >nul
if errorlevel 1 exit /b 2

python -m unittest discover -s projects/circular_economy/tests -v
if errorlevel 1 exit /b 3

python -m unittest discover -s tests -p test_local_unified_view.py -v
if errorlevel 1 exit /b 4

python -m unittest discover -s tests -p test_scientific_workspace.py -v
if errorlevel 1 exit /b 5

python -m projects.circular_economy.research_intelligence
if errorlevel 1 exit /b 6

echo G05-G06 RESEARCH STUDIO BUILD: PASS
exit /b 0
