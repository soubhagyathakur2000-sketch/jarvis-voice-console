@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo Please follow the setup steps in README.md first.
  pause
  exit /b 1
)
".venv\Scripts\python.exe" -I -B -u "JarvisHUD.py"
if errorlevel 1 pause
