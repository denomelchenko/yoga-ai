"""Testy modułu voice.py."""

import time
import pytest
from unittest.mock import patch, MagicMock
from yogaai.voice import VoiceCoach


class TestVoiceCoachInit:
    """Testy inicjalizacji VoiceCoach."""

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
    """Testy dodawania komunikatów do kolejki."""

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
    """Testy włączania/wyłączania głosu."""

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
    """Testy czyszczenia kolejki."""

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


class TestGetVoiceInfo:
    """Testy informacji o głosie."""

    @patch("yogaai.voice.pyttsx3")
    def test_get_voice_info_default(self, mock_tts):
        coach = VoiceCoach()
        info = coach.get_voice_info()
        assert isinstance(info, str)
        coach.stop()


class TestStop:
    """Testy zatrzymywania."""

    @patch("yogaai.voice.pyttsx3")
    def test_stop_sets_flag(self, mock_tts):
        coach = VoiceCoach()
        coach.stop()
        assert coach._running is False

    @patch("yogaai.voice.pyttsx3")
    def test_stop_sends_sentinel(self, mock_tts):
        coach = VoiceCoach()
        coach.stop()
        assert not coach._queue.empty()
