# Getting Started with RDF

## What is RDF?

The Robot Description Framework (RDF) is a YAML format that describes a robot in terms of its **capabilities** — what it can do — rather than low-level hardware details. An RDF file is the source of truth the Defined Robotics toolchain uses to:

- Validate that a task's verbs are compatible with the robot before compilation
- Parameterise verb behaviour (wheel separation, velocity limits, sensor topics)
- Generate URDF for simulation (optional, when `physical` section is present)

Think of it as a passport for your robot. The verb compiler reads it before producing any BT XML.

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
          max_linear_velocity: 0.22
          max_angular_velocity: 2.84
```

This declares a robot with one module (`drive_base`) that provides the `differential_drive` capability. That capability is what allows the `go_to` and `explore` verbs to be used in tasks.

## Real-world example: defined_mvp

The simulation robot (`work/cli/sample/robot.rdf.yaml`) uses two modules:

```yaml
name: test_robot
version: "0.0.1"

modules:
  - name: drive_base
    type: motor_controller
    capabilities:
      - name: differential_drive
        type: differential_drive
        parameters:
          wheel_separation: 0.160
          wheel_radius: 0.033
          max_linear_velocity: 0.22
          max_angular_velocity: 2.84

  - name: lidar_module
    type: sensor
    capabilities:
      - name: laser_scanner
        type: lidar_2d
        parameters:
          range_min: 0.120
          range_max: 3.500
          samples: 360
          update_rate: 5.0
          topic: /scan
```

With this RDF, the robot can run `go_to`, `explore`, `report`, and `wait` tasks. It cannot run a hypothetical `take_photo` verb that requires `rgb_camera` — the compiler will reject it with a clear error.

## How capabilities gate task compilation

When you run:

```bash
defined compile tasks/patrol.task.yaml --rdf robot.rdf.yaml
```

The compiler checks every verb in the task against the RDF before producing any output:

```
✓ go_to      requires: differential_drive   → present
✓ report     requires: (none)               → OK
✓ go_to      requires: differential_drive   → present
✗ take_photo requires: rgb_camera           → MISSING

REJECTED: verb 'take_photo' requires capabilities ['rgb_camera']
not available on robot 'my_robot'
```

No partial XML is produced. The robot either can run the full task or it cannot.

## Adding capabilities

Any string is a valid capability type — the built-in verbs check for specific strings, and custom verbs can check for anything you define. To add a camera to your robot:

```yaml
modules:
  - name: camera_module
    type: camera
    capabilities:
      - name: vision
        type: rgb_camera
        version: "1.0"
        parameters:
          resolution: [640, 480]
          fps: 30
```

Now any verb that declares `required_capabilities: [rgb_camera]` will pass the gate.

## Known capability types

These are the types recognised by the built-in verbs:

| Type | Used by verbs | Typical parameters |
|---|---|---|
| `differential_drive` | `go_to`, `explore` | `wheel_separation`, `wheel_radius`, `max_linear_velocity`, `max_angular_velocity` |
| `lidar_2d` | — (used by Nav2/SLAM indirectly) | `range_min`, `range_max`, `samples`, `update_rate`, `topic` |
| `rgb_camera` | custom verbs | `resolution`, `fps` |
| `depth_camera` | custom verbs | `resolution`, `fps` |
| `imu` | custom verbs | — |
| `wheel_encoders` | — | `ticks_per_revolution` |

Custom types are fully supported — just declare them in your RDF and reference them in your verb definition.

## Using the Python API

```python
from defined_rdf.parser import load
from defined_rdf.registry import CapabilityRegistry

robot = load("robot.rdf.yaml")
registry = CapabilityRegistry(robot)

# Check a single capability
registry.has("differential_drive")  # True
registry.has("rgb_camera")          # False

# Get capability details
cap = registry.get("differential_drive")
print(cap.parameters["wheel_separation"])  # 0.160

# Check a set of requirements (used internally by the verb compiler)
met, missing = registry.check_requirements(["differential_drive", "rgb_camera"])
print(met)      # False
print(missing)  # ["rgb_camera"]
```

## Adding physical description (optional)

For URDF generation, add a `physical` section with links and joints. This is only needed if you want to drive simulation from your RDF — task compilation does not require it.

```yaml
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

## Project structure

```
src/defined_rdf/
  models.py       # Pydantic models (Robot, Module, Capability, physical types)
  parser.py       # YAML loader → Robot
  registry.py     # CapabilityRegistry (has, get, check_requirements)
  validator.py    # Additional semantic validation
examples/
  minimal.rdf.yaml             # Drive only
  defined_mvp.rdf.yaml         # MVP robot (drive + lidar + camera)
  turtlebot3_burger.rdf.yaml   # Full TurtleBot3 Burger with physical description
docs/
  guide.md        # This file
  schema.md       # Full field reference
```

## Running tests

```bash
uv sync
uv run pytest
```
