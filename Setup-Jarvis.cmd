@echo off
setlocal
cd /d "%~dp0" || exit /b 1
for %%F in (JarvisHUD.py JarvisModels.py JarvisPrivacy.py JarvisTools.py JarvisGoogleAuth.py SessionKey.py requirements.txt Start-Jarvis.cmd) do (
 if not exist "%%F" (
  echo Missing %%F. Extract the entire Jarvis ZIP into a new folder.
  goto failed
 )
)
if exist ".venv\Scripts\python.exe" goto verify
py -3.13 -I -c "import sys;sys.exit(sys.maxsize < 2**32)" >nul 2>&1
if errorlevel 1 goto fallback
py -3.13 -I -m venv .venv
if errorlevel 1 goto failed
goto verify
:fallback
python -I -c "import sys;sys.exit(sys.version_info[:2] != (3,13) or sys.maxsize < 2**32)" >nul 2>&1
if errorlevel 1 goto missing
python -I -m venv .venv
if errorlevel 1 goto failed
:verify
".venv\Scripts\python.exe" -I -c "import sys;sys.exit(sys.version_info[:2] != (3,13) or sys.maxsize < 2**32)"
if errorlevel 1 goto missing
if /i "%~1"=="--environment-only" exit /b 0
".venv\Scripts\python.exe" -I -m pip install -r requirements.txt
if errorlevel 1 goto failed
".venv\Scripts\python.exe" -I -m pip check
if errorlevel 1 goto failed
".venv\Scripts\python.exe" -I -B JarvisHUD.py --offline-check
if errorlevel 1 goto failed
>".venv\jarvis-ready.txt" echo 80
if errorlevel 1 goto failed
echo Setup passed. Open Start-Jarvis.cmd for chat or Start-Groq.cmd for a temporary Groq key.
echo See README.md for optional voice models and Google tools.
if /i not "%~1"=="--batch" pause
exit /b 0
:missing
echo Install 64-bit Python 3.13. If .venv uses a different Python, extract into a new folder.
goto failed
:failed
echo Setup incomplete. Check the first error above and retry.
if "%~1"=="" pause
exit /b 1
