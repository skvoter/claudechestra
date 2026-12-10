# 003 — `claudechestra-setup`: one-command install on a Mac

## Context

The owner chose (2026-12-10) a bootstrap tool in the entry repo, so that a new user does not have to follow ten manual steps across three repos. Today, installing means:
- clone core;
- `make install`;
- write `config.toml` by hand;
- store the key with `security` or `keyring`;
- clone the vault;
- run `doctor`;
- then repeat clone + install per module and for monitoring (`docs/getting-started.md`, task 002).

How the pieces work today, relevant here:
- Core runs from a **checkout** (`uv run claudechestra ...`). The launchd plist template `deploy/com.claudechestra.core.plist` (with `__HOME__` and `__CORE__` placeholders) sits at core's repo root, so it is **not in the wheel**.
- `claudechestra module add` (core task 039, on core `develop`, unreleased) installs with `uv pip install` into core's environment. The next `uv sync` removes it, and that task left this as an open question.
- Config: `~/.config/claudechestra/config.toml`; only `vault` is required; modules are enabled through `enabled_modules`. The Keychain service is `claudechestra`, account `anthropic_api_key`.
- `claudechestra doctor` checks everything else, read-only, and has `--json`.

Specs: `../claudechestra-develop/specs/core.md` (CLI, config), `module-contract.md` ("Lifecycle in the core"), `safety.md` (secrets, trust), `task-lifecycle.md` (vault layout).

## Reasoning

**How users run it.** `uvx --from git+https://github.com/skvoter/claudechestra@main claudechestra-setup`. The only requirement beforehand is `uv` (plus `git`, which macOS offers to install). `main` holds releases only, so users get the latest release. Rejected: a `curl | sh` script. It is untyped and untested, and a shell installer piped from the web is the wrong habit to teach for a tool that stores an API key.

**Where Claudechestra gets installed.** Options:
- **A. A core checkout, as today.** `module add` and `uv sync` fight over the environment, and users end up with a dev clone they never asked for. Rejected.
- **B. `uv tool install claudechestra-core --with <modules>`.** Simple, but there is no lock file, and the module list lives only in uv's receipt. Monitoring needs a second tool environment.
- **C. An install home owned by setup: `~/.local/share/claudechestra/`.** It holds a `pyproject.toml` (`[tool.uv] package = false`) whose dependencies are core, the chosen modules and optionally monitoring as git URLs at release tags, plus a `uv.lock`, and setup runs `uv sync` there. **Chosen** [Guess on the path].
  - It is reproducible and readable.
  - Re-running setup with another module list rewrites the dependencies and syncs, so adding a module is "run setup again".
  - `<home>/.venv/bin/claudechestra` is a stable path for launchd later.

**Which modules can be chosen.** A packaged `catalog.toml` lists the official modules. Each entry has:
- `id` (the module id from its manifest, e.g. `audio_mastering` for the repo `claudechestra-audio-mastering`; ids match `^[a-z][a-z0-9_]*$`), `name`, `repo`, `ref` (release tag), `description`;
- `system_requirements` (e.g. `ffmpeg`), shown as a hint.

Core and monitoring are entries with their own kind. The catalog is the one source for "what exists and at which version". A test checks that every catalog entry is in the README's repo table.

**Config.** Setup writes `config.toml` **only if it does not exist**: `vault` and `enabled_modules`, nothing else. If one exists, setup never edits it. It prints the `enabled_modules` line to add for newly installed modules. Validation stays in core: setup runs `claudechestra doctor` at the end instead of re-implementing checks.

**API key.** If `keyring` has no `claudechestra`/`anthropic_api_key`, setup prompts with `getpass` and stores it through `keyring`, the same backend core reads. The key never goes on a command line (`security ... -w <key>` would show it in `ps`), is never printed, and is never written to a file.

**Vault.** If the configured vault folder is missing, setup asks for the private repo's git URL and clones it. On a fresh clone that lacks `Agent/Inbox`, `Agent/Tasks` or `Agent/Logs`, setup creates them with `.gitkeep`, commits `setup: vault layout` and pushes. The daemon cannot be running yet, so no conflict is possible. An existing vault is never written to. [Guess] This copies three folder names from core. If core grows `claudechestra vault init`, call that instead (open question 2).

**Every step is idempotent and reports what it did:** done, already there, or failed with a hint. Running setup twice changes nothing the second time.

## Implementation

### Files

```
src/claudechestra_setup/
  catalog.toml          # official repos with release refs
  catalog.py            # load + validate the catalog (pydantic), pure
  plan.py               # pure: install-home pyproject text, config text, step plan
  ports.py              # Protocols: CommandRunner, Keychain, Prompter
  adapters.py           # real subprocess runner, keyring Keychain, terminal Prompter
  steps.py              # the steps, each a function taking its ports
  cli.py                # typer app, wiring
tests/
  fakes.py              # FakeRunner (records argv, scripted results), FakeKeychain, ScriptedPrompter
  test_catalog.py
  test_plan.py
  test_steps.py
  test_cli.py
  test_readme_catalog.py
  integration/test_install_home.py   # marked integration
```

