@echo off
setlocal
cd /d "%~dp0"
rem Under MO2's virtual file system the bundled Python 3.12 must be told where
rem its home is.  Without PYTHONHOME it can pick up another mod's
rem StockGame\Data\python and die with "No module named encodings".
rem Do NOT pass -E here: -E ignores PYTHONHOME.
if exist "%~dp0python\pythonw.exe" set "PYTHONHOME=%~dp0python"
if exist "%~dp0python\pythonw.exe" (
    start "" "%~dp0python\pythonw.exe" -s "%~dp0necoco_full_gui.py"
) else (
    start "" pythonw -s "%~dp0necoco_full_gui.py"
)