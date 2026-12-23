STEP LIMIT: never run the whole suite or whole folders in implement or review; run only the named tests, ruff and xarch; the verify step runs the gate.

# A3 planning: the rules FILES and SIZE Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Two pure rules, FILES and SIZE, that judge the subtasks of a read `Proposal`, with the two size limits
written once in `unlit/modules/planning/domain/limits.py`.

**Architecture:** One pure function per rule in `unlit/modules/planning/application/logic/` (`files_rule.py`,
`size_rule.py`), each from a `Proposal` to a `list[Finding]`, in the style of the existing `structure_rule.py`
(module constant `_RULE`, paths built from `CardDraft.path`). The limits are two constants in `domain/limits.py`,
imported by `size_rule.py` and both test files. No port, no I/O, no change to any existing file.

**Tech Stack:** Python 3.13, frozen dataclasses, pytest, `ruff`, `xarch`.

**Spec:** `docs/superpowers/specs/a3-planning-the-rules-7fdbaa61.md` (prepended below, verbatim). Parent spec and
plan: `git show docs/unlit-plan-v2-spec:docs/superpowers/specs/2026-12-16-unlit-plan-v2-design.md` and
`git show docs/unlit-plan-v2-spec:docs/superpowers/plans/2026-12-16-unlit-plan-v2.md` (Task 3).

---

## The spec (verbatim)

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

---

## Global Constraints

- STEP LIMIT: never run `uv run pytest -q -n 4` or a whole folder (`tests/`, `tests/modules/`,
  `tests/modules/planning/`). Run only:
  `uv run pytest -q tests/modules/planning/application/logic/test_files_rule.py tests/modules/planning/application/logic/test_size_rule.py`,
  `uv run ruff check`, `uv run xarch check --strict`.
- The limits are written once, in `planning/domain/limits.py` (`MAX_LINES = 300`, `MAX_FILES = 10`), and named
  everywhere else; a test writes `MAX_LINES + 1`, never `301`.
- No `#` comments in `unlit/` or `tests/` (tool directives stay). Docstrings state the contract only.
- Pydantic is not imported in `unlit/modules/planning/`. Frozen dataclasses and pure functions.
- Table rows are `pytest.param(..., id=...)`; a table test has no `if`, `match`, `try`, `for` or `while`.
- No temporary files, no wall-clock asserts, no `Fake*` class, no fake or mock of a planning port.
- Never loosen the profile, a guard, a gate or an existing test. Change no existing file (spec section 6).
- When `xarch check --strict` refuses after its `fix:` line was followed, or its `fix:` line asks for a change outside
  this card's five files, **stop and escalate**; do not rename, pad or move code to get past it.
- At most about 300 changed lines; this plan's code is about 245. If it clearly passes 300, escalate with the split
  FILES / SIZE (spec section 7).
- Line length is 140 (`ruff.toml`).

## Review Focus

1. **A repeated entry that is also malformed** (`("/a.py", "/a.py")`) and a third repeat (`("u/b.py", "u/b.py",
   "u/b.py")`): each malformed entry draws its own shape finding, never a repeat finding; every later repeat names the
   first entry, not the previous one. Pinned by `test_every_later_repeat_names_the_first_entry` (Task 1).
2. **A card that is not placed** (a subtask under a subtask, or under a parent that names no card) with empty or bad
   `files` and oversize `est_lines`: neither rule judges it, neither raises. Pinned by the `unplaced` and `orphan` rows
   of `test_a_story_is_not_judged` and by `test_only_subtasks_are_judged` (Task 1).
3. **A subtask with `est_lines` `None`** (STRUCTURE reports it; `judge_proposal` may still be called on it by hand):
   SIZE reports nothing and does not raise on `None > 300`. Pinned by `test_a_card_with_no_est_lines_is_not_reported`.
4. **Names that only look like the excluded ones**: `testsuite/x.py`, `unlit/my__init__.py`, a bare `__init__.py` at
   the root, `tests/__init__.py`. Expected: the first two are counted, the last two are not. Pinned by
   `test_a_nested_tests_folder_is_counted`.
5. **Findings of several cards**: they come in file order of the card at fault, and an empty proposal gives `[]` for
   both rules. Pinned by `test_findings_come_in_file_order` and `test_an_empty_proposal_has_no_finding` (FILES) and the
   empty row of `test_only_subtasks_are_judged` (SIZE).

---

### Task 1: The rules FILES and SIZE

