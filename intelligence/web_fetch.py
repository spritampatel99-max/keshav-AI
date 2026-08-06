"""Keshav Web Fetch — real-time data, no API keys"""
import urllib.request, urllib.parse, json, re, logging, socket
logger = logging.getLogger("Keshav.WebFetch")
TIMEOUT=5; UA="Mozilla/5.0"

def _get(url):
    try:
        req = urllib.request.Request(url, headers={"User-Agent":UA})
        with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
            return r.read().decode("utf-8", errors="ignore")
    except Exception as ex:
        logger.warning(f"fetch {url}: {ex}"); return None

def is_online():
    try:
        socket.setdefaulttimeout(2)
        socket.socket(socket.AF_INET, socket.SOCK_STREAM).connect(("8.8.8.8", 53))
        return True
    except: return False

def get_weather(city=""):
    city = city.strip().replace(" ","+") or "auto"
    data = _get(f"https://wttr.in/{city}?format=3")
    return f"Current weather: {data.strip()}." if data else None

def get_weather_full(city=""):
    city = city.strip().replace(" ","+") or "auto"
    data = _get(f"https://wttr.in/{city}?format=%l:+%C+%t,+feels+like+%f,+humidity+%h,+wind+%w")
    return f"Weather report: {data.strip()}." if data else None

def get_news_spoken(n=5):
    try:
        import xml.etree.ElementTree as ET
        data = _get("https://news.google.com/rss")
        if not data: return None
        root = ET.fromstring(data.encode())
        items = [i.text for i in root.findall(".//item/title") if i.text][:n]
        if not items: return None
        out = f"Here are the top {len(items)} headlines. "
        for i,t in enumerate(items,1):
            clean = re.sub(r"\s+-\s+\S+$","",t).strip()
            out += f"Number {i}: {clean}. "
        return out
    except Exception as ex: logger.warning(f"news: {ex}"); return None

def get_wikipedia(query):
    q = urllib.parse.quote(query.strip())
    data = _get(f"https://en.wikipedia.org/api/rest_v1/page/summary/{q}")
    if not data: return None
    try:
        extract = json.loads(data).get("extract","")
        if extract:
            sentences = re.split(r"(?<=[.!?])\s+", extract)
            spoken = " ".join(sentences[:2])
            return spoken if len(spoken) > 20 else None
    except: pass
    return None

def get_ddg_answer(query):
    q = urllib.parse.quote(query.strip())
    data = _get(f"https://api.duckduckgo.com/?q={q}&format=json&no_redirect=1&no_html=1")
    if not data: return None
    try:
        obj = json.loads(data)
        for key in ["AbstractText","Answer","Definition"]:
            v = obj.get(key,"").strip()
            if v: return v[:400]
    except: pass
    return None

import math as _math
_SAFE = {k: getattr(_math,k) for k in dir(_math) if not k.startswith("_")}
_SAFE.update({"abs":abs,"round":round,"min":min,"max":max,"sum":sum,"pow":pow})

def solve_math(expression):
    expr = (expression.lower().replace("x","*").replace("×","*").replace("÷","/")
            .replace("plus","+").replace("minus","-").replace("times","*")
            .replace("multiplied by","*").replace("divided by","/").replace("percent","/100")
            .replace("squared","**2").replace("cubed","**3").replace("square root of","sqrt("))
    if "sqrt(" in expr and ")" not in expr[expr.rfind("sqrt("):]: expr += ")"
    try:
        result = eval(expr, {"__builtins__":{}}, _SAFE)
        if isinstance(result,float) and result==int(result): result=int(result)
        return f"The answer is {result}."
    except: return None

CONVERSIONS = {
    ("km","miles"):0.621371,("miles","km"):1.60934,("km","meters"):1000,("meters","km"):0.001,
    ("meters","feet"):3.28084,("feet","meters"):0.3048,("inches","cm"):2.54,("cm","inches"):0.393701,
    ("kg","pounds"):2.20462,("pounds","kg"):0.453592,("kg","grams"):1000,("grams","kg"):0.001,
    ("kg","lbs"):2.20462,("lbs","kg"):0.453592,("kmh","mph"):0.621371,("mph","kmh"):1.60934,
    ("liters","gallons"):0.264172,("gallons","liters"):3.78541,("gb","mb"):1024,("mb","gb"):1/1024,
}

def convert_units(text):
    text = text.lower()
    c_f = re.search(r"([\d.]+)\s*(?:degrees?\s*)?(?:celsius|c)\s+(?:to|in)\s+(?:fahrenheit|f)", text)
    f_c = re.search(r"([\d.]+)\s*(?:degrees?\s*)?(?:fahrenheit|f)\s+(?:to|in)\s+(?:celsius|c)", text)
    if c_f: v=float(c_f.group(1)); return f"{v}°C is {v*9/5+32:.1f}°F."
    if f_c: v=float(f_c.group(1)); return f"{v}°F is {(v-32)*5/9:.1f}°C."
    m = re.search(r"([\d.]+)\s+(\w+)\s+(?:to|in)\s+(\w+)", text)
    if m:
        val=float(m.group(1)); frm=m.group(2).rstrip("s"); to=m.group(3).rstrip("s")
        factor = CONVERSIONS.get((frm,to)) or CONVERSIONS.get((frm+"s",to)) or CONVERSIONS.get((frm,to+"s"))
        if factor: return f"{val} {m.group(2)} is {val*factor:.4g} {m.group(3)}."
    return None

def get_public_ip():
    data = _get("https://api.ipify.org?format=text")
    return f"Your public IP address is {data.strip()}." if data else None

def get_local_ip():
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); s.connect(("8.8.8.8",80))
        ip = s.getsockname()[0]; s.close()
        return f"Your local IP address is {ip}."
    except: return "Could not determine local IP address."

def get_clipboard():
    try:
        import subprocess
        r = subprocess.run(["powershell","-command","Get-Clipboard"],capture_output=True,text=True,timeout=3)
        txt = r.stdout.strip()
        return f"Your clipboard contains: {txt[:200]}." if txt else "Your clipboard is empty."
    except: return None

def set_clipboard(text):
    try:
        import subprocess
        subprocess.run(["powershell","-command",f"Set-Clipboard -Value '{text}'"],capture_output=True,timeout=3)
        return f"Copied to clipboard: {text[:80]}."
    except: return "Could not access clipboard."