- Runtime deps: `typer` (as core), `pydantic`, `keyring`, `tomli-w` (writing TOML; reading uses stdlib `tomllib`).
- `[project.scripts] claudechestra-setup = "claudechestra_setup.cli:app"`.

### CLI

`claudechestra-setup [OPTIONS]`, interactive by default:
- `--module ID` (repeatable, module ids such as `audio_mastering`): modules to install. Without it, ask, listing the catalog with descriptions and system requirements.
- `--monitoring / --no-monitoring`.
- `--vault PATH` (default `~/Vault`) and `--vault-url URL`.
- `--home PATH` (default `~/.local/share/claudechestra`) and `--config PATH` (default `~/.config/claudechestra/config.toml`), so tests and the throwaway test vault never touch real paths.
- `--yes`: no questions; fail if a required answer (e.g. `--vault-url` for a missing vault) is not given.
- `--dry-run`: print the step plan and the files it would write, and run nothing.

### Steps, in order

1. **Preflight**: macOS, `git` and `uv` on `PATH`. Missing → stop with the install hint.
2. **Install home**: render `pyproject.toml` from the selection, write it if changed, `uv sync`. Show each selected module's system requirements that are missing from `PATH` as warnings, not failures; `doctor` repeats them.
3. **Config**: write it if missing, otherwise print the hint.
4. **API key**: check the Keychain, prompt and store if missing.
5. **Vault**: clone if missing; lay out folders on a fresh clone.
6. **Doctor**: run `<home>/.venv/bin/claudechestra doctor --config <config>`, show its output, and exit with its exit code.
7. **Next steps**: write a first task, and start at login (link to core's `deploy/README.md`, with `__CORE__` = the install home if the plist allows it, see open question 1).

### Tests to write first

- `plan.py`:
  - The pyproject for core only, core + `audio_mastering`, and + monitoring: git URLs pinned to the catalog refs.
  - The config text round-trips through `tomllib`, has exactly `vault` and `enabled_modules`, and escapes a vault path with quotes or spaces.
- `catalog.py`: the packaged catalog loads. Rejected: a duplicate id, a ref that is not a tag, a repo outside `github.com/skvoter/`. [Guess] Only first-party modules in the catalog for now.
- `steps.py`, with the fakes and `tmp_path`:
  - The install home is written and `uv sync` is called with `cwd` set to it. A second run with the same selection does not rewrite the file.
  - Config is written when missing. An existing config is byte-for-byte unchanged, and the hint is printed.
  - The key: when present in `FakeKeychain`, no prompt. When missing, it is stored, and the key's value appears in no output and in no `FakeRunner` argv.
  - The vault: missing → `git clone <url> <path>`. On a fresh clone without layout: folders, commit and push. On an existing vault: no git write command at all.
  - Preflight with `git` missing stops before anything is written.
  - The doctor exit code becomes setup's exit code.
- `test_cli.py` (typer `CliRunner`, fakes injected): `--dry-run` writes nothing and runs nothing; `--yes` without `--vault-url` and a missing vault fails with a clear message.
- `test_readme_catalog.py`: every catalog repo appears in the `README.md` repo table.
- `integration/test_install_home.py` (needs network and `uv`): a real `uv sync` of a core-only install home in `tmp_path`, then `claudechestra --version` from its venv.

### Docs

- README: add a **Quick start** section with the `uvx` line, above the manual path.
- `docs/getting-started.md`: start with setup, keep the manual steps as "what setup does / doing it by hand".

## Acceptance criteria

- `make check` passes; `make test-integration` passes locally.
- A live run on the owner's Mac completes, with:
  - `--home` and `--config` in a temp folder;
  - `--vault-url` set to `skvoter/claudechestra-vault-test`, never the real vault;
  - core + `audio_mastering`;
  - `doctor` showing no `✗`.
  Then a second run reports every step as already done. Record it in the PR.
- A PR into `develop` that lists the `[Guess]` items (install-home path, vault layout copy, first-party-only catalog).

## Out of scope

- **launchd.** Core's plist template is not in the wheel, so setup cannot install the agent without copying core's template. Copying it would make two sources of truth. Follow-up:
  - a core task to ship the plist templates in the package, or to add `claudechestra service install|uninstall [--monitoring]`;
  - then hub task 004, where setup calls it.
- Uninstall, upgrade (`uv lock --upgrade` in the install home), third-party modules in the catalog.
- Linux or Windows.

## Open questions

1. launchd: should core grow `claudechestra service install` (recommended: it keeps plist knowledge in core and also serves checkout users), or just ship the templates as package data? And does core's plist work with `__CORE__` pointing to the install home, or does it assume a checkout? Check before task 004.
2. Should core own vault initialisation (`claudechestra vault init`), so setup does not repeat the layout?
3. `module add` vs. the install home: in a setup-managed install, `claudechestra module add` installs into `<home>/.venv`, and the next setup run's `uv sync` removes it. Should `module add` detect the install home and edit its `pyproject.toml` instead? This may also answer core task 039's open question 1.
