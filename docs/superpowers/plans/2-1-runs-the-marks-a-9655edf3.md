# 2.1 runs: the marks a finished run may write — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add `unfinished_marks` (pure: `done` over `in_progress` only) and `MarkRepairService.finish` (writes those marks with the same warnings and notices as `repair`), sharing one private body with `repair`.

**Architecture:** `unfinished_marks` sits beside `missing_marks` in the logic file and returns the same `Mark`. `MarkRepairService` gets a private `_write_marks(..., find)` holding today's body of `repair`; `repair` passes `missing_marks`, `finish` passes `unfinished_marks`. Nothing calls `finish` yet (card 2.2 adds the caller).

**Tech Stack:** Python 3.13, pytest (+ xdist), ruff, xarch. Tests run real code via `wired(...)` from `tests/modules/runs/application/wired.py`.

**Spec:** `docs/superpowers/specs/2-1-runs-the-marks-a-9655edf3.md` (copied in full below, before the tasks).

## Global Constraints

- Gates: `uv run pytest -q -n 4`, `uv run ruff check`, `uv run xarch check --strict` all green.
- At most about 300 changed lines (code and tests) by `git diff -M --numstat`; estimate is ~110.
- No `#` comments in `unlit/` or `tests/` (tool directives such as `# noqa` stay).
- Docstrings state the contract only (no history, implementation, or comparison with `am`).
- Real code with only the edges faked; no existing test edited (`test_missing_marks` and every test in `test_mark_repair_service.py` stay byte-for-byte as they are).
- `Mark`, `missing_marks`, and the answers and docstring contract of `repair` do not change.
- No new file, port, command, option, event kind, exit code, or stored shape. No change in `architecture/`, `tests/architecture/`, `ruff.toml`, `tests/fakes/`, `tests/recordings/`, `pyproject.toml`, `uv.lock`.
- The `xarch` guard `no-duplicates` (`min_statements: 4`) refuses a copy of `repair`'s body: both entry points share one private method.
- STEP LIMIT: never run the whole suite or whole folders in a step; run the named test files only. The verify step runs the full gate.
- Stop conditions (stop and report, do not work around): `xarch check --strict` reports `finish` or `unfinished_marks` as used by tests only; the change passes about 300 lines; a guard's `fix:` line asks for a change outside the four files.

## Review Focus

1. A card the board shows in a status of another case (`In_Progress`) while the run says `DONE`: must be marked, with `was` kept exactly as the board gave it. Pinned in Task 1 (`In_Progress` and `DONE` rows).
2. A person set a built card back to `todo` (or `blocked`) after the run recorded it `done`: `finish` must never write over it. Pinned in Task 1 (board-status table) and Task 2 (`test_finish_leaves_a_built_card_a_person_set_to_todo`).
3. `finish` called with only part of a story's subtasks: a card not in `subtask_ids` must not be read or written, even if the run recorded it `done`. Pinned in Task 2 (`test_finish_reads_no_card_it_was_not_given`).
4. `finish` called twice (the end-of-run pass may repeat after a resume): the second call writes and records nothing. Pinned in Task 2 (`test_finish_a_second_time_writes_and_records_nothing`).
5. The board refuses one write (roll-up too deep) in the middle of a story: the warning is answered and recorded, and the next card is still marked, in `subtask_ids` order. Pinned in Task 2 (`test_a_board_refusal_of_one_mark_is_a_warning_and_the_next_card_is_still_marked`).

---

## The spec

<!-- spec copied verbatim -->

# 2.1 runs: the marks a finished run may write (plan card 3.1)

Card `9655edf3-a242-422e-9f7b-8c134bd2f717`. Parent design: `docs/superpowers/specs/2026-12-30-small-faults-design.md`,
fault 3 (F3.1, F3.2). Plan: `docs/superpowers/plans/2026-12-30-small-faults.md`, "Card 3.1". Where this spec and the
plan or the design differ, the card is right.

## 1. Goal

A way to write `done` over `in_progress` only, for the cards a caller names, with the warnings and notices that the
lane's mark repair gives today. Nothing calls it in this card; card 2.2 (plan card 3.2) adds the caller.

## 2. Inherited constraints

- **Only `in_progress` becomes `done`** (design 5.2, F3.1, line 248; 5.3 "`in_progress` only", line 266). The run
  writes `in_progress` when a card starts, and nothing else of the run leaves a built card there.
