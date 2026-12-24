"""Tests for the script that records a batch of targets."""

import importlib.util
import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest
from conftest import ACTION

SPEC = importlib.util.spec_from_file_location(
    "preview_inputs", ACTION / "preview_inputs.py"
)
assert SPEC is not None and SPEC.loader is not None
PREVIEW_INPUTS = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(PREVIEW_INPUTS)

TARGETS = [
    {"recipe": "one.yaml", "volume": "one", "version": "v1"},
    {"recipe": "two.yaml", "volume": "two", "version": "v1"},
    {"recipe": "two.yaml", "volume": "two", "version": "v2"},
]

# Stands in for `uv run bookshelf`, and fails the `<stage> <volume>` named in FAIL.
UV = """#!/usr/bin/env bash
set -euo pipefail
stage="$3"
if [[ "${stage}" == record ]]; then
  [[ "$4 $6 $8 ${10} ${11}" == "--recipe --version --bundle --force --json" ]]
  bundle="$9"
  mkdir -p "${bundle}"
else
  bundle="$4"
  [[ -d "${bundle}" ]]
fi
[[ "${bundle}" != *"${FAIL#* }-v1/v1" || "${stage}" != "${FAIL% *}" ]]
"""


def run_batch(tmp_path: Path, fail: str) -> subprocess.CompletedProcess[str]:
    """Record the targets the way the action does, against a stand-in SDK."""
    tools = tmp_path / "tools"
    tools.mkdir()
    (tools / "uv").write_text(UV)
    (tools / "uv").chmod(0o755)
    return subprocess.run(
        [
            sys.executable,
            str(ACTION / "record_targets.py"),
            "--targets",
            json.dumps(TARGETS),
            "--bundle",
            "bundle",
        ],
        cwd=tmp_path,
        env={**os.environ, "PATH": f"{tools}:{os.environ['PATH']}", "FAIL": fail},
        capture_output=True,
        text=True,
        check=False,
    )


def outcomes(tmp_path: Path) -> dict[str, Any]:
    """Return the status and reason reported for each target."""
    found = [
        json.loads(path.read_text())
        for path in (tmp_path / "bundle").glob("*/outcome.json")
    ]
    return {
        f"{item['volume']} {item['version']}": (item["status"], item["reason"])
        for item in found
    }


def test_every_target_is_recorded_where_the_preview_looks_for_it(
    tmp_path: Path,
) -> None:
    result = run_batch(tmp_path, fail="none none")

    assert result.returncode == 0, result.stdout + result.stderr
    assert outcomes(tmp_path) == {
        "one v1": ("validated", ""),
        "two v1": ("validated", ""),
        "two v2": ("validated", ""),
    }
    bundles, problems = PREVIEW_INPUTS.resolve(tmp_path / "bundle", TARGETS)
    assert not problems
    assert len(bundles) == len(TARGETS)


@pytest.mark.parametrize("stage", ["record", "validate"])
def test_a_failure_fails_the_job_but_not_the_rest_of_the_batch(
    tmp_path: Path, stage: str
) -> None:
    result = run_batch(tmp_path, fail=f"{stage} one")

    assert result.returncode == 1
    assert f"::error::one: bookshelf {stage} failed for v1" in result.stdout
    assert outcomes(tmp_path) == {
        "one v1": ("failed", f"bookshelf {stage} failed for v1"),
        "two v1": ("validated", ""),
        "two v2": ("validated", ""),
    }
