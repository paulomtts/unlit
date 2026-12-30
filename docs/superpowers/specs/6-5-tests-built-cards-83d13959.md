# 6.5 tests: built cards set back, planned twice, and marks the board missed — design spec

Card `83d13959` (plan card 6.5 of `docs/superpowers/plans/2026-12-28-live-board-3.md` on the local branch
`docs/live-board-3-spec`). Kind: behavior, tests only. Plan-Key `live-board-3/built-set-back`. Estimate about 220
counted lines; the shapes below need about 150. After card 6.4 (`c4a955c7`, merged at `c15588e2`: its three tests are
the last ones of the test file).

## 1. Goal

A card the run built is not built a second time because its `done` mark was missed, because it was set back to `todo`,
or because it was planned again and then canceled. Over a whole milestone run, wired as `bootstrap/` wires it, four
tests prove that:

1. a built card set back to `todo` while its story's lane still runs is marked `done` again when the lane ends
   (warning `mark_repaired`), with no replan, and is launched once;
2. a built card set back to `todo` after its lane ended, under a built card of its story, makes the next replan
   refused with the built-work text; once it is set `done` again the run plans, builds only the card added, and ends
   `done`;
3. a built card set back to `todo` after its lane ended, with no built card after it, is planned again; canceled
   before its lane starts it, it is planned out again and never launched a second time;
4. a card whose `done` mark the board refused, at the end of its walk and in the lane-end repair, is marked by the
   next replan and is launched once.

The tests are appended at the end of `tests/modules/runs/application/services/test_milestone_run_service.py`, after
`test_a_card_set_done_by_hand_is_refused_until_it_is_canceled_and_the_next_one_re_chained`, in this order:

1. `test_a_built_card_set_back_to_todo_while_its_lane_runs_is_marked_done_again_and_built_once`
2. `test_a_built_card_set_back_to_todo_under_a_built_one_after_its_lane_ended_is_refused_and_not_built_again`
3. `test_a_built_card_planned_again_and_then_canceled_is_not_built_a_second_time`
4. `test_a_card_whose_done_mark_was_missed_is_built_once`

with the helpers of section 6 in the same file. No file of `unlit/` changes. No other file changes.

## 2. Inherited constraints

| Constraint | Source |
|---|---|
| `R-ONCE`: a card this run built is not built again because the board missed its `done` mark. | design §2 l.215 |
| `R-BUILT`: a plan that would lose built or begun work is refused, by a replan and by `unlit resume` alike, with one text. | design §2 l.219 |
| `R-CANCEL`: a subtask or story that is `canceled` or `archived` before it starts is never driven. | design §2 l.210 |
| Settled: a taken card the new plan holds as remaining (a built card set back to `todo`) is not settled until its lane picks it again. A repaired mark is on a card the plan reads finished, or moves a card between `todo` and `in_progress`; no write of the run is drift. | design §4 l.308-311, l.322-327 |
| A card planned a second time: its row is written `pending`; it is taken but not settled, so canceling it is drift again and the run plans once more before its lane starts it. | design §6.3 l.650-653 |
| `recorded_work`: when both marks and the lane-end repair were refused, the card is unmarked, read `done`, and `_board_caught_up` writes the mark in every round. | design §6.3 l.641-648, l.636 |
| §9 row "Set a card the run built back to `todo`": while its story's lane runs, the run writes `done` again when the lane ends (warning `mark_repaired`); after that lane ended, at the next replan it is built again when no built or started card stands after it, else **refused**. | design §9 l.811 |
| §9 rows "Block a story that already started by another story" (the run plans again; its cards that have not started wait for the new blocker) and "Add a subtask under a story that is `done`" (it is built). | design §9 l.812, l.799 |
| The built-work text, rule 4: `card <open id> is open and stands before card <id>, which this run already built; set it done again, or move it after the built cards`. | `unlit/modules/runs/application/logic/built_work.py:38-40, 146-147` |
| `MarkRepairService.repair`: a written mark answers and records `re-applied the mark '<status>' on <card>: the board said '<was>'` with code `mark_repaired`; an error other than `CardStatusError` propagates. | `unlit/modules/runs/application/services/mark_repair_service.py:20-56` |
| A refused read waits 60 s (the injected pause is awaited with `60.0`) and reads again. | `unlit/modules/runs/application/services/replan_service.py`, design D4 |
| Card rules: tests only; no `#` comments; docstrings state the contract only; real code wired as `bootstrap/` wires it, only edges faked, `git` real in the sandbox repository; nothing added to `tests/fakes/`; no sleep, no wall clock; one card at a time changes the board; never loosen or edit an existing assertion; stop above 400 changed lines; a failing test is a defect of an earlier card: stop and report it, do not edit `unlit/`. | card description, "Rules", "Safety", "Stop" |

