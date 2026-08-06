@echo off
echo Stopping JARVIS OS...
:: Kill by PID file first
set PID_FILE=%~dp0logs\jarvis.pid
if exist "%PID_FILE%" (
    set /p PID=<"%PID_FILE%"
    taskkill /PID %PID% /F >nul 2>&1
    del "%PID_FILE%" >nul 2>&1
    echo JARVIS stopped (PID %PID%).
) else (
    :: Fallback: kill all pythonw processes running main.py
    wmic process where "CommandLine like '%%main.py%%'" delete >nul 2>&1
    taskkill /f /im pythonw.exe >nul 2>&1
    echo JARVIS stopped.
)
echo Done.
timeout /t 2 >nul
