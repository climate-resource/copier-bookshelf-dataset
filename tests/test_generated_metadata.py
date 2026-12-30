"""Tests that answers survive the trip into the generated metadata files.

Answers are free text. They land in TOML, YAML and Markdown, so every one of those
files has to parse and give the answer back unchanged.
"""

import ast
import re
import tomllib

import pytest
import yaml
from conftest import QUESTIONS, Feedstock

TOML_FILES = ("pyproject.toml", "ruff.toml")

# A workflow ships GitHub Actions expressions, which share Jinja's delimiters.
GITHUB_EXPRESSION = re.compile(r"\$\{\{.*?\}\}", re.DOTALL)


@pytest.mark.parametrize("name", TOML_FILES)
def test_generated_toml_parses(feedstock: Feedstock, name: str) -> None:
    """A quote or a colon in an answer must not break the file it lands in."""
    assert tomllib.loads(feedstock.read(name))


def test_generated_recipe_parses_and_round_trips_the_answers(
    feedstock: Feedstock,
) -> None:
    """The recipe carries the answers exactly as they were given."""
    recipe = yaml.safe_load(feedstock.read("bookshelf.yaml"))
    maintainer = {
        "name": feedstock.answers["author"],
        "email": feedstock.answers["author_email"],
    }

    assert recipe["volume"]["name"] == feedstock.answers["dataset_name"]
    assert recipe["volume"]["maintainers"] == [maintainer]
    assert recipe["defaults"]["title"] == feedstock.answers["dataset_name_human"]
    assert recipe["defaults"]["description"] == feedstock.answers["dataset_description"]
    assert "repository_url" not in recipe["defaults"]
    assert recipe["defaults"]["authors"] == [maintainer]
    assert recipe["build"]["notebook"] == "build.py"


def test_generated_workflows_parse(feedstock: Feedstock) -> None:
    """The generated callers are valid YAML with the triggers they claim."""
    workflow = yaml.safe_load(feedstock.read(".github/workflows/feedstock-ci.yaml"))
    assert workflow["jobs"]


def test_only_a_private_feedstock_uses_self_hosted_runners(
    feedstock: Feedstock,
) -> None:
    """A public repository's pull requests must not reach the self-hosted runners."""
    workflow = yaml.safe_load(feedstock.read(".github/workflows/feedstock-ci.yaml"))

    assert workflow["jobs"]["bookshelf"]["with"]["runs-on"] == (
        "${{ github.event.repository.private"
        """ && '["cr-small", "eu"]' || '["ubuntu-latest"]' }}"""
    )


def test_generated_pyproject_round_trips_the_name_and_description(
    feedstock: Feedstock,
) -> None:
    """The package name and description come straight from the answers."""
    project = tomllib.loads(feedstock.read("pyproject.toml"))["project"]

    assert project["name"] == f"bookshelf-{feedstock.answers['dataset_name']}"
    assert project["description"] == feedstock.answers["dataset_description"]


def test_generated_readme_leads_with_the_human_name_and_description(
    feedstock: Feedstock,
) -> None:
    """The README header is the human name, not the machine one."""
    readme = feedstock.read("README.md")

    assert readme.startswith(f"# {feedstock.answers['dataset_name_human']}\n")
    assert feedstock.answers["dataset_description"] in readme


def test_generated_build_file_is_valid_python(feedstock: Feedstock) -> None:
    """The build file is executed by the recorder, so it has to parse."""
    assert ast.parse(feedstock.read("build.py")).body


def test_no_generated_file_carries_unrendered_template_syntax(
    feedstock: Feedstock,
) -> None:
    """A stray delimiter means an answer never reached the generated project."""
    delimiters = ("{{", "}}", "{%", "{#")
    offenders = [
        name
        for name in feedstock.shipped()
        if any(
            delimiter in GITHUB_EXPRESSION.sub("", feedstock.read(name))
            for delimiter in delimiters
        )
    ]

    assert not offenders


def test_answers_file_records_every_question(feedstock: Feedstock) -> None:
    """An update replays the answers, so all but the re-derived ones are recorded."""
    assert set(QUESTIONS) <= set(feedstock.answers)
