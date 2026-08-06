@echo off
cd /d "%~dp0"
echo Starting JARVIS OS silently...
echo.
echo After 3 seconds:
echo   - Side widget appears on RIGHT EDGE of screen
echo   - System tray icon appears bottom-right
echo   - HUD opens automatically
echo   - Say "Hey JARVIS" or clap twice to activate voice
echo.
echo To stop JARVIS: run STOP_JARVIS.bat or right-click tray icon.
echo.
:: Use VBS launcher — truly windowless, survives terminal close
if exist "%~dp0LAUNCH.vbs" (
    wscript "%~dp0LAUNCH.vbs"
    echo JARVIS launched silently via VBS.
) else (
    :: Fallback: use pythonw.exe directly
    for /f "delims=" %%i in ('python -c "import sys,os;print(os.path.join(os.path.dirname(sys.executable),'pythonw.exe'))"') do set PYW=%%i
    if exist "!PYW!" (
        start "" /b "!PYW!" "%~dp0main.py"
    ) else (
        start "" python "%~dp0main.py"
    )
)
timeout /t 3 >nul
