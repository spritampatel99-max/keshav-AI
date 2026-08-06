"""Keshav Event Bus — structured events for chat log + agent graph"""
import json, time, threading, logging
from collections import deque
logger = logging.getLogger("Keshav.EventBus")
_subs=[]; _history=deque(maxlen=300); _lock=threading.Lock()

class E:
    WAKE="wake"; SLEEP="sleep"; USER_INPUT="user_input"; KESHAV_REPLY="jarvis_reply"
    AI_TOKEN="ai_token"; AI_DONE="ai_done"; DISPATCH="dispatch"
    TOOL_START="tool_start"; TOOL_DONE="tool_done"; NET_STATUS="net_status"; STATUS="status"

def emit(event_type:str, **data):
    event = {"type":event_type,"ts":round(time.time(),3),**data}
    with _lock:
        _history.append(event); subs=list(_subs)
    for fn in subs:
        try: fn(event)
        except Exception as ex: logger.warning(f"Bus subscriber: {ex}")

def subscribe(fn):
    with _lock:
        if fn not in _subs: _subs.append(fn)

def unsubscribe(fn):
    with _lock:
        try: _subs.remove(fn)
        except ValueError: pass

def recent(n=50) -> list: return list(_history)[-n:]
def recent_json(n=50) -> str: return json.dumps(recent(n), default=str)
