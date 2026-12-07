# 03.5.6.2 runs: the story run — design spec

Card `736d7362`, story S6 of milestone 5. Parent designs: the milestone spec
`docs/superpowers/specs/2026-12-03-phase-03-milestone-5-runs-design.md` (cited **M** with its line numbers) and the phase
design `docs/superpowers/specs/2026-11-30-phase-03-engine-design.md` (cited **P**). Source: `am` at `74cc2a0`,
`src/agent_manager/orchestrate.py` l. 2471-2565 (`run_story`, `_run_story_async`), and the parts of l. 1975-2242
(`RecordedMilestoneRun`, `recorded_milestone_run`, `run_milestone_engine`) that a story run reaches (section 3).
Tests: `am` `tests/test_orchestrate.py` l. 10314-10518 (nine tests).

## 1. What this card delivers

One `run --story` in `unlit`, as an async service of `runs` driven through ports, with no adapter and no command:

- the story run: the story preflight (already built), then the recorded stage of a fresh milestone run (lease and
  claims held, the run row `started`, the plan `pending`), then the milestone engine up to its end for a story run
  (start flush, stale-story re-roll, the lanes under live control, the outcome precedence, the final run row, the
  cancel and run-end comments, the report);
- the shared milestone engine in the shape card 03.5.6.3 (`75120e02`) extends: a `MilestoneEngineService` whose
  `recorded` and `run` carry everything a fresh story run reaches, and refuse, explicitly, the two inputs only a
  milestone run reaches (a resume, and a clean end without a story, which is Integrate);
- one pure rule: the clean run's report (`done_payload`);
- one port method: `RunRecords.controlled_async`, the live control around an awaitable;
- the test-map rows of the nine `run_story` tests, and the findings this card opens or closes.

## 2. Inherited constraints

