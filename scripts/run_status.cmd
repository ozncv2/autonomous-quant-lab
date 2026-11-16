@echo off
cd /d "G:\github\algoritmic_hyblock" || exit /b 1
if not exist "G:\algoritmic_hyblock_data\logs" mkdir "G:\algoritmic_hyblock_data\logs"
"G:\github\algoritmic_hyblock\.venv\Scripts\python.exe" -m lab status >> "G:\algoritmic_hyblock_data\logs\status.log" 2>&1
