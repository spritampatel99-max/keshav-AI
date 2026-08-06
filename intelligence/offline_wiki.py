"""
Keshav Offline Wikipedia — Full Wikipedia (no images) via Kiwix ZIM
Completely offline full-text search across all of Wikipedia.
No internet needed once the ZIM file is downloaded.

Setup:
  1. Run DOWNLOAD_WIKIPEDIA.bat (guides you through download)
  2. ZIM file goes in: data/wikipedia/wikipedia_en_all_nopic.zim
  3. Keshav auto-detects and loads it on startup
"""
import os, logging, threading, re
logger = logging.getLogger("Keshav.OfflineWiki")

_HERE     = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WIKI_DIR  = os.path.join(_HERE, "data", "wikipedia")
os.makedirs(WIKI_DIR, exist_ok=True)

_archive  = None
_searcher = None
_ready    = threading.Event()
_zim_path = None


def _find_zim_file() -> str | None:
    """Look for any .zim file in the wikipedia data folder."""
    if not os.path.exists(WIKI_DIR):
        return None
    for fname in os.listdir(WIKI_DIR):
        if fname.lower().endswith(".zim"):
            return os.path.join(WIKI_DIR, fname)
    return None


def _init():
    global _archive, _searcher, _zim_path
    try:
        from libzim.reader import Archive
        from libzim.search import Searcher, Query
    except ImportError:
        logger.warning("libzim not installed — run: pip install libzim")
        _ready.set()
        return

    zim_path = _find_zim_file()
    if not zim_path:
        logger.info(f"No .zim file found in {WIKI_DIR}")
        logger.info("Run DOWNLOAD_WIKIPEDIA.bat to set up offline Wikipedia")
        _ready.set()
        return

    try:
        logger.info(f"Loading offline Wikipedia: {zim_path} (this may take a moment)")
        _archive  = Archive(zim_path)
        _searcher = Searcher(_archive)
        _zim_path = zim_path
        logger.info(f"Offline Wikipedia ready: {_archive.article_count:,} articles")
    except Exception as ex:
        logger.error(f"Failed to load ZIM file: {ex}")
    _ready.set()


threading.Thread(target=_init, daemon=True, name="Keshav-WikiInit").start()


def is_ready() -> bool:
    return _archive is not None


def get_status() -> dict:
    _ready.wait(timeout=10)
    return {
        "available":     _archive is not None,
        "zim_path":       _zim_path,
        "article_count":  _archive.article_count if _archive else 0,
        "wiki_dir":       WIKI_DIR,
    }


def _clean_html(html: str) -> str:
    """Strip HTML tags, return plain readable text."""
    text = re.sub(r"<script[^>]*>.*?</script>", "", html, flags=re.DOTALL)
    text = re.sub(r"<style[^>]*>.*?</style>",   "", text, flags=re.DOTALL)
    text = re.sub(r"<[^>]+>", " ", text)
    text = re.sub(r"&nbsp;", " ", text)
    text = re.sub(r"&amp;",  "&", text)
    text = re.sub(r"\s+",    " ", text)
    return text.strip()


def search(query: str, max_results: int = 3) -> list:
    """Full-text search across offline Wikipedia. Returns list of {title, snippet}."""
    _ready.wait(timeout=15)
    if not _archive or not _searcher:
        return []
    try:
        from libzim.search import Query
        q       = Query().set_query(query)
        result  = _searcher.search(q)
        results = []
        for i, path in enumerate(result.getResults(0, max_results)):
            try:
                entry = _archive.get_entry_by_path(path)
                item  = entry.get_item()
                html  = bytes(item.content).decode("utf-8", errors="ignore")
                text  = _clean_html(html)
                results.append({
                    "title":   entry.title,
                    "snippet": text[:600],
                })
            except Exception:
                continue
        return results
    except Exception as ex:
        logger.warning(f"Offline wiki search: {ex}")
        return []


def get_summary(query: str) -> str | None:
    """
    Get a spoken-friendly summary (2-3 sentences) for a query.
    This is the main function Keshav calls.
    """
    results = search(query, max_results=1)
    if not results:
        return None

    text = results[0]["snippet"]
    # Extract first 2-3 sentences for speech
    sentences = re.split(r"(?<=[.!?])\s+", text)
    spoken = " ".join(sentences[:3])

    # Clean up common wiki artifacts
    spoken = re.sub(r"\[\d+\]", "", spoken)          # citation markers [1]
    spoken = re.sub(r"\(\s*/[^)]+/\s*\)", "", spoken) # IPA pronunciation guides
    spoken = re.sub(r"\s+", " ", spoken).strip()

    return spoken if len(spoken) > 20 else None


def get_full_article(query: str) -> str | None:
    """Get the full article text (for reading, not speaking)."""
    results = search(query, max_results=1)
    if not results:
        return None
    return results[0]["snippet"]


def article_exists(title: str) -> bool:
    _ready.wait(timeout=10)
    if not _archive:
        return False
    try:
        return _archive.has_entry_by_title(title)
    except Exception:
        return False