- **Every other board status is left as it is**, in particular a `todo` that a person set (design 5.2, F3.2, line 252).
- **The write is the warning and the notice `mark_repaired` of today**: `re-applied the mark 'done' on <card>: the
  board said 'in_progress'` (design 5.2, F3.1, lines 250-251).
- **Rejected: the lane's `repair`, which also writes over `todo`** (design 5.3, lines 266-267). So `repair` stays as it
  is and a new entry point is added.
- Plan "Rules for every card": gates green, at most about 300 changed lines, no `#` comments, contract-only docstrings,
  real code with only the edges faked, no existing test edited, nothing stored changes shape.

## 3. Behaviour

### 3.1 `unfinished_marks` (in `unlit/modules/runs/application/logic/missing_marks.py`)

```
unfinished_marks(rows: Sequence[tuple[str, str]], board: Mapping[str, str]) -> list[Mark]
```

- `rows` are `(card id, run status)` pairs; `board` maps a card id to its board status.
- For each row, in the order of `rows`: when the run status is `done` and the card's board status is `in_progress`,
  answer `Mark(card_id, "done", was)`, where `was` is the board status exactly as `board` gave it.
- Statuses compare in lower case: run `DONE` counts as `done`; board `In_Progress` counts as `in_progress`, and its
  `was` stays `In_Progress`.
- No mark for: a row whose run status is anything but `done` (`started`, `escalated`, `stopped`, `pending`, ...); a
  board status other than `in_progress` (`todo`, `blocked`, `done`, `merged`, `canceled`, `archived`, any case); a card
  that `board` lacks.
- `[]` when no row needs a mark. Pure: reads and writes nothing.
- `Mark` and `missing_marks` do not change.

### 3.2 `MarkRepairService.finish` (in `unlit/modules/runs/application/services/mark_repair_service.py`)

```
finish(self, story_id: str, subtask_ids: Sequence[str], root: Path, *, run_id: str) -> list[str]
```

Everything `repair` does and answers, with the marks of `unfinished_marks` in place of `missing_marks`:

- The records must already be located. A run the records lack, or one with no story `story_id`, answers `[]` and no
  card is read.
- Only the cards of `subtask_ids` that have a subtask row in the story are read from the board (one `show` each). An id
  with no subtask row gets no mark. A card the board no longer has (`CardNotFoundError`) gets no mark.
- Each mark is written with `set_card_status` (rolled up to the ancestors) and answers
  `re-applied the mark 'done' on <card>: the board said '<was>'`.
- A board refusal of a write (`CardStatusError`) answers `could not re-apply the mark 'done' on <card>: <error>`, and
  the next mark is still tried.
- Each warning is also recorded as a `warning` notice of the held run, `{"code": "mark_repaired" |
  "mark_not_repaired", "text": <warning>}`, at the story `story_id` and the card; a notice the store refuses is
  dropped (as in `repair`).
- Warnings come in the order of `subtask_ids`.
- Any other error propagates; marks written before it stay.
- Safe to repeat: once the marks are written, a second call writes and records nothing and answers `[]`.
- A card the board shows `todo` (or any status but `in_progress`) is never written, even when the run recorded it
  `done`.

### 3.3 One body for both

`repair` and `finish` share one private method holding the body that `repair` has today; each passes its finder
(`missing_marks` or `unfinished_marks`). The `xarch` guard `no-duplicates` (`architecture/unlit/unlit.yaml:376`,
`min_statements: 4`) refuses a copy. A suggested shape:

```python
def _write_marks(self, story_id, subtask_ids, root, run_id, find: Callable[[Sequence[tuple[str, str]], Mapping[str, str]], list[Mark]]) -> list[str]:
```

`repair`'s answers, its docstring's contract and its tests do not change. `finish` gets its own contract docstring
(the list of 3.2). The class docstring is widened to name both: it writes the marks the board missed, or, through
`finish`, only `done` over `in_progress`.

## 4. Error paths

| Condition | `finish` answers | Board | Notices |
|---|---|---|---|
| run not in the records, or no story `story_id` | `[]` | not read | none |
| card in `subtask_ids` without a subtask row | no warning for it | not read | none |
| card gone from the board | no warning for it | read, not written | none |
| `set_card_status` raises `CardStatusError` | `could not re-apply ...` warning; next mark tried | as the board left it | `mark_not_repaired` |
| any other error of the board or store | propagates | earlier marks stay | earlier notices stay |
| notice refused by the store | warning still answered | written | dropped |

