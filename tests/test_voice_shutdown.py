"""Test VoiceCoach.stop() must wait for worker thread to finish.

Without join(), the daemon thread can be killed mid-synthesis at app shutdown —
losing the final spoken message, potentially holding the audio device, and
leaving a zombie thread. The fix: stop() must call thread.join(timeout=...).

These tests inject a slow "in-progress" simulation so the worker stays alive
for a measurable time after _running is set to False. Without join, stop()
returns immediately while the thread is still busy — and is_alive() is True.
With join, stop() blocks until the worker is truly done.
"""
import sys
import time
import threading
from unittest.mock import patch, MagicMock


def test_stop_blocks_until_worker_exits():
    """stop() must call join() — if worker is busy, stop() must wait for it."""
    with patch("yogaai.voice.pyttsx3") as mock_tts:
        engine = MagicMock()

        def slow_run_and_wait():
            time.sleep(0.4)

        engine.runAndWait = slow_run_and_wait
        mock_tts.init.return_value = engine

        sys.path.insert(0, "src")
        from yogaai.voice import VoiceCoach

        coach = VoiceCoach()
        coach.say("test")
        time.sleep(0.05)  # let worker pick it up

        assert coach._thread.is_alive(), "Worker should be running"

        t0 = time.time()
        coach.stop()  # must block until worker finishes its current task
        elapsed = time.time() - t0

        # The worker is in the middle of runAndWait (0.4s). With join(),
        # stop() must block at least 0.3s waiting for it to finish.
        # Without join(), stop() would return in ~0ms.
        assert elapsed >= 0.3, (
            f"stop() returned in {elapsed:.3f}s — should have blocked "
            f"on join() until worker finished its 0.4s task"
        )
        assert not coach._thread.is_alive(), (
            "Thread should be dead after stop() returned"
        )


def test_stop_joins_thread_even_when_init_failed():
    """Even if pyttsx3 fails to init, join must not hang or crash."""
    with patch("yogaai.voice.pyttsx3") as mock_tts:
        mock_tts.init.side_effect = RuntimeError("no audio device")

        sys.path.insert(0, "src")
        from yogaai.voice import VoiceCoach

        coach = VoiceCoach()
        time.sleep(0.05)  # let worker try + fail + return

        t0 = time.time()
        coach.stop()
        elapsed = time.time() - t0

        assert elapsed < 1.0, f"stop() took {elapsed:.3f}s, should be near-instant"
        assert not coach._thread.is_alive()


def test_voice_coach_has_joinable_thread():
    """VoiceCoach must expose _thread that is a Thread instance."""
    with patch("yogaai.voice.pyttsx3"):
        sys.path.insert(0, "src")
        from yogaai.voice import VoiceCoach

        coach = VoiceCoach()
        try:
            assert hasattr(coach, "_thread")
            assert isinstance(coach._thread, threading.Thread)
        finally:
            coach.stop()
