"""
KESHAV OS v1.0 — Master Core (All Fixes Applied)
✅ Speaks every response via guaranteed TTS queue
✅ Memory persisted to SQLite — survives restarts
✅ Last 10 turns injected into Ollama for conversation context
✅ Internet-aware — real weather/news when online
✅ Full device control — WiFi, Bluetooth, dark mode, clipboard
✅ Math solver, unit converter, Wikipedia, DuckDuckGo
✅ Reminders persisted to SQLite
✅ Battery warning auto-spoken at 20%
✅ Daily greeting on startup
"""
import os,sys,json,time,logging,threading,datetime,random,re,subprocess,webbrowser

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path: sys.path.insert(0,ROOT)

logger = logging.getLogger("KESHAV.Core")

from speech.speech_engine   import speak, speak_bg, listen, calibrate, self_test as tts_self_test, get_status as speech_status
from speech.wake_word        import WakeWordEngine
from memory.memory_store     import get_memory
from agents.device_agent     import DeviceAgent
from agents.browser_agent    import BrowserAgent
from agents.file_agent       import get_file_agent
from agents.system_agent     import get_system_agent
from agents.app_control_agent import get_app_control_agent
from intelligence.screen_reader import read_screen_summary, find_text_on_screen, is_available as ocr_available
from intelligence.market_data   import parse_and_answer as market_answer
from security.permission_manager import PermissionManager
from intelligence.offline_wiki import get_summary as offline_wiki_summary, is_ready as wiki_ready
from intelligence.web_fetch  import (is_online, get_weather, get_weather_full,
                                      get_news_spoken, get_wikipedia, get_ddg_answer,
                                      solve_math, convert_units,
                                      get_clipboard, set_clipboard,
                                      get_public_ip, get_local_ip)

# ── Internet cache ─────────────────────────────────────────────────────────────
_net      = False
_net_ts   = 0

def net() -> bool:
    global _net, _net_ts
    if time.time()-_net_ts > 60:
        _net = is_online(); _net_ts = time.time()
    return _net

