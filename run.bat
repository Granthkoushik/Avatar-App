@echo off
title AVATAR Desktop App Launcher
echo Starting AVATAR Standalone Desktop App...

echo.
echo Starting Flask backend server...
start "AVATAR Backend" /min cmd /k "cd /d C:\AVATAR_APP && python config\Avatar App\server.py"

echo.
echo Waiting for backend to start...
timeout /t 3 /nobreak >nul

echo.
echo Starting Tauri desktop frontend...
cd /d "C:\AVATAR_APP\config\Avatar App"
start "AVATAR Desktop" cmd /k "npm.cmd run tauri dev"

echo.
echo AVATAR is starting up!
echo Desktop app is compiling and launching...
echo Backend is running at: http://127.0.0.1:5000
echo.
pause
