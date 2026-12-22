@echo off
rem Runs the price updater on this computer. Needs Python 3.11 or newer.
cd /d "%~dp0"
python -m pip install --quiet -r updater\requirements.txt
python updater\update_prices.py
echo.
echo Reload the SmartBuild website to see the prices.
pause
