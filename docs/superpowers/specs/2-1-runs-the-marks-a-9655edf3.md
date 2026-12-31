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
