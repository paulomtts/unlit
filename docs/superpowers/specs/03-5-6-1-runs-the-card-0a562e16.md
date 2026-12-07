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
