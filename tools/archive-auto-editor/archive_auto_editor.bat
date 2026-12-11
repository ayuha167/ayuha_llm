@echo off
setlocal EnableExtensions
cd /d "%~dp0"

if not exist "app\archive_auto_editor.py" (
  echo ERROR: app\archive_auto_editor.py was not found.
  echo Extract the entire ZIP into one folder.
  pause
  exit /b 1
)

if not exist ".venv\Scripts\python.exe" (
  echo First-time setup is required.
  call "%~dp0setup_environment.bat"
  if errorlevel 1 (
    echo ERROR: Environment setup failed.
    pause
    exit /b 1
  )
)

if exist ".venv\Scripts\pythonw.exe" (
  start "" ".venv\Scripts\pythonw.exe" "app\archive_auto_editor.py"
  exit /b 0
)

".venv\Scripts\python.exe" "app\archive_auto_editor.py"
if errorlevel 1 (
  echo ERROR: Application failed to start.
  pause
  exit /b 1
)

endlocal
