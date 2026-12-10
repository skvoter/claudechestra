"""What setup needs from the outside world. Adapters implement these; tests use fakes."""

from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol


@dataclass(frozen=True)
class CommandOutcome:
    """Exit code and combined stdout/stderr of a command."""

    code: int
    output: str


class CommandRunner(Protocol):
    """Runs a program with an argument list; never through a shell."""

    def run(self, argv: Sequence[str], cwd: Path | None = None) -> CommandOutcome: ...


class Keychain(Protocol):
    """Where core reads the Anthropic API key from."""

    def has_api_key(self) -> bool: ...

    def set_api_key(self, value: str) -> None: ...


class Prompter(Protocol):
    """Questions to the person running setup."""

    def ask(self, question: str, default: str | None = None) -> str: ...

    def secret(self, question: str) -> str: ...

    def confirm(self, question: str, default: bool) -> bool: ...
