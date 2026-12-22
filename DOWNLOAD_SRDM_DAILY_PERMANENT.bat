@echo off
setlocal EnableExtensions DisableDelayedExpansion
title SRDM PERMANENT DOWNLOAD AND DAILY RUN

set "SRDM_REPO=C:\Users\welcome\Daily-labour-report-satna-maihar"
if exist "%~dp0.git" set "SRDM_REPO=%~dp0"
if "%SRDM_REPO:~-1%"=="\" set "SRDM_REPO=%SRDM_REPO:~0,-1%"
set "SRDM_URL=https://raw.githubusercontent.com/srdmsatna-create/Daily-labour-report-satna-maihar/main/SRDM_ALL_TABS_12_SLIDE_DAILY.bat"
set "SRDM_TEMP=%TEMP%\SRDM_ALL_TABS_12_SLIDE_DAILY_%RANDOM%_%RANDOM%.new.bat"
set "SRDM_RUNNER=%SRDM_REPO%\SRDM_ALL_TABS_12_SLIDE_DAILY.bat"
set "SRDM_RESULT=1"

echo ================================================================
echo SRDM PERMANENT DOWNLOAD + DAILY RUN
echo Main folder: %SRDM_REPO%
echo This downloader and the installed runner never delete themselves.
echo Latest verified scripts, 59 clusters and 12-slide PPT are included.
echo ================================================================
echo.

if not exist "%SRDM_REPO%\.git" (
 echo FAILED: Main repository was not found at:
 echo %SRDM_REPO%
 echo Keep the project at C:\Users\welcome\Daily-labour-report-satna-maihar
 goto finish
)

if exist "%SRDM_TEMP%" del /Q "%SRDM_TEMP%" >nul 2>nul

echo STEP 1/3: Download latest permanent verified runner...
where curl.exe >nul 2>nul
if errorlevel 1 goto powershell_download
curl.exe -L --fail --retry 3 --retry-delay 2 --connect-timeout 30 -o "%SRDM_TEMP%" "%SRDM_URL%"
if not errorlevel 1 goto validate_download

:powershell_download
echo curl unavailable or failed; trying PowerShell...
powershell.exe -NoLogo -NoProfile -ExecutionPolicy Bypass -Command "[Net.ServicePointManager]::SecurityProtocol=[Net.SecurityProtocolType]::Tls12; Invoke-WebRequest -UseBasicParsing -Uri '%SRDM_URL%' -OutFile '%SRDM_TEMP%'"
if errorlevel 1 (
 echo FAILED: Latest runner could not be downloaded. Check internet.
 goto finish
)

:validate_download
echo STEP 2/3: Verify downloaded runner before replacing anything...
if not exist "%SRDM_TEMP%" (
 echo FAILED: Downloaded runner is missing.
 goto finish
)
for %%F in ("%SRDM_TEMP%") do if %%~zF LSS 4000 (
 echo FAILED: Download is incomplete. Existing permanent runner was retained.
 del /Q "%SRDM_TEMP%" >nul 2>nul
 goto finish
)
findstr /C:"title SRDM ALL TABS + 12 SLIDE PPT - DAILY PERMANENT" "%SRDM_TEMP%" >nul
if errorlevel 1 goto invalid_download
findstr /C:"--publish-verified" "%SRDM_TEMP%" >nul
if errorlevel 1 goto invalid_download
findstr /C:"THIS BAT REMAINS HERE FOR TOMORROW" "%SRDM_TEMP%" >nul
if errorlevel 1 goto invalid_download

move /Y "%SRDM_TEMP%" "%SRDM_RUNNER%" >nul
if errorlevel 1 (
 echo FAILED: Permanent runner could not be saved in the main folder.
 goto finish
)

echo STEP 3/3: Start all verified report groups and 12-slide PPT...
echo Installed permanent runner: %SRDM_RUNNER%
call "%SRDM_RUNNER%"
set "SRDM_RESULT=%ERRORLEVEL%"
goto finish

:invalid_download
echo FAILED: Download validation failed. Existing permanent runner was retained.
del /Q "%SRDM_TEMP%" >nul 2>nul

:finish
if exist "%SRDM_TEMP%" del /Q "%SRDM_TEMP%" >nul 2>nul
echo.
if "%SRDM_RESULT%"=="0" (
 echo COMPLETE: All verified groups were published.
) else (
 echo PARTIAL / INCOMPLETE: Read the report-wise error above.
 echo Failed groups retained their previous verified live data.
)
echo.
echo KEEP FOR EVERY DAY: %SRDM_RUNNER%
echo DOWNLOAD BAT ALSO REMAINS AVAILABLE: %~f0
echo Dashboard: https://srdmsatna.online/
echo.
pause
exit /b %SRDM_RESULT%
