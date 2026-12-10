from dataclasses import replace
from pathlib import Path

import pytest
from typer.testing import CliRunner

from claudechestra_setup.adapters import TyperPrompter
from claudechestra_setup.catalog import load_catalog
from claudechestra_setup.cli import Deps, make_app
from claudechestra_setup.ports import CommandOutcome
from tests.catalogs import catalog_with_module
from tests.fakes import FakeKeychain, FakeRunner, ScriptedPrompter

DOCTOR_OK = "✓ git\n0 failures, 0 warnings"


def which(name: str) -> str | None:
    return f"/opt/homebrew/bin/{name}"


def make_deps(**changes: object) -> Deps:
    deps = Deps(
        runner=FakeRunner({(): CommandOutcome(0, "")}),
        keychain=FakeKeychain("sk-present"),
        prompter=ScriptedPrompter(),
        which=which,
        system="Darwin",
        catalog=load_catalog(),
    )
    return replace(deps, **changes)  # type: ignore[arg-type]


@pytest.fixture
def paths(tmp_path: Path) -> dict[str, Path]:
    return {
        "home": tmp_path / "home",
        "config": tmp_path / "cfg" / "config.toml",
        "vault": tmp_path / "Vault",
    }


def invoke(deps: Deps, paths: dict[str, Path], *args: str, input: str | None = None):  # type: ignore[no-untyped-def]
    base = [
        "--home", str(paths["home"]),
        "--config", str(paths["config"]),
        "--vault", str(paths["vault"]),
    ]  # fmt: skip
    return CliRunner().invoke(make_app(lambda: deps), [*base, *args], input=input)


def test_dry_run_writes_and_runs_nothing(paths: dict[str, Path]) -> None:
    deps = make_deps()

    result = invoke(deps, paths, "--dry-run", "--yes", "--vault-url", "https://x/v.git")

    assert result.exit_code == 0, result.output
    assert "claudechestra-core @ git+https://github.com/skvoter/claudechestra-core@main" in (
        result.output
    )
    assert 'enabled_modules = [\n    "notes",\n]' in result.output
    assert "git clone https://x/v.git" in result.output
    assert not paths["home"].exists()
    assert not paths["config"].exists()
    assert isinstance(deps.runner, FakeRunner)
    assert deps.runner.calls == []


def test_unknown_module_fails_before_anything_is_written(paths: dict[str, Path]) -> None:
    deps = make_deps()

    result = invoke(deps, paths, "--yes", "--module", "video")

    assert result.exit_code == 2
    assert "video" in result.output
    assert not paths["home"].exists()


def test_failed_preflight_stops_everything(paths: dict[str, Path]) -> None:
    deps = make_deps(system="Linux")

    result = invoke(deps, paths, "--yes")

    assert result.exit_code == 1
    assert "macOS" in result.output
    assert not paths["home"].exists()


def test_yes_without_vault_url_for_a_missing_vault_fails(paths: dict[str, Path]) -> None:
    result = invoke(make_deps(), paths, "--yes")

    assert result.exit_code == 1
    assert "--vault-url" in result.output
    assert paths["config"].exists()  # steps before the vault still ran


def test_full_run_then_a_second_run_changes_nothing(paths: dict[str, Path]) -> None:
    paths["vault"].mkdir()
    runner = FakeRunner({("uv",): CommandOutcome(0, ""), (): CommandOutcome(0, DOCTOR_OK)})
    deps = make_deps(runner=runner)

    first = invoke(deps, paths, "--yes")
    second = invoke(deps, paths, "--yes")

    assert first.exit_code == 0, first.output
    assert "✓ install" in first.output
    assert "✓ config" in first.output
    assert DOCTOR_OK in first.output
    assert second.exit_code == 0, second.output
    for name in ("install", "config", "API key", "vault", "doctor"):
        assert f"· {name}" in second.output
    assert "launchd" in second.output  # next steps


def test_doctor_failure_is_the_exit_code(paths: dict[str, Path]) -> None:
    paths["vault"].mkdir()
    runner = FakeRunner({("uv",): CommandOutcome(0, ""), (): CommandOutcome(1, "✗ vault")})

    result = invoke(make_deps(runner=runner), paths, "--yes")

    assert result.exit_code == 1
    assert "✗ vault" in result.output


