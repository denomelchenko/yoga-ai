# 🧘 YogaAI — Cyfrowy Trener Pozy

## ⚡ Szybki start

### 1. Zainstaluj zależności
```bash
pip install -r requirements.txt
```

### 2. Uruchom aplikację
```bash
python run.py
# lub
python -m yogaai
```

---

## 🗂️ Struktura plików

```
yogaai_project/
├── run.py                          # entry point
├── src/yogaai/                     # cały production code
│   ├── __init__.py
│   ├── __main__.py                 # python -m yogaai
│   ├── camera.py                   # CameraSource (opakowanie cv2.VideoCapture)
│   ├── database.py                 # Database (SQLite, migracje, indeksy)
│   ├── main.py                     # YogaApp — główna klasa GUI
│   ├── pose_engine.py              # PoseEngine (MediaPipe, kąty)
│   ├── voice.py                    # VoiceCoach (TTS)
│   └── yoga_poses.py               # Definicje poz
├── tests/                          # testy (pytest)
├── requirements.txt
├── requirements-dev.txt
└── yogaai_history.db               # tworzy się automatycznie po 1. treningu
```

---

## 🧠 Jak działa aplikacja — przepływ danych

```
[Kamera]
   │
   │  klatka 30fps
   ▼
[CameraSource — cv2.VideoCapture]
   │
   │  numpy array (obraz BGR)
   ▼
[MediaPipe Pose]
   │
   │  33 punkty ciała (x, y, z, visibility)
   ▼
[PoseEngine — obliczanie kątów]
   │  arctan2(A, B, C) → kąt w stopniach
   │  porównanie z YOGA_POSES[poza]["joints"]
   │
   ├──► score 0-100% → label w GUI
   ├──► wskazówka tekstowa → VoiceCoach.say()
   └──► annotated frame → kamera_label
         │
         ▼
   [tkinter Label — wyświetla obraz co 30ms przez root.after()]

[Koniec sesji]
   │
   ▼
[database.py — save_session() → SQLite]
   └──► yogaai_history.db
```

---

## 📐 Jak liczymy kąty?

Dla każdej pozy mamy zdefiniowane stawy, np. dla "Wojownik I" — kolano:
```
Punkty:  biodro (A) → kolano (B) → kostka (C)
Kąt:     obliczany w punkcie B (arctan2)
Cel:     80° - 100° (kolano ugięte ~90°)
```

Jeśli kąt jest poza zakresem → czerwony kolor + wskazówka głosowa.

---

## 🧪 Testy

```bash
pip install -r requirements-dev.txt
python -m pytest tests/ -v
```

---

## 🔧 Wymagania systemowe

- **Python 3.10+**
- **Kamera** (wbudowana lub USB)
- **System operacyjny:** Windows 10/11, macOS, Linux
- **RAM:** min. 4GB (MediaPipe model_complexity=1)
- **GPU:** NIE jest wymagane — MediaPipe działa na CPU

### Głos (TTS)
- **Windows:** działa od razu (SAPI)
- **macOS:** działa od razu (NSSpeechSynthesizer)
- **Linux:** potrzebuje `sudo apt install espeak`

### Polski głos
Jeśli system ma zainstalowany polski głos TTS, zostanie wykryty automatycznie.
Na Windows: Ustawienia → Mowa → Dodaj głosy → Polski.

---

## ➕ Jak dodać nową pozę?

W pliku `src/yogaai/yoga_poses.py` dodaj nowy wpis do słownika `YOGA_POSES`:

```python
"🌙 Półksiężyc (Ardha Chandrasana)": {
    "description": "Balans na jednej nodze, tułów poziomo, ręce otwarte",
    "hold_seconds": 30,
    "difficulty": "zaawansowany",
    "camera_note": "Całe ciało w kadrze",
    "joints": {
        "Prawe kolano": {
            "points": [MP["right_hip"], MP["right_knee"], MP["right_ankle"]],
            "min": 160, "max": 185,
            "tip_low":  "Wyprostuj nogę podporową",
            "tip_high": "OK",
        },
        # ... kolejne stawy
    },
},
```

Poza pojawi się automatycznie w menu aplikacji — nie trzeba zmieniać niczego w `main.py`.

---

## 🚀 Możliwe rozszerzenia (na kolejne sprinty)

| Funkcja | Jak to zrobić |
|---|---|
| Gadający awatar | pygame + animowane sprite + pyttsx3 |
| AI coaching (Claude API) | po sesji wysyłasz historię do `anthropic.Anthropic().messages.create()` |
| Overlay AR | już jest! (MediaPipe rysuje szkielet na klatce) |
| Statystyki zaawansowane | matplotlib + więcej kolumn w DB |
| Głos STT | `speech_recognition` + pyaudio |
| Douczanie | sklearn lub PyTorch — nowy moduł `trainer.py` |
