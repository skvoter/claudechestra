# How Claudechestra works

Claudechestra turns notes into work on your Mac. You write what you want in a markdown note. Claude proposes a plan built from the skills of the modules you installed. Nothing runs until you approve that exact plan, and then the core runs it under safety limits that no module can turn off.

This page covers the parts, a task's life from note to result, and what the safety limits do and don't protect against. To install it, see [getting started](getting-started.md).

## The parts

```
 iPhone / Mac ──edit, commit, push──►  private git repo (your vault)
                                                │ pull / push every 30-60 s
                                                ▼
                         ┌─────────── your Mac ───────────────────┐
                         │  claudechestra-core (daemon)           │
                         │    poll notes → plan (Claude API)      │
                         │    → wait for approval → run → result  │
                         │       │ skills                         │
                         │       ▼                                │
                         │  modules (installed Python packages)   │
                         └────────────────────────────────────────┘
                                   │ status file, event log (read-only)
                                   ▼
                         claudechestra-monitoring (127.0.0.1 only)
```

- **The vault** is a private GitHub repo of plain markdown files that you clone on the Mac and the phone. It's the only shared state: if the daemon crashes or the Mac restarts, nothing is lost.
- **The core** (`claudechestra-core`) is a daemon that runs as a launchd user agent. It pulls the vault, asks Claude for plans, runs approved plans and pushes the results back.
- **Modules** are separate Python packages that add skills: mastering audio, writing notes, and so on. The core comes with one built-in module, `notes`, which writes, finds and edits notes in your vault.
- **Monitoring** (`claudechestra-monitoring`) is an optional dashboard and JSON API showing whether the daemon is alive, what is running and waiting for you, and what failed. It is read-only and only answers on this Mac.

## The vault

```
Vault/
  Agent/
    Inbox/          # you drop requests here
    Tasks/          # the core moves them here: Tasks/<YYYY-MM-DD>/<NNNN>-<YYYYMMDD-HHMM>-<slug>.md
    Archive/        # finished tasks, after 7 days
    Logs/           # one log note per run: every command, its arguments and exit code
    STOP.md         # kill switch: while this file exists, the core does nothing
  KB/               # knowledge base: your notes, and notes modules write or seed
```

The core changes only `Agent/` and the `KB/<module id>/` folders that skills write to. The rest of the vault is yours.

## A task, from note to result

### 1. You write a note

Put a note in `Agent/Inbox/`. It can be plain text:

```markdown
Write a note with three ideas for the next beat tape, tagged music.
```

When the core picks it up, it adds `status: new` and `created`, gives the note a short name, and moves it to `Agent/Tasks/<today>/`.

### 2. The core plans

The core sends your request to Claude, together with the skills of your enabled modules. Claude can only choose from those skills; there's no free-form shell. The core writes the plan into the note and sets `status: planned`:

```markdown
---
status: planned
created: 2026-12-10T21:10
run_id: 20261210-2111-a3f9
plan_sha: 5c1e0b7d9a2f4e61
---
Write a note with three ideas for the next beat tape, tagged music.

## Plan
<!-- plan:start -->
**Summary:** 1 step: notes.write_note.

### Step 1: `notes.write_note`
- **Risk:** write
- **Inputs:**
  - `title`: `"Beat tape ideas"`
  - `body`: `"# Beat tape ideas\n\n1. …"`
  - `tags`: `["music"]`
- **Outputs:**
  - `KB/notes/Beat tape ideas.md`
- **Commands:** none

<!-- plan:data {…} -->
<!-- plan:end -->
```

Each step names the skill, its exact inputs, the files it will write, the commands it will run and its risk level. The hidden `plan:data` line holds the same plan in a form the core reads back when you approve it.

### 3. You approve, reject or re-plan

- **Approve**: change `status: planned` to `status: approved`, commit and push.
- **Reject**: set `status: rejected`. The core does nothing and archives the note later.
- **Re-plan**: write a comment under `## Plan` (outside the plan markers), such as "use the tag lofi instead", and set `status: new`. The core plans again and takes your comment into account.

### 4. The core checks and runs

When it sees `approved`, the core re-checks the plan against `plan_sha`. If the plan in the note changed after it was written, even by one character, the core does not run it. It sets the note back to `planned`, so you can review what is there now. **The core only runs a plan you have seen.**

Then `status: running`. The steps run one by one, and every command goes into a log note in `Agent/Logs/`. At the end the core writes `## Result` with the outputs and a link to the log, and sets `done` or `failed`.

```
 new ──► planned ──► approved ──► running ──► done
  ▲        │   ▲         │                  └► failed
  └────────┘   └─────────┘ (plan changed after approval)
 (re-plan)  └──► rejected
```

A task that was `running` when the daemon stopped (a crash, a restart) is marked `failed` with "Run interrupted". It is never re-run on its own: write a new task to try again.

### Syncing with git

Every 30-60 seconds the core pulls, handles the notes that changed, commits its own edits as `agent: …`, and pushes. It never force-pushes, and it never commits your edits for you:

- **Commit your edits.** A note you changed but did not commit (for example `status: approved` set on the Mac) is held until you commit it. On the Mac, the Obsidian Git plugin can commit automatically.
- **Approvals take effect when they reach the Mac.** The core sees your change only after you push it.

## Working from the iPhone

The recommended setup is the [Obsidian](https://obsidian.md) app to read and edit notes, plus the [GitSync](https://github.com/ViscousPot/GitSync) app to pull and push the vault repo.

1. Clone the vault repo in GitSync.
2. Open that folder as a vault in Obsidian.
3. To start or approve a task: pull, edit the note, then commit and push in GitSync.

GitSync can also sync from a home screen widget or an iOS Shortcut. The core picks up your change on its next poll.

## Safety

The core enforces these limits itself, and a module cannot weaken them:

- **Only registered skills.** Claude can only plan steps that call skills of enabled modules. There is no general shell tool.
- **Risk levels.** Every step is `read`, `write` (new files only) or `destructive` (overwrite, delete). `destructive` steps are refused for now.
- **Path jail.** Skills read only from allowed folders (by default `~/Music`, `~/Movies`, `~/Downloads`) and write only new files: into the run's output folder under `~/AgentOutput/`, or beside an input. They never overwrite or delete an existing file. Notes in the vault are reached only through the knowledge base, and skills write only to their own `KB/<module id>/` folder.
- **No shell, audited commands.** External tools such as `ffmpeg` run without a shell, from a small environment. Commands like `rm`, `sudo`, `curl`, `ssh` and the shells are refused. Every command, its arguments and its exit code go into the run's log note.
- **Run limits.** One run at a time, a 30-minute timeout, and a low CPU priority, so a run does not disturb a recording session.
- **Kill switch.** Create `Agent/STOP.md` in the vault and the core pauses after its next pull; delete it to resume. A run already in progress finishes first.
- **Secrets.** The Anthropic API key lives in the macOS Keychain. It is never in the config, never in the vault, and never passed to skills.

What it does **not** protect against: **installing a module runs its Python code on your Mac.** The path jail stops honest mistakes and bad plans, not a malicious package. Only install modules whose code you have read. Real sandboxing for modules is planned for later.

## Monitoring

`claudechestra-monitoring` reads the core's status file, its event log and the vault, and serves a dashboard at `http://127.0.0.1:8765/` plus a JSON API. It shows:
- whether the daemon is up;
- the run in progress;
- tasks waiting for you;
- recent runs and errors.

It cannot approve, reject or create tasks, it never shows secrets, and it refuses to listen on anything but this Mac.
