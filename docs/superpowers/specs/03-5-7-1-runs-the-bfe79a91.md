# 03.5.7.1 runs: the detached runs — design spec

Card `bfe79a91`, the first card of story S7 of milestone 5. Parent designs: the milestone spec
`docs/superpowers/specs/2026-12-03-phase-03-milestone-5-runs-design.md` (cited **M** with its line numbers) and the phase
design `docs/superpowers/specs/2026-11-30-phase-03-engine-design.md` (cited **P** with its section). Source: `am` at
`74cc2a0` (`/home/mtts/Code/agent-manager-pin`, read only): `src/agent_manager/orchestrate.py` l. 2566-2715
(`_detach_recorded`, `detach_milestone`, `detach_story`) and l. 3120-3217 (`BoardLogExistsError`, `detach_board`);
`src/agent_manager/cli.py` l. 1619-1766 (`release_handed_off`, `run_detached_child`, `hand_off_to_child`,
`detach_card`), and `recorded_card_run` (l. 1166-1187), which `detach_card` calls. Tests: the 18 rows of
`docs/project/engine-test-map/test_orchestrate.md` tagged `card 03.5.7.1` (the 17 `left` rows and the `detach_board`
half of `t:11017`), the three rows of `test_cli.md` whose detach half names card 03.5.7.1 (`t:13966`, `t:13993`,
`t:17678`), and the `test_cli.md` rows of the child, lease and release behaviours this card's code carries (§7).

## 1. What this card delivers

A detached run is a fresh run whose stage 1 (preflight) and stage 2 (the recorded, leased stage) run in the caller's
process and whose stage 3 (the engine) runs in a child process in its own session, started through `harness`'s detach
use cases. The caller gets a short hand-off payload at once; the child writes the envelope the foreground run would
have printed to a report file.

1. **`RunRecords` gains the lease hand-off**: `hand_off`, `adopt`, `set_holder`, `release_handed_off` (the port and
   `FakeRunRecords`; no adapter, §3 D2).
2. **A new port `RunDetacher`** over `harness`'s `OpenRunLog`, `OpenBoardLog`, `WriteReport` and `Detach`, its fake
   `FakeRunDetacher`, and its adapter `HarnessRunDetacher` over `HarnessController`.
3. **`CardRunService` split** into a public recorded stage and engine, as `MilestoneEngineService` already is, with
   `run` unchanged in behaviour.
4. **`HandOffService`**: `am`'s `hand_off_to_child`, `run_detached_child` and `release_handed_off`.
5. **`DetachRunService`**: `am`'s `detach_card`, `detach_story`, `detach_milestone` and `_detach_recorded`.
6. **`DetachBoardService`**: `am`'s `detach_board`, with `BoardLogExistsError`.
7. **Three pure rules**: the board run's file stem, the report's text, and the errors a child reports (`am`'s
   `HANDLED`, as far as `runs` raises it).
8. **`Run` takes a `detach` flag**: `StartRun.detach` and the result variant `RunDetached`, answered by
   `RunsController.run`.
9. The test-map rows, findings and counts this work moves, and one deviation section.

## 2. Inherited constraints

