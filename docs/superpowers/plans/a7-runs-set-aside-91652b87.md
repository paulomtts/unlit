# A7: runs: set aside, frozen, adoption and the dispatch race — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or
> superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** `LiveBoardService.run` records and comments a milestone the re-read sets aside, freezes on a re-read that
raises, waits for a milestone the re-read adopts, gives set-aside and frozen milestones a `blocked` entry with a
`reason`, and `BoardMilestoneService.dispatch` turns a `ClaimedError` held by the milestone's own milestone run into an
adopted wait.

**Architecture:** A new pure function `board_change_comment` (`application/logic/`) words the card comment of a
`joined`, `base` or `set_aside` change. `LiveBoardService` gains a `board: RunsBoard` port to write those comments, a
`seen` set that makes each `set_aside`/`frozen` change appear once per distinct text, a frozen branch around the
re-read, an adopted-wait branch in its start loop, and a new end rule. `MilestoneStatuses` gains `runs_milestone`, which
the bootstrap adapter answers from its run listing and `BoardMilestoneService.dispatch` asks on a `ClaimedError`.
Integration tests run the real board, real `git` and the real store through `tests/modules/runs/application/wired.py`;
only the milestone-run edge (`Runs`), the pauses and the clock are faked.

**Tech Stack:** Python 3.13, asyncio, pytest, `uv`, `ruff`, `xarch`.

**Spec:** `docs/superpowers/specs/a7-runs-set-aside-91652b87.md` (prepended below, verbatim, headings shifted one level
down). Parent design and plan: `git show docs/live-board-spec:docs/superpowers/specs/2026-12-26-live-board-design.md`
and `git show docs/live-board-spec:docs/superpowers/plans/2026-12-26-live-board.md` (not in the working tree).

## Global Constraints

- Gates green at the end of every task: `uv run pytest -q -n 4`, `uv run ruff check`, `uv run xarch check --strict`.
  In a step, run only the tests the step names, `uv run ruff check` and `uv run xarch check --strict`; never the whole
  suite or whole folders (the run's verify step runs the full gate).
- About 300 lines of code and tests, about ten files (CLAUDE.md "Cutting cards").
- `uv run xarch where <path>` before creating a file; fix what `xarch check` reports by its `fix:` line; never loosen the
  profile, a guard, a gate or an existing test.
- No `#` comments in `unlit/` or `tests/`; docstrings state the contract only (what a caller can rely on).
- Tests run real code wired by `bootstrap/`; only edges are faked; no wall-clock wait (`tests/architecture/test_no_wall_clock.py`).
- Temporary files only through `tmp_path` or `tempfile`; never edit `tests/recordings/`.
- No release, tag, version bump, reinstall; push nothing.
- `wired.py` and `app.py` are not touched (A8 wires the live engine).
- Never use `pkill`/`killall`/`kill` by pattern; stop a stuck test with `timeout 300 uv run pytest ...`.

## Review Focus

1. **The ownership read raises at dispatch** (records unreadable while a `ClaimedError` comes back): the milestone must
   end `escalated` with the `ClaimedError` text, not hang or adopt. Pinned by row `ownership_read_raises` of
   `test_a_claim_by_the_milestones_own_run_at_dispatch_is_an_adoption` (Task 2).
2. **The board refuses a comment** (`comment_add` raises `BoardError`, e.g. the board is locked): the change stays in
   `changes`, the loop goes on, other milestones run. Pinned by
   `test_a_comment_the_board_refuses_is_dropped_and_the_change_kept` (Task 3).
3. **A set-aside milestone canceled before the loop ends**: it is in no later `set_aside`, so it must get no `blocked`
   entry and no place in `order`. Pinned by `test_a_set_aside_milestone_canceled_meanwhile_gets_no_entry` (Task 3).
4. **Two different refusal texts while frozen**: each distinct text is recorded once, in order. Pinned by the third
   refused pick (`LOCKED`) of `test_an_unreadable_board_keeps_the_last_good_plan_and_is_recorded_once` (Task 4).
5. **A milestone adopted at launch** (`pre.adopted` non-empty, the path A8 will feed): it is waited for, never
   dispatched, and its dependent starts once its adopted run ends `done`. Pinned by
   `test_a_milestone_adopted_at_launch_is_waited_for_not_started` (Task 5).

**Open point for the owner, not pinned by a test:** a foreign claim's `ClaimedError` text carries the holder's
heartbeat age (`heartbeat <age>s ago`). With a real clock that age grows between picks, so the text differs at every
pick and the spec's rule "one `set_aside` change and one comment per distinct text" adds a change and a card comment
about every `BLOCKER_POLL_SECONDS` while the claim stays. The tests' clock does not move, so they cannot see it. The
plan follows the spec as written; deduplicating claim refusals by holder is a follow-up decision.

---

## The spec (verbatim; headings shifted one level down)

## A7: runs: set aside, frozen, adoption and the dispatch race

Card `91652b87`, plan task A7 (Milestone 1, Story A, the board loop). Blocked by A6, which is merged on this branch.

**Parent design:** `docs/superpowers/specs/2026-12-26-live-board-design.md` on the local branch `docs/live-board-spec`
(read with `git show docs/live-board-spec:<path>`; it is not in the working tree). Cited below as **D§n:line**.
**Parent plan:** `docs/superpowers/plans/2026-12-26-live-board.md` on the same branch, task A7 (plan lines 141-161),
"Global constraints" (plan lines 19-37). Cited as **P:line**.

### 1. Goal

The live board loop (`LiveBoardService.run`) reacts to what `BoardPreflightService.reread` already decides but the
loop ignores today:

1. a milestone the re-read **sets aside** is recorded in `changes` once per distinct error text and commented on its
   card (D§3:45-48, D§3:63-66);
2. a re-read that **raises** freezes the board: the last good plan stays, the reason is recorded once per distinct
   text (D§3:50-51);
3. a milestone the re-read **adopts** is waited for as an adopted run, not skipped and forgotten (D§3:53-55);
4. a `ClaimedError` at **dispatch** whose holder is the milestone's own milestone run is an adoption of that run, not
   an escalation (D§3:55-57);
5. the **end rule** gives every milestone not started a `blocked` entry, with `"reason"` when it is set aside or the
   board is frozen (D§3:59-61).

### 2. Where things stand (A6, read from the code)

- `unlit/modules/runs/application/services/live_board_service.py:30-99`: each pick re-reads on a worker thread,
  extends `changes` with `board_plan_diff`, takes the new plan, starts each milestone that is not started, not in
  `plan.adopted` and has no unmet blocker. `reread.set_aside` is used only to hold dependents (`_held`, :122).
  A `reread` that raises propagates and cancels every running milestone (docstring :58-60).
- End rule (:96-98): each milestone of the last plan not started gets
  `{"milestone_id", "status": "blocked", "blocked_by"}`; set-aside milestones get no entry at all.
- `plan.adopted` milestones are skipped (:81) and never waited for.
- `BoardMilestoneService.dispatch` (`board_milestone_service.py:89-111`) turns every `Exception`, a `ClaimedError`
  included, into an `escalated` entry. `BoardMilestoneService.adopted` (:53-87) is the adopted wait.
- `LiveBoardService` has no board port; `RunsBoard.comment_add` (`ports/runs_board.py:29`) is not idempotent.
- `MilestoneStatuses` (`ports/milestone_statuses.py`) cannot tell which milestone or story a run belongs to.

### 3. Behaviour

#### 3.1 Construction

`LiveBoardService(preflight, milestones, board, pause)`: a new parameter `board: RunsBoard` (the runs module's board
port), placed after `milestones`. Construction still does nothing. No production code constructs `LiveBoardService`
yet (A8 wires it, P:163-173), so the only call site that changes is the test helper `live()`.

#### 3.2 A pick, when the re-read answers

Unchanged from A6, plus, in this order, after `board_plan_diff`'s entries for the pick:

- For each milestone id of `reread.set_aside`, in its order (level order), whose `(milestone id, error text)` pair has
  not been recorded before **in this call**: append `{"change": "set_aside", "milestone_id": <id>, "detail": <the
  error text exactly as `set_aside` gives it, "<type name>: <message>">}` (D§3:48, D§3:64; P:146-147).
  A milestone that is set aside again with the same text at a later pick adds nothing; with a different text it adds
  one more entry. A milestone set aside, repaired (it then `joined` by `board_plan_diff`), and set aside again with
  the same text adds nothing the second time.
- For each change appended at this pick, in order, whose `change` is `joined`, `base` or `set_aside`: one call
  `board.comment_add(milestone_id, board_change_comment(change), author="unlit", repo_dir=plan.root)`, on a worker
  thread (`asyncio.to_thread`), awaited before the pick starts any milestone (D§3:65-66; P:148-149). A
  `unlit.modules.runs.domain.errors.BoardError` raised by the call is dropped: the change stays in `changes`, the loop
  goes on, no retry. Changes of kind `dropped`, `edges` and `frozen` get no comment.
- A pick that answers clears the frozen state (3.3).
- **Adoption** (D§3:53-55; P:151): each milestone of the new plan that is a key of `plan.adopted`, not started, is
  noted as started (its id appended to `started`, in plan order with the milestones this pick dispatches) and runs
  `milestones.adopted(card.id, plan.adopted[card.id], plan.root)` as a running task. It is never dispatched. Its
  blockers are not consulted (it already runs elsewhere). While its wait runs it is held like any started milestone
  without an entry, so a dependent waits for it; its wait's entry (`{"milestone_id", "status", "adopted": True}`, as
  `adopted` answers) becomes its entry when the wait ends, and a dependent starts only when that entry is `done`.
  Since it is in `started`, the next re-read treats it as kept and leaves it out of the claim check
  (`board_preflight_service.py:92-103`).

#### 3.3 A pick, when the re-read raises

When `preflight.reread` raises an `Exception` (a `BoardError` from the board, a `DependencyCycleError` among
milestones, a lookup's `WorkflowStepError`, or any other `Exception`) (D§3:50-51; P:147-148):

- the plan and the last `set_aside` stay those of the last re-read that answered (`pre` and `{}` before the first);
- `{"change": "frozen", "milestone_id": "", "detail": "<type name>: <message>"}` is appended once per distinct
  detail text in this call;
- the board is **frozen** for this pick: `board_plan_diff` is not computed, `landed` is not asked, no comment is
  written and **no milestone starts**, adopted waits included. Rationale: the board's current state (cancellations,
  edges, claims) is unknown, so starting from the old plan could run a milestone canceled meanwhile or race a claim.
  Milestones already running go on;