Where the card differs from the plan or the design, the card is right.

## 3. How every test steers the run

- The board is `a_board(...)` of `tests/modules/runs/application/services/milestone_program.py`. Test 1 has one story
  `A` (`a1`, `a2`). Tests 2, 3 and 4 have `A` (`a1`, `a2`) and `B` (`b1`) **blocked by `A`**: `a_then_b()` of section 6.
  With `B` blocked by `A`, `A`'s lane has ended before `b1` starts, so one lane at a time runs and no `Held` or event is
  needed; this is how "after its lane ended" is made exact. `b1` stacks on `branch(w, "a2")`.
- A board change in the middle of a run is made from inside an agent's phase: `playing(w, calls={(title, phase):
  effect})`. The effect runs on that lane's thread before the agent answers. Effects use only `joined` (milestone
  program), `marked`, `rechained` (`tests/modules/runs/application/wired.py`), and, in test 4, the local
  `on_the_board` (section 6).
- A call keyed by a card added during the run (test 3: `b2`) cannot be given to `playing`, whose keys are the titles
  `w.ids` holds when it is called. The effect that adds `b2` puts it into the playing agent's own `calls`, keyed by
  `(w.ids["b2"], "implement")`, after `joined`: `agent = w.fakes.launcher.agent`, `assert isinstance(agent,
  CallingAgent)`, `agent.calls[(w.ids["b2"], "implement")] = ...`. `CallingAgent` is imported from the milestone program;
  `test_milestone_engine_service.py:1215-1217` does the same.
- Test 2 runs `run_milestone(w, replans=w.replans(pause))` with a local pause. Tests 1, 3 and 4 run `run_milestone(w)`:
  the wired replan, whose pause fails the test if the run ever waits.
- All four shapes were tried against the code at `c15588e2` in lines appended to the test file and removed again; each
  passed with the expectations below. The first run of each test in the plan is therefore expected to pass.

## 4. Observable behavior the tests pin

Read after `report = run_milestone(...)`. "Notices of code X" means `noticed(w, "X")` (the existing helper: payloads
of `warning` events whose `code` is X, oldest first). "In the integration" means
`git(REPO, "merge-base", "--is-ancestor", branch(w, title), INTEGRATED_BRANCH) == ""`. "Built once each" means the
assertions of `a_then_b_built_once` (section 6).

### 4.1 Test 1: set back while its lane runs (`R-ONCE`, §9 l.811)

- Board: `a_board(a_story("A", "a1", "a2"))`.
- Effect on `("a2", "implement")`: `marked(w, "a1", "todo")`. `a1` is built and `done`; `A`'s lane is in `a2`.
- Expected:
  - `(report["done"], run_rows(w)) == (True, ["started", "done"])`.
  - `repaired = f"re-applied the mark 'done' on {w.ids['a1']}: the board said 'todo'"`; notices of code
    `mark_repaired`, as `text`: `[repaired]`; `report["warnings"] == [repaired]`.
  - No replan: `noticed(w, "board_replan") == []` and `noticed(w, "board_change_refused") == []`.
  - `[phases(w).count(("a1", phase)) for phase in TASK_PHASES] == [1] * len(TASK_PHASES)`.
  - `launched(w) == ["a1", "a2"]`; `driven(w) == [("a1", "main"), ("a2", branch(w, "a1"))]`.
  - `(w.statuses()["a1"], w.statuses()["A"]) == ("done", "done")`.
  - `a2` in the integration; `report["integrated"]["merged"] == [w.ids["A"]]`.

### 4.2 Test 2: set back under a built one after its lane ended (`R-BUILT`, §9 l.811)

- Board: `a_then_b()`.
- Effect on `("b1", "implement")`, in this order: `marked(w, "a1", "todo")`, then `joined(w, CardSeed("b2",
  parent="B", blocked_by=["b1"]))`. The added card is drift, so the run plans again; `a1` is open before the built
  `a2`.
- Pause: a local `async def pause(seconds: float) -> None` that appends `seconds` to `waited`; on its first call only,
  `marked(w, "a1", "done")`.
- Expected:
  - The refusal text is `refusal = f"CardShapeError: built work: card {w.ids['a1']} is open and stands before card
    {w.ids['a2']}, which this run already built; set it done again, or move it after the built cards"`.
  - `waited == [60.0]`.
  - Notices of code `board_change_refused`, as `text`: `[refusal]`.
  - Notices of code `board_replan`, as `(added, removed)`: `[([w.ids["b2"]], [])]`.
  - Built once each, merged `["A", "B"]`.
  - `w.statuses()["a1"] == "done"`; `b2` in the integration.

