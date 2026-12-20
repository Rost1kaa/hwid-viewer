@echo off
cd /d "%~dp0"
where py >nul 2>nul
if %errorlevel%==0 (
    py -3 hwid_viewer.py
) else (
    python hwid_viewer.py
)
if errorlevel 1 pause
