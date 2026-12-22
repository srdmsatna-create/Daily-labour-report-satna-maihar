@echo off
setlocal EnableExtensions DisableDelayedExpansion
title SRDM ALL TABS + 12 SLIDE PPT - DAILY PERMANENT

set "SRDM_REPO=%~dp0"
if "%SRDM_REPO:~-1%"=="\" set "SRDM_REPO=%SRDM_REPO:~0,-1%"
set "SRDM_BOOT=%TEMP%\SRDM_ALL_TABS_BOOT_%RANDOM%_%RANDOM%"
set "SRDM_CODE=1"

echo ================================================================
echo SRDM ALL TABS + 12 SLIDE PPT - VERIFIED DAILY UPDATE
echo Main folder: %SRDM_REPO%
echo This BAT is permanent. It never deletes itself.
echo Every successful report group is published independently.
echo Failed groups retain their previous verified live data.
echo ================================================================
echo.

if not exist "%SRDM_REPO%\.git" (
 echo FAILED: Keep this BAT inside Daily-labour-report-satna-maihar.
 goto finish
)
where git.exe >nul 2>nul
if errorlevel 1 (
 echo FAILED: Git is not installed or is not available in PATH.
 goto finish
)

set "SRDM_PY="
for /f "delims=" %%P in ('where python.exe 2^>nul') do if not defined SRDM_PY set "SRDM_PY=%%P"
if not defined SRDM_PY for /f "delims=" %%P in ('where py.exe 2^>nul') do if not defined SRDM_PY set "SRDM_PY=%%P"
if not defined SRDM_PY (
 echo FAILED: Python is not installed or is not available in PATH.
 goto finish
)
echo Python: %SRDM_PY%

echo.
echo STEP 1/7: Remove only stale SRDM temporary updater folders...
git -C "%SRDM_REPO%" worktree prune >nul 2>nul
for /d %%D in ("%TEMP%\SRDM_ALL_TABS_BOOT_*" "%TEMP%\SRDM_DAILY_ENGINE_*" "%TEMP%\SRDM_DAILY_*") do (
 if exist "%%~fD" rmdir /S /Q "%%~fD" >nul 2>nul
)

echo STEP 2/7: Fetch latest verified updater from GitHub...
git -C "%SRDM_REPO%" fetch origin +refs/heads/main:refs/remotes/origin/main
if errorlevel 1 (
 echo FAILED: GitHub fetch failed. Check internet and Git credentials.
 goto finish
)

echo STEP 3/7: Prepare a small latest-updater copy...
git -C "%SRDM_REPO%" worktree add --detach --no-checkout "%SRDM_BOOT%" origin/main
if errorlevel 1 (
 echo FAILED: Temporary updater worktree could not be prepared.
 goto finish
)
git -C "%SRDM_BOOT%" sparse-checkout set --no-cone "/scripts_local/" "/scripts/" "/requirements.txt"
if errorlevel 1 goto cleanup
git -C "%SRDM_BOOT%" checkout --force origin/main
if errorlevel 1 goto cleanup

if not exist "%SRDM_BOOT%\scripts_local\run_daily_unified.py" (
 echo FAILED: Unified daily runner is missing in GitHub main.
 goto cleanup
)

echo STEP 4/7: Check all registered report scripts before long run...
"%SRDM_PY%" -u "%SRDM_BOOT%\scripts_local\run_daily_unified.py" --list-reports
if errorlevel 1 (
 echo FAILED: One or more updater scripts are missing. No report run started.
 goto cleanup
)

echo STEP 5/7: Check required Python readers...
"%SRDM_PY%" -c "import requests,bs4,lxml,openpyxl,playwright,truststore" >nul 2>nul
if errorlevel 1 (
 echo Installing required official-report readers once...
 "%SRDM_PY%" -m pip install requests beautifulsoup4 lxml openpyxl playwright truststore
 if errorlevel 1 (
  echo FAILED: Python readers could not be installed.
  goto cleanup
 )
)

echo STEP 6/7: Ensure Chromium reader for JGSA 3.0...
"%SRDM_PY%" -m playwright install chromium
if errorlevel 1 (
 echo WARNING: Playwright Chromium install failed. Installed Chrome or Edge fallback will be tried.
)

echo STEP 7/7: Refresh all tabs, SECURE, JGSA and 12-slide PPT data...
set "SRDM_DAILY_REPO=%SRDM_REPO%"
set "SRDM_DAILY_LOG=%SRDM_REPO%\SRDM_ALL_TABS_LAST_RUN.log"
"%SRDM_PY%" -u "%SRDM_BOOT%\scripts_local\run_daily_unified.py" --publish --publish-verified
set "SRDM_CODE=%ERRORLEVEL%"

:cleanup
echo.
echo Cleaning only this run's temporary updater copy...
git -C "%SRDM_REPO%" worktree remove --force "%SRDM_BOOT%" >nul 2>nul
git -C "%SRDM_REPO%" worktree prune >nul 2>nul

:finish
echo.
if "%SRDM_CODE%"=="0" (
 echo COMPLETE: All registered report groups were verified and published live.
 echo Dashboard tabs and PPT views now read the newly published data files.
) else (
 echo PARTIAL / INCOMPLETE: Successful verified groups were published.
 echo Failed groups kept their previous verified live data.
 echo See: %SRDM_REPO%\daily-update-last-failure.json
 echo Log: %SRDM_REPO%\SRDM_ALL_TABS_LAST_RUN.log
)
echo.
echo Live dashboard: https://srdmsatna.online/
echo JGSA PPT: https://srdmsatna.online/jgsa-presentation.html
echo 12-slide JGSA PPT: https://srdmsatna.online/jgsa-ppt-satna-maihar-combined.html
echo SECURE report: https://srdmsatna.online/as-geotag-before.html
echo.
echo THIS BAT REMAINS HERE FOR TOMORROW.
:stay_open
set "SRDM_EXIT="
set /p "SRDM_EXIT=Type EXIT and press Enter to close: "
if /I not "%SRDM_EXIT%"=="EXIT" goto stay_open
exit /b %SRDM_CODE%
