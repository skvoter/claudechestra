# Writing a module

A module adds **skills** to Claudechestra: things the planner can choose and the core can run, like "master a track" or "write a note". It's a normal Python package plus one manifest file, in its own repo. The core finds installed modules through a Python entry point, checks them, and only offers skills from modules you enabled.

This page is for core **0.1.2**. The core API can still change until it is declared stable (after the second module ships); breaking changes will be in the core's changelog.

## The worked example: `notes`

Core 0.1.2 comes with one module built in, `notes`. It's written exactly like an external module, so it's the reference for everything below:

| What | File (core `v0.1.2`) |
|---|---|
| Manifest | [`src/claudechestra/notes/claudechestra.toml`](https://github.com/skvoter/claudechestra-core/blob/v0.1.2/src/claudechestra/notes/claudechestra.toml) |
| Module object | [`src/claudechestra/notes/__init__.py`](https://github.com/skvoter/claudechestra-core/blob/v0.1.2/src/claudechestra/notes/__init__.py) |
| Skills | [`src/claudechestra/notes/skills.py`](https://github.com/skvoter/claudechestra-core/blob/v0.1.2/src/claudechestra/notes/skills.py) |
| Entry point | [`pyproject.toml`](https://github.com/skvoter/claudechestra-core/blob/v0.1.2/pyproject.toml), `[project.entry-points."claudechestra.modules"]` |
| Interfaces a skill uses | [`src/claudechestra/interfaces.py`](https://github.com/skvoter/claudechestra-core/blob/v0.1.2/src/claudechestra/interfaces.py) |

The first external module, [claudechestra-audio-mastering](https://github.com/skvoter/claudechestra-audio-mastering), is in development and follows the same layout.

## Repo layout

```
claudechestra-<domain>/
  pyproject.toml              # dependencies and the entry point
  src/claudechestra_<domain>/
    claudechestra.toml        # the manifest
    __init__.py               # the module object
    settings.py               # optional pydantic model for the module's settings
    skills/
      <skill_name>.py         # one skill class per file
  tests/
  README.md
  LICENSE
```

The manifest lives **inside the package**, so it ships in the wheel and is found in editable installs too.

## The manifest: `claudechestra.toml`

```toml
[module]
id = "audio_tools"                    # skill prefix and KB folder; matches ^[a-z][a-z0-9_]*$
name = "claudechestra-audio-tools"    # the distribution name
version = "0.1.0"
core = ">=0.1,<0.2"                   # core versions this module works with
description = "Convert and analyse exported audio files"

[requirements]
system = ["ffmpeg"]                   # tools on PATH; checked by `claudechestra doctor`

[settings]                            # defaults; users override them in config.toml
bitrate_kbps = 320

[[skills]]
name = "convert_to_mp3"
entry = "claudechestra_audio_tools.skills.convert_to_mp3:ConvertToMp3"
risk = "write"
```

`audio_tools` is a made-up example; `notes` (linked above) is a real one. Python dependencies go only in `pyproject.toml`; the manifest never repeats them.

## Entry point and module object

In `pyproject.toml`, the entry point name must equal the manifest's `id`:

```toml
[project.entry-points."claudechestra.modules"]
audio_tools = "claudechestra_audio_tools:module"
```

It points to a `ModuleRef` naming the package that holds the manifest and, optionally, a settings model:

```python
# src/claudechestra_audio_tools/__init__.py
from claudechestra import ModuleRef

from claudechestra_audio_tools.settings import AudioToolsSettings

module = ModuleRef(package="claudechestra_audio_tools", settings_model=AudioToolsSettings)
```

Depend on the core with a git URL at a release tag, e.g. `claudechestra-core @ git+https://github.com/skvoter/claudechestra-core@v0.1.2`. It's not on PyPI.

## Skills

A skill is a class with five members (the `Skill` Protocol in `interfaces.py`):

- `name`: `<module id>.<manifest skill name>`, e.g. `audio_tools.convert_to_mp3`.
- `description`: what the skill does. **Claude reads it to decide whether to use the skill**, so say precisely what it does and what it never does.
- `risk`: `"read"`, `"write"` (creates new files only) or `"destructive"`. It must match the manifest. The core refuses `destructive` for now.
- `inputs`: a pydantic model. It becomes the tool schema Claude fills in, so give every field a `description`.
- `preview(inputs, output_dir)`: the files it will write and the commands it will run. It goes into the plan the user approves.
- `run(ctx, inputs)`: does the work and returns a `SkillResult` (outputs and a message).

```python
from pathlib import Path

from pydantic import BaseModel, Field

from claudechestra.interfaces import SkillContext
from claudechestra.models import Risk, SkillResult, StepPreview


class ConvertInputs(BaseModel):
    source: str = Field(description="Absolute path of a WAV or AIFF file to convert.")


class ConvertToMp3:
    name = "audio_tools.convert_to_mp3"
    description = (
        "Convert one WAV or AIFF file to a new MP3 in the run's output folder. "
        "Never changes or deletes the source file."
    )
    risk: Risk = "write"
    inputs: type[BaseModel] = ConvertInputs

    def preview(self, inputs: BaseModel, output_dir: Path) -> StepPreview:
        assert isinstance(inputs, ConvertInputs)
        out = output_dir / (Path(inputs.source).stem + ".mp3")
        return StepPreview(outputs=[str(out)], commands=[f"ffmpeg -i {inputs.source} {out}"])

    def run(self, ctx: SkillContext, inputs: BaseModel) -> SkillResult:
        assert isinstance(inputs, ConvertInputs)
        out = ctx.files.output_path(Path(inputs.source).stem + ".mp3")
        result = ctx.commands.run(
            "ffmpeg", ["-i", inputs.source, out], reads=[inputs.source], writes=[out]
        )
        if result.exit_code != 0:
            raise RuntimeError(f"ffmpeg failed: {result.output_tail}")
        return SkillResult(outputs=[str(out)], message=f"Wrote {out.name}")
```

### What a skill may touch

Everything goes through the `SkillContext` the core passes in:

- `ctx.files`: the path-jailed file API. Read inside the allowed folders; create new files in the run's output folder or beside an input; never overwrite.
- `ctx.commands.run(tool, args, reads=..., writes=...)`: runs an external tool without a shell, logs it in the run's log note, and checks every declared file against the path jail. Every path in `args` must be declared in `reads` or `writes`.
- `ctx.kb`: the vault's knowledge base. A skill writes only under `KB/<module id>/`.
- `ctx.settings`: the module's merged settings. `ctx.log`: a logger that ends up in the run log.

Don't call `subprocess` yourself, don't read secrets, and don't look for the vault path. A skill never sees them, by design.

## Settings

Defaults come from the manifest's `[settings]`. Users override them in `config.toml`:

```toml
[modules.audio_tools]
bitrate_kbps = 256
```

Or with an environment variable: `CLAUDECHESTRA_AUDIO_TOOLS_BITRATE_KBPS=256`. With a `settings_model`, the merged values are validated by your pydantic model.

## System requirements

Tools listed in `[requirements].system` are checked by `claudechestra doctor`. If one is missing, the module loads **disabled** with the reason, rather than failing at run time.

## Testing

Test skills without the core daemon. Write small fakes of the Protocols your skill uses (`SkillContext`, `Files`, `Commands`) instead of mocks: a fake `Commands` that records the calls and returns a scripted `CommandResult` lets you check the exact `ffmpeg` arguments, offline and fast. Put tests that need the real tool behind a pytest marker, and skip them when the tool is missing.

## Trying it locally

From your core checkout (see [getting started](getting-started.md)), install your module as editable, enable it, and check it:

```sh
uv pip install -e ~/code/claudechestra-audio-tools
uv run claudechestra doctor              # shows the module as enabled, disabled or invalid, with reasons
uv run claudechestra run --once
```

Add its id to `enabled_modules` in `config.toml` first. `make install` in the core folder removes the module again; just reinstall it.

The core validates a module before it uses it: the manifest, the core version range, each skill's import, name, risk and input schema. An invalid module is skipped and reported, and it never stops the daemon.

## Coming next

- `claudechestra module add` and `module list`: install a module from a git URL or a local folder, with a trust prompt (next core release).
- Starter notes: a `kb_seed/` folder inside your package whose markdown notes are copied once into `KB/<module id>/` in the user's vault (next core release).
- A `claudechestra new-module` command that creates this layout for you (later).

## Rules for module authors

- One module, one domain, one repo.
- Declare an honest `risk`, and write `description`s for the planner: precise, including what the skill does not do.
- Touch files only through `ctx.files`, and run tools only through `ctx.commands`.
- Put domain knowledge (presets, targets, routines) in markdown starter notes that users can edit, not in code.

## Trust

Installing a module runs its code on the user's Mac. The path jail guards against mistakes and bad plans, not against a malicious package. Users are told to read a module's code before installing it, so keep your module small and readable.
