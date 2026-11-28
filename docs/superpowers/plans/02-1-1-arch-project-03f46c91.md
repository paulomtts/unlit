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

---

# 02.1.1 Project-Owned Profile with an Acceptance Tier — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Give unlit its own xarch profile (a copy of `cli` plus one `acceptance` test tier) and the first acceptance tests, which run the three `profile` commands through `build_app()` and assert output and exit code.

**Architecture:** `xarch profile new` writes the copy to `architecture/unlit/`. We make one edit to it: a new `acceptance` tier whose tests may import only `bootstrap/`. `pyproject.toml` switches to the copy, `ruff.toml` stops linting the vendored example snippets, and `docs/project/testing.md` is regenerated by `xarch init`. Then `tests/acceptance/` gets a `client` fixture built on `unlit.bootstrap.app.build_app()` and one table test file for the `profile` command group.

**Tech Stack:** Python 3.13, uv, typer 0.29 (`typer.testing.CliRunner`), pytest, ruff, xarch v0.4.0.

**Spec:** `docs/superpowers/specs/02-1-1-arch-project-03f46c91.md` (prepended in full above this plan).

## Global Constraints

- The acceptance tier is the *one* approved profile change: no baseline, no dropped guard, no part made untested. No other key of `architecture/unlit/unlit.yaml` changes (`parts`, `guards`, `fakes`, `files`, `placement`, any other tier), and the generated `cli.md`/`testing.md` templates are not edited.
- `uv run xarch profile check architecture/unlit/unlit.yaml` exits 0 and reports `compared: no looser than cli` and `only here: tier acceptance`.
- Every task is verified alone by `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`.
- No `#` comments in `unlit/` or `tests/`. Tests sit in the tier their folder gives them.
- No new runtime dependency.
- Do not edit `tests/architecture/test_rules.py`. Do not loosen `imports.may`, `imports.libraries`, `uses.never`.
- Do not change `unlit/bootstrap/app.py` or any behaviour of the `profile` commands. This subtask only pins behaviour.
- Every path argument in an acceptance test points into `tmp_path`. The defaults (`./unlit.toml`, `.`) would hit the repository's real `unlit.toml`.
- The ruff exclude pattern is exactly `"architecture/unlit"`, never `"architecture"` (that would also exclude `tests/architecture/`).
- Do not hand-edit `docs/project/testing.md`. Regenerate it with `xarch init`.
- Never use `pkill`, `killall` or `kill` with a pattern. Stop a stuck command with `timeout`.

## Review Focus

1. **A test that leaks into the repository's real files.** A row that passes a relative path, or no path at all, would read or overwrite the real `./unlit.toml`. Every path argument in Task 2 is under `tmp_path`, and every test builds its own files. The successful `profile new` test asserts the result path is under `tmp_path`.
2. **A refused or failing command that still changes an existing file.** "A second new profile keeps the first" must leave the first file byte-for-byte. Task 2's standalone test edits the first file, runs `new` again, and checks the file still holds the edited text.
3. **Output that is not one JSON document.** If stray text (a warning, a Typer message) reaches stdout, `json.loads(result.stdout)` raises and the row fails. Every test parses stdout and never uses a substring match.
4. **An acceptance test that imports outside `bootstrap/`.** Check by hand once in Task 2, Step 6 (expect a `tiers` violation from `xarch check`), then revert.
5. **`--pretty` changing the content, not just the layout.** Task 2's pretty test compares the parsed document with the plain run's, and checks that it spans several lines.

---

## File Structure

