"""Pydantic models for the Robot Description Framework."""

from __future__ import annotations

from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


# ---------------------------------------------------------------------------
# Physical description models (PoC: RDF as robot manifest)
# All fields optional — fully backward-compatible with capability-only RDFs.
# ---------------------------------------------------------------------------


class Inertia(BaseModel):
    ixx: float = 0.0
    ixy: float = 0.0
    ixz: float = 0.0
    iyy: float = 0.0
    iyz: float = 0.0
    izz: float = 0.0


class Origin(BaseModel):
    xyz: list[float] = Field(default_factory=lambda: [0.0, 0.0, 0.0])
    rpy: list[float] = Field(default_factory=lambda: [0.0, 0.0, 0.0])


class MeshGeometry(BaseModel):
    filename: str


class BoxGeometry(BaseModel):
    size: list[float]  # [x, y, z]


class CylinderGeometry(BaseModel):
    radius: float
    length: float


class SphereGeometry(BaseModel):
    radius: float


class LinkGeometry(BaseModel):
    mesh: MeshGeometry | None = None
    box: BoxGeometry | None = None
    cylinder: CylinderGeometry | None = None
    sphere: SphereGeometry | None = None


class Link(BaseModel):
    name: str
    mass: float = 0.0
    inertia: Inertia = Field(default_factory=Inertia)
    visual: LinkGeometry | None = None
    collision: LinkGeometry | None = None
    origin: Origin = Field(default_factory=Origin)


class Joint(BaseModel):
    name: str
    type: str  # fixed | continuous | revolute | prismatic
    parent: str
    child: str
    origin: Origin = Field(default_factory=Origin)
    axis: list[float] | None = None  # [x, y, z]
    limit: dict[str, float] | None = None  # {lower, upper, effort, velocity}


class PhysicalDescription(BaseModel):
    meshes_package: str | None = None  # ROS package containing meshes, e.g. turtlebot3_description
    links: list[Link] = Field(default_factory=list)
    joints: list[Joint] = Field(default_factory=list)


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
    physical: PhysicalDescription | None = Field(
        default=None,
        description="Optional physical/kinematic description (inline or loaded via physical_file)",
    )
    physical_file: str | None = Field(
        default=None,
        description="Path to external physical description YAML, resolved relative to the RDF file",
    )

    @property
    def capabilities(self) -> list[Capability]:
        """Flatten all capabilities from all modules."""
        return [cap for module in self.modules for cap in module.capabilities]

    def has_capability(self, capability_type: str) -> bool:
        """Check if the robot has a specific capability type."""
        return any(cap.type == capability_type for cap in self.capabilities)
