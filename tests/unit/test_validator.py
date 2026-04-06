"""Tests for semantic validation of RDF robot descriptions."""

from __future__ import annotations

from pathlib import Path

import pytest

from defined_rdf.models import (
    Capability,
    CylinderGeometry,
    Joint,
    Link,
    LinkGeometry,
    Module,
    Origin,
    PhysicalDescription,
    Robot,
)
from defined_rdf.parser import load
from defined_rdf.validator import Severity, validate, validate_or_raise

EXAMPLES_DIR = Path(__file__).resolve().parent.parent.parent / "examples"


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _make_diff_drive_robot(
    wheel_separation: float = 0.160,
    wheel_radius: float = 0.033,
    max_linear_velocity: float = 0.22,
    max_angular_velocity: float = 2.84,
    joint_y_left: float = 0.080,
    joint_y_right: float = -0.080,
    collision_radius: float = 0.033,
    joint_type: str = "continuous",
    extra_params: dict | None = None,
    include_physical: bool = True,
) -> Robot:
    """Build a minimal diff-drive Robot with physical description for testing.

    Args:
        wheel_separation: Value for the capability parameter.
        wheel_radius: Value for the capability parameter.
        max_linear_velocity: Value for the capability parameter.
        max_angular_velocity: Value for the capability parameter.
        joint_y_left: Y offset of the left wheel joint.
        joint_y_right: Y offset of the right wheel joint.
        collision_radius: Cylinder radius on wheel link collision geometry.
        joint_type: Joint type for wheel joints.
        extra_params: Additional capability parameters to merge in.
        include_physical: Whether to include a physical description.

    Returns:
        A Robot model ready for validation.
    """
    params: dict = {
        "wheel_separation": wheel_separation,
        "wheel_radius": wheel_radius,
        "max_linear_velocity": max_linear_velocity,
        "max_angular_velocity": max_angular_velocity,
    }
    if extra_params:
        params.update(extra_params)

    cap = Capability(name="nav", type="differential_drive", parameters=params)
    modules = [Module(name="drive", type="motor_controller", capabilities=[cap])]

    physical = None
    if include_physical:
        wheel_collision = LinkGeometry(
            cylinder=CylinderGeometry(radius=collision_radius, length=0.018),
        )
        physical = PhysicalDescription(
            links=[
                Link(name="base_link", mass=1.0),
                Link(
                    name="wheel_left_link",
                    mass=0.028,
                    collision=wheel_collision,
                ),
                Link(
                    name="wheel_right_link",
                    mass=0.028,
                    collision=wheel_collision,
                ),
            ],
            joints=[
                Joint(
                    name="wheel_left_joint",
                    type=joint_type,
                    parent="base_link",
                    child="wheel_left_link",
                    origin=Origin(xyz=[0.0, joint_y_left, 0.023]),
                    axis=[0.0, 0.0, 1.0],
                ),
                Joint(
                    name="wheel_right_joint",
                    type=joint_type,
                    parent="base_link",
                    child="wheel_right_link",
                    origin=Origin(xyz=[0.0, joint_y_right, 0.023]),
                    axis=[0.0, 0.0, 1.0],
                ),
            ],
        )

    return Robot(name="test_bot", modules=modules, physical=physical)


# ---------------------------------------------------------------------------
# Differential drive — happy path
# ---------------------------------------------------------------------------


class TestDiffDriveValid:
    """Tests where the robot should pass validation cleanly."""

    def test_consistent_robot_passes(self) -> None:
        """A fully consistent diff-drive robot produces no results."""
        robot = _make_diff_drive_robot()
        results = validate(robot)
        assert results == []

    def test_turtlebot3_burger_passes(self) -> None:
        """The reference TB3 Burger RDF should pass validation."""
        robot = load(EXAMPLES_DIR / "turtlebot3_burger.rdf.yaml")
        results = validate(robot)
        errors = [r for r in results if r.severity == Severity.ERROR]
        assert errors == []

    def test_no_physical_description_passes(self) -> None:
        """A capability-only RDF (no physical) should pass parameter checks."""
        robot = _make_diff_drive_robot(include_physical=False)
        results = validate(robot)
        assert results == []

    def test_validate_or_raise_returns_robot(self) -> None:
        """validate_or_raise returns the robot when valid."""
        robot = _make_diff_drive_robot()
        assert validate_or_raise(robot) is robot


# ---------------------------------------------------------------------------
# Differential drive — parameter errors
# ---------------------------------------------------------------------------


