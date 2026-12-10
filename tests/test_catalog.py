import pytest
from pydantic import ValidationError

from claudechestra_setup.catalog import Catalog, Entry, load_catalog

CORE = """
[core]
id = "core"
name = "claudechestra-core"
repo = "skvoter/claudechestra-core"
ref = "main"
description = "The daemon"

[monitoring]
id = "monitoring"
name = "claudechestra-monitoring"
repo = "skvoter/claudechestra-monitoring"
ref = "main"
description = "Dashboard"
"""


def module(
    id_: str = "audio_mastering",
    repo: str = "skvoter/claudechestra-audio-mastering",
    ref: str = "main",
) -> str:
    return f"""
[[modules]]
id = "{id_}"
name = "claudechestra-audio-mastering"
repo = "{repo}"
ref = "{ref}"
description = "Master bounces"
system_requirements = ["ffmpeg"]
"""


def test_packaged_catalog_loads() -> None:
    catalog = load_catalog()

    assert catalog.core.name == "claudechestra-core"
    assert catalog.monitoring.name == "claudechestra-monitoring"


def test_modules_default_to_empty() -> None:
    assert load_catalog(CORE).modules == []


def test_requirement_is_a_git_url_at_the_ref() -> None:
    catalog = load_catalog(CORE + module(ref="v0.1.0"))

    assert catalog.core.requirement() == (
        "claudechestra-core @ git+https://github.com/skvoter/claudechestra-core@main"
    )
    assert catalog.modules[0].requirement() == (
        "claudechestra-audio-mastering @ "
        "git+https://github.com/skvoter/claudechestra-audio-mastering@v0.1.0"
    )
    assert catalog.modules[0].system_requirements == ["ffmpeg"]


def test_module_lookup_by_id() -> None:
    catalog = load_catalog(CORE + module())

    assert catalog.module("audio_mastering").name == "claudechestra-audio-mastering"
    with pytest.raises(KeyError):
        catalog.module("video")


@pytest.mark.parametrize(
    "text",
    [
        pytest.param(CORE + module() + module(), id="duplicate-id"),
        pytest.param(CORE + module(id_="Audio-Mastering"), id="bad-id"),
        pytest.param(CORE + module(repo="someone/claudechestra-x"), id="third-party-repo"),
        pytest.param(CORE + module(ref="develop"), id="ref-not-main-or-tag"),
        pytest.param(CORE + module(ref="v1.2"), id="ref-short-tag"),
    ],
)
def test_invalid_catalogs_are_rejected(text: str) -> None:
    with pytest.raises(ValidationError):
        load_catalog(text)


def test_models_are_frozen() -> None:
    entry = load_catalog(CORE).core
    assert isinstance(entry, Entry)
    with pytest.raises(ValidationError):
        entry.ref = "v9.9.9"  # type: ignore[misc]
    assert isinstance(load_catalog(CORE), Catalog)