- the loop then behaves as after any pick: with something running it waits for the next pick; with nothing running it
  ends (the end rule, 3.5).

A `BaseException` that is not an `Exception` (cancellation, `KeyboardInterrupt`, `Killed`) from the re-read, a run,
or a comment still cancels every running milestone and the pending pause, awaits them, and propagates unchanged
(A5's contract, `test_a_base_exception_ends_the_loop_and_propagates`, unchanged). An `Exception` other than
`BoardError` from `comment_add` escapes the pick and does the same (the port's contract says every failure is a
`BoardError`, `ports/runs_board.py:12-13`).

#### 3.4 Dispatch race

`BoardMilestoneService.dispatch` (D§3:55-57; P:151-152): when the milestone run raises `ClaimedError` and
`statuses.runs_milestone(error.run_id, card.id, pre.root)`, read on a worker thread (`asyncio.to_thread`, as every
`statuses` read is), answers true, dispatch answers
`await self.adopted(card.id, error.run_id, pre.root)`: the adopted wait on that run, its entry carrying
`"adopted": True`. Otherwise, the read answering false or raising an `Exception`, the entry is the usual
`{"milestone_id", "status": "escalated", "error": "ClaimedError: <message>"}`. Every other `Exception` is unchanged.
The milestone was already noted as started before dispatch (A5), so it is never dispatched again.

New port method on `MilestoneStatuses` (`unlit/modules/runs/application/ports/milestone_statuses.py`):

```python
def runs_milestone(self, run_id: str, milestone_id: str, root: Path) -> bool:
    """Whether the records of the repository at `root` hold the run `run_id` and it is a run of the milestone
    `milestone_id` itself: its milestone is that id and it has no story. `False` when they hold no such run."""
```

The adapter `unlit/bootstrap/board_runstore_milestone_statuses.py` answers it from its existing `_run(run_id, root)`
listing entry: `entry["milestone_id"] == milestone_id and entry["story_id"] is None`. This is the same test as
`BoardPreflightService._runs_milestone` (`board_preflight_service.py:205-207`) makes over `RunRecords`. The test double
`Reads` in `test_live_board_service.py` forwards it; the `Scripted` double of `test_board_run_service.py` is left as it is
(it already lacks `run_is_live`, and only a `ClaimedError` at dispatch calls the new method). These two files are outside the card's file list: the card's
contract needs the holder's milestone and `BoardMilestoneService` reads the records only through `statuses`
(`board_milestone_service.py:33-35`); flag it in the PR.

#### 3.5 End rule

The loop ends at the first pick after which nothing runs (unchanged). Then, for `entries` and `order` (D§3:59-61;
P:149-150):

- **Not frozen** (the last pick's re-read answered): each milestone of the last plan not started gets
  `{"milestone_id", "status": "blocked", "blocked_by": [...]}` exactly as today; then each id of the last
  `set_aside` gets `{"milestone_id", "status": "blocked", "reason": <its set_aside text>}` (no `blocked_by`: it is not
  in the plan).
- **Frozen** (the last pick's re-read raised): each milestone of the last good plan not started, then each id of the
  last good `set_aside`, gets `{"milestone_id", "status": "blocked", "reason": <the frozen detail of the last pick>}`.
- `order` is the started ids in start order (adopted ones included), then the plan's blocked ids in plan order, then
  the set-aside ids in `set_aside` order. A set-aside id that was started earlier in the call keeps its started entry
  and is not listed twice.

`"reason"` replaces `"blocked_by"`; an entry never carries both.

#### 3.6 `board_change_comment`

New pure function `unlit/modules/runs/application/logic/board_change_comment.py`
(`uv run xarch where` places it in `application/logic/`, unit tier):

```python
def board_change_comment(change: Mapping[str, str]) -> str | None:
```

- `joined` → `"unlit: this milestone joined the running board run."`
- `base` → `"unlit: the board run moved this milestone's base: <detail>."` (detail is `"<old> -> <new>"`).
- `set_aside` → `"unlit: the board run set this milestone aside: <detail>\nIt is judged again at every pick."`
- any other `change` (`dropped`, `edges`, `frozen`, an unknown one) → `None`.

The body is plain text, never longer than `CAP` (1500, `logic/comments.py:8`): when it would be longer, only the
detail is cut, its kept head followed by `ELLIPSIS` (`logic/comments.py:12`), so that the body, the text around the
detail kept whole, is exactly `CAP` characters. Never raises for a mapping that has
`change` and `detail` keys; nothing is changed. The author `unlit` is passed at the call site, not part of the body.

### 4. Error paths, summarised

| Condition | Observable result |
| --- | --- |
| Re-read sets a milestone aside | one `set_aside` change per distinct text; one comment per such change; milestone not started; its dependents wait; at the end, `blocked` with `reason` |
| Re-read raises an `Exception` | one `frozen` change per distinct text; nothing starts that pick; running ones go on; with nothing running the loop ends, every not-started one `blocked` with the frozen `reason` |
| Re-read raises a `BaseException` | running milestones cancelled; propagates; nothing answered (unchanged) |
| `comment_add` raises `BoardError` | dropped; change kept; loop goes on |
| `comment_add` raises another `Exception` | escapes the pick: running cancelled, propagates |
| Re-read adopts a not-started milestone | adopted wait runs; never dispatched; dependents wait for its entry |
| Dispatch: `ClaimedError` by the milestone's own milestone run | adopted wait on `error.run_id` |
| Dispatch: `ClaimedError` by any other run, or the ownership read raises | `escalated` entry, as today |

### 5. Tests

Run in steps (card): `uv run pytest -q tests/modules/runs/application/services/test_live_board_service.py
tests/modules/runs/application/logic/test_board_change_comment.py
tests/modules/runs/application/services/test_board_run_service.py`.

**Integration tier** (`tests/modules/runs/application/services/test_live_board_service.py`): `xarch where` puts this
file in the integration tier: the real services wired by `bootstrap/` over a sandbox board and records, faking only
the edges (the milestone-run edge `Runs`, the scripted pause `acting`, the clock). Every behaviour here crosses the
real `reread`, the real board and the real records, so it belongs there. No wall-clock wait: pauses are scripted
(`acting`, `YIELDS`, `endless`).

| Test | Proves |
| --- | --- |
| `test_a_misshapen_new_milestone_is_set_aside_and_the_rest_runs` | m1 running; a misshapen m2 (`CardShapeError`, e.g. a story with a deep card) and a sound m3 are added; m3 runs, m2 never runs; m2's entry is `blocked` with `reason` starting `CardShapeError:`; `order` ends with m2 |
| `test_a_set_aside_is_recorded_once_and_commented_on_its_card` | the same set-aside seen at several picks gives exactly one `set_aside` change and exactly one comment on m2's card by `unlit` whose body is `board_change_comment` of that change (read back with `comment_list`) |
| `test_a_milestone_repaired_meanwhile_joins_at_the_next_pick` | m2 set aside at one pick, repaired at the next (extra card canceled), then `joined` and runs; `changes` holds `set_aside` then `joined`; m2's card holds one comment for each |
| `test_an_unreadable_board_keeps_the_last_good_plan_and_is_recorded_once` | a `reread` that raises (a `Noting`-style subclass raising `BoardError` at chosen picks) while m1 runs: m1 ends `done`; one `frozen` change with `milestone_id` `""` and detail `"BoardError: <msg>"` although several picks raised the same text; once the re-read answers again a waiting dependent starts |
| `test_a_frozen_board_with_nothing_running_ends_blocked_with_the_reason` | every re-read raises from the first pick: nothing is dispatched; every milestone of `pre` is `blocked` with the frozen `reason` and no `blocked_by`; the loop ends (guarded by `HANG_GUARD`) |
| `test_a_milestone_whose_own_run_went_live_meanwhile_is_adopted_not_started` | m1 running; m2 added and its own milestone run takes a live lease on m2's claim keys (records `hold`, kept open across picks); m2 is never dispatched; when that lease ends and the run is recorded `done` with the card `done`, m2's entry is `{"milestone_id", "status": "done", "adopted": True}` and m2 is in `order` |
| `test_a_claim_by_the_milestones_own_run_at_dispatch_is_an_adoption` | table: the run edge raises `ClaimedError` naming (row `own_milestone_run`) a recorded run of m1 itself, its card `done` → entry `done` with `"adopted": True`, dispatched once; (row `a_story_run_of_the_milestone`) a story run of m1 → `escalated` with `error` `ClaimedError: ...`; (row `another_milestones_run`) a run of another milestone → `escalated` |
| `test_a_foreign_claim_at_a_reread_sets_one_milestone_aside` | m1 running; m2 and m3 added; another milestone's run holds a live claim on m2's keys; m2 is set aside with reason `ClaimedError: ...`, m3 runs, the loop does not end early and ends with m2 `blocked` with that reason |
| `test_a_dependent_of_an_adopted_milestone_still_waits_for_its_run` | table: m2 adopted, m3 blocked by m2; m3 is not dispatched while m2's adopted run is live; row `adopted_run_ends_done`: m3 runs after; row `adopted_run_ends_escalated`: m3 ends `blocked` with `blocked_by` `[m2]` |

**Changed existing test (CARRY RULE):** `test_a_blocker_set_aside_by_the_reread_holds_its_dependent` (test file
:259). It pins A6's end rule, in which a set-aside milestone has no entry. A7 changes that contract (3.5): its
expected `order` becomes `[m1, m3, m2]` and `entries` gains `m2: {"milestone_id": m2, "status": "blocked",
"reason": <CardShapeError text>}`; m3's entry is unchanged. Nothing is loosened. The helper `live()` passes
`w.app.ports.runs.board` as the new `board` argument, and `Reads` forwards `runs_milestone`. No other existing test in
the three files pins a changed contract: `test_with_nothing_running_and_nothing_to_start_the_loop_ends_blocked` has
nothing set aside and no frozen pick, and `test_a_base_exception_ends_the_loop_and_propagates` pins only the
`BaseException` path, which is unchanged.

**Unit tier** (`tests/modules/runs/application/logic/test_board_change_comment.py`): a pure function of
`application/logic/`, so a unit test with no ports. One parametrised table `test_board_change_comment`, an `id` per
row: `joined`, `base`, `set_aside`, `dropped_is_silent`, `edges_is_silent`, `frozen_is_silent`,
`unknown_change_is_silent`, `long_detail_is_cut_to_the_cap` (a `set_aside` change with a 2000-character detail: the body is exactly `CAP`
characters, the detail's head then `ELLIPSIS`, and still ends with `"\nIt is judged again at every pick."`; the row
asserts the exact body).

### 6. Constraints inherited

- Gates green at the end: `uv run pytest -q -n 4`, `uv run ruff check`, `uv run xarch check --strict` (P:21-22).
- About 300 lines of code and tests, about ten files (P:23-24; CLAUDE.md "Cutting cards"). Estimate: ~290 plus ~20
  for the port method, adapter and `Reads`. **Split point if over:** the dispatch race (3.4, the port method, the
  adapter, `test_a_claim_by_the_milestones_own_run_at_dispatch_is_an_adoption`) goes to its own card.
- `uv run xarch where <path>` before creating a file; fix what `xarch check` reports by its `fix:` line; never loosen
  the profile, a guard, a gate or an existing test (P:25-27).
- No `#` comments in `unlit/` or `tests/`; docstrings state the contract only (P:28). The `run` docstring is updated
  for 3.2-3.5; the `dispatch` docstring for 3.4.
- Tests run real code wired by `bootstrap/`; only edges are faked; no wall-clock wait (P:29-31).
- Temporary files only through `tmp_path` or `tempfile`; never edit `tests/recordings/` (P:35).
- No release, tag, version bump, reinstall; push nothing (card).

### 7. Out of scope

- Wiring the live engine into `BoardRunService.engine`, `app.py`, `wired.py`, the detached run and the payload's
  `changes`/`milestones` keys: **A8** (P:163-173). `wired.py` and `app.py` are not touched by this card.
- A run row or events for the board run (D§9 question 6: not now).
- Any change inside a started milestone (D§7:114; Phase 2, D§8).
- Changes to `BoardPreflightService.reread` or `preflight` (A2, A3 are done); the launch preflight still refuses a
  board with a foreign claim (D§3:55).
- `docs/project/engine-deviations.md` and other docs: **F1** (P:268).
- Retrying a failed comment, or making comments idempotent across board runs.

---

## File Structure

| File | Change | Responsibility |
| --- | --- | --- |
| `unlit/modules/runs/application/logic/board_change_comment.py` | Create | Pure wording of the card comment for one board change (`xarch where`: `application/logic/`, unit tier). |
| `tests/modules/runs/application/logic/test_board_change_comment.py` | Create | Unit table for `board_change_comment`. |
| `unlit/modules/runs/application/ports/milestone_statuses.py` | Modify | New port method `runs_milestone`. |
| `unlit/bootstrap/board_runstore_milestone_statuses.py` | Modify | Adapter answers `runs_milestone` from its run listing. |
| `unlit/modules/runs/application/services/board_milestone_service.py` | Modify | `dispatch`: a `ClaimedError` by the milestone's own run is an adopted wait. |
| `unlit/modules/runs/application/services/live_board_service.py` | Modify | `board` port, set-aside changes and comments, frozen picks, adopted waits, new end rule. |
| `tests/modules/runs/application/services/test_live_board_service.py` | Modify | Integration tests for all of the above; `Reads` forwards `runs_milestone`; `live()` passes `board` and `waits`; the CARRY change. |

`tests/modules/runs/application/services/test_board_run_service.py` is **not** changed: its `Scripted` double already
lacks `run_is_live`, and only a `ClaimedError` at dispatch calls the new method (spec 3.4). Flag in the PR that the port
file, the adapter and `Reads` are outside the card's original file list (spec 3.4).

Task order: 1 (pure function) → 2 (dispatch race) → 3 (set aside, comments, end rule) → 4 (frozen) → 5 (adoption).
Each task leaves the three gates green.

---

### Task 1: `board_change_comment`

**Files:**
- Create: `unlit/modules/runs/application/logic/board_change_comment.py`
- Test: `tests/modules/runs/application/logic/test_board_change_comment.py`

**Interfaces:**
- Consumes: `CAP` (1500) and `ELLIPSIS` (`"…"`) from `unlit/modules/runs/application/logic/comments.py:8,12`.
- Produces: `board_change_comment(change: Mapping[str, str]) -> str | None`, used by Task 3
  (`LiveBoardService._comment`) and by the Task 3 tests to build expected comment bodies.

- [ ] **Step 1: Check the placement**

Run: `uv run xarch where unlit/modules/runs/application/logic/board_change_comment.py`
Expected: `part: application/logic/ in module 'runs'`, `tested by: unit tier: tests/modules/runs/application/logic/test_board_change_comment.py`.

- [ ] **Step 2: Write the failing test**

Create `tests/modules/runs/application/logic/test_board_change_comment.py`:

```python
import pytest

from unlit.modules.runs.application.logic.board_change_comment import board_change_comment
from unlit.modules.runs.application.logic.comments import CAP, ELLIPSIS

SET_ASIDE = "unlit: the board run set this milestone aside: "
"""The text before the detail of a `set_aside` comment."""

AGAIN = "\nIt is judged again at every pick."
"""The text after the detail of a `set_aside` comment."""


def a_change(change: str, detail: str = "") -> dict[str, str]:
    return {"change": change, "milestone_id": "m1", "detail": detail}


@pytest.mark.parametrize("change, expected", [
    pytest.param(a_change("joined"), "unlit: this milestone joined the running board run.", id="joined"),
    pytest.param(
        a_change("base", "p1-integrate -> main"), "unlit: the board run moved this milestone's base: p1-integrate -> main.",
        id="base",
    ),
    pytest.param(
        a_change("set_aside", "CardShapeError: card shape: bad"), f"{SET_ASIDE}CardShapeError: card shape: bad{AGAIN}",
        id="set_aside",
    ),
    pytest.param(a_change("dropped"), None, id="dropped_is_silent"),
    pytest.param(a_change("edges", "m0"), None, id="edges_is_silent"),
    pytest.param(a_change("frozen", "BoardError: board unreadable"), None, id="frozen_is_silent"),
    pytest.param(a_change("renamed", "m0"), None, id="unknown_change_is_silent"),
    pytest.param(
        a_change("set_aside", "x" * 2000), f"{SET_ASIDE}{'x' * 1418}{ELLIPSIS}{AGAIN}", id="long_detail_is_cut_to_the_cap",
    ),
])
def test_board_change_comment(change, expected):
    before = dict(change)

    body = board_change_comment(change)

    assert (body, change, body is None or len(body) <= CAP) == (expected, before, True)
```

The long row's numbers: `len(SET_ASIDE)` is 47, `len(AGAIN)` is 34, so the detail keeps `1500 - 47 - 34 - 1 = 1418`
characters before the one-character `ELLIPSIS`, and the body is exactly 1500 characters.

- [ ] **Step 3: Run the test to verify it fails**

Run: `uv run pytest -q tests/modules/runs/application/logic/test_board_change_comment.py`
Expected: collection error, `ModuleNotFoundError: No module named 'unlit.modules.runs.application.logic.board_change_comment'`.

- [ ] **Step 4: Write the implementation**

Create `unlit/modules/runs/application/logic/board_change_comment.py`:

```python
from collections.abc import Mapping

from unlit.modules.runs.application.logic.comments import CAP, ELLIPSIS

JOINED = "unlit: this milestone joined the running board run."
"""The body of a `joined` change's comment."""

AROUND = {
    "base": ("unlit: the board run moved this milestone's base: ", "."),
    "set_aside": ("unlit: the board run set this milestone aside: ", "\nIt is judged again at every pick."),
}
"""For each change kind whose comment carries the change's detail, the text before and the text after that detail."""


def board_change_comment(change: Mapping[str, str]) -> str | None:
    """The plain-text body of the comment a board run writes on a milestone's card for the board change `change`, or
    `None` when that kind of change gets no comment.

    `joined` gives `JOINED`; `base` and `set_aside` give the change's `detail` between the two texts `AROUND` holds for
    the kind; any other `change` gives `None`. The body is at most `CAP` characters: when it would be longer, only the
    detail is cut, its head kept and followed by `ELLIPSIS`, so that the body is exactly `CAP` characters. Never raises
    for a mapping with `change` and `detail` keys, and `change` is not changed.
    """
    kind = change["change"]
    if kind == "joined":
        return JOINED
    if kind not in AROUND:
        return None
    before, after = AROUND[kind]
    detail = change["detail"]
    room = CAP - len(before) - len(after)
    if len(detail) > room:
        detail = detail[: room - len(ELLIPSIS)] + ELLIPSIS
    return f"{before}{detail}{after}"
```

- [ ] **Step 5: Run the test to verify it passes**

Run: `uv run pytest -q tests/modules/runs/application/logic/test_board_change_comment.py`
Expected: `8 passed`.

- [ ] **Step 6: Lint and architecture**

Run: `uv run ruff check && uv run xarch check --strict`
Expected: both clean.

- [ ] **Step 7: Commit**

```bash
git add unlit/modules/runs/application/logic/board_change_comment.py tests/modules/runs/application/logic/test_board_change_comment.py
git commit -m "feat(runs): board_change_comment words the card comment of a board change"
```

---

### Task 2: The dispatch race

**Files:**
- Modify: `unlit/modules/runs/application/ports/milestone_statuses.py` (append a method after `run_status`, line 28)
- Modify: `unlit/bootstrap/board_runstore_milestone_statuses.py` (add a method after `run_status`, line 36)
- Modify: `unlit/modules/runs/application/services/board_milestone_service.py:1-11` (imports) and `:89-111` (`dispatch`)
- Test: `tests/modules/runs/application/services/test_live_board_service.py`

**Interfaces:**
- Consumes: `BoardMilestoneService.adopted(milestone_id, run_id, root) -> dict[str, Any]` (existing,
  `board_milestone_service.py:53`); `ClaimedError.run_id` (`unlit/modules/runs/domain/errors.py:264`).
- Produces: `MilestoneStatuses.runs_milestone(run_id: str, milestone_id: str, root: Path) -> bool`; test helpers
  `a_run(run_id, card_id, status, story=None) -> Run`, `written(w, run) -> None`, `adopted_done(card_id) -> dict`
  (used again in Task 5); `Reads(w, failing=True)` now also fails `runs_milestone`.

- [ ] **Step 1: Write the failing test**

In `tests/modules/runs/application/services/test_live_board_service.py`:

a) Imports. Add these (keep the import block sorted; `uv run ruff check --fix` sorts it):

```python
import os
from tests.fakes.edges import HERE, NOW, REPO
from unlit.modules.runs.application.logic.claim_keys import card_claim
from unlit.modules.runs.domain.claims import ClaimHolder
from unlit.modules.runs.domain.errors import ClaimedError
from unlit.modules.runs.domain.models import Run, RunConfig
```

(`from tests.fakes.edges import NOW, REPO` already exists: change it to `from tests.fakes.edges import HERE, NOW, REPO`.)

b) Below `recorded` (line 75-81), add:

```python
def a_run(run_id: str, card_id: str, status: str, story: str | None = None) -> Run:
    """The run `run_id` of the milestone `card_id` in `REPO`, of its story `story` when one is given, as it reads
    `status`."""
    return a_milestone_run(run_id, card_id, status).model_copy(update={"repo_dir": REPO, "config": RunConfig(story_id=story)})


def written(w: Wired, run: Run) -> None:
    """`run` recorded in `w`'s store under a lease of its own, taken for the write and released after it."""
    records = w.app.ports.runs.records
    with records.hold(run.id, ()):
        records.record_run(run)


def adopted_done(card_id: str) -> dict[str, Any]:
    """The entry of a milestone whose adopted run ended `done` with its card `done`."""
    return {"milestone_id": card_id, "status": "done", "adopted": True}
```

c) Replace the whole `class Reads` (lines 84-106) with:

