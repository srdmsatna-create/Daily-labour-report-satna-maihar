@echo off
setlocal EnableExtensions DisableDelayedExpansion
title SRDM DAILY R3 SECURE - PERMANENT

set "SRDM_REPO=%~dp0"
if "%SRDM_REPO:~-1%"=="\" set "SRDM_REPO=%SRDM_REPO:~0,-1%"
set "SRDM_URL=https://raw.githubusercontent.com/srdmsatna-create/Daily-labour-report-satna-maihar/main/SRDM_DAILY_PERMANENT.bat"
set "SRDM_NEW=%SRDM_REPO%\SRDM_DAILY_PERMANENT.new.bat"
set "SRDM_RUNNER=%SRDM_REPO%\SRDM_DAILY_PERMANENT.bat"
set "SRDM_CODE=1"

echo SRDM DAILY R3 SECURE - PERMANENT
echo Main folder: %SRDM_REPO%
echo This file remains here for tomorrow. It never deletes itself.
echo R33.1 Col 5, 6, 8 requires 8 Janpads and all 695 GP rows.
echo Incomplete official data will not replace the previous verified report.
echo.

if not exist "%SRDM_REPO%\.git" (
 echo FAILED: Keep this BAT inside Daily-labour-report-satna-maihar main folder.
 goto finish
)

echo STEP 1: Download latest verified permanent runner...
where curl.exe >nul 2>nul
if errorlevel 1 goto powershell_download
curl.exe -L --fail --retry 3 --connect-timeout 30 -o "%SRDM_NEW%" "%SRDM_URL%"
if not errorlevel 1 goto downloaded

:powershell_download
powershell.exe -NoLogo -NoProfile -ExecutionPolicy Bypass -Command "[Net.ServicePointManager]::SecurityProtocol=[Net.SecurityProtocolType]::Tls12; Invoke-WebRequest -UseBasicParsing -Uri '%SRDM_URL%' -OutFile '%SRDM_NEW%'"
if errorlevel 1 (
 echo FAILED: latest daily runner could not be downloaded.
 goto finish
)

:downloaded
findstr /C:"title SRDM DAILY PERMANENT - ALL TABS" "%SRDM_NEW%" >nul
if errorlevel 1 (
 echo FAILED: downloaded runner validation failed. Existing runner was retained.
 del /Q "%SRDM_NEW%" >nul 2>nul
 goto finish
)
move /Y "%SRDM_NEW%" "%SRDM_RUNNER%" >nul
if errorlevel 1 (
 echo FAILED: runner could not be saved in the main folder.
 goto finish
)

echo STEP 2: Run all daily reports including R3 SECURE PPT...
call "%SRDM_RUNNER%"
set "SRDM_CODE=%ERRORLEVEL%"

:finish
echo.
if "%SRDM_CODE%"=="0" (
 echo COMPLETE: verified reports and R3 SECURE PPT were published.
) else (
 echo INCOMPLETE: read the error above. Previous verified reports were retained.
)
echo.
echo KEEP THIS FILE FOR EVERY DAILY RUN: SRDM_DAILY_R3_SECURE_PERMANENT.bat
echo THIS WINDOW WILL NOT CLOSE WHEN YOU PRESS ENTER.
:stay_open
set "SRDM_EXIT="
set /p "SRDM_EXIT=Type EXIT and press Enter to close: "
if /I not "%SRDM_EXIT%"=="EXIT" goto stay_open
exit /b %SRDM_CODE%
