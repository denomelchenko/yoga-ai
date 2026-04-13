# database.py
# Zarządza bazą danych SQLite — historią treningów.
# SQLite jest wbudowane w Python, nie trzeba nic instalować.

import sqlite3
import os
from datetime import datetime

DB_PATH = os.path.join(os.path.dirname(__file__), "yogaai_history.db")


def _connect():
    """Zwraca połączenie z bazą. Tworzy plik jeśli nie istnieje."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row   # wiersze jako słowniki
    return conn


def init_db():
    """Tworzy tabele przy pierwszym uruchomieniu."""
    with _connect() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS sessions (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                date        TEXT NOT NULL,
                pose_name   TEXT NOT NULL,
                duration_s  INTEGER NOT NULL,   -- czas trwania w sekundach
                avg_score   INTEGER NOT NULL,   -- średni score 0-100
                max_score   INTEGER NOT NULL,   -- najlepszy score w sesji
                notes       TEXT DEFAULT ''
            )
        """)
        conn.commit()


def save_session(pose_name: str, duration_s: int, scores: list[int], notes: str = ""):
    """
    Zapisuje zakończoną sesję do bazy.

    Args:
        pose_name:  nazwa pozy
        duration_s: ile sekund trwał trening
        scores:     lista wyników (0-100) zbieranych co klatkę
        notes:      opcjonalne notatki (np. wygenerowane przez AI)
    """
    if not scores:
        return

    avg = int(sum(scores) / len(scores))
    best = max(scores)
    date = datetime.now().strftime("%Y-%m-%d %H:%M")

    with _connect() as conn:
        conn.execute(
            "INSERT INTO sessions (date, pose_name, duration_s, avg_score, max_score, notes) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (date, pose_name, duration_s, avg, best, notes),
        )
        conn.commit()


def get_history(limit: int = 50) -> list[dict]:
    """Pobiera ostatnie N sesji, od najnowszej."""
    with _connect() as conn:
        rows = conn.execute(
            "SELECT * FROM sessions ORDER BY id DESC LIMIT ?", (limit,)
        ).fetchall()
    return [dict(r) for r in rows]


def get_stats_by_pose() -> dict:
    """
    Zwraca statystyki pogrupowane po pozie.
    { "Wojownik I": {"count": 5, "avg_score": 74, "total_minutes": 12}, ... }
    """
    with _connect() as conn:
        rows = conn.execute("""
            SELECT
                pose_name,
                COUNT(*)            AS count,
                AVG(avg_score)      AS avg_score,
                SUM(duration_s)/60  AS total_minutes
            FROM sessions
            GROUP BY pose_name
            ORDER BY count DESC
        """).fetchall()
    return {r["pose_name"]: dict(r) for r in rows}


def clear_history():
    """Usuwa całą historię (do testów)."""
    with _connect() as conn:
        conn.execute("DELETE FROM sessions")
        conn.commit()
