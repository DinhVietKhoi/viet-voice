@echo off
setlocal
cd /d "%~dp0"
echo Dang kiem tra Python 3.11 hoac 3.12...
set "PYTHON_SELECTOR=-3.12"
py %PYTHON_SELECTOR% --version
if not errorlevel 1 goto :python_ready
set "PYTHON_SELECTOR=-3.11"
py %PYTHON_SELECTOR% --version
if errorlevel 1 goto :python_error
:python_ready
if not exist ".venv\Scripts\python.exe" (
  py %PYTHON_SELECTOR% -m venv .venv
  if errorlevel 1 goto :error
)
.venv\Scripts\python.exe -m ensurepip --upgrade
if errorlevel 1 goto :error
.venv\Scripts\python.exe -m pip install --upgrade pip
if errorlevel 1 goto :error
.venv\Scripts\python.exe -m pip install -r requirements.txt
if errorlevel 1 goto :error
.venv\Scripts\python.exe -m pip check
if errorlevel 1 goto :error
.venv\Scripts\python.exe -c "from korvatts import TTS; import fastapi, uvicorn; print('KorvaTTS / API: OK. Khong can GPU de tao giong.')"
if errorlevel 1 goto :error
echo.
echo Cai thu vien hoan tat. Chay mo-cong-cu-windows.bat de mo trang.
echo Ban mac dinh chay CPU. Fine-tune va VoxCPM la phan thu nghiem rieng.
pause
exit /b 0
:python_error
echo Can cai Python 3.11 hoac 3.12 va Python Launcher tu https://www.python.org/downloads/ .
echo Sau do dong cua so nay va chay lai file cai dat.
pause
exit /b 1
:error
echo Cai dat that bai. Hay chup noi dung loi ben tren de kiem tra.
pause
exit /b 1
