"""Edge-case tests for the Database class.

Covers: extreme scores, unicode names, zero duration, and that multiple
Database instances are isolated (don't share a connection).
"""
import sys


def test_save_session_with_max_int_score():
    """Score 100 should not cause overflow or rounding errors."""
    sys.path.insert(0, "src")
    from yogaai.database import Database
    db = Database(":memory:")
    sid = db.save_session("Test", 10, [100, 100, 100])
    row = db.get_session(sid)
    assert row["max_score"] == 100
    assert row["avg_score"] == 100
    db.close()


def test_save_session_with_unicode_pose_name():
    """Unicode (emoji + Polish) names must round-trip correctly."""
    sys.path.insert(0, "src")
    from yogaai.database import Database
    db = Database(":memory:")
    name = "🧘 Pozycja Testowa (ąęćłńóśźż)"
    sid = db.save_session(name, 30, [80, 90, 85])
    row = db.get_session(sid)
    assert row["pose_name"] == name
    db.close()


def test_save_session_with_zero_duration():
    """Duration 0 should save without error."""
    sys.path.insert(0, "src")
    from yogaai.database import Database
    db = Database(":memory:")
    sid = db.save_session("Quick", 0, [80])
    row = db.get_session(sid)
    assert row["duration_s"] == 0
    db.close()


def test_save_session_with_empty_scores_raises():
    """Empty scores list must raise ValueError (caller bug guard)."""
    sys.path.insert(0, "src")
    from yogaai.database import Database
    db = Database(":memory:")
    try:
        db.save_session("Bad", 5, [])
        assert False, "should have raised ValueError"
    except ValueError:
        pass
    db.close()


def test_in_memory_databases_are_isolated():
    """Two in-memory databases must not share data."""
    sys.path.insert(0, "src")
    from yogaai.database import Database
    a = Database(":memory:")
    b = Database(":memory:")
    a.save_session("A only", 5, [80])
    assert a.session_count() == 1
    assert b.session_count() == 0
    a.close()
    b.close()


def test_clear_history_removes_all_sessions():
    """clear_history() should drop every row, not just the first."""
    sys.path.insert(0, "src")
    from yogaai.database import Database
    db = Database(":memory:")
    for i in range(10):
        db.save_session(f"pose {i}", 5, [80])
    assert db.session_count() == 10
    db.clear_history()
    assert db.session_count() == 0
    db.close()


def test_delete_session_returns_true_for_existing():
    """delete_session must return True when a row is deleted."""
    sys.path.insert(0, "src")
    from yogaai.database import Database
    db = Database(":memory:")
    sid = db.save_session("X", 5, [80])
    assert db.delete_session(sid) is True
    assert db.session_count() == 0
    db.close()


def test_delete_session_returns_false_for_missing():
    """delete_session must return False when the id doesn't exist."""
    sys.path.insert(0, "src")
    from yogaai.database import Database
    db = Database(":memory:")
    assert db.delete_session(99999) is False
    db.close()
