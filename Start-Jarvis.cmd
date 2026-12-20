@echo off
setlocal
cd /d "%~dp0" || exit /b 1
if not exist ".venv\Scripts\python.exe" (
 echo Run Setup-Jarvis.cmd first.
 pause
 exit /b 1
)
".venv\Scripts\python.exe" -I -B -u JarvisHUD.py --menu --free-menu
if errorlevel 1 pause
