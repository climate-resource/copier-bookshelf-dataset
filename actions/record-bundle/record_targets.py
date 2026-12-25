"""Record and validate each target of a batch, and write an outcome for every one.

This runs on a bare runner, so it uses nothing beyond the standard library.
The SDK comes from the feedstock's own environment, through `uv run`.
"""

import argparse
import json
import subprocess
import sys
from pathlib import Path

Target = dict[str, str]


def record(target: Target, directory: Path) -> str:
    """Record and validate one target, and return why it failed, or an empty string."""
    version = target["version"]
    bundle = str(directory / version)
    source = ("--recipe", target["recipe"], "--version", version)
    stages = {
        # CI owns the bundle directory, so `--force` replaces whatever is there.
        "record": (*source, "--bundle", bundle, "--force"),
        "validate": (bundle,),
    }
    for stage, arguments in stages.items():
        command = ("uv", "run", "bookshelf", stage, *arguments, "--json")
        if subprocess.run(command, check=False).returncode:  # noqa: S603
            return f"bookshelf {stage} failed for {version}"
    return ""


def record_all(targets: list[Target], bundle: Path) -> list[str]:
    """Record every target, carrying on past a failure, and return the reasons."""
    reasons = []
    for target in targets:
        volume, version = target["volume"], target["version"]
        print(f"::group::{volume} {version}", flush=True)
        # The jobs that read the bundles look for them under this name.
        directory = bundle / f"bookshelf-bundle-{volume}-{version}"
        directory.mkdir(parents=True, exist_ok=True)
        reason = record(target, directory)
        outcome = {
            "volume": volume,
            "version": version,
            "status": "failed" if reason else "validated",
            "reason": reason,
        }
        (directory / "outcome.json").write_text(json.dumps(outcome, indent=2) + "\n")
        print("::endgroup::", flush=True)
        if reason:
            print(f"::error::{volume}: {reason}", flush=True)
            reasons.append(reason)
    return reasons


def main() -> None:
    """Record the batch, and exit non-zero when any target failed."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--targets", type=json.loads, required=True)
    parser.add_argument("--bundle", type=Path, required=True)
    args = parser.parse_args()

    sys.exit(1 if record_all(args.targets, args.bundle) else 0)


if __name__ == "__main__":
    main()