**Files:**
- Create: `unlit/modules/planning/domain/limits.py`
- Create: `unlit/modules/planning/application/logic/files_rule.py`
- Create: `unlit/modules/planning/application/logic/size_rule.py`
- Test: `tests/modules/planning/application/logic/test_files_rule.py`
- Test: `tests/modules/planning/application/logic/test_size_rule.py`

Read first (do not change): `unlit/modules/planning/domain/proposal.py` (`CardDraft`, `CardDraft.path`,
`Proposal.subtasks`, `Proposal.level`), `unlit/modules/planning/domain/published.py` (`Finding`),
`unlit/modules/planning/application/logic/structure_rule.py` (the style: `_RULE`, a list of `Finding`),
`tests/modules/planning/builders.py` (`milestone`, `story`, `subtask`, `proposal`).

Builder facts the tests rely on: `subtask(key, parent, blocked_by=(), **changes)` makes a card with
`files=(f"unlit/{key}.py",)`, `est_lines=100`, `kind="behavior"` and applies `changes` with `dataclasses.replace`.
`proposal(*cards)` sets each card's `index` to its place, so in `proposal(milestone(), story("a"), subtask("a1", "a"))`
the subtask's path is `cards[2]`. A card's level is `None` when its parent names no card or is itself a subtask.

**Interfaces:**
- Consumes: `CardDraft` (`.path -> str`, `.files: tuple[str, ...]`, `.est_lines: int | None`), `Proposal`
  (`.subtasks -> tuple[CardDraft, ...]`), `Finding(rule: str, path: str, message: str)`.
- Produces (later tasks, `judge_proposal` in Task 7a, rely on these exact names):
  - `unlit.modules.planning.domain.limits.MAX_LINES: int = 300`, `MAX_FILES: int = 10`
  - `unlit.modules.planning.application.logic.files_rule.files_findings(proposal: Proposal) -> list[Finding]`
  - `unlit.modules.planning.application.logic.size_rule.counted_files(card: CardDraft) -> tuple[str, ...]`
  - `unlit.modules.planning.application.logic.size_rule.size_findings(proposal: Proposal) -> list[Finding]`

- [ ] **Step 1: Check where the new files go**

Run:
```
uv run xarch where unlit/modules/planning/domain/limits.py
uv run xarch where unlit/modules/planning/application/logic/files_rule.py
uv run xarch where unlit/modules/planning/application/logic/size_rule.py
```
Expected: `limits.py` in `domain/` of module `planning`, the two rules in `application/logic/` (libraries: none), all
unit tier. `limits.py`'s "tested by" names `test_limits.py`; do not write it (spec 3.1) unless Step 8 requires it.

- [ ] **Step 2: Write the failing FILES test**

Create `tests/modules/planning/application/logic/test_files_rule.py`:

```python
import dataclasses

import pytest

from tests.modules.planning.builders import milestone, proposal, story, subtask
from unlit.modules.planning.application.logic.files_rule import files_findings
from unlit.modules.planning.domain.published import Finding


def _finding(path: str, message: str) -> Finding:
    return Finding("FILES", path, message)


def _one_subtask(files: tuple[str, ...]):
    return proposal(milestone(), story("a"), subtask("a1", "a", files=files))


@pytest.mark.parametrize("entry, expected", [
    pytest.param("", [_finding("cards[2].files[0]", "is empty; an entry names a file")], id="empty"),
    pytest.param("/abs/x.py", [_finding("cards[2].files[0]", '"/abs/x.py" is absolute; a path is relative to the repository')],
                 id="absolute"),
    pytest.param("../x.py", [_finding("cards[2].files[0]", '"../x.py" has a ".." segment; a path has no . or .. segment')],
                 id="dot-dot"),
    pytest.param("a/./x.py", [_finding("cards[2].files[0]", '"a/./x.py" has a "." segment; a path has no . or .. segment')],
                 id="dot"),
    pytest.param("a\\x.py", [_finding("cards[2].files[0]", '"a\\x.py" has a backslash; a path uses / as its separator')],
                 id="backslash"),
    pytest.param("a//x.py", [_finding("cards[2].files[0]", '"a//x.py" has an empty segment')], id="double-slash"),
    pytest.param("a/", [_finding("cards[2].files[0]", '"a/" has an empty segment')], id="trailing-slash"),
    pytest.param("unlit/modules/planning/domain/proposal.py", [], id="nested"),
    pytest.param("README.md", [], id="top-level"),
])
def test_each_named_path_is_repository_relative(entry, expected):
    assert files_findings(_one_subtask((entry,))) == expected


def test_a_subtask_with_no_file_is_reported():
    assert files_findings(_one_subtask(())) == [_finding("cards[2].files", "a subtask names at least one file")]


def test_a_file_named_twice_in_one_card_is_reported():
    in_two_cards = proposal(milestone(), story("a"), subtask("a1", "a", files=("unlit/a.py",)),
                            subtask("a2", "a", blocked_by=("a1",), files=("unlit/a.py",)))

    assert files_findings(_one_subtask(("unlit/a.py", "unlit/a.py"))) == [
        _finding("cards[2].files[1]", '"unlit/a.py" is already cards[2].files[0]')]
    assert files_findings(in_two_cards) == []


def test_every_later_repeat_names_the_first_entry():
    given = _one_subtask(("/a.py", "/a.py", "unlit/b.py", "unlit/b.py", "unlit/b.py"))

    assert files_findings(given) == [
        _finding("cards[2].files[0]", '"/a.py" is absolute; a path is relative to the repository'),
        _finding("cards[2].files[1]", '"/a.py" is absolute; a path is relative to the repository'),
        _finding("cards[2].files[3]", '"unlit/b.py" is already cards[2].files[2]'),
        _finding("cards[2].files[4]", '"unlit/b.py" is already cards[2].files[2]'),
    ]


@pytest.mark.parametrize("given", [
    pytest.param(proposal(milestone(), dataclasses.replace(story("a"), files=("/abs.py",)), subtask("a1", "a")), id="story"),
    pytest.param(proposal(dataclasses.replace(milestone(), files=("/abs.py",)), story("a"), subtask("a1", "a")),
                 id="milestone"),
    pytest.param(proposal(milestone(), story("a"), subtask("a1", "a")), id="no-files"),
    pytest.param(proposal(milestone(), story("a"), subtask("a1", "a"), subtask("a2", "a1", files=())), id="unplaced"),
    pytest.param(proposal(milestone(), story("a"), subtask("a1", "a"), subtask("z1", "zz", files=("/abs.py",))),
                 id="orphan"),
])
def test_a_story_is_not_judged(given):
    assert files_findings(given) == []


def test_findings_come_in_file_order():
    given = proposal(milestone(), story("a"), subtask("a1", "a", files=("x//y.py",)), story("b"),
                     subtask("b1", "b", files=()))

    assert files_findings(given) == [
        _finding("cards[2].files[0]", '"x//y.py" has an empty segment'),
        _finding("cards[4].files", "a subtask names at least one file"),
    ]


def test_an_empty_proposal_has_no_finding():
    assert files_findings(proposal()) == []
```

- [ ] **Step 3: Write the failing SIZE test**

Create `tests/modules/planning/application/logic/test_size_rule.py`:

