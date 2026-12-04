@echo off
rem One-click install: runs tools\install.ps1 (README, "Quick install"). Optional: install.bat <path-to-textures.zip>
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0tools\install.ps1" %*
pause