| Constraint | Source |
|---|---|
| Module `runs`; placement by `uv run xarch where <path>`, not by `am`'s folders | M §3 l. 56-57; `AGENTS.md` |
| Pure rules in `application/logic/` or `domain/`; anything touching the world behind a port with an adapter; sequences in `application/services/`, one service per run kind | M §3 l. 59-61, 81-84 |
| `RunRecords` carries every write `runs` makes to the store: run rows, leases, control requests | M §3 l. 64-66 |
| `GraphRunner` holds `grafo`; planning the lanes and folding their outcomes is `application/` | M §3 l. 76-78 |
| A port lands in the card whose own code first uses it; the dead-code guard refuses an unused Protocol; a card that cannot place a port stops and says so | M §3 l. 79-80 |
| `orchestrate.py` is cut at its function groups (the engines are one group); a split may move code, never change what it does | M §3 l. 81-84; M §10 Call 8 l. 220-221 |
| The controller's use cases land with the last card of a story (`Run` is card 03.5.6.4's); earlier cards test their services directly; S8 is the first to touch `unlit/bootstrap/` | M §3 l. 85-88; M §8 l. 195-197 |
| The run kinds and what each locks, the claim keys, the lease and heartbeat, the cancel and pause semantics are carried, not redesigned | M §4 l. 106-108 |
| The engine speaks as `unlit`: `unlit run`, `unlit resume`, `unlit-key:` where `am` wrote `am` | M §4 l. 95-97; P §5 |
| The event line and the envelope with exit codes 0, 1, 3 are frozen (this card touches neither) | P §3 |
| Tests reshaped to the repository's rules, each in its folder's tier, no private names, nothing skipped; one map file per `am` test file; every Findings entry ends with what closes it; later cards replace the `left` rows naming them | M §6 l. 126-132 |
| `am` tests needing real git or `brd` run against fakes here; what only real git shows is the replay's (`story_*` family, M §7 l. 172-174) | M §6 l. 134-135; M §7 |
| No `#` comments; contract-only docstrings; `tests/scenario/` untouched; `am` pin read-only; an obvious defect is fixed and recorded in `docs/project/engine-deviations.md` | `CLAUDE.md`, "Rules for every card" |
| Gates: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`, all green on this card alone | `CLAUDE.md`, "Gates" |

## 3. The decision that shapes the card

`am`'s `run_story` is three calls: `preflight_story`, `recorded_milestone_run`, `run_milestone_engine`. In `unlit` the
first exists (`StoryPreflightService`); the other two do not, and the board gives them to card 03.5.6.3, which is
blocked by this card. A story run cannot be built without them, and building a story-only copy would leave two engines.
So this card builds the shared engine, **cut to what a fresh story run reaches**, and card 03.5.6.3 extends the same
service:

| Part of `am`'s stages 2 and 3 | Here | Card 03.5.6.3 |
|---|---|---|
| hold the lease with the preflight's keys, `RunIsLiveError` / `ClaimedError` on a refused entry | yes | — |
| record the run `started`, the plan `pending` | yes | — |
| on a resume: checkpoints read before the lease, git refreshed under it, rows reopened, `resumed` / `took_over` in the report | refused (`ValueError`, nothing held) | builds it, lifts the refusal |
| start flush of the milestone's pending comments, stale-story re-roll | yes | — |
| the lanes (`supervise`) under live control, outcome folding, `bases` | yes | — |
| precedence cancel > escalated > pause, final run row, cancel comments, run-end comment | yes | — |
| clean end of a story run: recorded `done`, `done` payload without `integrated` | yes | — |
| clean end of a milestone run: Integrate | refused (`ValueError`, before anything is written) | builds it, lifts the refusal |
| the lanes' own comments (Finding 32 of `test_orchestrate.md`) | no | yes |

Both refusals are part of this card's contract and are tested; card 03.5.6.3 replaces them and their tests. No other
behaviour is left half-built.

How the lanes get a driver: `am` hands `pre.drive` (a module-level default or a test seam) to `supervise`. Here, as for
the card run (`DriverFactory`), the engine is given a factory that builds the run's `SuperviseService` from the recorded
`started` run row, so the lanes drive with the run's launcher, harness timeouts and limit wait. `MilestonePreflight`
gains no `drive` field. This closes Findings 14 and 21 of `test_orchestrate.md` by construction.

Why async: `supervise` is a coroutine, and the board run (card 03.5.6.4) runs several milestone engines on one loop
sharing one slot semaphore. `RunRecords.controlled` takes a synchronous callable; this card adds its awaitable twin
(section 4.3). The adapter of both is card `67fd98f3`'s (the import cycle of `test_runs.md` Finding 4); `runstore`'s
`LiveControl.controlled` is already the awaitable form.

## 4. Observable behaviour

### 4.1 `done_payload` (pure rule)

`unlit/modules/runs/application/logic/done_payload.py`:
`done_payload(run_id: str, levels: Sequence[Sequence[PlannedStory]], completed: list[str], tips: list[dict[str, str]], warnings: list[str]) -> dict[str, Any]`.

A new dict, keys in exactly this order: `done` (`True`), `run_id`, `levels` (one
`{"level": index, "stories": [planned.story.id, ...]}` per wave, `index` counted from 0 in the order given, stories in
wave order), `completed`, `tips`, `warnings` (the three lists given, the same objects). No `integrated` key.

### 4.2 `RecordedMilestoneRun` (domain value)

Added to `unlit/modules/runs/domain/preflight.py`, beside `MilestonePreflight`. Frozen dataclass, equal by value:

- `run_id: str`;
- `token: str`, the lease token the hold yielded;
- `rows: dict[str, tuple[StoryRun, dict[str, SubtaskRun]]]`, the plan rows `record_plan` answered;
- `checkpoints: dict[str, RunCheckpoint] | None`, `None` on a fresh run.

(`am`'s `store` and `lease` fields are the records' binding and the token; `took_over` is card 03.5.6.3's.)

### 4.3 Port addition: `RunRecords.controlled_async`

`unlit/modules/runs/application/ports/run_records.py`:

```
async def controlled_async[T](self, work: Awaitable[T], *, token: str, stop: StopSignal) -> T:
```

Await `work` and answer its result, applying every control request (`unlit pause`, `unlit cancel`) addressed to the
lease `token` as `stop.request(command)` while it runs; a control never cancels `work`. When `work` returns, the lease
stops accepting requests and the ones still unhandled are applied once more. An exception of `work` (a cancellation
included) propagates unchanged. Same contract as `controlled`, over an awaitable.

`tests/fakes/fake_run_records.py` (`FakeRunRecords`) gains `controlled_async`: it appends `("controlled", token)`,
calls `stop.request(command)` for each of `controls` in order, awaits `work`, appends `("closed", token)` and answers
the result; an exception of `work` propagates with `("closed", token)` not appended. The journal tuples are the ones
`controlled` writes, so a test reads both the same way. Nothing else in the fake changes.

### 4.4 `MilestoneEngineService`

`unlit/modules/runs/application/services/milestone_engine_service.py`:

```
SuperviseFactory = Callable[[Run], SuperviseService]
"""Builds the lanes' supervisor bound to the run `run`: its lanes write through the run's records and drive with a
driver whose agents run with `run.config`'s launcher, harness timeouts and limit wait."""

