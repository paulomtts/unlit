# 11.2 runs: every lane ends with the repair — design spec

Card `c88714d4-445f-416b-9276-6d1cafe74346`, story 11 (missed marks) of M08 (`72c6f7ce`).
Parent design: `git show docs/m08-recut-spec:docs/superpowers/specs/2026-12-16-m08-run-ergonomics-recut-design.md`
(cited below as "design"). Parent plan: `git show docs/m08-recut-spec:docs/superpowers/plans/2026-12-16-m08-run-ergonomics-recut.md`
(cited as "plan"). Sibling spec: `docs/superpowers/specs/11-1-runs-which-marks-5cc90a44.md` (cited as "11.1").

## 0. Step limit rule (read first)

In every step of this card (spec, plan, implement, review) **never run the whole suite** (no `uv run pytest -q -n 4`)
and never a whole folder such as `tests/` or `tests/modules/`. A step has a 30-minute limit, and the whole suite with the
run's temp folder on disk does not fit in it; steps of two earlier milestones were killed for this. Run only the test
files this spec names (section 7), plus `uv run ruff check` and `uv run xarch check --strict`. The run's own verify step
runs the full gate after review. The reviewer does not run the suite either.

The plan must open with this exact first line:

```
STEP LIMIT: never run the whole suite or whole folders in implement or review; run only the named tests, ruff and xarch; the verify step runs the gate.
```

## 1. What this card delivers

11.1 built `MarkRepairService.repair` but nothing calls it. This card calls it: every lane that has a pending entry in
the plan ends by re-applying the marks its board missed, whichever way it ends (`done`, `escalated`, `stopped`), and
the repair's warnings reach the lane's outcome (design §11 "The repair", lines 514-528; plan Task 11.2, line 1169).

Out of scope:

- `BaseOnlyLaneService`: it drives no subtask (card, "Out of scope").
- The proof at the real edge (a locked board database, second run plans nothing): Task 11.3, `test_missed_marks.py`
  (plan, Task 11.3).
- Which marks are missing and how they are written, the notice codes and warning texts: built by 11.1, unchanged here.
- A lost roll-up of the story card: not repaired (11.1 §2 "Boundary").

## 2. Construction

`LaneService.__init__` takes one more keyword-capable parameter, last: `marks: MarkRepairService`
(plan Task 11.2 "Produces"). Construction still does nothing.

Every place that builds a `LaneService` passes it, built as `MarkRepairService(ports.records, ports.board, ports.steps)`
over the same `ports` the lane uses:

- `unlit/bootstrap/app.py`, `supervisors()` (around line 716);
- `tests/modules/runs/application/wired.py`, `Wired.lanes` (around line 230). This file is not in the card's file list
  but must change, or every lane test fails to build its lane; it is test scaffolding, not a new fake.

Before the card's code, `LaneService(..., marks=...)` fails with
`TypeError: LaneService.__init__() got an unexpected keyword argument 'marks'` (card, "Fails with").

## 3. When the repair runs

The real signature (11.1, `mark_repair_service.py`) is
`repair(story_id, subtask_ids, root, *, run_id) -> list[str]`; the card's three-argument form omits the keyword-only
`run_id`. The lane passes `run_id=` the poster's run id (`RunCommentService.run_id`).

The lane calls `marks.repair(story.id, ids, repo_dir, run_id=<run id>)` **exactly once** on every exit of a lane that has
a pending entry (`plan.planned[story.id]` exists), where `ids` is the id of **every** subtask of the planned story
(`planned.story.subtasks`, in order), not only the remaining ones (card, "Produces").

| The lane ends | The repair runs | Its warnings go |
|---|---|---|
| `done` (every remaining subtask driven) | after the last subtask's done comment is posted, before `recorder.done()` | into the recorder (`add_warnings`), so `recorder.done()`'s outcome, and `finished[story.id]`, carry them after every earlier warning |
| `LaneEscalated` from a drive, a failed base, or the generic error path | after the escalated rows are recorded and the escalation comment (if any) is posted | appended to the raised exception's outcome, after its existing warnings |
| `LaneStopped` (stop seen before the base or a subtask, a stopped drive, a parked base) | after the stopped rows are recorded | appended to the raised exception's outcome |

