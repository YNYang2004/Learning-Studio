@echo off
setlocal
cd /d "%~dp0"
if exist "%~dp0.venv\Scripts\python.exe" (
  "%~dp0.venv\Scripts\python.exe" -X utf8 studio.py
) else if exist "C:\Python313\python.exe" (
  "C:\Python313\python.exe" -X utf8 studio.py
) else (
  where py >nul 2>&1
  if not errorlevel 1 (
    py -3.13 -X utf8 studio.py
  ) else (
    python -X utf8 studio.py
  )
)
pause