| Path | Action | Responsibility |
|---|---|---|
| `architecture/unlit/**` (49 files: `unlit.yaml`, `cli.md`, `testing.md`, `agents.md`, `lint.toml`, `docs/` ×10, `examples/` ×34) | Create (generated) | The project's own profile, `based_on: cli` |
| `architecture/unlit/unlit.yaml` | Modify (one block) | Adds the `acceptance` tier between `rendering` and `guard` |
| `pyproject.toml:113` | Modify | `[tool.xarch] profile = "architecture/unlit/unlit.yaml"` |
| `ruff.toml` | Modify | Top-level `extend-exclude = ["architecture/unlit"]` before `[lint]` |
| `docs/project/testing.md` | Regenerate | Adds `3.4 acceptance` and its table rows |
| `docs/project/architecture.md` | Unchanged (verified) | Regenerating it gives an identical file |
| `tests/acceptance/__init__.py` | Create (empty) | Makes the folder a package, like the other test folders |
| `tests/acceptance/conftest.py` | Create | `client` fixture: `build_app()` + `CliRunner().invoke(app.cli, args, obj=app)` |
| `tests/acceptance/test_profile.py` | Create | Acceptance tests for `profile explain`, `check`, `new` |

---

### Task 1: The project's own profile with the acceptance tier

**Files:**
- Create: `architecture/unlit/` (generated by `xarch profile new`)
- Modify: `architecture/unlit/unlit.yaml` (insert the tier before `  guard:` under `tiers:`)
- Modify: `pyproject.toml:113`
- Modify: `ruff.toml` (insert before `[lint]`, currently line 9)
- Regenerate: `docs/project/testing.md`

**Interfaces:**
- Consumes: nothing.
- Produces: the test tier `acceptance`, folder `tests/acceptance/`, `imports.may: [parts.bootstrap]`. Task 2's files are checked against it: they may import `unlit.bootstrap...`, `pytest`, `typer.testing`, and stdlib only.

- [ ] **Step 1: Confirm the tier does not exist yet (RED)**

Run: `uv run xarch where tests/acceptance/test_profile.py`
Expected: output contains `note:           lies in no tier: no part's folder and no tier's `folder` is mirrored here`.

Run: `uv run xarch profile check architecture/unlit/unlit.yaml`
Expected: `cannot read the file: No such file or directory`, ending in `INVALID: 1 problem`.

- [ ] **Step 2: Generate the profile copy**

Run from the repository root (exactly this command, once):

```bash
uv run xarch profile new unlit --from cli
```

Expected output starts with `wrote architecture/unlit/, a copy of cli named unlit, based_on: cli` and lists `unlit.yaml`, `cli.md`, `testing.md`, `agents.md`, `lint.toml`, `docs/ (10 files)`, `examples/ (34 files)`.
Check: `find architecture -type f | wc -l` prints `49`. The line `based_on: cli` is line 3 of `architecture/unlit/unlit.yaml`.

- [ ] **Step 3: Add the acceptance tier**

In `architecture/unlit/unlit.yaml`, under `tiers:`, the `rendering:` entry ends with
`      helpers: [tests/cli/conftest.py]`, followed by a blank line and then `  guard:`.
Insert the block below between that blank line and `  guard:`, so the order is `unit, integration, rendering, acceptance, guard`. Keep one blank line before and after the block, and use two-space indentation like the neighbouring tiers:

```yaml
  acceptance:
    proves: "a whole command works through the real wiring: arguments in, output and exit code out"
    litmus: >-
      Does it build the app with `bootstrap/`, run one command with its arguments, and assert the parsed output and
      the exit code? If yes, it is an acceptance test. If it injects a fake controller, it is a rendering test. If it
      calls a controller directly, it is an integration test.
    folder: acceptance
    imports: {may: [parts.bootstrap]}
    docs:
      subject: "a command, through `bootstrap/`"
      may_touch: the app built by `bootstrap/`; a temporary folder for every path a command reads or writes
      one_file_per: command group
      cases_from: >-
        a table of arguments and the expected envelope and exit code, a row for every success and every failure the
        command reports
      data: files written into `tmp_path` by the test; never the repository's own files

```

Do **not** add `docs.example` or `docs.helpers`: xarch looks those up in the profile's `examples/` folders, and naming a `tests/acceptance/...` path makes the profile fail to load. Change nothing else in the file.

Check: regenerate a pristine copy elsewhere and diff it against yours:

