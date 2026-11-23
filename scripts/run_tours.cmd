@echo off
rem Starts the research tours in a hidden console; see run_tours.ps1.
if "%~1"=="" (
    echo Kullanim: %~nx0 ^<N^>
    exit /b 1
)
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0run_tours.ps1" -Tours %1
