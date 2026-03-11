# Getting Started with RDF

## What is RDF?

The Robot Description Framework (RDF) is a YAML format for describing robots in terms of their capabilities rather than low-level hardware details. An RDF file tells the Defined Robotics toolchain what your robot *can do* -- navigate, sense, report -- so the verb compiler can validate tasks against actual hardware.

## Writing your first RDF file

Create `robot.rdf.yaml`:

```yaml
name: my_robot
version: "0.0.1"
description: "A simple differential drive robot"

modules:
  - name: drive_base
    type: motor_controller
    capabilities:
      - name: navigation
        type: differential_drive
        version: "1.0"
        parameters:
          wheel_separation: 0.287
          wheel_radius: 0.033
```

This declares a robot with one module (`drive_base`) that provides the `differential_drive` capability.

## Loading and validating

```python
from defined_rdf.parser import load

robot = load("robot.rdf.yaml")
print(robot.name)          # "my_robot"
print(len(robot.modules))  # 1
print(robot.has_capability("differential_drive"))  # True
```

`load()` parses the YAML, validates it against the Pydantic schema, and returns a `Robot` object. Invalid files raise a `pydantic.ValidationError`.

## Using the capability registry

The `CapabilityRegistry` provides lookup and requirement-checking:

```python
from defined_rdf.parser import load
from defined_rdf.registry import CapabilityRegistry

robot = load("robot.rdf.yaml")
registry = CapabilityRegistry(robot)

# Check if a capability exists
registry.has("differential_drive")  # True
registry.has("rgb_camera")          # False

# Get capability details
cap = registry.get("differential_drive")
print(cap.parameters["wheel_separation"])  # 0.287

# Validate requirements (used by the verb compiler)
met, missing = registry.check_requirements(["differential_drive", "lidar_2d"])
print(met)      # False
print(missing)  # ["lidar_2d"]
```

## Adding physical description (optional)

For URDF generation, add a `physical` section with links and joints:

```yaml
name: my_robot
version: "0.0.1"
modules:
  - name: drive_base
    type: motor_controller
    capabilities:
      - name: navigation
        type: differential_drive

physical:
  links:
    - name: base_link
      mass: 1.0
      visual:
        box:
          size: [0.2, 0.15, 0.05]
    - name: wheel_left_link
      mass: 0.1
      visual:
        cylinder:
          radius: 0.033
          length: 0.018
  joints:
    - name: wheel_left_joint
      type: continuous
      parent: base_link
      child: wheel_left_link
      origin:
        xyz: [0, 0.08, 0]
        rpy: [-1.5708, 0, 0]
      axis: [0, 0, 1]
```

See `examples/turtlebot3_burger.rdf.yaml` for a complete physical description.

## Running tests

```bash
pip install -e ".[dev]"
pytest
```

## Project structure

```
src/defined_rdf/
  models.py       # Pydantic models (Robot, Module, Capability, physical types)
  parser.py       # YAML loader
  registry.py     # Capability registry
tests/
  test_models.py  # 17 tests covering models, parser, and registry
examples/
  minimal.rdf.yaml             # Minimal RDF (drive only)
  defined_mvp.rdf.yaml         # MVP robot (drive + lidar + camera)
  turtlebot3_burger.rdf.yaml   # Full TurtleBot3 Burger with physical description
schema/
  robot.rdf.schema.json        # JSON Schema (generated from Pydantic models)
docs/
  guide.md        # This file
  schema.md       # Full field reference
```
