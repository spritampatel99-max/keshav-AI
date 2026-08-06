"""
KESHAV Speech Engine v4 — SAPI-FIRST bulletproof TTS
FIX: pyttsx3 can silently die on some Windows COM/threading configurations
     with zero error and zero audio. SAPI via PowerShell is far more reliable
     because it spawns a fresh process every time — no shared COM state to break.
     SAPI is now PRIMARY. pyttsx3 is a secondary attempt only if SAPI fails.
     A startup self-test speaks a phrase and logs pass/fail so silent failures
     are immediately visible instead of hidden.
"""
import subprocess, threading, logging, os, time, queue, json, io, wave
logger = logging.getLogger("Keshav.Speech")

_tlock   = threading.Lock()
_speak_q = queue.Queue()
_tts_ok  = {"sapi": False, "pyttsx3": False}


# ── SAPI — now PRIMARY (most reliable on Windows) ────────────────────────────
def _sapi_speak(text: str) -> bool:
    t = text.replace('"','').replace("'","")[:500]
    ps = (f'Add-Type -AssemblyName System.Speech;'
          f'$s=New-Object System.Speech.Synthesis.SpeechSynthesizer;'
          f'$s.Rate=0;$s.Volume=100;'
          f'foreach($v in $s.GetInstalledVoices()){{if($v.VoiceInfo.Gender -eq [System.Speech.Synthesis.VoiceGender]::Male){{$s.SelectVoice($v.VoiceInfo.Name);break}}}};'
          f'$s.Speak("{t}")')
    try:
        result = subprocess.run(["powershell","-WindowStyle","Hidden","-Command",ps],
                                timeout=30, capture_output=True, text=True)
        return result.returncode == 0
    except Exception as ex:
        logger.error(f"SAPI speak failed: {ex}")
        return False


# ── pyttsx3 — SECONDARY fallback only ─────────────────────────────────────────
_tts = None
def _init_pyttsx3():
    global _tts
    try:
        import pyttsx3
        e = pyttsx3.init()
        voices = e.getProperty("voices") or []
        for v in voices:
            if any(x in v.name.lower() for x in ["david","mark","james","george","male"]):
                e.setProperty("voice", v.id); break
        e.setProperty("rate", 160); e.setProperty("volume", 1.0)
        _tts = e
        logger.info("pyttsx3: available as secondary TTS")
        return True
    except Exception as ex:
        logger.warning(f"pyttsx3 unavailable: {ex}")
        return False

threading.Thread(target=_init_pyttsx3, daemon=True).start()


def _speaker_thread():
    """Dedicated thread — SAPI first (reliable), pyttsx3 only as backup."""
    while True:
        text = _speak_q.get()
        if not text: continue
        logger.info(f"Keshav: {text[:80]}")
        with _tlock:
            # FIX: try SAPI FIRST — most reliable on Windows
            if _sapi_speak(text):
                _tts_ok["sapi"] = True
                continue
            # SAPI failed — try pyttsx3 as backup
            logger.warning("SAPI failed, trying pyttsx3 backup")
            if _tts:
                try:
                    _tts.say(text); _tts.runAndWait()
                    _tts_ok["pyttsx3"] = True
                    continue
                except Exception as ex:
                    logger.error(f"pyttsx3 backup also failed: {ex}")
            logger.error(f"ALL TTS METHODS FAILED — could not speak: '{text[:50]}'")

_speaker = threading.Thread(target=_speaker_thread, daemon=True, name="Keshav-TTS")
_speaker.start()


def speak(text: str):
    if text: _speak_q.put(text)

def speak_bg(text: str):
    if text: _speak_q.put(text)