| Constraint | Source |
|---|---|
| Module `runs`; placement by `uv run xarch where <path>`, not by `am`'s folders | M §3 l. 56-57; `AGENTS.md` |
| Everything that touches the world goes behind a port in `application/ports/` with an adapter in `adapters/`; another module is reached only through its `contract/` by an adapter over its controller | M §3 l. 61-66; P §6 |
| `RunRecords` is everything `runs` writes to the store, leases included | M §3 l. 64-66 |
| A port lands in the card whose own code first uses it; a card that cannot place a port stops and says so | M §3 l. 79-80 |
| Sequences are `application/services/`; a split of `orchestrate.py` and `cli.py` may move code, never change what it does | M §3 l. 81-84; P §6 "Builder's calls" |
| The controller gains one use case per command with a result variant per failure; `cli/` maps results to the envelope and exit codes | M §3 l. 85-88 |
| The controller's use cases land with the last card of the story that makes each possible; cards before S8 test through the controller built in the test, never through the composition root | M §8 l. 195-197 |
| The detached child is carried, not redesigned | M §4 l. 106-108 |
| The envelope `{"ok": true, "data"}` / `{"ok": false, "error": {"type", "message"}}` and exit codes 0, 1, 3 are frozen | M §4 l. 95-97, §7a l. 172-174 |
| The engine speaks as `unlit` in text a person sees | P §5; M §4 l. 95-97 |
| `orchestrate.py` is cut at its function groups; detach is one group | M §10 Call 8 l. 218-219 |
| Tests reshaped, each in its folder's tier, no private names, nothing skipped; every Findings entry ends with what closes it; later cards replace the `left` rows naming them | M §6 l. 126-132 |
| What only a real fork, a real store and real processes show is the replay's (`detached_*`, `story_detached_*`, `detached_board*`) | M §7 l. 163-167 |
| No `#` comments; contract-only docstrings; `tests/scenario/` untouched; the `am` pin read only; an obvious defect is fixed and recorded in `docs/project/engine-deviations.md` | `CLAUDE.md`, "Rules for every card" |
| No test asserts on the wall clock; the clock is injected (`FakeClock`) | `CLAUDE.md`, "The audit" 1 |
| Gates: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`, all green on this card alone | `CLAUDE.md`, "Gates" |

`xarch where` was run for the new paths. It says: `application/ports/` may import its own ports and `domain/` and
`kernel/` only, never `socket` or the clock (so the host name of `set_holder` is the adapter's, not a port argument);
`application/logic/` is pure, may import its own logic, `domain/`, `kernel/` and `kernel/logic/`, and is tested in the
unit tier; `domain/` may use `pydantic` and nothing outside; `adapters/` may import any module's `contract/` and is
tested in the unit tier at `tests/modules/runs/adapters/test_<name>.py`; a port is tested in the integration tier at
`tests/modules/runs/application/ports/test_<name>.py`; fakes live in `tests/fakes/`.

## 3. Decisions that shape the card

**D1. The lease hand-off is four methods of `RunRecords`.** `am` hands a lease from one process to another with
`Lease.hand_off()`, `Lease(store, adopt=token)`, `Store.set_lease_holder` and `release_handed_off`. These are lease
writes, which M §3 l. 64-66 puts in `RunRecords`, so the port gains them (§4.1) rather than a second port. The calls are
made with the run id because, as with `hold`, the records are bound to the repository, not to one run.

**D2. No `RunRecords` adapter here.** `RunRecords` has no adapter at all yet (test_orchestrate Findings 7, 15, 36, 41,
43): the adapter over `runstore` is card `67fd98f3`'s (S8). `runstore`'s contract has no hand-off, adopt or holder
use case; this card does not add them, since nothing in this card would call them. Finding 46 (§7) records it and is
closed by card `67fd98f3`. `runstore`'s own `Lease` already adopts and sets a holder (`live_control.py`,
`db_run_store.adopt_lease`, `set_lease_holder`); the adapter wraps those.

**D3. `RunDetacher` is a new port, with its adapter in this card.** The four `harness` use cases are already in
`HarnessController`'s contract. `runs` reaches them through a port of its own vocabulary (§4.2) and an adapter over the
controller (the pattern of `ProfileRunSettings`), tested in the unit tier against a stub controller. Wiring it to the
real `HarnessController` is the composition root's (card `67fd98f3`), which closes `test_detach.md` Finding 3.
`Spawned` is `harness`'s inside type, so the port answers a `runs` domain value `Child`.

**D4. The report's text is a pure rule of `runs`.** `am`'s child writes `cli.render(cli.ok_envelope(payload))` or
`cli.render(cli.error_envelope(error))`. `runs` may not import `cli/`, and `cli/terminal.py`'s engine text is private
and not yet used by a run command. The child needs exactly `am`'s `render` without `--pretty`:
`json.dumps(envelope, separators=(",", ":"), sort_keys=True, default=str)`, with the error's `type` the raised error's
class name. That lives in `runs/application/logic/report_text.py`. Making the `run` command's foreground envelope
agree with it (same rendering, same `type` for the same error) is card `76c49443`'s (Finding 47).

**D5. The errors a child reports are the errors `Run` maps.** `am`'s child reports `cli.HANDLED` as an error
envelope and lets everything else propagate (its traceback goes to the log). In `unlit` the errors a fresh run can
raise that are refusals, not bugs, are the ones `RunsController.run` turns into variants. `REPORTED_ERRORS` in
`runs/application/logic/reported_errors.py` is that set as a tuple of classes: `ValueError` (which covers
`StoryNotFoundError`, `StoryBlockedError`, `MilestoneNotFoundError`, `CensusOrderError`, `DependencyCycleError`,
`MilestoneBlockersError` and the new `BoardLogExistsError`), `ParentlessCardError`, `ClaimedError`, `RunIsLiveError`,
`BoardError`, `RecordsRefusedError`, `WorkflowStepError` (which covers `RepositoryBusyError`), `SubtaskWalkError`,
`CheckpointMismatchError`. `RunsController.run` is not changed to read it; a unit test pins that each error class the
controller maps is in it, and that `RuntimeError`, `DetachRefusedError` and `KeyboardInterrupt` are not.

**D6. `CardRunService` is split, not copied.** `am`'s `detach_card` calls `recorded_card_run` and `run_card_engine`;
`unlit`'s `CardRunService.run` has the hold and the engine in one method. The split (§4.3) gives `recorded(pre)` and
`engine(pre, token, ...)` public; `run` becomes preflight, `recorded`, `engine`, with the same calls in the same order.
Every existing test of `test_card_run_service.py` stays as it is and green.

**D7. One service for the three recorded kinds, one for the board.** `_detach_recorded` is shared by the story and the
milestone, and `detach_card` differs from it only in which recorded stage and engine it uses, so `DetachRunService`
has `card`, `story` and `milestone`. `detach_board` has no run id, lease or record, so it is `DetachBoardService`. The
hand-off and the child, shared by the three recorded kinds, are `HandOffService`.

**D8. `Run` gains `detach`.** The three `am` tests that compare a refusal "with or without `--detach`" are proved at the
controller: a refused detached start answers the same variant as the foreground one. So `StartRun` gains
`detach: bool = False` and `RunResult` gains `RunDetached(payload)`. Every refusal maps exactly as today. The dry run
(card `f809f3cb`) is the other half of S7's `Run`; the `run` command, its `--detach` flag and its usage errors
(`--detach` with `--dry-run`) are card `76c49443`'s.

**D9. A refused detach raises `DetachRefusedError`.** `harness` answers `DetachRefused(kind, message)` where `am`'s
`fork_detacher` and `create_run_log` raised an `OSError`. The adapter raises `DetachRefusedError(kind, message)` (a
`RuntimeError`), and every service lets it through after releasing what it holds, as `am` let the `OSError` through.
`RunsController.run` does not map it: it propagates out of `run`, as `am`'s `OSError` reached the command as a crash.
That the crash names `DetachRefusedError` and not the `OSError` is a deviation (§8).

**D10. The board's stem is `<now as RUN_ID_TIME_FORMAT>-<project_digest(root)>`.** `now` comes from the injected
`Clock`, `project_digest` from `unlit/kernel/logic/project_digest.py`, which takes a resolved root: the root a run takes
is absolute and already resolved by the command (test_orchestrate Finding 18).

## 4. Observable behaviour

### 4.1 `RunRecords`, the hand-off (`runs/application/ports/run_records.py`)

Four new methods, each docstring stating:

- `hand_off(token: str) -> None`: called inside `hold`, with the token it yielded. From then on the hold's exit
  releases nothing: the claims and the lease stay under `token`, the heartbeat stops at once, and on exit the records
  are only closed. Writes nothing else.
- `adopt(run_id: str, token: str) -> AbstractContextManager[None]`: open the records of the run `run_id` for writing
  and take over the lease `token` it already holds, with no new lease and no claim taken. Every write inside the block
  is that run's and is fenced by `token`; the heartbeat moves while the block runs. On every exit, an exception or a
  `BaseException` included, the claims and then the lease are released, then the records are closed. A lease that is
  no longer under `token` is refused on entry, raised as the records raise it, with nothing written, held or released.
- `set_holder(run_id: str, token: str, pid: int) -> None`: record the process `pid` on this host as the holder of the
  lease `token` of the run `run_id`, over records opened and closed for this one call. Any error raises as it is.
- `release_handed_off(run_id: str, token: str) -> None`: release the claims and then the lease `token` of the run
  `run_id`, over records opened and closed for this one call. The lease is released even when releasing the claims
  raises; then that error raises.

The existing docstring of `hold` gains: "unless the lease is handed off inside the block (`hand_off`), when the exit
releases nothing and only closes the records".

`FakeRunRecords` (`tests/fakes/fake_run_records.py`), its docstring extended to say:

- `hand_off(token)` appends `("hand_off", token)`; the `hold` block it was called in then appends `("close", token)`
  on exit in place of `("release", token)`.
- Entering `adopt(run_id, token)` appends `("adopt", run_id, token)`; when the new constructor argument
  `adopt_refusal: Exception | None` is set it raises it, appending nothing more; otherwise it yields `None` and on every
  exit appends `("release", token)`.
- `set_holder(run_id, token, pid)` appends `("set_holder", run_id, token, pid)`, then raises `holder_refusal` (a new
  constructor argument, `None` by default) when set.
- `release_handed_off(run_id, token)` appends `("release_handed_off", run_id, token)`.

Every existing behaviour of the fake is unchanged.

### 4.2 `RunDetacher` (`runs/application/ports/run_detacher.py`) and its domain values

`runs/domain/detach.py`:

- `RunFiles(log: Path, report: Path)`, frozen dataclass: a detached run's log, which exists, and its report, not yet
  written.
- `Child(pid: int, go: Callable[[], None], abort: Callable[[], None])`, frozen dataclass: a child process that exists
  and has not run its body; the caller calls exactly one of `go` and `abort`, once.

`runs/domain/errors.py` gains:

- `BoardLogExistsError(ValueError)`, `__init__(self, log: Path)`, attribute `log`; `str(error)` is exactly
  `f"board log {log} already exists: another board run on this repository was detached in the same second; run the
  command again"` (`am`'s text, the path of the existing log).
