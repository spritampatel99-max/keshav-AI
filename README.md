# J.A.R.V.I.S. OS v1.0 — Complete Build

A voice-first personal AI assistant for Windows: wake word (**"Hey JARVIS"**) or a clap wakes it, commands control the device and browser, conversation is remembered in a persistent SQLite memory, and an Iron Man-style HUD runs on top. All fixes plus an optional fully-offline Wikipedia are already integrated.

> Part of a family of JARVIS builds — see also the modular desktop [jarvis-ai](https://github.com/spritampatel99-max/jarvis-ai) and the Android [JARVIS-AI-MOBILE](https://github.com/spritampatel99-max/JARVIS-AI-MOBILE).

| JARVIS build | Platform | Stack | Pick this one for |
|---|---|---|---|
| **keshav-AI (this repo)** | Windows desktop | Python · SQLite · HUD | Wake-word/clap activation, offline Wikipedia, Iron-Man HUD |
| [jarvis-ai](https://github.com/spritampatel99-max/jarvis-ai) | Windows desktop | Python · Ollama + cloud fallback | Planner/executor agents, desktop automation |
| [JARVIS-AI-MOBILE](https://github.com/spritampatel99-max/JARVIS-AI-MOBILE) | Android 11+ | Kotlin · Jetpack Compose | On-phone assistant, routines, screen tools |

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

## Requirements

- Windows
- Python dependencies installed by `SETUP.bat` (see `requirements.txt`)
- Optional: [Ollama](https://ollama.com) for local AI, `libzim` + a Wikipedia `.zim` dump for fully-offline knowledge

## License

Released under the [MIT License](LICENSE).
