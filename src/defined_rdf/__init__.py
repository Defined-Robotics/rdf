"""
Defined RDF — Capability-first robot descriptions.

This package provides Pydantic models, a YAML parser, a capability registry,
and a semantic validator for the Robot Description Framework (RDF).  RDF
describes robots by *what they can do* (capabilities) rather than only by
physical properties.

Usage:
    from defined_rdf.parser import load
    from defined_rdf.registry import CapabilityRegistry
    from defined_rdf.validator import validate

    robot = load("my_robot.rdf.yaml")
    registry = CapabilityRegistry(robot)
    results = validate(robot)
"""

from __future__ import annotations

__version__ = "0.0.1"

from .robot_config import DriveConfig, RobotConfig, extract_robot_config  # noqa: F401
from .validator import validate, validate_or_raise  # noqa: F401
