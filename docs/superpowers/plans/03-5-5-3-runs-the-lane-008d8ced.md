# 03.5.5.3 runs: the lane — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Bring over `lane` as `LaneService.run` (one story's walk under the stop signal), with the port it drives each
subtask through (`SubtaskDriver`), that drive's answer (`SubtaskDrive`), the relaunch's checkpoint read
(`RunRecords.latest_open_checkpoint`), and replace the `card 03.5.5.3` rows of the `test_orchestrate` test map.

**Architecture:** `SubtaskDrive` is a frozen value in `runs/domain/steps.py`. `SubtaskDriver` is a `Protocol` in
`runs/application/ports/`, faked by `tests/fakes/fake_subtask_driver.py`; `RunRecords` gains one read method, faked
only. `LaneService` in `runs/application/services/` is synchronous: it reads the plan, hands a subtask-less merged story
to `BaseOnlyLaneService`, builds a merged base through `BasesService`, drives each remaining subtask through the driver,
writes every row and builds every outcome through `StoryRecorderService`, and turns every failure into `LaneStopped` or
`LaneEscalated` exactly as the spec's §4.4 orders. No `grafo`, no `asyncio`, no slot, no comment.

**Tech Stack:** Python 3.13, pytest, ruff, `xarch` (the profile `[tool.xarch]` names), `uv`.

**Spec:** `docs/superpowers/specs/03-5-5-3-runs-the-lane-008d8ced.md` (reproduced in full below, under "The spec").

## Global Constraints

- Gates, all green at the end of every task that touches code, and all three at the end of the card:
  `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`.
- No `#` comments in `unlit/` or `tests/` (tool directives such as `# noqa` stay); the `no-comments` guard enforces it.
- Docstrings state the contract only: no `am`, no card ids, no history, no implementation narration.
- Nothing outside `runs` and `unlit/kernel/stop.py` is imported by the new production code; no `grafo`, no `asyncio`.
- Exactly two port additions: the new `SubtaskDriver` port and the method `RunRecords.latest_open_checkpoint`. Neither
  gets an adapter.
- `commands` reaches every callee of the lane as a `tuple`.
- A service may not construct another service class (`xarch`: `parts.services.holds.classes.built_by`, only
  `bootstrap/` may). `LaneService` therefore takes a sixth constructor argument, `recorders: RecorderFactory`, and
  builds each story's recorder through it; production and the tests pass the class `StoryRecorderService` itself. This
  is the one change to the spec's §4.4 constructor; behaviour is unchanged.
- `tests/scenario/` is frozen; the pin `/home/mtts/Code/agent-manager-pin` is read only, never imported.
- Never loosen the profile, a guard, a gate or an existing test; nothing skipped or xfailed; no wall clock in a test.
- Tests live in the tier their folder gives; service tests follow the shape of
  `tests/modules/runs/application/services/test_base_only_lane_service.py` (module constants, the service built over
  fakes sharing one journal, assertions on the answer, the raised exception, the journal, `stop` and `finished`).
- Before creating each new file, run `uv run xarch where <path>` and follow its answer if it differs from this plan.
- Test map: every non-`left` row names a test that exists; every Findings entry ends with `Closed by card \`<8 hex>\``,
  `the replay`, `the maintainer's call` or `None, by design` (the two meta-tests in `tests/architecture/` check it).

## Review Focus

1. **A lane that finds the stop fired never re-triggers it.** On entry, between subtasks, or before a merged base, the
   lane writes only the story `stopped` and `primary` stays the first escalation's. Pinned by Task 4 tests 5 and 6 and
   Task 5 test 12.
2. **A stop is not an escalation.** A `stopped` drive and a parked resolver leave `stop.triggered` false. Pinned by
   Task 4 test 4 and Task 5 test 14.
3. **`KeyboardInterrupt` is never caught.** It propagates as the very object, nothing more is written and the stop is
   untouched. Pinned by Task 4 test 8.
4. **The catch-all writes the planned row of the subtask in hand, or none.** A board read failing before the subtask
   was started, the checkpoint read failing after it was, a driver crash on the second subtask: each writes that
   subtask's planned row `escalated` then the story row, and an error before any subtask (the base) writes the story row
   only; a `LaneEscalated`/`LaneStopped` raised inside the guard is never wrapped again. Pinned by Task 4 test 7 and
   Task 5 test 15.
5. **A relaunch hands on only a continuable `task` checkpoint; a resume never reads the lenient one.** Another digest,
   no turn left, or only an `integrate` checkpoint start the subtask fresh; on a resume the plan's checkpoint is handed
   on and a failing lenient read is never reached. Pinned by Task 4 tests 9 and 10.

---

## The spec

## 03.5.5.3 runs: the lane

Card `008d8ced`, story S5 ("The lanes") of milestone 5, after card `06229e10` (the merged-base lane and the base-only
lane). Parent design: `docs/superpowers/specs/2026-12-03-phase-03-milestone-5-runs-design.md` (cited as **M5**), and the
phase design `docs/superpowers/specs/2026-11-30-phase-03-engine-design.md` (cited as **P3**), sections 5, 6 and 7. Sibling
specs: `03-5-5-1-runs-the-story-53aec9f1.md` (the recorder the lane writes through) and `03-5-5-2-runs-the-06229e10.md`
(the base-only lane it hands subtask-less stories to; its §4.2 is the model of this one). Source: `am` at `74cc2a0`,
`/home/mtts/Code/agent-manager-pin/src/agent_manager/orchestrate.py` l. 1125-1366 (`lane`), l. 360-390 (`Driver`), and
`runs.py` l. 315-332 (`continuable_checkpoint`), read only, never imported. `orch:N` is a line of `orchestrate.py`, `t:N`
a line of `am`'s `tests/test_orchestrate.py`.

### 1. Goal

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

### 2. Inherited constraints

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

### 3. What exists and is reused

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

### 4. Observable behaviour

#### 4.1 `SubtaskDrive` (`runs/domain/steps.py`)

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

#### 4.2 `SubtaskDriver` (`runs/application/ports/subtask_driver.py`)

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

#### 4.3 `RunRecords.latest_open_checkpoint(card_id: str, workflow: str) -> RunCheckpoint | None`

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

#### 4.4 `LaneService`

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

#### 4.5 The slot, comments and the lease token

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

### 5. Tests

#### 5.1 Unit: `tests/modules/runs/domain/test_steps.py` (existing file)

| # | Test | Proves |
|---|---|---|
| 1 | extend `test_each_step_value_is_frozen_and_compares_by_value` with a `SubtaskDrive` row | frozen, equal by value |
| 2 | extend `test_the_defaults` with `SubtaskDrive("done")` | every default of §4.1, and two instances' `results` are not the same object |

#### 5.2 Integration: `tests/modules/runs/application/ports/test_subtask_driver.py` (map `SD`) and `test_run_records.py` (`RP`)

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

#### 5.3 Integration: `tests/modules/runs/application/services/test_lane_service.py` (map `LS`)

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

#### 5.4 What no test here can prove

That a running sibling lane is parked by this lane's stop (the graph runs lanes side by side), that a dependent story is
never started after an escalation, that a real agent's pause lets its running phase finish and parks before the next,
and the comments: §7 rows them to their cards.

### 6. Deviations

None. Dropping `store`, `run_id` and `runner_factory` from the drive, the synchronous lane without a slot, and the
missing comments are cuts between cards (Findings 3, 32, 33, 35), not behaviour a finished milestone shows differently.

### 7. The test map (`docs/project/engine-test-map/test_orchestrate.md`)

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

### 8. Out of scope

- The comments of both lanes, the outbox flush warnings, `run_id` and `lease_token`: card `75120e02` (Finding 32).
- The slot, the graph of lanes, `supervise`, two lanes side by side, a dependent never started: card `2fe248df`.
- The adapter of `SubtaskDriver` and `drive_subtask_async`: card `0a562e16`. The adapter of
  `latest_open_checkpoint` and of `RunRecords`: card `67fd98f3`.
