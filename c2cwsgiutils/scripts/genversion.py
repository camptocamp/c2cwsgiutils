#!/usr/bin/env python3
# Copyright (c) 2026, Camptocamp SA

import json
import logging
import re
import sys
import warnings
from importlib.metadata import Distribution, distributions
from pathlib import Path
from typing import cast

_SRC_VERSION_RE = re.compile(r"^.*\(([^=]*)===?([^=]*)\)$")
_VERSION_RE = re.compile(r"^([^=]*)==([^=]*)$")
_LOG = logging.getLogger(__name__)


def _get_package_version(comp: str) -> tuple[str | None, str | None]:
    """
    Parse plain and editable versions.

    See test_genversion.py for examples.
    """
    src_matcher = _SRC_VERSION_RE.match(comp)
    matcher = src_matcher or _VERSION_RE.match(comp)
    if matcher:
        return cast("tuple[str, str]", matcher.groups())
    if len(comp) > 0 and comp[:3] != "-e ":
        print("Cannot parse package version: " + comp)
    return None, None


def _get_packages_version() -> dict[str, str]:
    result = {}
    for dist in distributions():
        try:
            name = dist.metadata["Name"]
        except KeyError:
            # Some distributions (e.g. legacy or system packages) lack standard metadata.
            continue
        version = dist.version
        if version is None:
            continue
        if _is_editable(dist):
            # `pip freeze` reports editable installs without version control as `===latest`;
            # reproduce that behavior regardless of the installer (pip, uv, poetry, ...).
            version = "latest"
        result[name] = version
    return dict(sorted(result.items(), key=lambda item: item[0].lower()))


def _is_editable(dist: Distribution) -> bool:
    """Detect an editable install via ``direct_url.json``, without relying on the installer."""
    direct_url = dist.read_text("direct_url.json")
    if direct_url is None:
        return False
    data = json.loads(direct_url)
    return bool(data.get("dir_info", {}).get("editable"))


def deprecated() -> None:
    """Run the command and print a deprecated notice."""
    warnings.warn(
        "c2cwsgiutils_genversion.py is deprecated; use c2cwsgiutils-genversion instead",
        stacklevel=2,
    )
    return main()


def main() -> None:
    """Run the command."""
    if len(sys.argv) == 2:
        git_tag = None
        git_hash = sys.argv[1]
    else:
        git_tag = sys.argv[1]
        git_hash = sys.argv[2]
    report = {"main": {"git_hash": git_hash}, "packages": _get_packages_version()}
    if git_tag is not None:
        report["main"]["git_tag"] = git_tag
    with Path("versions.json").open("w", encoding="utf-8") as file:
        json.dump(report, file, indent=2)


if __name__ == "__main__":
    main()