```python
class Reads:
    """`w`'s real `MilestoneStatuses`, noting in `asked` each milestone id whose card status is read; with `failing`,
    every `latest_run_status` and every `runs_milestone` raises `OSError` instead of reading."""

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

    def runs_milestone(self, run_id: str, milestone_id: str, root: Path) -> bool:
        if self._failing:
            raise OSError("records unreadable")
        return self._real.runs_milestone(run_id, milestone_id, root)
```

d) At the end of the file, add:

```python
@pytest.mark.parametrize("holder_of, story, failing, adopted", [
    pytest.param(1, None, False, True, id="own_milestone_run"),
    pytest.param(1, "Story 1", False, False, id="a_story_run_of_the_milestone"),
    pytest.param(2, None, False, False, id="another_milestones_run"),
    pytest.param(1, None, True, False, id="ownership_read_raises"),
])
def test_a_claim_by_the_milestones_own_run_at_dispatch_is_an_adoption(holder_of, story, failing, adopted):
    w = a_board((1, ()), (2, ()))
    m1, holder = milestone(w, 1), milestone(w, holder_of)
    run_id = mint_run_id(holder, NOW)
    claimed = ClaimedError(ClaimHolder(key=card_claim(m1), run_id=run_id, pid=os.getpid(), host=HERE, heartbeat_at=NOW), NOW)
    runs = Runs(gated=[m1], raises={m1: claimed})

    def ended() -> None:
        marked(w, "Milestone 1", "done")
        written(w, a_run(run_id, holder, "done", story and w.ids[story]))

    answer = ran(live(w, runs, acting(runs, ended), statuses=Reads(w, failing=failing)), preflight(w))

    expected = adopted_done(m1) if adopted else {"milestone_id": m1, "status": "escalated", "error": f"ClaimedError: {claimed}"}
    assert (runs.log.count(("run", m1)), answer["entries"][m1]) == (1, expected)
```

