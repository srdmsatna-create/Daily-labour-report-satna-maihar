@echo off
setlocal EnableExtensions DisableDelayedExpansion
title JGSA 3.0 OFFICIAL DAILY UPDATE
cd /d "%~dp0"

echo ============================================================
echo JGSA 3.0 OFFICIAL DAILY UPDATE - PERMANENT
echo Source: https://jgsa.nregsmp.org/
echo Only JGSA and SECURE report sources required by these pages will run.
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
%PYEXE% -c "import playwright,lxml,truststore" >nul 2>nul
if errorlevel 1 (
 echo FAILED: Required Python packages playwright, lxml or truststore are missing.
 echo Run once: %PYEXE% -m pip install playwright lxml truststore
 echo Then run:  %PYEXE% -m playwright install chromium
 goto failed
)

echo STEP 1/7: Official 52 district, 8 Janpad and 695 GP ranking...
%PYEXE% "scripts_local\update_jgsa3_official.py"
if errorlevel 1 goto failed

echo STEP 2/7: Official Pre-Abhiyan and New Work Monitor...
%PYEXE% "scripts_local\update_jgsa3_official_works.py"
if errorlevel 1 goto failed

echo STEP 3/7: Engineer and work-detail presentation data...
%PYEXE% "scripts_local\update_jgsa3_work_monitor.py"
if errorlevel 1 goto failed

echo STEP 4/7: Official SECURE TS and AS Register totals...
%PYEXE% "scripts_local\update_r37_secure_register.py"
if errorlevel 1 goto failed

echo STEP 5/7: Official SECURE TS detail and /YD/ split...
%PYEXE% "scripts_local\update_secure_ts.py"
if errorlevel 1 goto failed

echo STEP 6/7: Official SECURE AS detail and /YD/ split...
%PYEXE% "scripts_local\update_secure_yd_as.py"
if errorlevel 1 goto failed

echo STEP 7/7: Publish only verified JGSA and SECURE outputs...
git add -- "jgsa3-live-data.js" "data/jgsa3-official-works-latest.json" "jgsa3-work-monitor-data.js" "data/r37-secure-register.json" "secure-ts-data.js" "secure-ts-yuktadhara-data.js" "data/secure-ts-yuktadhara-fy2026-27.json" "data/secure-as-yuktdhara.json"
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
