"""Testy modułu pose_engine.py — kalkulacja kątów i logika."""

import numpy as np
import pytest
from yogaai.pose_engine import PoseEngine


class TestCalcAngle:
    """Testy statycznej metody _calc_angle."""

    def test_straight_line(self):
        """Trzy punkty w linii prostej → kąt ~180°."""
        a = (0, 0)
        b = (100, 0)
        c = (200, 0)
        angle = PoseEngine._calc_angle(a, b, c)
        assert 175 <= angle <= 185

    def test_right_angle(self):
        """Kąt prosty → ~90°."""
        a = (0, 0)
        b = (100, 0)
        c = (100, 100)
        angle = PoseEngine._calc_angle(a, b, c)
        assert 85 <= angle <= 95

    def test_45_degree_angle(self):
        """Kąt 45° — punkty a=(0,100), b=(0,0), c=(100,100)."""
        a = (0, 100)
        b = (0, 0)
        c = (100, 100)
        angle = PoseEngine._calc_angle(a, b, c)
        assert 40 <= angle <= 50

    def test_zero_angle(self):
        """Punkty na siebie → kąt ~0°."""
        a = (100, 0)
        b = (100, 0)
        c = (200, 0)
        angle = PoseEngine._calc_angle(a, b, c)
        assert angle <= 5

    def test_symmetric_angles(self):
        """Symetryczne punkty dają ten sam kąt."""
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
        """Kąt rozwarty > 90°."""
        a = (0, 100)
        b = (100, 0)
        c = (200, 100)
        angle = PoseEngine._calc_angle(a, b, c)
        assert 85 <= angle <= 100

    def test_angle_never_negative(self):
        """Kąt nigdy nie powinien być ujemny."""
        for _ in range(20):
            points = np.random.randint(0, 500, size=(3, 2))
            a = tuple(points[0])
            b = tuple(points[1])
            c = tuple(points[2])
            angle = PoseEngine._calc_angle(a, b, c)
            assert angle >= 0


class TestPoseEngineInit:
    """Testy inicjalizacji silnika."""

    def test_creates_engine(self):
        engine = PoseEngine()
        assert engine is not None
        engine.release()

    def test_initial_state(self):
        engine = PoseEngine()
        assert engine.active_pose_name is None
        assert engine.last_landmarks is None
        engine.release()

    def test_set_pose(self):
        engine = PoseEngine()
        engine.set_pose("🧘 Góra (Tadasana)")
        assert engine.active_pose_name == "🧘 Góra (Tadasana)"
        engine.release()

    def test_set_pose_invalid_raises(self):
        engine = PoseEngine()
        with pytest.raises(ValueError, match="Unknown pose"):
            engine.set_pose("Invalid Pose")
        engine.release()


class TestProcessFrame:
    """Testy przetwarzania klatek."""

    def _make_blank_frame(self, width=640, height=480):
        """Tworzy czarną klatkę testową."""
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

    def test_tip_message_without_pose(self):
        engine = PoseEngine()
        frame = self._make_blank_frame()
        result = engine.process_frame(frame)
        assert isinstance(result["tip"], str)
        assert len(result["tip"]) > 0
        engine.release()
