"""The vault step against real git: a temp bare repo stands in for the GitHub remote."""

import subprocess
from pathlib import Path

import pytest

from claudechestra_setup.adapters import SubprocessRunner
from claudechestra_setup.ports import CommandOutcome
from claudechestra_setup.steps import LAYOUT, vault
from tests.fakes import FakeRunner, ScriptedPrompter


def git(*args: str, cwd: Path | None = None) -> str:
    done = subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True)
    return done.stdout


@pytest.fixture(autouse=True)
def git_identity(monkeypatch: pytest.MonkeyPatch) -> None:
    for var in ("GIT_AUTHOR_NAME", "GIT_COMMITTER_NAME"):
        monkeypatch.setenv(var, "Setup Test")
    for var in ("GIT_AUTHOR_EMAIL", "GIT_COMMITTER_EMAIL"):
        monkeypatch.setenv(var, "setup@example.invalid")


@pytest.fixture
def empty_remote(tmp_path: Path) -> Path:
    remote = tmp_path / "remote.git"
    git("init", "--bare", "--initial-branch=main", str(remote))
    return remote


def test_existing_vault_is_left_alone(tmp_path: Path) -> None:
    path = tmp_path / "Vault"
    path.mkdir()
    runner = FakeRunner()

    result = vault(path, None, runner, ScriptedPrompter(), interactive=True)

    assert result.status == "ok"
    assert runner.calls == []


def test_missing_vault_without_url_and_questions_fails(tmp_path: Path) -> None:
    result = vault(tmp_path / "Vault", None, FakeRunner(), ScriptedPrompter(), interactive=False)

    assert result.status == "failed"
    assert result.hint is not None
    assert "--vault-url" in result.hint


def test_empty_remote_is_cloned_and_laid_out(tmp_path: Path, empty_remote: Path) -> None:
    path = tmp_path / "Vault"

    result = vault(
        path, str(empty_remote), SubprocessRunner(), ScriptedPrompter(), interactive=True
    )

    assert result.status == "done", result.detail
    for folder in LAYOUT:
        assert (path / folder / ".gitkeep").is_file()
    assert "setup: vault layout" in git("log", "--format=%s", "main", cwd=empty_remote)
    assert git("status", "--short", cwd=path) == ""


def test_url_is_asked_when_not_given(tmp_path: Path, empty_remote: Path) -> None:
    prompter = ScriptedPrompter([str(empty_remote)])

    result = vault(tmp_path / "Vault", None, SubprocessRunner(), prompter, interactive=True)

    assert result.status == "done", result.detail
    assert len(prompter.asked) == 1


def test_remote_with_layout_is_cloned_without_a_commit(tmp_path: Path, empty_remote: Path) -> None:
    vault(tmp_path / "First", str(empty_remote), SubprocessRunner(), ScriptedPrompter(), True)
    commits = git("rev-list", "--count", "main", cwd=empty_remote)

    result = vault(
        tmp_path / "Second", str(empty_remote), SubprocessRunner(), ScriptedPrompter(), True
    )

    assert result.status == "done"
    assert git("rev-list", "--count", "main", cwd=empty_remote) == commits


def test_failed_clone_is_reported(tmp_path: Path) -> None:
    missing = tmp_path / "no-such-remote.git"

    result = vault(tmp_path / "Vault", str(missing), SubprocessRunner(), ScriptedPrompter(), True)

    assert result.status == "failed"
    assert not (tmp_path / "Vault").exists()


def test_failed_layout_commit_is_reported_with_a_hint(tmp_path: Path) -> None:
    runner = FakeRunner({("git", "commit"): CommandOutcome(1, "Author identity unknown")})

    result = vault(tmp_path / "Vault", "https://x/v.git", runner, ScriptedPrompter(), True)

    assert result.status == "failed"
    assert "Author identity unknown" in result.detail
    assert ("git", "push", "-u", "origin", "HEAD") not in runner.argvs()
    assert result.hint is not None
