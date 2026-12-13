@echo off
cd /d "%~dp0"
python mission_gui.py
if errorlevel 1 pause
