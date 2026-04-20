# 🧘 YogaAI — Cyfrowy Trener Poz

## Uruchomienie

```bash
pip install -r requirements.txt
python main.py
```

---

## Pliki

```
yogaai/
├── main.py          # Główna aplikacja
├── pose_engine.py   # MediaPipe - detekcja pozycji
├── yoga_poses.py    # Definicje pozycji (kąty)
├── database.py      # SQLite - zapis treningów
├── voice.py         # Głosowe podpowiedzi (pyttsx3)
├── requirements.txt
└── yogaai_history.db  # Tworzy się po pierwszym treningu
```

---

## Jak to działa

```
Kamera → OpenCV → MediaPipe Pose → obliczanie kątów → porównanie z pozą 
→ wynik (0-100%) + podpowiedź głosowa → wyświetlenie w oknie
```

Po zakończeniu sesji dane zapisują się do bazy SQLite.

---

## Kąty

Dla każdej pozy sprawdzamy kąty między trzema punktami, np. dla "Wojownik I":
- biodro → kolano → kostka
- cel: 80° - 100°

Jak kąt jest poza zakresem - kolor czerwony + głosowa podpowiedź.

---

## Wymagania

- Python 3.10+
- Kamera
- Windows/macOS/Linux
- RAM: 4GB wystarczy (MediaPipe na CPU)

### Głos
- Windows: działa od razu
- macOS: działa od razu  
- Linux: `sudo apt install espeak`

---

## Dodawanie nowej pozy

W `yoga_poses.py` dodaj wpis do `YOGA_POSES`:

```python
"Moja poza": {
    "description": "Opis",
    "hold_seconds": 30,
    "joints": {
        "Kolano": {
            "points": [MP["right_hip"], MP["right_knee"], MP["right_ankle"]],
            "min": 80, "max": 100,
            "tip_low": "Zegnij kolano",
            "tip_high": "OK",
        },
    },
},
```

Pojawi się w menu automatycznie.

---

## Co dalej?

- Awatar z głosem (pygame + pyttsx3)
- Statystyki w matplotlib
- Rozpoznawanie mowy (STT)