```bash
rm -rf /tmp/pristine-unlit && mkdir /tmp/pristine-unlit && git archive HEAD | tar -x -C /tmp/pristine-unlit \
  && (cd /tmp/pristine-unlit && uv run xarch profile new unlit --from cli >/dev/null) \
  && diff /tmp/pristine-unlit/architecture/unlit/unlit.yaml architecture/unlit/unlit.yaml; rm -rf /tmp/pristine-unlit
```

Expected: the only hunk is the 17 added lines above (`a274,290`, or nearby line numbers).

- [ ] **Step 4: Validate the edited profile**

Run: `uv run xarch profile check architecture/unlit/unlit.yaml`
Expected (exit 0):

```
checking architecture/unlit/unlit.yaml (custom; based_on: cli)
  loads: ok
  files: all 48 it points to are present
  examples: ok: they import only what their part may
  match: 98% with cli (based_on): 12 of 12 parts, 69 of 69 part keys, 17 of 19 tier entries, 11 of 11 guards, 6 of 6 profile keys sit where both profiles have them
    only here: tier acceptance
  compared: no looser than cli
OK: the profile is valid
```

The lines that must match exactly are `only here: tier acceptance`, `compared: no looser than cli` and `OK: the profile is valid`. If anything else is listed under `only here`, the yaml was changed somewhere else too. Undo that change.

- [ ] **Step 5: Put the profile in force**

In `pyproject.toml`, replace line 113:

```toml
profile = "cli"
```

with:

```toml
profile = "architecture/unlit/unlit.yaml"
```

The `[tool.xarch]` table then reads:

```toml
[tool.xarch]
profile = "architecture/unlit/unlit.yaml"
app = "unlit"
```

- [ ] **Step 6: Confirm ruff now fails on the vendored snippets (RED for the lint scope)**

Run: `uv run ruff check | tail -3`
Expected: about 154 errors, every one under `architecture/unlit/examples/`.

- [ ] **Step 7: Exclude the vendored profile from ruff**

In `ruff.toml`, insert two lines (the setting and a blank line) right after `line-length = 140` and its blank line, before `[lint]`. The top of the file then reads:

```toml
target-version = "py313"

# The longest line of the profile's own code examples is 138 characters; 140 keeps what the docs show passing.
line-length = 140

extend-exclude = ["architecture/unlit"]

[lint]
```

(The leading comment lines of `ruff.toml` stay as they are. `ruff.toml` is not under `unlit/` or `tests/`, so the no-comments rule does not apply to it.)

Run: `uv run ruff check`
Expected: `All checks passed!`

- [ ] **Step 8: Regenerate `docs/project/testing.md`**

```bash
rm docs/project/testing.md
uv run xarch init | grep -v '^skipped'
```

Expected: exactly one line, `created docs/project/testing.md`. Every other file is reported `skipped` (init never overwrites).

Run: `git diff --stat docs/project/testing.md` and `git diff docs/project/testing.md`
Expected: only additions plus the renumbered guard heading. That means: the index gains `- [[#3.4 acceptance]]` and `- [[#3.4 guard]]` becomes `- [[#3.5 guard]]`; one `| acceptance | a command, through `bootstrap/` | ... |` row in section 1; a new `### 3.4 acceptance` block with the litmus in a `> [!TIP]` callout, and `### 3.4 guard` becomes `### 3.5 guard`; an `| acceptance | command group | ... |` row in section 5.1; an `| acceptance | files written into `tmp_path` ... |` row in section 7. Do not hand-edit anything, including fixed template text that does not mention the new tier.

- [ ] **Step 9: Check `docs/project/architecture.md` regenerates identically**

```bash
cp docs/project/architecture.md /tmp/architecture.before.md
rm docs/project/architecture.md
uv run xarch init | grep -v '^skipped'
diff /tmp/architecture.before.md docs/project/architecture.md && echo SAME
rm /tmp/architecture.before.md
```

Expected: `created docs/project/architecture.md`, then `SAME`. `git status docs/project/architecture.md` shows no change, so nothing to commit for this file. (If it did differ, the spec says to commit the regenerated file and mention that in the hand-off.)

- [ ] **Step 10: The new tier is known to `xarch where` (GREEN)**

