# 03.5.5.3 runs: the lane

Card `008d8ced`, story S5 ("The lanes") of milestone 5, after card `06229e10` (the merged-base lane and the base-only
lane). Parent design: `docs/superpowers/specs/2026-12-03-phase-03-milestone-5-runs-design.md` (cited as **M5**), and the
phase design `docs/superpowers/specs/2026-11-30-phase-03-engine-design.md` (cited as **P3**), sections 5, 6 and 7. Sibling
specs: `03-5-5-1-runs-the-story-53aec9f1.md` (the recorder the lane writes through) and `03-5-5-2-runs-the-06229e10.md`
(the base-only lane it hands subtask-less stories to; its §4.2 is the model of this one). Source: `am` at `74cc2a0`,
`/home/mtts/Code/agent-manager-pin/src/agent_manager/orchestrate.py` l. 1125-1366 (`lane`), l. 360-390 (`Driver`), and
`runs.py` l. 315-332 (`continuable_checkpoint`), read only, never imported. `orch:N` is a line of `orchestrate.py`, `t:N`
a line of `am`'s `tests/test_orchestrate.py`.

## 1. Goal

Bring over `lane`: one story's walk from start to finish under the stop signal. It drives the story's remaining subtasks
in order, builds the merged base first when the story has one, writes every row through `StoryRecorderService`, and ends
`done` (answering the story's tip), `LaneStopped` or `LaneEscalated`.

| `am` name | What it is | `unlit` place |
|---|---|---|
| `lane` (`orch:1125`) | one story's lane | `runs/application/services/lane_service.py`: `LaneService.run` |
| `Driver` (`orch:371`) | the seam the lane drives one subtask through | `runs/application/ports/subtask_driver.py`: `SubtaskDriver` |
| `cli.SubtaskDrive` | what one drive did: the summary and the warnings | `runs/domain/steps.py`: `SubtaskDrive` |
| `Store.latest_open_checkpoint` (the read `runs.continuable_checkpoint` makes) | a card's newest open checkpoint across every run | `RunRecords.latest_open_checkpoint` (new port method, fake only) |
| `runs.continuable_checkpoint` | the relaunch's lenient checkpoint choice | inside `LaneService.run`: the read above, then the existing pure `is_continuable` |

The lane body is about 130 lines of `am` source; the 300-line cut of the card is not reached, so it is one service, not
cut at its phases.

Prove them with reshaped and new tests, and replace the rows of `docs/project/engine-test-map/test_orchestrate.md` that
say `card 03.5.5.3`.

## 2. Inherited constraints

- **Placement by the profile** (M5 §3 l. 54-60, 81-84). `uv run xarch where` answers (checked while writing this spec):
  - `runs/application/services/lane_service.py`: `application/services/`, may import its own module's
    `application/services/`, `logic/`, `domain/`, `ports/`, `contract/` and `kernel/`, `libraries: none`; integration tier
    `tests/modules/runs/application/services/test_lane_service.py`;
  - `runs/application/ports/subtask_driver.py`: `application/ports/`, may import `ports/`, `domain/`, `kernel/`;
    integration tier `tests/modules/runs/application/ports/test_subtask_driver.py`;
  - `SubtaskDrive` goes in the existing `runs/domain/steps.py` beside `WalkEnd` (unit tier, existing
    `tests/modules/runs/domain/test_steps.py`).
  The executor runs `xarch where` again before creating each file and follows its answer if it differs.
- **A port lands in the card whose own code first uses it** (M5 §3 l. 79-80). `SubtaskDriver` and
  `RunRecords.latest_open_checkpoint` are both first used by `LaneService` in this card, so they land here. No other port
  is added.
- **Other modules only through their `contract/`** (M5 §3 l. 61-63; P3 §6). Nothing outside `runs` and
  `unlit/kernel/stop.py` is imported. `workflow`'s `SubtaskSummary` is not reached: the drive's answer is `runs`' own
  `SubtaskDrive`, and the adapter that maps `workflow`'s summary onto it is not this card's (§8).
- **`grafo` only in `runs/adapters/`; no `asyncio` below it** (M5 §3 l. 76-78; P3 §3). The lane is synchronous, as
  `BasesService.build`, `BaseOnlyLaneService.run` and `SubtaskWalker.walk_integrate` are; it takes no slot. The graph of
  lanes (card `2fe248df`) holds the slot around each lane, so every check the lane makes "after taking its slot" in
  `am` it makes on entry here (Finding 33 already records this for the base-only lane; §4.5).
- **A move reshapes layout, never behaviour** (M5 §3 l. 83-84; M5 §10 Call 8), except an obvious defect fixed and
  recorded in `docs/project/engine-deviations.md` (`CLAUDE.md`). This card fixes none (§6).
- **The engine speaks as `unlit`** (P3 §5): the lane writes no text a person sees except an escalation's
  `"<Type>: <message>"` detail, which names no program. Nothing is renamed.
- **Tests** (M5 §6 l. 124-135; `docs/project/testing.md`): each in its folder's tier; no private name; nothing skipped or
  xfailed; no wall clock (the lane reads none and waits on nothing). Service tests follow the shape of
  `tests/modules/runs/application/services/test_base_only_lane_service.py`: module constants, the service built over
  fakes sharing one journal, assertions on the answer, the raised exception, the journal, `stop` and `finished`.
- **The test map** (M5 §6 l. 129-132): every non-`left` row names a test that exists; every Findings entry ends with
  `Closed by card \`<8 hex>\``, `the replay`, `the maintainer's call` or `None, by design`.
- **Project rules** (`CLAUDE.md`): no `#` comments; contract-only docstrings (no `am`, no card ids, no history); never
  loosen a guard, gate or test; nothing under `tests/scenario/` changes; the pin is read only.
- **Gates**: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`, all green at the end of the card.

## 3. What exists and is reused

- `StoryRecorderService(records, story_id, level, story_row, subtask_rows)` with `started(subtask_id=, first=)`,
  `subtask_done(id, tip)`, `stopped(subtask_id, before_phase, subtask_row=)`, `escalated(subtask_id, phase, detail,
  subtask_row=)`, `base_built(root)`, `add_warnings(seq)`, `done()`
  (`runs/application/services/story_recorder_service.py`). It never triggers the stop and raises no lane exception.
- `BasesService.build(root, tips, *, repo_dir, commands, allow_no_verification, story_id, stop, resume_from=None)`
  raising `BaseFailed(detail, stopped=...)` (`runs/application/services/bases_service.py`).
- `BaseOnlyLaneService(bases, records).run(story, root_plan, tips, *, plan, repo_dir, commands, allow_no_verification,
  stop, finished) -> str` (`runs/application/services/base_only_lane_service.py`).
- `builds_a_base_alone(story, root_plan)` (`logic/builds_a_base_alone.py`), `resolver_card_id(story_id)`
  (`logic/merged_base.py`), `remaining_subtasks(story)` (`logic/story_doneness.py`), `is_continuable(digest, agent,
  task_digest)` (`logic/continuable_checkpoint.py`).
- `RunsBoard.show(card_id, *, repo_dir=None) -> Card`, every failure a `BoardError` (`application/ports/runs_board.py`).
- `RunRecords` (`application/ports/run_records.py`); `RunCheckpoint`, `CARD_WORKFLOW = "task"` (`domain/resume.py`).
- `LaneOutcome`, `LaneEscalated`, `LaneStopped` (`domain/lane.py`); `SupervisorPlan`, `PlannedStory`
  (`domain/supervisor_plan.py`); `StoryPlan`, `SubtaskPlan` (`domain/census.py`); `RootPlan` (`domain/stack.py`);
  `StoryRun`, `SubtaskRun` (`domain/models.py`); `Card` (`domain/published.py`); `StopSignal` (`unlit/kernel/stop.py`).
- Fakes: `tests/fakes/fake_run_records.py`, `fake_runs_board.py` (`failing`, `down`), `fake_workflow_steps.py`,
  `fake_subtask_walker.py`; builders `tests/modules/runs/builders.py`.

## 4. Observable behaviour

### 4.1 `SubtaskDrive` (`runs/domain/steps.py`)

A frozen dataclass, equal by value: what one subtask's drive did.

| Field | Type | Default | Meaning |
|---|---|---|---|
| `status` | `Literal["done", "escalated", "stopped"]` | (required) | how the walk ended |
| `failed_phase` | `str \| None` | `None` | the phase an escalation ended at |
| `detail` | `str \| None` | `None` | why it escalated |
| `before_phase` | `str \| None` | `None` | the phase a stop parked before |
| `resumed_at` | `str \| None` | `None` | the phase the walk continued from a checkpoint at; `None` for a fresh walk or a declined checkpoint |
| `results` | `Mapping[str, object]` | a new empty `dict` per instance | each phase's result by phase name, as the walk left them |
| `warnings` | `tuple[str, ...]` | `()` | every warning the drive raised, in order |

`resumed_at` and `results` are carried for the done and escalation comments (§8); the lane itself reads `status`,
`failed_phase`, `detail`, `before_phase` and `warnings`.

### 4.2 `SubtaskDriver` (`runs/application/ports/subtask_driver.py`)

```python
class SubtaskDriver(Protocol):
    def drive(
        self,
        *,
        card: Card,
        parent: Card,
        subtask: SubtaskRun,
        repo_dir: Path,
        commands: tuple[str, ...],
        allow_no_verification: bool,
        stop: StopSignal,
        resume_from: RunCheckpoint | None,
    ) -> SubtaskDrive: ...
```

Docstring (contract): drive one subtask of a run through its workflow to an end. A driver is bound to one run (its id,
its records, its runner) by whoever builds it. `card` is the subtask's card and `parent` its story's, as the board shows
them; `subtask` its started row; `stop` the run's only stop, handed to the walk as is; `resume_from` a checkpoint to
continue, or `None` to start at the first phase. An escalation is `status == "escalated"`, a stop `"stopped"`; the
driver catches nothing, so any other failure propagates.

`am`'s `Driver` also takes `store`, `run_id` and `runner_factory`: here the store is the driver's binding, as the
walker's is (`SubtaskWalker`'s docstring), and the runner is the one it was built with (Finding 31's reasoning). So
those three are not parameters. `commands` is a tuple, not a list.

### 4.3 `RunRecords.latest_open_checkpoint(card_id: str, workflow: str) -> RunCheckpoint | None`

Docstring (contract, `runstore`'s `latest_open_checkpoint` semantics): the newest open checkpoint of `card_id` saved
under `workflow`, across every run of this repository's project. The card's newest checkpoint in any run and any workflow
decides first: when it is saved `done`, or belongs to a canceled run (either spelling), the card is closed and the answer
is `None`. Otherwise it is the newest `turn`, `parked` or `escalated` checkpoint of `workflow` not belonging to a canceled
run, or `None`. Reads only.

It has a fake and no adapter (the pattern of Findings 7 and 15): the adapter is the composition root's card's.

`FakeRunRecords` gains an `open_checkpoints: Mapping[tuple[str, str], RunCheckpoint | Exception]` keyword (default
empty, kept as a `dict`): `latest_open_checkpoint(card_id, workflow)` answers the entry under `(card_id, workflow)`,
raises it when it is an exception, and is `None` when there is none. Reads are not journalled, as the fake's other reads
are not. Nothing the fake accepted before is refused.

### 4.4 `LaneService`

`LaneService(records: RunRecords, board: RunsBoard, bases: BasesService, base_only: BaseOnlyLaneService, driver:
SubtaskDriver)`. Construction does nothing.

`run(story: StoryPlan, *, plan: SupervisorPlan, repo_dir: Path, commands: Sequence[str], allow_no_verification: bool,
task_digest: str, stop: StopSignal, finished: dict[str, LaneOutcome]) -> str`

`task_digest` is the current digest of the `task` workflow, which a relaunch's checkpoint must match (it comes from the
caller, as `resume_checkpoints` takes its digests; Finding 8). `commands` reaches every callee as a tuple.

In order:

1. **Read the plan.** `root_plan = plan.roots[story.id]`; `planned = plan.planned.get(story.id)`; when
   `root_plan.kind == "merged"`, `tips = [plan.tips[b] for b in root_plan.blockers]` (blocker order; a blocker already
   done contributes the tip the plan holds for it). A story missing from `plan.roots`, or a blocker missing from
   `plan.tips`, raises `KeyError` here, before anything is written, and is not turned into an escalation (it is the
   caller's bug).
2. **Nothing left.** `planned is None` and not `builds_a_base_alone(story, root_plan)`: answer `plan.tips[story.id]`.
   Nothing is read from the board, nothing written, nothing driven, the stop untouched, `finished` unchanged.
3. **Base only.** `planned is None` and `builds_a_base_alone(...)`: answer `base_only.run(story, root_plan, tips,
   plan=plan, repo_dir=repo_dir, commands=commands, allow_no_verification=allow_no_verification, stop=stop,
   finished=finished)`, its exceptions passing through as raised.
4. **The recorder.** `story_row, subtask_rows = plan.rows[story.id]` (a missing entry raises `KeyError`, as in 1);
   `recorder = StoryRecorderService(records, story.id, planned.level, story_row, subtask_rows)`;
   `remaining = remaining_subtasks(planned.story)`. Steps 5 to 7 run inside one guard (step 8),
   with `current` (the subtask being handled) `None` until the first subtask is picked up.
5. **The merged base**, only when `root_plan.kind == "merged"`:
   1. stop already triggered: raise `LaneStopped(recorder.stopped(remaining[0].id, None))`: the story row is written
      `stopped`, no subtask row; nothing is built; the stop is not triggered again.
   2. `bases.build(root_plan, tips, repo_dir=repo_dir, commands=tuple(commands), allow_no_verification=...,
      story_id=story.id, stop=stop, resume_from=plan.checkpoints.get(resolver_card_id(story.id)))`.
   3. `BaseFailed` with `stopped`: raise `LaneStopped(recorder.stopped(None, None))` from it (story row `stopped`; no
      subtask; stop not triggered).
   4. `BaseFailed` otherwise: `stop.trigger(story.id)`, then raise `LaneEscalated(recorder.escalated(None, "base",
      error.detail))` from it (story row `escalated`; no subtask row; outcome `failed_phase="base"`, `subtask=None`).
   5. any other `Exception`: reaches step 8 with `current is None`.
   6. built: `recorder.base_built(root_plan)`; every outcome from here carries `base=root_plan`.
6. **Each remaining subtask**, in order, `position` from 0; `current = subtask`:
   1. stop triggered: raise `LaneStopped(recorder.stopped(subtask.id, None))`: story row `stopped`, the subtask's row
      untouched (stays as planned), never driven, stop not re-triggered.
   2. `card = board.show(subtask.id, repo_dir=repo_dir)`, then `parent = board.show(story.id, repo_dir=repo_dir)`.
   3. `row = recorder.started(subtask_id=subtask.id, first=position == 0)` (subtask row `started`, and on the first
      subtask the story row `started`).
   4. the checkpoint: when `plan.resuming`, `plan.checkpoints.get(subtask.id)` (the lenient read is never made);
      otherwise `found = records.latest_open_checkpoint(subtask.id, CARD_WORKFLOW)`, and the checkpoint is `found` when
      it is not `None` and `is_continuable(found.digest, found.agent, task_digest)`, else `None` (another digest, or no
      turn left, starts the subtask fresh and never refuses).
   5. `result = driver.drive(card=card, parent=parent, subtask=row, repo_dir=repo_dir, commands=tuple(commands),
      allow_no_verification=allow_no_verification, stop=stop, resume_from=checkpoint)`.
   6. `recorder.add_warnings(result.warnings)`, whatever the status.
   7. `status == "stopped"`: raise `LaneStopped(recorder.stopped(subtask.id, result.before_phase,
      subtask_row="started"))`: subtask and story rows `stopped`; the stop is **not** triggered (a stop is not an
      escalation).
   8. `status == "escalated"`: `stop.trigger(story.id)`, then raise `LaneEscalated(recorder.escalated(subtask.id,
      result.failed_phase, result.detail, subtask_row="started"))`: subtask and story rows `escalated`.
   9. `status == "done"`: `recorder.subtask_done(subtask.id, row.branch)`: subtask row `done`, subtask counted in
      `completed`.
7. **Done.** `outcome = recorder.done()` (story row `done`).
8. **The guard.** `LaneEscalated` and `LaneStopped` pass through unchanged. Any other `Exception` (a board read, the
   checkpoint read, `is_continuable`'s `KeyError`, the driver, a recorder `KeyError`, a non-`BaseFailed` base error):
   `stop.trigger(story.id)`, then raise `LaneEscalated(recorder.escalated(current_id, None,
   f"{type(error).__name__}: {error}", subtask_row=None if current is None else "planned"))` from the error, where
   `current_id` is `None` or the current subtask's id: the planned row of that subtask is written `escalated` (even if
   it had been started), then the story row; outcome `failed_phase=None`. A `BaseException` that is not an `Exception`
   (`KeyboardInterrupt`) is never caught: it propagates as raised, nothing more written, the stop not triggered.
9. **Success.** `finished[story.id] = outcome`, every other key left as it was; answer `planned.tip`.

`finished` changes only in step 9 (or inside the base-only lane, step 3). Every outcome carries the subtasks completed
before it and every warning the drives returned before it, in order (the recorder's state), and `level=planned.level`.

Docstrings: the class and `run` state this contract (what is driven and in what order, what is raised and when, which
checkpoint is handed on, that the stop is triggered only for an escalation, that the caller holds the slot, that
`finished` is written only on success), with no `am`, no card, no history.

### 4.5 The slot, comments and the lease token

- **No slot.** `am`'s lane enters `async with slots` after deciding steps 2 and 3. Here the caller holds the slot around
  the call (card `2fe248df`), so the base-only and nothing-left paths run inside it too; they take no time a slot would
  matter for. Finding 33 is widened to say so.
- **No comments.** `am`'s lane posts three comments (base failed, escalated, done) through the outbox, merges the flush's
  warnings into the escalation and the done warnings into the lane. The composers and the outbox are story S2's (cards
  `96279f00`, `bf93cdf1`), which story S5 does not follow (M5 §8 l. 188: S5 after S3, S4), so they are not in this card's
  base. The milestone engine (card `75120e02`, story S6, after S2 and S5) wires them into this service. Finding 32 is
  rewritten to hand both lanes' comments there (§7).
- **No `run_id`, no `lease_token`.** They key and address the comments only; the driver is bound to its run. The card
  that adds the comments adds them.

## 5. Tests

### 5.1 Unit: `tests/modules/runs/domain/test_steps.py` (existing file)

| # | Test | Proves |
|---|---|---|
| 1 | extend `test_each_step_value_is_frozen_and_compares_by_value` with a `SubtaskDrive` row | frozen, equal by value |
| 2 | extend `test_the_defaults` with `SubtaskDrive("done")` | every default of §4.1, and two instances' `results` are not the same object |

### 5.2 Integration: `tests/modules/runs/application/ports/test_subtask_driver.py` (map `SD`) and `test_run_records.py` (`RP`)

New fake `tests/fakes/fake_subtask_driver.py`: `FakeSubtaskDriver(drives: Mapping[str, SubtaskDrive | BaseException] =
{}, journal: list | None = None, triggers: Mapping[str, str] = {})`. Each `drive` first appends `("drive", card.id,
parent.id, subtask, repo_dir, commands, allow_no_verification, stop, resume_from)` to `journal` (the list given, kept as
that very object, else a new one); then, when `card.id` is in `triggers`, calls `stop.trigger(triggers[card.id])` (another
lane's escalation landing while this subtask runs); then answers `drives[card.id]`, raising it when it is a
`BaseException`, and `SubtaskDrive("done")` when the card has no entry.

| # | Test | Proves |
|---|---|---|
| SD1 | `test_a_drive_is_journalled_and_answers_the_scripted_drive` | the journal entry and the answer; an unscripted card is `done` |
| SD2 | `test_a_scripted_exception_is_raised` | params `a RuntimeError`, `a KeyboardInterrupt`: raised as is, journalled first |
| SD3 | `test_a_trigger_fires_the_stop_during_the_drive` | the stop is triggered for the named story before the answer |
| RP1 | `test_the_open_checkpoint_is_answered_per_card_and_workflow` | the entry under `(card, workflow)`; `None` for another workflow and for an unknown card; a scripted exception is raised |

### 5.3 Integration: `tests/modules/runs/application/services/test_lane_service.py` (map `LS`)

The service built over one shared journal: `FakeRunRecords`, `FakeRunsBoard` (seeded with the stories' and subtasks'
cards), `BasesService(FakeWorkflowSteps, FakeSubtaskWalker, FakeRunRecords)`, `BaseOnlyLaneService`, `FakeSubtaskDriver`.
Plans built with `SupervisorPlan(...)` and `PlannedStory(...)` directly, rows from `StoryRun`/`SubtaskRun` with
`status="pending"`; a story `S` with subtasks `s1`, `s2` on a `tip` root; a story `J` on `RootPlan("merged", "m7/base-j",
("a", "b"))` with subtask `j1`; `TASK_DIGEST = "task-digest-1"`. A fresh `StopSignal` per test. Every test asserts the
journal, the answer or raised exception (`outcome`, `__cause__`), `stop.triggered`/`primary` and `finished`.

| # | Test | Proves |
|---|---|---|
| 1 | `test_a_clean_lane_drives_each_subtask_in_order_and_answers_its_tip` | §4.4 steps 4, 6, 7, 9: journal `show s1`, `show S`, `s1 started`, `S started`, drive `s1` (card, parent, the started row, `REPO`, commands as a tuple, the flag, the stop, `resume_from=None`), `s1 done`, then `s2` the same with no story `started`, then `S done`; answer `planned.tip`; `finished[S] == LaneOutcome("done", S, level, completed=("s1", "s2"))`; another story's entry kept; stop untouched |
| 2 | `test_the_warnings_of_every_drive_ride_on_the_outcome_in_order` | step 6.6: two drives with warnings; `finished[S].warnings` in arrival order; and on an escalating second drive, the escalation outcome carries both drives' warnings and `completed=("s1",)` |
| 3 | `test_an_escalated_drive_triggers_the_stop_and_escalates_at_its_phase` | step 6.8: rows `s1 started`, `S started`, `s1 escalated`, `S escalated`; outcome `subtask="s1"`, `failed_phase`, `detail` from the drive; `primary == S`; `s2` never shown nor driven; `finished` unchanged |
| 4 | `test_a_stopped_drive_parks_the_lane_without_triggering_the_stop` | step 6.7: rows `stopped` for `s1` and `S`; outcome `before_phase` from the drive; `stop.triggered` false; `s2` never driven |
| 5 | `test_a_lane_between_subtasks_sees_the_stop_and_never_drives_the_next` | step 6.1: `triggers={"s1": "other"}`, `s1` done: `LaneStopped` with outcome `subtask="s2"`, `before_phase=None`, `completed=("s1",)`; `s2`'s row never written, story row `stopped`; `primary == "other"`; `s2` never shown nor driven |
| 6 | `test_a_lane_that_finds_the_stop_fired_drives_nothing` | step 6.1 on entry: only the story row `stopped`; outcome `subtask="s1"`; no board read, no drive; `primary` unchanged |
| 7 | `test_any_error_inside_a_subtask_escalates_that_subtask_with_its_type_and_message` | step 8, parametrized: `the driver raises` (`RuntimeError("harness vanished")`), `the subtasks board read fails` (`board.failing={"s1"}`), `the storys board read fails`, `the checkpoint read fails` (`open_checkpoints` raises `RuntimeError("checkpoints table unreadable")`), on the second subtask for one row (`s2`, `completed=("s1",)`): outcome `subtask`, `failed_phase=None`, `detail="<Type>: <msg>"`; the planned row written `escalated`, then the story row; `__cause__` the error; `primary == S`; `finished` unchanged |
| 8 | `test_a_keyboard_interrupt_from_the_driver_is_not_swallowed` | step 8: raised as is; journal ends with the drive; stop untouched; `finished` unchanged |
| 9 | `test_a_relaunch_continues_a_matching_open_checkpoint_and_starts_the_rest_fresh` | step 6.4, parametrized by what `latest_open_checkpoint` holds for `s1` under `"task"`: `a turn under the task digest` → handed on as `resume_from`; `another digest` → `None`; `no turn left` (agent with empty `queue`, no `current_turn`) → `None`; `none` → `None`; a checkpoint under another workflow is never asked for |
| 10 | `test_a_resume_hands_on_the_plans_checkpoint_and_never_reads_the_open_one` | step 6.4 with `plan.resuming`: `plan.checkpoints[s1]` handed on, `s2` gets `None`; `open_checkpoints` scripted to raise, so a read would escalate |
| 11 | `test_a_merged_story_builds_its_base_from_the_blockers_tips_before_its_first_subtask` | step 5.2, 5.6: plan tips of `a` (a done blocker) and `b` in blocker order; the journal is the base build (`ensure_worktree` from tip `a`, merge of tip `b`, the suite) before `show j1` and the drive; outcome `base=ROOT`, `finished[J].base == ROOT`; the resolver checkpoint `plan.checkpoints["base-j"]` reaches the walker on a conflict, another card's never |
| 12 | `test_a_merged_lane_that_finds_the_stop_fired_never_builds_its_base` | step 5.1: story row `stopped`; outcome `subtask="j1"`, no base; no step, no walk, no drive |
| 13 | `test_a_failed_base_escalates_the_story_at_base` | step 5.4, params `a missing tip`, `a red suite`: rows only story `escalated`; outcome `subtask=None`, `failed_phase="base"`, the `BaseFailed` detail, no base; `__cause__` the `BaseFailed`; `primary == J`; `j1` never driven |
| 14 | `test_a_base_whose_resolver_was_stopped_ends_stopped_not_escalated` | step 5.3: story row `stopped`; outcome `subtask=None`; stop untouched |
| 15 | `test_any_other_error_from_the_base_is_a_lane_escalation_with_no_subtask` | step 5.5 → 8: `FakeWorkflowSteps(ensured=WorkflowStepError("git fell over"))`: outcome `subtask=None`, `failed_phase=None`, `detail="WorkflowStepError: git fell over"`; no subtask row; `primary == J` |
| 16 | `test_an_escalation_after_the_base_keeps_the_base_on_its_outcome` | step 5.6: base built, `j1` escalates: outcome `base == ROOT` |
| 17 | `test_a_story_with_nothing_left_answers_its_tip_and_does_nothing` | step 2, params `a done story on a tip root`, `a closed subtask-less story on a merged root`: answer `plan.tips[story]`; journal empty; no board read; `finished` unchanged |
| 18 | `test_an_open_subtask_less_merged_story_runs_the_base_only_lane` | step 3: the base built, answer `plan.tips[J0]`, `finished[J0].base == root`, no row written; and a failed base raises the base-only lane's `LaneEscalated` |

`FakeSubtaskDriver` scripting `BaseException` follows `FakeWorkflowSteps.ensured`'s widened annotation (card `06229e10`).

### 5.4 What no test here can prove

That a running sibling lane is parked by this lane's stop (the graph runs lanes side by side), that a dependent story is
never started after an escalation, that a real agent's pause lets its running phase finish and parks before the next,
and the comments: §7 rows them to their cards.

## 6. Deviations

None. Dropping `store`, `run_id` and `runner_factory` from the drive, the synchronous lane without a slot, and the
missing comments are cuts between cards (Findings 3, 32, 33, 35), not behaviour a finished milestone shows differently.

## 7. The test map (`docs/project/engine-test-map/test_orchestrate.md`)

Abbreviations paragraph: add `LS` is `tests/modules/runs/application/services/test_lane_service.py` and `SD` is
`tests/modules/runs/application/ports/test_subtask_driver.py`.

Replace the rows that say `card 03.5.5.3` (the executor keeps each row's exact `am` name and line as in the file):

| `am` test | verdict | `unlit` test | note |
|---|---|---|---|
| `t:1693` Driver mirrors drive_subtask_async | reshaped | `SD::test_a_drive_is_journalled_and_answers_the_scripted_drive` | the port is `runs`' own; that the adapter over the card run's drive fits it is card 03.5.6.1's (Finding 35) |
| `t:2093` driver that raises → escalation | reshaped | `LS::test_any_error_inside_a_subtask_escalates_that_subtask_with_its_type_and_message` | row `the driver raises`; B never started is the graph's (Finding 34) |
| `t:2117` KeyboardInterrupt not swallowed | reshaped | `LS::test_a_keyboard_interrupt_from_the_driver_is_not_swallowed` | |
| `t:2316` board read failing escalates that subtask | reshaped | `LS::test_any_error_inside_a_subtask_escalates_that_subtask_with_its_type_and_message` | rows `the subtasks board read fails`, `the storys board read fails` |
| `t:2882` stop between subtasks | reshaped | `LS::test_a_lane_between_subtasks_sees_the_stop_and_never_drives_the_next` | the other lane's escalation is the fake's trigger |
| `t:2967` lane that raises parks its sibling | reshaped | `LS::test_any_error_inside_a_subtask_escalates_that_subtask_with_its_type_and_message`, `LS::test_a_lane_between_subtasks_sees_the_stop_and_never_drives_the_next` | the stop triggered, and a lane seeing it; two lanes side by side is the graph's (Finding 34) |
| `t:3317` lane bug → escalated with type and message | reshaped | `LS::test_any_error_inside_a_subtask_escalates_that_subtask_with_its_type_and_message` | row on the second subtask |
| `t:3559` escalation parks running lanes, blocks new ones | left | — | card 03.5.5.4: real agents side by side under the graph (Finding 34); the lane's half is `LS` tests 3, 5 |
| `t:3710` relaunch continues a matching open checkpoint | reshaped | `LS::test_a_relaunch_continues_a_matching_open_checkpoint_and_starts_the_rest_fresh` | the closed-card rule (`done` newest) is `latest_open_checkpoint`'s adapter's (Finding 36) |
| `t:3740` failing checkpoint lookup escalates | reshaped | `LS::test_any_error_inside_a_subtask_escalates_that_subtask_with_its_type_and_message` | row `the checkpoint read fails` |
| `t:3964` merged story builds after both blockers | reshaped | `LS::test_a_merged_story_builds_its_base_from_the_blockers_tips_before_its_first_subtask` | after both blockers is the graph's (Finding 34) |
| `t:4096` done blocker's tip goes into the base | reshaped | `LS::test_a_merged_story_builds_its_base_from_the_blockers_tips_before_its_first_subtask` | |
| `t:4168` failed base escalates at base, parks a sibling | reshaped | `LS::test_a_failed_base_escalates_the_story_at_base` | parking the sibling is the graph's (Finding 34) |
| `t:4226` stopped resolver ends stopped | reshaped | `LS::test_a_base_whose_resolver_was_stopped_ends_stopped_not_escalated` | |
| `t:4281` merged lane finding the stop never builds | reshaped | `LS::test_a_merged_lane_that_finds_the_stop_fired_never_builds_its_base` | the slot order is the graph's (Finding 33) |
| `t:4309` any other base error | reshaped | `LS::test_any_other_error_from_the_base_is_a_lane_escalation_with_no_subtask` | |
| `t:4437` closed subtask-less story builds no base | reshaped | `BA::test_builds_a_base_alone`, `LS::test_a_story_with_nothing_left_answers_its_tip_and_does_nothing` | keep its `BA` rows; add the `LS` row `a closed subtask-less story on a merged root` |
| `t:5724` pause lets the running phase finish | left | — | the replay: a real agent parking on a pause (`signals_*`, `live_*`); the lane's half is `LS::test_a_stopped_drive_parks_the_lane_without_triggering_the_stop` (Finding 37) |
| comment rows `t:6245`, `t:6367`, `t:6407`, `t:6431`, `t:6462`, `t:6486`, `t:6510`, `t:6535`, `t:6643`, `t:6662`, `t:6682` | left | — | card 03.5.6.3: the lane's comments (Finding 32) |

`## Where each name went`: add rows

- `| \`Driver\` (371) | one subtask's drive, the seam a lane calls | \`runs/application/ports/subtask_driver.py\`: \`SubtaskDriver\`; its answer \`runs/domain/steps.py\`: \`SubtaskDrive\` (Finding 35) |`
- `| \`lane\` (1125) | one story's lane | \`runs/application/services/lane_service.py\`: \`LaneService.run\` (Findings 32, 33) |`
- `| \`runs.continuable_checkpoint\` | a relaunch's checkpoint choice | \`RunRecords.latest_open_checkpoint\` then \`is_continuable\`, inside \`LaneService.run\` (Finding 36) |`

`## Not built here`: remove the `Driver` line.

`## Added`: one row per `LS`, `SD` and `RP` test not named in a reshaped row above (`LS` 1, 2, 3, 6, 10, 11's checkpoint
half, 16, 18; `SD` 2, 3; `RP1`).

`## Findings`:

- Rewrite **3**: `Driver` is `SubtaskDriver`, a port of `runs` with `runs`' own answer `SubtaskDrive`; the store, the run
  id and the runner are the driver's binding, not parameters. `Closed by card \`008d8ced\`.`
- Rewrite **32**: neither lane posts a comment (base failed, escalated, done), and no escalation carries a flush warning:
  the composers and the outbox (cards `96279f00`, `bf93cdf1`, story S2) are not in story S5's base. The milestone engine,
  after both, wires them into `LaneService` and `BaseOnlyLaneService`, keyed by the run id and the lease token.
  `Closed by card \`75120e02\`.`
- Widen **33**: the lane too is synchronous and takes no slot; the caller holds it around the whole call, the
  nothing-left and base-only paths included. `Closed by card \`2fe248df\`.`
- Add **35**: `SubtaskDriver` has a fake and no adapter: the drive over `workflow`'s walk (the board marks, the runner,
  `SubtaskSummary` mapped onto `SubtaskDrive`) is the card run's. `Closed by card \`0a562e16\`.`
