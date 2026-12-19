@echo off
setlocal EnableExtensions DisableDelayedExpansion
title SRDM DAILY START - PERMANENT - DO NOT DELETE

set "SRDM_REPO=%~dp0"
if "%SRDM_REPO:~-1%"=="\" set "SRDM_REPO=%SRDM_REPO:~0,-1%"
set "SRDM_URL=https://raw.githubusercontent.com/srdmsatna-create/Daily-labour-report-satna-maihar/main/SRDM_DAILY_PERMANENT.bat"
set "SRDM_DOWNLOAD=%SRDM_REPO%\SRDM_DAILY_PERMANENT.new.bat"
set "SRDM_RUNNER=%SRDM_REPO%\SRDM_DAILY_PERMANENT.bat"
set "SRDM_RESULT=1"

echo SRDM PERMANENT DAILY STARTER
echo Main folder: %SRDM_REPO%
echo This BAT will remain here for tomorrow and every daily run.
echo No git stash is used. This BAT never deletes itself.
echo.

if not exist "%SRDM_REPO%\.git" (
 echo FAILED: Keep this BAT inside Daily-labour-report-satna-maihar main folder.
 goto finish
)

echo STEP 1: Download latest permanent daily updater...
where curl.exe >nul 2>nul
if errorlevel 1 goto use_powershell
curl.exe -L --fail --retry 3 --connect-timeout 30 -o "%SRDM_DOWNLOAD%" "%SRDM_URL%"
if not errorlevel 1 goto downloaded

:use_powershell
powershell.exe -NoLogo -NoProfile -ExecutionPolicy Bypass -Command "[Net.ServicePointManager]::SecurityProtocol=[Net.SecurityProtocolType]::Tls12; Invoke-WebRequest -UseBasicParsing -Uri '%SRDM_URL%' -OutFile '%SRDM_DOWNLOAD%'"
if errorlevel 1 (
 echo FAILED: latest permanent updater could not be downloaded.
 goto finish
)

:downloaded
findstr /C:"title SRDM DAILY PERMANENT - ALL TABS" "%SRDM_DOWNLOAD%" >nul
if errorlevel 1 (
 echo FAILED: downloaded file validation failed. Existing runner was not replaced.
 del /Q "%SRDM_DOWNLOAD%" >nul 2>nul
 goto finish
)
move /Y "%SRDM_DOWNLOAD%" "%SRDM_RUNNER%" >nul
if errorlevel 1 (
 echo FAILED: permanent daily updater could not be saved in the main folder.
 goto finish
)

echo STEP 2: Run all report tabs...
call "%SRDM_RUNNER%"
set "SRDM_RESULT=%ERRORLEVEL%"

:finish
echo.
if "%SRDM_RESULT%"=="0" (
 echo COMPLETE: verified report groups were published.
) else (
 echo INCOMPLETE: read the error above. Previous verified reports were retained.
)
echo.
echo KEEP THIS FILE FOR TOMORROW: SRDM_DAILY_START_PERMANENT.bat
echo THIS WINDOW WILL NOT CLOSE WHEN YOU PRESS ENTER.
:stay_open
set "SRDM_EXIT="
set /p "SRDM_EXIT=Type EXIT and press Enter to close: "
if /I not "%SRDM_EXIT%"=="EXIT" goto stay_open
exit /b %SRDM_RESULT%
