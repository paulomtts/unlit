# 02.1.1 arch: project-owned profile with an acceptance tier — spec

Card `03f46c91`, story 1 (Foundations) of phase 02. Parent design:
`docs/superpowers/specs/2026-11-28-phase-02-board-design.md` (cited below as *design*, by section and line).

## Intent

Give the project its own architecture profile, a copy of the bundled `cli` profile with exactly one addition:
an `acceptance` test tier. Prove the tier works with the first acceptance tests, for the three `profile`
commands, which closes phase 01's gap: no test today asserts a command's exit code through the real wiring
(rendering tests may not assert exit codes, `docs/project/testing.md` section 3.3).

## Inherited constraints

| Constraint | Source |
|---|---|
| The acceptance tier is the *one* approved profile change; no baseline, no dropped guard, no part made untested | design, Anti-goals, l. 57-59 |
| The tier proves a command end to end, "through the real wiring"; it needs a project-owned profile, limited to this one tier; `profile check` must call the copy "no looser than cli" and `check --strict` stays clean | design, Approaches, l. 89 |
| Nothing is loosened; xarch reports the copy as no looser | design, Calls to review 5, l. 204-205 |
| Each subtask is verified alone by `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict` | design, Constraints, l. 67-71 |
| No `#` comments in `unlit/` or `tests/`; tests sit in the tier their folder gives them | design, Constraints, l. 65-66 |
| No new runtime dependency | design, Constraints, l. 72 |
| Each command gets rendering tests *and* acceptance tests | design, Tests, l. 165-166 |
| Story 1 includes "acceptance tests for the `profile` commands (closing phase 01's exit-code gap)" | design, The stories, l. 175-177 |
| Do not edit `tests/architecture/test_rules.py`; do not loosen `imports.may`, `imports.libraries`, `uses.never` | `AGENTS.md`, "What not to do" |

Parity with `brd` (card rule: output, `error.type`, exit codes equal `brd`'s) does not bite here: `brd` has no
`profile` command. The behaviour to pin is unlit's own, as it stands at HEAD 3efb727
(`unlit/cli/commands/profile.py:34-72`, `unlit/cli/terminal.py:7-18`).

## Required outcome

### 1. The profile copy

- `uv run xarch profile new unlit --from cli` is run once from the repository root. It writes
  `architecture/unlit/` (`unlit.yaml` with `based_on: cli`, plus `cli.md`, `testing.md`, `agents.md`,
  `lint.toml`, `docs/`, `examples/`). These generated files are committed as written, except for the
  single edit in 2.
- `pyproject.toml` `[tool.xarch]` reads `profile = "architecture/unlit/unlit.yaml"` (today `"cli"`,
  `pyproject.toml:113`); `app = "unlit"` is unchanged.

### 2. The acceptance tier — the only profile edit

Under `tiers:` in `architecture/unlit/unlit.yaml`, a new entry `acceptance`, placed after `rendering` and
before `guard` (tier order is the litmus order and the section numbering of `testing.md`). It must have:

| Key | Required value / content |
|---|---|
| `proves` | a whole command works through the real wiring: arguments in, output and exit code out |
| `litmus` | a question in the style of the others: does it build the app with `bootstrap/`, run one command with its arguments, and assert the parsed output *and* the exit code? If it injects a fake controller it is a rendering test; if it calls a controller directly it is an integration test |
| `folder` | `acceptance` (so the tier is `tests/acceptance/`) |
| `imports.may` | `[parts.bootstrap]` and nothing else |
| `docs.subject` | a command, through `bootstrap/` |
| `docs.may_touch` | the app built by `bootstrap/`, a temporary folder for every path a command reads or writes |
| `docs.one_file_per` | command group |
| `docs.cases_from` | a table of arguments and the expected envelope and exit code, a row for every success and every failure the command reports |
| `docs.data` | files written into `tmp_path` by the test; never the repository's own files |

`docs.one_file_per`, `docs.cases_from`, `docs.data` are required by xarch's doc generation (without them
`xarch init` fails with "tier 'acceptance' has no `one_file_per`"). Do **not** give
`docs.example` or `docs.helpers`: they are looked up in the folders of `docs.examples` (the profile's vendored
snippets), not in the project's `tests/`, so naming `tests/acceptance/...` makes the profile fail to load
("no file ... in any folder of docs.examples"), and adding a snippet under `examples/` would be a second change.

