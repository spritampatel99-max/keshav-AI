"""
Keshav Memory Store v2 — Persistent conversation memory
- Chat history stored in SQLite (survives restarts)
- Last 10 turns injected into Ollama context
- User profile, shortcuts, reminders all persisted
"""
import sqlite3, json, time, os, threading, datetime
logger = __import__("logging").getLogger("Keshav.Memory")

_HERE = os.path.dirname(os.path.abspath(__file__))
DB    = os.path.join(_HERE, "jarvis_memory.db")

SCHEMA = """
CREATE TABLE IF NOT EXISTS chat_history(
    id INTEGER PRIMARY KEY, role TEXT, text TEXT, ts REAL);
CREATE TABLE IF NOT EXISTS semantic(
    id INTEGER PRIMARY KEY, category TEXT, key TEXT UNIQUE,
    value TEXT, confidence REAL DEFAULT 1.0, updated REAL);
CREATE TABLE IF NOT EXISTS episodic(
    id INTEGER PRIMARY KEY, summary TEXT, context TEXT,
    outcome TEXT, emotion TEXT DEFAULT 'neutral',
    importance REAL DEFAULT 0.5, ts REAL);
CREATE TABLE IF NOT EXISTS longterm(
    id INTEGER PRIMARY KEY, category TEXT, key TEXT UNIQUE,
    value TEXT, strength REAL DEFAULT 1.0, accessed REAL);
CREATE TABLE IF NOT EXISTS reminders(
    id INTEGER PRIMARY KEY, text TEXT, fire_at REAL,
    notified INTEGER DEFAULT 0, created REAL);
CREATE TABLE IF NOT EXISTS shortcuts(
    id INTEGER PRIMARY KEY, name TEXT UNIQUE, apps TEXT, created REAL);
CREATE TABLE IF NOT EXISTS audit(
    id INTEGER PRIMARY KEY, ts REAL, request TEXT,
    action TEXT, agent TEXT, level INTEGER DEFAULT 1,
    result TEXT, duration_ms INTEGER);
"""

