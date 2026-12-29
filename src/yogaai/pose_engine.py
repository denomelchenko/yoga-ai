import cv2
import mediapipe as mp
import numpy as np

from yogaai.yoga_poses import YOGA_POSES

# shoulders, hips, knees, ankles
BODY_LANDMARKS = (11, 12, 23, 24, 25, 26, 27, 28)
MIN_VISIBLE_LANDMARKS = 4
VISIBILITY_THRESHOLD = 0.5


class PoseEngine:
    """Finds body landmarks in a frame and scores them against the active pose."""

    def __init__(self, pose_definitions=None):
        self.mp_pose = mp.solutions.pose
        self.mp_draw = mp.solutions.drawing_utils
        self.mp_style = mp.solutions.drawing_styles

        self._pose = None
        self.pose_definitions = pose_definitions if pose_definitions is not None else YOGA_POSES
        self.active_pose_name = None

    @property
    def pose(self):
        # loading the model takes a second or two, so don't do it at startup
        if self._pose is None:
            self._pose = self.mp_pose.Pose(
                min_detection_confidence=0.6,
                min_tracking_confidence=0.5,
                model_complexity=1,
            )
        return self._pose

    def set_pose(self, pose_name: str):
        if pose_name not in self.pose_definitions:
            raise ValueError(f"Unknown pose: {pose_name}")
        self.active_pose_name = pose_name

    def process_frame(self, frame: np.ndarray) -> dict:
        """Analyse one BGR frame.

        Returns a dict with:
            frame         the frame, with the skeleton drawn if someone was found
            detected      whether a usable body was found
            score         0-100, or None if there is nothing to score
            joint_angles  {joint name: {angle, ok, tip, min, max}}
            tip           the message to show the user
        """
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        rgb.flags.writeable = False  # lets MediaPipe skip a copy
        results = self.pose.process(rgb)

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

        if self.active_pose_name is None:
            output["tip"] = "Wybierz pozę, aby zacząć analizę"
            return output

        height, width = frame.shape[:2]
        errors = []
        for joint_name, config in self.pose_definitions[self.active_pose_name]["joints"].items():
            a, b, c = ((landmarks[i].x * width, landmarks[i].y * height)
                       for i in config["points"])
            angle = self._calc_angle(a, b, c)

            tip = ""
            if angle < config["min"]:
                tip = config["tip_low"]
            elif angle > config["max"]:
                tip = config["tip_high"]
            ok = config["min"] <= angle <= config["max"]
            if not ok:
                errors.append(tip or f"Popraw ustawienie: {joint_name}")

            output["joint_angles"][joint_name] = {
                "angle": round(angle, 1),
                "ok": ok,
                "tip": tip,
                "min": config["min"],
                "max": config["max"],
            }

            x, y = int(b[0]), int(b[1])
            color = (0, 220, 0) if ok else (0, 60, 255)
            cv2.circle(annotated, (x, y), 10, color, -1)
            # no degree sign: OpenCV's Hershey fonts render it as "??"
            cv2.putText(annotated, f"{angle:.0f}", (x + 12, y - 12),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.65, color, 2)

        joints = output["joint_angles"].values()
        output["score"] = int(100 * sum(j["ok"] for j in joints) / len(joints)) if joints else 0
        output["tip"] = errors[0] if errors else "Świetna poza, trzymaj!"
        return output

    @staticmethod
    def _calc_angle(a, b, c) -> float:
        """Angle ABC in degrees, always in the 0-180 range."""
        radians = (np.arctan2(c[1] - b[1], c[0] - b[0])
                   - np.arctan2(a[1] - b[1], a[0] - b[0]))
        angle = abs(np.degrees(radians))
        return float(360 - angle if angle > 180 else angle)

    def _check_body_visible(self, landmarks) -> bool:
        visible = sum(landmarks[i].visibility > VISIBILITY_THRESHOLD for i in BODY_LANDMARKS)
        return visible >= MIN_VISIBLE_LANDMARKS

    def release(self):
        if self._pose is not None:
            self._pose.close()
            self._pose = None