```python
import dataclasses

import pytest

from tests.modules.planning.builders import milestone, proposal, story, subtask
from unlit.modules.planning.application.logic.size_rule import counted_files, size_findings
from unlit.modules.planning.domain.limits import MAX_FILES, MAX_LINES
from unlit.modules.planning.domain.published import Finding

_TOO_MANY_FILES = f"names {MAX_FILES + 1} counted files; at most {MAX_FILES}, not counting __init__.py and tests/"
_TOO_MANY_LINES = f"est_lines is {MAX_LINES + 1}; at most {MAX_LINES}"


def _app_files(count: int) -> tuple[str, ...]:
    return tuple(f"unlit/app_{place}.py" for place in range(count))


def _one_subtask(**changes: object):
    return proposal(milestone(), story("a"), subtask("a1", "a", **changes))


def test_a_card_at_the_limits_passes():
    assert size_findings(_one_subtask(est_lines=MAX_LINES, files=_app_files(MAX_FILES))) == []


def test_a_card_over_300_lines_is_reported():
    assert size_findings(_one_subtask(est_lines=MAX_LINES + 1)) == [Finding("SIZE", "cards[2].est_lines", _TOO_MANY_LINES)]


def test_a_card_over_ten_counted_files_is_reported():
    assert size_findings(_one_subtask(files=_app_files(MAX_FILES + 1))) == [Finding("SIZE", "cards[2].files", _TOO_MANY_FILES)]


def test_package_files_and_test_files_are_not_counted():
    packages = ("unlit/__init__.py", "unlit/modules/__init__.py", "unlit/modules/planning/__init__.py")
    tests = tuple(f"tests/test_{place}.py" for place in range(6))
    given = _one_subtask(files=packages[:1] + _app_files(MAX_FILES)[:5] + tests + _app_files(MAX_FILES)[5:] + packages[1:])

    assert size_findings(given) == []
    assert counted_files(given.cards[2]) == _app_files(MAX_FILES)


def test_a_card_over_both_limits_is_reported_twice():
    given = _one_subtask(est_lines=MAX_LINES + 1, files=_app_files(MAX_FILES + 1))

    assert size_findings(given) == [Finding("SIZE", "cards[2].est_lines", _TOO_MANY_LINES),
                                    Finding("SIZE", "cards[2].files", _TOO_MANY_FILES)]


def test_a_nested_tests_folder_is_counted():
    card = subtask("a1", "a", files=("tests/x.py", "unlit/tests/x.py", "unlit/__init__.py", "testsuite/x.py",
                                     "unlit/my__init__.py", "__init__.py", "tests/__init__.py"))

    assert counted_files(card) == ("unlit/tests/x.py", "testsuite/x.py", "unlit/my__init__.py")


def test_a_card_with_no_est_lines_is_not_reported():
    assert size_findings(_one_subtask(est_lines=None)) == []


@pytest.mark.parametrize("given", [
    pytest.param(proposal(dataclasses.replace(milestone(), est_lines=MAX_LINES + 1, files=_app_files(MAX_FILES + 1)),
                          story("a"), subtask("a1", "a")), id="milestone"),
    pytest.param(proposal(milestone(), dataclasses.replace(story("a"), est_lines=MAX_LINES + 1, files=_app_files(MAX_FILES + 1)),
                          subtask("a1", "a")), id="story"),
    pytest.param(proposal(milestone(), story("a"), subtask("a1", "a"),
                          subtask("a2", "a1", est_lines=MAX_LINES + 1, files=_app_files(MAX_FILES + 1))), id="unplaced"),
    pytest.param(proposal(), id="empty"),
])
def test_only_subtasks_are_judged(given):
    assert size_findings(given) == []
```

- [ ] **Step 4: Run the tests to verify they fail**

Run:
```
uv run pytest -q tests/modules/planning/application/logic/test_files_rule.py tests/modules/planning/application/logic/test_size_rule.py
```
Expected: FAIL, both files at collection, with `ModuleNotFoundError: No module named
'unlit.modules.planning.application.logic.files_rule'` (resp. `...size_rule`).

- [ ] **Step 5: Write the limits**

Create `unlit/modules/planning/domain/limits.py`:

```python
MAX_LINES = 300
"""The most lines of code and tests (`est_lines`) one subtask may change."""

MAX_FILES = 10
"""The most counted files one subtask may name; `__init__.py` files and files under `tests/` are not counted."""
```

- [ ] **Step 6: Write the rule FILES**

Create `unlit/modules/planning/application/logic/files_rule.py`:

```python
from unlit.modules.planning.domain.proposal import CardDraft, Proposal
from unlit.modules.planning.domain.published import Finding

_RULE = "FILES"


def files_findings(proposal: Proposal) -> list[Finding]:
    """Every breach of the rule FILES by the subtasks of `proposal`, in file order of the card at fault; `[]` when it
    passes.

    A subtask names at least one file (else the one finding at `cards[i].files`). Each entry `cards[i].files[j]` draws
    at most one finding, the first that applies: empty, a backslash, absolute, a `.` or `..` segment, an empty
    segment, or the same string as an earlier entry of the card (the repeat names the first one). A milestone, a story
    or a card that is not placed is not judged. It raises nothing for any `Proposal`.
    """
    return [finding for card in proposal.subtasks for finding in _card_findings(card)]


def _card_findings(card: CardDraft) -> list[Finding]:
    if not card.files:
        return [Finding(_RULE, f"{card.path}.files", "a subtask names at least one file")]
    found: list[Finding] = []
    first: dict[str, int] = {}
    for place, entry in enumerate(card.files):
        message = _shape_problem(entry) or _repeat_problem(card, entry, first.get(entry))
        if message is not None:
            found.append(Finding(_RULE, f"{card.path}.files[{place}]", message))
        first.setdefault(entry, place)
    return found


def _shape_problem(entry: str) -> str | None:
    if entry == "":
        return "is empty; an entry names a file"
    if "\\" in entry:
        return f'"{entry}" has a backslash; a path uses / as its separator'
    if entry.startswith("/"):
        return f'"{entry}" is absolute; a path is relative to the repository'
    segments = entry.split("/")
    dot = next((each for each in segments if each in (".", "..")), None)
    if dot is not None:
        return f'"{entry}" has a "{dot}" segment; a path has no . or .. segment'
    if "" in segments:
        return f'"{entry}" has an empty segment'
    return None


def _repeat_problem(card: CardDraft, entry: str, earlier: int | None) -> str | None:
    return None if earlier is None else f'"{entry}" is already {card.path}.files[{earlier}]'
```

