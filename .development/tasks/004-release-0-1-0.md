# 004 — Release 0.1.0

## Context

Tasks 001-003 are merged into `develop`:
- the tooling;
- the README and user docs;
- `claudechestra-setup`.

`main` still holds only the stub README from the repo's creation. GitHub shows `main` by default, so visitors see the stub. And the documented install line, `uvx --from git+https://github.com/skvoter/claudechestra@main claudechestra-setup`, fails: `main` has no package.

The owner asked for the release on 2026-12-11. The process is the same as monitoring's (task 011/013) and core's:
- a release branch;
- then `develop` → `main` with a merge commit;
- then an annotated tag on `main`.

Nothing is committed to `main` directly.

## Reasoning

- **0.1.0:** the first release of `claudechestra-setup` and the docs.
- **A `CHANGELOG.md`.** Getting started says release notes are in each repo's `CHANGELOG.md`, so this repo needs one too.
- **`develop` continues as `0.1.1.dev0`.**

## Implementation

### On a branch `004-release-0-1-0` from `develop`

1. `pyproject.toml`: `version = "0.1.0"`, then `uv lock` and `make install`.
2. `CHANGELOG.md`: `## 0.1.0 — 2026-12-11` (the docs, the setup tool and its options, what it installs, its requirements).
3. `make check`, `make test-integration`. Open a PR into `develop`.

### Release

4. A PR `develop` → `main` titled `Release 0.1.0`, with the changelog section as the body. Merge it with a merge commit after CI.
5. On `main`: `git tag -a v0.1.0 -m "claudechestra 0.1.0"`, push the tag, then `gh release create v0.1.0` with the changelog section as notes.
6. Back on `develop`: bump to `0.1.1.dev0` with `uv lock`, in a small PR.

### Check

- `uvx --refresh --from git+https://github.com/skvoter/claudechestra@main claudechestra-setup --dry-run --yes ...` runs from `main` and prints the plan.
- The GitHub repo page shows the new README.
- The release "Source code" archive contains no `.development/`. That holds only for the sdist; GitHub's archive includes every tracked file, as in the other repos. Check what the other repos do and match it.

### Specs (`claudechestra-develop`)

- `specs/README.md`, the `claudechestra` row: "released 0.1.0 (tag `v0.1.0`)".

## Acceptance criteria

- Tag `v0.1.0` is on `main`, the GitHub release exists, and the `uvx …@main` line works.
- `develop` is `0.1.1.dev0`, and the specs are updated.

## Out of scope

- launchd in setup (the next task, after a core change).
- Any code change beyond the version and changelog.

## Open questions

None.