- Add **36**: `RunRecords.latest_open_checkpoint` has a fake and no adapter: the closed-card rule (newest row `done` or
  in a canceled run) and the across-runs read are `runstore`'s (`test_checkpoints.md`) and the adapter's.
  `Closed by card \`67fd98f3\`.`
- Add **37**: a real agent finishing its phase and parking before the next on a pause (`t:5724`) is the walk's and is
  proved end to end only by the replay. `the replay`.

Finding 30 stays as written (this card closes it).

## 8. Out of scope

- The comments of both lanes, the outbox flush warnings, `run_id` and `lease_token`: card `75120e02` (Finding 32).
- The slot, the graph of lanes, `supervise`, two lanes side by side, a dependent never started: card `2fe248df`.
- The adapter of `SubtaskDriver` and `drive_subtask_async`: card `0a562e16`. The adapter of
  `latest_open_checkpoint` and of `RunRecords`: card `67fd98f3`.
- Where `task_digest` comes from (`workflow`'s contract): card `75120e02` (Finding 8).
- Any controller use case or composition-root wiring: story S8.

## 9. Review focus (for the planner)

1. A lane that finds the stop fired (on entry or between subtasks) drives and builds nothing and never re-triggers the
   stop: `primary` stays the first escalation (tests 5, 6, 12).
2. A stopped drive or a parked resolver is a stop, not an escalation: the stop stays untriggered (tests 4, 14).
3. `KeyboardInterrupt` is never caught nor turned into an escalation (test 8).
4. The catch-all writes the **planned** row of the current subtask, and none when no subtask was picked up (tests 7,
   15); a lane escalation or stop raised inside the guard is not wrapped a second time.
5. `completed` and `warnings` carry through to every outcome, and `finished` changes only on success, only under the
   story's id (tests 1, 2, each failure test).
6. On a resume the lenient read is never made; on a relaunch only a `task` checkpoint of the current digest with a turn
   left is handed on (tests 9, 10).
