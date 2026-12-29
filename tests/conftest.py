import pytest

from yogaai.database import Database


@pytest.fixture
def mem_db():
    database = Database(":memory:")
    yield database
    database.close()
