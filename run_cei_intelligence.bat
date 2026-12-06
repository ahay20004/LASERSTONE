@echo off
cd /d "%~dp0"
if not exist reports\circular_economy mkdir reports\circular_economy

python -m unittest projects.circular_economy.tests.test_cei_intelligence -v > reports\circular_economy\intelligence_tests.txt 2>&1
set CODE=%ERRORLEVEL%
type reports\circular_economy\intelligence_tests.txt
if not "%CODE%"=="0" exit /b 1

findstr /c:"Ran 13 tests" reports\circular_economy\intelligence_tests.txt >nul
if errorlevel 1 exit /b 2

python -m unittest discover -s projects/circular_economy/tests -v > reports\circular_economy\full_validation.txt 2>&1
set CODE=%ERRORLEVEL%
type reports\circular_economy\full_validation.txt
if not "%CODE%"=="0" exit /b 3

python -m projects.circular_economy.cei_intelligence
if errorlevel 1 exit /b 4

echo D12 CE INTELLIGENCE: PASS
exit /b 0