# ── Startup self-test — makes silent failures VISIBLE ─────────────────────────
def self_test() -> dict:
    """
    Speaks a test phrase and reports which method worked.
    Call this on startup so TTS failures are logged clearly, not hidden.
    """
    logger.info("Running TTS self-test...")
    sapi_result = _sapi_speak("Speech test.")
    result = {
        "sapi_works":    sapi_result,
        "pyttsx3_ready": _tts is not None,
        "overall":       "OK" if sapi_result else "FAILED — check Windows audio/SAPI installation",
    }
    if sapi_result:
        logger.info("TTS self-test PASSED (SAPI working)")
    else:
        logger.error("TTS self-test FAILED — SAPI could not speak. Check:")
        logger.error("  1. Windows audio output device is set and unmuted")
        logger.error("  2. Try running: powershell -command \"Add-Type -AssemblyName System.Speech; (New-Object System.Speech.Synthesis.SpeechSynthesizer).Speak('test')\"")
        logger.error("  3. Windows Speech Platform may need reinstalling")
    return result


# ── STT (unchanged — sounddevice, no PyAudio) ──────────────────────────────────
_MODE="none"; _SD_OK=False; _VOSK_MODEL=None; _RECOG=None
_READY=threading.Event(); _MIC_IDX=None; _ENERGY_THR=80

def _init_stt():
    global _MODE,_SD_OK,_VOSK_MODEL,_RECOG
    try:
        import sounddevice, numpy
        _SD_OK=True; logger.info("sounddevice: available")
    except ImportError:
        logger.warning("sounddevice not installed — pip install sounddevice numpy")
    if _SD_OK:
        try:
            import vosk
            DATA=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),"data")
            mpath=os.path.join(DATA,"vosk-model")
            if not os.path.exists(mpath): _dl_vosk(mpath)
            if os.path.exists(mpath):
                vosk.SetLogLevel(-1); _VOSK_MODEL=vosk.Model(mpath)
                globals()["_MODE"]="vosk"; logger.info("STT: vosk offline ready")
                _READY.set(); return
        except ImportError: pass
        except Exception as ex: logger.warning(f"vosk: {ex}")
    if _SD_OK:
        try:
            import speech_recognition as sr
            r=sr.Recognizer(); r.energy_threshold=_ENERGY_THR
            r.dynamic_energy_threshold=True; r.pause_threshold=0.7
            globals()["_RECOG"]=r; globals()["_MODE"]="google_sd"
            logger.info("STT: sounddevice + Google SR (no PyAudio)")
            _READY.set(); return
        except ImportError: pass
    globals()["_MODE"]="sapi"; logger.warning("STT: Windows SAPI fallback")
    _READY.set()

def _dl_vosk(mpath):
    try:
        import urllib.request, zipfile
        url="https://alphacephei.com/vosk/models/vosk-model-small-en-us-0.15.zip"
        zp=mpath+".zip"; urllib.request.urlretrieve(url,zp)
        with zipfile.ZipFile(zp,"r") as z: z.extractall(os.path.dirname(mpath))
        src=os.path.join(os.path.dirname(mpath),"vosk-model-small-en-us-0.15")
        if os.path.exists(src): os.rename(src,mpath)
        os.remove(zp); logger.info("vosk model downloaded")
    except Exception as ex: logger.error(f"vosk download: {ex}")

threading.Thread(target=_init_stt, daemon=True, name="Keshav-STT-Init").start()

def _record_sd(timeout=6, samplerate=16000):
    import sounddevice as sd, numpy as np
    chunk=int(samplerate*0.08); frames=[]; silence=0; speaking=False; pre=[]
    THRESH=80; SIL_MAX=10; PRE_ROLL=3
    kw={"samplerate":samplerate,"channels":1,"dtype":"int16"}
    if _MIC_IDX is not None: kw["device"]=_MIC_IDX
    try:
        with sd.InputStream(**kw) as stream:
            for _ in range(int(timeout/0.08)):
                data,_=stream.read(chunk)
                rms=int(np.sqrt(np.mean(data.astype(np.float32)**2)))
                if rms>THRESH:
                    if not speaking: speaking=True; frames.extend(pre)
                    silence=0; frames.append(data.copy())
                else:
                    pre.append(data.copy())
                    if len(pre)>PRE_ROLL: pre.pop(0)
                    if speaking:
                        frames.append(data.copy()); silence+=1
                        if silence>=SIL_MAX: break
        return np.concatenate(frames,axis=0).tobytes() if frames else None
    except Exception as ex: logger.warning(f"record_sd: {ex}"); return None

