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
    """3x3 inertia tensor (symmetric) in kg·m²."""

    ixx: float = 0.0
    ixy: float = 0.0
    ixz: float = 0.0
    iyy: float = 0.0
    iyz: float = 0.0
    izz: float = 0.0


class Origin(BaseModel):
    """Rigid-body pose expressed as translation and Euler angles (RPY)."""

    xyz: list[float] = Field(default_factory=lambda: [0.0, 0.0, 0.0])
    rpy: list[float] = Field(default_factory=lambda: [0.0, 0.0, 0.0])


class MeshGeometry(BaseModel):
    """Reference to an external mesh file."""

    filename: str


class BoxGeometry(BaseModel):
    """Axis-aligned box geometry with dimensions [x, y, z] in metres."""

    size: list[float]  # [x, y, z]


class CylinderGeometry(BaseModel):
    """Cylinder geometry defined by radius and length in metres."""

    radius: float
    length: float


class SphereGeometry(BaseModel):
    """Sphere geometry defined by radius in metres."""

    radius: float


class LinkGeometry(BaseModel):
    """Geometry for a link's visual or collision shape.

    Exactly one of the geometry variants should be set.
    """

    mesh: MeshGeometry | None = None
    box: BoxGeometry | None = None
    cylinder: CylinderGeometry | None = None
    sphere: SphereGeometry | None = None


class Link(BaseModel):
    """A rigid body in the robot's kinematic chain."""

    name: str
    mass: float = 0.0
    inertia: Inertia = Field(default_factory=Inertia)
    visual: LinkGeometry | None = None
    collision: LinkGeometry | None = None
    origin: Origin = Field(default_factory=Origin)


class Joint(BaseModel):
    """A kinematic joint connecting a parent link to a child link."""

    name: str
    type: str  # fixed | continuous | revolute | prismatic
    parent: str
    child: str
    origin: Origin = Field(default_factory=Origin)
    axis: list[float] | None = None  # [x, y, z]
    limit: dict[str, float] | None = None  # {lower, upper, effort, velocity}


class PhysicalDescription(BaseModel):
    """Optional kinematic and geometric description of the robot body."""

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
        """Return a flat list of all capabilities across all modules."""
        return [cap for module in self.modules for cap in module.capabilities]

    def has_capability(self, capability_type: str) -> bool:
        """Return ``True`` if any module provides the given capability type.

        Args:
            capability_type: The capability type string to look for
                (e.g. ``"differential_drive"``).

        Returns:
            ``True`` if the capability is present, ``False`` otherwise.
        """
        return any(cap.type == capability_type for cap in self.capabilities)
