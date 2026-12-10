"""The setup steps. Each returns a ``StepResult`` and is safe to run again."""

from collections.abc import Callable, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

from claudechestra_setup.catalog import Entry
from claudechestra_setup.plan import missing_enabled
from claudechestra_setup.ports import CommandOutcome, CommandRunner, Keychain, Prompter

Status = Literal["done", "ok", "warn", "failed"]
"""``done``: changed something; ``ok``: already in place; ``warn``; ``failed``: stop."""

Which = Callable[[str], str | None]
"""Finds a program on PATH, like ``shutil.which``."""

LAYOUT = ("Agent/Inbox", "Agent/Tasks", "Agent/Logs")
"""Folders core's ``doctor`` requires in the vault. [Guess] Copied from core until it can
lay out a vault itself."""

_TAIL_LINES = 15


@dataclass(frozen=True)
class StepResult:
    name: str
    status: Status
    detail: str
    hint: str | None = None
    output: str = ""


def _tail(outcome: CommandOutcome) -> str:
    return "\n".join(outcome.output.strip().splitlines()[-_TAIL_LINES:])


def preflight(which: Which, system: str) -> StepResult:
    """A Mac with ``git`` and ``uv`` on PATH."""
    name = "preflight"
    if system != "Darwin":
        return StepResult(
            name,
            "failed",
            f"Claudechestra runs on macOS, not {system}.",
            hint="Run setup on the Mac that will run your tasks.",
        )
    if which("git") is None:
        return StepResult(
            name, "failed", "git is not on PATH.", hint="Run `git --version` to install it."
        )
    if which("uv") is None:
        return StepResult(
            name,
            "failed",
            "uv is not on PATH.",
            hint="Install it: https://docs.astral.sh/uv/getting-started/installation/",
        )
    return StepResult(name, "ok", "macOS, git and uv found.")


def install_home(home: Path, pyproject: str, runner: CommandRunner, *, upgrade: bool) -> StepResult:
    """Write the install home's ``pyproject.toml`` if it changed, then ``uv sync`` there."""
    name = "install"
    path = home / "pyproject.toml"
    changed = not path.is_file() or path.read_text(encoding="utf-8") != pyproject
    if changed:
        home.mkdir(parents=True, exist_ok=True)
        path.write_text(pyproject, encoding="utf-8")
    commands = [["uv", "lock", "--upgrade"]] if upgrade else []
    commands.append(["uv", "sync"])
    for argv in commands:
        outcome = runner.run(argv, cwd=home)
        if outcome.code != 0:
            return StepResult(
                name,
                "failed",
                f"`{' '.join(argv)}` failed in {home}:\n{_tail(outcome)}",
                hint="Fix the error above and run setup again.",
            )
    if changed or upgrade:
        return StepResult(name, "done", f"Installed into {home}.")
    return StepResult(name, "ok", f"{home} is up to date.")


def system_tools(entries: Sequence[Entry], which: Which) -> StepResult:
    """Warn about system tools the chosen modules need but PATH lacks."""
    name = "system tools"
    missing = sorted({t for e in entries for t in e.system_requirements if which(t) is None})
    if missing:
        return StepResult(
            name,
            "warn",
            f"Missing: {', '.join(missing)}. Modules that need them load disabled.",
            hint=f"Install with Homebrew: brew install {' '.join(missing)}",
        )
    return StepResult(name, "ok", "Every system tool the chosen modules need is on PATH.")


def write_config(path: Path, text: str, wanted: Sequence[str]) -> StepResult:
    """Write ``config.toml`` only if it does not exist; never edit an existing one."""
    name = "config"
    if path.exists():
        missing = missing_enabled(path.read_text(encoding="utf-8"), wanted)
        hint = None
        if missing:
            quoted = ", ".join(f'"{i}"' for i in wanted)
            hint = (
                f"Not enabled yet: {', '.join(missing)}. "
                f"Set in {path}: enabled_modules = [{quoted}]"
            )
        return StepResult(name, "ok", f"{path} exists; not changed.", hint=hint)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return StepResult(name, "done", f"Wrote {path}.")


def api_key(keychain: Keychain, prompter: Prompter, *, interactive: bool) -> StepResult:
    """Make sure the Anthropic API key is in the Keychain; the value is never shown."""
    name = "API key"
    if keychain.has_api_key():
        return StepResult(name, "ok", "Found in the Keychain.")
    hint = (
        "Store it with: uv run --with keyring keyring set claudechestra anthropic_api_key "
        "(create one at https://console.anthropic.com/settings/keys)"
    )
    if not interactive:
        return StepResult(name, "failed", "No API key in the Keychain.", hint=hint)
    value = prompter.secret("Anthropic API key (input hidden)").strip()
    if not value:
        return StepResult(name, "failed", "No key entered.", hint=hint)
    keychain.set_api_key(value)
    return StepResult(name, "done", "Stored in the Keychain (service `claudechestra`).")


def vault(
    path: Path, url: str | None, runner: CommandRunner, prompter: Prompter, interactive: bool
) -> StepResult:
    """Clone the vault if it is missing; lay out a fresh clone. An existing folder is never
    written to."""
    name = "vault"
    if path.exists():
        return StepResult(name, "ok", f"{path} exists; not changed.")
    if url is None:
        if not interactive:
            return StepResult(
                name,
                "failed",
                f"{path} does not exist.",
                hint="Pass --vault-url with the git URL of your private vault repo.",
            )
        url = prompter.ask("Git URL of your private vault repo").strip()
    clone = runner.run(["git", "clone", url, str(path)])
    if clone.code != 0:
        return StepResult(
            name,
            "failed",
            f"git clone failed:\n{_tail(clone)}",
            hint="Check the URL and that git can reach the repo (e.g. `gh auth login`).",
        )
    missing = [folder for folder in LAYOUT if not (path / folder).is_dir()]
    if not missing:
        return StepResult(name, "done", f"Cloned into {path}.")
    for folder in missing:
        (path / folder).mkdir(parents=True)
        (path / folder / ".gitkeep").touch()
    for argv in (
        ["git", "add", "Agent"],
        ["git", "commit", "-m", "setup: vault layout"],
        ["git", "push", "-u", "origin", "HEAD"],
    ):
        outcome = runner.run(argv, cwd=path)
        if outcome.code != 0:
            return StepResult(
                name,
                "failed",
                f"Cloned into {path}, but `{' '.join(argv)}` failed:\n{_tail(outcome)}",
                hint=f"Finish by hand in {path}: git add Agent && git commit && git push",
            )
    return StepResult(name, "done", f"Cloned into {path} and added {', '.join(missing)}.")


def doctor(home: Path, config: Path, runner: CommandRunner) -> StepResult:
    """Run core's ``doctor`` from the install home; its exit code decides the status."""
    claudechestra = home / ".venv" / "bin" / "claudechestra"
    outcome = runner.run([str(claudechestra), "doctor", "--config", str(config)])
    if outcome.code == 0:
        return StepResult("doctor", "ok", "No failures.", output=outcome.output)
    return StepResult(
        "doctor",
        "failed",
        "doctor found problems.",
        hint="Fix the ✗ lines above, then run setup or `claudechestra doctor` again.",
        output=outcome.output,
    )
