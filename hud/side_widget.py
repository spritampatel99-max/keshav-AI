"""
KESHAV Side Widget v2 — All buttons + Always-on-top watchdog
Always visible on screen edge. Survives HUD close. Runs forever.
Watchdog thread re-applies topmost every 2s so nothing can cover it.
"""
import tkinter as tk
from tkinter import ttk
import threading, time, os, sys

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT_DIR not in sys.path: sys.path.insert(0, ROOT_DIR)

try:    import psutil; _PSU = True
except: _PSU = False

BG      = "#0d1117"; BG2    = "#161b22"
ACCENT  = "#00d4ff"; ACCENT2= "#003355"
GREEN   = "#00ff88"; WARN   = "#ffd700"
RED     = "#ff4444"; DIM    = "#30363d"
TEXT    = "#c9d1d9"; FONT   = ("Consolas",9); FONTB = ("Consolas",9,"bold")

PILL_W=54; PILL_H=160; EXP_W=270; EXP_H=480; MARGIN=10


class SideWidget:
    def __init__(self, parent, core=None):
        self.core     = core
        self.expanded = False
        self._status  = "STANDBY"
        self._scol    = GREEN
        self._listen  = False
        self._dot     = None
        self._mic_lbl = None
        self._net_lbl = None
        self._stat_labels = {}

        self.win = tk.Toplevel(parent)
        self.win.overrideredirect(True)
        self.win.attributes("-topmost", True)
        self.win.attributes("-alpha",   0.95)
        self.win.configure(bg=BG)
        self._pos(collapsed=True)
        self._build_pill()

        # ✅ Watchdog: re-applies topmost every 2s so nothing can cover widget
        threading.Thread(target=self._topmost_watchdog, daemon=True, name="KESHAV-WidgetWatchdog").start()
        # Stats update loop
        self.win.after(3000, self._update_stats)

    # ── Always-on-top watchdog ────────────────────────────────────────────────
    def _topmost_watchdog(self):
        while True:
            time.sleep(2)
            try:
                if self.win and self.win.winfo_exists():
                    self.win.after(0, lambda: (
                        self.win.attributes("-topmost", True),
                        self.win.lift()
                    ))
            except: pass

    # ── Position ──────────────────────────────────────────────────────────────
    def _pos(self, collapsed=True):
        w = PILL_W if collapsed else EXP_W
        h = PILL_H if collapsed else EXP_H
        sw= self.win.winfo_screenwidth()
        sh= self.win.winfo_screenheight()
        x = sw - w - MARGIN
        y = sh // 3
        self.win.geometry(f"{w}x{h}+{x}+{y}")

    # ── Collapsed pill ────────────────────────────────────────────────────────
    def _build_pill(self):
        for w in self.win.winfo_children(): w.destroy()
        f = tk.Frame(self.win, bg=BG, padx=4, pady=6)
        f.pack(fill="both", expand=True)

        self._dot = tk.Label(f, text="●", font=("Consolas",16,"bold"), fg=self._scol, bg=BG)
        self._dot.pack(pady=(6,2))

        self._mic_lbl = tk.Label(f, text="🎤", font=("Consolas",15), fg=ACCENT, bg=BG, cursor="hand2")
        self._mic_lbl.pack(pady=2)
        self._mic_lbl.bind("<Button-1>", lambda e: self._voice_now())

        tk.Label(f, text="🔊", font=("Consolas",12), fg=DIM, bg=BG, cursor="hand2").pack(pady=1)

        arr = tk.Label(f, text="◀", font=("Consolas",9), fg=DIM, bg=BG, cursor="hand2")
        arr.pack(pady=(4,6))
        arr.bind("<Button-1>", lambda e: self._toggle())

        for w in [f, self._dot, arr]: self._drag_bind(w)

    # ── Expanded panel ────────────────────────────────────────────────────────
    def _build_expanded(self):
        for w in self.win.winfo_children(): w.destroy()
        f = tk.Frame(self.win, bg=BG, padx=8, pady=6)
        f.pack(fill="both", expand=True)

        # Header
        hdr = tk.Frame(f, bg=BG); hdr.pack(fill="x", pady=(0,4))
        tk.Label(hdr, text="J.A.R.V.I.S.", font=("Consolas",11,"bold"), fg=ACCENT, bg=BG).pack(side="left")
        cl = tk.Label(hdr, text="▶", font=("Consolas",9), fg=DIM, bg=BG, cursor="hand2")
        cl.pack(side="right"); cl.bind("<Button-1>", lambda e: self._toggle())

        tk.Canvas(f, height=1, bg=ACCENT2, highlightthickness=0).pack(fill="x", pady=3)

        # Status row
        sr = tk.Frame(f, bg=BG2, pady=3, padx=6); sr.pack(fill="x", pady=2)
        self._dot = tk.Label(sr, text="●", font=FONTB, fg=self._scol, bg=BG2); self._dot.pack(side="left")
        self._stat_labels["status"] = tk.Label(sr, text=self._status, font=FONTB, fg=self._scol, bg=BG2)
        self._stat_labels["status"].pack(side="left", padx=3)
        self._net_lbl = tk.Label(sr, text="", font=FONT, fg=DIM, bg=BG2); self._net_lbl.pack(side="right", padx=3)
        self._refresh_net()

        tk.Canvas(f, height=1, bg=ACCENT2, highlightthickness=0).pack(fill="x", pady=3)

        # Stats row
        sf = tk.Frame(f, bg=BG); sf.pack(fill="x", pady=2)
        self._stat_labels["cpu"]  = tk.Label(sf, text="CPU --", font=FONT, fg=DIM, bg=BG)
        self._stat_labels["cpu"].pack(side="left", padx=2)
        self._stat_labels["ram"]  = tk.Label(sf, text="RAM --", font=FONT, fg=DIM, bg=BG)
        self._stat_labels["ram"].pack(side="left", padx=2)
        self._stat_labels["bat"]  = tk.Label(sf, text="BAT --", font=FONT, fg=DIM, bg=BG)
        self._stat_labels["bat"].pack(side="right", padx=2)

        tk.Canvas(f, height=1, bg=ACCENT2, highlightthickness=0).pack(fill="x", pady=3)

        # Mic section
        tk.Label(f, text="🎤  MICROPHONE", font=FONTB, fg=DIM, bg=BG, anchor="w").pack(fill="x")
        mf = tk.Frame(f, bg=BG); mf.pack(fill="x", pady=2)
        self._mic_var = tk.StringVar(value="Default microphone")
        self._mic_cb  = ttk.Combobox(mf, textvariable=self._mic_var, font=FONT, width=22, state="readonly")
        self._mic_cb.pack(side="left", fill="x", expand=True)
        self._mic_cb.bind("<<ComboboxSelected>>", self._on_mic)
        self._populate_mics()

        # Big mic button
        self._mic_btn = tk.Button(f, text="🎤  TAP TO SPEAK", font=FONTB,
                                    bg=BG2, fg=ACCENT, activebackground=ACCENT2,
                                    bd=0, pady=7, cursor="hand2", command=self._voice_now)
        self._mic_btn.pack(fill="x", pady=4)

        tk.Canvas(f, height=1, bg=ACCENT2, highlightthickness=0).pack(fill="x", pady=2)

        # ── All buttons grid ──────────────────────────────────────────────────
        tk.Label(f, text="QUICK CONTROLS", font=FONT, fg=DIM, bg=BG, anchor="w").pack(fill="x", pady=(2,2))

        btn_data = [
            # Row 1 — volume
            ("🔊+","volume up"), ("🔊-","volume down"), ("🔇","mute"), ("🔔","unmute"),
            # Row 2 — brightness
            ("☀️+","brightness up"), ("☀️-","brightness down"), ("🌙","night mode"), ("💡","light mode"),
            # Row 3 — system
            ("📸","screenshot"), ("💻","system info"), ("🔋","battery"), ("📋","brief me"),
            # Row 4 — power
            ("🔒","lock screen"), ("💤","sleep pc"), ("🔄","restart"), ("⏻","shutdown"),
            # Row 5 — connectivity
            ("📶+","wifi on"), ("📶-","wifi off"), ("📡","bluetooth on"), ("🚫","bluetooth off"),
            # Row 6 — display/extras
            ("🌑","dark mode"), ("🌕","light mode"), ("📰","latest news"), ("😂","tell me a joke"),
        ]
        grid = tk.Frame(f, bg=BG); grid.pack(fill="x")
        for i,(ico,cmd) in enumerate(btn_data):
            r,c = divmod(i,4)
            btn_col = RED if cmd in ("shutdown","restart","sleep pc") else (
                      ACCENT if cmd in ("wifi on","bluetooth on") else
                      WARN if cmd in ("night mode","dark mode") else DIM)
            tk.Button(grid, text=ico, font=("Consolas",13),
                       bg=BG2, fg=btn_col, activebackground=ACCENT2,
                       bd=0, width=4, pady=4, cursor="hand2",
                       command=lambda c=cmd: self._quick(c)).grid(row=r,column=c,padx=1,pady=1,sticky="nsew")
        for c in range(4): grid.columnconfigure(c, weight=1)

        tk.Canvas(f, height=1, bg=ACCENT2, highlightthickness=0).pack(fill="x", pady=3)

        # Open HUD
        tk.Button(f, text="⊞  OPEN FULL INTERFACE", font=FONTB,
                   bg=ACCENT, fg=BG, activebackground="#00a8cc",
                   bd=0, pady=6, cursor="hand2", command=self._open_hud).pack(fill="x")

        self._drag_bind(hdr); self._drag_bind(f)
        self.win.after(3000, self._update_stats)

    # ── Toggle ────────────────────────────────────────────────────────────────
    def _toggle(self):
        self.expanded = not self.expanded
        if self.expanded: self._pos(False); self._build_expanded()
        else:             self._pos(True);  self._build_pill()

    # ── Stats update ──────────────────────────────────────────────────────────
    def _update_stats(self):
        if not self.win or not self.win.winfo_exists(): return
        try:
            if _PSU:
                cpu = psutil.cpu_percent(interval=0)
                ram = psutil.virtual_memory().percent
                b   = psutil.sensors_battery()
                if "cpu"  in self._stat_labels: self._stat_labels["cpu"].config(text=f"CPU {cpu:.0f}%")
                if "ram"  in self._stat_labels: self._stat_labels["ram"].config(text=f"RAM {ram:.0f}%")
                if "bat"  in self._stat_labels and b:
                    col = GREEN if b.power_plugged else (RED if b.percent<20 else WARN)
                    self._stat_labels["bat"].config(text=f"BAT {b.percent:.0f}%", fg=col)
        except: pass
        if self.win: self.win.after(4000, self._update_stats)

    def _refresh_net(self):
        try:
            import socket; socket.setdefaulttimeout(1)
            socket.socket(socket.AF_INET,socket.SOCK_STREAM).connect(("8.8.8.8",53))
            net,col = "🌐 Online", GREEN
        except: net,col = "📵 Offline", WARN
        if self._net_lbl:
            try: self._net_lbl.config(text=net, fg=col)
            except: pass

    # ── Mic ───────────────────────────────────────────────────────────────────
    def _populate_mics(self):
        try:
            from speech.speech_engine import get_mic_list
            mics = ["Default microphone"] + get_mic_list()
        except: mics = ["Default microphone"]
        self._mic_cb["values"] = mics; self._mic_cb.current(0)

    def _on_mic(self, e=None):
        v = self._mic_var.get()
        try:
            from speech.speech_engine import set_mic_index
            set_mic_index(None if v=="Default microphone" else 0)
        except: pass

    # ── Voice ─────────────────────────────────────────────────────────────────
    def _voice_now(self):
        if self._listen: return
        self._listen = True
        self.set_status("LISTENING", RED)
        if hasattr(self,"_mic_btn"):
            try: self._mic_btn.config(text="🔴  LISTENING...", fg=RED)
            except: pass
        if self._mic_lbl:
            try: self._mic_lbl.config(text="🔴", fg=RED)
            except: pass
        threading.Thread(target=self._listen_thread, daemon=True).start()

    def _listen_thread(self):
        try:
            from speech.speech_engine import listen
            text = listen(timeout=7, phrase=15)
        except: text = None
        self._listen = False
        if self.win:
            self.win.after(0, self._restore_mic)
        if text: self._run(text, voice=True)
        else: self.set_status("STANDBY", GREEN)

    def _restore_mic(self):
        if hasattr(self,"_mic_btn"):
            try: self._mic_btn.config(text="🎤  TAP TO SPEAK", fg=ACCENT)
            except: pass
        if self._mic_lbl:
            try: self._mic_lbl.config(text="🎤", fg=ACCENT)
            except: pass

    # ── Commands ──────────────────────────────────────────────────────────────
    def _quick(self, cmd): self._run(cmd)
    def _open_hud(self):
        if self.core: self.core._show_hud()

    def _run(self, cmd, voice=False):
        self.set_status("THINKING", WARN)
        def _bg():
            if self.core:
                reply = self.core.process(cmd)
                if reply and reply != "__SLEEP__":
                    from speech.speech_engine import speak_bg
                    speak_bg(reply)
                    if self.core.hud:
                        self.core.hud.push_chat("YOU (voice)" if voice else "YOU", cmd)
                        self.core.hud.push_chat("KESHAV", reply)
            self.set_status(self._status, self._scol)
        threading.Thread(target=_bg, daemon=True).start()

    # ── Status ────────────────────────────────────────────────────────────────
    def set_status(self, text, color=GREEN):
        self._status = text; self._scol = color
        def _u():
            try:
                if self._dot: self._dot.config(fg=color)
                if "status" in self._stat_labels:
                    self._stat_labels["status"].config(text=text, fg=color)
            except: pass
        if self.win: self.win.after(0, _u)

    # ── Drag ──────────────────────────────────────────────────────────────────
    def _drag_bind(self, w):
        w.bind("<ButtonPress-1>", self._ds); w.bind("<B1-Motion>", self._dm)
    def _ds(self, e): self._dx=e.x_root-self.win.winfo_x(); self._dy=e.y_root-self.win.winfo_y()
    def _dm(self, e):
        w = PILL_W if not self.expanded else EXP_W
        h = PILL_H if not self.expanded else EXP_H
        if self.win: self.win.geometry(f"{w}x{h}+{e.x_root-self._dx}+{e.y_root-self._dy}")
