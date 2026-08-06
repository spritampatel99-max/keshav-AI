"""
KESHAV Browser Agent — web search, news, weather, translate
FIX: play() now finds the actual first YouTube video and opens its
     direct /watch?v=... link, so it auto-plays instead of just searching.
"""
import webbrowser, logging, re
logger = logging.getLogger("Keshav.Browser")
try:    import requests; _WEB=True
except: _WEB=False
HEADERS = {"User-Agent":"Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}


class BrowserAgent:
    def search(self, text):
        q = text.lower()
        for w in ["search for","search","google","look up","find","tell me about","who is","what is","how to"]:
            q = q.replace(w,"").strip()
        if _WEB:
            try:
                from bs4 import BeautifulSoup
                url = f"https://html.duckduckgo.com/html/?q={q.replace(' ','+')}"
                r = requests.get(url, headers=HEADERS, timeout=5)
                soup = BeautifulSoup(r.text,"html.parser")
                results = soup.find_all("a", class_="result__snippet")
                if results:
                    snippet = results[0].get_text(strip=True)[:300]
                    webbrowser.open(f"https://www.google.com/search?q={q.replace(' ','+')}")
                    return f"Here is what I found:\n\n{snippet}\n\nBrowser opened for more, sir."
            except Exception: pass
        webbrowser.open(f"https://www.google.com/search?q={q.replace(' ','+')}")
        return f"Opened Google search for '{q}', sir."

    def weather(self, text):
        city = text.lower().replace("weather","").replace("in","").replace("of","").strip()
        webbrowser.open(f"https://www.google.com/search?q=weather+{city.replace(' ','+')}")
        return f"Opened weather for {city or 'your location'}, sir."

    def news(self):
        if _WEB:
            try:
                from xml.etree import ElementTree as ET
                r = requests.get("https://news.google.com/rss", timeout=5, headers=HEADERS)
                root = ET.fromstring(r.content)
                items = [i.text for i in root.findall(".//item/title") if i.text][:5]
                if items:
                    out = "Top headlines:\n"
                    for i,t in enumerate(items,1): out += f"  {i}. {t}\n"
                    webbrowser.open("https://news.google.com")
                    return out
            except Exception: pass
        webbrowser.open("https://news.google.com")
        return "Opened Google News, sir."

    def translate(self, text):
        q = text.lower().replace("translate","").strip()
        if " to " in q:
            phrase,lang = q.split(" to ",1)
            url = f"https://translate.google.com/?sl=auto&tl={lang.strip()}&text={phrase.strip().replace(' ','%20')}&op=translate"
        else:
            url = f"https://translate.google.com/?sl=auto&tl=en&text={q.replace(' ','%20')}&op=translate"
        webbrowser.open(url)
        return "Translation opened in your browser, sir."

    # ══════════════════════════════════════════════════════════════════════════
    # FIX: play() — actually plays the video, doesn't just search
    # ══════════════════════════════════════════════════════════════════════════
    def play(self, text):
        import subprocess
        song = text.lower().replace("play","").replace("music","").replace("song","").strip()
        song = re.sub(r"\bon youtube\b","",song).strip()

        if "spotify" in text.lower():
            subprocess.Popen("start spotify", shell=True)
            return f"Opening Spotify, sir. Say the song name once it's open to search."

        if not song:
            webbrowser.open("https://www.youtube.com")
            return "Opening YouTube, sir."

        # FIX: find the actual first video and open its direct watch link
        video_url, video_title = self._youtube_first_result(song)
        if video_url:
            webbrowser.open(video_url)
            return f"Playing {video_title or song} on YouTube, sir."

        # Fallback — old behaviour if scraping fails
        webbrowser.open(f"https://www.youtube.com/results?search_query={song.replace(' ','+')}")
        return f"Opened YouTube search results for {song}, sir. Could not auto-play — please select manually."

    def _youtube_first_result(self, query: str):
        """
        Scrape YouTube search results page for the first video's ID.
        No API key needed — parses the embedded JSON in the page HTML.
        Returns (watch_url, title) or (None, None) if it fails.
        """
        if not _WEB: return None, None
        try:
            url = f"https://www.youtube.com/results?search_query={query.replace(' ','+')}"
            r = requests.get(url, headers=HEADERS, timeout=6)
            html = r.text

            # YouTube embeds video data as "videoId":"XXXXXXXXXXX" in page JSON
            video_ids = re.findall(r'"videoId":"([a-zA-Z0-9_-]{11})"', html)
            titles    = re.findall(r'"title":\{"runs":\[\{"text":"([^"]+)"', html)

            if video_ids:
                first_id = video_ids[0]
                first_title = titles[0] if titles else None
                return f"https://www.youtube.com/watch?v={first_id}", first_title
        except Exception as ex:
            logger.warning(f"YouTube scrape failed: {ex}")
        return None, None

    def navigate(self, text):
        dest = text.lower()
        for w in ["navigate to","directions to","where is","map of","maps"]: dest = dest.replace(w,"").strip()
        webbrowser.open(f"https://www.google.com/maps/search/{dest.replace(' ','+')}")
        return f"Opening maps for {dest}, sir."

    def whatsapp(self, text):
        msg = contact = ""
        if " to " in text.lower():
            rest = text.lower().split(" to ",1)[1]
            if ":" in rest:
                contact,msg = rest.split(":",1); contact,msg = contact.strip(),msg.strip()
            else: contact = rest.strip()
        if msg:
            webbrowser.open(f"https://web.whatsapp.com/send?text={msg.replace(' ','%20')}")
            return f"WhatsApp Web opened for {contact}. Select contact and send, sir."
        webbrowser.open("https://web.whatsapp.com")
        return "Opened WhatsApp Web, sir."

    def email(self, text):
        subject = text.split("subject",1)[1].strip() if "subject" in text.lower() else ""
        webbrowser.open(f"https://mail.google.com/mail/?view=cm&fs=1&su={subject.replace(' ','%20')}")
        return "Gmail compose opened, sir."

    def research(self, topic):
        results = []
        for q in [topic, f"{topic} overview"][:2]:
            snippet = self._snippet(q)
            if snippet: results.append(snippet)
        webbrowser.open(f"https://www.google.com/search?q={topic.replace(' ','+')}")
        if not results: return f"Searched for '{topic}'. Browser opened, sir."
        out = f"Research on '{topic}':\n\n"
        for r in results: out += f"• {r}\n"
        out += "\nBrowser opened for full results, sir."
        return out

    def _snippet(self, query):
        if not _WEB: return ""
        try:
            from bs4 import BeautifulSoup
            url = f"https://html.duckduckgo.com/html/?q={query.replace(' ','+')}"
            r = requests.get(url, headers=HEADERS, timeout=5)
            soup = BeautifulSoup(r.text,"html.parser")
            results = soup.find_all("a", class_="result__snippet")
            return results[0].get_text(strip=True)[:250] if results else ""
        except: return ""
