# 002 — README and user docs

## Context

Task 001 set up the repo. This task writes what makes it the entry point. Readers (owner decision, 2026-12-10):
- **users** who want to run Claudechestra on their Mac;
- **module authors** who want to write their own module.

Specs are the source for the facts (`../claudechestra-develop/specs/`): `architecture.md`, `task-lifecycle.md`, `safety.md`, `module-contract.md`, `monitoring.md`, `roadmap.md`, and `modules/` for the planned modules. They are private and written for coding agents, with `[Guess]`/`[Open]` tags and owner context. **The docs here are written fresh for the public. Never copy spec text wholesale, and never link to `claudechestra-develop`.**

Install details already live in the repo READMEs and must keep one source:
- core `README.md` (config, Keychain, `doctor`, `run`) and `deploy/README.md` (launchd);
- monitoring `README.md` and `deploy/README.md`;
- audio-mastering `README.md`.

## Reasoning

- **README is the front door. Depth goes in `docs/`.** The README answers three questions: what is this, is it for me, where do I start. It stays readable on one screen of GitHub plus the repo table.
- **Getting started is a walkthrough that links out for reference.** It gives the order of steps across repos (vault → core → key → doctor → first task → launchd → modules → monitoring) and the commands that span them. Per-repo detail (every config key, every `doctor` check) is a link to that repo's README, so it is not duplicated.
- **Written against released versions only.** The docs name tags (core `v0.1.2`, monitoring `v0.1.1`), never `develop`. A feature that is not released (e.g. `claudechestra module add`, core task 039) is either left out or marked "coming in core 0.2" [Guess on the version label].
- **Until task 003 ships, getting started is manual.** Task 003 then adds the `claudechestra-setup` quick start on top. The manual path stays documented, as the explanation of what setup does.

## Implementation

### Files

```
README.md                   # rewrite
docs/
  how-it-works.md
  getting-started.md
  writing-a-module.md
tests/
  test_docs.py
```

### `README.md`

1. One-paragraph pitch, and a 5-line example: a task note before and after planning (frontmatter `status`, the `## Plan` section).
2. **How it works** in five bullets: notes in a private git vault → the daemon on the Mac pulls → Claude plans with module skills → you approve by flipping `status` → the core runs the steps under its safety limits and writes the result back. Link to `docs/how-it-works.md`.
3. **Status**: the current phase in one line, plus released versions. Say plainly that it is a personal project, macOS-only, and that the core API is not stable before Phase 3.
4. **Get started**: link to `docs/getting-started.md`. Requirements in one line: an Apple Silicon Mac, `uv`, `git`, an Anthropic API key, a private GitHub repo for the vault.
5. **Repositories**: one table with repo, what it is, status or latest release. Rows: core, monitoring, audio-mastering, and the planned modules (os-routines, telegram, obsidian, video, personal-assistant) marked "planned", without links until they exist. `claudechestra-testing` is planned too. The vault repos are private and personal, so they are not listed.
6. **Safety in brief**: plan-hash approval gate, path jail, risk levels, kill switch (`Agent/STOP.md`), audit log, "installing a module runs its code".
7. **Writing a module**: link to `docs/writing-a-module.md`.
8. Licence.

### `docs/how-it-works.md` (users)

- Components and data flow (a small ASCII diagram like the one in `architecture.md`, simplified).
- Vault layout (`Agent/Inbox`, `Agent/Tasks`, `Agent/Logs`, `KB/`), the task note format, and the status flow `new → planned → approved → running → done/failed/rejected`, including re-planning and the plan-hash check.
- Working from the iPhone: commit and push from a git client. Name the two options without picking one; it is an open question in the specs.
- Safety: what the core enforces and what it does not (no sandbox for module code yet).
- Monitoring: what it shows, loopback only.

### `docs/getting-started.md` (users)

The manual path, in order, each step ending with how to check it worked:
1. Requirements.
2. Create the private vault repo and its layout, then clone it.
3. Install core from its tag.
4. Write `config.toml`; link to core's README for the keys.
5. Store the API key in the Keychain.
6. Run `claudechestra doctor` until it shows no `✗`.
7. Run `claudechestra run --once` with a first task, using the built-in `notes` module, so no module is needed.
8. Install the launchd agent; link to core's `deploy/README.md`.
9. Add the audio module: per its README, until `module add` is released.
10. Optional: monitoring.
11. Plus troubleshooting pointers (`doctor`, logs, kill switch) and how to update.

### `docs/writing-a-module.md` (module authors)

The public form of `module-contract.md`:
- what a module is;
- repo layout;
- manifest (`claudechestra.toml` inside the package);
- the entry point group `claudechestra.modules`;
- skills (pydantic inputs, risk levels, going through the runner);
- settings and env overrides;
- system requirements;
- `kb_seed/`, marked as coming with core 0.2 if not yet released;
- testing with fakes of the core Protocols;
- installing locally for development;
- the trust note.

Use `claudechestra-audio-mastering` as the worked example, linking to real files in it. Mention that a `claudechestra new-module` scaffold is planned (Phase 3).

### Tests to write first (`tests/test_docs.py`)

- Every relative link in `README.md` and `docs/*.md` points to a file that exists in the repo.
- No file links to `claudechestra-develop`. The specs are private; a link to them would be a broken link for every reader.
- No file mentions a `develop` branch install (`@develop`): the docs point users to releases only.

Plain stdlib regexes over the markdown, so no new dependency. External `https://` links are not checked in tests, because tests run offline.

## Acceptance criteria

- The README reads on its own: a newcomer can tell what Claudechestra is, whether it fits them, and where to start, without opening another file.
- Every command in `getting-started.md` was run once on the owner's Mac against the released versions, with the throwaway test vault `skvoter/claudechestra-vault-test`, never the real vault. Note the date in the PR.
- `make check` passes. A PR into `develop`.

## Out of scope

- `claudechestra-setup` and its quick-start section (task 003).
- Changing the other repos' READMEs to link here. Follow-up: one small PR per repo; core's "the design specs are not in this repository" line should point to `docs/how-it-works.md` here.
- A docs site (MkDocs, GitHub Pages). Plain markdown on GitHub is enough for now.

## Open questions

1. Should `docs/how-it-works.md` recommend one iPhone git client, or keep listing both? The specs keep it open (decisions.md, question 5).
