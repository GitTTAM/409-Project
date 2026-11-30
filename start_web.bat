@echo off
cd /d "%~dp0"
python3.14 web.py
if errorlevel 1 pause
