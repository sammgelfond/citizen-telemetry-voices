@echo off
rem Citizen Telemetry Voices from the source files: sets up Python the first time, then starts.
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo Setting up Python for the first time...
  py -3.14 -m venv .venv || (echo Python 3.14 is needed: https://www.python.org/downloads/ & pause & exit /b 1)
  ".venv\Scripts\python.exe" -m pip install -r requirements.txt || (pause & exit /b 1)
)
start "" ".venv\Scripts\pythonw.exe" voices_app.py
