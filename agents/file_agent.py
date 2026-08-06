"""
KESHAV File & Storage Agent
- Full local file system search across common folders
- Category-aware search: "play tum hi ho from soft songs" finds it
  inside Music/Soft Songs/ or any subfolder matching "soft songs"
- Plays audio/video files directly using the default system player
- Indexes music library on first run for instant fuzzy search later
"""
import os, re, json, time, threading, subprocess, logging, difflib
logger = logging.getLogger("KESHAV.FileAgent")

HOME = os.path.expanduser("~")

# Folders KESHAV scans by default — add more paths here if needed
SEARCH_ROOTS = [
    os.path.join(HOME, "Music"),
    os.path.join(HOME, "Downloads"),
    os.path.join(HOME, "Documents"),
    os.path.join(HOME, "Desktop"),
    os.path.join(HOME, "Videos"),
    os.path.join(HOME, "Pictures"),
    os.path.join(HOME, "OneDrive", "Music"),
]

AUDIO_EXT = {".mp3",".wav",".flac",".m4a",".aac",".ogg",".wma"}
VIDEO_EXT = {".mp4",".mkv",".avi",".mov",".wmv",".flv"}
DOC_EXT   = {".pdf",".docx",".doc",".txt",".xlsx",".pptx"}

_HERE       = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INDEX_FILE  = os.path.join(_HERE, "data", "file_index.json")
os.makedirs(os.path.dirname(INDEX_FILE), exist_ok=True)