Rules:

- The repair reads the run record after the lane's own final rows are written, so a subtask the lane just recorded
  `done` (or `escalated`/`stopped`) is compared as such (design §11, line 522: the run record is the source of truth).
- A raised lane exception keeps its kind, its story, subtask, phase and detail, its message, and its `__cause__`
  (chained from the original error when it was); only its outcome's `warnings` grow. Whether the outcome object is
  replaced on the same exception or a new exception of the same kind is raised `from` the old one's cause is the
  implementer's choice, as long as these hold and `exc.outcome.warnings` is the old tuple plus the repair's.
- A story with no pending entry (it answers its tip, or `base_only` runs it) never calls the repair (card, "A lane with
  no pending entry does not call it").
- A `BaseException` that is not an `Exception` (`KeyboardInterrupt`) propagates untouched, the repair not run: nothing
  more is written (the existing contract of `LaneService.run`, and
  `test_a_keyboard_interrupt_from_the_driver_is_not_swallowed` stays green).
- When nothing is missing the repair writes nothing, records nothing and answers `[]`, so every outcome of every
  existing lane test is unchanged.

### A repair that raises

`repair` lets errors other than `CardStatusError` and a not-found card propagate (11.1). Such an error never changes
how the lane ends and never runs the repair a second time:

- the lane's ending is kept (a `done` lane still records `done`, writes `finished[story.id]` and answers its tip; a
  raised `LaneEscalated`/`LaneStopped` is still raised, of the same kind);
- the error becomes one more warning on that outcome, after every other:
  `could not repair the marks of story <story id>: <type name>: <message>`;
- the stop is not triggered for it.

This is a deviation-free extension: the design (§11, line 527) keeps the lane's outcome unchanged when a mark is
refused; this applies the same to a repair that cannot read the board at all. The implement step records nothing in
`docs/project/engine-deviations.md` for it (there is no `am` counterpart).

## 4. Docstrings

The `LaneService` class docstring and `LaneService.run`'s docstring state the new contract (section 3) in the same style
as today: the repair runs once at the end of every lane with a pending entry, over every subtask id of the story, its
warnings last on the outcome; a repair error is a warning. No history, no comparison with `am`.

## 5. Error paths summary

| Condition | Observable result |
|---|---|
| a subtask the record says `done`, board `in_progress`, lane ends `done` | board says `done`; outcome warnings end with `re-applied the mark 'done' on <id>: the board said 'in_progress'`; one `warning` event `mark_repaired` |
| same, lane escalates at a later subtask | board says `done`; `LaneEscalated.outcome.warnings` ends with that warning; the stop is as the escalation left it |
| same, lane stops before a later subtask | board says `done`; `LaneStopped.outcome.warnings` ends with that warning; the stop not triggered by the repair |
| the board refuses the write (`CardStatusError`) | warning `could not re-apply the mark ...` (11.1); lane ending unchanged |
| the repair raises any other `Exception` | warning `could not repair the marks of story <id>: <type>: <message>`; lane ending unchanged; repair not retried |
| nothing missed | no board write, no `warning` event, outcome identical to before this card |
| no pending entry | repair never called |

## 6. Tests

All in `tests/modules/runs/application/services/test_lane_service.py` — **application tier**: the lane is an
application service, and the tests run it through `Wired` (real SQLite store, real board, real git) with fakes only at
the edges (`ScriptedAgent` / `CallingAgent`, `FakeClock`, the fake verify command), as every other test of this file
does. No new `Fake*` class.

How to make a mark missing at the real edge: a `CallingAgent` call that runs before a launch of a later subtask moves an
earlier, already-`done` subtask's board card back to `in_progress` through the real board (for example the file's
`unlit(w, ...)` CLI helper), so the run record says `done` and the board does not.

1. `test_a_done_lane_re_applies_a_missed_done_mark_and_warns` — a two-subtask lane; before subtask 2's first launch,
   subtask 1's card is moved back to `in_progress`. The lane answers its tip; the board says `done` for subtask 1;
   `finished[story]`'s warnings end with `re-applied the mark 'done' on <s1 id>: the board said 'in_progress'`; the
   run holds exactly one `warning` event, code `mark_repaired`, at the story and subtask 1.
