"""Test video path validation before opening with OpenCV.

Without validation, a user can select /dev/zero (infinite stream of null bytes)
or a 10GB file. cv2.VideoCapture on /dev/zero will succeed and start consuming
infinite data; on a huge file it will block for minutes. Both are local DoS.

The fix: _validate_video_path() rejects special files, missing files, files
under 1KB (likely corrupt), and files over 500MB (likely abuse).
"""
import os
import sys
import tempfile


def test_validate_video_path_rejects_nonexistent():
    """Path that does not exist must be rejected."""
    sys.path.insert(0, "src")
    from yogaai.main import _validate_video_path

    assert _validate_video_path("/nonexistent/never/file.mp4") is None


def test_validate_video_path_rejects_dev_zero():
    """On Unix, /dev/zero exists but is a character device, not a regular file."""
    if sys.platform == "win32":
        return
    sys.path.insert(0, "src")
    from yogaai.main import _validate_video_path

    if os.path.exists("/dev/zero"):
        assert _validate_video_path("/dev/zero") is None, (
            "/dev/zero must be rejected — it's an infinite stream"
        )


def test_validate_video_path_rejects_empty_path():
    """Empty / None paths are rejected."""
    sys.path.insert(0, "src")
    from yogaai.main import _validate_video_path

    assert _validate_video_path("") is None
    assert _validate_video_path(None) is None  # type: ignore[arg-type]


def test_validate_video_path_rejects_too_small():
    """A file under 1KB is suspicious — reject."""
    sys.path.insert(0, "src")
    from yogaai.main import _validate_video_path

    with tempfile.NamedTemporaryFile(suffix=".mp4", delete=False) as f:
        f.write(b"x" * 100)
        small_path = f.name
    try:
        assert _validate_video_path(small_path) is None
    finally:
        os.unlink(small_path)


def test_validate_video_path_rejects_oversized(monkeypatch):
    """Files over the size limit must be rejected (real DoS protection)."""
    sys.path.insert(0, "src")
    from yogaai import main as yogaai_main
    from yogaai.main import _validate_video_path

    monkeypatch.setattr(yogaai_main, "MAX_VIDEO_SIZE", 200)

    with tempfile.NamedTemporaryFile(suffix=".mp4", delete=False) as f:
        f.write(b"x" * 1000)
        path = f.name
    try:
        assert _validate_video_path(path) is None
    finally:
        os.unlink(path)


def test_validate_video_path_accepts_normal_file():
    """A normal-sized file (between 1KB and 500MB) is accepted."""
    sys.path.insert(0, "src")
    from yogaai.main import _validate_video_path

    with tempfile.NamedTemporaryFile(suffix=".mp4", delete=False) as f:
        f.write(b"x" * 5000)
        path = f.name
    try:
        result = _validate_video_path(path)
        assert result == path
    finally:
        os.unlink(path)
