# yoga_poses.py
# Definicje poz jogi z docelowymi kątami stawów.
# Każda poza opisuje KTÓRE stawy mierzyć i W JAKIM zakresie kąt jest poprawny.

# Indeksy punktów MediaPipe Pose (33 punkty na ciele):
# 11=lewy bark, 12=prawy bark
# 13=lewy łokieć, 14=prawy łokieć
# 15=lewe nadgarstek, 16=prawe nadgarstek
# 23=lewy biodro, 24=prawy biodro
# 25=lewe kolano, 26=prawe kolano
# 27=lewa kostka, 28=prawa kostka

MP = {
    "left_shoulder": 11, "right_shoulder": 12,
    "left_elbow": 13,    "right_elbow": 14,
    "left_wrist": 15,    "right_wrist": 16,
    "left_hip": 23,      "right_hip": 24,
    "left_knee": 25,     "right_knee": 26,
    "left_ankle": 27,    "right_ankle": 28,
}

YOGA_POSES = {
    "🧘 Góra (Tadasana)": {
        "description": "Stój prosto, ramiona wzdłuż ciała, stopy razem. Podstawowa poza stojąca.",
        "hold_seconds": 20,
        "joints": {
            "Lewe kolano": {
                "points": [MP["left_hip"], MP["left_knee"], MP["left_ankle"]],
                "min": 165, "max": 185,
                "tip_low":  "Wyprostuj lewą nogę bardziej",
                "tip_high": "Nie przeprostowuj kolana",
            },
            "Prawe kolano": {
                "points": [MP["right_hip"], MP["right_knee"], MP["right_ankle"]],
                "min": 165, "max": 185,
                "tip_low":  "Wyprostuj prawą nogę bardziej",
                "tip_high": "Nie przeprostowuj kolana",
            },
            "Lewy łokieć": {
                "points": [MP["left_shoulder"], MP["left_elbow"], MP["left_wrist"]],
                "min": 160, "max": 185,
                "tip_low":  "Wyprostuj lewe ramię",
                "tip_high": "Opuść lewą rękę",
            },
        },
    },

    "⚔️ Wojownik I (Virabhadrasana I)": {
        "description": "Wykrok z ugiętym przodem kolanem do 90°, ręce uniesione w górę.",
        "hold_seconds": 30,
        "joints": {
            "Lewe kolano": {
                "points": [MP["left_hip"], MP["left_knee"], MP["left_ankle"]],
                "min": 80, "max": 100,
                "tip_low":  "Ugnij bardziej lewe kolano do 90°",
                "tip_high": "Zegnij kolano — za bardzo wyprostowane",
            },
            "Prawe kolano": {
                "points": [MP["right_hip"], MP["right_knee"], MP["right_ankle"]],
                "min": 160, "max": 185,
                "tip_low":  "Wyprostuj tylną (prawą) nogę",
                "tip_high": "OK — tylna noga prosta",
            },
            "Lewe biodro": {
                "points": [MP["left_shoulder"], MP["left_hip"], MP["left_knee"]],
                "min": 80, "max": 120,
                "tip_low":  "Otwórz bardziej biodro",
                "tip_high": "Zaangażuj biodro",
            },
        },
    },

    "🌳 Drzewo (Vrksasana)": {
        "description": "Stój na jednej nodze, druga stopa na łydce lub udzie, ręce złączone.",
        "hold_seconds": 30,
        "joints": {
            "Prawe kolano (stojące)": {
                "points": [MP["right_hip"], MP["right_knee"], MP["right_ankle"]],
                "min": 160, "max": 185,
                "tip_low":  "Wyprostuj nogę podporową (prawą)",
                "tip_high": "OK",
            },
            "Lewe kolano (uniesione)": {
                "points": [MP["left_hip"], MP["left_knee"], MP["left_ankle"]],
                "min": 30, "max": 80,
                "tip_low":  "Unieś wyżej lewą nogę",
                "tip_high": "Bardziej ugnij uniesioną nogę",
            },
        },
    },

    "🐕 Pies z głową w dół (Adho Mukha Svanasana)": {
        "description": "Dłonie i stopy na macie, biodra w górę. Ciało tworzy literę V.",
        "hold_seconds": 30,
        "joints": {
            "Lewe kolano": {
                "points": [MP["left_hip"], MP["left_knee"], MP["left_ankle"]],
                "min": 160, "max": 185,
                "tip_low":  "Wyprostuj lewe kolano",
                "tip_high": "OK",
            },
            "Lewy łokieć": {
                "points": [MP["left_shoulder"], MP["left_elbow"], MP["left_wrist"]],
                "min": 160, "max": 185,
                "tip_low":  "Wyprostuj lewe ramię",
                "tip_high": "OK",
            },
            "Lewe biodro": {
                "points": [MP["left_shoulder"], MP["left_hip"], MP["left_knee"]],
                "min": 60, "max": 100,
                "tip_low":  "Unieś biodra wyżej",
                "tip_high": "Opuść biodra — za wysoko",
            },
        },
    },

    "👶 Poza Dziecka (Balasana)": {
        "description": "Uklęknij, usiądź na piętach, wyciągnij ręce do przodu na macie.",
        "hold_seconds": 45,
        "joints": {
            "Lewe kolano": {
                "points": [MP["left_hip"], MP["left_knee"], MP["left_ankle"]],
                "min": 20, "max": 60,
                "tip_low":  "Siądź głębiej na piętach",
                "tip_high": "Bardziej ugnij kolano",
            },
            "Lewy łokieć": {
                "points": [MP["left_shoulder"], MP["left_elbow"], MP["left_wrist"]],
                "min": 160, "max": 185,
                "tip_low":  "Wyciągnij bardziej ręce do przodu",
                "tip_high": "OK",
            },
        },
    },
}