def _pcm_to_wav(pcm, sr=16000):
    buf=io.BytesIO()
    with wave.open(buf,"wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes(pcm)
    buf.seek(0); return buf

def listen(timeout:int=6, phrase:int=12) -> str|None:
    _READY.wait(timeout=20)
    if _MODE=="vosk" and _VOSK_MODEL:
        try:
            import vosk
            pcm=_record_sd(timeout=timeout)
            if not pcm: return None
            rec=vosk.KaldiRecognizer(_VOSK_MODEL,16000)
            rec.AcceptWaveform(pcm)
            return json.loads(rec.FinalResult()).get("text","").strip() or None
        except Exception as ex: logger.warning(f"vosk listen: {ex}")
    if _MODE=="google_sd" and _SD_OK and _RECOG:
        try:
            import speech_recognition as sr
            pcm=_record_sd(timeout=timeout)
            if not pcm: return None
            with sr.AudioFile(_pcm_to_wav(pcm)) as src: audio=_RECOG.record(src)
            try: return _RECOG.recognize_google(audio)
            except sr.UnknownValueError: return None
            except sr.RequestError as ex: logger.warning(f"Google SR: {ex}"); return None
        except Exception as ex: logger.warning(f"google_sd: {ex}")
    try:
        script=("Add-Type -AssemblyName System.Speech;"
                "$r=New-Object System.Speech.Recognition.SpeechRecognitionEngine;"
                "$r.SetInputToDefaultAudioDevice();"
                "$g=New-Object System.Speech.Recognition.DictationGrammar;"
                "$r.LoadGrammar($g);"
                f"$x=$r.Recognize([System.TimeSpan]::FromSeconds(4));"
                "if($x){Write-Host $x.Text}else{Write-Host ''}")
        res=subprocess.run(["powershell","-WindowStyle","Hidden","-NonInteractive","-Command",script],
                           capture_output=True,text=True,timeout=8)
        txt=res.stdout.strip(); return txt if txt else None
    except Exception as ex: logger.debug(f"SAPI listen: {ex}"); time.sleep(0.5); return None

def calibrate(seconds=1.5):
    global _ENERGY_THR
    if not _SD_OK: return
    try:
        import sounddevice as sd, numpy as np
        sr=16000; chunk=int(sr*0.1); samples=[]
        kw={"samplerate":sr,"channels":1,"dtype":"int16"}
        if _MIC_IDX is not None: kw["device"]=_MIC_IDX
        with sd.InputStream(**kw) as stream:
            for _ in range(int(seconds/0.1)):
                data,_=stream.read(chunk)
                samples.append(int(np.sqrt(np.mean(data.astype(np.float32)**2))))
        ambient=sum(samples)/len(samples)
        _ENERGY_THR=max(50,int(ambient*2.5))
        logger.info(f"Mic calibrated: ambient={ambient:.0f}, threshold={_ENERGY_THR}")
        if _RECOG: _RECOG.energy_threshold=_ENERGY_THR
    except Exception as ex: logger.warning(f"calibrate: {ex}")

def set_mic_index(idx): global _MIC_IDX; _MIC_IDX=idx
def get_mic_list():
    try:
        import sounddevice as sd
        return [d["name"] for d in sd.query_devices() if d["max_input_channels"]>0]
    except:
        try:
            import speech_recognition as sr; return sr.Microphone.list_microphone_names()
        except: return ["Default microphone"]
def get_status():
    return {"mode":_MODE,"ready":_READY.is_set(),"threshold":_ENERGY_THR,"tts_ok":_tts_ok}