No other key of the profile changes: not `parts`, `guards`, `fakes`, `files`, `placement`, any other tier,
nor the generated `cli.md`/`testing.md` templates.

Observable checks:

- `uv run xarch profile check architecture/unlit/unlit.yaml` exits 0, reports the profile valid and **no
  looser than `cli`**, with the only difference listed being tier `acceptance`.
- An acceptance test that imports anything other than `unlit.bootstrap...` (e.g. `unlit.cli...`, a module's
  `contract`) is reported by `xarch check` as a `tiers` violation (verified once by hand during
  implementation; not committed).

### 3. Lint scope for the vendored profile files

After step 1, `uv run ruff check` reports ~154 errors, all inside `architecture/unlit/examples/*.py`
(they are xarch's illustrative snippets, not project code). Required: `ruff.toml` gets, at top level
before `[lint]`, `extend-exclude = ["architecture/unlit"]`. The pattern must be the full
`architecture/unlit`, never the bare `architecture`, which would also exclude `tests/architecture/`.
This is a lint-config change and is reported to the maintainer in the hand-off (see *Flagged*).

### 4. `docs/project/testing.md`

Regenerated from the new profile, not hand-edited: delete the file, run `uv run xarch init` (it reads the
profile from `pyproject.toml`, writes only missing files, never overwrites). Expected diff: the index
gains `3.4 acceptance` (guard becomes `3.5`); rows for `acceptance` in the tables of sections 1, 5.1
and 7; a `3.4 acceptance` litmus block. Section 2 keeps its `<command>` placeholder as today. The template's
fixed text stays as generated even where it does not mention the new tier (section 4 has no acceptance example;
section 1 still says `bootstrap/` has no test of its own, which comes from `parts`): do not hand-edit it.

`docs/project/architecture.md`: regenerate it the same way into a scratch copy and compare; if it differs
from the committed one, commit the regenerated file too; if not, leave it.

### 5. The first acceptance tests

Files: `tests/acceptance/__init__.py` (empty; the other test folders that mirror code are packages, and it keeps
later files here from clashing with same-named test files elsewhere), `tests/acceptance/conftest.py` (a client fixture only, per `testing.md` 8.3: it builds the
app with `unlit.bootstrap.app.build_app()` and returns a callable that runs
`typer.testing.CliRunner().invoke(app.cli, args, obj=app)`), `tests/acceptance/test_profile.py`.

Every scenario parses the command's stdout as JSON and asserts the envelope (`ok`, and `data` or
`error.type`) and the exit code. Every path argument points into `tmp_path`: the defaults (`./unlit.toml`,
`.`) would hit the repository's real `unlit.toml`.

