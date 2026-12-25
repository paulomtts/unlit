# A8: runs: wire the live engine (design spec)

Card `e22c344a`, plan task A8 of Milestone 1, Story A. Parent design: `docs/superpowers/specs/2026-12-26-live-board-design.md`
(only on branch `docs/live-board-spec`; read with `git show docs/live-board-spec:<path>`), cited below as **P**. Parent
plan: `docs/superpowers/plans/2026-12-26-live-board.md` on the same branch, cited as **PP**.

## 1. Goal

`unlit run --board` and the detached board run use the live loop (`LiveBoardService`, finished by A5 to A7). A call of
`BoardRunService.engine` that does not give `branch_prefix_of` is the fixed engine of today, unchanged.

Inherited:

- P §2 lines 29-30: "the live engine is opt-in: `BoardRunService.engine` is live when given `branch_prefix_of` (`run`
  and the detached run give it). Without it the engine is the fixed engine of today, so every existing test keeps its
  contract."
- P §3 lines 63-66: the payload gets `changes`, `[{"change", "milestone_id", "detail"}]`; "`milestones` keeps launch
  order, joined milestones after."
- P §6 decision 4, line 109: "The fixed engine stays behind the missing `branch_prefix_of`; no existing test is
  weakened."
- PP Task A8, lines 163-173: the contract `engine(pre, *, branch_prefix_of=None, ...)` and the four new tests.
- PP Global constraints, lines 26-34: no existing test deleted or weakened; tests run real code wired by `bootstrap/`;
  no wall-clock wait (the pause is the injected `Pause`); a task that changes a constructor also changes `wired.py`
  and the direct construction in `test_board_run_service.py`.

## 2. Observable behavior

### 2.1 `BoardRunService` construction

`BoardRunService(preflight, milestones, graph, pause, live)`: a fifth positional collaborator `live: LiveBoardService`,
appended last. Construction still does nothing.

### 2.2 `BoardRunService.engine(pre, *, branch_prefix_of=None, <run arguments as today>)`

**`branch_prefix_of` is `None` (the fixed engine).** Behavior, payload and errors are exactly today's, byte for byte:
`{"ok", "board": True, "levels": pre.levels_payload, "milestones"}`, no `changes` key; with no open milestone it
answers `{"ok": True, "board": True, "levels": pre.levels_payload, "milestones": []}` without starting an event loop
(so it also answers inside a running loop). `live` is never called.

**`branch_prefix_of` is given (the live engine).**

1. The engine builds the same `given` dict the fixed engine builds today (the run arguments, `max_concurrent` taken
   from `pre.max_concurrent`) and runs `live.run(pre, given, branch_prefix_of=branch_prefix_of)` in one
   `asyncio.run`. The fixed graph (`graph`, `_board`) is not used.
2. **An empty preflight still runs the loop.** With `pre.milestones` empty the live engine does not take the early
   return: the loop's first pick re-reads the board, so a milestone added between the preflight and that pick joins.
   On a board that stays empty the answer is `{"ok": True, "board": True, "levels": [], "milestones": [], "changes":
   []}`. (Decision for this card; the card is silent. Consequence: the live engine cannot be called inside a running
   event loop; no caller in `unlit/` does.)
3. The answer is
   `{"ok", "board": True, "levels", "milestones", "changes"}`, keys in that order:
   - `levels`: the `levels_payload` of the loop's answer `plan` (the last plan whose re-read answered; `pre` when none
     did). Note: a milestone that ended `done` is no longer open, so after a clean run the last plan is usually empty
     and `levels` is `[]`. This is the card's contract (PP line 169) and is pinned on purpose; see §6 Q1.
   - `milestones`: the loop's `entries`, ordered **launch order, joined after** (P §3 line 66): first every id of
     `pre.milestones` that has an entry, in `pre.milestones` order; then every other id of the loop's `order`, in
     that order (milestones that joined after launch). A launch milestone dropped before it started has no entry and
     is absent.
   - `changes`: the loop's `changes`, unchanged.
   - `ok`: true only when every entry of `milestones` has `status == "done"` (an empty list is `ok`). A `blocked`
     entry, `blocked_by` or `reason`, is not `done`.
