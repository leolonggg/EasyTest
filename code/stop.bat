@echo off
cd /d "%~dp0"
rem Only stop the Streamlit child of this project's start.py.
powershell.exe -NoProfile -Command ^
  "$ErrorActionPreference='Stop';" ^
  "$exe = (Resolve-Path '.venv\Scripts\python.exe').Path;" ^
  "$api = (Get-NetTCPConnection -State Listen -LocalAddress 127.0.0.1 -LocalPort 5000).OwningProcess;" ^
  "$web = (Get-NetTCPConnection -State Listen -LocalAddress 127.0.0.1 -LocalPort 8501).OwningProcess;" ^
  "$child = Get-CimInstance Win32_Process -Filter ('ProcessId=' + $web);" ^
  "$launcher = Get-CimInstance Win32_Process -Filter ('ProcessId=' + $child.ParentProcessId);" ^
  "if ($launcher.ExecutablePath -ne $exe -or $launcher.ParentProcessId -ne $api -or $child.CommandLine -notlike '*-m streamlit run src/app.py --server.port=8501*') { throw 'EasyTest process mismatch' };" ^
  "if ($env:EASYTEST_CHECK_ONLY -eq '1') { Write-Output 'EasyTest is running'; exit 0 };" ^
  "Stop-Process -Id $web; Wait-Process -Id $api -Timeout 10 -ErrorAction SilentlyContinue"
if errorlevel 1 pause
