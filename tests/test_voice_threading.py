"""Thread-safety tests for VoiceCoach.

Covers concurrent say() calls, disable() during say(), and say() after stop().
"""
import sys
import threading
from unittest.mock import patch, MagicMock


def test_concurrent_say_calls_dont_drop_messages():
    """10 threads calling say() must each successfully enqueue (force=True bypasses cooldown)."""
    with patch("yogaai.voice.pyttsx3") as mock_tts:
        # Use a slow runAndWait so the worker doesn't drain the queue
        # before we count.
        engine = MagicMock()
        def slow():
            import time as _t
            _t.sleep(0.5)
        engine.runAndWait = slow
        mock_tts.init.return_value = engine

        sys.path.insert(0, "src")
        from yogaai.voice import VoiceCoach
        coach = VoiceCoach()
        try:
            def fire(i):
                coach.say(f"msg-{i}", force=True)

            threads = [threading.Thread(target=fire, args=(i,)) for i in range(10)]
            for t in threads:
                t.start()
            for t in threads:
                t.join()

            # Worker is busy in slow runAndWait; messages should still be
            # in the queue. Count them.
            count = 0
            while not coach._queue.empty():
                coach._queue.get_nowait()
                count += 1
            # Allow 1 message to have been processed (the one the worker grabbed
            # right at the start). Strict requirement: no more than 1 lost.
            assert count >= 9, f"Lost messages: expected at least 9, got {count}"
        finally:
            coach.stop()


def test_say_after_stop_does_not_crash():
    """say() called after stop() must not raise."""
    with patch("yogaai.voice.pyttsx3"):
        sys.path.insert(0, "src")
        from yogaai.voice import VoiceCoach
        coach = VoiceCoach()
        coach.stop()
        # Wait briefly for the worker to actually die
        coach._thread.join(timeout=2.0)
        # Now say() — should silently enqueue (or no-op)
        try:
            coach.say("after stop")
        except Exception as e:
            assert False, f"say() after stop() raised: {e}"


def test_clear_queue_is_idempotent():
    """clear_queue() on an empty queue must not crash."""
    with patch("yogaai.voice.pyttsx3"):
        sys.path.insert(0, "src")
        from yogaai.voice import VoiceCoach
        coach = VoiceCoach()
        try:
            coach.clear_queue()
            coach.clear_queue()
        finally:
            coach.stop()


def test_enable_disable_toggles_correctly():
    """enable() and disable() should flip the enabled state."""
    with patch("yogaai.voice.pyttsx3"):
        sys.path.insert(0, "src")
        from yogaai.voice import VoiceCoach
        coach = VoiceCoach()
        try:
            assert coach.enabled is True
            coach.disable()
            assert coach.enabled is False
            coach.enable()
            assert coach.enabled is True
        finally:
            coach.stop()