4. Errors: whatever `live.run` raises propagates unchanged (a `BaseException` that is not an `Exception` from a
   milestone, a re-read or a comment); nothing is answered. A re-read that raises an `Exception` does not raise: the
   loop freezes the board and records it in `changes` (A7's contract).
5. The docstring of `engine` states both contracts (contract only, no history).

### 2.3 `BoardRunService.run`

Unchanged except: it passes its own `branch_prefix_of` to `engine`, so a foreground `unlit run --board` is live. The
board preflight, its refusals and their propagation are unchanged.

### 2.4 `DetachBoardService.run`

Unchanged except: the child's `body()` calls `self._boards.engine(pre, branch_prefix_of=branch_prefix_of, ...)`, so the
detached child runs the live engine on the parent's preflight. The returned dict is unchanged, `levels` staying
`pre.levels_payload` (the launch plan; the live levels arrive only in the report). The report is `ok_report` of the
live payload, so its `data` carries `changes`. `REPORTED_ERRORS` handling is unchanged. The docstring says the child
runs the live engine (the board read again at every pick; no claim check at launch since the parent checked).

### 2.5 Wiring

- `unlit/bootstrap/app.py` (around line 820): the `BoardMilestoneService` is built once into a local and handed to both
  `BoardRunService` and `LiveBoardService(board_preflights, <that BoardMilestoneService>, ports.board, asyncio.sleep)`,
  the latter as `BoardRunService`'s last argument. `DetachBoardService` needs no change.
- `tests/modules/runs/application/wired.py`, `Wired.board_runs(statuses, pause)`: same shape; one
  `BoardMilestoneService` shared by both, `LiveBoardService(self.board_preflights(), milestones,
  self.app.ports.runs.board, pause or endless)`. Its docstring names the live collaborator. `detach_boards()` follows
  unchanged.

## 3. Existing tests whose contract changes (CARRY RULE)

`run` and the detached child become live, so the existing tests that go through them now pin the live engine. Measured
by wiring the change on this branch and running the three files: 9 tests fail, all from a contract the card changes;
every other existing test passes unchanged. Each is updated by a changed expectation, never deleted or loosened, and
the implementer names each in the card's commit message:

`tests/modules/runs/application/services/test_board_run_service.py`

| Test or helper | Change |
| --- | --- |
| `recording(...)` (direct construction, ~line 144) | Builds one `BoardMilestoneService` (the recording milestone run, `statuses`, `pause`) and passes it to both `BoardRunService` and `LiveBoardService(w.board_preflights(), <it>, w.app.ports.runs.board, loop)`. New keyword `loop: Pause = endless`, the live loop's own pause, documented in the docstring. With `endless` the loop wakes only when a run ends, so the adopted-wait tests' exact `("pause", "")` logs keep counting only the adopted wait's polls. Sharing `pause` with the loop instead makes those logs hold the loop's polls too (measured), so do not. |
| `test_a_board_with_nothing_open_is_ok_and_runs_nothing` | Expected payload gains `"changes": []`. |
| `test_a_board_of_adopted_milestones_only_waits_for_them_and_reports` | Expected payload gains `"changes": []`. Nothing else changes. |
| `test_the_payload_has_one_entry_per_milestone_in_level_order_and_no_board_run` | `payload["levels"]` is now the last plan's, `[]` on this board (every milestone ended `done`). Milestone order and run records unchanged. The launch-levels expectation for the fixed engine moves to the new fixed-engine test (§4.3, row 1). |
| `test_engine_gives_the_payload_run_gives` | `engine(preflight(second), branch_prefix_of=a_board_prefix, commands=VERIFIED)`: engine given what `run` gives still answers what `run` answers. |

The adopted tests `test_an_adopted_milestone_is_never_run_and_an_independent_one_runs` and
`test_a_dependent_of_an_adopted_milestone_waits_while_its_run_is_live_then_runs` pass unchanged once `recording`
gives the loop `endless`; they need no edit.

`tests/modules/runs/application/services/test_detach_board_service.py`

| Test | Change |
| --- | --- |
| `test_a_board_with_nothing_open_still_hands_off` | Report `data` gains `"changes": []`. |
| `test_the_board_child_reports_an_escalated_milestone_inside_an_ok_envelope`, rows `milestone-raises`, `late-claim` | The child's first pick re-reads the board, so a milestone spoiled after the parent's preflight (a second parallel subtask, or a foreign claim) is **set aside**, not dispatched and escalated (P §3 lines 45-48, 53-55). New expectation: envelope `ok` true, `data.ok` false, ids `[first, second]` (launch order), `entries[0] == {"milestone_id": first, "status": "blocked", "reason": <text starting with the row's error prefix>}`, `entries[1] == {"milestone_id": second, "status": "blocked", "blocked_by": [first]}`, and `data.changes` holds `{"change": "set_aside", "milestone_id": first, "detail": <that reason>}`. **The name stays**: `docs/project/engine-test-map/test_orchestrate.md:731` names it, and `tests/architecture/test_map_rows_name_real_tests.py` requires that. The mismatch between the name and the new expectation is handed to F1 (§5). |

The fixed engine's escalation (`error` entry) stays pinned by
`test_a_milestone_that_raises_is_escalated_and_blocks_only_its_dependents`, which calls `engine(pre)` directly and is
not changed.

## 4. New tests

All real code wired by bootstrap (`wired`, `added`, `marked`), only edges faked; no wall-clock wait: the live loop's
pause is `endless` (it wakes when a run ends). A mid-run board change is made from the `gate` hook of `recording`,
which runs after the loop dispatched the milestone and before its milestone run starts: deterministic, no scripted
yields.

Tier: all four are **application-tier use-case tests** (`tests/modules/runs/application/services/`) because the card
changes the composition of two use-case services and the wiring; the loop's own rules are already pinned by
`test_live_board_service.py` (A5 to A7) and are not re-tested here. Each is one Given/When/Then; where rows are given
they are a `pytest.param(..., id=...)` table.

### 4.1 `test_run_takes_a_milestone_added_while_the_board_runs` (test_board_run_service.py)

Given the board `a_board((1, ()))` and `recording(w, calls, log, gate=g)` where `g(m1)` adds `a_milestone(2)` to the
board (once), when `run_board(w, service)` runs, then Milestone 2 is run through the milestone run after Milestone 1
(`log == [("run", m1), ("run", m2)]`), both entries are `done`, `payload["ok"]` is true and both runs are recorded.
Proves `run` passes `branch_prefix_of` (the fixed engine would never see Milestone 2).

### 4.2 `test_the_live_payload_lists_the_changes_and_the_joined_milestone_last` (test_board_run_service.py)

Given `a_board((1, ()), (2, ()))` and a `gate` that, on Milestone 1, adds `a_milestone(3)` (once), when the board runs,
then the payload is exactly

```
{"ok": True, "board": True, "levels": [], "milestones": [<m1 entry>, <m2 entry>, <m3 entry>],
 "changes": [{"change": "joined", "milestone_id": m3, "detail": ""}]}
```

compared as `(list(payload), payload["ok"], payload["levels"], statuses(payload), payload["changes"])` ==
`(["ok", "board", "levels", "milestones", "changes"], True, [], [(m1, "done"), (m2, "done"), (m3, "done")], [...])`.
Proves the key set and order, launch order then joined, `changes` passed through, and `levels` being the last plan's.

### 4.3 `test_engine_without_a_prefix_reader_is_the_fixed_engine` (test_board_run_service.py)

Table, one row per case, `engine(pre, commands=VERIFIED)` with no `branch_prefix_of`:

| id | Given | Then |
| --- | --- | --- |
| `a_milestone_added_after_the_preflight` | `a_board((1, ()), (2, (1,)))`, `pre = preflight(w)`, then `added(w, a_milestone(3))` | `(list(payload), payload["ok"], payload["levels"], statuses(payload))` == `(["ok", "board", "levels", "milestones"], True, [{"level": 0, "milestones": [m1]}, {"level": 1, "milestones": [m2]}], [(m1, "done"), (m2, "done")])`, and Milestone 3 has no run (`w.run(mint_run_id(m3, NOW)) is None`) |
| `an_empty_preflight` | `a_board()`, `pre = preflight(w)`, then `added(w, a_milestone(1))` | payload `== {"ok": True, "board": True, "levels": [], "milestones": []}` exactly, and `recorded(w) == []` |

In both rows the absent `changes` key and the never-run added milestone show the live loop was not used (it would
have joined the added milestone). The launch levels pinned by row 1 are the expectation carried out of
`test_the_payload_has_one_entry_per_milestone_in_level_order_and_no_board_run`. Proves P §2 lines 29-30 and P §6
decision 4.

### 4.4 `test_a_detached_board_run_is_live` (test_detach_board_service.py)

Given `a_board((1, ()))`, `detach_board(w, **VERIFIED)` (the parent's preflight sees only Milestone 1), then
`added(w, a_milestone(2))` before the child runs, when `the_child(w)` runs, then the report's `data` has
`milestones` ids `[m1, m2]`, both `done`, `ok` true, and `changes == [{"change": "joined", "milestone_id": m2,
"detail": ""}]`; the parent's returned `levels` is the launch plan's (`[{"level": 0, "milestones": [m1]}]`). The
added milestone's ids fall on `DIRECTORIES`' second milestone (`00000005`) with `SPREAD_UUIDS`, so its worktrees are
held. Proves `DetachBoardService.run` passes `branch_prefix_of`.

Run in steps (STEP LIMIT RULE):
`uv run pytest -q tests/modules/runs/application/services/test_board_run_service.py tests/modules/runs/application/services/test_detach_board_service.py tests/modules/runs/application/services/test_live_board_service.py`,
`uv run ruff check`, `uv run xarch check --strict`.

## 5. Out of scope

- Live plain runs: `--milestone`, `--story`, `--card` (P §7 line 115; card).
- Any change to `LiveBoardService`, `BoardMilestoneService`, `board_preflight_service.py` or their tests (A2 to A7).
- README and `docs/project/engine-deviations.md`, including the deviation that a milestone spoiled after the
  preflight is now set aside instead of escalated, the `levels` meaning in the live payload, and the engine-test-map
  row `test_orchestrate.md:731` whose test name says "escalated" (all **F1**).
- Story D (stale plan files), Story E (note card), Phase 2 (P §8).
- Release, tag, version bump, reinstall, push.

## 6. Open questions for the owner (the spec assumes the first answer)

1. **`levels` after a clean run is `[]`.** The card fixes `levels` as the last plan's `levels_payload`; the last
   re-read happens after the last run ends, when every `done` milestone has left the open set. Keep (pinned by §4.2 and
   the carried level-order test), or later report the launch plan's levels plus joined ones? A change would be its own
   card.
2. **Live engine with an empty preflight runs the loop** (§2.2 item 2) rather than answering at once. Keep.

## 7. For the planner

Plan format: `## methodology: writing-plans.md` of the brief. Size about 220 lines, 6 files, within SIZE (300 lines,
10 files). Two tasks, each green on its own:

**Task 1: the live engine in `BoardRunService` and its wiring.**
- Modify `unlit/modules/runs/application/services/board_run_service.py` (`__init__`, `run` line 68, `engine` lines
  81-163), `unlit/bootstrap/app.py` (~lines 125-133 imports, 820-823), `tests/modules/runs/application/wired.py`
  (`board_runs`, ~line 309), `tests/modules/runs/application/services/test_board_run_service.py` (`recording`, the
  four carried tests of §3, new tests §4.1-4.3).
- Interfaces: consumes `LiveBoardService.run(pre, given, *, branch_prefix_of) -> {"entries", "order", "changes",
  "plan"}` (`live_board_service.py:39`). Produces `BoardRunService(preflight, milestones, graph, pause, live)` and
  `engine(pre, *, branch_prefix_of: Callable[[CardNode], str] | None = None, ...) -> dict[str, Any]`.
- Note: `DetachBoardService` still calls `engine` without the reader after Task 1, so the detach tests stay green.

**Task 2: the detached board run is live.**
- Modify `unlit/modules/runs/application/services/detach_board_service.py` (`body()` line 68, docstring lines 56-59),
  `tests/modules/runs/application/services/test_detach_board_service.py` (the two carried tests of §3, new test §4.4).

### Global constraints (verbatim from the card and PP lines 21-37)

- No `#` comments in `unlit/` or `tests/` (tool directives stay). Docstrings state the contract only.
- Tests run real code wired by `bootstrap/`; only edges are faked. A use case's test is one Given/When/Then table
  with an `id` per row. No wall-clock wait: the loop's pause is the injected `Pause`.
- Never loosen the profile, a guard, a gate or an existing test. No existing test is deleted or weakened.
- Temporary files only through `tmp_path` or `tempfile`. Never edit `tests/recordings/`.
- At most about 300 lines of code and tests and about 10 files.
- Gates when the card ends: `uv run pytest -q -n 4`, `uv run ruff check`, `uv run xarch check --strict`.

### Review Focus (inputs no listed test exercises that most likely bite a user)

1. A launch milestone loses its launch position: a milestone in `pre` that the loop **set aside** (not started) must
   still appear in launch position, not after the blocked ones; pinned by the carried detach test (`[first, second]`).
2. `ok` with only blocked entries must be false (the carried detach test pins `data.ok` false).
3. The fixed engine must never touch `live` even when `pre.milestones` is empty (row `an_empty_preflight`, §4.3).
4. The detached parent's returned `levels` stays the launch plan's, not `[]` (§4.4 asserts it).
5. A `BaseException` from a milestone under the live engine propagates through `run` with no answer: already pinned by
   `test_a_base_exception_from_one_milestone_ends_the_board_and_propagates` (passes unchanged under the live engine,
   measured); keep it green, do not add a duplicate.
