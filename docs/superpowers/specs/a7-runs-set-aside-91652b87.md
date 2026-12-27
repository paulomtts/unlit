# A7: runs: set aside, frozen, adoption and the dispatch race

Card `91652b87`, plan task A7 (Milestone 1, Story A, the board loop). Blocked by A6, which is merged on this branch.

**Parent design:** `docs/superpowers/specs/2026-12-26-live-board-design.md` on the local branch `docs/live-board-spec`
(read with `git show docs/live-board-spec:<path>`; it is not in the working tree). Cited below as **D§n:line**.
**Parent plan:** `docs/superpowers/plans/2026-12-26-live-board.md` on the same branch, task A7 (plan lines 141-161),
"Global constraints" (plan lines 19-37). Cited as **P:line**.

## 1. Goal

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

## 2. Where things stand (A6, read from the code)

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

## 3. Behaviour

### 3.1 Construction

`LiveBoardService(preflight, milestones, board, pause)`: a new parameter `board: RunsBoard` (the runs module's board
port), placed after `milestones`. Construction still does nothing. No production code constructs `LiveBoardService`
yet (A8 wires it, P:163-173), so the only call site that changes is the test helper `live()`.

### 3.2 A pick, when the re-read answers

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

### 3.3 A pick, when the re-read raises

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

### 3.4 Dispatch race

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

### 3.5 End rule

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

### 3.6 `board_change_comment`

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

## 4. Error paths, summarised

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

## 5. Tests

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

## 6. Constraints inherited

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

## 7. Out of scope

- Wiring the live engine into `BoardRunService.engine`, `app.py`, `wired.py`, the detached run and the payload's
  `changes`/`milestones` keys: **A8** (P:163-173). `wired.py` and `app.py` are not touched by this card.
- A run row or events for the board run (D§9 question 6: not now).
- Any change inside a started milestone (D§7:114; Phase 2, D§8).
- Changes to `BoardPreflightService.reread` or `preflight` (A2, A3 are done); the launch preflight still refuses a
  board with a foreign claim (D§3:55).
- `docs/project/engine-deviations.md` and other docs: **F1** (P:268).
- Retrying a failed comment, or making comments idempotent across board runs.
