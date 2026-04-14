"""Target-agnostic robot configuration extracted from RDF.

RobotConfig is the bridge between a parsed RDF Robot model and any
target (sim or hardware).  It extracts drive parameters and a dynamic
sensor map so that consumers (CLI target layer, capability_reporter)
don't need to understand the RDF module/capability nesting.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from .models import Robot

# Capability types that are part of the drive system, not standalone sensors.
_DRIVE_CAPABILITY_TYPES = frozenset({"differential_drive", "wheel_encoders"})


@dataclass(frozen=True)
class DriveConfig:
    """Drive parameters -- always present (every robot moves)."""

    wheel_separation: float
    wheel_radius: float
    max_linear_velocity: float
    max_angular_velocity: float


@dataclass(frozen=True)
class RobotConfig:
    """Target-agnostic robot configuration extracted from RDF.

    Capabilities stored dynamically -- adding new types (IMU, GPS,
    depth_camera) doesn't change this structure.
    """

    name: str
    drive: DriveConfig
    sensors: dict[str, dict[str, Any]] = field(default_factory=dict)

    def has_sensor(self, sensor_type: str) -> bool:
        """Return True if the robot has the given sensor type."""
        return sensor_type in self.sensors

    def sensor_params(self, sensor_type: str) -> dict[str, Any]:
        """Return parameters for the given sensor type.

        Raises:
            KeyError: If the sensor type is not present.
        """
        return self.sensors[sensor_type]


def extract_robot_config(robot: Robot) -> RobotConfig:
    """Extract a RobotConfig from a parsed Robot model.

    Args:
        robot: Parsed RDF Robot model.

    Returns:
        A RobotConfig with drive parameters and dynamic sensor map.

    Raises:
        ValueError: If the robot has no ``differential_drive`` capability.
    """
    drive_cap = next(
        (c for c in robot.capabilities if c.type == "differential_drive"),
        None,
    )
    if drive_cap is None:
        msg = (
            f"Robot '{robot.name}' has no differential_drive capability. "
            "Every robot must have a drive system."
        )
        raise ValueError(msg)

    p = drive_cap.parameters
    drive = DriveConfig(
        wheel_separation=p["wheel_separation"],
        wheel_radius=p["wheel_radius"],
        max_linear_velocity=p["max_linear_velocity"],
        max_angular_velocity=p["max_angular_velocity"],
    )

    sensors: dict[str, dict[str, Any]] = {}
    for cap in robot.capabilities:
        if cap.type in _DRIVE_CAPABILITY_TYPES:
            continue
        sensors[cap.type] = dict(cap.parameters)

    return RobotConfig(name=robot.name, drive=drive, sensors=sensors)
