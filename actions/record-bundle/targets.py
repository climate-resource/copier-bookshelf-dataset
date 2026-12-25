"""List every (volume, version) target the recipes declare, batched into CI jobs."""

import argparse
import hashlib
import json
import os
import sys
from collections import Counter
from collections.abc import Sequence
from pathlib import Path
from typing import Any

# A recipe file, its volume, and the versions it declares in recipe order.
Recipe = tuple[Path, str, Sequence[str]]


def collect_targets(recipes: list[Recipe], version: str = "") -> list[dict[str, str]]:
    """Return one target per book, in recipe order, narrowed to `version` when given."""
    targets = [
        {"recipe": str(path), "volume": volume, "version": book}
        for path, volume, versions in recipes
        for book in versions
        if not version or book == version
    ]

    if not targets:
        raise ValueError("the recipes declare no books, so there is nothing to record")

    # Each target's bundle goes in its own `<volume>-<version>`, so it must be unique.
    names = Counter(f"{target['volume']}-{target['version']}" for target in targets)
    repeated = sorted(name for name, count in names.items() if count > 1)
    if repeated:
        raise ValueError(f"more than one target is named {', '.join(repeated)}")

    return targets


def batch_targets(targets: list[dict[str, str]], jobs: int) -> list[dict[str, Any]]:
    """Share the targets out over at most `jobs` matrix legs.

    A leg's `id` names its artifact and cache, so it depends only on what it records.
    """
    if jobs < 1:
        raise ValueError(f"at least one record job is needed, not {jobs}")

    count = min(jobs, len(targets))
    batches: list[dict[str, Any]] = []
    for index in range(count):
        batch = targets[index::count]
        names = [f"{target['volume']}-{target['version']}" for target in batch]
        if len(batch) == 1:
            name = f"{batch[0]['volume']} {batch[0]['version']}"
            identity = names[0]
        else:
            name = f"batch {index + 1} of {count}"
            digest = hashlib.sha256("\n".join(names).encode()).hexdigest()
            identity = f"batch-{digest[:16]}"
        batches.append({"name": name, "id": identity, "targets": batch})
    return batches


def main() -> None:
    """Write the targets to a file, and their batches to the step outputs."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("recipes", nargs="+", type=Path)
    parser.add_argument("--output", type=Path, default=Path("targets.json"))
    parser.add_argument("--version", default="")
    parser.add_argument("--jobs", type=int, default=16)
    args = parser.parse_args()

    # Only a feedstock's environment has the SDK, so it is imported here.
    from bookshelf.publisher.recipe import load_record_recipe  # noqa: PLC0415

    recipes = []
    for path in args.recipes:
        recipe = load_record_recipe(path)
        recipes.append((path, recipe.volume.name, recipe.versions))

    try:
        targets = collect_targets(recipes, args.version)
        batches = batch_targets(targets, args.jobs)
    except ValueError as error:
        sys.exit(str(error))

    args.output.write_text(json.dumps(targets, indent=2) + "\n")
    with Path(os.environ["GITHUB_OUTPUT"]).open("a") as stream:
        stream.write(f"batches={json.dumps(batches, separators=(',', ':'))}\n")


if __name__ == "__main__":
    main()
