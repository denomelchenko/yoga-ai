"""
Moduł bazy danych — SQLite z migracjami i indeksami.

Użycie:
    from yogaai.database import Database

    db = Database()                     # domyślny plik yogaai_history.db
    db = Database(":memory:")           # baza w pamięci (do testów)
    db = Database("/path/to/file.db")   # własna ścieżka

    db.save_session("Wojownik I", 45, [80, 90, 85])
    sessions = db.get_history(30)
    stats = db.get_stats_by_pose()
    db.clear_history()
    db.close()
"""

import sqlite3
import os
from datetime import datetime
from typing import Optional

DEFAULT_DB_PATH = os.path.join(os.path.dirname(__file__), "..", "..", "yogaai_history.db")

SCHEMA_VERSION = 2

MIGRATIONS = {
    1: """
        CREATE TABLE IF NOT EXISTS sessions (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            date        TEXT NOT NULL,
            pose_name   TEXT NOT NULL,
            duration_s  INTEGER NOT NULL,
            avg_score   INTEGER NOT NULL,
            max_score   INTEGER NOT NULL,
            notes       TEXT DEFAULT ''
        )
    """,
    2: """
        CREATE INDEX IF NOT EXISTS idx_sessions_date ON sessions(date);
        CREATE INDEX IF NOT EXISTS idx_sessions_pose ON sessions(pose_name);
        CREATE INDEX IF NOT EXISTS idx_sessions_score ON sessions(avg_score);
    """,
}


class Database:
    """Klasa bazodanowa z automatycznymi migracjami."""

    def __init__(self, db_path: Optional[str] = None):
        self._db_path = db_path or DEFAULT_DB_PATH
        self._conn: Optional[sqlite3.Connection] = None
        self._init_connection()
        self._migrate()

    def _init_connection(self):
        """Inicjalizuje persistentne połączenie z bazą."""
        if self._conn is None:
            self._conn = sqlite3.connect(self._db_path)
            self._conn.row_factory = sqlite3.Row
            self._conn.execute("PRAGMA journal_mode=WAL")
            self._conn.execute("PRAGMA foreign_keys=ON")

    def _get_conn(self) -> sqlite3.Connection:
        """Zwraca persistentne połączenie."""
        self._init_connection()
        return self._conn

    def _migrate(self):
        """Uruchamia migracje kolejno, śledzi wersję schematu."""
        conn = self._get_conn()
        conn.execute("""
            CREATE TABLE IF NOT EXISTS _meta (
                key   TEXT PRIMARY KEY,
                value TEXT NOT NULL
            )
        """)

        row = conn.execute(
            "SELECT value FROM _meta WHERE key = 'schema_version'"
        ).fetchone()
        current_version = int(row["value"]) if row else 0

        for ver in sorted(MIGRATIONS.keys()):
            if ver > current_version:
                conn.executescript(MIGRATIONS[ver])
                conn.execute(
                    "INSERT OR REPLACE INTO _meta (key, value) VALUES (?, ?)",
                    ("schema_version", str(ver)),
                )
                conn.commit()

    def save_session(
        self,
        pose_name: str,
        duration_s: int,
        scores: list[int],
        notes: str = "",
    ) -> int:
        """Saves a completed session to the database.

        Args:
            pose_name: Name of the pose (e.g. "🧘 Góra (Tadasana)").
            duration_s: Session duration in seconds.
            scores: List of 0-100 scores collected per frame.
            notes: Free-form notes shown in the history view.

        Returns:
            The id of the newly inserted session row.

        Raises:
            ValueError: If ``scores`` is empty.
        """
        if not scores:
            raise ValueError("Scores list cannot be empty")

        avg = int(sum(scores) / len(scores))
        best = max(scores)
        date = datetime.now().strftime("%Y-%m-%d %H:%M")

        conn = self._get_conn()
        cursor = conn.execute(
            "INSERT INTO sessions (date, pose_name, duration_s, avg_score, max_score, notes) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (date, pose_name, duration_s, avg, best, notes),
        )
        conn.commit()
        return cursor.lastrowid

    def get_history(self, limit: int = 50) -> list[dict]:
        """Pobiera ostatnie N sesji, od najnowszej."""
        conn = self._get_conn()
        rows = conn.execute(
            "SELECT * FROM sessions ORDER BY id DESC LIMIT ?", (limit,)
        ).fetchall()
        return [dict(r) for r in rows]

    def get_session(self, session_id: int) -> Optional[dict]:
        """Pobiera jedną sesję po ID."""
        conn = self._get_conn()
        row = conn.execute(
            "SELECT * FROM sessions WHERE id = ?", (session_id,)
        ).fetchone()
        return dict(row) if row else None

    def get_stats_by_pose(self) -> dict:
        """
        Statystyki pogrupowane po pozie.
        { "Wojownik I": {"count": 5, "avg_score": 74, "total_minutes": 12}, ... }
        """
        conn = self._get_conn()
        rows = conn.execute("""
            SELECT
                pose_name,
                COUNT(*)            AS count,
                ROUND(AVG(avg_score)) AS avg_score,
                MAX(avg_score)      AS best_score,
                SUM(duration_s)/60  AS total_minutes
            FROM sessions
            GROUP BY pose_name
            ORDER BY count DESC
        """).fetchall()
        return {r["pose_name"]: dict(r) for r in rows}

    def get_recent_sessions(self, days: int = 7) -> list[dict]:
        """Pobiera sesje z ostatnich N dni."""
        conn = self._get_conn()
        rows = conn.execute("""
            SELECT * FROM sessions
            WHERE date >= date('now', ?)
            ORDER BY id DESC
        """, (f"-{days} days",)).fetchall()
        return [dict(r) for r in rows]

    def delete_session(self, session_id: int) -> bool:
        """Usuwa sesję po ID. Zwraca True jeśli usunięto."""
        conn = self._get_conn()
        cursor = conn.execute(
            "DELETE FROM sessions WHERE id = ?", (session_id,)
        )
        conn.commit()
        return cursor.rowcount > 0

    def clear_history(self):
        """Usuwa całą historię."""
        conn = self._get_conn()
        conn.execute("DELETE FROM sessions")
        conn.commit()

    def session_count(self) -> int:
        """Zwraca liczbę zapisanych sesji."""
        conn = self._get_conn()
        row = conn.execute("SELECT COUNT(*) AS cnt FROM sessions").fetchone()
        return row["cnt"]

    def close(self):
        """Zamyka połączenie."""
        if self._conn:
            self._conn.close()
            self._conn = None


def init_db(db_path: Optional[str] = None):
    """Funkcja pomocnicza — tworzy/aktualizuje bazę (backward compat)."""
    db = Database(db_path)
    db.close()
