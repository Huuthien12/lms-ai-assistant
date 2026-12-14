@echo off
setlocal
title DeepTutor - Dung Agent Demo
cd /d "%~dp0" || (echo [LOI] Khong mo duoc thu muc DeepTutor.&pause&exit /b 1)
powershell.exe -NoLogo -NoProfile -ExecutionPolicy Bypass -File "%~dp0scripts\agent_demo_launcher.ps1" -Action Stop
set "RESULT=%ERRORLEVEL%"
echo.
pause
exit /b %RESULT%
