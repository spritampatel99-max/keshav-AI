"""
KESHAV System Inventory Agent
On startup, builds full knowledge of the device:
- Every installed application (Registry + Start Menu)
- Every currently running process
- Storage used per app, flags large + rarely-used ("wasting space")
- Startup apps (what launches with Windows)
- Live resource monitor (top CPU/RAM consumers)
"""
import os, re, json, time, threading, subprocess, logging, datetime
logger = logging.getLogger("KESHAV.SystemAgent")

try:    import psutil; _PSU = True
except: _PSU = False

_HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INVENTORY_FILE = os.path.join(_HERE, "data", "system_inventory.json")
os.makedirs(os.path.dirname(INVENTORY_FILE), exist_ok=True)


class SystemAgent:
    def __init__(self):
        self.installed_apps = []      # [{name, path, size_mb, install_date}]
        self.running_apps   = []      # live, refreshed
        self.startup_apps   = []
        self._ready = threading.Event()
        threading.Thread(target=self._build_inventory, daemon=True, name="Keshav-SysInventory").start()
        threading.Thread(target=self._refresh_running_loop, daemon=True, name="Keshav-RunningApps").start()

    # ── Full inventory build (installed apps via Registry) ────────────────────
    def _build_inventory(self):
        try:
            apps = self._scan_installed_apps()
            self.installed_apps = apps
            self.startup_apps = self._scan_startup_apps()
            self._ready.set()
            try:
                with open(INVENTORY_FILE, "w", encoding="utf-8") as f:
                    json.dump({"installed": apps, "startup": self.startup_apps,
                               "scanned_at": time.time()}, f)
            except Exception as ex:
                logger.warning(f"Inventory save: {ex}")
            logger.info(f"System inventory: {len(apps)} installed apps, {len(self.startup_apps)} startup entries")
        except Exception as ex:
            logger.error(f"Inventory build failed: {ex}")
            self._ready.set()

    def _scan_installed_apps(self) -> list:
        apps = []
        try:
            import winreg
            roots = [
                (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall"),
                (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall"),
                (winreg.HKEY_CURRENT_USER,  r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall"),
            ]
            for hive, path in roots:
                try:
                    key = winreg.OpenKey(hive, path)
                    for i in range(winreg.QueryInfoKey(key)[0]):
                        try:
                            sub_name = winreg.EnumKey(key, i)
                            sub_key  = winreg.OpenKey(key, sub_name)
                            name = winreg.QueryValueEx(sub_key, "DisplayName")[0]
                            try: size_kb = winreg.QueryValueEx(sub_key, "EstimatedSize")[0]
                            except: size_kb = 0
                            try: install_loc = winreg.QueryValueEx(sub_key, "InstallLocation")[0]
                            except: install_loc = ""
                            try: install_date = winreg.QueryValueEx(sub_key, "InstallDate")[0]
                            except: install_date = ""
                            if name and not name.startswith("KB"):  # skip windows updates
                                apps.append({
                                    "name": name, "path": install_loc,
                                    "size_mb": round(size_kb/1024, 1) if size_kb else 0,
                                    "install_date": install_date,
                                })
                        except Exception:
                            continue
                except Exception:
                    continue
        except Exception as ex:
            logger.warning(f"Registry scan: {ex}")
        # De-dupe by name
        seen = set(); unique = []
        for a in apps:
            if a["name"] not in seen:
                seen.add(a["name"]); unique.append(a)
        return sorted(unique, key=lambda x: x["size_mb"], reverse=True)

    def _scan_startup_apps(self) -> list:
        try:
            import winreg
            entries = []
            for hive, path in [
                (winreg.HKEY_CURRENT_USER,  r"SOFTWARE\Microsoft\Windows\CurrentVersion\Run"),
                (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Microsoft\Windows\CurrentVersion\Run"),
            ]:
                try:
                    key = winreg.OpenKey(hive, path)
                    for i in range(winreg.QueryInfoKey(key)[1]):
                        name, value, _ = winreg.EnumValue(key, i)
                        entries.append({"name": name, "command": value})
                except Exception:
                    continue
            return entries
        except Exception as ex:
            logger.warning(f"Startup scan: {ex}")
            return []

    # ── Running apps — refreshed continuously ─────────────────────────────────
    def _refresh_running_loop(self):
        while True:
            try:
                self.running_apps = self._get_running_snapshot()
            except Exception as ex:
                logger.warning(f"Running refresh: {ex}")
            time.sleep(5)

    def _get_running_snapshot(self) -> list:
        if not _PSU: return []
        out = []
        for p in psutil.process_iter(["name", "memory_info", "cpu_percent", "exe"]):
            try:
                info = p.info
                name = info["name"]
                if not name or not name.lower().endswith(".exe"): continue
                if name.lower() in ("system","svchost.exe","csrss.exe","wininit.exe","services.exe",
                                     "lsass.exe","smss.exe","winlogon.exe","fontdrvhost.exe","dwm.exe",
                                     "registry","memcompression"): continue
                mem_mb = (info["memory_info"].rss / (1024*1024)) if info["memory_info"] else 0
                out.append({"name": name.replace(".exe",""), "mem_mb": round(mem_mb,1),
                             "cpu": info.get("cpu_percent",0) or 0})
            except Exception:
                continue
        return out

    # ── Spoken reports ─────────────────────────────────────────────────────────
    def full_report(self) -> str:
        self._ready.wait(timeout=10)
        n_installed = len(self.installed_apps)
        n_running   = len(set(a["name"] for a in self.running_apps))
        n_startup   = len(self.startup_apps)
        top_size    = sorted(self.installed_apps, key=lambda x: x["size_mb"], reverse=True)[:3]
        top_names   = ", ".join(f"{a['name']} ({a['size_mb']:.0f}MB)" for a in top_size if a["size_mb"]>0)
        return (f"System overview: {n_installed} applications installed, "
                f"{n_running} currently running, {n_startup} set to launch at startup. "
                f"Largest installed apps: {top_names or 'unavailable'}.")

    def running_report(self) -> str:
        apps = sorted(self.running_apps, key=lambda x: x["mem_mb"], reverse=True)[:8]
        if not apps: return "Could not read running applications, sir."
        names = ", ".join(f"{a['name']} ({a['mem_mb']:.0f}MB)" for a in apps)
        return f"Currently running: {names}."

    def top_resource_hogs(self) -> str:
        apps = sorted(self.running_apps, key=lambda x: x["mem_mb"], reverse=True)[:5]
        if not apps: return "Could not read resource usage, sir."
        lines = [f"  {a['name']}: {a['mem_mb']:.0f}MB RAM, {a['cpu']:.0f}% CPU" for a in apps]
        return "Top resource consumers:\n" + "\n".join(lines)

    def storage_wasters(self) -> str:
        """Flag large apps — user should judge if they're used or not."""
        self._ready.wait(timeout=10)
        large = [a for a in self.installed_apps if a["size_mb"] > 500]
        large = sorted(large, key=lambda x: x["size_mb"], reverse=True)[:10]
        if not large: return "No unusually large applications detected, sir."
        lines = [f"  {a['name']}: {a['size_mb']:.0f}MB" for a in large]
        return ("Large installed applications (review if still needed):\n" +
                "\n".join(lines))

    def startup_report(self) -> str:
        if not self.startup_apps: return "No applications currently set to launch at startup, sir."
        names = ", ".join(a["name"] for a in self.startup_apps[:10])
        return f"{len(self.startup_apps)} application(s) launch at startup: {names}."

    def is_installed(self, app_name: str) -> bool:
        q = app_name.lower()
        return any(q in a["name"].lower() for a in self.installed_apps)

    def kill_app(self, app_name: str) -> str:
        try:
            q = app_name.lower().strip()
            killed = 0
            for p in psutil.process_iter(["name"]):
                try:
                    if q in p.info["name"].lower():
                        p.kill(); killed += 1
                except Exception: continue
            return f"Force closed {killed} process(es) matching '{app_name}', sir." if killed else f"No running process matching '{app_name}' found, sir."
        except Exception as ex:
            return f"Kill error: {ex}"

    def get_status(self) -> dict:
        return {"installed": len(self.installed_apps), "running": len(self.running_apps),
                "startup": len(self.startup_apps), "ready": self._ready.is_set()}


_instance = None
def get_system_agent() -> SystemAgent:
    global _instance
    if _instance is None: _instance = SystemAgent()
    return _instance