Run: `uv run xarch where tests/acceptance/test_profile.py`
Expected: includes `kind:           test, acceptance tier` and `tier proves:    a whole command works through the real wiring: arguments in, output and exit code out`.

- [ ] **Step 11: Run the three gates**

```bash
uv run pytest -q
uv run ruff check
uv run xarch check --strict
```

Expected: `90 passed` (the existing tests, unchanged), `All checks passed!`, and `OK: no violations` with `profile:     architecture/unlit/unlit.yaml (custom; compared with cli, based_on; match 98%)` in the `enforcement` section.

- [ ] **Step 12: Commit**

```bash
git add architecture/unlit pyproject.toml ruff.toml docs/project/testing.md
git commit -m "feat: project-owned xarch profile with an acceptance tier"
```

---

### Task 2: Acceptance tests for the `profile` commands

**Files:**
- Create: `tests/acceptance/__init__.py` (empty)
- Create: `tests/acceptance/conftest.py`
- Create: `tests/acceptance/test_profile.py`

**Interfaces:**
- Consumes: Task 1's `acceptance` tier (tests here may import only `unlit.bootstrap...` from the app). `unlit.bootstrap.app.build_app() -> App`, where `App.cli: typer.Typer` and the app object itself is passed as `obj` (commands read `ctx.obj.profile`). The commands' envelope is from `unlit/cli/terminal.py`: success is `{"ok": true, "data": ...}` with exit 0, and failure is `{"ok": false, "error": {"type", "message", ...}}` with exit 1.
- Produces: the fixture `client` (in `tests/acceptance/conftest.py`): `client(args: list[str]) -> click.testing.Result`, for later acceptance test files (board commands, stories 2–7).

Behaviour being pinned (from `unlit/cli/commands/profile.py`): `check` prints `data = {"path", "found", "profile"}`, and a folder argument becomes `<folder>/unlit.toml`. `explain` prints `data = {"keys": [{name, type, default, accepts, meaning}, ...]}`. `new` prints `data = {"path"}`. Error types are `UnknownKey`, `ProfileInvalid` (with `problems: [{key, message}]`), `ProfileUnreadable`, `ProfileExists`, `ProfileUnwritable`. A missing file is a **success** with `found: false`.

- [ ] **Step 1: Confirm where the files go**

Run: `uv run xarch where tests/acceptance/test_profile.py` and `uv run xarch where tests/acceptance/conftest.py`
Expected: `kind: test, acceptance tier` and `kind: support, acceptance tier`, both with `fakes: may not import them`.

- [ ] **Step 2: Write the failing tests**

Create `tests/acceptance/__init__.py` as an empty file:

```bash
mkdir -p tests/acceptance && : > tests/acceptance/__init__.py
```

Create `tests/acceptance/test_profile.py`:

