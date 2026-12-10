"""A real `uv sync` of a core-only install home: needs uv and the network."""

import shutil
import subprocess
from pathlib import Path

import pytest

from claudechestra_setup.adapters import SubprocessRunner
from claudechestra_setup.catalog import load_catalog
from claudechestra_setup.plan import home_pyproject
from claudechestra_setup.steps import install_home

pytestmark = [
    pytest.mark.integration,
    pytest.mark.skipif(shutil.which("uv") is None, reason="needs uv"),
]


def test_core_only_home_installs_the_claudechestra_cli(tmp_path: Path) -> None:
    home = tmp_path / "home"
    pyproject = home_pyproject(load_catalog(), [], monitoring=True)

    result = install_home(home, pyproject, SubprocessRunner(), upgrade=False)

    assert result.status == "done", result.detail
    assert (home / "uv.lock").is_file()
    for script in ("claudechestra", "claudechestra-monitoring"):
        version = subprocess.run(
            [str(home / ".venv" / "bin" / script), "--version"],
            capture_output=True,
            text=True,
            check=True,
        )
        assert version.stdout.startswith(f"{script} 0.1.")
