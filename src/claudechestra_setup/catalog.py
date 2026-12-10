"""The catalog of official repos setup can install, shipped as ``catalog.toml``."""

import importlib.resources
import tomllib
from typing import Self

from pydantic import BaseModel, ConfigDict, Field, model_validator

_ID = r"^[a-z][a-z0-9_]*$"
_REPO = r"^skvoter/[A-Za-z0-9_.-]+$"
_REF = r"^(main|v\d+\.\d+\.\d+)$"


class Entry(BaseModel):
    """One installable repo: a Python distribution in a GitHub repo, at a ref."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    id: str = Field(pattern=_ID)
    name: str = Field(min_length=1)
    repo: str = Field(pattern=_REPO)
    ref: str = Field(pattern=_REF)
    description: str
    system_requirements: list[str] = Field(default_factory=list)

    def requirement(self) -> str:
        """The PEP 508 requirement uv installs: a git URL at the ref."""
        return f"{self.name} @ git+https://github.com/{self.repo}@{self.ref}"


class Catalog(BaseModel):
    """Core, monitoring and the add-on modules."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    core: Entry
    monitoring: Entry
    modules: list[Entry] = Field(default_factory=list)

    @model_validator(mode="after")
    def _unique_module_ids(self) -> Self:
        ids = [m.id for m in self.modules]
        if len(ids) != len(set(ids)):
            raise ValueError(f"duplicate module ids in {ids}")
        return self

    def module(self, module_id: str) -> Entry:
        """The module with ``module_id``; ``KeyError`` if the catalog has none."""
        for entry in self.modules:
            if entry.id == module_id:
                return entry
        raise KeyError(module_id)


def load_catalog(text: str | None = None) -> Catalog:
    """Parse ``text``, or the packaged ``catalog.toml`` when ``text`` is None."""
    if text is None:
        resource = importlib.resources.files("claudechestra_setup") / "catalog.toml"
        text = resource.read_text(encoding="utf-8")
    return Catalog.model_validate(tomllib.loads(text))