Note for the refusal row: `RollupService.set_status` (`unlit/modules/workflow/application/services/rollup.py:19-55`)
writes the card before it walks the ancestors, so on the `CHAIN` board the card `S` is written `done` and only the
roll-up is refused. The test asserts the answer, the notices and the next card, not `S`'s status.

## 5. Tests

### 5.1 Logic tier: `tests/modules/runs/application/logic/test_missing_marks.py` (add)

Tier: logic (pure function, no ports). Why: `unfinished_marks` is pure; a table pins every status combination cheaply.
Each test is one `pytest.mark.parametrize` table, every row a `pytest.param` with an `id`. `unfinished_marks` is added
to the file's import (a second import line or the existing one widened; the existing test body is not touched).

- `test_a_done_row_the_board_shows_in_progress_gets_done`: rows
  - `[("c", "done")]`, `{"c": "in_progress"}` -> `[Mark("c", "done", "in_progress")]`
  - `[("c", "done")]`, `{"c": "In_Progress"}` -> `[Mark("c", "done", "In_Progress")]` (was as given)
  - `[("c", "DONE")]`, `{"c": "in_progress"}` -> `[Mark("c", "done", "in_progress")]` (run status in lower case)
  - `[("a", "done"), ("b", "done")]`, `{"a": "in_progress", "b": "in_progress"}` -> marks for `a` then `b` (order)
- `test_a_done_row_in_any_other_board_status_gets_no_mark`: `[("c", "done")]` against each of `todo`, `blocked`,
  `done`, `merged`, `canceled`, `archived`, and a card `board` lacks (`{}`): `[]` each.
- `test_a_row_that_is_not_done_gets_no_mark`: run status `started`, `escalated`, `stopped`, `pending` against board
  `in_progress`: `[]` each.

All three fail before the card's code (import error: `unfinished_marks` does not exist).

### 5.2 Service tier on the wired board and store: `tests/modules/runs/application/services/test_mark_repair_service.py` (add)

Tier: application service, wired as `bootstrap/` wires it (`wired(...)` from `tests/modules/runs/application/wired.py`),
real board and real run store in the sandbox; nothing faked but the edges. Why: the contract is about what the real
board shows and what the real store records. Use the file's `a_board`, `a_repair`, `the_run`, `warnings_of`, `BOARD`,
`CHAIN`, `REPO`, and `a_run().id` as the run id held with `records.hold(run_id, ())`. The file's tests are plain
functions; the new ones follow it (each names one scenario of the card).

- `test_finish_writes_done_over_in_progress_and_records_the_notice`: `a_board(BOARD, lambda w: the_run(w, "done"))`;
  `finish(ids["1"], [ids["11"], ids["12"]], ...)` inside the hold. Expect answer
  `["re-applied the mark 'done' on <12>: the board said 'in_progress'"]`, statuses
  `{"1": "done", "11": "done", "12": "done"}` (story by the roll-up), and `warnings_of(w) ==
  [("mark_repaired", ids["1"], ids["12"], <warning>)]`.
- `test_finish_leaves_a_built_card_a_person_set_to_todo`: a local board like `BOARD` with `12` at `todo`, run recording
  `12` `done`. Expect answer `[]`, `12` still `todo`, no warning notice.
- `test_finish_reads_no_card_it_was_not_given`: `BOARD` with the run recording `12` `done`; `finish` with
  `subtask_ids=[ids["11"]]`. Expect answer `[]`, `12` still `in_progress`, no warning notice.
- `test_finish_a_second_time_writes_and_records_nothing`: as the first test, `finish` twice in one hold. Expect first
  answer of length 1, second `[]`, statuses all `done`, notice codes `["mark_repaired"]`.
- `test_a_board_refusal_of_one_mark_is_a_warning_and_the_next_card_is_still_marked`: `CHAIN` plus a seed
  `CardSeed("T", parent="A0", status="in_progress")` (depth 1, so its roll-up is not refused); the run's story
  `ids["A16"]` with subtasks `S` and `T`, both `done`; `finish(ids["A16"], [ids["S"], ids["T"]], ...)`. Expect answer
  `[could not re-apply the mark 'done' on <S>: exceeded maximum ancestry depth, re-applied the mark 'done' on <T>: the
  board said 'in_progress']`, `T` reads `done`, and notices `[("mark_not_repaired", A16, S, ...), ("mark_repaired",
  A16, T, ...)]` in that order.

