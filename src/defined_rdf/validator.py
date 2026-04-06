"""Semantic validation for RDF robot descriptions.

Goes beyond schema validation (Pydantic) to check physical self-consistency:
capability parameters vs. physical description geometry and joints.
"""

from __future__ import annotations

import math
from collections.abc import Callable
from dataclasses import dataclass
from enum import Enum

from .models import Capability, Robot


class Severity(str, Enum):
    """Severity level for validation results."""

    ERROR = "error"
    WARNING = "warning"


@dataclass
class ValidationResult:
    """A single validation finding.

    Attributes:
        severity: Whether this is an error or warning.
        capability: The capability type that triggered this result.
        message: Human-readable description of the issue.
    """

    severity: Severity
    capability: str
    message: str

    def __str__(self) -> str:
        """Return formatted string representation."""
        return f"[{self.severity.value}] {self.capability}: {self.message}"


# Absolute tolerance for geometry comparisons (5 mm).
_ABS_TOL = 0.005


def validate(robot: Robot) -> list[ValidationResult]:
    """Validate physical self-consistency of a Robot model.

    Runs all registered capability validators against the robot and
    collects errors and warnings.

    Args:
        robot: A schema-valid Robot model to check.

    Returns:
        A list of ValidationResult objects.  Empty means all checks passed.
    """
    results: list[ValidationResult] = []

    for cap in robot.capabilities:
        validator = _VALIDATORS.get(cap.type)
        if validator is not None:
            results.extend(validator(robot, cap))

    return results


def validate_or_raise(robot: Robot) -> Robot:
    """Validate and raise if any errors are found.

    Warnings are collected but do not cause a raise.

    Args:
        robot: A schema-valid Robot model to check.

    Returns:
        The same Robot instance, unchanged.

    Raises:
        ValueError: If one or more ERROR-level results are found.
    """
    results = validate(robot)
    errors = [r for r in results if r.severity == Severity.ERROR]
    if errors:
        msg = "Robot validation failed:\n" + "\n".join(
            f"  - {e.message}" for e in errors
        )
        raise ValueError(msg)
    return robot


# ---------------------------------------------------------------------------
# Capability-specific validators
# ---------------------------------------------------------------------------

# Type alias for validator functions.
CapabilityValidator = Callable[[Robot, Capability], list[ValidationResult]]


