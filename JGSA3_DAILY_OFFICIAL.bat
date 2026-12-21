@echo off
setlocal EnableExtensions DisableDelayedExpansion
title JGSA 3.0 OFFICIAL DAILY UPDATE
cd /d "%~dp0"

echo ============================================================
echo JGSA 3.0 OFFICIAL DAILY UPDATE - PERMANENT
echo Source: https://jgsa.nregsmp.org/
echo Only 3 required updater scripts will run.
echo This BAT never deletes itself and does not run all SRDM tabs.
echo ============================================================
echo.

if not exist ".git" (
 echo FAILED: Keep this BAT in the main repository folder.
 goto failed
)

set "PYEXE=python"
where py.exe >nul 2>nul && set "PYEXE=py -3"
%PYEXE% -c "import sys;print(sys.executable)" >nul 2>nul
if errorlevel 1 (
 echo FAILED: Python 3 was not found.
 goto failed
)
%PYEXE% -c "import playwright,lxml" >nul 2>nul
if errorlevel 1 (
 echo FAILED: Required Python packages playwright and lxml are missing.
 echo Run once: %PYEXE% -m pip install playwright lxml
 echo Then run:  %PYEXE% -m playwright install chromium
 goto failed
)

echo STEP 1/4: Official 52 district, 8 Janpad and 695 GP ranking...
%PYEXE% "scripts_local\update_jgsa3_official.py"
if errorlevel 1 goto failed

echo STEP 2/4: Official Pre-Abhiyan and New Work Monitor...
%PYEXE% "scripts_local\update_jgsa3_official_works.py"
if errorlevel 1 goto failed

echo STEP 3/4: Engineer and work-detail presentation data...
%PYEXE% "scripts_local\update_jgsa3_work_monitor.py"
if errorlevel 1 goto failed

echo STEP 4/4: Publish only verified JGSA outputs...
git add -- "jgsa3-live-data.js" "data/jgsa3-official-works-latest.json" "jgsa3-work-monitor-data.js"
git diff --cached --quiet
if not errorlevel 1 goto nochange
git commit -m "Daily official JGSA 3.0 refresh"
if errorlevel 1 goto failed
git push origin main
if errorlevel 1 goto failed

echo.
echo COMPLETE: Official JGSA 3.0 data is published.
echo View: https://srdmsatna.online/jgsa-presentation.html
goto finish

:nochange
echo.
echo COMPLETE: Official data is already current; no Git change was required.
goto finish

:failed
echo.
echo INCOMPLETE: Update stopped. Previous verified live data was retained.
echo Read the error above; no incomplete snapshot was published.

:finish
echo.
echo KEEP THIS FILE FOR TOMORROW: JGSA3_DAILY_OFFICIAL.bat
pause
endlocal
