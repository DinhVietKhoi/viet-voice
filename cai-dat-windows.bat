@echo off
setlocal
cd /d "%~dp0"
echo Dang kiem tra Python 3.11...
py -3.11 --version
if errorlevel 1 goto :python_error
if not exist ".venv\Scripts\python.exe" (
  py -3.11 -m venv .venv
  if errorlevel 1 goto :error
)
.venv\Scripts\python.exe -m pip install --upgrade pip
if errorlevel 1 goto :error
rem Install the CUDA build first so requirements.txt keeps this version of torch.
.venv\Scripts\python.exe -m pip install torch==2.7.1 torchaudio==2.7.1 --index-url https://download.pytorch.org/whl/cu128
if errorlevel 1 goto :error
.venv\Scripts\python.exe -m pip install -r requirements.txt
if errorlevel 1 goto :error
.venv\Scripts\python.exe -m pip check
if errorlevel 1 goto :error
.venv\Scripts\python.exe -c "import torch; print('PyTorch:', torch.__version__); print('CUDA available:', torch.cuda.is_available()); print('GPU:', torch.cuda.get_device_name(0) if torch.cuda.is_available() else 'Khong tim thay GPU CUDA')"
echo.
echo Cai thu vien hoan tat. Chay mo-cong-cu-windows.bat de mo trang.
echo CUDA available: False nghia la can kiem tra driver NVIDIA; chua the su dung GPU.
pause
exit /b 0
:python_error
echo Can cai Python 3.11 va Python Launcher tu https://www.python.org/downloads/ .
echo Sau do dong cua so nay va chay lai file cai dat.
pause
exit /b 1
:error
echo Cai dat that bai. Hay chup noi dung loi ben tren de kiem tra.
pause
exit /b 1
