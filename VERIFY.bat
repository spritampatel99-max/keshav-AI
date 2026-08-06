@echo off
title JARVIS OS - Verify
color 0B
cd /d "%~dp0"
echo.
echo  ================================================
echo    JARVIS OS v1.0  --  Pre-flight Check
echo  ================================================
echo.
for %%F in (main.py jarvis_core.py speech\speech_engine.py speech\wake_word.py memory\memory_store.py agents\device_agent.py agents\browser_agent.py security\permission_manager.py hud\hud.py hud\side_widget.py intelligence\local_ai.py intelligence\ollama_client.py intelligence\web_fetch.py intelligence\offline_wiki.py backend\ws_server.py backend\event_bus.py) do (
    if exist "%%F" ( echo [OK]   %%F ) else ( echo [FAIL] %%F MISSING )
)
echo.
python -c "import pyttsx3" 2>nul && echo [OK] pyttsx3 || echo [FAIL] pyttsx3
python -c "import sounddevice" 2>nul && echo [OK] sounddevice || echo [FAIL] sounddevice
python -c "import fastapi" 2>nul && echo [OK] fastapi || echo [WARN] fastapi
python -c "import libzim" 2>nul && echo [OK] libzim || echo [WARN] libzim not installed (offline wikipedia disabled)
echo.
curl -s http://localhost:11434/api/tags >nul 2>&1
if errorlevel 1 ( echo [WARN] Ollama not running ) else ( echo [OK] Ollama running )
echo.
dir /b "data\wikipedia\*.zim" >nul 2>&1
if errorlevel 1 ( echo [INFO] No offline Wikipedia file yet - run DOWNLOAD_WIKIPEDIA.bat ) else ( echo [OK] Offline Wikipedia file found )
echo.
python -c "
import sys,os; sys.path.insert(0,os.getcwd())
tests=[('speech.speech_engine','speak'),('speech.wake_word','WakeWordEngine'),
       ('memory.memory_store','MemoryStore'),('agents.device_agent','DeviceAgent'),
       ('agents.browser_agent','BrowserAgent'),('hud.hud','JarvisHUD'),
       ('hud.side_widget','SideWidget'),('intelligence.offline_wiki','get_summary'),
       ('intelligence.local_ai','answer'),('jarvis_core','JarvisCore')]
ok=fail=0
for mod,cls in tests:
    try: m=__import__(mod,fromlist=[cls]); getattr(m,cls); print(f'[OK]   {mod}'); ok+=1
    except Exception as e: print(f'[FAIL] {mod}: {e}'); fail+=1
print(f'\n  {ok} passed, {fail} failed')
"
echo.
pause
