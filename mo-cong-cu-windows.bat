@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo Hay chay cai-dat-windows.bat truoc.
  pause
  exit /b 1
)
set "HF_HOME=%CD%\.cache\huggingface"
set "HF_HUB_DISABLE_XET=1"
echo Mo http://127.0.0.1:8765 trong trinh duyet.
echo De dung, nhan Ctrl+C tai cua so nay.
.venv\Scripts\python.exe -m uvicorn backend.app:app --host 127.0.0.1 --port 8765
if errorlevel 1 (
  echo Ung dung dung do loi. Kiem tra thong bao ben tren.
  pause
  exit /b 1
)
