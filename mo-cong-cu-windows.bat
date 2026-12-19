@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo Hay chay cai-dat-windows.bat truoc.
  pause
  exit /b 1
)
set "PYTHONUTF8=1"
echo De dung, nhan Ctrl+C tai cua so nay.
.venv\Scripts\python.exe -m backend.launch --open-browser
if errorlevel 1 (
  echo Ung dung dung do loi. Kiem tra thong bao ben tren.
  pause
  exit /b 1
)
