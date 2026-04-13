# pose_engine.py
# Silnik detekcji pozy — MediaPipe + obliczanie kątów stawów.
# Ten moduł NICZEGO nie wyświetla, tylko zwraca dane numeryczne.

import cv2
import mediapipe as mp
import numpy as np
from yoga_poses import YOGA_POSES


class PoseEngine:
    """
    Odpowiada za:
    1. Inicjalizację MediaPipe Pose
    2. Przetworzenie klatki kamery → 33 punkty ciała
    3. Obliczenie kątów dla aktywnej pozy
    4. Zwrócenie wyniku (score 0-100) i wskazówek
    """

    def __init__(self):
        self.mp_pose = mp.solutions.pose
        self.mp_draw = mp.solutions.drawing_utils
        self.mp_style = mp.solutions.drawing_styles

        # min_detection_confidence — próg pewności przy pierwszym wykryciu osoby
        # min_tracking_confidence  — próg pewności przy śledzeniu (szybsze niż redetekcja)
        self.pose = self.mp_pose.Pose(
            min_detection_confidence=0.6,
            min_tracking_confidence=0.5,
            model_complexity=1,          # 0=lekki, 1=standardowy, 2=ciężki
        )

        self.active_pose_name = None     # nazwa aktywnie ćwiczonej pozy
        self.last_landmarks = None       # ostatnio wykryte punkty (do rysowania)

    # ------------------------------------------------------------------
    # Publiczne API
    # ------------------------------------------------------------------

    def set_pose(self, pose_name: str):
        """Ustaw, która poza jest aktualnie ćwiczona."""
        self.active_pose_name = pose_name

    def process_frame(self, frame: np.ndarray) -> dict:
        """
        Główna metoda — przetwarza jedną klatkę z kamery.

        Zwraca słownik:
        {
            "frame":        klatka z narysowanym szkieletem,
            "detected":     True/False — czy znaleziono człowieka,
            "score":        0-100 — jak dobrze wykonana poza (None jeśli nie ma pozy),
            "joint_angles": { "Lewe kolano": {"angle": 87.3, "ok": True, "tip": ""}, ... },
            "tip":          ogólna wskazówka tekstowa,
        }
        """
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        rgb.flags.writeable = False
        results = self.pose.process(rgb)
        rgb.flags.writeable = True

        output = {
            "frame": frame,
            "detected": False,
            "score": None,
            "joint_angles": {},
            "tip": "Stań przed kamerą",
        }

        if not results.pose_landmarks:
            return output

        output["detected"] = True
        self.last_landmarks = results.pose_landmarks
        landmarks = results.pose_landmarks.landmark

        # Narysuj szkielet na klatce
        annotated = frame.copy()
        self.mp_draw.draw_landmarks(
            annotated,
            results.pose_landmarks,
            self.mp_pose.POSE_CONNECTIONS,
            landmark_drawing_spec=self.mp_style.get_default_pose_landmarks_style(),
        )
        output["frame"] = annotated

        # Jeśli nie wybrano pozy — tylko rysuj szkielet
        if not self.active_pose_name or self.active_pose_name not in YOGA_POSES:
            output["tip"] = "Wybierz pozę aby zacząć analizę"
            return output

        # Analiza kątów dla aktywnej pozy
        pose_def = YOGA_POSES[self.active_pose_name]
        joint_results = {}
        errors = []

        for joint_name, config in pose_def["joints"].items():
            a_idx, b_idx, c_idx = config["points"]
            h, w, _ = frame.shape

            # Pobierz współrzędne w pikselach
            a = (landmarks[a_idx].x * w, landmarks[a_idx].y * h)
            b = (landmarks[b_idx].x * w, landmarks[b_idx].y * h)
            c = (landmarks[c_idx].x * w, landmarks[c_idx].y * h)

            angle = self._calc_angle(a, b, c)
            ok = config["min"] <= angle <= config["max"]
            tip = ""
            if angle < config["min"]:
                tip = config["tip_low"]
                errors.append(tip)
            elif angle > config["max"]:
                tip = config["tip_high"]
                errors.append(tip)

            joint_results[joint_name] = {
                "angle": round(angle, 1),
                "ok": ok,
                "tip": tip,
                "min": config["min"],
                "max": config["max"],
            }

            # Narysuj kąt na klatce
            bx, by = int(b[0]), int(b[1])
            color = (0, 220, 0) if ok else (0, 60, 255)
            cv2.circle(annotated, (bx, by), 10, color, -1)
            cv2.putText(annotated, f"{angle:.0f}°", (bx + 12, by - 12),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.65, color, 2)

        output["frame"] = annotated
        output["joint_angles"] = joint_results

        # Score: procent stawów w normie
        total = len(joint_results)
        good = sum(1 for v in joint_results.values() if v["ok"])
        output["score"] = int((good / total) * 100) if total > 0 else 0
        output["tip"] = errors[0] if errors else "✅ Świetna poza! Trzymaj!"

        return output

    # ------------------------------------------------------------------
    # Prywatne
    # ------------------------------------------------------------------

    @staticmethod
    def _calc_angle(a, b, c) -> float:
        """
        Oblicza kąt (w stopniach) w punkcie B, między wektorami BA i BC.
        Używa arctan2 — dokładniejsze niż arccos (unika problemów z arccos(-1)).
        """
        a, b, c = np.array(a), np.array(b), np.array(c)
        radians = (
            np.arctan2(c[1] - b[1], c[0] - b[0])
            - np.arctan2(a[1] - b[1], a[0] - b[0])
        )
        angle = abs(np.degrees(radians))
        return 360 - angle if angle > 180 else angle

    def release(self):
        """Zwolnij zasoby MediaPipe."""
        self.pose.close()