### 4.3 Test 3: planned again, then canceled (`R-CANCEL`, `R-ONCE`, §6.3 l.650-653)

- Board: `a_then_b()`.
- Effect on `("b1", "implement")`, in this order (one edit):
  1. `marked(w, "a2", "todo")`: `A` is finished, `a2` its last card; no built card stands after it.
  2. `joined(w, CardSeed("b2", parent="B", blocked_by=["b1"]))`.
  3. `rechained(w, "B")`, then `rechained(w, "A", "B")`: `A` is now blocked by `B`. `B`'s own blocker `A` must go
     first, or the two stories block each other. So the run plans `a2` again and `A`'s lane waits for `B`.
  4. The call `lambda: marked(w, "a2", "canceled")` put into the agent's `calls` at `(w.ids["b2"], "implement")`
     (section 3).
- Expected:
  - Built once each, merged `["B", "A"]` (`A` now stands after `B`).
  - `w.statuses()["a2"] == "canceled"`.
  - Notices of code `board_replan`, as `(added, removed)`: `[([w.ids["b2"]], []), ([], [])]`: one replan for the
    edit (`a2` is in both plans, so it is in neither list), one for the cancel. Notices of code
    `board_change_refused`: `[]`.
  - `a2`'s branch is in the integration (`b1` stands on it).

### 4.4 Test 4: a `done` mark the board missed (`R-ONCE`, §6.3 l.641-648)

- Board: `a_then_b()`, then `on_the_board(refusing(w, "a1"))`: a trigger of the board's database that aborts every
  write of the status `done` on `a1` with the message `"the board refuses the mark"`, as
  `tests/modules/runs/application/test_missed_marks.py:36-42` does. The walk's `mark_done` of `a1` and the lane-end
  repair of `A` are both refused; `a1` reads `in_progress`.
- Effect on `("b1", "implement")`, in this order: `on_the_board("DROP TRIGGER refuse_the_mark")`, then
  `joined(w, CardSeed("b2", parent="B", blocked_by=["b1"]))`, so the run plans again.
- Expected:
  - Built once each, merged `["A", "B"]`.
  - `repaired = f"re-applied the mark 'done' on {w.ids['a1']}: the board said 'in_progress'"`; notices of code
    `mark_repaired`, as `text`: `[repaired]`; `repaired in report["warnings"]`.
  - The mark was missed: `any("best-effort phase 'mark_done' failed" in each and "the board refuses the mark" in
    each for each in report["warnings"])`.
  - Notices of code `board_replan`, as `(added, removed)`: `[([w.ids["b2"]], [])]`; notices of code
    `board_change_refused`: `[]`.
  - `w.statuses()["a1"] == "done"`.

## 5. Error paths

- A run that waits for its board where the test scripted no wait (tests 1, 3, 4) fails the test through `w.replans()`'s
  `unscripted` pause; it does not hang.
- A card launched twice fails "built once each" (`phases(w).count((title, "implement")) == 1`) or `TASK_PHASES` counts.
- If any expectation fails on the first run, that is a defect of an earlier card: the executor stops and reports the
  test and what it shows, and edits no file of `unlit/`.

