import tomllib
from pathlib import Path

import pytest

from claudechestra_setup.plan import (
    config_text,
    enabled_modules,
    home_pyproject,
    missing_enabled,
    unknown_modules,
)
from tests.catalogs import catalog_with_module

CORE = "claudechestra-core @ git+https://github.com/skvoter/claudechestra-core@main"
AUDIO = (
    "claudechestra-audio-mastering @ "
    "git+https://github.com/skvoter/claudechestra-audio-mastering@main"
)
MONITORING = (
    "claudechestra-monitoring @ git+https://github.com/skvoter/claudechestra-monitoring@main"
)


def deps(text: str) -> list[str]:
    data = tomllib.loads(text)
    assert data["tool"]["uv"]["package"] is False
    assert data["project"]["requires-python"] == ">=3.12"
    return list(data["project"]["dependencies"])


@pytest.mark.parametrize(
    ("module_ids", "monitoring", "expected"),
    [
        pytest.param([], False, [CORE], id="core-only"),
        pytest.param(["audio_mastering"], False, [CORE, AUDIO], id="core-and-module"),
        pytest.param(["audio_mastering"], True, [CORE, AUDIO, MONITORING], id="everything"),
    ],
)
def test_home_pyproject_lists_the_selected_requirements(
    module_ids: list[str], monitoring: bool, expected: list[str]
) -> None:
    text = home_pyproject(catalog_with_module(), module_ids, monitoring=monitoring)

    assert deps(text) == expected
    assert text.startswith("# Managed by claudechestra-setup")


def test_home_pyproject_is_stable_for_the_same_selection() -> None:
    catalog = catalog_with_module()

    assert home_pyproject(catalog, ["audio_mastering"], monitoring=True) == home_pyproject(
        catalog, ["audio_mastering"], monitoring=True
    )


@pytest.mark.parametrize("vault", ["~/Vault", '/Users/me/My "Notes" Vault', "/Users/me/Заметки"])
def test_config_text_round_trips(vault: str) -> None:
    data = tomllib.loads(config_text(Path(vault), ["notes", "audio_mastering"]))

    assert data == {"vault": vault, "enabled_modules": ["notes", "audio_mastering"]}


def test_enabled_modules_always_start_with_notes() -> None:
    assert enabled_modules([]) == ["notes"]
    assert enabled_modules(["audio_mastering"]) == ["notes", "audio_mastering"]


def test_unknown_modules_are_reported_in_order() -> None:
    assert unknown_modules(catalog_with_module(), ["video", "audio_mastering", "pa"]) == [
        "video",
        "pa",
    ]


def test_missing_enabled_compares_with_an_existing_config() -> None:
    existing = 'vault = "~/Vault"\nenabled_modules = ["notes"]\n'

    assert missing_enabled(existing, ["notes", "audio_mastering"]) == ["audio_mastering"]
    assert missing_enabled('vault = "~/V"\n', ["notes"]) == ["notes"]
    assert missing_enabled("not = [valid toml", ["notes"]) == ["notes"]


def test_vault_from_config_reads_the_vault_setting() -> None:
    from claudechestra_setup.plan import vault_from_config

    assert vault_from_config('vault = "~/Notes"\n') == "~/Notes"
    assert vault_from_config('enabled_modules = ["notes"]\n') is None
    assert vault_from_config("vault = [broken") is None