All five fail before the card's code (`finish` does not exist). No guard passes today, as the card says.

### 5.3 Run in a step

```
uv run pytest -q tests/modules/runs/application/logic/test_missing_marks.py tests/modules/runs/application/services/test_mark_repair_service.py
uv run ruff check
uv run xarch check --strict
```

The existing tests of both files must stay green unchanged; one that fails is a finding to report, not to adapt.

## 6. Out of scope

- Any caller of `finish` or `unfinished_marks`: the end-of-run pass, the write-lock try and the flush (F3.3-F3.5)
  belong to card 2.2 (plan card 3.2).
- The README (card 2.2).
- `missing_marks`, `Mark`, the answers of `repair`, and their tests: unchanged.
- No new file, port, command, option, event kind, exit code, or stored shape. No change in `architecture/`,
  `tests/architecture/`, `ruff.toml`, `tests/fakes/`, `tests/recordings/`, `pyproject.toml`, `uv.lock`.

## 7. Stop conditions

- `uv run xarch check --strict` reports `finish` or `unfinished_marks` as used by tests only: stop and say so; do not
  add a caller.
- The change passes about 300 lines by `git diff -M --numstat` (code and tests): stop and say so.
- A guard refuses and its `fix:` line asks for a change outside the four files: stop and say so.

## 8. Size

About 30 lines of code and 80 of tests (card estimate 110), in four existing files.

---

## File Structure

| File | Change | Responsibility |
|---|---|---|
| `unlit/modules/runs/application/logic/missing_marks.py` | modify (add `unfinished_marks`) | the pure finders of the marks a board should carry |
| `tests/modules/runs/application/logic/test_missing_marks.py` | modify (widen the import and add three tests at the end) | logic-tier tables for the finders |
| `unlit/modules/runs/application/services/mark_repair_service.py` | modify (extract `_write_marks`, add `finish`, widen class docstring) | writing the marks to the board and recording the notices |
| `tests/modules/runs/application/services/test_mark_repair_service.py` | modify (append five tests at the end; imports unchanged) | service-tier tests on the wired board and store |

---

### Task 1: `unfinished_marks` — only `done` over `in_progress`

**Files:**
- Modify: `unlit/modules/runs/application/logic/missing_marks.py` (append after `missing_marks`, after line 38)
- Test: `tests/modules/runs/application/logic/test_missing_marks.py` (widen the import on line 3; append three tests at the end of the file)

**Interfaces:**
- Consumes: `Mark(card_id: str, status: str, was: str)` (frozen dataclass, already in `missing_marks.py`).
- Produces: `unfinished_marks(rows: Sequence[tuple[str, str]], board: Mapping[str, str]) -> list[Mark]` in `unlit.modules.runs.application.logic.missing_marks`. Task 2 imports it.

- [ ] **Step 1: Write the failing tests**

In `tests/modules/runs/application/logic/test_missing_marks.py`, widen line 3 to the merged import (a second import line from the same module fails `ruff check` rule `I001`). The body of `test_missing_marks` is not touched:

```python
from unlit.modules.runs.application.logic.missing_marks import Mark, missing_marks, unfinished_marks
```

Then append at the end of the file (after `test_missing_marks`, two blank lines before each decorator):