MilestoneEngineService(records: RunRecords, plans: PlanRecordService, upkeep: RepositoryUpkeepService,
                       comments: CommentOutboxService, supervisors: SuperviseFactory, clock: Clock, task_digest: str)
```

`task_digest` is the current digest of the `task` workflow; the composition root reads it from `workflow` (card
`67fd98f3`). Construction does nothing.

#### `recorded(pre: MilestonePreflight) -> AbstractContextManager[RecordedMilestoneRun]` (stage 2, a fresh run)

1. `pre.resumed is not None` raises `ValueError` on entry, before anything is held or written (the message names the
   run id and says a resume's recorded stage is not built; card 03.5.6.3 replaces this).
2. `records.hold(pre.run_id, pre.keys)`. A `LeaseHeldError` on entry becomes `RunIsLiveError(error.holder,
   clock.now())`, a `ClaimHeldError` becomes `ClaimedError(error.holder, clock.now())`, each raised `from` the port's
   error, with nothing written. Only entering is translated (the rule `CardRunService` already follows).
3. Under the hold, in this order: `records.record_run(pre.run_record)` (`started`), then
   `rows = plans.record_plan(pre.levels, root=pre.root, branch_prefix=pre.branch_prefix)`.
4. Yields `RecordedMilestoneRun(run_id=pre.run_id, token=<the hold's token>, rows=rows, checkpoints=None)`. Nothing is
   driven, flushed or re-rolled in this stage.
5. On every exit, an exception or a `BaseException` raised in the block included, the hold's exit runs (claims, then
   lease released, then records closed) and the exception propagates unchanged; the `started` run row stays.

#### `async run(pre, recorded, *, commands: Sequence[str] = (), allow_no_verification: bool = False, slots: asyncio.Semaphore | None = None) -> dict[str, Any]` (stage 3)

Called inside `recorded`'s block. In this order:

0. `pre.run_record.config.story_id is None` raises `ValueError` before anything (no flush, no write; the message
   names the run id and says a milestone run's Integrate is not built; card 03.5.6.3 replaces this).
1. **Start flush**: `warnings = comments.flush(pre.root, card_ids=milestone_card_ids(pre.milestone_card.id,
   pre.plan.stories))`; a board refusal is a warning, the run goes on.
2. **Re-roll**: `warnings.extend(upkeep.reroll_stale_stories(pre.plan.stories, pre.root))`.
3. **The lanes**: `stop = StopSignal()`; `supervise = supervisors(pre.run_record)`; then
   `outcomes = await records.controlled_async(supervise.supervise(supervisor_plan(pre.plan.stories, pre.levels,
   recorded.rows, branch_prefix=pre.branch_prefix, base_branch=pre.base_branch, checkpoints=recorded.checkpoints),
   repo_dir=pre.root, commands=tuple(commands), allow_no_verification=allow_no_verification,
   task_digest=task_digest, max_concurrent=pre.max_concurrent, stop=stop, slots=slots), token=recorded.token,
   stop=stop)`. A cancel or pause reaches every lane through that one `stop`.
4. **Fold**, wave order then census order, never finish order: `completed` gets each outcome's `completed`, `warnings`
   each outcome's `warnings`; `built = bases_payload(outcomes)`; `total` = the number of subtasks of every story of
   `pre.plan.stories`.
5. **Outcome precedence** (the first match wins; `report(p)` is `with_bases(p, built)`; `end(p)` composes
   `compose_run_end(run_id=pre.run_id, milestone_id=pre.milestone_card.id, token=recorded.token, payload={**p,
   "total": total})`, enqueues it (`now=clock.now()`), flushes `card_ids=[pre.milestone_card.id]`, appends the flush's
   warnings to `p["warnings"]` and answers `p`):
   1. `stop.requested == "cancel"`: `record_run(run_record` with status `canceled`); `p =
      report(controlled_payload(run_id, "cancel", outcomes, warnings))`; then for each outcome, in order, that is
      `stopped` and names a subtask, a `compose_canceled(run_id=..., card_id=outcome.subtask,
      before_phase=outcome.before_phase, branch=recorded.rows[outcome.story][1][outcome.subtask].branch,
      relaunch=f"unlit run --milestone {pre.milestone_card.id}")` is enqueued and flushed by its card, warnings
      appended to `p["warnings"]`; a lane stopped while its base built (no subtask) and an escalated lane get none;
      answers `end(p)`.
   2. any outcome `escalated`: `record_run(... "escalated")`; `primary` = the story of the first outcome marked
      `primary`, else `None`; `p = escalated_payload(run_id, primary, outcomes, warnings)`, plus `"control": "pause"`
      when `stop.requested == "pause"`; answers `end(report(p))`.
   3. `stop.requested == "pause"`: `record_run(... "stopped")`; answers
      `end(report(controlled_payload(run_id, "pause", outcomes, warnings)))`. No subtask comment.
   4. otherwise (clean, a story run): `record_run(... "done")`; answers `end(report(done_payload(run_id, pre.levels,
      completed, pre.tips, warnings)))`.
