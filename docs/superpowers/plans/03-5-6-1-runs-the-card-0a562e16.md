# 03.5.6.1 runs: the card run — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Bring `am`'s `run --card` into `unlit` as `runs` application code: the pure rules `card_run_status` and
`card_outcome_comment`, the lease refusals (`LeaseHolder`, `LeaseHeldError`, `ClaimHeldError`, `RunIsLiveError`), the
drive of one subtask (`SubtaskDriveService` over `SubtaskWalker.walk_task`) and the card run (`CardRunService` over
`RunRecords.record_run` / `hold` / `controlled`), each proved with fakes, plus the test-map rows and findings.

**Architecture:** Everything is in module `runs`: rules in `application/logic/`, values and errors in `domain/`, port
methods in `application/ports/` (no adapter: the cross-module adapters are card `67fd98f3`'s because of the import
cycle `runs → workflow → runstore → runs`), sequences in `application/services/`. Tests drive the services directly with
the fakes in `tests/fakes/`; no controller use case and nothing under `unlit/bootstrap/` changes.

**Tech Stack:** Python 3.13, pydantic models (`Run`, `StoryRun`, `SubtaskRun`), frozen dataclasses, pytest, `xarch`, `ruff`.

**Spec:** `docs/superpowers/specs/03-5-6-1-runs-the-card-0a562e16.md` (reproduced verbatim below, then the tasks).

## Global Constraints