```python
@pytest.mark.parametrize("rows, board, expected", [
    pytest.param([("c", "done")], {"c": "in_progress"}, [Mark("c", "done", "in_progress")],
                 id="done in the run and in_progress on the board"),
    pytest.param([("c", "done")], {"c": "In_Progress"}, [Mark("c", "done", "In_Progress")],
                 id="the board status in another case is kept as given"),
    pytest.param([("c", "DONE")], {"c": "in_progress"}, [Mark("c", "done", "in_progress")],
                 id="the run status compares in lower case"),
    pytest.param(
        [("a", "done"), ("b", "done")], {"a": "in_progress", "b": "in_progress"},
        [Mark("a", "done", "in_progress"), Mark("b", "done", "in_progress")],
        id="marks keep the order of the rows",
    ),
])
def test_a_done_row_the_board_shows_in_progress_gets_done(rows, board, expected):
    assert unfinished_marks(rows, board) == expected


@pytest.mark.parametrize("board", [
    pytest.param({"c": "todo"}, id="todo a person set"),
    pytest.param({"c": "blocked"}, id="blocked"),
    pytest.param({"c": "done"}, id="done"),
    pytest.param({"c": "merged"}, id="merged"),
    pytest.param({"c": "canceled"}, id="canceled"),
    pytest.param({"c": "archived"}, id="archived"),
    pytest.param({"c": "TODO"}, id="todo in another case"),
    pytest.param({}, id="a card the board lacks"),
])
def test_a_done_row_in_any_other_board_status_gets_no_mark(board):
    assert unfinished_marks([("c", "done")], board) == []


@pytest.mark.parametrize("run_status", [
    pytest.param("started", id="started"),
    pytest.param("escalated", id="escalated"),
    pytest.param("stopped", id="stopped"),
    pytest.param("pending", id="pending"),
])
def test_a_row_that_is_not_done_gets_no_mark(run_status):
    assert unfinished_marks([("c", run_status)], {"c": "in_progress"}) == []
```

- [ ] **Step 2: Run the tests to verify they fail**

Run: `uv run pytest -q tests/modules/runs/application/logic/test_missing_marks.py`
Expected: collection error, `ImportError: cannot import name 'unfinished_marks' from 'unlit.modules.runs.application.logic.missing_marks'`.

- [ ] **Step 3: Write the implementation**

Append to `unlit/modules/runs/application/logic/missing_marks.py`, after `missing_marks` (two blank lines before it). The imports at the top (`Mapping`, `Sequence`) already cover it:

```python
def unfinished_marks(rows: Sequence[tuple[str, str]], board: Mapping[str, str]) -> list[Mark]:
    """The marks `done` a finished run may write, one per `(card id, run status)` row of `rows` that needs one, in the
    order of `rows`.

    `board` maps a card id to its board status. A row run `done` whose board status is `in_progress` gets `done`; any
    other row, a row whose board status is anything else (`todo`, `blocked`, `done`, `merged`, `canceled`,
    `archived`, ...), and a row whose card `board` lacks, gets none. Statuses compare in lower case; `was` is the board
    status exactly as given. `[]` when no row needs a mark. Reads and writes nothing.
    """
    return [
        Mark(card_id, "done", board[card_id])
        for card_id, run_status in rows
        if run_status.lower() == "done" and board.get(card_id, "").lower() == "in_progress"
    ]
```

- [ ] **Step 4: Run the tests to verify they pass**

Run: `uv run pytest -q tests/modules/runs/application/logic/test_missing_marks.py`
Expected: all pass (the 13 rows of `test_missing_marks` plus 4 + 8 + 4 new rows = 29 passed).

Run: `uv run ruff check unlit/modules/runs/application/logic/missing_marks.py tests/modules/runs/application/logic/test_missing_marks.py`
Expected: `All checks passed!` .

Do not run `xarch check --strict` as a pass criterion yet: until Task 2 adds `finish`, `unfinished_marks` has no caller in `unlit/`. It is checked in Task 2.

- [ ] **Step 5: Commit**

```bash
git add unlit/modules/runs/application/logic/missing_marks.py tests/modules/runs/application/logic/test_missing_marks.py
git commit -m "feat(runs): unfinished_marks finds done over in_progress only"
```

---

### Task 2: `MarkRepairService.finish` on one body shared with `repair`

**Files:**
- Modify: `unlit/modules/runs/application/services/mark_repair_service.py` (whole file: lines 1-8 imports, line 12 class docstring, lines 19-51 `repair`; `_status` at lines 53-59 unchanged)
- Test: `tests/modules/runs/application/services/test_mark_repair_service.py` (append five tests after line 132; no import changes — `CardSeed`, `a_run`, `a_story_run`, `a_subtask_run`, `REPO`, `BOARD`, `CHAIN`, `a_board`, `a_repair`, `the_run`, `warnings_of` are already there)

**Interfaces:**
- Consumes: `unfinished_marks(rows, board) -> list[Mark]` and `missing_marks(rows, board) -> list[Mark]` and `Mark` from `unlit.modules.runs.application.logic.missing_marks` (Task 1).
- Consumes (tests): `wired(cards=...) -> Wired`, `Wired.ids: dict[str, str]` (seed name → card id), `Wired.statuses() -> dict[str, str]` (seed name → board status), `CardSeed(name, parent=None, status="todo")`, `records.hold(run_id, ())` context manager.
- Produces: `MarkRepairService.finish(self, story_id: str, subtask_ids: Sequence[str], root: Path, *, run_id: str) -> list[str]`. Card 2.2 calls it.

