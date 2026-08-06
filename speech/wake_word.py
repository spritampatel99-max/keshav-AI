"""
KESHAV Wake Word Engine — voice "Hey KESHAV" + 2-clap detection
"""
import time, threading, queue, logging
logger = logging.getLogger("KESHAV.WakeWord")

WAKE_WORDS  = ["hey keshav","keshav","hello keshav","ok keshav","hi keshav"]
SLEEP_WORDS = ["goodbye keshav","bye keshav","sleep keshav","go to sleep","that will be all","keshav sleep"]

class ClapDetector:
    CLAP_THR=1500; CLAP_WINDOW=1.5; MIN_GAP=0.15; CHUNK_MS=30

    def __init__(self, on_double_clap):
        self.on_double_clap = on_double_clap
        self._running = False
        self._clap_times = []
        self._thread = None

    def start(self):
        if self._running: return
        try:
            import sounddevice, numpy
            self._running = True
            self._thread = threading.Thread(target=self._loop, daemon=True, name="KESHAV-Clap")
            self._thread.start()
            logger.info("Clap detector started (2 claps = wake)")
        except ImportError:
            logger.warning("Clap detection needs sounddevice+numpy")

    def stop(self): self._running = False

    def _loop(self):
        import sounddevice as sd, numpy as np
        samplerate=16000; chunk=int(samplerate*self.CHUNK_MS/1000); in_clap=False
        try:
            with sd.InputStream(samplerate=samplerate, channels=1, dtype="int16") as stream:
                while self._running:
                    data,_ = stream.read(chunk)
                    rms = int(np.sqrt(np.mean(data.astype(np.float32)**2)))
                    if rms > self.CLAP_THR:
                        if not in_clap: in_clap = True
                    else:
                        if in_clap:
                            in_clap = False; now = time.time()
                            self._clap_times = [t for t in self._clap_times if now-t < self.CLAP_WINDOW]
                            if not self._clap_times or now-self._clap_times[-1] > self.MIN_GAP:
                                self._clap_times.append(now)
                            if len(self._clap_times) >= 2:
                                self._clap_times.clear()
                                threading.Thread(target=self.on_double_clap, daemon=True).start()
        except Exception as ex: logger.warning(f"Clap detector: {ex}")


class WakeWordEngine:
    def __init__(self, listen_fn, on_wake=None, on_sleep=None):
        self.listen_fn = listen_fn
        self.on_wake = on_wake
        self.on_sleep = on_sleep
        self._active = False
        self._running = False
        self._thread = None
        self._cmd_queue = queue.Queue()
        self.wake_count = 0
        self.last_cmd_time = None
        self._clap = ClapDetector(on_double_clap=self._do_wake)

    def start(self):
        if self._running: return
        self._running = True
        self._thread = threading.Thread(target=self._loop, daemon=True, name="KESHAV-WakeWord")
        self._thread.start()
        self._clap.start()
        logger.info("Wake word engine started (voice + clap)")

    def stop(self):
        self._running = False; self._active = False; self._clap.stop()

    def _loop(self):
        failures = 0
        while self._running:
            try:
                if self._active: self._listen_command()
                else: self._listen_wake()
                failures = 0
            except Exception as ex:
                failures += 1
                logger.warning(f"Listen error ({failures}): {ex}")
                if failures >= 5: time.sleep(10); failures = 0
                else: time.sleep(1)

    def _listen_wake(self):
        text = self.listen_fn(timeout=3, phrase=4)
        if not text: return
        tl = text.lower().strip()
        for w in WAKE_WORDS:
            if w in tl or self._fuzzy(tl,w): self._do_wake(); return

    def _listen_command(self):
        text = self.listen_fn(timeout=8, phrase=15)
        if not text:
            if self.last_cmd_time and time.time()-self.last_cmd_time > 45:
                self._do_sleep("timeout")
            return
        tl = text.lower().strip()
        for sw in SLEEP_WORDS:
            if sw in tl: self._do_sleep("phrase"); return
        for w in WAKE_WORDS:
            if tl.startswith(w):
                tl = tl[len(w):].strip()
                if not tl: self._do_wake(); return
                break
        if tl:
            self._cmd_queue.put(tl); self.last_cmd_time = time.time()

    def _do_wake(self):
        if self._active: self.last_cmd_time = time.time(); return
        self._active = True; self.wake_count += 1; self.last_cmd_time = time.time()
        logger.info(f"KESHAV activated (wake #{self.wake_count})")
        if self.on_wake: threading.Thread(target=self.on_wake, daemon=True).start()

    def _do_sleep(self, reason=""):
        self._active = False
        logger.info(f"KESHAV sleeping ({reason})")
        if self.on_sleep: threading.Thread(target=self.on_sleep, daemon=True).start()

    def _fuzzy(self, heard, target):
        aliases = {
            "keshav":["keshav","keshiv","keshava","service","travis","davis","harvest"],
            "hey keshav":["hey keshav","hey keshiv","a keshav","hey service"],
            "hello keshav":["hello keshav","halo keshav"],
        }
        return any(a in heard for a in aliases.get(target,[]))

    def get_command(self, timeout=0.1):
        try: return self._cmd_queue.get(timeout=timeout)
        except queue.Empty: return None

    def activate(self): self._do_wake()
    def deactivate(self): self._do_sleep("manual")
    def is_active(self): return self._active
    def get_stats(self):
        return {"active":self._active,"running":self._running,
                "wake_count":self.wake_count,"queue":self._cmd_queue.qsize()}
