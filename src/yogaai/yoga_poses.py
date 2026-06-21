# yoga_poses.py
# 4 pozy jogi z RYGORYSTYCZNYMI zakresami kątów.
#
# Tolerancja: ±8–10° od anatomicznie idealnego kąta.
# Staw świeci na zielono TYLKO gdy poza jest faktycznie poprawna.
#
# Notacja zakresów:
#   "min": X, "max": Y  →  cel = (X+Y)/2, tolerancja = (Y-X)/2
#   max=185             →  tip_high wyłączone (_calc_angle zwraca maks. 180°)
#
# ── Logika tip_low / tip_high dla zgiętych kolan ─────────────────────────────
#   kąt biodro–kolano–kostka:
#     ~180° = noga prosta    |    ~90° = kolano ugięte do 90°
#   angle < min → kolano ugięte ZA BARDZO  → tip_low  = "wyprostuj trochę"
#   angle > max → kolano ugięte ZA MAŁO    → tip_high = "ugnij bardziej"

MP = {
    "left_shoulder":  11, "right_shoulder": 12,
    "left_elbow":     13, "right_elbow":    14,
    "left_wrist":     15, "right_wrist":    16,
    "left_hip":       23, "right_hip":      24,
    "left_knee":      25, "right_knee":     26,
    "left_ankle":     27, "right_ankle":    28,
}

