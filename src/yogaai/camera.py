import os

import cv2

MIN_VIDEO_SIZE = 1024
MAX_VIDEO_SIZE = 500 * 1024 * 1024


def validate_video_path(path):
    """Return path if it looks like a usable video file, otherwise None.

    isfile() rejects devices and FIFOs, which VideoCapture would happily
    open and then block on.
    """
    if not path or not os.path.isfile(path):
        return None
    try:
        size = os.path.getsize(path)
    except OSError:
        return None
    if not MIN_VIDEO_SIZE <= size <= MAX_VIDEO_SIZE:
        return None
    return path


class CameraSource:
    """A webcam index or a video file behind cv2.VideoCapture."""

    def __init__(self, source=0, width: int = 800, height: int = 600):
        self._default_source = source
        self._width = width
        self._height = height
        self._cap = None

    def open(self, source=None) -> bool:
        self.release()
        cap = cv2.VideoCapture(source if source is not None else self._default_source)
        if not cap.isOpened():
            cap.release()
            return False
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, self._width)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, self._height)
        self._cap = cap
        return True

    def read(self):
        if not self.is_opened():
            return False, None
        return self._cap.read()

    def rewind(self):
        if self._cap is not None:
            self._cap.set(cv2.CAP_PROP_POS_FRAMES, 0)

    def release(self):
        if self._cap is not None:
            self._cap.release()
            self._cap = None

    def is_opened(self) -> bool:
        return self._cap is not None and self._cap.isOpened()