class MemoryStore:
    def __init__(self, db=DB):
        self._lock = threading.Lock()
        self.working: dict = {}
        self.ST_MAX = 40
        os.makedirs(os.path.dirname(db), exist_ok=True)
        self.conn = sqlite3.connect(db, check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        self.conn.executescript(SCHEMA)
        self.conn.commit()
        logger.info(f"Memory store: {db}")

    # ── Chat history (persistent across restarts) ──────────────────────────────
    def chat_add(self, role: str, text: str):
        """Store a conversation turn to SQLite."""
        with self._lock:
            self.conn.execute(
                "INSERT INTO chat_history(role,text,ts) VALUES(?,?,?)",
                (role, text[:2000], time.time()))
            self.conn.commit()
            # Keep only last 200 turns
            self.conn.execute(
                "DELETE FROM chat_history WHERE id NOT IN "
                "(SELECT id FROM chat_history ORDER BY ts DESC LIMIT 200)")
            self.conn.commit()

    def chat_recent(self, n: int = 10) -> list:
        """Get last N conversation turns for Ollama context injection."""
        rows = self.conn.execute(
            "SELECT role,text,ts FROM chat_history ORDER BY ts DESC LIMIT ?",
            (n,)).fetchall()
        return [{"role": r["role"], "text": r["text"], "ts": r["ts"]}
                for r in reversed(rows)]

    def chat_context_for_ollama(self, n: int = 10) -> list:
        """
        Format last N turns as Ollama messages array.
        Injected before the current user message so Ollama has conversation context.
        """
        turns = self.chat_recent(n)
        messages = []
        for t in turns:
            role = "user" if t["role"] == "user" else "assistant"
            messages.append({"role": role, "content": t["text"][:500]})
        return messages

    def chat_search(self, query: str) -> list:
        """Search past conversations."""
        q = f"%{query}%"
        rows = self.conn.execute(
            "SELECT role,text,ts FROM chat_history WHERE text LIKE ? "
            "ORDER BY ts DESC LIMIT 5", (q,)).fetchall()
        return [dict(r) for r in rows]

    # ── Semantic (user facts) ──────────────────────────────────────────────────
    def sem_set(self, cat, key, val, conf=1.0):
        with self._lock:
            self.conn.execute(
                "INSERT INTO semantic(category,key,value,confidence,updated) VALUES(?,?,?,?,?) "
                "ON CONFLICT(key) DO UPDATE SET value=excluded.value,confidence=excluded.confidence,updated=excluded.updated",
                (cat, key, val, conf, time.time()))
            self.conn.commit()

    def sem_get(self, key, default=None):
        r = self.conn.execute("SELECT value FROM semantic WHERE key=?", (key,)).fetchone()
        return r["value"] if r else default

    def sem_cat(self, cat):
        return {r["key"]: r["value"] for r in
                self.conn.execute("SELECT key,value FROM semantic WHERE category=?", (cat,))}

    def sem_all(self): return [dict(r) for r in self.conn.execute("SELECT * FROM semantic")]

    # ── Episodic ───────────────────────────────────────────────────────────────
    def epi_add(self, summary, context="", outcome="", importance=0.5, emotion="neutral"):
        with self._lock:
            self.conn.execute(
                "INSERT INTO episodic(summary,context,outcome,emotion,importance,ts) VALUES(?,?,?,?,?,?)",
                (summary, context, outcome, emotion, importance, time.time()))
            self.conn.commit()

    def epi_recent(self, n=10):
        return [dict(r) for r in self.conn.execute(
            "SELECT * FROM episodic ORDER BY ts DESC LIMIT ?", (n,))]

    def epi_search(self, q):
        p = f"%{q}%"
        return [dict(r) for r in self.conn.execute(
            "SELECT * FROM episodic WHERE summary LIKE ? OR context LIKE ? "
            "ORDER BY importance DESC LIMIT 5", (p, p))]

    # ── Long-term ──────────────────────────────────────────────────────────────
    def lt_set(self, cat, key, val, strength=1.0):
        with self._lock:
            self.conn.execute(
                "INSERT INTO longterm(category,key,value,strength,accessed) VALUES(?,?,?,?,?) "
                "ON CONFLICT(key) DO UPDATE SET value=excluded.value,strength=excluded.strength,accessed=excluded.accessed",
                (cat, key, val, strength, time.time()))
            self.conn.commit()

    def lt_get(self, key, default=None):
        r = self.conn.execute("SELECT value FROM longterm WHERE key=?", (key,)).fetchone()
        return r["value"] if r else default

    # ── Reminders (persist across restarts) ────────────────────────────────────
    def reminder_add(self, text: str, fire_at: float):
        with self._lock:
            self.conn.execute(
                "INSERT INTO reminders(text,fire_at,created) VALUES(?,?,?)",
                (text, fire_at, time.time()))
            self.conn.commit()

    def reminders_pending(self) -> list:
        now = time.time()
        rows = self.conn.execute(
            "SELECT * FROM reminders WHERE notified=0 AND fire_at <= ?", (now,)).fetchall()
        if rows:
            ids = [r["id"] for r in rows]
            with self._lock:
                self.conn.execute(
                    f"UPDATE reminders SET notified=1 WHERE id IN ({','.join('?'*len(ids))})", ids)
                self.conn.commit()
        return [dict(r) for r in rows]

    def reminders_upcoming(self) -> list:
        return [dict(r) for r in self.conn.execute(
            "SELECT * FROM reminders WHERE notified=0 ORDER BY fire_at")]

    # ── Shortcuts ──────────────────────────────────────────────────────────────
    def shortcut_add(self, name: str, apps: list):
        with self._lock:
            self.conn.execute(
                "INSERT INTO shortcuts(name,apps,created) VALUES(?,?,?) "
                "ON CONFLICT(name) DO UPDATE SET apps=excluded.apps",
                (name, json.dumps(apps), time.time()))
            self.conn.commit()

    def shortcut_get(self, name: str) -> list:
        r = self.conn.execute("SELECT apps FROM shortcuts WHERE LOWER(name)=LOWER(?)", (name,)).fetchone()
        return json.loads(r["value"]) if r else []

    def shortcuts_all(self) -> dict:
        return {r["name"]: json.loads(r["apps"])
                for r in self.conn.execute("SELECT name,apps FROM shortcuts")}

    # ── Audit ──────────────────────────────────────────────────────────────────
    def audit(self, request, action, agent, level=1, result="ok", ms=0):
        with self._lock:
            self.conn.execute(
                "INSERT INTO audit(ts,request,action,agent,level,result,duration_ms) VALUES(?,?,?,?,?,?,?)",
                (time.time(), request, action, agent, level, result, ms))
            self.conn.commit()

    def audit_recent(self, n=20):
        return [dict(r) for r in self.conn.execute(
            "SELECT * FROM audit ORDER BY ts DESC LIMIT ?", (n,))]

    # ── Working memory (RAM only) ──────────────────────────────────────────────
    def w_set(self, k, v):
        with self._lock: self.working[k] = v
    def w_get(self, k, d=None): return self.working.get(k, d)
    def w_clear(self):
        with self._lock: self.working.clear()

    # ── User profile shortcuts ─────────────────────────────────────────────────
    @property
    def user_name(self) -> str:
        return self.sem_get("user_name", "sir")

    def set_name(self, name: str):
        self.sem_set("user", "user_name", name)

    @property
    def wake_count(self) -> int:
        return int(self.lt_get("wake_count", "0"))

    def inc_wake(self):
        self.lt_set("system", "wake_count", str(self.wake_count + 1))

    def summarize(self) -> dict:
        c = self.conn
        chat = c.execute("SELECT COUNT(*) FROM chat_history").fetchone()[0]
        return {
            "chat_history": chat,
            "semantic":     c.execute("SELECT COUNT(*) FROM semantic").fetchone()[0],
            "episodic":     c.execute("SELECT COUNT(*) FROM episodic").fetchone()[0],
            "longterm":     c.execute("SELECT COUNT(*) FROM longterm").fetchone()[0],
            "reminders":    c.execute("SELECT COUNT(*) FROM reminders WHERE notified=0").fetchone()[0],
            "shortcuts":    c.execute("SELECT COUNT(*) FROM shortcuts").fetchone()[0],
            "audit":        c.execute("SELECT COUNT(*) FROM audit").fetchone()[0],
        }

    def export_json(self) -> str:
        return json.dumps({
            "chat_recent":  self.chat_recent(50),
            "semantic":     self.sem_all(),
            "episodic":     self.epi_recent(50),
        }, indent=2, ensure_ascii=False, default=str)

    def close(self): self.conn.close()

_mem = None
def get_memory() -> MemoryStore:
    global _mem
    if _mem is None: _mem = MemoryStore()
    return _mem
