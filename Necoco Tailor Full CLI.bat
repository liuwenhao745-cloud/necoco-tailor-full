@echo off
setlocal
cd /d "%~dp0"
if exist "%~dp0python\python.exe" set "PYTHONHOME=%~dp0python"
if exist "%~dp0python\python.exe" (
    "%~dp0python\python.exe" -s "%~dp0necoco_full_tailor.py" %*
) else (
    python -s "%~dp0necoco_full_tailor.py" %*
)