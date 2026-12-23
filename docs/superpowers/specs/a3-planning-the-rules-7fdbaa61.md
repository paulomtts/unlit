# A3 planning: the rules FILES and SIZE: design

Card `7fdbaa61` (milestone M10 `unlit plan` v2, story R "structure and size"). It is the parent plan's Task 3 (A3),
blocked by card A2 (`2f5853af`, the rule STRUCTURE, commits `06099454` and `ae82f6d7`). It consumes what story A made:
`CardDraft` and `Proposal` in `unlit/modules/planning/domain/proposal.py`, `Finding` in
`unlit/modules/planning/domain/published.py`, and the test builders `milestone`, `story`, `subtask`, `proposal` in
`tests/modules/planning/builders.py`. It changes none of them.
Parent spec: `docs/superpowers/specs/2026-12-16-unlit-plan-v2-design.md`, called **PV2** below. Parent plan:
`docs/superpowers/plans/2026-12-16-unlit-plan-v2.md`, called **PP** below. Neither file is in this checkout's tree;
read them with `git show docs/unlit-plan-v2-spec:<path>`. Line numbers below are of those files at that branch head.

## 0. Step limit (read first)

In every step of this card (spec, plan, implement, review) **never run the whole suite** (no `uv run pytest -q -n 4`)
and never a whole folder such as `tests/`, `tests/modules/` or `tests/modules/planning/`. A step has a 30-minute
limit, and the whole suite with the run's temp folder on disk does not fit in it; steps of two earlier milestones were
killed for this. Run only the two test files this card names:

```
uv run pytest -q tests/modules/planning/application/logic/test_files_rule.py tests/modules/planning/application/logic/test_size_rule.py
```

plus `uv run ruff check` and `uv run xarch check --strict`. The run's own verify step runs the full gate after review.
The reviewer does not run the suite either.

The plan written from this spec must open with this exact first line:

```
STEP LIMIT: never run the whole suite or whole folders in implement or review; run only the named tests, ruff and xarch; the verify step runs the gate.
```

Where PP's "Global Constraints" (PP lines 21-22), PP's closing "Gates" step (PP lines 99-100) or PP Task 3 Step 4
(PP line 242) say to run more than that, this section wins.

## 1. Goal

Two pure functions judge the subtasks of a read proposal that STRUCTURE has accepted:

- **FILES** (PV2 **V4**, line 47; the row at PV2 line 159): each subtask names at least one file, and each entry is a
  plain repository-relative path, named once per card.
- **SIZE** (PV2 **V5**, line 48; the row at PV2 line 160): each subtask's `est_lines` is at most 300, and it names at
  most 10 counted files, where `__init__.py` files and files under `tests/` are not counted (PV2 section 12, Q2,
  lines 278-281).

The two limits are written once, in `unlit/modules/planning/domain/limits.py`.

## 2. Inherited constraints

- PV2 section 6, lines 151-152: a rule is one pure function in `planning/application/logic/`, one file per rule, from
  a `Proposal` to a list of `Finding(rule, path, message)`.
- PV2 section 6, lines 152-155: `judge_proposal` runs STRUCTURE first; when STRUCTURE reports nothing else runs, and
  otherwise the other rules run in the order of the table (FILES, then SIZE). So both rules may assume a well-formed
  tree, but they must still not raise on any `Proposal` (section 4).
- PV2 section 6, line 159 (FILES row): "A subtask names at least one file. Each entry is repo-relative: not empty,
  POSIX separators, not absolute, no `..` or `.` segment, and no entry twice in one card."
- PV2 section 6, line 160 (SIZE row): "`est_lines` is at most 300. A subtask names at most 10 files; `__init__.py`
  files and files under `tests/` are not counted (section 12, Q2). The two numbers are written once, in
  `planning/domain/limits.py`."
- PV2 section 12, Q2, lines 278-281: the count excludes `__init__.py` files and files under `tests/`; "lines stay the
  hard measure".
