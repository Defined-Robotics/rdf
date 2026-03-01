"""Pydantic models for the Robot Description Framework."""

from __future__ import annotations

from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


class CapabilityType(str, Enum):
    """Known capability types."""

    DIFFERENTIAL_DRIVE = "differential_drive"
    RGB_CAMERA = "rgb_camera"
    DEPTH_CAMERA = "depth_camera"
    LIDAR_2D = "lidar_2d"
    IMU = "imu"
    WHEEL_ENCODERS = "wheel_encoders"


class Capability(BaseModel):
    """A single capability that a robot module provides."""

    name: str = Field(..., description="Capability identifier (e.g. 'differential_drive')")
    type: str = Field(..., description="Capability type from CapabilityType enum or custom string")
    version: str = Field(default="1.0", description="Capability version")
    parameters: dict[str, Any] = Field(default_factory=dict, description="Capability-specific parameters")


class Module(BaseModel):
    """A hardware module that provides capabilities."""

    name: str = Field(..., description="Module identifier (e.g. 'drive_base')")
    type: str = Field(..., description="Module type (e.g. 'motor_controller')")
    capabilities: list[Capability] = Field(default_factory=list)
    parameters: dict[str, Any] = Field(default_factory=dict, description="Module-specific parameters")


class Robot(BaseModel):
    """Top-level robot description."""

    name: str = Field(..., description="Robot name")
    version: str = Field(default="0.0.1", description="RDF version")
    description: str = Field(default="", description="Human-readable description")
    modules: list[Module] = Field(default_factory=list)

    @property
    def capabilities(self) -> list[Capability]:
        """Flatten all capabilities from all modules."""
        return [cap for module in self.modules for cap in module.capabilities]

    def has_capability(self, capability_type: str) -> bool:
        """Check if the robot has a specific capability type."""
        return any(cap.type == capability_type for cap in self.capabilities)
