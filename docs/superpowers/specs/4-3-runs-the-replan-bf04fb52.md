# 4.3 runs: the replan service plans a live run again: design

Card `bf04fb52` (milestone live-board-3, story S4, plan card 4.3, `Plan-Key: live-board-3/replan-service`).
Parent design: `docs/superpowers/specs/2026-12-28-live-board-3-design.md`, called **LB3** below, and the plan
`docs/superpowers/plans/2026-12-28-live-board-3.md`, called **PLAN**. Neither is in this checkout's tree: read them
with `git show docs/live-board-3-spec:<path>`. Where this spec and LB3 or PLAN differ, the card is right, and this
spec follows the card.

## 1. Goal

One service answers, for a milestone run that is being driven, whether its plan still stands or what the new plan
is. It holds no state of any run, so one instance serves every run of a board run at the same time. Nothing calls it
yet from the engine (card 4.9); this card adds the service, its wiring in the test program, and its tests.

- `unlit/modules/runs/application/services/replan_service.py` (new): `WatchFactory` and `ReplanService`.
- `tests/modules/runs/application/wired.py`: `Wired.replans()`.
- `tests/modules/runs/application/services/test_replan_service.py` (new).

## 2. Inherited constraints

- LB3 requirement rows (lines 209, 211, 229): `R-ADD` (a card added to a running milestone is run by the same run),
  `R-ORDER` (cards not yet started run in the order and on the stack the board gives at the replan), `R-KNOWN` (a
  replan of a run that started fresh judges in full only the stories an edit touched; the rest are warnings; a story
  `done` at the start reopens only when it gained an open card). This card makes the plan those rows need; it does not
  run it.
- LB3 D1 (lines 331-340): the run plans again inside itself, under the lease it holds; it is not stopped and resumed.
  So the replan reads the run while the run is live and its row `started`.
- LB3 D3 (lines 347-358): the replan calls `MilestonePreflightService.preflight(None, root=pre.root,
  resume_run_id=pre.run_id, ...)` on a worker thread; a board the replan refuses is a board `unlit resume` refuses,
  with the same text. No rule goes into the replan alone. "What the live run takes from the answer:
  `milestone_card`, `plan`, `levels`, `tips`, `keys`. Everything else stays the first preflight's: `resumed` (so a
  fresh run never reports itself resumed), `run_record`, `max_concurrent`." **The card adds `warnings`** to the taken
  fields: card 4.11 reads the new preflight's warnings from this answer.
- LB3 D14 (lines 432-475): `accepted` is the milestone's tree as the first, fresh preflight read it; `None` for a run
  resumed in this process. The rules it switches live in the preflight (card 3.2), not here.
- LB3 6.2, lines 563-576 and 584-586: `ReplanService` holds no state of any run; `watches` builds a
  `PlanWatchService` (a service may not build another service, so it is handed the class); `watch(pre)` is the watch
  over `pre.root`, `pre.milestone_card` and the ids of `missed_marks(pre.milestone_card, pre.plan)`; the reads use
  `asyncio.to_thread`; after a new plan, `watch.replanned(new.milestone_card, <its missed marks>, <its remaining
  subtasks>)`. The final signature there, `ReplanService(preflight, board, records, pause, watches, clock)` and
  `replan(pre, watch, stop, poster, *, accepted, prepare, waited, commands, allow_no_verification)`, is built up one
  argument at a time by the cards of S4 (PLAN lines 70-71); this card has only `(preflight, board, watches)` and
  `replan(pre, watch, *, accepted, commands, allow_no_verification)`, each argument where 6.2 places it.
- LB3 6.2, lines 527-541: the contract of `PlanWatchService` (`pick`, `asked`, `taken`, `replanned`, `settle`), which
  this card uses and does not change.
- PLAN "Card 4.3" (lines 505-537) and "Rules for every card" (lines 45-75); `CLAUDE.md`: no `#` comments in
  `unlit/` or `tests/`; docstrings state the contract only; at most about 300 changed lines; nothing stored changes
  shape (no new field, table, event kind, run status, command, option or exit code); nothing added to
  `tests/fakes/`; no test sleeps or asserts on the wall clock; no `@` before a name in a comment, commit message or
  test text; files written only through `tmp_path` / `tempfile`.
