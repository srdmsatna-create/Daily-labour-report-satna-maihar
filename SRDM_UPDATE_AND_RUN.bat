@echo off
setlocal EnableExtensions DisableDelayedExpansion
title SRDM UPDATE AND RUN - PERMANENT

rem Run from a temporary copy so git stash cannot interrupt this BAT.
if /I "%~1"=="--from-temp" goto from_temp
set "SRDM_REPO=%~dp0"
if "%SRDM_REPO:~-1%"=="\" set "SRDM_REPO=%SRDM_REPO:~0,-1%"
set "SRDM_BOOT=%TEMP%\SRDM_UPDATE_AND_RUN_%RANDOM%_%RANDOM%.bat"
copy /Y "%~f0" "%SRDM_BOOT%" >nul
if errorlevel 1 goto bootstrap_failed
call "%SRDM_BOOT%" --from-temp "%SRDM_REPO%"
set "SRDM_RESULT=%ERRORLEVEL%"
del /Q "%SRDM_BOOT%" >nul 2>nul
exit /b %SRDM_RESULT%

:bootstrap_failed
echo FAILED: temporary launcher could not be created.
pause
exit /b 1

:from_temp
set "SRDM_REPO=%~2"
set "SRDM_RESULT=1"
echo SRDM SAFE UPDATE AND DAILY RUN
echo Main folder: %SRDM_REPO%
echo Local changes will be saved in Git stash; nothing is deleted.
echo.

if not exist "%SRDM_REPO%\.git" (
 echo FAILED: Put this BAT in the Daily-labour-report-satna-maihar main folder.
 goto finish
)
where git.exe >nul 2>nul
if errorlevel 1 (
 echo FAILED: Git is not installed or is not available in PATH.
 goto finish
)

echo STEP 1: Save current local files safely...
git -C "%SRDM_REPO%" stash push -u -m "SRDM automatic backup before daily update"
if errorlevel 1 (
 echo FAILED: local backup could not be created. No pull was attempted.
 goto finish
)

echo STEP 2: Download latest verified updater...
git -C "%SRDM_REPO%" pull --ff-only origin main
if errorlevel 1 (
 echo FAILED: latest main branch could not be downloaded.
 echo Your local files remain safe in: git stash list
 goto finish
)

if not exist "%SRDM_REPO%\SRDM_DAILY_PERMANENT.bat" (
 echo FAILED: SRDM_DAILY_PERMANENT.bat is missing after update.
 goto finish
)

echo STEP 3: Run all verified report groups...
call "%SRDM_REPO%\SRDM_DAILY_PERMANENT.bat"
set "SRDM_RESULT=%ERRORLEVEL%"

:finish
echo.
if "%SRDM_RESULT%"=="0" (
 echo COMPLETE: latest updater ran successfully.
) else (
 echo INCOMPLETE: read the error shown above. Old verified reports were retained.
)
echo.
echo THIS WINDOW WILL NOT CLOSE WHEN YOU PRESS ENTER.
:stay_open
set "SRDM_EXIT="
set /p "SRDM_EXIT=Type EXIT and press Enter to close: "
if /I not "%SRDM_EXIT%"=="EXIT" goto stay_open
exit /b %SRDM_RESULT%
