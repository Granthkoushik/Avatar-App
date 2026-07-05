@echo off
title AVATAR Desktop Installer
echo Installing AVATAR Desktop dependencies...

echo.
echo Installing Python dependencies from requirements.txt...
pip install -r requirements.txt

echo.
echo Installing Node.js dependencies for Tauri Desktop App...
cd "config/Avatar App"
npm.cmd install

echo.
echo Installation completed successfully!
pause