def test_existing_config_decides_the_vault(paths: dict[str, Path], tmp_path: Path) -> None:
    other = tmp_path / "OtherVault"
    other.mkdir()
    paths["config"].parent.mkdir(parents=True)
    paths["config"].write_text(f'vault = "{other}"\nenabled_modules = ["notes"]\n')

    result = invoke(make_deps(), paths, "--yes")

    assert result.exit_code == 0, result.output
    assert f"{other} exists" in result.output
    assert not paths["vault"].exists()


def test_interactive_run_asks_for_modules_monitoring_and_the_key(
    paths: dict[str, Path],
) -> None:
    paths["vault"].mkdir()
    keychain = FakeKeychain()
    prompter = ScriptedPrompter([True, True, "sk-ant-typed"])
    deps = make_deps(catalog=catalog_with_module(), keychain=keychain, prompter=prompter)

    result = invoke(deps, paths)

    assert result.exit_code == 0, result.output
    assert len(prompter.asked) == 3
    assert "audio_mastering" in prompter.asked[0]
    assert "ffmpeg" in prompter.asked[0]
    assert keychain.key == "sk-ant-typed"
    text = (paths["home"] / "pyproject.toml").read_text()
    assert "claudechestra-audio-mastering" in text
    assert "claudechestra-monitoring" in text
    assert '"audio_mastering"' in paths["config"].read_text()
    assert "sk-ant-typed" not in result.output


def test_module_question_is_skipped_when_the_catalog_has_none(paths: dict[str, Path]) -> None:
    paths["vault"].mkdir()
    prompter = ScriptedPrompter([False])  # only the monitoring question

    result = invoke(make_deps(prompter=prompter), paths)

    assert result.exit_code == 0, result.output
    assert len(prompter.asked) == 1
    assert "monitoring" in prompter.asked[0].lower()


def test_terminal_prompter_reads_answers_and_hides_the_key(paths: dict[str, Path]) -> None:
    keychain = FakeKeychain()
    deps = make_deps(prompter=TyperPrompter(), keychain=keychain)
    vault_url_answer = str(paths["vault"].parent / "missing-remote.git")

    result = invoke(
        deps,
        paths,
        "--no-monitoring",
        input=f"sk-ant-from-terminal\n{vault_url_answer}\n",
    )

    assert keychain.key == "sk-ant-from-terminal"
    assert "sk-ant-from-terminal" not in result.output
    assert vault_url_answer in result.output  # echoed by the prompt, then cloned (fake runner)


def run_cli(deps: Deps, args: list[str], input: str | None = None):  # type: ignore[no-untyped-def]
    return CliRunner().invoke(make_app(lambda: deps), args, input=input)


def test_yes_without_vault_uses_the_default_folder(paths: dict[str, Path]) -> None:
    args = ["--home", str(paths["home"]), "--config", str(paths["config"])]

    result = run_cli(make_deps(), [*args, "--yes", "--dry-run"])

    assert result.exit_code == 0, result.output
    assert str(Path("~/Vault").expanduser()) in result.output


def test_vault_folder_is_asked_when_not_given(paths: dict[str, Path], tmp_path: Path) -> None:
    asked_vault = tmp_path / "AskedVault"
    prompter = ScriptedPrompter([False, str(asked_vault)])
    args = ["--home", str(paths["home"]), "--config", str(paths["config"]), "--dry-run"]

    result = run_cli(make_deps(prompter=prompter), args)

    assert result.exit_code == 0, result.output
    assert prompter.asked[1].startswith("Folder for your vault")
    assert str(asked_vault) in result.output


def test_dry_run_leaves_an_existing_setup_alone(paths: dict[str, Path]) -> None:
    paths["vault"].mkdir()
    paths["config"].parent.mkdir(parents=True)
    paths["config"].write_text(f'vault = "{paths["vault"]}"\n')

    result = invoke(make_deps(), paths, "--yes", "--dry-run")

    assert result.exit_code == 0, result.output
    assert f"Would leave {paths['config']} as it is." in result.output
    assert f"Would leave the vault {paths['vault']} as it is." in result.output


def test_terminal_prompter_confirms(paths: dict[str, Path]) -> None:
    deps = make_deps(prompter=TyperPrompter())

    result = invoke(deps, paths, "--dry-run", input="y\n")

    assert result.exit_code == 0, result.output
    assert "claudechestra-monitoring @ git+" in result.output
