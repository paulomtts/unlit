# 4.5b tests: the counts and the stop of the wait for a board — design spec

Card: `c9cb7b78` (Plan-Key `live-board-3/replan-wait`), the second part of card 4.5 (`d532f322`), split off when
4.5 passed 300 lines. The code is built; this card adds only tests that prove its counts and its stop.

## 1. Goal

Prove, with tests that run the real replan wired as `bootstrap/` wires it, that the wait of `ReplanService.replan`
for a board that cannot be planned:

1. reads the board again after each pause and adopts the board once it is sound;
2. gives up with `PlanRefused(<text>)` after `BOARD_WAIT_POLLS` (30) refused reads in a row with one text, with no
   pause after the last read;
3. counts from one again when the refusal text changes;
4. gives up after `BOARD_WAIT_LIMIT` (240) refused reads in all, whatever their texts;
5. ends with no plan (`None`) when a stop is requested during the wait, without another read.

## 2. Inherited constraints (cited)

- Design `docs/superpowers/specs/2026-12-28-live-board-3-design.md` (on branch `docs/live-board-3-spec`):
  - `R-WAIT`, line 223: the board is read again every `BLOCKER_POLL_SECONDS`; after `BOARD_WAIT_POLLS` reads with the
    same refusal, or `BOARD_WAIT_LIMIT` refused reads in all, the run ends.
  - `R-CONTROL`, line 224: a pause, a cancel or an escalation wins over a replan.
  - D4, lines 362-366: 60 s between reads; 30 reads with the same refusal; the count starts again when the refusal
    changes; 240 refused reads in one wait whatever their texts; two refusals are the same when their text
    `<error type name>: <message>` is the same.
  - Decision 12, lines 58-59: the second limit exists because alternating refusals would restart the count for ever.
  - Decision 13, line 60: the wait ends on `stop.stop_requested()`.
  - Section 6.2, lines 569-577: `replan` answers `pre`, a new `MilestonePreflight`, `PlanRefused(detail)` or `None`
    (a stop was requested); step 1 of each read is `stop.stop_requested()`.
  - Section 6.3, line 706: a stop while the run waits for the board is seen after the pause in flight.
- Built code this card tests and does not change:
  - `unlit/modules/runs/application/services/replan_service.py`: `BOARD_WAIT_POLLS = 30` (line 37),
    `BOARD_WAIT_LIMIT = 240` (line 40), the loop of `replan` (lines 116-132), its docstring (lines 100-114).
  - `BLOCKER_POLL_SECONDS = 60.0` in `unlit/modules/runs/application/services/board_milestone_service.py:20`.
  - `PlanRefused(detail)` in `unlit/modules/runs/domain/preflight.py:148`.
- `CLAUDE.md`: no `#` comments in `tests/`; temporary files only through `tmp_path`/`tempfile`; never loosen a test,
  guard or gate. The card: no test sleeps or asserts on the wall clock; nothing added to `tests/fakes/`.

## 3. Observable behavior to pin

All pauses are scripted with the existing `Pauses` helper (records the seconds it is handed, never sleeps). The
board is refused by `with_unchained_a3(w)` (a subtask `a3` under `A` with no blocker: `CardShapeError`).

| # | Situation | Observable answer |
|---|-----------|-------------------|
| B1 | Board unsound; at the 2nd pause `a3` is chained after `a2` | a `MilestonePreflight` whose story `A` holds `a1, a2, a3`; pauses `[60.0, 60.0]`; exactly one `board_replan` notice |
| B2 | Board unsound and never fixed | `PlanRefused("CardShapeError: card shape: ...")`, the text the direct resume preflight gives; 29 pauses of 60.0 (none after the 30th read); a second call starts from zero: 29 more pauses, 58 in all, same answer |
| B3 | The refusal text changes at the 10th pause (a second unchained subtask `a4` is added) | `PlanRefused(<the second text>)`; the two texts differ; 39 pauses, all 60.0 (10 reads of the first text, then 30 of the second) |
| B4 | Every even read raises `DependencyCycleError("a cycle the test made")`, every odd read is the real `CardShapeError` | `PlanRefused("DependencyCycleError: a cycle the test made")`; 240 reads; 239 pauses, all 60.0 |
| B5 | A stop is requested by the 1st pause | `None`; pauses `[60.0]`; reads `[1]` (no read after the stop) |

