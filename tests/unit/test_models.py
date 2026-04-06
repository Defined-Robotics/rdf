"""Tests for defined_rdf models, parser, and registry."""

from __future__ import annotations

import tempfile
from pathlib import Path

import pytest
import yaml as _yaml

from defined_rdf.models import Capability, CapabilityType, Module, Robot
from defined_rdf.parser import load
from defined_rdf.registry import CapabilityRegistry

EXAMPLES_DIR = Path(__file__).resolve().parent.parent.parent / "examples"


# ---------------------------------------------------------------------------
# Model creation
# ---------------------------------------------------------------------------

class TestModels:

    def test_capability_creation(self):
        cap = Capability(name="nav", type="differential_drive", parameters={"max_vel": 0.5})
        assert cap.name == "nav"
        assert cap.type == "differential_drive"
        assert cap.version == "1.0"
        assert cap.parameters["max_vel"] == 0.5

    def test_capability_defaults(self):
        cap = Capability(name="x", type="y")
        assert cap.version == "1.0"
        assert cap.parameters == {}

    def test_module_creation(self):
        cap = Capability(name="nav", type="differential_drive")
        mod = Module(name="drive", type="motor_controller", capabilities=[cap])
        assert mod.name == "drive"
        assert len(mod.capabilities) == 1

    def test_robot_capabilities_flattened(self):
        caps_a = [Capability(name="a", type="t1")]
        caps_b = [Capability(name="b", type="t2"), Capability(name="c", type="t3")]
        robot = Robot(
            name="test",
            modules=[
                Module(name="m1", type="x", capabilities=caps_a),
                Module(name="m2", type="y", capabilities=caps_b),
            ],
        )
        assert len(robot.capabilities) == 3
        assert {c.type for c in robot.capabilities} == {"t1", "t2", "t3"}

    def test_robot_has_capability(self):
        robot = Robot(
            name="test",
            modules=[
                Module(
                    name="m",
                    type="x",
                    capabilities=[Capability(name="nav", type="differential_drive")],
                ),
            ],
        )
        assert robot.has_capability("differential_drive") is True
        assert robot.has_capability("lidar_2d") is False

    def test_capability_type_enum_values(self):
        assert CapabilityType.DIFFERENTIAL_DRIVE.value == "differential_drive"
        assert CapabilityType.RGB_CAMERA.value == "rgb_camera"


# ---------------------------------------------------------------------------
# Parser — YAML loading
# ---------------------------------------------------------------------------

class TestParser:

    def test_load_mvp(self):
        robot = load(EXAMPLES_DIR / "defined_mvp.rdf.yaml")
        assert robot.name == "defined_mvp"
        assert robot.version == "0.0.1"
        assert len(robot.modules) == 3
        assert robot.has_capability("differential_drive")
        assert robot.has_capability("rgb_camera")
        assert robot.has_capability("wheel_encoders")

    def test_load_minimal(self):
        robot = load(EXAMPLES_DIR / "minimal.rdf.yaml")
        assert robot.name == "minimal_bot"
        assert len(robot.modules) == 1
        assert robot.has_capability("differential_drive")
        assert robot.has_capability("rgb_camera") is False

    def test_load_nonexistent_raises(self):
        with pytest.raises(FileNotFoundError):
            load("/nonexistent/path.yaml")

    def test_mvp_parameters(self):
        robot = load(EXAMPLES_DIR / "defined_mvp.rdf.yaml")
        nav_cap = next(c for c in robot.capabilities if c.type == "differential_drive")
        assert nav_cap.parameters["wheel_separation"] == 0.160
        assert nav_cap.parameters["wheel_radius"] == 0.033

    def test_physical_file_import(self):
        """physical_file should be resolved and merged into the physical field."""
        robot = load(EXAMPLES_DIR / "defined_mvp.rdf.yaml")
        assert robot.physical is not None
        assert len(robot.physical.links) > 0
        assert len(robot.physical.joints) > 0
        # Verify wheel links exist from the imported file.
        link_names = {link.name for link in robot.physical.links}
        assert "wheel_left_link" in link_names
        assert "wheel_right_link" in link_names

    def test_physical_file_not_found(self):
        """Referencing a missing physical_file should raise FileNotFoundError."""
        data = {
            "name": "test",
            "physical_file": "nonexistent.yaml",
            "modules": [],
        }
        with tempfile.NamedTemporaryFile(suffix=".rdf.yaml", mode="w", delete=False) as f:
            _yaml.dump(data, f)
            tmp_path = f.name
        with pytest.raises(FileNotFoundError):
            load(tmp_path)


# ---------------------------------------------------------------------------
# Registry
# ---------------------------------------------------------------------------

class TestRegistry:

    @pytest.fixture()
    def mvp_registry(self):
        robot = load(EXAMPLES_DIR / "defined_mvp.rdf.yaml")
        return CapabilityRegistry(robot)

    def test_robot_name(self, mvp_registry):
        assert mvp_registry.robot_name == "defined_mvp"

    def test_has(self, mvp_registry):
        assert mvp_registry.has("differential_drive") is True
        assert mvp_registry.has("lidar_2d") is True
        assert mvp_registry.has("depth_camera") is False

    def test_get(self, mvp_registry):
        cap = mvp_registry.get("rgb_camera")
        assert cap is not None
        assert cap.name == "vision"
        assert mvp_registry.get("nonexistent") is None

    def test_list_types(self, mvp_registry):
        types = mvp_registry.list_types()
        assert set(types) == {"differential_drive", "wheel_encoders", "rgb_camera", "lidar_2d"}

    def test_check_requirements_pass(self, mvp_registry):
        met, missing = mvp_registry.check_requirements(["differential_drive"])
        assert met is True
        assert missing == []

    def test_check_requirements_fail(self, mvp_registry):
        met, missing = mvp_registry.check_requirements(["differential_drive", "depth_camera"])
        assert met is False
        assert missing == ["depth_camera"]

    def test_check_requirements_empty(self, mvp_registry):
        met, missing = mvp_registry.check_requirements([])
        assert met is True
        assert missing == []
