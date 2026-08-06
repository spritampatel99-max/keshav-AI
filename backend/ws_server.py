"""Keshav WebSocket Server — FastAPI + WS on localhost:8765"""
import asyncio, json, logging, threading, time
logger = logging.getLogger("Keshav.WSServer")
_clients=set(); _loop=None; _core_ref=None

def broadcast(event: dict):
    if not _clients or not _loop: return
    msg = json.dumps(event, default=str)
    asyncio.run_coroutine_threadsafe(_broadcast_async(msg), _loop)

async def _broadcast_async(msg: str):
    dead=set()
    for ws in list(_clients):
        try: await ws.send_text(msg)
        except: dead.add(ws)
    _clients.difference_update(dead)

def _wire_event_bus():
    try:
        from backend.event_bus import subscribe
        subscribe(broadcast)
        logger.info("EventBus wired to WebSocket")
    except Exception as ex: logger.warning(f"EventBus wire: {ex}")

def _make_app(core):
    global _core_ref; _core_ref = core
    try:
        from fastapi import FastAPI, WebSocket, WebSocketDisconnect
        from fastapi.middleware.cors import CORSMiddleware
    except ImportError:
        logger.error("fastapi not installed — pip install fastapi uvicorn")
        return None
    app = FastAPI(title="Keshav Backend", version="1.0.0")
    app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_credentials=True,
                       allow_methods=["*"], allow_headers=["*"])

    @app.get("/status")
    async def status():
        from intelligence.ollama_client import is_available, list_models
        s = core.get_status() if core else {}
        return {"jarvis":"running","ollama":is_available(),"models":list_models(),
                "user":s.get("user","sir"),"uptime":s.get("uptime",0),"commands":s.get("commands",0)}

    @app.get("/events")
    async def events(n: int = 50):
        from backend.event_bus import recent
        return recent(n)

    @app.post("/command")
    async def command(body: dict):
        text = body.get("text","").strip()
        if not text: return {"error":"empty"}
        if not core: return {"error":"core not ready"}
        loop = asyncio.get_event_loop()
        reply = await loop.run_in_executor(None, core.process, text)
        return {"reply": reply}

    @app.websocket("/ws")
    async def ws_endpoint(ws: WebSocket):
        await ws.accept(); _clients.add(ws)
        logger.info(f"WS client connected ({len(_clients)} total)")
        from backend.event_bus import recent
        try: await ws.send_text(json.dumps({"type":"init","history":recent(30)}))
        except: pass
        try:
            while True:
                raw = await ws.receive_text(); data = json.loads(raw)
                if data.get("type") == "command" and core:
                    text = data.get("text","").strip()
                    if text:
                        loop = asyncio.get_event_loop()
                        reply = await loop.run_in_executor(None, core.process, text)
                        await ws.send_text(json.dumps({"type":"jarvis_reply","text":reply,"ts":time.time()}))
        except WebSocketDisconnect:
            _clients.discard(ws); logger.info(f"WS client disconnected ({len(_clients)} total)")
        except Exception as ex:
            _clients.discard(ws); logger.warning(f"WS error: {ex}")
    return app

def start(core, host="127.0.0.1", port=8765):
    global _loop
    def _run():
        global _loop
        try: import uvicorn
        except ImportError:
            logger.warning("uvicorn not installed — pip install fastapi uvicorn"); return
        app = _make_app(core)
        if not app: return
        _wire_event_bus()
        config = uvicorn.Config(app, host=host, port=port, log_level="warning", loop="asyncio")
        server = uvicorn.Server(config)
        _loop = asyncio.new_event_loop(); asyncio.set_event_loop(_loop)
        logger.info(f"WebSocket server: ws://{host}:{port}/ws")
        _loop.run_until_complete(server.serve())
    t = threading.Thread(target=_run, daemon=True, name="Keshav-WSServer")
    t.start(); return t