## 6. Helpers in the test file

All public names (no leading `_`), each reached by a test of this card, so `dead-code.untested` does not bite.

- `BOARD_DB = DATA / "unlit" / "unlit.db"`: the board's database under the sandbox data folder, where `a_board` puts it
  (`DATA` is already imported).
- `def on_the_board(statement: str) -> None`: runs `statement` on `BOARD_DB` through
  `contextlib.closing(sqlite3.connect(BOARD_DB, isolation_level=None))`. Needs `import sqlite3`; `contextlib` is already
  imported. Test files may not import from another `test_` module, so it is a local copy of the one in
  `test_missed_marks.py`.
- `def refusing(w: Wired, title: str) -> str`: the `CREATE TRIGGER refuse_the_mark BEFORE UPDATE OF status ON cards
  WHEN NEW.status = 'done' AND OLD.id = '<id of title>' BEGIN SELECT RAISE(ABORT, 'the board refuses the mark'); END`
  statement.
- `def a_then_b() -> Wired`: `a_board(a_story("A", "a1", "a2"), a_story("B", "b1", blocked_by=["A"]))`.
- `def a_then_b_built_once(w: Wired, report: dict[str, Any], merged: Sequence[str]) -> None`: asserts
  `(report["done"], run_rows(w)) == (True, ["started", "done"])`; `launched(w) == ["a1", "a2", "b1", "b2"]`;
  `[phases(w).count((title, "implement")) for title in ("a1", "a2", "b1", "b2")] == [1, 1, 1, 1]`;
  `driven(w) == [("a1", "main"), ("a2", branch(w, "a1")), ("b1", branch(w, "a2")), ("b2", branch(w, "b1"))]`;
  `report["integrated"]["merged"] == [w.ids[title] for title in merged]`. It keeps tests 2-4 under `no-duplicates`.
- `CallingAgent` is added to the existing import list from
  `tests.modules.runs.application.services.milestone_program`. No other import changes; `moved` and `deleted` are not
  needed.

## 7. Tests and their tier

All four are in the service tier, `tests/modules/runs/application/services/test_milestone_run_service.py`: the
behavior spans the milestone run service, its lanes, the mark repair, the replan, the watch and the integration, over
the real board and store wired as `bootstrap/` wires them, with only the agent, the command runner and the clock faked.
That is the file the card names and where the sibling cards 6.3 and 6.4 put their tests. No unit test is added: no
function of `unlit/` changes. No acceptance test: the CLI is not part of the behavior.

| Test | Proves |
|---|---|
| 1 | §9 l.811 first half; `R-ONCE`: the lane-end repair, no drift from the run's own write. |
| 2 | §9 l.811 "else refused"; `R-BUILT` rule 4 text in a replan; the run goes on once the card is `done` again. |
| 3 | §6.3 l.650-653 and `R-CANCEL`: a card planned again is not settled; its cancel is drift; it is never launched again. |
| 4 | §6.3 l.641-648 and `R-ONCE`: `_board_caught_up` in a replan writes a mark that both the walk and the lane missed. |

## 8. Out of scope

- Any change to `unlit/`, `tests/fakes/`, `tests/architecture/`, `architecture/`, `ruff.toml` or `tests/recordings/`.
- A built card set back and actually built again in a later round (§6.3 table row l.675), resumes after a kill around
  a replan (card 6.6), and claims across two live runs (§6.3 l.678-693): other cards.
- The cards added under a finished story and before the card in hand (card 6.3), finished cards the run cannot trust
  (card 6.4).
- Observed, not pinned: in test 4 the lane-end repair meets the trigger's `IntegrityError`, which is not a
  `CardStatusError`, so the report says `could not repair the marks of story <A>: IntegrityError: ...` instead of a
  `mark_not_repaired` notice. That is how `MarkRepairService.repair` documents a foreign error (it propagates) and the
  lane reports it; no test of this card asserts on that text, so a later fix of the board's error mapping does not
  break them.

## 9. Size

Four tests of about 25 lines each, helpers about 40 lines, imports 3 lines: about 150 counted lines, under the 300 aim.
