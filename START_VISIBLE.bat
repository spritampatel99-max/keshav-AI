@echo off
title JARVIS OS v1.0 — Debug Console
cd /d "%~dp0"
echo ============================================
echo   JARVIS OS v1.0  -  Debug Mode
echo ============================================
echo.
echo Closing this window will STOP JARVIS.
echo Use START.bat for silent background mode.
echo.
python main.py
pause
