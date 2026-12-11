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
A **feedstock** is the repository whose recipes and build files produce the books.
Each volume has its own recipe: `bookshelf.yaml` for the first, `bookshelf-<slug>.yaml` for any other.

This skill grills the person who wants the volume until the recipe is decided, then builds the feedstock.
Read the [recipe format](https://github.com/climate-resource/bookshelf/blob/main/docs/explanation/recipe-format.md)
on GitHub before the first round, because a local clone may be stale.
It is the reference for every field below.
The [README](https://github.com/climate-resource/copier-bookshelf-dataset/blob/main/README.md)
of this template is the reference for scaffolding and publishing.
[bookshelf-gcp-fossil-co2](https://github.com/climate-resource/bookshelf-gcp-fossil-co2)
is a worked feedstock with two volumes, wide timeseries and checked inputs.

## 1. Find the facts

Facts are yours to find and decisions are the person's.
Before the first question, look up:

- Whether the dataset is on the Bookshelf already.
  Check `uvx bookshelf auth whoami` first, because a search without a login misses org and hidden volumes.
  Then `uvx bookshelf search <terms>`, also with `--keyword`.
- Whether a feedstock covers it, from every `bookshelf-*` repository in `gh repo list climate-resource`,
  because not every feedstock carries the `bookshelf-feedstock` topic.
  Read the recipe and build file of any related feedstock: they set the conventions a new volume follows.
- Every upstream product that fits the request, each with its landing page, publisher, authors, licence,
  citation and DOI.
  Take the citation from the landing page, because citations embedded in files are often stale or empty.
- The release history, with the files each release holds and their download URLs.
  Open a candidate file and check its version and coverage match its landing page,
  because releases get misfiled.

Done when you can say whether a volume or feedstock already covers the dataset,
and hold a sourced proposal or "not found" for each upstream fact.

## 2. Grill

Work the design tree below in rounds.
The **frontier** is every branch whose prerequisites, in brackets, are settled.
Ask the frontier in one round of at most four questions,
using the host's question tool when there is one.
One question may settle a whole branch, so bundle its small decisions rather than leave them out.
Put your recommendation first, built from the facts you found, with its trade-off in one sentence.
Wait for the answers, look up any new fact they raise, recompute the frontier and ask the next round.

The design tree:

1. **Home.** A new repository, or an extra recipe in an existing feedstock.
2. **Scope** (after Home). Which upstream product and what the volume holds and leaves out,
   its title and description, and whether it splits into several volumes.
3. **Slug** (after Scope). `volume.name`, lowercase and hyphenated.
   It is permanent once the volume exists, and a new repository is named `bookshelf-<slug>`.
4. **Credit** (after Scope). `authors` made the data upstream and `maintainers` run this feedstock.
   Also the publisher, citation, and the methodology and documentation URLs.
   `repository_url` is upstream's own code, so leave it out when upstream publishes none.
5. **Books** (after Scope). Which upstream versions become books, in what order, and which one to build first.
   Each takes a quoted `version:` in upstream's own naming, with its release date, DOI and release URL.
   Offer only versions that hold every file the build reads.
6. **Licence** (after Books). Every book states its own `license`.
   `bookshelf volume create` also takes one SPDX identifier, and it is fixed after that.
7. **Inputs** (after Books). For every file the build reads, its `type` and where it comes from:
   - `uri:` with `sha256` for a versioned public URL, which is the preferred source.
     A "latest" link breaks its pin on the next release.
   - `path:` for a small file checked into the feedstock.
   - `bookshelf upload` and its `bookshelf://sha256/...` address for an embargoed or oversized file.
   - `bookshelf://<volume>/<version>_e<edition>/<entry>` for a published book, pinned to an edition.
8. **Outputs** (after Inputs). Every resource the build writes: its name, its `type`
   (`tabular`, `timeseries`, `geospatial`, `document`, `binary`, `figure` or `gridded`), its shape
   (what a row is, which columns, and for a timeseries the variables, units and regions),
   and its own authors and licence, because a resource takes none from its book.
   For a second volume, also whether it gets its own build file.
9. **Visibility** (after Scope). `hidden`, `org` or `public` for the books,
   any resource that differs, and when an embargo lifts.
10. **Discovery** (after Scope). `keywords`, `update_cadence`, `intended_uses` and `limitations`.

A branch closes as "not applicable" only when the person says so.
Done when the frontier is empty: every branch holds a decided answer the person gave or confirmed.

## 3. Confirm the plan

Show the decisions as:

- The copier answers.
  A new repository takes `author`, `author_email`, `dataset_name`, `dataset_name_human`,
  `dataset_description`, `project_url` and `extra_recipes`.
  An extra volume takes only the new `extra_recipes` list.
- The full draft recipe.
- An outline of each build file: what it reads, each transformation, its checks, and what it writes.
- The `bookshelf volume create` command, with `--licence`, `--description`, and a repeated
  `--author` and `--maintainer`.

Keep every text field short, because the platform refuses a `citation` over 2000 characters
and `bookshelf validate` does not catch it.
Cite a long author list as "Lead, A., et al.".

Wait for the person to confirm.
A change sends the affected branches back to step 2.

## 4. Build it

1. Scaffold.
   - For a new repository, run `uvx copier copy --trust --defaults -d <key>=<value> ...` with every answer,
     then `make initial-setup`.
   - For an existing feedstock, create a branch, then run
     `uvx copier update --trust --defaults -d 'extra_recipes=[...]'`.
     The answer replaces the whole list, so it names the volumes already there as well as the new one.
2. Replace the rendered recipe with the confirmed draft.
   The template's example values (its title, `publisher`, `authors`, `raw` resource and `build.py`) all go.
   Write the build file, remove the example `inputs/` from a new repository,
   and add the new volume to the README.
   Download each `uri:` input once and check it is the data rather than an HTML page,
   then pin its `sha256`, preferring a checksum upstream publishes.
   Done when `make run RECIPE=<recipe> VERSION=<version>` validates every decided book and `make checks` passes.
   A validated bundle holds the decided outputs, the input pointers,
   and the executed build file as `.ipynb` and `.html` documents.
3. Publish, asking the person before each step, because each one leaves the machine:
   - For a new repository, create `climate-resource/bookshelf-<slug>` with `gh`, push `main`,
     and add the `bookshelf-feedstock` topic.
     Check that the Bookshelf GitHub App covers it and set the repository rules from the README.
   - Check the slug once more, then run `uv run bookshelf volume create` after `uv run bookshelf auth login`.
     Deleting a volume needs ADMIN, so a mistaken slug is hard to remove.
   - Commit the recipe and build file on a branch and open a pull request, which uploads a preview.

Done when the pull request's `Bookshelf / validate publication` check passes,
or the person chooses to stop at a named step.
