@echo off
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    python -m venv .venv
    if errorlevel 1 goto error
)
".venv\Scripts\python.exe" -c "import streamlit,flask,requests,pandas,altair" >nul 2>&1
if errorlevel 1 (
    ".venv\Scripts\python.exe" -m pip install -r src\requirements.txt
    if errorlevel 1 goto error
)
".venv\Scripts\python.exe" src\start.py %*
if errorlevel 1 goto error
exit /b 0
:error
echo EasyTest could not start. See README.md for setup instructions.
pause
exit /b 1
