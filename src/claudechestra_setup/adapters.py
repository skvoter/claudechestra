"""Real implementations of the ports: subprocess, the macOS Keychain, the terminal."""

import subprocess
from collections.abc import Sequence
from pathlib import Path

import keyring
import typer

from claudechestra_setup.ports import CommandOutcome

KEYCHAIN_SERVICE = "claudechestra"
KEYCHAIN_ACCOUNT = "anthropic_api_key"


class SubprocessRunner:
    """Runs a program with an argument list (no shell); stdout and stderr are merged."""

    def run(self, argv: Sequence[str], cwd: Path | None = None) -> CommandOutcome:
        try:
            done = subprocess.run(
                list(argv),
                cwd=cwd,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                check=False,
            )
        except FileNotFoundError:
            return CommandOutcome(127, f"{argv[0]}: command not found")
        return CommandOutcome(done.returncode, done.stdout)


class KeyringKeychain:  # pragma: no cover - the real Keychain; covered by the live run
    """The Keychain item core reads: service ``claudechestra``, account ``anthropic_api_key``."""

    def has_api_key(self) -> bool:
        return bool(keyring.get_password(KEYCHAIN_SERVICE, KEYCHAIN_ACCOUNT))

    def set_api_key(self, value: str) -> None:
        keyring.set_password(KEYCHAIN_SERVICE, KEYCHAIN_ACCOUNT, value)


class TyperPrompter:
    """Questions on the terminal."""

    def ask(self, question: str, default: str | None = None) -> str:
        return str(typer.prompt(question, default=default))

    def secret(self, question: str) -> str:
        return str(typer.prompt(question, hide_input=True))

    def confirm(self, question: str, default: bool) -> bool:
        return typer.confirm(question, default=default)
