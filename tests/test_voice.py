import threading
import time
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import pytest

from yogaai.voice import VoiceCoach, is_polish_voice


class TestVoiceCoachInit:
    @patch("yogaai.voice.pyttsx3")
    def test_creates_instance(self, mock_tts):
        coach = VoiceCoach()
        assert coach is not None
        coach.stop()

    @patch("yogaai.voice.pyttsx3")
    def test_initial_state(self, mock_tts):
        coach = VoiceCoach()
        assert coach._running is True
        assert coach._enabled is True
        assert coach._queue.empty()
        coach.stop()


class TestSay:
    @patch("yogaai.voice.pyttsx3")
    def test_say_adds_to_queue(self, mock_tts):
        coach = VoiceCoach()
        coach.say("Test message")
        assert not coach._queue.empty()
        coach.stop()

    @patch("yogaai.voice.pyttsx3")
    def test_say_empty_string_ignored(self, mock_tts):
        coach = VoiceCoach()
        coach.say("")
        assert coach._queue.empty()
        coach.say("   ")
        assert coach._queue.empty()
        coach.stop()

    @patch("yogaai.voice.pyttsx3")
    def test_say_none_ignored(self, mock_tts):
        coach = VoiceCoach()
        coach.say(None)
        assert coach._queue.empty()
        coach.stop()

    @patch("yogaai.voice.pyttsx3")
    def test_cooldown_prevents_duplicates(self, mock_tts):
        coach = VoiceCoach()
        coach._cooldown_s = 1.0
        coach.say("Duplicate")
        coach.say("Duplicate")
        count = 0
        while not coach._queue.empty():
            coach._queue.get_nowait()
            count += 1
        assert count == 1
        coach.stop()

    @patch("yogaai.voice.pyttsx3")
    def test_force_bypasses_cooldown(self, mock_tts):
        coach = VoiceCoach()
        coach._cooldown_s = 10.0
        coach.say("Forced", force=True)
        coach.say("Forced", force=True)
        count = 0
        while not coach._queue.empty():
            coach._queue.get_nowait()
            count += 1
        assert count == 2
        coach.stop()


class TestEnableDisable:
    @patch("yogaai.voice.pyttsx3")
    def test_disable_prevents_say(self, mock_tts):
        coach = VoiceCoach()
        coach.disable()
        assert coach.enabled is False
        coach.say("Should not be queued")
        assert coach._queue.empty()
        coach.stop()

    @patch("yogaai.voice.pyttsx3")
    def test_enable_allows_say(self, mock_tts):
        coach = VoiceCoach()
        coach.disable()
        coach.enable()
        assert coach.enabled is True
        coach.say("Should be queued")
        assert not coach._queue.empty()
        coach.stop()

    @patch("yogaai.voice.pyttsx3")
    def test_disable_clears_queue(self, mock_tts):
        coach = VoiceCoach()
        coach.say("A")
        coach.say("B")
        assert not coach._queue.empty()
        coach.disable()
        assert coach._queue.empty()
        coach.stop()


class TestClearQueue:
    @patch("yogaai.voice.pyttsx3")
    def test_clear_queue(self, mock_tts):
        coach = VoiceCoach()
        coach.say("A")
        coach.say("B")
        coach.say("C")
        assert not coach._queue.empty()
        coach.clear_queue()
        assert coach._queue.empty()
        coach.stop()


class TestStop:
    @patch("yogaai.voice.pyttsx3")
    def test_stop_sets_flag(self, mock_tts):
        coach = VoiceCoach()
        coach.stop()
        assert coach._running is False

    @patch("yogaai.voice.pyttsx3")
    def test_stop_ends_the_worker(self, mock_tts):
        coach = VoiceCoach()
        coach.stop()
        assert not coach._thread.is_alive()


@patch("yogaai.voice.pyttsx3")
def test_stop_waits_for_the_current_sentence(mock_tts):
    engine = MagicMock()
    engine.runAndWait = lambda: time.sleep(0.4)
    mock_tts.init.return_value = engine

    coach = VoiceCoach()
    coach.say("test")
    time.sleep(0.05)
    started = time.time()
    coach.stop()

    assert time.time() - started >= 0.3
    assert not coach._thread.is_alive()


@patch("yogaai.voice.pyttsx3")
def test_stop_returns_quickly_when_tts_is_unavailable(mock_tts):
    mock_tts.init.side_effect = RuntimeError("no audio device")
    coach = VoiceCoach()
    started = time.time()
    coach.stop()
    assert time.time() - started < 1.0
    assert not coach._thread.is_alive()


@patch("yogaai.voice.pyttsx3")
def test_say_from_many_threads_loses_nothing(mock_tts):
    engine = MagicMock()
    engine.runAndWait = lambda: time.sleep(0.5)
    mock_tts.init.return_value = engine
    coach = VoiceCoach()

    threads = [threading.Thread(target=coach.say, args=(f"msg-{i}", True)) for i in range(10)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()

    queued = coach._queue.qsize()
    coach.clear_queue()
    coach.stop()
    assert queued >= 9


@patch("yogaai.voice.pyttsx3")
def test_say_after_stop_does_not_raise(mock_tts):
    coach = VoiceCoach()
    coach.stop()
    coach.say("after stop")


@pytest.mark.parametrize("voice_id, name, languages, expected", [
    ("com.apple.speech.synthesis.voice.Alex", "Alex", ["en_US"], False),
    ("com.apple.voice.compact.pl-PL.Zosia", "Zosia", ["pl_PL"], True),
    (r"HKEY_LOCAL_MACHINE\SOFTWARE\TTS_MS_PL-PL_PAULINA_11.0", "Paulina", [], True),
    ("zlw/pl", "Polish", [b"\x05pl"], True),
    ("gmw/en", "English", [b"\x02en"], False),
])
def test_polish_voice_detection(voice_id, name, languages, expected):
    voice = SimpleNamespace(id=voice_id, name=name, languages=languages)
    assert is_polish_voice(voice) is expected