- [ ] **Step 1: Write the failing tests**

Append to the end of `tests/modules/runs/application/services/test_mark_repair_service.py` (two blank lines before each `def`):

```python
def test_finish_writes_done_over_in_progress_and_records_the_notice():
    w = a_board(BOARD, lambda w: the_run(w, "done"))
    run_id = a_run().id

    with w.app.ports.runs.records.hold(run_id, ()):
        answered = a_repair(w).finish(w.ids["1"], [w.ids["11"], w.ids["12"]], REPO, run_id=run_id)

    warning = f"re-applied the mark 'done' on {w.ids['12']}: the board said 'in_progress'"
    assert (answered, w.statuses(), warnings_of(w)) == (
        [warning], {"1": "done", "11": "done", "12": "done"}, [("mark_repaired", w.ids["1"], w.ids["12"], warning)],
    )


def test_finish_leaves_a_built_card_a_person_set_to_todo():
    cards = [
        CardSeed("1", status="in_progress"),
        CardSeed("11", parent="1", status="done"),
        CardSeed("12", parent="1", status="todo"),
    ]
    w = a_board(cards, lambda w: the_run(w, "done"))
    run_id = a_run().id

    with w.app.ports.runs.records.hold(run_id, ()):
        answered = a_repair(w).finish(w.ids["1"], [w.ids["11"], w.ids["12"]], REPO, run_id=run_id)

    assert (answered, w.statuses()["12"], warnings_of(w)) == ([], "todo", [])


def test_finish_reads_no_card_it_was_not_given():
    w = a_board(BOARD, lambda w: the_run(w, "done"))
    run_id = a_run().id

    with w.app.ports.runs.records.hold(run_id, ()):
        answered = a_repair(w).finish(w.ids["1"], [w.ids["11"]], REPO, run_id=run_id)

    assert (answered, w.statuses()["12"], warnings_of(w)) == ([], "in_progress", [])


def test_finish_a_second_time_writes_and_records_nothing():
    w = a_board(BOARD, lambda w: the_run(w, "done"))
    run_id = a_run().id
    repair = a_repair(w)

    with w.app.ports.runs.records.hold(run_id, ()):
        first = repair.finish(w.ids["1"], [w.ids["11"], w.ids["12"]], REPO, run_id=run_id)
        second = repair.finish(w.ids["1"], [w.ids["11"], w.ids["12"]], REPO, run_id=run_id)

    assert (len(first), second, w.statuses(), [code for code, _, _, _ in warnings_of(w)]) == (
        1, [], {"1": "done", "11": "done", "12": "done"}, ["mark_repaired"],
    )


def test_a_board_refusal_of_one_mark_is_a_warning_and_the_next_card_is_still_marked():
    w = a_board([*CHAIN, CardSeed("T", parent="A0", status="in_progress")], lambda w: a_run([a_story_run(
        w.ids["A16"], [a_subtask_run(w.ids["S"], "done"), a_subtask_run(w.ids["T"], "done")],
    )]))
    run_id = a_run().id

    with w.app.ports.runs.records.hold(run_id, ()):
        answered = a_repair(w).finish(w.ids["A16"], [w.ids["S"], w.ids["T"]], REPO, run_id=run_id)

    refused = f"could not re-apply the mark 'done' on {w.ids['S']}: exceeded maximum ancestry depth"
    marked = f"re-applied the mark 'done' on {w.ids['T']}: the board said 'in_progress'"
    assert (answered, w.statuses()["T"], warnings_of(w)) == (
        [refused, marked], "done",
        [("mark_not_repaired", w.ids["A16"], w.ids["S"], refused), ("mark_repaired", w.ids["A16"], w.ids["T"], marked)],
    )
```

Notes for the engineer:
- `a_board` records the run under `a_run().id` and the tests hold that same id, so `finish`'s notices land on the held run.
- In the refusal test, `S` sits 17 levels deep, so `RollupService.set_status` writes `S` before it refuses the roll-up; the test does not assert `S`'s status on purpose. `T` hangs off `A0` (depth 1), so its roll-up is not refused.
- If the `[("mark_not_repaired", ...), ("mark_repaired", ...)]` line exceeds the line length ruff allows (check `ruff.toml`), break it into one tuple per line inside the list.

