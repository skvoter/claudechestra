"""Offline checks for the README and the user docs: links resolve, nothing points users at
private specs or unreleased branches."""

import re
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
DOCS = ("how-it-works.md", "getting-started.md", "writing-a-module.md")
DOC_FILES = [REPO_ROOT / "README.md", *(REPO_ROOT / "docs" / name for name in DOCS)]

_LINK = re.compile(r"\[[^\]]*\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")
_EXTERNAL = ("http://", "https://", "mailto:")


def relative_links(markdown: str) -> list[str]:
    """Targets of inline markdown links that point inside the repo, without any #fragment."""
    targets = []
    for target in _LINK.findall(markdown):
        if target.startswith(_EXTERNAL) or target.startswith("#"):
            continue
        targets.append(target.split("#", 1)[0])
    return targets


def broken_links(md_file: Path, repo_root: Path) -> list[str]:
    """Relative link targets in ``md_file`` that are missing or resolve outside ``repo_root``."""
    root = repo_root.resolve()
    broken = []
    for target in relative_links(md_file.read_text(encoding="utf-8")):
        resolved = (md_file.parent / target).resolve()
        if not resolved.is_relative_to(root) or not resolved.exists():
            broken.append(target)
    return broken


def test_broken_links_reports_missing_and_escaping_targets(tmp_path: Path) -> None:
    (tmp_path / "docs").mkdir()
    (tmp_path / "LICENSE").write_text("MIT")
    page = tmp_path / "docs" / "page.md"
    page.write_text(
        "[ok](../LICENSE) [anchor ok](../LICENSE#top) [self](#intro) "
        "[web](https://example.com/x) [mail](mailto:a@example.com) "
        "[missing](missing.md) [escape](../../outside.md)\n"
    )

    assert broken_links(page, tmp_path) == ["missing.md", "../../outside.md"]


def test_docs_folder_holds_the_expected_files() -> None:
    assert sorted(p.name for p in (REPO_ROOT / "docs").glob("*.md")) == sorted(DOCS)


@pytest.mark.parametrize("md_file", DOC_FILES, ids=lambda p: p.name)
def test_no_broken_relative_links(md_file: Path) -> None:
    assert broken_links(md_file, REPO_ROOT) == []


@pytest.mark.parametrize("md_file", DOC_FILES, ids=lambda p: p.name)
def test_no_link_to_the_private_specs(md_file: Path) -> None:
    assert "claudechestra-develop" not in md_file.read_text(encoding="utf-8")


@pytest.mark.parametrize("md_file", DOC_FILES, ids=lambda p: p.name)
def test_installs_point_to_releases_not_develop(md_file: Path) -> None:
    text = md_file.read_text(encoding="utf-8")
    assert "@develop" not in text
    assert "--branch develop" not in text
