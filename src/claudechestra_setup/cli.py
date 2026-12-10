"""``claudechestra-setup``: install Claudechestra on this Mac, step by step."""

import platform
import shutil
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Annotated

import typer

from claudechestra_setup.adapters import KeyringKeychain, SubprocessRunner, TyperPrompter
from claudechestra_setup.catalog import Catalog, Entry, load_catalog
from claudechestra_setup.plan import (
    config_text,
    enabled_modules,
    home_pyproject,
    unknown_modules,
    vault_from_config,
)
from claudechestra_setup.ports import CommandRunner, Keychain, Prompter
from claudechestra_setup.steps import (
    StepResult,
    Which,
    api_key,
    doctor,
    install_home,
    preflight,
    system_tools,
    vault,
    write_config,
)

DEFAULT_HOME = Path("~/.local/share/claudechestra")
DEFAULT_CONFIG = Path("~/.config/claudechestra/config.toml")
DEFAULT_VAULT = "~/Vault"

_SYMBOL = {"done": "✓", "ok": "·", "warn": "!", "failed": "✗"}


@dataclass(frozen=True)
class Deps:
    """Everything setup touches outside its own logic; tests pass fakes."""

    runner: CommandRunner
    keychain: Keychain
    prompter: Prompter
    which: Which
    system: str
    catalog: Catalog


def default_deps() -> Deps:  # pragma: no cover - wiring of the real adapters
    return Deps(
        runner=SubprocessRunner(),
        keychain=KeyringKeychain(),
        prompter=TyperPrompter(),
        which=shutil.which,
        system=platform.system(),
        catalog=load_catalog(),
    )


@dataclass(frozen=True)
class Options:
    modules: list[str]
    monitoring: bool | None
    vault: str | None
    vault_url: str | None
    home: Path
    config: Path
    yes: bool
    dry_run: bool
    upgrade: bool


def _show(result: StepResult) -> None:
    if result.output:
        typer.echo(result.output.rstrip())
    typer.echo(f"{_SYMBOL[result.status]} {result.name}: {result.detail}")
    if result.hint:
        typer.echo(f"    hint: {result.hint}")


def _choose_modules(opts: Options, deps: Deps) -> list[str]:
    if opts.modules or opts.yes:
        return list(opts.modules)
    chosen = []
    for entry in deps.catalog.modules:
        needs = (
            f"; needs {', '.join(entry.system_requirements)}" if entry.system_requirements else ""
        )
        question = f"Install module {entry.id} ({entry.description}{needs})?"
        if deps.prompter.confirm(question, default=False):
            chosen.append(entry.id)
    return chosen


def _choose_monitoring(opts: Options, deps: Deps) -> bool:
    if opts.monitoring is not None:
        return opts.monitoring
    if opts.yes:
        return False
    return deps.prompter.confirm(
        "Also install monitoring (a dashboard on http://127.0.0.1:8765/)?", default=False
    )


def _vault_setting(opts: Options, deps: Deps, config: Path) -> str:
    if config.is_file():
        existing = vault_from_config(config.read_text(encoding="utf-8"))
        if existing is not None:
            return existing
    if opts.vault is not None:
        return opts.vault
    if opts.yes:
        return DEFAULT_VAULT
    return deps.prompter.ask("Folder for your vault clone", default=DEFAULT_VAULT)


def _dry_run(home: Path, config: Path, pyproject: str, config_new: str, vault_path: Path,
             opts: Options) -> int:  # fmt: skip
    typer.echo(f"Would write {home / 'pyproject.toml'} and run `uv sync` there:\n")
    typer.echo(pyproject)
    if config.exists():
        typer.echo(f"Would leave {config} as it is.")
    else:
        typer.echo(f"Would write {config}:\n\n{config_new}")
    if vault_path.exists():
        typer.echo(f"Would leave the vault {vault_path} as it is.")
    else:
        url = opts.vault_url or "<the URL you give>"
        typer.echo(f"Would run: git clone {url} {vault_path}")
    typer.echo("Would store the API key in the Keychain if it is missing, then run doctor.")
    return 0


GUIDE = "https://github.com/skvoter/claudechestra/blob/main/docs/getting-started.md"


