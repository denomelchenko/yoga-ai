import os
from unittest.mock import MagicMock, patch

import pytest

from yogaai import camera
from yogaai.camera import CameraSource, validate_video_path


@pytest.fixture
def capture():
    with patch("yogaai.camera.cv2.VideoCapture") as video_capture:
        fake = MagicMock()
        fake.isOpened.return_value = True
        video_capture.return_value = fake
        yield fake


def test_nothing_is_opened_until_asked(capture):
    assert not CameraSource().is_opened()
    camera.cv2.VideoCapture.assert_not_called()


def test_open_sets_the_resolution(capture):
    source = CameraSource()
    assert source.open(0)
    assert source.is_opened()
    capture.set.assert_called()


def test_open_reports_failure(capture):
    capture.isOpened.return_value = False
    source = CameraSource()
    assert not source.open(0)
    assert not source.is_opened()


def test_reopening_releases_the_previous_capture(capture):
    source = CameraSource()
    source.open(0)
    source.open(1)
    capture.release.assert_called_once()


def test_read_without_a_capture():
    assert CameraSource().read() == (False, None)


def test_release_is_idempotent(capture):
    source = CameraSource()
    source.release()
    source.open(0)
    source.release()
    source.release()
    capture.release.assert_called_once()


@pytest.mark.parametrize("path", [None, "", "/nonexistent/file.mp4"])
def test_missing_video_is_rejected(path):
    assert validate_video_path(path) is None


@pytest.mark.skipif(not os.path.exists("/dev/zero"), reason="needs /dev/zero")
def test_device_file_is_rejected():
    assert validate_video_path("/dev/zero") is None


def test_tiny_video_is_rejected(tmp_path):
    path = tmp_path / "tiny.mp4"
    path.write_bytes(b"x" * 100)
    assert validate_video_path(str(path)) is None


def test_oversized_video_is_rejected(tmp_path, monkeypatch):
    monkeypatch.setattr(camera, "MAX_VIDEO_SIZE", 2000)
    path = tmp_path / "big.mp4"
    path.write_bytes(b"x" * 3000)
    assert validate_video_path(str(path)) is None


def test_normal_video_is_accepted(tmp_path):
    path = tmp_path / "ok.mp4"
    path.write_bytes(b"x" * 5000)
    assert validate_video_path(str(path)) == str(path)


def test_read_passes_frames_through(capture):
    capture.read.return_value = (True, "frame")
    source = CameraSource()
    source.open(0)
    assert source.read() == (True, "frame")
