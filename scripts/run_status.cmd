@echo off
cd /d "H:\github\algoritmic_hyblock" || exit /b 1
if not exist "H:\algoritmic_hyblock_data\logs" mkdir "H:\algoritmic_hyblock_data\logs"
"H:\github\algoritmic_hyblock\.venv\Scripts\python.exe" -m lab status >> "H:\algoritmic_hyblock_data\logs\status.log" 2>&1
