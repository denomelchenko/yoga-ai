import os
import sqlite3
from datetime import datetime

DEFAULT_DB_PATH = os.path.join(os.path.dirname(__file__), "..", "..", "yogaai_history.db")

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
    # pose names used to start with an emoji; strip it so old history
    # still groups with new sessions
    3: """
        UPDATE sessions SET pose_name = substr(pose_name, instr(pose_name, ' ') + 1)
        WHERE pose_name LIKE '\U0001F9D8 %'
           OR pose_name LIKE '\u2694\ufe0f %'
           OR pose_name LIKE '\U0001F333 %';
    """,
}


class Database:
    """Training history in SQLite. The schema is migrated on open."""

    def __init__(self, db_path: str | None = None):
        self._db_path = db_path or DEFAULT_DB_PATH
        self._conn: sqlite3.Connection | None = None
        self._migrate()

    def _get_conn(self) -> sqlite3.Connection:
        if self._conn is None:
            self._conn = sqlite3.connect(self._db_path)
            self._conn.row_factory = sqlite3.Row
            self._conn.execute("PRAGMA journal_mode=WAL")
        return self._conn

    def _migrate(self):
        conn = self._get_conn()
        conn.execute("""
            CREATE TABLE IF NOT EXISTS _meta (
                key   TEXT PRIMARY KEY,
                value TEXT NOT NULL
            )
        """)
        row = conn.execute("SELECT value FROM _meta WHERE key = 'schema_version'").fetchone()
        current = int(row["value"]) if row else 0

        for version in sorted(MIGRATIONS):
            if version > current:
                conn.executescript(MIGRATIONS[version])
                conn.execute(
                    "INSERT OR REPLACE INTO _meta (key, value) VALUES ('schema_version', ?)",
                    (str(version),),
                )
                conn.commit()

    def save_session(
        self,
        pose_name: str,
        duration_s: int,
        scores: list[int],
        notes: str = "",
    ) -> int:
        """Store a finished session and return its id.

        scores holds one 0-100 value per analysed frame and must not be empty.
        """
        if not scores:
            raise ValueError("Scores list cannot be empty")

        cursor = self._get_conn().execute(
            "INSERT INTO sessions (date, pose_name, duration_s, avg_score, max_score, notes) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (datetime.now().strftime("%Y-%m-%d %H:%M"), pose_name, duration_s,
             int(sum(scores) / len(scores)), max(scores), notes),
        )
        self._get_conn().commit()
        return cursor.lastrowid

    def get_history(self, limit: int = 50) -> list[dict]:
        rows = self._get_conn().execute(
            "SELECT * FROM sessions ORDER BY id DESC LIMIT ?", (limit,)
        ).fetchall()
        return [dict(r) for r in rows]

    def get_session(self, session_id: int) -> dict | None:
        row = self._get_conn().execute(
            "SELECT * FROM sessions WHERE id = ?", (session_id,)
        ).fetchone()
        return dict(row) if row else None

    def get_stats_by_pose(self) -> dict:
        """{pose name: {count, avg_score, best_score, total_minutes}}"""
        rows = self._get_conn().execute("""
            SELECT
                pose_name,
                COUNT(*)              AS count,
                ROUND(AVG(avg_score)) AS avg_score,
                MAX(avg_score)        AS best_score,
                SUM(duration_s) / 60  AS total_minutes
            FROM sessions
            GROUP BY pose_name
            ORDER BY count DESC
        """).fetchall()
        return {r["pose_name"]: dict(r) for r in rows}

    def delete_session(self, session_id: int) -> bool:
        cursor = self._get_conn().execute("DELETE FROM sessions WHERE id = ?", (session_id,))
        self._get_conn().commit()
        return cursor.rowcount > 0

    def clear_history(self):
        self._get_conn().execute("DELETE FROM sessions")
        self._get_conn().commit()

    def session_count(self) -> int:
        return self._get_conn().execute("SELECT COUNT(*) FROM sessions").fetchone()[0]

    def close(self):
        if self._conn:
            self._conn.close()
            self._conn = None
