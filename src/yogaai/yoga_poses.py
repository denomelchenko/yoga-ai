# Each joint is the angle at the middle of three MediaPipe landmarks, with an
# accepted [min, max] range. tip_low is shown when the angle is under min,
# tip_high when it is over max. Angles never exceed 180, so max=185 means
# there is no upper limit.

MP = {
    "left_shoulder":  11, "right_shoulder": 12,
    "left_elbow":     13, "right_elbow":    14,
    "left_wrist":     15, "right_wrist":    16,
    "left_hip":       23, "right_hip":      24,
    "left_knee":      25, "right_knee":     26,
    "left_ankle":     27, "right_ankle":    28,
}

YOGA_POSES = {
    "Góra (Tadasana)": {
        "description": (
            "Stój prosto, ramiona wzdłuż ciała, stopy razem. "
            "Naciągnij szczyt głowy ku górze."
        ),
        "camera_note": "Stań twarzą do kamery — całe ciało widoczne od stóp do głów.",
        "hold_seconds": 20,
        "difficulty": "Łatwy",
        "joints": {
            "Lewe kolano": {
                "points": [MP["left_hip"], MP["left_knee"], MP["left_ankle"]],
                "min": 170, "max": 185,
                "tip_low":  "Wyprostuj lewą nogę — kolano lekko ugięte",
                "tip_high": "",
            },
            "Prawe kolano": {
                "points": [MP["right_hip"], MP["right_knee"], MP["right_ankle"]],
                "min": 170, "max": 185,
                "tip_low":  "Wyprostuj prawą nogę — kolano lekko ugięte",
                "tip_high": "",
            },
            "Lewy łokieć": {
                "points": [MP["left_shoulder"], MP["left_elbow"], MP["left_wrist"]],
                "min": 165, "max": 185,
                "tip_low":  "Wyprostuj lewe ramię — łokieć lekko zgięty",
                "tip_high": "",
            },
            "Prawy łokieć": {
                "points": [MP["right_shoulder"], MP["right_elbow"], MP["right_wrist"]],
                "min": 165, "max": 185,
                "tip_low":  "Wyprostuj prawe ramię — łokieć lekko zgięty",
                "tip_high": "",
            },
        },
    },

    # back knee is not checked: a front camera gets it wrong by 20-40 degrees
    "Wojownik I (Virabhadrasana I)": {
        "description": (
            "Wykrok z lewą nogą z przodu, kolano ugięte do 90°. "
            "Ramiona wyprostowane nad głową, tułów pionowy."
        ),
        "camera_note": "Stań TWARZĄ do kamery, lewa noga wysunięta do przodu.",
        "hold_seconds": 30,
        "difficulty": "Średni",
        "joints": {
            "Lewe kolano (przód)": {
                "points": [MP["left_hip"], MP["left_knee"], MP["left_ankle"]],
                "min": 82, "max": 98,
                "tip_low":  "Wyprostuj trochę kolano — wykrok za głęboki (cel: 90°)",
                "tip_high": "Ugnij kolano bardziej — wykrok za płytki (cel: 90°)",
            },
            "Lewe biodro": {
                "points": [MP["left_shoulder"], MP["left_hip"], MP["left_knee"]],
                "min": 88, "max": 115,
                "tip_low":  "Wykonaj głębszy wykrok — biodro za zamknięte",
                "tip_high": "Zmniejsz wykrok — biodro za bardzo otwarte",
            },
            "Lewy łokieć": {
                "points": [MP["left_shoulder"], MP["left_elbow"], MP["left_wrist"]],
                "min": 168, "max": 185,
                "tip_low":  "Wyprostuj lewe ramię nad głową — łokieć ugięty",
                "tip_high": "",
            },
            "Prawy łokieć": {
                "points": [MP["right_shoulder"], MP["right_elbow"], MP["right_wrist"]],
                "min": 168, "max": 185,
                "tip_low":  "Wyprostuj prawe ramię nad głową — łokieć ugięty",
                "tip_high": "",
            },
        },
    },

    # back knee skipped here too, it is unstable from the front
    "Wojownik II (Virabhadrasana II)": {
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
                "points": [MP["left_hip"], MP["left_knee"], MP["left_ankle"]],
                "min": 82, "max": 98,
                "tip_low":  "Wyprostuj trochę kolano — wykrok za głęboki (cel: 90°)",
                "tip_high": "Ugnij kolano bardziej — wykrok za płytki (cel: 90°)",
            },
            "Lewe ramię": {
                "points": [MP["left_hip"], MP["left_shoulder"], MP["left_elbow"]],
                "min": 80, "max": 100,
                "tip_low":  "Unieś lewą rękę do poziomu ramion — za nisko",
                "tip_high": "Opuść lewą rękę — za wysoko ponad ramiona",
            },
            "Prawe ramię": {
                "points": [MP["right_hip"], MP["right_shoulder"], MP["right_elbow"]],
                "min": 80, "max": 100,
                "tip_low":  "Unieś prawą rękę do poziomu ramion — za nisko",
                "tip_high": "Opuść prawą rękę — za wysoko ponad ramiona",
            },
        },
    },

    "Drzewo (Vrksasana)": {
        "description": (
            "Stój na prawej nodze, lewą stopę umieść na łydce lub udzie. "
            "Dłonie złączone nad głową (Anjali Mudra)."
        ),
        "camera_note": "Stań twarzą do kamery — całe ciało widoczne.",
        "hold_seconds": 30,
        "difficulty": "Średni",
        "joints": {
            "Prawe kolano (stojące)": {
                "points": [MP["right_hip"], MP["right_knee"], MP["right_ankle"]],
                "min": 168, "max": 185,
                "tip_low":  "Wyprostuj nogę podporową — kolano lekko ugięte",
                "tip_high": "",
            },
            # the higher the foot rests, the smaller this angle gets
            "Lewe kolano (uniesione)": {
                "points": [MP["left_hip"], MP["left_knee"], MP["left_ankle"]],
                "min": 38, "max": 75,
                "tip_low":  "Odsuń stopę — noga za bardzo zgięta",
                "tip_high": "Ugnij bardziej uniesioną nogę i unieś stopę wyżej",
            },
            "Lewy łokieć": {
                "points": [MP["left_shoulder"], MP["left_elbow"], MP["left_wrist"]],
                "min": 168, "max": 185,
                "tip_low":  "Wyprostuj lewe ramię nad głową — łokieć ugięty",
                "tip_high": "",
            },
            "Prawy łokieć": {
                "points": [MP["right_shoulder"], MP["right_elbow"], MP["right_wrist"]],
                "min": 168, "max": 185,
                "tip_low":  "Wyprostuj prawe ramię nad głową — łokieć ugięty",
                "tip_high": "",
            },
        },
    },
}


def short_name(pose_name: str) -> str:
    """Pose name without the Sanskrit part in parentheses."""
    return pose_name.split(" (")[0]
