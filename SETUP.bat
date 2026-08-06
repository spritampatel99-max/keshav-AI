@echo off
title JARVIS OS v1.0 - Setup
color 0B
cd /d "%~dp0"
echo.
echo  ================================================
echo    J.A.R.V.I.S.  OS  v1.0  -  Setup
echo  ================================================
echo.
python --version >nul 2>&1
if errorlevel 1 ( echo [ERROR] Python not found. Install from python.org & pause & exit /b 1 )
echo [OK] Python found

echo.
echo [1/7] Upgrading pip...
python -m pip install --upgrade pip --quiet

echo [2/7] Voice packages (no PyAudio needed)...
python -m pip install pyttsx3 SpeechRecognition sounddevice numpy --upgrade --quiet
echo      Done.

echo [3/7] System packages...
python -m pip install psutil pystray Pillow requests beautifulsoup4 --upgrade --quiet
echo      Done.

echo [4/7] WebSocket server...
python -m pip install fastapi uvicorn websockets --upgrade --quiet
echo      Done.

echo [5/7] Optional: hotkey + offline STT...
python -m pip install keyboard vosk --quiet
echo      Done (errors here are OK).

echo [6/7] Creating folders...
for %%D in (logs data memory config backend intelligence hud speech agents security) do (
    if not exist "%%D" mkdir "%%D"
)
echo      Done.

echo [7/7] Windows autostart...
set JARVIS_CMD=%~dp0START.bat
reg add "HKCU\SOFTWARE\Microsoft\Windows\CurrentVersion\Run" /v "JARVIS_OS" /t REG_SZ /d "\"%JARVIS_CMD%\"" /f >nul 2>&1
if errorlevel 1 ( echo      Run as Administrator to enable autostart. ) else ( echo      Autostart enabled. )

echo.
echo  ================================================
echo    Setup complete!
echo.
echo    Ollama already installed? Good.
echo    Make sure: ollama pull llama3.2
echo.
echo    LAUNCH COMMANDS:
echo    START.bat          silent (recommended)
echo    START_VISIBLE.bat  with console (debug)
echo    STOP_JARVIS.bat    stop background process
echo    VERIFY.bat         check all systems
echo  ================================================
echo.
pause
