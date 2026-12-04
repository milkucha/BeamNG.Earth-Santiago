@echo off
rem Starts the patched BeamNG.Earth world server (Santiago buildings). Leave the window open while you play.
cd /d "%~dp0"
.venv\Scripts\python.exe tools\play.py %*
pause