Error paths: none new. An exception outside the refused set propagates (already pinned by
`test_an_unexpected_error_propagates`); a stop before the first read reads nothing (already pinned by
`test_a_stop_requested_before_the_replan_reads_nothing`).

## 4. Tests

All in `tests/modules/runs/application/services/test_replan_service.py`, tier **application service**: the
behavior is the contract of one service (`ReplanService.replan`) over the real board, preflight and store of the
`wired` sandbox; only the pause (the sleep edge) and, in B4/B5, the read count are scripted. No unit tier fits (the
counts only show through real refusals of the preflight); no acceptance tier is needed (the engine's handling of
`PlanRefused` and `None` is other cards' work).

New helper, inserted right after `with_unchained_a3` (line 142):

- `refusal(w, pre) -> str`: the text `CardShapeError: <message>` the resume preflight of the run of `pre` raises now.

New tests, appended after `test_a_wait_the_test_did_not_script_fails_it` (ends line 616):

| Test | Pins |
|------|------|
| `test_an_unsound_board_is_read_again_after_each_pause_until_it_is_sound` | B1 |
| `test_a_board_never_fixed_answers_refused_after_thirty_reads` | B2 |
| `test_a_refusal_that_changed_is_counted_from_one_again` | B3 |
| `test_refusals_that_keep_changing_end_at_the_limit` | B4 |
| `test_a_stop_requested_during_the_wait_ends_it_with_no_plan` | B5 |

Their exact code is Task 3 of `docs/superpowers/plans/4-5-runs-a-board-that-d532f322.md` (`sed -n '/^### Task
3:/,/^## Self-review/p'`), Steps 1 and 2. The plan for this card takes them verbatim; they passed against this code
on 2026-12-29. Expected file total afterwards: 25 tests, all passing.

### Proof that they can fail (temporary, never committed)

Each change below is made, the file's tests run, at least the named test fails, and the change is undone:

1. `replan_service.py:127` becomes `in_a_row = in_a_row + 1` (count never restarted): B3 fails (gives up after 30
   reads in all, 29 pauses instead of 39).
2. `BOARD_WAIT_LIMIT = 241` at line 40: B4 fails (241 reads, 240 pauses).
3. The stop is asked only before the first read (e.g. `if stop.stop_requested(): return None` before a
   `while True:`): B5 fails (the wait goes on after the stop; with `Pauses` having no further steps it reaches the
   30-read limit and answers `PlanRefused`, not `None`).

After undoing, `git diff` shows only the test file.

If one of the five fails against the code as it is, the loop breaks 4.5's contract: fix the loop in
`replan_service.py`, never the test, and report it.

## 5. Constraints for the plan

- Only `tests/modules/runs/application/services/test_replan_service.py` changes; about 85 added lines (stop above
  400 changed lines).
- No other test, assertion, helper or public name changes; no names or signatures 4.5 left change.
- No new import is needed: `CardShapeError`, `DependencyCycleError`, `PlanRefused`, `MilestonePreflight`,
  `StopSignal`, `CardSeed`, `added`, `rechained`, `two_stories`, `replace` are already imported.
- No `#` comments; the helper has a docstring stating its contract; tests have none (file convention).
- No test sleeps or reads the clock; B4 runs about 1 s of real preflights. Stop and report if a test would need real
  seconds of waiting.
- In a step run only `uv run pytest -q tests/modules/runs/application/services/test_replan_service.py`,
  `uv run ruff check`, `uv run xarch check --strict`. The verify step runs the full gate.
- The commit uses this card's `Plan-Hash`, not the one in the 4.5 plan.

## 6. Out of scope

- Telling a person of a refusal (the `board_change_refused` notice and comment), and a board, git or store that
  cannot be read (`RecordsRefusedError`, `WorkflowStepError`, `BoardLockError` as refused reads): card 4.6.
- The text of a held card: card 4.7.
- The engine's `PlanRefused` end (run `escalated`, report) and the run ending `stopped`/`canceled` after a stop:
  other cards of story 4.
- Any change to `replan_service.py`, `preflight.py`, `test_preflight.py` or `wired.py` (listed in the card header but
  done by 4.5), unless one of the five tests fails against the code as it is.
