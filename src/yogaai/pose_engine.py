import cv2
import mediapipe as mp
import numpy as np
from yogaai.yoga_poses import YOGA_POSES


class PoseEngine:
    """
    Odpowiada za:
    1. Inicjalizację MediaPipe Pose
    2. Przetworzenie klatki kamery → 33 punkty ciała
    3. Obliczenie kątów dla aktywnej pozy
    4. Zwrócenie wyniku (score 0-100) i wskazówek
    """

    def __init__(self, pose_definitions=None):
        self.mp_pose = mp.solutions.pose
        self.mp_draw = mp.solutions.drawing_utils
        self.mp_style = mp.solutions.drawing_styles

        self._pose = None  # lazy: instantiated on first use of .pose property
        self.pose_definitions = pose_definitions if pose_definitions is not None else YOGA_POSES
        self.active_pose_name = None
        self.last_landmarks = None

    @property
    def pose(self):
        """Lazily create the MediaPipe Pose detector on first use."""
        if self._pose is None:
            self._pose = self.mp_pose.Pose(
                min_detection_confidence=0.6,
                min_tracking_confidence=0.5,
                model_complexity=1,
            )
        return self._pose

    def set_pose(self, pose_name: str):
        """Ustaw, która poza jest aktualnie ćwiczona."""
        if pose_name not in self.pose_definitions:
            raise ValueError(f"Unknown pose: {pose_name}")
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

        landmarks = results.pose_landmarks.landmark

        if not self._check_body_visible(landmarks):
            output["tip"] = "Pokaż całe ciało"
            return output

        annotated = frame.copy()
        self.mp_draw.draw_landmarks(
            annotated,
            results.pose_landmarks,
            self.mp_pose.POSE_CONNECTIONS,
            landmark_drawing_spec=self.mp_style.get_default_pose_landmarks_style(),
        )

        output["frame"] = annotated
        output["detected"] = True
        self.last_landmarks = results.pose_landmarks.landmark

        # Jeśli nie wybrano pozy — tylko rysuj szkielet
        if not self.active_pose_name or self.active_pose_name not in self.pose_definitions:
            output["tip"] = "Wybierz pozę aby zacząć analizę"
            return output

        pose_def = self.pose_definitions[self.active_pose_name]
        joint_results = {}
        errors = []

        for joint_name, config in pose_def["joints"].items():
            a_idx, b_idx, c_idx = config["points"]
            h, w, _ = frame.shape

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

            bx, by = int(b[0]), int(b[1])
            color = (0, 220, 0) if ok else (0, 60, 255)
            cv2.circle(annotated, (bx, by), 10, color, -1)
            cv2.putText(annotated, f"{angle:.0f}°", (bx + 12, by - 12),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.65, color, 2)

        output["frame"] = annotated
        output["joint_angles"] = joint_results

        total = len(joint_results)
        good = sum(1 for v in joint_results.values() if v["ok"])
        output["score"] = int((good / total) * 100) if total > 0 else 0
        output["tip"] = errors[0] if errors else "✅ Świetna poza! Trzymaj!"

        return output

    @staticmethod
    def _calc_angle(a, b, c) -> float:
        a, b, c = np.array(a), np.array(b), np.array(c)
        radians = (
            np.arctan2(c[1] - b[1], c[0] - b[0])
            - np.arctan2(a[1] - b[1], a[0] - b[0])
        )
        angle = abs(np.degrees(radians))
        return 360 - angle if angle > 180 else angle

    def _check_body_visible(self, landmarks) -> bool:
        required_indices = [11, 12, 23, 24, 25, 26, 27, 28]
        visible_count = 0
        for idx in required_indices:
            if landmarks[idx].visibility > 0.5:
                visible_count += 1
        return visible_count >= 4

    def release(self):
        """Zwolnij zasoby MediaPipe."""
        if self._pose is not None:
            self._pose.close()
            self._pose = None

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.release()
