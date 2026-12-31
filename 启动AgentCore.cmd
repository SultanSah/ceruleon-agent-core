@echo off
setlocal
cd /d "%~dp0studio"
python -B -X utf8 server.py --open
if errorlevel 1 pause
endlocal
