@echo off
setlocal
"%~dp0.venv\Scripts\python.exe" -I -B "%~dp0JarvisPrivacy.py"
if errorlevel 1 echo Setup failed. Check the message above.
pause