class TestDiffDriveParamErrors:
    """Tests for missing or invalid capability parameters."""

    def test_missing_wheel_separation(self) -> None:
        """Missing wheel_separation should produce an error."""
        robot = _make_diff_drive_robot()
        # Remove the parameter from the capability.
        robot.modules[0].capabilities[0].parameters.pop("wheel_separation")
        results = validate(robot)
        assert any("wheel_separation" in r.message for r in results)
        assert results[0].severity == Severity.ERROR

    def test_missing_wheel_radius(self) -> None:
        """Missing wheel_radius should produce an error."""
        robot = _make_diff_drive_robot()
        robot.modules[0].capabilities[0].parameters.pop("wheel_radius")
        results = validate(robot)
        assert any("wheel_radius" in r.message for r in results)

    def test_negative_wheel_separation(self) -> None:
        """Negative wheel_separation should produce an error."""
        robot = _make_diff_drive_robot(wheel_separation=-0.1)
        results = validate(robot)
        assert any("positive" in r.message and "wheel_separation" in r.message for r in results)

    def test_zero_wheel_radius(self) -> None:
        """Zero wheel_radius should produce an error."""
        robot = _make_diff_drive_robot(wheel_radius=0)
        results = validate(robot)
        assert any("wheel_radius" in r.message for r in results)

    def test_negative_max_linear_velocity(self) -> None:
        """Negative max_linear_velocity should produce an error."""
        robot = _make_diff_drive_robot(max_linear_velocity=-1.0)
        results = validate(robot)
        assert any("max_linear_velocity" in r.message for r in results)

    def test_negative_max_angular_velocity(self) -> None:
        """Negative max_angular_velocity should produce an error."""
        robot = _make_diff_drive_robot(max_angular_velocity=-1.0)
        results = validate(robot)
        assert any("max_angular_velocity" in r.message for r in results)

    def test_validate_or_raise_raises_on_error(self) -> None:
        """validate_or_raise should raise ValueError on errors."""
        robot = _make_diff_drive_robot(wheel_separation=-0.1)
        with pytest.raises(ValueError, match="validation failed"):
            validate_or_raise(robot)


# ---------------------------------------------------------------------------
# Differential drive — physical cross-reference errors
# ---------------------------------------------------------------------------


class TestDiffDriveCrossRef:
    """Tests for mismatches between capabilities and physical description."""

    def test_wheel_separation_mismatch(self) -> None:
        """wheel_separation != joint y-offset distance should error."""
        robot = _make_diff_drive_robot(
            wheel_separation=0.300,  # claimed
            joint_y_left=0.080,      # actual distance = 0.160
            joint_y_right=-0.080,
        )
        results = validate(robot)
        errors = [r for r in results if r.severity == Severity.ERROR]
        assert any("does not match" in r.message and "y-offset" in r.message for r in errors)

    def test_wheel_radius_mismatch(self) -> None:
        """wheel_radius != collision cylinder radius should error."""
        robot = _make_diff_drive_robot(
            wheel_radius=0.050,        # claimed
            collision_radius=0.033,    # actual
        )
        results = validate(robot)
        errors = [r for r in results if r.severity == Severity.ERROR]
        assert any("does not match" in r.message and "cylinder" in r.message for r in errors)

    def test_within_tolerance_passes(self) -> None:
        """Slight differences within tolerance should pass."""
        robot = _make_diff_drive_robot(
            wheel_radius=0.0335,       # 0.5mm off from 0.033
            collision_radius=0.033,
        )
        results = validate(robot)
        errors = [r for r in results if r.severity == Severity.ERROR]
        assert errors == []

    def test_non_continuous_wheel_joints_warns(self) -> None:
        """Wheel joints that aren't continuous should produce a warning."""
        robot = _make_diff_drive_robot(joint_type="fixed")
        results = validate(robot)
        warnings = [r for r in results if r.severity == Severity.WARNING]
        assert any("wheel joints" in r.message for r in warnings)


# ---------------------------------------------------------------------------
# Lidar 2D
# ---------------------------------------------------------------------------


class TestLidar2DValidation:
    """Tests for lidar_2d capability validation."""

    def test_valid_lidar_passes(self) -> None:
        """A valid lidar config produces no errors."""
        cap = Capability(
            name="lidar", type="lidar_2d",
            parameters={"range_min": 0.12, "range_max": 3.5, "samples": 360, "update_rate": 5.0},
        )
        robot = Robot(
            name="test",
            modules=[Module(name="sensor", type="sensor", capabilities=[cap])],
        )
        results = validate(robot)
        assert results == []

    def test_range_min_ge_range_max(self) -> None:
        """range_min >= range_max should error."""
        cap = Capability(
            name="lidar", type="lidar_2d",
            parameters={"range_min": 5.0, "range_max": 3.5},
        )
        robot = Robot(
            name="test",
            modules=[Module(name="sensor", type="sensor", capabilities=[cap])],
        )
        results = validate(robot)
        assert any("range_min" in r.message for r in results)

    def test_negative_samples(self) -> None:
        """Negative samples should error."""
        cap = Capability(
            name="lidar", type="lidar_2d",
            parameters={"samples": -10},
        )
        robot = Robot(
            name="test",
            modules=[Module(name="sensor", type="sensor", capabilities=[cap])],
        )
        results = validate(robot)
        assert any("samples" in r.message for r in results)

    def test_negative_update_rate(self) -> None:
        """Negative update_rate should error."""
        cap = Capability(
            name="lidar", type="lidar_2d",
            parameters={"update_rate": -1.0},
        )
        robot = Robot(
            name="test",
            modules=[Module(name="sensor", type="sensor", capabilities=[cap])],
        )
        results = validate(robot)
        assert any("update_rate" in r.message for r in results)


# ---------------------------------------------------------------------------
# Full example files
# ---------------------------------------------------------------------------


class TestExampleFiles:
    """Run validation on all example RDF files."""

    def test_defined_mvp_passes(self) -> None:
        """defined_mvp.rdf.yaml should have no errors (no physical section)."""
        robot = load(EXAMPLES_DIR / "defined_mvp.rdf.yaml")
        results = validate(robot)
        errors = [r for r in results if r.severity == Severity.ERROR]
        assert errors == []

    def test_minimal_passes(self) -> None:
        """minimal.rdf.yaml should have no errors."""
        robot = load(EXAMPLES_DIR / "minimal.rdf.yaml")
        results = validate(robot)
        errors = [r for r in results if r.severity == Severity.ERROR]
        assert errors == []
