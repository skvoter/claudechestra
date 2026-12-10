from collections.abc import Callable
from pathlib import Path

import pytest

from claudechestra_setup.ports import CommandOutcome
from claudechestra_setup.steps import (
    api_key,
    doctor,
    install_home,
    preflight,
    system_tools,
    write_config,
)
from tests.catalogs import catalog_with_module
from tests.fakes import FakeKeychain, FakeRunner, ScriptedPrompter

PYPROJECT = '[project]\nname = "claudechestra-home"\n'


def on_path(*tools: str) -> Callable[[str], str | None]:
    return lambda name: f"/usr/bin/{name}" if name in tools else None


# --- preflight ------------------------------------------------------------------------------


def test_preflight_passes_on_a_mac_with_git_and_uv() -> None:
    result = preflight(on_path("git", "uv"), "Darwin")

    assert result.status == "ok"


@pytest.mark.parametrize(
    ("tools", "system", "needle"),
    [
        pytest.param(("uv",), "Darwin", "git", id="no-git"),
        pytest.param(("git",), "Darwin", "uv", id="no-uv"),
        pytest.param(("git", "uv"), "Linux", "macOS", id="not-a-mac"),
    ],
)
def test_preflight_fails_with_a_hint(tools: tuple[str, ...], system: str, needle: str) -> None:
    result = preflight(on_path(*tools), system)

    assert result.status == "failed"
    assert needle in result.detail
    assert result.hint


# --- install home ---------------------------------------------------------------------------


def test_install_home_writes_pyproject_and_syncs_in_the_home(tmp_path: Path) -> None:
    home = tmp_path / "home"
    runner = FakeRunner()

    result = install_home(home, PYPROJECT, runner, upgrade=False)

    assert result.status == "done"
    assert (home / "pyproject.toml").read_text() == PYPROJECT
    assert runner.calls == [(("uv", "sync"), home)]


def test_install_home_does_not_rewrite_an_unchanged_pyproject(tmp_path: Path) -> None:
    home = tmp_path / "home"
    install_home(home, PYPROJECT, FakeRunner(), upgrade=False)
    before = (home / "pyproject.toml").stat().st_mtime_ns
    runner = FakeRunner()

    result = install_home(home, PYPROJECT, runner, upgrade=False)

    assert result.status == "ok"
    assert (home / "pyproject.toml").stat().st_mtime_ns == before
    assert runner.argvs() == [("uv", "sync")]


def test_install_home_rewrites_a_changed_pyproject(tmp_path: Path) -> None:
    home = tmp_path / "home"
    install_home(home, PYPROJECT, FakeRunner(), upgrade=False)

    result = install_home(home, PYPROJECT + "# more\n", FakeRunner(), upgrade=False)

    assert result.status == "done"
    assert (home / "pyproject.toml").read_text().endswith("# more\n")


def test_install_home_upgrade_relocks_before_sync(tmp_path: Path) -> None:
    runner = FakeRunner()

    result = install_home(tmp_path, PYPROJECT, runner, upgrade=True)

    assert result.status == "done"
    assert runner.argvs() == [("uv", "lock", "--upgrade"), ("uv", "sync")]


def test_install_home_reports_a_uv_failure_with_its_output(tmp_path: Path) -> None:
    runner = FakeRunner({("uv", "sync"): CommandOutcome(1, "a\nb\nerror: conflicting URLs")})

    result = install_home(tmp_path, PYPROJECT, runner, upgrade=False)

    assert result.status == "failed"
    assert "conflicting URLs" in result.detail


# --- system tools ---------------------------------------------------------------------------


def test_system_tools_warns_about_missing_requirements() -> None:
    entries = catalog_with_module().modules

    assert system_tools(entries, on_path()).status == "warn"
    assert "ffmpeg" in system_tools(entries, on_path()).detail
    assert system_tools(entries, on_path("ffmpeg")).status == "ok"
    assert system_tools([], on_path()).status == "ok"


# --- config ---------------------------------------------------------------------------------


def test_write_config_creates_a_missing_file(tmp_path: Path) -> None:
    path = tmp_path / "cfg" / "config.toml"

    result = write_config(path, 'vault = "~/Vault"\n', ["notes"])

    assert result.status == "done"
    assert path.read_text() == 'vault = "~/Vault"\n'


def test_write_config_never_touches_an_existing_file(tmp_path: Path) -> None:
    path = tmp_path / "config.toml"
    original = b'vault = "~/Mine"  # mine\nenabled_modules = ["notes"]\n'
    path.write_bytes(original)

    result = write_config(path, 'vault = "~/Other"\n', ["notes", "audio_mastering"])

    assert result.status == "ok"
    assert path.read_bytes() == original
    assert result.hint is not None
    assert 'enabled_modules = ["notes", "audio_mastering"]' in result.hint


def test_write_config_needs_no_hint_when_everything_is_enabled(tmp_path: Path) -> None:
    path = tmp_path / "config.toml"
    path.write_text('vault = "~/V"\nenabled_modules = ["notes"]\n')

    assert write_config(path, "", ["notes"]).hint is None


# --- API key --------------------------------------------------------------------------------


def test_api_key_present_asks_nothing() -> None:
    prompter = ScriptedPrompter()

    result = api_key(FakeKeychain("sk-present"), prompter, interactive=True)

    assert result.status == "ok"
    assert prompter.asked == []


def test_api_key_missing_is_stored_and_never_shown() -> None:
    keychain = FakeKeychain()
    secret = "sk-ant-very-secret-value"

    result = api_key(keychain, ScriptedPrompter([f"  {secret}  "]), interactive=True)

    assert result.status == "done"
    assert keychain.key == secret
    assert secret not in f"{result.detail} {result.hint} {result.output}"


def test_api_key_empty_answer_fails() -> None:
    keychain = FakeKeychain()

    result = api_key(keychain, ScriptedPrompter(["   "]), interactive=True)

    assert result.status == "failed"
    assert keychain.key is None


def test_api_key_missing_without_questions_fails_with_a_hint() -> None:
    result = api_key(FakeKeychain(), ScriptedPrompter(), interactive=False)

    assert result.status == "failed"
    assert result.hint is not None
    assert "keyring set claudechestra anthropic_api_key" in result.hint


# --- doctor ---------------------------------------------------------------------------------


@pytest.mark.parametrize(("code", "status"), [(0, "ok"), (1, "failed")])
def test_doctor_passes_output_and_exit_code_through(tmp_path: Path, code: int, status: str) -> None:
    config = tmp_path / "config.toml"
    runner = FakeRunner({(): CommandOutcome(code, "✓ git\n✗ vault")})

    result = doctor(tmp_path, config, runner)

    assert result.status == status
    assert result.output == "✓ git\n✗ vault"
    assert runner.argvs() == [
        (str(tmp_path / ".venv" / "bin" / "claudechestra"), "doctor", "--config", str(config))
    ]