- Card rule: do not edit `milestone_preflight_service.py` (card 3.2's), `domain/models.py`, `runstore/domain/`,
  `recorded_work.py`, `built_tree.py`, `built_work.py`, `stack_links.py`, `left_out.py`, `left_out_service.py`,
  `integration_service.py`, `live_board_service.py`, `board_preflight_service.py`, `board_milestone_service.py`,
  `board_run_service.py`.
- `xarch` guards: `dead-code.untested` (every public name of the new file reached by a test: `WatchFactory`,
  `ReplanService`, `watch`, `replan`), `pass-through` (`watch` and `replan` must each do more than forward),
  `no-duplicates`, `private-imports`, "a service that builds another service".

## 3. Behavior

### 3.1 `WatchFactory`

`WatchFactory = Callable[[RunsBoard, Path, CardNode, Collection[str]], PlanWatchService]`, a module-level named
type with a docstring, in the style of `SuperviseFactory` / `PosterFactory` in `milestone_engine_service.py`
(lines 49-57). Its docstring states: it builds the watch of one run over the board given, at the repository root
given, holding the milestone node given as its measure and the card ids given as built (`PlanWatchService`'s
`board, root, milestone, built`). The class `PlanWatchService` itself is a `WatchFactory`.

### 3.2 `ReplanService(preflight: MilestonePreflightService, board: RunsBoard, watches: WatchFactory)`

Construction reads nothing and writes nothing. The instance keeps no state of any run: every call takes all it needs
from its arguments, so concurrent calls for different runs, on the same loop or on different threads, never see each
other.

### 3.3 `watch(pre: MilestonePreflight) -> PlanWatchService`

Answers `watches(board, pre.root, pre.milestone_card, built)`, `built` being every subtask id of
`missed_marks(pre.milestone_card, pre.plan)` (`unlit/modules/runs/application/logic/built_tree.py:36`), flattened in
the order it gives (stories in tree order, subtasks in story order). Reads nothing from the board itself (the watch's
construction reads nothing either), writes nothing, raises nothing of its own. Each call answers a new watch.

### 3.4 `async replan(pre, watch, *, accepted: CardNode | None, commands: Sequence[str], allow_no_verification: bool) -> MilestonePreflight`

`pre` is the preflight in force for a run that is held (its lease and rows recorded); `watch` is that run's watch.

1. **Nothing to plan.** When `watch.asked` is false, `watch.pick(None)` is called on a worker thread
   (`asyncio.to_thread`). When it answers `True`, the answer is `pre` itself (the very object, `is`), and nothing else
   happens: no preflight, no `replanned`, nothing written. When `watch.asked` is true, no pick is made (the watch
   would answer `False` without reading).
2. **The resume preflight of this very run.** Otherwise, on a worker thread:
   `preflight.preflight(None, root=pre.root, resume_run_id=pre.run_id, accepted=accepted, commands=commands,
   allow_no_verification=allow_no_verification)`. It reads the board and the run's rows, treats the run's own claims
   as no conflict (as any resume does), refreshes no git, writes nothing. Call its answer `new`.
3. **Measure from the new plan.** `watch.replanned(new.milestone_card, <every subtask id of
   missed_marks(new.milestone_card, new.plan)>, <the id of every remaining subtask of new.plan>)`, the remaining ones
   being `remaining_subtasks(story)` (`logic/story_doneness.py`) of each story of `new.plan.stories`, in census order.
   Then the answer is `dataclasses.replace(pre, milestone_card=new.milestone_card, plan=new.plan,
   levels=new.levels, tips=new.tips, keys=new.keys, warnings=new.warnings)`. Every other field is `pre`'s: `root`,
   `resumed` (a fresh run's stays `None`), `base_branch`, `branch_prefix`, `max_concurrent`, `run_id`, `run_record`.

Error paths:

- Any exception of the pick (a `BoardError`) or of the preflight (`BoardError`, `CardShapeError`, `CensusOrderError`,
  `DependencyCycleError`, `StoryBlockedError`, `NotResumableError`, `ClaimedError`, `WorkflowStepError`, ...)
  propagates unchanged, with the same text `unlit resume` would give. `watch.replanned` is not called, so a watch that
  asks keeps asking. Waiting on a refusal is card 4.5's.
- The replan itself writes nothing to the store, the board or git on any path.

The event loop stays free during both reads: another task on the loop runs to its end while the pick or the
preflight is in progress.

### 3.5 `Wired.replans() -> ReplanService`

In `tests/modules/runs/application/wired.py`, next to `milestone_preflights()` (line 262), with a docstring:
`ReplanService(self.milestone_preflights(), self.app.ports.runs.board, PlanWatchService)`, as `bootstrap/` will build
it. Imports stay sorted. Nothing in `bootstrap/` changes in this card.

### 3.6 Stop condition

If the resume preflight refuses the run because it is live or `started` (`RunIsLiveError`, `NotResumableError` for a
`started` row, or a `ClaimedError` naming the run's own claims), stop and say so: the preflight must leave out the
run's own claims, as a resume does. Exploration found it does not refuse (`resumable_run` refuses only unknown,
non-milestone, canceled and done runs; `live_claim(keys, excluding=resumed.id)`).

## 4. Tests

All in `tests/modules/runs/application/services/test_replan_service.py`, **integration tier**
(`tests/modules/runs/application/services/` is where `xarch where` puts tests of `application/services`): each runs
the real preflight, the real board, the real store and the real engine's recorded stage, wired as `bootstrap/` wires
them; only edges are faked (clock, uuids, child processes; `git` is real in the sandbox repository). The board is
`a_board` of `milestone_program.py`; it is changed only through the program's own commands (`added`, `marked`,
`rechained` of `wired.py`).

One helper in the file holds the run and calls `replan`, so later cards add arguments in one place. Its shape:
given `w`, a preflight `pre`, an optional `change` (a callable run inside the held run before the replan), `accepted`
and a `watch` (built by `w.replans().watch(pre)` when none is given), it enters `with w.engine().recorded(pre)`,
applies `change`, and returns `asyncio.run(w.replans().replan(pre, watch, accepted=..., commands=["true"],
allow_no_verification=False))` together with whatever the test reads inside the block. The fresh preflight is
`w.milestone_preflights().preflight(w.ids["M"], root=REPO, base_branch="main", branch_prefix=PREFIX)`.

| Test | What it proves |
|---|---|
| `test_a_settled_board_answers_the_very_preflight_and_records_nothing` | Unchanged board: the answer `is pre`; the store's events (`written`) and the board's statuses are the same after the replan as before it. |
| `test_a_card_added_gives_a_plan_that_holds_it_and_keeps_the_runs_own_record` | `a3` added under `A` behind `a2`: the answer's plan holds `a3` in `A` after `a2`, its keys claim `a3`; its `run_id`, `run_record`, `max_concurrent`, `base_branch`, `branch_prefix` are `pre`'s; nothing was written by the replan. (`R-ADD`, `R-ORDER`) |
| `test_the_new_plan_is_never_marked_resumed_for_a_fresh_run` | After a change on a fresh run, `answer.resumed is None`, although the preflight it made was a resume. |
| `test_the_watch_measures_from_the_new_board_afterwards` | After a replan over an added card the watch no longer asks and `pick(None)` is `True` on the unchanged board; a further change (`rechained` or another `added`) makes it `False` again. The watch was made to ask by a pick of a subtask first, so the replan's path with `asked` true is exercised. |
| `test_a_resumed_run_whose_mark_was_repaired_has_nothing_to_plan` | A seeded `escalated` run of `M` with a `done` row for `a1` while the board shows `a1` `in_progress`; resumed by `preflight(None, root=REPO, resume_run_id=...)`; the recorded stage writes the mark; the replan answers the very preflight (`a1` is among the watch's built ids, so the mark is no drift). |
| `test_the_tree_of_the_start_reaches_the_preflight` | `B` `done` with `b1` open from the start; a card added to `A`; with `accepted=pre.milestone_card` `B` stays closed in the new plan (no remaining subtask, not in `levels`); with `accepted=None`, on the same board, `B` is planned with `b1`. (`R-KNOWN`) |
| `test_a_replan_reads_the_board_off_the_loop` | `Held` (`milestone_program.py:87`) around the board's `tree`: while the replan's read is held, another task on the same loop runs to its end; then `go` is set and the replan finishes; `released == [True]`. No sleep; `threading.Event` only, bounded by `HANG_GUARD`. |
| `test_the_warnings_of_the_new_plan_reach_the_answer` | From the Review Focus: a story `B` whose open `b1` stands before a `done` `b2` from the start, a card added to `A`, `accepted` the start's tree: the answer's `warnings` are the new preflight's, non-empty, each starting with `on the board since the run started: `. |
| `test_a_refused_replan_propagates_and_the_watch_still_asks` | From the Review Focus: a change the resume preflight refuses (for example a card added behind the open-before-finished link of the test above, or `rechained` into a cycle); the refusal propagates with its preflight type and text; `watch.asked` stays true. |

Why integration and not unit: the behavior is the composition of the real preflight, the real watch and the run held
by the real recorded stage; a fake preflight would prove only the forwarding.

## 5. Out of scope

Each is its own card: the notice `board_replan` and the plan changes (4.4); the wait on a refused board, its notice
and comment, and `PlanRefused` (4.5, 4.6); `reclaim` of the claims and `prepare` (4.8); the engine's loop over rounds
and `replans` in `MilestoneEngineService` and in `bootstrap/` (4.9); recording `warnings` as `board_fault_known`
(4.11). The `stop`, `poster`, `prepare`, `waited`, `records`, `pause` and `clock` arguments of LB3 6.2 are not added
here. No change to `PlanWatchService` or `MilestonePreflightService`.

## 6. Review Focus (for the planner)

1. A refusal of the resume preflight: it must propagate unchanged and leave the watch asking, so the next read plans
   again (test `test_a_refused_replan_propagates_and_the_watch_still_asks`).
2. `warnings` of the new preflight must be in the answer, though PLAN's list leaves them out (test
   `test_the_warnings_of_the_new_plan_reach_the_answer`).
3. A watch already asking (a lane's pick found drift): the replan must not pick again and must plan (covered in
   `test_the_watch_measures_from_the_new_board_afterwards`).
4. `remaining` given to `replanned` must exclude subtasks of a closed story and finished or out-of-play ones, so a
   story that stays closed under `accepted` is not compared again (covered in
   `test_the_tree_of_the_start_reaches_the_preflight` by a following `pick(None)` answering `True`).
5. The run's own claims must not be a conflict for the live run (every test that changes the board; a
   `ClaimedError` there is the stop condition of 3.6).
