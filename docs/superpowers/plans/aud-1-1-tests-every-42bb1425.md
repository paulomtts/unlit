# AUD.1.1 Every test-map row names a test that exists — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add a guard test under `tests/architecture/` that fails, listing every problem at once, when a non-`left` row of any map under `docs/project/engine-test-map/` names a `tests/...py::name` that does not exist; correct the one map row it reports today.

**Architecture:** One test file, `tests/architecture/test_map_rows_name_real_tests.py`, holds a pure reader `_problems(maps, tests) -> list[str]` over text (no disk), a table test that proves the reader is not vacuous, and the guard that runs the reader on the real tree. A guard write-up goes under `docs/project/artifacts/guards/`. One map cell is corrected.

**Tech Stack:** Python 3.13 stdlib (`ast`, `re`, `pathlib`), pytest, ruff, xarch. Run everything with `uv run`.

**Spec:** `docs/superpowers/specs/aud-1-1-tests-every-42bb1425.md` (prepended in full below, after Review Focus).

## Global Constraints

- The test file is `tests/architecture/test_map_rows_name_real_tests.py`; `uv run xarch where` gives it as "test, guard tier", fakes not importable, test code "from tests/architecture/ only".
- Shaped like `tests/architecture/test_rules.py`: module-level `PROJECT = Path(__file__).parents[2]`, plain `def test_...`, one `assert` whose message carries every problem.
- A table test: one function, every row a `pytest.param(..., id="<sentence stating the outcome>")`, no `if`/`match`/`try`/`for`/`while` in the body. A standalone test is named for its outcome.
- No `#` comments in Python under `unlit/` and `tests/`; docstrings state the contract only; no wall-clock assertions.
- Report line format, exactly: `docs/project/engine-test-map/<map>:<row line>: <reference as written>: <reason>`, sorted, de-duplicated.
- Change nothing under `unlit/`, `tests/scenario/`, `tests/architecture/test_rules.py`, `pyproject.toml` or the profile (`architecture/unlit/`); create nothing under `.claude/`. Do not edit any existing test.
- When a real map names a test that does not exist, fix the map text, not the test; the commit lists each row as `<map>:<line>: <old> -> <new>, because <reason>`.
- Gates, all green at the end: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`.
- Ruff settings that bite here (`ruff.toml`): line length 140; `parametrize` names as one comma-separated string, values a list, rows `pytest.param` (tuples).
- Never use `pkill`/`killall`; bound a slow run with `timeout 300 uv run pytest ...`.

## Deviation from the spec (planner's decision, read this)

The spec (section 4) says a test table with no `verdict` column is reported as `<map>:<line>: test table: no verdict column`,
and that "none exists today". One does: `docs/project/engine-test-map/test_loader.md` l. 86, `## New tests, no `am` row`,
columns `` `unlit` test | what it pins ``. `docs/project/engine-test-map/README.md` l. 58 documents that layout on purpose
("`test_loader.md` and `test_prompt.md` list their new tests as prose, with no `added` verdict, so the `Added` column does
not count them"), and the README counts are out of scope (spec section 2). Reporting the table would force a README and
count change the spec forbids.

The spec's own definitions already settle the rows: a missing cell is read as empty (section 8), and a row is checked
unless its verdict is exactly `left` (section 3), so every row of a verdict-less table is **checked**. This plan therefore
drops the "no verdict column" report and checks every row of such a table. The spec's reason for the report ("skipping it
silently would let a whole table go unchecked") still holds: nothing is skipped. The table test pins it with the row
"every row of a test table with no verdict column is checked" in place of spec test 17. All references of the
`test_loader.md` table resolve today (verified by a prototype of this exact code).

## Review Focus

1. An alias definition split across two lines (`test_cli.md` l. 152-153, `` `LR` is ``⏎`` `tests/...` ``): whitespace is normalised before matching; pinned by the row "an alias of the comma list whose definition wraps a line resolves".
2. A basename inside a full path (`tests/a/test_b.py::test_c` when two files are named `test_b.py`) must be read only as the full path, never also as an ambiguous basename; pinned by the row "a basename inside a full path is read only as the path".
3. A one- or two-letter alias must not match the tail of a longer upper-case word (`XYZ::test_c`) or a path segment (`tests/R::test_c`); pinned by the row "a longer upper-case word or a path segment is not read as an alias".
4. A non-`left` row whose `unlit test` cell is empty, or a row with fewer cells than its header, must pass and not raise; pinned by the row "a checked row with an empty or missing unlit test cell passes".
5. A verdict written in another case (`Left`) is still `left`; pinned by the row "a left row's missing reference is not reported", which uses `Left`.

---

# The spec (prepended verbatim)

# AUD.1.1 tests: every test-map row names a test that exists

Card `42bb1425`, the first subtask of story S1 ("The three meta-tests", `5d0c205a`) of the audit milestone
(`c2ae8a53`, "Audits: three axes, three meta-tests, and a run of them when a milestone finishes"). The milestone has no
design document under `docs/superpowers/specs/`; its card description is the parent design and is cited below as
"milestone l. N" (the lines of `brd show c2ae8a53-d192-4ef0-afd7-c08e03663982`'s `description`). The story card says
only: "Mechanical checks that run on every gate through `uv run pytest -q`, in `tests/architecture/`."

This card adds one test file under `tests/architecture/`, one guard write-up under `docs/project/artifacts/guards/`,
and corrects the map rows the new test shows to be wrong. It changes nothing under `unlit/`, nothing in the profile,
and no existing test.

## 1. Inherited constraints

| Constraint | Source |
|---|---|
| Three meta-tests live in `tests/architecture/`, so `uv run pytest -q` runs them on every card and on integrate; this card is the first: "every test-map row names a test that exists" | milestone l. 10; story S1 |
| What `xarch` can enforce, `xarch` enforces; no check here repeats a profile check | milestone l. 3; card |
| Read every map under `docs/project/engine-test-map/`; for each row whose verdict is not `left`, each `tests/...py::name` or `tests/...py::Class::name` in the `unlit test` cell must exist: file exists, function defined in it (read with `ast`); a parametrised id or a table-row name after the function is fine | card |
| Report every missing one at once | card |
| When a real map names a test that does not exist, fix the map text, not the test; the commit says which rows changed and why | card |
| The map layout: `## Tests` tables with columns `am test | verdict | unlit test | note`; verdicts `moved`, `reshaped`, `carried`, `left`, `added` | `docs/project/engine-test-map/README.md` l. 8-18 |
| The guard tier reads the source tree and fails on a rule, whatever the app does; it lives in `tests/architecture/` | `docs/project/testing.md` l. 44, l. 102-105 |
| A guard the project adds itself is a check under `tests/architecture/`, written up from `artifacts/guards/_template.md` | `docs/project/testing.md` l. 402; `docs/project/architecture.md` l. 77 |
| A test under `tests/architecture/` is shaped like `tests/architecture/test_rules.py` (module-level `PROJECT = Path(__file__).parents[2]`, plain `def test_...`, one `assert` whose message carries every problem) | card; `tests/architecture/test_rules.py` l. 1-11 |
| A table test: one function, every row a `pytest.param(..., id="<sentence stating the outcome>")`, no branch or loop in the body; a standalone test is named for its outcome | `docs/project/testing.md` l. 188-197, l. 231-237, l. 340-348 |
| Run `uv run xarch where <path>` before creating a file; it gives `tests/architecture/test_map_rows_name_real_tests.py` as "test, guard tier", fakes not importable, test code "from tests/architecture/ only" | `AGENTS.md`; card |
| No `#` comments in Python under `unlit/` and `tests/`; contract-only docstrings; no wall-clock assertions | card |
| Never loosen the profile, a guard, a gate or an existing test; never edit `tests/scenario/`, `tests/architecture/test_rules.py`, `/home/mtts/Code/agent-manager-pin`, `~/.local`; never `uv tool install` | card; `AGENTS.md` |
| An obvious, fixable issue is fixed | card (maintainer's standing rule) |
| Gates: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`, all green when this card ends | card |
| A rule that blocks the work: stop and say so; do not work around it | card; `AGENTS.md` |

## 2. Scope

In scope:

1. `tests/architecture/test_map_rows_name_real_tests.py` (new): the guard test and the table test of its reader
   (section 5).
2. `docs/project/artifacts/guards/map-rows-name-real-tests.md` (new): the write-up of the guard, from
   `docs/project/artifacts/guards/_template.md`.
3. Map rows under `docs/project/engine-test-map/` that the new guard reports, corrected in their `unlit test` cell (and
   the note where it explains the old name). Known today: `test_paths.md` l. 107 (section 6).

Out of scope:

- AUD.1.2 (`2fde2a40`): the check that every `## Findings` entry names what closes it. This card does not read
  `## Findings` sections and does not edit findings text.
- AUD.1.3 (`e3a5abae`): the wall-clock assertion scan and its shared wait helper.
- The audit skill, its axes' `CHECKLIST.md` files, and `.claude/workflows/audit.js` (later stories of the milestone);
  this card creates nothing under `.claude/`.
- Whether a non-`left` row names any test at all, whether a `left` row has a reason, and whether a named test proves
  what the row says (the parity axis, milestone l. 8, judgment). A non-`left` row whose `unlit test` cell holds no
  reference passes this guard.
- References in prose outside test tables (for example in `## Findings` or `## Where each class went`), and bare file
  paths with no `::`.
- Whether a parametrised id or row name after the function (`name[...]`) exists among the function's rows.
- The `left` rows: the 22 that still name a test are not checked (card).
- The counts in `README.md` and the map's content beyond the corrected cells.

## 3. Definitions

- **Map.** Each `*.md` file directly under `docs/project/engine-test-map/`, `README.md` included (it holds no test
  table, so it yields nothing).
- **Cell text.** A table cell with surrounding whitespace removed and every backtick removed.
- **Test table.** A run of consecutive lines starting with `|`, whose first line (the header) has a cell whose cell text
  is `unlit test`. The second line is the separator (cells of `-`, `:` and spaces) and is not a row. Every later line of
  the run is a row. Cells are read by the header's names, never by position: some tables have no `am test` column
  (`test_reducers.md`, `## Carried from test_results.py`).
- **Verdict.** The cell text of the row's `verdict` cell, compared after lower-casing. A row is checked unless its
  verdict is exactly `left`.
- **Reference.** In the cell text of a checked row's `unlit test` cell, every occurrence of one of the forms below,
  followed by `::` and a Python identifier (the function), optionally followed by a second `::` and identifier (then the
  first is a class and the second its method). What follows the last identifier (`[case, other case]`, a comma, prose)
  is ignored. A cell may hold several references.
  - **Full:** `tests/<path>.py`, a path relative to the repository root.
  - **Alias:** one or two upper-case letters, not preceded by a letter, digit, `_` or `/`, standing for a file the map
    defines (below). Example: `R::test_a_database_of_any_schema_is_copied_as_it_is` in `test_backup.md`.
  - **Basename:** `test_<name>.py` not preceded by `/` or a word character, standing for the one file of that name under
    `tests/`. Example: `test_db_run_store.py::...` in `test_leases.md` l. 20-27.
- **Alias definition.** In a map's text, with any run of whitespace (line breaks included) treated as one space:
  `` `A` is `tests/<path>.py` `` or `` `A` `tests/<path>.py` `` (the comma-list form of `test_prompt.md` l. 58-60,
  where only the first alias has `is`). A map's aliases are its own definitions. A map whose text contains
  `Abbreviations: as in [<other>.md](...)` also has every alias of `<other>.md` that it does not define itself
  (`test_cli_read_only.md` l. 23 takes those of `test_cli.md` l. 148 onward). Aliases never cross maps otherwise:
  `R` means one file in `test_backup.md` and another in `test_cli.md`.
- **Defined.** A function name is defined in a file when the file parses with `ast` and `ast.walk` meets a
  `FunctionDef` or `AsyncFunctionDef` of that name anywhere (module level or a method). A `Class::name` reference is
  defined when the module has a `ClassDef` named `Class` whose body defines `name` as above.

## 4. Behaviour

The guard reads every map and every `tests/**/*.py` file of the repository and fails when any reference of a checked
row does not resolve to a defined function. When it fails, its single assertion message lists every problem, one per
line, sorted, with no duplicates, each line of the form:

```
docs/project/engine-test-map/<map>:<row line>: <reference as written>: <reason>
```

`<row line>` is the 1-based line of the row in the map. `<reference as written>` is the matched text from the prefix
to the last identifier (for example `R::test_x` or `tests/a/test_b.py::test_c`). `<reason>` is exactly one of:

| Case | Reason |
|---|---|
| The full path, or the alias's or basename's file, does not exist | `no file tests/<path>.py` |
| The file exists but does not parse | `tests/<path>.py does not parse` |
| The file exists, the function is not defined in it | `no function <name> in tests/<path>.py` |
| A `Class::name` reference whose class is missing or lacks the method | `no method <Class>.<name> in tests/<path>.py` |
| An alias the map (and the map it refers to by `Abbreviations: as in`) does not define | `alias <A> is not defined` |
| `Abbreviations: as in` names a map that does not exist | reported on that line as `<map>:<line>: Abbreviations: as in <other>.md: no such map` |
| A basename no file under `tests/` has | `no file named test_<name>.py under tests/` |
| A basename two or more files under `tests/` have | `test_<name>.py names several files under tests/` |
| A test table with no `verdict` column | reported on the header line as `<map>:<line>: test table: no verdict column` |

A test table with no verdict column is a malformed map, not a set of rows to skip: skipping it silently would let a
whole table go unchecked. None exists today.

A reference that resolves passes, whatever follows the function's name. The guard never crashes on a map: every
malformed piece it understands is a line of the report.

The guard passes on the real repository once section 6 is done.

## 5. Tests

All in `tests/architecture/test_map_rows_name_real_tests.py`, guard tier: the file reads the source tree (the maps and
`tests/`) and fails on a rule of the project, whatever the app does (`testing.md` l. 102-105); `xarch where` places it
there. The reader is private helpers in the same file, written as one pure function over text so it can be tested
without the disk:

- `_problems(maps: dict[str, str], tests: dict[str, str]) -> list[str]`: `maps` maps a map's file name (`test_x.md`) to
  its text; `tests` maps a repository-relative path (`tests/a/test_b.py`) to its source. It answers the sorted,
  de-duplicated report lines of section 4. It reads nothing from the disk.

Tests:

1. `test_every_map_row_names_a_test_that_exists` (standalone, the guard): builds `maps` from
   `PROJECT / "docs/project/engine-test-map"` and `tests` from `PROJECT / "tests"` (`rglob("*.py")`), then
   `assert problems == [], "\n".join(problems)`. Guard tier: it is the rule run on the real tree.
2. `test_the_map_reader_finds_every_reference_and_reports_each_problem` (a table, `pytest.mark.parametrize("maps,
   tests, problems", [...])`, body `assert _problems(maps, tests) == problems`, no branch): proves the reader is not
   vacuous, since test 1 passing on a clean tree proves nothing on its own. Guard tier, beside the guard it proves;
   it reads no disk. One `pytest.param` per row, each `id` a sentence stating the outcome:
   1. a full reference to a defined function passes;
   2. a full reference whose function is missing is reported;
   3. a full reference to a missing file is reported;
   4. a `left` row's missing reference is not reported;
   5. a parametrised id after the function passes (`tests/a/test_b.py::test_c[one, two]`);
   6. two references in one cell, one missing, report the missing one only;
   7. an alias defined with `is` resolves;
   8. an alias defined in the comma-list form without `is`, its definition wrapping a line, resolves;
   9. an alias defined in another map is not defined here and is reported;
   10. an alias taken by `Abbreviations: as in` from another map resolves;
   11. `Abbreviations: as in` a map that does not exist is reported;
   12. a basename shared by no file is reported; a unique basename resolves (two rows);
   13. a basename shared by two files is reported;
   14. a `Class::method` reference resolves when the class has the method and is reported when it does not (two rows);
   15. a method of a class satisfies a single-`::` reference (`ast.walk` reaches it);
   16. a table read by header names: a table with no `am test` column and the verdict first is checked;
   17. a test table without a `verdict` column is reported;
   18. a table without an `unlit test` header (the `am name | unlit place` tables) is not read;
   19. a test file that does not parse is reported;
   20. a missing reference that appears twice on one row is reported once, and problems from two maps come back sorted.

No test asserts on time. No fake: nothing is faked, the reader takes text.

## 6. Map corrections

Known today, from the explore prototype over the 1,836 references in checked rows:

- `docs/project/engine-test-map/test_paths.md` l. 107, an `added` row, names
  `tests/modules/runstore/adapters/test_local_run_tree.py::test_highest_attempt_counts_a_plain_file_in_an_attempts_place`.
  Since commit `6e3be04` that test is
  `test_highest_attempt_does_not_count_a_plain_file_in_an_attempts_place` (defined at
  `tests/modules/runstore/adapters/test_local_run_tree.py` l. 110), and the row's note already says so. The cell today
  still holds the old name; the fix puts the current name in the cell and rewrites the note to say only that the test
  pins the fix of Finding 4 (since `6e3be04`), dropping "as it was" and the old name.

The prototype did not resolve the alias forms of section 3 for 144 references (the `as in` link and the comma list), so
the finished guard may report more. Each further line it reports is fixed the same way: find the test that proves the
row (by the row's `am` test, its note, and `git log -S` on the old name), name it in the cell, and keep the note true.
A row whose test cannot be found is a stop-and-say, not a deletion and not a `left` verdict made up here. The commit
message lists every corrected row as `<map>:<line>: <old> -> <new>, because <reason>`.

## 7. Done when

- `uv run pytest -q tests/architecture/test_map_rows_name_real_tests.py` passes, and fails (with every problem listed)
  if any one corrected cell is set back.
- `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict` are green.
- `docs/project/artifacts/guards/map-rows-name-real-tests.md` follows the template's headings: Refuses (a non-`left`
  test-map row naming a test that does not exist), Why (the maintainer reads the map to land a milestone; a dead name
  hides a behaviour no test proves), Caught by (`tests/architecture/test_map_rows_name_real_tests.py`), Standard
  ("review only"), When it fires (name the test that now proves the row, as section 6 says; never drop the row's
  reference or loosen the guard).
- Nothing under `unlit/`, `tests/scenario/`, `tests/architecture/test_rules.py`, `pyproject.toml` or the profile
  changed; nothing under `.claude/` was created.

## 8. Review focus for the planner

- An alias definition split across two lines inside the prose (`test_cli.md` l. 152-153, `` `LR` is ``⏎
  `` `tests/...` ``): whitespace must be normalised before matching.
- A basename inside a full path (`tests/x/test_b.py::n`) must not also match as a basename reference.
- A one- or two-letter alias must not match the tail of a longer upper-case word or a path segment.
- Rows whose `unlit test` cell is empty but whose verdict is not `left` must pass, not crash.
- A `|` inside a backticked cell would split cells wrongly; none exists today, and the reader does not need to handle
  it, but a header whose cell count differs from a row's must not raise (read a missing cell as empty).

---

# Tasks

## File Structure

| File | Change | Responsibility |
|---|---|---|
| `tests/architecture/test_map_rows_name_real_tests.py` | create | the reader (private helpers, pure over text), its table test, the guard on the real tree |
| `docs/project/engine-test-map/test_paths.md` | modify l. 107 | the one row the guard reports today |
| `docs/project/artifacts/guards/map-rows-name-real-tests.md` | create | the guard's write-up, from `_template.md` |

Facts the engineer needs:

- A map is a markdown file directly under `docs/project/engine-test-map/`. Its `## Tests` tables have the header
  `` | `am` test | verdict | `unlit` test | note | ``; a cell names tests as `tests/<path>.py::name`, as an alias
  `R::name` (defined in the map's prose as `` `R` is `tests/...py` ``, or comma-list `` `B` `tests/...py` ``, or inherited
  by `Abbreviations: as in [test_cli.md](...)`), or as a bare basename `test_db_run_store.py::name`.
- The prototype of the code below found 1,837 references in checked rows on today's tree (386 full, 1,450 alias,
  1 basename) and exactly one problem: `test_paths.md:107`.

### Task 1: The map reader and its table test

**Files:**
- Create: `tests/architecture/test_map_rows_name_real_tests.py`

**Interfaces:**
- Consumes: nothing.
- Produces (used by Task 2, same file): `PROJECT: Path`, `MAPS = "docs/project/engine-test-map"`,
  `_problems(maps: dict[str, str], tests: dict[str, str]) -> list[str]` where `maps` is map file name (`test_x.md`)
  to text and `tests` is repository-relative path (`tests/a/test_b.py`) to source; returns the sorted, distinct report lines.

- [ ] **Step 1: Write the failing table test**

Run `uv run xarch where tests/architecture/test_map_rows_name_real_tests.py` first; it must say "test, guard tier".
Create `tests/architecture/test_map_rows_name_real_tests.py` with exactly:

```python
"""Guard: every row of the engine test map whose verdict is not `left` names tests that exist."""

import ast
import re
from pathlib import Path

import pytest

PROJECT = Path(__file__).parents[2]
MAPS = "docs/project/engine-test-map"

_NAME = r"[A-Za-z_]\w*"
_REFERENCE = re.compile(
    r"(?:(?P<path>(?<![\w/])tests/[\w/]+\.py)|(?P<base>(?<![\w/])test_\w+\.py)|(?P<alias>(?<![\w/])[A-Z]{1,2}))"
    rf"::(?P<first>{_NAME})(?:::(?P<second>{_NAME}))?"
)
_ALIAS = re.compile(r"`(?P<alias>[A-Z]{1,2})`(?: is)? `(?P<path>tests/[\w/]+\.py)`")
_AS_IN = re.compile(r"Abbreviations: as in \[(?P<other>[^\]]+\.md)\]")


_HEAD = "| `am` test | verdict | `unlit` test | note |\n|---|---|---|---|\n"
_B = "tests/a/test_b.py"
_C = {_B: "def test_c():\n    pass\n"}


@pytest.mark.parametrize("maps, tests, problems", [
    pytest.param({"m.md": _HEAD + "| `x:1` | moved | `tests/a/test_b.py::test_c` | |\n"}, _C, [],
                 id="a full reference to a defined function passes"),
    pytest.param({"m.md": _HEAD + "| `x:1` | moved | `tests/a/test_b.py::test_d` | |\n"}, _C,
                 [f"{MAPS}/m.md:3: tests/a/test_b.py::test_d: no function test_d in tests/a/test_b.py"],
                 id="a full reference whose function is missing is reported"),
    pytest.param({"m.md": _HEAD + "| `x:1` | moved | `tests/a/test_b.py::test_c` | |\n"}, {},
                 [f"{MAPS}/m.md:3: tests/a/test_b.py::test_c: no file tests/a/test_b.py"],
                 id="a full reference to a missing file is reported"),
    pytest.param({"m.md": _HEAD + "| `x:1` | Left | `tests/a/test_b.py::test_c` | |\n"}, {}, [],
                 id="a left row's missing reference is not reported"),
    pytest.param({"m.md": _HEAD + "| `x:1` | reshaped | `tests/a/test_b.py::test_c[one, two]` | |\n"}, _C, [],
                 id="a parametrised id after the function passes"),
    pytest.param({"m.md": _HEAD + "| `x:1` | reshaped | `tests/a/test_b.py::test_c`, `tests/a/test_b.py::test_d` | |\n"}, _C,
                 [f"{MAPS}/m.md:3: tests/a/test_b.py::test_d: no function test_d in tests/a/test_b.py"],
                 id="of two references in one cell only the missing one is reported"),
    pytest.param({"m.md": "Abbreviations: `R` is `tests/a/test_b.py`.\n\n" + _HEAD + "| `x:1` | moved | `R::test_c` | |\n"}, _C, [],
                 id="an alias defined with is resolves"),
    pytest.param({"m.md": "`D` is `tests/a/test_d.py`, `B`\n`tests/a/test_b.py`.\n\n" + _HEAD + "| `x:1` | moved | `B::test_c` | |\n"},
                 _C, [], id="an alias of the comma list whose definition wraps a line resolves"),
    pytest.param({"a.md": "`R` is `tests/a/test_b.py`.\n", "b.md": _HEAD + "| `x:1` | moved | `R::test_c` | |\n"}, _C,
                 [f"{MAPS}/b.md:3: R::test_c: alias R is not defined"],
                 id="an alias defined in another map is reported as not defined"),
    pytest.param({"a.md": "`R` is `tests/a/test_b.py`.\n",
                  "b.md": "Abbreviations: as in [a.md](a.md#tests).\n\n" + _HEAD + "| `x:1` | moved | `R::test_c` | |\n"}, _C, [],
                 id="an alias taken by abbreviations as in another map resolves"),
    pytest.param({"b.md": "Abbreviations: as in [a.md](a.md#tests).\n"}, {},
                 [f"{MAPS}/b.md:1: Abbreviations: as in a.md: no such map"],
                 id="abbreviations as in a map that does not exist is reported"),
    pytest.param({"m.md": _HEAD + "| `x:1` | moved | `test_b.py::test_c` | |\n"}, {},
                 [f"{MAPS}/m.md:3: test_b.py::test_c: no file named test_b.py under tests/"],
                 id="a basename no file has is reported"),
    pytest.param({"m.md": _HEAD + "| `x:1` | moved | `test_b.py::test_c` | |\n"}, _C, [],
                 id="a basename one file has resolves"),
    pytest.param({"m.md": _HEAD + "| `x:1` | moved | `test_b.py::test_c` | |\n"}, {**_C, "tests/z/test_b.py": "def test_c():\n    pass\n"},
                 [f"{MAPS}/m.md:3: test_b.py::test_c: test_b.py names several files under tests/"],
                 id="a basename two files have is reported"),
    pytest.param({"m.md": _HEAD + "| `x:1` | moved | `tests/a/test_b.py::test_c` | |\n"},
                 {**_C, "tests/z/test_b.py": "def test_c():\n    pass\n"}, [],
                 id="a basename inside a full path is read only as the path"),
    pytest.param({"m.md": _HEAD + "| `x:1` | moved | `tests/a/test_b.py::TestB::test_c` | |\n"},
                 {_B: "class TestB:\n    def test_c(self):\n        pass\n"}, [],
                 id="a class and method reference resolves when the class has the method"),
    pytest.param({"m.md": _HEAD + "| `x:1` | moved | `tests/a/test_b.py::TestB::test_d` | |\n"},
                 {_B: "class TestB:\n    def test_c(self):\n        pass\n"},
                 [f"{MAPS}/m.md:3: tests/a/test_b.py::TestB::test_d: no method TestB.test_d in tests/a/test_b.py"],
                 id="a class and method reference is reported when the class lacks the method"),
    pytest.param({"m.md": _HEAD + "| `x:1` | moved | `tests/a/test_b.py::test_c` | |\n"},
                 {_B: "class TestB:\n    def test_c(self):\n        pass\n"}, [],
                 id="a method of a class satisfies a reference to the function alone"),
    pytest.param({"m.md": "| verdict | `unlit` test |\n|---|---|\n| carried | `tests/a/test_b.py::test_c` |\n"}, {},
                 [f"{MAPS}/m.md:3: tests/a/test_b.py::test_c: no file tests/a/test_b.py"],
                 id="a table with no am test column and the verdict first is checked"),
    pytest.param({"m.md": "| `unlit` test | what it pins |\n|---|---|\n| `tests/a/test_b.py::test_c` | x |\n"}, {},
                 [f"{MAPS}/m.md:3: tests/a/test_b.py::test_c: no file tests/a/test_b.py"],
                 id="every row of a test table with no verdict column is checked"),
    pytest.param({"m.md": "| `am` name | `unlit` place |\n|---|---|\n| `x` | `tests/a/test_b.py::test_c` |\n"}, {}, [],
                 id="a table with no unlit test column is not read"),
    pytest.param({"m.md": _HEAD + "| `x:1` | moved | `tests/a/test_b.py::test_c` | |\n"}, {_B: "def test_c(:\n"},
                 [f"{MAPS}/m.md:3: tests/a/test_b.py::test_c: tests/a/test_b.py does not parse"],
                 id="a test file that does not parse is reported"),
    pytest.param({"m.md": _HEAD + "| `x:1` | moved | `XYZ::test_c`, `tests/R::test_c` | |\n"}, {}, [],
                 id="a longer upper-case word or a path segment is not read as an alias"),
    pytest.param({"m.md": _HEAD + "| `x:1` | moved | | |\n| `x:2` | carried |\n"}, {}, [],
                 id="a checked row with an empty or missing unlit test cell passes"),
    pytest.param({"b.md": _HEAD + "| `x:1` | moved | `tests/a/test_b.py::test_c`, `tests/a/test_b.py::test_c[x]` | |\n",
                  "a.md": _HEAD + "| `x:1` | moved | `tests/a/test_b.py::test_d` | |\n"}, {},
                 [f"{MAPS}/a.md:3: tests/a/test_b.py::test_d: no file tests/a/test_b.py",
                  f"{MAPS}/b.md:3: tests/a/test_b.py::test_c: no file tests/a/test_b.py"],
                 id="a problem repeated on one row is reported once and two maps come back sorted"),
])
def test_the_map_reader_finds_every_reference_and_reports_each_problem(maps, tests, problems):
    assert _problems(maps, tests) == problems
```

- [ ] **Step 2: Run it to verify it fails**

Run: `timeout 300 uv run pytest -q tests/architecture/test_map_rows_name_real_tests.py`
Expected: 25 errors/failures, each `NameError: name '_problems' is not defined`.

- [ ] **Step 3: Write the reader**

Insert this block in the same file, between the `_AS_IN = ...` line and the `_HEAD = ...` line (two blank lines
before and after it):

```python
def _own_aliases(text: str) -> dict[str, str]:
    """The aliases a map's text defines, each to the file it stands for."""
    return {found["alias"]: found["path"] for found in _ALIAS.finditer(re.sub(r"\s+", " ", text))}


def _cells(line: str) -> list[str]:
    """A table line's cells, each stripped of whitespace and backticks."""
    return [cell.strip().replace("`", "") for cell in line.strip().removeprefix("|").removesuffix("|").split("|")]


def _tables(text: str) -> list[list[tuple[int, str]]]:
    """Every run of consecutive table lines, each line with its 1-based number."""
    runs: list[list[tuple[int, str]]] = []
    previous = False
    for number, line in enumerate(text.splitlines(), start=1):
        is_table = line.startswith("|")
        if is_table and not previous:
            runs.append([])
        if is_table:
            runs[-1].append((number, line))
        previous = is_table
    return runs


def _defines(tree: ast.Module, first: str, second: str | None) -> bool:
    """Whether a parsed test file defines the function `first`, or the method `second` of the class `first`."""
    if second is None:
        return any(isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef) and node.name == first for node in ast.walk(tree))
    return any(
        isinstance(node, ast.ClassDef) and node.name == first and any(
            isinstance(inner, ast.FunctionDef | ast.AsyncFunctionDef) and inner.name == second for inner in ast.walk(node))
        for node in tree.body)


def _reason(found: re.Match[str], aliases: dict[str, str], tests: dict[str, str]) -> str | None:
    """Why a reference does not resolve to a defined test, or None when it does."""
    path = found["path"]
    if found["alias"]:
        path = aliases.get(found["alias"])
        if path is None:
            return f"alias {found['alias']} is not defined"
    if found["base"]:
        named = [each for each in tests if each.rsplit("/", 1)[-1] == found["base"]]
        if not named:
            return f"no file named {found['base']} under tests/"
        if len(named) > 1:
            return f"{found['base']} names several files under tests/"
        path = named[0]
    if path not in tests:
        return f"no file {path}"
    try:
        tree = ast.parse(tests[path])
    except SyntaxError:
        return f"{path} does not parse"
    if _defines(tree, found["first"], found["second"]):
        return None
    if found["second"]:
        return f"no method {found['first']}.{found['second']} in {path}"
    return f"no function {found['first']} in {path}"


def _map_problems(name: str, maps: dict[str, str], tests: dict[str, str]) -> list[str]:
    """The report lines of one map."""
    text = maps[name]
    where = f"{MAPS}/{name}"
    problems: list[str] = []
    aliases: dict[str, str] = {}
    for number, line in enumerate(text.splitlines(), start=1):
        for found in _AS_IN.finditer(line):
            other = found["other"]
            if other in maps:
                aliases.update(_own_aliases(maps[other]))
            else:
                problems.append(f"{where}:{number}: Abbreviations: as in {other}: no such map")
    aliases.update(_own_aliases(text))
    for table in _tables(text):
        header = _cells(table[0][1])
        if "unlit test" not in header:
            continue
        for number, line in table[2:]:
            row = dict(zip(header, _cells(line), strict=False))
            if row.get("verdict", "").lower() == "left":
                continue
            for found in _REFERENCE.finditer(row.get("unlit test", "")):
                reason = _reason(found, aliases, tests)
                if reason is not None:
                    problems.append(f"{where}:{number}: {found[0]}: {reason}")
    return problems


def _problems(maps: dict[str, str], tests: dict[str, str]) -> list[str]:
    """Every reference of a checked row that names no defined test, as sorted, distinct report lines."""
    return sorted({problem for name in maps for problem in _map_problems(name, maps, tests)})
```

Notes for the reader of this code (do not paste as comments, the project forbids `#` comments):
- `_REFERENCE`'s look-behind `(?<![\w/])` is what stops `test_b.py` inside `tests/a/test_b.py` from matching as a
  basename, and stops `YZ` in `XYZ::x` or `R` in `tests/R::x` from matching as an alias.
- The as-in aliases are loaded first and the map's own definitions update over them, so a map's own alias wins.
- `dict(zip(header, cells, strict=False))` plus `.get(..., "")` reads a missing cell as empty; a table with no
  `verdict` column therefore has every row checked (see "Deviation from the spec").

- [ ] **Step 4: Run it to verify it passes**

Run: `timeout 300 uv run pytest -q tests/architecture/test_map_rows_name_real_tests.py`
Expected: `25 passed`.

Then: `uv run ruff check tests/architecture/` → `All checks passed!`; `uv run xarch check --strict` → `OK: no violations`.

- [ ] **Step 5: Commit**

```bash
git add tests/architecture/test_map_rows_name_real_tests.py
git commit -m "test: read the engine test map's references to unlit tests" -m "Pure reader over map and test text, proved by a table of 25 rows."
```

### Task 2: The guard on the real tree, the map correction, the write-up

**Files:**
- Modify: `tests/architecture/test_map_rows_name_real_tests.py` (add the guard)
- Modify: `docs/project/engine-test-map/test_paths.md:107`
- Create: `docs/project/artifacts/guards/map-rows-name-real-tests.md`

**Interfaces:**
- Consumes: `PROJECT`, `MAPS`, `_problems(maps, tests) -> list[str]` from Task 1.
- Produces: `test_every_map_row_names_a_test_that_exists()`.

- [ ] **Step 1: Write the guard (it will fail on the real tree)**

In `tests/architecture/test_map_rows_name_real_tests.py`, insert after the `_problems` function and before `_HEAD = ...`
(two blank lines on each side):

```python
def test_every_map_row_names_a_test_that_exists():
    maps = {path.name: path.read_text() for path in (PROJECT / MAPS).glob("*.md")}
    tests = {path.relative_to(PROJECT).as_posix(): path.read_text() for path in (PROJECT / "tests").rglob("*.py")}
    problems = _problems(maps, tests)
    assert problems == [], "\n".join(problems)
```

- [ ] **Step 2: Run it to verify it fails, naming the row**

Run: `timeout 300 uv run pytest -q tests/architecture/test_map_rows_name_real_tests.py::test_every_map_row_names_a_test_that_exists`
Expected: FAIL with exactly one line in the message:
`docs/project/engine-test-map/test_paths.md:107: tests/modules/runstore/adapters/test_local_run_tree.py::test_highest_attempt_counts_a_plain_file_in_an_attempts_place: no function test_highest_attempt_counts_a_plain_file_in_an_attempts_place in tests/modules/runstore/adapters/test_local_run_tree.py`

If it lists more lines (the tree moved since this plan was written), fix each the way spec section 6 says: find the test
that proves the row (the row's `am` test, its note, `git log -S'<old name>'`), put its name in the cell, keep the note
true, and add the row to the commit message. A row whose test cannot be found: stop and say so; do not delete the row
or change its verdict.

- [ ] **Step 3: Correct the map row**

In `docs/project/engine-test-map/test_paths.md`, line 107 is today:

```
| — | added | `tests/modules/runstore/adapters/test_local_run_tree.py::test_highest_attempt_counts_a_plain_file_in_an_attempts_place` | pins Finding 4 as it was; since `6e3be04` it is `test_highest_attempt_does_not_count_a_plain_file_in_an_attempts_place` and pins the fix |
```

Replace it with (the current test name, defined at `tests/modules/runstore/adapters/test_local_run_tree.py` l. 110
since `6e3be04`; the note drops "as it was" and the old name):

```
| — | added | `tests/modules/runstore/adapters/test_local_run_tree.py::test_highest_attempt_does_not_count_a_plain_file_in_an_attempts_place` | pins the fix of Finding 4 (since `6e3be04`) |
```

- [ ] **Step 4: Run the guard to verify it passes**

Run: `timeout 300 uv run pytest -q tests/architecture/test_map_rows_name_real_tests.py`
Expected: `26 passed`.

- [ ] **Step 5: Prove the guard catches the set-back cell**

Do not use `git stash` (the stash is shared with other worktrees). Run:
`git diff docs/project/engine-test-map/test_paths.md > /tmp/aud-1-1.patch && git apply -R /tmp/aud-1-1.patch && timeout 300 uv run pytest -q tests/architecture/test_map_rows_name_real_tests.py::test_every_map_row_names_a_test_that_exists; git apply /tmp/aud-1-1.patch`
Expected: the test FAILS with the `test_paths.md:107` line of Step 2, then the patch is re-applied.
Confirm with `git diff --stat` that `test_paths.md` shows the change again.

- [ ] **Step 6: Write the guard's write-up**

Create `docs/project/artifacts/guards/map-rows-name-real-tests.md` with exactly:

```markdown
# Guard: map rows name real tests

> What does this guard refuse, and why?

## Refuses

A row of a map under `docs/project/engine-test-map/` whose verdict is not `left` and whose `unlit` test cell names a
`tests/...py::name` (in full, by the map's alias, or by a unique file name) that does not exist: no such file, a file
that does not parse, or no function, class or method of that name in it.

## Why

The maintainer reads the map to land a milestone. A row that names a test that no longer exists says a behaviour is
proved when no test proves it, and a dead name hides that gap.

## Caught by

`tests/architecture/test_map_rows_name_real_tests.py`

## Standard

Review only.

## When it fires

The message lists every problem, one per line, as `<map>:<row line>: <reference>: <reason>`. For each, find the test
that now proves the row (from the row's `am` test, its note, and `git log -S'<old name>'`), put its name in the cell,
and keep the note true. Never drop the row's reference, never change its verdict to `left` to silence it, and never
loosen the guard. A row whose test cannot be found is a finding for the maintainer.
```

- [ ] **Step 7: Run every gate**

Run: `timeout 600 uv run pytest -q` → all pass (no failures, no new skips).
Run: `uv run ruff check` → `All checks passed!`
Run: `uv run xarch check --strict` → `OK: no violations`.
Run: `git status --short` → only the three files of this task (plus the spec and plan docs if uncommitted); nothing
under `unlit/`, `tests/scenario/`, `.claude/`, `architecture/`, nor `pyproject.toml` or `tests/architecture/test_rules.py`.

- [ ] **Step 8: Commit**

```bash
git add tests/architecture/test_map_rows_name_real_tests.py docs/project/engine-test-map/test_paths.md docs/project/artifacts/guards/map-rows-name-real-tests.md
git commit -m "test: every test-map row names a test that exists" -m "Guard under tests/architecture/, written up in docs/project/artifacts/guards/map-rows-name-real-tests.md.

Map rows corrected:
- test_paths.md:107: test_highest_attempt_counts_a_plain_file_in_an_attempts_place -> test_highest_attempt_does_not_count_a_plain_file_in_an_attempts_place, because commit 6e3be04 renamed the test when it fixed Finding 4; the note now says it pins the fix.

A test table with no verdict column (test_loader.md l. 86, documented in README.md l. 58) has every row checked rather than being reported."
```

## Self-review against the spec

- Section 2 scope 1-3: Task 1 (reader + table), Task 2 (guard, write-up, `test_paths.md:107`). Nothing in `.claude/`, `unlit/`, profile.
- Section 3 definitions: map (`glob("*.md")`, README yields nothing), cell text (`_cells`), test table (`_tables` + `unlit test` header, separator skipped by `table[2:]`), verdict (lower-cased, `left` only), the three reference forms and their look-behinds (`_REFERENCE`), alias definitions with whitespace normalised and the comma form (`_ALIAS`), `Abbreviations: as in` one level (`_AS_IN`), "defined" via `ast.walk` and `Class::name` via module-level `ClassDef` (`_defines`).
- Section 4 reasons: every reason string is produced by `_reason` or `_map_problems`, each pinned by a table row; the "no verdict column" reason is replaced, see "Deviation from the spec".
- Section 5 tests 1-20: 1 → Task 2 guard; 2.1-2.20 → the 25 rows (2.12 and 2.14 as two rows each; 2.17 as the deviation row; plus three Review Focus rows).
- Section 7 done-when: Task 2 Steps 4, 5, 6, 7.
<!-- task-pipeline: validated -->