2. `test_an_escalated_lane_re_applies_marks_and_its_outcome_carries_the_warnings` — same move, then subtask 2's drive
   escalates (an agent play that escalates, as the existing escalation test does). `LaneEscalated` is raised at
   subtask 2 with its phase and detail as before; its outcome's warnings end with the re-applied warning (after the
   escalation comment's warnings, if any); board says `done` for subtask 1.
3. `test_a_stopped_lane_re_applies_marks` — same move, then the lane stops before subtask 2 (the stop triggered by the
   call, or a stopped drive). `LaneStopped` is raised; its outcome's warnings end with the re-applied warning; board
   says `done` for subtask 1; `stop.triggered`/`stop.primary` are as the stop left them, not changed by the repair.
4. `test_a_lane_with_nothing_missed_writes_nothing_and_warns_nothing` — a clean lane: no `warning` events in the run,
   the outcome's warnings empty, `lane.written()` exactly as the clean-lane test expects (the repair adds no row).
5. `test_a_story_with_nothing_left_runs_no_repair` — a story with no pending entry answers its tip with no repair. The
   test must fail if the lane did call the repair: arrange a state the repair would act on for that story (a run
   record row that disagrees with its board card) and assert the board card is unchanged and no `warning` event was
   recorded.
6. `test_a_repair_that_cannot_read_the_board_keeps_the_lane_done_with_a_warning` — the Review Focus test for section 3
   "A repair that raises": make `board.show` fail with an error that is not `CardNotFoundError` only after the last
   subtask's done comment (for example, a `CallingClock` or call that breaks the board's database once the lane is past
   its last drive). The lane still answers its tip and writes `finished[story]` as `done`; its warnings end with
   `could not repair the marks of story <id>: ...`; the stop is not triggered. If no edge can produce this without a
   stand-in for `unlit`'s own code, the plan says so and drops this test; the behavior of section 3 stays required.

No test is renamed or removed, so no row of `docs/project/engine-test-map/` changes.

## 7. What the plan's steps run

- `uv run pytest -q tests/modules/runs/application/services/test_lane_service.py`
- `uv run pytest -q tests/modules/runs/application/services/test_mark_repair_service.py`
- `uv run pytest -q tests/modules/runs/application/test_wired.py`
- `uv run ruff check`, `uv run xarch check --strict`
- Before editing a non-test file: `uv run xarch where <path>` (no new file is planned).

## 8. Constraints inherited (plan "Global Constraints", lines 20-40; card "Constraints")

- At most about 300 changed lines of code and tests; the card is green on its own.
- No `#` comments in `unlit/` or `tests/` (tool directives stay). Docstrings state the contract only; each touched
  docstring is updated to the new contract.
- Tests run real code and fake only the edges; no `Fake*` class is added; `architecture/unlit/unlit.yaml`, the guards
  and `tests/architecture/` are not edited. Nothing under `tests/scenario/` is edited. No workflow digest changes.
  `SCHEMA_VERSION` stays 1.
- Temporary files only through `tempfile`, `tmp_path` or the sandbox of `tests/fakes/edges.py`; never `/tmp` or
  `/dev/shm` by name.
- No test asserts on the wall clock; only `wait_until` waits on a deadline.
- Commit message: `feat(runs): a lane ends by re-applying the marks its board missed`, with the run's `Plan-Hash` and
  `Co-Authored-By` trailers.

## 9. Review Focus candidates for the planner

1. A repair error on the `done` path must not fall into the generic `except Exception` branch and run the repair a
   second time or escalate a finished story (section 3, test 6).
2. A lane that escalates at a failed merged base (no subtask driven): the repair still runs, over every subtask id,
   and finds nothing to write for subtasks still `planned`.
3. A lane that sees the stop before its first subtask: the repair runs once, the stop is not triggered again.
4. A resumed lane whose earlier run left a subtask `done` in the record and `in_progress` on the board, and which only
   drives later subtasks: the repair passes every subtask id, so the earlier one is re-applied.
5. The generic error path (a driver raising `RuntimeError`): the repair runs after the subtask's row is written
   `escalated`, so a `todo` card of that subtask gets `in_progress`.
