
"""Testy struktury definicji poz jogi."""

import pytest
from yogaai.yoga_poses import YOGA_POSES, MP


class TestMPConstants:
    """Testy indeksów punktów MediaPipe."""

    def test_all_landmarks_present(self):
        required = [
            "left_shoulder", "right_shoulder",
            "left_elbow", "right_elbow",
            "left_wrist", "right_wrist",
            "left_hip", "right_hip",
            "left_knee", "right_knee",
            "left_ankle", "right_ankle",
        ]
        for name in required:
            assert name in MP, f"Missing landmark: {name}"

    def test_landmark_indices_in_valid_range(self):
        """MediaPipe Pose ma 33 punkty (0-32)."""
        for name, idx in MP.items():
            assert 0 <= idx <= 32, f"{name} has invalid index {idx}"

    def test_no_duplicate_indices(self):
        indices = list(MP.values())
        assert len(indices) == len(set(indices)), "Duplicate landmark indices found"


class TestPoseDefinitions:
    """Testy struktury każdej pozy."""

    def test_poses_exist(self):
        assert len(YOGA_POSES) > 0, "No poses defined"

    def test_every_pose_has_required_keys(self):
        required_keys = {"description", "hold_seconds", "joints"}
        for name, pose in YOGA_POSES.items():
            missing = required_keys - set(pose.keys())
            assert not missing, f"Pose '{name}' missing keys: {missing}"

    def test_every_pose_has_positive_hold_time(self):
        for name, pose in YOGA_POSES.items():
            assert pose["hold_seconds"] > 0, f"Pose '{name}' has invalid hold_seconds"

    def test_every_joint_has_required_fields(self):
        joint_fields = {"points", "min", "max", "tip_low", "tip_high"}
        for pose_name, pose in YOGA_POSES.items():
            for joint_name, joint in pose["joints"].items():
                missing = joint_fields - set(joint.keys())
                assert not missing, \
                    f"Pose '{pose_name}', joint '{joint_name}' missing: {missing}"

    def test_joint_points_are_media_landmarks(self):
        valid_indices = set(MP.values())
        for pose_name, pose in YOGA_POSES.items():
            for joint_name, joint in pose["joints"].items():
                points = joint["points"]
                assert len(points) == 3, \
                    f"Pose '{pose_name}', joint '{joint_name}' needs 3 points"
                for p in points:
                    assert p in valid_indices, \
                        f"Invalid landmark index {p} in '{pose_name}'/'{joint_name}'"

    def test_min_less_than_max(self):
        for pose_name, pose in YOGA_POSES.items():
            for joint_name, joint in pose["joints"].items():
                assert joint["min"] < joint["max"], \
                    f"Pose '{pose_name}', joint '{joint_name}': min >= max"

    def test_angle_ranges_reasonable(self):
        """Kąty powinny być w zakresie 0-360."""
        for pose_name, pose in YOGA_POSES.items():
            for joint_name, joint in pose["joints"].items():
                assert 0 <= joint["min"] <= 360
                assert 0 <= joint["max"] <= 360

    def test_tips_are_nonempty_strings(self):
        for pose_name, pose in YOGA_POSES.items():
            for joint_name, joint in pose["joints"].items():
                assert isinstance(joint["tip_low"], str) and len(joint["tip_low"]) > 0
                # tip_high moze byc puste gdy max >= 185 (kat nigdy nie przekroczy 180)
                assert isinstance(joint["tip_high"], str)


class TestPoseNames:
    """Testy nazw poz."""

    def test_all_poses_have_unique_names(self):
        names = list(YOGA_POSES.keys())
        assert len(names) == len(set(names)), "Duplicate pose names found"

    def test_poses_have_descriptions(self):
        for name, pose in YOGA_POSES.items():
            assert len(pose["description"]) > 10, \
                f"Pose '{name}' description too short"
