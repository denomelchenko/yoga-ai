"""Test the new CameraSource class in src/yogaai/camera.py.

The camera logic was inlined in main.py (cv2.VideoCapture everywhere).
Extracting it to a CameraSource class makes it testable and mockable.
"""
import sys
from unittest.mock import patch, MagicMock


def test_camera_source_class_exists():
    """src/yogaai/camera.py must expose a CameraSource class."""
    sys.path.insert(0, "src")
    from yogaai.camera import CameraSource
    assert CameraSource is not None


def test_camera_source_init_does_not_open():
    """__init__ should not open the camera — explicit open() is required."""
    sys.path.insert(0, "src")
    from yogaai.camera import CameraSource
    with patch("yogaai.camera.cv2.VideoCapture") as mock_vc:
        cam = CameraSource(source=0)
        mock_vc.assert_not_called()
        assert cam.is_opened() is False


def test_camera_source_open_returns_true_on_success():
    """open() returns True and stores the capture when VideoCapture opens."""
    sys.path.insert(0, "src")
    from yogaai.camera import CameraSource
    with patch("yogaai.camera.cv2.VideoCapture") as mock_vc:
        fake_cap = MagicMock()
        fake_cap.isOpened.return_value = True
        mock_vc.return_value = fake_cap

        cam = CameraSource()
        result = cam.open(0)
        assert result is True
        assert cam.is_opened() is True
        fake_cap.set.assert_called()  # resolution set


def test_camera_source_open_returns_false_on_failure():
    """open() returns False if the capture fails to open."""
    sys.path.insert(0, "src")
    from yogaai.camera import CameraSource
    with patch("yogaai.camera.cv2.VideoCapture") as mock_vc:
        fake_cap = MagicMock()
        fake_cap.isOpened.return_value = False
        mock_vc.return_value = fake_cap

        cam = CameraSource()
        result = cam.open(0)
        assert result is False
        assert cam.is_opened() is False


def test_camera_source_read_passes_through():
    """read() forwards to the underlying VideoCapture."""
    sys.path.insert(0, "src")
    from yogaai.camera import CameraSource
    with patch("yogaai.camera.cv2.VideoCapture") as mock_vc:
        fake_cap = MagicMock()
        fake_cap.isOpened.return_value = True
        fake_cap.read.return_value = (True, b"frame-bytes")
        mock_vc.return_value = fake_cap

        cam = CameraSource()
        cam.open(0)
        ret, frame = cam.read()
        assert ret is True
        assert frame == b"frame-bytes"
        fake_cap.read.assert_called_once()


def test_camera_source_read_when_closed_returns_false():
    """read() without an open capture must return (False, None)."""
    sys.path.insert(0, "src")
    from yogaai.camera import CameraSource
    cam = CameraSource()  # never opened
    ret, frame = cam.read()
    assert ret is False
    assert frame is None


def test_camera_source_release_is_idempotent():
    """release() must be safe to call without open() and after open()."""
    sys.path.insert(0, "src")
    from yogaai.camera import CameraSource
    with patch("yogaai.camera.cv2.VideoCapture") as mock_vc:
        fake_cap = MagicMock()
        fake_cap.isOpened.return_value = True
        mock_vc.return_value = fake_cap

        cam = CameraSource()
        cam.release()  # no-op
        cam.open(0)
        cam.release()
        cam.release()  # idempotent
        fake_cap.release.assert_called_once()
