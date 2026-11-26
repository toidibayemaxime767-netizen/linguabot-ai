"""User Profile Service (Table 3.1): learner profiles, sessions, interactions, knowledge state.

Scaled-down version of the PostgreSQL + Redis design of Chapter 3: a single SQLite file
(data/linguabot.db). Only anonymous random identifiers are stored (no personal data).
"""
import json
import os
import sqlite3
import uuid
from contextlib import contextmanager
from datetime import datetime

DB_PATH = os.getenv("LINGUABOT_DB", os.path.join("data", "linguabot.db"))

SCHEMA = """
CREATE TABLE IF NOT EXISTS learners (id TEXT PRIMARY KEY, created_at TEXT, start_level TEXT);
CREATE TABLE IF NOT EXISTS sessions (
    id TEXT PRIMARY KEY, learner_id TEXT, started_at TEXT, ended_at TEXT,
    level_start TEXT, level_end TEXT, dm_state TEXT, pending_item TEXT);
CREATE TABLE IF NOT EXISTS interactions (
    id INTEGER PRIMARY KEY AUTOINCREMENT, session_id TEXT, learner_id TEXT, ts TEXT,
    mode TEXT, item_type TEXT, skill TEXT, level TEXT, prompt TEXT, response TEXT,
    correct INTEGER, source TEXT, latency_s REAL, errors TEXT);
CREATE TABLE IF NOT EXISTS knowledge_state (
    learner_id TEXT, skill TEXT, p_known REAL, n_obs INTEGER, updated_at TEXT,
    PRIMARY KEY (learner_id, skill));
CREATE TABLE IF NOT EXISTS word_progress (
    learner_id TEXT, french TEXT, seen INTEGER DEFAULT 0, attempts INTEGER DEFAULT 0,
    correct INTEGER DEFAULT 0, last_seen TEXT, PRIMARY KEY (learner_id, french));
"""


def _now():
    return datetime.now().isoformat(timespec="seconds")


@contextmanager
def _conn():
    folder = os.path.dirname(DB_PATH)
    if folder:
        os.makedirs(folder, exist_ok=True)
    con = sqlite3.connect(DB_PATH, timeout=15)
    con.row_factory = sqlite3.Row
    try:
        yield con
        con.commit()
    finally:
        con.close()


def init_db():
    with _conn() as c:
        c.executescript(SCHEMA)


# ---------------------------------------------------------------- learners / sessions
def create_learner(start_level="A1"):
    lid = "L" + uuid.uuid4().hex[:8]
    with _conn() as c:
        c.execute("INSERT INTO learners VALUES (?, ?, ?)", (lid, _now(), start_level))
    return lid


def get_learner(learner_id):
    with _conn() as c:
        row = c.execute("SELECT * FROM learners WHERE id = ?", (learner_id,)).fetchone()
    return dict(row) if row else None


def create_session(learner_id, level, dm_state):
    sid = "S" + uuid.uuid4().hex[:8]
    with _conn() as c:
        c.execute("INSERT INTO sessions (id, learner_id, started_at, level_start, dm_state, pending_item) "
                  "VALUES (?, ?, ?, ?, ?, NULL)", (sid, learner_id, _now(), level, json.dumps(dm_state)))
    return sid


def get_session(session_id):
    with _conn() as c:
        row = c.execute("SELECT * FROM sessions WHERE id = ?", (session_id,)).fetchone()
    if not row:
        return None
    s = dict(row)
    s["dm_state"] = json.loads(s["dm_state"]) if s["dm_state"] else None
    s["pending_item"] = json.loads(s["pending_item"]) if s["pending_item"] else None
    return s


def set_dm_state(session_id, dm_state):
    with _conn() as c:
        c.execute("UPDATE sessions SET dm_state = ? WHERE id = ?", (json.dumps(dm_state), session_id))


def set_pending(session_id, item):
    with _conn() as c:
        c.execute("UPDATE sessions SET pending_item = ? WHERE id = ?",
                  (json.dumps(item) if item else None, session_id))


def end_session(session_id, level_end):
    with _conn() as c:
        c.execute("UPDATE sessions SET ended_at = COALESCE(ended_at, ?), level_end = ? WHERE id = ?",
                  (_now(), level_end, session_id))


# ---------------------------------------------------------------- knowledge state
def get_knowledge_state(learner_id):
    with _conn() as c:
        rows = c.execute("SELECT skill, p_known, n_obs FROM knowledge_state WHERE learner_id = ?",
                         (learner_id,)).fetchall()
    return {r["skill"]: {"p": r["p_known"], "n": r["n_obs"]} for r in rows}


