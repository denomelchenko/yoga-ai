import tkinter as tk
from unittest.mock import MagicMock, patch

import numpy as np
import pytest

from yogaai.history_window import HistoryWindow
from yogaai.main import YogaApp


def make_app():
    """YogaApp without __init__, so no window, camera or voice thread."""
    app = YogaApp.__new__(YogaApp)
    for name in ("root", "camera", "engine", "voice", "camera_label", "timer_lbl",
                 "tip_lbl", "score_var", "score_lbl", "angles_frame"):
        setattr(app, name, MagicMock())
    app.camera_label.winfo_width.return_value = 800
    app.camera_label.winfo_height.return_value = 600
    app.camera.is_opened.return_value = True
    app.camera.read.return_value = (True, np.zeros((100, 100, 3), dtype=np.uint8))
    app.training_active = False
    app.active_pose = "Some pose"
    app.session_start = 0.0
    app.session_scores = []
    app._video_path = None
    app._photo_ref = None
    app._last_tip = None
    app._angle_rows = {}
    return app


def test_camera_loop_survives_a_processing_error():
    app = make_app()
    app.training_active = True
    app.engine.process_frame.side_effect = RuntimeError("MediaPipe crashed")

    with patch("yogaai.main.ImageTk"):
        app._update_camera()

    app.root.after.assert_called_once_with(30, app._update_camera)


def test_camera_loop_keeps_running_without_a_camera():
    app = make_app()
    app.camera.is_opened.return_value = False
    app._update_camera()
    app.root.after.assert_called_once()


def test_video_file_is_not_mirrored():
    app = make_app()
    app._video_path = "clip.mp4"
    frame = np.zeros((10, 10, 3), dtype=np.uint8)
    frame[:, :5] = 255
    app.camera.read.return_value = (True, frame)

    with patch("yogaai.main.ImageTk") as image_tk:
        app._update_camera()

    shown = np.array(image_tk.PhotoImage.call_args.args[0])
    assert shown[0, 0, 0] == 255
    assert shown[0, -1, 0] == 0


def test_every_frame_score_is_kept():
    app = make_app()
    result = {"score": 80, "tip": "OK", "joint_angles": {}}
    for _ in range(200):
        app._update_ui_from_result(result)
    assert len(app.session_scores) == 200


@pytest.fixture
def tk_root():
    try:
        root = tk.Tk()
    except tk.TclError:
        pytest.skip("no display")
    root.withdraw()
    yield root
    root.destroy()


def test_history_deletes_exactly_the_selected_row(tk_root, mem_db):
    ids = [mem_db.save_session("Drzewo (Vrksasana)", 20, [70]) for _ in range(3)]
    window = HistoryWindow(tk_root, mem_db)

    window.tree.selection_set(str(ids[0]))
    window.delete_selected()

    assert [row["id"] for row in mem_db.get_history()] == [ids[2], ids[1]]
    assert window.tree.get_children() == (str(ids[2]), str(ids[1]))


@pytest.mark.parametrize("available, start, expected", [
    ({0}, 0, 0),
    ({0, 1}, 0, 1),
    ({0, 1}, 1, 0),
    ({0, 2}, 0, 2),
])
def test_switching_cameras_never_loses_a_working_one(available, start, expected):
    app = make_app()
    app._camera_id = start
    app.camera.open.side_effect = lambda index: index in available

    with patch("yogaai.main.messagebox"):
        app._switch_camera()
        assert app._camera_id == expected
        app._switch_camera()
        assert app._camera_id in available
