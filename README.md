# Claudechestra

Personal automation for the Mac, driven by notes. You write what you want in a markdown note, on the Mac or the iPhone. Claude drafts a plan from the skills you installed. You approve it. Then the core runs it on your Mac, within safety limits it enforces itself, and writes the result back into the note.

```markdown
Write a note with three ideas for the next beat tape, tagged music.
```

Minutes later the same note holds a plan to approve:

```markdown
---
status: planned
---
## Plan
**Summary:** 1 step: notes.write_note.

### Step 1: `notes.write_note`
- **Risk:** write
- **Outputs:**
  - `KB/notes/Beat tape ideas.md`
```

Change `status: planned` to `approved`, push, and it runs.

## How it works

- Your notes live in a **private git repo** (the vault), cloned on the Mac and the phone.
- A **daemon on your Mac** pulls the vault every 30-60 seconds and picks up new requests.
- **Claude plans** each request using only the skills of the modules you enabled. The plan lists every file it will write and every command it will run.
- **You approve** by changing the note's status. A plan that changed after it was written is never run.
- The core **runs the steps** under its safety limits, logs every command, and writes the result into the note.

More in [how it works](docs/how-it-works.md).

## Status

A personal project, in active development, **macOS only**:
- core 0.1.2 and monitoring 0.1.2 are released;
- the first add-on module is being built.

The core API for modules may still change until it's declared stable, after the second module ships. Expect rough edges.

## Get started

You need a Mac, [uv](https://docs.astral.sh/uv/), `git`, an [Anthropic API key](https://console.anthropic.com/settings/keys) and a private GitHub repo for your notes.

Create an empty private repo for your notes, then run:

```sh
uvx --from git+https://github.com/skvoter/claudechestra@main claudechestra-setup
```

It installs the core and the modules you pick, writes the config, stores your API key in the Keychain, clones the vault and checks everything with `claudechestra doctor`. Run it again at any time: what's already set up is left alone.

[Getting started](docs/getting-started.md) explains each step, the options, the first task and running the daemon at login, plus the same install done by hand.

## Repositories

| Repo | What it is | Status |
|---|---|---|
| [claudechestra-core](https://github.com/skvoter/claudechestra-core) | The daemon, the CLI (`run`, `doctor`) and the safety limits; comes with the built-in `notes` module | 0.1.2 |
| [claudechestra-monitoring](https://github.com/skvoter/claudechestra-monitoring) | Read-only dashboard and JSON API on `127.0.0.1`: is the daemon up, what's running, what's waiting for you, what failed | 0.1.2 |
| [claudechestra-audio-mastering](https://github.com/skvoter/claudechestra-audio-mastering) | `audio_mastering` module: master exported bounces with `ffmpeg` | in development |
| `claudechestra-os-routines` | macOS chores: organise folders into new ones, disk reports, project backups | planned |
| `claudechestra-telegram` | Telegram messages when a plan is ready or a run finishes | planned |
| `claudechestra-obsidian` | Obsidian conveniences on top of the plain-markdown vault | planned |
| `claudechestra-video` | Video conversion for stream recordings and mixtape videos | planned |
| `claudechestra-personal-assistant` | Search your notes, daily digests, quick capture | planned |
| `claudechestra-testing` | End-to-end tests across the core and modules | planned |

## Safety in brief

- **Nothing runs without your approval** of the exact plan; the core checks a hash of the plan before running it.
- **Only registered skills**, no free-form shell. Each step has a risk level, and deleting or overwriting files is refused.
- **Path jail:** skills read only from folders you allow and only create new files. Originals are never changed.
- **Audit log:** every command, with its arguments and exit code, goes into a log note in the vault.
- **Kill switch:** create `Agent/STOP.md` in the vault to pause everything.
- **Installing a module runs its code** on your Mac. Install only modules you have read.

Details are in [how it works](docs/how-it-works.md#safety).

## Writing a module

Modules are Python packages with a small manifest, in their own repo. See [writing a module](docs/writing-a-module.md).

## Licence

MIT, see [LICENSE](LICENSE). The same applies to every public Claudechestra repo.