class FileAgent:
    def __init__(self, memory=None):
        self.memory = memory
        self._index = []          # list of {path, name, folder, category, ext}
        self._index_lock = threading.Lock()
        self._loaded = threading.Event()
        threading.Thread(target=self._build_index, daemon=True, name="Keshav-FileIndex").start()

    # ── Index building (runs in background, cached to disk) ──────────────────
    def _build_index(self):
        # Try loading cached index first (fast startup)
        if os.path.exists(INDEX_FILE):
            try:
                with open(INDEX_FILE, "r", encoding="utf-8") as f:
                    cached = json.load(f)
                if cached.get("entries"):
                    self._index = cached["entries"]
                    self._loaded.set()
                    logger.info(f"File index loaded from cache: {len(self._index)} files")
                    # Refresh in background anyway (non-blocking)
                    threading.Thread(target=self._scan_and_save, daemon=True).start()
                    return
            except Exception as ex:
                logger.warning(f"Index cache load failed: {ex}")
        self._scan_and_save()

    def _scan_and_save(self):
        entries = []
        for root in SEARCH_ROOTS:
            if not os.path.exists(root):
                continue
            for dirpath, dirnames, filenames in os.walk(root):
                # Skip hidden/system folders
                dirnames[:] = [d for d in dirnames if not d.startswith(".") and d.lower() not in
                               ("node_modules", "$recycle.bin", "system volume information")]
                rel_folder = os.path.relpath(dirpath, root)
                category = "" if rel_folder == "." else rel_folder.replace("\\", "/")
                for fname in filenames:
                    ext = os.path.splitext(fname)[1].lower()
                    if ext in AUDIO_EXT or ext in VIDEO_EXT or ext in DOC_EXT:
                        entries.append({
                            "path":     os.path.join(dirpath, fname),
                            "name":     os.path.splitext(fname)[0],
                            "folder":   os.path.basename(root),
                            "category": category,
                            "ext":      ext,
                        })
        with self._index_lock:
            self._index = entries
        self._loaded.set()
        try:
            with open(INDEX_FILE, "w", encoding="utf-8") as f:
                json.dump({"entries": entries, "updated": time.time()}, f)
        except Exception as ex:
            logger.warning(f"Index save failed: {ex}")
        logger.info(f"File index built: {len(entries)} files across {len(SEARCH_ROOTS)} folders")

    def reindex(self):
        """Force a fresh rescan (call after adding new files)."""
        threading.Thread(target=self._scan_and_save, daemon=True).start()
        return "Reindexing your files in the background, sir."

    # ── Search — category-aware fuzzy matching ────────────────────────────────
    def _score(self, query_words, entry):
        """Score how well an entry matches the query. Higher = better."""
        name_l   = entry["name"].lower()
        cat_l    = entry["category"].lower()
        score    = 0
        # Exact/partial name match
        name_words = set(re.findall(r"[a-z0-9]+", name_l))
        for w in query_words:
            if w in name_words: score += 3
            elif w in name_l:   score += 1
        # Fuzzy similarity on full name
        ratio = difflib.SequenceMatcher(None, " ".join(query_words), name_l).ratio()
        score += ratio * 5
        # Category boost — if query mentions a category word and it matches folder path
        for w in query_words:
            if len(w) > 3 and w in cat_l:
                score += 4
        return score

    def find(self, query: str, category_hint: str = "", ext_filter: set = None) -> list:
        """
        Find files matching query, optionally scoped to a category (subfolder name)
        e.g. find("tum hi ho", category_hint="soft songs")
        """
        self._loaded.wait(timeout=10)
        with self._index_lock:
            candidates = list(self._index)

        if ext_filter:
            candidates = [c for c in candidates if c["ext"] in ext_filter]

        query_words = set(re.findall(r"[a-z0-9]+", query.lower()))
        cat_words   = set(re.findall(r"[a-z0-9]+", category_hint.lower())) if category_hint else set()

        # If category hint given, prioritise files whose category path contains those words
        if cat_words:
            filtered = [c for c in candidates
                        if any(w in c["category"].lower() for w in cat_words if len(w) > 2)]
            if filtered:
                candidates = filtered

        scored = [(self._score(query_words, c), c) for c in candidates]
        scored.sort(key=lambda x: x[0], reverse=True)
        return [c for score, c in scored[:5] if score > 0.5]

    # ── Play — opens file with default system player ──────────────────────────
    def play_local(self, query: str, category_hint: str = "") -> str:
        results = self.find(query, category_hint=category_hint, ext_filter=AUDIO_EXT | VIDEO_EXT)
        if not results:
            return (f"I could not find '{query}'"
                    f"{f' in {category_hint}' if category_hint else ''} on your device, sir. "
                    f"Should I search YouTube instead?")
        best = results[0]
        try:
            os.startfile(best["path"])   # Windows: opens with default player
            loc = f" from {best['category']}" if best["category"] else ""
            return f"Playing {best['name']}{loc}, sir."
        except Exception as ex:
            return f"Found the file but could not play it: {ex}"

    def open_file(self, query: str, category_hint: str = "") -> str:
        results = self.find(query, category_hint=category_hint)
        if not results:
            return f"Could not find '{query}' on your device, sir."
        best = results[0]
        try:
            os.startfile(best["path"])
            return f"Opening {best['name']}, sir."
        except Exception as ex:
            return f"Found the file but could not open it: {ex}"

    def list_category(self, category_hint: str) -> str:
        """List all files inside a named category/subfolder, e.g. 'soft songs'."""
        self._loaded.wait(timeout=10)
        cat_words = set(re.findall(r"[a-z0-9]+", category_hint.lower()))
        with self._index_lock:
            matches = [c for c in self._index
                       if any(w in c["category"].lower() for w in cat_words if len(w) > 2)]
        if not matches:
            return f"No folder matching '{category_hint}' found, sir."
        names = [m["name"] for m in matches[:15]]
        return f"Found {len(matches)} file(s) in {category_hint}: " + ", ".join(names[:10]) + ("..." if len(names) > 10 else "")

    def storage_info(self) -> str:
        """Disk space summary."""
        try:
            import psutil
            parts = []
            for p in psutil.disk_partitions():
                try:
                    u = psutil.disk_usage(p.mountpoint)
                    parts.append(f"{p.device} {u.used//(1024**3)}GB / {u.total//(1024**3)}GB used ({u.percent:.0f}%)")
                except Exception:
                    continue
            return "Storage: " + "; ".join(parts) if parts else "Could not read storage info."
        except Exception as ex:
            return f"Storage info error: {ex}"

    def get_status(self) -> dict:
        return {"indexed_files": len(self._index), "ready": self._loaded.is_set()}


_instance = None
def get_file_agent(memory=None) -> FileAgent:
    global _instance
    if _instance is None:
        _instance = FileAgent(memory=memory)
    return _instance