```python
import json
from pathlib import Path

import pytest

VALID = 'version = 1\n\n[run]\nmax_concurrent = 2\n'
UNKNOWN = 'version = 1\n\n[run]\ncolour = "red"\n'
BROKEN = 'version = = 1\n'


def _filled(value: object, tmp: Path) -> object:
    if isinstance(value, str):
        return value.replace("{tmp}", str(tmp))
    if isinstance(value, dict):
        return {k: _filled(v, tmp) for k, v in value.items()}
    if isinstance(value, list):
        return [_filled(v, tmp) for v in value]
    return value


def _holds(actual: object, expected: object) -> bool:
    if isinstance(expected, dict):
        return isinstance(actual, dict) and all(k in actual and _holds(actual[k], v) for k, v in expected.items())
    if isinstance(expected, list):
        return isinstance(actual, list) and len(actual) == len(expected) and all(map(_holds, actual, expected))
    return actual == expected


@pytest.mark.parametrize("text, args, code, expected", [
    pytest.param(VALID, ["profile", "explain", "run.isolation"], 0,
                 {"ok": True, "data": {"keys": [{"name": "run.isolation"}]}},
                 id="explaining one key lists only that key"),
    pytest.param(VALID, ["profile", "explain", "colour"], 1,
                 {"ok": False, "error": {"type": "UnknownKey"}},
                 id="explaining an unknown key fails"),
    pytest.param(VALID, ["profile", "check", "{tmp}/unlit.toml"], 0,
                 {"ok": True, "data": {"path": "{tmp}/unlit.toml", "found": True, "profile": {"run": {"max_concurrent": 2}}}},
                 id="a valid file is checked and found"),
    pytest.param(VALID, ["profile", "check", "{tmp}"], 0,
                 {"ok": True, "data": {"path": "{tmp}/unlit.toml", "found": True}},
                 id="a folder is read as its profile file"),
    pytest.param(VALID, ["profile", "check", "{tmp}/absent.toml"], 0,
                 {"ok": True, "data": {"path": "{tmp}/absent.toml", "found": False}},
                 id="a missing file is checked as the defaults"),
    pytest.param(UNKNOWN, ["profile", "check", "{tmp}/unlit.toml"], 1,
                 {"ok": False, "error": {"type": "ProfileInvalid", "problems": [{"key": "run.colour"}]}},
                 id="an unknown key in the file fails the check"),
    pytest.param(BROKEN, ["profile", "check", "{tmp}/unlit.toml"], 1,
                 {"ok": False, "error": {"type": "ProfileUnreadable"}},
                 id="a file that is not TOML fails the check"),
    pytest.param(VALID, ["profile", "new", "{tmp}/nope"], 1,
                 {"ok": False, "error": {"type": "ProfileUnwritable"}},
                 id="a new profile into a missing folder fails"),
])
def test_profile(client, tmp_path: Path, text, args, code, expected):
    (tmp_path / "unlit.toml").write_text(text, encoding="utf-8")
    result = client(_filled(args, tmp_path))
    assert (result.exit_code, _holds(json.loads(result.stdout), _filled(expected, tmp_path))) == (code, True)


def test_explaining_every_key_lists_the_keys(client):
    result = client(["profile", "explain"])
    document = json.loads(result.stdout)
    assert (result.exit_code, document["ok"]) == (0, True)
    assert document["data"]["keys"] and all(key["name"] for key in document["data"]["keys"])


def test_a_new_profile_is_written(client, tmp_path: Path):
    result = client(["profile", "new", str(tmp_path)])
    written = tmp_path / "unlit.toml"
    assert (result.exit_code, json.loads(result.stdout)) == (0, {"ok": True, "data": {"path": str(written)}})
    assert written.read_text(encoding="utf-8").startswith("version = 1\n")


def test_a_second_new_profile_keeps_the_first(client, tmp_path: Path):
    client(["profile", "new", str(tmp_path)])
    written = tmp_path / "unlit.toml"
    written.write_text(VALID, encoding="utf-8")
    result = client(["profile", "new", str(tmp_path)])
    document = json.loads(result.stdout)
    assert (result.exit_code, document["ok"], document["error"]["type"]) == (1, False, "ProfileExists")
    assert written.read_text(encoding="utf-8") == VALID


def test_pretty_output_is_the_same_envelope_indented(client, tmp_path: Path):
    plain = client(["profile", "check", str(tmp_path / "absent.toml")])
    pretty = client(["profile", "check", str(tmp_path / "absent.toml"), "--pretty"])
    assert (pretty.exit_code, pretty.stdout.count("\n") > 1) == (0, True)
    assert json.loads(pretty.stdout) == json.loads(plain.stdout)
    assert json.loads(pretty.stdout)["ok"] is True
```

How the table works: `text` is written to `<tmp_path>/unlit.toml` before the command runs (rows that target another path or no file ignore it). `{tmp}` in `args` and `expected` is replaced by `tmp_path`. `expected` is a *subset* of the parsed envelope: dict keys must be present and match recursively, lists must have exactly the given length with each element matching, and everything else must be equal. So `"keys": [{"name": "run.isolation"}]` asserts exactly one key, with that name. The table body has no branch or loop and one assertion (`docs/project/testing.md` sections 5.2 and 5.3).

