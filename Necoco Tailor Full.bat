@echo off
setlocal
cd /d "%~dp0"
if exist "%~dp0python\pythonw.exe" (
    start "" "%~dp0python\pythonw.exe" -s -E "%~dp0necoco_full_gui.py"
) else (
    start "" pythonw -s -E "%~dp0necoco_full_gui.py"
)