- [ ] **Step 2: Run the tests to verify they fail**

Run: `uv run pytest -q tests/modules/runs/application/services/test_mark_repair_service.py`
Expected: the five new tests FAIL with `AttributeError: 'MarkRepairService' object has no attribute 'finish'`; the six existing tests pass.

- [ ] **Step 3: Write the implementation**

Replace the whole content of `unlit/modules/runs/application/services/mark_repair_service.py` with the following. `repair`'s docstring is kept word for word; its body moves into `_write_marks` unchanged except that `missing_marks(rows, board)` becomes `find(rows, board)`. `_status` is unchanged.

```python
from collections.abc import Callable, Mapping, Sequence
from pathlib import Path

from unlit.modules.runs.application.logic.missing_marks import Mark, missing_marks, unfinished_marks
from unlit.modules.runs.application.ports.run_records import RunRecords
from unlit.modules.runs.application.ports.runs_board import RunsBoard
from unlit.modules.runs.application.ports.workflow_steps import WorkflowSteps
from unlit.modules.runs.domain.errors import BoardError, CardStatusError


class MarkRepairService:
    """Writes again, for a story's subtasks as the run record has them, the marks the board missed, or, through
    `finish`, only `done` over `in_progress`."""

    def __init__(self, records: RunRecords, board: RunsBoard, steps: WorkflowSteps) -> None:
        self._records = records
        self._board = board
        self._steps = steps

    def repair(self, story_id: str, subtask_ids: Sequence[str], root: Path, *, run_id: str) -> list[str]:
        """Write each mark the board of the repository at `root` missed for the subtasks `subtask_ids` of the story
        `story_id`, as the run `run_id` recorded them, and answer one warning per mark, in the order of `subtask_ids`.

        The records must already be located. A run the records lack, or one with no story `story_id`, answers `[]` with
        no card read. An id with no subtask row in the story, and a card the board no longer has, get no mark. Each mark
        is written with `set_card_status` (rolled up) and answers `re-applied the mark '<status>' on <card>: the board
        said '<was>'`; a board refusal of the write (`CardStatusError`) answers `could not re-apply the mark '<status>'
        on <card>: <error>` and the next mark is still tried. Each warning is also recorded as a `warning` notice of
        the held run, `{"code": "mark_repaired" | "mark_not_repaired", "text": <warning>}`, at the story and the card;
        a notice the store refuses is dropped. Any other error propagates, marks written before it staying. Safe to
        repeat: once the marks are written, a second call writes and records nothing and answers `[]`.
        """
        return self._write_marks(story_id, subtask_ids, root, run_id, missing_marks)

    def finish(self, story_id: str, subtask_ids: Sequence[str], root: Path, *, run_id: str) -> list[str]:
        """Write `done` on each subtask of `subtask_ids` of the story `story_id` that the run `run_id` recorded `done`
        and the board of the repository at `root` shows `in_progress`, and answer one warning per mark, in the order of
        `subtask_ids`. A card the board shows in any other status, `todo` included, is never written.

        The records must already be located. A run the records lack, or one with no story `story_id`, answers `[]` with
        no card read. Only the cards of `subtask_ids` with a subtask row in the story are read from the board; an id
        with no subtask row, and a card the board no longer has, get no mark. Each mark is written with
        `set_card_status` (rolled up) and answers `re-applied the mark 'done' on <card>: the board said '<was>'`; a
        board refusal of the write (`CardStatusError`) answers `could not re-apply the mark 'done' on <card>: <error>`
        and the next mark is still tried. Each warning is also recorded as a `warning` notice of the held run,
        `{"code": "mark_repaired" | "mark_not_repaired", "text": <warning>}`, at the story and the card; a notice the
        store refuses is dropped. Any other error propagates, marks written before it staying. Safe to repeat: once the
        marks are written, a second call writes and records nothing and answers `[]`.
        """
        return self._write_marks(story_id, subtask_ids, root, run_id, unfinished_marks)

    def _write_marks(
        self,
        story_id: str,
        subtask_ids: Sequence[str],
        root: Path,
        run_id: str,
        find: Callable[[Sequence[tuple[str, str]], Mapping[str, str]], list[Mark]],
    ) -> list[str]:
        run = self._records.load_run(run_id)
        story = None if run is None else next((each for each in run.stories if each.card_id == story_id), None)
        if story is None:
            return []
        recorded = {subtask.card_id: subtask.status for subtask in story.subtasks}
        rows = [(card_id, recorded[card_id]) for card_id in subtask_ids if card_id in recorded]
        board = {card_id: status for card_id, _ in rows if (status := self._status(card_id, root)) is not None}
        warnings: list[str] = []
        for mark in find(rows, board):
            try:
                self._steps.set_card_status(root, mark.card_id, mark.status)
            except CardStatusError as error:
                code = "mark_not_repaired"
                warning = f"could not re-apply the mark '{mark.status}' on {mark.card_id}: {error}"
            else:
                code = "mark_repaired"
                warning = f"re-applied the mark '{mark.status}' on {mark.card_id}: the board said '{mark.was}'"
            self._records.record_notice(
                "warning", {"code": code, "text": warning}, story_id=story_id, card_id=mark.card_id,
            )
            warnings.append(warning)
        return warnings

    def _status(self, card_id: str, root: Path) -> str | None:
        try:
            return self._board.show(card_id, repo_dir=root).status
        except BoardError as error:
            if error.error_type == "CardNotFoundError":
                return None
            raise
```

