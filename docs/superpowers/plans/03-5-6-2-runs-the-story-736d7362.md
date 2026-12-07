# 03.5.6.2 runs: the story run — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Bring `am`'s `run --story` into `unlit` as `runs` application code: the pure rule `done_payload`, the domain
value `RecordedMilestoneRun`, the port method `RunRecords.controlled_async`, the shared milestone engine
(`MilestoneEngineService`, cut to what a fresh story run reaches, with two explicit refusals) and `StoryRunService`, each
proved with fakes, plus the test-map rows and findings.

**Architecture:** Everything is in module `runs`: the rule in `application/logic/`, the value in `domain/`, the port
method in `application/ports/` (no adapter: card `67fd98f3`'s, because of the import cycle of `test_runs.md` Finding 4),
the sequences in `application/services/`. `MilestoneEngineService.recorded` is a context manager (the lease held, the
run `started`, the plan `pending`); `MilestoneEngineService.run` is a coroutine (start flush, re-roll, the lanes under
`controlled_async`, the outcome precedence, the final run row, the comments, the report). `StoryRunService.run` chains
the existing `StoryPreflightService` with both. Tests drive the services directly with the fakes in `tests/fakes/` and
`asyncio.run`; no controller use case and nothing under `unlit/bootstrap/` changes.

**Tech Stack:** Python 3.13, `asyncio`, `contextlib`, pydantic models (`Run`, `StoryRun`, `SubtaskRun`), frozen
dataclasses, pytest, `xarch`, `ruff`.

**Spec:** `docs/superpowers/specs/03-5-6-2-runs-the-story-736d7362.md` (reproduced verbatim below, then the tasks).

## Global Constraints

- No `#` comments in `unlit/` or `tests/`; tool directives (`# noqa`, `# type: ignore`, `# pragma:`) stay.
- Docstrings state the contract only (what a caller can rely on), not history, implementation or a comparison with `am`.
- Run `uv run xarch where <path>` before creating any file (the planner ran it for every new path below: the rule is
  `application/logic/` unit tier, the services `application/services/` integration tier, `story_rig.py` a support
  file of the integration tier; re-run it if a path changes).
- Never edit `tests/scenario/` or the `am` pin (`/home/mtts/Code/agent-manager-pin`).
- Never loosen the profile, a guard, a gate or an existing test.
- Gates, all green at the end of every task: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`.
- Run long tests under `timeout` (for example `timeout 600 uv run pytest -q`); never `pkill`/`killall`.
- Any change to `runstore`, `workflow`, `harness`, `board`, `kernel`, `unlit/bootstrap/` or `tests/scenario/` is out of
  scope.
- The engine speaks as `unlit`: `unlit run --milestone <id>`, `unlit resume <run_id>`, `unlit pause <run_id>`,
  `unlit-key:`.
- Tests: no wall clock, no sleep, no private names; every parametrized row carries an `id`.

## Review Focus

1. A `BaseException` raised by a lane (a `KeyboardInterrupt`, a plain `BaseException`) still releases the hold and
   writes no final run row and no comment — Task 2, `test_the_lanes_raising_leaves_no_final_row_and_no_comment`.
2. The cancel comment's branch comes from the recorded plan rows, not from a recomputation — Task 2,
   `test_the_cancel_comment_names_the_branch_of_the_recorded_row`.
3. `commands` given as a list reaches the lanes as a tuple and the run row as a list (`RunConfig.verify`) — Task 3,
   `test_commands_given_as_a_list_reach_the_lanes_as_a_tuple_and_the_run_row_as_a_list`.
4. `warnings` in every report is one list, in order: the start flush's, the re-roll's, the lanes', then the comments' —
   Task 2, `test_the_warnings_are_one_list_start_flush_lanes_then_comments` (a story run cannot hold a stale story and a
   lane at once, so the re-roll's place is proved by `test_a_stale_story_is_rerolled_and_its_warning_reported`).
5. A pause that meets an escalation reports `escalated` with `control: pause` and records `escalated` — Task 2,
   `test_a_story_run_ends`, row `escalated-under-pause`.

## Notes for the executor (read once)

- **Where things are.** Fakes: `tests/fakes/` (`FakeRunRecords`, `FakeRunsBoard`, `FakeWorkflowSteps`,
  `FakeSubtaskDriver`, `FakeSubtaskWalker`, `FakeOutboxRecords`, `FakeGraphRunner`, `FakeClock`). Board seeding:
  `tests/modules/runs/application/services/board_seeds.py` (`seed_milestone`, `seed_story`, `MILESTONE`, `PREFIX`;
  story `n` is `a_plan_id(n)`, its subtask `k` is `a_plan_id(10 * n + k)` titled `Story <n> subtask <k>`, each subtask
  blocked by the previous one). The closest existing service is
  `unlit/modules/runs/application/services/card_run_service.py`; read it before Task 2 (same hold translation, same
  comment flow).
- **One journal.** The rig shares one `journal` list between `FakeRunRecords`, `FakeWorkflowSteps`,
  `FakeSubtaskDriver`, `FakeSubtaskWalker` and the rig's own `("supervisors", run_id)` entry; `FakeOutboxRecords` is
  given `witness=lambda: len(journal)` so `Rig.timeline` can place each outbox call where it happened.
  `FakeRunsBoard` keeps its own journal (its `show` entries are noise here).
- **What the lanes do with the fakes.** `LaneService` raises `LaneEscalated` for any `Exception` a drive raises, so an
  `Exception` from a drive never propagates out of the engine; only a `BaseException` that is not an `Exception` does,
  or an exception of the supervisor factory itself. The spec's §6 line "the supervisor's lane raises `RuntimeError`"
  is therefore tested as the factory raising `RuntimeError`, and the lane rows use `KeyboardInterrupt()` and
  `Killed()` (from `tests/modules/runs/graph_works.py`).
- **Controls in `FakeRunRecords`.** `controls` are applied before the work starts, so a lane sees the stop already
  triggered and stops before its first subtask (`before_phase` `None`). A stop that lands *during* a drive is the
  drive's own `stop.request(...)` (the `requesting` helper of Task 2).
- **`with A as x, B:`.** Where a test enters `pytest.raises` and `recorded(...)` together it writes them in one
  `with` statement; an exception raised entering the second is caught by the first.
- Commit after each task with the message the task gives, then the trailer the session's instructions give (if any).

---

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

---

# Tasks

## File structure

| File | Change | Responsibility |
|---|---|---|
| `unlit/modules/runs/application/logic/done_payload.py` | create | the clean run's report (pure) |
| `unlit/modules/runs/domain/preflight.py` | modify | add `RecordedMilestoneRun` beside `MilestonePreflight` |
| `unlit/modules/runs/application/ports/run_records.py` | modify | add `RunRecords.controlled_async` |
| `tests/fakes/fake_run_records.py` | modify | add `FakeRunRecords.controlled_async`, widen the class docstring |
| `unlit/modules/runs/application/services/milestone_engine_service.py` | create | `SuperviseFactory`, `MilestoneEngineService.recorded` / `.run` |
| `unlit/modules/runs/application/services/story_run_service.py` | create | `StoryRunService.run` |
| `tests/modules/runs/application/logic/test_done_payload.py` | create | unit tests of `done_payload` |
| `tests/modules/runs/domain/test_preflight.py` | modify | `RecordedMilestoneRun` frozen, equal by value |
| `tests/modules/runs/application/ports/test_run_records.py` | modify | the fake's `controlled_async` contract |
| `tests/modules/runs/application/services/story_rig.py` | create | the shared rig of both service test files |
| `tests/modules/runs/application/services/test_milestone_engine_service.py` | create | the engine's contract |
| `tests/modules/runs/application/services/test_story_run_service.py` | create | the story run, `am`'s `run_story` tests reshaped |
| `docs/project/engine-test-map/test_orchestrate.md` | modify | rows, names, Findings 11, 14, 21 rewritten, 39-41 added, `## Added` |
| `docs/project/engine-test-map/README.md` | modify | the `test_orchestrate.md` counts row |

---

### Task 1: The rule and the value

**Files:**
- Create: `unlit/modules/runs/application/logic/done_payload.py`
- Modify: `unlit/modules/runs/domain/preflight.py` (append after `MilestonePreflight`, before `CardPreflight`)
- Test: `tests/modules/runs/application/logic/test_done_payload.py` (create)
- Test: `tests/modules/runs/domain/test_preflight.py` (modify)

**Interfaces:**
- Consumes: `PlannedStory` (`unlit/modules/runs/domain/supervisor_plan.py`), `StoryRun`, `SubtaskRun`
  (`unlit/modules/runs/domain/models.py`), `RunCheckpoint` (`unlit/modules/runs/domain/resume.py`).
- Produces:
  - `done_payload(run_id: str, levels: Sequence[Sequence[PlannedStory]], completed: list[str], tips: list[dict[str, str]], warnings: list[str]) -> dict[str, Any]`
  - `RecordedMilestoneRun(run_id: str, token: str, rows: dict[str, tuple[StoryRun, dict[str, SubtaskRun]]], checkpoints: dict[str, RunCheckpoint] | None)`,
    a frozen dataclass in `unlit.modules.runs.domain.preflight`.

- [ ] **Step 1: Write the failing tests of `done_payload`**

Create `tests/modules/runs/application/logic/test_done_payload.py`:

```python
from tests.modules.runs.builders import a_story_plan
from unlit.modules.runs.application.logic.done_payload import done_payload
from unlit.modules.runs.domain.supervisor_plan import PlannedStory


def planned(story_id: str, level: int = 0) -> PlannedStory:
    return PlannedStory(story=a_story_plan(story_id), level=level, bases={}, tip=f"m3/{story_id}")


def test_the_keys_come_in_order_and_each_wave_is_numbered_from_zero():
    completed = ["a1", "b1"]
    tips = [{"story": "c", "tip": "m3/c"}]
    warnings = ["w1"]

    payload = done_payload("r1", [[planned("a", 5), planned("b")], [planned("c", 0)]], completed, tips, warnings)

    assert list(payload.items()) == [
        ("done", True),
        ("run_id", "r1"),
        ("levels", [{"level": 0, "stories": ["a", "b"]}, {"level": 1, "stories": ["c"]}]),
        ("completed", ["a1", "b1"]),
        ("tips", [{"story": "c", "tip": "m3/c"}]),
        ("warnings", ["w1"]),
    ]


def test_no_wave_gives_no_levels():
    payload = done_payload("r1", [], [], [], [])

    assert payload["levels"] == []


def test_the_three_lists_are_the_very_objects_given():
    completed: list[str] = []
    tips: list[dict[str, str]] = []
    warnings: list[str] = []

    payload = done_payload("r1", [[planned("a")]], completed, tips, warnings)

    assert (payload["completed"] is completed, payload["tips"] is tips, payload["warnings"] is warnings) == (
        True, True, True,
    )


def test_there_is_no_integrated_key():
    payload = done_payload("r1", [[planned("a")]], ["a1"], [], [])

    assert "integrated" not in payload
```

- [ ] **Step 2: Run them to see them fail**

Run: `timeout 300 uv run pytest tests/modules/runs/application/logic/test_done_payload.py -q`
Expected: FAIL, `ModuleNotFoundError: No module named 'unlit.modules.runs.application.logic.done_payload'`.

- [ ] **Step 3: Write `done_payload`**

Create `unlit/modules/runs/application/logic/done_payload.py`:

```python
from collections.abc import Sequence
from typing import Any

from unlit.modules.runs.domain.supervisor_plan import PlannedStory


def done_payload(
    run_id: str,
    levels: Sequence[Sequence[PlannedStory]],
    completed: list[str],
    tips: list[dict[str, str]],
    warnings: list[str],
) -> dict[str, Any]:
    """The report of a run whose lanes all finished clean; a new dict.

    Keys in order: `done` (`True`), `run_id`, `levels` (one `{"level": index, "stories": [story ids]}` per wave of
    `levels`, `index` counted from 0 in the order given, the stories in wave order), then `completed`, `tips` and
    `warnings`, each the list given, the same object. There is no `integrated` key.
    """
    return {
        "done": True,
        "run_id": run_id,
        "levels": [
            {"level": index, "stories": [planned.story.id for planned in level]}
            for index, level in enumerate(levels)
        ],
        "completed": completed,
        "tips": tips,
        "warnings": warnings,
    }
```

- [ ] **Step 4: Run them to see them pass**

Run: `timeout 300 uv run pytest tests/modules/runs/application/logic/test_done_payload.py -q`
Expected: 4 passed.

- [ ] **Step 5: Write the failing test of `RecordedMilestoneRun`**

In `tests/modules/runs/domain/test_preflight.py`, change the import line

```python
from unlit.modules.runs.domain.preflight import BoardPreflight, CardPreflight, MilestonePreflight
```

to

```python
from unlit.modules.runs.domain.preflight import BoardPreflight, CardPreflight, MilestonePreflight, RecordedMilestoneRun
```

and append at the end of the file:

```python
def a_recorded_run() -> RecordedMilestoneRun:
    story = StoryRun(card_id="c1", title="story", level=0, status="pending", tip_branch=CARD_BRANCH)
    subtask = SubtaskRun(card_id="c2", branch=CARD_BRANCH, base_branch="main", status="pending")
    return RecordedMilestoneRun(run_id=RUN_ID, token="lease-token", rows={"c1": (story, {"c2": subtask})}, checkpoints=None)


def test_a_recorded_milestone_run_is_frozen_and_equal_by_value():
    recorded = a_recorded_run()

    with pytest.raises(FrozenInstanceError):
        recorded.token = "other"  # type: ignore[misc]

    assert (recorded == a_recorded_run(), recorded.token, recorded.checkpoints) == (True, "lease-token", None)
```

- [ ] **Step 6: Run it to see it fail**

Run: `timeout 300 uv run pytest tests/modules/runs/domain/test_preflight.py -q`
Expected: FAIL at collection, `ImportError: cannot import name 'RecordedMilestoneRun'`.

- [ ] **Step 7: Add `RecordedMilestoneRun`**

In `unlit/modules/runs/domain/preflight.py`, add the import of `RunCheckpoint` after the `models` import:

```python
from unlit.modules.runs.domain.models import Run, StoryRun, SubtaskRun
from unlit.modules.runs.domain.published import Card, CardNode
from unlit.modules.runs.domain.resume import RunCheckpoint
from unlit.modules.runs.domain.supervisor_plan import PlannedStory
```

and insert this class right after `MilestonePreflight` (before `CardPreflight`):

```python
@dataclass(frozen=True)
class RecordedMilestoneRun:
    """A milestone run past its recorded stage: its lease held, its run row and its plan rows written.

    `run_id` is the run, `token` the lease token its hold yielded, `rows` the plan rows recorded, keyed by story id and,
    within a story, by subtask id. `checkpoints` are what a resume continues, keyed by card id, and `None` on a fresh
    run. Equal by value.
    """

    run_id: str
    token: str
    rows: dict[str, tuple[StoryRun, dict[str, SubtaskRun]]]
    checkpoints: dict[str, RunCheckpoint] | None
```

(`unlit.modules.runs.domain.resume` imports nothing from `preflight`, so there is no cycle; check with
`grep -n "^from\|^import" unlit/modules/runs/domain/resume.py`.)

- [ ] **Step 8: Run the tests and the gates**

Run: `timeout 300 uv run pytest tests/modules/runs/domain/test_preflight.py tests/modules/runs/application/logic/test_done_payload.py -q`
Expected: all pass.

Run: `timeout 900 uv run pytest -q && uv run ruff check && timeout 600 uv run xarch check --strict`
Expected: all green. If `xarch check --strict` reports `done_payload` or `RecordedMilestoneRun` as unused (no source
caller yet), do not work around it: keep the finding, finish Task 2 (its first caller) before committing, and commit
Tasks 1 and 2 together with both messages.

- [ ] **Step 9: Commit**

```bash
git add unlit/modules/runs/application/logic/done_payload.py unlit/modules/runs/domain/preflight.py \
  tests/modules/runs/application/logic/test_done_payload.py tests/modules/runs/domain/test_preflight.py
git commit -m "feat(runs): done_payload, the clean run's report, and RecordedMilestoneRun"
```

---

### Task 2: The engine

**Files:**
- Modify: `unlit/modules/runs/application/ports/run_records.py` (add `controlled_async` after `controlled`)
- Modify: `tests/fakes/fake_run_records.py` (add `controlled_async` after `controlled`; widen the docstring)
- Modify: `tests/modules/runs/application/ports/test_run_records.py` (append two tests)
- Create: `unlit/modules/runs/application/services/milestone_engine_service.py`
- Create: `tests/modules/runs/application/services/story_rig.py`
- Create: `tests/modules/runs/application/services/test_milestone_engine_service.py`

**Interfaces:**
- Consumes (Task 1): `done_payload(...)`, `RecordedMilestoneRun(run_id, token, rows, checkpoints)`.
- Consumes (existing): `RunRecords.hold(run_id, claims) -> AbstractContextManager[str]`, `RunRecords.record_run(run)`,
  `PlanRecordService.record_plan(levels, *, root, branch_prefix) -> dict[str, tuple[StoryRun, dict[str, SubtaskRun]]]`,
  `RepositoryUpkeepService.reroll_stale_stories(stories, root) -> list[str]`,
  `CommentOutboxService.enqueue(comment, *, run_id, now)`, `CommentOutboxService.flush(repo_dir, *, run_id=None, card_ids=None) -> list[str]`,
  `SuperviseService.supervise(plan, *, repo_dir, commands, allow_no_verification, task_digest, max_concurrent, stop, slots=None) -> list[LaneOutcome]`,
  `supervisor_plan(stories, levels, rows, *, branch_prefix, base_branch, checkpoints=None) -> SupervisorPlan`,
  `milestone_card_ids(milestone_id, stories) -> list[str]`, `bases_payload(outcomes)`, `with_bases(payload, built)`,
  `controlled_payload(run_id, command, outcomes, warnings)`, `escalated_payload(run_id, primary_story, outcomes, warnings)`,
  `compose_canceled(*, run_id, card_id, before_phase, branch, relaunch) -> Comment`,
  `compose_run_end(*, run_id, milestone_id, token, payload) -> Comment`, `CANCELED` (`unlit.kernel.logic.canceled`).
- Produces:
  - `RunRecords.controlled_async[T](self, work: Awaitable[T], *, token: str, stop: StopSignal) -> T` (async).
  - `FakeRunRecords.controlled_async` (journal `("controlled", token)` … `("closed", token)`).
  - `SuperviseFactory = Callable[[Run], SuperviseService]` in `milestone_engine_service.py`.
  - `MilestoneEngineService(records: RunRecords, plans: PlanRecordService, upkeep: RepositoryUpkeepService, comments: CommentOutboxService, supervisors: SuperviseFactory, clock: Clock, task_digest: str)`
    with `recorded(pre: MilestonePreflight)` (a context manager yielding `RecordedMilestoneRun`) and
    `async run(pre, recorded, *, commands: Sequence[str] = (), allow_no_verification: bool = False, slots: asyncio.Semaphore | None = None) -> dict[str, Any]`.
  - `tests/modules/runs/application/services/story_rig.py`: `Rig`, `a_bare_rig()`, `a_rig()`, constants `ROOT`, `NOW`,
    `TOKEN`, `TASK_DIGEST`, `A`, `B`, `A1`, `A2`, `B1`, `A1_BRANCH`, `A2_BRANCH`, `B1_BRANCH`, `RUN_ID`, `RECORDS`,
    helpers `started_run(story=A, config=None)`, `post(comment)`, `run_end(report, total=2)`. Task 3 adds
    `Rig.run_story`.

- [ ] **Step 1: Write the failing port tests**

Append to `tests/modules/runs/application/ports/test_run_records.py` (it already defines `RecordingStop` and imports
`pytest`, `FakeRunRecords`, `RunRecords`, `StopSignal`); add `import asyncio` as the first import of the file:

```python
def test_controlled_async_applies_its_controls_in_order_then_awaits_the_work():
    fake = FakeRunRecords(controls=("pause", "cancel"))
    port: RunRecords = fake
    stop = RecordingStop()
    seen: list[tuple] = []

    async def work() -> str:
        seen.append((list(stop.commands), list(fake.journal)))
        return "answer"

    answer = asyncio.run(port.controlled_async(work(), token="t-7", stop=stop))

    assert (answer, seen, stop.requested, fake.journal) == (
        "answer", [(["pause", "cancel"], [("controlled", "t-7")])], "cancel",
        [("controlled", "t-7"), ("closed", "t-7")],
    )


def test_controlled_async_lets_an_exception_of_the_work_through():
    fake = FakeRunRecords()
    port: RunRecords = fake
    failure = RuntimeError("the lanes crashed")

    async def work() -> str:
        raise failure

    with pytest.raises(RuntimeError) as caught:
        asyncio.run(port.controlled_async(work(), token="t-7", stop=StopSignal()))

    assert (caught.value, fake.journal) == (failure, [("controlled", "t-7")])
```

- [ ] **Step 2: Run them to see them fail**

Run: `timeout 300 uv run pytest tests/modules/runs/application/ports/test_run_records.py -q`
Expected: the two new tests FAIL with `AttributeError: 'FakeRunRecords' object has no attribute 'controlled_async'`.

- [ ] **Step 3: Add the port method and the fake's**

In `unlit/modules/runs/application/ports/run_records.py`, change the first import to

```python
from collections.abc import Awaitable, Callable, Sequence
```

and insert after `controlled`:

```python
    async def controlled_async[T](self, work: Awaitable[T], *, token: str, stop: StopSignal) -> T:
        """Await `work` and answer its result, applying every control request (`unlit pause`, `unlit cancel`)
        addressed to the lease `token` as `stop.request(command)` while it runs; a control never cancels `work`. When
        `work` returns, the lease stops accepting requests and the ones still unhandled are applied once more. An
        exception of `work`, a cancellation included, propagates unchanged."""
        ...
```

In `tests/fakes/fake_run_records.py`, change the first import to

```python
from collections.abc import Awaitable, Callable, Iterable, Iterator, Mapping, Sequence
```

insert after `controlled`:

```python
    async def controlled_async[T](self, work: Awaitable[T], *, token: str, stop: StopSignal) -> T:
        self.journal.append(("controlled", token))
        for command in self.controls:
            stop.request(command)
        answer = await work
        self.journal.append(("closed", token))
        return answer
```

and in the class docstring replace the last sentence

```
    exception through. `controlled(work, token=..., stop=...)` appends `("controlled", token)`, calls
    `stop.request(command)` for each of `controls` in order, runs `work`, then appends `("closed", token)` and answers
    its result; an exception of `work` propagates with `("closed", token)` not appended.
```

with

```
    exception through. `controlled(work, token=..., stop=...)` appends `("controlled", token)`, calls
    `stop.request(command)` for each of `controls` in order, runs `work`, then appends `("closed", token)` and answers
    its result; an exception of `work` propagates with `("closed", token)` not appended. `controlled_async` does the
    same, awaiting `work` in place of calling it, and writes the same journal entries.
```

- [ ] **Step 4: Run the port tests to see them pass**

Run: `timeout 300 uv run pytest tests/modules/runs/application/ports/test_run_records.py -q`
Expected: all pass.

- [ ] **Step 5: Write the shared rig**

Create `tests/modules/runs/application/services/story_rig.py`:

```python
import asyncio
from collections.abc import Set
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from tests.fakes.fake_clock import FakeClock
from tests.fakes.fake_graph_runner import FakeGraphRunner
from tests.fakes.fake_outbox_records import FakeOutboxRecords
from tests.fakes.fake_run_records import FakeRunRecords
from tests.fakes.fake_runs_board import FakeRunsBoard
from tests.fakes.fake_subtask_driver import FakeSubtaskDriver
from tests.fakes.fake_subtask_walker import FakeSubtaskWalker
from tests.fakes.fake_workflow_steps import FakeWorkflowSteps
from tests.modules.runs.application.services.board_seeds import MILESTONE, PREFIX, seed_milestone, seed_story
from tests.modules.runs.builders import a_plan_id
from unlit.modules.runs.application.logic.comments import compose_run_end
from unlit.modules.runs.application.logic.run_id import mint_run_id
from unlit.modules.runs.application.logic.stack_geometry import subtask_branch
from unlit.modules.runs.application.services.base_only_lane_service import BaseOnlyLaneService
from unlit.modules.runs.application.services.bases_service import BasesService
from unlit.modules.runs.application.services.comment_outbox_service import CommentOutboxService
from unlit.modules.runs.application.services.lane_service import LaneService
from unlit.modules.runs.application.services.milestone_engine_service import MilestoneEngineService
from unlit.modules.runs.application.services.plan_record_service import PlanRecordService
from unlit.modules.runs.application.services.repository_upkeep_service import RepositoryUpkeepService
from unlit.modules.runs.application.services.story_census_service import StoryCensusService
from unlit.modules.runs.application.services.story_preflight_service import StoryPreflightService
from unlit.modules.runs.application.services.story_recorder_service import StoryRecorderService
from unlit.modules.runs.application.services.supervise_service import SuperviseService
from unlit.modules.runs.domain.census import SubtaskPlan
from unlit.modules.runs.domain.comment import Comment
from unlit.modules.runs.domain.models import Run, RunConfig
from unlit.modules.runs.domain.preflight import MilestonePreflight
from unlit.modules.runs.domain.resume import MILESTONE_WORKFLOW

ROOT = Path("/w/repo")
NOW = datetime(2026, 9, 30, 8, 0, 30, tzinfo=UTC)
TOKEN = "lease-token"
TASK_DIGEST = "task-digest-1"
A, B = a_plan_id(1), a_plan_id(2)
A1, A2, B1 = a_plan_id(11), a_plan_id(12), a_plan_id(21)
A1_BRANCH = subtask_branch(PREFIX, SubtaskPlan(A1, "Story 1 subtask 1", "todo"))
A2_BRANCH = subtask_branch(PREFIX, SubtaskPlan(A2, "Story 1 subtask 2", "todo"))
B1_BRANCH = subtask_branch(PREFIX, SubtaskPlan(B1, "Story 2 subtask 1", "todo"))
RUN_ID = mint_run_id(A, NOW)
RECORDS = frozenset({"hold", "record_run", "record_story", "record_subtask", "supervisors", "controlled", "closed", "release"})


@dataclass
class Rig:
    journal: list[tuple]
    board: FakeRunsBoard
    records: FakeRunRecords
    steps: FakeWorkflowSteps
    driver: FakeSubtaskDriver
    outbox: FakeOutboxRecords
    clock: FakeClock
    graph: FakeGraphRunner = field(default_factory=FakeGraphRunner)
    built: list[Run] = field(default_factory=list)
    factory_error: BaseException | None = None

    def supervisors(self, run: Run) -> SuperviseService:
        self.journal.append(("supervisors", run.id))
        if self.factory_error is not None:
            raise self.factory_error
        self.built.append(run)
        bases = BasesService(self.steps, FakeSubtaskWalker((), self.journal), self.records)
        lane = LaneService(
            self.records, self.board, bases, BaseOnlyLaneService(bases, self.records), self.driver, StoryRecorderService,
        )
        return SuperviseService(self.graph, lane)

    def preflights(self) -> StoryPreflightService:
        return StoryPreflightService(
            self.records, self.board, self.clock, RepositoryUpkeepService(self.steps), StoryCensusService(self.steps),
        )

    def engine(self) -> MilestoneEngineService:
        return MilestoneEngineService(
            self.records,
            PlanRecordService(self.records),
            RepositoryUpkeepService(self.steps),
            CommentOutboxService(self.outbox, self.board, self.clock),
            self.supervisors,
            self.clock,
            TASK_DIGEST,
        )

    def preflight(self, story: str = A, **overrides: Any) -> MilestonePreflight:
        given: dict[str, Any] = {"root": ROOT, "base_branch": "main", "branch_prefix": PREFIX}
        given.update(overrides)
        return self.preflights().preflight(story, **given)

    def run_engine(self, pre: MilestonePreflight | None = None, **given: Any) -> dict[str, Any]:
        preflight = self.preflight() if pre is None else pre
        engine = self.engine()

        async def whole() -> dict[str, Any]:
            with engine.recorded(preflight) as recorded:
                return await engine.run(preflight, recorded, **given)

        return asyncio.run(whole())

    def names(self, kept: Set[str]) -> list[str]:
        return [entry[0] for entry in self.journal if entry[0] in kept]

    def timeline(self, kept: Set[str]) -> list[str]:
        names = [entry[0] for entry in self.journal]
        for offset, (name, _key, witnessed) in enumerate(self.outbox.calls):
            names.insert(int(witnessed) + offset, name)
        return [name for name in names if name in kept]

    def driven(self) -> list[tuple]:
        return [entry for entry in self.journal if entry[0] == "drive"]

    def runs(self) -> list[Run]:
        return [entry[1] for entry in self.journal if entry[0] == "record_run"]

    def statuses(self) -> dict[str, str]:
        found: dict[str, str] = {}
        for entry in self.journal:
            if entry[0] == "record_run":
                found["run"] = entry[1].status
            elif entry[0] == "record_story":
                found[entry[1].card_id] = entry[1].status
            elif entry[0] == "record_subtask":
                found[entry[2].card_id] = entry[2].status
        return found

    def posts(self) -> list[tuple]:
        return [write for write in self.board.board.writes if write[0] == "comment_add"]


def a_bare_rig() -> Rig:
    journal: list[tuple] = []
    board = FakeRunsBoard()
    seed_milestone(board.board)
    return Rig(
        journal,
        board,
        FakeRunRecords(journal),
        FakeWorkflowSteps(journal=journal),
        FakeSubtaskDriver({}, journal),
        FakeOutboxRecords(witness=lambda: len(journal)),
        FakeClock(NOW),
    )


def a_rig() -> Rig:
    rig = a_bare_rig()
    seed_story(rig.board.board, MILESTONE, 1, subtasks=2)
    seed_story(rig.board.board, MILESTONE, 2, subtasks=1)
    return rig


def started_run(story: str = A, config: RunConfig | None = None) -> Run:
    return Run(
        id=mint_run_id(story, NOW),
        workflow=MILESTONE_WORKFLOW,
        repo_dir=ROOT,
        base_branch="main",
        branch_prefix=PREFIX,
        status="started",
        started_at=NOW,
        config=RunConfig(max_concurrent_stories=1, story_id=story) if config is None else config,
        milestone_id=MILESTONE,
    )


def post(comment: Comment) -> tuple:
    return ("comment_add", comment.card_id, comment.body, "unlit")


def run_end(report: dict[str, Any], total: int = 2) -> Comment:
    return compose_run_end(run_id=RUN_ID, milestone_id=MILESTONE, token=TOKEN, payload={**report, "total": total})
```

Check before going on: `seed_story`'s subtask titles are `Story <n> subtask <k>` and `branch_of` in `board_seeds.py`
derives the branch the same way (`subtask_branch(PREFIX, SubtaskPlan(card.id, card.title, card.status))`); if
`task_branch` reads the status, the `"todo"` above matches a fresh seed. If a test later shows a branch mismatch,
compute the constant from `branch_of` on a seeded board instead; never change `board_seeds.py`.

- [ ] **Step 6: Write the failing engine tests**

Create `tests/modules/runs/application/services/test_milestone_engine_service.py`:

```python
import asyncio
from collections.abc import Callable
from dataclasses import replace
from datetime import timedelta
from typing import Literal

import pytest

from tests.modules.runs.application.services.board_seeds import MILESTONE, seed_story
from tests.modules.runs.application.services.story_rig import (
    A1,
    A1_BRANCH,
    A2,
    A2_BRANCH,
    NOW,
    ROOT,
    RUN_ID,
    TOKEN,
    A,
    Rig,
    a_bare_rig,
    a_rig,
    post,
    run_end,
)
from tests.modules.runs.graph_works import Killed
from unlit.kernel.stop import Command, StopSignal
from unlit.modules.runs.application.logic.comments import compose_canceled
from unlit.modules.runs.application.logic.worktree_path import worktree_for
from unlit.modules.runs.domain.claims import ClaimHolder, LeaseHolder
from unlit.modules.runs.domain.errors import (
    BoardLockError,
    CardStatusError,
    ClaimedError,
    ClaimHeldError,
    LeaseHeldError,
    RunIsLiveError,
)
from unlit.modules.runs.domain.models import StoryRun, SubtaskRun
from unlit.modules.runs.domain.steps import SubtaskDrive

OTHER_RUN = "20260930T075900Z-0000beef"
BEAT = NOW - timedelta(seconds=12.9)
EARLIER = NOW - timedelta(hours=1)
LIVE_LEASE = LeaseHolder(run_id=RUN_ID, pid=4242, host="box", heartbeat_at=BEAT)
CLAIM_AFTER = ClaimHolder(key=f"card:{MILESTONE}", run_id=OTHER_RUN, pid=4242, host="box", heartbeat_at=BEAT)
LOCK_BUSY = BoardLockError("the board lock is busy", kind="LockTimeoutError")
LEFTOVER = f"{OTHER_RUN}/{MILESTONE}/done"
RUN_END_KEY = f"{RUN_ID}/{MILESTONE}/run-end:{TOKEN}"
RELAUNCH = f"unlit run --milestone {MILESTONE}"
ESCALATED = SubtaskDrive("escalated", "review", "gave up")
STOPPED_AT_IMPLEMENT = SubtaskDrive("stopped", before_phase="implement")
CANCEL_A1 = compose_canceled(run_id=RUN_ID, card_id=A1, before_phase="implement", branch=A1_BRANCH, relaunch=RELAUNCH)
ESCALATION = {"level": 0, "story": A, "subtask": A1, "failed_phase": "review", "detail": "gave up"}
ORDERED = frozenset({
    "hold", "record_run", "pending_comments", "set_card_status", "supervisors", "controlled", "closed",
    "enqueue_comment", "mark_comment_posted", "release",
})

CLEAN = {
    "done": True,
    "run_id": RUN_ID,
    "levels": [{"level": 0, "stories": [A]}],
    "completed": [A1, A2],
    "tips": [{"story": A, "tip": A2_BRANCH}],
    "warnings": [],
}
CANCELED = {
    "canceled": True,
    "run_id": RUN_ID,
    "stopped": [{"story": A, "subtask": A1, "before_phase": "implement"}],
    "completed": [],
    "pending": [],
    "warnings": [],
}
PAUSED = {
    "paused": True,
    "run_id": RUN_ID,
    "stopped": [{"story": A, "subtask": A1, "before_phase": None}],
    "completed": [],
    "pending": [],
    "warnings": [],
    "resume": f"unlit resume {RUN_ID}",
}
ESCALATED_REPORT = {
    "escalated": True,
    "run_id": RUN_ID,
    "level": 0,
    "story": A,
    "subtask": A1,
    "failed_phase": "review",
    "detail": "gave up",
    "warnings": [],
}
CANCELED_WITH_AN_ESCALATION = {
    "canceled": True,
    "run_id": RUN_ID,
    "stopped": [],
    "completed": [],
    "pending": [],
    "warnings": [],
    "escalations": [ESCALATION],
}


class CountingSlots(asyncio.Semaphore):
    def __init__(self) -> None:
        super().__init__(1)
        self.acquired = 0

    async def acquire(self) -> Literal[True]:
        self.acquired += 1
        return await super().acquire()


def requesting(command: Command, answer: SubtaskDrive) -> Callable[[StopSignal], SubtaskDrive]:
    def drive(stop: StopSignal) -> SubtaskDrive:
        stop.request(command)
        return answer

    return drive


def board_back(rig: Rig) -> Callable[[StopSignal], SubtaskDrive]:
    def drive(stop: StopSignal) -> SubtaskDrive:
        rig.board.lock_error = None
        return SubtaskDrive("done")

    return drive


def refused(key: str, attempt: int) -> str:
    return f"board comment {key} on card {MILESTONE} not posted (attempt {attempt} of 3), will retry: the board lock is busy"


def a_stale_rig() -> Rig:
    rig = a_bare_rig()
    seed_story(rig.board.board, MILESTONE, 1, subtasks=2, subtask_status="done")
    return rig


def test_recorded_holds_the_lease_then_records_the_run_started_and_the_plan_pending():
    rig = a_rig()
    pre = rig.preflight()
    before = len(rig.journal)

    with rig.engine().recorded(pre) as recorded:
        inside = rig.journal[before:]

    story_row = StoryRun(card_id=A, title="Story 1", level=0, status="pending", tip_branch=A2_BRANCH)
    a1_row = SubtaskRun(
        card_id=A1, branch=A1_BRANCH, base_branch="main", status="pending", worktree_path=worktree_for(ROOT, A1_BRANCH),
    )
    a2_row = SubtaskRun(
        card_id=A2, branch=A2_BRANCH, base_branch=A1_BRANCH, status="pending",
        worktree_path=worktree_for(ROOT, A2_BRANCH),
    )
    assert inside == [
        ("hold", RUN_ID, tuple(pre.keys)),
        ("record_run", pre.run_record),
        ("record_story", story_row),
        ("record_subtask", A, a1_row),
        ("record_subtask", A, a2_row),
    ]
    assert (
        recorded.run_id, recorded.token, recorded.rows, recorded.checkpoints, rig.built, rig.outbox.calls,
        rig.driven(), rig.journal[-1],
    ) == (RUN_ID, TOKEN, {A: (story_row, {A1: a1_row, A2: a2_row})}, None, [], [], [], ("release", TOKEN))


@pytest.mark.parametrize("refusal, resumed, error, cause, message, holds", [
    pytest.param(LIVE_LEASE, False, RunIsLiveError, LeaseHeldError,
                 f"run {RUN_ID} is still running in pid 4242 on box (heartbeat 12s ago); wait for it to exit, or"
                 f" `unlit status {RUN_ID}`",
                 True, id="lease-held"),
    pytest.param(CLAIM_AFTER, False, ClaimedError, ClaimHeldError,
                 f"card {MILESTONE} is being driven by run {OTHER_RUN} (pid 4242 on box, heartbeat 12s ago); wait for"
                 f" it, or `unlit pause {OTHER_RUN}`",
                 True, id="claim-taken"),
    pytest.param(None, True, ValueError, type(None),
                 f"run {RUN_ID} is a resume: the recorded stage of a resume is not built",
                 False, id="resumed"),
])
def test_recorded_refuses_on_entry_with_nothing_written(refusal, resumed, error, cause, message, holds):
    rig = a_rig()
    rig.records.refusal = refusal
    pre = rig.preflight()
    if resumed:
        pre = replace(pre, resumed=pre.run_record)
    before = len(rig.journal)

    with pytest.raises(error) as raised, rig.engine().recorded(pre):
        pass

    held = [("hold", RUN_ID, tuple(pre.keys))] if holds else []
    assert (str(raised.value), type(raised.value.__cause__), rig.journal[before:], rig.built, rig.outbox.calls) == (
        message, cause, held, [], [],
    )


@pytest.mark.parametrize("raised", [
    pytest.param(RuntimeError("the block failed"), id="runtime-error"),
    pytest.param(KeyboardInterrupt(), id="keyboard-interrupt"),
])
def test_an_exception_inside_recorded_propagates_and_releases_the_hold(raised):
    rig = a_rig()
    pre = rig.preflight()

    with pytest.raises(type(raised)) as caught, rig.engine().recorded(pre):
        raise raised

    assert (caught.value, rig.journal[-1], [run.status for run in rig.runs()]) == (raised, ("release", TOKEN), ["started"])


def test_a_clean_run_flushes_rerolls_and_drives_before_it_records_and_comments():
    rig = a_stale_rig()

    rig.run_engine()

    assert (rig.timeline(ORDERED), ("set_card_status", ROOT, A2, "done") in rig.journal, rig.runs()[-1].status) == (
        [
            "hold", "record_run", "pending_comments", "set_card_status", "supervisors", "controlled", "closed",
            "record_run", "enqueue_comment", "pending_comments", "mark_comment_posted", "release",
        ],
        True,
        "done",
    )


@pytest.mark.parametrize("drive, controls, status, report, cancels", [
    pytest.param(requesting("cancel", STOPPED_AT_IMPLEMENT), (), "canceled", CANCELED, [CANCEL_A1], id="canceled"),
    pytest.param(None, ("pause",), "stopped", PAUSED, [], id="paused"),
    pytest.param(ESCALATED, (), "escalated", ESCALATED_REPORT, [], id="escalated"),
    pytest.param(requesting("pause", ESCALATED), (), "escalated", {**ESCALATED_REPORT, "control": "pause"}, [],
                 id="escalated-under-pause"),
    pytest.param(requesting("cancel", ESCALATED), (), "canceled", CANCELED_WITH_AN_ESCALATION, [],
                 id="cancel-with-an-escalated-lane"),
    pytest.param(None, (), "done", CLEAN, [], id="clean"),
])
def test_a_story_run_ends(drive, controls, status, report, cancels):
    rig = a_rig()
    if drive is not None:
        rig.driver.drives[A1] = drive
    rig.records.controls = controls

    answer = rig.run_engine()

    assert (list(answer.items()), rig.runs()[-1].status, rig.posts()) == (
        list(report.items()), status, [post(comment) for comment in cancels] + [post(run_end(report))],
    )


def test_the_cancel_comment_names_the_branch_of_the_recorded_row():
    rig = a_rig()
    rig.driver.drives[A1] = requesting("cancel", STOPPED_AT_IMPLEMENT)
    pre = rig.preflight()
    engine = rig.engine()

    async def moved() -> dict:
        with engine.recorded(pre) as recorded:
            story_row, subtask_rows = recorded.rows[A]
            elsewhere = {**subtask_rows, A1: subtask_rows[A1].model_copy(update={"branch": "m3/elsewhere"})}
            return await engine.run(pre, replace(recorded, rows={A: (story_row, elsewhere)}))

    asyncio.run(moved())

    assert rig.posts()[0] == post(compose_canceled(
        run_id=RUN_ID, card_id=A1, before_phase="implement", branch="m3/elsewhere", relaunch=RELAUNCH,
    ))


def test_a_stale_story_is_rerolled_and_its_warning_reported():
    rig = a_stale_rig()
    rig.steps.status_failures[A2] = CardStatusError("the board refused the rollup")

    report = rig.run_engine()

    assert (report["done"], report["warnings"], rig.runs()[-1].status) == (
        True, [f"could not re-roll stale story {A} through subtask {A2}: the board refused the rollup"], "done",
    )


def test_a_start_flush_the_board_refuses_is_a_warning_and_the_run_goes_on():
    rig = a_rig()
    rig.outbox.enqueue_comment(run_id=OTHER_RUN, card_id=MILESTONE, key=LEFTOVER, body="left over", now=EARLIER)
    rig.board.lock_error = LOCK_BUSY
    rig.driver.drives[A1] = board_back(rig)

    report = rig.run_engine()

    assert (report["warnings"], report["completed"], rig.runs()[-1].status, [write[1:3] for write in rig.posts()]) == (
        [refused(LEFTOVER, 1)], [A1, A2], "done", [(MILESTONE, "left over"), (MILESTONE, run_end(report).body)],
    )


def test_a_refused_run_end_comment_is_one_more_warning():
    rig = a_rig()
    rig.board.lock_error = LOCK_BUSY

    report = rig.run_engine()

    assert (list(report.items()), rig.runs()[-1].status, rig.posts()) == (
        list({**CLEAN, "warnings": [refused(RUN_END_KEY, 1)]}.items()), "done", [],
    )


def test_the_warnings_are_one_list_start_flush_lanes_then_comments():
    rig = a_rig()
    rig.outbox.enqueue_comment(run_id=OTHER_RUN, card_id=MILESTONE, key=LEFTOVER, body="left over", now=EARLIER)
    rig.board.lock_error = LOCK_BUSY
    rig.driver.drives[A1] = SubtaskDrive("done", warnings=("w1",))

    report = rig.run_engine()

    assert report["warnings"] == [refused(LEFTOVER, 1), "w1", refused(LEFTOVER, 2), refused(RUN_END_KEY, 1)]


@pytest.mark.parametrize("where, raised", [
    pytest.param("factory", RuntimeError("no launcher"), id="the-supervisor-factory-raises"),
    pytest.param("lane", KeyboardInterrupt(), id="a-lanes-keyboard-interrupt"),
    pytest.param("lane", Killed(), id="a-lanes-plain-base-exception"),
])
def test_the_lanes_raising_leaves_no_final_row_and_no_comment(where, raised):
    rig = a_rig()
    if where == "factory":
        rig.factory_error = raised
    else:
        rig.driver.drives[A1] = raised

    with pytest.raises(type(raised)) as caught:
        rig.run_engine()

    assert (
        caught.value, [run.status for run in rig.runs()], [name for name, _key, _witnessed in rig.outbox.calls],
        rig.posts(), rig.journal[-1],
    ) == (raised, ["started"], ["pending_comments"], [], ("release", TOKEN))


def test_run_refuses_a_preflight_without_a_story():
    rig = a_rig()
    pre = rig.preflight()
    config = pre.run_record.config.model_copy(update={"story_id": None})
    milestone_run = replace(pre, run_record=pre.run_record.model_copy(update={"config": config}))

    with pytest.raises(ValueError, match="is a milestone run") as caught:
        rig.run_engine(milestone_run)

    assert (str(caught.value), rig.outbox.calls, rig.built, [run.status for run in rig.runs()], rig.journal[-1]) == (
        f"run {RUN_ID} is a milestone run: its Integrate is not built", [], [], ["started"], ("release", TOKEN),
    )


def test_slots_given_are_the_supervisors_slots():
    rig = a_rig()
    slots = CountingSlots()

    report = rig.run_engine(slots=slots)

    assert (slots.acquired, report["completed"]) == (1, [A1, A2])
```

- [ ] **Step 7: Run them to see them fail**

Run: `timeout 300 uv run pytest tests/modules/runs/application/services/test_milestone_engine_service.py -q`
(ruff's isort ranks constants before names, so `A` follows `TOKEN` in the import blocks; if `uv run ruff check` still reports
I001 on a test file, `uv run ruff check --fix` it.)
Expected: FAIL at collection, `ModuleNotFoundError: No module named 'unlit.modules.runs.application.services.milestone_engine_service'`
(raised from `story_rig.py`).

- [ ] **Step 8: Write `MilestoneEngineService`**

Create `unlit/modules/runs/application/services/milestone_engine_service.py`:

```python
import asyncio
from collections.abc import Callable, Iterator, Sequence
from contextlib import ExitStack, contextmanager
from typing import Any

from unlit.kernel.logic.canceled import CANCELED
from unlit.kernel.stop import StopSignal
from unlit.kernel.time import Clock
from unlit.modules.runs.application.logic.bases_payload import bases_payload, with_bases
from unlit.modules.runs.application.logic.comments import compose_canceled, compose_run_end
from unlit.modules.runs.application.logic.controlled_payload import controlled_payload
from unlit.modules.runs.application.logic.done_payload import done_payload
from unlit.modules.runs.application.logic.escalated_payload import escalated_payload
from unlit.modules.runs.application.logic.milestone_card_ids import milestone_card_ids
from unlit.modules.runs.application.logic.supervisor_plan import supervisor_plan
from unlit.modules.runs.application.ports.run_records import RunRecords
from unlit.modules.runs.application.services.comment_outbox_service import CommentOutboxService
from unlit.modules.runs.application.services.plan_record_service import PlanRecordService
from unlit.modules.runs.application.services.repository_upkeep_service import RepositoryUpkeepService
from unlit.modules.runs.application.services.supervise_service import SuperviseService
from unlit.modules.runs.domain.errors import ClaimedError, ClaimHeldError, LeaseHeldError, RunIsLiveError
from unlit.modules.runs.domain.lane import LaneOutcome
from unlit.modules.runs.domain.models import Run
from unlit.modules.runs.domain.preflight import MilestonePreflight, RecordedMilestoneRun

SuperviseFactory = Callable[[Run], SuperviseService]
"""Builds the lanes' supervisor bound to the run `run`: its lanes write through the run's records and drive with a
driver whose agents run with `run.config`'s launcher, harness timeouts and limit wait."""


class MilestoneEngineService:
    """Stages 2 and 3 of a fresh milestone run that runs one story: the recorded stage under the run's lease, then the
    engine that drives the run's lanes to its report. Writes through `RunRecords` and the services it is given, with
    time from `Clock`; `task_digest` is the current digest of the `task` workflow. Construction does nothing."""

    def __init__(
        self,
        records: RunRecords,
        plans: PlanRecordService,
        upkeep: RepositoryUpkeepService,
        comments: CommentOutboxService,
        supervisors: SuperviseFactory,
        clock: Clock,
        task_digest: str,
    ) -> None:
        self._records = records
        self._plans = plans
        self._upkeep = upkeep
        self._comments = comments
        self._supervisors = supervisors
        self._clock = clock
        self._task_digest = task_digest

    @contextmanager
    def recorded(self, pre: MilestonePreflight) -> Iterator[RecordedMilestoneRun]:
        """Hold the run's lease with `pre.keys`, record the run and its plan, and yield the recorded run.

        A resumed `pre` raises `ValueError` on entry, nothing held or written. A lease another live process holds is
        `RunIsLiveError` and a key another run took since the preflight is `ClaimedError`, each raised on entry from
        the records' refusal, nothing written. Under the hold, `pre.run_record` is recorded, then every planned story
        and its remaining subtasks `pending`; the yielded value carries the lease token, those rows and no checkpoints.
        On every exit, an exception or a `BaseException` raised in the block included, the hold is released and the
        exception propagates unchanged; the recorded rows stay.
        """
        if pre.resumed is not None:
            raise ValueError(f"run {pre.run_id} is a resume: the recorded stage of a resume is not built")
        with ExitStack() as stack:
            try:
                token = stack.enter_context(self._records.hold(pre.run_id, pre.keys))
            except LeaseHeldError as error:
                raise RunIsLiveError(error.holder, self._clock.now()) from error
            except ClaimHeldError as error:
                raise ClaimedError(error.holder, self._clock.now()) from error
            self._records.record_run(pre.run_record)
            rows = self._plans.record_plan(pre.levels, root=pre.root, branch_prefix=pre.branch_prefix)
            yield RecordedMilestoneRun(run_id=pre.run_id, token=token, rows=rows, checkpoints=None)

    async def run(
        self,
        pre: MilestonePreflight,
        recorded: RecordedMilestoneRun,
        *,
        commands: Sequence[str] = (),
        allow_no_verification: bool = False,
        slots: asyncio.Semaphore | None = None,
    ) -> dict[str, Any]:
        """Drive the story run `pre`, recorded as `recorded` and called inside `recorded`'s block, to its report.

        A `pre` whose run row names no story raises `ValueError` before anything is flushed or written. Then, in order:
        the milestone's pending comments are posted (a board refusal is a warning and the run goes on); the stale
        stories are re-rolled; the supervisor is built once from `pre.run_record` and every lane runs under live
        control, a pause or cancel reaching every lane through one stop, with `commands` as a tuple and the slots
        `slots` when given. The run row then ends with only its status changed, the first match winning: `canceled`
        on a cancel (one cancel comment on each subtask a lane parked, naming its recorded branch and
        `unlit run --milestone <milestone id>`), `escalated` when a lane escalated (`control: pause` added on a
        pause), `stopped` on a pause, else `done`. One run-end comment is then posted on the milestone. A comment the
        board refuses is one more warning.

        The report is `controlled_payload`'s on a cancel or pause, `escalated_payload`'s on an escalation, else
        `done_payload`'s, with `bases` when a lane built a merged base. Its `warnings` is one list: the start flush's,
        the re-roll's, the lanes' in wave order, then the comments'. An exception of the supervisor, the lanes, a
        record or a flush that is not a board refusal propagates unchanged; one raised by the supervisor or the lanes
        leaves no final run row and posts no comment.
        """
        if pre.run_record.config.story_id is None:
            raise ValueError(f"run {pre.run_id} is a milestone run: its Integrate is not built")
        warnings = self._comments.flush(pre.root, card_ids=milestone_card_ids(pre.milestone_card.id, pre.plan.stories))
        warnings.extend(self._upkeep.reroll_stale_stories(pre.plan.stories, pre.root))
        stop = StopSignal()
        supervise = self._supervisors(pre.run_record)
        plan = supervisor_plan(
            pre.plan.stories, pre.levels, recorded.rows, branch_prefix=pre.branch_prefix,
            base_branch=pre.base_branch, checkpoints=recorded.checkpoints,
        )
        outcomes = await self._records.controlled_async(
            supervise.supervise(
                plan, repo_dir=pre.root, commands=tuple(commands), allow_no_verification=allow_no_verification,
                task_digest=self._task_digest, max_concurrent=pre.max_concurrent, stop=stop, slots=slots,
            ),
            token=recorded.token,
            stop=stop,
        )
        completed: list[str] = []
        for outcome in outcomes:
            completed.extend(outcome.completed)
            warnings.extend(outcome.warnings)
        built = bases_payload(outcomes)
        total = sum(len(story.subtasks) for story in pre.plan.stories)
        if stop.requested == "cancel":
            self._records.record_run(pre.run_record.model_copy(update={"status": CANCELED}))
            payload = with_bases(controlled_payload(pre.run_id, "cancel", outcomes, warnings), built)
            self._comment_cancels(pre, recorded, outcomes, payload)
            return self._run_end(pre, recorded, payload, total)
        if any(outcome.kind == "escalated" for outcome in outcomes):
            self._records.record_run(pre.run_record.model_copy(update={"status": "escalated"}))
            primary = next((outcome.story for outcome in outcomes if outcome.primary), None)
            payload = escalated_payload(pre.run_id, primary, outcomes, warnings)
            if stop.requested == "pause":
                payload["control"] = "pause"
            return self._run_end(pre, recorded, with_bases(payload, built), total)
        if stop.requested == "pause":
            self._records.record_run(pre.run_record.model_copy(update={"status": "stopped"}))
            payload = with_bases(controlled_payload(pre.run_id, "pause", outcomes, warnings), built)
            return self._run_end(pre, recorded, payload, total)
        self._records.record_run(pre.run_record.model_copy(update={"status": "done"}))
        payload = with_bases(done_payload(pre.run_id, pre.levels, completed, pre.tips, warnings), built)
        return self._run_end(pre, recorded, payload, total)

    def _comment_cancels(
        self,
        pre: MilestonePreflight,
        recorded: RecordedMilestoneRun,
        outcomes: Sequence[LaneOutcome],
        payload: dict[str, Any],
    ) -> None:
        for outcome in outcomes:
            if outcome.kind != "stopped" or outcome.subtask is None or outcome.story is None:
                continue
            comment = compose_canceled(
                run_id=pre.run_id,
                card_id=outcome.subtask,
                before_phase=outcome.before_phase,
                branch=recorded.rows[outcome.story][1][outcome.subtask].branch,
                relaunch=f"unlit run --milestone {pre.milestone_card.id}",
            )
            self._comments.enqueue(comment, run_id=pre.run_id, now=self._clock.now())
            payload["warnings"].extend(self._comments.flush(pre.root, card_ids=[comment.card_id]))

    def _run_end(
        self, pre: MilestonePreflight, recorded: RecordedMilestoneRun, payload: dict[str, Any], total: int,
    ) -> dict[str, Any]:
        comment = compose_run_end(
            run_id=pre.run_id, milestone_id=pre.milestone_card.id, token=recorded.token,
            payload={**payload, "total": total},
        )
        self._comments.enqueue(comment, run_id=pre.run_id, now=self._clock.now())
        payload["warnings"].extend(self._comments.flush(pre.root, card_ids=[pre.milestone_card.id]))
        return payload
```

- [ ] **Step 9: Run the engine tests to see them pass**

Run: `timeout 600 uv run pytest tests/modules/runs/application/services/test_milestone_engine_service.py -q`
Expected: 23 passed (1 + 3 + 2 + 1 + 6 + 1 + 1 + 1 + 1 + 1 + 3 + 1 + 1: each table row counts once).

If one fails, read the failure against the spec (§4.4) before changing anything: a wrong expectation in the test is
fixed in the test only when the spec says so; a behaviour the spec states is fixed in the service. Two places worth
checking first if they fail: the finished-story `tips` (`story_tips` lists a story with subtasks even when all are
done) and the `paused` row (`FakeRunRecords.controls` trigger the stop before the lane's first subtask, so the stopped
row's `before_phase` is `None` and `A1`'s row stays `pending`).

- [ ] **Step 10: Run the gates**

Run: `timeout 900 uv run pytest -q && uv run ruff check && timeout 600 uv run xarch check --strict`
Expected: all green. Fix every `ruff` or `xarch` finding by its `fix:` line (for example an import order, or a line
over 140 characters); never by loosening a rule. If `xarch check --strict` flags `_comment_cancels` or `_run_end` as a
method that only forwards, inline it into `run` rather than suppress the finding.

- [ ] **Step 11: Commit**

```bash
git add unlit/modules/runs/application/ports/run_records.py tests/fakes/fake_run_records.py \
  tests/modules/runs/application/ports/test_run_records.py \
  unlit/modules/runs/application/services/milestone_engine_service.py \
  tests/modules/runs/application/services/story_rig.py \
  tests/modules/runs/application/services/test_milestone_engine_service.py
git commit -m "feat(runs): MilestoneEngineService, a fresh story run's recorded stage and engine, over RunRecords.controlled_async"
```

---

### Task 3: The story run

**Files:**
- Create: `unlit/modules/runs/application/services/story_run_service.py`
- Modify: `tests/modules/runs/application/services/story_rig.py` (add `Rig.run_story` and its import)
- Create: `tests/modules/runs/application/services/test_story_run_service.py`

**Interfaces:**
- Consumes (Task 2): `MilestoneEngineService.recorded(pre)`, `MilestoneEngineService.run(pre, recorded, *, commands, allow_no_verification)`;
  the rig and its constants.
- Consumes (existing): `StoryPreflightService.preflight(story, *, root, base_branch, branch_prefix, commands=(), allow_no_verification=False, launcher=None, isolation_warning=None, harness_timeout=None, harness_timeouts=None) -> MilestonePreflight`.
- Produces: `StoryRunService(preflight: StoryPreflightService, engine: MilestoneEngineService)` with
  `async run(story: str, *, root: Path, base_branch: str, branch_prefix: str, commands: Sequence[str] = (), allow_no_verification: bool = False, launcher: Launcher | None = None, isolation_warning: str | None = None, harness_timeout: float | None = None, harness_timeouts: Mapping[str, float] | None = None) -> dict[str, Any]`;
  `Rig.run_story(story=A, **overrides) -> dict[str, Any]`.

- [ ] **Step 1: Add `run_story` to the rig**

In `tests/modules/runs/application/services/story_rig.py`, add the import (keep the import block sorted)

```python
from unlit.modules.runs.application.services.story_run_service import StoryRunService
```

and add this method to `Rig`, right after `run_engine`:

```python
    def run_story(self, story: str = A, **overrides: Any) -> dict[str, Any]:
        given: dict[str, Any] = {"root": ROOT, "base_branch": "main", "branch_prefix": PREFIX}
        given.update(overrides)
        return asyncio.run(StoryRunService(self.preflights(), self.engine()).run(story, **given))
```

- [ ] **Step 2: Write the failing story-run tests**

Create `tests/modules/runs/application/services/test_story_run_service.py`:

```python
import pytest

from tests.modules.runs.application.services.board_seeds import MILESTONE, seed_story
from tests.modules.runs.application.services.story_rig import (
    A1,
    A1_BRANCH,
    A2,
    A2_BRANCH,
    B1,
    B1_BRANCH,
    RECORDS,
    RUN_ID,
    TOKEN,
    A,
    B,
    a_bare_rig,
    a_rig,
    post,
    run_end,
    started_run,
)
from unlit.kernel.stop import StopSignal
from unlit.modules.runs.application.logic.comments import compose_canceled
from unlit.modules.runs.domain.errors import StoryBlockedError
from unlit.modules.runs.domain.models import RunConfig
from unlit.modules.runs.domain.steps import SubtaskDrive

FALLBACK_WARNING = "isolation unavailable: bwrap not found; running direct"


def cancelling(stop: StopSignal) -> SubtaskDrive:
    stop.request("cancel")
    return SubtaskDrive("stopped", before_phase="implement")


def test_a_preflight_refusal_propagates_with_nothing_held_or_driven():
    rig = a_bare_rig()
    seed_story(rig.board.board, MILESTONE, 1)
    seed_story(rig.board.board, MILESTONE, 2, blocked_by=[A])

    with pytest.raises(StoryBlockedError):
        rig.run_story(B)

    assert (rig.journal, rig.built, rig.outbox.calls) == ([], [], [])


def test_only_the_selected_storys_subtasks_are_driven_in_order_each_on_the_one_before():
    rig = a_rig()

    rig.run_story()

    drives = rig.driven()
    written = {entry[1].card_id for entry in rig.journal if entry[0] == "record_story"} | {
        entry[2].card_id for entry in rig.journal if entry[0] == "record_subtask"
    }
    assert (
        [entry[1] for entry in drives], [entry[2] for entry in drives], [entry[3].base_branch for entry in drives],
        written,
    ) == ([A1, A2], [A, A], ["main", A1_BRANCH], {A, A1, A2})


def test_a_clean_story_run_reports_and_records_a_milestone_run_without_integrate():
    rig = a_rig()

    report = rig.run_story()

    runs = rig.runs()
    assert list(report.items()) == [
        ("done", True),
        ("run_id", RUN_ID),
        ("levels", [{"level": 0, "stories": [A]}]),
        ("completed", [A1, A2]),
        ("tips", [{"story": A, "tip": A2_BRANCH}]),
        ("warnings", []),
    ]
    assert (runs[0], runs[-1], rig.statuses(), rig.journal[-1]) == (
        started_run(),
        started_run().model_copy(update={"status": "done"}),
        {"run": "done", A: "done", A1: "done", A2: "done"},
        ("release", TOKEN),
    )


@pytest.mark.parametrize("story_status, subtask_status, tips", [
    pytest.param("todo", "done", [{"story": A, "tip": A2_BRANCH}], id="finished"),
    pytest.param("canceled", "todo", [], id="out-of-play"),
])
def test_a_story_with_nothing_to_run_drives_nothing_and_is_recorded_done(story_status, subtask_status, tips):
    rig = a_bare_rig()
    seed_story(rig.board.board, MILESTONE, 1, subtasks=2, status=story_status, subtask_status=subtask_status)

    report = rig.run_story()

    final = rig.runs()[-1]
    assert (
        report["done"], report["levels"], report["completed"], report["tips"], rig.driven(), final.status,
        final.config.story_id,
    ) == (True, [], [], tips, [], "done", A)


def test_behind_a_done_blocker_the_report_names_only_its_own_story_and_roots_on_the_blockers_tip():
    rig = a_bare_rig()
    seed_story(rig.board.board, MILESTONE, 1, subtasks=2, status="done")
    seed_story(rig.board.board, MILESTONE, 2, blocked_by=[A])
    rig.steps.refs[f"refs/heads/{A2_BRANCH}"] = True

    report = rig.run_story(B)

    drives = rig.driven()
    assert (
        [entry[1] for entry in drives], drives[0][3].base_branch, report["levels"], report["tips"], report["completed"],
    ) == ([B1], A2_BRANCH, [{"level": 0, "stories": [B]}], [{"story": B, "tip": B1_BRANCH}], [B1])


def test_a_cancel_during_the_first_subtask_records_canceled_and_comments_the_parked_subtask():
    rig = a_rig()
    rig.driver.drives[A1] = cancelling

    report = rig.run_story()

    expected = {
        "canceled": True,
        "run_id": RUN_ID,
        "stopped": [{"story": A, "subtask": A1, "before_phase": "implement"}],
        "completed": [],
        "pending": [],
        "warnings": [],
    }
    cancel = compose_canceled(
        run_id=RUN_ID, card_id=A1, before_phase="implement", branch=A1_BRANCH,
        relaunch=f"unlit run --milestone {MILESTONE}",
    )
    assert (list(report.items()), [entry[1] for entry in rig.driven()], rig.statuses(), rig.posts()) == (
        list(expected.items()),
        [A1],
        {"run": "canceled", A: "stopped", A1: "stopped", A2: "pending"},
        [post(cancel), post(run_end(expected))],
    )


@pytest.mark.parametrize("overrides, config", [
    pytest.param({}, RunConfig(max_concurrent_stories=1, story_id=A), id="defaults"),
    pytest.param({"launcher": "bwrap", "isolation_warning": FALLBACK_WARNING},
                 RunConfig(max_concurrent_stories=1, story_id=A, launcher="bwrap", isolation_warning=FALLBACK_WARNING),
                 id="launcher-and-warning"),
    pytest.param({"harness_timeout": 600.0, "harness_timeouts": {"review": 900.0}},
                 RunConfig(max_concurrent_stories=1, story_id=A, harness_timeout=600.0,
                           harness_timeouts={"review": 900.0}),
                 id="harness-timeouts"),
])
def test_the_supervisor_is_built_once_from_the_recorded_started_run_row(overrides, config):
    rig = a_rig()

    rig.run_story(**overrides)

    assert (rig.built, rig.names(RECORDS)[:7]) == (
        [started_run(config=config)],
        ["hold", "record_run", "record_story", "record_subtask", "record_subtask", "supervisors", "controlled"],
    )


def test_commands_given_as_a_list_reach_the_lanes_as_a_tuple_and_the_run_row_as_a_list():
    rig = a_rig()

    rig.run_story(commands=["pytest", "ruff check"], allow_no_verification=True)

    drives = rig.driven()
    assert ([entry[5] for entry in drives], [entry[6] for entry in drives], rig.built[0].config.verify) == (
        [("pytest", "ruff check"), ("pytest", "ruff check")], [True, True], ["pytest", "ruff check"],
    )
```

- [ ] **Step 3: Run them to see them fail**

Run: `timeout 300 uv run pytest tests/modules/runs/application/services/test_story_run_service.py -q`
Expected: FAIL at collection, `ModuleNotFoundError: No module named 'unlit.modules.runs.application.services.story_run_service'`.

- [ ] **Step 4: Write `StoryRunService`**

Create `unlit/modules/runs/application/services/story_run_service.py`:

```python
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

from unlit.modules.runs.application.services.milestone_engine_service import MilestoneEngineService
from unlit.modules.runs.application.services.story_preflight_service import StoryPreflightService
from unlit.modules.runs.domain.models import Launcher


class StoryRunService:
    """One run of one story: its preflight, then the milestone engine's recorded stage and engine, with no Integrate.
    Construction does nothing."""

    def __init__(self, preflight: StoryPreflightService, engine: MilestoneEngineService) -> None:
        self._preflight = preflight
        self._engine = engine

    async def run(
        self,
        story: str,
        *,
        root: Path,
        base_branch: str,
        branch_prefix: str,
        commands: Sequence[str] = (),
        allow_no_verification: bool = False,
        launcher: Launcher | None = None,
        isolation_warning: str | None = None,
        harness_timeout: float | None = None,
        harness_timeouts: Mapping[str, float] | None = None,
    ) -> dict[str, Any]:
        """Run every remaining subtask of the story `story` of the repository at `root`, and answer the report.

        The story preflight's refusals propagate unchanged, nothing held, recorded, built or driven. The run is a
        `milestone` run of the story's milestone, one lane at a time, its `story_id` the story, recorded with the given
        suite, opt-out, launcher, warning and harness timeouts; the engine's refusals and exceptions propagate
        unchanged. A clean run is recorded `done` and reports `done_payload`'s shape with no `integrated` key; a story
        with nothing left to run reports the same with no level and nothing driven. A pause, a cancel and an escalation
        report as a milestone run's do.
        """
        pre = self._preflight.preflight(
            story,
            root=root,
            base_branch=base_branch,
            branch_prefix=branch_prefix,
            commands=commands,
            allow_no_verification=allow_no_verification,
            launcher=launcher,
            isolation_warning=isolation_warning,
            harness_timeout=harness_timeout,
            harness_timeouts=harness_timeouts,
        )
        with self._engine.recorded(pre) as recorded:
            return await self._engine.run(
                pre, recorded, commands=commands, allow_no_verification=allow_no_verification,
            )
```

- [ ] **Step 5: Run them to see them pass**

Run: `timeout 600 uv run pytest tests/modules/runs/application/services/test_story_run_service.py -q`
Expected: 11 passed (1 + 1 + 1 + 2 + 1 + 1 + 3 + 1).

- [ ] **Step 6: Run the gates**

Run: `timeout 900 uv run pytest -q && uv run ruff check && timeout 600 uv run xarch check --strict`
Expected: all green.

- [ ] **Step 7: Commit**

```bash
git add unlit/modules/runs/application/services/story_run_service.py \
  tests/modules/runs/application/services/story_rig.py \
  tests/modules/runs/application/services/test_story_run_service.py
git commit -m "feat(runs): StoryRunService runs one story through the milestone engine, no Integrate"
```

---

### Task 4: The map

**Files:**
- Modify: `docs/project/engine-test-map/test_orchestrate.md`
- Modify: `docs/project/engine-test-map/README.md`

**Interfaces:**
- Consumes: every test name of Tasks 1-3 (the meta-test `tests/architecture/test_map_rows_name_real_tests.py` resolves
  each `ALIAS::name` against the file the alias stands for).
- Produces: nothing code reads.

- [ ] **Step 1: The `Source:` line and the abbreviations**

In `docs/project/engine-test-map/test_orchestrate.md`, replace line 3

```
Source: `am` at `74cc2a0`, `tests/test_orchestrate.py`, which tests `src/agent_manager/orchestrate.py`. Card `74a873fc`.
```

with

```
Source: `am` at `74cc2a0`, `tests/test_orchestrate.py`, which tests `src/agent_manager/orchestrate.py`. Cards
`74a873fc`, `736d7362`.
```

and replace the end of the abbreviations paragraph

```
`tests/modules/runs/application/logic/test_lane_slot.py`, `KD` is
`tests/modules/runs/application/services/test_subtask_drive_service.py`.
```

with

```
`tests/modules/runs/application/logic/test_lane_slot.py`, `KD` is
`tests/modules/runs/application/services/test_subtask_drive_service.py`, `YR` is
`tests/modules/runs/application/services/test_story_run_service.py`, `ME` is
`tests/modules/runs/application/services/test_milestone_engine_service.py`, `DN` is
`tests/modules/runs/application/logic/test_done_payload.py`.
```

(`YR`, `ME`, `DN` are not used in this file yet: `grep -n '`YR`\|`ME`\|`DN`' docs/project/engine-test-map/test_orchestrate.md` prints nothing before the edit.)

- [ ] **Step 2: Findings 11, 14 and 21 rewritten**

Replace Finding 11

```
11. The milestone engine records the plan before the first subtask's drive (`t:1599`'s snapshot), and re-rolls stale
    stories so the run ends `done` with any warning in its result (`t:2270`, `t:2290`). Closed by card `75120e02`.
```

with

```
11. For a story run, the plan recorded before the first drive and the stale-story re-roll, a refused re-roll ending as
    a warning in a `done` result, are proved by
    `ME::test_recorded_holds_the_lease_then_records_the_run_started_and_the_plan_pending`,
    `ME::test_a_clean_run_flushes_rerolls_and_drives_before_it_records_and_comments` and
    `ME::test_a_stale_story_is_rerolled_and_its_warning_reported`; the milestone run's (`t:1599`'s snapshot, `t:2270`,
    `t:2290`) are the milestone engine's. Closed by card `75120e02`.
```

Replace Finding 14

```
14. `MilestonePreflight.drive` and the `driver` argument are not built: `Driver` (Finding 3) and
    `drive_subtask_async` do not exist yet, and the dead-code guard refuses a field typed by a missing Protocol. The
    engine card adds the drive to what it reads from the preflight. Closed by card `75120e02`.
```

with

```
14. `MilestonePreflight` carries no drive and the preflight takes no `driver`: the engine builds the lanes' supervisor,
    and with it the driver, from the recorded run row through `SuperviseFactory`, so the lanes drive with the run's
    launcher, harness timeouts and limit wait
    (`YR::test_the_supervisor_is_built_once_from_the_recorded_started_run_row`). Closed by card `736d7362`.
```

Replace Finding 21

```
21. `preflight_story`'s `driver` argument and the preflight's `drive` are not built, for Finding 14's reason: `Driver`
    and `drive_subtask_async` do not exist yet. Closed by card `75120e02`.
```

(read the exact current text first with `sed -n 116,118p`; replace the whole entry) with

```
21. `preflight_story`'s `driver` argument and the preflight's `drive` are not built: as in Finding 14, the story run's
    lanes get their driver from the engine's `SuperviseFactory`
    (`YR::test_the_supervisor_is_built_once_from_the_recorded_started_run_row`). Closed by card `736d7362`.
```

- [ ] **Step 3: Findings 39, 40, 41 added**

Right after the last line of Finding 38 (the line ending `Milestone 5, the maintainer's call.`, before
`## Where each name went`), add:

```
39. `MilestoneEngineService.recorded` refuses a resumed preflight and `run` a preflight without a story, each with
    `ValueError` before anything is held or written: the resume half of the recorded stage and Integrate are not built
    (`ME::test_recorded_refuses_on_entry_with_nothing_written`, row `resumed`;
    `ME::test_run_refuses_a_preflight_without_a_story`). Closed by card `75120e02`.
40. A cancelled story run's subtask comment and the run-end comment's next command name
    `unlit run --milestone <milestone id>`, as `am` names `am run --milestone`, though relaunching a story is
    `run --story`. Milestone 5, the maintainer's call.
41. The `RunRecords.controlled_async` adapter (over `runstore`'s `LiveControl.controlled`, the poll interval `am`'s
    `control_interval`) is not built, for `test_runs.md` Finding 4's import cycle; its fake is proved by
    `RP::test_controlled_async_applies_its_controls_in_order_then_awaits_the_work`. Closed by card `67fd98f3`.
```

- [ ] **Step 4: `## Where each name went`**

Append these rows at the end of the table (after the `supervise` (1439) row):

```
| `RecordedMilestoneRun` (1975) | a milestone run past its recorded stage: its id, lease token, plan rows and checkpoints; the store is the records' binding | `runs/domain/preflight.py` |
| `recorded_milestone_run` (1991), `run_milestone_engine` (2035) | stage 2 and stage 3 of a milestone run | `runs/application/services/milestone_engine_service.py`: `MilestoneEngineService.recorded`, `.run` (the fresh run and the story end; the resume and Integrate are card `75120e02`'s, Finding 39); the lanes' driver from `SuperviseFactory` (Findings 14, 21) |
| `control.controlled` | the live control around the lanes | `RunRecords.controlled_async` (Finding 41) |
| `run_story` (2471), `_run_story_async` (2523) | one story through the milestone engine, no Integrate | `runs/application/services/story_run_service.py`: `StoryRunService.run` (async; the synchronous form is the `Run` use case's, card `87bdacd7`) |
```

and delete these two bullets under `Not built here:`

```
- `MilestonePreflight.drive` and `preflight_milestone`'s `driver`: card `75120e02` (Finding 14).
- `preflight_story`'s `driver` and its preflight's `drive`: card `75120e02` (Finding 21).
```

- [ ] **Step 5: The nine `run_story` rows**

Replace the nine rows from `test_run_story_propagates_a_preflight_refusal_with_nothing_written:10327` to
`test_a_cancelled_story_run_records_cancelled_skips_integrate_and_is_not_resumable:10490` with:

```
| `test_run_story_propagates_a_preflight_refusal_with_nothing_written:10327` | reshaped | `YR::test_a_preflight_refusal_propagates_with_nothing_held_or_driven` | no run folder or row is nothing held, recorded, built or driven, through the fakes |
| `test_run_story_drives_only_the_selected_storys_subtasks_in_order:10349` | reshaped | `YR::test_only_the_selected_storys_subtasks_are_driven_in_order_each_on_the_one_before` | the sibling story's rows never written, in place of its board status |
| `test_a_story_run_never_calls_integrate:10367` | reshaped | `YR::test_a_clean_story_run_reports_and_records_a_milestone_run_without_integrate`, `ME::test_run_refuses_a_preflight_without_a_story` | no `integrated` key; the engine refuses to reach Integrate (Finding 39); no integration branch is row `10379`'s |
| `test_a_story_run_with_the_real_integrate_leaves_no_integration_branch:10379` | left | — | no integration branch exists without Integrate, which this engine refuses to reach for a story run; that real git shows no `<prefix>-integrate` branch after a story run is the replay's (`story_two_in_sequence`) |
| `test_a_story_runs_report_and_record_are_a_milestone_runs_without_integrate:10401` | reshaped | `YR::test_a_clean_story_run_reports_and_records_a_milestone_run_without_integrate` | the lease released is the journal's last `release`, in place of the lease and claim rows |
| `test_a_finished_story_runs_nothing_and_is_recorded_done:10427` | reshaped | `YR::test_a_story_with_nothing_to_run_drives_nothing_and_is_recorded_done` | row `finished` |
| `test_an_out_of_play_story_runs_nothing_and_is_recorded_done:10445` | reshaped | `YR::test_a_story_with_nothing_to_run_drives_nothing_and_is_recorded_done` | row `out-of-play` |
| `test_a_story_run_on_a_done_blocker_names_only_its_own_story_in_levels_and_tips:10464` | reshaped | `YR::test_behind_a_done_blocker_the_report_names_only_its_own_story_and_roots_on_the_blockers_tip` | the blocker's tip is a local branch through `FakeWorkflowSteps.refs` |
| `test_a_cancelled_story_run_records_cancelled_skips_integrate_and_is_not_resumable:10490` | reshaped | `YR::test_a_cancel_during_the_first_subtask_records_canceled_and_comments_the_parked_subtask`, `RU::test_resumable_run` | the cancel is the drive's own `stop.request`; not resumable is `RU`'s row `a canceled run is refused` |
```

- [ ] **Step 6: `## Added`**

Append these 22 rows at the end of the `## Added` table:

```
| `DN::test_the_keys_come_in_order_and_each_wave_is_numbered_from_zero` | the clean report's keys and order; each wave numbered by its place, not its planned level |
| `DN::test_no_wave_gives_no_levels` | no wave, `levels` `[]` |
| `DN::test_the_three_lists_are_the_very_objects_given` | `completed`, `tips`, `warnings` kept as the objects given |
| `DN::test_there_is_no_integrated_key` | a clean report has no `integrated` key |
| `DP::test_a_recorded_milestone_run_is_frozen_and_equal_by_value` | `RecordedMilestoneRun` is frozen and equal by value |
| `RP::test_controlled_async_applies_its_controls_in_order_then_awaits_the_work` | the fake's `controlled_async`: controls in order, then the work, journalled `controlled` then `closed` |
| `RP::test_controlled_async_lets_an_exception_of_the_work_through` | the fake's `controlled_async`: an exception of the work through, no `closed` |
| `ME::test_recorded_holds_the_lease_then_records_the_run_started_and_the_plan_pending` | the recorded stage's order and its yielded value |
| `ME::test_recorded_refuses_on_entry_with_nothing_written` | a held lease, a taken claim, a resume: refused on entry, nothing written (Finding 39) |
| `ME::test_an_exception_inside_recorded_propagates_and_releases_the_hold` | an exception or a `KeyboardInterrupt` in the block: the hold released, the run row `started` |
| `ME::test_a_clean_run_flushes_rerolls_and_drives_before_it_records_and_comments` | the engine's order: start flush, re-roll, supervisor, lanes, final row, run-end comment, release |
| `ME::test_a_story_run_ends` | the outcome precedence, one row per end: report, final status and comments |
| `ME::test_the_cancel_comment_names_the_branch_of_the_recorded_row` | the cancel comment's branch is the recorded row's |
| `ME::test_a_stale_story_is_rerolled_and_its_warning_reported` | a refused re-roll is a warning of a `done` report |
| `ME::test_a_start_flush_the_board_refuses_is_a_warning_and_the_run_goes_on` | a refused start flush is the first warning; the run goes on |
| `ME::test_a_refused_run_end_comment_is_one_more_warning` | a refused run-end comment is one more warning, nothing else changed |
| `ME::test_the_warnings_are_one_list_start_flush_lanes_then_comments` | the report's warnings in order: start flush, lanes, comments |
| `ME::test_the_lanes_raising_leaves_no_final_row_and_no_comment` | the factory's exception or a lane's `BaseException`: propagated, no final row, no comment, the hold released |
| `ME::test_run_refuses_a_preflight_without_a_story` | a milestone run's end is refused before anything (Finding 39) |
| `ME::test_slots_given_are_the_supervisors_slots` | the slots given are the lanes' slots |
| `YR::test_the_supervisor_is_built_once_from_the_recorded_started_run_row` | the supervisor built once from the `started` row, after the plan rows (Findings 14, 21) |
| `YR::test_commands_given_as_a_list_reach_the_lanes_as_a_tuple_and_the_run_row_as_a_list` | `commands` a tuple for the lanes, a list in `RunConfig.verify` |
```

- [ ] **Step 7: The README counts**

Check the counts first:

```bash
f=docs/project/engine-test-map/test_orchestrate.md
awk '/^## Tests/{t=1;next} /^## /{t=0} t && /^\| `test_/' $f | wc -l
awk '/^## Tests/{t=1;next} /^## /{t=0} t && /^\| `test_/' $f | grep -vc "| left |"
awk '/^## Tests/{t=1;next} /^## /{t=0} t && /^\| `test_/' $f | grep -c "| left |"
awk '/^## Added/{t=1;next} /^## /{t=0} t && /^\| `[A-Z]/' $f | wc -l
```

Expected: `376`, `231`, `145`, `160` (before this card: 376, 223, 153, 138). If a number differs, use the counted one and
say so in the report.

In `docs/project/engine-test-map/README.md`, section `## Milestone 5: the files mapped`, replace the row

```
| [test_orchestrate.md](test_orchestrate.md) | `tests/test_orchestrate.py` | `74a873fc`, `8742a042`, `977475a8`, `2fe248df` | 376 | 223 | 153 | 138 |
```

with

```
| [test_orchestrate.md](test_orchestrate.md) | `tests/test_orchestrate.py` | `74a873fc`, `8742a042`, `977475a8`, `2fe248df`, `736d7362` | 376 | 231 | 145 | 160 |
```

- [ ] **Step 8: Run the meta-tests and the gates**

Run: `timeout 300 uv run pytest tests/architecture/test_map_rows_name_real_tests.py tests/architecture/test_findings_name_their_closing.py tests/architecture/test_no_wall_clock.py -q`
Expected: all pass.

Run: `timeout 900 uv run pytest -q && uv run ruff check && timeout 600 uv run xarch check --strict`
Expected: all green.

- [ ] **Step 9: Commit**

```bash
git add docs/project/engine-test-map/test_orchestrate.md docs/project/engine-test-map/README.md
git commit -m "docs(test-map): the story run's rows, Findings 11, 14, 21 rewritten, 39-41 added"
```

---

## Self-review (planner's, done)

- **Spec coverage.** §4.1 → Task 1 (`done_payload`, its four unit tests). §4.2 → Task 1 (`RecordedMilestoneRun`, its
  domain test). §4.3 → Task 2 Steps 1-4 (port, fake, port tests). §4.4 → Task 2 Steps 5-9 (`SuperviseFactory`,
  `recorded` with its refusals and exits, `run` steps 0-6 and the precedence, each by a named test). §4.5 → Task 3. §5
  error table: preflight refusal (YR), lease and claim (ME refusal table), resumed (ME), no story (ME), lanes raising
  (ME), start flush refused (ME), end comment refused (ME), a flush failure that is not a board refusal — carried by
  the code path (`flush` lets it through after the final row, exactly as `CardRunService`'s tested path) and not given
  a test of its own here, the spec's §6 lists none. §6 → every listed test is in Task 1, 2 or 3; the spec's
  "supervisor's lane raises `RuntimeError`" is tested as the factory raising it plus two lane `BaseException` rows,
  because `LaneService` turns any `Exception` of a drive into an escalation (Notes). §7 → Task 4. §8 none. §9 nothing
  out of scope touched.
- **Placeholder scan.** No TBD/TODO; every code step carries its code.
- **Type consistency.** `MilestoneEngineService(records, plans, upkeep, comments, supervisors, clock, task_digest)` in
  Task 2 matches the rig's `engine()`; `run(pre, recorded, *, commands, allow_no_verification, slots)` matches the
  rig's `run_engine` and `StoryRunService.run`; `RecordedMilestoneRun(run_id, token, rows, checkpoints)` matches Task 1;
  `controlled_async(work, *, token, stop)` matches the port, the fake and the engine.
- **Review Focus.** Each of the five lines names its test in its owning task.
<!-- task-pipeline: validated -->
