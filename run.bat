@echo off
cd /d "%~dp0"
chcp 65001 >nul
set PYTHONPATH=src
set PYTHONIOENCODING=utf-8
".venv\Scripts\python.exe" -m uniagent.web
pause
