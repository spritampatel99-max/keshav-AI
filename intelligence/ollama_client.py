"""Keshav Ollama Client — streaming, local, no API key"""
import json, logging, threading, time
logger = logging.getLogger("Keshav.Ollama")

COMPANIONS = {"core":"llama3.2","research":"llama3.1:8b","coder":"qwen2.5-coder","quick":"phi3:mini","voice":"llama3.2"}
_OLLAMA_URL = "http://localhost:11434"
_avail = None; _avail_ts = 0

def is_available() -> bool:
    global _avail, _avail_ts
    if time.time()-_avail_ts < 30: return bool(_avail)
    try:
        import urllib.request
        urllib.request.urlopen(f"{_OLLAMA_URL}/api/tags", timeout=2)
        _avail=True
    except: _avail=False
    _avail_ts=time.time(); return bool(_avail)

def list_models() -> list:
    try:
        import urllib.request
        with urllib.request.urlopen(f"{_OLLAMA_URL}/api/tags",timeout=3) as r:
            return [m["name"] for m in json.loads(r.read()).get("models",[])]
    except: return []

def best_model(companion="core") -> str:
    preferred = COMPANIONS.get(companion,"llama3.2")
    local = list_models()
    if not local: return preferred
    for m in local:
        if preferred.split(":")[0] in m: return m
    for fb in ["llama3.2","phi3","llama3","mistral"]:
        for m in local:
            if fb in m: return m
    return local[0]

def ask(question:str, companion="core", system="", context=None, on_token=None, user_name="sir") -> str:
    if not is_available(): return None
    model = best_model(companion)
    sys_p = system or (f"You are Keshav, a helpful AI assistant running fully offline. "
                        f"Answer in 2-3 sentences max unless detail needed. "
                        f"Call the user {user_name!r}. No markdown, no bullets. Speak naturally.")
    msgs = [{"role":"system","content":sys_p}]
    if context: msgs.extend(context)
    msgs.append({"role":"user","content":question})
    payload = json.dumps({"model":model,"messages":msgs,"stream":on_token is not None,
                           "options":{"temperature":0.7,"num_predict":300}}).encode()
    try:
        import urllib.request
        req = urllib.request.Request(f"{_OLLAMA_URL}/api/chat", data=payload,
                                     headers={"Content-Type":"application/json"}, method="POST")
        tokens = []
        with urllib.request.urlopen(req, timeout=60) as r:
            if on_token:
                for line in r:
                    line=line.strip()
                    if not line: continue
                    try:
                        chunk=json.loads(line)
                        tok=chunk.get("message",{}).get("content","")
                        if tok: tokens.append(tok); on_token(tok)
                        if chunk.get("done"): break
                    except: continue
                return "".join(tokens).strip()
            else:
                return json.loads(r.read()).get("message",{}).get("content","").strip()
    except Exception as ex:
        logger.error(f"Ollama ({model}): {ex}"); return None

def startup_check():
    if is_available(): logger.info(f"Ollama: running — models: {list_models()}")
    else: logger.warning("Ollama: not running — open Ollama app or run: ollama serve")

threading.Thread(target=startup_check, daemon=True).start()