def _next_steps(home: Path, config: Path) -> None:
    claudechestra = home / ".venv" / "bin" / "claudechestra"
    typer.echo(
        "\nNext:\n"
        "  1. Write a first task (getting started, step 6) and run one cycle with\n"
        f"     {claudechestra} run --once --config {config}\n"
        "  2. Start the daemon at login with launchd, with __CORE__ = "
        f"{home}:\n"
        f"     {GUIDE}#quick-start-with-claudechestra-setup\n"
        "  3. Add a module later: run setup again with --module <id>."
    )


def run_setup(opts: Options, deps: Deps) -> int:
    """Run every step in order, stopping at the first failure. Returns the exit code."""
    unknown = unknown_modules(deps.catalog, opts.modules)
    if unknown:
        known = ", ".join(m.id for m in deps.catalog.modules) or "none yet"
        typer.echo(f"Unknown module(s): {', '.join(unknown)}. Available: {known}.")
        return 2
    home, config = opts.home.expanduser(), opts.config.expanduser()

    result = preflight(deps.which, deps.system)
    _show(result)
    if result.status == "failed":
        return 1

    module_ids = _choose_modules(opts, deps)
    monitoring = _choose_monitoring(opts, deps)
    vault_setting = _vault_setting(opts, deps, config)
    vault_path = Path(vault_setting).expanduser()
    entries: list[Entry] = [deps.catalog.module(i) for i in module_ids]
    pyproject = home_pyproject(deps.catalog, module_ids, monitoring=monitoring)
    wanted = enabled_modules(module_ids)
    config_new = config_text(Path(vault_setting), wanted)

    if opts.dry_run:
        return _dry_run(home, config, pyproject, config_new, vault_path, opts)

    interactive = not opts.yes
    typer.echo(f"Installing into {home} (the first time takes a minute)…")
    steps: list[Callable[[], StepResult]] = [
        lambda: install_home(home, pyproject, deps.runner, upgrade=opts.upgrade),
        lambda: system_tools(entries, deps.which),
        lambda: write_config(config, config_new, wanted),
        lambda: api_key(deps.keychain, deps.prompter, interactive=interactive),
        lambda: vault(vault_path, opts.vault_url, deps.runner, deps.prompter, interactive),
        lambda: doctor(home, config, deps.runner),
    ]
    for step in steps:
        result = step()
        _show(result)
        if result.status == "failed":
            return 1
    _next_steps(home, config)
    return 0


def make_app(deps_factory: Callable[[], Deps]) -> typer.Typer:
    """The typer app; ``deps_factory`` builds the adapters (tests pass fakes)."""
    app = typer.Typer(add_completion=False)

    @app.command()
    def main(
        module: Annotated[
            list[str] | None, typer.Option(help="Module id to install (repeatable).")
        ] = None,
        monitoring: Annotated[
            bool | None, typer.Option("--monitoring/--no-monitoring", help="Install monitoring.")
        ] = None,
        vault_dir: Annotated[
            str | None,
            typer.Option("--vault", help=f"Vault folder (default {DEFAULT_VAULT})."),
        ] = None,
        vault_url: Annotated[
            str | None, typer.Option(help="Git URL of your private vault repo, to clone it.")
        ] = None,
        home: Annotated[Path, typer.Option(help="Install home.")] = DEFAULT_HOME,
        config: Annotated[Path, typer.Option(help="Core config file.")] = DEFAULT_CONFIG,
        yes: Annotated[bool, typer.Option("--yes", help="Ask nothing; use defaults.")] = False,
        dry_run: Annotated[
            bool, typer.Option("--dry-run", help="Show what would happen; change nothing.")
        ] = False,
        upgrade: Annotated[
            bool, typer.Option("--upgrade", help="Move everything to the latest releases.")
        ] = False,
    ) -> None:
        """Install Claudechestra on this Mac: core, modules, config, API key and vault."""
        opts = Options(
            modules=module or [],
            monitoring=monitoring,
            vault=vault_dir,
            vault_url=vault_url,
            home=home,
            config=config,
            yes=yes,
            dry_run=dry_run,
            upgrade=upgrade,
        )
        raise typer.Exit(run_setup(opts, deps_factory()))

    return app


app = make_app(default_deps)
