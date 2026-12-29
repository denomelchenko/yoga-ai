import logging
import queue
import re
import threading
import time

import pyttsx3

logger = logging.getLogger(__name__)

# "pl" as a separate token: a plain substring test also matches "com.apple..."
POLISH_TAG = re.compile(r"(?<![a-z])pl(?![a-z])")


def is_polish_voice(voice) -> bool:
    name = (voice.name or "").lower()
    if "polish" in name or "polski" in name:
        return True
    for tag in [voice.id, *(getattr(voice, "languages", None) or [])]:
        if isinstance(tag, bytes):
            tag = tag.decode(errors="ignore")
        if POLISH_TAG.search(str(tag).lower()):
            return True
    return False


class VoiceCoach:
    """Speaks tips on a background thread so the GUI never waits for TTS."""

    def __init__(self, rate: int = 155, volume: float = 0.9):
        self._queue: queue.Queue = queue.Queue()
        self._running = True
        self._enabled = True
        self._last_said: dict[str, float] = {}
        self._cooldown_s = 4.0
        self._rate = rate
        self._volume = volume

        self._thread = threading.Thread(target=self._worker, daemon=True)
        self._thread.start()

    @property
    def enabled(self) -> bool:
        return self._enabled

    def enable(self):
        self._enabled = True

    def disable(self):
        self._enabled = False
        self.clear_queue()

    def say(self, text: str, force: bool = False):
        """Queue a message. Tips can flip back and forth between frames, so the
        same text is skipped during the cooldown unless force is set.
        """
        if not self._enabled or not text or not text.strip():
            return

        now = time.time()
        if not force and now - self._last_said.get(text, 0) < self._cooldown_s:
            return

        self._last_said[text] = now
        self._queue.put(text)

    def clear_queue(self):
        while not self._queue.empty():
            try:
                self._queue.get_nowait()
            except queue.Empty:
                break
        self._last_said.clear()

    def stop(self):
        self._running = False
        self._queue.put(None)  # wakes the worker
        self._thread.join(timeout=3.0)  # let the current sentence finish
        if self._thread.is_alive():
            logger.warning("Voice thread did not exit in time")

    def _worker(self):
        # pyttsx3 engines have to be used from the thread that created them
        try:
            engine = pyttsx3.init()
            engine.setProperty("rate", self._rate)
            engine.setProperty("volume", self._volume)

            voices = engine.getProperty("voices")
            polish = next((v for v in voices if is_polish_voice(v)), None)
            if polish:
                engine.setProperty("voice", polish.id)
            else:
                logger.warning("No Polish voice installed, using the default one")
        except Exception as e:
            logger.error("TTS init failed: %s", e)
            return

        while self._running:
            try:
                text = self._queue.get(timeout=1.0)
                if text is None:
                    break
                engine.say(text)
                engine.runAndWait()
            except queue.Empty:
                continue
            except Exception as e:
                logger.error("TTS failed: %s", e)
