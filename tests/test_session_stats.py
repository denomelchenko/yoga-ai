"""Test that session_scores stores ALL frames, not just the last 100.

The code in _update_ui_from_result caps session_scores at 100 frames, which
means avg/max score in save_session() is computed only on the last 100
frames rather than the full session. The cap must be removed so statistics
are accurate.
"""
import sys
from unittest.mock import patch, MagicMock


def test_session_scores_not_capped_to_100():
    """Calling _update_ui_from_result 200 times must yield 200 scores, not 100."""
    with patch("tkinter.Tk"), patch("tkinter.Frame"), patch("tkinter.Label"), \
         patch("tkinter.ttk.Combobox"), patch("tkinter.Button"), \
         patch("tkinter.StringVar"):
        sys.path.insert(0, "src")
        from yogaai.main import YogaApp
        app = YogaApp.__new__(YogaApp)
        app.session_scores = []
        app._last_tip = ""
        app.score_var = MagicMock()
        app.score_lbl = MagicMock()
        app.tip_lbl = MagicMock()
        app.voice = MagicMock()
        app.angles_frame = MagicMock()
        result = {
            "score": 80,
            "tip": "OK",
            "frame": MagicMock(),
            "joint_angles": {},
        }
        for _ in range(200):
            app._update_ui_from_result(result)

        assert len(app.session_scores) == 200, (
            f"session_scores must keep all 200 frames, got "
            f"{len(app.session_scores)} (cap to 100 was not removed)"
        )
