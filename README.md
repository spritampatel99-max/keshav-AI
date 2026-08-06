# J.A.R.V.I.S. OS v1.0 — Complete Build

All fixes + offline Wikipedia already integrated.

## Quick Start
```
1. SETUP.bat            install all packages
2. START_VISIBLE.bat    first run (see console)
3. Say "Hey JARVIS" or clap twice
4. START.bat            daily silent background use
```

## Optional: Full Offline Wikipedia (~55GB)
```
1. pip install libzim
2. DOWNLOAD_WIKIPEDIA.bat
3. Move .zim file into data/wikipedia/
4. Restart JARVIS
```

## Files
- `jarvis_core.py` — main brain, all fixes + Wikipedia already wired in
- `speech/` — voice engine (sounddevice, no PyAudio) + wake word (voice+clap)
- `agents/` — device control + browser
- `memory/` — persistent SQLite chat history
- `hud/` — Iron Man interface + always-on-top side widget
- `intelligence/` — Ollama, local AI, offline Wikipedia, web fetch
- `backend/` — WebSocket server for React frontend
- `security/` — permission manager

## Stop / Start
- `START.bat` — silent background
- `START_VISIBLE.bat` — debug with console
- `STOP_JARVIS.bat` — stop background process
- `VERIFY.bat` — check everything works
