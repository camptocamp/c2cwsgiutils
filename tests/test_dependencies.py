# Copyright (c) 2026, Camptocamp SA

import tomllib
from pathlib import Path
from typing import Any

# Pyramid needs pkg_resources, removed in setuptools 82, then the cap is required only
# for the extras that pull pyramid in.
_PYRAMID_EXTRAS = {"all", "standard", "waitress", "webserver"}


def _pyproject() -> dict[str, Any]:
    path = Path(__file__).parents[1] / "pyproject.toml"
    return tomllib.loads(path.read_text(encoding="utf-8"))


def test_setuptools_is_optional() -> None:
    """Check that setuptools does not constrain the consumers not using pyramid."""
    pyproject = _pyproject()
    assert pyproject["tool"]["poetry"]["dependencies"]["setuptools"]["optional"] is True
    assert not [
        dependency
        for dependency in pyproject["project"]["dependencies"]
        if dependency.startswith("setuptools")
    ]


def test_setuptools_capped_only_on_pyramid_extras() -> None:
    """Check that the extras pulling pyramid in keep the setuptools cap."""
    pyproject = _pyproject()
    for name, dependencies in pyproject["project"]["optional-dependencies"].items():
        capped = "setuptools<81.0.0" in dependencies
        assert capped == (name in _PYRAMID_EXTRAS), name
    for name, dependencies in pyproject["tool"]["poetry"]["extras"].items():
        assert ("setuptools" in dependencies) == (name in _PYRAMID_EXTRAS), name
