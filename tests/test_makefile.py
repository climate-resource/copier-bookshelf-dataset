"""Check how the generated Makefile picks the recipe and the book `make run` records."""

import shutil
import subprocess
from pathlib import Path

import pytest
from conftest import CTT_DIR, ENV

MAKEFILE = CTT_DIR / "defaults" / "Makefile"

RECIPE = """\
books:
  - version: "2026v11" # the first book wins
    license: CC-BY-4.0
  - version: "2025v15"
    license: CC-BY-4.0
"""


@pytest.fixture
def feedstock(tmp_path: Path) -> Path:
    """A directory holding the generated Makefile and a recipe with real versions."""
    shutil.copy(MAKEFILE, tmp_path / "Makefile")
    (tmp_path / "bookshelf.yaml").write_text(RECIPE)
    (tmp_path / "bookshelf-second.yaml").write_text(RECIPE.replace("2026v11", "v1.0"))
    return tmp_path


def dry_run(cwd: Path, *arguments: str) -> str:
    """Return the commands `make run` would run, without running them."""
    return subprocess.run(
        ("make", "--dry-run", "run", *arguments),
        cwd=cwd,
        env=ENV,
        check=True,
        capture_output=True,
        text=True,
    ).stdout


def test_run_defaults_to_the_first_book(feedstock: Path) -> None:
    """A bare `make run` follows the recipe once the example book is replaced."""
    commands = dry_run(feedstock)

    assert (
        "--recipe bookshelf.yaml --book 2026v11 --bundle bundle/bookshelf/2026v11"
        in commands
    )


def test_run_takes_another_recipe(feedstock: Path) -> None:
    """An extra volume's books land beside, not on top of, the first volume's."""
    commands = dry_run(feedstock, "RECIPE=bookshelf-second.yaml", "VERSION=2025v15")

    assert "--recipe bookshelf-second.yaml --book 2025v15" in commands
    assert "--bundle bundle/bookshelf-second/2025v15" in commands


def test_run_without_a_version_says_so(feedstock: Path) -> None:
    """A recipe with no quoted version stops before recording anything."""
    (feedstock / "bookshelf.yaml").write_text("books: []\n")

    result = subprocess.run(
        ("make", "run"),
        cwd=feedstock,
        env=ENV,
        check=False,
        capture_output=True,
        text=True,
    )

    assert result.returncode != 0
    assert "No version found in bookshelf.yaml" in result.stderr
