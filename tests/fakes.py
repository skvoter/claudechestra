"""In-memory fakes for the ports in ``claudechestra_setup.ports``."""

from collections.abc import Sequence
from dataclasses import dataclass, field
from pathlib import Path

from claudechestra_setup.ports import CommandOutcome


@dataclass
class FakeRunner:
    """Records every call; returns scripted outcomes for argv prefixes (default: success)."""

    outcomes: dict[tuple[str, ...], CommandOutcome] = field(default_factory=dict)
    calls: list[tuple[tuple[str, ...], Path | None]] = field(default_factory=list)

    def run(self, argv: Sequence[str], cwd: Path | None = None) -> CommandOutcome:
        args = tuple(argv)
        self.calls.append((args, cwd))
        for prefix, outcome in self.outcomes.items():
            if args[: len(prefix)] == prefix:
                return outcome
        return CommandOutcome(0, "")

    def argvs(self) -> list[tuple[str, ...]]:
        return [argv for argv, _ in self.calls]


@dataclass
class FakeKeychain:
    key: str | None = None

    def has_api_key(self) -> bool:
        return self.key is not None

    def set_api_key(self, value: str) -> None:
        self.key = value


class OutOfAnswersError(AssertionError):
    """The code under test asked more questions than the test scripted."""


@dataclass
class ScriptedPrompter:
    """Answers questions in order; every question asked is recorded."""

    answers: list[str | bool] = field(default_factory=list)
    asked: list[str] = field(default_factory=list)

    def _next(self, question: str) -> str | bool:
        self.asked.append(question)
        if not self.answers:
            raise OutOfAnswersError(f"unexpected question: {question}")
        return self.answers.pop(0)

    def ask(self, question: str, default: str | None = None) -> str:
        answer = self._next(question)
        assert isinstance(answer, str)
        return answer or (default or "")

    def secret(self, question: str) -> str:
        answer = self._next(question)
        assert isinstance(answer, str)
        return answer

    def confirm(self, question: str, default: bool) -> bool:
        answer = self._next(question)
        assert isinstance(answer, bool)
        return answer