YOGA_POSES = {

    # ── 1. Góra (Tadasana) ───────────────────────────────────────────────────
    # Cel: nogi i ręce idealnie proste (175–180°).
    # Tolerancja ±10° — MediaPipe ma szum ~3–5° na kończynach.
    "🧘 Góra (Tadasana)": {
        "description": (
            "Stój prosto, ramiona wzdłuż ciała, stopy razem. "
            "Naciągnij szczyt głowy ku górze."
        ),
        "camera_note": "Stań twarzą do kamery — całe ciało widoczne od stóp do głów.",
        "hold_seconds": 20,
        "difficulty": "Łatwy",
        "joints": {
            "Lewe kolano": {
                # cel: 175° | zakres: 170–185 | tolerancja: +10°/-5°
                "points": [MP["left_hip"], MP["left_knee"], MP["left_ankle"]],
                "min": 170, "max": 185,
                "tip_low":  "Wyprostuj lewą nogę — kolano lekko ugięte",
                "tip_high": "",                     # niemożliwe przy max=185
            },
            "Prawe kolano": {
                # cel: 175° | zakres: 170–185
                "points": [MP["right_hip"], MP["right_knee"], MP["right_ankle"]],
                "min": 170, "max": 185,
                "tip_low":  "Wyprostuj prawą nogę — kolano lekko ugięte",
                "tip_high": "",
            },
            "Lewy łokieć": {
                # cel: 172° | zakres: 165–185 | tolerancja: ±10°
                "points": [MP["left_shoulder"], MP["left_elbow"], MP["left_wrist"]],
                "min": 165, "max": 185,
                "tip_low":  "Wyprostuj lewe ramię — łokieć lekko zgięty",
                "tip_high": "",
            },
            "Prawy łokieć": {
                # cel: 172° | zakres: 165–185
                "points": [MP["right_shoulder"], MP["right_elbow"], MP["right_wrist"]],
                "min": 165, "max": 185,
                "tip_low":  "Wyprostuj prawe ramię — łokieć lekko zgięty",
                "tip_high": "",
            },
        },
    },

    # ── 2. Wojownik I (Virabhadrasana I) ────────────────────────────────────
    # Cel: przednie kolano dokładnie 90°, ramiona prosto w górę.
    # Tylne kolano USUNIĘTE — kamera frontalna zaburza kąt o 20–40°.
    "⚔️ Wojownik I (Virabhadrasana I)": {
        "description": (
            "Wykrok z lewą nogą z przodu, kolano ugięte do 90°. "
            "Prawe ramiona wyprostowane nad głową, tułów pionowy."
        ),
        "camera_note": "Stań TWARZĄ do kamery, lewa noga wysunięta do przodu.",
        "hold_seconds": 30,
        "difficulty": "Średni",
        "joints": {
            "Lewe kolano (przód)": {
                # cel: 90° | zakres: 82–98 | tolerancja: ±8°
                # angle < 82 → wykrok za głęboki (kolano za bardzo ugięte)
                # angle > 98 → wykrok za płytki (kolano za mało ugięte)
                "points": [MP["left_hip"], MP["left_knee"], MP["left_ankle"]],
                "min": 82, "max": 98,
                "tip_low":  "Wyprostuj trochę kolano — wykrok za głęboki (cel: 90°)",
                "tip_high": "Ugnij kolano bardziej — wykrok za płytki (cel: 90°)",
            },
            "Lewe biodro": {
                # kąt bark–biodro–kolano | cel: ~100° | zakres: 88–115 | tol. ±13°
                # szerszy zakres bo głębokość wykroku jest indywidualna
                "points": [MP["left_shoulder"], MP["left_hip"], MP["left_knee"]],
                "min": 88, "max": 115,
                "tip_low":  "Wykonaj głębszy wykrok — biodro za zamknięte",
                "tip_high": "Zmniejsz wykrok — biodro za bardzo otwarte",
            },
            "Lewy łokieć": {
                # cel: 175° | zakres: 168–185 | tolerancja: ±8°
                "points": [MP["left_shoulder"], MP["left_elbow"], MP["left_wrist"]],
                "min": 168, "max": 185,
                "tip_low":  "Wyprostuj lewe ramię nad głową — łokieć ugięty",
                "tip_high": "",
            },
            "Prawy łokieć": {
                # cel: 175° | zakres: 168–185
                "points": [MP["right_shoulder"], MP["right_elbow"], MP["right_wrist"]],
                "min": 168, "max": 185,
                "tip_low":  "Wyprostuj prawe ramię nad głową — łokieć ugięty",
                "tip_high": "",
            },
        },
    },

    # ── 3. Wojownik II (Virabhadrasana II) ──────────────────────────────────
    # Cel: kolano 90°, ręce idealnie poziomo (90° od tułowia).
    # Tylne kolano USUNIĘTE — niestabilne przy kamerze frontowej.
    "⚔️ Wojownik II (Virabhadrasana II)": {
        "description": (
            "Szeroki wykrok w bok, lewa noga z przodu. "
            "Ręce na poziomie ramion, wzrok nad lewą dłonią."
        ),
        "camera_note": (
            "Stań PÓŁ-BOKIEM — prawy bok bliżej obiektywu. "
            "Inaczej ręce nie będą widoczne poprawnie."
        ),
        "hold_seconds": 30,
        "difficulty": "Średni",
        "joints": {
            "Lewe kolano (przód)": {
                # cel: 90° | zakres: 82–98 | tolerancja: ±8°
                "points": [MP["left_hip"], MP["left_knee"], MP["left_ankle"]],
                "min": 82, "max": 98,
                "tip_low":  "Wyprostuj trochę kolano — wykrok za głęboki (cel: 90°)",
                "tip_high": "Ugnij kolano bardziej — wykrok za płytki (cel: 90°)",
            },
            "Lewe ramię": {
                # kąt biodro–bark–łokieć | cel: 90° | zakres: 80–100 | tol. ±10°
                "points": [MP["left_hip"], MP["left_shoulder"], MP["left_elbow"]],
                "min": 80, "max": 100,
                "tip_low":  "Unieś lewą rękę do poziomu ramion — za nisko",
                "tip_high": "Opuść lewą rękę — za wysoko ponad ramiona",
            },
            "Prawe ramię": {
                # cel: 90° | zakres: 80–100 | tolerancja: ±10°
                "points": [MP["right_hip"], MP["right_shoulder"], MP["right_elbow"]],
                "min": 80, "max": 100,
                "tip_low":  "Unieś prawą rękę do poziomu ramion — za nisko",
                "tip_high": "Opuść prawą rękę — za wysoko ponad ramiona",
            },
        },
    },

    # ── 4. Drzewo (Vrksasana) ────────────────────────────────────────────────
    # Prawa noga podporowa (prosta), lewa uniesiona i ugięta.
    "🌳 Drzewo (Vrksasana)": {
        "description": (
            "Stój na prawej nodze, lewą stopę umieść na łydce lub udzie. "
            "Dłonie złączone nad głową (Anjali Mudra)."
        ),
        "camera_note": "Stań twarzą do kamery — całe ciało widoczne.",
        "hold_seconds": 30,
        "difficulty": "Średni",
        "joints": {
            "Prawe kolano (stojące)": {
                # cel: 175° | zakres: 168–185 | tolerancja: ±8°
                "points": [MP["right_hip"], MP["right_knee"], MP["right_ankle"]],
                "min": 168, "max": 185,
                "tip_low":  "Wyprostuj nogę podporową — kolano lekko ugięte",
                "tip_high": "",
            },
            "Lewe kolano (uniesione)": {
                # Stopa na łydce:  kąt ~40–55°
                # Stopa na udzie:  kąt ~60–75°
                # cel: ~55° | zakres: 38–75 | tolerancja: ~±18°
                # Szerszy zakres bo pozycja stopy zależy od mobilności
                "points": [MP["left_hip"], MP["left_knee"], MP["left_ankle"]],
                "min": 38, "max": 75,
                "tip_low":  "Odsuń stopę — noga za bardzo zgięta",
                "tip_high": "Ugnij bardziej uniesioną nogę i unieś stopę wyżej",
            },
            "Lewy łokieć": {
                # cel: 175° | zakres: 168–185 | tolerancja: ±8°
                "points": [MP["left_shoulder"], MP["left_elbow"], MP["left_wrist"]],
                "min": 168, "max": 185,
                "tip_low":  "Wyprostuj lewe ramię nad głową — łokieć ugięty",
                "tip_high": "",
            },
            "Prawy łokieć": {
                # cel: 175° | zakres: 168–185
                "points": [MP["right_shoulder"], MP["right_elbow"], MP["right_wrist"]],
                "min": 168, "max": 185,
                "tip_low":  "Wyprostuj prawe ramię nad głową — łokieć ugięty",
                "tip_high": "",
            },
        },
    },

}