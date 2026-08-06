"""
KESHAV Screen Reader — OCR-based screen text reading
"What does this say" / "read my screen" — captures screen, extracts text.
No internet needed. Uses Tesseract OCR (local, free, no API key).
"""
import os, subprocess, logging, tempfile
logger = logging.getLogger("Keshav.ScreenReader")

try:
    import pytesseract
    from PIL import ImageGrab
    _OCR_OK = True
except ImportError:
    _OCR_OK = False
    logger.warning("pytesseract/Pillow not installed — pip install pytesseract Pillow")
    logger.warning("Also install Tesseract binary: https://github.com/UB-Mannheim/tesseract/wiki")


def is_available() -> bool:
    return _OCR_OK


def read_screen() -> str | None:
    """Capture the full screen and extract all visible text."""
    if not _OCR_OK:
        return None
    try:
        img = ImageGrab.grab()
        text = pytesseract.image_to_string(img)
        text = text.strip()
        return text if text else None
    except Exception as ex:
        logger.warning(f"Screen OCR: {ex}")
        return None


def read_screen_summary(max_chars: int = 400) -> str:
    """Get a spoken-friendly summary of what's on screen."""
    text = read_screen()
    if not text:
        return "I could not read any text on the screen, sir."
    # Clean up excessive whitespace/newlines for speech
    lines = [l.strip() for l in text.split("\n") if l.strip()]
    joined = " ".join(lines)
    if len(joined) > max_chars:
        joined = joined[:max_chars] + "..."
    return f"Here is what I see on screen: {joined}"


def find_text_on_screen(query: str) -> str:
    """Check if specific text/phrase appears anywhere on screen."""
    text = read_screen()
    if not text:
        return "I could not read the screen, sir."
    if query.lower() in text.lower():
        # Find the line containing it for context
        for line in text.split("\n"):
            if query.lower() in line.lower():
                return f"Yes, I found '{query}' on screen: {line.strip()}"
        return f"Yes, '{query}' appears on screen, sir."
    return f"I don't see '{query}' anywhere on the current screen, sir."


def read_active_window_region(x1: int, y1: int, x2: int, y2: int) -> str | None:
    """OCR a specific screen region (e.g. an error dialog box)."""
    if not _OCR_OK: return None
    try:
        img = ImageGrab.grab(bbox=(x1, y1, x2, y2))
        text = pytesseract.image_to_string(img).strip()
        return text if text else None
    except Exception as ex:
        logger.warning(f"Region OCR: {ex}")
        return None
