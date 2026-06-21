"""Test _check_body_visible logic in PoseEngine.

The function decides whether the user is fully in frame (at least 4 of the
8 key body landmarks visible). The test verifies the required landmark
indices and edge cases.
"""
import sys
from unittest.mock import MagicMock


def test_check_body_visible_required_indices():
    """The required landmark indices must include shoulders, hips, knees, ankles."""
    with open("src/yogaai/pose_engine.py") as f:
        source = f.read()
    # Indices: 11,12 shoulders, 23,24 hips, 25,26 knees, 27,28 ankles
    for idx in [11, 12, 23, 24, 25, 26, 27, 28]:
        assert str(idx) in source, (
            f"required landmark index {idx} missing in _check_body_visible"
        )


def test_check_body_visible_threshold_4():
    """At least 4 of 8 landmarks must be visible (visibility > 0.5)."""
    sys.path.insert(0, "src")
    from yogaai.pose_engine import PoseEngine
    engine = PoseEngine.__new__(PoseEngine)  # bypass __init__

    # Build 33 mock landmarks, all with visibility=0
    landmarks = [MagicMock(visibility=0.0) for _ in range(33)]
    # Only 3 visible
    landmarks[11].visibility = 0.9
    landmarks[12].visibility = 0.9
    landmarks[23].visibility = 0.9
    assert engine._check_body_visible(landmarks) is False, (
        "With 3 visible landmarks, _check_body_visible must return False"
    )

    # 4 visible — boundary, should return True
    landmarks[24].visibility = 0.9
    assert engine._check_body_visible(landmarks) is True, (
        "With 4 visible landmarks (boundary), must return True"
    )


def test_check_body_visible_below_threshold():
    """Visibility <= 0.5 should not count toward the threshold."""
    sys.path.insert(0, "src")
    from yogaai.pose_engine import PoseEngine
    engine = PoseEngine.__new__(PoseEngine)

    landmarks = [MagicMock(visibility=0.0) for _ in range(33)]
    # Set 4 to exactly 0.5 (boundary, not >)
    for idx in [11, 12, 23, 24]:
        landmarks[idx].visibility = 0.5
    assert engine._check_body_visible(landmarks) is False, (
        "visibility=0.5 must NOT count (> 0.5 required)"
    )
