"""Test default DB path — critical regression guard.

The path was pointing 4 levels up from src/yogaai/database.py which lands
outside the project (e.g. /Users/denys/Downloads/). It must point to the
project root so the user's history DB is created in the expected location.
"""
import os
from pathlib import Path


def test_default_db_path_in_project_root():
    """DEFAULT_DB_PATH must resolve inside the project root, not Downloads/."""
    from yogaai.database import DEFAULT_DB_PATH

    abs_path = Path(DEFAULT_DB_PATH).resolve()
    # Must end in the canonical filename
    assert abs_path.name == "yogaai_history.db", (
        f"Expected filename yogaai_history.db, got {abs_path.name}"
    )

    # Project root: this test file lives at <root>/tests/test_database_path.py
    # so the project root is the parent of the tests/ dir.
    project_root = Path(__file__).resolve().parent.parent
    try:
        abs_path.relative_to(project_root)
        in_project = True
    except ValueError:
        in_project = False
    assert in_project, f"DB path {abs_path} is NOT inside project root {project_root}"


def test_default_db_path_parent_is_writable():
    """The parent directory of the DB must be writable so the DB can be created."""
    from yogaai.database import DEFAULT_DB_PATH

    parent = Path(DEFAULT_DB_PATH).parent
    assert parent.exists(), f"Parent dir {parent} does not exist"
    assert os.access(parent, os.W_OK), f"Parent dir {parent} is not writable"
