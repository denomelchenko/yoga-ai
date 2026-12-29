from pathlib import Path

import pytest

from yogaai.database import DEFAULT_DB_PATH, Database


class TestDatabaseInit:
    def test_creates_database_file(self, tmp_path):
        db_path = str(tmp_path / "test.db")
        db = Database(db_path)
        assert (tmp_path / "test.db").exists()
        db.close()

    def test_creates_tables(self, mem_db):
        result = mem_db._get_conn().execute(
            "SELECT name FROM sqlite_master WHERE type='table'"
        ).fetchall()
        table_names = [r["name"] for r in result]
        assert "sessions" in table_names
        assert "_meta" in table_names

    def test_schema_version_stored(self, mem_db):
        row = mem_db._get_conn().execute(
            "SELECT value FROM _meta WHERE key = 'schema_version'"
        ).fetchone()
        assert row is not None
        assert int(row["value"]) >= 1

    def test_creates_indexes(self, mem_db):
        result = mem_db._get_conn().execute(
            "SELECT name FROM sqlite_master WHERE type='index' AND tbl_name='sessions'"
        ).fetchall()
        index_names = [r["name"] for r in result]
        assert "idx_sessions_date" in index_names
        assert "idx_sessions_pose" in index_names
        assert "idx_sessions_score" in index_names


class TestSaveSession:
    def test_save_session_returns_id(self, mem_db):
        session_id = mem_db.save_session("Wojownik I", 30, [80, 90, 85])
        assert session_id is not None
        assert session_id >= 1

    def test_save_session_stores_correctly(self, mem_db):
        session_id = mem_db.save_session("Kobra", 45, [70, 80, 90])
        session = mem_db.get_session(session_id)
        assert session is not None
        assert session["pose_name"] == "Kobra"
        assert session["duration_s"] == 45
        assert session["avg_score"] == 80
        assert session["max_score"] == 90

    def test_save_session_with_notes(self, mem_db):
        session_id = mem_db.save_session("Drzewo", 20, [95], notes="Świetna sesja")
        session = mem_db.get_session(session_id)
        assert session["notes"] == "Świetna sesja"

    def test_save_empty_scores_raises(self, mem_db):
        with pytest.raises(ValueError, match="empty"):
            mem_db.save_session("Test", 10, [])

    def test_save_single_score(self, mem_db):
        session_id = mem_db.save_session("Test", 5, [100])
        session = mem_db.get_session(session_id)
        assert session["avg_score"] == 100
        assert session["max_score"] == 100


class TestGetHistory:
    def test_empty_history(self, mem_db):
        history = mem_db.get_history()
        assert history == []

    def test_history_returns_newest_first(self, mem_db):
        mem_db.save_session("A", 10, [50])
        mem_db.save_session("B", 10, [60])
        mem_db.save_session("C", 10, [70])
        history = mem_db.get_history()
        assert len(history) == 3
        assert history[0]["pose_name"] == "C"
        assert history[2]["pose_name"] == "A"

    def test_history_limit(self, mem_db):
        for i in range(10):
            mem_db.save_session(f"Pose {i}", 10, [50])
        history = mem_db.get_history(5)
        assert len(history) == 5

    def test_history_contains_all_fields(self, mem_db):
        mem_db.save_session("Test", 30, [80, 90])
        history = mem_db.get_history(1)
        row = history[0]
        assert "id" in row
        assert "date" in row
        assert "pose_name" in row
        assert "duration_s" in row
        assert "avg_score" in row
        assert "max_score" in row
        assert "notes" in row


class TestGetSession:
    def test_get_existing_session(self, mem_db):
        sid = mem_db.save_session("Test", 20, [75])
        session = mem_db.get_session(sid)
        assert session is not None
        assert session["id"] == sid

    def test_get_nonexistent_session(self, mem_db):
        session = mem_db.get_session(99999)
        assert session is None


