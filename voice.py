# voice.py
# Moduł głosowych wskazówek — pyttsx3 (działa offline, bez API).
# pyttsx3 jest BLOKUJĄCE, więc uruchamiamy go w osobnym wątku
# z kolejką (queue), żeby nie zamrażał GUI.

import pyttsx3
import threading
import queue
import time


class VoiceCoach:
    """
    Asynchroniczny coach głosowy.

    Użycie:
        coach = VoiceCoach()
        coach.say("Wyprostuj kolano")
        # ... GUI działa normalnie ...
        coach.stop()
    """

    def __init__(self, rate: int = 155, volume: float = 0.9):
        self._queue: queue.Queue = queue.Queue()
        self._running = True
        self._last_said: dict[str, float] = {}   # throttling — nie powtarzaj co klatkę
        self._cooldown_s = 4.0                    # minimum 4 sek między tym samym komunikatem

        # Uruchom wątek TTS w tle
        self._thread = threading.Thread(target=self._worker, daemon=True)
        self._thread.start()

        self._rate = rate
        self._volume = volume

    def say(self, text: str, force: bool = False):
        """
        Dodaj komunikat do kolejki głosowej.
        Jeśli force=False, ten sam tekst nie zostanie powtórzony
        przez cooldown_s sekund (żeby nie krzyczało co klatkę).
        """
        if not text or not text.strip():
            return

        now = time.time()
        if not force:
            last = self._last_said.get(text, 0)
            if now - last < self._cooldown_s:
                return   # za wcześnie — pomiń

        self._last_said[text] = now
        self._queue.put(text)

    def clear_queue(self):
        """Wyczyść oczekujące komunikaty (np. przy zmianie pozy)."""
        while not self._queue.empty():
            try:
                self._queue.get_nowait()
            except queue.Empty:
                break

    def stop(self):
        """Zatrzymaj wątek przy zamknięciu aplikacji."""
        self._running = False
        self._queue.put(None)   # sentinel — odblokuj get()

    def _worker(self):
        """Wątek roboczy — inicjalizuje pyttsx3 i odtwarza kolejno komunikaty."""
        try:
            engine = pyttsx3.init()
            engine.setProperty("rate", self._rate)
            engine.setProperty("volume", self._volume)

            # Próba ustawienia polskiego głosu (jeśli zainstalowany w systemie)
            voices = engine.getProperty("voices")
            for v in voices:
                if "pl" in v.id.lower() or "polish" in v.name.lower():
                    engine.setProperty("voice", v.id)
                    break

        except Exception as e:
            print(f"[Voice] Błąd inicjalizacji TTS: {e}")
            return

        while self._running:
            try:
                text = self._queue.get(timeout=1.0)
                if text is None:    # sentinel
                    break
                engine.say(text)
                engine.runAndWait()
            except queue.Empty:
                continue
            except Exception as e:
                print(f"[Voice] Błąd TTS: {e}")
