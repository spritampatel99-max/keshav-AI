"""
Keshav Device Agent v2 — Full Windows Device Control
WiFi, Bluetooth, Dark/Light mode, Clipboard, Battery saver,
Performance mode, Process list, Window management + all original commands.
"""
import os, sys, re, subprocess, platform, datetime, threading, time, webbrowser
logger = __import__("logging").getLogger("Keshav.Device")
HOME = os.path.expanduser("~")

try:    import psutil; _PSU=True
except: _PSU=False

def _ps(cmd, timeout=8):
    """Run a PowerShell command silently."""
    return subprocess.run(
        ["powershell","-WindowStyle","Hidden","-NonInteractive","-Command",cmd],
        capture_output=True, text=True, timeout=timeout)

def _nw():
    return subprocess.CREATE_NO_WINDOW if platform.system()=="Windows" else 0

APPS = {
    "chrome":"start chrome","firefox":"start firefox","edge":"start msedge",
    "notepad":"notepad","calculator":"calc","cmd":"start cmd",
    "terminal":"start cmd","powershell":"start powershell",
    "explorer":"explorer","files":"explorer","file manager":"explorer",
    "spotify":"start spotify","vlc":"start vlc","discord":"start discord",
    "telegram":"start telegram","paint":"mspaint","word":"start winword",
    "excel":"start excel","powerpoint":"start powerpnt",
    "vs code":"code","vscode":"code","visual studio code":"code",
    "settings":"start ms-settings:","task manager":"taskmgr",
    "control panel":"control","camera":"start microsoft.windows.camera:",
    "photos":"start ms-photos:","store":"start ms-windows-store:",
    "snipping tool":"snippingtool","teams":"start msteams","zoom":"start zoom",
    "whatsapp":"start whatsapp:","clock":"start ms-clock:",
    "sticky notes":"start ms-penworkspace:","maps":"start bingmaps:",
    "photos":"start ms-photos:","groove music":"start mswindowsmusic:",
    "3d viewer":"start com.microsoft.3dviewer:","paint 3d":"start ms-paint:",
}
WEB_APPS = {
    "youtube":"https://youtube.com","gmail":"https://mail.google.com",
    "maps":"https://maps.google.com","netflix":"https://netflix.com",
    "github":"https://github.com","instagram":"https://instagram.com",
    "twitter":"https://twitter.com","chatgpt":"https://chat.openai.com",
    "google":"https://google.com","stackoverflow":"https://stackoverflow.com",
    "reddit":"https://reddit.com","linkedin":"https://linkedin.com",
    "amazon":"https://amazon.com","ebay":"https://ebay.com",
    "wikipedia":"https://wikipedia.org","notion":"https://notion.so",
}

