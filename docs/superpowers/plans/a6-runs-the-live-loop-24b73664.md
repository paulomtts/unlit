# A6: runs: the live loop, edges, base and slots — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or
> superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** `LiveBoardService.run` starts a milestone only when every blocker is met as the board shows it at that pick,
asks `BoardMilestoneService.landed` for a blocker that ended not `done` and left the plan, and is proven to dispatch with
the plan's base and prefix of the starting pick and one shared semaphore.

**Architecture:** One production change in `unlit/modules/runs/application/services/live_board_service.py`: each pick
adds to the held set the blockers that ended not `done`, left the plan and did not land (`_unlanded`, one awaited
`landed` per distinct blocker), computes each not-started milestone's unmet blockers once (`unmet`), and uses that dict
for the start decision and for the final `blocked` entries. Everything else (edges re-read at every pick, base and
prefix of the pick's plan, one semaphore) is already true after A5 and is pinned by new tests in
`tests/modules/runs/application/services/test_live_board_service.py`, which run the real board, real `git` and the real
store through `tests/modules/runs/application/wired.py`; only the milestone-run edge (`Runs`) and the pause are faked.

**Tech Stack:** Python 3.13, asyncio, pytest, `uv`, `ruff`, `xarch`.

**Spec:** `docs/superpowers/specs/a6-runs-the-live-loop-24b73664.md` (prepended below, verbatim). Parent design and plan: `git show docs/live-board-spec:docs/superpowers/specs/2026-12-26-live-board-design.md`
and `git show docs/live-board-spec:docs/superpowers/plans/2026-12-26-live-board.md` (not in the working tree).

---

## The spec (verbatim; headings shifted one level down)

## A6: runs: the live loop, edges, base and slots

Card: `24b73664-e4cf-4593-bf2e-bacd89714d73` (plan task A6, Milestone 1, Story A, the board loop).
Parent design: `git show docs/live-board-spec:docs/superpowers/specs/2026-12-26-live-board-design.md` (cited below as
**D**, by section and line). Parent plan: `git show docs/live-board-spec:docs/superpowers/plans/2026-12-26-live-board.md`
(cited as **P**). Neither is in the working tree; read them with `git show`.

### 1. Goal

`LiveBoardService.run` (A5) already re-reads the board at every pick, joins new milestones and drops ones that left.
A6 makes three promises of that loop hold and be proven:

1. a milestone starts only when every blocker it still has is met, with the edges as the board shows them at that pick;
2. a milestone is dispatched with the base and prefix of the plan of the pick that starts it;
3. every milestone of one call shares one `asyncio.Semaphore(pre.max_concurrent)`.

Most of this is in place after A5 (see §4). The one behaviour change is in the blocker rule: a blocker whose run in
this board run ended not `done` is met only when the blocker re-read the fixed engine uses today
(`BoardMilestoneService.landed`) says it landed, not merely because its card left the open set.

### 2. Inherited constraints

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

### 3. Observable behaviour

All of it is the behaviour of `LiveBoardService.run(pre, given, *, branch_prefix_of)` as seen through its answer
(`entries`, `order`, `changes`, `plan`), the keyword arguments the milestone-run edge receives, and the board.

#### 3.1 When a not-started milestone starts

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

#### 3.2 End rule and the `blocked` entries

Unchanged in shape (A5): the loop ends at the first pick after which nothing runs. Each milestone of the last plan not
started is `{"milestone_id", "status": "blocked", "blocked_by": [...]}`, where `blocked_by` lists its unmet blockers of
**that last pick**, judged by §3.1, in `blocked_by` order, each once. `landed` is not asked again after the last pick:
the `blocked` entries use the answers that pick got.

#### 3.3 Base and prefix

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

#### 3.4 Slots

`run` makes one `asyncio.Semaphore(pre.max_concurrent)` per call and passes that very object as `slots` to every
dispatch of the call: milestones started at launch and milestones that join at a later pick alike. Its capacity is
`pre.max_concurrent`.

#### 3.5 Error paths

- A `landed` read that raises: false for that pick (no exception escapes; `landed` swallows `Exception`).
- A missing base or prefix at dispatch: the milestone's entry is `escalated` with the error, as `dispatch` answers today.
- A `reread` refusal, a cancelled call, or a `BaseException` that is not an `Exception` from a run: unchanged from A5
  (every running milestone is cancelled and awaited, the exception propagates, nothing is answered).

#### 3.6 Docstring

The `run` docstring's sentence on blockers ("a blocker is open when it is in the plan, set aside by the re-read, or
started with no entry yet") is replaced by the rule of §3.1, stated as a contract, and the `blocked_by` sentence of the
answer by §3.2. No history, no comparison with the fixed engine.

### 4. What is already true (verify, do not rebuild)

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

### 5. Tests

File: `tests/modules/runs/application/services/test_live_board_service.py`. Tier for every test below: **application
service tier** (`tests/modules/runs/application/services/`), because the behaviour is the loop's interplay of the real
board re-read (real board CLI through `bootstrap/`), real `git` ref lookups in the sandbox repository, and the real
`BoardMilestoneService`; only the edges are faked, as the repo rules require: the milestone-run edge (`Runs`) and the
pause (`acting`, `endless`). A unit test of a logic function would not exercise any of it, and there is no new logic
module.

Run in steps: `uv run pytest -q tests/modules/runs/application/services/test_live_board_service.py`.

#### 5.1 Test helpers (in the test file)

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

#### 5.2 The seven named tests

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

#### 5.3 Existing tests

No existing test changes expectation: the only changed contract (fourth row of §3.1) is not pinned by any existing
test. `Runs` gains a field and `preflight` a defaulted parameter; every existing call keeps working. No existing test is
deleted or loosened.

### 6. Out of scope

- Set aside reasons and comments, a frozen board, adoption by a re-read, the dispatch race (`ClaimedError` at dispatch),
  `board_change_comment`: card A7 (P, lines 141-161).
- Wiring the live engine into `BoardRunService`, the detached run, `bootstrap/app.py`, `wired.py`: card A8 (P, line 163).
- Any change inside a started milestone (Phase 2, D §8) and a change to a milestone another process runs (D §7,
  lines 114-115).
- Changes to `BoardPreflightService.reread`, `milestone_bases`, `board_plan_diff`, `BoardMilestoneService`: none needed.
- Release, tag, version bump, reinstall; pushing anything.

### 7. Hand-off to the planner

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

---

## Global Constraints

- Modify `unlit/modules/runs/application/services/live_board_service.py` and
  `tests/modules/runs/application/services/test_live_board_service.py` only; no new file (so no `xarch where`).
- About 300 changed lines in total for the card (this plan: about 40 production, about 260 test).
- No `#` comments in `unlit/` or `tests/` (tool directives such as `# noqa` excepted); docstrings state the contract
  only: no history, no implementation notes, no comparison with `am` or the fixed engine.
- Tests run real code wired by `tests/modules/runs/application/wired.py` (`wired`, `added`, `marked`, `git`); only the
  edges are faked (the milestone-run callable `Runs` and the `Pause`). No wall-clock wait; the loop's pause is the
  injected `Pause`.
- Temporary files only through `tmp_path` or `tempfile`; `tests/recordings/` is never edited.
- Never loosen a profile, guard, gate or existing test; no existing test is deleted or changes its expectation.
- Ruff line length is 140.
- In implement and review steps run only
  `uv run pytest -q tests/modules/runs/application/services/test_live_board_service.py`, `uv run ruff check` and
  `uv run xarch check --strict`. The full gate `uv run pytest -q -n 4` is run by the verify step.
- Commits: end each commit message with the `Plan-Hash: <hash>` trailer that the docs commit of this spec and plan
  carries (read it with `git log -1 --format=%B -- docs/superpowers/plans/a6-runs-the-live-loop-24b73664.md`), then the
  `Co-Authored-By` line your session requires.

## Review Focus

1. A blocker that ended not `done` whose card is set back to an open status meanwhile (merged, then `todo`): it is in
   the plan again, so it holds its dependent and `landed` is never asked. Pinned in Task 2 by
   `test_a_blocker_that_did_not_end_done_keeps_its_dependent_blocked[blocker_set_back_open_is_not_asked]`.
2. A `landed` read that raises (records unreadable): the dependent stays `blocked`, the loop still ends, nothing is
   raised. Pinned in Task 2 by `test_a_blocker_that_did_not_end_done_keeps_its_dependent_blocked[landing_read_raises]`.
3. Two dependents of one out-of-plan escalated blocker: `landed` asked once at that pick, both judged alike. Pinned in
   Task 2 by `test_two_dependents_of_one_escalated_blocker_out_of_the_plan_ask_its_landing_once`.
4. The final `blocked` entries agree with the last pick's start decision: no second `landed` read after the loop. Pinned
   by the same test (exactly one card read for `m1` over the whole call).
5. A blocker id given twice in `blocked_by`: asked once and listed once. The board CLI does not store a duplicate edge,
   so no test can build it from the board; the code uses `dict.fromkeys` for both the asked set and `_waits_on`
   (unchanged from A5), and the reviewer checks that by reading `_unlanded` and `_waits_on`.

---

## File Structure

- `unlit/modules/runs/application/services/live_board_service.py` (modify): the loop. Gains the private coroutine
  `LiveBoardService._unlanded`, a per-pick `unmet` dict used for both the start decision and the `blocked` entries, and
  the docstring of the rule. `_held` and `_waits_on` stay as they are.
- `tests/modules/runs/application/services/test_live_board_service.py` (modify): new helpers (`Runs.calls`,
  `preflight(..., max_concurrent)`, `integrate`, `edged`, `blocked`, `recorded`, `Reads`, `live(..., statuses)`) and the
  new tests.

Facts the tests rely on (verified while planning):

- `BoardMilestoneService.dispatch` (`board_milestone_service.py:89-111`) calls the milestone-run callable with the card
  id positionally and keyword arguments `root`, `base_branch`, `branch_prefix`, `slots` and every key of `given`.
- `BoardPreflightService.reread` gives a fresh dependent of an open blocker the base `<blocker prefix>-integrate`, of a
  `merged` blocker `pre.base_branch`, of a `done` (not merged) blocker its integrate branch when
  `refs/heads/<prefix>-integrate` exists in the repository and `pre.base_branch` otherwise.
- `board_plan_diff` gives `{"change": "edges", "milestone_id", "detail": <sorted ids joined by ", ">}` and
  `{"change": "base", "milestone_id", "detail": "<old> -> <new>"}` for a not-started milestone in both plans.
- `a_board_prefix(card)` is `f"p{short_id(card.id)}"`, and a milestone's integrate branch under it is
  `f"p{card_id[:8]}-integrate"` (as `test_board_preflight_service.py:88-90`).
- `w.app.ports.runs.statuses` is `BoardRunstoreMilestoneStatuses`; `latest_run_status` lists runs of `root` with no
  story; a run recorded with `repo_dir=REPO` under `records.hold(run.id, ())` is found (`REPO` is located by `a_board`).
- The CLI commands are `unlit block <card id> --by <id>` and `unlit unblock <card id> --by <id>`; they find the board
  from the working directory, so the helper runs them inside `contextlib.chdir(w.repository)`, as `wired.marked` does.
- The `Runs` edge never changes a card: a milestone whose run "ended done" keeps an open card unless a test marks it.

---

### Task 1: Pin the edges, the base and prefix of the pick, and the one semaphore

These tests pin behaviour A5 already has; they are expected to pass on first run. If one fails, the defect is in
`live_board_service.py` and is fixed there (never by loosening the test).

**Files:**
- Modify: `tests/modules/runs/application/services/test_live_board_service.py` (imports at lines 1-16, `preflight` at
  lines 50-52, `Runs` at lines 55-82, append at the end of the file)

**Interfaces:**
- Consumes: `wired.git(repository: Path, *args: str) -> str`, `wired.added`, `wired.marked`,
  `LiveBoardService.run(pre, given, *, branch_prefix_of)`.
- Produces (used by Task 2): `Runs.calls: dict[str, dict[str, Any]]` (keyword arguments of each call by card id);
  `preflight(w: Wired, max_concurrent: int = 1) -> BoardPreflight`; `integrate(w: Wired, n: int) -> str`;
  `edged(w: Wired, verb: str, title: str, blocker: str) -> None`; `blocked(card_id: str, *blockers: str) -> dict[str, Any]`.

- [ ] **Step 1: Extend the imports**

Replace the import block at the top of `tests/modules/runs/application/services/test_live_board_service.py`:

```python
import asyncio
import threading
from collections.abc import Callable, Collection, Mapping, Sequence
from typing import Any

import pytest

from tests.fakes.edges import REPO
from tests.modules.runs.application.wired import SPREAD_UUIDS, CardSeed, Wired, added, endless, marked, wired
from tests.modules.runs.builders import a_board_prefix
```

with:

```python
import asyncio
import contextlib
import threading
from collections.abc import Callable, Collection, Mapping, Sequence
from typing import Any

import pytest
from typer.testing import CliRunner

from tests.fakes.edges import REPO
from tests.modules.runs.application.wired import SPREAD_UUIDS, CardSeed, Wired, added, endless, git, marked, wired
from tests.modules.runs.builders import a_board_prefix
```

(the remaining imports from `tests.modules.runs.graph_works` and `unlit...` stay as they are).

- [ ] **Step 2: `preflight` takes `max_concurrent`; add `integrate` and `edged`**

Replace:

```python
def preflight(w: Wired) -> BoardPreflight:
    """The real launch plan of `w`'s board."""
    return w.board_preflights().preflight(root=REPO, base_branch="main", branch_prefix_of=a_board_prefix)
```

with:

```python
def preflight(w: Wired, max_concurrent: int = 1) -> BoardPreflight:
    """The real launch plan of `w`'s board, with `max_concurrent` slots."""
    return w.board_preflights().preflight(
        root=REPO, base_branch="main", branch_prefix_of=a_board_prefix, max_concurrent=max_concurrent,
    )


def integrate(w: Wired, n: int) -> str:
    """The integrate branch of `Milestone <n>` under `a_board_prefix`."""
    return f"p{milestone(w, n)[:8]}-integrate"


def edged(w: Wired, verb: str, title: str, blocker: str) -> None:
    """Add (`verb` `"block"`) or remove (`"unblock"`) the edge from the card `title` to the card `blocker` of `w`'s
    board through the program's own command; a non-zero exit fails the test with the command's output."""
    with contextlib.chdir(w.repository):
        result = CliRunner().invoke(w.app.cli, [verb, w.ids[title], "--by", w.ids[blocker]], obj=w.app)
    assert result.exit_code == 0, result.output
```

- [ ] **Step 3: `Runs` notes each call's keyword arguments**

Replace the `Runs` docstring and add the `calls` field and its write. The class becomes:

```python
class Runs:
    """The milestone-run edge. Each call notes `("run", id)` in `log` and its keyword arguments in `calls[id]`, awaits
    the id's gate when the id is one of `gated`, then raises the id's exception of `raises`, or notes `("end", id)` and
    answers the id's report of `reports` (`{"done": True}` by default). A call cancelled at its gate notes
    `("cancelled", id)` and re-raises."""

    def __init__(
        self,
        gated: Sequence[str] = (),
        reports: Mapping[str, dict[str, Any]] | None = None,
        raises: Mapping[str, BaseException] | None = None,
    ) -> None:
        self.log: Log = []
        self.calls: dict[str, dict[str, Any]] = {}
        self.gates = {card_id: asyncio.Event() for card_id in gated}
        self.reports = dict(reports or {})
        self.raises = dict(raises or {})

    async def __call__(self, card_id: str, **given: Any) -> dict[str, Any]:
        self.log.append(("run", card_id))
        self.calls[card_id] = given
        if card_id in self.gates:
            try:
                await self.gates[card_id].wait()
            except asyncio.CancelledError:
                self.log.append(("cancelled", card_id))
                raise
        if card_id in self.raises:
            raise self.raises[card_id]
        self.log.append(("end", card_id))
        return self.reports.get(card_id, {"done": True})
```

- [ ] **Step 4: Append the `blocked` helper and the four pinning tests**

Append at the end of the file:

```python
def blocked(card_id: str, *blockers: str) -> dict[str, Any]:
    """The entry of a milestone not started when the loop ended, waiting on `blockers`."""
    return {"milestone_id": card_id, "status": "blocked", "blocked_by": list(blockers)}


def test_a_new_milestone_blocked_by_a_running_one_starts_after_it():
    w = a_board((1, ()))
    m1 = milestone(w, 1)
    runs = Runs(gated=[m1])
    joined: dict[str, str] = {}
    pause = acting(runs, lambda: joined.update(added(w, a_milestone(2, (1,)))))

    answer = ran(live(w, runs, pause), preflight(w))

    m2 = joined["Milestone 2"]
    given = runs.calls[m2]
    assert (runs.log, answer["entries"], answer["changes"], given["base_branch"], given["branch_prefix"]) == (
        [("run", m1), ("end", m1), ("run", m2), ("end", m2)], {m1: done(m1), m2: done(m2)},
        [{"change": "joined", "milestone_id": m2, "detail": ""}], integrate(w, 1), f"p{m2[:8]}",
    )


def test_an_edge_removed_meanwhile_lets_the_milestone_start():
    w = a_board((1, ()), (2, (1,)))
    m1, m2 = milestone(w, 1), milestone(w, 2)
    runs = Runs(gated=[m1])

    answer = ran(live(w, runs, acting(runs, lambda: edged(w, "unblock", "Milestone 2", "Milestone 1"))), preflight(w))

    assert (runs.log, runs.calls[m2]["base_branch"], answer["changes"]) == (
        [("run", m1), ("run", m2), ("end", m2), ("end", m1)], "main",
        [
            {"change": "edges", "milestone_id": m2, "detail": ""},
            {"change": "base", "milestone_id": m2, "detail": f"{integrate(w, 1)} -> main"},
        ],
    )


@pytest.mark.parametrize("branched, expected_base", [
    pytest.param(True, lambda w: integrate(w, 1), id="integrate_branch_exists"),
    pytest.param(False, lambda w: "main", id="no_integrate_branch"),
])
def test_a_dependent_of_a_done_blocker_not_merged_stacks_on_its_integrate_branch(branched, expected_base):
    w = a_board((1, ()), (2, (1,)))
    m1, m2 = milestone(w, 1), milestone(w, 2)
    runs = Runs(gated=[m1])

    def closed() -> None:
        marked(w, "Milestone 1", "done")
        if branched:
            git(REPO, "branch", integrate(w, 1), "main")

    answer = ran(live(w, runs, acting(runs, closed)), preflight(w))

    assert (runs.log, answer["entries"], runs.calls[m2]["base_branch"]) == (
        [("run", m1), ("end", m1), ("run", m2), ("end", m2)], {m1: done(m1), m2: done(m2)}, expected_base(w),
    )


def test_every_milestone_shares_one_semaphore():
    w = a_board((1, ()))
    m1 = milestone(w, 1)
    runs = Runs(gated=[m1])
    joined: dict[str, str] = {}
    pause = acting(runs, lambda: joined.update(added(w, a_milestone(2))))

    ran(live(w, runs, pause), preflight(w, max_concurrent=2))

    slots = runs.calls[m1]["slots"]
    after_run = slots.locked()

    async def acquired() -> list[bool]:
        held = []
        for _ in range(2):
            await slots.acquire()
            held.append(slots.locked())
        return held

    assert (slots is runs.calls[joined["Milestone 2"]]["slots"], after_run, asyncio.run(acquired())) == (
        True, False, [False, True],
    )
```

Why each test proves its claim:
- the first: the launch plan held no `Milestone 2`, so `base_branch == integrate(w, 1)` and `branch_prefix ==
  f"p{m2[:8]}"` can only come from the plan of the pick that started it;
- the second: `m2` starts while `m1` runs (`("run", m2)` before `("end", m1)`), with the base of the pick after the edge
  was removed (`main`, not the launch base `integrate(w, 1)`);
- the third: `m1` is closed `done` but not merged, so the re-read stacks `m2` on `m1`'s integrate branch only when that
  branch exists;
- the fourth: `m2` joins at a later pick and receives the very same semaphore object; capacity 2 shows as
  `[False, True]` after two acquires.

- [ ] **Step 5: Run the file**

Run: `uv run pytest -q tests/modules/runs/application/services/test_live_board_service.py`
Expected: PASS (all tests, the 5 new ones included: 4 functions, one with 2 rows).

- [ ] **Step 6: Lint and architecture**

Run: `uv run ruff check` and `uv run xarch check --strict`
Expected: `All checks passed!` from ruff; `xarch` exits 0.

- [ ] **Step 7: Commit**

```bash
git add tests/modules/runs/application/services/test_live_board_service.py
git commit -m "test(runs): LiveBoardService takes edges, base and prefix at each pick and shares one semaphore

Plan-Hash: <the trailer of the docs commit, see Global Constraints>"
```

---

### Task 2: A blocker that ended not `done` and left the plan holds its dependents unless it landed

**Files:**
- Modify: `unlit/modules/runs/application/services/live_board_service.py:19-112`
- Modify: `tests/modules/runs/application/services/test_live_board_service.py` (imports, after `edged`, `live`, append
  at the end)

**Interfaces:**
- Consumes (Task 1): `Runs.calls`, `preflight(w, max_concurrent=1)`, `integrate(w, n)`, `edged(w, verb, title,
  blocker)`, `blocked(card_id, *blockers)`; from production: `BoardMilestoneService.landed(milestone_id: str, root: Path)
  -> bool` (async; never raises an `Exception`).
- Produces: `LiveBoardService._unlanded(plan: BoardPreflight, held: Collection[str], started: Collection[str], entries:
  Entries) -> set[str]` (private, async); test helpers `recorded(w: Wired, n: int, status: str) -> None`,
  `Reads(w: Wired, failing: bool = False)` with `asked: list[str]`, and
  `live(w, runs, pause, preflights=None, statuses: MilestoneStatuses | None = None)`.

- [ ] **Step 1: Extend the imports**

In `tests/modules/runs/application/services/test_live_board_service.py`, make the import block:

```python
import asyncio
import contextlib
import threading
from collections.abc import Callable, Collection, Mapping, Sequence
from pathlib import Path
from typing import Any

import pytest
from typer.testing import CliRunner

from tests.fakes.edges import NOW, REPO
from tests.modules.runs.application.wired import SPREAD_UUIDS, CardSeed, Wired, added, endless, git, marked, wired
from tests.modules.runs.builders import a_board_prefix, a_milestone_run
from tests.modules.runs.graph_works import Killed
from unlit.modules.runs.application.logic.run_id import mint_run_id
from unlit.modules.runs.application.ports.milestone_statuses import MilestoneStatuses
from unlit.modules.runs.application.services.board_milestone_service import BoardMilestoneService, Pause
from unlit.modules.runs.application.services.board_preflight_service import BoardPreflightService
from unlit.modules.runs.application.services.live_board_service import LiveBoardService
from unlit.modules.runs.domain.preflight import BoardPreflight, BoardReread
from unlit.modules.runs.domain.published import CardNode
```

- [ ] **Step 2: Add `recorded` and `Reads` right after `edged`**

```python
def recorded(w: Wired, n: int, status: str) -> None:
    """Record in `w`'s store one run of `Milestone <n>` itself, started at `NOW`, as it reads `status`."""
    card = milestone(w, n)
    run = a_milestone_run(mint_run_id(card, NOW), card, status).model_copy(update={"repo_dir": REPO})
    records = w.app.ports.runs.records
    with records.hold(run.id, ()):
        records.record_run(run)


class Reads:
    """`w`'s real `MilestoneStatuses`, noting in `asked` each milestone id whose card status is read; with `failing`,
    every `latest_run_status` raises `OSError` instead of reading."""

    def __init__(self, w: Wired, failing: bool = False) -> None:
        self._real = w.app.ports.runs.statuses
        self._failing = failing
        self.asked: list[str] = []

    def card_status(self, milestone_id: str, root: Path) -> str:
        self.asked.append(milestone_id)
        return self._real.card_status(milestone_id, root)

    def latest_run_status(self, milestone_id: str, root: Path) -> str | None:
        if self._failing:
            raise OSError("records unreadable")
        return self._real.latest_run_status(milestone_id, root)

    def run_is_live(self, run_id: str, root: Path) -> bool:
        return self._real.run_is_live(run_id, root)

    def run_status(self, run_id: str, root: Path) -> str | None:
        return self._real.run_status(run_id, root)
```

`Reads` wraps the real reader; it fakes nothing but the failure of row `landing_read_raises`. `landed` reads the card
status first, so `asked` lists each `landed` call that reached the board.

- [ ] **Step 3: `live` takes `statuses`**

Replace:

```python
def live(w: Wired, runs: Runs, pause: Pause, preflights: BoardPreflightService | None = None) -> LiveBoardService:
    """A `LiveBoardService` over `preflights` (`w.board_preflights()` when `None`) and a `BoardMilestoneService` running
    each milestone through `runs`, both pausing with `pause`."""
    reads = preflights if preflights is not None else w.board_preflights()
    return LiveBoardService(reads, BoardMilestoneService(runs, w.app.ports.runs.statuses, pause), pause)
```

with:

```python
def live(
    w: Wired, runs: Runs, pause: Pause, preflights: BoardPreflightService | None = None,
    statuses: MilestoneStatuses | None = None,
) -> LiveBoardService:
    """A `LiveBoardService` over `preflights` (`w.board_preflights()` when `None`) and a `BoardMilestoneService` running
    each milestone through `runs` and reading through `statuses` (`w`'s real ones when `None`), both pausing with
    `pause`."""
    reads = preflights if preflights is not None else w.board_preflights()
    milestones = BoardMilestoneService(runs, statuses if statuses is not None else w.app.ports.runs.statuses, pause)
    return LiveBoardService(reads, milestones, pause)
```

- [ ] **Step 4: Append the tests**

Append at the end of the file:

```python
@pytest.mark.parametrize("report, resumed", [
    pytest.param({"done": True}, False, id="ended_done"),
    pytest.param({"escalated": True}, True, id="ended_escalated_then_landed_by_another_run"),
])
def test_a_dependent_of_a_blocker_marked_merged_meanwhile_is_cut_from_the_base_branch(report, resumed):
    w = a_board((1, ()), (2, (1,)))
    m1, m2 = milestone(w, 1), milestone(w, 2)
    runs = Runs(gated=[m1], reports={m1: report})

    def merged() -> None:
        marked(w, "Milestone 1", "merged")
        if resumed:
            recorded(w, 1, "done")

    answer = ran(live(w, runs, acting(runs, merged)), preflight(w))

    assert (runs.log, answer["entries"][m2], runs.calls[m2]["base_branch"]) == (
        [("run", m1), ("end", m1), ("run", m2), ("end", m2)], done(m2), "main",
    )


@pytest.mark.parametrize("gated, actions", [
    pytest.param(False, lambda w: (), id="card_still_open"),
    pytest.param(
        True, lambda w: (lambda: (marked(w, "Milestone 1", "merged"), recorded(w, 1, "escalated")),),
        id="marked_merged_but_newest_run_not_done",
    ),
])
def test_a_dependent_whose_blocker_did_not_end_done_is_blocked_when_nothing_runs(gated, actions):
    w = a_board((1, ()), (2, (1,)))
    m1, m2 = milestone(w, 1), milestone(w, 2)
    runs = Runs(gated=[m1] if gated else [], reports={m1: {"escalated": True}})

    answer = ran(live(w, runs, acting(runs, *actions(w))), preflight(w))

    assert (("run", m2) in runs.log, answer["order"], answer["entries"][m2]) == (False, [m1, m2], blocked(m2, m1))


def test_an_edge_added_meanwhile_holds_the_dependent_back():
    w = a_board((1, ()), (2, ()), (3, (1,)))
    m2, m3 = milestone(w, 2), milestone(w, 3)
    runs = Runs(gated=[milestone(w, 1)], reports={m2: {"escalated": True}})

    def edges() -> None:
        edged(w, "block", "Milestone 3", "Milestone 2")
        edged(w, "unblock", "Milestone 3", "Milestone 1")

    answer = ran(live(w, runs, acting(runs, edges)), preflight(w))

    assert (("run", m3) in runs.log, answer["entries"][m3]) == (False, blocked(m3, m2))
    assert {"change": "edges", "milestone_id": m3, "detail": m2} in answer["changes"]


def test_two_dependents_of_one_escalated_blocker_out_of_the_plan_ask_its_landing_once():
    w = a_board((1, ()), (2, (1,)), (3, (1,)))
    m1, m2, m3 = (milestone(w, n) for n in (1, 2, 3))
    runs = Runs(gated=[m1], reports={m1: {"escalated": True}})
    reads = Reads(w)

    def merged() -> None:
        marked(w, "Milestone 1", "merged")
        recorded(w, 1, "escalated")

    answer = ran(live(w, runs, acting(runs, merged), statuses=reads), preflight(w))

    assert (reads.asked, answer["order"], answer["entries"][m2], answer["entries"][m3]) == (
        [m1], [m1, m2, m3], blocked(m2, m1), blocked(m3, m1),
    )


@pytest.mark.parametrize("closing, failing, expected_asked", [
    pytest.param(("merged", "todo"), False, lambda m1: [], id="blocker_set_back_open_is_not_asked"),
    pytest.param(("merged",), True, lambda m1: [m1], id="landing_read_raises"),
])
def test_a_blocker_that_did_not_end_done_keeps_its_dependent_blocked(closing, failing, expected_asked):
    w = a_board((1, ()), (2, (1,)))
    m1, m2 = milestone(w, 1), milestone(w, 2)
    runs = Runs(gated=[m1], reports={m1: {"escalated": True}})
    reads = Reads(w, failing=failing)

    def closed() -> None:
        recorded(w, 1, "done")
        for status in closing:
            marked(w, "Milestone 1", status)

    answer = ran(live(w, runs, acting(runs, closed), statuses=reads), preflight(w))

    assert (reads.asked, ("run", m2) in runs.log, answer["entries"][m2]) == (
        expected_asked(m1), False, blocked(m2, m1),
    )
```

What each test pins:
- `..._marked_merged_meanwhile_...`: row `ended_done` (entry `done`, met without `landed`) and row
  `ended_escalated_then_landed_by_another_run` (entry `escalated`, card `merged`, newest run `done`: `landed` is true at
  the pick after `m1` ends, so `m2` starts); both cut from `main` (spec §3.3).
- `..._is_blocked_when_nothing_runs[marked_merged_but_newest_run_not_done]`: the fourth row of spec §3.1 (card
  `merged`, newest run `escalated`: `landed` false, `m2` stays blocked). This row fails before Step 6.
- `test_an_edge_added_meanwhile_holds_the_dependent_back`: an edge added at the first pause holds `m3` on `m2` (in the
  plan, ended `escalated`), so `m3` never runs even though `m1` ended `done`.
- `test_two_dependents_...ask_its_landing_once`: `landed` is not asked while `m1` runs (no entry yet), is asked once at
  the last pick for both `m2` and `m3`, and the `blocked` entries reuse that answer (Review Focus 3 and 4). Fails before
  Step 6.
- `test_a_blocker_that_did_not_end_done_keeps_its_dependent_blocked`: row `blocker_set_back_open_is_not_asked` (a
  recorded `done` run would land it, but the card is `todo` again, so `m1` is in the plan and `landed` is never asked;
  Review Focus 1); row `landing_read_raises` (the card is `merged` with a `done` run, but the run read raises: `landed`
  false, `m2` blocked, the loop ends; Review Focus 2). Row `landing_read_raises` fails before Step 6.

- [ ] **Step 5: Run the file and watch the new rule fail**

Run: `uv run pytest -q tests/modules/runs/application/services/test_live_board_service.py`
Expected: exactly 3 FAIL, every other test PASS:
- `test_a_dependent_whose_blocker_did_not_end_done_is_blocked_when_nothing_runs[marked_merged_but_newest_run_not_done]`
- `test_two_dependents_of_one_escalated_blocker_out_of_the_plan_ask_its_landing_once`
- `test_a_blocker_that_did_not_end_done_keeps_its_dependent_blocked[landing_read_raises]`

Each fails because `m2` runs (and `reads.asked` is `[]`): the loop meets a blocker as soon as its card leaves the open
set. Any other failure is a mistake in Steps 1-4; fix it before going on.

- [ ] **Step 6: Implement the rule in `live_board_service.py`**

In `unlit/modules/runs/application/services/live_board_service.py`, inside `run`:

Add the `unmet` dict next to the other locals, replacing:

```python
        running: dict[asyncio.Task[dict[str, Any]], str] = {}
        try:
```

with:

```python
        running: dict[asyncio.Task[dict[str, Any]], str] = {}
        unmet: dict[str, list[str]] = {}
        try:
```

Judge every not-started milestone once per pick, replacing:

```python
                held = _held(plan, set_aside, started, entries)
                for card in plan.milestones:
                    if card.id in started or card.id in plan.adopted or _waits_on(card, held, entries):
                        continue
```

with:

```python
                held = _held(plan, set_aside, started, entries)
                held |= await self._unlanded(plan, held, started, entries)
                unmet = {card.id: _waits_on(card, held, entries) for card in plan.milestones if card.id not in started}
                for card in plan.milestones:
                    if card.id in started or card.id in plan.adopted or unmet[card.id]:
                        continue
```

The `blocked` entries reuse the last pick's judgment, replacing:

```python
        held = _held(plan, set_aside, started, entries)
        blocked = [card for card in plan.milestones if card.id not in started]
        for card in blocked:
            entries[card.id] = {"milestone_id": card.id, "status": "blocked", "blocked_by": _waits_on(card, held, entries)}
```

with:

```python
        blocked = [card for card in plan.milestones if card.id not in started]
        for card in blocked:
            entries[card.id] = {"milestone_id": card.id, "status": "blocked", "blocked_by": unmet[card.id]}
```

Add the method right before `_wake`:

```python
    async def _unlanded(
        self, plan: BoardPreflight, held: Collection[str], started: Collection[str], entries: Entries,
    ) -> set[str]:
        asked = dict.fromkeys(
            blocker
            for card in plan.milestones
            if card.id not in started
            for blocker in card.blocked_by
            if blocker not in held and blocker in entries and entries[blocker]["status"] != "done"
        )
        return {blocker for blocker in asked if not await self._milestones.landed(blocker, plan.root)}
```

Why this is the rule of spec §3.1: `held` already holds every milestone of the plan, every set-aside id and every
started id with no entry. A blocker not in `held` that has an entry ended and left the plan (a started milestone is never
set aside); when its entry is not `done` and `landed` is false it joins `held`, so `_waits_on` (unchanged: in `held` and
no `done` entry) lists it as unmet. `dict.fromkeys` asks each distinct blocker once per pick, only for milestones not
started. `unmet` is computed before any start of the pick, as `held` was before, so a milestone started in this pick
does not change another's judgment within it. The loop only breaks right after a pick, so `unmet` at the end is that
last pick's judgment and holds a key for every milestone not started.

- [ ] **Step 7: Run the file**

Run: `uv run pytest -q tests/modules/runs/application/services/test_live_board_service.py`
Expected: PASS (all tests).

- [ ] **Step 8: State the rule in the docstrings**

In the class docstring, replace:

```python
    the board before it started is never run, and a started one runs to its end whatever the board says. The board is
    read only through `preflight.reread`, on a worker thread; each milestone runs through `milestones.dispatch`; every
    wait is `pause`. Construction does nothing."""
```

with:

```python
    the board before it started is never run, and a started one runs to its end whatever the board says. The board is
    read only through `preflight.reread`, on a worker thread, and `milestones.landed`; each milestone runs through
    `milestones.dispatch`; every wait is `pause`. Construction does nothing."""
```

In the `run` docstring, replace:

```python
        `changes` and takes the new plan. Then it starts, in plan order, each milestone of the plan that is not started,
        not a key of `plan.adopted`, and whose every open blocker has a `done` entry; a blocker is open when it is in the
        plan, set aside by the re-read, or started with no entry yet, and an id given twice counts once. A milestone's id
        is noted as started before its dispatch, so each one is dispatched at most once per call, with the plan of its
        pick, `given` and the one semaphore of `pre.max_concurrent` made for the call. The first pick is at launch.
```

with:

```python
        `changes` and takes the new plan. Then it starts, in plan order, each milestone of the plan that is not started,
        not a key of `plan.adopted`, and has no unmet blocker. Its blockers are the distinct ids of its `blocked_by` in
        the new plan, an id given twice counting once. A blocker with a `done` entry is met. One that has no entry is
        unmet when it was started (it still runs), is a milestone of the plan, or is set aside by the re-read, and met
        otherwise. One whose entry is not `done` is unmet when it is a milestone of the plan, and otherwise unless
        `milestones.landed(blocker, plan.root)` answers true; `landed` is awaited at most once per distinct such blocker
        per pick, only for blockers of milestones not started, and a read that fails answers false. A milestone's id is
        noted as started before its dispatch, so each one is dispatched at most once per call, with the plan of its
        pick, its base and prefix included, `given` and the one semaphore of `pre.max_concurrent` made for the call. The
        first pick is at launch.
```

and replace:

```python
        `entries` maps each started milestone to its dispatch entry and each milestone of the last plan not started to
        `{"milestone_id", "status": "blocked", "blocked_by"}`, its open blockers without a `done` entry, in `blocked_by`
        order, each once. `order` is the started ids in start order, then the blocked ids in plan order. `changes` holds
        every pick's changes in pick order and `plan` is the last plan.
```

with:

```python
        `entries` maps each started milestone to its dispatch entry and each milestone of the last plan not started to
        `{"milestone_id", "status": "blocked", "blocked_by"}`, its unmet blockers as the last pick judged them, `landed`
        not being asked again, in `blocked_by` order, each once. `order` is the started ids in start order, then the
        blocked ids in plan order. `changes` holds every pick's changes in pick order and `plan` is the last plan.
```

The rest of the docstring (wake, end rule, exceptions) stays as it is.

- [ ] **Step 9: Run the file, lint and architecture**

Run: `uv run pytest -q tests/modules/runs/application/services/test_live_board_service.py`
Expected: PASS (all tests).
Run: `uv run ruff check`
Expected: `All checks passed!` (lines at most 140 characters).
Run: `uv run xarch check --strict`
Expected: exit 0 (no `#` comment added; no new module).

- [ ] **Step 10: Commit**

```bash
git add unlit/modules/runs/application/services/live_board_service.py tests/modules/runs/application/services/test_live_board_service.py
git commit -m "feat(runs): LiveBoardService holds a dependent on a blocker that left the board unlanded

A blocker that ended not done and left the plan is met only when
BoardMilestoneService.landed answers true at that pick, asked once per
blocker; the blocked entries reuse the last pick's judgment.

Plan-Hash: <the trailer of the docs commit, see Global Constraints>"
```

---

## Self-review

- Spec coverage: §3.1 rows 1-3, 5, 6 pinned by Task 1 tests and the existing ones; row 4 by Task 2 Step 6 with
  `..._blocked_when_nothing_runs[marked_merged_but_newest_run_not_done]`, `..._landed_by_another_run`,
  `..._ask_its_landing_once` and `[landing_read_raises]`; edge added (D §3 line 41) by
  `test_an_edge_added_meanwhile_holds_the_dependent_back`, edge removed by
  `test_an_edge_removed_meanwhile_lets_the_milestone_start`; §3.2 by `unmet` reuse and `..._ask_its_landing_once`; §3.3
  by tests 1, 3, 4, 5; §3.4 by `test_every_milestone_shares_one_semaphore`; §3.5 unchanged (existing tests); §3.6 by
  Task 2 Step 8. All seven named tests of §5.2 are present with the spec's names and row ids.
- Deviation from spec §5.1: `edged` uses `typer.testing.CliRunner` (a subclass of `click.testing.CliRunner`), as
  `wired.py` does, and runs inside `contextlib.chdir(w.repository)`, as `wired.marked` does, since the CLI finds the board
  from the working directory. `recorded` uses `Run.model_copy` (the model is pydantic), as `test_pause.py:38` does.
- Two helpers beyond §5.1, for the Review Focus tests: `Reads` (a recording wrapper of the real `MilestoneStatuses`, as
  `test_board_run_service.py` keeps its own statuses class) and `live(..., statuses=)`. `blocked` is a small entry
  builder.
- Verified while planning: with both tasks applied, the file's 26 tests pass, `ruff check` and `xarch check --strict`
  pass; before Task 2 Step 6 exactly the three tests named in Task 2 Step 5 fail.
<!-- task-pipeline: validated -->
