"""Test that matplotlib's Agg backend is active before pyplot is used.

matplotlib's use() only takes effect when called BEFORE matplotlib.pyplot is
imported (and used). If a user calls a matplotlib-using method in YogaApp
while a different backend is active, it can crash on headless systems.

The fix: set the backend at the top of main.py as a module-level statement
(not inside a function), so it runs before any class is instantiated.
"""
import sys
import importlib


def test_matplotlib_use_at_module_level_in_main():
    """matplotlib.use('Agg') must be at module level, not inside a function."""
    with open("src/yogaai/main.py") as f:
        source = f.read()

    # Find the matplotlib.use() call line and check its indentation
    for line in source.splitlines():
        if "matplotlib.use" in line:
            # Indented lines (4+ spaces) are inside functions
            assert not line.startswith("    "), (
                f"matplotlib.use() must be at module level, not inside a "
                f"function. Found: {line!r}"
            )
            assert not line.startswith("\t"), (
                f"matplotlib.use() must be at module level (no leading tab). "
                f"Found: {line!r}"
            )
            # Also: it must use the 'Agg' backend (headless-safe)
            assert "Agg" in line, f"Backend should be Agg: {line!r}"
            return
    assert False, "matplotlib.use() not found in main.py"


def test_matplotlib_use_runs_before_mainloop_starts():
    """Loading main.py as a module must result in Agg being the active backend.

    This proves use() was called at import time, not deferred to function call.
    """
    # Force a fresh import
    if "yogaai.main" in sys.modules:
        del sys.modules["yogaai.main"]

    import matplotlib
    # Importing main.py should have triggered use("Agg")
    importlib.import_module("yogaai.main")

    backend = matplotlib.get_backend()
    assert backend == "Agg", (
        f"Expected Agg backend after importing yogaai.main, got {backend!r}"
    )
