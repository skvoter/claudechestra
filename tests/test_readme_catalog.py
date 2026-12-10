"""The catalog is the one source of what setup installs; the README must list all of it."""

import re
from pathlib import Path

from claudechestra_setup.catalog import load_catalog

README = Path(__file__).resolve().parent.parent / "README.md"


def readme_repo_table() -> str:
    text = README.read_text(encoding="utf-8")
    section = text.split("## Repositories", 1)[1].split("\n## ", 1)[0]
    return "\n".join(line for line in section.splitlines() if line.startswith("|"))


def test_every_catalog_repo_is_in_the_readme_repo_table() -> None:
    catalog = load_catalog()
    table = readme_repo_table()

    for entry in [catalog.core, catalog.monitoring, *catalog.modules]:
        link = f"(https://github.com/{entry.repo})"
        assert re.search(re.escape(link), table), f"{entry.repo} missing from README table"
