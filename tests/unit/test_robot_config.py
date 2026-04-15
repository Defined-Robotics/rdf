"""Tests for RobotConfig extraction from Robot models."""

from __future__ import annotations

from pathlib import Path

import pytest

from defined_rdf.models import Capability, Module, Robot
from defined_rdf.parser import load
from defined_rdf.robot_config import DriveConfig, RobotConfig, extract_robot_config

EXAMPLES_DIR = Path(__file__).resolve().parent.parent.parent / "examples"


def _find_workspace_root() -> Path | None:
    """Walk up from this file to find the workspace root (has deliverables/)."""
    p = Path(__file__).resolve()
    while p != p.parent:
        if (p / "deliverables").is_dir():
            return p
        p = p.parent
    return None


_ws_root = _find_workspace_root()
BOTCRATE_ROBOTS = _ws_root / "deliverables" / "botcrate" / "robots" if _ws_root else None

needs_workspace = pytest.mark.skipif(
    BOTCRATE_ROBOTS is None, reason="workspace root with deliverables/ not found"
)


# ---------------------------------------------------------------------------
# DriveConfig
# ---------------------------------------------------------------------------


class TestDriveConfig:

    def test_creation(self):
        dc = DriveConfig(
            wheel_separation=0.160,
            wheel_radius=0.033,
            max_linear_velocity=0.22,
            max_angular_velocity=2.84,
        )
        assert dc.wheel_separation == 0.160
        assert dc.wheel_radius == 0.033
        assert dc.max_linear_velocity == 0.22
        assert dc.max_angular_velocity == 2.84


# ---------------------------------------------------------------------------
# RobotConfig
# ---------------------------------------------------------------------------


class TestRobotConfig:

    def test_has_sensor(self):
        rc = RobotConfig(
            name="test",
            drive=DriveConfig(
                wheel_separation=0.16, wheel_radius=0.033,
                max_linear_velocity=0.22, max_angular_velocity=2.84,
            ),
            sensors={"lidar_2d": {"range_min": 0.12}},
        )
        assert rc.has_sensor("lidar_2d") is True
        assert rc.has_sensor("rgb_camera") is False

    def test_sensor_params(self):
        rc = RobotConfig(
            name="test",
            drive=DriveConfig(
                wheel_separation=0.16, wheel_radius=0.033,
                max_linear_velocity=0.22, max_angular_velocity=2.84,
            ),
            sensors={"lidar_2d": {"range_min": 0.12, "range_max": 3.5}},
        )
        params = rc.sensor_params("lidar_2d")
        assert params["range_min"] == 0.12
        assert params["range_max"] == 3.5

    def test_sensor_params_missing_raises(self):
        rc = RobotConfig(
            name="test",
            drive=DriveConfig(
                wheel_separation=0.16, wheel_radius=0.033,
                max_linear_velocity=0.22, max_angular_velocity=2.84,
            ),
            sensors={},
        )
        with pytest.raises(KeyError):
            rc.sensor_params("rgb_camera")


# ---------------------------------------------------------------------------
# extract_robot_config
# ---------------------------------------------------------------------------


class TestExtractRobotConfig:

    @needs_workspace
    def test_burger_cam(self):
        """burger_cam has drive + lidar + camera."""
        robot = load(BOTCRATE_ROBOTS / "burger_cam.rdf.yaml")
        config = extract_robot_config(robot)

        assert config.name == "turtlebot3_burger_cam"
        assert config.drive.wheel_separation == 0.160
        assert config.drive.wheel_radius == 0.033
        assert config.drive.max_linear_velocity == 0.22
        assert config.drive.max_angular_velocity == 2.84

        assert config.has_sensor("lidar_2d")
        assert config.sensor_params("lidar_2d")["range_min"] == 0.120
        assert config.sensor_params("lidar_2d")["range_max"] == 3.500
        assert config.sensor_params("lidar_2d")["samples"] == 360

        assert config.has_sensor("rgb_camera")
        assert config.sensor_params("rgb_camera")["resolution_width"] == 640
        assert config.sensor_params("rgb_camera")["fps"] == 30

    @needs_workspace
    def test_burger(self):
        """burger has drive + lidar, no camera."""
        robot = load(BOTCRATE_ROBOTS / "burger.rdf.yaml")
        config = extract_robot_config(robot)

        assert config.name == "turtlebot3_burger"
        assert config.has_sensor("lidar_2d")
        assert config.has_sensor("rgb_camera") is False

    @needs_workspace
    def test_minimal(self):
        """minimal has drive only, no sensors."""
        robot = load(BOTCRATE_ROBOTS / "minimal.rdf.yaml")
        config = extract_robot_config(robot)

        assert config.name == "minimal_bot"
        assert config.drive.wheel_separation == 0.160
        assert config.sensors == {}

    def test_no_drive_raises(self):
        """A robot with no differential_drive should raise ValueError."""
        robot = Robot(
            name="broken",
            modules=[
                Module(
                    name="sensor",
                    type="sensor",
                    capabilities=[
                        Capability(name="lidar", type="lidar_2d", parameters={"range_min": 0.1}),
                    ],
                ),
            ],
        )
        with pytest.raises(ValueError, match="differential_drive"):
            extract_robot_config(robot)

    def test_unknown_capability_types_preserved(self):
        """Capabilities that aren't drive or known sensors should be preserved in sensors dict."""
        robot = Robot(
            name="custom",
            modules=[
                Module(
                    name="drive",
                    type="motor_controller",
                    capabilities=[
                        Capability(
                            name="diff",
                            type="differential_drive",
                            parameters={
                                "wheel_separation": 0.2,
                                "wheel_radius": 0.05,
                                "max_linear_velocity": 1.0,
                                "max_angular_velocity": 3.0,
                            },
                        ),
                    ],
                ),
                Module(
                    name="gps",
                    type="sensor",
                    capabilities=[
                        Capability(
                            name="gps_module",
                            type="gps",
                            parameters={"accuracy": 2.5},
                        ),
                    ],
                ),
            ],
        )
        config = extract_robot_config(robot)
        assert config.has_sensor("gps")
        assert config.sensor_params("gps")["accuracy"] == 2.5

    @needs_workspace
    def test_wheel_encoders_excluded_from_sensors(self):
        """wheel_encoders is part of the drive system, not a standalone sensor."""
        robot = load(BOTCRATE_ROBOTS / "burger.rdf.yaml")
        config = extract_robot_config(robot)
        assert config.has_sensor("wheel_encoders") is False

    def test_mvp_example(self):
        """Test against the examples/defined_mvp.rdf.yaml."""
        robot = load(EXAMPLES_DIR / "defined_mvp.rdf.yaml")
        config = extract_robot_config(robot)

        assert config.name == "defined_mvp"
        assert config.drive.wheel_separation == 0.160
        assert config.has_sensor("lidar_2d")
        assert config.has_sensor("rgb_camera")