class TestDeleteSession:
    def test_delete_existing(self, mem_db):
        sid = mem_db.save_session("Test", 10, [50])
        assert mem_db.delete_session(sid) is True
        assert mem_db.get_session(sid) is None

    def test_delete_nonexistent(self, mem_db):
        assert mem_db.delete_session(99999) is False


class TestStatsByPose:
    def test_empty_stats(self, mem_db):
        stats = mem_db.get_stats_by_pose()
        assert stats == {}

    def test_stats_grouping(self, mem_db):
        mem_db.save_session("Wojownik I", 30, [80])
        mem_db.save_session("Wojownik I", 30, [90])
        mem_db.save_session("Kobra", 20, [70])
        stats = mem_db.get_stats_by_pose()
        assert stats["Wojownik I"]["count"] == 2
        assert stats["Wojownik I"]["avg_score"] == 85
        assert stats["Kobra"]["count"] == 1

    def test_stats_best_score(self, mem_db):
        mem_db.save_session("Test", 10, [50])
        mem_db.save_session("Test", 10, [95])
        stats = mem_db.get_stats_by_pose()
        assert stats["Test"]["best_score"] == 95


class TestSessionCount:
    def test_count_empty(self, mem_db):
        assert mem_db.session_count() == 0

    def test_count_after_inserts(self, mem_db):
        mem_db.save_session("A", 10, [50])
        mem_db.save_session("B", 10, [60])
        assert mem_db.session_count() == 2


class TestClearHistory:
    def test_clear(self, mem_db):
        mem_db.save_session("A", 10, [50])
        mem_db.save_session("B", 10, [60])
        mem_db.clear_history()
        assert mem_db.session_count() == 0


class TestMigrations:
    def test_idempotent_migration(self, tmp_path):
        db_path = str(tmp_path / "test.db")
        db1 = Database(db_path)
        db1.save_session("A", 10, [50])
        db1.close()

        db2 = Database(db_path)
        sessions = db2.get_history()
        assert len(sessions) == 1
        assert sessions[0]["pose_name"] == "A"
        db2.close()

    def test_in_memory_db_isolation(self):
        db1 = Database(":memory:")
        db1.save_session("A", 10, [50])
        db1.close()

        db2 = Database(":memory:")
        assert db2.session_count() == 0
        db2.close()


class TestEdgeCases:
    def test_unicode_pose_name_round_trips(self, mem_db):
        name = "Pozycja testowa (ąęćłńóśźż)"
        sid = mem_db.save_session(name, 30, [80])
        assert mem_db.get_session(sid)["pose_name"] == name

    def test_zero_duration(self, mem_db):
        sid = mem_db.save_session("Quick", 0, [80])
        assert mem_db.get_session(sid)["duration_s"] == 0


def test_emoji_prefixes_are_removed_from_old_history(tmp_path):
    path = str(tmp_path / "old.db")
    db = Database(path)
    old_names = ["\U0001F9D8 Góra (Tadasana)", "\u2694\ufe0f Wojownik I (Virabhadrasana I)",
                 "\U0001F333 Drzewo (Vrksasana)"]
    for name in old_names:
        db.save_session(name, 10, [50])
    db._get_conn().execute("UPDATE _meta SET value = '2' WHERE key = 'schema_version'")
    db._get_conn().commit()
    db.close()

    db = Database(path)
    names = sorted(row["pose_name"] for row in db.get_history())
    db.close()
    assert names == ["Drzewo (Vrksasana)", "Góra (Tadasana)",
                     "Wojownik I (Virabhadrasana I)"]


def test_default_db_lives_in_project_root():
    project_root = Path(__file__).resolve().parent.parent
    assert Path(DEFAULT_DB_PATH).resolve() == project_root / "yogaai_history.db"


def test_pose_stats_report_the_best_session_average(mem_db):
    mem_db.save_session("Drzewo", 10, [20, 100])
    assert mem_db.get_stats_by_pose()["Drzewo"]["best_score"] == 60
