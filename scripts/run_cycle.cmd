@echo off
cd /d "H:\github\algoritmic_hyblock" || exit /b 1
if not exist "H:\algoritmic_hyblock_data\logs" mkdir "H:\algoritmic_hyblock_data\logs"
"H:\github\algoritmic_hyblock\.venv\Scripts\python.exe" -m lab cycle >> "H:\algoritmic_hyblock_data\logs\cycle.log" 2>&1
