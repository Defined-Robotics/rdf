# Changelog

All notable changes to `defined-rdf` are documented here.

Contributors: add entries under `[Unreleased]` as part of your PR.
Release PRs (`release/vX.Y.Z`) promote `[Unreleased]` → the versioned heading.

---

## [0.0.2] - 2026-04-06

### Changed
- Apply Python conventions: `from __future__ import annotations`, Google-style docstrings, `collections.abc.Callable`, test layout moved to `tests/unit/`
- Bump `requires-python` to `>=3.12`
- Add `uv.lock` via workspace uv setup

## [0.0.1] - 2026-03-21

### Added
- Initial package scaffold: `defined_rdf` with Pydantic models, YAML parser, capability registry, and validator
- `PhysicalDescription` schema (DR-014): inertia, links, joints, geometry types
- TurtleBot3 Burger example RDF (`examples/turtlebot3_burger.rdf.yaml`)
- Pytest suite with unit and integration tests

---

## [Unreleased]

_No unreleased changes yet._