6. An exception from `supervisors`, `supervise`, a record or a flush that is not a board refusal propagates unchanged;
   one raised by the lanes leaves no final run row and posts no comment. A `BaseException` likewise.

The run row recorded at the end is `pre.run_record` with only `status` changed. The relaunch text is
`unlit run --milestone <id>` where `am` wrote `am run --milestone <id>` (a rename by M §4 l. 95-97).

### 4.5 `StoryRunService` (`am`'s `run_story` / `_run_story_async`)

`unlit/modules/runs/application/services/story_run_service.py`:

```
StoryRunService(preflight: StoryPreflightService, engine: MilestoneEngineService)

async run(story, *, root, base_branch, branch_prefix, commands=(), allow_no_verification=False, launcher=None,
          isolation_warning=None, harness_timeout=None, harness_timeouts=None) -> dict[str, Any]
```

1. `preflight.preflight(story, root=..., base_branch=..., branch_prefix=..., commands=..., allow_no_verification=...,
   launcher=..., isolation_warning=..., harness_timeout=..., harness_timeouts=...)`, every argument as given. Its
   refusals (`ValueError` for a relative root, `BoardError`, `StoryNotFoundError`, `CensusOrderError`,
   `DependencyCycleError`, `StoryBlockedError`, `WorkflowStepError`, `ClaimedError`, `RepositoryBusyError`) propagate
   unchanged: nothing held, nothing recorded, no supervisor built, nothing driven.
2. `with engine.recorded(pre) as recorded: return await engine.run(pre, recorded, commands=commands,
   allow_no_verification=allow_no_verification)`, with no `slots` (a story run has its own one-lane bound).

There is no synchronous form here: `asyncio.run` belongs to the `Run` use case (card 03.5.6.4). There is no `driver`,
`runner_factory`, `clock` or `control_interval` argument: the driver comes from the engine's factory, the clock is the
services' `Clock`, and the poll interval is the `RunRecords` adapter's.

What a person sees, by case (all through `StoryRunService.run`):

| Case | Report | Records |
|---|---|---|
| clean | `{done, run_id, levels: [{level 0, stories: [story]}], completed: [subtasks in order], tips, warnings}`, no `integrated` | run `milestone` workflow, `milestone_id` the story's milestone, `config` `max_concurrent_stories=1`, `story_id` set; run, story, subtasks `done`; lease released |
| nothing left to run (story finished) | `done`, `levels` `[]`, `completed` `[]`, nothing driven | run `done` |
| story out of play (`canceled`) | `done`, `levels`, `completed`, `tips` all `[]`, nothing driven | run `done`, `config.story_id` the story |
| behind a done blocker | `levels` and `tips` name only the story; its first subtask's base is the blocker's tip | — |
| cancel during the first subtask | `{canceled, run_id, stopped: [{story, subtask, before_phase}], completed: [], pending: [], warnings}` | run `canceled`, story and that subtask `stopped`, the next subtask `pending`; one cancel comment on the parked subtask, one run-end comment on the milestone |
| pause | `controlled_payload` pause shape, `resume: unlit resume <run_id>` | run `stopped`; only the run-end comment |
| a lane escalates | `escalated_payload` shape | run `escalated`; run-end comment |
| sibling story | never driven, its rows never written | — |

