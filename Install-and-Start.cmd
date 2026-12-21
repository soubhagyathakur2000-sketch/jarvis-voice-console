@echo off
setlocal
cd /d "%~dp0" || exit /b 1
echo Jarvis Voice Console - Phase 80
if not exist "Setup-Jarvis.cmd" goto missing
if not exist "Start-Jarvis.cmd" goto missing
if not exist ".venv\Scripts\python.exe" goto setup
if not exist ".venv\jarvis-ready.txt" goto setup
findstr /x /c:"80" ".venv\jarvis-ready.txt" >nul
if not errorlevel 1 goto launch
:setup
echo Installing requirements in this folder. Internet access is required.
call Setup-Jarvis.cmd --batch
if errorlevel 1 goto failed
:launch
call Start-Jarvis.cmd
exit /b %errorlevel%
:missing
echo Extract the entire Jarvis ZIP before starting.
:failed
pause
exit /b 1
