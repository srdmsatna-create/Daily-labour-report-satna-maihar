@echo off
setlocal EnableExtensions DisableDelayedExpansion
title SRDM DAILY PERMANENT - ALL TABS
set "SRDM_REPO=%~dp0"
if "%SRDM_REPO:~-1%"=="\" set "SRDM_REPO=%SRDM_REPO:~0,-1%"
set "SRDM_STAGE=%TEMP%\SRDM_DAILY_ENGINE_%RANDOM%_%RANDOM%"
set "SRDM_CODE=1"

echo SRDM ALL-TABS DAILY UPDATE
echo Repository: %SRDM_REPO%
echo This BAT is permanent and will not delete itself.
echo A stale lock file cannot block tomorrow's run.
echo The window will stay open after success or failure.
echo.

if not exist "%SRDM_REPO%\.git" (
 echo FAILED: Put this BAT inside Daily-labour-report-satna-maihar main folder.
 goto finish
)
where git.exe >nul 2>nul
if errorlevel 1 (
 echo FAILED: Git is not available in PATH.
 goto finish
)
set "SRDM_PY="
for /f "delims=" %%P in ('where python.exe 2^>nul') do if not defined SRDM_PY set "SRDM_PY=%%P"
if not defined SRDM_PY (
 for /f "delims=" %%P in ('where py.exe 2^>nul') do if not defined SRDM_PY set "SRDM_PY=%%P"
)
if not defined SRDM_PY (
 echo FAILED: Python is not available in PATH.
 goto finish
)
echo Python: %SRDM_PY%

echo STEP 1: Fetch latest verified updater...
git -C "%SRDM_REPO%" fetch origin +refs/heads/main:refs/remotes/origin/main
if errorlevel 1 (
 echo FAILED: git fetch could not download origin/main.
 goto finish
)

echo STEP 2: Remove failed temporary updater copies from earlier runs...
git -C "%SRDM_REPO%" worktree prune >nul 2>nul
for /d %%D in ("%TEMP%\SRDM_DAILY_ENGINE_*") do (
 if exist "%%~fD" rmdir /S /Q "%%~fD" >nul 2>nul
)

echo STEP 3: Prepare small isolated updater without archive ZIP/Excel copies...
git -C "%SRDM_REPO%" worktree add --detach --no-checkout "%SRDM_STAGE%" origin/main
if errorlevel 1 (
 echo FAILED: isolated worktree could not be prepared.
 goto finish
)
git -C "%SRDM_STAGE%" sparse-checkout set --no-cone "/scripts_local/" "/scripts/" "/requirements.txt"
if errorlevel 1 (
 echo FAILED: low-space updater selection could not be prepared.
 goto cleanup
)
git -C "%SRDM_STAGE%" checkout --force origin/main
if errorlevel 1 (
 echo FAILED: selected updater files could not be checked out.
 goto cleanup
)
if not exist "%SRDM_STAGE%\scripts_local\run_daily_unified.py" (
 echo FAILED: daily engine is missing in origin/main.
 goto cleanup
)

echo STEP 4: Check required Python reader...
"%SRDM_PY%" -c "import lxml, requests, bs4, openpyxl, playwright" >nul 2>nul
if errorlevel 1 (
 echo Installing missing official-report readers...
 "%SRDM_PY%" -m pip install -r "%SRDM_STAGE%\requirements.txt" requests beautifulsoup4 truststore
 if errorlevel 1 (
  echo FAILED: required Python readers could not be installed.
  goto cleanup
 )
)

"%SRDM_PY%" -c "import playwright" >nul 2>nul
if errorlevel 1 (
 echo Installing required official JGSA browser reader...
 "%SRDM_PY%" -m pip install "playwright>=1.48"
 if errorlevel 1 (
  echo FAILED: Playwright installation failed. Official JGSA 3.0 ranking cannot run.
  goto cleanup
 )
)
echo Checking Chromium for official JGSA 3.0...
"%SRDM_PY%" -m playwright install chromium
if errorlevel 1 (
 echo FAILED: Chromium installation failed. Official JGSA 3.0 ranking cannot run.
 goto cleanup
)

echo STEP 5: Refresh and publish all report tabs...
set "SRDM_DAILY_REPO=%SRDM_REPO%"
set "SRDM_DAILY_LOG=%SRDM_REPO%\SRDM_DAILY_LAST_RUN.log"
"%SRDM_PY%" -u "%SRDM_STAGE%\scripts_local\run_daily_unified.py" --publish --publish-verified
set "SRDM_CODE=%ERRORLEVEL%"

:cleanup
echo STEP 6: Remove temporary updater only...
git -C "%SRDM_REPO%" worktree remove --force "%SRDM_STAGE%" >nul 2>nul
git -C "%SRDM_REPO%" worktree prune >nul 2>nul

:finish
echo.
if "%SRDM_CODE%"=="0" (
 echo COMPLETE: verified report groups were published.
) else (
 echo INCOMPLETE: failed groups retained their previous verified data.
 echo Check daily-update-last-failure.json and data\daily-run-logs in the main folder.
)
echo.
echo THIS WINDOW WILL NOT CLOSE WHEN YOU PRESS ENTER.
:stay_open
set "SRDM_EXIT="
set /p "SRDM_EXIT=Type EXIT and press Enter to close: "
if /I not "%SRDM_EXIT%"=="EXIT" goto stay_open
exit /b %SRDM_CODE%