class DeviceAgent:
    def __init__(self, memory=None):
        self.memory = memory

    # ── Apps ──────────────────────────────────────────────────────────────────
    def open_app(self, text):
        q = text.lower()
        for app,url in WEB_APPS.items():
            if app in q: webbrowser.open(url); return f"Opening {app.title()}, sir."
        for app,cmd in APPS.items():
            if app in q:
                try: subprocess.Popen(cmd,shell=True); return f"Opening {app.title()}, sir."
                except Exception as e: return f"Could not open {app}: {e}"
        name = q
        for w in ["open","launch","start","run"]: name=name.replace(w,"").strip()
        if name:
            try: subprocess.Popen(f"start {name}",shell=True); return f"Attempting to open {name}, sir."
            except: pass
        return "Which application should I open, sir?"

    def close_app(self, text):
        procs = {
            "chrome":"chrome","firefox":"firefox","edge":"msedge",
            "spotify":"spotify","discord":"discord","vlc":"vlc",
            "notepad":"notepad","word":"winword","excel":"excel",
            "powerpoint":"powerpnt","telegram":"telegram","teams":"teams",
            "zoom":"zoom","obs":"obs64","steam":"steam",
        }
        q = text.lower()
        for app,proc in procs.items():
            if app in q:
                subprocess.Popen(f"taskkill /f /im {proc}.exe",shell=True)
                return f"Closing {app.title()}, sir."
        return "Which application should I close, sir?"

    def list_running_apps(self):
        if not _PSU: return "Install psutil for app list."
        try:
            apps = sorted(set(p.name().replace(".exe","") for p in psutil.process_iter(["name"])
                               if p.info["name"] and p.info["name"].endswith(".exe")
                               and p.info["name"].lower() not in [
                                   "system","svchost","csrss","wininit","services",
                                   "lsass","smss","winlogon","fontdrvhost","dwm"]))
            top = apps[:15]
            return f"Running applications: {', '.join(top)}. Total: {len(apps)} processes."
        except Exception as e: return f"Process list error: {e}"

    # ── Volume ────────────────────────────────────────────────────────────────
    def volume(self, text):
        WS = "(New-Object -com wscript.shell)"
        q  = text.lower()
        try:
            if "unmute" in q:
                _ps(f"{WS}.SendKeys([char]173)"); return "Audio unmuted, sir."
            if "mute" in q:
                _ps(f"{WS}.SendKeys([char]173)"); return "Audio muted, sir."
            if any(w in q for w in ["max","maximum","full","100"]):
                for _ in range(20): _ps(f"{WS}.SendKeys([char]175)")
                return "Volume at maximum, sir."
            if any(w in q for w in ["min","minimum","silent","0"]):
                for _ in range(20): _ps(f"{WS}.SendKeys([char]174)")
                return "Volume at minimum, sir."
            if any(w in q for w in ["up","increase","louder","raise"]):
                n = int(re.search(r"(\d+)",q).group(1))//2 if re.search(r"(\d+)",q) else 4
                for _ in range(min(n,20)): _ps(f"{WS}.SendKeys([char]175)")
                return "Volume increased, sir."
            if any(w in q for w in ["down","decrease","quieter","lower"]):
                n = int(re.search(r"(\d+)",q).group(1))//2 if re.search(r"(\d+)",q) else 4
                for _ in range(min(n,20)): _ps(f"{WS}.SendKeys([char]174)")
                return "Volume decreased, sir."
        except Exception as e: return f"Volume error: {e}"
        return "Say volume up, down, mute, or maximum, sir."

    # ── Brightness ────────────────────────────────────────────────────────────
    def brightness(self, text):
        q = text.lower()
        b = "(Get-WmiObject -Namespace root/WMI -Class WmiMonitorBrightnessMethods).WmiSetBrightness(1,"
        c = "(Get-WmiObject -Namespace root/WMI -Class WmiMonitorBrightness).CurrentBrightness"
        try:
            if any(w in q for w in ["max","100","full","bright"]) and "brighter" not in q:
                _ps(f"{b}100)"); return "Brightness at maximum, sir."
            if any(w in q for w in ["min","night","dark","dim","0","low"]) and "down" not in q and "lower" not in q:
                _ps(f"{b}10)"); return "Night mode activated, sir."
            if any(w in q for w in ["up","increase","brighter","higher","raise"]):
                _ps(f"$c={c};{b}[math]::Min(100,$c+20))")
                return "Brightness increased, sir."
            if any(w in q for w in ["down","decrease","lower","reduce"]):
                _ps(f"$c={c};{b}[math]::Max(5,$c-20))")
                return "Brightness decreased, sir."
            # Set specific value
            m = re.search(r"(\d+)\s*%?",q)
            if m:
                val = max(5,min(100,int(m.group(1))))
                _ps(f"{b}{val})"); return f"Brightness set to {val}%, sir."
        except Exception as e: return f"Brightness error: {e}"
        return "Say brightness up, down, maximum, or night mode, sir."

    # ── Screenshot ────────────────────────────────────────────────────────────
    def screenshot(self):
        ts   = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        path = os.path.join(HOME,"Desktop",f"Keshav_{ts}.png")
        ps   = (
            "Add-Type -AssemblyName System.Windows.Forms,System.Drawing;"
            "$s=[System.Windows.Forms.Screen]::PrimaryScreen.Bounds;"
            "$b=New-Object System.Drawing.Bitmap($s.Width,$s.Height);"
            "$g=[System.Drawing.Graphics]::FromImage($b);"
            "$g.CopyFromScreen([System.Drawing.Point]::Empty,[System.Drawing.Point]::Empty,$s.Size);"
            f'$b.Save("{path}")'
        )
        try:
            subprocess.run(["powershell","-WindowStyle","Hidden","-Command",ps],
                           creationflags=_nw(),capture_output=True,timeout=10)
            if os.path.exists(path): return f"Screenshot saved to Desktop: Keshav_{ts}.png, sir."
        except Exception as e: return f"Screenshot error: {e}"
        return "Screenshot taken, sir."

    # ── System info ───────────────────────────────────────────────────────────
    def sysinfo(self):
        if not _PSU: return f"Running {platform.system()} {platform.release()}. Install psutil for details."
        try:
            cpu   = psutil.cpu_percent(interval=1)
            mem   = psutil.virtual_memory()
            disk  = psutil.disk_usage("/")
            freq  = psutil.cpu_freq()
            cores = psutil.cpu_count(logical=False)
            b     = psutil.sensors_battery()
            bat   = f"\n  Battery  : {b.percent:.0f}% ({'charging' if b.power_plugged else 'discharging'})" if b else ""
            freq_s= f" at {freq.current:.0f}MHz" if freq else ""
            return (f"System Status:\n"
                    f"  CPU      : {cpu:.0f}% ({cores} cores{freq_s})\n"
                    f"  RAM      : {mem.used//(1024**2)}MB / {mem.total//(1024**2)}MB ({mem.percent:.0f}%)\n"
                    f"  Disk     : {disk.used//(1024**3)}GB / {disk.total//(1024**3)}GB ({disk.percent:.0f}%)\n"
                    f"  OS       : {platform.system()} {platform.release()}{bat}")
        except Exception as e: return f"System info error: {e}"

    def battery(self):
        if not _PSU: return "Install psutil for battery info."
        try:
            b = psutil.sensors_battery()
            if not b: return "No battery detected. Running on AC power, sir."
            s = "charging" if b.power_plugged else "discharging"
            t = ""
            if b.secsleft and 0 < b.secsleft < 86400*7:
                h,m = divmod(int(b.secsleft/60),60)
                t = f", about {h}h {m}m remaining" if h else f", about {m} minutes remaining"
            return f"Battery at {b.percent:.0f}%{t}, {s}, sir."
        except Exception as e: return f"Battery error: {e}"

    # ── WiFi ──────────────────────────────────────────────────────────────────
    def wifi(self, text):
        q = text.lower()
        try:
            if any(w in q for w in ["on","enable","connect","turn on"]):
                r = _ps("Enable-NetAdapter -Name 'Wi-Fi' -Confirm:$false")
                return "WiFi enabled, sir." if r.returncode==0 else "Could not enable WiFi. Check adapter name."
            if any(w in q for w in ["off","disable","disconnect","turn off"]):
                r = _ps("Disable-NetAdapter -Name 'Wi-Fi' -Confirm:$false")
                return "WiFi disabled, sir." if r.returncode==0 else "Could not disable WiFi."
            # Status
            r = _ps("(Get-NetAdapter -Name 'Wi-Fi').Status")
            status = r.stdout.strip()
            ssid   = _ps("(Get-NetConnectionProfile).Name").stdout.strip()
            return f"WiFi is {status}. Connected to: {ssid or 'nothing'}." if status else "WiFi status unknown."
        except Exception as e: return f"WiFi error: {e}"

    def wifi_status(self):
        try:
            r    = _ps("netsh wlan show interfaces")
            text = r.stdout
            ssid = re.search(r"SSID\s+:\s+(.+)",text)
            sig  = re.search(r"Signal\s+:\s+(\d+)%",text)
            if ssid: return f"Connected to {ssid.group(1).strip()}, signal {sig.group(1) if sig else 'unknown'}%."
            return "Not connected to any WiFi network."
        except: return "Could not get WiFi status."

    # ── Bluetooth ─────────────────────────────────────────────────────────────
    def bluetooth(self, text):
        q = text.lower()
        try:
            if any(w in q for w in ["on","enable","turn on"]):
                r = _ps("(Get-PnpDevice -Class Bluetooth | Where-Object Status -eq 'Error' | Enable-PnpDevice -Confirm:$false)")
                return "Bluetooth enabled, sir."
            if any(w in q for w in ["off","disable","turn off"]):
                _ps("Get-PnpDevice -Class Bluetooth | Disable-PnpDevice -Confirm:$false")
                return "Bluetooth disabled, sir."
            r = _ps("(Get-PnpDevice -Class Bluetooth).Status")
            return f"Bluetooth status: {r.stdout.strip() or 'unknown'}."
        except Exception as e: return f"Bluetooth error: {e}"

    # ── Dark / Light mode ─────────────────────────────────────────────────────
    def dark_mode(self, enable=True):
        val = 0 if enable else 1
        try:
            _ps(f'Set-ItemProperty -Path HKCU:\\SOFTWARE\\Microsoft\\Windows\\CurrentVersion\\Themes\\Personalize -Name AppsUseLightTheme -Value {val}')
            _ps(f'Set-ItemProperty -Path HKCU:\\SOFTWARE\\Microsoft\\Windows\\CurrentVersion\\Themes\\Personalize -Name SystemUsesLightTheme -Value {val}')
            return f"{'Dark' if enable else 'Light'} mode activated, sir."
        except Exception as e: return f"Theme error: {e}"

    # ── Battery saver / Performance mode ──────────────────────────────────────
    def power_mode(self, text):
        q = text.lower()
        try:
            if any(w in q for w in ["saver","save","battery","low"]):
                _ps('powercfg /setactive a1841308-3541-4fab-bc81-f71556f20b4a')
                return "Battery saver mode activated, sir."
            if any(w in q for w in ["performance","high","boost","gaming"]):
                _ps('powercfg /setactive 8c5e7fda-e8bf-4a96-9a85-a6e23a8c635c')
                return "High performance mode activated, sir."
            if any(w in q for w in ["balance","normal","default"]):
                _ps('powercfg /setactive 381b4222-f694-41f0-9685-ff5bb260df2e')
                return "Balanced power mode activated, sir."
        except Exception as e: return f"Power mode error: {e}"
        return "Say battery saver, high performance, or balanced mode, sir."

    # ── Media control ─────────────────────────────────────────────────────────
    def media(self, text):
        WS = "(New-Object -com wscript.shell)"
        q  = text.lower()
        if any(w in q for w in ["pause","stop music"]): _ps(f"{WS}.SendKeys([char]179)"); return "Music paused, sir."
        if any(w in q for w in ["play","resume"]):       _ps(f"{WS}.SendKeys([char]179)"); return "Music resumed, sir."
        if any(w in q for w in ["next","skip"]):         _ps(f"{WS}.SendKeys([char]176)"); return "Next track, sir."
        if any(w in q for w in ["previous","back"]):     _ps(f"{WS}.SendKeys([char]177)"); return "Previous track, sir."
        return "Try pause, play, next song, or previous song, sir."

    # ── File operations ───────────────────────────────────────────────────────
    def find_file(self, text):
        q = text.lower()
        for w in ["find file","search file","locate file","find my","where is","find","search for","locate"]:
            q = q.replace(w,"").strip()
        if not q: return "What file should I search for, sir?"
        try:
            found = []
            for d in [os.path.join(HOME,x) for x in ["Desktop","Documents","Downloads","Pictures","Music","Videos","OneDrive"]]:
                if os.path.exists(d):
                    for f in os.listdir(d):
                        if q.lower() in f.lower(): found.append(os.path.join(d,f))
            if found: os.startfile(found[0]); return f"Found {len(found)} file(s) for '{q}'. Opening first: {os.path.basename(found[0])}, sir."
            subprocess.Popen(f"start search-ms:query={q}&crumb=location:~",shell=True)
            return f"No exact match. Windows Search opened for '{q}', sir."
        except Exception as e: return f"File search error: {e}"

    # ── Clipboard ─────────────────────────────────────────────────────────────
    def clipboard_get(self):
        try:
            r = _ps("Get-Clipboard")
            txt = r.stdout.strip()
            return f"Your clipboard contains: {txt[:200]}." if txt else "Clipboard is empty, sir."
        except: return "Could not access clipboard, sir."

    def clipboard_set(self, text):
        try:
            t = text.replace("'","")
            _ps(f"Set-Clipboard -Value '{t}'")
            return f"Copied to clipboard: {text[:80]}, sir."
        except: return "Could not set clipboard, sir."

    # ── Lock / Power ──────────────────────────────────────────────────────────
    def lock(self):  subprocess.run(["rundll32.exe","user32.dll,LockWorkStation"]); return "Screen locked, sir."
    def shutdown(self): subprocess.run(["shutdown","/s","/t","10"]); return "Shutting down in 10 seconds. Goodbye, sir."
    def restart(self):  subprocess.run(["shutdown","/r","/t","10"]); return "Restarting in 10 seconds, sir."
    def cancel_shutdown(self): subprocess.run(["shutdown","/a"],capture_output=True); return "Shutdown cancelled, sir."
    def sleep_pc(self):
        try: subprocess.run(["rundll32.exe","powrprof.dll,SetSuspendState","0","1","0"]); return "PC going to sleep, sir."
        except: subprocess.run(["shutdown","/h"]); return "Hibernating, sir."

    def sleep_timer(self, text):
        mm = re.search(r"(\d+)\s*minute",text.lower())
        hm = re.search(r"(\d+)\s*hour",text.lower())
        mins = (int(mm.group(1)) if mm else 0)+(int(hm.group(1))*60 if hm else 0)
        if mins==0: mins=30
        subprocess.run(["shutdown","/s","/t",str(mins*60)],capture_output=True)
        return f"Sleep timer set. PC will shut down in {mins} minute{'s' if mins!=1 else ''}, sir."

    # ── Network info ──────────────────────────────────────────────────────────
    def network_info(self):
        try:
            import socket
            hostname = socket.gethostname()
            local_ip = socket.gethostbyname(hostname)
            r_ssid   = _ps("(Get-NetConnectionProfile).Name")
            ssid     = r_ssid.stdout.strip() or "unknown"
            return f"Hostname: {hostname}. Local IP: {local_ip}. Network: {ssid}."
        except Exception as e: return f"Network info error: {e}"

    # ── Install ───────────────────────────────────────────────────────────────
    def install(self, text, on_done=None):
        pkg = text.lower().replace("install","").replace("please","").strip()
        if not pkg: return "What should I install, sir?"
        def _run():
            r = subprocess.run([sys.executable,"-m","pip","install",pkg],capture_output=True,text=True)
            msg = f"{pkg} installed successfully, sir." if r.returncode==0 else f"Could not install {pkg}. Try winget instead."
            if on_done: on_done(msg)
        threading.Thread(target=_run,daemon=True).start()
        return f"Installing {pkg} in the background, sir."

    # ── Workspace ─────────────────────────────────────────────────────────────
    def workspace(self, text, shortcuts=None):
        q = text.lower()
        # Custom shortcuts from memory
        if shortcuts:
            for name, apps in shortcuts.items():
                if name.lower() in q:
                    opened = []
                    for app in apps: subprocess.Popen(f"start {app}",shell=True); opened.append(app)
                    return f"Custom workspace '{name}' opened: {', '.join(opened)}, sir."
        if any(x in q for x in ["coding","code","dev"]):
            subprocess.Popen("code",shell=True); subprocess.Popen("start cmd",shell=True)
            return "Coding workspace ready. VS Code and terminal opened, sir."
        if "study" in q:
            webbrowser.open("https://google.com"); subprocess.Popen("notepad",shell=True)
            return "Study workspace ready, sir."
        if "design" in q:
            webbrowser.open("https://figma.com"); subprocess.Popen("mspaint",shell=True)
            return "Design workspace ready, sir."
        return self.open_app(text)

    # ── Notification test ─────────────────────────────────────────────────────
    def notify(self, title, message):
        try:
            ps = (f'[Windows.UI.Notifications.ToastNotificationManager,Windows.UI.Notifications,ContentType=WindowsRuntime]|Out-Null;'
                  f'$t=[Windows.Data.Xml.Dom.XmlDocument,Windows.Data.Xml.Dom,ContentType=WindowsRuntime]::new();'
                  f'$t.LoadXml("<toast><visual><binding template=\'ToastGeneric\'><text>{title}</text><text>{message}</text></binding></visual></toast>");'
                  f'[Windows.UI.Notifications.ToastNotificationManager]::CreateToastNotifier("Keshav").Show([Windows.UI.Notifications.ToastNotification]::new($t))')
            _ps(ps)
            return f"Notification sent: {title}."
        except: return "Could not send notification."
