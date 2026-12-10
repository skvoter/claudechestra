# Plan 001 — Project initialization for `claudechestra`

## Summary

Add the standard tooling to the entry repo so task 003's setup tool has a home:
- uv, hatchling, ruff, strict mypy, pytest;
- the common Makefile targets;
- CI running `make check`;
- an empty `claudechestra_setup` package with `__version__`.

No runtime dependencies, and no dependency on core. Also a specs PR in `claudechestra-develop` recording the entry repo decisions, and the repo added to the workspace `CLAUDE.md`.

## Deviations from the task, for review

1. **Copy source.** The task says to copy audio-mastering's task 001. That task is not implemented: audio-mastering's `develop` has no `pyproject.toml`, `Makefile` or CI. So I copy **monitoring's** files, which audio's task 001 itself copies.
2. **CI runner.** The task says "macOS runner", but monitoring's CI uses `ubuntu-latest`. That task text was wrong; audio's task 001 has the same error. Nothing in this task is macOS-specific. Task 003 keeps macOS access (Keychain, `platform`) behind ports with fakes, so its unit tests also run anywhere. **Plan: `ubuntu-latest`, identical to monitoring.** [Guess] Switch to `macos-latest` if you want CI to match the target platform.
3. **No pydantic mypy plugin yet.** Monitoring enables `plugins = ["pydantic.mypy"]`, but mypy fails to load a plugin whose package is not installed. pydantic arrives in task 003, which adds the plugin with it.

## Steps

1. **Version test first.** Write `tests/__init__.py` and `tests/test_version.py`: `claudechestra_setup.__version__` equals `importlib.metadata.version("claudechestra-setup")` and is non-empty. Add `pyproject.toml`, `.python-version` and the `Makefile`, without the package. Run `make install && make test`; expect `ModuleNotFoundError: claudechestra_setup`.
2. **Package.** Add `src/claudechestra_setup/__init__.py` (a docstring, and `__version__` from package metadata) and `py.typed`. `make test` passes.
3. **CI.** Add `.github/workflows/ci.yml`, a copy of monitoring's.
4. **Check.** `make check`, coverage, `make clean` (verify `.venv` and `.development/` survive), `make help`.
5. **Specs PR** in `claudechestra-develop`: branch `claudechestra-001-project-init` from `main`, PR into `main`.
6. **Workspace `CLAUDE.md`.** List `claudechestra/` in the repos. It is not in any repo, so it is a direct edit.
7. **PR** into `develop`.

## Files touched

New, in `claudechestra/`:
```
.python-version              # 3.12
pyproject.toml
uv.lock
Makefile
.github/workflows/ci.yml
src/claudechestra_setup/__init__.py
src/claudechestra_setup/py.typed
tests/__init__.py
tests/test_version.py
```

- `pyproject.toml`:
  - `name = "claudechestra-setup"`, `version = "0.1.0.dev0"`;
  - description "Set up Claudechestra on a Mac: core, modules, config and vault.";
  - `readme = "README.md"`, `requires-python = ">=3.12"`, `license = "MIT"`, `license-files = ["LICENSE"]`, `dependencies = []`;
  - hatchling, wheel `packages = ["src/claudechestra_setup"]`, sdist excludes `.development`;
  - ruff (py312, line length 100, same rule set as monitoring), mypy (`strict`, `files = ["src", "tests"]`);
  - pytest (`-ra --strict-markers -m 'not integration'`, the `integration` marker);
  - dev group `mypy`, `pytest`, `pytest-cov`, `ruff`.
  - No `[project.scripts]` yet: the CLI and its entry point come in task 003. An entry point to a missing module would break `uv sync`.
- `Makefile`: monitoring's common targets: `help` (the default), `install`, `test`, `test-integration`, `lint`, `format`, `typecheck`, `check`, `clean`. Without `run` and `upgrade-core` (no core dependency).

Changed elsewhere:
- `../claudechestra-develop/specs/README.md`, repo map: a `claudechestra` row (public; the entry repo: README, user docs, `claudechestra-setup`; 001 in progress). Also a line in the intro that the public overview lives there.
- `../claudechestra-develop/specs/architecture.md`, "Where things live": a row "User-facing overview, getting started, setup tool | public repo `claudechestra`". Plus a note that the specs stay in the private `claudechestra-develop`.
- `../claudechestra-develop/specs/decisions.md`, "Decided 2026-12-10":
  - the entry repo is `skvoter/claudechestra`, public, MIT;
  - it holds docs plus the bootstrap tool `claudechestra-setup`;
  - its docs are a user-facing overview written fresh, and the specs stay private;
  - its readers are users and module authors.
- `../CLAUDE.md` (workspace): a bullet for `claudechestra/`.

## Tests first

- `tests/test_version.py`: the version matches the package metadata and is non-empty. No fakes needed. It fails first with `ModuleNotFoundError`.

## Risks and [Guess]es

- [Guess] CI on `ubuntu-latest` (deviation 2).
- `uv.lock` will lock only the dev tools. No risk.
- Repo name `claudechestra` vs. package `claudechestra-setup`: decided in the task.

## Open questions for the reviewer

1. CI runner: `ubuntu-latest` (same as monitoring) or `macos-latest`?
2. Fix the same "macOS runner" error in audio-mastering's task 001, before someone implements it? It is a one-line edit on that repo's `develop`, outside this task.
