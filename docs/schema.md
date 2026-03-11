# RDF Format Reference

## Annotated example

```yaml
name: my_robot                    # Required. Robot identifier.
version: "0.0.1"                  # Optional. Defaults to "0.0.1".
description: "A patrol robot"     # Optional.

modules:                          # List of hardware modules.
  - name: drive_base              # Required. Module identifier.
    type: motor_controller        # Required. Module type.
    parameters: {}                # Optional. Module-level params.
    capabilities:                 # List of capabilities this module provides.
      - name: navigation          # Required. Capability identifier.
        type: differential_drive  # Required. Capability type (see known types below).
        version: "1.0"            # Optional. Defaults to "1.0".
        parameters:               # Optional. Capability-specific params.
          wheel_separation: 0.160
          wheel_radius: 0.033

physical:                         # Optional. Physical/kinematic description.
  meshes_package: my_description  # Optional. ROS package containing mesh files.
  links:                          # List of rigid bodies.
    - name: base_link
      mass: 1.0                   # kg. Defaults to 0.
      inertia:                    # Optional. Defaults to zeros.
        ixx: 0.001
        iyy: 0.001
        izz: 0.001
      origin:                     # Optional. Defaults to [0,0,0], [0,0,0].
        xyz: [0, 0, 0.05]
        rpy: [0, 0, 0]
      visual:                     # Optional. One of: mesh, box, cylinder, sphere.
        box:
          size: [0.2, 0.15, 0.05]
      collision:                  # Optional. Same geometry options as visual.
        box:
          size: [0.2, 0.15, 0.05]
  joints:                         # List of joints connecting links.
    - name: wheel_left_joint
      type: continuous            # fixed | continuous | revolute | prismatic
      parent: base_link
      child: wheel_left_link
      origin:
        xyz: [0, 0.08, 0]
        rpy: [-1.5708, 0, 0]
      axis: [0, 0, 1]            # Optional. Rotation/translation axis.
      limit:                      # Optional. For revolute/prismatic joints.
        lower: -3.14
        upper: 3.14
        effort: 10.0
        velocity: 1.0
```

## Field reference

### Robot (top-level)

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `name` | string | yes | Robot identifier |
| `version` | string | no | RDF version (default: `"0.0.1"`) |
| `description` | string | no | Human-readable description |
| `modules` | list[Module] | no | Hardware modules |
| `physical` | PhysicalDescription | no | Physical/kinematic description |

### Module

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `name` | string | yes | Module identifier (e.g. `drive_base`) |
| `type` | string | yes | Module type (e.g. `motor_controller`, `sensor`, `camera`) |
| `capabilities` | list[Capability] | no | Capabilities this module provides |
| `parameters` | dict | no | Module-level parameters |

### Capability

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `name` | string | yes | Capability identifier |
| `type` | string | yes | Capability type (see known types) |
| `version` | string | no | Version (default: `"1.0"`) |
| `parameters` | dict | no | Capability-specific parameters |

### Known capability types

`differential_drive`, `rgb_camera`, `depth_camera`, `lidar_2d`, `imu`, `wheel_encoders`

Custom types are allowed -- any string is accepted.

### PhysicalDescription

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `meshes_package` | string | no | ROS package containing mesh files |
| `links` | list[Link] | no | Rigid bodies |
| `joints` | list[Joint] | no | Joints connecting links |

### Link

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `name` | string | yes | Link identifier |
| `mass` | float | no | Mass in kg (default: 0) |
| `inertia` | Inertia | no | Inertia tensor (defaults to zeros) |
| `visual` | LinkGeometry | no | Visual geometry |
| `collision` | LinkGeometry | no | Collision geometry |
| `origin` | Origin | no | Pose relative to parent |

### Joint

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `name` | string | yes | Joint identifier |
| `type` | string | yes | `fixed`, `continuous`, `revolute`, or `prismatic` |
| `parent` | string | yes | Parent link name |
| `child` | string | yes | Child link name |
| `origin` | Origin | no | Joint origin pose |
| `axis` | list[float] | no | Rotation/translation axis `[x, y, z]` |
| `limit` | dict | no | Joint limits: `lower`, `upper`, `effort`, `velocity` |

### LinkGeometry

Exactly one of: `mesh`, `box`, `cylinder`, `sphere`.

| Geometry | Fields |
|----------|--------|
| `mesh` | `filename` (string, required) |
| `box` | `size` (list[float], `[x, y, z]`) |
| `cylinder` | `radius` (float), `length` (float) |
| `sphere` | `radius` (float) |