How it runs: m1's run waits at its gate; the first pause marks m1's card `done` and records the run `run_id` as
`done` (its lease released, so it is not live); the next pause opens the gate and m1's run raises the `ClaimedError`.
In row `own_milestone_run` the run is m1's own milestone run, so dispatch waits for it: not live, `done`, card `done`.

- [ ] **Step 2: Run the test to verify it fails**

Run: `uv run pytest -q tests/modules/runs/application/services/test_live_board_service.py -k test_a_claim_by_the_milestones_own_run_at_dispatch_is_an_adoption`
Expected: 1 failed, 3 passed. Row `own_milestone_run` fails with an `AssertionError` showing
`{'milestone_id': ..., 'status': 'escalated', 'error': 'ClaimedError: ...'}` where `adopted_done(m1)` was expected.
The other three rows pin the unchanged path and already pass.

- [ ] **Step 3: Add the port method**

Append to `class MilestoneStatuses` in `unlit/modules/runs/application/ports/milestone_statuses.py`, after `run_status`:

```python

    def runs_milestone(self, run_id: str, milestone_id: str, root: Path) -> bool:
        """Whether the records of the repository at `root` hold the run `run_id` and it is a run of the milestone
        `milestone_id` itself: its milestone is that id and it has no story. `False` when they hold no such run."""
        ...
```

Also change the class docstring's first sentence to name it: replace
`its card on the\n    board, its newest run in the records, and a given run by its id.` with
`its card on the\n    board, its newest run in the records, and a given run by its id, whether live, its status or whose run it is.`
(keep the lines under 120 characters; re-wrap the docstring if needed).

- [ ] **Step 4: Add the adapter method**

In `unlit/bootstrap/board_runstore_milestone_statuses.py`, after `run_status` (line 34-36), add:

```python
    def runs_milestone(self, run_id: str, milestone_id: str, root: Path) -> bool:
        entry = self._run(run_id, root)
        return entry is not None and entry["milestone_id"] == milestone_id and entry["story_id"] is None
```

- [ ] **Step 5: Change `dispatch`**

In `unlit/modules/runs/application/services/board_milestone_service.py`:

a) Add the import (sorted with the others):

```python
from unlit.modules.runs.domain.errors import ClaimedError
```

b) Replace the whole `dispatch` method (lines 89-111) with:

```python
    async def dispatch(
        self, pre: BoardPreflight, card: CardNode, given: dict[str, Any], slots: asyncio.Semaphore,
    ) -> dict[str, Any]:
        """Run the milestone `card` through `milestones` and answer its entry.

        `milestones` is awaited with the card id, `root=pre.root`, `base_branch=pre.bases[card.id]`,
        `branch_prefix=pre.prefixes[card.id]`, `slots` and every key of `given`; the entry is `{"milestone_id",
        "status": milestone_status(report), **report}`. A `ClaimedError` whose `run_id` `statuses.runs_milestone`, read
        on a worker thread, says is a run of this very milestone answers `adopted(card.id, error.run_id, pre.root)`:
        the wait for that run, its entry carrying `"adopted": True`. Any other `Exception`, a missing base or prefix, a
        `ClaimedError` of another run and one whose read raises an `Exception` included, answers `{"milestone_id",
        "status": "escalated", "error": "<type name>: <message>"}`; a `BaseException` that is not an `Exception`
        propagates.
        """
        try:
            report = await self._milestones(
                card.id,
                root=pre.root,
                base_branch=pre.bases[card.id],
                branch_prefix=pre.prefixes[card.id],
                slots=slots,
                **given,
            )
        except Exception as error:
            if isinstance(error, ClaimedError) and await self._runs_milestone(error.run_id, card.id, pre.root):
                return await self.adopted(card.id, error.run_id, pre.root)
            return {"milestone_id": card.id, "status": "escalated", "error": f"{type(error).__name__}: {error}"}
        return {"milestone_id": card.id, "status": milestone_status(report), **report}

    async def _runs_milestone(self, run_id: str, milestone_id: str, root: Path) -> bool:
        try:
            return await asyncio.to_thread(self._statuses.runs_milestone, run_id, milestone_id, root)
        except Exception:
            return False
```

- [ ] **Step 6: Run the tests to verify they pass**

Run: `uv run pytest -q tests/modules/runs/application/services/test_live_board_service.py tests/modules/runs/application/services/test_board_run_service.py`
Expected: all pass (the new table: 4 passed).

- [ ] **Step 7: Lint and architecture**

Run: `uv run ruff check && uv run xarch check --strict`
Expected: both clean.

- [ ] **Step 8: Commit**

```bash
git add unlit/modules/runs/application/ports/milestone_statuses.py unlit/bootstrap/board_runstore_milestone_statuses.py \
  unlit/modules/runs/application/services/board_milestone_service.py tests/modules/runs/application/services/test_live_board_service.py
git commit -m "feat(runs): a claim by the milestone's own run at dispatch is an adoption"
```

---

### Task 3: Set aside, comments and the set-aside end rule

**Files:**
- Modify: `unlit/modules/runs/application/services/live_board_service.py` (whole file, below)
- Test: `tests/modules/runs/application/services/test_live_board_service.py`

**Interfaces:**
- Consumes: `board_change_comment` (Task 1); `RunsBoard.comment_add(card_id, body, *, author, repo_dir) -> str`
  (`ports/runs_board.py:29`); `BoardError` (`unlit/modules/runs/domain/errors.py:48`); `BoardReread.set_aside:
  dict[str, str]` (`domain/preflight.py:113`).
- Produces: `LiveBoardService(preflight, milestones, board: RunsBoard, pause)`; module helpers `_change(change,
  milestone_id, detail) -> dict[str, str]`, `_fresh(found, seen) -> list[dict[str, str]]`, `_blocked(card_id, key,
  value) -> dict[str, Any]` (Task 4 reuses all three); test helpers `LOCKED`, `OTHER_RUN`, `a_misshapen_milestone`,
  `shape_refused`, `set_status`, `held`, `comments`, `blocked_for`, `Refused`; `live(..., board=None)`.

- [ ] **Step 1: Write the failing tests**

In `tests/modules/runs/application/services/test_live_board_service.py`:

a) Imports. Add (sorted):

```python
from unlit.modules.runs.application.logic.board_change_comment import board_change_comment
from unlit.modules.runs.application.ports.runs_board import RunsBoard
from unlit.modules.runs.domain.errors import BoardError, ClaimedError
```

(the last replaces Task 2's `from unlit.modules.runs.domain.errors import ClaimedError`).

b) Below `GIVEN` (line 29-30), add:

```python
LOCKED = "board locked"
"""The message of a `BoardError` a test's board raises."""

OTHER_RUN = "20260101T000000Z-0000beef"
"""A run with no row in the store, holding a claim no milestone of the board owns."""
```

c) Below `edged` (line 67-72), add:

```python
def set_status(w: Wired, card_id: str, status: str) -> None:
    """Set the status of the card `card_id` of `w`'s board through the program's own `update`; a non-zero exit fails
    the test with the command's output."""
    with contextlib.chdir(w.repository):
        result = CliRunner().invoke(w.app.cli, ["update", card_id, "--status", status], obj=w.app)
    assert result.exit_code == 0, result.output


def a_misshapen_milestone(n: int) -> list[CardSeed]:
    """`a_milestone(n)` with `Story <n> deep card` under its one subtask, a shape a re-read sets aside."""
    return [*a_milestone(n), CardSeed(f"Story {n} deep card", parent=f"Story {n} subtask 1")]


def shape_refused(ids: Mapping[str, str], n: int) -> str:
    """The `set_aside` text of `Milestone <n>` of `a_misshapen_milestone(n)`, each card's id read from `ids`."""
    return (
        f'CardShapeError: card shape: milestone "Milestone {n}" ({ids[f"Milestone {n}"]}) has 1 problem(s) — '
        f'card "Story {n} deep card" ({ids[f"Story {n} deep card"]}) sits under subtask "Story {n} subtask 1" '
        f'({ids[f"Story {n} subtask 1"]}) — a run drives the subtasks of a story, in the one order their blocked_by '
        "edges give; fix the board and run again"
    )


def held(w: Wired, run_id: str, *claims: str) -> None:
    """`run_id`, with no run row, holds `claims` under a live lease of this process, handed off."""
    records = w.app.ports.runs.records
    with records.hold(run_id, claims) as token:
        records.hand_off(token)


def comments(w: Wired, card_id: str) -> list[tuple[str, str]]:
    """Each comment on the card `card_id` of `w`'s board as `(body, author)`, oldest first."""
    board = w.app.ports.runs.board
    return [(comment.body, comment.author) for comment in board.comment_list(card_id, repo_dir=w.repository)]


def blocked_for(card_id: str, reason: str) -> dict[str, Any]:
    """The entry of a milestone not started when the loop ended, for `reason`."""
    return {"milestone_id": card_id, "status": "blocked", "reason": reason}


class Refused:
    """A board whose `comment_add` notes the card id in `asked` and raises `BoardError(LOCKED)`."""

    def __init__(self) -> None:
        self.asked: list[str] = []

    def comment_add(self, card_id: str, body: str, *, author: str = "unlit", repo_dir: Path | None = None) -> str:
        self.asked.append(card_id)
        raise BoardError(LOCKED)
```

d) Replace the whole `live` function (lines 165-174) with:

```python
def live(
    w: Wired, runs: Runs, pause: Pause, preflights: BoardPreflightService | None = None,
    statuses: MilestoneStatuses | None = None, board: RunsBoard | None = None,
) -> LiveBoardService:
    """A `LiveBoardService` over `preflights` (`w.board_preflights()` when `None`), commenting through `board` (`w`'s
    real board when `None`), and a `BoardMilestoneService` running each milestone through `runs` and reading through
    `statuses` (`w`'s real ones when `None`), both pausing with `pause`."""
    reads = preflights if preflights is not None else w.board_preflights()
    milestones = BoardMilestoneService(runs, statuses if statuses is not None else w.app.ports.runs.statuses, pause)
    return LiveBoardService(reads, milestones, board if board is not None else w.app.ports.runs.board, pause)
```

e) **CARRY change.** Replace the assertion of `test_a_blocker_set_aside_by_the_reread_holds_its_dependent` (lines
268-272) with:

```python
    m2, m3 = joined["Milestone 2"], joined["Milestone 3"]
    assert (runs.log, answer["order"], answer["entries"]) == (
        [("run", m1), ("end", m1)], [m1, m3, m2],
        {
            m1: done(m1), m3: {"milestone_id": m3, "status": "blocked", "blocked_by": [m2]},
            m2: blocked_for(m2, shape_refused(joined, 2)),
        },
    )
```

This test pins A6's end rule, in which a set-aside milestone had no entry; spec 3.5 changes that contract. Nothing is
loosened: m3's entry is unchanged and m2 gains a pinned entry.

f) At the end of the file, add:

```python
def test_a_misshapen_new_milestone_is_set_aside_and_the_rest_runs():
    w = a_board((1, ()))
    m1 = milestone(w, 1)
    runs = Runs(gated=[m1])
    joined: dict[str, str] = {}
    pause = acting(runs, lambda: joined.update(added(w, [*a_misshapen_milestone(2), *a_milestone(3)])))

    answer = ran(live(w, runs, pause), preflight(w))

    m2, m3 = joined["Milestone 2"], joined["Milestone 3"]
    assert (runs.log, answer["order"], answer["entries"][m2]) == (
        [("run", m1), ("run", m3), ("end", m3), ("end", m1)], [m1, m3, m2], blocked_for(m2, shape_refused(joined, 2)),
    )


def test_a_set_aside_is_recorded_once_and_commented_on_its_card():
    w = a_board((1, ()))
    m1 = milestone(w, 1)
    runs = Runs(gated=[m1])
    joined: dict[str, str] = {}
    pause = acting(runs, lambda: joined.update(added(w, a_misshapen_milestone(2))), nothing, nothing)

    answer = ran(live(w, runs, pause), preflight(w))

    m2 = joined["Milestone 2"]
    change = {"change": "set_aside", "milestone_id": m2, "detail": shape_refused(joined, 2)}
    assert (answer["changes"], comments(w, m2)) == ([change], [(board_change_comment(change), "unlit")])


def test_a_milestone_repaired_meanwhile_joins_at_the_next_pick():
    w = a_board((1, ()))
    m1 = milestone(w, 1)
    runs = Runs(gated=[m1])
    joined: dict[str, str] = {}
    pause = acting(
        runs, lambda: joined.update(added(w, a_misshapen_milestone(2))),
        lambda: set_status(w, joined["Story 2 deep card"], "canceled"),
    )

    answer = ran(live(w, runs, pause), preflight(w))

    m2 = joined["Milestone 2"]
    changes = [
        {"change": "set_aside", "milestone_id": m2, "detail": shape_refused(joined, 2)},
        {"change": "joined", "milestone_id": m2, "detail": ""},
    ]
    assert (answer["changes"], comments(w, m2), answer["entries"][m2]) == (
        changes, [(board_change_comment(change), "unlit") for change in changes], done(m2),
    )


def test_a_foreign_claim_at_a_reread_sets_one_milestone_aside():
    w = a_board((1, ()))
    m1 = milestone(w, 1)
    runs = Runs(gated=[m1])
    joined: dict[str, str] = {}

    def claimed() -> None:
        joined.update(added(w, [*a_milestone(2), *a_milestone(3)]))
        held(w, OTHER_RUN, card_claim(joined["Story 2"]))

    answer = ran(live(w, runs, acting(runs, claimed, nothing)), preflight(w))

    m2, m3 = joined["Milestone 2"], joined["Milestone 3"]
    holder = ClaimHolder(key=card_claim(joined["Story 2"]), run_id=OTHER_RUN, pid=os.getpid(), host=HERE, heartbeat_at=NOW)
    reason = f"ClaimedError: {ClaimedError(holder, NOW)}"
    assert (runs.log, answer["order"], answer["entries"][m2], answer["changes"]) == (
        [("run", m1), ("run", m3), ("end", m3), ("end", m1)], [m1, m3, m2], blocked_for(m2, reason),
        [{"change": "joined", "milestone_id": m3, "detail": ""}, {"change": "set_aside", "milestone_id": m2, "detail": reason}],
    )


def test_a_comment_the_board_refuses_is_dropped_and_the_change_kept():
    w = a_board((1, ()))
    m1 = milestone(w, 1)
    runs = Runs(gated=[m1])
    joined: dict[str, str] = {}
    refused = Refused()
    pause = acting(runs, lambda: joined.update(added(w, [*a_misshapen_milestone(2), *a_milestone(3)])))

    answer = ran(live(w, runs, pause, board=refused), preflight(w))

    m2, m3 = joined["Milestone 2"], joined["Milestone 3"]
    assert (refused.asked, [change["change"] for change in answer["changes"]], answer["entries"][m3]) == (
        [m3, m2], ["joined", "set_aside"], done(m3),
    )


def test_a_set_aside_milestone_canceled_meanwhile_gets_no_entry():
    w = a_board((1, ()))
    m1 = milestone(w, 1)
    runs = Runs(gated=[m1])
    joined: dict[str, str] = {}
    pause = acting(
        runs, lambda: joined.update(added(w, a_misshapen_milestone(2))),
        lambda: set_status(w, joined["Milestone 2"], "canceled"),
    )

    answer = ran(live(w, runs, pause), preflight(w))

    assert (answer["order"], answer["entries"], [change["change"] for change in answer["changes"]]) == (
        [m1], {m1: done(m1)}, ["set_aside"],
    )
```

How the scripted pause drives these: `acting(runs, a, b, ...)` runs `a` at the first pause (m1 already running at its
gate), `b` at the second, and so on; every later pause opens m1's gate. Each pause ends a pick, so `a`'s board change is
seen at pick 1, `b`'s at pick 2. A canceled deep card is out of play, so the shape check passes again (repair); a
canceled milestone is not open, so it is in no later `set_aside`.

- [ ] **Step 2: Run the tests to verify they fail**

Run: `uv run pytest -q tests/modules/runs/application/services/test_live_board_service.py`
Expected: every test that calls `live()` fails with
`TypeError: LiveBoardService.__init__() takes 4 positional arguments but 5 were given`.

- [ ] **Step 3: Write the implementation**

Replace the whole of `unlit/modules/runs/application/services/live_board_service.py` with:

```python
import asyncio
import contextlib
from collections.abc import Callable, Collection, Iterable, Mapping
from pathlib import Path
from typing import Any

from unlit.modules.runs.application.logic.board_change_comment import board_change_comment
from unlit.modules.runs.application.logic.board_plan_diff import board_plan_diff
from unlit.modules.runs.application.ports.runs_board import RunsBoard
from unlit.modules.runs.application.services.board_milestone_service import (
    BLOCKER_POLL_SECONDS,
    BoardMilestoneService,
    Pause,
)
from unlit.modules.runs.application.services.board_preflight_service import BoardPreflightService
from unlit.modules.runs.domain.errors import BoardError
from unlit.modules.runs.domain.preflight import BoardPreflight
from unlit.modules.runs.domain.published import CardNode

Entries = dict[str, dict[str, Any]]
"""Each milestone's entry, keyed by milestone id."""


class LiveBoardService:
    """A board run as a loop that reads the board again at every pick: a milestone added meanwhile joins, one that left
    the board before it started is never run, and a started one runs to its end whatever the board says. The board is
    read only through `preflight.reread`, on a worker thread, and `milestones.landed`, and written only by the comments
    `board.comment_add` adds; each milestone runs through `milestones.dispatch`; every wait is `pause`. Construction
    does nothing."""

    def __init__(
        self, preflight: BoardPreflightService, milestones: BoardMilestoneService, board: RunsBoard, pause: Pause,
    ) -> None:
        self._preflight = preflight
        self._milestones = milestones
        self._board = board
        self._pause = pause

    async def run(
        self, pre: BoardPreflight, given: dict[str, Any], *, branch_prefix_of: Callable[[CardNode], str],
    ) -> dict[str, Any]:
        """Run the board `pre` plans, reading it again at every pick, and answer `{"entries", "order", "changes",
        "plan"}`.

        A pick re-reads the board with `preflight.reread` on a worker thread, given the current plan (`pre` at first),
        `branch_prefix_of` and the ids started so far. It appends to `changes` `board_plan_diff` of the current and the
        new plan, then, in `set_aside` order, `{"change": "set_aside", "milestone_id", "detail": <its set_aside text>}`
        for each milestone the re-read set aside whose id and text were not appended before in this call, and takes the
        new plan and `set_aside`. For each change the pick appended whose `board_change_comment` is not `None`, in
        order, it writes that comment on the change's milestone card with `board.comment_add`, author `unlit`, on a
        worker thread, before it starts anything; a `BoardError` it raises is dropped and not retried. Then it starts,
        in plan order, each milestone of the plan that is not started, not a key of `plan.adopted`, and has no unmet
        blocker. Its blockers are the distinct ids of its `blocked_by` in the new plan, an id given twice counting once.
        A blocker with a `done` entry is met. One that has no entry is unmet when it was started (it still runs), is a
        milestone of the plan, or is set aside by the re-read, and met otherwise. One whose entry is not `done` is unmet
        when it is a milestone of the plan, and otherwise unless `milestones.landed(blocker, plan.root)` answers true;
        `landed` is awaited at most once per distinct such blocker per pick, only for blockers of milestones not
        started, and a read that fails answers false. A milestone's id is noted as started before its dispatch, so each
        one is dispatched at most once per call, with the plan of its pick, its base and prefix included, `given` and
        the one semaphore of `pre.max_concurrent` made for the call. The first pick is at launch.
        While a milestone runs, the next pick comes when a run ends or `pause(BLOCKER_POLL_SECONDS)` ends, whichever
        comes first: every run that ended gives its entry and a pause still pending is cancelled and awaited before it.
        The loop ends at the first pick after which nothing runs. A started milestone the board drops is not
        interrupted.

        `entries` maps each started milestone to its dispatch entry, each milestone of the last plan not started to
        `{"milestone_id", "status": "blocked", "blocked_by"}`, its unmet blockers as the last pick judged them, `landed`
        not being asked again, in `blocked_by` order, each once, and each milestone of the last `set_aside` not started
        to `{"milestone_id", "status": "blocked", "reason": <its set_aside text>}`. `order` is the started ids in start
        order, then the plan's blocked ids in plan order, then those set-aside ids in `set_aside` order. `changes` holds
        every pick's changes in pick order and `plan` is the last plan.

        An exception that escapes a pick or a run (a `BaseException` that is not an `Exception` from a milestone run, a
        re-read or a comment, the call itself being cancelled, a refusal `reread` raises, or an `Exception` other than
        `BoardError` from `comment_add`) cancels every running milestone and the pending pause, awaits their end and
        propagates unchanged; nothing is answered.
        """
        slots = asyncio.Semaphore(pre.max_concurrent)
        plan = pre
        set_aside: Mapping[str, str] = {}
        started: list[str] = []
        entries: Entries = {}
        changes: list[dict[str, str]] = []
        seen: set[tuple[str, str, str]] = set()
        running: dict[asyncio.Task[dict[str, Any]], str] = {}
        unmet: dict[str, list[str]] = {}
        try:
            while True:
                reread = await asyncio.to_thread(
                    self._preflight.reread, plan, branch_prefix_of=branch_prefix_of, started=tuple(started),
                )
                aside = [_change("set_aside", card_id, reason) for card_id, reason in reread.set_aside.items()]
                picked = [*board_plan_diff(plan, reread.plan, started), *_fresh(aside, seen)]
                changes.extend(picked)
                plan, set_aside = reread.plan, reread.set_aside
                await self._comment(picked, plan.root)
                held = _held(plan, set_aside, started, entries)
                held |= await self._unlanded(plan, held, started, entries)
                unmet = {card.id: _waits_on(card, held, entries) for card in plan.milestones if card.id not in started}
                for card in plan.milestones:
                    if card.id in started or card.id in plan.adopted or unmet[card.id]:
                        continue
                    started.append(card.id)
                    running[asyncio.create_task(self._milestones.dispatch(plan, card, given, slots))] = card.id
                if not running:
                    break
                await self._wake(running)
                for task in [task for task in running if task.done()]:
                    entries[running[task]] = task.result()
                    del running[task]
        except BaseException:
            for task in running:
                task.cancel()
            await asyncio.gather(*running, return_exceptions=True)
            raise
        blocked = [card.id for card in plan.milestones if card.id not in started]
        aside_ids = [card_id for card_id in set_aside if card_id not in started]
        for card_id in blocked:
            entries[card_id] = _blocked(card_id, "blocked_by", unmet[card_id])
        for card_id in aside_ids:
            entries[card_id] = _blocked(card_id, "reason", set_aside[card_id])
        return {"entries": entries, "order": [*started, *blocked, *aside_ids], "changes": changes, "plan": plan}

    async def _comment(self, changes: Iterable[Mapping[str, str]], root: Path) -> None:
        for change in changes:
            body = board_change_comment(change)
            if body is None:
                continue
            with contextlib.suppress(BoardError):
                await asyncio.to_thread(self._board.comment_add, change["milestone_id"], body, author="unlit", repo_dir=root)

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

    async def _wake(self, running: Collection[asyncio.Task[dict[str, Any]]]) -> None:
        pause = asyncio.ensure_future(self._pause(BLOCKER_POLL_SECONDS))
        try:
            await asyncio.wait({*running, pause}, return_when=asyncio.FIRST_COMPLETED)
        finally:
            pause.cancel()
            await asyncio.gather(pause, return_exceptions=True)


def _held(plan: BoardPreflight, set_aside: Mapping[str, str], started: Collection[str], entries: Entries) -> set[str]:
    return {card.id for card in plan.milestones} | set(set_aside) | {card_id for card_id in started if card_id not in entries}


def _waits_on(card: CardNode, held: Collection[str], entries: Entries) -> list[str]:
    return [
        blocker
        for blocker in dict.fromkeys(card.blocked_by)
        if blocker in held and entries.get(blocker, {}).get("status") != "done"
    ]


def _change(change: str, milestone_id: str, detail: str) -> dict[str, str]:
    return {"change": change, "milestone_id": milestone_id, "detail": detail}


def _fresh(found: Iterable[dict[str, str]], seen: set[tuple[str, str, str]]) -> list[dict[str, str]]:
    fresh: list[dict[str, str]] = []
    for change in found:
        key = (change["change"], change["milestone_id"], change["detail"])
        if key not in seen:
            seen.add(key)
            fresh.append(change)
    return fresh


def _blocked(card_id: str, key: str, value: object) -> dict[str, Any]:
    return {"milestone_id": card_id, "status": "blocked", key: value}
```

Notes for the implementer:
- `_fresh` adds to `seen`, so a `(set_aside, id, text)` seen at any earlier pick, even before a repair and a `joined`,
  adds nothing again.
- `contextlib.suppress(BoardError)` drops only `BoardError`; any other `Exception` from `comment_add` reaches the
  `except BaseException` block, which cancels the running milestones and re-raises (spec 3.3, last paragraph).
- A set-aside id is never a started id (the re-read sets aside only fresh milestones), but the end rule filters on
  `started` anyway, as spec 3.5 asks.

- [ ] **Step 4: Run the tests to verify they pass**

Run: `uv run pytest -q tests/modules/runs/application/services/test_live_board_service.py`
Expected: all pass.

- [ ] **Step 5: Run the card's other test files**

Run: `uv run pytest -q tests/modules/runs/application/logic/test_board_change_comment.py tests/modules/runs/application/services/test_board_run_service.py`
Expected: all pass (no production code constructs `LiveBoardService` yet; check with
`grep -rn "LiveBoardService(" unlit tests` that the only call site is `live()` in the test file).

- [ ] **Step 6: Lint and architecture**

Run: `uv run ruff check && uv run xarch check --strict`
Expected: both clean.

- [ ] **Step 7: Commit**

```bash
git add unlit/modules/runs/application/services/live_board_service.py tests/modules/runs/application/services/test_live_board_service.py
git commit -m "feat(runs): LiveBoardService records, comments and reports a milestone the re-read sets aside"
```

---

### Task 4: A re-read that raises freezes the board

**Files:**
- Modify: `unlit/modules/runs/application/services/live_board_service.py` (`run`)
- Test: `tests/modules/runs/application/services/test_live_board_service.py`

**Interfaces:**
- Consumes: `_change`, `_fresh`, `_blocked` (Task 3); `Noting` (test file, existing); `LOCKED`, `blocked_for`
  (Task 3).
- Produces: `FROZEN`, `Refusing(w, log, refusals: Mapping[int, str] | None = None)`, `frozen(card_id) -> dict`.

- [ ] **Step 1: Write the failing tests**

In `tests/modules/runs/application/services/test_live_board_service.py`:

a) Below `class Noting` (ends line 206 before Task 3's additions; place it right after `Noting`), add:

```python
FROZEN = "board unreadable"
"""The message of the `BoardError` a `Refusing` re-read raises when no refusals are given."""


class Refusing(Noting):
    """`Noting`, whose `reread` at a pick (counted from 0) that is a key of `refusals` (every pick when `None`) notes
    its thread and `("reread", "")`, then raises `BoardError` with that key's message (`FROZEN` when `None`) instead of
    reading."""

    def __init__(self, w: Wired, log: Log, refusals: Mapping[int, str] | None = None) -> None:
        super().__init__(w, log)
        self._refusals = refusals

    def reread(
        self, pre: BoardPreflight, *, branch_prefix_of: Callable[[CardNode], str], started: Collection[str],
    ) -> BoardReread:
        pick = len(self.threads)
        if self._refusals is None or pick in self._refusals:
            self.threads.append(threading.get_ident())
            self.log.append(("reread", ""))
            raise BoardError(FROZEN if self._refusals is None else self._refusals[pick])
        return super().reread(pre, branch_prefix_of=branch_prefix_of, started=started)


def frozen(card_id: str) -> dict[str, Any]:
    """The entry of a milestone not started when the loop ended on a board whose re-read raised `BoardError(FROZEN)`."""
    return blocked_for(card_id, f"BoardError: {FROZEN}")
```

b) At the end of the file, add:

```python
def test_an_unreadable_board_keeps_the_last_good_plan_and_is_recorded_once():
    w = a_board((1, ()), (2, ()), (3, (1,)))
    m1, m2, m3 = (milestone(w, n) for n in (1, 2, 3))
    runs = Runs(gated=[m2])
    refusing = Refusing(w, runs.log, {1: FROZEN, 2: FROZEN, 3: LOCKED})

    answer = ran(live(w, runs, acting(runs, nothing, nothing, nothing, nothing), refusing), preflight(w))

    rereads = [at for at, entry in enumerate(runs.log) if entry == ("reread", "")]
    assert (answer["changes"], answer["entries"], rereads[4] < runs.log.index(("run", m3))) == (
        [
            {"change": "frozen", "milestone_id": "", "detail": f"BoardError: {FROZEN}"},
            {"change": "frozen", "milestone_id": "", "detail": f"BoardError: {LOCKED}"},
        ],
        {m1: done(m1), m2: done(m2), m3: done(m3)}, True,
    )


def test_a_frozen_board_with_nothing_running_ends_blocked_with_the_reason():
    w = a_board((1, ()), (2, (1,)))
    m1, m2 = milestone(w, 1), milestone(w, 2)
    runs = Runs()

    answer = ran(live(w, runs, endless, Refusing(w, runs.log)), preflight(w))

    assert (runs.log, answer["entries"], answer["order"], answer["changes"]) == (
        [("reread", "")], {m1: frozen(m1), m2: frozen(m2)}, [m1, m2],
        [{"change": "frozen", "milestone_id": "", "detail": f"BoardError: {FROZEN}"}],
    )
```

How the first test runs: pick 0 answers and starts m1 and m2 (m3 waits on m1); m1's run ends at once, m2 waits at its
gate. Picks 1 and 2 raise `FROZEN`, pick 3 raises `LOCKED`: m3's blocker is `done` but nothing starts on a frozen pick,
and m2 keeps running. Pick 4 answers and starts m3. The four `nothing` actions keep m2's gate shut until the pause after
pick 4, so the loop never meets a frozen pick with nothing running. `FROZEN` is recorded once though two picks raised it.

- [ ] **Step 2: Run the tests to verify they fail**

Run: `uv run pytest -q tests/modules/runs/application/services/test_live_board_service.py -k "unreadable_board or frozen_board"`
Expected: 2 failed, each with `unlit.modules.runs.domain.errors.BoardError: board unreadable` propagating out of `run`.

- [ ] **Step 3: Write the implementation**

In `unlit/modules/runs/application/services/live_board_service.py`, method `run`:

a) Replace the docstring's second paragraph's opening, from `A pick re-reads the board` up to and including
`a \`BoardError\` it raises is dropped and not retried.`, with:

```text
        A pick re-reads the board with `preflight.reread` on a worker thread, given the current plan (`pre` at first),
        `branch_prefix_of` and the ids started so far. When the re-read answers, the pick appends to `changes`
        `board_plan_diff` of the current and the new plan, then, in `set_aside` order, `{"change": "set_aside",
        "milestone_id", "detail": <its set_aside text>}` for each milestone the re-read set aside whose id and text were
        not appended before in this call, and takes the new plan and `set_aside`. For each change the pick appended whose
        `board_change_comment` is not `None`, in order, it writes that comment on the change's milestone card with
        `board.comment_add`, author `unlit`, on a worker thread, before it starts anything; a `BoardError` it raises is
        dropped and not retried.
```

and insert this paragraph right after the paragraph that ends `A started milestone the board drops is not
interrupted.`:

```text
        When the re-read raises an `Exception`, the board is frozen for that pick: `{"change": "frozen", "milestone_id":
        "", "detail": "<type name>: <message>"}` is appended when that detail was not appended before in this call, the
        plan and `set_aside` stay those of the last re-read that answered (`pre` and none before the first), and nothing
        is diffed, asked, commented or started; running milestones go on. A pick that answers ends the frozen state.
```

b) Replace the `entries` paragraph with:

