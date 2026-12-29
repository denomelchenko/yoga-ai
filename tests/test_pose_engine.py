from unittest.mock import MagicMock, patch

import numpy as np
import pytest

from yogaai.pose_engine import PoseEngine


class TestCalcAngle:
    def test_straight_line(self):
        a = (0, 0)
        b = (100, 0)
        c = (200, 0)
        angle = PoseEngine._calc_angle(a, b, c)
        assert 175 <= angle <= 185

    def test_right_angle(self):
        a = (0, 0)
        b = (100, 0)
        c = (100, 100)
        angle = PoseEngine._calc_angle(a, b, c)
        assert 85 <= angle <= 95

    def test_45_degree_angle(self):
        a = (0, 100)
        b = (0, 0)
        c = (100, 100)
        angle = PoseEngine._calc_angle(a, b, c)
        assert 40 <= angle <= 50

    def test_zero_angle(self):
        a = (100, 0)
        b = (100, 0)
        c = (200, 0)
        angle = PoseEngine._calc_angle(a, b, c)
        assert angle <= 5

    def test_symmetric_angles(self):
        a1 = (0, 0)
        b1 = (100, 0)
        c1 = (100, 100)

        a2 = (200, 0)
        b2 = (100, 0)
        c2 = (100, 100)

        angle1 = PoseEngine._calc_angle(a1, b1, c1)
        angle2 = PoseEngine._calc_angle(a2, b2, c2)
        assert abs(angle1 - angle2) < 5

    def test_obtuse_angle(self):
        a = (0, 100)
        b = (100, 0)
        c = (200, 50)
        angle = PoseEngine._calc_angle(a, b, c)
        assert 105 <= angle <= 112

    def test_angle_never_negative(self):
        for _ in range(20):
            points = np.random.randint(0, 500, size=(3, 2))
            a = tuple(points[0])
            b = tuple(points[1])
            c = tuple(points[2])
            angle = PoseEngine._calc_angle(a, b, c)
            assert angle >= 0


class TestPoseEngineInit:
    def test_creates_engine(self):
        engine = PoseEngine()
        assert engine is not None
        engine.release()

    def test_initial_state(self):
        engine = PoseEngine()
        assert engine.active_pose_name is None
        engine.release()

    def test_set_pose(self):
        engine = PoseEngine()
        engine.set_pose("Góra (Tadasana)")
        assert engine.active_pose_name == "Góra (Tadasana)"
        engine.release()

    def test_set_pose_invalid_raises(self):
        engine = PoseEngine()
        with pytest.raises(ValueError, match="Unknown pose"):
            engine.set_pose("Invalid Pose")
        engine.release()


class TestProcessFrame:
    def _make_blank_frame(self, width=640, height=480):
        return np.zeros((height, width, 3), dtype=np.uint8)

    def test_returns_correct_keys(self):
        engine = PoseEngine()
        frame = self._make_blank_frame()
        result = engine.process_frame(frame)
        assert "frame" in result
        assert "detected" in result
        assert "score" in result
        assert "joint_angles" in result
        assert "tip" in result
        engine.release()

    def test_no_pose_detected_on_blank(self):
        engine = PoseEngine()
        frame = self._make_blank_frame()
        result = engine.process_frame(frame)
        assert result["detected"] is False
        assert result["score"] is None
        engine.release()

    def test_returns_frame_same_size(self):
        engine = PoseEngine()
        frame = self._make_blank_frame(800, 600)
        result = engine.process_frame(frame)
        assert result["frame"].shape == frame.shape
        engine.release()


class TestLazyModel:
    def test_model_is_created_once_and_only_on_first_use(self):
        with patch("yogaai.pose_engine.mp") as fake_mp:
            engine = PoseEngine()
            fake_mp.solutions.pose.Pose.assert_not_called()

            engine.pose
            engine.pose
            fake_mp.solutions.pose.Pose.assert_called_once()


class TestBodyVisibility:
    @staticmethod
    def _landmarks(visible, visibility=0.9):
        landmarks = [MagicMock(visibility=0.0) for _ in range(33)]
        for index in visible:
            landmarks[index].visibility = visibility
        return landmarks

    def test_three_points_are_not_enough(self):
        assert not PoseEngine()._check_body_visible(self._landmarks([11, 12, 23]))

    def test_four_points_are_enough(self):
        assert PoseEngine()._check_body_visible(self._landmarks([11, 12, 23, 24]))

    def test_threshold_is_exclusive(self):
        landmarks = self._landmarks([11, 12, 23, 24], visibility=0.5)
        assert not PoseEngine()._check_body_visible(landmarks)

    def test_arms_and_face_do_not_count(self):
        assert not PoseEngine()._check_body_visible(self._landmarks([0, 13, 14, 15, 16]))


class TestScoring:
    POSES = {"Test": {"joints": {
        "knee": {"points": [23, 25, 27], "min": 80, "max": 100,
                 "tip_low": "open the knee", "tip_high": "bend the knee"},
    }}}

    @staticmethod
    def _analyse(ankle, poses=POSES):
        landmarks = [MagicMock(x=0.0, y=0.0, visibility=0.9) for _ in range(33)]
        landmarks[23].x, landmarks[23].y = 0.5, 0.2
        landmarks[25].x, landmarks[25].y = 0.5, 0.5
        landmarks[27].x, landmarks[27].y = ankle

        engine = PoseEngine(poses)
        engine.set_pose("Test")
        engine._pose = MagicMock()
        engine._pose.process.return_value.pose_landmarks.landmark = landmarks
        engine.mp_draw = MagicMock()
        engine.mp_style = MagicMock()
        return engine.process_frame(np.zeros((100, 100, 3), dtype=np.uint8))

    def test_joint_in_range_scores_full(self):
        result = self._analyse(ankle=(0.8, 0.5))
        assert result["score"] == 100
        assert result["joint_angles"]["knee"]["ok"]

    def test_straight_leg_gets_the_high_tip(self):
        result = self._analyse(ankle=(0.5, 0.8))
        assert result["score"] == 0
        assert result["tip"] == "bend the knee"

    def test_folded_leg_gets_the_low_tip(self):
        result = self._analyse(ankle=(0.6, 0.25))
        assert result["tip"] == "open the knee"

    def test_empty_tip_is_not_reported_as_success(self):
        poses = {"Test": {"joints": {"knee": {
            "points": [23, 25, 27], "min": 80, "max": 100, "tip_low": "", "tip_high": ""}}}}
        result = self._analyse(ankle=(0.5, 0.8), poses=poses)
        assert result["tip"] == "Popraw ustawienie: knee"