class JarvisCore:
    def __init__(self):
        self.memory   = get_memory()
        self.device   = DeviceAgent(memory=self.memory)
        self.browser  = BrowserAgent()
        self.files    = get_file_agent(memory=self.memory)
        self.system   = get_system_agent()
        self.app_ctrl = get_app_control_agent(system_agent=self.system, browser_agent=self.browser)
        self.perms    = PermissionManager(speak_fn=speak)
        self.hud      = None
        self.wake     = None
        self.running  = False
        self.awake    = False
        self.ai       = None
        self.session  = datetime.datetime.now()
        self.cmds     = 0
        self.errors   = 0
        logger.info("="*55)
        logger.info("  KESHAV OS v1.0 — All fixes applied")
        logger.info(f"  Root: {ROOT}")
        logger.info("="*55)
        threading.Thread(target=self._load_ai, daemon=True, name="KESHAV-AI").start()
        threading.Thread(target=self._battery_monitor, daemon=True, name="KESHAV-Battery").start()
        threading.Thread(target=self._reminder_monitor, daemon=True, name="KESHAV-Reminders").start()

    def _load_ai(self):
        try:
            from intelligence.local_ai import answer
            self.ai = answer
            logger.info("Local AI loaded")
        except Exception as ex:
            logger.warning(f"Local AI: {ex}")

    # ── Battery monitor ────────────────────────────────────────────────────────
    def _battery_monitor(self):
        warned = False
        while True:
            time.sleep(120)
            try:
                import psutil
                b = psutil.sensors_battery()
                if b and not b.power_plugged:
                    if b.percent <= 20 and not warned:
                        msg = f"Warning, {self.memory.user_name}: battery at {b.percent:.0f}%. Please connect charger."
                        speak_bg(msg)
                        if self.hud: self.hud.push_chat("KESHAV", msg)
                        warned = True
                    elif b.percent > 25:
                        warned = False
            except: pass

    # ── Reminder monitor ───────────────────────────────────────────────────────
    def _reminder_monitor(self):
        while True:
            time.sleep(15)
            try:
                due = self.memory.reminders_pending()
                for r in due:
                    msg = f"Reminder, {self.memory.user_name}: {r['text']}"
                    speak(msg)
                    if self.hud: self.hud.push_chat("KESHAV", msg)
            except: pass

    # ── Initialize ────────────────────────────────────────────────────────────
    def initialize(self):
        # ✅ TTS self-test — logs clearly if speech is broken, instead of silent failure
        test_result = tts_self_test()
        logger.info(f"TTS self-test result: {test_result}")

        self.wake = WakeWordEngine(
            listen_fn = lambda timeout=4,phrase=5: listen(timeout=timeout,phrase=phrase),
            on_wake   = self._on_wake,
            on_sleep  = self._on_sleep,
        )
        self._start_tray()
        self._register_hotkey()

        # Check internet and announce
        def _net_check():
            time.sleep(2)
            if net():
                logger.info("Internet: connected")
                speak_bg(f"Internet connected. Real-time data available.")
            else:
                logger.info("Internet: offline")
                speak_bg("Running in offline mode. Local AI and knowledge base active.")
        threading.Thread(target=_net_check, daemon=True).start()

        # Calibrate mic
        threading.Thread(target=lambda: (time.sleep(3), calibrate(1.5)),
                          daemon=True, name="KESHAV-Cal").start()
        logger.info("KESHAV initialized")

    def show_hud_now(self):
        from hud.hud import KeshavHUD
        self.hud = KeshavHUD(core=self)
        self.hud.run_forever()

    def _show_hud(self):
        if self.hud is None:
            def _b():
                from hud.hud import KeshavHUD
                self.hud = KeshavHUD(core=self)
                self.hud.run_forever()
            threading.Thread(target=_b, daemon=False, name="KESHAV-HUD").start()
            time.sleep(0.8)
        else: self.hud.show()
        return "Interface online, sir."

    def _hide_hud(self):
        if self.hud:
            try: self.hud.hide()
            except: pass
        return "Interface hidden. Still running in background, sir."

    def toggle_hud(self):
        if self.hud and self.hud.visible: self._hide_hud()
        else: self._show_hud()

    def _register_hotkey(self):
        def _hk():
            try:
                import keyboard
                keyboard.add_hotkey("ctrl+shift+j", self.toggle_hud)
                logger.info("Hotkey: Ctrl+Shift+J = toggle HUD")
                keyboard.wait()
            except ImportError: logger.info("pip install keyboard for Ctrl+Shift+J hotkey")
            except Exception as ex: logger.warning(f"Hotkey: {ex}")
        threading.Thread(target=_hk, daemon=True, name="KESHAV-Hotkey").start()

    # ── Wake / Sleep ──────────────────────────────────────────────────────────
    def _on_wake(self):
        self.awake = True
        self.memory.inc_wake()
        h    = datetime.datetime.now().hour
        name = self.memory.user_name
        g    = "Good morning" if h<12 else ("Good afternoon" if h<17 else ("Good evening" if h<21 else "Hello"))
        reply= f"{g}, {name}. KESHAV online and ready."
        speak(reply)
        if self.hud:
            self.hud.push_chat("KESHAV", reply)
            self.hud.set_status("ONLINE","#00ff88")

    def _on_sleep(self):
        self.awake = False
        reply = "Standing by. Clap twice or say Hey KESHAV to wake me."
        speak(reply)
        if self.hud:
            self.hud.push_chat("KESHAV", reply)
            self.hud.set_status("STANDBY","#00ff88")

    def startup_greeting(self):
        time.sleep(1.5)
        h    = datetime.datetime.now().hour
        name = self.memory.user_name
        s    = self.memory.summarize()
        g    = "Good morning" if h<12 else ("Good afternoon" if h<17 else "Good evening")

        parts = [f"{g}, {name}. KESHAV OS is online."]
        try:
            import psutil
            b = psutil.sensors_battery()
            if b: parts.append(f"Battery at {b.percent:.0f}%, {'charging' if b.power_plugged else 'on battery'}.")
        except: pass
        if s["reminders"] > 0:
            parts.append(f"You have {s['reminders']} pending reminder{'s' if s['reminders']!=1 else ''}.")
        parts.append("Say Hey KESHAV or clap twice to activate. I'm listening.")
        speak(" ".join(parts))

    # ── Background loop ───────────────────────────────────────────────────────
    def run_background(self):
        self.running = True
        self.wake.start()
        logger.info("Background voice running")
        while self.running:
            cmd = self.wake.get_command(timeout=0.2)
            if cmd:
                try:
                    reply = self.process(cmd)
                    if reply and reply != "__SLEEP__":
                        # ✅ Always speak reply
                        speak_bg(reply)
                        if self.hud: self.hud.push_chat("KESHAV", reply)
                except Exception as ex:
                    self.errors += 1
                    logger.error(f"Command error: {ex}")
                    speak_bg("I encountered an error. Please try again, sir.")
            else: time.sleep(0.05)

    def run(self): self.run_background()

    # ══════════════════════════════════════════════════════════════════════════
    # PROCESS COMMAND
    # ══════════════════════════════════════════════════════════════════════════
    def process(self, cmd:str) -> str:
        if not cmd or not cmd.strip(): return ""
        cmd  = cmd.strip()
        self.cmds += 1
        t0   = time.time()
        logger.info(f"[{self.cmds}] '{cmd}'")

        # Save user turn to memory
        self.memory.chat_add("user", cmd)

        # Pending confirmation
        if self.perms.get_pending():
            cl = cmd.lower()
            if any(w in cl for w in ["confirm","yes","yeah","do it","proceed","ok","sure"]):
                intent = self.perms.get_pending()
                self.perms.clear_pending()
                reply  = self._confirm_exec(intent)
            else:
                self.perms.clear_pending()
                reply = "Action cancelled, sir."
        else:
            reply = self._route(cmd)

        # Save KESHAV reply to memory (✅ always stored)
        if reply and reply != "__SLEEP__":
            self.memory.chat_add("jarvis", reply)
        self.memory.audit(cmd, self._intent(cmd.lower()), "core",
                          result=(reply or "")[:60], ms=int((time.time()-t0)*1000))
        return reply

    # ══════════════════════════════════════════════════════════════════════════
    # SMART ROUTER
    # ══════════════════════════════════════════════════════════════════════════
    def _route(self, raw:str) -> str:
        q    = raw.lower().strip()
        N    = self.memory.user_name
        online = net()

        # ── Sleep ─────────────────────────────────────────────────────────────
        if any(w in q for w in ["goodbye keshav","sleep keshav","go to sleep","that will be all","keshav sleep"]):
            self._on_sleep(); return "__SLEEP__"

        # ── UI ────────────────────────────────────────────────────────────────
        if any(w in q for w in ["show interface","show hud","open hud","open interface","show keshav"]):
            return self._show_hud()
        if any(w in q for w in ["hide interface","hide hud","close hud","minimize interface"]):
            return self._hide_hud()

        # ── Math ──────────────────────────────────────────────────────────────
        if any(w in q for w in ["calculate","what is","compute","solve","how much is","how many is"]):
            math_res = solve_math(q)
            if math_res: return math_res

        # ── Unit conversion ───────────────────────────────────────────────────
        if " to " in q and any(w in q for w in ["convert","km","miles","kg","pounds","celsius","fahrenheit","liters","gallons","gb","mb"]):
            conv = convert_units(q)
            if conv: return conv

        # ── Clipboard ─────────────────────────────────────────────────────────
        if any(w in q for w in ["what did i copy","what's in clipboard","show clipboard","clipboard content"]):
            return get_clipboard() or "Could not read clipboard, sir."
        if q.startswith("copy ") or "copy this" in q:
            text = q.replace("copy this","").replace("copy","").strip()
            if text: return set_clipboard(text)

        # ── Network info ──────────────────────────────────────────────────────
        if any(w in q for w in ["my ip","ip address","what's my ip"]):
            if online: return get_public_ip() or get_local_ip()
            return get_local_ip()
        if any(w in q for w in ["wifi status","wifi info","network info","am i connected"]):
            return self.device.wifi_status()
        if any(w in q for w in ["internet","are you online","connection status"]):
            if online: return f"Yes {N}, internet is connected. All real-time features active."
            return f"No internet detected, {N}. Running on local AI and knowledge base."

        # ── Time / Date ───────────────────────────────────────────────────────
        if any(w in q for w in ["what time","current time","tell me the time"]):
            return f"It is {datetime.datetime.now().strftime('%I:%M %p')}, {N}."
        if any(w in q for w in ["what date","today's date","what day","what is today"]):
            return f"Today is {datetime.datetime.now().strftime('%A, %B %d, %Y')}, {N}."

        # ── Weather (real data if online) ─────────────────────────────────────
        if any(w in q for w in ["weather","temperature","forecast"]):
            city = q
            for w in ["weather","temperature","forecast","what's the","what is the","in","of","for"]:
                city = city.replace(w,"").strip()
            if online:
                w = get_weather_full(city) or get_weather(city)
                if w: return w
            self.browser.weather(raw)
            return f"Opened weather in browser, {N}." if not online else "Could not fetch weather, sir."

        # ── News (real data + spoken) ──────────────────────────────────────────
        if any(w in q for w in ["news","headlines","current events","latest news"]):
            if online:
                spoken = get_news_spoken(5)
                if spoken:
                    webbrowser.open("https://news.google.com")
                    return spoken
            webbrowser.open("https://news.google.com")
            return "Google News opened in browser, sir." if not online else "Could not fetch news, sir."

        # ══════════════════════════════════════════════════════════════════════
        # DEVICE — always local, never browser
        # ══════════════════════════════════════════════════════════════════════
        if any(w in q for w in ["system info","cpu","ram usage","memory usage","disk space","pc status","performance"]):
            return self.device.sysinfo()
        if "battery" in q: return self.device.battery()
        if any(w in q for w in ["screenshot","screen capture","take a screenshot"]):
            return self.device.screenshot()
        if any(w in q for w in ["volume","sound","mute","unmute","louder","quieter"]):
            return self.device.volume(raw)
        if "brightness" in q: return self.device.brightness(raw)
        if any(w in q for w in ["dark mode","night mode"]): return self.device.dark_mode(True)
        if any(w in q for w in ["light mode","day mode"]): return self.device.dark_mode(False)
        if any(w in q for w in ["wifi on","enable wifi","turn on wifi","wifi enable"]): return self.device.wifi("on")
        if any(w in q for w in ["wifi off","disable wifi","turn off wifi","wifi disable"]): return self.device.wifi("off")
        if any(w in q for w in ["bluetooth on","enable bluetooth"]): return self.device.bluetooth("on")
        if any(w in q for w in ["bluetooth off","disable bluetooth"]): return self.device.bluetooth("off")
        if any(w in q for w in ["battery saver","save battery","power saver"]): return self.device.power_mode("saver")
        if any(w in q for w in ["performance mode","high performance","gaming mode"]): return self.device.power_mode("performance")
        if any(w in q for w in ["balanced mode","normal power","default power"]): return self.device.power_mode("balance")
        if any(w in q for w in ["pause music","next song","previous song","skip track","resume music","play music"]):
            return self.device.media(raw)
        if any(w in q for w in ["what apps are running","list running apps","show running apps","running applications"]):
            return self.device.list_running_apps()

        # ══════════════════════════════════════════════════════════════════════
        # FILE / STORAGE — local music, documents, category-aware search
        # ══════════════════════════════════════════════════════════════════════
        if "play " in q and " from " in q and "youtube" not in q:
            # e.g. "play tum hi ho from soft songs" — local file with category
            # FIX: only split on "from" — "in" was too ambiguous (song titles
            # like "stuck in the middle" would misparse as a category split)
            m = re.search(r"play\s+(.+?)\s+from\s+(.+)$", q)
            if m:
                song, category = m.group(1).strip(), m.group(2).strip()
                return self.files.play_local(song, category_hint=category)

        if q.startswith("play ") and "youtube" not in q and "spotify" not in q:
            song = q.replace("play","",1).strip()
            local_result = self.files.play_local(song)
            if "could not find" not in local_result.lower():
                return local_result
            # fall through to YouTube if not found locally

        if any(w in q for w in ["find file","search file","locate file","where is my file"]):
            m = re.search(r"\bfrom\s+(.+)$", q)
            category = m.group(1).strip() if m else ""
            query = re.sub(r"find file|search file|locate file|where is my file","",q)
            query = re.sub(r"\bfrom\s+.+$","",query).strip()
            return self.files.open_file(query, category_hint=category)

        if any(w in q for w in ["what's in my","show me files in","list files in"]):
            m = re.search(r"(?:in|inside)\s+(.+)$", q)
            if m: return self.files.list_category(m.group(1).strip())

        if any(w in q for w in ["storage info","disk space","how much storage"]):
            return self.files.storage_info()

        if any(w in q for w in ["reindex","rescan my files","update file index"]):
            return self.files.reindex()

        # ══════════════════════════════════════════════════════════════════════
        # SYSTEM INVENTORY — full device understanding
        # ══════════════════════════════════════════════════════════════════════
        if any(w in q for w in ["system overview","what's on my system","system report","tell me about my system"]):
            return self.system.full_report()

        if any(w in q for w in ["what's using my ram","resource hogs","top resource","what's using my cpu"]):
            return self.system.top_resource_hogs()

        if any(w in q for w in ["wasting storage","large apps","storage wasters","unused apps"]):
            return self.system.storage_wasters()

        if any(w in q for w in ["startup apps","what starts with windows","launch at startup"]):
            return self.system.startup_report()

        if any(w in q for w in ["force close","kill process","force quit"]):
            target = re.sub(r"force close|kill process|force quit","",q).strip()
            return self.system.kill_app(target)

        if any(w in q for w in ["is installed","do i have"]) and "app" not in q[:3]:
            target = re.sub(r"is installed|do i have|check if","",q).strip()
            found = self.system.is_installed(target)
            return f"Yes, {target} is installed, sir." if found else f"I don't see {target} installed, sir."

        # ══════════════════════════════════════════════════════════════════════
        # UNIVERSAL APP CONTROL — "open X and do Y"
        # ══════════════════════════════════════════════════════════════════════
        if any(w in q for w in ["switch to","bring up","focus"]) and not any(w in q for w in ["interface","hud"]):
            target = re.sub(r"switch to|bring up|focus on|focus","",q).strip()
            return self.app_ctrl.switch_to(target)

        if any(w in q for w in ["minimize all","minimize everything"]):
            return self.app_ctrl.minimize_all()

        m = re.match(r"open\s+(\w+)\s+and\s+(.+)$", q)
        if m:
            app_name, command_text = m.group(1), m.group(2)
            return self.app_ctrl.open_and_command(app_name, command_text)

        if q.startswith("type "):
            return self.app_ctrl.type_text(raw[5:].strip())

        if q.startswith("press "):
            return self.app_ctrl.press_key(q.replace("press","",1).strip())

        # ══════════════════════════════════════════════════════════════════════
        # SCREEN READING (OCR)
        # ══════════════════════════════════════════════════════════════════════
        if any(w in q for w in ["read my screen","what does this say","read the screen","what's on screen"]):
            if ocr_available(): return read_screen_summary()
            return "Screen reading needs Tesseract OCR installed, sir. Run pip install pytesseract and install the Tesseract binary."

        if any(w in q for w in ["is there","do you see","find text on screen"]) and "screen" in q:
            m = re.search(r"(?:is there|do you see)\s+(.+?)(?:\s+on\s+screen|\s+here)?$", q)
            if m and ocr_available(): return find_text_on_screen(m.group(1).strip())

        # ══════════════════════════════════════════════════════════════════════
        # REAL-TIME MARKET DATA
        # ══════════════════════════════════════════════════════════════════════
        if any(w in q for w in ["stock price","share price","bitcoin","crypto","exchange rate"]) or \
           (re.search(r"convert.*to\s+(usd|inr|eur|gbp)", q) is not None):
            if online:
                market = market_answer(raw)
                if market: return market
        if any(w in q for w in ["find file","search file","locate file","where is my file"]):
            return self.device.find_file(raw)
        if any(x in q for x in ["open ","launch ","start "]) and not any(x in q for x in ["interface","hud","browser"]):
            return self.device.open_app(raw)
        if any(x in q for x in ["close ","quit ","kill "]):
            return self.device.close_app(raw)
        if any(w in q for w in ["lock screen","lock my computer","lock laptop","lock pc"]):
            return self.device.lock()
        if any(w in q for w in ["sleep timer","shutdown in","turn off in","power off in"]):
            return self.device.sleep_timer(raw)
        if any(w in q for w in ["sleep pc","put computer to sleep","hibernate"]):
            return self.device.sleep_pc()
        if any(w in q for w in ["shutdown","shut down","power off","turn off computer"]) and "in " not in q:
            chk = self.perms.check("shutdown")
            if not chk["proceed"]:
                self.perms.set_pending("shutdown")
                return chk["message"]
            return self.device.shutdown()
        if any(w in q for w in ["restart","reboot"]):
            chk = self.perms.check("restart")
            if not chk["proceed"]:
                self.perms.set_pending("restart")
                return chk["message"]
            return self.device.restart()
        if "install " in q: return self.device.install(raw, on_done=lambda m:(speak_bg(m),(self.hud.push_chat("KESHAV",m) if self.hud else None)))
        if "workspace" in q: return self.device.workspace(raw, self.memory.shortcuts_all())

        # ══════════════════════════════════════════════════════════════════════
        # IDENTITY / MEMORY
        # ══════════════════════════════════════════════════════════════════════
        if any(w in q for w in ["hello","hi keshav","hey keshav","good morning","good evening","how are you"]):
            h = datetime.datetime.now().hour
            g = "Good morning" if h<12 else ("Good afternoon" if h<17 else "Good evening")
            return f"{g}, {N}. All systems nominal. How may I assist?"

        if any(w in q for w in ["who are you","what are you","your name","introduce yourself"]):
            return "I am Keshav, sir. Your personal AI assistant, running fully on your machine — I understand your system, your files, and your voice."

        if "my name is" in q or "call me " in q:
            name = q.replace("my name is","").replace("call me","").strip().title()
            if name: self.memory.set_name(name); return f"Understood. I will call you {name} from now on, sir."
            return "What should I call you, sir?"

        if any(w in q for w in ["what is my name","who am i","do you know my name"]):
            return f"You are {N}, sir."

        if any(w in q for w in ["thank","thanks","great job","well done","good job"]):
            return random.choice(["Always a pleasure, sir.","Happy to help.","At your service, sir.","Of course, sir."])

        # ── Past conversations ──────────────────────────────────────────────
        if any(w in q for w in ["what did i ask","what did i say","what was my last question","recall our conversation"]):
            turns = self.memory.chat_recent(6)
            if not turns: return "No conversation history yet, sir."
            lines = ["Recent conversation:"]
            for t in turns:
                who = "You" if t["role"]=="user" else "KESHAV"
                lines.append(f"  {who}: {t['text'][:80]}")
            return "\n".join(lines)

        if any(w in q for w in ["what do you remember","memory summary","what do you know about me"]):
            s = self.memory.summarize()
            return (f"Memory summary, {N}: "
                    f"{s['chat_history']} conversation turns, "
                    f"{s['semantic']} facts about you, "
                    f"{s['episodic']} episodes, "
                    f"{s['reminders']} pending reminders, "
                    f"{s['shortcuts']} custom shortcuts stored.")

        if any(w in q for w in ["forget everything","clear memory","reset memory","wipe memory"]):
            self.memory.w_clear()
            return f"Working memory cleared, {N}. SQLite memories preserved. Say wipe all memories to clear everything."

        if any(w in q for w in ["take a note","remember this","note that","remember that"]):
            note = raw
            for w in ["take a note","remember this","note that","remember that","remember"]:
                note = note.lower().replace(w,"").strip()
            self.memory.epi_add(f"User note: {note}", importance=0.7)
            return f"Noted: '{note}', {N}."

        # ── Reminders ──────────────────────────────────────────────────────
        if any(w in q for w in ["remind me","set reminder","set alarm","alert me"]):
            mm = re.search(r"in\s+(\d+)\s*minute",q)
            hm = re.search(r"in\s+(\d+)\s*hour",q)
            tm = re.search(r"to\s+(.+)$",q)
            txt  = tm.group(1).strip() if tm else "your reminder"
            mins = (int(mm.group(1)) if mm else 0)+(int(hm.group(1))*60 if hm else 0)
            if mins==0: mins=5
            fire_at = time.time() + mins*60
            self.memory.reminder_add(txt, fire_at)
            return f"Reminder set for {mins} minute{'s' if mins!=1 else ''}: '{txt}', {N}."

        if any(w in q for w in ["show reminders","list reminders","upcoming reminders","my reminders"]):
            upcoming = self.memory.reminders_upcoming()
            if not upcoming: return f"No pending reminders, {N}."
            lines = ["Pending reminders:"]
            for r in upcoming:
                t = datetime.datetime.fromtimestamp(r["fire_at"])
                lines.append(f"  • {r['text']} — at {t.strftime('%I:%M %p')}")
            return "\n".join(lines)

        # ── Custom shortcuts ────────────────────────────────────────────────
        if "save workspace" in q or "create shortcut" in q:
            m = re.search(r"(?:called|named|as)\s+(.+?)(?:\s+with\s+(.+))?$",q)
            if m:
                name = m.group(1).strip()
                apps_txt = m.group(2) or ""
                apps = [a.strip() for a in re.split(r",|and",apps_txt) if a.strip()]
                if apps:
                    self.memory.shortcut_add(name, apps)
                    return f"Workspace '{name}' saved with: {', '.join(apps)}, {N}."
            return "Tell me the name and apps. Example: save workspace called coding with code and chrome."

        # ── Briefing ───────────────────────────────────────────────────────
        if any(w in q for w in ["brief me","morning briefing","daily briefing","status report","daily report"]):
            return self._briefing()

        # ── Web tasks ──────────────────────────────────────────────────────
        if any(w in q for w in ["play ","youtube ","put on "]):
            return self.browser.play(raw)
        if "translate" in q: return self.browser.translate(raw)
        if "whatsapp" in q:  return self.browser.whatsapp(raw)
        if any(w in q for w in ["email","compose email","send email","open gmail"]): return self.browser.email(raw)
        if any(w in q for w in ["navigate to","directions to","open maps"]): return self.browser.navigate(raw)
        if any(w in q for w in ["search for","search on google","google "]):
            if online: return self.browser.search(raw)
            return f"No internet connection, {N}. I cannot search the web right now."

        # ── Help ───────────────────────────────────────────────────────────
        if any(w in q for w in ["help","what can you do","commands","capabilities"]):
            return self._help()

        # ── Fun ────────────────────────────────────────────────────────────
        if any(w in q for w in ["joke","make me laugh","tell me something funny"]):
            return random.choice([
                "Why do programmers prefer dark mode? Because light attracts bugs, sir.",
                "I would tell you a UDP joke, but you might not get it.",
                "Why do Java developers wear glasses? Because they don't C sharp.",
                "Why was the computer cold? It left its Windows open.",
                "A SQL query walks into a bar and asks two tables: Can I join you?",
                "I tried to come up with a joke about AI, but my neural network had a bias.",
                "Why did the developer go broke? He used up all his cache.",
            ])

        if any(w in q for w in ["fact","tell me something interesting","did you know","random fact"]):
            return "Interesting fact: " + random.choice([
                "Honey never spoils. 3000-year-old honey found in Egyptian tombs was still edible.",
                "Sharks are older than trees by millions of years.",
                "The first computer bug was a real moth found in a Harvard computer in 1947.",
                "Octopuses have three hearts, two stop beating when they swim.",
                "A day on Venus is longer than a year on Venus.",
                "Bananas are berries but strawberries are not.",
                "The human brain generates about 23 watts of power when awake.",
            ])

        # ══════════════════════════════════════════════════════════════════════
        # AI ANSWER — context-aware (last 10 turns injected)
        # ══════════════════════════════════════════════════════════════════════

        # Try Wikipedia — offline ZIM first (zero internet needed),
        # online API and DuckDuckGo as fallback
        if any(w in q for w in ["who is","what is","who was","what was","tell me about","explain"]):
            topic = raw
            for w in ["who is","what is","who was","what was","tell me about","explain","please"]:
                topic = topic.lower().replace(w,"").strip()

            if len(topic) > 2:
                # ✅ Offline Wikipedia first — works with zero internet
                if wiki_ready():
                    offline_answer = offline_wiki_summary(topic)
                    if offline_answer:
                        return f"{offline_answer}, {N}."

                # Fallback to online Wikipedia API
                if online:
                    wiki = get_wikipedia(topic)
                    if wiki: return f"{wiki}, {N}."

            ddg = get_ddg_answer(raw)
            if ddg: return f"{ddg}, {N}."

        # Try Ollama with conversation context
        if self.ai:
            try:
                # ✅ Inject last 10 turns as context
                context = self.memory.chat_context_for_ollama(n=10)
                tokens  = []
                def _tok(t): tokens.append(t)

                reply = self.ai(raw, user_name=N, companion="core",
                                on_token=_tok, context=context)
                if reply: return reply
            except Exception as ex:
                logger.warning(f"AI: {ex}")

        # Online web search fallback
        if online:
            try:
                snippet = self.browser._snippet(raw)
                if snippet: return f"Here is what I found: {snippet}, {N}."
                webbrowser.open(f"https://www.google.com/search?q={raw.replace(' ','+')}")
                return f"Opened web search for '{raw}', {N}."
            except: pass

        return (f"I'm not sure about that, {N}. "
                f"{'Try asking differently or enable internet for web search.' if not online else 'Please try rephrasing.'}")

    # ── Helpers ───────────────────────────────────────────────────────────────
    def _confirm_exec(self, intent):
        if intent=="shutdown": return self.device.shutdown()
        if intent=="restart":  return self.device.restart()
        return f"Executed {intent}, sir."

    def _intent(self, q):
        if "battery" in q:    return "battery"
        if "screenshot" in q: return "screenshot"
        if "volume" in q:     return "volume"
        if "open " in q:      return "open_app"
        if "search" in q:     return "search"
        if "wifi" in q:       return "wifi"
        if "weather" in q:    return "weather"
        return "general"

    def _briefing(self):
        now  = datetime.datetime.now()
        N    = self.memory.user_name
        g    = "Good morning" if now.hour<12 else ("Good afternoon" if now.hour<17 else "Good evening")
        out  = [f"{g}, {N}. Daily briefing for {now.strftime('%A, %B %d, %Y')} at {now.strftime('%I:%M %p')}."]
        try:
            import psutil
            b = psutil.sensors_battery()
            if b: out.append(f"Battery: {b.percent:.0f}%, {'charging' if b.power_plugged else 'on battery'}.")
            out.append(f"CPU: {psutil.cpu_percent(interval=.5):.0f}%. RAM: {psutil.virtual_memory().percent:.0f}%.")
        except: pass
        out.append(f"Internet: {'connected' if net() else 'offline'}.")
        s = self.memory.summarize()
        out.append(f"Memory: {s['chat_history']} conversation turns stored.")
        if s["reminders"]: out.append(f"{s['reminders']} pending reminder{'s' if s['reminders']!=1 else ''}.")
        if online:
            w = get_weather()
            if w: out.append(w)
        out.append("All systems operational. Standing by, sir.")
        return " ".join(out)

    def _help(self):
        return ("KESHAV OS v1.0 — Commands: "
                "System: volume up/down/mute, brightness up/down/max/night, system info, battery, screenshot. "
                "Power: shutdown, restart, sleep PC, lock screen, battery saver, performance mode. "
                "Connectivity: wifi on/off, bluetooth on/off, what's my IP. "
                "Display: dark mode, light mode. "
                "Apps: open/close/launch any app. "
                "Files: find file name, install package. "
                "Web: weather, news, search for, translate, YouTube, WhatsApp. "
                "Math: calculate, convert 5 km to miles. "
                "Memory: my name is, remind me in X minutes to, what do you remember. "
                "Interface: show interface, hide interface, Ctrl Shift J. "
                "Say Hey KESHAV or clap twice to activate me anytime.")

    # ── System tray ───────────────────────────────────────────────────────────
    def _start_tray(self):
        def _tray():
            try:
                import pystray; from PIL import Image, ImageDraw
                img  = Image.new("RGB",(64,64),(0,0,0))
                draw = ImageDraw.Draw(img)
                draw.ellipse([4,4,60,60],   outline=(0,212,255),width=3)
                draw.ellipse([14,14,50,50], outline=(0,80,120), width=2)
                draw.ellipse([26,26,38,38], fill=(0,212,255))
                menu = pystray.Menu(
                    pystray.MenuItem("Show KESHAV",     lambda i,it:self._show_hud()),
                    pystray.MenuItem("Hide KESHAV",     lambda i,it:self._hide_hud()),
                    pystray.MenuItem("Activate Voice",  lambda i,it:self.wake.activate() if self.wake else None),
                    pystray.Menu.SEPARATOR,
                    pystray.MenuItem("Quit KESHAV",     lambda i,it:(i.stop(),os._exit(0))),
                )
                pystray.Icon("KESHAV",img,"J.A.R.V.I.S. — Running",menu).run()
            except Exception as ex: logger.warning(f"Tray: {ex}")
        threading.Thread(target=_tray,daemon=True,name="KESHAV-Tray").start()

    def shutdown_jarvis(self):
        self.running=False
        if self.wake: self.wake.stop()
        logger.info("KESHAV offline.")

    def get_status(self):
        s = self.memory.summarize()
        return {
            "running":self.running,"awake":self.awake,
            "uptime":int((datetime.datetime.now()-self.session).total_seconds()//60),
            "commands":self.cmds,"errors":self.errors,
            "user":self.memory.user_name,"wakes":self.memory.wake_count,
            "memory":s,"online":net(),
        }
