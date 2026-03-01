"""Load and validate RDF YAML files."""

from __future__ import annotations

from pathlib import Path

import yaml

from .models import Robot


def load(path: str | Path) -> Robot:
    """Load an RDF YAML file and return a validated Robot model."""
    path = Path(path)
    with path.open() as f:
        data = yaml.safe_load(f)
    return Robot.model_validate(data)