The spec rows that need more than that stand alone below the table: "explaining every key lists the keys" (non-empty, each with a name), "a new profile is written" (also checks the file), "a second new profile keeps the first" (runs `new` twice; the file is edited in between, so an overwrite with the same defaults cannot pass unnoticed), and "pretty output" (compares two runs).

- [ ] **Step 3: Run the tests to verify they fail**

Run: `uv run pytest tests/acceptance -q`
Expected: 12 errors, each `fixture 'client' not found`.

- [ ] **Step 4: Write the `client` fixture**

Create `tests/acceptance/conftest.py`:

```python
import pytest
from typer.testing import CliRunner

from unlit.bootstrap.app import build_app


@pytest.fixture
def client():
    app = build_app()

    def run(args: list[str]):
        return CliRunner().invoke(app.cli, args, obj=app)
    return run
```

(No `#` comments. `build_app()` re-registers `profile` on the module-level `root.app` each call. The spec says this is harmless and must not be changed here.)

- [ ] **Step 5: Run the tests to verify they pass**

Run: `uv run pytest tests/acceptance -q`
Expected: `12 passed`.

These tests pin behaviour that already exists, so they pass as soon as the fixture does. To see that they can fail, change one expected code in the table (for example `"explaining an unknown key fails"` from `1` to `0`), run again, confirm that row FAILs, and change it back.

- [ ] **Step 6: Check by hand that the tier forbids foreign imports (not committed)**

Temporarily add this as the first line of `tests/acceptance/conftest.py`:

```python
from unlit.cli.terminal import show  # noqa: F401
```

Run: `uv run xarch check --strict | head -3`
Expected: a violation: `tests/acceptance/conftest.py:1: a acceptance test may not import cli/ (unlit.cli.terminal)`, with `fix: import here only what the subject of the acceptance tier may; ...`.

Then delete that line again. Check: `head -1 tests/acceptance/conftest.py` prints `import pytest`.

- [ ] **Step 7: Run the three gates**

```bash
uv run pytest -q
uv run ruff check
uv run xarch check --strict
```

Expected: all tests pass (`102 passed`: Task 1's 90 + 12), `All checks passed!`, `OK: no violations`. Also confirm `git status --short` lists no change to `unlit.toml` at the repository root (no test touched it).

- [ ] **Step 8: Commit**

```bash
git add tests/acceptance/__init__.py tests/acceptance/conftest.py tests/acceptance/test_profile.py
git commit -m "test: acceptance tests for the profile commands, through build_app"
```

---

## Hand-off notes for the maintainer

- `ruff.toml` gained `extend-exclude = ["architecture/unlit"]`. The generated profile ships about 154 lint-unclean example snippets in `architecture/unlit/examples/`. The rejected alternative is deleting `examples/` and the profile's references to it, which would edit the profile beyond the one tier.
- `docs/project/architecture.md` regenerated identically and was left untouched.

## Self-review against the spec

- §1 profile copy + pyproject → Task 1 Steps 2, 5. §2 tier, every key in the table, no `example`/`helpers` → Step 3, and validated in Step 4 (`no looser than cli`, `only here: tier acceptance`). The `tiers` violation hand check → Task 2 Step 6. §3 ruff exclude, full pattern → Task 1 Steps 6–7. §4 testing.md regenerated and architecture.md compared → Steps 8–9. §5 files and all 12 scenarios → Task 2: 8 table rows + 4 named tests ("explaining every key", "a new profile is written", "a second new profile keeps the first", "pretty output"). Gates → Task 1 Step 11, Task 2 Step 7.
- Error-path table: every failure scenario asserts `ok: false`, `error.type` and exit 1. Every success scenario asserts `ok: true` and exit 0. One JSON document on stdout is enforced by `json.loads(result.stdout)`.
- Out of scope respected: no change to `unlit/`, `bootstrap/app.py`, the existing rendering tests, or Typer usage errors.
- I dry-ran both tasks on a copy of HEAD 3efb727 at plan time. Every expected output above is from that run: profile check 98% / no looser, ruff clean, `xarch check --strict` clean, 102 tests passing, and the hand-check violation text.

<!-- task-pipeline: validated -->
