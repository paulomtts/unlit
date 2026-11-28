# Phase 01: Scaffold — design

Date: 2026-11-28. Status: approved 2026-11-28; item 1.5 amended the same day. Roadmap: `docs/roadmap.html`, phase 01.

**(decided)** marks the maintainer's choices. **(call)** marks the author's, open to overrule.

## Intent

Create the `unlit` repository in the shape every later phase builds in, with the two things the
port needs before it can start: the repository profile (`unlit.toml`) and the written board
contract the engine will be built against. No code from `brd` or `agent-manager` is ported here.

## Done when

`unlit --version` runs from a fresh install, `xarch check` is clean, and an `unlit.toml` in a
repository is read and validated.

## Goals

1. A repository `am` can drive in wave 2: it has a default branch, a test suite and a
   verification suite that pass.
2. `unlit.toml` has a written format and a loader that refuses what it does not understand.
3. The board contract is written down, so phase 03 can start beside phase 02.

## Non-goals

- Porting any board or engine behaviour.
- A project-owned xarch profile. The bundled `cli` profile is used as it is; a copy is made in
  phase 03, the day a test needs a tier it lacks (roadmap item 3.6). **(decided)**
- Workflow shape or roles in the profile. Settings only. **(decided)**
- Publishing to PyPI.

## Anti-goals

- Profile keys invented ahead of a consumer. Version 1 holds only settings `am` already has.
- A loader that silently ignores a misspelled key.
- Loosening the xarch profile, a baseline or the guard test to get a green check.

## Constraints

- Python 3.13, because xarch needs it and must be a dev dependency of the project (its guard
  test runs `python -m xarch` with the project's interpreter).
- `xarch init --profile cli --app unlit` produces a flat `unlit/` package (not `src/`), a guard
  test, `AGENTS.md`, `ruff.toml` and `docs/project/`. Tried in a scratch folder: `xarch check`
  passes on the result.
- The bundled profile's tiers are unit, integration, rendering and guard. Its pure parts may not
  read the clock, the environment or the working directory.
- `docs/roadmap.html` already exists in the folder and must be kept.

## Approaches

Profile file, three considered:

| | Verdict |
|---|---|
| **`unlit.toml` at the repository root** | **Chosen (decided).** Works in any repository, Python or not; TOML is read by the standard library. |
| `[tool.unlit]` in `pyproject.toml` | Familiar from xarch, but exists only in Python projects. |
| `.unlit/profile.yaml` | Matches rulegraph, but adds a YAML dependency and a hidden folder. |

Architecture: the bundled `cli` profile as it is, over a hand-made layout or `am`'s own layering
document. **(decided)**

## The four items

### 1.1 Repository

- `~/Code/unlit`, git, default branch `main`. **(call)**
- Private GitHub repository `paulomtts/unlit`. **(decided)**
- `xarch init --profile cli --app unlit`; package `unlit`, MIT, build backend and layout as
  xarch and rulegraph use. **(call)**
- Dev dependencies: pytest, ruff, xarch pinned to a released tag.
- CI on push: tests, `ruff check`, `xarch check`. **(call)**
- The verification suite later runs will use is those same three commands, and it goes into the
  repository's own `unlit.toml`.

### 1.3 Repository profile

`unlit.toml`, version 1. Every key is optional; each maps to a setting `am` has today.
**(call, key names)**

```toml
version = 1

[run]
base_branch = "main"      # default: the repository's default branch
max_concurrent = 4        # stories at once
isolation = "auto"        # the values am accepts today

[verify]
commands = ["uv run pytest", "uv run ruff check"]   # run in order; a run without any refuses, as today

[harness]
timeout = 1800            # seconds per agent attempt
[harness.timeouts]        # per agent phase
implement = 5400

[docs]
specs = "docs/superpowers/specs"
plans = "docs/superpowers/plans"
```

- Precedence, for phase 03 to honour: a flag beats the profile, the profile beats the built-in
  default. What differs per run stays a flag: the card, story or milestone, the branch prefix,
  dry run, detach.
- Unknown keys, wrong types and out-of-range values are refused, each with the key's name and
  what is accepted. An absent file is not an error: defaults apply.
- Commands: `unlit profile check [PATH]`, `unlit profile explain [KEY]`, and `unlit profile new`,
  which writes a starter file and never overwrites. **(call: `new` included because phase 04
  needs one in every repository)**
- In this phase nothing consumes the values. The loader and its validation are the deliverable.
- Amended after the whole-branch review **(decided)**: phase names under `[harness.timeouts]` are
  held to the eight `am` has today (`explore`, `spec`, `validate_spec`, `plan`, `validate_plan`,
  `implement`, `review`, `resolve`), so a misspelled one is refused; and `unlit profile new` takes
  a FOLDER and always writes `unlit.toml` inside it. `check` still takes a file or a folder.

### 1.4 Entry points and output

- `unlit` and `un` are the same command. **(decided)**
- Output is JSON by default in the shape brd and am share, `{"ok": true, "data": ...}` and
  `{"ok": false, "error": {"type", "message"}}`, with `--pretty` for people. **(call)**
- `unlit --version`.

### 1.5 Board contract

Amended after approval. `xarch check` refuses an interface nothing in the app names and a fake no
test names (tried in a scratch folder), and nothing uses the board until phase 03. So this phase
delivers the contract as a document, and the code lands with its first user. **(decided)**

- `docs/project/board-contract.md`: the six operations `am` uses today (show a card, a card's
  tree, the root cards, set a status, add a comment, list comments), each with its inputs, what
  it returns and when it fails, plus the one error type they raise and the fields of a card and
  of a comment the engine reads.
- Taken from `agent-manager`'s `board.py` and its test `FakeBoard`, not invented.
- Found while writing it: the engine also takes the board's write lock itself (comments flush,
  status rollup), so the contract is the six operations plus that lock.
- The interface and its in-memory fake are roadmap item 3.7. Connecting the engine to the ported
  board is item 4.4.

## How it is built

In one session, not through `am`: the repository `am` needs is what 1.1 creates. Item 1.1
first, then 1.3, 1.4 and 1.5 side by side, each test-first.

## Left to the builder

- Which part of the profile each file belongs to: `xarch where` decides.
- The exact xarch tag to pin.
- The accepted values and bounds of each key, taken from `am`'s current checks.
- Wording of refusals and of `profile explain`.
