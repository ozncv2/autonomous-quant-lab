@echo off
setlocal
if "%~1"=="" (
    echo Kullanim: %~nx0 ^<N^>
    exit /b 1
)
cd /d "%~dp0.." || exit /b 1
set "LAB_TOURS_PYTHON=%CD%\.venv\Scripts\python.exe"
if not exist "%LAB_TOURS_PYTHON%" set "LAB_TOURS_PYTHON=G:\github\algoritmic_hyblock\.venv\Scripts\python.exe"
if not exist "%LAB_TOURS_PYTHON%" (
    echo Python bulunamadi: "%LAB_TOURS_PYTHON%"
    exit /b 1
)
set "LAB_TOURS_LOG_DIR=G:\algoritmic_hyblock_data\logs"
if defined LAB_DATA_DIR set "LAB_TOURS_LOG_DIR=%LAB_DATA_DIR%\logs"
if not exist "%LAB_TOURS_LOG_DIR%" mkdir "%LAB_TOURS_LOG_DIR%"
if not exist "%LAB_TOURS_LOG_DIR%" exit /b 1
set "LAB_TOURS_LOG=%LAB_TOURS_LOG_DIR%\run.log"
start "Lab turlari" /min "%ComSpec%" /d /s /c ""%LAB_TOURS_PYTHON%" -X utf8 -u -m lab run --tours "%~1" >> "%LAB_TOURS_LOG%" 2>&1" || exit /b 1
echo Log: "%LAB_TOURS_LOG%"
echo Durdurmak icin "%CD%\STOP" dosyasini olusturun.
