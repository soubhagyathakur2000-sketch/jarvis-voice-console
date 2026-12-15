@echo off
setlocal
powershell.exe -NoProfile -File "%~dp0Remove-Jarvis-HTTPS.ps1"
if errorlevel 1 echo Setup failed. Check the message above.
pause