## 5. Error paths, summarised

| Condition | Observable result |
|---|---|
| Any story preflight refusal | propagates unchanged; no `hold`, no record, no supervisor built, nothing driven |
| Another live process holds the run's lease at `hold` | `RunIsLiveError`, chained from `LeaseHeldError`; nothing written |
| Another run took a key between preflight and `hold` | `ClaimedError`, chained from `ClaimHeldError`; nothing written |
| `recorded` given a resumed preflight | `ValueError`, nothing held (card 03.5.6.3 replaces) |
| `run` given a preflight with no story | `ValueError`, nothing flushed or written (card 03.5.6.3 replaces) |
| The lanes raise (an `Exception` or a `BaseException`) | propagates unchanged; `started` run row and `pending`/lane rows stay; no final run row; no comment; hold released |
| The start flush meets a board refusal | a warning first in `warnings`; the run goes on |
| A comment the board refuses at the end | one more warning; status, rows and every other key unchanged |
| A flush failure that is not a board refusal (a lost lease) | propagates after the final run row, the hold released |

## 6. Tests that prove it

Every test in the tier its folder gives it (`xarch where` was run for the new paths: services and their tests are
`application/services/` / integration tier; `done_payload` is `application/logic/` / unit tier). No wall clock, no
sleep, no private name; the service tests drive the services directly with fakes (M §8 l. 195-197), awaiting with
`asyncio.run` in the test.

### Unit tier

`tests/modules/runs/application/logic/test_done_payload.py`: the key order; `levels` numbered from 0 with story ids
in wave order; `[]` levels gives `[]`; the three lists are the very objects given; no `integrated` key.

`tests/modules/runs/domain/test_preflight.py` (existing): `RecordedMilestoneRun` is frozen and equal by value.

### Port tier

`tests/modules/runs/application/ports/test_run_records.py` (existing): `controlled_async` applies its controls to the
stop in order, awaits the work, answers its result and journals `controlled` then `closed`; it lets an exception of the
work through with no `closed`.

### Integration tier

A shared rig for both files: `FakeRunsBoard` seeded with `board_seeds.py`; `FakeRunRecords`; `FakeWorkflowSteps`;
`FakeClock`; the real `StoryPreflightService`, `StoryCensusService`, `RepositoryUpkeepService`, `PlanRecordService`,
`CommentOutboxService` (over `FakeOutboxRecords` and the same board); a recording `supervisors` factory that builds a
real `SuperviseService(FakeGraphRunner(), LaneService(records, board, BasesService(steps, FakeSubtaskWalker(...),
records), BaseOnlyLaneService(...), FakeSubtaskDriver(...), StoryRecorderService))`, as `test_supervise_service.py`
builds one.

