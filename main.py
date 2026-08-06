"""
KESHAV OS v1.0 — Entry Point (All Fixes)
✅ PID file prevents duplicate instances
✅ HUD opens on startup (visible immediately)
✅ Side widget always on top with watchdog
✅ Background voice survives terminal/window close
✅ Startup greeting spoken on launch
"""
import os, sys, time, logging, threading

ROOT = os.path.dirname(os.path.abspath(__file__))
if ROOT not in sys.path: sys.path.insert(0, ROOT)

for d in ["logs","data","memory","config","backend","intelligence","hud","speech","agents","security"]:
    os.makedirs(os.path.join(ROOT,d), exist_ok=True)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(name)s] %(levelname)s: %(message)s",
    handlers=[
        logging.FileHandler(os.path.join(ROOT,"logs","jarvis.log"), encoding="utf-8"),
        logging.StreamHandler(sys.stdout),
    ]
)
logger = logging.getLogger("KESHAV")

PID_FILE = os.path.join(ROOT,"logs","jarvis.pid")

def _check_duplicate():
    """Prevent two KESHAV instances running simultaneously."""
    if os.path.exists(PID_FILE):
        try:
            old_pid = int(open(PID_FILE).read().strip())
            import psutil
            if psutil.pid_exists(old_pid):
                logger.warning(f"KESHAV already running (PID {old_pid}). Exiting.")
                print(f"\n⚠  KESHAV is already running (PID {old_pid}).")
                print("   Use STOP_KESHAV.bat to stop it first.\n")
                sys.exit(0)
        except: pass
    with open(PID_FILE,"w") as f: f.write(str(os.getpid()))

def _cleanup_pid():
    try: os.remove(PID_FILE)
    except: pass

if __name__ == "__main__":
    _check_duplicate()
    import atexit; atexit.register(_cleanup_pid)

    print("""
  ╔══════════════════════════════════════════════╗
  ║          J.A.R.V.I.S.  OS  v1.0             ║
  ║    Just A Rather Very Intelligent System     ║
  ╚══════════════════════════════════════════════╝
  All fixes applied — starting systems...
""")

    # ── 1. Core ───────────────────────────────────────────────────────────────
    from jarvis_core import JarvisCore
    jarvis = JarvisCore()
    jarvis.initialize()
    logger.info("Core initialized")

    # ── 2. WebSocket server (React frontend) ──────────────────────────────────
    try:
        from backend.ws_server import start as ws_start
        ws_start(jarvis, host="127.0.0.1", port=8765)
        logger.info("WS server: ws://127.0.0.1:8765")
    except Exception as ex:
        logger.warning(f"WS server: {ex} — pip install fastapi uvicorn")

    # ── 3. Background voice (daemon thread — runs even after HUD closes) ──────
    threading.Thread(target=jarvis.run_background, daemon=True,
                     name="KESHAV-Voice").start()

    # ── 4. Startup greeting (spoken after 1.5s) ────────────────────────────
    threading.Thread(target=jarvis.startup_greeting,
                     daemon=True, name="KESHAV-Greeting").start()

    # ── 5. Open HUD + side widget (blocks on hidden Tk root mainloop) ─────────
    # Closing HUD = withdraw() only. Process stays alive.
    # Side widget watchdog keeps it visible always.
    jarvis.show_hud_now()

    # Mainloop exited (shouldn't happen) — keep alive for background tasks
    logger.info("HUD mainloop ended — background still running")
    try:
        while True: time.sleep(1)
    except KeyboardInterrupt:
        logger.info("KESHAV stopped by Ctrl+C")
        _cleanup_pid()
        os._exit(0)
