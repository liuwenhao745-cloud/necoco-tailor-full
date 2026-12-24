@echo off
setlocal
cd /d "%~dp0"
if exist "%~dp0python\python.exe" (
    "%~dp0python\python.exe" -s -E "%~dp0necoco_full_tailor.py" %*
) else (
    python -s -E "%~dp0necoco_full_tailor.py" %*
)
