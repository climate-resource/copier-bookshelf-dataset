---
name: new-bookshelf-volume
description: >-
  Grill someone about a dataset until every decision for its Bookshelf volume is settled,
  then scaffold the feedstock and create the volume.
  Use when adding a dataset to the Bookshelf, starting a feedstock, or creating a volume.
---

# New Bookshelf volume

A **volume** is one dataset on the Bookshelf.
It holds a **book** per upstream version, and each book holds **resources**.
A **feedstock** is the repository whose recipe (`bookshelf.yaml`) and build file (`build.py`) produce the books.

This skill grills the person who wants the volume until the recipe is decided, then builds the feedstock.
Read the [recipe format](https://github.com/climate-resource/bookshelf/blob/main/docs/explanation/recipe-format.md)
before the first round, because it is the reference for every field below.
The [README](https://github.com/climate-resource/copier-bookshelf-dataset/blob/main/README.md)
of this template is the reference for scaffolding and publishing.

## 1. Find the facts

Facts are yours to find and decisions are the person's.
Before the first question, look up:

- Whether the dataset is on the Bookshelf already,
  with `uvx bookshelf search <terms>` and `gh repo list climate-resource --topic bookshelf-feedstock`.
- The upstream landing page, publisher, authors, licence, citation, DOI, release history and download URLs.

Done when you can say whether a volume or feedstock already covers the dataset,
and hold a sourced proposal or "not found" for each upstream fact.

## 2. Grill

Work the design tree below in rounds.
The **frontier** is every decision whose prerequisites are settled.
Ask the frontier in one round, at most four questions,
using the host's question tool when there is one.
Put your recommendation first, built from the facts you found, with its trade-off in one sentence.
Wait for the answers, look up any new fact they raise, recompute the frontier and ask the next round.

The design tree:

1. **Home.** A new repository, or an extra recipe in an existing feedstock.
2. **Slug.** `volume.name`, lowercase and hyphenated.
   It is permanent once the volume exists, and a new repository is named `bookshelf-<slug>`.
3. **Scope.** What the volume holds and leaves out, its title and description,
   and whether it splits into several volumes (`extra_recipes`).
4. **Credit.** `authors` made the data upstream and `maintainers` run this feedstock.
   Also the publisher, citation, and the methodology and documentation URLs.
5. **Books.** Which upstream versions become books, and which one to build first.
   Each takes a quoted `version:` in upstream's own naming, with its release date, DOI and release URL.
6. **Licence.** Every book states its own `license`.
   `bookshelf volume create` also takes one SPDX identifier, and it is fixed after that.
7. **Inputs.** For every file the build reads, its `type` and where it comes from:
   - `uri:` with `sha256` for a stable public URL, which is the preferred source.
   - `path:` for a small file checked into the feedstock.
   - `bookshelf upload` and its `bookshelf://sha256/...` address for an embargoed or oversized file.
   - `bookshelf://<volume>/<version>_e<edition>/<entry>` for a published book, pinned to an edition.
8. **Outputs.** Every resource the build writes: its name, its `type`, and its shape
   (what a row is, which columns, and for a timeseries the variables, units and regions).
9. **Visibility.** `hidden`, `org` or `public` for the books, any resource that differs, and when an embargo lifts.
10. **Discovery.** `keywords`, `update_cadence`, `intended_uses` and `limitations`.

A branch closes as "not applicable" only when the person says so.
Done when the frontier is empty: every branch holds a decided answer the person gave or confirmed.

## 3. Confirm the plan

Show the decisions as:

- The copier answers: `dataset_name`, `dataset_name_human`, `dataset_description` and `extra_recipes`.
- The full draft `bookshelf.yaml`.
- An outline of `build.py`: what it reads, each transformation, and what it writes.
- The `bookshelf volume create` command.

Wait for the person to confirm.
A change sends the affected branches back to step 2.

## 4. Build it

1. Scaffold.
   For a new repository, run `uvx copier copy` with the confirmed answers, then `make initial-setup`.
   For an existing feedstock, run `uvx copier update --defaults -d 'extra_recipes=[...]'` there.
   The answer replaces the whole list, so it names the volumes already there as well as the new one.
2. Write the recipe and the build file, and remove the example `inputs/`.
   Done when `make run VERSION=<first version>` validates a bundle holding exactly the outputs decided in step 2.
3. Publish, asking the person before each step, because each one leaves the machine:
   - Create `climate-resource/bookshelf-<slug>` with `gh`, push, and add the `bookshelf-feedstock` topic.
   - Ask an org admin to install the Bookshelf GitHub App and set the repository rules from the README.
   - Check the slug once more, then run `uv run bookshelf volume create` after `uv run bookshelf auth login`.
     Deleting a volume needs ADMIN, so a mistaken slug is hard to remove.
   - Commit the recipe and build file on a branch and open a pull request, which uploads a preview.

Done when the pull request's `Bookshelf / validate publication` check passes,
or the person chooses to stop at a named step.
