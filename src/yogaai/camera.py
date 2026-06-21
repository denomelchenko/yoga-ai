"""Camera abstraction over cv2.VideoCapture.

Centralizes camera access so it can be mocked in tests and reused outside
the GUI. Lifecycle: open() acquires a capture, read() returns frames,
release() frees the resource. All operations are safe to call when no
capture is open.
"""
import cv2


class CameraSource:
    """Wrapper around cv2.VideoCapture with a cleaner lifecycle."""

    def __init__(self, source=0, width: int = 800, height: int = 600):
        self._default_source = source
        self._width = width
        self._height = height
        self._cap = None

    def open(self, source=None) -> bool:
        """Acquire a new capture. Releases any previous one first.

        Returns True on success, False if the capture cannot be opened.
        """
        if self._cap is not None:
            self._cap.release()
            self._cap = None
        s = source if source is not None else self._default_source
        self._cap = cv2.VideoCapture(s)
        if not self._cap.isOpened():
            self._cap = None
            return False
        self._cap.set(cv2.CAP_PROP_FRAME_WIDTH, self._width)
        self._cap.set(cv2.CAP_PROP_FRAME_HEIGHT, self._height)
        return True

    def read(self):
        """Return (ret, frame). When no capture is open, returns (False, None)."""
        if self._cap is None or not self._cap.isOpened():
            return False, None
        return self._cap.read()

    def rewind(self):
        """Rewind a video file to the first frame. No-op for live cameras."""
        if self._cap is not None:
            self._cap.set(cv2.CAP_PROP_POS_FRAMES, 0)

    def release(self):
        """Release the underlying capture. Idempotent."""
        if self._cap is not None:
            self._cap.release()
            self._cap = None

    def is_opened(self) -> bool:
        """True if a capture is currently open and ready to read."""
        return self._cap is not None and self._cap.isOpened()