- Where `task_digest` comes from (`workflow`'s contract): card `75120e02` (Finding 8).
- Any controller use case or composition-root wiring: story S8.

### 9. Review focus (for the planner)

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

---

## Files

| File | Change | Responsibility |
|---|---|---|
| `unlit/modules/runs/domain/steps.py` | modify | add `SubtaskDrive`, what one subtask's drive did |
| `tests/modules/runs/domain/test_steps.py` | modify | `SubtaskDrive` frozen, equal by value, its defaults |
| `unlit/modules/runs/application/ports/subtask_driver.py` | create | the `SubtaskDriver` port |
| `tests/fakes/fake_subtask_driver.py` | create | `FakeSubtaskDriver` |
| `tests/modules/runs/application/ports/test_subtask_driver.py` | create | tests `SD1`-`SD3` of the fake against the port |
| `unlit/modules/runs/application/ports/run_records.py` | modify | add `latest_open_checkpoint` |
| `tests/fakes/fake_run_records.py` | modify | `open_checkpoints` keyword and `latest_open_checkpoint` |
| `tests/modules/runs/application/ports/test_run_records.py` | modify | test `RP1` |
| `tests/fakes/fake_runs_board.py` | modify | a `journal` keyword: each `show` journalled, so the lane's board reads sit in the one shared journal the spec's §5.3 asserts on |
| `tests/modules/runs/application/ports/test_runs_board.py` | modify | the board fake's journal |
| `unlit/modules/runs/application/services/lane_service.py` | create | `LaneService.run` |
| `tests/modules/runs/application/services/test_lane_service.py` | create | tests `LS1`-`LS18` |
| `docs/project/engine-test-map/test_orchestrate.md` | modify | the `card 03.5.5.3` rows, names, Added, Findings |

Two additions the spec does not list. `LaneService` takes `recorders: RecorderFactory` as its sixth constructor
argument (see Global Constraints): `xarch check --strict` refuses `StoryRecorderService(...)` called inside a service,
and its `fix:` line asks for the dependency through the constructor. And `FakeRunsBoard` gains an optional `journal` keyword. The spec's §5.3 asks for one
shared journal holding `show s1`, `show S` between the records' writes, and the board fake journals nothing today.
Nothing it accepted before is refused; every existing caller passes no journal and gets a new list.

---

### Task 1: `SubtaskDrive`, what one drive did

**Files:**
- Modify: `unlit/modules/runs/domain/steps.py` (whole file shown below)
- Test: `tests/modules/runs/domain/test_steps.py` (whole file shown below)

**Interfaces:**
- Consumes: nothing.
- Produces: `unlit.modules.runs.domain.steps.SubtaskDrive`, a frozen dataclass:
  `SubtaskDrive(status: Literal["done", "escalated", "stopped"], failed_phase: str | None = None, detail: str | None = None,
  before_phase: str | None = None, resumed_at: str | None = None, results: Mapping[str, object] = <new dict>,
  warnings: tuple[str, ...] = ())`. Positional order is exactly that field order.

- [ ] **Step 1: Write the failing tests**

Replace `tests/modules/runs/domain/test_steps.py` with:

```python
import dataclasses

import pytest

from unlit.modules.runs.domain.steps import SubtaskDrive, SuiteVerdict, TipMerge, WalkEnd


@pytest.mark.parametrize("value, same, field", [
    pytest.param(TipMerge(conflict=True, files=("a.py",), already_merged=False), TipMerge(True, False, ("a.py",)), "conflict",
                 id="a tip merge"),
    pytest.param(SuiteVerdict(kind="failed", detail="red"), SuiteVerdict("failed", "red"), "kind", id="a suite verdict"),
    pytest.param(WalkEnd(status="escalated", failed_phase="resolve", detail="gave up"), WalkEnd("escalated", "resolve", "gave up"),
                 "status", id="a walk end"),
    pytest.param(SubtaskDrive(status="stopped", before_phase="verify", results={"plan": "ok"}, warnings=("w1",)),
                 SubtaskDrive("stopped", None, None, "verify", None, {"plan": "ok"}, ("w1",)), "status", id="a subtask drive"),
])
def test_each_step_value_is_frozen_and_compares_by_value(value, same, field):
    assert value == same
    with pytest.raises(dataclasses.FrozenInstanceError):
        setattr(value, field, None)


def test_the_defaults():
    drive, other = SubtaskDrive("done"), SubtaskDrive("done")
    assert (SuiteVerdict("verified").detail, WalkEnd("done").failed_phase, WalkEnd("done").detail) == ("", None, None)
    assert (drive.failed_phase, drive.detail, drive.before_phase, drive.resumed_at, drive.results, drive.warnings) == (
        None, None, None, None, {}, (),
    )
    assert drive.results is not other.results
```

- [ ] **Step 2: Run the tests to verify they fail**

Run: `uv run pytest tests/modules/runs/domain/test_steps.py -q`
Expected: collection error, `ImportError: cannot import name 'SubtaskDrive'`.

- [ ] **Step 3: Write the implementation**

Replace `unlit/modules/runs/domain/steps.py` with:

```python
from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Literal


@dataclass(frozen=True)
class TipMerge:
    """What merging one tip did: whether git stopped on a conflict, left in progress, whether the tip was already
    merged, and the unmerged `files` in git's order."""

    conflict: bool
    already_merged: bool
    files: tuple[str, ...]


@dataclass(frozen=True)
class SuiteVerdict:
    """A verification suite's verdict: `verified` (passed, or empty and allowed to be skipped), `missing` (empty and not
    allowed; nothing ran) or `failed` (a command failed). `detail` says why for the last two, `""` otherwise."""

    kind: Literal["verified", "missing", "failed"]
    detail: str = ""


@dataclass(frozen=True)
class WalkEnd:
    """How a walk of one subtask ended: `done`, `escalated` or `stopped`; `failed_phase` the phase it ended at and
    `detail` why, each `None` when there is none."""

    status: Literal["done", "escalated", "stopped"]
    failed_phase: str | None = None
    detail: str | None = None


@dataclass(frozen=True)
class SubtaskDrive:
    """What one subtask's drive did. Equal by value.

    `status` is how its walk ended. `failed_phase` and `detail` are the phase an escalation ended at and why;
    `before_phase` the phase a stop parked before; `resumed_at` the phase the walk continued from a checkpoint at, `None`
    for a fresh walk or a declined checkpoint. `results` holds each phase's result by phase name, as the walk left them,
    a new empty mapping per drive when none is given. `warnings` are every warning the drive raised, in order.
    """

    status: Literal["done", "escalated", "stopped"]
    failed_phase: str | None = None
    detail: str | None = None
    before_phase: str | None = None
    resumed_at: str | None = None
    results: Mapping[str, object] = field(default_factory=dict)
    warnings: tuple[str, ...] = ()
```

- [ ] **Step 4: Run the tests to verify they pass**

Run: `uv run pytest tests/modules/runs/domain/test_steps.py -q`
Expected: 5 passed.

- [ ] **Step 5: Run the gates**

Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green.

- [ ] **Step 6: Commit**

```bash
git add unlit/modules/runs/domain/steps.py tests/modules/runs/domain/test_steps.py
git commit -m "feat(runs): SubtaskDrive, what one subtask's drive did"
```

---

### Task 2: the `SubtaskDriver` port and its fake

**Files:**
- Create: `unlit/modules/runs/application/ports/subtask_driver.py`
- Create: `tests/fakes/fake_subtask_driver.py`
- Test: `tests/modules/runs/application/ports/test_subtask_driver.py`

**Interfaces:**
- Consumes: `SubtaskDrive` (Task 1); `Card` (`unlit/modules/runs/domain/published.py`); `SubtaskRun`
  (`domain/models.py`); `RunCheckpoint` (`domain/resume.py`); `StopSignal` (`unlit/kernel/stop.py`).
- Produces:
  - `unlit.modules.runs.application.ports.subtask_driver.SubtaskDriver`, a `Protocol` with one method
    `drive(self, *, card: Card, parent: Card, subtask: SubtaskRun, repo_dir: Path, commands: tuple[str, ...],
    allow_no_verification: bool, stop: StopSignal, resume_from: RunCheckpoint | None) -> SubtaskDrive`.
  - `tests.fakes.fake_subtask_driver.FakeSubtaskDriver(drives: Mapping[str, SubtaskDrive | BaseException] | None = None,
    journal: list[tuple] | None = None, triggers: Mapping[str, str] | None = None)`, attributes `drives`, `journal`,
    `triggers`. Journal entry: `("drive", card.id, parent.id, subtask, repo_dir, commands, allow_no_verification, stop,
    resume_from)`.

- [ ] **Step 1: Check placement**

Run: `uv run xarch where unlit/modules/runs/application/ports/subtask_driver.py` and
`uv run xarch where tests/fakes/fake_subtask_driver.py`
Expected: `application/ports/ in module 'runs'`, tested by
`tests/modules/runs/application/ports/test_subtask_driver.py`; the fake is `kind: fake`. Follow the answer if it differs.

- [ ] **Step 2: Write the failing tests**

Create `tests/modules/runs/application/ports/test_subtask_driver.py`:

```python
from pathlib import Path

import pytest

from tests.fakes.fake_subtask_driver import FakeSubtaskDriver
from tests.modules.runs.builders import a_checkpoint
from unlit.kernel.stop import StopSignal
from unlit.modules.runs.application.ports.subtask_driver import SubtaskDriver
from unlit.modules.runs.domain.models import SubtaskRun
from unlit.modules.runs.domain.published import Card
from unlit.modules.runs.domain.resume import RunCheckpoint
from unlit.modules.runs.domain.steps import SubtaskDrive

REPO = Path("/w/repo")
STORY_CARD = Card(id="S", title="story S", status="in_progress")
ROW = SubtaskRun(card_id="s1", branch="m7/s1", base_branch="m7/a", status="started")
ESCALATED = SubtaskDrive("escalated", "review", "gave up", warnings=("w1",))


def drive(port: SubtaskDriver, card_id: str, stop: StopSignal, resume_from: RunCheckpoint | None = None) -> SubtaskDrive:
    return port.drive(
        card=Card(id=card_id, title=f"subtask {card_id}", status="todo", parent_id="S"), parent=STORY_CARD, subtask=ROW,
        repo_dir=REPO, commands=("pytest",), allow_no_verification=True, stop=stop, resume_from=resume_from,
    )


def test_a_drive_is_journalled_and_answers_the_scripted_drive():
    journal: list[tuple] = [("before",)]
    stop = StopSignal()
    checkpoint = a_checkpoint("s1", 3, "turn", phase="review")
    fake = FakeSubtaskDriver({"s1": ESCALATED}, journal)
    port: SubtaskDriver = fake

    answers = (drive(port, "s1", stop, checkpoint), drive(port, "s2", stop))

    assert answers == (ESCALATED, SubtaskDrive("done"))
    assert answers[0] is ESCALATED
    assert fake.journal is journal
    assert journal == [
        ("before",),
        ("drive", "s1", "S", ROW, REPO, ("pytest",), True, stop, checkpoint),
        ("drive", "s2", "S", ROW, REPO, ("pytest",), True, stop, None),
    ]
    assert (stop.triggered, stop.primary) == (False, None)


@pytest.mark.parametrize("raised", [
    pytest.param(RuntimeError("harness vanished"), id="a RuntimeError"),
    pytest.param(KeyboardInterrupt(), id="a KeyboardInterrupt"),
])
def test_a_scripted_exception_is_raised(raised):
    port = FakeSubtaskDriver({"s1": raised})

    with pytest.raises(type(raised)) as caught:
        drive(port, "s1", StopSignal())

    assert (caught.value is raised, len(port.journal)) == (True, 1)


def test_a_trigger_fires_the_stop_during_the_drive():
    stop, untouched = StopSignal(), StopSignal()
    port = FakeSubtaskDriver({"s1": RuntimeError("raised after the trigger")}, triggers={"s1": "K"})

    with pytest.raises(RuntimeError):
        drive(port, "s1", stop)
    answer = drive(port, "s2", untouched)

    assert (stop.triggered, stop.primary) == (True, "K")
    assert (answer, untouched.triggered, untouched.primary) == (SubtaskDrive("done"), False, None)
```

- [ ] **Step 3: Run the tests to verify they fail**

Run: `uv run pytest tests/modules/runs/application/ports/test_subtask_driver.py -q`
Expected: collection error, `ModuleNotFoundError: No module named 'tests.fakes.fake_subtask_driver'`.

- [ ] **Step 4: Write the port**

Create `unlit/modules/runs/application/ports/subtask_driver.py`:

```python
from pathlib import Path
from typing import Protocol

from unlit.kernel.stop import StopSignal
from unlit.modules.runs.domain.models import SubtaskRun
from unlit.modules.runs.domain.published import Card
from unlit.modules.runs.domain.resume import RunCheckpoint
from unlit.modules.runs.domain.steps import SubtaskDrive


class SubtaskDriver(Protocol):
    """What `runs` needs to drive one subtask of a run through its workflow. A driver is bound to one run (its id, its
    records and its runner) by whoever builds it."""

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
    ) -> SubtaskDrive:
        """Drive `subtask` through its workflow to an end, and say what the drive did.

        `card` is the subtask's card and `parent` its story's, as the board shows them; `subtask` is its started row;
        `stop` is the run's only stop, handed to the walk as it is; `resume_from` is a checkpoint to continue, or `None`
        to start at the first phase. An escalation is `status == "escalated"`, a stop `"stopped"`; the driver catches
        nothing, so any other failure propagates.
        """
        ...
```

- [ ] **Step 5: Write the fake**

Create `tests/fakes/fake_subtask_driver.py`:

```python
from collections.abc import Mapping
from pathlib import Path

from unlit.kernel.stop import StopSignal
from unlit.modules.runs.domain.models import SubtaskRun
from unlit.modules.runs.domain.published import Card
from unlit.modules.runs.domain.resume import RunCheckpoint
from unlit.modules.runs.domain.steps import SubtaskDrive


class FakeSubtaskDriver:
    """`SubtaskDriver` answering each drive from `drives`, keyed by the subtask's card id.

    Each drive first appends `("drive", card.id, parent.id, subtask, repo_dir, commands, allow_no_verification, stop,
    resume_from)` to `journal` (the list given, kept as that very object, else a new list); then, when `card.id` is in
    `triggers`, triggers `stop` for the story `triggers[card.id]`, as another lane's escalation landing during the
    drive; then answers `drives[card.id]`, raising it when it is a `BaseException`, and `SubtaskDrive("done")` when the
    card has no entry.
    """

    def __init__(
        self,
        drives: Mapping[str, SubtaskDrive | BaseException] | None = None,
        journal: list[tuple] | None = None,
        triggers: Mapping[str, str] | None = None,
    ) -> None:
        self.drives: dict[str, SubtaskDrive | BaseException] = dict(drives or {})
        self.journal: list[tuple] = journal if journal is not None else []
        self.triggers: dict[str, str] = dict(triggers or {})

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
    ) -> SubtaskDrive:
        self.journal.append(("drive", card.id, parent.id, subtask, repo_dir, commands, allow_no_verification, stop, resume_from))
        if card.id in self.triggers:
            stop.trigger(self.triggers[card.id])
        answer = self.drives.get(card.id, SubtaskDrive("done"))
        if isinstance(answer, BaseException):
            raise answer
        return answer
```

- [ ] **Step 6: Run the tests to verify they pass**

Run: `uv run pytest tests/modules/runs/application/ports/test_subtask_driver.py -q`
Expected: 4 passed.

- [ ] **Step 7: Run the gates**

Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green. If `xarch check --strict` reports the port as having no user (the dead-code guard), do not loosen
anything: carry on to Task 4 in the same session, whose `LaneService` is its user, and run the gates again there before
committing Tasks 2 to 4 together; say so in the commit message.

- [ ] **Step 8: Commit**

```bash
git add unlit/modules/runs/application/ports/subtask_driver.py tests/fakes/fake_subtask_driver.py \
  tests/modules/runs/application/ports/test_subtask_driver.py
git commit -m "feat(runs): SubtaskDriver, the port a lane drives one subtask through, with its fake"
```

---

### Task 3: the reads the lane makes: `RunRecords.latest_open_checkpoint` and a journalled board `show`

**Files:**
- Modify: `unlit/modules/runs/application/ports/run_records.py` (add one method after `latest_turn_checkpoint`)
- Modify: `tests/fakes/fake_run_records.py` (whole file shown below)
- Modify: `tests/fakes/fake_runs_board.py` (`__init__`, `show` and the class docstring)
- Test: `tests/modules/runs/application/ports/test_run_records.py`, `tests/modules/runs/application/ports/test_runs_board.py`

**Interfaces:**
- Consumes: `RunCheckpoint` (`domain/resume.py`); `a_checkpoint(card_id, seq, reason, *, phase=None, workflow="task",
  digest="task-digest", run_id="r1")` (`tests/modules/runs/builders.py`).
- Produces:
  - `RunRecords.latest_open_checkpoint(self, card_id: str, workflow: str) -> RunCheckpoint | None`.
  - `FakeRunRecords(journal=None, *, runs=None, checkpoints=(), claims=(), open_checkpoints: Mapping[tuple[str, str],
    RunCheckpoint | Exception] | None = None)`; `latest_open_checkpoint` answers `open_checkpoints[(card_id, workflow)]`,
    raises it when it is an exception, `None` when absent; not journalled.
  - `FakeRunsBoard(board: FakeBoardPort | None = None, *, journal: list[tuple] | None = None)`; each `show` first appends
    `("show", card_id, repo_dir)` to `journal`, a refused one too.

- [ ] **Step 1: Write the failing tests**

In `tests/modules/runs/application/ports/test_run_records.py`, add `import pytest` as the second import block line so the
top of the file reads:

```python
from datetime import UTC, datetime
from pathlib import Path

import pytest

from tests.fakes.fake_run_records import FakeRunRecords
```

and append at the end of the file:

```python


def test_the_open_checkpoint_is_answered_per_card_and_workflow():
    task = a_checkpoint("c1", 2, "parked", phase="review")
    integrate = a_checkpoint("c1", 5, "turn", phase="resolve", workflow="integrate")
    failure = RuntimeError("checkpoints table unreadable")
    fake = FakeRunRecords(open_checkpoints={("c1", "task"): task, ("c1", "integrate"): integrate, ("c2", "task"): failure})
    port: RunRecords = fake

    assert (
        port.latest_open_checkpoint("c1", "task"), port.latest_open_checkpoint("c1", "integrate"),
        port.latest_open_checkpoint("c1", "milestone"), port.latest_open_checkpoint("c3", "task"), fake.journal,
    ) == (task, integrate, None, None, [])
    with pytest.raises(RuntimeError) as caught:
        port.latest_open_checkpoint("c2", "task")
    assert caught.value is failure
```

Append at the end of `tests/modules/runs/application/ports/test_runs_board.py`:

```python


def test_each_show_is_journalled_into_a_shared_journal_before_it_is_answered_or_refused():
    journal: list[tuple] = [("before",)]
    fake = FakeRunsBoard(journal=journal)
    fake.board.add_card("Story A", card_id="a")
    fake.failing = {"b"}
    board: RunsBoard = fake

    shown = board.show("a", repo_dir=REPO)
    with pytest.raises(BoardError):
        board.show("b")

    assert (shown.id, fake.journal is journal) == ("a", True)
    assert journal == [("before",), ("show", "a", REPO), ("show", "b", None)]
```

- [ ] **Step 2: Run the tests to verify they fail**

Run: `uv run pytest tests/modules/runs/application/ports/test_run_records.py tests/modules/runs/application/ports/test_runs_board.py -q`
Expected: 2 failed: `TypeError: FakeRunRecords.__init__() got an unexpected keyword argument 'open_checkpoints'` and
`TypeError: FakeRunsBoard.__init__() got an unexpected keyword argument 'journal'`.

- [ ] **Step 3: Add the port method**

In `unlit/modules/runs/application/ports/run_records.py`, insert after the `latest_turn_checkpoint` method (before
`live_claim`):

```python
    def latest_open_checkpoint(self, card_id: str, workflow: str) -> RunCheckpoint | None:
        """The newest open checkpoint of `card_id` saved under `workflow`, across every run of this repository's project.

        The card's newest checkpoint in any run and any workflow decides first: when it is saved `done`, or belongs to a
        canceled run (either spelling), the card is closed and the answer is `None`. Otherwise it is the newest `turn`,
        `parked` or `escalated` checkpoint of `workflow` not belonging to a canceled run, or `None`. Reads only.
        """
        ...
```

- [ ] **Step 4: Extend `FakeRunRecords`**

Replace `tests/fakes/fake_run_records.py` with:

```python
from collections.abc import Iterable, Mapping, Sequence

from unlit.modules.runs.domain.claims import ClaimHolder
from unlit.modules.runs.domain.models import Attempt, Run, StoryRun, SubtaskRun
from unlit.modules.runs.domain.resume import RunCheckpoint


class FakeRunRecords:
    """`RunRecords` in memory: each write appends `("record_story", story)` or `("record_subtask", story_id, subtask)` to
    `journal`, the list given, kept as that very object, else a new list.

    `record_attempt` appends `("record_attempt", story_id, subtask_id, phase_name, attempt)`. Reads append nothing:
    `load_run` answers from `runs`, keyed by run id, `None` for any other id; `latest_checkpoint` answers the
    highest-`seq` checkpoint of the card among `checkpoints`, `latest_turn_checkpoint` the highest-`seq` one whose
    `reason` is `turn`, each `None` when there is none; `latest_open_checkpoint` answers `open_checkpoints[(card_id,
    workflow)]`, raising it when it is an exception, `None` when there is no entry; `live_claim` answers the first key
    of `keys`, in order, held by a holder of `claims` whose `run_id` is not `excluding`, else `None`. Every holder of
    `claims` counts as live.
    """

    def __init__(
        self,
        journal: list[tuple] | None = None,
        *,
        runs: Mapping[str, Run] | None = None,
        checkpoints: Sequence[RunCheckpoint] = (),
        claims: Sequence[ClaimHolder] = (),
        open_checkpoints: Mapping[tuple[str, str], RunCheckpoint | Exception] | None = None,
    ) -> None:
        self.journal: list[tuple] = journal if journal is not None else []
        self.runs: dict[str, Run] = dict(runs or {})
        self.checkpoints: tuple[RunCheckpoint, ...] = tuple(checkpoints)
        self.claims: tuple[ClaimHolder, ...] = tuple(claims)
        self.open_checkpoints: dict[tuple[str, str], RunCheckpoint | Exception] = dict(open_checkpoints or {})

    def record_story(self, story: StoryRun) -> None:
        self.journal.append(("record_story", story))

    def record_subtask(self, story_id: str, subtask: SubtaskRun) -> None:
        self.journal.append(("record_subtask", story_id, subtask))

    def record_attempt(self, story_id: str, subtask_id: str, phase_name: str, attempt: Attempt) -> None:
        self.journal.append(("record_attempt", story_id, subtask_id, phase_name, attempt))

    def load_run(self, run_id: str) -> Run | None:
        return self.runs.get(run_id)

    def latest_checkpoint(self, card_id: str) -> RunCheckpoint | None:
        return highest(each for each in self.checkpoints if each.card_id == card_id)

    def latest_turn_checkpoint(self, card_id: str) -> RunCheckpoint | None:
        return highest(each for each in self.checkpoints if each.card_id == card_id and each.reason == "turn")

    def latest_open_checkpoint(self, card_id: str, workflow: str) -> RunCheckpoint | None:
        found = self.open_checkpoints.get((card_id, workflow))
        if isinstance(found, Exception):
            raise found
        return found

    def live_claim(self, keys: Sequence[str], *, excluding: str | None) -> ClaimHolder | None:
        held: dict[str, ClaimHolder] = {}
        for holder in self.claims:
            if holder.run_id != excluding:
                held.setdefault(holder.key, holder)
        return next((held[key] for key in keys if key in held), None)


def highest(found: Iterable[RunCheckpoint]) -> RunCheckpoint | None:
    return max(found, key=lambda checkpoint: checkpoint.seq, default=None)
```

- [ ] **Step 5: Journal the board fake's `show`**

In `tests/fakes/fake_runs_board.py`, replace the class docstring and `__init__` with:

```python
class FakeRunsBoard:
    """`RunsBoard` over a `FakeBoardPort`, kept as `board`: each operation is the fake board's, each card turned into
    `runs`' `CardNode` (same fields, nested), its `BoardError` re-raised as `runs`' with the same message and
    `error_type`. `board`'s `calls`, `call_dirs` and its seeding read and work as on `FakeBoardPort`.

    Each `show` first appends `("show", card_id, repo_dir)` to `journal` (the list given, kept as that very object, else
    a new list), a refused one too.

    Scripted failures: while `down` is true, every operation raises `BoardError("the board is down")`; a `tree` or
    `show` of a card in `failing` raises `BoardError(f"card {card_id} is failing")`. Each is raised before `board` is
    reached, so nothing is recorded on it.
    """

    def __init__(self, board: FakeBoardPort | None = None, *, journal: list[tuple] | None = None) -> None:
        self.board = board if board is not None else FakeBoardPort()
        self.down = False
        self.failing: set[str] = set()
        self.journal: list[tuple] = journal if journal is not None else []
```

and replace `show` with:

```python
    def show(self, card_id: str, *, repo_dir: Path | None = None) -> Card:
        self.journal.append(("show", card_id, repo_dir))
        self.refuse(card_id)
        try:
            found = self.board.show(card_id, repo_dir=repo_dir)
        except WorkflowBoardError as error:
            raise BoardError(error.message, error_type=error.error_type) from error
        return Card.model_validate(found.model_dump())
```

- [ ] **Step 6: Run the tests to verify they pass**

Run: `uv run pytest tests/modules/runs/application/ports/ tests/modules/runs/application/services/ -q`
Expected: all passed (the existing preflight and census tests build `FakeRunsBoard` without a journal and still pass).

- [ ] **Step 7: Run the gates**

Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green (same note as Task 2, Step 7, should the new port method be reported as having no user).

- [ ] **Step 8: Commit**

```bash
git add unlit/modules/runs/application/ports/run_records.py tests/fakes/fake_run_records.py tests/fakes/fake_runs_board.py \
  tests/modules/runs/application/ports/test_run_records.py tests/modules/runs/application/ports/test_runs_board.py
git commit -m "feat(runs): RunRecords.latest_open_checkpoint, faked, and a journalled board show"
```

---

### Task 4: `LaneService`, the lane on a tip or base root

This task builds the lane without the merged base and without the base-only hand-off (spec §4.4 steps 1, 2, 4, 6-9):
a story with no pending entry answers its tip. Task 5 adds steps 3 and 5 and replaces the whole file.

**Files:**
- Create: `unlit/modules/runs/application/services/lane_service.py`
- Test: `tests/modules/runs/application/services/test_lane_service.py`

**Interfaces:**
- Consumes: `SubtaskDriver`, `FakeSubtaskDriver` (Task 2); `SubtaskDrive` (Task 1);
  `RunRecords.latest_open_checkpoint`, `FakeRunRecords(..., open_checkpoints=...)`, `FakeRunsBoard(journal=...)`
  (Task 3); `StoryRecorderService(records, story_id, level, story_row, subtask_rows)` with `started(*, subtask_id,
  first) -> SubtaskRun`, `subtask_done(subtask_id, tip)`, `stopped(subtask_id, before_phase, *, subtask_row=None)`,
  `escalated(subtask_id, phase, detail, *, subtask_row=None)`, `add_warnings(seq)`, `done()`;
  `remaining_subtasks(story: StoryPlan) -> list[SubtaskPlan]`; `is_continuable(digest, agent, task_digest) -> bool`;
  `CARD_WORKFLOW == "task"`; `BasesService`, `BaseOnlyLaneService`.
- Produces: `unlit.modules.runs.application.services.lane_service.RecorderFactory` (a `Callable` type alias, the shape of
  `StoryRecorderService`'s constructor) and `LaneService(records: RunRecords, board: RunsBoard, bases: BasesService,
  base_only: BaseOnlyLaneService, driver: SubtaskDriver, recorders: RecorderFactory)` with
  `run(story: StoryPlan, *, plan: SupervisorPlan, repo_dir: Path, commands: Sequence[str], allow_no_verification: bool,
  task_digest: str, stop: StopSignal, finished: dict[str, LaneOutcome]) -> str`.

- [ ] **Step 1: Check placement**

Run: `uv run xarch where unlit/modules/runs/application/services/lane_service.py`
Expected: `application/services/ in module 'runs'`, tested by
`tests/modules/runs/application/services/test_lane_service.py`.

- [ ] **Step 2: Write the failing tests**

Create `tests/modules/runs/application/services/test_lane_service.py` (the merged-root constants and the walk helper
are used by Task 5's tests; they are defined now so Task 5 only appends tests):

```python
from collections.abc import Mapping, Sequence
from pathlib import Path

import pytest

from tests.fakes.fake_run_records import FakeRunRecords
from tests.fakes.fake_runs_board import FakeRunsBoard
from tests.fakes.fake_subtask_driver import FakeSubtaskDriver
from tests.fakes.fake_subtask_walker import FakeSubtaskWalker
from tests.fakes.fake_workflow_steps import FakeWorkflowSteps
from tests.modules.runs.builders import a_checkpoint, a_story_plan, a_subtask_plan
from unlit.kernel.stop import StopSignal
from unlit.modules.runs.application.services.base_only_lane_service import BaseOnlyLaneService
from unlit.modules.runs.application.services.bases_service import BasesService
from unlit.modules.runs.application.services.lane_service import LaneService
from unlit.modules.runs.application.services.story_recorder_service import StoryRecorderService
from unlit.modules.runs.domain.errors import BoardError
from unlit.modules.runs.domain.lane import LaneEscalated, LaneOutcome, LaneStopped
from unlit.modules.runs.domain.models import StoryRun, SubtaskRun
from unlit.modules.runs.domain.resume import RunCheckpoint
from unlit.modules.runs.domain.stack import RootPlan
from unlit.modules.runs.domain.steps import SubtaskDrive, SuiteVerdict, TipMerge, WalkEnd
from unlit.modules.runs.domain.supervisor_plan import PlannedStory, SupervisorPlan

REPO = Path("/w/repo")
SUITE = ("uv run pytest",)
TASK_DIGEST = "task-digest-1"
S, J, J0, DONE_STORY, CLOSED_MERGED, OTHER_STORY = "S", "J", "J0", "D", "C", "K"
A, B = "m7/a", "m7/b"
BRANCH, BRANCH0 = "m7/base-j", "m7/base-j0"
WT = Path("/w/repo/.claude/worktrees/m7/base-j")
WT0 = Path("/w/repo/.claude/worktrees/m7/base-j0")
TIP_ROOT = RootPlan(kind="tip", branch=A, blockers=("a",))
ROOT = RootPlan(kind="merged", branch=BRANCH, blockers=("b", "a"))
ROOT0 = RootPlan(kind="merged", branch=BRANCH0, blockers=("a", "b"))
CLOSED_ROOT = RootPlan(kind="merged", branch="m7/base-c", blockers=("a", "b"))
STORY_S = a_story_plan(S, ["a"], "todo", [a_subtask_plan("s1"), a_subtask_plan("s2")])
STORY_J = a_story_plan(J, ["b", "a"], "todo", [a_subtask_plan("j1")])
STORY_J0 = a_story_plan(J0, ["a", "b"], "todo", [])
STORY_D = a_story_plan(DONE_STORY, ["a"], "done", [a_subtask_plan("d1", "done")])
STORY_C = a_story_plan(CLOSED_MERGED, ["a", "b"], "done", [])
S_TIP, J_TIP, J0_TIP, D_TIP, C_TIP = "m7/s2", "m7/j1", "m7/j0-tip", "m7/d1", "m7/c-tip"
S_ROW = StoryRun(card_id=S, title="story S", level=0, status="pending")
S1_ROW = SubtaskRun(card_id="s1", branch="m7/s1", base_branch=A, status="pending")
S2_ROW = SubtaskRun(card_id="s2", branch="m7/s2", base_branch="m7/s1", status="pending")
J_ROW = StoryRun(card_id=J, title="story J", level=1, status="pending")
J1_ROW = SubtaskRun(card_id="j1", branch="m7/j1", base_branch=BRANCH, status="pending")
PLANNED_S = PlannedStory(story=STORY_S, level=0, bases={"s1": A, "s2": "m7/s1"}, tip=S_TIP)
PLANNED_J = PlannedStory(story=STORY_J, level=1, bases={"j1": BRANCH}, tip=J_TIP)
CARDS = {S: ("s1", "s2"), J: ("j1",)}
OTHERS_OUTCOME = LaneOutcome(kind="done", story=OTHER_STORY, level=0)
TURN = a_checkpoint("s1", 4, "turn", phase="review", digest=TASK_DIGEST)
PLAN_CHECKPOINT = "checkpoint 9 of s1"
CLEAN = TipMerge(conflict=False, files=(), already_merged=False)
CONFLICT = TipMerge(conflict=True, files=("src/app.py",), already_merged=False)
DONE = WalkEnd("done")
PARKED = WalkEnd("stopped", None, "stopped before verify")
RED = "verification failed: uv run pytest — exit 1 — 1 failed"
RESOLVER_CHECKPOINT = "checkpoint 7 of base-J"
OTHER_RESOLVER_CHECKPOINT = "checkpoint 3 of base-K"
RESUMED = "the tip it was resolving"
BASES = StoryRun(card_id="bases", title="Merged bases", level=0, status="started")
RESOLVER = SubtaskRun(card_id="base-J", branch=BRANCH, base_branch=B, status="started", worktree_path=WT)
CUT = [("ref_exists", REPO, B), ("ref_exists", REPO, A), ("ensure_worktree", BRANCH, B, WT, REPO)]
MERGE_A = ("merge_tip", REPO, WT, BRANCH, B, A)
VERIFY = ("verify_suite", WT, SUITE, False)
HEAD = ("resolve_ref", WT, "MERGE_HEAD")
CUT0 = [("ref_exists", REPO, A), ("ref_exists", REPO, B), ("ensure_worktree", BRANCH0, A, WT0, REPO)]
MERGE0 = ("merge_tip", REPO, WT0, BRANCH0, A, B)
VERIFY0 = ("verify_suite", WT0, SUITE, False)


def a_plan(*pending: PlannedStory, checkpoints: Mapping[str, object] | None = None, resuming: bool = False) -> SupervisorPlan:
    return SupervisorPlan(
        stories=(STORY_S, STORY_J, STORY_J0, STORY_D, STORY_C),
        levels=tuple((each,) for each in pending),
        roots={S: TIP_ROOT, J: ROOT, J0: ROOT0, DONE_STORY: TIP_ROOT, CLOSED_MERGED: CLOSED_ROOT},
        tips={"a": A, "b": B, S: S_TIP, J: J_TIP, J0: J0_TIP, DONE_STORY: D_TIP, CLOSED_MERGED: C_TIP},
        rows={S: (S_ROW, {"s1": S1_ROW, "s2": S2_ROW}), J: (J_ROW, {"j1": J1_ROW})},
        checkpoints=dict(checkpoints or {}),
        resuming=resuming,
    )


def a_lane(
    *,
    drives: Mapping[str, SubtaskDrive | BaseException] | None = None,
    triggers: Mapping[str, str] | None = None,
    open_checkpoints: Mapping[tuple[str, str], RunCheckpoint | Exception] | None = None,
    failing: Sequence[str] = (),
    refs: Mapping[str, bool] | None = None,
    resolved: Mapping[str, str | None] | None = None,
    ensured: BaseException | None = None,
    merges: Mapping[str, TipMerge] | None = None,
    verdict: SuiteVerdict = SuiteVerdict("verified"),
    ends: Sequence[WalkEnd | Exception] = (),
) -> tuple[LaneService, list[tuple]]:
    journal: list[tuple] = []
    records = FakeRunRecords(journal, open_checkpoints=open_checkpoints)
    board = FakeRunsBoard(journal=journal)
    for story_id, subtask_ids in CARDS.items():
        board.board.add_card(f"story {story_id}", card_id=story_id)
        for subtask_id in subtask_ids:
            board.board.add_card(f"subtask {subtask_id}", card_id=subtask_id, parent_id=story_id)
    board.failing = set(failing)
    steps = FakeWorkflowSteps(
        refs={A: True, B: True} if refs is None else refs, resolved=resolved, ensured=ensured,
        merges={A: CLEAN, B: CLEAN} if merges is None else merges, verdict=verdict, journal=journal,
    )
    bases = BasesService(steps, FakeSubtaskWalker(ends, journal), records)
    driver = FakeSubtaskDriver(drives, journal, triggers)
    return LaneService(records, board, bases, BaseOnlyLaneService(bases, records), driver, StoryRecorderService), journal


def run(lane: LaneService, story, plan: SupervisorPlan, stop: StopSignal, finished: dict[str, LaneOutcome]) -> str:
    return lane.run(
        story, plan=plan, repo_dir=REPO, commands=list(SUITE), allow_no_verification=False, task_digest=TASK_DIGEST,
        stop=stop, finished=finished,
    )


def story_written(row: StoryRun, status: str) -> tuple:
    return ("record_story", row.model_copy(update={"status": status}))


def subtask_written(story_id: str, row: SubtaskRun, status: str) -> tuple:
    return ("record_subtask", story_id, row.model_copy(update={"status": status}))


def started(story_row: StoryRun, row: SubtaskRun, stop: StopSignal, *, first: bool, resume_from: object = None) -> list[tuple]:
    story_id = story_row.card_id
    story = [story_written(story_row, "started")] if first else []
    drive = ("drive", row.card_id, story_id, row.model_copy(update={"status": "started"}), REPO, SUITE, False, stop, resume_from)
    return [("show", row.card_id, REPO), ("show", story_id, REPO), subtask_written(story_id, row, "started"), *story, drive]


def clean(story_row: StoryRun, row: SubtaskRun, stop: StopSignal, *, first: bool, resume_from: object = None) -> list[tuple]:
    return [*started(story_row, row, stop, first=first, resume_from=resume_from), subtask_written(story_row.card_id, row, "done")]


def walk(tip: str, files: Sequence[str], stop: StopSignal, resume_from: object | None = None) -> tuple:
    context = {
        "merge_tip": tip, "conflict_files": list(files), "suite_cmds": list(SUITE), "allow_no_verification": False,
        "caller_provided": False, "provided_verification": None,
    }
    return ("walk_integrate", "bases", RESOLVER, REPO, SUITE, context, stop, resume_from)


def test_a_clean_lane_drives_each_subtask_in_order_and_answers_its_tip():
    lane, journal = a_lane()
    stop = StopSignal()
    finished = {OTHER_STORY: OTHERS_OUTCOME}

    tip = run(lane, STORY_S, a_plan(PLANNED_S), stop, finished)

    assert tip == S_TIP
    assert journal == [
        *clean(S_ROW, S1_ROW, stop, first=True), *clean(S_ROW, S2_ROW, stop, first=False), story_written(S_ROW, "done"),
    ]
    assert finished == {OTHER_STORY: OTHERS_OUTCOME, S: LaneOutcome(kind="done", story=S, level=0, completed=("s1", "s2"))}
    assert finished[OTHER_STORY] is OTHERS_OUTCOME
    assert (stop.triggered, stop.primary) == (False, None)


def test_the_warnings_of_every_drive_ride_on_the_outcome_in_order():
    first = SubtaskDrive("done", warnings=("w1",))
    lane, _ = a_lane(drives={"s1": first, "s2": SubtaskDrive("done", warnings=("w2", "w3"))})
    escalating, _ = a_lane(drives={"s1": first, "s2": SubtaskDrive("escalated", "review", "gave up", warnings=("w2",))})
    finished: dict[str, LaneOutcome] = {}

    run(lane, STORY_S, a_plan(PLANNED_S), StopSignal(), finished)
    with pytest.raises(LaneEscalated) as caught:
        run(escalating, STORY_S, a_plan(PLANNED_S), StopSignal(), {})

    assert finished[S].warnings == ("w1", "w2", "w3")
    assert (caught.value.outcome.warnings, caught.value.outcome.completed) == (("w1", "w2"), ("s1",))


def test_an_escalated_drive_triggers_the_stop_and_escalates_at_its_phase():
    lane, journal = a_lane(drives={"s1": SubtaskDrive("escalated", failed_phase="review", detail="gave up after 3 attempts")})
    stop = StopSignal()
    finished = {OTHER_STORY: OTHERS_OUTCOME}

    with pytest.raises(LaneEscalated) as caught:
        run(lane, STORY_S, a_plan(PLANNED_S), stop, finished)

    assert caught.value.outcome == LaneOutcome(
        kind="escalated", story=S, level=0, subtask="s1", failed_phase="review", detail="gave up after 3 attempts",
    )
    assert journal == [
        *started(S_ROW, S1_ROW, stop, first=True), subtask_written(S, S1_ROW, "escalated"), story_written(S_ROW, "escalated"),
    ]
    assert (stop.triggered, stop.primary) == (True, S)
    assert finished == {OTHER_STORY: OTHERS_OUTCOME}


def test_a_stopped_drive_parks_the_lane_without_triggering_the_stop():
    lane, journal = a_lane(drives={"s1": SubtaskDrive("stopped", before_phase="verify")})
    stop = StopSignal()
    finished = {OTHER_STORY: OTHERS_OUTCOME}

    with pytest.raises(LaneStopped) as caught:
        run(lane, STORY_S, a_plan(PLANNED_S), stop, finished)

    assert caught.value.outcome == LaneOutcome(kind="stopped", story=S, level=0, subtask="s1", before_phase="verify")
    assert journal == [
        *started(S_ROW, S1_ROW, stop, first=True), subtask_written(S, S1_ROW, "stopped"), story_written(S_ROW, "stopped"),
    ]
    assert (stop.triggered, stop.primary) == (False, None)
    assert finished == {OTHER_STORY: OTHERS_OUTCOME}


def test_a_lane_between_subtasks_sees_the_stop_and_never_drives_the_next():
    lane, journal = a_lane(triggers={"s1": OTHER_STORY})
    stop = StopSignal()
    finished = {OTHER_STORY: OTHERS_OUTCOME}

    with pytest.raises(LaneStopped) as caught:
        run(lane, STORY_S, a_plan(PLANNED_S), stop, finished)

    assert caught.value.outcome == LaneOutcome(kind="stopped", story=S, level=0, subtask="s2", completed=("s1",))
    assert caught.value.outcome.before_phase is None
    assert journal == [*clean(S_ROW, S1_ROW, stop, first=True), story_written(S_ROW, "stopped")]
    assert (stop.triggered, stop.primary) == (True, OTHER_STORY)
    assert finished == {OTHER_STORY: OTHERS_OUTCOME}


def test_a_lane_that_finds_the_stop_fired_drives_nothing():
    lane, journal = a_lane()
    stop = StopSignal()
    stop.trigger(OTHER_STORY)
    finished = {OTHER_STORY: OTHERS_OUTCOME}

    with pytest.raises(LaneStopped) as caught:
        run(lane, STORY_S, a_plan(PLANNED_S), stop, finished)

    assert caught.value.outcome == LaneOutcome(kind="stopped", story=S, level=0, subtask="s1")
    assert journal == [story_written(S_ROW, "stopped")]
    assert (stop.triggered, stop.primary) == (True, OTHER_STORY)
    assert finished == {OTHER_STORY: OTHERS_OUTCOME}


@pytest.mark.parametrize("lane_given, error, detail, before, row, completed", [
    pytest.param({"drives": {"s1": RuntimeError("harness vanished")}}, RuntimeError, "RuntimeError: harness vanished",
                 lambda stop: started(S_ROW, S1_ROW, stop, first=True), S1_ROW, (), id="the driver raises"),
    pytest.param({"failing": ["s1"]}, BoardError, "BoardError: card s1 is failing",
                 lambda stop: [("show", "s1", REPO)], S1_ROW, (), id="the subtasks board read fails"),
    pytest.param({"failing": [S]}, BoardError, "BoardError: card S is failing",
                 lambda stop: [("show", "s1", REPO), ("show", S, REPO)], S1_ROW, (), id="the storys board read fails"),
    pytest.param({"open_checkpoints": {("s1", "task"): RuntimeError("checkpoints table unreadable")}}, RuntimeError,
                 "RuntimeError: checkpoints table unreadable", lambda stop: started(S_ROW, S1_ROW, stop, first=True)[:-1],
                 S1_ROW, (), id="the checkpoint read fails"),
    pytest.param({"drives": {"s2": RuntimeError("harness vanished")}}, RuntimeError, "RuntimeError: harness vanished",
                 lambda stop: [*clean(S_ROW, S1_ROW, stop, first=True), *started(S_ROW, S2_ROW, stop, first=False)],
                 S2_ROW, ("s1",), id="the second subtasks driver raises"),
])
def test_any_error_inside_a_subtask_escalates_that_subtask_with_its_type_and_message(
    lane_given, error, detail, before, row, completed,
):
    lane, journal = a_lane(**lane_given)
    stop = StopSignal()
    finished = {OTHER_STORY: OTHERS_OUTCOME}

    with pytest.raises(LaneEscalated) as caught:
        run(lane, STORY_S, a_plan(PLANNED_S), stop, finished)

    assert caught.value.outcome == LaneOutcome(
        kind="escalated", story=S, level=0, subtask=row.card_id, detail=detail, completed=completed,
    )
    assert caught.value.outcome.failed_phase is None
    assert type(caught.value.__cause__) is error
    assert detail == f"{error.__name__}: {caught.value.__cause__}"
    assert journal == [*before(stop), subtask_written(S, row, "escalated"), story_written(S_ROW, "escalated")]
    assert (stop.triggered, stop.primary) == (True, S)
    assert finished == {OTHER_STORY: OTHERS_OUTCOME}


def test_a_keyboard_interrupt_from_the_driver_is_not_swallowed():
    interrupt = KeyboardInterrupt()
    lane, journal = a_lane(drives={"s1": interrupt})
    stop = StopSignal()
    finished = {OTHER_STORY: OTHERS_OUTCOME}

    with pytest.raises(KeyboardInterrupt) as caught:
        run(lane, STORY_S, a_plan(PLANNED_S), stop, finished)

    assert caught.value is interrupt
    assert journal == started(S_ROW, S1_ROW, stop, first=True)
    assert (stop.triggered, stop.primary) == (False, None)
    assert finished == {OTHER_STORY: OTHERS_OUTCOME}


@pytest.mark.parametrize("open_checkpoints, resumed", [
    pytest.param({("s1", "task"): TURN}, TURN, id="a turn under the task digest"),
    pytest.param({("s1", "task"): a_checkpoint("s1", 4, "turn", phase="review", digest="task-digest-0")}, None,
                 id="another digest"),
    pytest.param({("s1", "task"): a_checkpoint("s1", 4, "parked", digest=TASK_DIGEST)}, None, id="no turn left"),
    pytest.param({("s1", "integrate"): a_checkpoint("s1", 4, "turn", phase="resolve", workflow="integrate", digest=TASK_DIGEST)},
                 None, id="only an integrate checkpoint"),
    pytest.param({}, None, id="none"),
])
def test_a_relaunch_continues_a_matching_open_checkpoint_and_starts_the_rest_fresh(open_checkpoints, resumed):
    lane, journal = a_lane(open_checkpoints=open_checkpoints)
    stop = StopSignal()
    finished: dict[str, LaneOutcome] = {}

    tip = run(lane, STORY_S, a_plan(PLANNED_S), stop, finished)

    assert journal == [
        *clean(S_ROW, S1_ROW, stop, first=True, resume_from=resumed), *clean(S_ROW, S2_ROW, stop, first=False),
        story_written(S_ROW, "done"),
    ]
    assert [entry[-1] for entry in journal if entry[0] == "drive"] == [resumed, None]
    assert (tip, finished) == (S_TIP, {S: LaneOutcome(kind="done", story=S, level=0, completed=("s1", "s2"))})


def test_a_resume_hands_on_the_plans_checkpoint_and_never_reads_the_open_one():
    unread = RuntimeError("the open checkpoints are never read on a resume")
    lane, journal = a_lane(open_checkpoints={("s1", "task"): unread, ("s2", "task"): unread})
    stop = StopSignal()
    finished: dict[str, LaneOutcome] = {}

    tip = run(lane, STORY_S, a_plan(PLANNED_S, checkpoints={"s1": PLAN_CHECKPOINT}, resuming=True), stop, finished)

    assert journal == [
        *clean(S_ROW, S1_ROW, stop, first=True, resume_from=PLAN_CHECKPOINT), *clean(S_ROW, S2_ROW, stop, first=False),
        story_written(S_ROW, "done"),
    ]
    assert (tip, finished) == (S_TIP, {S: LaneOutcome(kind="done", story=S, level=0, completed=("s1", "s2"))})
    assert (stop.triggered, stop.primary) == (False, None)


@pytest.mark.parametrize("story, tip", [
    pytest.param(STORY_D, D_TIP, id="a done story on a tip root"),
    pytest.param(STORY_C, C_TIP, id="a closed subtask-less story on a merged root"),
])
def test_a_story_with_nothing_left_answers_its_tip_and_does_nothing(story, tip):
    lane, journal = a_lane()
    stop = StopSignal()
    finished = {OTHER_STORY: OTHERS_OUTCOME}

    answer = run(lane, story, a_plan(PLANNED_S), stop, finished)

    assert (answer, journal) == (tip, [])
    assert (stop.triggered, stop.primary) == (False, None)
    assert finished == {OTHER_STORY: OTHERS_OUTCOME}
```

- [ ] **Step 3: Run the tests to verify they fail**

Run: `uv run pytest tests/modules/runs/application/services/test_lane_service.py -q`
Expected: collection error, `ModuleNotFoundError: No module named 'unlit.modules.runs.application.services.lane_service'`.

- [ ] **Step 4: Write the implementation**

Create `unlit/modules/runs/application/services/lane_service.py`:

```python
from collections.abc import Callable, Mapping, Sequence
from pathlib import Path

from unlit.kernel.stop import StopSignal
from unlit.modules.runs.application.logic.continuable_checkpoint import is_continuable
from unlit.modules.runs.application.logic.story_doneness import remaining_subtasks
from unlit.modules.runs.application.ports.run_records import RunRecords
from unlit.modules.runs.application.ports.runs_board import RunsBoard
from unlit.modules.runs.application.ports.subtask_driver import SubtaskDriver
from unlit.modules.runs.application.services.base_only_lane_service import BaseOnlyLaneService
from unlit.modules.runs.application.services.bases_service import BasesService
from unlit.modules.runs.application.services.story_recorder_service import StoryRecorderService
from unlit.modules.runs.domain.census import StoryPlan, SubtaskPlan
from unlit.modules.runs.domain.lane import LaneEscalated, LaneOutcome, LaneStopped
from unlit.modules.runs.domain.models import StoryRun, SubtaskRun
from unlit.modules.runs.domain.resume import CARD_WORKFLOW, RunCheckpoint
from unlit.modules.runs.domain.supervisor_plan import SupervisorPlan

RecorderFactory = Callable[[RunRecords, str, int | None, StoryRun | None, Mapping[str, SubtaskRun]], StoryRecorderService]
"""Builds one story's recorder from its records, story id, level, story row and subtask rows, as `StoryRecorderService`
does."""


class LaneService:
    """One story's lane: it drives the story's remaining subtasks in order through `driver` and answers the story's tip.

    Every row the lane writes and every outcome it builds go through one recorder per call, built by `recorders` over
    `records`. The lane is synchronous and takes no concurrency slot: the caller holds one around `run` when it needs one. Construction
    does nothing.
    """

    def __init__(
        self,
        records: RunRecords,
        board: RunsBoard,
        bases: BasesService,
        base_only: BaseOnlyLaneService,
        driver: SubtaskDriver,
        recorders: RecorderFactory,
    ) -> None:
        self._records = records
        self._board = board
        self._bases = bases
        self._base_only = base_only
        self._driver = driver
        self._recorders = recorders

    def run(
        self,
        story: StoryPlan,
        *,
        plan: SupervisorPlan,
        repo_dir: Path,
        commands: Sequence[str],
        allow_no_verification: bool,
        task_digest: str,
        stop: StopSignal,
        finished: dict[str, LaneOutcome],
    ) -> str:
        """Run the lane of `story` under `plan` and answer the branch its stack ends on.

        A story with no entry in `plan.planned` answers `plan.tips[story.id]` with nothing read, written or driven.
        Otherwise, for each remaining subtask in order: a stop already triggered raises `LaneStopped` at that subtask,
        nothing more read or driven and the stop not triggered again; the subtask's card and its story's card are read
        from `board`, the subtask is recorded `started` (the story too, on the first), and it is driven with `commands`
        as a tuple and `stop` as it is. The checkpoint handed on is `plan.checkpoints[subtask id]` on a resume
        (`plan.resuming`); on any other run it is the subtask's newest open `task` checkpoint when it was saved under
        `task_digest` and still holds a turn, else `None`. The drive's warnings are kept whatever its status. A
        `stopped` drive raises `LaneStopped` before the phase it names, the stop left as it was; an `escalated` drive
        triggers the stop for the story, then raises `LaneEscalated` at its phase with its detail.

        Any other `Exception` triggers the stop for the story, then raises `LaneEscalated`, chained from it, with no
        phase and the detail `<type name>: <message>`, writing the planned row of the subtask in hand `escalated` when
        there is one. A `LaneEscalated` or `LaneStopped` is never wrapped; a `BaseException` that is not an `Exception`
        propagates untouched, nothing more written and the stop left as it was. Every outcome carries the subtasks
        completed and the warnings kept before it, in order, and the story's planned level. Only a lane that drove every
        remaining subtask writes `finished[story.id]`, the `done` outcome, and answers the planned tip; every other key
        of `finished` is left as it was.
        """
        planned = plan.planned.get(story.id)
        suite = tuple(commands)
        if planned is None:
            return plan.tips[story.id]
        story_row, subtask_rows = plan.rows[story.id]
        recorder = self._recorders(self._records, story.id, planned.level, story_row, subtask_rows)
        remaining = remaining_subtasks(planned.story)
        current: SubtaskPlan | None = None
        try:
            for position, subtask in enumerate(remaining):
                current = subtask
                self._run_subtask(
                    recorder, story.id, subtask, position == 0, plan=plan, repo_dir=repo_dir, commands=suite,
                    allow_no_verification=allow_no_verification, task_digest=task_digest, stop=stop,
                )
            outcome = recorder.done()
        except (LaneEscalated, LaneStopped):
            raise
        except Exception as error:
            stop.trigger(story.id)
            raise LaneEscalated(
                recorder.escalated(
                    None if current is None else current.id,
                    None,
                    f"{type(error).__name__}: {error}",
                    subtask_row=None if current is None else "planned",
                )
            ) from error
        finished[story.id] = outcome
        return planned.tip

    def _run_subtask(
        self,
        recorder: StoryRecorderService,
        story_id: str,
        subtask: SubtaskPlan,
        first: bool,
        *,
        plan: SupervisorPlan,
        repo_dir: Path,
        commands: tuple[str, ...],
        allow_no_verification: bool,
        task_digest: str,
        stop: StopSignal,
    ) -> None:
        if stop.triggered:
            raise LaneStopped(recorder.stopped(subtask.id, None))
        card = self._board.show(subtask.id, repo_dir=repo_dir)
        parent = self._board.show(story_id, repo_dir=repo_dir)
        row = recorder.started(subtask_id=subtask.id, first=first)
        checkpoint = plan.checkpoints.get(subtask.id) if plan.resuming else self._open_checkpoint(subtask.id, task_digest)
        result = self._driver.drive(
            card=card, parent=parent, subtask=row, repo_dir=repo_dir, commands=commands,
            allow_no_verification=allow_no_verification, stop=stop, resume_from=checkpoint,
        )
        recorder.add_warnings(result.warnings)
        if result.status == "stopped":
            raise LaneStopped(recorder.stopped(subtask.id, result.before_phase, subtask_row="started"))
        if result.status == "escalated":
            stop.trigger(story_id)
            raise LaneEscalated(recorder.escalated(subtask.id, result.failed_phase, result.detail, subtask_row="started"))
        recorder.subtask_done(subtask.id, row.branch)

    def _open_checkpoint(self, card_id: str, task_digest: str) -> RunCheckpoint | None:
        found = self._records.latest_open_checkpoint(card_id, CARD_WORKFLOW)
        if found is not None and is_continuable(found.digest, found.agent, task_digest):
            return found
        return None
```

- [ ] **Step 5: Run the tests to verify they pass**

Run: `uv run pytest tests/modules/runs/application/services/test_lane_service.py -q`
Expected: 20 passed (tests 1-6, 8, 10: one each; test 7: five rows; test 9: five rows; test 17: two rows).

- [ ] **Step 6: Run the gates**

Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green. Fix any violation by its `fix:` line; never loosen the profile.

- [ ] **Step 7: Commit**

```bash
git add unlit/modules/runs/application/services/lane_service.py tests/modules/runs/application/services/test_lane_service.py
git commit -m "feat(runs): LaneService, one story's lane over its remaining subtasks"
```

---

### Task 5: the merged base and the base-only hand-off

Adds spec §4.4 step 1's merged tips, step 3 (the base-only lane) and step 5 (the merged base) to `LaneService`.

**Files:**
- Modify: `unlit/modules/runs/application/services/lane_service.py` (whole file shown below)
- Test: `tests/modules/runs/application/services/test_lane_service.py` (import line and appended tests)

**Interfaces:**
- Consumes: Task 4's `LaneService` and test helpers (`a_lane`, `a_plan`, `run`, `story_written`, `subtask_written`,
  `started`, `clean`, `walk`, constants `CUT`, `MERGE_A`, `VERIFY`, `HEAD`, `CUT0`, `MERGE0`, `VERIFY0`, `BASES`,
  `RESOLVER`, `ROOT`, `ROOT0`); `BasesService.build(root, tips, *, repo_dir, commands, allow_no_verification, story_id,
  stop, resume_from=None)` raising `BaseFailed(detail, stopped=...)`; `BaseOnlyLaneService.run(story, root_plan, tips, *,
  plan, repo_dir, commands, allow_no_verification, stop, finished) -> str`; `builds_a_base_alone(story, root_plan) ->
  bool`; `resolver_card_id(story_id) -> str` (`"base-<story_id>"`).
- Produces: `LaneService.run` with the final contract of spec §4.4.

- [ ] **Step 1: Write the failing tests**

In `tests/modules/runs/application/services/test_lane_service.py`, change the errors import line to:

```python
from unlit.modules.runs.domain.errors import BaseFailed, BoardError, WorkflowStepError
```

and append at the end of the file:

```python


@pytest.mark.parametrize("checkpoints, resumed", [
    pytest.param({}, False, id="no resolver checkpoint"),
    pytest.param({"base-J": RESOLVER_CHECKPOINT, "base-K": OTHER_RESOLVER_CHECKPOINT}, True, id="the storys resolver checkpoint"),
    pytest.param({"base-K": OTHER_RESOLVER_CHECKPOINT}, False, id="only another cards resolver checkpoint"),
])
def test_a_merged_story_builds_its_base_from_the_blockers_tips_before_its_first_subtask(checkpoints, resumed):
    lane, journal = a_lane(resolved={"MERGE_HEAD": None}, ends=[DONE])
    stop = StopSignal()
    finished = {OTHER_STORY: OTHERS_OUTCOME}

    tip = run(lane, STORY_J, a_plan(PLANNED_J, checkpoints=checkpoints), stop, finished)

    resume = [HEAD, ("record_story", BASES), ("record_subtask", "bases", RESOLVER), walk(RESUMED, (), stop, RESOLVER_CHECKPOINT)]
    assert journal == [
        *CUT, *(resume if resumed else []), MERGE_A, VERIFY, *clean(J_ROW, J1_ROW, stop, first=True),
        story_written(J_ROW, "done"),
    ]
    assert all(entry[-1] != OTHER_RESOLVER_CHECKPOINT for entry in journal if entry[0] == "walk_integrate")
    assert tip == J_TIP
    assert finished == {
        OTHER_STORY: OTHERS_OUTCOME, J: LaneOutcome(kind="done", story=J, level=1, completed=("j1",), base=ROOT),
    }
    assert (stop.triggered, stop.primary) == (False, None)


def test_a_merged_lane_that_finds_the_stop_fired_never_builds_its_base():
    lane, journal = a_lane()
    stop = StopSignal()
    stop.trigger(OTHER_STORY)
    finished = {OTHER_STORY: OTHERS_OUTCOME}

    with pytest.raises(LaneStopped) as caught:
        run(lane, STORY_J, a_plan(PLANNED_J), stop, finished)

    assert caught.value.outcome == LaneOutcome(kind="stopped", story=J, level=1, subtask="j1")
    assert caught.value.outcome.base is None
    assert journal == [story_written(J_ROW, "stopped")]
    assert (stop.triggered, stop.primary) == (True, OTHER_STORY)
    assert finished == {OTHER_STORY: OTHERS_OUTCOME}


@pytest.mark.parametrize("lane_given, detail, before", [
    pytest.param({"refs": {A: False, B: True}},
                 "cannot build the merged base m7/base-j: blocker tip m7/a does not exist in /w/repo",
                 [("ref_exists", REPO, B), ("ref_exists", REPO, A)], id="a missing tip"),
    pytest.param({"verdict": SuiteVerdict("failed", RED)}, f"the merged base m7/base-j failed its verification in {WT}: {RED}",
                 [*CUT, MERGE_A, VERIFY], id="a red suite"),
])
def test_a_failed_base_escalates_the_story_at_base(lane_given, detail, before):
    lane, journal = a_lane(**lane_given)
    stop = StopSignal()
    finished = {OTHER_STORY: OTHERS_OUTCOME}

    with pytest.raises(LaneEscalated) as caught:
        run(lane, STORY_J, a_plan(PLANNED_J), stop, finished)

    assert caught.value.outcome == LaneOutcome(kind="escalated", story=J, level=1, failed_phase="base", detail=detail)
    assert (caught.value.outcome.subtask, caught.value.outcome.base) == (None, None)
    cause = caught.value.__cause__
    assert isinstance(cause, BaseFailed)
    assert (cause.detail, cause.stopped) == (detail, False)
    assert journal == [*before, story_written(J_ROW, "escalated")]
    assert (stop.triggered, stop.primary) == (True, J)
    assert finished == {OTHER_STORY: OTHERS_OUTCOME}


def test_a_base_whose_resolver_was_stopped_ends_stopped_not_escalated():
    lane, journal = a_lane(merges={A: CONFLICT}, ends=[PARKED])
    stop = StopSignal()
    finished = {OTHER_STORY: OTHERS_OUTCOME}

    with pytest.raises(LaneStopped) as caught:
        run(lane, STORY_J, a_plan(PLANNED_J), stop, finished)

    assert caught.value.outcome == LaneOutcome(kind="stopped", story=J, level=1)
    cause = caught.value.__cause__
    assert isinstance(cause, BaseFailed)
    assert cause.stopped is True
    assert journal == [
        *CUT, MERGE_A, ("record_story", BASES), ("record_subtask", "bases", RESOLVER), walk(A, CONFLICT.files, stop),
        story_written(J_ROW, "stopped"),
    ]
    assert (stop.triggered, stop.primary) == (False, None)
    assert finished == {OTHER_STORY: OTHERS_OUTCOME}


def test_any_other_error_from_the_base_is_a_lane_escalation_with_no_subtask():
    lane, journal = a_lane(ensured=WorkflowStepError("git fell over"))
    stop = StopSignal()
    finished = {OTHER_STORY: OTHERS_OUTCOME}

    with pytest.raises(LaneEscalated) as caught:
        run(lane, STORY_J, a_plan(PLANNED_J), stop, finished)

    assert caught.value.outcome == LaneOutcome(kind="escalated", story=J, level=1, detail="WorkflowStepError: git fell over")
    assert (caught.value.outcome.subtask, caught.value.outcome.failed_phase) == (None, None)
    assert type(caught.value.__cause__) is WorkflowStepError
    assert journal == [*CUT, story_written(J_ROW, "escalated")]
    assert (stop.triggered, stop.primary) == (True, J)
    assert finished == {OTHER_STORY: OTHERS_OUTCOME}


def test_an_escalation_after_the_base_keeps_the_base_on_its_outcome():
    lane, journal = a_lane(drives={"j1": SubtaskDrive("escalated", "verify", "red suite")})
    stop = StopSignal()
    finished = {OTHER_STORY: OTHERS_OUTCOME}

    with pytest.raises(LaneEscalated) as caught:
        run(lane, STORY_J, a_plan(PLANNED_J), stop, finished)

    assert caught.value.outcome == LaneOutcome(
        kind="escalated", story=J, level=1, subtask="j1", failed_phase="verify", detail="red suite", base=ROOT,
    )
    assert journal == [
        *CUT, MERGE_A, VERIFY, *started(J_ROW, J1_ROW, stop, first=True), subtask_written(J, J1_ROW, "escalated"),
        story_written(J_ROW, "escalated"),
    ]
    assert (stop.triggered, stop.primary) == (True, J)
    assert finished == {OTHER_STORY: OTHERS_OUTCOME}


def test_an_open_subtask_less_merged_story_runs_the_base_only_lane():
    lane, journal = a_lane()
    failing, _ = a_lane(verdict=SuiteVerdict("failed", RED))
    stop = StopSignal()
    finished = {OTHER_STORY: OTHERS_OUTCOME}

    tip = run(lane, STORY_J0, a_plan(PLANNED_S), stop, finished)
    with pytest.raises(LaneEscalated) as caught:
        run(failing, STORY_J0, a_plan(PLANNED_S), StopSignal(), {})

    assert tip == J0_TIP
    assert journal == [*CUT0, MERGE0, VERIFY0]
    assert finished == {OTHER_STORY: OTHERS_OUTCOME, J0: LaneOutcome(kind="done", story=J0, level=None, base=ROOT0)}
    assert caught.value.outcome == LaneOutcome(
        kind="escalated", story=J0, level=None, failed_phase="base",
        detail=f"the merged base {BRANCH0} failed its verification in {WT0}: {RED}",
    )
    assert (stop.triggered, stop.primary) == (False, None)
```

- [ ] **Step 2: Run the tests to verify they fail**

Run: `uv run pytest tests/modules/runs/application/services/test_lane_service.py -q`
Expected: the new merged-root tests fail on their journal or `pytest.raises` (no base is built yet, and `J0` answers its
tip with nothing built). `test_a_merged_lane_that_finds_the_stop_fired_never_builds_its_base` may already pass: the
subtask loop's stop check gives the same answer; it pins the order once the base exists. The 20 Task 4 tests still pass.

- [ ] **Step 3: Write the implementation**

Replace `unlit/modules/runs/application/services/lane_service.py` with:

```python
from collections.abc import Callable, Mapping, Sequence
from pathlib import Path

from unlit.kernel.stop import StopSignal
from unlit.modules.runs.application.logic.builds_a_base_alone import builds_a_base_alone
from unlit.modules.runs.application.logic.continuable_checkpoint import is_continuable
from unlit.modules.runs.application.logic.merged_base import resolver_card_id
from unlit.modules.runs.application.logic.story_doneness import remaining_subtasks
from unlit.modules.runs.application.ports.run_records import RunRecords
from unlit.modules.runs.application.ports.runs_board import RunsBoard
from unlit.modules.runs.application.ports.subtask_driver import SubtaskDriver
from unlit.modules.runs.application.services.base_only_lane_service import BaseOnlyLaneService
from unlit.modules.runs.application.services.bases_service import BasesService
from unlit.modules.runs.application.services.story_recorder_service import StoryRecorderService
from unlit.modules.runs.domain.census import StoryPlan, SubtaskPlan
from unlit.modules.runs.domain.errors import BaseFailed
from unlit.modules.runs.domain.lane import LaneEscalated, LaneOutcome, LaneStopped
from unlit.modules.runs.domain.models import StoryRun, SubtaskRun
from unlit.modules.runs.domain.resume import CARD_WORKFLOW, RunCheckpoint
from unlit.modules.runs.domain.stack import RootPlan
from unlit.modules.runs.domain.supervisor_plan import SupervisorPlan

RecorderFactory = Callable[[RunRecords, str, int | None, StoryRun | None, Mapping[str, SubtaskRun]], StoryRecorderService]
"""Builds one story's recorder from its records, story id, level, story row and subtask rows, as `StoryRecorderService`
does."""


class LaneService:
    """One story's lane: it drives the story's remaining subtasks in order through `driver`, building the story's merged
    base through `bases` first when its root is `merged`, and answers the story's tip.

    A story the plan holds no pending entry for runs no lane of its own: it answers its tip, or, when it must still
    build its merged base alone, is handed to `base_only`. Every row the lane writes and every outcome it builds go
    through one recorder per call, built by `recorders` over `records`. The lane is synchronous and takes no concurrency
    slot: the caller holds one around `run` when it needs one, the paths that run no lane included. Construction does nothing.
    """

    def __init__(
        self,
        records: RunRecords,
        board: RunsBoard,
        bases: BasesService,
        base_only: BaseOnlyLaneService,
        driver: SubtaskDriver,
        recorders: RecorderFactory,
    ) -> None:
        self._records = records
        self._board = board
        self._bases = bases
        self._base_only = base_only
        self._driver = driver
        self._recorders = recorders

    def run(
        self,
        story: StoryPlan,
        *,
        plan: SupervisorPlan,
        repo_dir: Path,
        commands: Sequence[str],
        allow_no_verification: bool,
        task_digest: str,
        stop: StopSignal,
        finished: dict[str, LaneOutcome],
    ) -> str:
        """Run the lane of `story` under `plan` and answer the branch its stack ends on.

        `plan.roots[story.id]` and, on a merged root, `plan.tips` of every blocker, in `blockers` order, are read first;
        a missing one raises `KeyError` before anything is written. A story with no entry in `plan.planned` answers
        `plan.tips[story.id]` with nothing read, written or driven, unless it must build its merged base alone: then
        `base_only` runs it, and its answer and its exceptions are this call's. Otherwise `plan.rows[story.id]` is read,
        a missing entry raising `KeyError`, and `commands` reaches every callee as a tuple.

        On a merged root the base is built from the blockers' tips before the first subtask, its resolver continuing
        from `plan.checkpoints[base-<story id>]` when the plan holds one; once built, every outcome carries the root as
        its base. A failed base triggers the stop for the story, then raises `LaneEscalated` with no subtask,
        `failed_phase="base"` and the failure's detail; a base whose resolver a stop parked raises `LaneStopped` with no
        subtask, the stop left as it was.

        Before the base and before each subtask, a stop already triggered raises `LaneStopped` at that subtask (the
        first remaining one, for the base), nothing more built, read or driven and the stop not triggered again. For
        each remaining subtask in order, its card and its story's card are read from `board`, the subtask is recorded
        `started` (the story too, on the first), and it is driven with `stop` as it is. The checkpoint handed on is
        `plan.checkpoints[subtask id]` on a resume (`plan.resuming`); on any other run it is the subtask's newest open
        `task` checkpoint when it was saved under `task_digest` and still holds a turn, else `None`. The drive's
        warnings are kept whatever its status. A `stopped` drive raises `LaneStopped` before the phase it names, the
        stop left as it was; an `escalated` drive triggers the stop for the story, then raises `LaneEscalated` at its
        phase with its detail.

        Any other `Exception` triggers the stop for the story, then raises `LaneEscalated` with no phase and the detail
        `<type name>: <message>`, writing the planned row of the subtask in hand `escalated` when there is one. A
        `LaneEscalated` or `LaneStopped` is never wrapped; a `BaseException` that is not an `Exception` propagates
        untouched, nothing more written and the stop left as it was. Every lane exception raised for an error is
        chained from it. Every outcome carries the subtasks completed and the warnings kept before it, in order, and the
        story's planned level. Only a lane that drove every remaining subtask writes `finished[story.id]`, the `done`
        outcome, and answers the planned tip; every other key of `finished` is left as it was.
        """
        root_plan = plan.roots[story.id]
        planned = plan.planned.get(story.id)
        tips = [plan.tips[blocker] for blocker in root_plan.blockers] if root_plan.kind == "merged" else []
        suite = tuple(commands)
        if planned is None:
            if not builds_a_base_alone(story, root_plan):
                return plan.tips[story.id]
            return self._base_only.run(
                story, root_plan, tips, plan=plan, repo_dir=repo_dir, commands=suite,
                allow_no_verification=allow_no_verification, stop=stop, finished=finished,
            )
        story_row, subtask_rows = plan.rows[story.id]
        recorder = self._recorders(self._records, story.id, planned.level, story_row, subtask_rows)
        remaining = remaining_subtasks(planned.story)
        current: SubtaskPlan | None = None
        try:
            if root_plan.kind == "merged":
                self._build_base(
                    recorder, story.id, root_plan, tips, remaining, plan=plan, repo_dir=repo_dir, commands=suite,
                    allow_no_verification=allow_no_verification, stop=stop,
                )
            for position, subtask in enumerate(remaining):
                current = subtask
                self._run_subtask(
                    recorder, story.id, subtask, position == 0, plan=plan, repo_dir=repo_dir, commands=suite,
                    allow_no_verification=allow_no_verification, task_digest=task_digest, stop=stop,
                )
            outcome = recorder.done()
        except (LaneEscalated, LaneStopped):
            raise
        except Exception as error:
            stop.trigger(story.id)
            raise LaneEscalated(
                recorder.escalated(
                    None if current is None else current.id,
                    None,
                    f"{type(error).__name__}: {error}",
                    subtask_row=None if current is None else "planned",
                )
            ) from error
        finished[story.id] = outcome
        return planned.tip

    def _build_base(
        self,
        recorder: StoryRecorderService,
        story_id: str,
        root_plan: RootPlan,
        tips: Sequence[str],
        remaining: Sequence[SubtaskPlan],
        *,
        plan: SupervisorPlan,
        repo_dir: Path,
        commands: tuple[str, ...],
        allow_no_verification: bool,
        stop: StopSignal,
    ) -> None:
        if stop.triggered:
            raise LaneStopped(recorder.stopped(remaining[0].id, None))
        try:
            self._bases.build(
                root_plan,
                tips,
                repo_dir=repo_dir,
                commands=commands,
                allow_no_verification=allow_no_verification,
                story_id=story_id,
                stop=stop,
                resume_from=plan.checkpoints.get(resolver_card_id(story_id)),
            )
        except BaseFailed as error:
            if error.stopped:
                raise LaneStopped(recorder.stopped(None, None)) from error
            stop.trigger(story_id)
            raise LaneEscalated(recorder.escalated(None, "base", error.detail)) from error
        recorder.base_built(root_plan)

    def _run_subtask(
        self,
        recorder: StoryRecorderService,
        story_id: str,
        subtask: SubtaskPlan,
        first: bool,
        *,
        plan: SupervisorPlan,
        repo_dir: Path,
        commands: tuple[str, ...],
        allow_no_verification: bool,
        task_digest: str,
        stop: StopSignal,
    ) -> None:
        if stop.triggered:
            raise LaneStopped(recorder.stopped(subtask.id, None))
        card = self._board.show(subtask.id, repo_dir=repo_dir)
        parent = self._board.show(story_id, repo_dir=repo_dir)
        row = recorder.started(subtask_id=subtask.id, first=first)
        checkpoint = plan.checkpoints.get(subtask.id) if plan.resuming else self._open_checkpoint(subtask.id, task_digest)
        result = self._driver.drive(
            card=card, parent=parent, subtask=row, repo_dir=repo_dir, commands=commands,
            allow_no_verification=allow_no_verification, stop=stop, resume_from=checkpoint,
        )
        recorder.add_warnings(result.warnings)
        if result.status == "stopped":
            raise LaneStopped(recorder.stopped(subtask.id, result.before_phase, subtask_row="started"))
        if result.status == "escalated":
            stop.trigger(story_id)
            raise LaneEscalated(recorder.escalated(subtask.id, result.failed_phase, result.detail, subtask_row="started"))
        recorder.subtask_done(subtask.id, row.branch)

    def _open_checkpoint(self, card_id: str, task_digest: str) -> RunCheckpoint | None:
        found = self._records.latest_open_checkpoint(card_id, CARD_WORKFLOW)
        if found is not None and is_continuable(found.digest, found.agent, task_digest):
            return found
        return None
```

- [ ] **Step 4: Run the tests to verify they pass**

Run: `uv run pytest tests/modules/runs/application/services/test_lane_service.py -q`
Expected: 30 passed (20 from Task 4; test 11: three rows; tests 12, 14, 15, 16, 18: one each; test 13: two rows).

- [ ] **Step 5: Run the gates**

Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green.

- [ ] **Step 6: Commit**

```bash
git add unlit/modules/runs/application/services/lane_service.py tests/modules/runs/application/services/test_lane_service.py
git commit -m "feat(runs): the lane builds a merged base first and hands a subtask-less story to the base-only lane"
```

---

### Task 6: the test map

**Files:**
- Modify: `docs/project/engine-test-map/test_orchestrate.md`

**Interfaces:**
- Consumes: the test names of Tasks 2-5 exactly as written above.
- Produces: no `card 03.5.5.3` left in the map; the two meta-tests green.

One deviation from the spec's wording: the spec's §7 closes Finding 37 with `` `the replay` ``, which
`tests/architecture/test_findings_name_their_closing.py` does not accept (its closings are a card id, a link to
`engine-deviations.md`, `Milestone 3/4/5…`, `Milestone N, the maintainer's call` or `None, by design`). The replay is
milestone 5's, so Finding 37 ends `Milestone 5: the replay.`, which the meta-test accepts. The rows of `t:3964`,
`t:4168`, `t:4226` and `t:4281` keep their `BO` test beside the new `LS` test, since the base-only half stays proved
there.

- [ ] **Step 1: Abbreviations**

Replace

```
`tests/modules/runs/application/logic/test_builds_a_base_alone.py`, `BO` is
`tests/modules/runs/application/services/test_base_only_lane_service.py`.
```

with

```
`tests/modules/runs/application/logic/test_builds_a_base_alone.py`, `BO` is
`tests/modules/runs/application/services/test_base_only_lane_service.py`, `LS` is
`tests/modules/runs/application/services/test_lane_service.py`, `SD` is
`tests/modules/runs/application/ports/test_subtask_driver.py`.
```

- [ ] **Step 2: Findings**

Replace Finding 3 (the three lines starting `3. \`Driver\` (the keyword signature`) with:

```
3. `Driver` is `SubtaskDriver` (`runs/application/ports/subtask_driver.py`), a port of `runs` answering `runs`' own
   `SubtaskDrive`: the store, the run id and the runner are the driver's binding, not parameters, and `commands` is a
   tuple. Closed by card `008d8ced`.
```

Replace Finding 32 (the three lines starting `32. The base-only lane posts no base-failed comment`) with:

```
32. Neither lane posts a comment (base failed, escalated, done), and no escalation carries a flush warning: the
    composers and the outbox (cards `96279f00`, `bf93cdf1`, story S2) are not in story S5's base. The milestone engine,
    after both, wires them into `LaneService` and `BaseOnlyLaneService`, keyed by the run id and the lease token.
    Closed by card `75120e02`.
```

Replace Finding 33 (the three lines starting `33. The base-only lane is synchronous`) with:

```
33. The base-only lane and the lane are synchronous, as `BasesService.build` is, and take no slot: the caller holds
    the slot around the whole call, the nothing-left and base-only paths included, so every stop check made after
    taking the slot is made on entry. That the graph holds a slot around each lane is the graph's to prove. Closed by
    card `2fe248df`.
```

After Finding 34, append:

```
35. `SubtaskDriver` has a fake and no adapter: the drive over `workflow`'s walk (the board marks, the runner,
    `SubtaskSummary` mapped onto `SubtaskDrive`) is the card run's. Closed by card `0a562e16`.
36. `RunRecords.latest_open_checkpoint` has a fake and no adapter: the closed-card rule (newest row `done` or in a
    canceled run) and the across-runs read are `runstore`'s (`test_checkpoints.md`) and the adapter's. Closed by card
    `67fd98f3`.
37. A real agent finishing its phase and parking before the next on a pause (`t:5724`) is the walk's, and is proved
    end to end only by the replay. Milestone 5: the replay.
```

Finding 30 stays as written.

- [ ] **Step 3: Where each name went**

After the row that starts `` | `base_only_lane` (1051) ``, insert:

```
| `Driver` (371) | one subtask's drive, the seam a lane calls | `runs/application/ports/subtask_driver.py`: `SubtaskDriver`; its answer `runs/domain/steps.py`: `SubtaskDrive` (Finding 35) |
| `lane` (1125) | one story's lane | `runs/application/services/lane_service.py`: `LaneService.run`; its recorder is built through the `recorders` factory the service is given (Findings 32, 33) |
| `runs.continuable_checkpoint` | a relaunch's checkpoint choice | `RunRecords.latest_open_checkpoint` then `is_continuable`, inside `LaneService.run` (Finding 36) |
```

Under `Not built here:`, delete the line ``- `Driver` (371): card `008d8ced` (Finding 3).``

- [ ] **Step 4: The rows of the Tests table**

Replace each of these rows, matched by the `am` test in its first cell, with the line given (whole line):

```
| `test_the_driver_protocol_mirrors_drive_subtask_async:1693` | reshaped | `SD::test_a_drive_is_journalled_and_answers_the_scripted_drive` | the port is `runs`' own; that the adapter over the card run's drive fits it is card 03.5.6.1's (Finding 35) |
| `test_a_driver_that_raises_is_recorded_as_an_escalation:2093` | reshaped | `LS::test_any_error_inside_a_subtask_escalates_that_subtask_with_its_type_and_message` | row `the driver raises`; B never started is the graph's (Finding 34) |
| `test_a_keyboard_interrupt_from_the_driver_is_not_swallowed:2117` | reshaped | `LS::test_a_keyboard_interrupt_from_the_driver_is_not_swallowed` | the interrupt propagates as it is, the stop untouched |
| `test_a_board_read_that_fails_inside_a_lane_is_an_escalation_of_that_subtask:2316` | reshaped | `LS::test_any_error_inside_a_subtask_escalates_that_subtask_with_its_type_and_message` | rows `the subtasks board read fails`, `the storys board read fails` |
| `test_a_lane_between_subtasks_sees_the_stop_and_never_drives_the_next:2882` | reshaped | `LS::test_a_lane_between_subtasks_sees_the_stop_and_never_drives_the_next` | the other lane's escalation is the fake driver's trigger |
| `test_a_lane_that_raises_escalates_and_parks_its_sibling:2967` | reshaped | `LS::test_any_error_inside_a_subtask_escalates_that_subtask_with_its_type_and_message`, `LS::test_a_lane_between_subtasks_sees_the_stop_and_never_drives_the_next` | the stop triggered, and a lane seeing it; two lanes side by side is the graph's (Finding 34) |
| `test_a_lane_bug_becomes_escalated_with_type_and_message:3317` | reshaped | `LS::test_any_error_inside_a_subtask_escalates_that_subtask_with_its_type_and_message` | row `the second subtasks driver raises` |
| `test_an_escalation_parks_running_lanes_and_blocks_new_ones:3559` | left | — | card 03.5.5.4: real agents side by side under the graph (Finding 34); the lane's half is `LS::test_an_escalated_drive_triggers_the_stop_and_escalates_at_its_phase` and `LS::test_a_lane_between_subtasks_sees_the_stop_and_never_drives_the_next` |
| `test_a_pygents_relaunch_continues_a_matching_open_checkpoint_and_starts_the_rest_fresh:3710` | reshaped | `LS::test_a_relaunch_continues_a_matching_open_checkpoint_and_starts_the_rest_fresh` | the closed-card rule (`done` newest) is `latest_open_checkpoint`'s adapter's (Finding 36) |
| `test_a_checkpoint_lookup_that_fails_escalates_that_subtask:3740` | reshaped | `LS::test_any_error_inside_a_subtask_escalates_that_subtask_with_its_type_and_message` | row `the checkpoint read fails` |
| `test_a_merged_root_story_builds_its_base_after_both_blockers_and_runs_on_it:3964` | reshaped | `LS::test_a_merged_story_builds_its_base_from_the_blockers_tips_before_its_first_subtask`, `BO::test_a_built_base_answers_the_storys_tip_and_finishes_done_with_its_base` | the base before the first subtask; after both blockers is the graph's (Finding 34). The base-only half is the `BO` test |
| `test_a_done_blockers_existing_tip_goes_into_the_base:4096` | reshaped | `LS::test_a_merged_story_builds_its_base_from_the_blockers_tips_before_its_first_subtask` | the tips read from `plan.tips` in blocker order |
| `test_a_failed_base_escalates_the_story_at_base_and_parks_a_running_sibling:4168` | reshaped | `LS::test_a_failed_base_escalates_the_story_at_base`, `BO::test_a_failed_base_escalates_at_base_and_triggers_the_stop` | parking the sibling is the graph's (Finding 34). The base-only half is the `BO` test |
| `test_a_base_whose_resolver_was_stopped_ends_stopped_not_escalated:4226` | reshaped | `LS::test_a_base_whose_resolver_was_stopped_ends_stopped_not_escalated`, `BO::test_a_parked_resolver_stops_the_lane_without_triggering_the_stop` | the base-only half is the `BO` test |
| `test_a_merged_lane_that_finds_the_stop_fired_never_builds_its_base:4281` | reshaped | `LS::test_a_merged_lane_that_finds_the_stop_fired_never_builds_its_base`, `BO::test_a_lane_that_finds_the_stop_fired_builds_nothing` | the slot order is the graph's (Finding 33). The base-only half is the `BO` test |
| `test_any_other_error_from_the_base_is_a_lane_escalation_with_no_subtask:4309` | reshaped | `LS::test_any_other_error_from_the_base_is_a_lane_escalation_with_no_subtask` | no subtask row; the stop triggered for the story |
| `test_a_closed_subtask_less_story_builds_no_base:4437` | reshaped | `BA::test_builds_a_base_alone`, `LS::test_a_story_with_nothing_left_answers_its_tip_and_does_nothing` | rows `a done one`, `a Done one, any case`, `a merged one`; and the `LS` row `a closed subtask-less story on a merged root` |
| `test_a_pause_lets_the_running_phase_finish_and_parks_before_the_next:5724` | left | — | the replay: a real agent parking on a pause (`signals_*`, `live_*`); the lane's half is `LS::test_a_stopped_drive_parks_the_lane_without_triggering_the_stop` (Finding 37) |
| `test_a_clean_run_leaves_one_done_comment_on_each_subtask_and_none_on_a_story:6245` | left | — | card 03.5.6.3: the lane's comments (Finding 32): one done comment per subtask, none on a story |
| `test_an_escalation_comments_only_the_escalated_subtask_and_the_milestone:6367` | left | — | card 03.5.6.3: the lane's comments (Finding 32): an escalation comments only the escalated subtask |
| `test_a_second_life_escalating_at_the_same_phase_adds_a_second_escalation_comment:6407` | left | — | card 03.5.6.3: the lane's comments (Finding 32): a second life at the same phase adds a second escalation comment |
| `test_a_resume_after_the_fix_keeps_the_escalation_and_adds_done_resumed_at_review:6431` | left | — | card 03.5.6.3: the lane's comments (Finding 32): a resume after the fix adds done, resumed at review |
| `test_a_lane_whose_walk_declined_its_checkpoint_posts_done_without_resumed_at:6462` | left | — | card 03.5.6.3: the lane's comments (Finding 32): a walk that declined its checkpoint posts done without resumed-at |
| `test_a_failed_merged_base_comments_on_its_story:6486` | left | — | card 03.5.6.3: the lane's comments (Finding 32): a failed merged base comments on its story |
| `test_a_subtask_less_storys_failed_base_comments_on_that_story:6510` | left | — | card 03.5.6.3: the lane's comments (Finding 32): the base-only lane's base-failed comment |
| `test_a_base_whose_resolver_was_stopped_gets_no_base_failed_comment:6535` | left | — | card 03.5.6.3: the lane's comments (Finding 32): a stopped resolver's base gets no base-failed comment |
| `test_an_escalation_comment_the_board_refuses_is_a_warning_on_the_run:6643` | left | — | card 03.5.6.3: the lane's comments (Finding 32): a refused escalation comment is a warning on the run |
| `test_a_failed_base_comment_the_board_refuses_is_a_warning_on_the_run:6662` | left | — | card 03.5.6.3: the lane's comments (Finding 32): a refused base-failed comment is a warning on the run |
| `test_a_subtask_less_storys_refused_base_comment_is_a_warning_on_the_run:6682` | left | — | card 03.5.6.3: the lane's comments (Finding 32): the base-only lane's refused base-failed comment |
```

- [ ] **Step 5: Added**

Append these rows at the end of the `## Added` table:

```
| `LS::test_a_clean_lane_drives_each_subtask_in_order_and_answers_its_tip` | each subtask shown, started, driven with its started row and the commands as a tuple, then done, in order; the story `started` once and `done`; `finished` written under the story alone |
| `LS::test_the_warnings_of_every_drive_ride_on_the_outcome_in_order` | every drive's warnings, in arrival order, on the `done` outcome and on a later escalation's |
| `LS::test_an_escalated_drive_triggers_the_stop_and_escalates_at_its_phase` | an escalated drive writes the started rows `escalated`, triggers the stop for the story and reaches no later subtask |
| `LS::test_a_lane_that_finds_the_stop_fired_drives_nothing` | a stop already fired: only the story `stopped`, no board read, `primary` kept |
| `LS::test_a_resume_hands_on_the_plans_checkpoint_and_never_reads_the_open_one` | on a resume the plan's checkpoint is handed on and the lenient read never made |
| `LS::test_a_merged_story_builds_its_base_from_the_blockers_tips_before_its_first_subtask` | rows `the storys resolver checkpoint`, `only another cards resolver checkpoint`: the resolver continues from the story's own checkpoint only |
| `LS::test_an_escalation_after_the_base_keeps_the_base_on_its_outcome` | an escalation after the base was built carries the base |
| `LS::test_an_open_subtask_less_merged_story_runs_the_base_only_lane` | an open subtask-less story on a merged root runs the base-only lane: its answer and its escalation |
| `SD::test_a_scripted_exception_is_raised` | the fake driver raises a scripted `Exception` or `KeyboardInterrupt` as it is, journalled first |
| `SD::test_a_trigger_fires_the_stop_during_the_drive` | the fake driver's trigger fires the stop for the named story before it answers |
| `RP::test_the_open_checkpoint_is_answered_per_card_and_workflow` | the fake's `latest_open_checkpoint`, by card and workflow, a scripted failure raised |
| `RB::test_each_show_is_journalled_into_a_shared_journal_before_it_is_answered_or_refused` | the fake board's `show` journalled into a shared journal, a refused one too |
```

- [ ] **Step 6: Check nothing is left for this card**

Run: `grep -n "03.5.5.3" docs/project/engine-test-map/test_orchestrate.md`
Expected: no output.

- [ ] **Step 7: Run the meta-tests and every gate**

Run: `uv run pytest tests/architecture -q`
Expected: all passed (`test_map_rows_name_real_tests.py`, `test_findings_name_their_closing.py` among them).

Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green.

- [ ] **Step 8: Commit**

```bash
git add docs/project/engine-test-map/test_orchestrate.md
git commit -m "docs(test-map): the lane rows, Findings 3, 32, 33 rewritten, 35-37 added"
```

---

## Self-review against the spec

- **§4.1 `SubtaskDrive`**: Task 1 (fields, defaults, a new `results` per instance; tests 5.1 #1, #2).
- **§4.2 `SubtaskDriver`**: Task 2 (signature, contract docstring; `FakeSubtaskDriver` exactly as §5.2; SD1-SD3).
- **§4.3 `latest_open_checkpoint`**: Task 3 (port docstring, fake keyword `open_checkpoints` kept as a `dict`, reads not
  journalled, nothing refused; RP1).
- **§4.4 steps**: 1 (roots, merged tips, `KeyError` before writes) Task 5; 2 (nothing left) Task 4, test 17; 3 (base
  only) Task 5, test 18; 4 (the recorder, `plan.rows`) Task 4; 5.1-5.6 Task 5, tests 11-16; 6.1-6.9 Task 4, tests 1-10;
  7 and 9 Task 4, test 1; 8 (the guard) Task 4, tests 7, 8, and Task 5, test 15. `commands` as a tuple everywhere
  (`suite`), including the base-only hand-off.
- **§4.4 constructor**: one added argument, `recorders`, forced by the profile (a service builds no service class);
  every behaviour of §4.4 unchanged. Verified by a dry run of Tasks 1-6 on an export of this branch: all three gates
  green, the map's meta-tests green.
- **§4.5**: no slot, no comments, no `run_id`/`lease_token`: nothing built; Findings 32 and 33 rewritten in Task 6.
- **§5.3 the 18 `LS` tests**: all named exactly as the spec's table; test 7's rows are the four the spec names plus the
  row on the second subtask (`the second subtasks driver raises`), which `t:3317` maps to.
- **§6 deviations**: none in behaviour; one wording change in the test map (Finding 37's closing), explained in Task 6.
- **§7 the map**: Task 6 Steps 1-5.
- **Placeholders**: none; every code step carries its code.
- **Type consistency**: `FakeSubtaskDriver(drives, journal, triggers)` positional order matches Task 4's `a_lane`;
  `FakeRunRecords(journal, open_checkpoints=...)`, `FakeRunsBoard(journal=...)` match Task 3; `SubtaskDrive`'s
  positional order (`status, failed_phase, detail, before_phase, resumed_at, results, warnings`) matches every
  positional use (`SubtaskDrive("escalated", "review", "gave up", warnings=...)`).
- **Review Focus**: each of its five lines is pinned by the tests it names.
<!-- task-pipeline: validated -->
