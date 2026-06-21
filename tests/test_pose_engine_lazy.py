"""Test that PoseEngine lazily initializes MediaPipe.

The previous design called `mp_pose.Pose(...)` in `__init__`, which loads
the model and takes 1-2s before the GUI even appears. Lazy init via a
property delays the load until the first `process_frame()` call.

These tests patch `mediapipe.solutions.pose` in place (no sys.modules
pollution) and re-import pose_engine to pick up the patch.
"""
import sys
from unittest.mock import MagicMock


def test_pose_engine_does_not_initialize_in_constructor():
    """Creating PoseEngine() must not call mp_pose.Pose()."""
    import mediapipe
    original = mediapipe.solutions.pose
    try:
        mediapipe.solutions.pose = MagicMock()
        sys.path.insert(0, "src")
        if "yogaai.pose_engine" in sys.modules:
            del sys.modules["yogaai.pose_engine"]
        from yogaai.pose_engine import PoseEngine
        PoseEngine()
        assert mediapipe.solutions.pose.Pose.call_count == 0, (
            f"mp_pose.Pose() was called {mediapipe.solutions.pose.Pose.call_count} "
            f"time(s) during __init__ — should be lazy"
        )
    finally:
        mediapipe.solutions.pose = original


def test_pose_engine_initializes_pose_on_first_use():
    """The first access of the `pose` property must trigger Pose() exactly once."""
    import mediapipe
    original = mediapipe.solutions.pose
    try:
        mediapipe.solutions.pose = MagicMock()
        sys.path.insert(0, "src")
        if "yogaai.pose_engine" in sys.modules:
            del sys.modules["yogaai.pose_engine"]
        from yogaai.pose_engine import PoseEngine
        engine = PoseEngine()
        assert mediapipe.solutions.pose.Pose.call_count == 0

        _ = engine.pose
        assert mediapipe.solutions.pose.Pose.call_count == 1, (
            f"First access of .pose must call mp_pose.Pose() once, "
            f"got {mediapipe.solutions.pose.Pose.call_count}"
        )

        _ = engine.pose
        assert mediapipe.solutions.pose.Pose.call_count == 1, (
            f"Second access of .pose must not re-init, "
            f"got {mediapipe.solutions.pose.Pose.call_count} calls"
        )
    finally:
        mediapipe.solutions.pose = original