| id (sentence) | args | exit | envelope |
|---|---|---|---|
| explaining every key lists the keys | `profile explain` | 0 | `ok: true`, `data.keys` non-empty, each with `name` |
| explaining one key lists only that key | `profile explain run.isolation` | 0 | `ok: true`, `data.keys` has one entry named `run.isolation` |
| explaining an unknown key fails | `profile explain colour` | 1 | `ok: false`, `error.type == "UnknownKey"` |
| a valid file is checked and found | `profile check <tmp>/unlit.toml` (valid content) | 0 | `ok: true`, `data.found is True`, `data.profile` present |
| a folder is read as its profile file | `profile check <tmp>` (holding a valid `unlit.toml`) | 0 | `ok: true`, `data.path` ends in `unlit.toml` |
| a missing file is checked as the defaults | `profile check <tmp>/absent.toml` | 0 | `ok: true`, `data.found is False` |
| an unknown key in the file fails the check | `profile check <tmp>/unlit.toml` (unknown key) | 1 | `ok: false`, `error.type == "ProfileInvalid"`, `error.problems[0].key` is that key |
| a file that is not TOML fails the check | `profile check <tmp>/unlit.toml` (broken TOML) | 1 | `ok: false`, `error.type == "ProfileUnreadable"` |
| a new profile is written | `profile new <tmp>` | 0 | `ok: true`, `data.path` is `<tmp>/unlit.toml`, the file exists afterwards |
| a second new profile keeps the first | `profile new <tmp>` twice | 1 on the 2nd | `ok: false`, `error.type == "ProfileExists"`, file content unchanged |
| a new profile into a missing folder fails | `profile new <tmp>/nope` | 1 | `ok: false`, `error.type == "ProfileUnwritable"` |
| pretty output is the same envelope, indented | `profile check <tmp>/absent.toml --pretty` | 0 | output spans more than one line and parses to the same document as without `--pretty` |

"A missing file" is a success, not a failure: that is today's behaviour (`Checked(found=False)`), and the
test pins it.

Tier of every test above: **acceptance**, because each runs one whole command through `build_app()` and
asserts exit code plus output; no fake, no mock. The existing rendering tests in
`tests/cli/commands/test_profile.py` stay as they are.

### Gates

All three pass with this change alone: `uv run pytest -q`, `uv run ruff check`,
`uv run xarch check --strict`; plus `uv run xarch profile check architecture/unlit/unlit.yaml` as in 2.

## Error paths

| Condition | Required behaviour |
|---|---|
| `profile new` / `check` / `explain` failure variant | one JSON line `{"ok": false, "error": {"type", "message", ...}}` on stdout, exit 1 |
| success | one JSON line `{"ok": true, "data": ...}`, exit 0 |
| an acceptance test imports outside `bootstrap/` | `xarch check` reports a `tiers` violation |
| the tier misses a required `docs.*` key | `xarch init` refuses; the tier as specified has them all |

## Out of scope

- Any other profile key or any loosening (design l. 57-59).
- `build_app(settings)`, the clock and id ports, the SQLite client, store location, first migration:
  sibling subtasks of story 1 (design l. 175-176). Do not change `unlit/bootstrap/app.py`, including its
  re-registration of `profile` on the module-level `root.app` on each call (harmless to results).
- Any board code or board acceptance test (stories 2-7).
- Usage errors from Typer (exit 2), `--version`, help text.
- CI workflow, wheel contents, `uv tool install`, `~/.local`.
- Changing any behaviour of the `profile` commands; this subtask only pins it.

## Flagged for the maintainer

- `ruff.toml` gains `extend-exclude = ["architecture/unlit"]`: the generated profile ships example
  snippets that are not lint-clean, and the card fixes the `profile new` invocation. Alternative the
  maintainer could prefer: delete `architecture/unlit/examples/` and the profile's references to it —
  rejected here because it edits the profile beyond the one tier.

## For the planner

One task is enough or two at most (a reviewer could reject the tier/docs edit separately from the tests,
but the tests cannot pass `--strict` without the tier).
Recommended: Task 1 = profile copy + pyproject + ruff exclude + tier + regenerated docs, gated by
`profile check` and the three gates; Task 2 = acceptance tests. Use `uv run xarch where tests/acceptance/test_profile.py`
before creating the files. Table tests: `@pytest.mark.parametrize("args, code, expected", [pytest.param(..., id="...")])`,
csv names, list rows (`ruff.toml` flake8-pytest-style). A scenario that needs a pre-existing file (check of a valid or
broken file, new twice) may be its own named test if it does not fit the table cleanly.