- PV2 section 5, lines 133-136: `files` is every repo-relative path the card creates or changes; `est_lines` is the
  planner's count of the lines of code and tests the card changes; only a subtask carries them.
- PV2 section 10, lines 246-248: every file is reached by a test of its tier (unit for `domain/` and
  `application/logic/`). Lines 254-255: a function a guard reports as a copy of one in another module is not renamed
  to pass; the card stops and escalates.
- PP Task 3, lines 216-245: the files, the interfaces, the paths, the guard wiring ("`domain/limits.py` is reached by
  `test_size_rule.py` through `size_rule.py`"), the test list and the commit line.
- PP "Global Constraints", lines 19-40 (lines 39-40: the limits written once and named everywhere else), and the
  card's M10 constraints: at most about 300 changed lines; `xarch where` before each new file; never loosen the
  profile, a guard, a gate or an existing test; no `#` comments in `unlit/` or `tests/` (tool directives stay);
  docstrings state the contract only; no Pydantic in `unlit/modules/planning/`; frozen dataclasses and pure
  functions; table rows are `pytest.param` with an `id`; a table test has no `if`, `match`, `try`, `for` or `while`;
  no temporary files (this card needs none); no test asserts on the wall clock; no new `Fake*` class and no fake or
  mock of a planning port (this card touches no port).

## 3. Behavior

### 3.1 The files and where they live

`uv run xarch where` answers (checked while writing this spec):

| File | Place | Tier and test |
|---|---|---|
| `unlit/modules/planning/domain/limits.py` (new) | `domain/` in module `planning`; may import its own `domain/`, `kernel/`, `kernel/logic/`; no clock, no I/O | unit; `xarch where` names `tests/modules/planning/domain/test_limits.py`, but PP line 232 and the card say it is reached by `test_size_rule.py` through `size_rule.py`, so no `test_limits.py` is written (as `published.py` has none) |
| `unlit/modules/planning/application/logic/files_rule.py` (new) | `application/logic/` in module `planning`: pure functions, one file per rule; may import its own `application/logic/` and `domain/`, `kernel/`, `kernel/logic/`; libraries: none; no clock, no I/O | unit, `tests/modules/planning/application/logic/test_files_rule.py` |
| `unlit/modules/planning/application/logic/size_rule.py` (new) | same part as above | unit, `tests/modules/planning/application/logic/test_size_rule.py` |
| the two test files (new) | tests of the files above; import from `tests/modules/planning/builders.py` and the planning domain and logic | unit |

If `xarch check --strict` reports `limits.py` as a file no test reaches, follow its `fix:` line when that line stays
inside this card's files (for example, a `test_limits.py`); when it asks for a change outside the card, stop and
escalate.

### 3.2 `domain/limits.py`

Two module constants, each with a one-line contract docstring:

- `MAX_LINES = 300`: the most lines of code and tests (`est_lines`) one subtask may change.
- `MAX_FILES = 10`: the most counted files (3.5) one subtask may name.

No other file of the module writes the numbers 300 or 10 for these limits; `size_rule.py` and both test files import
and name the constants (PP lines 39-40). A test that needs "one over the limit" writes `MAX_LINES + 1`.

### 3.3 Common contract of both rules

- Pure: no I/O, no clock, no global state. Never raises for any `Proposal` the A1 types can hold.
- Judges **subtasks only**: the cards of `proposal.subtasks` (the cards whose level is `"subtask"`), in file order. A
  milestone, a story, or a card that is not placed (level `None`) is never judged, whatever its `files` or
  `est_lines` hold (STRUCTURE judges those).
- Every finding has `rule == "FILES"` (resp. `"SIZE"`). An empty list means the rule passes.
- Order: file order of the card at fault; within one card, in the order given in 3.4 / 3.5.
- Paths are built from `CardDraft.path` (`cards[<i>]`) plus a suffix.
- Paths in messages are written in double quotes, as written in the file.

### 3.4 `files_findings(proposal: Proposal) -> list[Finding]` in `files_rule.py`

Rule id `"FILES"`, module constant `_RULE = "FILES"` (the sibling `structure_rule.py` style).

For each subtask with `files == ()`: one finding, and no other FILES finding for that card.

| Path | Message |
|---|---|
| `cards[<i>].files` | `a subtask names at least one file` |

Otherwise each entry `files[<j>]` = `p` is judged in order; the **first** row that matches gives the entry's one
finding, at path `cards[<i>].files[<j>]`:

| Condition | Message |
|---|---|
| `p == ""` | `is empty; an entry names a file` |
| `p` contains `\` | `"<p>" has a backslash; a path uses / as its separator` |
| `p` starts with `/` | `"<p>" is absolute; a path is relative to the repository` |
| a `/`-separated segment of `p` is `..` or `.` | `"<p>" has a "<seg>" segment; a path has no . or .. segment` (`<seg>` the first such segment) |
| a `/`-separated segment of `p` is empty (`a//x.py`, `a/`) | `"<p>" has an empty segment` |
| `p` equals an earlier entry `files[<j0>]` of the same card, as written | `"<p>" is already cards[<i>].files[<j0>]` |

Decisions:

- The duplicate check compares the strings as written (no normalisation); the repeat is reported at the later entry
  and every later repeat, naming the first. An entry that already drew a finding from an earlier row is still the
  "earlier entry" a later repeat names.
- The empty-segment row is not in the card's test list; it follows from "repo-relative" (PV2 line 159): `a//x.py` and
  a trailing `/` do not name one file of the repository. It is an addition of this spec, pinned by two rows of the
  table test (5, below).
- A path is not checked against the disk; a drive-letter form such as `C:/x.py` is not judged (out of scope).

### 3.5 `size_rule.py`

Rule id `"SIZE"`, `_RULE = "SIZE"`.

**`counted_files(card: CardDraft) -> tuple[str, ...]`**: the entries of `card.files`, in their order, without each
entry whose last `/`-separated segment is `__init__.py` and each entry that starts with `tests/`. Entries are counted
as written: a repeated entry counts each time (FILES reports the repeat). `unlit/tests/x.py` is counted (only the
top-level `tests/` folder is excluded). It raises nothing for any card.

**`size_findings(proposal: Proposal) -> list[Finding]`**: for each subtask, in this order:

| Condition | Path | Message |
|---|---|---|
| `est_lines` is not `None` and `est_lines > MAX_LINES` | `cards[<i>].est_lines` | `est_lines is <n>; at most <MAX_LINES>` |
| `len(counted_files(card)) > MAX_FILES` | `cards[<i>].files` | `names <n> counted files; at most <MAX_FILES>, not counting __init__.py and tests/` |

Both messages name the number found and the limit (PP line 229). `est_lines` equal to the limit, and exactly `MAX_FILES`
counted files, pass. `est_lines is None` is skipped (STRUCTURE reports it; SIZE does not raise on it). A card over
both limits gives two findings, `.est_lines` first.

## 4. Error paths

There are none to the caller: every breach is a `Finding`. Neither function raises on any value of `Proposal` or
`CardDraft`, including an empty `cards`, no milestone, a subtask with `est_lines` `None`, and an empty `files`.

## 5. Tests

Both files are **unit tier**: the three files are pure (`domain/` and `application/logic/`, which `xarch where`
places in the unit tier, 3.1) and touch no port, edge or wiring, so no `wired_app`, no fake and no temporary file.
Proposals are built with `milestone`, `story`, `subtask`, `proposal` from `tests/modules/planning/builders.py`
(`subtask(key, parent, files=(...), est_lines=...)`; `proposal(...)` numbers the cards, the milestone is `cards[0]`).
Each test asserts the whole result list with `==` against `Finding(rule, path, message)` values, so paths, messages
and order are pinned. Table tests use `pytest.mark.parametrize` over `pytest.param(..., id=...)` rows and contain no
`if`, `match`, `try`, `for` or `while`. The limits are named from `limits.py`, never written as numbers.

`tests/modules/planning/application/logic/test_files_rule.py`, from the card and PP lines 235-238:

1. `test_each_named_path_is_repository_relative` (table, one subtask at `cards[2]` with `files=(p,)`). Reported at
   `cards[2].files[0]` with the message of 3.4: `""`, `"/abs/x.py"`, `"../x.py"`, `"a/./x.py"`, `"a\\x.py"`, and
   added by this spec `"a//x.py"` and `"a/"`. Not reported (`[]`): `"unlit/modules/planning/domain/proposal.py"`,
   `"README.md"`.
2. `test_a_subtask_with_no_file_is_reported`: `files=()` gives exactly one finding at `cards[2].files`.
3. `test_a_file_named_twice_in_one_card_is_reported`: `files=("unlit/a.py", "unlit/a.py")` gives one finding at
   `cards[2].files[1]`, naming `cards[2].files[0]`; the same path in two different cards gives `[]`.
4. `test_a_story_is_not_judged`: a story (and the milestone) built with `dataclasses.replace(..., files=("/abs.py",))`
   or with no files, beside a valid subtask: `[]`.

`tests/modules/planning/application/logic/test_size_rule.py`, from the card and PP lines 239-241:

5. `test_a_card_at_the_limits_passes`: `est_lines=MAX_LINES` and `MAX_FILES` counted files: `[]`.
6. `test_a_card_over_300_lines_is_reported`: `est_lines=MAX_LINES + 1` gives one finding at `cards[2].est_lines`,
   `est_lines is 301; at most 300` (the message built from the constants).
7. `test_a_card_over_ten_counted_files_is_reported`: `MAX_FILES + 1` app files give one finding at `cards[2].files`.
8. `test_package_files_and_test_files_are_not_counted`: 10 app files, 6 `tests/...` files and 3 `.../__init__.py`
   files: `[]`; and `counted_files` of that card is exactly the 10 app files in their order.

Added by this spec, for inputs section 3 fixes that the list above does not reach:

9. `test_a_card_over_both_limits_is_reported_twice`: one subtask with `MAX_LINES + 1` lines and `MAX_FILES + 1`
   counted files gives `[.est_lines finding, .files finding]` in that order.
10. `test_a_nested_tests_folder_is_counted`: `counted_files` keeps `unlit/tests/x.py` and drops `tests/x.py` and
    `unlit/__init__.py`.

## 6. Out of scope

- The rule STRUCTURE (Task 2, done); the rules OVERLAP, DOCS-AFTER-CODE, COVERAGE and the metrics (story S, Tasks 4-6);
  `judge_proposal` and the verdict (Task 7a); the commands and the apply (story B).
- Any change to `tests/modules/planning/builders.py`, a package file (`__init__.py`), `proposal.py`, `published.py`,
  `errors.py`, `read_proposal.py`, `structure_rule.py` or any other existing file; any change to the modules `runs`,
  `runstore`, `workflow`, `kernel`, the profile `architecture/unlit/unlit.yaml` or `tests/architecture/`.
- Checking that a named path exists on disk, normalising paths, or judging Windows drive letters.

## 7. Size and split

About 170 changed lines (PP line 218): three small source files (about 80 lines) and two test files (about 100 lines).
No split is expected. If the count clearly passes 300, or a step nears 30 minutes, stop and escalate with the split
point: FILES (`files_rule.py` and its test) and SIZE (`limits.py`, `size_rule.py` and its test) as two cards. Do not
split without escalating.

## 8. Commit

One commit, message `planning: the files rule and the size rule`, with the `Co-Authored-By` trailer and the
`Plan-Hash` trailer the run's commit step requires.
