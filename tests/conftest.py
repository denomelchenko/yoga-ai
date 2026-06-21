"""Wspólne fixtures do testów YogaAI."""

import sys
import os
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))


@pytest.fixture
def tmp_db(tmp_path):
    """Fixture tworzący tymczasową bazę danych w pamięci."""
    from yogaai.database import Database
    db_path = str(tmp_path / "test_yogaai.db")
    database = Database(db_path)
    yield database
    database.close()


@pytest.fixture
def mem_db():
    """Fixture tworzący bazę danych w pamięci (szybsza)."""
    from yogaai.database import Database
    database = Database(":memory:")
    yield database
    database.close()
