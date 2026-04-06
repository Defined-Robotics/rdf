"""Load and validate RDF YAML files."""

from __future__ import annotations

from pathlib import Path

import yaml

from .models import PhysicalDescription, Robot


def load(path: str | Path) -> Robot:
    """Load an RDF YAML file and return a validated Robot model.

    If the file contains a ``physical_file`` field, the referenced YAML
    is loaded and merged into the ``physical`` field.  The path is
    resolved relative to the directory containing the RDF file.

    Args:
        path: Path to the ``.rdf.yaml`` file.

    Returns:
        A validated Robot model.

    Raises:
        FileNotFoundError: If the file or referenced physical_file does not exist.
        ValueError: If both ``physical`` and ``physical_file`` are specified.
        pydantic.ValidationError: If the data fails schema validation.
    """
    path = Path(path)
    with path.open() as f:
        data = yaml.safe_load(f)

    physical_file = data.pop("physical_file", None)
    if physical_file is not None:
        if data.get("physical") is not None:
            raise ValueError(
                "Cannot specify both 'physical' and 'physical_file' — use one or the other"
            )
        phys_path = path.parent / physical_file
        with phys_path.open() as f:
            phys_data = yaml.safe_load(f)
        data["physical"] = phys_data

    return Robot.model_validate(data)
