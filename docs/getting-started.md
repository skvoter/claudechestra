# Getting started

This guide installs Claudechestra on a Mac: a vault, the core, a first task, the background agent, and optionally monitoring. The quick start does most of it with one command. The step-by-step path takes about 30 minutes. Each step ends with a **Check** that tells you it worked.

Versions used here: core **0.1.2** (tag `v0.1.2`) and monitoring **0.1.2** (tag `v0.1.2`). To understand what you are installing first, read [how it works](how-it-works.md).

## Requirements

- A Mac (Apple Silicon or Intel) that is on and awake when tasks should run.
- [uv](https://docs.astral.sh/uv/getting-started/installation/), which also installs Python 3.12 for you.
- `git`. Running `git --version` in a terminal offers to install it if it's missing.
- A GitHub account for the private vault repo. The examples use the [GitHub CLI](https://cli.github.com) (`gh`), but the website works too.
- An [Anthropic API key](https://console.anthropic.com/settings/keys). Planning a task costs a few small API calls.

The examples put the code in `~/claudechestra/` and the vault in `~/Vault`. Any other folders work if you change the paths everywhere.

## Quick start with `claudechestra-setup`

First create an empty private repo on GitHub for your vault, for example with `gh repo create my-vault --private`. Then run:

```sh
uvx --from git+https://github.com/skvoter/claudechestra@main claudechestra-setup
```

Setup asks which modules to install, whether to add monitoring, where to clone the vault and from which URL, and for your API key if the Keychain doesn't have it yet. Then it:

- installs the core, plus the modules and monitoring you chose, into `~/.local/share/claudechestra/`, pinned in a `uv.lock`;
- writes `~/.config/claudechestra/config.toml` if you don't have one, with the built-in `notes` module enabled. An existing config is never changed;
- stores the API key in the Keychain;
- clones your vault into `~/Vault`, and adds the `Agent/` folders if the repo is empty;
- runs `claudechestra doctor`.

Each step prints `✓` (done), `·` (already there), `!` (warning) or `✗` (failed, with a hint). Setup stops at the first failure. Fix it and run setup again: steps that are already done are skipped.

| Option | Does |
|---|---|
| `--module ID` | Install a module (repeatable) |
| `--monitoring` / `--no-monitoring` | Install monitoring or not, without asking |
| `--vault PATH`, `--vault-url URL` | Where to clone the vault, and from where |
| `--yes` | Ask nothing; use the options and defaults |
| `--dry-run` | Show what would happen, change nothing |
| `--upgrade` | Move everything to the latest releases |

**Check:** setup's last step is `· doctor: No failures.` (`doctor` itself ends with `all checks passed`, or `0 failures` plus warnings).

After setup, the `claudechestra` command is `~/.local/share/claudechestra/.venv/bin/claudechestra`:

- **First task:** follow [step 6](#6-run-a-first-task), using `~/.local/share/claudechestra/.venv/bin/claudechestra` wherever it says `uv run claudechestra`.
- **Run it in the background:** install the launchd agent from the core's plist template:
  ```sh
  mkdir -p ~/Library/Logs/claudechestra ~/Library/LaunchAgents
  curl -fsSL https://raw.githubusercontent.com/skvoter/claudechestra-core/v0.1.2/deploy/com.claudechestra.core.plist \
    | sed -e "s|__HOME__|$HOME|g" -e "s|__CORE__|$HOME/.local/share/claudechestra|g" \
    > ~/Library/LaunchAgents/com.claudechestra.core.plist
  plutil -lint ~/Library/LaunchAgents/com.claudechestra.core.plist
  launchctl bootstrap gui/$(id -u) ~/Library/LaunchAgents/com.claudechestra.core.plist
  ```
  Then check it as in [step 7](#7-run-it-in-the-background). Monitoring's template works the same way, with `__MONITORING__` set to `$HOME/.local/share/claudechestra`.
- **Add a module:** run setup again with `--module <id>`. Don't `uv pip install` into the install folder: the next setup run removes anything it didn't install.
- **Update:** run setup with `--upgrade`, then restart the agent with `launchctl kickstart -k gui/$(id -u)/com.claudechestra.core`.

## Step by step, by hand

This is what setup does, as manual steps. Follow them if you want to see every part, or to run the core from a git checkout.

## 1. Create the vault

The vault is a **private** git repo of markdown notes. Create it, clone it, and add the three folders the core needs:

```sh
gh repo create my-vault --private
git clone https://github.com/<your-user>/my-vault.git ~/Vault
cd ~/Vault
mkdir -p Agent/Inbox Agent/Tasks Agent/Logs
touch Agent/Inbox/.gitkeep Agent/Tasks/.gitkeep Agent/Logs/.gitkeep
git add Agent
git commit -m "Vault layout"
git branch -M main
git push -u origin main
```

`git clone` warns that you cloned an empty repository; that's expected.

**Check:** `git -C ~/Vault status` says your branch is up to date with `origin/main`.

To use the vault from the iPhone, see [working from the iPhone](how-it-works.md#working-from-the-iphone). On the Mac you can open `~/Vault` in Obsidian; the Obsidian Git plugin can commit and push your edits for you.

## 2. Install the core

```sh
mkdir -p ~/claudechestra && cd ~/claudechestra
git clone --branch v0.1.2 https://github.com/skvoter/claudechestra-core.git
cd claudechestra-core
make install
```

**Check:** `uv run claudechestra --version` prints `claudechestra 0.1.2`.

Run every `uv run claudechestra …` command below from this folder.

## 3. Configure

Create `~/.config/claudechestra/config.toml`:

```toml
vault = "~/Vault"
enabled_modules = ["notes"]
```

- `vault` is the only required setting.
- `enabled_modules` turns on the built-in `notes` module, which the first task below uses.
- Every other setting has a default. The full list is in the [core README](https://github.com/skvoter/claudechestra-core/blob/v0.1.2/README.md#configuration): which folders skills may read, where outputs go, the poll interval, the log level, and per-module settings.

**Check:** step 5 validates the file.

## 4. Store the API key

The key goes in the macOS Keychain, never in the config file:

```sh
uv run keyring set claudechestra anthropic_api_key
```

Paste the key when asked; it is not shown. The first time the daemon reads it, macOS may ask to allow access: choose **Always Allow**.

**Check:** step 5 reports the key as found.

## 5. Run `doctor`

```sh
uv run claudechestra doctor
```

`doctor` only reads: it checks `git`, the config, the key, the vault (a git repo with a remote, an upstream branch and the `Agent/` folders) and your modules. It prints one line per check: `✓` ok, `!` warning, `✗` failure. Every line that isn't ok has a hint under it.

A `!` for a missing folder like `~/Movies` or `~/AgentOutput` is fine; fix the `✗` lines.

**Check:** no `✗` lines.

## 6. Run a first task

Write a request into the inbox, then commit and push it. The core only picks up notes that are committed:

```sh
cd ~/Vault
echo "Write a note with three ideas for a weekend project, tagged ideas." > Agent/Inbox/first-task.md
git add Agent/Inbox/first-task.md
git commit -m "First task"
git push
```

Run one cycle of the daemon from the core folder:

```sh
cd ~/claudechestra/claudechestra-core
uv run claudechestra run --once
```

The core moves the note to `Agent/Tasks/<today>/`, plans it and pushes.

```sh
cd ~/Vault && git pull
```

Open the task note under `Agent/Tasks/` and read the `## Plan`. To approve it, change `status: planned` to `status: approved`, then commit, push and run another cycle:

```sh
git commit -am "Approve first task" && git push
cd ~/claudechestra/claudechestra-core && uv run claudechestra run --once
cd ~/Vault && git pull
```

**Check:** the task note says `status: done`. Its `## Result` lists the new note in `KB/notes/` and links the run log in `Agent/Logs/`.

## 7. Run it in the background

Install the daemon as a launchd user agent, so it starts when you log in and restarts after a crash. From the core folder:

```sh
mkdir -p ~/Library/Logs/claudechestra ~/Library/LaunchAgents
sed -e "s|__HOME__|$HOME|g" -e "s|__CORE__|$PWD|g" deploy/com.claudechestra.core.plist \
  > ~/Library/LaunchAgents/com.claudechestra.core.plist
plutil -lint ~/Library/LaunchAgents/com.claudechestra.core.plist
launchctl bootstrap gui/$(id -u) ~/Library/LaunchAgents/com.claudechestra.core.plist
```

**Check:** `launchctl print gui/$(id -u)/com.claudechestra.core` shows `state = running`, and `tail ~/Library/Logs/claudechestra/core.log` shows a cycle every 30-60 seconds.

From now on, writing a note and pushing it is all it takes; the daemon does the rest. How to restart, pause and uninstall: [core deploy README](https://github.com/skvoter/claudechestra-core/blob/v0.1.2/deploy/README.md).

## 8. Add a module

Modules are Python packages installed into the core's environment, then enabled in the config:

1. Read the module's code. Installing it runs that code on your Mac.
2. Install it from the core folder:
   ```sh
   uv pip install "git+https://github.com/<owner>/<module-repo>@<tag>"
   ```
3. Add its id to `enabled_modules` in `config.toml`.
4. Run `uv run claudechestra doctor`. It shows the module as enabled, or disabled with the reason (for example a missing system tool like `ffmpeg`).
5. Restart the daemon:
   ```sh
   launchctl kickstart -k gui/$(id -u)/com.claudechestra.core
   ```

`make install` in the core folder resets its environment and **removes modules installed this way**. Reinstall them afterwards; `doctor` lists any enabled module that is missing. A `claudechestra module add` command that handles this is coming in the next core release.

The first module, [claudechestra-audio-mastering](https://github.com/skvoter/claudechestra-audio-mastering) (mastering exported tracks with `ffmpeg`), is in development and has no release yet. To write your own, see [writing a module](writing-a-module.md).

## 9. Optional: monitoring

```sh
cd ~/claudechestra
git clone --branch v0.1.2 https://github.com/skvoter/claudechestra-monitoring.git
cd claudechestra-monitoring
make install
make run
```

It reads the same `config.toml`. Open <http://127.0.0.1:8765/> while it runs, and stop it with Ctrl-C. To start it at login, follow the [monitoring deploy README](https://github.com/skvoter/claudechestra-monitoring/blob/v0.1.2/deploy/README.md).

**Check:** the dashboard shows the daemon as up.

## When something goes wrong

- **Run `uv run claudechestra doctor` first.** It explains most problems.
- **Logs:** `~/Library/Logs/claudechestra/core.log` (the daemon) and `~/Library/Logs/claudechestra/launchd.log` (crash output).
- **The run's log note:** `Agent/Logs/<run_id>.md` in the vault lists every command a run executed, with its exit code.
- **A task waits and nothing happens:** check that your edit is committed and pushed. Uncommitted edits are held.
- **Stop everything now:** create `Agent/STOP.md` in the vault and push it. Delete it to resume.

## Updating

Release notes are in each repo's `CHANGELOG.md`. To move the core to a new release:

```sh
cd ~/claudechestra/claudechestra-core
git fetch --tags && git checkout <new tag>
make install
launchctl kickstart -k gui/$(id -u)/com.claudechestra.core
```

Reinstall any modules afterwards (see step 8). Monitoring updates the same way, from its own folder.
