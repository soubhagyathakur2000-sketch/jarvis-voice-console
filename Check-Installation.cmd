@echo off
setlocal
cd /d "%~dp0" || exit /b 1
call Setup-Jarvis.cmd --batch
if errorlevel 1 exit /b 1
set "PY=.venv\Scripts\python.exe"
"%PY%" -I -B -c "import aiohttp, httpx, psutil, numpy, cryptography, onnxruntime, kokoro_onnx, faster_whisper; assert callable(kokoro_onnx.Kokoro.from_session)"
if errorlevel 1 exit /b 1
"%PY%" -B -m unittest discover -v
if errorlevel 1 exit /b 1
where node >nul 2>&1
if errorlevel 1 goto skipped
node queue.cjs
if errorlevel 1 exit /b 1
node recovery.cjs
if errorlevel 1 exit /b 1
node dashboard.cjs
if errorlevel 1 exit /b 1
node performance.cjs
if errorlevel 1 exit /b 1
node background.cjs
if errorlevel 1 exit /b 1
node compare.cjs
if errorlevel 1 exit /b 1
node workflows.cjs
if errorlevel 1 exit /b 1
node wake.cjs
if errorlevel 1 exit /b 1
node hindi.cjs
if errorlevel 1 exit /b 1
node playback.cjs
if errorlevel 1 exit /b 1
node notes.cjs
if errorlevel 1 exit /b 1
node planner.cjs
if errorlevel 1 exit /b 1
node reminders.cjs
if errorlevel 1 exit /b 1
node speech.cjs
if errorlevel 1 exit /b 1
node slots.cjs
if errorlevel 1 exit /b 1
goto done
:skipped
echo Node.js unavailable. Skipping optional dashboard checks.
:done
echo Installation checks passed.
exit /b 0
