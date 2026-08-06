@echo off
title JARVIS - Download Offline Wikipedia
color 0B
cd /d "%~dp0"
echo.
echo  ============================================================
echo    J.A.R.V.I.S. — Full Offline Wikipedia Setup (~55 GB)
echo  ============================================================
echo.
if not exist "data\wikipedia" mkdir "data\wikipedia"
dir /b "data\wikipedia\*.zim" >nul 2>&1
if not errorlevel 1 (
    echo [FOUND] A Wikipedia ZIM file already exists.
    dir /b "data\wikipedia\*.zim"
    pause & exit /b 0
)
echo Opening Kiwix library in your browser...
echo INSTRUCTIONS:
echo   1. Search "Wikipedia"
echo   2. Choose the "all" edition WITHOUT images (nopic)
echo   3. Download, then move the .zim file into:
echo      %~dp0data\wikipedia\
echo   4. Restart JARVIS - it auto-detects the file
start https://library.kiwix.org/#lang=eng^&q=wikipedia
pause
