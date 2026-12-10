# Plan 002 — README and user docs

## Summary

Turn the README stub into the front door, and add three user docs:
- `docs/how-it-works.md`, for users;
- `docs/getting-started.md`, a manual install walkthrough for users;
- `docs/writing-a-module.md`, for module authors.

All of it is written fresh from the specs, for the public. It never copies spec text and never links to the private `claudechestra-develop`. It names only released versions.

A small offline test guards the docs' links. Every command in getting-started is run once on the owner's Mac against the throwaway test vault.

## Facts checked on 2026-12-10, which the docs rely on

- Released: core `v0.1.2` and monitoring `v0.1.1`. Core `develop` is `0.1.3.dev0` and holds the unreleased tasks 038-040, including `module add`/`module list` and `kb_seed` seeding (039).
- `claudechestra-audio-mastering` has **no code and no release**: its `develop` holds only task files.
- Core `v0.1.2` ships the built-in module `notes` (`src/claudechestra/notes/`), which follows the module contract fully: a manifest, an entry point in core's `pyproject.toml`, a `ModuleRef`, and three skills (`write_note`, `find_notes`, `edit_note`).
- The daemon runs from a **checkout** (`deploy/README.md`: `make install`, and the plist's `__CORE__` is the checkout path). Monitoring is installed the same way.

## Deviations from the task, for review

1. **There is no audio module to install or to show.** The task says getting-started step 9 is "add the audio module per its README", and the module guide uses audio-mastering as "the worked example, linking to real files". Neither is possible yet. Plan:
   - Getting-started step 9 becomes **"Add a module"**: how installing works today, at `v0.1.2`, and that the first external module, `claudechestra-audio-mastering`, is in development. No install commands for a module that does not exist.
   - The module guide's worked example is core's built-in **`notes`** module at `v0.1.2`, linked through tag URLs (`.../blob/v0.1.2/...`), so the links never move. Audio-mastering gets one line: the first external module, in development, shaped like this.
   - Follow-up: once audio-mastering releases, a small task switches both places to it.
2. **"Coming in core 0.2" is wrong.** Core's next version is `0.1.3`. Unreleased features (`module add`, `kb_seed`) are described as "**coming in the next core release**", with no number. [Guess]
3. **Installing a module at `v0.1.2`.** No `module add` exists yet. The guide shows the way that works today: `uv pip install -e <module dir>` from the core checkout. It also states the catch: `make install` in core removes it again.

## Steps

1. **Docs test first** (`tests/test_docs.py`), with its helpers inside the test file:
   - `relative_links(markdown) -> list[str]`: link targets from `[text](target)` that are not `http(s)://`, not `mailto:` and not `#anchor`, with any `#fragment` stripped.
   - `broken_links(md_file, repo_root) -> list[str]`: the relative targets that do not resolve to an existing file or folder inside the repo.

   Tests:
   - The helper finds a missing target in a `tmp_path` markdown file. It ignores external links, pure anchors and the fragment of an existing target, and it reports a link that escapes the repo (`../../x`).
   - `README.md` and every `docs/*.md` have no broken links. This is parametrized over the files. It fails first, because the `docs/` files do not exist; the README test passes from the start.
   - No doc file contains `claudechestra-develop`.
   - No doc file contains `@develop` or `--branch develop`.
   - `docs/` holds exactly the three expected files, which fails first.
2. **`docs/how-it-works.md`**, in this order:
   - components and a simplified data-flow diagram;
   - the vault layout (`Agent/Inbox|Tasks|Archive|Logs|Templates`, `STOP.md`, `KB/`);
   - the task note format, with an example before and after planning;
   - the status flow diagram, re-planning by feedback, and the plan-hash gate in plain words;
   - git sync and the "commit your edit" rule (held notes);
   - working from the iPhone: **Obsidian** (iOS app) to read and edit notes, plus the **GitSync** app to pull and push the vault repo (owner decision, 2026-12-10). Mention that approvals reach the Mac only after a push;
   - safety: what core enforces (allowlisted skills, risk levels with `destructive` refused, path jail, no shell, command denylist and audit log, run limits, kill switch, Keychain secrets) and what it does not (module code is trusted, no sandbox yet);
   - monitoring: read-only, loopback only.
3. **`docs/getting-started.md`**: requirements, then these steps, each ending with "Check:":
   1. Create the private vault repo, with the layout and `.gitkeep` files, and clone it.
   2. Clone core at `v0.1.2` and `make install`.
   3. Write `config.toml`: a minimal example (`vault`, `enabled_modules = ["notes"]`), with a link to core's README for every other key.
   4. Store the API key with `keyring`.
   5. `claudechestra doctor`.
   6. Write a first task for `notes`, then `run --once`, approve, and `run --once` again. Check: `done` and a note in `KB/notes/`.
   7. Install the launchd agent: the commands, and a link to core's `deploy/README.md` for status, logs and uninstall.
   8. Add a module (deviation 1).
   9. Monitoring at `v0.1.1`.

   Then troubleshooting (doctor, logs, kill switch), and updating to a new release (fetch the tag, `make install`, `kickstart -k`).
4. **`docs/writing-a-module.md`**:
   - what a module is, and the repo layout;
   - the manifest, with an annotated example: real `notes` lines plus a `[requirements]`/`[settings]` illustration marked as an example;
   - the entry point and `ModuleRef`;
   - the `Skill` Protocol (`name`, `description`, `risk`, `inputs`, `preview`, `run`) and `SkillContext` (`settings`, `files`, `kb`, `log`, `commands`), linked to `interfaces.py` at `v0.1.2`;
   - writing descriptions for the planner;
   - settings and env overrides;
   - system requirements and `doctor`;
   - testing with fakes;
   - local install for development (deviation 3);
   - what's coming (`module add`, `kb_seed`, the `new-module` scaffold);
   - the rules for authors and the trust note.
5. **`README.md`**, rewritten per the task's eight sections:
   - repo table: core, monitoring, audio-mastering ("in development"), then the planned modules and `claudechestra-testing` without links;
   - status: Phase 2 in progress, core 0.1.2, monitoring 0.1.1, macOS only, personal project, core API not stable before Phase 3.
6. **Live run of getting-started** (acceptance), on this Mac, in a scratch folder, never touching the owner's `~/.config/claudechestra/` or the real vault:
   - a scratch clone of core at `v0.1.2`, and a clone of `skvoter/claudechestra-vault-test`;
   - a scratch `config.toml` used through `--config`;
   - `doctor`, then a `notes` task through `run --once` → approve → `run --once`; the commits are pushed to the test vault;
   - launchd: the rendered plist must pass `plutil -lint`. Then `bootstrap`, confirm with `launchctl print`, and `bootout` and remove it. No Claudechestra agent is loaded today, so nothing clashes.
   - monitoring `v0.1.1`: `make run` on `127.0.0.1:8765` (free today), `curl /health`, then stop it.

   Every deviation between a doc command and what worked gets fixed in the doc. The PR records the date and the results.
7. `make check`, then the PR.

## Files touched

```
README.md                    # rewrite
docs/how-it-works.md         # new
docs/getting-started.md      # new
docs/writing-a-module.md     # new
tests/test_docs.py           # new
```

No runtime or dev dependency changes.

### Spec updates (decision changed in review, 2026-12-10)

The owner picked the iPhone setup: the Obsidian app plus the GitSync app ([github.com/ViscousPot/GitSync](https://github.com/ViscousPot/GitSync)). Specs PR in `claudechestra-develop`, branch `claudechestra-002-readme-and-docs` into `main`:
- `specs/decisions.md`: open question 5 is answered, struck through like question 1, plus a "Decided 2026-12-10" entry.
- `specs/task-lifecycle.md`, "Phone": GitSync replaces "Obsidian Git on iOS … Working Copy is the fallback … [Open] which app first". Manual pull/push stays; GitSync can also sync from a widget or a Shortcut.

## Tests first

`tests/test_docs.py`, as in step 1. Stdlib only (`re`, `pathlib`) and `tmp_path`. No fakes needed. It fails first on the missing `docs/` files.

## Risks and [Guess]es

- [Guess] "Coming in the next core release" instead of a version number (deviation 2).
- [Guess] The worked example is `notes` at `v0.1.2` until audio-mastering releases (deviation 1).
- **The live run spends real API calls.** The test task needs about three small Claude calls: the namer, the planner, and possibly a re-plan. It uses the owner's Keychain key.
- **The live run loads a launchd agent for a minute**, under the real label `com.claudechestra.core`, pointing at the scratch checkout and test config. It is unloaded and its plist removed right after.
- The docs go out of date when core releases. Mitigation: they name tags explicitly, and core's release task gets a checklist line "update the entry repo docs" (follow-up, not in this PR).

## Review outcome (2026-12-10)

- iPhone: the Obsidian app plus the GitSync app (see Spec updates). [Guess] "GitSync" means ViscousPot's app, not the different "GitSync.md".
- Live run approved, including the API calls and the brief launchd load.