- [ ] **Step 7: Write the rule SIZE**

Create `unlit/modules/planning/application/logic/size_rule.py`:

```python
from unlit.modules.planning.domain.limits import MAX_FILES, MAX_LINES
from unlit.modules.planning.domain.proposal import CardDraft, Proposal
from unlit.modules.planning.domain.published import Finding

_RULE = "SIZE"


def counted_files(card: CardDraft) -> tuple[str, ...]:
    """The entries of `card.files` in their order, as written, without each entry whose last `/`-separated segment is
    `__init__.py` and each entry that starts with `tests/`. It raises nothing for any card."""
    return tuple(each for each in card.files if not each.startswith("tests/") and each.split("/")[-1] != "__init__.py")


def size_findings(proposal: Proposal) -> list[Finding]:
    """Every breach of the rule SIZE by the subtasks of `proposal`, in file order of the card at fault; `[]` when it
    passes.

    A subtask's `est_lines` above `MAX_LINES` is reported at `cards[i].est_lines` (`None` is not judged), and more than
    `MAX_FILES` counted files (`counted_files`) at `cards[i].files`, in that order; each message names the number found
    and the limit. A milestone, a story or a card that is not placed is not judged. It raises nothing for any
    `Proposal`.
    """
    return [finding for card in proposal.subtasks for finding in _card_findings(card)]


def _card_findings(card: CardDraft) -> list[Finding]:
    found: list[Finding] = []
    if card.est_lines is not None and card.est_lines > MAX_LINES:
        found.append(Finding(_RULE, f"{card.path}.est_lines", f"est_lines is {card.est_lines}; at most {MAX_LINES}"))
    counted = len(counted_files(card))
    if counted > MAX_FILES:
        message = f"names {counted} counted files; at most {MAX_FILES}, not counting __init__.py and tests/"
        found.append(Finding(_RULE, f"{card.path}.files", message))
    return found
```

- [ ] **Step 8: Run the tests, ruff and xarch**

Run:
```
uv run pytest -q tests/modules/planning/application/logic/test_files_rule.py tests/modules/planning/application/logic/test_size_rule.py
uv run ruff check
uv run xarch check --strict
```
Expected: `30 passed` (`test_files_rule.py`: 19, of which 9 rows of the path table and 5 rows of the not-judged
table; `test_size_rule.py`: 11, of which 4 rows of the not-judged table), ruff `All checks passed!`, xarch clean. Do
NOT run the whole suite or a folder.

If `xarch check --strict` reports something:
- `limits.py` reached by no test: follow its `fix:` line only when it stays inside this card's files (for example a
  `tests/modules/planning/domain/test_limits.py` asserting `MAX_LINES == 300` and `MAX_FILES == 10`); otherwise stop
  and escalate.
- `no-duplicates` or `no-twins` naming one of the new functions against another module: stop and escalate; do not
  rename or pad.
- Anything else: follow its `fix:` line inside these five files; never edit the profile or an existing file.

- [ ] **Step 9: Count the changed lines**

Run: `git add -N unlit/modules/planning tests/modules/planning && git diff --stat`
Expected: about 245 lines over the five new files. If it clearly passes 300, stop and escalate with the split FILES /
SIZE (spec section 7).

- [ ] **Step 10: Commit**

`PLAN_HASH` is the `Plan-Hash` value of the docs commit that carries this plan: `git log -1 --format='%(trailers:key=Plan-Hash,valueonly)' -- docs/superpowers/plans/a3-planning-the-rules-7fdbaa61.md`.

```bash
git add unlit/modules/planning/domain/limits.py \
  unlit/modules/planning/application/logic/files_rule.py \
  unlit/modules/planning/application/logic/size_rule.py \
  tests/modules/planning/application/logic/test_files_rule.py \
  tests/modules/planning/application/logic/test_size_rule.py
git commit -m "planning: the files rule and the size rule" \
  -m "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>" \
  -m "Plan-Hash: $PLAN_HASH"
```
<!-- task-pipeline: validated -->