Why this shape passes the guards: `repair` and `finish` each call `self._write_marks(...)`, a chain of one attribute and with an extra argument, so the `pass-through` guard (which lists only calls on a chain of at least two attributes passing every parameter straight through) does not list them; the body exists once, so `no-duplicates` (`min_statements: 4`) has nothing to refuse.

- [ ] **Step 4: Run the tests and the checks to verify they pass**

Run: `uv run pytest -q tests/modules/runs/application/logic/test_missing_marks.py tests/modules/runs/application/services/test_mark_repair_service.py`
Expected: all pass (29 logic rows, 6 existing + 5 new service tests). If an existing test fails, stop and report it; do not adapt it.

Run: `uv run ruff check`
Expected: `All checks passed!`

Run: `uv run xarch check --strict`
Expected: no violation and no `strict:` finding. If it reports `finish` or `unfinished_marks` as used by tests only, or a guard's `fix:` asks for a change outside the four files, stop and say so (spec 7); do not add a caller.

Run: `git diff -M --numstat dev...HEAD -- unlit tests; git diff -M --numstat -- unlit tests`
Expected: added + deleted lines together well under 300 (about 110-160).

- [ ] **Step 5: Commit**

```bash
git add unlit/modules/runs/application/services/mark_repair_service.py tests/modules/runs/application/services/test_mark_repair_service.py
git commit -m "feat(runs): MarkRepairService.finish writes done over in_progress only"
```

---

## Self-review against the spec

- 3.1 `unfinished_marks`: signature, `done` over `in_progress`, `was` as given, lower-case compare, no mark for other run statuses / other board statuses / a missing card, `[]`, pure, `Mark` and `missing_marks` unchanged — Task 1 (code and the three tables of spec 5.1, plus one extra `TODO` row).
- 3.2 `finish`: records must be located, `[]` for a missing run or story (shared body, already pinned by the existing `repair` tests on the same body); only given ids with a row are read — `test_finish_reads_no_card_it_was_not_given`; gone card — shared body (`_status`); write with roll-up and the warning — `test_finish_writes_done_over_in_progress_and_records_the_notice`; refusal and next mark tried, order of `subtask_ids`, notice codes — the refusal test; safe to repeat — the second-time test; `todo` never written — the todo test and the logic table.
- 3.3 one body: `_write_marks(..., find)`; `repair`'s docstring and answers unchanged; `finish` has its own contract docstring; class docstring names both — Task 2 Step 3.
- 4 error paths: every row maps to the shared body; the store-refused notice is dropped by `record_notice` as today (unchanged behaviour of the moved body).
- 5.3 run in a step: Task 2 Step 4.
- 6 out of scope: no caller, no README, four existing files only.
- 7 stop conditions: Task 2 Step 4.
- Placeholders: none. Names: `unfinished_marks`, `finish`, `_write_marks`, `find` used the same in both tasks.
<!-- task-pipeline: validated -->
<!-- task-pipeline: card-text 5b07b874 -->
