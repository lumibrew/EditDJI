@echo off
cd /d "%~dp0"
set "PY=python"
if exist ".venv\Lib\site-packages\numpy\__init__.py" set "PY=.venv\Scripts\python.exe"
"%PY%" -X utf8 scripts\launch.py
if errorlevel 1 pause
