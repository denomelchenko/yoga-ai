"""Test GUI resilience: _update_camera must survive exceptions in frame processing.

If process_frame raises (e.g. MediaPipe internal error), the camera loop should
catch the exception and schedule itself again. Otherwise the entire tk mainloop
crashes and the user loses the camera feed.
"""
import sys
import unittest
from unittest.mock import MagicMock, patch
import numpy as np


def _build_app_skeleton():
    """Build a YogaApp instance bypassing __init__ so we control every attribute."""
    # Patch heavy modules BEFORE importing so the test doesn't open a window
    with patch("tkinter.Tk"), \
         patch("tkinter.Frame"), \
         patch("tkinter.Label"), \
         patch("tkinter.ttk.Combobox"), \
         patch("tkinter.Button"):
        sys.path.insert(0, "src")
        from yogaai.main import YogaApp
        app = YogaApp.__new__(YogaApp)

        app.cap = MagicMock()
        app.cap.isOpened.return_value = True
        app.cap.read.return_value = (
            True,
            np.zeros((100, 100, 3), dtype=np.uint8),
        )

        app.engine = MagicMock()
        app.engine.process_frame.side_effect = RuntimeError("MediaPipe crashed")

        app.camera_label = MagicMock()
        app.camera_label.winfo_width.return_value = 800
        app.camera_label.winfo_height.return_value = 600

        app.training_active = True
        app.active_pose = "Some Pose"
        app._video_path = None
        app._photo_ref = None
        app._last_tip = ""
        app.session_scores = []
        app.session_start = 0.0
        app.timer_lbl = MagicMock()
        app.tip_lbl = MagicMock()
        app.root = MagicMock()
        return app


class TestUpdateCameraResilience(unittest.TestCase):
    """The camera loop must never let an exception escape."""

    def test_process_frame_exception_does_not_kill_loop(self):
        """If process_frame throws, _update_camera must catch it and re-schedule."""
        app = _build_app_skeleton()

        # Call _update_camera — must NOT raise
        try:
            app._update_camera()
        except Exception as exc:
            self.fail(
                f"_update_camera leaked an exception: "
                f"{type(exc).__name__}: {exc}"
            )

    def test_process_frame_exception_schedules_next_frame(self):
        """After catching an exception, the loop must call root.after(30, ...)."""
        app = _build_app_skeleton()

        app._update_camera()

        # Even though process_frame raised, root.after must be called exactly once
        app.root.after.assert_called_once()
        args, _kwargs = app.root.after.call_args
        # args[0] = delay in ms, args[1] = callable
        self.assertEqual(args[0], 30)
        self.assertTrue(callable(args[1]))

    def test_cap_closed_does_not_crash(self):
        """If cap is not open, the loop must just schedule itself again."""
        with patch("tkinter.Tk"), patch("tkinter.Frame"), patch("tkinter.Label"), \
             patch("tkinter.ttk.Combobox"), patch("tkinter.Button"):
            sys.path.insert(0, "src")
            from yogaai.main import YogaApp
            app = YogaApp.__new__(YogaApp)
            app.cap = None
            app.root = MagicMock()

        app._update_camera()  # must not crash

        app.root.after.assert_called_once()
