@echo off
setlocal
title DeepTutor - Restart Personalized Learning Agent Demo
cd /d "%~dp0" || (echo [LOI] Khong mo duoc thu muc DeepTutor.&pause&exit /b 1)
powershell.exe -NoLogo -NoProfile -ExecutionPolicy Bypass -File "%~dp0scripts\agent_demo_launcher.ps1" -Action Restart
set "RESULT=%ERRORLEVEL%"
echo.
if not "%RESULT%"=="0" echo Khoi dong lai that bai. Xem logs\agent-demo de biet chi tiet.
pause
exit /b %RESULT%
