@echo off
cd /d "%~dp0.."
python "%~dp0mission_gui.py"
if errorlevel 1 pause
