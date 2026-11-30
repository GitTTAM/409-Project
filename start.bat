@echo off
cd /d "%~dp0"
if "%~1"=="" (
    python3.14 main.py --web
) else (
    python3.14 main.py %*
)
if errorlevel 1 pause
