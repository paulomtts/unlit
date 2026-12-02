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
