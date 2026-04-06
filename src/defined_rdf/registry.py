"""In-memory capability registry."""

from __future__ import annotations

from .models import Capability, Robot


class CapabilityRegistry:
    """Registry of capabilities available on the current robot."""

    def __init__(self, robot: Robot) -> None:
        """Initialise the registry from a validated Robot model.

        Args:
            robot: A schema-valid Robot instance whose capabilities will be
                indexed by type for fast lookup.
        """
        self._robot = robot
        self._capabilities: dict[str, Capability] = {
            cap.type: cap for cap in robot.capabilities
        }

    @property
    def robot_name(self) -> str:
        """Return the robot's name."""
        return self._robot.name

    def has(self, capability_type: str) -> bool:
        """Check if a capability type is registered."""
        return capability_type in self._capabilities

    def get(self, capability_type: str) -> Capability | None:
        """Get a capability by type, or None if not registered."""
        return self._capabilities.get(capability_type)

    def list_types(self) -> list[str]:
        """List all registered capability types."""
        return list(self._capabilities.keys())

    def check_requirements(self, required: list[str]) -> tuple[bool, list[str]]:
        """Check if all required capabilities are available.

        Returns (all_met, missing_list).
        """
        missing = [r for r in required if not self.has(r)]
        return (len(missing) == 0, missing)
