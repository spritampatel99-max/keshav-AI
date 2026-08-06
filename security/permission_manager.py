"""Keshav Permission Manager — 3-tier permission system"""
import logging
logger = logging.getLogger("Keshav.Permission")

LEVEL1 = {
    "open_app","close_app","volume","brightness","screenshot","find_file",
    "greeting","farewell","time","joke","fact","help","sysinfo","battery",
    "weather","news","translate","note","recall","briefing","reminder",
    "whatsapp","email","play","search","audit","workspace","media","research",
    "wifi","bluetooth","darkmode",
}
LEVEL2 = {"install","sleep_timer","lock","sleep_pc"}
LEVEL3 = {"shutdown","restart"}

class PermissionManager:
    def __init__(self, speak_fn=None):
        self.speak = speak_fn or print
        self._pending = None

    def check(self, intent: str) -> dict:
        if intent in LEVEL1: return {"level":1,"proceed":True,"message":None}
        if intent in LEVEL2: return {"level":2,"proceed":True,"message":f"Proceeding with {intent}. Say cancel to abort."}
        if intent in LEVEL3: return {"level":3,"proceed":False,"message":f"This will {intent} your PC. Say confirm to proceed."}
        return {"level":1,"proceed":True,"message":None}

    def set_pending(self, intent): self._pending = intent
    def get_pending(self): return self._pending
    def clear_pending(self): self._pending = None
