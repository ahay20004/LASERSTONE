@echo off
setlocal
cd /d "%~dp0"
title LASERSTONE - Local Launcher
py -3.12 -c "import sys" >nul 2>&1
if not errorlevel 1 (
 set "PY=py -3.12"
) else (
 python -c "import sys; assert sys.version_info >= (3, 12)" >nul 2>&1
 if errorlevel 1 (
  echo Python 3.12 or newer is required.
  pause
  exit /b 2
 )
 set "PY=python"
)
if /i "%~1"=="--inventory" (
 %PY% agent_local_inventory.py
 exit /b
)
if /i "%~1"=="--acceptance" (
 %PY% laserstone_windows_acceptance.py
 exit /b
)
if /i "%~1"=="--mobile-acceptance" (
 %PY% mobile_acceptance.py
 exit /b
)
if /i "%~1"=="--owner-acceptance" (
 %PY% -B owner_acceptance.py
 exit /b
)
if /i "%~1"=="--engine-audit" (
 %PY% -B engine_execution_audit.py
 exit /b
)
if /i "%~1"=="--research-studio" (
 %PY% -m research_studio_v8.app
 exit /b
)
if /i "%~1"=="--platform" (
 %PY% -B -m research_studio_v8.app --platform
 exit /b
)
if /i "%~1"=="--synthetic-platform" (
 %PY% -B -m research_studio_v8.app --synthetic-only
 exit /b
)
if /i "%~1"=="--check" (
 %PY% -m py_compile council_dialog.py council_workspace.py local_unified_view.py local_scientific_bridge.py
 if errorlevel 1 exit /b 1
 %PY% -m unittest discover -s tests -p "test_council_workspace.py" -v
 if errorlevel 1 exit /b 1
 %PY% -m unittest discover -s tests -p "test_governance_catalog.py" -v
 if errorlevel 1 exit /b 1
 %PY% -m unittest discover -s tests -p "test_local_unified_view.py" -v
 exit /b
)
if /i "%~1"=="--release-check" (
 %PY% -m unittest discover -s tests -p "test_release_*.py" -v
 if errorlevel 1 exit /b 1
 %PY% -m unittest discover -s tests -p "test_resource_integrity.py" -v
 if errorlevel 1 exit /b 1
 %PY% -m unittest discover -s tests -p "test_resource_preflight.py" -v
 if errorlevel 1 exit /b 1
 call "%~f0" --check
 exit /b
)
if /i "%~1"=="--council" (
 %PY% -m unittest discover -s tests -p "test_council_workspace.py" -v
 if errorlevel 1 exit /b 1
 %PY% council_dialog.py
 exit /b
)
if /i "%~1"=="--prepare-release" (
 if "%~2"=="" exit /b 4
 if "%~3"=="" exit /b 4
 if not "%~4"=="--approve" exit /b 4
 %PY% release_update.py "%~dp0." "%~2" "%~3" --approve --fetch
 exit /b
)
if /i "%~1"=="--selected-release" (
 if "%~2"=="" exit /b 4
 %PY% release_launch.py "%~2"
 exit /b
)
if /i "%~1"=="--install-release-shortcut" (
 if "%~2"=="" exit /b 4
 %PY% -c "import sys; from release_launch import resolve_release; resolve_release(sys.argv[1])" "%~2"
 if errorlevel 1 exit /b 1
 set "LS_RELEASE_ROOT=%~f2"
 powershell.exe -NoProfile -Command "$ErrorActionPreference='Stop'; $w=New-Object -ComObject WScript.Shell; $p=Join-Path ([Environment]::GetFolderPath('DesktopDirectory')) 'LASERSTONE.lnk'; $s=$w.CreateShortcut($p); $s.TargetPath=(Join-Path (Get-Location).Path 'run_laserstone_unified_windows.bat'); $s.Arguments='--selected-release '+[char]34+$env:LS_RELEASE_ROOT+[char]34; $s.WorkingDirectory=(Get-Location).Path; $s.Description='LASERSTONE selected release'; $icon=Join-Path (Get-Location).Path 'mobile/branding/LASERSTONE.ico'; if (!(Test-Path -LiteralPath $icon -PathType Leaf)) { throw 'Approved LASERSTONE icon missing' }; $s.IconLocation=$icon+',0'; $s.Save()"
 if errorlevel 1 exit /b 3
 echo Desktop shortcut linked to selected release.
 exit /b 0
)
if /i "%~1"=="--install-shortcut" (
 powershell.exe -NoProfile -Command "$ErrorActionPreference='Stop'; $w=New-Object -ComObject WScript.Shell; $p=Join-Path ([Environment]::GetFolderPath('DesktopDirectory')) 'LASERSTONE.lnk'; $s=$w.CreateShortcut($p); $s.TargetPath=(Join-Path (Get-Location).Path 'run_laserstone_unified_windows.bat'); $s.WorkingDirectory=(Get-Location).Path; $s.Description='LASERSTONE local launcher'; $icon=Join-Path (Get-Location).Path 'mobile/branding/LASERSTONE.ico'; if (!(Test-Path -LiteralPath $icon -PathType Leaf)) { throw 'Approved LASERSTONE icon missing' }; $s.IconLocation=$icon+',0'; $s.Save()"
 if errorlevel 1 (
  echo Shortcut installation failed.
  pause
  exit /b 3
 )
 echo Desktop shortcut created.
)
echo Checking local scientific resource readiness...
%PY% resource_preflight.py
if errorlevel 1 echo Resource diagnostics failed. Optional resource readiness is unknown.
%PY% -m unittest discover -s tests -p "test_local_unified_view.py" -v
if errorlevel 1 (
 echo Unified view tests failed.
 pause
 exit /b 1
)
%PY% -m unittest discover -s tests -p "test_council_workspace.py" -v
if errorlevel 1 exit /b 1
%PY% council_dialog.py
if errorlevel 1 (
 echo Unified view failed to open.
 pause
 exit /b 1
)
echo Local workspace closed. No network update was performed.
echo Browser inspection is still required before Windows acceptance.
exit /b 0
