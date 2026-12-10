# Changelog

## 0.1.0 — 2026-12-11

The first release of the Claudechestra entry repo: the documentation and `claudechestra-setup`. Not on PyPI; run it with `uvx --from git+https://github.com/skvoter/claudechestra@main claudechestra-setup`, or install from the git tag `v0.1.0`.

### Documentation

- `README.md`: what Claudechestra is, how it works, status, a quick start, every repo with its status, safety in brief.
- `docs/how-it-works.md`: the parts, the vault, a task from note to result, the plan-hash approval, git sync, the iPhone (Obsidian + GitSync), what the safety limits do and do not cover, monitoring.
- `docs/getting-started.md`: the quick start with `claudechestra-setup`, then the same install step by step (vault, core 0.1.2, config, API key, `doctor`, a first task, launchd, modules, monitoring 0.1.2), troubleshooting and updating.
- `docs/writing-a-module.md`: the module contract for authors, with core's built-in `notes` module as the worked example.

### `claudechestra-setup`

- Installs core, the chosen modules and optionally monitoring into `~/.local/share/claudechestra/`, a uv project pinned by `uv.lock`, from each repo's latest release.
- Writes `~/.config/claudechestra/config.toml` only if it is missing (`vault`, `enabled_modules` with the built-in `notes`). An existing config is never changed.
- Stores the Anthropic API key in the Keychain through `keyring`. It is never printed or passed on a command line.
- Clones the vault if it is missing. An empty repo gets the `Agent/Inbox`, `Agent/Tasks` and `Agent/Logs` folders. An existing vault is never written to.
- Runs `claudechestra doctor` and exits with its result.
- Every step reports done, already there, a warning or a failure with a hint. A second run changes nothing.
- Options: `--module`, `--monitoring/--no-monitoring`, `--vault`, `--vault-url`, `--home`, `--config`, `--yes`, `--dry-run`, `--upgrade`.
- Requires macOS, `uv` and `git`. Installing monitoring needs monitoring 0.1.2 or later.
- Not yet: installing the launchd agent (see getting started for the manual step), and add-on modules in the catalog (none is released yet).