- No `#` comments in `unlit/` or `tests/`; tool directives (`# noqa`, `# type: ignore`, `# pragma:`) stay.
- Docstrings state the contract only (what a caller can rely on), not history, implementation or a comparison with `am`.
- Run `uv run xarch where <path>` before creating any file (done by the planner for every new path below; re-run if a path changes).
- Never edit `tests/scenario/` or the `am` pin (`/home/mtts/Code/agent-manager-pin`).
- Never loosen the profile, a guard, a gate or a test.
- Gates, all green at the end of every task: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`.
- Run long tests under `timeout` (for example `timeout 600 uv run pytest -q`); never `pkill`/`killall`.
- No `runs` file may import another module's `contract` or adapter; if a step can only be done that way, stop and say so.
- The engine speaks as `unlit`: `unlit run --card <id>`, `unlit status <run_id>`, `unlit pause <run_id>`.
- Tests: no wall clock, no sleep, no private names; parametrized rows carry an `id`.

## Review Focus

1. A `KeyboardInterrupt` (any `BaseException`) during the drive still releases the hold and writes no outcome row —
   pinned by `test_a_drive_that_raises_releases_the_hold_and_writes_no_outcome` row `keyboard-interrupt` (Task 3).
2. An exception raised inside the hold (even a `LeaseHeldError` / `ClaimHeldError` from the drive) is never translated
   into `RunIsLiveError` / `ClaimedError` — pinned by `test_an_error_inside_the_hold_is_never_translated` (Task 3).
3. `commands` given as a list reaches the driver as a tuple and the run row as a list — pinned by
   `test_commands_given_as_a_list_reach_the_driver_as_a_tuple_and_the_run_row_as_a_list` (Task 3) and the KD
   `with-suite` row, which passes a list (Task 2).
4. The payload's `warnings` is a new list, the drive's first, then the flush's — pinned by
   `test_the_warnings_are_a_new_list_the_drive_s_first` and the KR row `board-refuses-comment` (Task 3).
5. A cancel that lands after a `done` walk closes the run `canceled` but comments `done` — pinned by the KR row
   `late-cancel-after-done` (Task 3) and the KC row `done-under-a-cancel` (Task 1).

## Notes for the executor (read once)

- `xarch where` results the planner got: `application/logic/*.py` and `domain/*.py` tests are unit tier (no fakes);
  `application/ports/` tests may import `tests/fakes/`; `application/services/` tests are integration tier and may
  import `tests/fakes/`. `tests/modules/runs/domain/test_claims.py` is a new unit-tier file.
- Guards that may speak: `no-twins` (classes with the same fields in parts of different names), `pass-through`
  (a service method that only forwards), `dead-code` (a Protocol method nothing names). The plan was checked against
  each; if one still fires, read its `fix:` line; never loosen it; if the only fix breaks the spec, stop and report.
- The shared-journal pattern: `FakeRunRecords(journal)` and `FakeSubtaskDriver(drives, journal)` take the same list, so
  one list shows the interleaving of records, drive and release.
- `ruff check` sorts imports (`I001`): if it reorders a name list shown in this plan (for example `ClaimedError` /
  `ClaimHeldError`), run `uv run ruff check --fix <file>`; the order ruff picks is the right one.
- The commit at the end of each task is the engineer's; the planner commits nothing.

---

# The spec (verbatim)

# 03.5.6.1 runs: the card run — design spec

Card `0a562e16`, story S6 of milestone 5. Parent designs: the milestone spec
`docs/superpowers/specs/2026-12-03-phase-03-milestone-5-runs-design.md` (cited **M** with its line numbers) and the phase
design `docs/superpowers/specs/2026-11-30-phase-03-engine-design.md` (cited **P**). Source: `am` at `74cc2a0`,
`src/agent_manager/cli.py` l. 723-925 and 926-1043 (`run_lease`, `_run_is_live_error`, `_claimed_error`,
`card_outcome_comment`, which `test_cli.md` Findings 33 and 34 give this card) and l. 1153-1350.

## 1. What this card delivers

One `run --card` in `unlit`, as a service of `runs` driven through ports, with no adapter and no command:

- the card run: preflight, then the recorded stage (records opened, lease and `card:<id>` claim taken, the `started`
  rows written), then the engine (the walk under live control, the outcome rows, at most one board comment), then the
  payload;
- the drive of one subtask through the `task` workflow over the `SubtaskWalker` (`am`'s `drive_subtask_async`), usable
  by the lanes as their `SubtaskDriver`;
- the pure rules: the run row's status after the walk (`card_run_status`) and the card's one outcome comment
  (`card_outcome_comment`);
- the refusal of a run another live process holds (`RunIsLiveError`) and the translation of a refused lease (`run_lease`);
- the test-map rows and findings that name this card.

## 2. Inherited constraints

| Constraint | Source |
|---|---|
| Module `runs`; placement by `uv run xarch where <path>`, not by `am`'s folders | M §3 l. 56-57; `AGENTS.md` |
| Pure rules in `application/logic/` or `domain/`; anything touching the world behind a port in `application/ports/` with an adapter in `adapters/`; sequences in `application/services/` | M §3 l. 59-61, 81-84 |
| `RunRecords` carries every write `runs` makes to the store: run rows, leases, control requests | M §3 l. 64-66 |
| `SubtaskWalker` walks one subtask over `workflow`'s `walk_subtask` | M §3 l. 67 |
| A port lands in the card whose own code first uses it; the dead-code guard refuses an unused Protocol; a card that cannot place a port stops and says so | M §3 l. 79-80 |
| The controller's use cases land with the last card of a story; earlier cards test their services directly, never through the composition root; S8 is the first story to touch `unlit/bootstrap/` | M §3 l. 85-88; M §8 l. 195-197 |
| The lease and heartbeat, the cancel and pause semantics at a phase boundary are carried, not redesigned | M §4 l. 106-108 |
| The engine speaks as `unlit`: `unlit-key:`, `unlit run`, `unlit status`, `unlit pause` where `am` wrote `am` | M §4 l. 95-97; P §5 l. 112-116 |
| The event line and the envelope with exit codes 0, 1, 3 are frozen (this card touches neither) | P §3 l. 66-68 |
| Tests reshaped to the repository's rules, each in its folder's tier and shape, no private names, nothing skipped; one test-map file per `am` test file; every Findings entry ends with what closes it | M §6 l. 126-132; P §7 l. 177-191 |
| `am`'s `brd` tier is tested against the board module or `FakeBoardPort` | M §6 l. 134-135 |
| No `#` comments; contract-only docstrings; `tests/scenario/` untouched; `am` pin read-only; an obvious defect is fixed and recorded in `docs/project/engine-deviations.md` | `CLAUDE.md`, "Rules for every card" |
| Gates: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`, all green on this card alone | `CLAUDE.md`, "Gates" |

## 3. The blocker that decides the shape: no cross-module adapter in this card

`runstore`'s adapters import `unlit.modules.runs.contract` (`db_run_rows.py`, `db_run_store.py`, `run_queries.py`, ...),
so any `runs` adapter over `runstore`'s or `workflow`'s contract closes the cycle `runs → workflow → runstore → runs`
that `xarch check --strict` refuses (`test_runs.md` Finding 4, still open at this card's base). Every earlier milestone-5
card left its cross-module adapter to card `67fd98f3` (the composition root, S8), and this card does the same:

- no adapter is built here; every new port method has its fake and a port test, and its adapter is card `67fd98f3`'s;
- `runs` code reaches the store and the walk only through `RunRecords` and `SubtaskWalker`;
- if the planner or implementer finds that a step can only be done by importing another module's contract into `runs`,
  they stop and say so (the card's rule); they do not work around the guard.

This is not a stop condition for the card: everything the card owns (the sequence, the rules, the refusals, the drive)
is application code and can be built and proved with fakes.

## 4. Observable behaviour

### 4.1 `card_run_status` (pure rule)

`unlit/modules/runs/application/logic/card_run_status.py`:
`card_run_status(status: Literal["done", "escalated", "stopped"], stop: StopSignal) -> str`.

- `stop.requested == "cancel"` → `"canceled"` (`unlit.kernel.logic.canceled.CANCELED`), whatever `status` is, an
  escalation and a `done` included.
- Otherwise `status`, unchanged. A pause changes nothing (the walk already parked `stopped`); a triggered stop with no
  request changes nothing.

### 4.2 `card_outcome_comment` (pure rule)

`unlit/modules/runs/application/logic/card_outcome_comment.py`:
`card_outcome_comment(*, run_id: str, card: Card, drive: SubtaskDrive, stop: StopSignal, branch: str, token: str) -> Comment | None`.

Chosen by `drive.status` first, so a cancel that met an escalation comments the escalation:

| `drive.status` | `stop.requested` | Answer |
|---|---|---|
| `done` | any | `compose_done(run_id=run_id, card_id=card.id, results=drive.results, branch=branch, resumed_at=None)` |
| `escalated` | any | `compose_escalated(run_id=run_id, card_id=card.id, token=token, failed_phase=drive.failed_phase or "", detail=drive.detail, reason=agent_reason(drive.results, drive.failed_phase or ""))` |
| `stopped` | `cancel` | `compose_canceled(run_id=run_id, card_id=card.id, before_phase=drive.before_phase, branch=branch, relaunch=f"unlit run --card {card.id}")` |
| `stopped` | `pause` or `None` | `None` |

The composers are the existing ones in `application/logic/comments.py`; nothing in them changes. The relaunch text is
`unlit run --card <card id>` where `am` wrote `am run --card <card id>` (a rename by M §4 l. 95-97, which the replay's
`as_unlit` already maps; no deviation section).

### 4.3 New domain values and errors

- `unlit/modules/runs/domain/claims.py` gains `LeaseHolder` (frozen dataclass, equal by value): `run_id`, `pid`, `host`,
  `heartbeat_at` (aware UTC). It is the live lease that refused a take.
- `unlit/modules/runs/domain/errors.py` gains:
  - `LeaseHeldError(RuntimeError)`: carries `holder: LeaseHolder`; raised by `RunRecords.hold` when another live process
    holds the run's lease. Its message names the run id.
  - `ClaimHeldError(RuntimeError)`: carries `holder: ClaimHolder`; raised by `RunRecords.hold` when another run's live
    lease holds one of the claims. Its message names the key and the run id.
  - `RunIsLiveError(RuntimeError)`: `RunIsLiveError(holder: LeaseHolder, now: datetime)`; keeps `run_id`; with `age` the
    whole seconds from `holder.heartbeat_at` to `now`, truncated (the rule `ClaimedError` already uses), the message is
    exactly ``run <run_id> is still running in pid <pid> on <host> (heartbeat <age>s ago); wait for it to exit, or `unlit status <run_id>` ``.
- `unlit/modules/runs/domain/steps.py`: `SubtaskDrive` gains `skipped: tuple[str, ...] = ()` as its **last** field (the
  phases the walk skipped, in order), so every positional construction in the tree keeps working. The card run's
  payload reports it.

`ClaimedError` already exists with the `unlit pause <run_id>` text (`am`'s `_claimed_error`); it is reused, not redone.

### 4.4 Port additions

A port method lands only with its first application user, which is this card's services (M §3 l. 79-80).

`RunRecords` (`application/ports/run_records.py`) gains three methods:

1. `record_run(self, run: Run) -> None`: insert or update the run's row.
2. `hold(self, run_id: str, claims: Sequence[str]) -> AbstractContextManager[str]`: opens the records of the run
   `run_id` for writing and takes its lease with `claims`, yielding the lease's token; every write made through this
   `RunRecords` inside the block is that run's and is fenced by the token; the heartbeat moves while the block runs. On
   every exit, an exception or a `BaseException` included, the claims and then the lease are released and then the
   records are closed. Refusals are raised on entry, before anything is written or held: `LeaseHeldError` when another
   live process holds the run's lease, `ClaimHeldError` for the first claim, in the order given, another run's live lease
   holds.
3. `controlled[T](self, work: Callable[[], T], *, token: str, stop: StopSignal) -> T`: runs `work` and answers its
   result while every control request (`unlit pause`, `unlit cancel`) addressed to `token` is applied as
   `stop.request(command)`; when `work` returns, the lease stops accepting requests and the ones still unhandled are
   applied once more. An exception of `work` propagates unchanged.

`SubtaskWalker` (`application/ports/subtask_walker.py`) gains:

- `walk_task(self, *, story_id: str, subtask: SubtaskRun, repo_dir: Path, commands: tuple[str, ...], card: Card, parent_story: Card, extra_context: Mapping[str, object], stop: StopSignal, resume_from: RunCheckpoint | None) -> SubtaskDrive`:
  walk `subtask` of story `story_id` through the `task` workflow to an end and say what the walk did: its status, failed
  phase, detail, the phase it parked before, the phase it resumed at, the results by phase, the phases it skipped and
  every warning, the walk's own then its runner's, in order. Raises `CheckpointMismatchError` (checkpoint of another
  digest, nothing run) and `SubtaskWalkError` (the workflow refused the walk, or a journal write gave up), as
  `walk_integrate` does.

No other port changes. `SubtaskDriver`'s contract does not change.

### 4.5 Fakes

- `tests/fakes/fake_run_records.py` (`FakeRunRecords`) gains, keeping every existing behaviour:
  - `record_run(run)` appends `("record_run", run)` to `journal`;
  - `hold(run_id, claims)` appends `("hold", run_id, tuple(claims))`; when the constructor's `refusal` (a `LeaseHolder`
    or a `ClaimHolder`, default `None`) is set it raises `LeaseHeldError(refusal)` or `ClaimHeldError(refusal)` at once,
    appending nothing more; otherwise it yields the constructor's `token` (default `"lease-token"`) and on every exit,
    an exception included, appends `("release", token)` and lets the exception through;
  - `controlled(work, *, token, stop)` appends `("controlled", token)`, calls `stop.request(command)` for each command of
    the constructor's `controls` (a sequence of `"pause"`/`"cancel"`, default empty) in order, runs `work`, appends
    `("closed", token)` when it returns and answers its result; an exception of `work` propagates with `("closed", token)`
    not appended.
- `tests/fakes/fake_subtask_walker.py` (`FakeSubtaskWalker`) gains `walk_task`, journalling
  `("walk_task", story_id, subtask, repo_dir, commands, card, parent_story, dict(extra_context), stop, resume_from)` and
  answering from a separate scripted sequence `drives` (a `SubtaskDrive` or an exception to raise; past the last one a
  `LookupError`, a bug of the test), leaving `walk_integrate`'s `ends` untouched.

### 4.6 `SubtaskDriveService` (the drive, `am`'s `drive_subtask_async`)

`unlit/modules/runs/application/services/subtask_drive_service.py`: `SubtaskDriveService(walker: SubtaskWalker)`,
whose `drive(...)` has exactly `SubtaskDriver.drive`'s keyword signature, so a lane can be handed it as its
`SubtaskDriver`. The walker is bound to one run by whoever builds it, as `SubtaskWalker` says.

`drive(card, parent, subtask, repo_dir, commands, allow_no_verification, stop, resume_from)`:

- calls `walker.walk_task` once with `story_id=parent.id`, the `subtask` row as given, `repo_dir`, `commands` as a
  tuple, `card`, `parent_story=parent`, `extra_context=gate_context(commands, allow_no_verification)` (the four gate
  keys in their order: `suite_cmds`, `allow_no_verification`, `caller_provided` `False`, `provided_verification` `None`),
  the very `stop` object given, and `resume_from` as given (`None` included);
- answers the walk's `SubtaskDrive` unchanged, every field (warnings and skipped included);
- catches nothing: `CheckpointMismatchError`, `SubtaskWalkError` and any other exception propagate unchanged, nothing
  more called. An escalation is `status == "escalated"`, a stop `status == "stopped"`, never an exception.

There is no `asyncio.run` form and no async form: `unlit`'s drive is synchronous, and the lanes run it on worker threads
(`test_orchestrate.md` Finding 33).

### 4.7 `CardRunService` (`am`'s `run_card`, `recorded_card_run`, `run_card_engine`, `run_lease`)

`unlit/modules/runs/application/services/card_run_service.py`:

```
DriverFactory = Callable[[Run], SubtaskDriver]
"""Builds the driver bound to the run `run`: its records and its walk, its agents run with `run.config`'s launcher,
harness timeouts and limit wait."""

CardRunService(preflight: CardPreflightService, records: RunRecords, drivers: DriverFactory,
               comments: CommentOutboxService, clock: Clock)

run(card_id, *, root, branch_prefix, base_branch="master", commands=(), allow_no_verification=False,
    launcher=None, isolation_warning=None, harness_timeout=None, harness_timeouts=None) -> dict[str, Any]
```

The order is `am`'s and is load-bearing; each step happens only after the one before it succeeded:

1. **Preflight.** `preflight.preflight(card_id, root=..., branch_prefix=..., base_branch=..., commands=...,
   allow_no_verification=..., launcher=..., isolation_warning=..., harness_timeout=..., harness_timeouts=...)` with every
   argument as given. Its refusals (`ValueError` for a relative root, `BoardError`, `ParentlessCardError`,
   `ClaimedError`) propagate unchanged, nothing held or written.
2. **Recorded stage.** `records.hold(pre.run_id, pre.claims)`. A `LeaseHeldError` on entry becomes
   `RunIsLiveError(error.holder, clock.now())`, a `ClaimHeldError` becomes `ClaimedError(error.holder, clock.now())`,
   each raised `from` the port's error, with nothing written and no driver built. Only entering is translated: an
   exception raised inside the block is never translated. Inside the block, in this order: `record_run(pre.run_record)`,
   `record_story(pre.story)`, `record_subtask(pre.story.card_id, pre.subtask)`, all `started`, before anything is driven.
3. **The drive.** `drivers(pre.run_record)` builds the driver from the recorded `started` run row, so the run's launcher,
   isolation warning, harness timeouts and limit wait are the ones it was recorded with. A new `StopSignal` is made, and
   `records.controlled(work, token=token, stop=stop)` runs one
   `driver.drive(card=pre.card, parent=pre.parent, subtask=pre.subtask, repo_dir=pre.root, commands=tuple(commands), allow_no_verification=allow_no_verification, stop=stop, resume_from=None)`
   with the hold's token, so a pause or cancel reaches the walk through that one stop.
4. **Outcome rows.** `status = card_run_status(drive.status, stop)`; then `record_run(pre.run_record` with `status`),
   `record_story(pre.story` with `drive.status`), `record_subtask(pre.story.card_id, pre.subtask` with `drive.status`):
   the run row takes the cancel, the story and subtask rows always keep the walk's own status.
5. **The comment**, still inside the hold (so the outbox write is fenced): `card_outcome_comment(run_id=pre.run_id,
   card=pre.card, drive=drive, stop=stop, branch=pre.branch, token=token)`. When it is not `None`:
   `comments.enqueue(comment, run_id=pre.run_id, now=clock.now())`, then `comments.flush(pre.root,
   card_ids=[pre.card.id])`; its warnings (one per board refusal) are appended after the drive's. A board refusal is
   only a warning: the status, the rows and every other key of the payload stay as they were. Any other exception of the
   flush propagates (a lost lease included), after the outcome rows were written, the hold still released.
6. **The payload**, a new dict, keys in exactly this order (frozen by the recordings):
   `run_id`, `card_id` (`pre.card.id`), `story_id` (`pre.parent.id`), `branch`, `base_branch`, `worktree`
   (`str(pre.worktree)`), `status` (the run row's status), `failed_phase`, `detail` (the drive's), `skipped`
   (`list(drive.skipped)`), `warnings` (a new list: the drive's warnings, then the flush's).

On any exception raised after the hold was entered (from the driver factory, the drive, a record or the flush), and on
a `BaseException` such as `KeyboardInterrupt`: it propagates unchanged and the hold's exit runs (claims, then lease
released, then records closed). An exception from the drive leaves the `started` rows as they are, writes no outcome row
and posts no comment.

No controller use case is added (`Run` lands with S8, M §3 l. 85-88 and l. 195-197); `runs/application/controller.py`
stays as it is.

## 5. Error paths, summarised

| Condition | Observable result |
|---|---|
| Relative root, unknown card, parentless card, unknown parent, card claimed at preflight | preflight's refusal, unchanged; no `hold`, nothing written |
| Another live process holds the run's lease at `hold` | `RunIsLiveError` (message of §4.3, `unlit status`), chained from `LeaseHeldError`; nothing written, no driver built |
| Another run claims the card between preflight and `hold` (the lost race) | `ClaimedError` (`unlit pause`), chained from `ClaimHeldError`; nothing written |
| The drive raises (any `Exception` or `BaseException`) | propagates unchanged; `started` rows stay; no outcome rows; no comment; hold released |
| The walk escalates | run, story, subtask `escalated`; one escalation comment keyed by the token; payload `status` `escalated` with `failed_phase` and `detail` |
| `unlit pause` during the walk | walk parks `stopped`; every row `stopped`; no comment; payload `status` `stopped` |
| `unlit cancel` during the walk | walk parks `stopped`; run `canceled`, story and subtask `stopped`; one cancel comment naming `unlit run --card <id>` |
| Cancel that meets an escalation | run `canceled`; story and subtask `escalated`; the escalation comment |
| Cancel applied after a walk that ended `done` | run `canceled`; story and subtask `done`; the done comment |
| The board refuses the comment | one more warning; status, rows and other keys unchanged |

## 6. Tests that prove it

Every test is in the tier its folder gives it (`xarch where` was run for the new paths); no wall clock, no sleep, no
private name; service tests drive the service directly with fakes, as `test_card_preflight_service.py` does (M §8
l. 195-197).

### Unit tier

`tests/modules/runs/application/logic/test_card_run_status.py`: one table, rows (`requested` × `status`):
`None`×{done, escalated, stopped} → itself; `pause`×{done, escalated, stopped} → itself; `cancel`×{done, escalated,
stopped} → `canceled`; plus a triggered stop with no request → itself. Unit because it is a pure rule.

`tests/modules/runs/application/logic/test_card_outcome_comment.py`: one table over §4.2's rows, each asserting the
answer equals the composer called with the stated arguments (done with results and `resumed_at=None`; escalated with
the token, `failed_phase` and agent reason; escalated with `failed_phase=None` → `""`; cancel-stopped with
`before_phase` and the relaunch `unlit run --card <id>`; pause-stopped → `None`; stopped with no request → `None`;
escalated under a cancel → the escalation). Unit: pure.

`tests/modules/runs/domain/test_errors.py` (existing file): `RunIsLiveError`'s exact message and `run_id`, its age
truncated (12.9 s → `12s`); `LeaseHeldError` and `ClaimHeldError` keep their holder. Unit: domain values.

`tests/modules/runs/domain/test_claims.py` (new: no test file for `claims.py` exists at this card's base; confirm the
path with `uv run xarch where` before creating it): `LeaseHolder` is frozen and equal by value.

`tests/modules/runs/domain/test_steps.py` (existing): `SubtaskDrive.skipped` defaults to `()` and takes part in
equality; an existing positional construction still means the same fields.

### Port tier (the fakes' contracts)

`tests/modules/runs/application/ports/test_run_records.py` (existing): `record_run` is journalled; `hold` yields the
token and journals `hold` then `release`; `hold` releases on an exception and lets it through; `hold` with a refusal
raises `LeaseHeldError` / `ClaimHeldError` before yielding and journals no release; `controlled` applies its controls
to the stop in order, runs the work, answers its result and journals `controlled` then `closed`; `controlled` lets an
exception of the work through.

`tests/modules/runs/application/ports/test_subtask_walker.py` (existing): `walk_task` is journalled with every argument
and answers its scripted drives in order; a scripted exception is raised; a walk past the last drive is a `LookupError`;
`walk_integrate`'s `ends` are not consumed by `walk_task`.

### Integration tier

`tests/modules/runs/application/services/test_subtask_drive_service.py`, over `FakeSubtaskWalker`:

- the walk is the `task` walk with `story_id` the parent's id, the row, the repo, the commands as a tuple, the card and
  parent cards and the gate parameters `gate_context` gives, rows `with-suite` (`("pytest",)`, `False`) and
  `opted-out` (`()`, `True`) — `am`'s `test_run_card_hands_the_engine_the_gate_parameters_task_yaml_binds`,
  `test_drive_subtask_walks_task_with_the_same_arguments`;
- the walk's drive comes back unchanged, warnings and skipped included;
- the stop handed to the walk is the same object, already triggered or not; two drives each hand their own stop;
- a checkpoint reaches the walk as `resume_from`, with the stop beside it; `None` reaches it as `None`;
- two subtasks driven through one service each walk their own row and card;
- `CheckpointMismatchError`, `SubtaskWalkError` and a plain `RuntimeError` from the walk propagate as the same object.

`tests/modules/runs/application/services/test_card_run_service.py`, over `FakeRunsBoard` (seeded with
`board_seeds.py`), `FakeRunRecords`, `FakeSubtaskDriver`, a recording `drivers` factory, a real
`CommentOutboxService` over `FakeOutboxRecords` and the same `FakeRunsBoard`, and `FakeClock`. A Given/When/Then table
over the run's outcomes, one row per end, each asserting the payload (whole dict, key order included), the outcome rows
and the comments on the board:

| id | given | then |
|---|---|---|
| `done` | drive `done`, results with a spec path, warning `w1`, skipped `("plan",)` | payload `status` `done`, `skipped` `["plan"]`, `warnings` `["w1"]`, branch/worktree/base as preflight derived them; rows `done`; one done comment on the card, none on the parent |
| `escalated` | drive `escalated` at `review` with a detail | rows `escalated`; payload carries `failed_phase`, `detail`; one escalation comment whose key carries the hold's token |
| `canceled` | `controls=("cancel",)`, drive answers `stopped` before `review` when `stop.requested` | run row `canceled`, story and subtask `stopped`; payload `status` `canceled`; one cancel comment naming `unlit run --card <id>` |
| `paused` | `controls=("pause",)`, drive answers `stopped` | every row `stopped`; payload `status` `stopped`; no comment |
| `cancel-meets-escalation` | `controls=("cancel",)`, drive `escalated` | run `canceled`; story, subtask `escalated`; the escalation comment |
| `late-cancel-after-done` | `controls=("cancel",)`, drive `done` | run `canceled`; story, subtask `done`; the done comment |
| `board-refuses-comment` | drive `done`, the board refuses the comment | payload equal to the `done` row's but with the outbox warning appended after the drive's; rows as in `done` |

And single-path tests:

- the journal order of a `done` run: `hold(run_id, ["card:<id>"])`, `record_run` / `record_story` / `record_subtask`
  `started`, `controlled(token)`, `drive`, `closed(token)`, the three outcome rows, then `release(token)` last; the
  comment was enqueued and posted before the release (`am`'s `test_inside_recorded_card_run_...`,
  `test_run_card_hands_the_engine_the_lease_of_the_recorded_stage`);
- the drive receives the card, the parent, the `started` subtask row, the root, the commands as a tuple, the opt-out
  flag, the stop the controls reached, and `resume_from=None`;
- the driver factory is called once, after the `started` rows, with the recorded `started` run row; rows
  `launcher-and-warning` (`bwrap` + a warning), `no-timeout`, `default-and-per-phase` (`600.0`, `{"review": 900.0}`),
  `per-phase-alone` (`None`, `{"implement": 1200.0}`): the run's config holds exactly what was given (Finding 5 of
  `test_runs.md`, the `runner_factory_for` and `run_card_engine` rows);
- a lease refusal on entry: rows `lease-held` (`LeaseHolder` → `RunIsLiveError` with §4.3's message, its
  `__cause__` the port's `LeaseHeldError`) and `claim-taken-after-preflight` (`ClaimHolder` → `ClaimedError` naming
  `unlit pause`); in both, the journal is `[("hold", ...)]` alone, no driver built, no comment;
- a drive that raises `RuntimeError` (and a row raising `KeyboardInterrupt`): the same object propagates; the journal
  holds the `started` rows, `controlled`, the drive and `release`, no outcome row and no `closed`; no comment;
- a preflight refusal (a parentless card) propagates with nothing held (no `hold` in the journal).

## 7. The test map

All in `docs/project/engine-test-map/`. Row columns as `README.md` says; `—` or an empty cell as each file already
does. Abbreviations for the new test files are added to `test_cli.md`'s abbreviation paragraph; the planner picks
letters not yet used there (`CR`, `CF`, `RB`, `DE`, `DP`, `SR` and the read-command ones are taken), for example `KR`
(card run service), `KD` (subtask drive service), `KS` (`card_run_status`), `KC` (`card_outcome_comment`).

`test_cli.md`:

- Source line gains card `0a562e16`.
- Rows replaced (by `am` line): `1378`, `1415`, `1451`, `1472`, `1552`, `1678`, `1738`, `1807`, `1857`, `1881`, `1909`,
  `8630`, `10990`, `11529`, `11558`, `11578`, `12137`, `12156`, `12175`, `12199`, `12214`, `12233`, `14051`, `14075`,
  `14094`, `14133`, `14185`, `18054`, `18058`, `18071`, `18137`, `18146` become `reshaped` (or `moved` where the shape
  is the same) naming the §6 test or table row that proves them.
- Rows that stay `left` with a new reason: `1395` (the card's board status is written by the walk's steps in
  `workflow`; end to end it is the replay's, `one_card_run`), `1435` (the `run` command resolves `--repo-dir`, story S8;
  the service takes an absolute root, `CF::test_a_relative_root_is_refused_before_the_board_is_asked`), `1756` and
  `1931` (there is no async drive and no `asyncio.run` form: the drive is synchronous and lanes run it on worker threads,
  `test_orchestrate.md` Finding 33; none, by design), `17008` (the recorded launcher reaching the harness is the walker
  adapter's, card `67fd98f3`; the run row reaching the driver is `KR`'s factory test), `17041` (by construction: the
  driver is built from the run row the card run recorded, so no run without a row reaches it), `18044`, `18081`, `18159`
  (no injectable runner factory and no call-time lookup: `drivers` is always given; none, by design), `18104` (the
  default timeout when the run sets none is the walker adapter's, card `67fd98f3`).
- Rows `669`/`670`/`807` of the file (`13966`, `13993`, `17678`): stay `left`, their note rewritten to name the `run_card`
  half's proof (`KR`'s factory and done rows: the service hands every flag to the preflight) and keep the detach half on
  card 03.5.7.1.
- Rows naming the `run` command, `--verify` or `--verify-from-env` reaching `run_card` (`am` lines named at `test_cli.md`
  rows 285, 288, 758, 759, 766), and every pause/resume row (`11116`, `11146`, `18217`, `18239`), stay as they are.
- Findings 33 and 34 are rewritten to say what now proves them (33: `RunRecords.hold` refuses with `LeaseHeldError` /
  `ClaimHeldError`, `CardRunService` turns them into `RunIsLiveError` / `ClaimedError`; that the adapter releases claims
  then lease then closes, and judges liveness over real rows, is the `RunRecords` adapter's; Closed by card `67fd98f3`.
  34: `card_outcome_comment` is built, `KC` and `KR`'s table; Closed by card `0a562e16`).
- `## Added` gains a row for each §6 test with no `am` test behind it (the fake and port tests, the domain tests, the
  `late-cancel-after-done` and `KeyboardInterrupt` rows, the error-propagation rows of `KD`).

`test_runs.md` Finding 5 is rewritten: `RunnerFactory` is not brought over; the card run builds its driver from the
recorded run row (`KR`'s factory test proves the launcher, warning and timeouts reach it); turning that row's config
into `workflow`'s `AgentSettings` is the walker adapter's. Closed by card `67fd98f3`.

`test_orchestrate.md`:

- Finding 35 is rewritten: the drive is `SubtaskDriveService` over `SubtaskWalker.walk_task` (`KD`'s tests); the
  walker's adapter over `workflow`'s `walk_subtask`, mapping `SubtaskSummary` onto `SubtaskDrive`, is blocked by the
  import cycle of `test_runs.md` Finding 4. Closed by card `67fd98f3`.
- Row `1693` (`the_driver_protocol_mirrors_drive_subtask_async`): its note names `SubtaskDriveService` as the drive that
  fits the port (the `KD` tests), no longer "card 03.5.6.1's".
- Row `1735` (`the_engine_selecting_modules_never_import_pygents`): stays `left`, its note rewritten in the file's
  existing form for source scans: held by `xarch check --strict` (the profile's check `pygents-only-in-workflow`), run by
  `tests/architecture/test_rules.py`.

`README.md`, section "Milestone 5: the files mapped": the `test_cli.md` row gains card `0a562e16` and its `Tests`,
`Mapped`, `Left`, `Added` counts grow by this card's rows (counted as that section says), and the sentence under the
table names this card's count. The `test_runs.md` and `test_orchestrate.md` rows' counts do not change. No other README
section changes.

The three meta-tests (`tests/architecture/test_map_rows_name_real_tests.py`, `test_findings_name_their_closing.py`,
`test_no_wall_clock.py`) must pass.

## 8. Deviations

None expected. The words `unlit run --card`, `unlit status`, `unlit pause` are renames of M §4 l. 95-97, which the
replay's `as_unlit` maps. If the implementer finds an obvious defect in the source, it is fixed with a failing test
first and given a section in `docs/project/engine-deviations.md` in that file's style.

## 9. Out of scope

- Every adapter: `RunRecords.record_run` / `hold` / `controlled` over `runstore` (its `Lease`, `LiveControl.controlled`,
  heartbeat), `SubtaskWalker.walk_task` over `workflow`'s `walk_subtask` (mapping `SubtaskSummary` → `SubtaskDrive`,
  binding the run's `RunConfig` into `AgentSettings`), the `DriverFactory` wiring: card `67fd98f3` (section 3).
- The `Run` controller use case, the `run` command, its flags, `--verify` / `--verify-from-env`, `--repo-dir`
  resolution, the error envelope and exit codes: story S8.
- The detached card run and `hand_off`: card 03.5.7.1. The dry run: story S7.
- `pause`, `cancel`, `resume`, `reset`, and resuming a task run: story S8.
- The story, milestone and board runs: the other cards of S6.
- Any change to `runstore`, `workflow`, `harness`, `board`, `kernel` or `unlit/bootstrap/`; any file under
  `tests/scenario/`.

## 10. For the planner

Suggested tasks, each with its own test cycle and gate (the card is near the size limit, M §8 l. 178-180):

1. **Rules and values**: `card_run_status`, `card_outcome_comment`, `LeaseHolder`, `LeaseHeldError`,
   `ClaimHeldError`, `RunIsLiveError`, `SubtaskDrive.skipped`, with their unit tests.
2. **The drive**: `SubtaskWalker.walk_task` + `FakeSubtaskWalker.walk_task` + port test, and `SubtaskDriveService` with
   its integration test (the port method's first user lands in the same task).
3. **The card run**: `RunRecords.record_run` / `hold` / `controlled` + `FakeRunRecords` + port tests, and
   `CardRunService` with its integration test (the port methods' first user lands in the same task).
4. **The map**: `test_cli.md`, `test_runs.md`, `test_orchestrate.md`, `README.md` as in section 7.

Global constraints to copy verbatim: no `#` comments in `unlit/` or `tests/`; docstrings state the contract only; run
`uv run xarch where <path>` before creating any file; never edit `tests/scenario/` or the `am` pin; never loosen the
profile, a guard, a gate or a test; gates `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`; run
long tests under `timeout`.

Review focus (inputs no row above pins as directly as it should, most likely first):

1. A `BaseException` (`KeyboardInterrupt`) during the drive still releases the hold and writes no outcome row.
2. An exception raised inside the hold is never translated into `RunIsLiveError` / `ClaimedError` (only entry is).
3. `commands` given as a list reaches the driver as a tuple and the run row as a list (`RunConfig.verify`).
4. The payload's `warnings` is a new list each run; the drive's tuple is not mutated and the flush's warnings come
   after the drive's.
5. A cancel that lands after a `done` walk closes the run `canceled` but comments `done`.

---

# File structure

| File | Change | Responsibility |
|---|---|---|
| `unlit/modules/runs/domain/claims.py` | modify | add `LeaseHolder` (the live lease that refused a take) |
| `unlit/modules/runs/domain/errors.py` | modify | add `LeaseHeldError`, `ClaimHeldError`, `RunIsLiveError` |
| `unlit/modules/runs/domain/steps.py` | modify | `SubtaskDrive.skipped`, last field |
| `unlit/modules/runs/application/logic/card_run_status.py` | create | the run row's status after the walk |
| `unlit/modules/runs/application/logic/card_outcome_comment.py` | create | the card's one outcome comment |
| `unlit/modules/runs/application/ports/subtask_walker.py` | modify | `walk_task` |
| `unlit/modules/runs/application/services/subtask_drive_service.py` | create | `SubtaskDriveService`, the drive of one subtask |
| `unlit/modules/runs/application/ports/run_records.py` | modify | `record_run`, `hold`, `controlled` |
| `unlit/modules/runs/application/services/card_run_service.py` | create | `CardRunService`, `DriverFactory` |
| `tests/fakes/fake_subtask_walker.py` | modify | `walk_task` over scripted `drives` |
| `tests/fakes/fake_run_records.py` | modify | `record_run`, `hold`, `controlled` |
| `tests/modules/runs/domain/test_claims.py` | create | `DC` |
| `tests/modules/runs/domain/test_errors.py` | modify | `DE` additions |
| `tests/modules/runs/domain/test_steps.py` | modify | `DS` addition |
| `tests/modules/runs/application/logic/test_card_run_status.py` | create | `KS` |
| `tests/modules/runs/application/logic/test_card_outcome_comment.py` | create | `KC` |
| `tests/modules/runs/application/ports/test_subtask_walker.py` | modify | `PW` additions |
| `tests/modules/runs/application/services/test_subtask_drive_service.py` | create | `KD` |
| `tests/modules/runs/application/ports/test_run_records.py` | modify | `PR` additions |
| `tests/modules/runs/application/services/test_card_run_service.py` | create | `KR` |
| `docs/project/engine-test-map/test_cli.md`, `test_runs.md`, `test_orchestrate.md`, `README.md` | modify | the map (Task 4) |

---

### Task 1: Rules and values

**Files:**
- Modify: `unlit/modules/runs/domain/claims.py` (append after `ClaimHolder`, l. 17)
- Modify: `unlit/modules/runs/domain/errors.py` (imports l. 5; append after `ClaimedError`, l. 211)
- Modify: `unlit/modules/runs/domain/steps.py:35-51`
- Create: `unlit/modules/runs/application/logic/card_run_status.py`
- Create: `unlit/modules/runs/application/logic/card_outcome_comment.py`
- Create: `tests/modules/runs/domain/test_claims.py`
- Modify: `tests/modules/runs/domain/test_errors.py` (imports l. 6-31; append at the end)
- Modify: `tests/modules/runs/domain/test_steps.py` (append at the end)
- Create: `tests/modules/runs/application/logic/test_card_run_status.py`
- Create: `tests/modules/runs/application/logic/test_card_outcome_comment.py`

**Interfaces:**
- Consumes: `StopSignal` (`unlit/kernel/stop.py`: `.requested`, `.request(command)`, `.trigger(story_id)`), `CANCELED`
  (`unlit/kernel/logic/canceled.py`), `compose_done`, `compose_escalated`, `compose_canceled`, `agent_reason`
  (`unlit/modules/runs/application/logic/comments.py`), `Card` (`domain/published.py`), `Comment` (`domain/comment.py`).
- Produces:
  - `LeaseHolder(run_id: str, pid: int, host: str, heartbeat_at: datetime)` — frozen dataclass, `domain/claims.py`.
  - `LeaseHeldError(holder: LeaseHolder)` with `.holder`; `ClaimHeldError(holder: ClaimHolder)` with `.holder`;
    `RunIsLiveError(holder: LeaseHolder, now: datetime)` with `.run_id` — all `RuntimeError`, `domain/errors.py`.
  - `SubtaskDrive(..., warnings: tuple[str, ...] = (), skipped: tuple[str, ...] = ())`.
  - `card_run_status(status: Literal["done", "escalated", "stopped"], stop: StopSignal) -> str`.
  - `card_outcome_comment(*, run_id: str, card: Card, drive: SubtaskDrive, stop: StopSignal, branch: str, token: str) -> Comment | None`.

- [ ] **Step 1: Write the failing domain tests**

Create `tests/modules/runs/domain/test_claims.py`:

```python
import dataclasses
from datetime import UTC, datetime

import pytest

from unlit.modules.runs.domain.claims import LeaseHolder

BEAT = datetime(2026, 9, 30, 8, 0, 0, tzinfo=UTC)


@pytest.mark.parametrize("field", ["run_id", "pid", "host", "heartbeat_at"])
def test_a_lease_holder_is_frozen_and_equal_by_value(field):
    holder = LeaseHolder(run_id="r2", pid=4242, host="box", heartbeat_at=BEAT)

    assert (holder, holder == LeaseHolder("r2", 4242, "box", BEAT.replace(hour=9))) == (
        LeaseHolder("r2", 4242, "box", BEAT), False,
    )
    with pytest.raises(dataclasses.FrozenInstanceError):
        setattr(holder, field, None)
```

In `tests/modules/runs/domain/test_errors.py`, change the two import lines:

```python
from unlit.modules.runs.domain.claims import ClaimHolder, LeaseHolder
from unlit.modules.runs.domain.errors import (
    BaseBranchError,
    BaseFailed,
    BoardError,
    BoardLockError,
    CardStatusError,
    CensusOrderError,
    CheckpointMismatchError,
    ClaimedError,
    ClaimHeldError,
    DependencyCycleError,
    InvalidProfileError,
    LeaseHeldError,
    MilestoneBlockersError,
    MilestoneNotFoundError,
    NotResumableError,
    ParentlessCardError,
    RecordsRefusedError,
    RepositoryBusyError,
    RunIsLiveError,
    StoryBlockedError,
    StoryNotFoundError,
    SubtaskWalkError,
    UnfinishedMergeError,
    UnknownRunError,
    UnreadableProfileError,
    WorkflowStepError,
)
```

and append at the end of the file:

```python
LIVE_BEAT = CLAIM_READ_AT - timedelta(seconds=12.9)


def test_a_run_still_live_names_its_holder_its_heartbeat_age_and_unlit_status():
    holder = LeaseHolder(run_id="r2", pid=4242, host="box", heartbeat_at=LIVE_BEAT)

    error = RunIsLiveError(holder, CLAIM_READ_AT)

    assert (str(error), error.run_id, isinstance(error, RuntimeError)) == (
        "run r2 is still running in pid 4242 on box (heartbeat 12s ago); wait for it to exit, or `unlit status r2`",
        "r2",
        True,
    )


@pytest.mark.parametrize("error, holder, message", [
    pytest.param(LeaseHeldError, LeaseHolder(run_id="r2", pid=4242, host="box", heartbeat_at=LIVE_BEAT),
                 "the lease of run r2 is held by pid 4242 on box", id="a held lease"),
    pytest.param(ClaimHeldError, ClaimHolder(key="card:c1", run_id="r2", pid=4242, host="box", heartbeat_at=LIVE_BEAT),
                 "card:c1 is held by the live lease of run r2", id="a held claim"),
])
def test_a_held_lease_or_claim_keeps_its_holder(error, holder, message):
    raised = error(holder)

    assert (raised.holder, str(raised), isinstance(raised, RuntimeError)) == (holder, message, True)
```

Append to `tests/modules/runs/domain/test_steps.py`:

```python
def test_a_drive_s_skipped_phases_default_to_empty_and_take_part_in_equality():
    plain = SubtaskDrive("done")
    skipped = SubtaskDrive("done", skipped=("plan", "plan_check"))
    positional = SubtaskDrive("stopped", None, None, "verify", None, {"plan": "ok"}, ("w1",))

    assert (
        plain.skipped, skipped.skipped, plain == skipped,
        positional.before_phase, positional.results, positional.warnings, positional.skipped,
    ) == ((), ("plan", "plan_check"), False, "verify", {"plan": "ok"}, ("w1",), ())
```

- [ ] **Step 2: Run them to see them fail**

Run: `timeout 300 uv run pytest -q tests/modules/runs/domain/test_claims.py tests/modules/runs/domain/test_errors.py tests/modules/runs/domain/test_steps.py`
Expected: collection errors, `ImportError: cannot import name 'LeaseHolder'`; once that exists, `TypeError: ... unexpected keyword argument 'skipped'`.

- [ ] **Step 3: Implement the domain values**

Append to `unlit/modules/runs/domain/claims.py`:

```python


@dataclass(frozen=True)
class LeaseHolder:
    """The live lease that holds a run: `run_id` the run, `pid` and `host` its process, `heartbeat_at` its last
    heartbeat, an aware UTC datetime. Equal by value."""

    run_id: str
    pid: int
    host: str
    heartbeat_at: datetime
```

In `unlit/modules/runs/domain/errors.py`, change the import to
`from unlit.modules.runs.domain.claims import ClaimHolder, LeaseHolder` and add after `ClaimedError`:

```python
class LeaseHeldError(RuntimeError):
    """Another live process holds the lease of the run `holder.run_id`; nothing was taken or written.

    `holder` is that lease. The message names the run, the pid and the host.
    """

    def __init__(self, holder: LeaseHolder) -> None:
        self.holder = holder
        super().__init__(f"the lease of run {holder.run_id} is held by pid {holder.pid} on {holder.host}")


class ClaimHeldError(RuntimeError):
    """Another run's live lease holds the claim `holder.key`; nothing was taken or written.

    `holder` is that claim and its lease. The message names the key and the run.
    """

    def __init__(self, holder: ClaimHolder) -> None:
        self.holder = holder
        super().__init__(f"{holder.key} is held by the live lease of run {holder.run_id}")


class RunIsLiveError(RuntimeError):
    """The run is still driven by another live process; nothing was run or written.

    `run_id` is the run, kept so a script acts on the refusal without parsing the message. With `age` the whole seconds
    from the holder's heartbeat to `now`, truncated, the message is `run <run_id> is still running in pid <pid> on
    <host> (heartbeat <age>s ago); wait for it to exit, or `unlit status <run_id>``.
    """

    def __init__(self, holder: LeaseHolder, now: datetime) -> None:
        self.run_id = holder.run_id
        age = int((now - holder.heartbeat_at).total_seconds())
        super().__init__(
            f"run {holder.run_id} is still running in pid {holder.pid} on {holder.host} (heartbeat {age}s ago);"
            f" wait for it to exit, or `unlit status {holder.run_id}`"
        )
```

Replace `SubtaskDrive` in `unlit/modules/runs/domain/steps.py` (l. 35-51) with:

```python
@dataclass(frozen=True)
class SubtaskDrive:
    """What one subtask's drive did. Equal by value.

    `status` is how its walk ended. `failed_phase` and `detail` are the phase an escalation ended at and why;
    `before_phase` the phase a stop parked before; `resumed_at` the phase the walk continued from a checkpoint at, `None`
    for a fresh walk or a declined checkpoint. `results` holds each phase's result by phase name, as the walk left them,
    a new empty mapping per drive when none is given. `warnings` are every warning the drive raised, in order, and
    `skipped` the phases the walk skipped, in order.
    """

    status: Literal["done", "escalated", "stopped"]
    failed_phase: str | None = None
    detail: str | None = None
    before_phase: str | None = None
    resumed_at: str | None = None
    results: Mapping[str, object] = field(default_factory=dict)
    warnings: tuple[str, ...] = ()
    skipped: tuple[str, ...] = ()
```

- [ ] **Step 4: Run the domain tests to see them pass**

Run: `timeout 300 uv run pytest -q tests/modules/runs/domain/`
Expected: all pass.

- [ ] **Step 5: Write the failing rule tests**

Create `tests/modules/runs/application/logic/test_card_run_status.py`:

```python
import pytest

from unlit.kernel.stop import StopSignal
from unlit.modules.runs.application.logic.card_run_status import card_run_status


def requested(*commands: str) -> StopSignal:
    stop = StopSignal()
    for command in commands:
        stop.request(command)
    return stop


def triggered() -> StopSignal:
    stop = StopSignal()
    stop.trigger("s1")
    return stop


@pytest.mark.parametrize("stop, status, expected", [
    pytest.param(requested(), "done", "done", id="no-request-done"),
    pytest.param(requested(), "escalated", "escalated", id="no-request-escalated"),
    pytest.param(requested(), "stopped", "stopped", id="no-request-stopped"),
    pytest.param(requested("pause"), "done", "done", id="pause-done"),
    pytest.param(requested("pause"), "escalated", "escalated", id="pause-escalated"),
    pytest.param(requested("pause"), "stopped", "stopped", id="pause-stopped"),
    pytest.param(requested("cancel"), "done", "canceled", id="cancel-done"),
    pytest.param(requested("cancel"), "escalated", "canceled", id="cancel-escalated"),
    pytest.param(requested("cancel"), "stopped", "canceled", id="cancel-stopped"),
    pytest.param(triggered(), "escalated", "escalated", id="triggered-with-no-request"),
])
def test_a_cancel_closes_the_run_and_nothing_else_changes_the_walk_s_status(stop, status, expected):
    assert card_run_status(status, stop) == expected
```

Create `tests/modules/runs/application/logic/test_card_outcome_comment.py`:

```python
import pytest

from unlit.kernel.stop import StopSignal
from unlit.modules.runs.application.logic.card_outcome_comment import card_outcome_comment
from unlit.modules.runs.application.logic.comments import (
    agent_reason,
    compose_canceled,
    compose_done,
    compose_escalated,
)
from unlit.modules.runs.domain.published import Card
from unlit.modules.runs.domain.steps import SubtaskDrive

RUN = "20260930T080030Z-0000000b"
CARD = Card(id="c1", title="Card one", status="todo", parent_id="s1")
BRANCH = "m3/task-card-one"
TOKEN = "tok-1"
RESULTS = {"spec": {"path": "docs/specs/c1.md"}, "review": {"unresolved_blockers": ["b1", "", "b2"]}}

DONE = SubtaskDrive("done", results=RESULTS)
ESCALATED = SubtaskDrive("escalated", failed_phase="review", detail="two blockers left", results=RESULTS)
UNPHASED = SubtaskDrive("escalated", detail="the walk gave up")
STOPPED = SubtaskDrive("stopped", before_phase="review")

DONE_COMMENT = compose_done(run_id=RUN, card_id="c1", results=RESULTS, branch=BRANCH, resumed_at=None)
ESCALATED_COMMENT = compose_escalated(
    run_id=RUN, card_id="c1", token=TOKEN, failed_phase="review", detail="two blockers left",
    reason=agent_reason(RESULTS, "review"),
)
UNPHASED_COMMENT = compose_escalated(
    run_id=RUN, card_id="c1", token=TOKEN, failed_phase="", detail="the walk gave up", reason=None,
)
CANCELED_COMMENT = compose_canceled(
    run_id=RUN, card_id="c1", before_phase="review", branch=BRANCH, relaunch="unlit run --card c1",
)


def requested(*commands: str) -> StopSignal:
    stop = StopSignal()
    for command in commands:
        stop.request(command)
    return stop


@pytest.mark.parametrize("drive, stop, expected", [
    pytest.param(DONE, requested(), DONE_COMMENT, id="done"),
    pytest.param(DONE, requested("pause"), DONE_COMMENT, id="done-under-a-pause"),
    pytest.param(DONE, requested("cancel"), DONE_COMMENT, id="done-under-a-cancel"),
    pytest.param(ESCALATED, requested(), ESCALATED_COMMENT, id="escalated"),
    pytest.param(UNPHASED, requested(), UNPHASED_COMMENT, id="escalated-with-no-phase"),
    pytest.param(ESCALATED, requested("cancel"), ESCALATED_COMMENT, id="escalated-under-a-cancel"),
    pytest.param(STOPPED, requested("cancel"), CANCELED_COMMENT, id="stopped-by-a-cancel"),
    pytest.param(STOPPED, requested("pause"), None, id="stopped-by-a-pause"),
    pytest.param(STOPPED, requested(), None, id="stopped-with-no-request"),
])
def test_the_outcome_comment_is_chosen_by_the_walk_s_status_first(drive, stop, expected):
    assert card_outcome_comment(run_id=RUN, card=CARD, drive=drive, stop=stop, branch=BRANCH, token=TOKEN) == expected


def test_a_cancel_comment_relaunches_with_unlit_run_card():
    comment = card_outcome_comment(
        run_id=RUN, card=CARD, drive=STOPPED, stop=requested("cancel"), branch=BRANCH, token=TOKEN,
    )

    assert comment is not None
    assert (comment.card_id, "relaunch: `unlit run --card c1`" in comment.body.splitlines()) == ("c1", True)
```

- [ ] **Step 6: Run them to see them fail**

Run: `timeout 300 uv run pytest -q tests/modules/runs/application/logic/test_card_run_status.py tests/modules/runs/application/logic/test_card_outcome_comment.py`
Expected: `ModuleNotFoundError: No module named 'unlit.modules.runs.application.logic.card_run_status'` (and `card_outcome_comment`).

- [ ] **Step 7: Implement the two rules**

Create `unlit/modules/runs/application/logic/card_run_status.py`:

```python
from typing import Literal

from unlit.kernel.logic.canceled import CANCELED
from unlit.kernel.stop import StopSignal


def card_run_status(status: Literal["done", "escalated", "stopped"], stop: StopSignal) -> str:
    """The status a card run's run row ends with: `canceled` when `stop` carries a cancel request, whatever `status`
    is; otherwise `status`, unchanged, a pause and a triggered stop with no request included."""
    if stop.requested == "cancel":
        return CANCELED
    return status
```

Create `unlit/modules/runs/application/logic/card_outcome_comment.py`:

```python
from unlit.kernel.stop import StopSignal
from unlit.modules.runs.application.logic.comments import (
    agent_reason,
    compose_canceled,
    compose_done,
    compose_escalated,
)
from unlit.modules.runs.domain.comment import Comment
from unlit.modules.runs.domain.published import Card
from unlit.modules.runs.domain.steps import SubtaskDrive


def card_outcome_comment(
    *,
    run_id: str,
    card: Card,
    drive: SubtaskDrive,
    stop: StopSignal,
    branch: str,
    token: str,
) -> Comment | None:
    """The one comment a card run leaves on `card`, chosen by `drive.status` first.

    `done`: the done comment from `drive.results` on `branch`. `escalated`: the escalation comment keyed by the lease
    `token`, its phase `drive.failed_phase` (`""` when `None`), its detail and the agent's reason. `stopped` under a
    cancel request on `stop`: the cancel comment naming the phase it stopped before, `branch` and the relaunch
    `unlit run --card <card id>`. `stopped` otherwise: `None`.
    """
    if drive.status == "done":
        return compose_done(run_id=run_id, card_id=card.id, results=drive.results, branch=branch, resumed_at=None)
    if drive.status == "escalated":
        failed_phase = drive.failed_phase or ""
        return compose_escalated(
            run_id=run_id,
            card_id=card.id,
            token=token,
            failed_phase=failed_phase,
            detail=drive.detail,
            reason=agent_reason(drive.results, failed_phase),
        )
    if stop.requested == "cancel":
        return compose_canceled(
            run_id=run_id,
            card_id=card.id,
            before_phase=drive.before_phase,
            branch=branch,
            relaunch=f"unlit run --card {card.id}",
        )
    return None
```

- [ ] **Step 8: Run the task's tests and the gates**

Run: `timeout 300 uv run pytest -q tests/modules/runs/` — Expected: all pass.
Run: `timeout 600 uv run pytest -q && uv run ruff check && uv run xarch check --strict` — Expected: all green. If
`xarch` lists a `weak` finding or a `no-twins` pair for a new class, follow its `fix:` line; never loosen the profile.

- [ ] **Step 9: Commit**

```bash
git add unlit/modules/runs/domain/claims.py unlit/modules/runs/domain/errors.py unlit/modules/runs/domain/steps.py \
  unlit/modules/runs/application/logic/card_run_status.py unlit/modules/runs/application/logic/card_outcome_comment.py \
  tests/modules/runs/domain/test_claims.py tests/modules/runs/domain/test_errors.py tests/modules/runs/domain/test_steps.py \
  tests/modules/runs/application/logic/test_card_run_status.py tests/modules/runs/application/logic/test_card_outcome_comment.py
git commit -m "feat(runs): card_run_status, card_outcome_comment, the lease refusals and SubtaskDrive.skipped"
```

---

### Task 2: The drive

**Files:**
- Modify: `unlit/modules/runs/application/ports/subtask_walker.py` (imports l. 1-7; append `walk_task` after l. 32)
- Modify: `tests/fakes/fake_subtask_walker.py` (whole file shown below)
- Modify: `tests/modules/runs/application/ports/test_subtask_walker.py` (imports l. 1-10; append at the end)
- Create: `unlit/modules/runs/application/services/subtask_drive_service.py`
- Create: `tests/modules/runs/application/services/test_subtask_drive_service.py`

**Interfaces:**
- Consumes: `SubtaskDrive` with `skipped` (Task 1); `gate_context(commands, allow_no_verification) -> dict`
  (`application/logic/gate_context.py`); `SubtaskDriver.drive`'s keyword signature
  (`application/ports/subtask_driver.py`); `a_checkpoint` (`tests/modules/runs/builders.py`).
- Produces:
  - `SubtaskWalker.walk_task(self, *, story_id: str, subtask: SubtaskRun, repo_dir: Path, commands: tuple[str, ...], card: Card, parent_story: Card, extra_context: Mapping[str, object], stop: StopSignal, resume_from: RunCheckpoint | None) -> SubtaskDrive`.
  - `FakeSubtaskWalker(ends=(), journal=None, *, drives=())`, journalling
    `("walk_task", story_id, subtask, repo_dir, commands, card, parent_story, dict(extra_context), stop, resume_from)`.
  - `SubtaskDriveService(walker: SubtaskWalker)` with
    `drive(*, card, parent, subtask, repo_dir, commands, allow_no_verification, stop, resume_from) -> SubtaskDrive`,
    usable as a `SubtaskDriver`.

- [ ] **Step 1: Write the failing port tests**

In `tests/modules/runs/application/ports/test_subtask_walker.py`, replace the imports (l. 1-10) with:

```python
from pathlib import Path

import pytest

from tests.fakes.fake_subtask_walker import FakeSubtaskWalker
from tests.modules.runs.builders import a_checkpoint
from unlit.kernel.stop import StopSignal
from unlit.modules.runs.application.ports.subtask_walker import SubtaskWalker
from unlit.modules.runs.domain.errors import CheckpointMismatchError, SubtaskWalkError
from unlit.modules.runs.domain.models import SubtaskRun
from unlit.modules.runs.domain.published import Card
from unlit.modules.runs.domain.steps import SubtaskDrive, WalkEnd
```

and append at the end:

```python
CARD = Card(id="base-s9", title="Base", status="todo", parent_id="bases")
STORY_CARD = Card(id="bases", title="Merged bases", status="in_progress")
CHECKPOINT = a_checkpoint("base-s9", 3, "parked", phase="review")


def walk_task(port: SubtaskWalker, resume_from=None) -> SubtaskDrive:
    return port.walk_task(
        story_id="bases", subtask=SUBTASK, repo_dir=REPO, commands=("pytest",), card=CARD, parent_story=STORY_CARD,
        extra_context={"suite_cmds": ["pytest"]}, stop=STOP, resume_from=resume_from,
    )


def test_task_walks_answer_their_drives_in_order_and_are_journalled():
    journal: list[tuple] = []
    first, second = SubtaskDrive("done", skipped=("plan",)), SubtaskDrive("stopped", before_phase="review")
    port = FakeSubtaskWalker(journal=journal, drives=[first, second])

    answers = (walk_task(port), walk_task(port, CHECKPOINT))

    assert (answers, journal) == (
        (first, second),
        [
            ("walk_task", "bases", SUBTASK, REPO, ("pytest",), CARD, STORY_CARD, {"suite_cmds": ["pytest"]}, STOP, None),
            ("walk_task", "bases", SUBTASK, REPO, ("pytest",), CARD, STORY_CARD, {"suite_cmds": ["pytest"]}, STOP,
             CHECKPOINT),
        ],
    )


@pytest.mark.parametrize("raised", [
    pytest.param(SubtaskWalkError("a journal write gave up"), id="a refused walk"),
    pytest.param(CheckpointMismatchError("saved under another digest"), id="a checkpoint of another digest"),
])
def test_a_scripted_task_walk_exception_is_raised(raised):
    port = FakeSubtaskWalker(drives=[raised])

    with pytest.raises(type(raised)) as caught:
        walk_task(port)

    assert (caught.value, len(port.journal)) == (raised, 1)


def test_a_task_walk_past_the_last_drive_is_a_bug_of_the_test():
    port = FakeSubtaskWalker(drives=[SubtaskDrive("done")])
    walk_task(port)

    with pytest.raises(LookupError) as raised:
        walk_task(port)

    assert str(raised.value) == "no drive scripted for task walk 2"


def test_task_walks_leave_the_integrate_ends_alone():
    port = FakeSubtaskWalker([WalkEnd("escalated", "verify", "red")], drives=[SubtaskDrive("done")])

    assert (walk_task(port), walk(port, "m7/b")) == (SubtaskDrive("done"), WalkEnd("escalated", "verify", "red"))
```

- [ ] **Step 2: Run them to see them fail**

Run: `timeout 300 uv run pytest -q tests/modules/runs/application/ports/test_subtask_walker.py`
Expected: FAIL, `TypeError: FakeSubtaskWalker.__init__() got an unexpected keyword argument 'drives'`.

- [ ] **Step 3: Add the port method and the fake**

In `unlit/modules/runs/application/ports/subtask_walker.py`, replace the imports with:

```python
from collections.abc import Mapping
from pathlib import Path
from typing import Protocol

from unlit.kernel.stop import StopSignal
from unlit.modules.runs.domain.models import SubtaskRun
from unlit.modules.runs.domain.published import Card
from unlit.modules.runs.domain.resume import RunCheckpoint
from unlit.modules.runs.domain.steps import SubtaskDrive, WalkEnd
```

and append inside `SubtaskWalker`, after `walk_integrate`:

```python
    def walk_task(
        self,
        *,
        story_id: str,
        subtask: SubtaskRun,
        repo_dir: Path,
        commands: tuple[str, ...],
        card: Card,
        parent_story: Card,
        extra_context: Mapping[str, object],
        stop: StopSignal,
        resume_from: RunCheckpoint | None,
    ) -> SubtaskDrive:
        """Walk `subtask` of story `story_id` through the `task` workflow to an end, and say what the walk did.

        `card` is the subtask's card and `parent_story` its story's, as the board shows them; `extra_context` holds more
        binding keys; `stop` is the walk's only stop; `resume_from` is a checkpoint to continue, or `None` to start at
        the first phase. The answer carries the walk's status, failed phase, detail, the phase it parked before, the
        phase it resumed at, the results by phase, the phases it skipped and every warning, the walk's own then its
        runner's, in order. Raises `CheckpointMismatchError` when the checkpoint was saved under another digest of the
        workflow, nothing run; `SubtaskWalkError`, its message the workflow's, when the workflow refused the walk or a
        journal write gave up.
        """
        ...
```

Replace `tests/fakes/fake_subtask_walker.py` with:

```python
from collections.abc import Mapping, Sequence
from pathlib import Path

from unlit.kernel.stop import StopSignal
from unlit.modules.runs.domain.models import SubtaskRun
from unlit.modules.runs.domain.published import Card
from unlit.modules.runs.domain.resume import RunCheckpoint
from unlit.modules.runs.domain.steps import SubtaskDrive, WalkEnd


class FakeSubtaskWalker:
    """`SubtaskWalker` answering each integrate walk with the next of `ends` and each task walk with the next of
    `drives`, raising the answer when it is an exception.

    Each `walk_integrate` first appends `("walk_integrate", story_id, subtask, repo_dir, commands, dict(extra_context),
    stop, resume_from)` and each `walk_task` `("walk_task", story_id, subtask, repo_dir, commands, card, parent_story,
    dict(extra_context), stop, resume_from)` to `journal` (the list given, kept as that very object, else a new list).
    The two sequences are consumed apart. A walk past the last answer of its sequence raises `LookupError`, a bug of the
    test.
    """

    def __init__(
        self,
        ends: Sequence[WalkEnd | Exception] = (),
        journal: list[tuple] | None = None,
        *,
        drives: Sequence[SubtaskDrive | Exception] = (),
    ) -> None:
        self.ends = list(ends)
        self.drives = list(drives)
        self.journal: list[tuple] = journal if journal is not None else []
        self.walked = 0
        self.walked_tasks = 0

    def walk_integrate(
        self,
        *,
        story_id: str,
        subtask: SubtaskRun,
        repo_dir: Path,
        commands: tuple[str, ...],
        extra_context: Mapping[str, object],
        stop: StopSignal | None,
        resume_from: object | None,
    ) -> WalkEnd:
        self.journal.append(("walk_integrate", story_id, subtask, repo_dir, commands, dict(extra_context), stop, resume_from))
        self.walked += 1
        return scripted(self.ends, self.walked, f"no walk end scripted for walk {self.walked}")

    def walk_task(
        self,
        *,
        story_id: str,
        subtask: SubtaskRun,
        repo_dir: Path,
        commands: tuple[str, ...],
        card: Card,
        parent_story: Card,
        extra_context: Mapping[str, object],
        stop: StopSignal,
        resume_from: RunCheckpoint | None,
    ) -> SubtaskDrive:
        self.journal.append(
            ("walk_task", story_id, subtask, repo_dir, commands, card, parent_story, dict(extra_context), stop, resume_from)
        )
        self.walked_tasks += 1
        return scripted(self.drives, self.walked_tasks, f"no drive scripted for task walk {self.walked_tasks}")


def scripted[T](answers: Sequence[T | Exception], count: int, missing: str) -> T:
    if count > len(answers):
        raise LookupError(missing)
    answer = answers[count - 1]
    if isinstance(answer, Exception):
        raise answer
    return answer
```

- [ ] **Step 4: Run the port tests to see them pass**

Run: `timeout 300 uv run pytest -q tests/modules/runs/application/ports/test_subtask_walker.py`
Expected: all pass (the three existing tests included).

- [ ] **Step 5: Write the failing service tests**

Create `tests/modules/runs/application/services/test_subtask_drive_service.py`:

```python
from pathlib import Path

import pytest

from tests.fakes.fake_subtask_walker import FakeSubtaskWalker
from tests.modules.runs.builders import a_checkpoint
from unlit.kernel.stop import StopSignal
from unlit.modules.runs.application.ports.subtask_driver import SubtaskDriver
from unlit.modules.runs.application.services.subtask_drive_service import SubtaskDriveService
from unlit.modules.runs.domain.errors import CheckpointMismatchError, SubtaskWalkError
from unlit.modules.runs.domain.models import SubtaskRun
from unlit.modules.runs.domain.published import Card
from unlit.modules.runs.domain.steps import SubtaskDrive

REPO = Path("/w/repo")
STORY = Card(id="s1", title="Story one", status="in_progress")
CARD = Card(id="c1", title="Card one", status="todo", parent_id="s1")
OTHER = Card(id="c2", title="Card two", status="todo", parent_id="s1")
ROW = SubtaskRun(card_id="c1", branch="m3/task-card-one", base_branch="main", status="started")
OTHER_ROW = SubtaskRun(card_id="c2", branch="m3/task-card-two", base_branch="m3/task-card-one", status="started")
CHECKPOINT = a_checkpoint("c1", 4, "parked", phase="review")


def a_service(*drives: SubtaskDrive | Exception) -> tuple[SubtaskDriver, FakeSubtaskWalker]:
    walker = FakeSubtaskWalker(drives=drives or [SubtaskDrive("done")])
    return SubtaskDriveService(walker), walker


def drive(
    driver: SubtaskDriver,
    stop: StopSignal,
    *,
    card: Card = CARD,
    row: SubtaskRun = ROW,
    commands=("pytest",),
    allow_no_verification: bool = False,
    resume_from=None,
) -> SubtaskDrive:
    return driver.drive(
        card=card, parent=STORY, subtask=row, repo_dir=REPO, commands=commands,
        allow_no_verification=allow_no_verification, stop=stop, resume_from=resume_from,
    )


@pytest.mark.parametrize("commands, allow, walked_commands, context", [
    pytest.param(["pytest"], False, ("pytest",),
                 {"suite_cmds": ["pytest"], "allow_no_verification": False, "caller_provided": False,
                  "provided_verification": None},
                 id="with-suite"),
    pytest.param((), True, (),
                 {"suite_cmds": [], "allow_no_verification": True, "caller_provided": False,
                  "provided_verification": None},
                 id="opted-out"),
])
def test_the_drive_walks_task_with_the_gate_parameters(commands, allow, walked_commands, context):
    driver, walker = a_service()
    stop = StopSignal()

    drive(driver, stop, commands=commands, allow_no_verification=allow)

    assert walker.journal == [
        ("walk_task", "s1", ROW, REPO, walked_commands, CARD, STORY, context, stop, None),
    ]
    assert list(walker.journal[0][7]) == ["suite_cmds", "allow_no_verification", "caller_provided", "provided_verification"]


def test_the_walk_s_drive_comes_back_unchanged():
    walked = SubtaskDrive(
        "escalated", failed_phase="review", detail="red", before_phase=None, resumed_at="implement",
        results={"review": {"findings": []}}, warnings=("w1", "w2"), skipped=("plan",),
    )
    driver, _walker = a_service(walked)

    assert drive(driver, StopSignal()) == walked


def a_triggered_stop() -> StopSignal:
    stop = StopSignal()
    stop.trigger("s1")
    return stop


@pytest.mark.parametrize("stop", [
    pytest.param(StopSignal(), id="untriggered"),
    pytest.param(a_triggered_stop(), id="triggered"),
])
def test_the_stop_handed_to_the_walk_is_the_one_given(stop):
    driver, walker = a_service()
    triggered = stop.triggered

    drive(driver, stop)

    assert (walker.journal[0][8] is stop, stop.triggered) == (True, triggered)


def test_two_drives_each_hand_their_own_stop():
    driver, walker = a_service(SubtaskDrive("done"), SubtaskDrive("done"))
    first, second = StopSignal(), StopSignal()

    drive(driver, first)
    drive(driver, second)

    assert (walker.journal[0][8] is first, walker.journal[1][8] is second) == (True, True)


@pytest.mark.parametrize("resume_from", [
    pytest.param(CHECKPOINT, id="checkpoint"),
    pytest.param(None, id="none"),
])
def test_a_checkpoint_reaches_the_walk_beside_the_stop(resume_from):
    driver, walker = a_service()
    stop = StopSignal()

    drive(driver, stop, resume_from=resume_from)

    assert (walker.journal[0][8] is stop, walker.journal[0][9]) == (True, resume_from)


def test_two_subtasks_each_walk_their_own_row_and_card():
    driver, walker = a_service(SubtaskDrive("done"), SubtaskDrive("done"))
    stop = StopSignal()

    drive(driver, stop)
    drive(driver, stop, card=OTHER, row=OTHER_ROW)

    assert [(entry[1], entry[2], entry[5], entry[6]) for entry in walker.journal] == [
        ("s1", ROW, CARD, STORY), ("s1", OTHER_ROW, OTHER, STORY),
    ]


@pytest.mark.parametrize("raised", [
    pytest.param(CheckpointMismatchError("saved under another digest"), id="checkpoint-mismatch"),
    pytest.param(SubtaskWalkError("a journal write gave up"), id="walk-refused"),
    pytest.param(RuntimeError("the walk crashed"), id="runtime-error"),
])
def test_a_walk_failure_propagates_as_the_same_object(raised):
    driver, walker = a_service(raised)

    with pytest.raises(type(raised)) as caught:
        drive(driver, StopSignal())

    assert (caught.value, len(walker.journal)) == (raised, 1)
```

- [ ] **Step 6: Run them to see them fail**

Run: `timeout 300 uv run pytest -q tests/modules/runs/application/services/test_subtask_drive_service.py`
Expected: `ModuleNotFoundError: No module named 'unlit.modules.runs.application.services.subtask_drive_service'`.

- [ ] **Step 7: Implement the service**

Create `unlit/modules/runs/application/services/subtask_drive_service.py`:

```python
from collections.abc import Sequence
from pathlib import Path

from unlit.kernel.stop import StopSignal
from unlit.modules.runs.application.logic.gate_context import gate_context
from unlit.modules.runs.application.ports.subtask_walker import SubtaskWalker
from unlit.modules.runs.domain.models import SubtaskRun
from unlit.modules.runs.domain.published import Card
from unlit.modules.runs.domain.resume import RunCheckpoint
from unlit.modules.runs.domain.steps import SubtaskDrive


class SubtaskDriveService:
    """Drives one subtask of a run through the `task` workflow over `walker`, a walker bound to that run; it fits
    `SubtaskDriver`."""

    def __init__(self, walker: SubtaskWalker) -> None:
        self._walker = walker

    def drive(
        self,
        *,
        card: Card,
        parent: Card,
        subtask: SubtaskRun,
        repo_dir: Path,
        commands: Sequence[str],
        allow_no_verification: bool,
        stop: StopSignal,
        resume_from: RunCheckpoint | None,
    ) -> SubtaskDrive:
        """Walk `subtask` of the story `parent` through the `task` workflow once, and answer the walk's drive unchanged.

        The walk gets `commands` as a tuple, `card` and `parent`, the four gate keys `gate_context` gives for
        `commands` and `allow_no_verification`, `stop` itself and `resume_from` as given. Nothing is caught: an
        escalation is `status == "escalated"`, a stop `"stopped"`, and `CheckpointMismatchError`, `SubtaskWalkError` or
        any other exception of the walk propagates unchanged.
        """
        return self._walker.walk_task(
            story_id=parent.id,
            subtask=subtask,
            repo_dir=repo_dir,
            commands=tuple(commands),
            card=card,
            parent_story=parent,
            extra_context=gate_context(commands, allow_no_verification),
            stop=stop,
            resume_from=resume_from,
        )
```

- [ ] **Step 8: Run the task's tests and the gates**

Run: `timeout 300 uv run pytest -q tests/modules/runs/` — Expected: all pass.
Run: `timeout 600 uv run pytest -q && uv run ruff check && uv run xarch check --strict` — Expected: all green.

- [ ] **Step 9: Commit**

```bash
git add unlit/modules/runs/application/ports/subtask_walker.py tests/fakes/fake_subtask_walker.py \
  tests/modules/runs/application/ports/test_subtask_walker.py \
  unlit/modules/runs/application/services/subtask_drive_service.py \
  tests/modules/runs/application/services/test_subtask_drive_service.py
git commit -m "feat(runs): SubtaskDriveService drives one subtask through the task walk over SubtaskWalker.walk_task"
```

---

### Task 3: The card run

**Files:**
- Modify: `unlit/modules/runs/application/ports/run_records.py` (imports l. 1-6; docstring l. 10; add three methods)
- Modify: `tests/fakes/fake_run_records.py` (whole file shown below)
- Modify: `tests/modules/runs/application/ports/test_run_records.py` (imports l. 1-10; append at the end)
- Create: `unlit/modules/runs/application/services/card_run_service.py`
- Create: `tests/modules/runs/application/services/test_card_run_service.py`

**Interfaces:**
- Consumes: Task 1's `LeaseHolder`, `LeaseHeldError`, `ClaimHeldError`, `RunIsLiveError`, `card_run_status`,
  `card_outcome_comment`, `SubtaskDrive.skipped`; `CardPreflightService.preflight(...) -> CardPreflight`;
  `CommentOutboxService.enqueue(comment, *, run_id, now)` and `.flush(repo_dir, *, card_ids) -> list[str]`;
  `SubtaskDriver.drive(...)`; `ClaimedError(holder, now)`; `FakeSubtaskDriver(drives, journal)` and its `ScriptedDrive`;
  `FakeRunsBoard.lock_error`; `FakeOutboxRecords(witness=...)`.
- Produces:
  - `RunRecords.record_run(run: Run) -> None`,
    `RunRecords.hold(run_id: str, claims: Sequence[str]) -> AbstractContextManager[str]`,
    `RunRecords.controlled[T](work: Callable[[], T], *, token: str, stop: StopSignal) -> T`.
  - `FakeRunRecords(journal=None, *, runs=None, checkpoints=(), claims=(), open_checkpoints=None, token="lease-token", refusal=None, controls=())`.
  - `DriverFactory = Callable[[Run], SubtaskDriver]`; `CardRunService(preflight, records, drivers, comments, clock)`
    with `run(card_id, *, root, branch_prefix, base_branch="master", commands=(), allow_no_verification=False, launcher=None, isolation_warning=None, harness_timeout=None, harness_timeouts=None) -> dict[str, Any]`.

- [ ] **Step 1: Write the failing port tests**

In `tests/modules/runs/application/ports/test_run_records.py`, replace the imports (l. 1-10) with:

```python
from datetime import UTC, datetime
from pathlib import Path

import pytest

from tests.fakes.fake_run_records import FakeRunRecords
from tests.modules.runs.builders import a_checkpoint, a_milestone_run, an_attempt
from unlit.kernel.stop import StopSignal
from unlit.modules.runs.application.ports.run_records import RunRecords
from unlit.modules.runs.domain.claims import ClaimHolder, LeaseHolder
from unlit.modules.runs.domain.errors import ClaimHeldError, LeaseHeldError
from unlit.modules.runs.domain.models import StoryRun, SubtaskRun
```

and append at the end (`BEAT` is already defined at l. 58):

```python
def test_a_run_write_is_journalled():
    run = a_milestone_run("20260924T120000Z-00000009")
    fake = FakeRunRecords()
    port: RunRecords = fake

    port.record_run(run)

    assert fake.journal == [("record_run", run)]


def test_hold_yields_the_token_and_releases_it_on_leaving():
    fake = FakeRunRecords(token="t-7")
    port: RunRecords = fake

    with port.hold("r1", ["card:a", "branch:m3"]) as token:
        inside = list(fake.journal)

    assert (token, inside, fake.journal) == (
        "t-7",
        [("hold", "r1", ("card:a", "branch:m3"))],
        [("hold", "r1", ("card:a", "branch:m3")), ("release", "t-7")],
    )


@pytest.mark.parametrize("raised", [
    pytest.param(RuntimeError("the drive failed"), id="runtime-error"),
    pytest.param(KeyboardInterrupt(), id="keyboard-interrupt"),
])
def test_hold_releases_on_an_exception_and_lets_it_through(raised):
    fake = FakeRunRecords()
    port: RunRecords = fake

    with pytest.raises(type(raised)) as caught, port.hold("r1", ["card:a"]):
        raise raised

    assert (caught.value, fake.journal) == (raised, [("hold", "r1", ("card:a",)), ("release", "lease-token")])


@pytest.mark.parametrize("refusal, error", [
    pytest.param(LeaseHolder(run_id="r1", pid=7, host="box", heartbeat_at=BEAT), LeaseHeldError, id="lease-held"),
    pytest.param(ClaimHolder(key="card:a", run_id="r2", pid=8, host="box", heartbeat_at=BEAT), ClaimHeldError,
                 id="claim-held"),
])
def test_a_refused_hold_raises_before_yielding_and_releases_nothing(refusal, error):
    fake = FakeRunRecords(refusal=refusal)
    port: RunRecords = fake
    entered: list[str] = []

    with pytest.raises(error) as caught, port.hold("r1", ["card:a"]) as token:
        entered.append(token)

    assert (caught.value.holder, entered, fake.journal) == (refusal, [], [("hold", "r1", ("card:a",))])


class RecordingStop(StopSignal):
    def __init__(self) -> None:
        super().__init__()
        self.commands: list[str] = []

    def request(self, command):
        self.commands.append(command)
        return super().request(command)


def test_controlled_applies_its_controls_in_order_then_runs_the_work():
    fake = FakeRunRecords(controls=("pause", "cancel"))
    port: RunRecords = fake
    stop = RecordingStop()
    seen: list[tuple] = []

    def work() -> str:
        seen.append((list(stop.commands), list(fake.journal)))
        return "answer"

    answer = port.controlled(work, token="t-7", stop=stop)

    assert (answer, seen, stop.requested, fake.journal) == (
        "answer", [(["pause", "cancel"], [("controlled", "t-7")])], "cancel",
        [("controlled", "t-7"), ("closed", "t-7")],
    )


def test_controlled_lets_an_exception_of_the_work_through():
    fake = FakeRunRecords()
    port: RunRecords = fake
    failure = RuntimeError("the walk crashed")

    def work() -> str:
        raise failure

    with pytest.raises(RuntimeError) as caught:
        port.controlled(work, token="t-7", stop=StopSignal())

    assert (caught.value, fake.journal) == (failure, [("controlled", "t-7")])
```

- [ ] **Step 2: Run them to see them fail**

Run: `timeout 300 uv run pytest -q tests/modules/runs/application/ports/test_run_records.py`
Expected: FAIL, `AttributeError: 'FakeRunRecords' object has no attribute 'record_run'` and `TypeError: ... unexpected keyword argument 'token'`.

- [ ] **Step 3: Add the port methods and the fake**

In `unlit/modules/runs/application/ports/run_records.py`, replace the imports with:

```python
from collections.abc import Callable, Sequence
from contextlib import AbstractContextManager
from typing import Protocol

from unlit.kernel.stop import StopSignal
from unlit.modules.runs.domain.claims import ClaimHolder
from unlit.modules.runs.domain.models import Attempt, Run, StoryRun, SubtaskRun
from unlit.modules.runs.domain.resume import RunCheckpoint
```

replace the class docstring with:

```python
    """The writes `runs` makes to the records of the run it is driving (its rows, its lease and the control requests it
    applies), and the reads a resume makes of them."""
```

and add these three methods at the top of the class, before `record_story`:

```python
    def record_run(self, run: Run) -> None:
        """Insert or update the row of `run`."""
        ...

    def hold(self, run_id: str, claims: Sequence[str]) -> AbstractContextManager[str]:
        """Open the records of the run `run_id` for writing and take its lease with `claims`, yielding the lease's token.

        Every write made through these records inside the block is that run's and is fenced by the token; the heartbeat
        moves while the block runs. On every exit, an exception or a `BaseException` included, the claims and then the
        lease are released, then the records are closed. Refusals are raised on entry, before anything is written or
        held: `LeaseHeldError` when another live process holds the run's lease, `ClaimHeldError` for the first claim, in
        the order given, that another run's live lease holds.
        """
        ...

    def controlled[T](self, work: Callable[[], T], *, token: str, stop: StopSignal) -> T:
        """Run `work` and answer its result, applying every control request (`unlit pause`, `unlit cancel`) addressed
        to the lease `token` as `stop.request(command)` while it runs. When `work` returns, the lease stops accepting
        requests and the ones still unhandled are applied once more. An exception of `work` propagates unchanged."""
        ...
```

Replace `tests/fakes/fake_run_records.py` with:

```python
from collections.abc import Callable, Iterable, Iterator, Mapping, Sequence
from contextlib import AbstractContextManager, contextmanager

from unlit.kernel.stop import Command, StopSignal
from unlit.modules.runs.domain.claims import ClaimHolder, LeaseHolder
from unlit.modules.runs.domain.errors import ClaimHeldError, LeaseHeldError
from unlit.modules.runs.domain.models import Attempt, Run, StoryRun, SubtaskRun
from unlit.modules.runs.domain.resume import RunCheckpoint


class FakeRunRecords:
    """`RunRecords` in memory: each write appends `("record_run", run)`, `("record_story", story)` or
    `("record_subtask", story_id, subtask)` to `journal`, the list given, kept as that very object, else a new list.

    `record_attempt` appends `("record_attempt", story_id, subtask_id, phase_name, attempt)`. Reads append nothing:
    `load_run` answers from `runs`, keyed by run id, `None` for any other id; `latest_checkpoint` answers the
    highest-`seq` checkpoint of the card among `checkpoints`, `latest_turn_checkpoint` the highest-`seq` one whose
    `reason` is `turn`, each `None` when there is none; `latest_open_checkpoint` answers `open_checkpoints[(card_id,
    workflow)]`, raising it when it is an exception, `None` when there is no entry; `live_claim` answers the first key
    of `keys`, in order, held by a holder of `claims` whose `run_id` is not `excluding`, else `None`. Every holder of
    `claims` counts as live.

    Entering `hold(run_id, claims)` appends `("hold", run_id, tuple(claims))`; then, when `refusal` is a `LeaseHolder`
    it raises `LeaseHeldError(refusal)`, when a `ClaimHolder` `ClaimHeldError(refusal)`, appending nothing more;
    otherwise it yields `token` and on every exit, an exception included, appends `("release", token)` and lets the
    exception through. `controlled(work, token=..., stop=...)` appends `("controlled", token)`, calls
    `stop.request(command)` for each of `controls` in order, runs `work`, then appends `("closed", token)` and answers
    its result; an exception of `work` propagates with `("closed", token)` not appended.
    """

    def __init__(
        self,
        journal: list[tuple] | None = None,
        *,
        runs: Mapping[str, Run] | None = None,
        checkpoints: Sequence[RunCheckpoint] = (),
        claims: Sequence[ClaimHolder] = (),
        open_checkpoints: Mapping[tuple[str, str], RunCheckpoint | Exception] | None = None,
        token: str = "lease-token",
        refusal: LeaseHolder | ClaimHolder | None = None,
        controls: Sequence[Command] = (),
    ) -> None:
        self.journal: list[tuple] = journal if journal is not None else []
        self.runs: dict[str, Run] = dict(runs or {})
        self.checkpoints: tuple[RunCheckpoint, ...] = tuple(checkpoints)
        self.claims: tuple[ClaimHolder, ...] = tuple(claims)
        self.open_checkpoints: dict[tuple[str, str], RunCheckpoint | Exception] = dict(open_checkpoints or {})
        self.token = token
        self.refusal = refusal
        self.controls: tuple[Command, ...] = tuple(controls)

    def record_run(self, run: Run) -> None:
        self.journal.append(("record_run", run))

    def record_story(self, story: StoryRun) -> None:
        self.journal.append(("record_story", story))

    def record_subtask(self, story_id: str, subtask: SubtaskRun) -> None:
        self.journal.append(("record_subtask", story_id, subtask))

    def record_attempt(self, story_id: str, subtask_id: str, phase_name: str, attempt: Attempt) -> None:
        self.journal.append(("record_attempt", story_id, subtask_id, phase_name, attempt))

    def hold(self, run_id: str, claims: Sequence[str]) -> AbstractContextManager[str]:
        return self.held(run_id, tuple(claims))

    @contextmanager
    def held(self, run_id: str, claims: tuple[str, ...]) -> Iterator[str]:
        self.journal.append(("hold", run_id, claims))
        if isinstance(self.refusal, LeaseHolder):
            raise LeaseHeldError(self.refusal)
        if isinstance(self.refusal, ClaimHolder):
            raise ClaimHeldError(self.refusal)
        try:
            yield self.token
        finally:
            self.journal.append(("release", self.token))

    def controlled[T](self, work: Callable[[], T], *, token: str, stop: StopSignal) -> T:
        self.journal.append(("controlled", token))
        for command in self.controls:
            stop.request(command)
        answer = work()
        self.journal.append(("closed", token))
        return answer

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

- [ ] **Step 4: Run the port tests to see them pass**

Run: `timeout 300 uv run pytest -q tests/modules/runs/application/ports/test_run_records.py`
Expected: all pass. (`xarch check --strict` will list `record_run`, `hold`, `controlled` as unnamed until Step 7
lands their first user; do not run the gates between Step 4 and Step 7.)

- [ ] **Step 5: Write the failing service tests**

Create `tests/modules/runs/application/services/test_card_run_service.py`:

```python
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import pytest

from tests.fakes.fake_clock import FakeClock
from tests.fakes.fake_outbox_records import FakeOutboxRecords
from tests.fakes.fake_run_records import FakeRunRecords
from tests.fakes.fake_runs_board import FakeRunsBoard
from tests.fakes.fake_subtask_driver import FakeSubtaskDriver, ScriptedDrive
from tests.modules.runs.application.services.board_seeds import (
    MILESTONE,
    PREFIX,
    branch_of,
    seed_milestone,
    seed_story,
)
from tests.modules.runs.builders import a_plan_id
from unlit.kernel.stop import Command, StopSignal
from unlit.modules.runs.application.logic.comments import (
    agent_reason,
    compose_canceled,
    compose_done,
    compose_escalated,
)
from unlit.modules.runs.application.logic.run_id import mint_run_id
from unlit.modules.runs.application.logic.worktree_path import worktree_for
from unlit.modules.runs.application.services.card_preflight_service import CardPreflightService
from unlit.modules.runs.application.services.card_run_service import CardRunService
from unlit.modules.runs.application.services.comment_outbox_service import CommentOutboxService
from unlit.modules.runs.domain.claims import ClaimHolder, LeaseHolder
from unlit.modules.runs.domain.comment import Comment
from unlit.modules.runs.domain.errors import (
    BoardLockError,
    ClaimedError,
    ClaimHeldError,
    LeaseHeldError,
    ParentlessCardError,
    RunIsLiveError,
)
from unlit.modules.runs.domain.models import Run, RunConfig, StoryRun, SubtaskRun
from unlit.modules.runs.domain.steps import SubtaskDrive

ROOT = Path("/w/repo")
NOW = datetime(2026, 9, 30, 8, 0, 30, tzinfo=UTC)
STORY = a_plan_id(1)
SUBTASK = a_plan_id(11)
RUN_ID = mint_run_id(SUBTASK, NOW)
OTHER_RUN = "20260930T075900Z-0000beef"
TOKEN = "lease-token"
CLAIM = f"card:{SUBTASK}"
FALLBACK_WARNING = "isolation unavailable: bwrap not found; running direct"
BEAT = NOW - timedelta(seconds=12.9)

DONE_RESULTS = {"spec": {"path": "docs/specs/card.md"}}
DONE = SubtaskDrive("done", results=DONE_RESULTS, warnings=("w1",), skipped=("plan",))
ESCALATED = SubtaskDrive(
    "escalated", failed_phase="review", detail="two blockers left", results={"review": {"unresolved_blockers": ["b1"]}},
)
STOPPED = SubtaskDrive("stopped", before_phase="review")
LOCK_BUSY = BoardLockError("the board lock is busy", kind="LockTimeoutError")
REFUSED = (
    f"board comment {RUN_ID}/{SUBTASK}/done on card {SUBTASK} not posted (attempt 1 of 3), will retry:"
    " the board lock is busy"
)
LIVE_LEASE = LeaseHolder(run_id=RUN_ID, pid=4242, host="box", heartbeat_at=BEAT)
CLAIM_AFTER = ClaimHolder(key=CLAIM, run_id=OTHER_RUN, pid=4242, host="box", heartbeat_at=BEAT)


def stopped_when_requested(stop: StopSignal) -> SubtaskDrive:
    return STOPPED if stop.requested else SubtaskDrive("done")


@dataclass
class Rig:
    board: FakeRunsBoard
    records: FakeRunRecords
    driver: FakeSubtaskDriver
    outbox: FakeOutboxRecords
    clock: FakeClock
    built: list[Run] = field(default_factory=list)

    def drivers(self, run: Run) -> FakeSubtaskDriver:
        self.built.append(run)
        self.records.journal.append(("drivers", run.id))
        return self.driver

    def service(self) -> CardRunService:
        return CardRunService(
            CardPreflightService(self.records, self.board, self.clock),
            self.records,
            self.drivers,
            CommentOutboxService(self.outbox, self.board, self.clock),
            self.clock,
        )

    def run(self, card_id: str = SUBTASK, **overrides: object) -> dict[str, Any]:
        given: dict[str, object] = {"root": ROOT, "branch_prefix": PREFIX, "base_branch": "main"}
        given.update(overrides)
        return self.service().run(card_id, **given)

    def branch(self) -> str:
        return branch_of(self.board.board, SUBTASK)

    def names(self) -> list[str]:
        return [entry[0] for entry in self.records.journal]

    def drive_entry(self) -> tuple:
        return next(entry for entry in self.records.journal if entry[0] == "drive")

    def outcome(self) -> tuple[str, ...]:
        after = self.records.journal[self.records.journal.index(("closed", TOKEN)) + 1:]
        return tuple(entry[-1].status for entry in after if entry[0].startswith("record_"))

    def posts(self) -> list[tuple]:
        return [write for write in self.board.board.writes if write[0] == "comment_add"]


def a_rig(
    drive: ScriptedDrive = DONE,
    *,
    controls: tuple[Command, ...] = (),
    refusal: LeaseHolder | ClaimHolder | None = None,
) -> Rig:
    journal: list[tuple] = []
    board = FakeRunsBoard()
    seed_story(board.board, seed_milestone(board.board), 1)
    return Rig(
        board,
        FakeRunRecords(journal, controls=controls, refusal=refusal),
        FakeSubtaskDriver({SUBTASK: drive}, journal),
        FakeOutboxRecords(witness=lambda: len(journal)),
        FakeClock(NOW),
    )


def started_run(config: RunConfig | None = None) -> Run:
    return Run(
        id=RUN_ID, workflow="task", repo_dir=ROOT, base_branch="main", branch_prefix=PREFIX, status="started",
        started_at=NOW, config=config or RunConfig(),
    )


def started_story(branch: str) -> StoryRun:
    return StoryRun(card_id=STORY, title="Story 1", level=0, status="started", tip_branch=branch)


def started_subtask(branch: str) -> SubtaskRun:
    return SubtaskRun(
        card_id=SUBTASK, branch=branch, base_branch="main", status="started", worktree_path=worktree_for(ROOT, branch),
    )


def a_payload(branch: str, status: str, answer: SubtaskDrive, warnings: list[str]) -> dict[str, Any]:
    return {
        "run_id": RUN_ID,
        "card_id": SUBTASK,
        "story_id": STORY,
        "branch": branch,
        "base_branch": "main",
        "worktree": str(worktree_for(ROOT, branch)),
        "status": status,
        "failed_phase": answer.failed_phase,
        "detail": answer.detail,
        "skipped": list(answer.skipped),
        "warnings": warnings,
    }


def done_comment(branch: str) -> Comment:
    return compose_done(run_id=RUN_ID, card_id=SUBTASK, results=DONE_RESULTS, branch=branch, resumed_at=None)


def escalation_comment(branch: str) -> Comment:
    return compose_escalated(
        run_id=RUN_ID, card_id=SUBTASK, token=TOKEN, failed_phase="review", detail="two blockers left",
        reason=agent_reason(ESCALATED.results, "review"),
    )


def cancel_comment(branch: str) -> Comment:
    return compose_canceled(
        run_id=RUN_ID, card_id=SUBTASK, before_phase="review", branch=branch, relaunch=f"unlit run --card {SUBTASK}",
    )


def post(comment: Comment) -> tuple:
    return ("comment_add", comment.card_id, comment.body, "unlit")


@pytest.mark.parametrize("drive, controls, lock_error, answer, status, rows, comments, warnings", [
    pytest.param(DONE, (), None, DONE, "done", ("done", "done", "done"), (done_comment,), ["w1"], id="done"),
    pytest.param(ESCALATED, (), None, ESCALATED, "escalated", ("escalated", "escalated", "escalated"),
                 (escalation_comment,), [], id="escalated"),
    pytest.param(stopped_when_requested, ("cancel",), None, STOPPED, "canceled", ("canceled", "stopped", "stopped"),
                 (cancel_comment,), [], id="canceled"),
    pytest.param(stopped_when_requested, ("pause",), None, STOPPED, "stopped", ("stopped", "stopped", "stopped"),
                 (), [], id="paused"),
    pytest.param(ESCALATED, ("cancel",), None, ESCALATED, "canceled", ("canceled", "escalated", "escalated"),
                 (escalation_comment,), [], id="cancel-meets-escalation"),
    pytest.param(DONE, ("cancel",), None, DONE, "canceled", ("canceled", "done", "done"), (done_comment,), ["w1"],
                 id="late-cancel-after-done"),
    pytest.param(DONE, (), LOCK_BUSY, DONE, "done", ("done", "done", "done"), (), ["w1", REFUSED],
                 id="board-refuses-comment"),
])
def test_a_card_run_ends(drive, controls, lock_error, answer, status, rows, comments, warnings):
    rig = a_rig(drive, controls=controls)
    rig.board.lock_error = lock_error

    payload = rig.run()

    branch = rig.branch()
    assert (list(payload.items()), rig.outcome(), rig.posts()) == (
        list(a_payload(branch, status, answer, warnings).items()),
        rows,
        [post(compose(branch)) for compose in comments],
    )


def test_a_done_run_is_held_recorded_driven_and_released_in_order():
    rig = a_rig()

    rig.run()

    branch = rig.branch()
    journal = rig.records.journal
    stop = journal[6][7]
    assert (journal, type(stop)) == (
        [
            ("hold", RUN_ID, (CLAIM,)),
            ("record_run", started_run()),
            ("record_story", started_story(branch)),
            ("record_subtask", STORY, started_subtask(branch)),
            ("drivers", RUN_ID),
            ("controlled", TOKEN),
            ("drive", SUBTASK, STORY, started_subtask(branch), ROOT, (), False, stop, None),
            ("closed", TOKEN),
            ("record_run", started_run().model_copy(update={"status": "done"})),
            ("record_story", started_story(branch).model_copy(update={"status": "done"})),
            ("record_subtask", STORY, started_subtask(branch).model_copy(update={"status": "done"})),
            ("release", TOKEN),
        ],
        StopSignal,
    )
    assert [(name, witnessed) for name, _key, witnessed in rig.outbox.calls] == [
        ("enqueue_comment", 11), ("pending_comments", 11), ("mark_comment_posted", 11),
    ]


def test_the_drive_gets_the_card_the_started_row_and_the_stop_the_controls_reached():
    rig = a_rig(controls=("pause",))

    rig.run(commands=("pytest",), allow_no_verification=True)

    entry = rig.drive_entry()
    assert (entry[:7], entry[8], type(entry[7]), entry[7].requested) == (
        ("drive", SUBTASK, STORY, started_subtask(rig.branch()), ROOT, ("pytest",), True), None, StopSignal, "pause",
    )


@pytest.mark.parametrize("overrides, config", [
    pytest.param({"launcher": "bwrap", "isolation_warning": FALLBACK_WARNING},
                 RunConfig(launcher="bwrap", isolation_warning=FALLBACK_WARNING), id="launcher-and-warning"),
    pytest.param({}, RunConfig(), id="no-timeout"),
    pytest.param({"harness_timeout": 600.0, "harness_timeouts": {"review": 900.0}},
                 RunConfig(harness_timeout=600.0, harness_timeouts={"review": 900.0}), id="default-and-per-phase"),
    pytest.param({"harness_timeouts": {"implement": 1200.0}}, RunConfig(harness_timeouts={"implement": 1200.0}),
                 id="per-phase-alone"),
])
def test_the_driver_is_built_once_from_the_recorded_started_run(overrides, config):
    rig = a_rig()

    rig.run(**overrides)

    assert (rig.built, rig.names()[:6]) == (
        [started_run(config)], ["hold", "record_run", "record_story", "record_subtask", "drivers", "controlled"],
    )


@pytest.mark.parametrize("refusal, error, cause, message", [
    pytest.param(LIVE_LEASE, RunIsLiveError, LeaseHeldError,
                 f"run {RUN_ID} is still running in pid 4242 on box (heartbeat 12s ago); wait for it to exit, or"
                 f" `unlit status {RUN_ID}`",
                 id="lease-held"),
    pytest.param(CLAIM_AFTER, ClaimedError, ClaimHeldError,
                 f"card {SUBTASK} is being driven by run {OTHER_RUN} (pid 4242 on box, heartbeat 12s ago); wait for"
                 f" it, or `unlit pause {OTHER_RUN}`",
                 id="claim-taken-after-preflight"),
])
def test_a_refused_hold_is_translated_with_nothing_written(refusal, error, cause, message):
    rig = a_rig(refusal=refusal)

    with pytest.raises(error) as raised:
        rig.run()

    assert (
        str(raised.value), type(raised.value.__cause__), raised.value.__cause__.holder,
        rig.records.journal, rig.built, rig.outbox.calls, rig.posts(),
    ) == (message, cause, refusal, [("hold", RUN_ID, (CLAIM,))], [], [], [])


@pytest.mark.parametrize("raised", [
    pytest.param(RuntimeError("the walk crashed"), id="runtime-error"),
    pytest.param(KeyboardInterrupt(), id="keyboard-interrupt"),
])
def test_a_drive_that_raises_releases_the_hold_and_writes_no_outcome(raised):
    rig = a_rig(raised)

    with pytest.raises(type(raised)) as caught:
        rig.run()

    assert (caught.value, rig.names(), rig.outbox.calls, rig.posts()) == (
        raised,
        ["hold", "record_run", "record_story", "record_subtask", "drivers", "controlled", "drive", "release"],
        [],
        [],
    )


@pytest.mark.parametrize("raised", [
    pytest.param(LeaseHeldError(LIVE_LEASE), id="a-held-lease-from-the-drive"),
    pytest.param(ClaimHeldError(CLAIM_AFTER), id="a-held-claim-from-the-drive"),
])
def test_an_error_inside_the_hold_is_never_translated(raised):
    rig = a_rig(raised)

    with pytest.raises(type(raised)) as caught:
        rig.run()

    assert (caught.value, type(caught.value), caught.value.__cause__, rig.names()[-1]) == (
        raised, type(raised), None, "release",
    )


def test_commands_given_as_a_list_reach_the_driver_as_a_tuple_and_the_run_row_as_a_list():
    rig = a_rig()

    rig.run(commands=["pytest", "ruff check"])

    assert (rig.drive_entry()[5], rig.built[0].config.verify) == (("pytest", "ruff check"), ["pytest", "ruff check"])


def test_the_warnings_are_a_new_list_the_drive_s_first():
    drive = SubtaskDrive("done", warnings=("w1", "w2"))
    rig = a_rig(drive)
    rig.board.lock_error = LOCK_BUSY

    payload = rig.run()

    assert (payload["warnings"], type(payload["warnings"]), drive.warnings) == (["w1", "w2", REFUSED], list, ("w1", "w2"))


def test_a_preflight_refusal_holds_nothing():
    rig = a_rig()

    with pytest.raises(ParentlessCardError):
        rig.run(MILESTONE)

    assert (rig.records.journal, rig.built, rig.outbox.calls) == ([], [], [])
```

- [ ] **Step 6: Run them to see them fail**

Run: `timeout 300 uv run pytest -q tests/modules/runs/application/services/test_card_run_service.py`
Expected: `ModuleNotFoundError: No module named 'unlit.modules.runs.application.services.card_run_service'`.

- [ ] **Step 7: Implement the service**

Create `unlit/modules/runs/application/services/card_run_service.py`:

```python
from collections.abc import Callable, Mapping, Sequence
from contextlib import ExitStack
from pathlib import Path
from typing import Any

from unlit.kernel.stop import StopSignal
from unlit.kernel.time import Clock
from unlit.modules.runs.application.logic.card_outcome_comment import card_outcome_comment
from unlit.modules.runs.application.logic.card_run_status import card_run_status
from unlit.modules.runs.application.ports.run_records import RunRecords
from unlit.modules.runs.application.ports.subtask_driver import SubtaskDriver
from unlit.modules.runs.application.services.card_preflight_service import CardPreflightService
from unlit.modules.runs.application.services.comment_outbox_service import CommentOutboxService
from unlit.modules.runs.domain.errors import ClaimedError, ClaimHeldError, LeaseHeldError, RunIsLiveError
from unlit.modules.runs.domain.models import Launcher, Run
from unlit.modules.runs.domain.preflight import CardPreflight

DriverFactory = Callable[[Run], SubtaskDriver]
"""Builds the driver bound to the run `run`: its records and its walk, its agents run with `run.config`'s launcher,
harness timeouts and limit wait."""


class CardRunService:
    """One run of one card: its preflight, its recorded and leased stage, the drive of the card under live control, the
    outcome rows, at most one comment on the card, and the payload."""

    def __init__(
        self,
        preflight: CardPreflightService,
        records: RunRecords,
        drivers: DriverFactory,
        comments: CommentOutboxService,
        clock: Clock,
    ) -> None:
        self._preflight = preflight
        self._records = records
        self._drivers = drivers
        self._comments = comments
        self._clock = clock

    def run(
        self,
        card_id: str,
        *,
        root: Path,
        branch_prefix: str,
        base_branch: str = "master",
        commands: Sequence[str] = (),
        allow_no_verification: bool = False,
        launcher: Launcher | None = None,
        isolation_warning: str | None = None,
        harness_timeout: float | None = None,
        harness_timeouts: Mapping[str, float] | None = None,
    ) -> dict[str, Any]:
        """Run the card `card_id` of the repository at `root` once, and answer its payload.

        The preflight's refusals propagate unchanged, nothing held or written. The run's lease is then held with its
        claims: a lease another live process holds is `RunIsLiveError`, a claim another run took since the preflight is
        `ClaimedError`, each raised from the records' refusal with nothing written. Under the hold the run, story and
        subtask rows are written `started`, the driver is built from the `started` run row, and the card is driven once
        under live control, a pause or cancel reaching the drive through its one stop. The run row then ends
        `canceled` on a cancel, else with the walk's status; the story and subtask rows end with the walk's status. The
        card's outcome comment, when there is one, is queued and posted while the hold is held; a board refusal is one
        more warning and changes nothing else. Any exception raised under the hold propagates unchanged after the hold
        is released, and one from the drive leaves the `started` rows, no outcome row and no comment.

        The payload's keys, in order: `run_id`, `card_id`, `story_id`, `branch`, `base_branch`, `worktree` (text),
        `status` (the run row's), `failed_phase`, `detail`, `skipped` (a list), `warnings` (a new list: the drive's,
        then the posting's).
        """
        pre = self._preflight.preflight(
            card_id,
            root=root,
            branch_prefix=branch_prefix,
            base_branch=base_branch,
            commands=commands,
            allow_no_verification=allow_no_verification,
            launcher=launcher,
            isolation_warning=isolation_warning,
            harness_timeout=harness_timeout,
            harness_timeouts=harness_timeouts,
        )
        with ExitStack() as stack:
            try:
                token = stack.enter_context(self._records.hold(pre.run_id, pre.claims))
            except LeaseHeldError as error:
                raise RunIsLiveError(error.holder, self._clock.now()) from error
            except ClaimHeldError as error:
                raise ClaimedError(error.holder, self._clock.now()) from error
            return self._engine(pre, token, tuple(commands), allow_no_verification)

    def _engine(
        self, pre: CardPreflight, token: str, commands: tuple[str, ...], allow_no_verification: bool
    ) -> dict[str, Any]:
        self._records.record_run(pre.run_record)
        self._records.record_story(pre.story)
        self._records.record_subtask(pre.story.card_id, pre.subtask)
        driver = self._drivers(pre.run_record)
        stop = StopSignal()
        drive = self._records.controlled(
            lambda: driver.drive(
                card=pre.card,
                parent=pre.parent,
                subtask=pre.subtask,
                repo_dir=pre.root,
                commands=commands,
                allow_no_verification=allow_no_verification,
                stop=stop,
                resume_from=None,
            ),
            token=token,
            stop=stop,
        )
        status = card_run_status(drive.status, stop)
        self._records.record_run(pre.run_record.model_copy(update={"status": status}))
        self._records.record_story(pre.story.model_copy(update={"status": drive.status}))
        self._records.record_subtask(pre.story.card_id, pre.subtask.model_copy(update={"status": drive.status}))
        warnings = list(drive.warnings)
        comment = card_outcome_comment(
            run_id=pre.run_id, card=pre.card, drive=drive, stop=stop, branch=pre.branch, token=token,
        )
        if comment is not None:
            self._comments.enqueue(comment, run_id=pre.run_id, now=self._clock.now())
            warnings.extend(self._comments.flush(pre.root, card_ids=[pre.card.id]))
        return {
            "run_id": pre.run_id,
            "card_id": pre.card.id,
            "story_id": pre.parent.id,
            "branch": pre.branch,
            "base_branch": pre.base_branch,
            "worktree": str(pre.worktree),
            "status": status,
            "failed_phase": drive.failed_phase,
            "detail": drive.detail,
            "skipped": list(drive.skipped),
            "warnings": warnings,
        }
```

- [ ] **Step 8: Run the task's tests and the gates**

Run: `timeout 300 uv run pytest -q tests/modules/runs/ tests/fakes` — Expected: all pass.
Run: `timeout 600 uv run pytest -q && uv run ruff check && uv run xarch check --strict` — Expected: all green. If
`xarch` reports anything, follow its `fix:` line (for example a `no-duplicates` pair is fixed by sharing a helper);
never loosen a guard; if the only fix would import another module's contract into `runs`, stop and report.

- [ ] **Step 9: Commit**

```bash
git add unlit/modules/runs/application/ports/run_records.py tests/fakes/fake_run_records.py \
  tests/modules/runs/application/ports/test_run_records.py \
  unlit/modules/runs/application/services/card_run_service.py \
  tests/modules/runs/application/services/test_card_run_service.py
git commit -m "feat(runs): CardRunService runs one card under a held lease, live control and one outcome comment"
```

---

### Task 4: The map

**Files:**
- Modify: `docs/project/engine-test-map/test_cli.md` (Source l. 3; Findings 33-34, l. 99-104; `## Where each name went`
  l. 159-162; abbreviations l. 182-184; `## Tests` rows l. 253-267, 498, 578, 593-595, 609-614, 669-675, 777-778, 807,
  820-828; `## Added` l. 843-857)
- Modify: `docs/project/engine-test-map/test_runs.md` (Finding 5, l. 33-35)
- Modify: `docs/project/engine-test-map/test_orchestrate.md` (abbreviations l. 43-49; Finding 35, l. 170-171; rows
  l. 297 and 299)
- Modify: `docs/project/engine-test-map/README.md` (l. 1274 and l. 1278-1279)
- Test: `tests/architecture/test_map_rows_name_real_tests.py`, `tests/architecture/test_findings_name_their_closing.py`

**Interfaces:**
- Consumes: the test names of Tasks 1-3, exactly as written there.
- Produces: nothing code reads.

Line numbers are those at this card's base; find each row by its `am` name and `:line` suffix, not by number.

- [ ] **Step 1: Make the meta-tests fail first**

Edit `test_cli.md`'s row `test_run_card_drives_the_task_workflow_to_done:1378` to its new text (below) **before**
adding the abbreviations, and run:

Run: `timeout 300 uv run pytest -q tests/architecture/test_map_rows_name_real_tests.py`
Expected: FAIL, `alias KR is not defined`. This proves the meta-test reads the row.

- [ ] **Step 2: `test_cli.md`, Source line and abbreviations**

Line 3 becomes:

```
Source: `am` at `74cc2a0`, `tests/test_cli.py`. Cards `67137ec6`, `301fb10c`, `957604eb`, `d47a4cd8`, `81e48b56`, `7cccc24d`, `ad21bc77`, `0a562e16`.
```

After the paragraph that ends ``... `DP` is `tests/modules/runs/domain/test_preflight.py`.`` (l. 182-184), add a new
paragraph (an empty line before it):

```
For the card run: `KR` is `tests/modules/runs/application/services/test_card_run_service.py`; `KD` is
`tests/modules/runs/application/services/test_subtask_drive_service.py`; `KS` is
`tests/modules/runs/application/logic/test_card_run_status.py`; `KC` is
`tests/modules/runs/application/logic/test_card_outcome_comment.py`; `DC` is `tests/modules/runs/domain/test_claims.py`;
`DS` is `tests/modules/runs/domain/test_steps.py`; `PR` is `tests/modules/runs/application/ports/test_run_records.py`;
`PW` is `tests/modules/runs/application/ports/test_subtask_walker.py`.
```

- [ ] **Step 3: `test_cli.md`, Findings 33 and 34**

Replace entries 33 and 34 with:

```
33. `run_lease` is not a function: `RunRecords.hold` refuses on entry with `LeaseHeldError` or `ClaimHeldError`, and
    `CardRunService` turns them into `RunIsLiveError`, its text naming `unlit status`, and `ClaimedError`
    (`KR::test_a_refused_hold_is_translated_with_nothing_written`,
    `DE::test_a_run_still_live_names_its_holder_its_heartbeat_age_and_unlit_status`). That the adapter releases the
    claims, then the lease, then closes the records, and judges liveness over real rows, is the `RunRecords`
    adapter's. Closed by card `67fd98f3`.
34. `card_outcome_comment` is built in `unlit/modules/runs/application/logic/card_outcome_comment.py`, chosen by the
    walk's status first, its relaunch text `unlit run --card <id>`
    (`KC::test_the_outcome_comment_is_chosen_by_the_walk_s_status_first`, `KR::test_a_card_run_ends`). Closed by card
    `0a562e16`.
```

- [ ] **Step 4: `test_cli.md`, `## Where each name went`**

Replace the two rows

```
| `run_lease`, `_run_is_live_error`, `RunIsLiveError` | not built (Finding 33) |
| `card_outcome_comment` | not built (Finding 34) |
```

with

```
| `run_lease`, `_run_is_live_error`, `RunIsLiveError` | `RunRecords.hold` (the lease and claims, refused with `LeaseHeldError` / `ClaimHeldError`), translated by `CardRunService.run` into `RunIsLiveError` / `ClaimedError` in `unlit/modules/runs/domain/errors.py` (Finding 33) |
| `card_outcome_comment` | `unlit/modules/runs/application/logic/card_outcome_comment.py` (Finding 34) |
| `card_run_status` | `unlit/modules/runs/application/logic/card_run_status.py` |
| `run_card`, `recorded_card_run`, `run_card_engine`, `RecordedRun` | `CardRunService.run` in `unlit/modules/runs/application/services/card_run_service.py` (the recorded stage is the hold, its token what `RecordedRun` carried) |
| `drive_subtask`, `drive_subtask_async` | `SubtaskDriveService.drive` over `SubtaskWalker.walk_task`, synchronous (`test_orchestrate.md` Finding 33) |
| `RunnerFactory`, `runner_factory_for`, `default_runner_factory` | `DriverFactory` in `card_run_service.py`, given the recorded run row (`test_runs.md` Finding 5) |
```

- [ ] **Step 5: `test_cli.md`, the `## Tests` rows**

Replace each row named below (by its first cell) with the line given. Keep every other row unchanged, including rows
285, 288, 758, 759, 766 and the pause/resume rows `11116`, `11146`, `18217`, `18239`.

```
| `test_run_card_drives_the_task_workflow_to_done:1378` | reshaped | `KR::test_a_card_run_ends` | row `done`: the run, story and subtask rows end `done` and the payload says so; the walk itself is the walker adapter's (card `67fd98f3`) |
| `test_run_card_really_moves_the_card_on_the_board:1395` | left | | the card's board status is written by the walk's steps in `workflow`; end to end it is the replay's, `one_card_run` |
| `test_run_card_derives_its_branch_and_worktree_from_dag:1415` | reshaped | `KR::test_a_card_run_ends`, `CF::test_a_card_run_returns_the_run_it_would_record_and_writes_nothing` | row `done`: the payload's branch and worktree are the ones the preflight derived |
| `test_a_relative_repo_dir_still_produces_an_absolute_worktree:1435` | left | | the `run` command resolves `--repo-dir` (story S8); the service takes an absolute root, `CF::test_a_relative_root_is_refused_before_the_board_is_asked` |
| `test_run_card_hands_the_engine_the_gate_parameters_task_yaml_binds:1451` | reshaped | `KD::test_the_drive_walks_task_with_the_gate_parameters` | rows `with-suite`, `opted-out` |
| `test_drive_subtask_drives_two_subtasks_under_one_store_and_run:1472` | reshaped | `KD::test_two_subtasks_each_walk_their_own_row_and_card` | one service over one walker bound to one run |
| `test_drive_subtask_async_hands_a_triggered_stop_to_the_engine:1552` | reshaped | `KD::test_the_stop_handed_to_the_walk_is_the_one_given` | row `triggered` |
| `test_drive_subtask_walks_task_with_the_same_arguments:1678` | reshaped | `KD::test_the_drive_walks_task_with_the_gate_parameters` | the keyword arguments of the `task` walk, the whole journal entry |
| `test_the_drivers_take_a_stop_signal_and_no_other_stop:1738` | reshaped | `KD::test_the_stop_handed_to_the_walk_is_the_one_given` | the walk's only stop is the `StopSignal` given, the same object |
| `test_drive_subtask_async_runs_inside_a_running_loop:1756` | left | | there is no async drive and no `asyncio.run` form: the drive is synchronous and lanes run it on worker threads (`test_orchestrate.md` Finding 33); none, by design |
| `test_drive_subtask_async_hands_stop_to_the_engine:1807` | reshaped | `KD::test_the_stop_handed_to_the_walk_is_the_one_given` | row `untriggered` |
| `test_drive_subtask_async_hands_stop_and_resume_from_together:1857` | reshaped | `KD::test_a_checkpoint_reaches_the_walk_beside_the_stop` | row `checkpoint` |
| `test_two_async_drives_on_one_loop_each_hand_their_own_stop:1881` | reshaped | `KD::test_two_drives_each_hand_their_own_stop` | two synchronous drives, no event loop |
| `test_drive_subtask_async_lets_an_engine_error_out:1909` | reshaped | `KD::test_a_walk_failure_propagates_as_the_same_object` | row `runtime-error` |
| `test_drive_subtask_inside_a_running_loop_still_raises:1931` | left | | there is no async drive and no `asyncio.run` form: the drive is synchronous and lanes run it on worker threads (`test_orchestrate.md` Finding 33); none, by design |
| `test_drive_subtask_hands_resume_from_to_the_pygents_walk:8630` | reshaped | `KD::test_a_checkpoint_reaches_the_walk_beside_the_stop` | row `checkpoint`: the checkpoint reaches the walk as `resume_from` |
| `test_card_run_status_follows_c6_precedence:10990` | reshaped | `KS::test_a_cancel_closes_the_run_and_nothing_else_changes_the_walk_s_status` | the walk's status is `SubtaskDrive.status`; plus row `triggered-with-no-request` |
| `test_run_lease_turns_a_held_claim_into_claimed_error_and_takes_nothing:11529` | reshaped | `KR::test_a_refused_hold_is_translated_with_nothing_written` | row `claim-taken-after-preflight`; that the adapter takes nothing on a refusal is card `67fd98f3`'s (Finding 33) |
| `test_run_lease_turns_a_held_lease_into_c10s_run_is_live_error:11558` | reshaped | `KR::test_a_refused_hold_is_translated_with_nothing_written`, `DE::test_a_run_still_live_names_its_holder_its_heartbeat_age_and_unlit_status` | row `lease-held`; the text names `unlit status` |
| `test_run_lease_releases_its_claims_and_lease_when_the_body_raises:11578` | reshaped | `KR::test_a_drive_that_raises_releases_the_hold_and_writes_no_outcome`, `PR::test_hold_releases_on_an_exception_and_lets_it_through` | claims, then lease, is the adapter's order (Finding 33) |
| `test_a_done_card_run_leaves_one_done_comment_on_the_card_only:12137` | reshaped | `KR::test_a_card_run_ends`, `KC::test_the_outcome_comment_is_chosen_by_the_walk_s_status_first` | rows `done`: one comment, on the card only |
| `test_an_escalated_card_run_leaves_one_escalation_comment_with_the_phase:12156` | reshaped | `KR::test_a_card_run_ends`, `KC::test_the_outcome_comment_is_chosen_by_the_walk_s_status_first` | rows `escalated`: keyed by the hold's token |
| `test_a_cancelled_card_run_leaves_one_cancelled_comment_naming_run_card:12175` | reshaped | `KR::test_a_card_run_ends`, `KC::test_a_cancel_comment_relaunches_with_unlit_run_card` | row `canceled`: `unlit run --card <id>`; the `cancel` command itself is story S8's |
| `test_a_paused_card_run_leaves_no_comment:12199` | reshaped | `KR::test_a_card_run_ends`, `KC::test_the_outcome_comment_is_chosen_by_the_walk_s_status_first` | rows `paused`, `stopped-by-a-pause`; the `pause` command itself is story S8's |
| `test_a_card_cancel_that_meets_an_escalation_comments_the_escalation:12214` | reshaped | `KR::test_a_card_run_ends`, `KC::test_the_outcome_comment_is_chosen_by_the_walk_s_status_first` | rows `cancel-meets-escalation`, `escalated-under-a-cancel` |
| `test_a_card_comment_the_board_refuses_is_a_warning_and_changes_nothing_else:12233` | reshaped | `KR::test_a_card_run_ends` | row `board-refuses-comment`: one warning after the drive's; status, rows and the other keys unchanged |
| `test_run_card_and_its_detach_path_hand_the_suite_to_the_preflight:13966` | left | | the `run_card` half: `KR::test_a_card_run_ends` and `KR::test_commands_given_as_a_list_reach_the_driver_as_a_tuple_and_the_run_row_as_a_list` (the service hands every flag to the preflight); the detach half: card 03.5.7.1 |
| `test_run_card_and_detach_card_hand_the_launcher_and_its_warning_to_preflight_card:13993` | left | | the `run_card` half: `KR::test_the_driver_is_built_once_from_the_recorded_started_run` row `launcher-and-warning`; the detach half: card 03.5.7.1 |
| `test_inside_recorded_card_run_the_run_is_recorded_and_leased_but_not_driven:14051` | reshaped | `KR::test_a_done_run_is_held_recorded_driven_and_released_in_order` | the `started` rows are written under the hold before the driver is built |
| `test_leaving_recorded_card_run_on_an_error_releases_the_claim_and_lease_before_closing:14075` | reshaped | `KR::test_a_drive_that_raises_releases_the_hold_and_writes_no_outcome`, `PR::test_hold_releases_on_an_exception_and_lets_it_through` | claims, then lease, then the records closed is the adapter's (Finding 33) |
| `test_a_claim_taken_after_card_preflight_is_refused_on_entry_with_nothing_recorded:14094` | reshaped | `KR::test_a_refused_hold_is_translated_with_nothing_written` | row `claim-taken-after-preflight` |
| `test_run_card_hands_the_engine_the_lease_of_the_recorded_stage:14133` | reshaped | `KR::test_a_done_run_is_held_recorded_driven_and_released_in_order` | `controlled` runs the drive under the hold's token; the comment is posted before the release |
| `test_a_crashing_card_engine_still_releases_the_claim_and_lease_before_closing:14185` | reshaped | `KR::test_a_drive_that_raises_releases_the_hold_and_writes_no_outcome` | rows `runtime-error`, `keyboard-interrupt` |
| `test_the_production_runner_factory_launches_through_the_recorded_mode:17008` | left | | the recorded launcher reaching the harness is the walker adapter's (card `67fd98f3`); the run row reaching the driver is `KR::test_the_driver_is_built_once_from_the_recorded_started_run` |
| `test_the_production_runner_factory_refuses_a_run_with_no_row:17041` | left | | by construction: the driver is built from the run row the card run recorded, so no run without a row reaches it; none, by design |
| `test_card_entry_points_forward_harness_timeouts_to_preflight_card:17678` | left | | the `run_card` half: `KR::test_the_driver_is_built_once_from_the_recorded_started_run` rows `default-and-per-phase`, `per-phase-alone`; the detach half: card 03.5.7.1 |
| `test_runner_factory_for_returns_an_injected_factory_unchanged:18044` | left | | no injectable runner factory and no call-time lookup: `drivers` is always given; none, by design |
| `test_runner_factory_for_is_none_when_the_config_sets_no_timeout:18054` | reshaped | `KR::test_the_driver_is_built_once_from_the_recorded_started_run` | row `no-timeout` |
| `test_runner_factory_for_binds_the_recorded_timeouts:18058` | reshaped | `KR::test_the_driver_is_built_once_from_the_recorded_started_run` | row `default-and-per-phase` |
| `test_runner_factory_for_binds_a_per_phase_map_alone:18071` | reshaped | `KR::test_the_driver_is_built_once_from_the_recorded_started_run` | row `per-phase-alone` |
| `test_runner_factory_for_reads_default_runner_factory_at_call_time:18081` | left | | no injectable runner factory and no call-time lookup: `drivers` is always given; none, by design |
| `test_default_runner_factory_without_timeouts_keeps_the_default:18104` | left | | the default timeout when the run sets none is the walker adapter's (card `67fd98f3`) |
| `test_run_card_engine_hands_on_no_factory_when_no_timeout_is_recorded:18137` | reshaped | `KR::test_the_driver_is_built_once_from_the_recorded_started_run` | row `no-timeout`: the run row carries no timeout |
| `test_run_card_engine_binds_the_recorded_harness_timeouts:18146` | reshaped | `KR::test_the_driver_is_built_once_from_the_recorded_started_run` | row `default-and-per-phase` |
| `test_run_card_engine_hands_an_injected_factory_on_unchanged:18159` | left | | no injectable runner factory and no call-time lookup: `drivers` is always given; none, by design |
```

That is 45 rows: 32 `reshaped`, 13 `left`.

- [ ] **Step 6: `test_cli.md`, `## Added`**

Append these 21 rows to the `## Added` table, after its last row:

```
| `DC::test_a_lease_holder_is_frozen_and_equal_by_value` | `LeaseHolder` is frozen and equal by value |
| `DE::test_a_held_lease_or_claim_keeps_its_holder` | `LeaseHeldError` and `ClaimHeldError` keep their holder and name it |
| `DS::test_a_drive_s_skipped_phases_default_to_empty_and_take_part_in_equality` | `SubtaskDrive.skipped`: its default, its equality, and last so positional constructions keep their meaning |
| `PR::test_a_run_write_is_journalled` | the fake journals `record_run` |
| `PR::test_hold_yields_the_token_and_releases_it_on_leaving` | the fake's `hold` yields its token and journals `hold` then `release` |
| `PR::test_hold_releases_on_an_exception_and_lets_it_through` | rows `runtime-error`, `keyboard-interrupt` |
| `PR::test_a_refused_hold_raises_before_yielding_and_releases_nothing` | rows `lease-held`, `claim-held` |
| `PR::test_controlled_applies_its_controls_in_order_then_runs_the_work` | the fake's controls reach the stop before the work, in order |
| `PR::test_controlled_lets_an_exception_of_the_work_through` | no `closed` after a failing work |
| `PW::test_task_walks_answer_their_drives_in_order_and_are_journalled` | the fake's `walk_task` journals every argument |
| `PW::test_a_scripted_task_walk_exception_is_raised` | a refused walk and a checkpoint of another digest |
| `PW::test_a_task_walk_past_the_last_drive_is_a_bug_of_the_test` | a `LookupError` past the last scripted drive |
| `PW::test_task_walks_leave_the_integrate_ends_alone` | `drives` and `ends` are consumed apart |
| `KD::test_the_walk_s_drive_comes_back_unchanged` | every field of the walk's drive, `warnings` and `skipped` included |
| `KD::test_a_walk_failure_propagates_as_the_same_object` | rows `checkpoint-mismatch`, `walk-refused` |
| `KR::test_a_card_run_ends` | row `late-cancel-after-done`: the run `canceled`, the rows and the comment `done` |
| `KR::test_a_drive_that_raises_releases_the_hold_and_writes_no_outcome` | row `keyboard-interrupt` |
| `KR::test_an_error_inside_the_hold_is_never_translated` | only entering the hold is translated |
| `KR::test_commands_given_as_a_list_reach_the_driver_as_a_tuple_and_the_run_row_as_a_list` | a list of commands |
| `KR::test_the_warnings_are_a_new_list_the_drive_s_first` | the payload's `warnings` is a new list, the drive's first |
| `KR::test_a_preflight_refusal_holds_nothing` | a preflight refusal takes no hold |
```

- [ ] **Step 7: `test_runs.md` Finding 5**

Replace entry 5 (l. 33-35) with:

```
5. `RunnerFactory` is not brought over: the card run builds its driver from the recorded run row through
   `DriverFactory` (`test_card_run_service.py::test_the_driver_is_built_once_from_the_recorded_started_run` proves the
   launcher, the warning and the timeouts reach it); turning that row's config into `workflow`'s `AgentSettings` is the
   walker adapter's. Closed by card `67fd98f3`.
```

- [ ] **Step 8: `test_orchestrate.md`**

In the abbreviations paragraph, replace

```
`tests/modules/runs/adapters/test_grafo_graph_runner.py`, `SU` is
`tests/modules/runs/application/services/test_supervise_service.py`, `TS` is
`tests/modules/runs/application/logic/test_lane_slot.py`.
```

with

```
`tests/modules/runs/adapters/test_grafo_graph_runner.py`, `SU` is
`tests/modules/runs/application/services/test_supervise_service.py`, `TS` is
`tests/modules/runs/application/logic/test_lane_slot.py`, `KD` is
`tests/modules/runs/application/services/test_subtask_drive_service.py`.
```

Replace Finding 35 (l. 170-171) with:

```
35. The drive is `SubtaskDriveService` over `SubtaskWalker.walk_task` (`KD`); the walker's adapter over `workflow`'s
    `walk_subtask`, mapping `SubtaskSummary` onto `SubtaskDrive`, is blocked by the import cycle of `test_runs.md`
    Finding 4. Closed by card `67fd98f3`.
```

Replace the rows `:1693` and `:1735` with:

```
| `test_the_driver_protocol_mirrors_drive_subtask_async:1693` | reshaped | `SD::test_a_drive_is_journalled_and_answers_the_scripted_drive`, `KD::test_the_drive_walks_task_with_the_gate_parameters` | the port is `runs`' own; `SubtaskDriveService` is the drive that fits it (Finding 35) |
| `test_the_engine_selecting_modules_never_import_pygents:1735` | left | — | held by `xarch check --strict`: `pygents-only-in-workflow` (`architecture/unlit/unlit.yaml:393`), run by `tests/architecture/test_rules.py`; no `runs` file imports pygents |
```

- [ ] **Step 9: `README.md`**

Replace l. 1274 with:

```
| [test_cli.md](test_cli.md) | `tests/test_cli.py`, its milestone-5 rows | `7cccc24d`, `ad21bc77`, `0a562e16` | 58 | 45 | 13 | 21 |
```

and l. 1278-1279 with:

```
The `test_cli.md` row counts only the `test_cli` rows milestone-5 cards have mapped (three by `7cccc24d`, ten by
`ad21bc77`, forty-five by `0a562e16`, thirteen of them `left`, with 21 `## Added` rows); later cards add theirs.
```

The `test_runs.md` and `test_orchestrate.md` rows do not change. Count check: `0a562e16`'s rows are the 45 of Step 5
(32 `reshaped` → `Mapped`, 13 `left` → `Left`) and the 21 of Step 6 (`Added`): 13 + 45 = 58, 13 + 32 = 45, 0 + 13 = 13,
0 + 21 = 21. Verify with:

Run: `grep -c "0a562e16\|KR::\|KD::\|KS::\|KC::" docs/project/engine-test-map/test_cli.md` (a sanity look, not a gate).

- [ ] **Step 10: Run the meta-tests and the gates**

Run: `timeout 300 uv run pytest -q tests/architecture/test_map_rows_name_real_tests.py tests/architecture/test_findings_name_their_closing.py tests/architecture/test_no_wall_clock.py`
Expected: all pass.
Run: `timeout 600 uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green.

- [ ] **Step 11: Commit**

```bash
git add docs/project/engine-test-map/test_cli.md docs/project/engine-test-map/test_runs.md \
  docs/project/engine-test-map/test_orchestrate.md docs/project/engine-test-map/README.md
git commit -m "docs(test-map): the card run's rows, Findings 33, 34 (test_cli), 5 (test_runs), 35 (test_orchestrate)"
```

---

## Self-review (planner's, done)

- **Spec coverage.** §4.1 → Task 1 (`card_run_status`, KS). §4.2 → Task 1 (`card_outcome_comment`, KC, every table
  row of §4.2 is a KC row). §4.3 → Task 1 (`LeaseHolder`, three errors, `skipped` last; DE, DC, DS). §4.4 → Task 2
  (`walk_task`) and Task 3 (`record_run`, `hold`, `controlled`), each landing with its first user. §4.5 → Task 2 and
  Task 3 fakes with PW and PR. §4.6 → Task 2 (`SubtaskDriveService`, every KD bullet of §6). §4.7 → Task 3 (every
  numbered step; the KR table's seven rows and the single-path tests of §6). §5's error table → KR rows and tests
  (preflight refusal, lease-held, claim-taken, drive raises, escalated, pause, cancel, cancel-meets-escalation,
  late-cancel, board refusal). §7 → Task 4, every bullet. §8: no deviation section. §9: no adapter, no controller, no
  bootstrap, no scenario file is touched.
- **Placeholders.** None: every code step carries its code, every doc step its exact text.
- **Type consistency.** `FakeRunRecords` keywords `token`/`refusal`/`controls` match Task 3's tests; the journal shapes
  `("hold", run_id, tuple)`, `("release", token)`, `("controlled", token)`, `("closed", token)` match KR's expected
  journal; `FakeSubtaskWalker(..., drives=...)` matches KD and PW; `SubtaskDrive.skipped` is used as `list(...)` in the
  payload; test names in Task 4 are copied from Tasks 1-3.
- **Review Focus.** Each of the five lines has its test in the owning task (Task 3 for 1-4, Tasks 1 and 3 for 5).
<!-- task-pipeline: validated -->
