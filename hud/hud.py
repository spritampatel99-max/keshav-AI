"""
KESHAV HUD — Hidden root + Side Widget + Toplevel HUD
Closing HUD only hides it. Process keeps running via hidden root mainloop.
"""
import tkinter as tk
from tkinter import scrolledtext
import threading, datetime, os, sys

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT_DIR not in sys.path: sys.path.insert(0, ROOT_DIR)
try:    import psutil; _PSU=True
except: _PSU=False

BG="#010a14"; BG2="#010e1a"; ACCENT="#00d4ff"; ACCENT2="#003355"
YCOL="#ffd700"; DIM="#0a3a5a"; GREEN="#00ff88"; WARN="#ffd700"; RED="#ff4444"
FONT=("Consolas",10); FONTB=("Consolas",10,"bold"); FONTL=("Consolas",22,"bold"); FONTS=("Consolas",8)


class KeshavHUD:
    def __init__(self, core=None):
        self.core=core; self.visible=True
        self._root=None; self._win=None; self._side=None
        self._chat=None; self._status_l=None; self._online_l=None
        self._cpu_l=self._ram_l=self._bat_l=self._wk_l=None
        self._scan_cv=self._scan_ln=None; self._clock_l=None
        self._entry=None; self._mic_btn=None; self._built=False

    def run_forever(self):
        self._root = tk.Tk(); self._root.withdraw()
        self._root.title("KESHAV-Daemon"); self._root.attributes("-alpha",0)
        from hud.side_widget import SideWidget
        self._side = SideWidget(self._root, core=self.core)
        self._build_hud(); self._boot_message(); self._built=True
        self._root.mainloop()

    def _build_hud(self):
        self._win = tk.Toplevel(self._root)
        self._win.title("J.A.R.V.I.S."); self._win.geometry("1100x740")
        self._win.configure(bg=BG); self._win.resizable(True,True)
        self._win.protocol("WM_DELETE_WINDOW", self.hide)
        self._build_scan(); self._build_header(); self._div(self._win)
        self._build_body(); self._build_input(); self._build_quickbar(); self._div(self._win)
        self._scan_anim(); self._tick(); self._stats_loop(); self._chakra_anim()

    def _build_scan(self):
        self._scan_cv = tk.Canvas(self._win,height=3,bg=BG,highlightthickness=0)
        self._scan_cv.pack(fill="x")
        self._scan_ln = self._scan_cv.create_rectangle(0,0,120,3,fill=ACCENT,outline="")

    def _scan_anim(self):
        try:
            w=self._scan_cv.winfo_width() or 1100
            x=(self._scan_cv.coords(self._scan_ln)[2]+12)%(w+140)
            self._scan_cv.coords(self._scan_ln,x-100,0,x,3)
        except: pass
        if self._root: self._root.after(20,self._scan_anim)

    def _chakra_anim(self):
        try:
            if hasattr(self,"_chakra") and self._chakra:
                self._chakra.tick()
        except Exception: pass
        if self._root: self._root.after(40,self._chakra_anim)

    def _build_header(self):
        hdr=tk.Frame(self._win,bg=BG); hdr.pack(fill="x",padx=18,pady=(6,0))
        lft=tk.Frame(hdr,bg=BG); lft.pack(side="left")
        tk.Label(lft,text="J.A.R.V.I.S.",font=FONTL,fg=ACCENT,bg=BG).pack(anchor="w")
        tk.Label(lft,text="JUST A RATHER VERY INTELLIGENT SYSTEM",font=FONTS,fg=DIM,bg=BG).pack(anchor="w")
        rgt=tk.Frame(hdr,bg=BG); rgt.pack(side="right",anchor="ne")
        self._clock_l=tk.Label(rgt,text="",font=FONTB,fg=ACCENT,bg=BG); self._clock_l.pack(anchor="e")
        self._status_l=tk.Label(rgt,text="● STANDBY",font=FONTB,fg=GREEN,bg=BG); self._status_l.pack(anchor="e")
        tk.Label(rgt,text="Ctrl+Shift+J = toggle | Close = hide only",font=FONTS,fg=DIM,bg=BG).pack(anchor="e")

    def _tick(self):
        if self._root:
            now=datetime.datetime.now()
            try: self._clock_l.config(text=now.strftime("%H:%M:%S  |  %a %d %b %Y"))
            except: pass
            self._root.after(1000,self._tick)

    def _div(self,parent):
        cv=tk.Canvas(parent,height=2,bg=BG,highlightthickness=0); cv.pack(fill="x",padx=16,pady=2)
        cv.create_line(0,0,4000,0,fill=ACCENT2); cv.create_line(0,1,4000,1,fill="#001122")

    def _build_body(self):
        body=tk.Frame(self._win,bg=BG); body.pack(fill="both",expand=True,padx=16,pady=(4,0))
        self._build_left(body); self._build_chat(body)

    def _build_left(self,parent):
        lp=tk.Frame(parent,bg=BG,width=165); lp.pack(side="left",fill="y",padx=(0,12)); lp.pack_propagate(False)
        from hud.keshav_visual import ChakraWidget
        arc = tk.Canvas(lp,bg=BG,highlightthickness=0,width=158,height=190)
        arc.pack(pady=(4,0))
        self._chakra = ChakraWidget(arc, cx=79, cy=79, radius=66)
        self._chakra.draw()
        arc.create_text(79,175,text="KESHAV",font=("Consolas",7,"bold"),fill=ACCENT)
        sf=tk.Frame(lp,bg=BG); sf.pack(fill="x",pady=(2,0))
        self._cpu_l=tk.Label(sf,text="CPU   --",font=FONTS,fg=ACCENT,bg=BG,anchor="w")
        self._ram_l=tk.Label(sf,text="RAM   --",font=FONTS,fg=ACCENT,bg=BG,anchor="w")
        self._bat_l=tk.Label(sf,text="BAT   --",font=FONTS,fg=ACCENT,bg=BG,anchor="w")
        self._wk_l=tk.Label(sf,text="WAKES  0",font=FONTS,fg=DIM,bg=BG,anchor="w")
        self._net_l=tk.Label(sf,text="NET   --",font=FONTS,fg=DIM,bg=BG,anchor="w")
        for w in [self._cpu_l,self._ram_l,self._bat_l,self._wk_l,self._net_l]: w.pack(fill="x",padx=6,pady=1)
        ba=tk.Canvas(lp,bg=BG,highlightthickness=0,width=158,height=60); ba.pack()
        ba.create_arc(6,2,152,60,start=180,extent=180,outline=ACCENT,width=2,style="arc")
        self._online_l=tk.Label(ba,text="ONLINE",font=("Consolas",7,"bold"),fg=GREEN,bg=BG); self._online_l.place(x=55,y=42)

    def _stats_loop(self):
        if not self._root: return
        try:
            if _PSU:
                self._cpu_l.config(text=f"CPU   {psutil.cpu_percent(interval=0):.0f}%")
                self._ram_l.config(text=f"RAM   {psutil.virtual_memory().percent:.0f}%")
                b=psutil.sensors_battery()
                if b:
                    c=GREEN if b.power_plugged else WARN
                    self._bat_l.config(text=f"BAT   {b.percent:.0f}%",fg=c)
            if self.core: self._wk_l.config(text=f"WAKES {self.core.memory.wake_count}")
            try:
                import socket; socket.setdefaulttimeout(1)
                socket.socket(socket.AF_INET,socket.SOCK_STREAM).connect(("8.8.8.8",53))
                self._net_l.config(text="NET   Online",fg=GREEN)
            except: self._net_l.config(text="NET   Offline",fg=WARN)
        except: pass
        if self._root: self._root.after(4000,self._stats_loop)

    def _build_chat(self,parent):
        cp=tk.Frame(parent,bg=BG); cp.pack(side="left",fill="both",expand=True)
        tk.Label(cp,text='Say "Hey KESHAV" | Clap twice | Type below | Ctrl+Shift+J',
                 font=FONTS,fg=DIM,bg=BG2,pady=4).pack(fill="x")
        cv=tk.Canvas(cp,height=1,bg=BG,highlightthickness=0); cv.pack(fill="x"); cv.create_line(0,0,4000,0,fill=ACCENT2)
        self._chat=scrolledtext.ScrolledText(cp,wrap=tk.WORD,font=FONT,bg=BG2,fg="#b0d8f0",
            insertbackground=ACCENT,selectbackground=ACCENT2,bd=0,relief="flat",padx=12,pady=8)
        self._chat.pack(fill="both",expand=True); self._chat.config(state="disabled")
        self._chat.tag_configure("J",foreground=ACCENT,font=FONTB)
        self._chat.tag_configure("Y",foreground=YCOL,font=FONTB)
        self._chat.tag_configure("YV",foreground=YCOL,font=FONTB)
        self._chat.tag_configure("M",foreground="#b0d8f0",font=FONT)
        self._chat.tag_configure("S",foreground=DIM,font=FONTS,justify="center")

    def _build_input(self):
        inp=tk.Frame(self._win,bg=BG2,pady=6); inp.pack(fill="x",padx=16)
        row=tk.Frame(inp,bg=BG2); row.pack(fill="x",padx=8)
        tk.Label(row,text=">_",font=("Consolas",12,"bold"),fg=ACCENT,bg=BG2,width=2).pack(side="left")
        self._entry=tk.Entry(row,font=("Consolas",12),bg=BG,fg="#c8e6ff",insertbackground=ACCENT,
            bd=0,relief="flat",highlightthickness=1,highlightcolor=ACCENT,highlightbackground=ACCENT2)
        self._entry.pack(side="left",fill="x",expand=True,ipady=9,padx=(4,8))
        self._entry.bind("<Return>",self._on_send); self._entry.focus_set()
        tk.Button(row,text="SEND",font=("Consolas",10,"bold"),bg=ACCENT,fg=BG,activebackground="#00a8cc",
                   bd=0,padx=16,pady=8,cursor="hand2",command=self._on_send).pack(side="left",padx=(0,6))
        self._mic_btn=tk.Button(row,text="🎤",font=("Consolas",14),bg=BG2,fg=ACCENT,activebackground=ACCENT2,
                                  bd=0,padx=10,pady=6,cursor="hand2",command=self._voice_input)
        self._mic_btn.pack(side="left")

    def _build_quickbar(self):
        qf=tk.Frame(self._win,bg=BG,pady=5); qf.pack(fill="x",padx=16)
        for lbl,cmd in [("⏰ TIME","what time is it"),("💻 SYSTEM","system info"),
                        ("🔋 BATTERY","battery"),("📸 SHOT","screenshot"),
                        ("🔊 VOL+","volume up"),("🔇 MUTE","mute"),
                        ("📰 NEWS","latest news"),("😂 JOKE","tell me a joke"),
                        ("🌟 FACT","tell me a fact"),("🔒 LOCK","lock screen"),
                        ("📋 BRIEF","brief me"),("❓ HELP","help")]:
            tk.Button(qf,text=lbl,font=FONTS,bg=BG2,fg="#007799",activebackground=ACCENT2,
                       bd=1,relief="flat",padx=6,pady=4,cursor="hand2",
                       command=lambda c=cmd: self._quick(c)).pack(side="left",padx=2)

    def push_chat(self,role,text):
        if self._root: self._root.after(0,lambda r=role,t=text: self._add(r,t))

    def _add(self,role,text):
        if not self._chat: return
        self._chat.config(state="normal"); r=role.upper()
        if r=="KESHAV": self._chat.insert("end","\nKESHAV: ","J"); self._chat.insert("end",text+"\n","M")
        elif r in ("YOU","USER"): self._chat.insert("end","\nYOU: ","Y"); self._chat.insert("end",text+"\n","M")
        elif r=="YOU (VOICE)": self._chat.insert("end","\nYOU (voice): ","YV"); self._chat.insert("end",text+"\n","M")
        else: self._chat.insert("end",f"\n[{text}]\n","S")
        self._chat.config(state="disabled"); self._chat.see("end")

    def set_status(self,text,color=GREEN):
        def _u():
            try:
                self._status_l.config(text=f"● {text}",fg=color)
                self._online_l.config(text=text,fg=color)
                if hasattr(self,"_chakra") and self._chakra:
                    self._chakra.set_speed(text.lower())
            except: pass
        if self._root: self._root.after(0,_u)
        if self._side: self._side.set_status(text,color)

    def _on_send(self,event=None):
        text=self._entry.get().strip()
        if not text: return
        self._entry.delete(0,"end"); self._add("YOU",text)
        threading.Thread(target=self._respond,args=(text,),daemon=True).start()

    def _quick(self,cmd):
        self._add("YOU",cmd)
        threading.Thread(target=self._respond,args=(cmd,),daemon=True).start()

    def _respond(self,text):
        self.set_status("THINKING",WARN)
        if self.core:
            reply=self.core.process(text)
            if reply and reply!="__SLEEP__":
                self._add("KESHAV",reply)
                from speech.speech_engine import speak_bg
                speak_bg(reply)
        self.set_status("ONLINE",GREEN)

    def _voice_input(self):
        self._mic_btn.config(text="🔴",fg=RED); self.set_status("LISTENING",RED)
        threading.Thread(target=self._listen_once,daemon=True).start()

    def _listen_once(self):
        from speech.speech_engine import listen
        text=listen(timeout=7,phrase=15)
        if self._root: self._root.after(0,lambda: self._mic_btn.config(text="🎤",fg=ACCENT))
        self.set_status("ONLINE",GREEN)
        if text:
            self._add("YOU (voice)",text)
            threading.Thread(target=self._respond,args=(text,),daemon=True).start()
        else: self._add("KESHAV","Didn't catch that. Try typing or the side widget mic, sir.")

    def _boot_message(self):
        msgs=["INITIALIZING KESHAV OS v1.0...","MULTI-AGENT SYSTEMS ONLINE...",
              "VOICE ENGINE CALIBRATING...","MEMORY SYSTEMS READY...",
              "OFFLINE WIKIPEDIA: CHECKING...","ALL SYSTEMS NOMINAL."]
        def _show(i=0):
            if i<len(msgs):
                self._add("SYS",msgs[i])
                if self._root: self._root.after(450,lambda: _show(i+1))
            else:
                h=datetime.datetime.now().hour
                g="Good morning" if h<12 else ("Good afternoon" if h<17 else "Good evening")
                n=self.core.memory.user_name if self.core else "sir"
                self._add("KESHAV",f"{g}, {n}. KESHAV OS fully operational.\n"
                    "Side widget always visible on screen edge.\n"
                    "Type below or say Hey KESHAV to activate voice.")
        self._root.after(300,lambda: _show())

    def show(self):
        if self._win and self._built:
            self._win.after(0,lambda:(self._win.deiconify(),self._win.lift(),self._win.focus_force()))
            self.visible=True

    def hide(self):
        if self._win:
            self._win.after(0,self._win.withdraw); self.visible=False
