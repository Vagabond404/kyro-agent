@echo off
title Antigravity AI - Windows Installer
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0install_windows.ps1"
if %ERRORLEVEL% NEQ 0 (
    echo.
    echo Installation encountered an error. Press any key to exit...
    pause >nul
)