```text
        `entries` maps each started milestone to its dispatch entry. When the last pick's re-read answered, each
        milestone of the last plan not started maps to `{"milestone_id", "status": "blocked", "blocked_by"}`, its unmet
        blockers as the last pick judged them, `landed` not being asked again, in `blocked_by` order, each once, and
        each milestone of the last `set_aside` not started to `{"milestone_id", "status": "blocked", "reason": <its
        set_aside text>}`; when it raised, each of them maps to `{"milestone_id", "status": "blocked", "reason": <that
        pick's frozen detail>}`. `order` is the started ids in start order, then the plan's blocked ids in plan order,
        then those set-aside ids in `set_aside` order. `changes` holds every pick's changes in pick order and `plan` is
        the last plan that answered.
```

c) Replace the last docstring paragraph with:

```text
        An exception that escapes a pick or a run (a `BaseException` that is not an `Exception` from a milestone run, a
        re-read or a comment, the call itself being cancelled, or an `Exception` other than `BoardError` from
        `comment_add`) cancels every running milestone and the pending pause, awaits their end and propagates unchanged;
        nothing is answered.
```

d) In the body, after `set_aside: Mapping[str, str] = {}`, add `frozen: str | None = None`, and replace the block from
`reread = await asyncio.to_thread(` through the `for card in plan.milestones:` loop (the lines before
`if not running:`) with:

```python
                try:
                    reread = await asyncio.to_thread(
                        self._preflight.reread, plan, branch_prefix_of=branch_prefix_of, started=tuple(started),
                    )
                except Exception as error:
                    frozen = f"{type(error).__name__}: {error}"
                    changes.extend(_fresh([_change("frozen", "", frozen)], seen))
                else:
                    frozen = None
                    aside = [_change("set_aside", card_id, reason) for card_id, reason in reread.set_aside.items()]
                    picked = [*board_plan_diff(plan, reread.plan, started), *_fresh(aside, seen)]
                    changes.extend(picked)
                    plan, set_aside = reread.plan, reread.set_aside
                    await self._comment(picked, plan.root)
                    held = _held(plan, set_aside, started, entries)
                    held |= await self._unlanded(plan, held, started, entries)
                    unmet = {card.id: _waits_on(card, held, entries) for card in plan.milestones if card.id not in started}
                    for card in plan.milestones:
                        if card.id in started or card.id in plan.adopted or unmet[card.id]:
                            continue
                        started.append(card.id)
                        running[asyncio.create_task(self._milestones.dispatch(plan, card, given, slots))] = card.id
```

e) Replace the two end-rule loops (after `aside_ids = ...`) with:

```python
        for card_id in blocked:
            entries[card_id] = _blocked(card_id, "blocked_by", unmet[card_id]) if frozen is None else _blocked(card_id, "reason", frozen)
        for card_id in aside_ids:
            entries[card_id] = _blocked(card_id, "reason", set_aside[card_id] if frozen is None else frozen)
```

`except Exception` does not catch `asyncio.CancelledError`, `KeyboardInterrupt` or the tests' `Killed` (all
`BaseException` only), so A5's `test_a_base_exception_ends_the_loop_and_propagates` keeps passing unchanged.

- [ ] **Step 4: Run the tests to verify they pass**

Run: `uv run pytest -q tests/modules/runs/application/services/test_live_board_service.py`
Expected: all pass.

- [ ] **Step 5: Lint and architecture**

Run: `uv run ruff check && uv run xarch check --strict`
Expected: both clean.

- [ ] **Step 6: Commit**

```bash
git add unlit/modules/runs/application/services/live_board_service.py tests/modules/runs/application/services/test_live_board_service.py
git commit -m "feat(runs): LiveBoardService freezes on a re-read that raises and records it once"
```

---

### Task 5: Adoption at a re-read

**Files:**
- Modify: `unlit/modules/runs/application/services/live_board_service.py` (`run`: the start loop and the docstring)
- Test: `tests/modules/runs/application/services/test_live_board_service.py`

**Interfaces:**
- Consumes: `BoardMilestoneService.adopted(milestone_id, run_id, root)` (existing); `a_run`, `written`, `adopted_done`
  (Task 2); `set_status` (Task 3); `RunRecords.hold`, `hand_off`, `adopt` (`unlit/modules/runs/application/ports/run_records.py:22,34,40`).
- Produces: `OwnRun(w, title, seeds=(), status="done", card="done", log=None)` with `went_live()`, `ended()`,
  `waits(seconds)`, `card_id`, `run_id`, `ids`, `seen`; `live(..., waits=None)`.

- [ ] **Step 1: Write the failing tests**

In `tests/modules/runs/application/services/test_live_board_service.py`:

a) Replace the whole `live` function with:

```python
def live(
    w: Wired, runs: Runs, pause: Pause, preflights: BoardPreflightService | None = None,
    statuses: MilestoneStatuses | None = None, board: RunsBoard | None = None, waits: Pause | None = None,
) -> LiveBoardService:
    """A `LiveBoardService` over `preflights` (`w.board_preflights()` when `None`), commenting through `board` (`w`'s
    real board when `None`) and pausing with `pause`, and a `BoardMilestoneService` running each milestone through
    `runs`, reading through `statuses` (`w`'s real ones when `None`) and pausing with `waits` (`pause` when `None`)."""
    reads = preflights if preflights is not None else w.board_preflights()
    milestones = BoardMilestoneService(
        runs, statuses if statuses is not None else w.app.ports.runs.statuses, waits if waits is not None else pause,
    )
    return LiveBoardService(reads, milestones, board if board is not None else w.app.ports.runs.board, pause)
```

b) Below `adopted_done` (Task 2), add:

```python
class OwnRun:
    """The own milestone run of the card `title` of `w`'s board, live in another process.

    `went_live` adds `seeds` to the board, noting each title's id in `ids`, and has that run hold `card:<its id>` under
    a live lease of this process, handed off, its row recorded `started`. `ended` notes `log` as it is in `seen`, sets
    the card's status to `card` when one is given, records the run as `status` under that very lease and releases it,
    then ends every `waits` pause."""

    def __init__(
        self, w: Wired, title: str, seeds: Sequence[CardSeed] = (), status: str = "done", card: str | None = "done",
        log: Log | None = None,
    ) -> None:
        self._w, self._title, self._seeds, self._status, self._card = w, title, seeds, status, card
        self._log = log if log is not None else []
        self._token = ""
        self._over = asyncio.Event()
        self.ids: dict[str, str] = dict(w.ids)
        self.seen: Log = []

    @property
    def card_id(self) -> str:
        return self.ids[self._title]

    @property
    def run_id(self) -> str:
        return mint_run_id(self.card_id, NOW)

    def went_live(self) -> None:
        self.ids.update(added(self._w, self._seeds))
        records = self._w.app.ports.runs.records
        with records.hold(self.run_id, [card_claim(self.card_id)]) as token:
            records.record_run(a_run(self.run_id, self.card_id, "started"))
            records.hand_off(token)
        self._token = token

    def ended(self) -> None:
        self.seen = list(self._log)
        if self._card is not None:
            set_status(self._w, self.card_id, self._card)
        records = self._w.app.ports.runs.records
        with records.adopt(self.run_id, self._token):
            records.record_run(a_run(self.run_id, self.card_id, self._status))
        self._over.set()

    async def waits(self, _seconds: float) -> None:
        await self._over.wait()
```

Why `adopt` and not release-then-record: the adopted wait reads `run_is_live` on a worker thread at any time. Recording
the final status inside `adopt` and releasing the lease on its exit means the run is never seen not live while its
row still reads `started` (which would wrongly answer `escalated`).

c) At the end of the file, add:

```python
def test_a_milestone_whose_own_run_went_live_meanwhile_is_adopted_not_started():
    w = a_board((1, ()))
    m1 = milestone(w, 1)
    runs = Runs(gated=[m1])
    own = OwnRun(w, "Milestone 2", a_milestone(2), log=runs.log)

    answer = ran(live(w, runs, acting(runs, own.went_live, own.ended), waits=own.waits), preflight(w))

    m2 = own.card_id
    assert (("run", m2) in runs.log, answer["order"], answer["entries"]) == (
        False, [m1, m2], {m1: done(m1), m2: adopted_done(m2)},
    )


@pytest.mark.parametrize("status, card, expected", [
    pytest.param("done", "done", lambda m2, m3: done(m3), id="adopted_run_ends_done"),
    pytest.param("escalated", None, lambda m2, m3: blocked(m3, m2), id="adopted_run_ends_escalated"),
])
def test_a_dependent_of_an_adopted_milestone_still_waits_for_its_run(status, card, expected):
    w = a_board((1, ()))
    runs = Runs(gated=[milestone(w, 1)])
    own = OwnRun(w, "Milestone 2", [*a_milestone(2), *a_milestone(3, (2,))], status=status, card=card, log=runs.log)

    answer = ran(live(w, runs, acting(runs, own.went_live, own.ended), waits=own.waits), preflight(w))

    m2, m3 = own.card_id, own.ids["Milestone 3"]
    assert (("run", m3) in own.seen, ("run", m2) in runs.log, answer["entries"][m3]) == (False, False, expected(m2, m3))


def test_a_milestone_adopted_at_launch_is_waited_for_not_started():
    w = a_board((1, ()), (2, (1,)))
    m1, m2 = milestone(w, 1), milestone(w, 2)
    runs = Runs()
    own = OwnRun(w, "Milestone 1")
    own.went_live()
    pre = preflight(w)

    answer = ran(live(w, runs, acting(runs, own.ended), waits=own.waits), pre)

    assert (pre.adopted, runs.log, answer["entries"]) == (
        {m1: own.run_id}, [("run", m2), ("end", m2)], {m1: adopted_done(m1), m2: done(m2)},
    )
```

How they run: at the first pause `went_live` adds Milestone 2 and its own run takes a live lease on `card:<m2>`; pick 1's
re-read adopts m2 (`plan.adopted`), so the loop notes m2 as started and runs `milestones.adopted`, whose polls pause on
`own.waits`. At the second pause `ended` records the run's final status, releases the lease and lets `waits` end; the
adopted wait then reads the run not live and answers m2's entry. A dependent m3 is held while m2 has no entry, starts
when the entry is `done`, and stays `blocked` by m2 when it is `escalated` (m2's card still open, so still in the plan).
In the launch test the lease is taken before `preflight`, so `pre.adopted` already names m1; no gate is needed.

- [ ] **Step 2: Run the tests to verify they fail**

Run: `uv run pytest -q tests/modules/runs/application/services/test_live_board_service.py -k adopted`
Expected: `test_a_milestone_whose_own_run_went_live_meanwhile_is_adopted_not_started`, row `adopted_run_ends_done` and
`test_a_milestone_adopted_at_launch_is_waited_for_not_started` fail with `AssertionError` (the adopted milestone ends
`{"status": "blocked", "blocked_by": []}` and is never waited for); row `adopted_run_ends_escalated` already passes (it
pins that m3 stays blocked). The dispatch table of Task 2 is not selected (its name holds `adoption`, not
`adopted`).

- [ ] **Step 3: Write the implementation**

In `unlit/modules/runs/application/services/live_board_service.py`, method `run`:

a) In the body, replace the start loop inside the `else:` branch:

```python
                    for card in plan.milestones:
                        if card.id in started or card.id in plan.adopted or unmet[card.id]:
                            continue
                        started.append(card.id)
                        running[asyncio.create_task(self._milestones.dispatch(plan, card, given, slots))] = card.id
```

with:

```python
                    for card in plan.milestones:
                        if card.id in started:
                            continue
                        if card.id in plan.adopted:
                            work = self._milestones.adopted(card.id, plan.adopted[card.id], plan.root)
                        elif not unmet[card.id]:
                            work = self._milestones.dispatch(plan, card, given, slots)
                        else:
                            continue
                        started.append(card.id)
                        running[asyncio.create_task(work)] = card.id
```

b) In the docstring, replace the sentence
`Then it starts, in plan order, each milestone of the plan that is not started, not a key of \`plan.adopted\`, and has
no unmet blocker.` with:

```text
        Then it starts, in plan order, each milestone of the plan that is not started: one that is a key of
        `plan.adopted` waits for that run with `milestones.adopted(id, plan.adopted[id], plan.root)`, its blockers not
        consulted, and is never dispatched; any other is dispatched when it has no unmet blocker.
```

replace `A milestone's id is noted as started before its dispatch, so each one is dispatched at most once per call,`
with `A milestone's id is noted as started before its dispatch or its adopted wait, so each one is started at most once
per call, a dispatched one`, and replace `\`entries\` maps each started milestone to its dispatch entry.` with
`\`entries\` maps each started milestone to its dispatch entry or its adopted wait's entry.` Re-wrap the paragraph so
every line stays under 120 characters.

Also change the class docstring's `each milestone runs through \`milestones.dispatch\`` to `each milestone runs through
\`milestones.dispatch\`, or is waited for through \`milestones.adopted\` when another process already runs it`.

- [ ] **Step 4: Run the tests to verify they pass**

Run: `uv run pytest -q tests/modules/runs/application/services/test_live_board_service.py tests/modules/runs/application/logic/test_board_change_comment.py tests/modules/runs/application/services/test_board_run_service.py`
Expected: all pass.

- [ ] **Step 5: Lint and architecture**

Run: `uv run ruff check && uv run xarch check --strict`
Expected: both clean.

- [ ] **Step 6: Commit**

```bash
git add unlit/modules/runs/application/services/live_board_service.py tests/modules/runs/application/services/test_live_board_service.py
git commit -m "feat(runs): LiveBoardService waits for a milestone the re-read adopts"
```

---

## Final check (after Task 5)

- [ ] Run the card's three test files (the command of spec section 5) and confirm all pass:
  `uv run pytest -q tests/modules/runs/application/services/test_live_board_service.py tests/modules/runs/application/logic/test_board_change_comment.py tests/modules/runs/application/services/test_board_run_service.py`
- [ ] `uv run ruff check` and `uv run xarch check --strict`: clean.
- [ ] `git diff --stat main...HEAD -- unlit tests` (or against the branch's base): about 300 changed lines of code and
  tests. The Review Focus tests push it somewhat past 300; if the reviewer asks for a split, the spec's split point is
  the dispatch race (Task 2) as its own card.
- [ ] `grep -rn "#" unlit/modules/runs/application/logic/board_change_comment.py` finds nothing; no `#` comments added
  anywhere in `unlit/` or `tests/`.

## Self-Review (done by the planner)

1. **Spec coverage.** 3.1 construction: Task 3 (`board` after `milestones`, `live()` the only call site). 3.2
   set-aside change once per distinct text, after the diff: Task 3 (`_fresh`, `seen`); comments for
   `joined`/`base`/`set_aside` on a worker thread before any start, `BoardError` dropped: Task 3 (`_comment`); a pick
   that answers clears frozen: Task 4 (`frozen = None`); adoption: Task 5. 3.3 frozen: Task 4 (plan and `set_aside`
   kept, one change per text, nothing diffed/asked/commented/started, running go on, end with nothing running);
   `BaseException` unchanged: covered by the existing `test_a_base_exception_ends_the_loop_and_propagates`; a
   non-`BoardError` from `comment_add` escapes through `except BaseException` (Task 3 note). 3.4 dispatch race: Task 2
   (port, adapter, `dispatch`, `Reads`). 3.5 end rule: Task 3 (not frozen), Task 4 (frozen); `order` with set-aside
   ids last and a started id never listed twice: Task 3. 3.6 `board_change_comment`: Task 1. Section 5 tests: every
   named test is in Tasks 2-5, the CARRY change in Task 3 step 1e, the unit table in Task 1.
2. **Placeholder scan.** No TBD/TODO; every code step carries its code.
3. **Type consistency.** `runs_milestone(run_id, milestone_id, root) -> bool` the same in port, adapter, `Reads` and
   `_runs_milestone`; `LiveBoardService(preflight, milestones, board, pause)` matches `live()`; `_change`, `_fresh`,
   `_blocked` defined in Task 3 and reused in Task 4; `a_run`, `written`, `adopted_done` defined in Task 2 and used in
   Task 5; `blocked_for`, `LOCKED`, `set_status` defined in Task 3 and used in Tasks 4-5; `blocked` (existing, line 393)
   used in Task 5.
4. **Review Focus.** Five lines, each with its test in the owning task; one further risk (claim text drift) raised for
   the owner above.
<!-- task-pipeline: validated -->