def _validate_differential_drive(
    robot: Robot,
    cap: Capability,
) -> list[ValidationResult]:
    """Check differential-drive parameters and cross-reference physical description.

    Validates:
        - Required parameters (wheel_separation, wheel_radius) are present and positive.
        - Velocity limits are positive when provided.
        - Wheel joints exist and are continuous type (if physical description present).
        - wheel_separation matches joint y-offset distance.
        - wheel_radius matches collision cylinder radii on wheel links.

    Args:
        robot: The full Robot model (used to access physical description).
        cap: The differential_drive capability to validate.

    Returns:
        List of validation errors and warnings.
    """
    results: list[ValidationResult] = []
    params = cap.parameters

    # --- Required parameters ---
    wheel_sep = params.get("wheel_separation")
    wheel_rad = params.get("wheel_radius")

    if wheel_sep is None:
        results.append(ValidationResult(
            Severity.ERROR, cap.type,
            "missing required parameter 'wheel_separation'",
        ))
    elif wheel_sep <= 0:
        results.append(ValidationResult(
            Severity.ERROR, cap.type,
            f"wheel_separation must be positive, got {wheel_sep}",
        ))

    if wheel_rad is None:
        results.append(ValidationResult(
            Severity.ERROR, cap.type,
            "missing required parameter 'wheel_radius'",
        ))
    elif wheel_rad <= 0:
        results.append(ValidationResult(
            Severity.ERROR, cap.type,
            f"wheel_radius must be positive, got {wheel_rad}",
        ))

    max_lin = params.get("max_linear_velocity")
    if max_lin is not None and max_lin <= 0:
        results.append(ValidationResult(
            Severity.ERROR, cap.type,
            f"max_linear_velocity must be positive, got {max_lin}",
        ))

    max_ang = params.get("max_angular_velocity")
    if max_ang is not None and max_ang <= 0:
        results.append(ValidationResult(
            Severity.ERROR, cap.type,
            f"max_angular_velocity must be positive, got {max_ang}",
        ))

    # --- Cross-reference with physical description ---
    if robot.physical is None or not robot.physical.joints:
        return results

    # Find wheel joints: continuous joints whose child link name contains "wheel".
    wheel_joints = [
        j for j in robot.physical.joints
        if j.type == "continuous" and "wheel" in j.child.lower()
    ]

    if len(wheel_joints) < 2:
        results.append(ValidationResult(
            Severity.WARNING, cap.type,
            f"differential_drive expects 2 wheel joints (continuous type), "
            f"found {len(wheel_joints)}",
        ))
    elif len(wheel_joints) > 2:
        results.append(ValidationResult(
            Severity.WARNING, cap.type,
            f"differential_drive expects exactly 2 wheel joints, "
            f"found {len(wheel_joints)}",
        ))

    # Check wheel_separation against joint y-offsets.
    if len(wheel_joints) == 2 and wheel_sep is not None and wheel_sep > 0:
        y_positions = [j.origin.xyz[1] for j in wheel_joints]
        measured_sep = abs(y_positions[0] - y_positions[1])
        if not math.isclose(wheel_sep, measured_sep, abs_tol=_ABS_TOL):
            results.append(ValidationResult(
                Severity.ERROR, cap.type,
                f"wheel_separation={wheel_sep} does not match "
                f"joint y-offset distance={measured_sep:.4f}",
            ))

    # Check wheel_radius against wheel link collision cylinders.
    if wheel_rad is not None and wheel_rad > 0:
        links_by_name = {link.name: link for link in robot.physical.links}
        for wj in wheel_joints:
            link = links_by_name.get(wj.child)
            if link and link.collision and link.collision.cylinder:
                cyl_radius = link.collision.cylinder.radius
                if not math.isclose(wheel_rad, cyl_radius, abs_tol=_ABS_TOL):
                    results.append(ValidationResult(
                        Severity.ERROR, cap.type,
                        f"wheel_radius={wheel_rad} does not match "
                        f"collision cylinder radius={cyl_radius} "
                        f"on link '{wj.child}'",
                    ))

    return results


def _validate_lidar_2d(
    robot: Robot,
    cap: Capability,
) -> list[ValidationResult]:
    """Check lidar_2d parameters for internal consistency.

    Validates:
        - range_min < range_max when both are provided.
        - samples and update_rate are positive when provided.

    Args:
        robot: The full Robot model (unused for now, kept for API consistency).
        cap: The lidar_2d capability to validate.

    Returns:
        List of validation errors and warnings.
    """
    results: list[ValidationResult] = []
    params = cap.parameters

    range_min = params.get("range_min")
    range_max = params.get("range_max")
    if range_min is not None and range_max is not None and range_min >= range_max:
        results.append(ValidationResult(
            Severity.ERROR, cap.type,
            f"range_min ({range_min}) must be less than range_max ({range_max})",
        ))

    samples = params.get("samples")
    if samples is not None and samples <= 0:
        results.append(ValidationResult(
            Severity.ERROR, cap.type,
            f"samples must be positive, got {samples}",
        ))

    update_rate = params.get("update_rate")
    if update_rate is not None and update_rate <= 0:
        results.append(ValidationResult(
            Severity.ERROR, cap.type,
            f"update_rate must be positive, got {update_rate}",
        ))

    return results


# Registry mapping capability type -> validator function.
_VALIDATORS: dict[str, CapabilityValidator] = {
    "differential_drive": _validate_differential_drive,
    "lidar_2d": _validate_lidar_2d,
}
