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
node slots.cjs
if errorlevel 1 exit /b 1
goto done
:skipped
echo Node.js unavailable. Skipping optional dashboard checks.
:done
echo Installation checks passed.
exit /b 0
