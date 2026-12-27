# A6: runs: the live loop, edges, base and slots

Card: `24b73664-e4cf-4593-bf2e-bacd89714d73` (plan task A6, Milestone 1, Story A, the board loop).
Parent design: `git show docs/live-board-spec:docs/superpowers/specs/2026-12-26-live-board-design.md` (cited below as
**D**, by section and line). Parent plan: `git show docs/live-board-spec:docs/superpowers/plans/2026-12-26-live-board.md`
(cited as **P**). Neither is in the working tree; read them with `git show`.

## 1. Goal

`LiveBoardService.run` (A5) already re-reads the board at every pick, joins new milestones and drops ones that left.
A6 makes three promises of that loop hold and be proven:

1. a milestone starts only when every blocker it still has is met, with the edges as the board shows them at that pick;
2. a milestone is dispatched with the base and prefix of the plan of the pick that starts it;
3. every milestone of one call shares one `asyncio.Semaphore(pre.max_concurrent)`.

Most of this is in place after A5 (see §4). The one behaviour change is in the blocker rule: a blocker whose run in
this board run ended not `done` is met only when the blocker re-read the fixed engine uses today
(`BoardMilestoneService.landed`) says it landed, not merely because its card left the open set.

## 2. Inherited constraints

| Constraint | Source |
| --- | --- |
| Each pick re-reads, takes the answer as the plan, then starts every milestone that is open, not started, not set aside, and whose open blockers ended `done` (or landed, by today's blocker re-read). | D §3, lines 34-35 |
| `blocked_by` added or removed on a not-started milestone: the next pick uses the new edges. | D §3, line 41 |
| Blocker marked `merged`: a not-started dependent takes the base branch instead of `<prefix>-integrate`. | D §3, line 42 |
| Any change to a started milestone is not taken: it keeps the prefix and base it started with. | D §3, line 43 |
| Picks: at launch, right after a milestone run ends, every `BLOCKER_POLL_SECONDS` while a milestone runs. | D §2, lines 21-25 |
| End rule: with nothing running, one re-read; if nothing can start, the loop ends and each milestone not started is `blocked` with `blocked_by`. | D §3, lines 59-61 |
| A milestone starts once every open blocker of the plan has a `done` entry or is `landed` (today's re-read, while another runs). Base and prefix are the plan's at the pick it starts. One `asyncio.Semaphore(pre.max_concurrent)` for all. | P, Task A6, lines 130-132 |
| Modify `live_board_service.py` and `test_live_board_service.py` only; about 250 lines. | P, Task A6, line 129 |
| Gates green after the card; at most about 300 lines and about 10 files; `xarch where` before a new file; never loosen a profile, guard, gate or existing test; no existing test deleted or weakened. | P, Global constraints, lines 21-27 |
| No `#` comments in `unlit/` or `tests/`; docstrings state the contract only. | P, line 28 |
| Tests run real code wired by `bootstrap/` (`wired`, `added`, `marked`, `events`); only edges are faked; no wall-clock wait, the loop's pause is the injected `Pause`. | P, lines 29-31 |
| Temporary files only through `tmp_path` or `tempfile`; `tests/recordings/` never edited. | P, line 35 |
| "Today's blocker re-read" is `BoardMilestoneService.landed(milestone_id, root)`: true only when the card is `done` or `merged` and its newest milestone run, if any, is `done`; a read that raises answers false. | `unlit/modules/runs/application/services/board_milestone_service.py:42-51`, used by the fixed engine at `board_run_service.py:177-182` |

## 3. Observable behaviour

All of it is the behaviour of `LiveBoardService.run(pre, given, *, branch_prefix_of)` as seen through its answer
(`entries`, `order`, `changes`, `plan`), the keyword arguments the milestone-run edge receives, and the board.

### 3.1 When a not-started milestone starts

At each pick, after the re-read, each milestone of the plan that is not started and not a key of `plan.adopted` is
judged, in plan order. Its blockers are the distinct ids of its `blocked_by` as the **re-read at this pick** gives them
(an id given twice counts once, `blocked_by` order kept). A blocker is **unmet** when exactly one of these holds:

| Blocker state at this pick | Unmet? |
| --- | --- |
| Started by this call and still running (no entry yet) | yes, whatever its card says now |
| Has an entry with status `done` | no |
| Has an entry not `done` and is a milestone of the plan (its card is still open) | yes |
| Has an entry not `done` and is not a milestone of the plan | yes, unless `milestones.landed(blocker, plan.root)` answers true at this pick |
| Not started, and a milestone of the plan or set aside by the re-read | yes |
| Not started and neither in the plan nor set aside (closed, merged, canceled, archived, or no card on the board) | no |

The milestone starts at this pick when it has no unmet blocker. As today, its id goes into `started` before its dispatch,
so it is dispatched at most once per call.

- `landed` is asked only for the fourth row, at most once per distinct blocker per pick, and is awaited (it already
  reads on a worker thread). A `landed` read that fails answers false (its own contract) and is never raised.
- The fourth row is the only behaviour change of this card. Before it, such a blocker was met as soon as its card left
  the open set. Now, a blocker that ended `escalated` and was then marked `merged` by hand, with its newest milestone run
  still not `done`, keeps its dependents waiting; one that another process resumed to `done` (card `done` or `merged`,
  newest run `done`, or no run recorded) releases them at the next pick.
- An edge added on a not-started milestone between two picks holds it back from the next pick on; an edge removed lets
  it start at the next pick when nothing else holds it (D §3, line 41). A started milestone's edges are never judged
  again.

### 3.2 End rule and the `blocked` entries

Unchanged in shape (A5): the loop ends at the first pick after which nothing runs. Each milestone of the last plan not
started is `{"milestone_id", "status": "blocked", "blocked_by": [...]}`, where `blocked_by` lists its unmet blockers of
**that last pick**, judged by §3.1, in `blocked_by` order, each once. `landed` is not asked again after the last pick:
the `blocked` entries use the answers that pick got.

### 3.3 Base and prefix

A milestone is dispatched with `base_branch=plan.bases[id]` and `branch_prefix=plan.prefixes[id]` of the plan of the
pick that starts it, never of `pre` nor of an earlier pick. With the re-read's rules (`BoardPreflightService.reread`,
`milestone_bases`) this means:

- a dependent of a blocker still open stacks on `<blocker prefix>-integrate`;
- a dependent of a blocker whose card is `merged` at its pick is cut from `pre.base_branch`, and `changes` gets
  `{"change": "base", "milestone_id": <dependent>, "detail": "<old base> -> <base branch>"}` at that pick when the
  dependent was in the previous plan with the other base;
- a dependent of a blocker whose card is `done` (not merged) at its pick stacks on `<blocker prefix>-integrate` when that
  branch exists locally, and on `pre.base_branch` when it does not;
- a dependent whose edge to a blocker was removed is cut from `pre.base_branch` (when it has no other blocker to stack
  on).

### 3.4 Slots

`run` makes one `asyncio.Semaphore(pre.max_concurrent)` per call and passes that very object as `slots` to every
dispatch of the call: milestones started at launch and milestones that join at a later pick alike. Its capacity is
`pre.max_concurrent`.

### 3.5 Error paths

- A `landed` read that raises: false for that pick (no exception escapes; `landed` swallows `Exception`).
- A missing base or prefix at dispatch: the milestone's entry is `escalated` with the error, as `dispatch` answers today.
- A `reread` refusal, a cancelled call, or a `BaseException` that is not an `Exception` from a run: unchanged from A5
  (every running milestone is cancelled and awaited, the exception propagates, nothing is answered).

### 3.6 Docstring

The `run` docstring's sentence on blockers ("a blocker is open when it is in the plan, set aside by the re-read, or
started with no entry yet") is replaced by the rule of §3.1, stated as a contract, and the `blocked_by` sentence of the
answer by §3.2. No history, no comparison with the fixed engine.

## 4. What is already true (verify, do not rebuild)

From exploration of `live_board_service.py` after A5:

- One `slots = asyncio.Semaphore(pre.max_concurrent)` per call, passed to every `dispatch` (line 57, line 76).
- `dispatch(plan, card, given, slots)` is called with the plan of the current pick (line 76); `dispatch` reads
  `pre.bases[card.id]` and `pre.prefixes[card.id]` of the plan it is given (`board_milestone_service.py:89-111`).
- `reread` reads `blocked_by` from the board at every pick, keeps started milestones' prefix and base, and resolves fresh
  milestones' bases with `milestone_bases` (`board_preflight_service.py:83-164`).
- `_held` and `_waits_on` (lines 103-112) implement every row of §3.1 except the fourth.

So the production change is the fourth row of §3.1 and its use in §3.2: `_waits_on` becomes awaited (or a per-pick
judgment is computed once and reused for both the start decision and the final `blocked` entries), and the docstring.
Expected production diff: about 30 lines.

## 5. Tests

File: `tests/modules/runs/application/services/test_live_board_service.py`. Tier for every test below: **application
service tier** (`tests/modules/runs/application/services/`), because the behaviour is the loop's interplay of the real
board re-read (real board CLI through `bootstrap/`), real `git` ref lookups in the sandbox repository, and the real
`BoardMilestoneService`; only the edges are faked, as the repo rules require: the milestone-run edge (`Runs`) and the
pause (`acting`, `endless`). A unit test of a logic function would not exercise any of it, and there is no new logic
module.

Run in steps: `uv run pytest -q tests/modules/runs/application/services/test_live_board_service.py`.

### 5.1 Test helpers (in the test file)

- `Runs` gains `calls: dict[str, dict[str, Any]]`, the keyword arguments of each call by card id (so tests read
  `base_branch`, `branch_prefix` and `slots`). Its docstring says so. No other change to `Runs`.
- `preflight(w, max_concurrent=1)` passes `max_concurrent` to `w.board_preflights().preflight(...)` (its signature
  already takes it, `board_preflight_service.py:36-43`).
- `edged(w, verb, title, blocker)`: runs the program's own `unlit block <id> --by <id>` or `unlit unblock <id> --by
  <id>` (`verb` is `"block"` or `"unblock"`) in `w.repository` through `click.testing.CliRunner` on `w.app.cli`
  (`obj=w.app`), as `wired.py`'s `_invoked` does, and fails the test with the output on a non-zero exit. It lives in the
  test file, so `wired.py` is not touched.
- `recorded(w, n, status)`: records in `w`'s store one milestone run of `Milestone <n>` (no story) with `status`, built
  with `tests/modules/runs/builders.py::a_milestone_run`, under `records.hold(run.id, ())` then
  `records.record_run(run)`, as `wired.py`'s `_recorded` does. The planner verifies that
  `BoardRunstoreMilestoneStatuses.latest_run_status` (`unlit/bootstrap/board_runstore_milestone_statuses.py:24-27`)
  finds it for `REPO` (it lists runs by `repo_dir`; set the run's `repo_dir` to `REPO` with `dataclasses.replace` if
  needed).
- `integrate(w, n)`: `f"{a_board_prefix(<card of Milestone n>)}-integrate"`, i.e. `f"p{milestone(w, n)[:8]}-integrate"`
  as in `test_board_preflight_service.py:88-94`; a branch is made with `wired.git(REPO, "branch", integrate(w, n),
  "main")`.

Note for the planner: the `Runs` edge never changes a card, so a milestone that "ended done" in a test keeps an open
card (its subtask stays `todo`) unless the test marks it. Tests that need a blocker out of the plan mark it with
`marked`.

### 5.2 The seven named tests

1. `test_a_new_milestone_blocked_by_a_running_one_starts_after_it`
   Given `Milestone 1` running (gated). When `Milestone 2`, blocked by 1, is added meanwhile. Then the log is
   `run m1, end m1, run m2, end m2`; both entries `done`; `changes` is one `joined` of m2; m2 was dispatched with
   `base_branch == integrate(w, 1)` and `branch_prefix == a_board_prefix` of m2's card (`f"p{m2[:8]}"`), which no
   launch plan held (proves §3.3: the plan of its pick). The existing row `blocked_by_the_running_one` of
   `test_a_milestone_added_while_another_runs_joins_and_runs` stays as it is.

2. `test_an_edge_added_meanwhile_holds_the_dependent_back`
   Given milestones 1 (gated, ends `done`), 2 (no blocker, report `{"escalated": True}`) and 3 (blocked by 1). When,
   at the first pause, `edged(w, "block", "Milestone 3", "Milestone 2")` and then `edged(w, "unblock", "Milestone 3",
   "Milestone 1")` (one blocker to stack on, so the re-read does not set 3 aside). Then `("run", m3)` is never logged,
   m3's entry is `{"milestone_id": m3, "status": "blocked", "blocked_by": [m2]}`, and `changes` contains
   `{"change": "edges", "milestone_id": m3, "detail": m2}`. Without the edge change m3 would run after m1 ends.

3. `test_an_edge_removed_meanwhile_lets_the_milestone_start`
   Given 1 (gated) and 2 blocked by 1. When, at the first pause, `edged(w, "unblock", "Milestone 2", "Milestone 1")`.
   Then the log is `run m1, run m2, end m2, end m1` (m2 starts while m1 runs), m2 was dispatched with
   `base_branch == "main"`, and `changes` is `[{"edges", m2, ""}, {"base", m2, f"{integrate(w, 1)} -> main"}]`.

4. `test_a_dependent_of_a_blocker_marked_merged_meanwhile_is_cut_from_the_base_branch`, a table with an `id` per row.
   Given 1 (gated) and 2 blocked by 1. When, at the first pause, `marked(w, "Milestone 1", "merged")`, and:
   - `ended_done`: m1 reports `done`;
   - `ended_escalated_then_landed_by_another_run`: m1 reports `{"escalated": True}`, and the action also does
     `recorded(w, 1, "done")` (another process resumed it to `done`).
   Then m2 runs after m1 ends, m2 was dispatched with `base_branch == "main"`, and m2's entry is `done`.

5. `test_a_dependent_of_a_done_blocker_not_merged_stacks_on_its_integrate_branch`, a table.
   Given 1 (gated, ends `done`) and 2 blocked by 1. When, at the first pause, `marked(w, "Milestone 1", "done")` and:
   - `integrate_branch_exists`: `git(REPO, "branch", integrate(w, 1), "main")`; then m2 runs with
     `base_branch == integrate(w, 1)`;
   - `no_integrate_branch`: nothing more; then m2 runs with `base_branch == "main"`.

6. `test_every_milestone_shares_one_semaphore`
   Given 1 (gated) and `preflight(w, max_concurrent=2)`. When `Milestone 2` (no blocker) is added meanwhile, so it
   starts at a later pick. Then `runs.calls[m1]["slots"] is runs.calls[m2]["slots"]`, it is not locked after the run,
   and acquiring it twice in a fresh `asyncio.run` gives `locked()` `[False, True]` (capacity 2), modelled on
   `test_board_run_service.py:236-255`.

7. `test_a_dependent_whose_blocker_did_not_end_done_is_blocked_when_nothing_runs`, a table.
   Given 2 blocked by 1, run with a pause that never acts (`endless` or `acting` with the actions below).
   - `card_still_open`: m1 reports `{"escalated": True}`; no action.
   - `marked_merged_but_newest_run_not_done`: m1 gated and reports `{"escalated": True}`; at the first pause
     `marked(w, "Milestone 1", "merged")` and `recorded(w, 1, "escalated")`. This row fails before this card (m2 would
     run) and pins the fourth row of §3.1.
   Then `("run", m2)` is never logged, `order == [m1, m2]`, and m2's entry is
   `{"milestone_id": m2, "status": "blocked", "blocked_by": [m1]}`. The existing row `blocker_not_done` of
   `test_with_nothing_running_and_nothing_to_start_the_loop_ends_blocked` stays.

Test 7 row `marked_merged_but_newest_run_not_done` is the failing-first test for the production change; the other
tests are expected to pass against A5's code and pin the contract. If any of them fails, fix only
`live_board_service.py`.

### 5.3 Existing tests

No existing test changes expectation: the only changed contract (fourth row of §3.1) is not pinned by any existing
test. `Runs` gains a field and `preflight` a defaulted parameter; every existing call keeps working. No existing test is
deleted or loosened.

## 6. Out of scope

- Set aside reasons and comments, a frozen board, adoption by a re-read, the dispatch race (`ClaimedError` at dispatch),
  `board_change_comment`: card A7 (P, lines 141-161).
- Wiring the live engine into `BoardRunService`, the detached run, `bootstrap/app.py`, `wired.py`: card A8 (P, line 163).
- Any change inside a started milestone (Phase 2, D §8) and a change to a milestone another process runs (D §7,
  lines 114-115).
- Changes to `BoardPreflightService.reread`, `milestone_bases`, `board_plan_diff`, `BoardMilestoneService`: none needed.
- Release, tag, version bump, reinstall; pushing anything.

## 7. Hand-off to the planner

- Files: modify `unlit/modules/runs/application/services/live_board_service.py` and
  `tests/modules/runs/application/services/test_live_board_service.py`. No new file, so `xarch where` is not needed.
- Size: about 30 production lines and about 200 test lines; the test file is 328 lines today. Keep the tests compact:
  one Given/When/Then per test, tables with `pytest.param(..., id=...)` where rows share a shape.
- Step limit (card): in implement and review steps run only
  `uv run pytest -q tests/modules/runs/application/services/test_live_board_service.py`, `uv run ruff check` and
  `uv run xarch check --strict`; the verify step runs the gate `uv run pytest -q -n 4`.
- Suggested task split: Task 1, the test helpers and tests 1, 3, 5, 6 (pin what A5 already does); Task 2, the fourth row
  of §3.1 with tests 4, 7 and 2 and the docstring. Each task leaves all three gates green.
- Review focus candidates (for the plan's Review Focus section):
  1. a blocker that ended not `done` whose card is set back to an open status meanwhile: it is in the plan again, so it
     holds its dependents and `landed` is not asked;
  2. a blocker given twice in `blocked_by`: `landed` asked once, listed once in `blocked_by`;
  3. two dependents of the same out-of-plan escalated blocker: `landed` asked once per pick, both judged the same;
  4. a `landed` read that raises: the dependent stays blocked and the loop still ends;
  5. the final `blocked` entries agree with the last pick's start decision (no second `landed` read that could
     disagree).
