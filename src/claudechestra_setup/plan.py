"""Pure functions: what setup writes, from the catalog and the user's choices."""

import tomllib
from collections.abc import Sequence
from pathlib import Path

import tomli_w

from claudechestra_setup.catalog import Catalog

BUILT_IN_MODULES = ("notes",)
"""Modules that ship inside core; always enabled in a config setup writes."""

_HEADER = (
    "# Managed by claudechestra-setup: re-run it to change the installed modules.\n"
    "# Edits here are overwritten.\n"
)


def home_pyproject(catalog: Catalog, module_ids: Sequence[str], *, monitoring: bool) -> str:
    """The install home's ``pyproject.toml``: core, the chosen modules, optionally monitoring."""
    entries = [catalog.core, *(catalog.module(i) for i in module_ids)]
    if monitoring:
        entries.append(catalog.monitoring)
    project = {
        "project": {
            "name": "claudechestra-home",
            "version": "0",
            "requires-python": ">=3.12",
            "dependencies": [e.requirement() for e in entries],
        },
        "tool": {"uv": {"package": False}},
    }
    return _HEADER + tomli_w.dumps(project)


def enabled_modules(module_ids: Sequence[str]) -> list[str]:
    """The ``enabled_modules`` value: the built-in modules, then the chosen ones."""
    return [*BUILT_IN_MODULES, *module_ids]


def config_text(vault: Path, enabled: Sequence[str]) -> str:
    """A new ``config.toml`` with exactly ``vault`` and ``enabled_modules``."""
    return tomli_w.dumps({"vault": str(vault), "enabled_modules": list(enabled)})


def unknown_modules(catalog: Catalog, module_ids: Sequence[str]) -> list[str]:
    """The ids in ``module_ids`` the catalog does not list, in order."""
    known = {m.id for m in catalog.modules}
    return [i for i in module_ids if i not in known]


def missing_enabled(existing_config: str, wanted: Sequence[str]) -> list[str]:
    """The ids in ``wanted`` that an existing config does not enable.

    An unreadable config enables nothing as far as this hint goes; core's ``doctor``
    reports the actual problem.
    """
    try:
        enabled = tomllib.loads(existing_config).get("enabled_modules", [])
    except tomllib.TOMLDecodeError:
        enabled = []
    return [i for i in wanted if i not in enabled]


def vault_from_config(existing_config: str) -> str | None:
    """The ``vault`` setting of an existing config, or None if it has none or is unreadable."""
    try:
        value = tomllib.loads(existing_config).get("vault")
    except tomllib.TOMLDecodeError:
        return None
    return value if isinstance(value, str) else None
