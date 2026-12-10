from pathlib import Path

from claudechestra_setup.adapters import SubprocessRunner


def test_runner_returns_exit_code_and_merged_output(tmp_path: Path) -> None:
    ok = SubprocessRunner().run(["git", "--version"])
    failed = SubprocessRunner().run(["git", "rev-parse", "--git-dir"], cwd=tmp_path)

    assert ok.code == 0
    assert ok.output.startswith("git version")
    assert failed.code != 0
    assert "not a git repository" in failed.output


def test_runner_reports_a_missing_program() -> None:
    outcome = SubprocessRunner().run(["claudechestra-no-such-program"])

    assert outcome.code == 127
    assert "not found" in outcome.output
