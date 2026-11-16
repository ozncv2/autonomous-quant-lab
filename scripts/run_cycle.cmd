@echo off
cd /d "G:\github\algoritmic_hyblock" || exit /b 1
if not exist "G:\algoritmic_hyblock_data\logs" mkdir "G:\algoritmic_hyblock_data\logs"
"G:\github\algoritmic_hyblock\.venv\Scripts\python.exe" -m lab cycle >> "G:\algoritmic_hyblock_data\logs\cycle.log" 2>&1