def save_knowledge_state(learner_id, skill, p, n):
    with _conn() as c:
        c.execute("INSERT OR REPLACE INTO knowledge_state VALUES (?, ?, ?, ?, ?)",
                  (learner_id, skill, float(p), int(n), _now()))


# ---------------------------------------------------------------- interactions
def log_interaction(session_id, learner_id, mode, item_type, skill, level, prompt, response,
                    correct=None, source="", latency_s=None, errors=""):
    with _conn() as c:
        cur = c.execute(
            "INSERT INTO interactions (session_id, learner_id, ts, mode, item_type, skill, level, prompt, "
            "response, correct, source, latency_s, errors) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (session_id, learner_id, _now(), mode, item_type, skill, level, prompt, response,
             None if correct is None else int(bool(correct)), source, latency_s, errors))
        return cur.lastrowid


def history(learner_id, limit=50):
    with _conn() as c:
        rows = c.execute("SELECT * FROM interactions WHERE learner_id = ? ORDER BY id DESC LIMIT ?",
                         (learner_id, limit)).fetchall()
    return [dict(r) for r in rows]


def session_stats(session_id):
    """Number of scored lesson answers and how many were correct."""
    with _conn() as c:
        row = c.execute("SELECT COUNT(*) AS n, COALESCE(SUM(correct), 0) AS ok FROM interactions "
                        "WHERE session_id = ? AND mode = 'answer' AND correct IS NOT NULL",
                        (session_id,)).fetchone()
    return {"answered": row["n"], "correct": row["ok"]}


# ---------------------------------------------------------------- word progress
def record_word(learner_id, french, attempted=False, correct=None):
    with _conn() as c:
        c.execute("INSERT OR IGNORE INTO word_progress (learner_id, french) VALUES (?, ?)", (learner_id, french))
        if attempted:
            c.execute("UPDATE word_progress SET attempts = attempts + 1, correct = correct + ?, last_seen = ? "
                      "WHERE learner_id = ? AND french = ?", (1 if correct else 0, _now(), learner_id, french))
        else:
            c.execute("UPDATE word_progress SET seen = seen + 1, last_seen = ? "
                      "WHERE learner_id = ? AND french = ?", (_now(), learner_id, french))


def weak_words(learner_id, limit=20):
    """Words answered incorrectly at least once, with accuracy below 70%."""
    with _conn() as c:
        rows = c.execute("SELECT french FROM word_progress WHERE learner_id = ? AND attempts > 0 "
                         "AND correct < attempts AND (1.0 * correct / attempts) < 0.7 "
                         "ORDER BY last_seen DESC LIMIT ?", (learner_id, limit)).fetchall()
    return [r["french"] for r in rows]


def word_summary(learner_id):
    with _conn() as c:
        total = c.execute("SELECT COUNT(*) FROM word_progress WHERE learner_id = ?", (learner_id,)).fetchone()[0]
        mastered = c.execute("SELECT COUNT(*) FROM word_progress WHERE learner_id = ? AND attempts >= 2 "
                             "AND (1.0 * correct / attempts) >= 0.8", (learner_id,)).fetchone()[0]
    return {"words_met": total, "words_mastered": mastered}


# ---------------------------------------------------------------- analytics (instructor view)
def analytics():
    with _conn() as c:
        one = lambda q: c.execute(q).fetchone()[0]  # noqa: E731
        sessions = one("SELECT COUNT(*) FROM sessions")
        answers = one("SELECT COUNT(*) FROM interactions WHERE correct IS NOT NULL")
        return {
            "learners": one("SELECT COUNT(*) FROM learners"),
            "sessions": sessions,
            "completed_sessions": one("SELECT COUNT(*) FROM sessions WHERE ended_at IS NOT NULL"),
            "interactions": one("SELECT COUNT(*) FROM interactions"),
            "scored_answers": answers,
            "by_mode": {r["mode"]: r["n"] for r in c.execute(
                "SELECT mode, COUNT(*) AS n FROM interactions GROUP BY mode")},
            "accuracy_by_skill": {r["skill"]: {"answers": r["n"], "accuracy": round(r["acc"], 3)} for r in c.execute(
                "SELECT skill, COUNT(*) AS n, AVG(correct) AS acc FROM interactions "
                "WHERE correct IS NOT NULL GROUP BY skill")},
            "avg_latency_s_by_source": {r["source"]: round(r["lat"], 3) for r in c.execute(
                "SELECT source, AVG(latency_s) AS lat FROM interactions "
                "WHERE latency_s IS NOT NULL AND source != '' GROUP BY source")},
        }
