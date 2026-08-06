"""
KESHAV Universal App Control Agent
Tier A: Deep, specific control for common apps (browser, media, office, explorer)
Tier B: Generic control for ANY open app — window focus + keystroke/text injection
"""
import os, re, time, subprocess, logging, webbrowser
logger = logging.getLogger("KESHAV.AppControl")

try:    import pyautogui; pyautogui.FAILSAFE = False; _PYAUTO = True
except: _PYAUTO = False
try:    import pygetwindow as gw; _PYGW = True
except: _PYGW = False


class AppControlAgent:
    def __init__(self, system_agent=None, browser_agent=None):
        self.system  = system_agent
        self.browser = browser_agent

    # ── Window management (works on ANY app) ──────────────────────────────────
    def focus_window(self, app_name: str) -> bool:
        if not _PYGW: return False
        try:
            wins = gw.getWindowsWithTitle(app_name)
            if not wins:
                all_wins = gw.getAllTitles()
                match = next((w for w in all_wins if app_name.lower() in w.lower()), None)
                if match: wins = gw.getWindowsWithTitle(match)
            if wins:
                w = wins[0]
                if w.isMinimized: w.restore()
                w.activate()
                time.sleep(0.3)
                return True
        except Exception as ex:
            logger.warning(f"focus_window: {ex}")
        return False

    def switch_to(self, app_name: str) -> str:
        if self.focus_window(app_name):
            return f"Switched to {app_name}, sir."
        return f"Could not find an open window for {app_name}, sir."

    def minimize_all(self) -> str:
        try:
            subprocess.run(["powershell","-command",
                "(New-Object -ComObject shell.application).minimizeall()"],
                capture_output=True, timeout=5)
            return "All windows minimized, sir."
        except Exception as ex: return f"Minimize error: {ex}"

    def close_window(self, app_name: str) -> str:
        if not _PYGW: return "Window management not available, sir."
        try:
            wins = gw.getWindowsWithTitle(app_name)
            if wins:
                wins[0].close(); return f"Closed {app_name} window, sir."
            return f"No window found for {app_name}, sir."
        except Exception as ex: return f"Close window error: {ex}"

    # ── Generic Tier B — type text / send keys to whatever's focused ─────────
    def type_text(self, text: str) -> str:
        if not _PYAUTO: return "Text input needs pyautogui — pip install pyautogui, sir."
        try:
            time.sleep(0.3)
            pyautogui.write(text, interval=0.02)
            return f"Typed: {text[:60]}, sir."
        except Exception as ex: return f"Type error: {ex}"

    def press_key(self, key: str) -> str:
        if not _PYAUTO: return "Key press needs pyautogui, sir."
        key_map = {
            "enter":"enter","escape":"esc","tab":"tab","backspace":"backspace",
            "save":["ctrl","s"], "copy":["ctrl","c"], "paste":["ctrl","v"],
            "cut":["ctrl","x"], "undo":["ctrl","z"], "redo":["ctrl","y"],
            "select all":["ctrl","a"], "new tab":["ctrl","t"], "close tab":["ctrl","w"],
            "find":["ctrl","f"], "new":["ctrl","n"], "print":["ctrl","p"],
            "refresh":"f5", "fullscreen":"f11",
        }
        k = key_map.get(key.lower(), key.lower())
        try:
            if isinstance(k, list): pyautogui.hotkey(*k)
            else: pyautogui.press(k)
            return f"Pressed {key}, sir."
        except Exception as ex: return f"Key press error: {ex}"

    # ── Tier A: Browser (Chrome/Edge/Firefox) ──────────────────────────────────
    def browser_navigate(self, url_or_query: str) -> str:
        q = url_or_query.strip()
        if not q.startswith("http"):
            if "." in q and " " not in q: q = f"https://{q}"
            else:
                webbrowser.open(f"https://www.google.com/search?q={q.replace(' ','+')}")
                return f"Searching for {q} in your browser, sir."
        webbrowser.open(q)
        return f"Opening {q}, sir."

    def browser_new_tab(self) -> str:
        if self.focus_window("chrome") or self.focus_window("edge"):
            self.press_key("new tab")
            return "New tab opened, sir."
        return "Could not find an open browser, sir."

    # ── Tier A: Media apps (Spotify/VLC) ───────────────────────────────────────
    def spotify_search_play(self, song: str) -> str:
        if self.focus_window("spotify"):
            self.press_key("find")   # ctrl+F / ctrl+L opens search in Spotify
            time.sleep(0.4)
            self.type_text(song)
            time.sleep(0.6)
            self.press_key("enter")
            return f"Searching and playing {song} on Spotify, sir."
        subprocess.Popen("start spotify", shell=True)
        return f"Opening Spotify to play {song}, sir."

    def vlc_open_file(self, filepath: str) -> str:
        try:
            subprocess.Popen(["vlc", filepath])
            return f"Opening {os.path.basename(filepath)} in VLC, sir."
        except Exception:
            os.startfile(filepath)
            return f"Opening {os.path.basename(filepath)} with default player, sir."

    # ── Tier A: Office apps ─────────────────────────────────────────────────────
    def office_new_document(self, app: str) -> str:
        cmds = {"word":"start winword /n","excel":"start excel /n","powerpoint":"start powerpnt /n"}
        cmd = cmds.get(app.lower())
        if cmd:
            subprocess.Popen(cmd, shell=True)
            return f"Creating a new {app.title()} document, sir."
        return f"Unknown office app: {app}, sir."

    def notepad_write(self, text: str) -> str:
        subprocess.Popen("notepad", shell=True)
        time.sleep(1.2)
        self.type_text(text)
        return f"Opened Notepad and typed your text, sir."

    # ── Tier A: File Explorer ───────────────────────────────────────────────────
    def explorer_open_folder(self, path: str) -> str:
        path = os.path.expanduser(path)
        if os.path.exists(path):
            subprocess.Popen(f'explorer "{path}"')
            return f"Opened folder: {path}, sir."
        return f"Folder not found: {path}, sir."

    def explorer_search(self, query: str) -> str:
        subprocess.Popen(f"start search-ms:query={query}&crumb=location:~", shell=True)
        return f"Searching Windows Explorer for {query}, sir."

    # ── Generic dispatch: "open [app] and [do something]" ────────────────────
    def open_and_command(self, app_name: str, command_text: str) -> str:
        """
        Generic Tier A/B dispatcher.
        e.g. open_and_command("notepad", "write hello world")
             open_and_command("chrome", "go to youtube.com")
             open_and_command("spotify", "play tum hi ho")
        """
        app_l = app_name.lower()
        cmd_l = command_text.lower()

        # Tier A routes
        if app_l in ("chrome","edge","firefox","browser"):
            if any(w in cmd_l for w in ["go to","open","navigate"]):
                target = re.sub(r"go to|open|navigate|please","",cmd_l).strip()
                return self.browser_navigate(target)
            return self.switch_to(app_l)

        if app_l == "spotify":
            song = re.sub(r"play|search|please","",cmd_l).strip()
            return self.spotify_search_play(song or command_text)

        if app_l == "notepad":
            text = re.sub(r"write|type|please","",cmd_l,count=1).strip()
            return self.notepad_write(text or command_text)

        if app_l in ("word","excel","powerpoint"):
            return self.office_new_document(app_l)

        if app_l in ("explorer","file explorer","files"):
            if "search" in cmd_l:
                return self.explorer_search(command_text.replace("search","").strip())
            return self.explorer_open_folder(command_text.strip() or os.path.expanduser("~"))

        # Tier B fallback — generic: open app, then type/press whatever's asked
        subprocess.Popen(f"start {app_name}", shell=True)
        time.sleep(1.5)
        if any(w in cmd_l for w in ["write","type"]):
            text = re.sub(r"write|type|please","",cmd_l,count=1).strip()
            return self.type_text(text) and f"Opened {app_name} and typed your text, sir."
        return f"Opened {app_name}, sir. I can type text or press keys inside it if you tell me what to do."

    def get_status(self) -> dict:
        return {"pyautogui": _PYAUTO, "pygetwindow": _PYGW}


_instance = None
def get_app_control_agent(system_agent=None, browser_agent=None) -> AppControlAgent:
    global _instance
    if _instance is None:
        _instance = AppControlAgent(system_agent=system_agent, browser_agent=browser_agent)
    return _instance
