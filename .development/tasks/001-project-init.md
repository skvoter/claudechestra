# 001 — Project initialization for `claudechestra` (the entry repo)

## Context

`skvoter/claudechestra` is the public entry point for Claudechestra users and module authors (owner decision, 2026-12-10). It carries:
- the README: what Claudechestra is, how it works, and links to every repo;
- user-facing docs (task 002);
- `claudechestra-setup`, a bootstrap tool that installs core, the chosen modules and the config on a Mac (task 003).

Why a separate repo: the specs live in the private `claudechestra-develop`, and core's README says "the design specs are not in this repository". Nothing public explains the whole system or how the repos fit together. The specs stay private. The entry repo gets a user-facing overview written fresh (task 002), not a copy of the specs.

Specs (`../claudechestra-develop/specs/`): `README.md` (repo map), `architecture.md`, `module-contract.md`, `roadmap.md`.

The repo was created on 2026-12-10 with only `README.md` (a stub), `LICENSE` (MIT), `.gitignore` and `.development/`. Branches: `main` (releases) and `develop` (working base). Follow `../claudechestra-develop/CLAUDE.md` for everything: venv, Makefile interface, tests first, no mocks, the change pipeline.

Task 003 adds code (the setup tool), so the repo needs the standard tooling. This task is tooling only, like audio-mastering's task 001 (`../claudechestra-audio-mastering/.development/tasks/001-project-init.md`) and monitoring's task 001. Copy their choices so every repo is driven the same way.

## Reasoning

- Same tooling as the other repos: uv, hatchling, ruff, strict mypy, pytest, the common Makefile targets, and CI calling `make check`.
- **No dependency on core.** `claudechestra-setup` runs before core is installed (through `uvx`), and it drives core only through its CLI in a subprocess (`claudechestra doctor`). Importing core would pull the Anthropic SDK and the rest into a one-shot tool, and would tie the setup tool's release cycle to core's Python API. Its runtime dependencies come in task 003.
- Package `claudechestra_setup`, distribution `claudechestra-setup`, console script `claudechestra-setup` (the script itself comes in task 003). The repo is named `claudechestra` and the package `claudechestra-setup`, because core already owns the import name `claudechestra`.

## Implementation

### Files

```
.python-version              # 3.12
pyproject.toml
uv.lock
Makefile
.github/workflows/ci.yml
src/claudechestra_setup/
  __init__.py                # __version__ from package metadata
  py.typed
tests/
  __init__.py
  test_version.py
```

- `pyproject.toml`: `name = "claudechestra-setup"`, `version = "0.1.0.dev0"`, `requires-python = ">=3.12"`, `license = "MIT"`, `license-files = ["LICENSE"]`. No runtime dependencies yet. Dev group: `pytest`, `pytest-cov`, `ruff`, `mypy`. Ruff, mypy (`strict`) and pytest settings the same as audio-mastering's, including the `integration` marker, which is deselected by default.
- `Makefile`: the common targets (`help` as the default, `install`, `test`, `test-integration`, `lint`, `format`, `typecheck`, `check`, `clean`).
- CI: the same as audio-mastering's `.github/workflows/ci.yml` (macOS runner, setup-uv, `make install`, `make check`) on pushes and PRs to `develop` and `main`, without the `ffmpeg` step.

### Specs PR in `claudechestra-develop`

Branch `claudechestra-001-project-init`, PR into `main`, as the other repos do:
- `specs/README.md`, repo map: add `claudechestra` (public, the entry repo: README, user docs, `claudechestra-setup`).
- `specs/architecture.md`, "Where things live": the user-facing overview and getting started live in the public `claudechestra` repo. The specs stay in the private `claudechestra-develop`.
- `specs/decisions.md`, "Decided 2026-12-10": entry repo `skvoter/claudechestra`, public, MIT; it holds docs and a bootstrap tool; it has a user-facing overview and the specs stay private; it is written for users and module authors.
- The workspace `CLAUDE.md` (`../CLAUDE.md`) lists the repos: add `claudechestra/`. That file is outside every repo, so edit it directly.

### Tests to write first

- `__version__` matches the installed package metadata.

## Acceptance criteria

- `make install && make check` pass from a fresh clone. CI is green on the PR.
- `make clean` leaves `.venv` and `.development/` alone.
- A PR into `develop`, and the specs PR into `claudechestra-develop`'s `main`.

## Out of scope

- The README content and the docs (task 002).
- The setup tool (task 003).

## Open questions

None.
