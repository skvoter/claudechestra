# Plan 003 — `claudechestra-setup`

## Summary

A one-command installer, run with `uvx --from git+https://github.com/skvoter/claudechestra@main claudechestra-setup`. It:
- checks the Mac;
- installs core, the chosen modules and optionally monitoring into a uv project it owns (`~/.local/share/claudechestra/`, with a `uv.lock`);
- writes `config.toml` only if missing;
- stores the API key through `keyring` if missing;
- clones the vault if missing, and lays it out on a fresh clone;
- runs `claudechestra doctor`.

Every step is idempotent and reports done / already there / failed with a hint. launchd is out of scope (task 004, after a core change).

## Facts checked on 2026-12-10

- `uv lock` of an install home with these dependencies:
  - core `@v0.1.2` + monitoring `@v0.1.1`: **fails**. Monitoring 0.1.1 requires core `@v0.1.1`.
  - core `@v0.1.2` + monitoring `@develop` (which depends on core `@main`): resolves, but only because `main` is `v0.1.2` today. After core's next release, `@v0.1.2` and `@main` are different commits and conflict.
  - core `@main` + monitoring `@develop`: resolves.
- Modules depend on core `@main` (decided 2026-12-09 for monitoring, task 012; audio-mastering's task 001 does the same).
- `claudechestra-audio-mastering` has **no release**. Today the catalog therefore has no installable add-on modules; only core's built-in `notes` exists.
- Core's plist runs `__CORE__/.venv/bin/claudechestra`, so `<home>` can be `__CORE__` in task 004.
- The `uvx` line needs the package on this repo's `main`, so it works only after the next release of this repo (develop → main).

## Deviations from the task, for review

1. **Refs are `main`, not tags.** The task says "git URLs pinned to release tags". That breaks as soon as core releases again (fact 1): a module's `core @main` and the home's `core @vX` stop matching. Plan: every catalog entry uses `ref = "main"`, the latest release, like the 2026-12-09 decision for monitoring. `uv.lock` in the install home pins the exact commits.
   - A re-run keeps the lock; it never upgrades on its own.
   - `--upgrade` runs `uv lock --upgrade` first. That is a small addition; the task put upgrading out of scope. [Guess] Drop `--upgrade` if you prefer.
   - Catalog validation: `ref` is `main` or a `vX.Y.Z` tag. The tag form is kept for a module that must be held back.
2. **Monitoring needs a monitoring release first.** Monitoring `main` today is 0.1.1, which cannot share an environment with core 0.1.2 (fact 1). Options:
   - **(a) Release monitoring 0.1.2 first.** Its `develop` already tracks core `main`. Then one environment works. *Recommended*: it also fixes the day-folder listing that getting-started warns about.
   - (b) A second uv project for monitoring (`<home>/monitoring/`). It works now, but it is extra machinery only for today's version gap.

   The plan assumes (a). Until monitoring 0.1.2 is out, `--monitoring` fails at `uv lock` with uv's message plus a hint.
3. **No add-on modules in the catalog yet.** The catalog holds core and monitoring, and its `modules` list is empty until audio-mastering releases. Module selection is still built and tested, with a test catalog, as the task asks. With an empty list, setup skips the module question.
4. **`notes` is always enabled in a config that setup writes:** `enabled_modules = ["notes", <chosen module ids>…]`. Otherwise the first task from getting started has no skill. [Guess]

## Steps (each: test first, then code)

1. **Dependencies:** `uv add typer pydantic keyring tomli-w`. Add the pydantic mypy plugin (deferred from task 001) and `[project.scripts] claudechestra-setup = "claudechestra_setup.cli:app"`.
2. **`catalog.py` + `catalog.toml`.** Pydantic models:
   - `Entry(id, name, repo, ref, description, system_requirements=[])`;
   - `Catalog(core: Entry, monitoring: Entry, modules: list[Entry])`.

   `load_catalog(text: str | None = None) -> Catalog`; `None` reads the packaged file through `importlib.resources`. Each entry has `requirement() -> str` (`"<name> @ git+https://github.com/<repo>@<ref>"`).

   Tests: the packaged catalog loads. Rejected: duplicate module ids; an id not matching `^[a-z][a-z0-9_]*$`; a `repo` not under `skvoter/`; a ref that is neither `main` nor `vX.Y.Z`.
3. **`plan.py`, pure.**
   - `home_pyproject(catalog, module_ids, monitoring) -> str`: `[project] name = "claudechestra-home"`, `[tool.uv] package = false`, the requirements in catalog order, and a header comment saying setup manages the file.
   - `config_text(vault, enabled) -> str`, with `tomli_w`.
   - `enabled_modules(module_ids) -> list[str]`: `["notes", *ids]`.
   - `unknown_modules(catalog, ids)`.

   Tests:
   - The pyproject for core only, core + a fixture module, and + monitoring parses with `tomllib` and has exactly the expected requirements.
   - The config text round-trips through `tomllib` and has exactly `vault` and `enabled_modules`; a vault path with quotes, spaces or unicode survives.
   - An unknown module id is reported.
4. **`ports.py` (Protocols) and `tests/fakes.py`.**
   - `CommandRunner.run(argv, cwd=None) -> CommandOutcome(code, output)`.
   - `Keychain.has_api_key() -> bool` and `set_api_key(value) -> None`.
   - `Prompter.ask(question, default=None) -> str`, `secret(question) -> str`, `confirm(question, default) -> bool`.
   - Fakes: `FakeRunner` (records argv and cwd; scripted outcomes keyed by the argv prefix, default code 0), `FakeKeychain`, `ScriptedPrompter` (answers in order; fails the test when it runs out).
5. **`steps.py`.** Each step is a function returning `StepResult(name, status: "done"|"ok"|"warn"|"failed", detail, hint=None)`; `"ok"` means already there.
   - `preflight(which, system)`: macOS, plus `git` and `uv` on PATH. `which` and `system` are injected.
   - `install_home(home, text, runner, upgrade)`: write `pyproject.toml` if missing or changed; `uv lock --upgrade` if `upgrade`; `uv sync` with `cwd=home`. Missing system requirements of chosen modules are warnings.
   - `write_config(path, text)`: write only if missing, with the parent folder created; otherwise `ok`, plus the `enabled_modules` hint when ids are missing from it (read with `tomllib`).
   - `api_key(keychain, prompter)`.
   - `vault(path, url, runner, prompter)`:
     - existing folder → `ok`, no git command;
     - missing → `git clone`;
     - fresh clone without layout → `mkdir` + `.gitkeep`, then `git add Agent`, `git commit -m "setup: vault layout"`, `git push -u origin HEAD`.
   - `doctor(home, config, runner)`: runs `<home>/.venv/bin/claudechestra doctor --config <config>` and passes its output and exit code through.

   Tests:
   - Fake runner and `tmp_path` for `install_home`: the file is written, `uv sync` gets `cwd=home`; a second run with the same text does not rewrite the file (same mtime and bytes); `upgrade` adds `uv lock --upgrade` first; a `uv` failure gives `failed` with the output tail.
   - Config: written when missing; an existing file is byte-for-byte unchanged, with the hint naming the missing ids.
   - Key: present → no prompt. Missing → stored, and the key's value appears in no `StepResult` and in no `FakeRunner` argv. An empty answer → `failed`.
   - Preflight: missing `git`, missing `uv` and Linux each give `failed`, and the CLI writes nothing after it.
   - Vault, with **real git** (`SubprocessRunner`), a `tmp_path` bare remote, and the git identity set through `monkeypatch.setenv`:
     - an existing folder gets no write;
     - an empty bare remote → clone, layout commit, push; the remote's log has `setup: vault layout`;
     - a remote that already has the layout → clone, no commit.
   - Doctor: the exit code and output are passed through.
6. **`adapters.py`.**
   - `SubprocessRunner` (`subprocess.run`, list argv, no shell, captured stdout and stderr merged). Tested against real `git --version` and a failing command.
   - `KeyringKeychain` (`keyring.get_password` / `set_password` for service `claudechestra`, user `anthropic_api_key`). Not unit-tested: it is the true boundary (the real Keychain). The live run covers it, and it is excluded from coverage with a stated reason.
   - `TyperPrompter` (`typer.prompt`, `hide_input=True` for the secret, `typer.confirm`). Covered through the CLI tests' input.
7. **`cli.py`, a typer app.**
   - Options: `--module` (repeatable), `--monitoring/--no-monitoring`, `--vault` (default `~/Vault`), `--vault-url`, `--home`, `--config`, `--yes`, `--dry-run`, `--upgrade`.
   - Wiring: build the adapters, or take them from `app` context for tests, through a small `Deps` dataclass passed to `run_setup(options, deps) -> int`.
   - It prints each `StepResult` as `✓ / · / ! / ✗` and stops at the first `failed`. It ends with next steps: the first task, and launchd via core's deploy README with `__CORE__` = `<home>`.

   Tests (`CliRunner`, fakes injected through `Deps`):
   - `--dry-run` writes nothing and runs nothing, and prints the pyproject and the config it would write.
   - `--yes` with a missing vault and no `--vault-url` fails with a clear message.
   - An unknown `--module` fails before anything is written.
   - A full run with fakes runs the steps in order with the exit code from doctor; a second run reports every step `ok`.
   - The interactive module question appears only when the catalog has modules (test catalog).
8. **`test_readme_catalog.py`:** every catalog `repo` appears in `README.md`'s repo table.
9. **Integration test** (`@pytest.mark.integration`, needs network and `uv`): `install_home` with the real runner, in `tmp_path`, for core only. Then `<home>/.venv/bin/claudechestra --version` prints `claudechestra 0.1.`.
10. **Docs:**
    - README "Get started": the `uvx` line first, the manual path second.
    - `docs/getting-started.md`: a "Quick start with `claudechestra-setup`" section (what it does, its options, re-running it to add modules) before the manual steps, which stay as "What setup does, by hand".
    - Note in both that launchd is still manual (step 7).
11. **Live run** (acceptance):
    - `uvx --from git+https://github.com/skvoter/claudechestra@003-setup-tool claudechestra-setup`, with `--home`, `--config` and `--vault` in scratch and `--vault-url https://github.com/skvoter/claudechestra-vault-test.git`;
    - core only, plus monitoring if 0.1.2 is out;
    - `doctor` with no `✗`; then a second run reports everything `ok`.

## Files touched

```
pyproject.toml, uv.lock                                     # deps, script, mypy plugin
src/claudechestra_setup/{catalog.toml,catalog.py,plan.py,ports.py,adapters.py,steps.py,cli.py}
tests/{fakes.py,test_catalog.py,test_plan.py,test_steps.py,test_vault_step.py,test_adapters.py,test_cli.py,test_readme_catalog.py}
tests/integration/test_install_home.py
README.md, docs/getting-started.md
```

## Spec updates

`claudechestra-develop`, branch `claudechestra-003-setup-tool`:
- `specs/decisions.md`: the install home (`~/.local/share/claudechestra/`, a uv project owned by setup); catalog refs `main` with `uv.lock` pinning; adding a module = re-running setup.
- `specs/module-contract.md` "Install": mention setup as the user path next to `module add`, and the conflict (open question 3).

## Risks and [Guess]es

- [Guess] Install home path `~/.local/share/claudechestra/` (from the task).
- [Guess] Catalog refs `main` + lock, and the `--upgrade` flag (deviation 1).
- [Guess] `notes` always enabled in a new config (deviation 4).
- [Guess] The vault layout is three folders with `.gitkeep`, copied from core (task open question 2).
- [Guess] Only first-party repos (`skvoter/`) in the catalog.
- `keyring` from the `uvx` Python stores the item; core's Python reads it. macOS may ask once to allow access. getting-started already says "Always Allow".
- `git clone` of a private repo needs the user's git credentials (gh or osxkeychain). Git prompts on the terminal, and setup does not handle credentials.
- `KeyringKeychain` is not unit-tested (Keychain boundary).

## Open questions for the reviewer

1. Monitoring: release monitoring 0.1.2 first and keep one environment (recommended), or give monitoring its own uv project now?
2. Keep `--upgrade` in this task, or leave upgrading for later?
3. Task open question 3 (`module add` vs. the install home) stays open: setup's next run removes a module added with `module add`. Getting-started will say "add modules by re-running setup".

## Review outcome (2026-12-10/11)

- Approved.
- Monitoring: option (a). Monitoring 0.1.2 was released on 2026-12-11 (monitoring task 013, tag `v0.1.2`). `uv lock` of core `@main` + monitoring `@main` resolves. One environment.
- `--upgrade` stays.
- Open question 3 (`module add` vs. the install home) stays open. The docs say to add modules by re-running setup.
