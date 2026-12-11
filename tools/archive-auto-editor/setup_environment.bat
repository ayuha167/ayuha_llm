@echo off
setlocal EnableExtensions
cd /d "%~dp0"

echo ========================================
echo Archive Auto Editor - First-time Setup
echo ========================================
echo.

where py >nul 2>nul
if not errorlevel 1 (
  py -3.11 -m venv "%~dp0.venv"
  if errorlevel 1 py -3 -m venv "%~dp0.venv"
) else (
  where python >nul 2>nul
  if errorlevel 1 (
    echo ERROR: Python was not found.
    echo Install 64-bit Python 3.11 and run this file again.
    goto :error
  )
  python -m venv "%~dp0.venv"
)
if errorlevel 1 goto :error

"%~dp0.venv\Scripts\python.exe" -m pip install --upgrade pip
if errorlevel 1 goto :error

rem Install the CUDA-enabled PyTorch build explicitly.
"%~dp0.venv\Scripts\python.exe" -m pip install --index-url https://download.pytorch.org/whl/cu128 torch torchaudio
if errorlevel 1 goto :error

"%~dp0.venv\Scripts\python.exe" -m pip install -r "%~dp0requirements.txt"
if errorlevel 1 goto :error

"%~dp0.venv\Scripts\python.exe" "%~dp0app\gpu_check.py"
if errorlevel 1 (
  echo WARNING: Setup completed, but GPU verification failed.
  echo You can still start the app in CPU mode.
)

echo.
echo Setup completed successfully.
echo Environment: %~dp0.venv
exit /b 0

:error
echo.
echo ERROR: Setup failed.
echo Check internet access, Python 3.11, NVIDIA driver, and free disk space.
pause
exit /b 1