`tests/modules/runs/application/services/test_story_run_service.py` (eight of `am`'s nine tests, reshaped; the ninth, `t:10379`, stays `left`, section 7):

- `a_preflight_refusal_propagates_with_nothing_held_or_driven`: a story behind an open blocker → `StoryBlockedError`;
  no `hold` in the journal, no record, the factory never called, no drive (`t:10327`).
- `only_the_selected_storys_subtasks_are_driven_in_order_each_on_the_one_before`: milestone with A (2 subtasks) and B
  (1); run A; drives `[a1, a2]`, parent A, bases `main` then `a1`'s branch; B and `b1` never driven, never recorded
  (`t:10349`).
- `a_clean_story_run_reports_and_records_a_milestone_run_without_integrate`: whole report equal (key order included)
  to `{done, run_id, levels, completed, tips, warnings}`; no `integrated`; the run rows: workflow `milestone`,
  `milestone_id`, `config == RunConfig(max_concurrent_stories=1, story_id=A)`; final statuses run/story/subtasks
  `done`; the journal ends with `release` (`t:10367`, `t:10401`).
- a table `nothing_to_run` with rows `finished` (A's subtasks done) and `out-of-play` (A `canceled`): nothing driven,
  `done`, `completed` and `levels` `[]` (`tips` `[]` too for out-of-play), run `done`, `config.story_id` A
  (`t:10427`, `t:10445`).
- `behind_a_done_blocker_the_report_names_only_its_own_story_and_roots_on_the_blockers_tip` (`t:10464`; the blocker's
  tip is a local branch through `FakeWorkflowSteps.refs`).
- `a_cancel_during_the_first_subtask_records_canceled_and_comments_the_parked_subtask`: `a1`'s scripted drive calls
  `stop.request("cancel")` and answers `stopped` before `implement`; report equal to the canceled shape; statuses run
  `canceled`, A and `a1` `stopped`, `a2` `pending`; a cancel comment on `a1` naming `unlit run --milestone <id>`, a
  run-end comment on the milestone, nothing on A (`t:10490`; its resume half is `RU::test_resumable_run`'s row
  `a canceled run is refused`).
- `the_supervisor_is_built_once_from_the_recorded_started_run_row`: the factory is called once, after the `started` row
  and the plan rows, with the `started` run row carrying the given launcher, warning and harness timeouts.

`tests/modules/runs/application/services/test_milestone_engine_service.py` (the engine's own contract, through a story
preflight built by the real `StoryPreflightService`):

- `recorded` journal order: `hold(run_id, keys)`, `record_run(started)`, then every plan row `pending`; nothing driven,
  no flush, nothing comment-side; the yielded value's `run_id`, `token`, `rows` (keys the planned stories) and
  `checkpoints is None`.
- `recorded` refusals on entry, a table: `lease-held` → `RunIsLiveError` with `__cause__` the `LeaseHeldError`;
  `claim-taken` → `ClaimedError` naming `unlit pause`; `resumed` (a preflight with `resumed` set) → `ValueError`; in
  each the journal holds at most the `hold` and nothing written.
- an exception raised inside `recorded`'s block (and a `KeyboardInterrupt` row) propagates as the same object, the
  journal ending with `release`, the run row still `started`.
- `run` journal order of a clean run: start flush before re-roll before `controlled`, `controlled` before `closed`,
  the final `record_run(done)` after `closed`, the run-end comment posted after it.
- a table over the outcome precedence, one row per end, each asserting the report, the final run status and the
  comments: `canceled`, `paused` (`controls=("pause",)` → `stopped`, `resume` key, only the run-end comment),
  `escalated` (a lane escalates → `escalated_payload`), `escalated-under-pause` (`"control": "pause"`),
  `cancel-with-an-escalated-lane` (`canceled`, `escalations` listed, the escalated subtask gets no cancel comment),
  `clean`.
- `a_stale_story_is_rerolled_and_its_warning_reported`: a story whose subtasks are all done but is not; its anchor set
  `done`; a `CardStatusError` from the board becomes the warning in the clean report (Finding 11's story half).
- `a_start_flush_the_board_refuses_is_a_warning_and_the_run_goes_on`; `a_refused_run_end_comment_is_one_more_warning`.
- `the_lanes_raising_leaves_no_final_row_and_no_comment`: the supervisor's lane raises `RuntimeError` → the same object
  propagates; no final `record_run`, no comment enqueued.
- `run_refuses_a_preflight_without_a_story`: `ValueError`, nothing flushed, the factory never called.
- `slots_given_are_the_supervisors_slots`: a semaphore handed to `run` reaches `supervise` as that object.

## 7. The test map

All in `docs/project/engine-test-map/`. New abbreviations added to `test_orchestrate.md`'s paragraph, letters not yet
used there (the planner checks): `YR` (story run service), `ME` (milestone engine service), `DN` (`done_payload`).

`test_orchestrate.md`:

- `Source:` line gains card `736d7362`.
- Rows `10327`, `10349`, `10367`, `10401`, `10427`, `10445`, `10464` become `reshaped` naming the §6 `YR` tests and
  table rows; `10490` becomes `reshaped` naming `YR`'s cancel test and `RU::test_resumable_run` (row `a canceled run is
  refused`).
- Row `10379` (`with_the_real_integrate_leaves_no_integration_branch`) stays `left`: no integration branch exists
  without Integrate, and this card's engine refuses to reach Integrate for a story run by construction; that real git
  shows no `<prefix>-integrate` branch after a story run is the replay's (`story_two_in_sequence`).
- `## Where each name went` gains rows: `RecordedMilestoneRun` (1975) → `runs/domain/preflight.py`;
  `recorded_milestone_run` (1991) and `run_milestone_engine` (2035) → `MilestoneEngineService.recorded` / `.run`
  (the fresh run and the story end; resume and Integrate card `75120e02`, Finding 39); `run_story` (2471),
  `_run_story_async` (2523) → `StoryRunService.run` (async; the sync form is the `Run` use case's, card `87bdacd7`).
  The two "Not built here" bullets for the drive (Findings 14, 21) are removed.
- Findings 14 and 21 rewritten: the preflight carries no drive; the engine builds the lanes' supervisor, and with it the
  driver, from the recorded run row through `SuperviseFactory` (`YR`'s factory test). Closed by card `736d7362`.
- Finding 11 rewritten: the plan recorded before the first drive and the stale-story re-roll are proved for a story run
  by `ME`; the milestone run's rows (`t:1599`, `t:2270`, `t:2290`) are card `75120e02`'s. Closed by card `75120e02`.
- New Findings, each closed:
  - 39. `MilestoneEngineService.recorded` refuses a resumed preflight and `run` a preflight without a story, each with
    `ValueError` before anything is held or written: the resume half of the recorded stage and Integrate are not
    built. Closed by card `75120e02`.
  - 40. A cancelled story run's subtask comment and the run-end comment's next command name
    `unlit run --milestone <milestone id>`, as `am` names `am run --milestone`, though relaunching a story is
    `run --story`. Carried; the maintainer's call.
  - 41. The `RunRecords.controlled_async` adapter (over `runstore`'s `LiveControl.controlled`, the poll interval
    `am`'s `control_interval`) is not built, for `test_runs.md` Finding 4's import cycle. Closed by card `67fd98f3`.
- `## Added` gains a row per §6 test with no `am` test behind it (the `done_payload`, `RecordedMilestoneRun` and
  `controlled_async` tests, every `ME` test, `YR`'s factory test).

The rows of card 03.5.6.3 (`recorded_milestone_run`, `run_milestone_engine`, the lane comments) stay `left` as they
are; that card replaces them.

`README.md`, section "Milestone 5: the files mapped": the `test_orchestrate.md` row gains card `736d7362` and its
`Mapped`, `Left`, `Added` counts move by this card's rows (counted as that section says).

The three meta-tests must pass.

## 8. Deviations

None. The `unlit run --milestone`, `unlit resume` texts are renames (M §4 l. 95-97). If the implementer finds an obvious
defect in the source, it is fixed with a failing test first and given a section in `docs/project/engine-deviations.md`.

## 9. Out of scope

- The resume half of the recorded stage, Integrate, `took_over`, the lane comments, the workflows' digests from
  `workflow`'s contract (Finding 8): card 03.5.6.3 (`75120e02`).
- `run_milestone`, `_in_thread_to_completion`, the board run and the `Run` controller use case with its synchronous
  form: card 03.5.6.4 (`87bdacd7`).
- Every adapter (`controlled_async`, `hold`, the supervisor factory's wiring, the task digest): card `67fd98f3`.
- The detached story run: card 03.5.7.x. The dry run: story S7. The `run --story` command and flags: story S8.
- Any change to `runstore`, `workflow`, `harness`, `board`, `kernel`, `unlit/bootstrap/` or `tests/scenario/`.

## 10. For the planner

Suggested tasks, each with its own test cycle and gate:

1. **Values and the rule**: `done_payload`, `RecordedMilestoneRun`, with their unit tests.
2. **The engine**: `RunRecords.controlled_async` + `FakeRunRecords.controlled_async` + port test, and
   `MilestoneEngineService` with `test_milestone_engine_service.py` (the port method's first user lands in the same
   task).
3. **The story run**: `StoryRunService` with `test_story_run_service.py`.
4. **The map**: `test_orchestrate.md`, `README.md` as in section 7.

Global constraints to copy verbatim: no `#` comments in `unlit/` or `tests/`; docstrings state the contract only; run
`uv run xarch where <path>` before creating any file; never edit `tests/scenario/` or the `am` pin; never loosen the
profile, a guard, a gate or a test; gates `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`; run
long tests under `timeout`.

Review focus (most likely first):

1. A `BaseException` raised by a lane still releases the hold and writes no final run row.
2. The cancel comment's branch comes from the recorded plan rows, not from a recomputation.
3. `commands` given as a list reaches the lanes as a tuple and the run row as a list (`RunConfig.verify`).
4. `warnings` in every report is one list: the start flush's, the re-roll's, the lanes', then the comments'.
5. A pause that meets an escalation reports `escalated` with `control: pause` and records `escalated`.