- `DetachRefusedError(RuntimeError)`, `__init__(self, kind: str, message: str)`, attributes `kind` and `message`;
  `str(error)` is `f"{kind}: {message}"` (the shape of `RecordsRefusedError`).

The port, each method's docstring stating:

- `open_run_log(run_id: str) -> RunFiles`: the log of the detached run `run_id` exists (created when missing, content
  kept, mode 0600, in the run's folder) and its report is named, not written. `DetachRefusedError` when the folder or
  file cannot be had.
- `open_board_log(stem: str) -> RunFiles`: the board run's log `<stem>.log` is created empty and exclusively in the
  boards folder, its report `<stem>.report.json` named. `BoardLogExistsError(log)` when that log already exists, left
  as it was; `DetachRefusedError` when the folder or file cannot be had.
- `write_report(report: Path, text: str) -> None`: the report holds `text` and one newline, replaced whole at mode
  0600. `DetachRefusedError` when it cannot be written.
- `detach(body: Callable[[], None], log: Path) -> Child`: a child in its own session that will run `body` once told
  to go, its output appended to `log`. The caller holds no open records and no heartbeat when it calls this.
  `DetachRefusedError` when nothing could be spawned.

`HarnessRunDetacher` (`runs/adapters/harness_run_detacher.py`), over a private `Protocol` naming the four
`HarnessController` methods it calls, translates each command's result:

| Method | Command | Result | Answer |
|---|---|---|---|
| `open_run_log` | `OpenRunLog(run_id)` | `LogOpened(log, report)` | `RunFiles(log, report)` |
| | | `DetachRefused(kind, message)` | raises `DetachRefusedError(kind, message)` |
| `open_board_log` | `OpenBoardLog(stem)` | `LogOpened(log, report)` | `RunFiles(log, report)` |
| | | `BoardLogTaken(log)` | raises `BoardLogExistsError(log)` |
| | | `DetachRefused(kind, message)` | raises `DetachRefusedError(kind, message)` |
| `write_report` | `WriteReport(report, text)` | `ReportWritten(report)` | `None` |
| | | `DetachRefused(kind, message)` | raises `DetachRefusedError(kind, message)` |
| `detach` | `Detach(body, log)` | `Detached(spawned)` | `Child(spawned.pid, spawned.go, spawned.abort)` |
| | | `DetachRefused(kind, message)` | raises `DetachRefusedError(kind, message)` |

`FakeRunDetacher` (`tests/fakes/fake_run_detacher.py`), `RunDetacher` in memory, its docstring saying:

- Constructed with `journal: list[tuple] | None` (kept as that very object, else a new list), `folder: Path` (default
  `Path("/data")`), `pid: int` (default `4242`), `taken: Collection[str]` (board stems whose log exists already) and
  `refusals: Mapping[str, Exception]` keyed by method name.
- `open_run_log(run_id)` appends `("open_run_log", run_id)` and answers
  `RunFiles(folder / "runs" / run_id / "run.log", folder / "runs" / run_id / "report.json")`.
- `open_board_log(stem)` appends `("open_board_log", stem)`; a stem in `taken` raises
  `BoardLogExistsError(folder / "boards" / f"{stem}.log")`; else it answers
  `RunFiles(folder / "boards" / f"{stem}.log", folder / "boards" / f"{stem}.report.json")`.
- `write_report(report, text)` appends `("write_report", report, text)` and keeps `reports[report] = text`.
- `detach(body, log)` appends `("detach", log)`, keeps `body` in `bodies`, and answers `Child(pid, go, abort)` whose
  `go` appends `("go", pid)` and `abort` appends `("abort", pid)`. No body ever runs unless a test calls it.
- Each method first raises `refusals[<its name>]` when present, after appending its entry.

### 4.3 `CardRunService`, split (`runs/application/services/card_run_service.py`)

- `recorded(pre: CardPreflight) -> AbstractContextManager[str]` (a `contextmanager`): hold the run's lease with
  `pre.claims` (a held lease is `RunIsLiveError`, a taken claim `ClaimedError`, each chained from the records' refusal,
  nothing written), then record the run, story and subtask rows `started`, then yield the token. On every exit the hold
  exits as `RunRecords.hold` says.
- `engine(pre: CardPreflight, token: str, *, commands: Sequence[str] = (), allow_no_verification: bool = False) ->
  dict[str, Any]`: what `_engine` does today, the drive under live control through to the payload, called inside
  `recorded`'s block with its token.
- `run(...)` answers and raises exactly what it does today: the preflight, then `engine` inside `recorded`.

The journal of a foreground card run is the same, entry for entry, as before the split.

### 4.4 `HandOffService` (`runs/application/services/hand_off_service.py`)

`HandOffService(records: RunRecords, detacher: RunDetacher)`. Construction does nothing.

`hand_off(*, run_id: str, token: str, files: RunFiles, engine: Callable[[], dict[str, Any]]) -> dict[str, Any]`, called
after the hold that yielded `token` was handed off and has exited:

1. `detacher.detach(body, files.log)`, where `body` runs `child(run_id=..., token=..., report=files.report,
   engine=engine)`. Any exception (`DetachRefusedError` included, and any `BaseException`): `records.release_handed_off
   (run_id, token)`, then that exception propagates; `set_holder` is never called.
2. `records.set_holder(run_id, token, child.pid)`. Any exception: `child.abort()`, then `release_handed_off`, then that
   exception propagates; `go` is never called.
3. `child.go()`, and the answer `{"run_id": run_id, "pid": child.pid, "log": str(files.log), "detached": True}`, keys
   in that order.

`child(*, run_id: str, token: str, report: Path, engine: Callable[[], dict[str, Any]]) -> None`, what the child
process runs:

1. Inside `records.adopt(run_id, token)`: `payload = engine()`. On success, `detacher.write_report(report,
   ok_report(payload))`; when `engine` raises an error of `REPORTED_ERRORS`, `detacher.write_report(report,
   error_report(error))` and return normally. Both reports are written while the lease is held.
2. Any other exception of `engine` propagates with no report written. A refused adopt propagates, `engine` not run,
   nothing reported. A refused `write_report` propagates. In every case the adopted block's exit releases the lease,
   as `adopt` says.

### 4.5 `DetachRunService` (`runs/application/services/detach_run_service.py`)

`DetachRunService(cards: CardRunService, card_preflight: CardPreflightService, story_preflight:
StoryPreflightService, milestone_preflight: MilestonePreflightService, engine: MilestoneEngineService, records:
RunRecords, detacher: RunDetacher, hand_offs: HandOffService)`. Construction does nothing. The engine of the child is
the one given, so the run in the child is driven by the very services that recorded it.

**`card(card_id, *, root, branch_prefix, base_branch="master", commands=(), allow_no_verification=False,
launcher=None, isolation_warning=None, harness_timeout=None, harness_timeouts=None) -> dict[str, Any]`**:

1. The card preflight with every argument, as `CardRunService.run` calls it; its refusals propagate, nothing held,
   opened or detached.
2. Inside `cards.recorded(pre)` (its refusals as in §4.3): `files = detacher.open_run_log(pre.run_id)`, then
   `records.hand_off(token)`. A refused open propagates out of the block, so the hold releases the claims and the lease
   as for any exception; the `started` rows stay; nothing is detached.
3. `hand_offs.hand_off(run_id=pre.run_id, token=token, files=files, engine=...)`, where the engine is
   `cards.engine(pre, token, commands=commands, allow_no_verification=allow_no_verification)`. Answers its payload.

Nothing is driven, no driver is built and no comment is queued in the caller.

**`story(story, *, root, base_branch, branch_prefix, commands=(), allow_no_verification=False, launcher=None,
isolation_warning=None, harness_timeout=None, harness_timeouts=None) -> dict[str, Any]`**: the story preflight with
every argument, as `StoryRunService.run` calls it (its refusals propagate before anything is held, opened or
detached; it refreshes git as it does for a foreground story run), then the recorded hand-off below.

**`milestone(milestone, *, root, base_branch, branch_prefix, max_concurrent=1, commands=(),
allow_no_verification=False, launcher=None, isolation_warning=None, harness_timeout=None, harness_timeouts=None) ->
dict[str, Any]`**: a fresh run only. It refuses, in the order and with the messages of `MilestoneRunService.run` for a
fresh run, a `max_concurrent` below 1 and then a `None` milestone, base or prefix, before anything is read. Then the
milestone preflight with every argument, then the recorded hand-off below. (The two checks may be moved into one
function both services call; that move changes nothing `MilestoneRunService.run` does.)

**The recorded hand-off** (`am`'s `_detach_recorded`), for the story and the milestone:

1. Inside `engine.recorded(pre)` (its refusals and records as that method says; on a fresh run the run row and every
   planned story and subtask are recorded `pending`/`started` as today): `files = detacher.open_run_log(pre.run_id)`,
   then `records.hand_off(recorded.token)`. A refused open releases through the hold and propagates.
2. `hand_offs.hand_off(run_id=pre.run_id, token=recorded.token, files=files, engine=...)`, where the engine is
   `asyncio.run(engine.run(pre, recorded, commands=commands, allow_no_verification=allow_no_verification))`: the
   child drives the plan the recorded stage wrote, with its rows. Answers its payload.

No event loop starts in the caller. The child's report is the foreground run's report: a story run's has no
`integrated`, a milestone run's integrates.

### 4.6 `DetachBoardService` (`runs/application/services/detach_board_service.py`)

`DetachBoardService(preflight: BoardPreflightService, boards: BoardRunService, detacher: RunDetacher, clock: Clock)`.
Construction does nothing.

`run(*, root, base_branch, branch_prefix_of, max_concurrent=1, commands=(), allow_no_verification=False,
launcher=None, isolation_warning=None, harness_timeout=None, harness_timeouts=None) -> dict[str, Any]`:

1. The board preflight with `root`, `base_branch`, `branch_prefix_of` and `max_concurrent`, as `BoardRunService.run`
   calls it. Its refusals propagate unchanged (the same class and text as the foreground run's), nothing opened or
   detached.
2. `files = detacher.open_board_log(board_stem(clock.now(), pre.root))`. `BoardLogExistsError` propagates, nothing
   detached, no report written.
3. `child = detacher.detach(body, files.log)`. A `DetachRefusedError` propagates with nothing to release; the board log
   stays as created.
4. `child.go()` and the answer `{"board": True, "detached": True, "pid": child.pid, "log": str(files.log), "report":
   str(files.report), "levels": pre.levels_payload}`, keys in that order.

`body`, what the child runs: `payload = boards.engine(pre, commands=..., allow_no_verification=..., launcher=...,
isolation_warning=..., harness_timeout=..., harness_timeouts=...)` on this very `pre` (no second board read, no claim
check), then `detacher.write_report(files.report, ok_report(payload))`. An error of `REPORTED_ERRORS` raised by the
engine writes `error_report(error)` and returns normally; any other exception propagates with no report. A milestone
that fails inside the board run is an `escalated` entry of an `ok: true` envelope, as the engine already makes it.

### 4.7 The pure rules

- `runs/application/logic/board_stem.py`: `board_stem(now: datetime, root: Path) -> str` is
  `f"{now.strftime(RUN_ID_TIME_FORMAT)}-{project_digest(root)}"`.
- `runs/application/logic/report_text.py`: `ok_report(payload: Mapping[str, Any]) -> str` is the text of
  `{"ok": True, "data": payload}`, and `error_report(error: BaseException) -> str` the text of `{"ok": False, "error":
  {"type": type(error).__name__, "message": str(error)}}`, each rendered as
  `json.dumps(envelope, separators=(",", ":"), sort_keys=True, default=str)`.
- `runs/application/logic/reported_errors.py`: `REPORTED_ERRORS: tuple[type[Exception], ...]`, the set of D5.

### 4.8 The contract and `RunsController.run`

- `StartRun` gains `detach: bool = False` (last field), its docstring: "with `detach`, a fresh run's engine runs in a
  detached child and the start answers at once".
- `RunDetached(payload: dict[str, object])` in `runs/contract/results.py`, exported from `runs/contract/__init__.py`
  and added to `RunResult`: "The run was handed to a detached child, and `payload` says where: a card, story or
  milestone run's `run_id`, `pid`, `log` and `detached`; a board run's `board`, `detached`, `pid`, `log`, `report` and
  `levels`."
- `RunsController.__init__` gains `detached: DetachRunService` and `detached_board: DetachBoardService` (after
  `board`). `run(cmd)` with `cmd.detach` calls `detached.card`, `.story`, `.milestone` or `detached_board.run` with the
  same arguments as the foreground call and answers `RunDetached(payload)`. Every refusal maps to the same variant as
  without `detach`. `DetachRefusedError` is not mapped: it propagates, as any unmapped exception does. The docstring
  says so, and that a detached story run starts no event loop.

## 5. Error paths, summarised

| Where | What | Result |
|---|---|---|
| any preflight | a refusal | the same exception as the foreground run's; nothing held, opened, detached |
| recorded stage | lease held / claim taken | `RunIsLiveError` / `ClaimedError`, nothing written |
| recorded stage | `open_run_log` refused | `DetachRefusedError`; the hold releases claims and lease; rows stay; nothing detached |
| hand-off | `detach` refused | `release_handed_off`, then `DetachRefusedError`; no `set_holder`, no `go` |
| hand-off | `set_holder` raises | `abort`, `release_handed_off`, then that error; no `go` |
| child | adopt refused | propagates; engine not run; no report |
| child | engine raises a `REPORTED_ERRORS` error | error report written under the lease; lease released; returns |
| child | engine raises anything else | no report; lease released; propagates (to the log) |
| child | `write_report` refused | `DetachRefusedError` propagates; lease released |
| board | log exists | `BoardLogExistsError` (a `ValueError`: `RunRefused` through `Run`); nothing detached |
| board | `detach` refused | `DetachRefusedError`; nothing to release |
| board child | as the child above, with no lease | the same reports |
| `Run` | `DetachRefusedError` | propagates out of `run` |

## 6. Tests that prove it

Abbreviations are for the map. Each table test is a Given/When/Then table with an `id` per row. Test helpers come
from `tests/modules/runs/` only; the shared `Rig` (`tests/modules/runs/application/services/story_rig.py`) gains a
`detacher: FakeRunDetacher` sharing the rig's journal (constructed in `a_bare_rig`) and builders `hand_offs()`,
`detach_runs()` and `detach_boards()`, so one journal shows the records, the detacher, the board, the steps and the
drives in one order.

### Unit tier

`tests/modules/runs/application/logic/test_board_stem.py` (`BS`): the stem of a fixed time and a root is the time
part of a run id, a dash, and that root's `project_digest`; two roots give two stems, two seconds two stems.

`tests/modules/runs/application/logic/test_report_text.py` (`RT`): `ok_report({"b": 1, "a": Path("/x")})` is
`'{"data":{"a":"/x","b":1},"ok":true}'`; `error_report(ValueError("x"))` is
`'{"error":{"message":"x","type":"ValueError"},"ok":false}'`; a runs error's `type` is its own class name
(`ClaimedError`).

`tests/modules/runs/application/logic/test_reported_errors.py` (`RE`): a table, one row per class the controller maps
(each built as `test_run.py` builds it, or the class itself checked with `issubclass`), each reported; `RuntimeError`,
`DetachRefusedError`, `KeyboardInterrupt` not reported.

`tests/modules/runs/domain/test_errors.py` (extended): `BoardLogExistsError` is a `ValueError`, keeps `log`, and its
text is §4.2's; `DetachRefusedError` keeps `kind`, `message`, text `"kind: message"`.

`tests/modules/runs/domain/test_detach.py` (`DT`): `RunFiles` and `Child` are equal by value and frozen.

`tests/modules/runs/adapters/test_harness_run_detacher.py` (`HD`): one table, one row per line of §4.2's adapter table,
over a stub controller that answers a set result and keeps each command asked: the command asked is exactly the one in
the table, and the answer or the raised error (class, fields, text) is the one in the table. `Child.go` and
`Child.abort` are `spawned.go` and `spawned.abort` themselves.

### Integration tier: ports

`tests/modules/runs/application/ports/test_run_records.py` (extended, `RP`):

- `test_a_handed_off_hold_closes_on_exit_and_releases_nothing`: journal `[hold, hand_off, close]`, no `release`.
- `test_an_adopted_lease_is_released_on_every_exit`: rows `clean`, `exception` (the exception propagates), each
  `[adopt, release]`.
- `test_a_refused_adopt_raises_and_releases_nothing`.
- `test_set_holder_is_journalled_and_raises_its_refusal`.
- `test_release_handed_off_is_journalled`.

`tests/modules/runs/application/ports/test_run_detacher.py` (`RD`): the fake's answers and journal for each method;
a taken stem raises `BoardLogExistsError` naming the existing log; a refusal is raised after the entry is appended;
`go` and `abort` are journalled with the pid.

### Integration tier: services

`tests/modules/runs/application/services/test_card_run_service.py` (extended, `KR`):

- `test_recorded_holds_then_records_started_and_yields_the_token`: journal `hold`, `record_run`, `record_story`,
  `record_subtask`; nothing driven; then `release` on exit.
- `test_engine_inside_recorded_answers_what_run_answers`: the payload and the journal of `recorded` + `engine` equal
  those of `run` for the same rig.
Every existing `KR` test stays unchanged and green.

`tests/modules/runs/application/services/test_hand_off_service.py` (`HO`), over `FakeRunRecords` and
`FakeRunDetacher` sharing one journal:

- `test_the_child_is_detached_only_after_the_hold_is_closed_then_pointed_at_then_let_go`: for a hold handed off and
  exited, the journal is exactly `hold, hand_off, close, detach(log), set_holder(run_id, token, pid), go(pid)`; no
  `release`; the payload is `{"run_id", "pid", "log", "detached": True}` in that order. (Closes `test_detach.md`
  Finding 2: nothing is open when `detach` is called.)
- `test_a_refused_detach_releases_the_handed_off_lease_and_raises`: `refusals={"detach": DetachRefusedError(...)}`:
  `release_handed_off` follows `detach`, no `set_holder`, no `go`; the same error is raised.
- `test_a_failed_holder_update_aborts_the_child_and_releases`: `holder_refusal=RuntimeError("database is locked")`:
  `set_holder`, `abort(pid)`, `release_handed_off`, in that order; no `go`; that error raised.
- `test_the_child_adopts_runs_the_engine_reports_then_releases`: running the detached body: `adopt(run_id, token)`,
  the engine's own journal entry, `write_report(report, ok_report(payload))`, `release`, in that order.
- `test_the_child_reports_a_reported_error_under_the_lease_and_returns`: a table over a few `REPORTED_ERRORS` (a
  `ValueError`, `ClaimedError`, `RecordsRefusedError`): `write_report` carries `error_report(error)` and comes before
  `release`; the body returns `None`.
- `test_a_crashing_child_writes_no_report_and_still_releases`: `RuntimeError("engine bug")` propagates; no
  `write_report`; `release` journalled.
- `test_a_refused_adopt_runs_no_engine_and_writes_no_report`.
- `test_a_refused_report_write_propagates_and_still_releases`.

`tests/modules/runs/application/services/test_detach_run_service.py` (`DR`), over the `Rig`:

- `test_a_detached_card_run_records_holds_opens_hands_off_and_detaches_driving_nothing`: the journal's order `hold,
  record_run, record_story, record_subtask, open_run_log, hand_off, close, detach, set_holder, go`; no `drivers`, no
  `drive`, no comment; the payload; the run row `started`.
- `test_the_detached_card_child_reports_the_foreground_payload_then_releases`: running the body drives the card once
  under the adopted token and writes `ok_report` of exactly the payload a foreground `run` of the same rig answers;
  `release` comes after `write_report`.
- `test_a_card_preflight_refusal_opens_and_detaches_nothing`: rows `parentless` (`ParentlessCardError`), `claimed`
  (`ClaimedError`): the same class and text as `CardRunService.run` raises; no `hold`, `open_run_log` or `detach`.
- `test_a_run_log_that_cannot_be_opened_releases_through_the_recorded_stage`: `refusals={"open_run_log": ...}`:
  `DetachRefusedError` raised; `release` journalled (not `close`); no `hand_off`, no `detach`; the `started` rows stay.
- `test_a_failed_detach_releases_the_claims_and_lease`: the card's `release_handed_off` after `detach`; no `go`.
- `test_every_run_argument_reaches_the_card_preflight`: `commands`, `allow_no_verification`, `launcher`,
  `isolation_warning`, `harness_timeout`, `harness_timeouts` reach the recorded `started` run's config as for a
  foreground run (`am` `t:13966`, `t:13993`, `t:17678`, detach halves).
- `test_a_detached_story_run_records_the_plan_and_drives_nothing_here`: git refreshed once with `ROOT`; the run row
  `started` with `story_id` the story and bound 1, its stories and subtasks `pending`; the claims held are the
  foreground run's; nothing driven; one `detach`, one `go`; payload with the four keys.
- `test_the_detached_story_child_drives_only_the_story_and_reports_no_integrate`: the body drives only the story's
  subtasks, builds no integration, writes `ok_report` of the story report (no `integrated`), records the run `done`
  and releases.
- `test_a_refused_detached_story_run_forks_nothing`: rows `blocked` (`StoryBlockedError`), `unknown`
  (`StoryNotFoundError`): nothing held, opened or detached.
- `test_a_detached_milestone_run_records_and_leases_the_plan_and_drives_nothing_here`: as for the story, with the
  milestone's claims and plan; no event loop started in the caller.
- `test_the_detached_milestone_child_drives_the_recorded_plan_and_reports_it`: the body drives every subtask,
  integrates, writes `ok_report(MILESTONE_CLEAN)`, records `done`, releases; it adopts, never holds again.
- `test_a_refused_detached_milestone_run_forks_nothing`: rows `unknown` (`MilestoneNotFoundError`), `sibling-cycle`
  (`CensusOrderError`), `bound-zero` and `missing-prefix` (`ValueError`, the texts of `MilestoneRunService.run`).

`tests/modules/runs/application/services/test_detach_board_service.py` (`DB`), over the `Rig`:

- `test_a_board_preflight_refusal_detaches_nothing`: rows `cycle`, `two-open-blockers`, `claim-conflict`,
  `max-concurrent-0`: the same class and text as `BoardPreflightService.preflight` raises; no `open_board_log`, no
  `detach`, no milestone run.
- `test_the_board_is_handed_to_a_child_that_has_not_run`: `open_board_log(board_stem(NOW, ROOT))`, `detach(log)`,
  `go`; the six keys in order; `levels` equal to the preflight's `levels_payload`; no milestone run in the caller; no
  report written.
- `test_the_board_child_writes_the_envelope_a_foreground_board_run_answers`: after the body, `reports[report]` is
  `ok_report` of what `BoardRunService.run` answers for the same rig.
- `test_the_board_child_forwards_every_run_argument_to_each_milestone`: with a recording `MilestoneRun`, each
  milestone gets `commands`, `allow_no_verification`, `launcher`, `isolation_warning`, `harness_timeout`,
  `harness_timeouts` and the bound (`t:10169`, and the `detach_board` half of `t:11017`).
- `test_the_board_child_reports_an_escalated_milestone_inside_an_ok_envelope`: rows `milestone-raises`
  (`RuntimeError("boom")`), `late-claim` (a `ClaimedError` from the milestone run): the report's `ok` is true, its
  `data.ok` false, the failing entry `escalated` with `"<type>: <message>"`, its dependent `blocked`.
- `test_a_reported_board_engine_error_is_an_error_report`: the graph runner raising `ValueError("x")`: the report is
  `{"ok": false, "error": {"type": "ValueError", "message": "x"}}`.
- `test_an_unreported_board_engine_error_writes_no_report`: the graph raising `RuntimeError("engine bug")`: it
  propagates from the body, no `write_report`.
- `test_a_board_with_nothing_open_still_hands_off`: `levels` `[]`, one `detach`, one `go`; the body writes
  `{"ok": true, "data": {"ok": true, "board": true, "levels": [], "milestones": []}}` and runs no milestone.
- `test_an_existing_board_log_is_refused_and_nothing_is_detached`: `taken={stem}`: `BoardLogExistsError` naming the
  existing log, a `ValueError`; no `detach`, no report.
- `test_a_refused_board_detach_raises_and_lets_nothing_go`.

### Integration tier: the use case

`tests/modules/runs/application/test_run.py` (`RN`), the controller built with the two new services from the rig:

- `RUN` gains rows, one per kind, `start(..., detach=True)` answering `RunDetached(<payload>)`: card, story,
  milestone, board (one open milestone), board with nothing open.
- `test_a_refusal_is_the_same_with_or_without_detach`: every `RUN` refusal row whose refusal is raised before the
  hand-off (preflight refusals, `Claimed`, `RunIsLive`, `BoardFailed`, `RepositoryBusy`, `WorkflowStepFailed` from the
  preflight's refresh), run with `detach=True`, answers the same variant, and the rig's journal has no
  `open_run_log`, `open_board_log` or `detach` (`am` `t:9875`, `t:9897`, `t:10995`, `test_cli` `t:15691`, `t:15709`).
- `test_an_existing_board_log_is_a_refused_run`: `RunRefused` with `BoardLogExistsError`'s text.
- `test_a_refused_detach_propagates_from_run`: `DetachRefusedError` raised, the claims and lease released.

`tests/modules/runs/contract/test_commands.py` and `test_results.py`: `StartRun.detach` defaults to `False`;
`RunDetached` is equal by value and is a member of `RunResult`.

## 7. The test map

All in `docs/project/engine-test-map/`.

`test_orchestrate.md`: `Source:` gains card `bfe79a91`; new abbreviations `DR`, `DB`, `HO`, `RN` is already named.
Each `card 03.5.7.1` row becomes:

| `am` test | verdict | `unlit` |
|---|---|---|
| `t:9875` ambiguous milestone, with or without detach | reshaped | `RN::test_a_refusal_is_the_same_with_or_without_detach` row `an unknown milestone`, `DR::test_a_refused_detached_milestone_run_forks_nothing` row `unknown` |
| `t:9897` blocker cycle, with or without detach | reshaped | `RN::...same_with_or_without_detach` row `stories that block each other`, `DR::...milestone_run_forks_nothing` row `sibling-cycle` |
| `t:9923` | reshaped | `DR::test_a_detached_milestone_run_records_and_leases_the_plan_and_drives_nothing_here` (the lease's pid is `set_holder`'s journal entry; the log's mode is `harness`'s) |
| `t:9963` | reshaped | `DR::test_the_detached_milestone_child_drives_the_recorded_plan_and_reports_it` |
| `t:10090` | reshaped | `DB::test_a_board_preflight_refusal_detaches_nothing` |
| `t:10112` | reshaped | `DB::test_the_board_is_handed_to_a_child_that_has_not_run` |
| `t:10144` | reshaped | `DB::test_the_board_child_writes_the_envelope_a_foreground_board_run_answers` |
| `t:10169` | reshaped | `DB::test_the_board_child_forwards_every_run_argument_to_each_milestone` |
| `t:10210` | reshaped | `DB::test_the_board_child_reports_an_escalated_milestone_inside_an_ok_envelope` |
| `t:10232` | reshaped | `DB::test_a_reported_board_engine_error_is_an_error_report` |
| `t:10254` | reshaped | `DB::test_an_unreported_board_engine_error_writes_no_report` |
| `t:10273` | reshaped | `DB::test_a_board_with_nothing_open_still_hands_off` |
| `t:10292` | reshaped | `DB::test_an_existing_board_log_is_refused_and_nothing_is_detached` |
| `t:10842` | reshaped | `DR::test_the_detached_story_child_drives_only_the_story_and_reports_no_integrate` |
| `t:10901` | reshaped | `DR::test_a_refused_detached_story_run_forks_nothing` row `blocked` |
| `t:10943` | reshaped | `DR::test_a_detached_story_run_records_the_plan_and_drives_nothing_here` (the launcher `bwrap` the CLI resolved is S8's) |
| `t:10995` | reshaped | `DR::test_a_refused_detached_story_run_forks_nothing`, `RN::...same_with_or_without_detach` rows `a story behind an open blocker`, `an unknown story` |
| `t:11017` | reshaped | the board half as today; the `detach_board` half `DB::test_the_board_child_forwards_every_run_argument_to_each_milestone` |

What a real file mode, a real fork and a real store show stays with `harness`'s tests and the replay's `detached_*`
families; each row's note says which part.

`## Where each name went` gains: `_detach_recorded` (2566), `detach_milestone` (2608), `detach_story` (2658):
`DetachRunService.story`, `.milestone` and its private recorded hand-off; `BoardLogExistsError` (3120):
`runs/domain/errors.py`; `detach_board` (3130): `DetachBoardService.run`. (The planner checks the `def` lines in the
pin.)

Findings of `test_orchestrate.md`, new entries numbered after the last (45), as 46, 47 and 48; each must end in a
closing statement the meta-test `test_findings_name_their_closing.py` accepts (`Closed by card ...`, `Milestone 5: ...`,
`None, by design`), so the replay is written `Milestone 5: the replay.`:

- **46**: `RunRecords.hand_off`, `adopt`, `set_holder` and `release_handed_off` have a fake and no adapter; `runstore`'s
  contract has no use case for them, and its `Lease` already adopts and sets a holder. Closed by card `67fd98f3`.
- **47**: The child's report renders the envelope as `am`'s `render` did, with `type` the raised error's class name; the
  `run` command's foreground envelope for the same refusal must render and name it the same, or a detached and a
  foreground refusal differ. Closed by card `76c49443`.
- **48**: The real fork, the real `run.log` and `report.json` at mode 0600, a lease row naming the child's pid and this
  host, and a child that adopts the lease over its own store are proved together only end to end
  (`detached_*`, `story_detached_*`, `detached_board*`). Milestone 5: the replay.
- Finding 44's text keeps `--detach` for card `76c49443` only as the command's flag and usage errors; the `Run` use
  case's half is this card's (`RN`), and the Finding stays closed by card `76c49443`.

`test_cli.md`: `Source:` gains card `bfe79a91`.

- `t:13966`, `t:13993`, `t:17678`: the detach half names `DR::test_every_run_argument_reaches_the_card_preflight`; the
  verdict becomes `reshaped` (both halves now proved).
- `t:14498` → `HO::test_the_child_adopts_runs_the_engine_reports_then_releases`; `t:14537` →
  `HO::test_the_child_reports_a_reported_error_under_the_lease_and_returns` (am's `UnknownCardError` is not a `runs`
  error; the row says so); `t:14559` → `HO::test_a_crashing_child_writes_no_report_and_still_releases`; `t:14580` →
  `HO::test_a_refused_detach_releases_the_handed_off_lease_and_raises` and `RP::test_release_handed_off_is_journalled`;
  each `reshaped`.
- `t:15651` → `DR::test_the_detached_card_child_reports_the_foreground_payload_then_releases`; `t:15691`, `t:15709` →
  `RN::test_a_refusal_is_the_same_with_or_without_detach` rows `a card with no parent` and a card claim row (the
  planner adds that row if `RUN` has no card claim), and `DR::test_a_card_preflight_refusal_opens_and_detaches_nothing`;
  `t:15741` → `DR::test_a_failed_detach_releases_the_claims_and_lease`; `t:15761` →
  `DR::test_a_run_log_that_cannot_be_opened_releases_through_the_recorded_stage`; `t:15788` →
  `HO::test_a_failed_holder_update_aborts_the_child_and_releases`; each `reshaped`.
- `t:15597` stays `left`, its note: the hand-off's order and payload are `DR::test_a_detached_card_run_records_holds_
  opens_hands_off_and_detaches_driving_nothing` and `HO::test_the_child_is_detached_only_after_the_hold_is_closed_then_
  pointed_at_then_let_go`; one envelope on stdout and the host in the lease row are card `76c49443`'s and `67fd98f3`'s.
- Every other detach-flavoured row (`t:14288`-`t:14473`, `t:15636`, `t:15812`, `t:15833`, `t:15953`, `t:15962`,
  `t:16582`, `t:16858`) stays `left`, re-noted `card 03.5.8.5` (the `run` command).

`test_detach.md` Findings: 1 ends "Closed by card `bfe79a91`" naming `HO`, `DR`, `DB` and `BS`; 2 ends "Closed by card
`bfe79a91`" naming `HO::test_the_child_is_detached_only_after_the_hold_is_closed_then_pointed_at_then_let_go`; 3 ends
"Closed by card `67fd98f3`". `README.md`'s "Milestone 3: findings" entries 3 to 5 follow, and its "Milestone 5: the
files mapped" rows for `test_orchestrate.md` and `test_cli.md` gain card `bfe79a91` and move their `Mapped`, `Left`
and `Added` counts as that README counts. `## Added` of `test_orchestrate.md` gains the tests with no `am` test behind
them (`BS`, `RT`, `RE`, `DT`, `HD`, `RD`, the `RP` additions, the `KR` split tests, `RN`'s detach rows, the contract
tests, `DB::test_a_refused_board_detach_raises_and_lets_nothing_go`, `HO`'s refused-adopt and refused-report tests).

All three meta-tests must pass.

## 8. Deviations

One section in `docs/project/engine-deviations.md`, in the file's style:

**"A refused detach raises `DetachRefusedError`"**: `am`: a run log that cannot be created, or a fork that fails,
propagates its `OSError` (`PermissionError`, `BlockingIOError`, ...) out of `detach_card`, `_detach_recorded` and
`detach_board`, after releasing the claims and lease where one is held. `unlit`: `harness` answers `DetachRefused`, and
`runs` raises `DetachRefusedError(kind, message)`, `str` `"<kind>: <message>"`, after the same releases; `Run` lets it
propagate. Differs from: `test_cli` `t:15741` and `t:15761` assert `isinstance(result.exception, OSError)`; the `unlit`
pins are `DR::test_a_run_log_that_cannot_be_opened_releases_through_the_recorded_stage` and
`HO::test_a_refused_detach_releases_the_handed_off_lease_and_raises`. Replay: no recording holds a failed fork; expect
nothing.

No other deviation is intended. A difference the implementer finds from `am` that is not D1-D10 gets its own section
or is fixed back.

## 9. Out of scope

- The dry runs and their result of `Run`: card `f809f3cb` (03.5.7.2).
- The `run` command: `--detach` as a flag, its usage errors (`--detach` with `--dry-run`), `--pretty`, printing one
  envelope, the argv warning in the hand-off payload, `HANDLED` as the `cli/` mapping: card `76c49443` (03.5.8.5).
- The profile's values and flags for a detached run: card `6770729a` (03.5.8.4).
- The `RunRecords` adapter (hold, hand-off, adopt, holder, release) over `runstore`, the host name of the holder, the
  composition root wiring `HarnessRunDetacher` to the real `HarnessController`: card `67fd98f3` (03.5.8.6).
- A detached resume: `am` has none; `resume` is card `37e1719b`.
- The replay of the detached families: S9.
- Any change to `harness`, `runstore` or `workflow`: none is needed.

## 10. For the planner

- Run `uv run xarch where <path>` for every new file before writing it; the paths in §4 and §6 are the ones `xarch`
  answered for.
- Order that keeps every gate green at each commit: (1) domain values and errors, the three logic rules, their unit
  tests; (2) the `RunRecords` additions with the fake and `RP` tests; (3) `RunDetacher`, `FakeRunDetacher`, `RD`, the
  adapter and `HD` (the port has its first application user only in step 5, `HandOffService`, so steps 3 and 5 may need to land
  in one commit for the dead-code guard; if `xarch check --strict` still blocks, stop and say so); (4) the `CardRunService` split; (5) `HandOffService` and `HO`; (6)
  `DetachRunService` and `DR`; (7) `DetachBoardService` and `DB`; (8) the contract, the controller and `RN`; (9) the
  map, findings, README counts and the deviation section.
- The `Rig` gains the detacher in `a_bare_rig` with the shared journal; no existing test reads the new journal names,
  but tests that compare a whole journal must still pass unchanged (they never call a detach method).
- `FakeRunRecords`'s exit entry for a handed-off hold is `("close", token)`: the planner keeps every existing
  `("release", token)` expectation untouched.
- No `#` comments, contract-only docstrings, no test that reaches a private name (`_engine` disappears; tests use
  `recorded` and `engine`).
