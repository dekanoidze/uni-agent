@echo off
rem Double-click launcher: sets the environment and opens the interactive assistant.
cd /d "%~dp0"
chcp 65001 >nul
set PYTHONPATH=src
set PYTHONIOENCODING=utf-8
".venv\Scripts\python.exe" -m uniagent.cli
pause
