# 03.5.7.1 runs: the detached runs — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Let a fresh card, story, milestone or board run hand its engine to a detached child: the lease hand-off on `RunRecords`, the port `RunDetacher` and its fake, a public recorded stage and engine on `CardRunService`, `HandOffService`, `DetachRunService`, `DetachBoardService`, three pure rules, `StartRun.detach` answered as `RunDetached` by `RunsController.run`, and the test-map rows this moves.

**Architecture:** Everything lives in the `runs` module. Stage 1 (preflight) and stage 2 (the recorded, leased stage) run in the caller; inside the hold the run's log is opened and the lease handed off, then `HandOffService` detaches a child through the new port `RunDetacher`, points the lease at the child's pid and lets it go. The child adopts the lease, runs the very engine that recorded the run, and writes an `ok`/`error` report whose text is a pure rule. The controller gains one branch for `cmd.detach`.

**Tech Stack:** Python 3.12+, asyncio, pytest, ruff, `xarch` (the architecture checker), `uv`.

**Spec:** `docs/superpowers/specs/03-5-7-1-runs-the-bfe79a91.md` (reproduced verbatim below the `---`).

## Global Constraints

- No `#` comments in `unlit/` or `tests/`; tool directives (`# noqa`, `# type: ignore`, `# pragma:`) stay. The `xarch` guard `no-comments` enforces it.
- Docstrings state the contract only (what a caller can rely on), not history, implementation or a comparison with `am`.
- Run `uv run xarch where <path>` before creating any file; the paths below are the ones it answered for.
- Never edit `tests/scenario/` or the `am` pin (`/home/mtts/Code/agent-manager-pin`, commit `74cc2a0`).
- Never loosen the profile, a guard, a gate or an existing test. Every existing test of `test_card_run_service.py` stays as it is and green.
- No test asserts on the wall clock; the clock is injected (`FakeClock`).
- Gates, all green at the end of every task: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`.
- Run long tests under `timeout` (for example `timeout 900 uv run pytest -q`).
- The envelope `{"ok": true, "data"}` / `{"ok": false, "error": {"type", "message"}}` is frozen; the engine speaks as `unlit`.
- No change to `harness`, `runstore`, `workflow`, `board`, `kernel`, `unlit/bootstrap/` or `tests/scenario/`.
- Process safety: never `pkill`/`killall`/`kill` by pattern; stop a stuck test with `timeout` or the PID you recorded.

## Review Focus

1. A detach that fails after the lease was handed off must never leave the claims and the lease held: a refused `detach` releases through `release_handed_off`, a failed holder update aborts the child first, and nothing is let go. Pinned by Task 4's `HO::test_a_refused_detach_releases_the_handed_off_lease_and_raises` and `HO::test_a_failed_holder_update_aborts_the_child_and_releases`, Task 5's `DX::test_a_failed_detach_releases_the_claims_and_lease`, and Task 7's `RN::test_a_refused_detach_propagates_from_run`.
2. A run log that cannot be opened inside the recorded stage must release through the hold (`release`, not `close`): the open comes before `hand_off`. Pinned by Task 5's `DX::test_a_run_log_that_cannot_be_opened_releases_through_the_recorded_stage`.
3. A refusal with `detach` is exactly the refusal without it, and nothing is opened or detached: every preflight refusal, a claim, a live lease, a down board, a busy repository, a failed fetch. Pinned by Task 7's `RN::test_a_refusal_is_the_same_with_or_without_detach` (16 rows, one new: `a card another run claims`) and Task 5's / Task 6's refusal tables.
4. The child writes a report only for a refusal-class error and lets a bug propagate with no report, the lease released on every exit, and a refused adopt runs no engine. Pinned by Task 4's `HO::test_the_child_reports_a_reported_error_under_the_lease_and_returns`, `HO::test_a_crashing_child_writes_no_report_and_still_releases`, `HO::test_a_refused_adopt_runs_no_engine_and_writes_no_report`, `HO::test_a_refused_report_write_propagates_and_still_releases`, and Task 6's `DB::test_an_unreported_board_engine_error_writes_no_report`.
5. A detached milestone or story run starts no event loop in the caller (a command may already be inside one), while the child's engine does run in its own. Pinned by Task 5's `DX::test_a_detached_milestone_run_records_and_leases_the_plan_and_drives_nothing_here` (it calls `milestone` inside `asyncio.run`) and `DX::test_the_detached_story_child_drives_only_the_story_and_reports_no_integrate`.

## Notes for the executor (read once)

- This plan was dry-run before it was written: every file below was created in this worktree, the end state was
  checked with all three gates (11754 tests passed, `ruff` clean, `xarch check --strict` `OK: no violations`), then
  everything was reverted. The code and the expected values are the ones that ran.
- Placement (from `uv run xarch where`): `application/logic/` is pure (the unit tier, `tests/modules/runs/application/logic/`);
  `domain/` may import only its own domain and `kernel/`; `application/ports/` is a `Protocol`, its fake in `tests/fakes/`,
  its test the integration tier in `tests/modules/runs/application/ports/`; `application/services/` may import only
  `runs`' own services, logic, domain, ports and contract and `kernel/`, its tests the integration tier in
  `tests/modules/runs/application/services/`.
- The shared rig is `tests/modules/runs/application/services/story_rig.py`. Extend it; do not copy it. Its
  `FakeRunRecords`, `FakeWorkflowSteps`, `FakeSubtaskDriver` and (from Task 5) `FakeRunDetacher` share one `journal`.
- Deviations from the spec's letter, each found while dry-running:
  1. **No `HarnessRunDetacher` and no `HD` test.** The adapter imports `unlit.modules.harness.contract`, which closes
     the module cycle `runs → harness → runstore → runs`; `xarch check --strict` refuses it (`cycles`: "modules/harness,
     modules/runs and modules/runstore import each other in a cycle"). This is the cycle of `test_runs.md` Finding 4,
     which already keeps every other `runs` adapter over another module's controller unbuilt (`test_comments.md`
     Finding 4 names `harness` explicitly). The guard may not be loosened, so the adapter is recorded as
     `test_orchestrate.md` Finding 49, closed by card `67fd98f3` (the composition root, as Findings 41 and 43 are).
     The port and its fake still land, and every service is proved over the fake.
  2. **The port lands with its first user.** `RunDetacher` alone fails `xarch check --strict` (`dead-code`: "a port that
     nothing else in the app names"), so the port, its fake, `RD` and `HandOffService` with `HO` are one task (Task 4).
  3. **Abbreviations.** `test_orchestrate.md` already uses `DR` (`domain/test_resume.py`) and `RT`
     (`logic/test_resume_report.py`). The detach run service's tests are `DX`, the report text's `TX`; `HO`, `DB`, `BS`,
     `RE`, `RD`, `DT`, `KR`, `AF` are free there. `test_cli.md` already names `test_run_records.py` `PR` (the spec's
     `RP`), so its rows say `PR::`.
  4. **The fresh milestone checks are one rule.** The spec allows moving them into one function both services call: it
     is `application/logic/assert_fresh_milestone_run.py` (`AF`), and `MilestoneRunService.run` calls it with no change
     in behaviour (its `test_a_fresh_run_with_bad_arguments_is_refused_before_anything` stays green).
  5. **`RUN` gains a card claim row** (`a card another run claims`), as the spec asks when `RUN` has none.
  6. **The detach refusal table is a literal list of `RUN` row ids.** `xarch`'s `scenario-coverage` guard refuses a
     parametrize table it cannot read ("the rows of the table cannot be read"), a comprehension over `RUN` included, so
     `test_a_refusal_is_the_same_with_or_without_detach` is parametrized over the ids and looks each row up in `RUN`.
  7. **README counts.** `test_cli.md`'s milestone-5 row counts the rows milestone-5 cards mapped. This card maps ten
     rows that were `left` from milestone 2 (`t:14498`, `t:14537`, `t:14559`, `t:14580`, `t:15651`, `t:15691`,
     `t:15709`, `t:15741`, `t:15761`, `t:15788`), re-maps `t:15597` (`left`, milestone-2 row, now naming this card's
     tests), and turns `t:13966`, `t:13993`, `t:17678` (counted `left` by `0a562e16`) `reshaped`: 58 → 69 tests, 45 →
     58 mapped, 13 → 11 left, 22 added. The fifteen rows only re-noted `card 03.5.8.5` are not counted.
     `test_orchestrate.md`: 17 `left` → `reshaped` (337 → 354 mapped, 39 → 22 left) and 31 `## Added` rows (191 → 222).
  8. The `HO` rig is a small local class in `test_hand_off_service.py` (the service needs only the two fakes); the `DX`
     and `DB` tests use the shared rig.
- Task 7 must be committed whole: the contract, the controller and `test_run.py` change together (the controller's
  constructor gains two arguments that `test_run.py`'s `controller(rig)` passes).
- The two scripts of Task 8 are run from the repository root and not committed.
- "Append" means after the file's last line with two blank lines before the new top-level code, as everywhere in
  these files; `ruff check` then passes as shown.

---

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

## File structure

Created:

| File | Responsibility |
|---|---|
| `unlit/modules/runs/domain/detach.py` | `RunFiles`, `Child`: the values the port answers |
| `unlit/modules/runs/application/logic/board_stem.py` | the board run's file stem |
| `unlit/modules/runs/application/logic/report_text.py` | `ok_report`, `error_report`: the report's text |
| `unlit/modules/runs/application/logic/reported_errors.py` | `REPORTED_ERRORS`: the errors a child reports |
| `unlit/modules/runs/application/logic/assert_fresh_milestone_run.py` | the fresh milestone run's two argument checks |
| `unlit/modules/runs/application/ports/run_detacher.py` | the port `RunDetacher` |
| `unlit/modules/runs/application/services/hand_off_service.py` | `HandOffService`: the hand-off and the child |
| `unlit/modules/runs/application/services/detach_run_service.py` | `DetachRunService`: card, story, milestone |
| `unlit/modules/runs/application/services/detach_board_service.py` | `DetachBoardService`: the board |
| `tests/fakes/fake_run_detacher.py` | `FakeRunDetacher` |
| `tests/modules/runs/domain/test_detach.py` | `DT` |
| `tests/modules/runs/application/logic/test_board_stem.py` | `BS` |
| `tests/modules/runs/application/logic/test_report_text.py` | `TX` |
| `tests/modules/runs/application/logic/test_reported_errors.py` | `RE` |
| `tests/modules/runs/application/logic/test_assert_fresh_milestone_run.py` | `AF` |
| `tests/modules/runs/application/ports/test_run_detacher.py` | `RD` |
| `tests/modules/runs/application/services/test_hand_off_service.py` | `HO` |
| `tests/modules/runs/application/services/test_detach_run_service.py` | `DX` |
| `tests/modules/runs/application/services/test_detach_board_service.py` | `DB` |

Modified: `runs/domain/errors.py` (two errors), `runs/application/ports/run_records.py` (four methods),
`runs/application/services/card_run_service.py` (the split), `runs/application/services/milestone_run_service.py` (calls
the moved checks), `runs/contract/commands.py`, `runs/contract/results.py`, `runs/contract/__init__.py`,
`runs/application/controller.py`; `tests/fakes/fake_run_records.py`, `story_rig.py`, `test_run_records.py`,
`test_card_run_service.py`, `test_errors.py`, `test_run.py`, `contract/test_commands.py`, `contract/test_results.py`;
the test map and `docs/project/engine-deviations.md`.

---

### Task 1: The domain values, the two errors and the three pure rules

**Files:**
- Create: `unlit/modules/runs/domain/detach.py`, `unlit/modules/runs/application/logic/board_stem.py`,
  `unlit/modules/runs/application/logic/report_text.py`, `unlit/modules/runs/application/logic/reported_errors.py`
- Modify: `unlit/modules/runs/domain/errors.py` (append two classes)
- Test: `tests/modules/runs/domain/test_detach.py`, `tests/modules/runs/application/logic/test_board_stem.py`,
  `tests/modules/runs/application/logic/test_report_text.py`, `tests/modules/runs/application/logic/test_reported_errors.py`,
  `tests/modules/runs/domain/test_errors.py` (extend)

**Interfaces:**
- Consumes: `unlit.kernel.logic.project_digest.project_digest(resolved_root: Path) -> str`;
  `unlit.modules.runs.application.logic.run_id.RUN_ID_TIME_FORMAT`; the existing `runs` errors.
- Produces:
  - `RunFiles(log: Path, report: Path)` and `Child(pid: int, go: Callable[[], None], abort: Callable[[], None])`, frozen dataclasses in `unlit.modules.runs.domain.detach`.
  - `BoardLogExistsError(ValueError)`, `__init__(self, log: Path)`, attribute `log`; `DetachRefusedError(RuntimeError)`, `__init__(self, kind: str, message: str)`, attributes `kind`, `message`, `str` `"<kind>: <message>"` — both in `unlit.modules.runs.domain.errors`.
  - `board_stem(now: datetime, root: Path) -> str`; `ok_report(payload: Mapping[str, Any]) -> str`; `error_report(error: BaseException) -> str`; `REPORTED_ERRORS: tuple[type[Exception], ...]`.

- [ ] **Step 1: Write the failing tests**

Create `tests/modules/runs/domain/test_detach.py`:

```python
import dataclasses
from pathlib import Path

import pytest

from unlit.modules.runs.domain.detach import Child, RunFiles


def go() -> None:
    return None


def abort() -> None:
    return None


@pytest.mark.parametrize("make, field", [
    pytest.param(lambda: RunFiles(Path("/data/run.log"), Path("/data/report.json")), "log", id="run-files"),
    pytest.param(lambda: Child(4242, go, abort), "pid", id="child"),
])
def test_a_detach_value_is_equal_by_value_and_frozen(make, field):
    value = make()

    assert value == make()
    with pytest.raises(dataclasses.FrozenInstanceError):
        setattr(value, field, None)


def test_detach_values_differ_by_any_field():
    files = RunFiles(Path("/data/run.log"), Path("/data/report.json"))
    child = Child(4242, go, abort)

    assert [
        files != dataclasses.replace(files, log=Path("/data/other.log")),
        files != dataclasses.replace(files, report=Path("/data/other.json")),
        child != dataclasses.replace(child, pid=4243),
        child != dataclasses.replace(child, go=abort),
        child != dataclasses.replace(child, abort=go),
    ] == [True] * 5
```

Create `tests/modules/runs/application/logic/test_board_stem.py`:

```python
from datetime import UTC, datetime
from pathlib import Path

from unlit.kernel.logic.project_digest import project_digest
from unlit.modules.runs.application.logic.board_stem import board_stem

NOW = datetime(2026, 9, 30, 12, 34, 56, tzinfo=UTC)
ROOT = Path("/w/repo")


def test_the_stem_is_the_run_id_time_a_dash_and_the_roots_project_digest():
    assert board_stem(NOW, ROOT) == f"20260930T123456Z-{project_digest(ROOT)}"


def test_two_roots_or_two_seconds_give_two_stems():
    later = datetime(2026, 9, 30, 12, 34, 57, tzinfo=UTC)

    assert len({board_stem(NOW, ROOT), board_stem(NOW, Path("/w/other")), board_stem(later, ROOT)}) == 3
```

Create `tests/modules/runs/application/logic/test_report_text.py`:

```python
from datetime import UTC, datetime
from pathlib import Path

import pytest

from unlit.modules.runs.application.logic.report_text import error_report, ok_report
from unlit.modules.runs.domain.claims import ClaimHolder
from unlit.modules.runs.domain.errors import ClaimedError

NOW = datetime(2026, 9, 30, 8, 0, 30, tzinfo=UTC)


def test_an_ok_report_is_one_line_of_sorted_json_with_a_path_as_its_text():
    assert ok_report({"b": 1, "a": Path("/x")}) == '{"data":{"a":"/x","b":1},"ok":true}'


@pytest.mark.parametrize("error, text", [
    pytest.param(ValueError("x"), '{"error":{"message":"x","type":"ValueError"},"ok":false}', id="a-builtin-error"),
    pytest.param(
        ClaimedError(ClaimHolder(key="card:c1", run_id="r2", pid=7, host="box", heartbeat_at=NOW), NOW),
        '{"error":{"message":"card c1 is being driven by run r2 (pid 7 on box, heartbeat 0s ago); wait for it, or'
        ' `unlit pause r2`","type":"ClaimedError"},"ok":false}',
        id="a-runs-error",
    ),
])
def test_an_error_report_names_the_errors_own_class_and_its_text(error, text):
    assert error_report(error) == text
```

Create `tests/modules/runs/application/logic/test_reported_errors.py`:

```python
import pytest

from unlit.modules.runs.application.logic.reported_errors import REPORTED_ERRORS
from unlit.modules.runs.domain.errors import (
    BoardError,
    BoardLogExistsError,
    CensusOrderError,
    CheckpointMismatchError,
    ClaimedError,
    DependencyCycleError,
    DetachRefusedError,
    MilestoneBlockersError,
    MilestoneNotFoundError,
    ParentlessCardError,
    RecordsRefusedError,
    RepositoryBusyError,
    RunIsLiveError,
    StoryBlockedError,
    StoryNotFoundError,
    SubtaskWalkError,
    WorkflowStepError,
)


@pytest.mark.parametrize("error, reported", [
    pytest.param(StoryNotFoundError, True, id="an unknown story"),
    pytest.param(StoryBlockedError, True, id="a blocked story"),
    pytest.param(MilestoneNotFoundError, True, id="an unknown milestone"),
    pytest.param(CensusOrderError, True, id="unordered siblings"),
    pytest.param(DependencyCycleError, True, id="a blocker cycle"),
    pytest.param(MilestoneBlockersError, True, id="too many blockers"),
    pytest.param(BoardLogExistsError, True, id="an existing board log"),
    pytest.param(ValueError, True, id="a refused input"),
    pytest.param(ParentlessCardError, True, id="a parentless card"),
    pytest.param(ClaimedError, True, id="a claim"),
    pytest.param(RunIsLiveError, True, id="a live run"),
    pytest.param(BoardError, True, id="a board failure"),
    pytest.param(RecordsRefusedError, True, id="a refused store"),
    pytest.param(RepositoryBusyError, True, id="a busy repository"),
    pytest.param(WorkflowStepError, True, id="a failed step"),
    pytest.param(SubtaskWalkError, True, id="a failed walk"),
    pytest.param(CheckpointMismatchError, True, id="a mismatched checkpoint"),
    pytest.param(RuntimeError, False, id="a bug"),
    pytest.param(DetachRefusedError, False, id="a refused detach"),
    pytest.param(KeyboardInterrupt, False, id="an interrupt"),
])
def test_reported_errors(error, reported):
    assert issubclass(error, REPORTED_ERRORS) is reported
```

In `tests/modules/runs/domain/test_errors.py`, add `BoardLogExistsError,` after `BoardLockError,` and
`DetachRefusedError,` after `DependencyCycleError,` in the `from unlit.modules.runs.domain.errors import (...)` list, and
append at the end of the file:

```python
def test_an_existing_board_log_is_a_value_error_naming_the_log():
    log = Path("/data/boards/20260930T080030Z-abc.log")

    error = BoardLogExistsError(log)

    assert (str(error), error.log, isinstance(error, ValueError)) == (
        "board log /data/boards/20260930T080030Z-abc.log already exists: another board run on this repository was"
        " detached in the same second; run the command again",
        log,
        True,
    )


def test_a_refused_detach_keeps_its_kind_and_message():
    error = DetachRefusedError("PermissionError", "[Errno 13] Permission denied")

    assert (str(error), error.kind, error.message, isinstance(error, RuntimeError), isinstance(error, ValueError)) == (
        "PermissionError: [Errno 13] Permission denied", "PermissionError", "[Errno 13] Permission denied", True, False,
    )
```

- [ ] **Step 2: Run them to see them fail**

Run: `timeout 300 uv run pytest -q tests/modules/runs/domain/test_detach.py tests/modules/runs/domain/test_errors.py tests/modules/runs/application/logic/test_board_stem.py tests/modules/runs/application/logic/test_report_text.py tests/modules/runs/application/logic/test_reported_errors.py`
Expected: collection errors, `ModuleNotFoundError: No module named 'unlit.modules.runs.domain.detach'` and
`ImportError: cannot import name 'BoardLogExistsError'` (and the same for the three logic modules).

- [ ] **Step 3: Write the code**

Create `unlit/modules/runs/domain/detach.py`:

```python
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class RunFiles:
    """A detached run's files: `log`, which exists, and `report`, named and not yet written. Equal by value."""

    log: Path
    report: Path


@dataclass(frozen=True)
class Child:
    """A child process that exists and has not run its body: `pid` is its process id; the caller calls exactly one of
    `go` (run the body) and `abort` (exit without running it), once. Equal by value."""

    pid: int
    go: Callable[[], None]
    abort: Callable[[], None]
```

Append to `unlit/modules/runs/domain/errors.py` (it already imports `Path`):

```python
class BoardLogExistsError(ValueError):
    """The log of a detached board run already exists at `log`, left as it was: another board run of this repository
    was detached in the same second. The message names `log` and says to run the command again."""

    def __init__(self, log: Path) -> None:
        self.log = log
        super().__init__(
            f"board log {log} already exists: another board run on this repository was detached in the same second;"
            " run the command again"
        )


class DetachRefusedError(RuntimeError):
    """A detached run's files or child could not be had, and nothing was spawned: `kind` is the refusal's name as
    `harness` reports it, `message` says why; `str(error)` is `f"{kind}: {message}"`."""

    def __init__(self, kind: str, message: str) -> None:
        self.kind = kind
        self.message = message
        super().__init__(f"{kind}: {message}")
```

Create `unlit/modules/runs/application/logic/board_stem.py`:

```python
from datetime import datetime
from pathlib import Path

from unlit.kernel.logic.project_digest import project_digest
from unlit.modules.runs.application.logic.run_id import RUN_ID_TIME_FORMAT


def board_stem(now: datetime, root: Path) -> str:
    """The file stem of a detached board run of the repository at `root`, an already resolved path, started at `now`:
    `<now as RUN_ID_TIME_FORMAT>-<project_digest(root)>`, `now` used as given."""
    return f"{now.strftime(RUN_ID_TIME_FORMAT)}-{project_digest(root)}"
```

Create `unlit/modules/runs/application/logic/report_text.py`:

```python
import json
from collections.abc import Mapping
from typing import Any


def ok_report(payload: Mapping[str, Any]) -> str:
    """The text of `{"ok": true, "data": payload}`: one line of JSON, keys sorted, no spaces, a value JSON cannot hold
    written as its `str()`."""
    return _render({"ok": True, "data": dict(payload)})


def error_report(error: BaseException) -> str:
    """The text of `{"ok": false, "error": {"type": <the error's class name>, "message": str(error)}}`, rendered as
    `ok_report` renders."""
    return _render({"ok": False, "error": {"type": type(error).__name__, "message": str(error)}})


def _render(envelope: dict[str, Any]) -> str:
    return json.dumps(envelope, separators=(",", ":"), sort_keys=True, default=str)
```

Create `unlit/modules/runs/application/logic/reported_errors.py`:

```python
from unlit.modules.runs.domain.errors import (
    BoardError,
    CheckpointMismatchError,
    ClaimedError,
    ParentlessCardError,
    RecordsRefusedError,
    RunIsLiveError,
    SubtaskWalkError,
    WorkflowStepError,
)

REPORTED_ERRORS: tuple[type[Exception], ...] = (
    ValueError,
    ParentlessCardError,
    ClaimedError,
    RunIsLiveError,
    BoardError,
    RecordsRefusedError,
    WorkflowStepError,
    SubtaskWalkError,
    CheckpointMismatchError,
)
"""The errors a fresh run raises as refusals, not bugs: a detached child reports each as an error report. Every other
exception is not reported."""
```

- [ ] **Step 4: Run the tests and the gates**

Run: `timeout 300 uv run pytest -q tests/modules/runs/domain/test_detach.py tests/modules/runs/domain/test_errors.py tests/modules/runs/application/logic/test_board_stem.py tests/modules/runs/application/logic/test_report_text.py tests/modules/runs/application/logic/test_reported_errors.py`
Expected: PASS (68 tests).
Run: `uv run ruff check && timeout 600 uv run xarch check --strict`
Expected: `All checks passed!` and `OK: no violations`.

- [ ] **Step 5: Commit**

```bash
git add unlit/modules/runs/domain/detach.py unlit/modules/runs/domain/errors.py unlit/modules/runs/application/logic/board_stem.py unlit/modules/runs/application/logic/report_text.py unlit/modules/runs/application/logic/reported_errors.py tests/modules/runs/domain/test_detach.py tests/modules/runs/domain/test_errors.py tests/modules/runs/application/logic/test_board_stem.py tests/modules/runs/application/logic/test_report_text.py tests/modules/runs/application/logic/test_reported_errors.py
git commit -m "feat(runs): the detach values and errors, the board stem, the report text and the reported errors"
```

---

### Task 2: `RunRecords` gains the lease hand-off

**Files:**
- Modify: `unlit/modules/runs/application/ports/run_records.py` (the `hold` docstring; four methods after `hold`)
- Modify: `tests/fakes/fake_run_records.py`
- Test: `tests/modules/runs/application/ports/test_run_records.py` (extend)

**Interfaces:**
- Consumes: nothing new.
- Produces (on `RunRecords` and `FakeRunRecords`): `hand_off(token: str) -> None`;
  `adopt(run_id: str, token: str) -> AbstractContextManager[None]`; `set_holder(run_id: str, token: str, pid: int) -> None`;
  `release_handed_off(run_id: str, token: str) -> None`. `FakeRunRecords(..., adopt_refusal: Exception | None = None,
  holder_refusal: Exception | None = None)`. Journal entries: `("hand_off", token)`, `("close", token)` (the exit of a
  handed-off hold, in place of `("release", token)`), `("adopt", run_id, token)` then `("release", token)` on the adopted
  block's exit, `("set_holder", run_id, token, pid)`, `("release_handed_off", run_id, token)`.

- [ ] **Step 1: Write the failing tests**

Append to `tests/modules/runs/application/ports/test_run_records.py`:

```python
def test_a_handed_off_hold_closes_on_exit_and_releases_nothing():
    fake = FakeRunRecords(token="t-7")
    port: RunRecords = fake

    with port.hold("r1", ["card:a"]) as token:
        port.hand_off(token)

    assert fake.journal == [("hold", "r1", ("card:a",)), ("hand_off", "t-7"), ("close", "t-7")]


@pytest.mark.parametrize("raised", [
    pytest.param(None, id="clean"),
    pytest.param(RuntimeError("the engine crashed"), id="exception"),
])
def test_an_adopted_lease_is_released_on_every_exit(raised):
    fake = FakeRunRecords()
    port: RunRecords = fake
    seen: list[object] = []

    def body() -> None:
        with port.adopt("r1", "t-7") as adopted:
            seen.append(adopted)
            if raised is not None:
                raise raised

    if raised is None:
        body()
    else:
        with pytest.raises(RuntimeError) as caught:
            body()
        assert caught.value is raised
    assert (seen, fake.journal) == ([None], [("adopt", "r1", "t-7"), ("release", "t-7")])


def test_a_refused_adopt_raises_and_releases_nothing():
    refusal = RuntimeError("the lease is no longer under t-7")
    fake = FakeRunRecords(adopt_refusal=refusal)
    port: RunRecords = fake
    entered: list[object] = []

    with pytest.raises(RuntimeError) as caught, port.adopt("r1", "t-7") as adopted:
        entered.append(adopted)

    assert (caught.value, entered, fake.journal) == (refusal, [], [("adopt", "r1", "t-7")])


def test_set_holder_is_journalled_and_raises_its_refusal():
    refusal = RuntimeError("database is locked")
    quiet = FakeRunRecords()
    refusing = FakeRunRecords(holder_refusal=refusal)

    quiet.set_holder("r1", "t-7", 4242)
    with pytest.raises(RuntimeError) as caught:
        refusing.set_holder("r1", "t-7", 4242)

    assert (quiet.journal, refusing.journal, caught.value) == (
        [("set_holder", "r1", "t-7", 4242)], [("set_holder", "r1", "t-7", 4242)], refusal,
    )


def test_release_handed_off_is_journalled():
    fake = FakeRunRecords()
    port: RunRecords = fake

    port.release_handed_off("r1", "t-7")

    assert fake.journal == [("release_handed_off", "r1", "t-7")]
```

- [ ] **Step 2: Run them to see them fail**

Run: `timeout 300 uv run pytest -q tests/modules/runs/application/ports/test_run_records.py`
Expected: 6 failures, `AttributeError: 'FakeRunRecords' object has no attribute 'hand_off'` (and `adopt`,
`set_holder`, `release_handed_off`), and `TypeError: ... unexpected keyword argument 'adopt_refusal'`.

- [ ] **Step 3: Write the port and the fake**

In `unlit/modules/runs/application/ports/run_records.py`, replace the end of `hold`'s docstring and its body:

```python
        moves while the block runs. On every exit, an exception or a `BaseException` included, the claims and then the
        lease are released, then the records are closed. Refusals are raised on entry, before anything is written or
        held: `LeaseHeldError` when another live process holds the run's lease, `ClaimHeldError` for the first claim, in
        the order given, that another run's live lease holds.
        """
        ...
```

with:

```python
        moves while the block runs. On every exit, an exception or a `BaseException` included, the claims and then the
        lease are released, then the records are closed, unless the lease is handed off inside the block (`hand_off`),
        when the exit releases nothing and only closes the records. Refusals are raised on entry, before anything is
        written or held: `LeaseHeldError` when another live process holds the run's lease, `ClaimHeldError` for the
        first claim, in the order given, that another run's live lease holds.
        """
        ...

    def hand_off(self, token: str) -> None:
        """Hand the lease `token` off, called inside the `hold` that yielded it: from then on the hold's exit releases
        nothing, the claims and the lease stay under `token`, the heartbeat stops at once, and on exit the records are
        only closed. Writes nothing else."""
        ...

    def adopt(self, run_id: str, token: str) -> AbstractContextManager[None]:
        """Open the records of the run `run_id` for writing and take over the lease `token` it already holds, with no
        new lease and no claim taken.

        Every write made through these records inside the block is that run's and is fenced by `token`; the heartbeat
        moves while the block runs. On every exit, an exception or a `BaseException` included, the claims and then the
        lease are released, then the records are closed. A lease that is no longer under `token` is refused on entry,
        raised as the records raise it, with nothing written, held or released.
        """
        ...

    def set_holder(self, run_id: str, token: str, pid: int) -> None:
        """Record the process `pid` on this host as the holder of the lease `token` of the run `run_id`, over records
        opened and closed for this one call. Any error raises as it is."""
        ...

    def release_handed_off(self, run_id: str, token: str) -> None:
        """Release the claims and then the lease `token` of the run `run_id`, over records opened and closed for this
        one call. The lease is released even when releasing the claims raises; then that error raises."""
        ...
```

Replace `tests/fakes/fake_run_records.py` whole with:

```python
from collections.abc import Awaitable, Callable, Iterable, Iterator, Mapping, Sequence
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
    its result; an exception of `work` propagates with `("closed", token)` not appended. `controlled_async` does the
    same, awaiting `work` in place of calling it, and writes the same journal entries. `took_over(token)` answers
    `displaced`, the `took_over` given (`None` by default), whatever the token, and appends nothing.

    `hand_off(token)` appends `("hand_off", token)`; the `hold` block it was called in then appends `("close", token)`
    on exit in place of `("release", token)`. Entering `adopt(run_id, token)` appends `("adopt", run_id, token)`; when
    `adopt_refusal` is set it raises it, appending nothing more; otherwise it yields `None` and on every exit appends
    `("release", token)`. `set_holder(run_id, token, pid)` appends `("set_holder", run_id, token, pid)`, then raises
    `holder_refusal` when set. `release_handed_off(run_id, token)` appends `("release_handed_off", run_id, token)`.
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
        took_over: LeaseHolder | None = None,
        adopt_refusal: Exception | None = None,
        holder_refusal: Exception | None = None,
    ) -> None:
        self.journal: list[tuple] = journal if journal is not None else []
        self.runs: dict[str, Run] = dict(runs or {})
        self.checkpoints: tuple[RunCheckpoint, ...] = tuple(checkpoints)
        self.claims: tuple[ClaimHolder, ...] = tuple(claims)
        self.open_checkpoints: dict[tuple[str, str], RunCheckpoint | Exception] = dict(open_checkpoints or {})
        self.token = token
        self.refusal = refusal
        self.controls: tuple[Command, ...] = tuple(controls)
        self.displaced = took_over
        self.adopt_refusal = adopt_refusal
        self.holder_refusal = holder_refusal
        self.handed: set[str] = set()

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
            if self.token in self.handed:
                self.handed.discard(self.token)
                self.journal.append(("close", self.token))
            else:
                self.journal.append(("release", self.token))

    def hand_off(self, token: str) -> None:
        self.journal.append(("hand_off", token))
        self.handed.add(token)

    def adopt(self, run_id: str, token: str) -> AbstractContextManager[None]:
        return self.adopted(run_id, token)

    @contextmanager
    def adopted(self, run_id: str, token: str) -> Iterator[None]:
        self.journal.append(("adopt", run_id, token))
        if self.adopt_refusal is not None:
            raise self.adopt_refusal
        try:
            yield None
        finally:
            self.journal.append(("release", token))

    def set_holder(self, run_id: str, token: str, pid: int) -> None:
        self.journal.append(("set_holder", run_id, token, pid))
        if self.holder_refusal is not None:
            raise self.holder_refusal

    def release_handed_off(self, run_id: str, token: str) -> None:
        self.journal.append(("release_handed_off", run_id, token))

    def took_over(self, token: str) -> LeaseHolder | None:
        return self.displaced

    def controlled[T](self, work: Callable[[], T], *, token: str, stop: StopSignal) -> T:
        self.journal.append(("controlled", token))
        for command in self.controls:
            stop.request(command)
        answer = work()
        self.journal.append(("closed", token))
        return answer

    async def controlled_async[T](self, work: Awaitable[T], *, token: str, stop: StopSignal) -> T:
        self.journal.append(("controlled", token))
        for command in self.controls:
            stop.request(command)
        answer = await work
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

(Only the docstring's last paragraph, the two constructor arguments, `self.adopt_refusal`, `self.holder_refusal`,
`self.handed`, the `finally` of `held` and the five methods after it are new; every existing behaviour is unchanged.)

- [ ] **Step 4: Run the tests and the gates**

Run: `timeout 300 uv run pytest -q tests/modules/runs/application/ports/test_run_records.py tests/modules/runs`
Expected: PASS (25 tests in `test_run_records.py`; every `runs` test green: no existing journal changes).
Run: `uv run ruff check && timeout 600 uv run xarch check --strict`
Expected: `All checks passed!` and `OK: no violations`.

- [ ] **Step 5: Commit**

```bash
git add unlit/modules/runs/application/ports/run_records.py tests/fakes/fake_run_records.py tests/modules/runs/application/ports/test_run_records.py
git commit -m "feat(runs): RunRecords hands a lease off, adopts it, sets its holder and releases it handed off"
```

---

### Task 3: `CardRunService` split into `recorded` and `engine`

**Files:**
- Modify: `unlit/modules/runs/application/services/card_run_service.py`
- Test: `tests/modules/runs/application/services/test_card_run_service.py` (extend; every existing test unchanged)

**Interfaces:**
- Consumes: `CardPreflightService.preflight(...) -> CardPreflight`; `RunRecords.hold`.
- Produces: `CardRunService.recorded(pre: CardPreflight) -> AbstractContextManager[str]` (a `contextmanager`; yields the
  lease token after the hold and the three `started` rows); `CardRunService.engine(pre: CardPreflight, token: str, *,
  commands: Sequence[str] = (), allow_no_verification: bool = False) -> dict[str, Any]`. `run` is unchanged in behaviour;
  `_engine` is gone.

- [ ] **Step 1: Write the failing tests**

In `tests/modules/runs/application/services/test_card_run_service.py`, add the imports
`from unlit.modules.runs.application.services.card_preflight_service import CardPreflightService` (before the
`card_run_service` import) and `from unlit.modules.runs.domain.preflight import CardPreflight` (after the
`domain.models` import), then append:

```python
def a_preflight(rig: Rig, **overrides: Any) -> CardPreflight:
    return CardPreflightService(rig.records, rig.board, rig.clock).preflight(
        SUBTASK, root=ROOT, branch_prefix=PREFIX, base_branch="main", **overrides,
    )


def test_recorded_holds_then_records_started_and_yields_the_token():
    rig = a_rig()
    pre = a_preflight(rig)

    with rig.service().recorded(pre) as token:
        inside = list(rig.records.journal)

    branch = rig.branch()
    assert (token, inside, rig.records.journal[len(inside):], rig.built) == (
        TOKEN,
        [
            ("hold", RUN_ID, (CLAIM,)),
            ("record_run", started_run()),
            ("record_story", started_story(branch)),
            ("record_subtask", STORY, started_subtask(branch)),
        ],
        [("release", TOKEN)],
        [],
    )


def test_engine_inside_recorded_answers_what_run_answers():
    through_run, split = a_rig(), a_rig()

    answer = through_run.run(commands=("pytest",), allow_no_verification=True)
    service = split.service()
    pre = a_preflight(split, commands=("pytest",), allow_no_verification=True)
    with service.recorded(pre) as token:
        payload = service.engine(pre, token, commands=("pytest",), allow_no_verification=True)

    run_journal, split_journal = through_run.records.journal, split.records.journal
    assert (payload, len(split_journal), split.outcome(), split.posts()) == (
        answer, len(run_journal), through_run.outcome(), through_run.posts(),
    )
    assert [entry for entry in split_journal if entry[0] != "drive"] == [
        entry for entry in run_journal if entry[0] != "drive"
    ]
```

- [ ] **Step 2: Run them to see them fail**

Run: `timeout 300 uv run pytest -q tests/modules/runs/application/services/test_card_run_service.py`
Expected: 2 failures, `AttributeError: 'CardRunService' object has no attribute 'recorded'`.

- [ ] **Step 3: Split the service**

Replace `unlit/modules/runs/application/services/card_run_service.py` whole with:

```python
from collections.abc import Callable, Iterator, Mapping, Sequence
from contextlib import ExitStack, contextmanager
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
        with self.recorded(pre) as token:
            return self.engine(pre, token, commands=commands, allow_no_verification=allow_no_verification)

    @contextmanager
    def recorded(self, pre: CardPreflight) -> Iterator[str]:
        """Hold the run's lease with `pre.claims`, record the run, story and subtask rows `started`, and yield the
        lease's token.

        A lease another live process holds is `RunIsLiveError`, a claim another run took since the preflight is
        `ClaimedError`, each raised on entry from the records' refusal and chained from it, with nothing written. On
        every exit the hold exits as `RunRecords.hold` says, and an exception raised in the block propagates unchanged;
        the `started` rows stay.
        """
        with ExitStack() as stack:
            try:
                token = stack.enter_context(self._records.hold(pre.run_id, pre.claims))
            except LeaseHeldError as error:
                raise RunIsLiveError(error.holder, self._clock.now()) from error
            except ClaimHeldError as error:
                raise ClaimedError(error.holder, self._clock.now()) from error
            self._records.record_run(pre.run_record)
            self._records.record_story(pre.story)
            self._records.record_subtask(pre.story.card_id, pre.subtask)
            yield token

    def engine(
        self,
        pre: CardPreflight,
        token: str,
        *,
        commands: Sequence[str] = (),
        allow_no_verification: bool = False,
    ) -> dict[str, Any]:
        """Drive the card of `pre` once under live control and answer the run's payload, called inside `recorded`'s
        block with its token `token`.

        The driver is built from `pre.run_record`, and the card is driven once with `commands` as a tuple, a pause or
        cancel reaching the drive through its one stop. The run row then ends `canceled` on a cancel, else with the
        walk's status; the story and subtask rows end with the walk's status. The card's outcome comment, when there is
        one, is queued and posted; a board refusal is one more warning and changes nothing else. An exception of the
        drive propagates unchanged with no outcome row and no comment. The payload is the one `run` describes.
        """
        driver = self._drivers(pre.run_record)
        stop = StopSignal()
        drive = self._records.controlled(
            lambda: driver.drive(
                card=pre.card,
                parent=pre.parent,
                subtask=pre.subtask,
                repo_dir=pre.root,
                commands=tuple(commands),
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

(`run`'s docstring and the payload are unchanged; the hold and the three `started` rows moved into `recorded`, the
rest of `_engine` into `engine`, which now turns `commands` into a tuple itself.)

- [ ] **Step 4: Run the tests and the gates**

Run: `timeout 300 uv run pytest -q tests/modules/runs`
Expected: PASS (25 tests in `test_card_run_service.py`, all the existing ones unchanged).
Run: `uv run ruff check && timeout 600 uv run xarch check --strict`
Expected: `All checks passed!` and `OK: no violations`.

- [ ] **Step 5: Commit**

```bash
git add unlit/modules/runs/application/services/card_run_service.py tests/modules/runs/application/services/test_card_run_service.py
git commit -m "refactor(runs): CardRunService's recorded stage and engine are public, run composes them"
```

---

### Task 4: The port `RunDetacher`, its fake, and `HandOffService`

The port and its first user land together: `RunDetacher` alone fails `xarch check --strict` (`dead-code`).

**Files:**
- Create: `unlit/modules/runs/application/ports/run_detacher.py`, `tests/fakes/fake_run_detacher.py`,
  `unlit/modules/runs/application/services/hand_off_service.py`
- Test: `tests/modules/runs/application/ports/test_run_detacher.py` (`RD`),
  `tests/modules/runs/application/services/test_hand_off_service.py` (`HO`)

**Interfaces:**
- Consumes: Task 1's `RunFiles`, `Child`, `BoardLogExistsError`, `DetachRefusedError`, `ok_report`, `error_report`,
  `REPORTED_ERRORS`; Task 2's `RunRecords.adopt`, `set_holder`, `release_handed_off` and their fake.
- Produces:
  - `RunDetacher` (Protocol): `open_run_log(run_id: str) -> RunFiles`, `open_board_log(stem: str) -> RunFiles`,
    `write_report(report: Path, text: str) -> None`, `detach(body: Callable[[], None], log: Path) -> Child`.
  - `FakeRunDetacher(journal: list[tuple] | None = None, *, folder: Path = Path("/data"), pid: int = 4242,
    taken: Collection[str] = (), refusals: Mapping[str, Exception] | None = None)` with `journal`, `taken` (a set),
    `refusals` (a dict), `reports: dict[Path, str]`, `bodies: list[Callable[[], None]]`. Run files
    `/data/runs/<run_id>/run.log` and `report.json`; board files `/data/boards/<stem>.log` and `<stem>.report.json`.
    Journal entries `("open_run_log", run_id)`, `("open_board_log", stem)`, `("write_report", report, text)`,
    `("detach", log)`, `("go", pid)`, `("abort", pid)`.
  - `HandOffService(records: RunRecords, detacher: RunDetacher)`; `hand_off(*, run_id: str, token: str, files: RunFiles,
    engine: Callable[[], dict[str, Any]]) -> dict[str, Any]` answering `{"run_id", "pid", "log", "detached": True}`;
    `child(*, run_id: str, token: str, report: Path, engine: Callable[[], dict[str, Any]]) -> None`.

- [ ] **Step 1: Write the failing tests**

Create `tests/modules/runs/application/ports/test_run_detacher.py`:

```python
from pathlib import Path

import pytest

from tests.fakes.fake_run_detacher import FakeRunDetacher
from unlit.modules.runs.application.ports.run_detacher import RunDetacher
from unlit.modules.runs.domain.detach import RunFiles
from unlit.modules.runs.domain.errors import BoardLogExistsError, DetachRefusedError

RUN_ID = "20260930T080030Z-00000001"
STEM = "20260930T080030Z-abc"
REFUSED = DetachRefusedError("PermissionError", "[Errno 13] Permission denied")


def body() -> None:
    raise AssertionError("no body runs unless a test calls it")


def test_a_run_log_is_named_in_the_runs_folder():
    journal: list[tuple] = [("before",)]
    port: RunDetacher = FakeRunDetacher(journal, folder=Path("/d"))

    files = port.open_run_log(RUN_ID)

    assert (files, journal) == (
        RunFiles(Path(f"/d/runs/{RUN_ID}/run.log"), Path(f"/d/runs/{RUN_ID}/report.json")),
        [("before",), ("open_run_log", RUN_ID)],
    )


def test_a_board_log_is_named_in_the_boards_folder():
    fake = FakeRunDetacher()
    port: RunDetacher = fake

    files = port.open_board_log(STEM)

    assert (files, fake.journal) == (
        RunFiles(Path(f"/data/boards/{STEM}.log"), Path(f"/data/boards/{STEM}.report.json")),
        [("open_board_log", STEM)],
    )


def test_a_taken_stem_raises_board_log_exists_naming_the_existing_log():
    fake = FakeRunDetacher(taken={STEM})
    port: RunDetacher = fake

    with pytest.raises(BoardLogExistsError) as caught:
        port.open_board_log(STEM)

    assert (caught.value.log, fake.journal) == (Path(f"/data/boards/{STEM}.log"), [("open_board_log", STEM)])


def test_a_report_is_kept_by_its_path():
    fake = FakeRunDetacher()
    port: RunDetacher = fake
    report = Path(f"/data/runs/{RUN_ID}/report.json")

    port.write_report(report, '{"ok":true}')

    assert (fake.reports, fake.journal) == ({report: '{"ok":true}'}, [("write_report", report, '{"ok":true}')])


def test_a_detached_child_keeps_its_body_and_journals_go_and_abort_with_its_pid():
    fake = FakeRunDetacher(pid=77)
    port: RunDetacher = fake
    log = Path("/data/runs/r1/run.log")

    child = port.detach(body, log)
    child.go()
    child.abort()

    assert (child.pid, fake.bodies, fake.journal) == (77, [body], [("detach", log), ("go", 77), ("abort", 77)])


@pytest.mark.parametrize("method, call, entry", [
    pytest.param("open_run_log", lambda port: port.open_run_log(RUN_ID), ("open_run_log", RUN_ID), id="open_run_log"),
    pytest.param("open_board_log", lambda port: port.open_board_log(STEM), ("open_board_log", STEM),
                 id="open_board_log"),
    pytest.param("write_report", lambda port: port.write_report(Path("/r.json"), "x"),
                 ("write_report", Path("/r.json"), "x"), id="write_report"),
    pytest.param("detach", lambda port: port.detach(body, Path("/run.log")), ("detach", Path("/run.log")),
                 id="detach"),
])
def test_a_refusal_is_raised_after_its_entry_is_appended(method, call, entry):
    fake = FakeRunDetacher(refusals={method: REFUSED})

    with pytest.raises(DetachRefusedError) as caught:
        call(fake)

    assert (caught.value, fake.journal, fake.reports, fake.bodies) == (REFUSED, [entry], {}, [])
```

Create `tests/modules/runs/application/services/test_hand_off_service.py`:

```python
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pytest

from tests.fakes.fake_run_detacher import FakeRunDetacher
from tests.fakes.fake_run_records import FakeRunRecords
from unlit.modules.runs.application.logic.report_text import error_report, ok_report
from unlit.modules.runs.application.services.hand_off_service import HandOffService
from unlit.modules.runs.domain.claims import ClaimHolder
from unlit.modules.runs.domain.detach import RunFiles
from unlit.modules.runs.domain.errors import ClaimedError, DetachRefusedError, RecordsRefusedError

RUN_ID = "20260930T080030Z-0000000b"
TOKEN = "lease-token"
PID = 4242
FILES = RunFiles(Path(f"/data/runs/{RUN_ID}/run.log"), Path(f"/data/runs/{RUN_ID}/report.json"))
PAYLOAD = {"run_id": RUN_ID, "status": "done"}
NOW = datetime(2026, 9, 30, 8, 0, 30, tzinfo=UTC)
CLAIM = ClaimHolder(key="card:c1", run_id="r2", pid=7, host="box", heartbeat_at=NOW)


class Rig:
    def __init__(self, **records: Any) -> None:
        self.journal: list[tuple] = []
        self.records = FakeRunRecords(self.journal, **records)
        self.detacher = FakeRunDetacher(self.journal, pid=PID)
        self.service = HandOffService(self.records, self.detacher)

    def engine(self, answer: dict[str, Any] | BaseException = PAYLOAD):
        def run() -> dict[str, Any]:
            self.journal.append(("engine",))
            if isinstance(answer, BaseException):
                raise answer
            return answer

        return run

    def handed_off(self) -> None:
        with self.records.hold(RUN_ID, ["card:c1"]) as token:
            self.records.hand_off(token)

    def hand_off(self, engine: Any = None) -> dict[str, Any]:
        return self.service.hand_off(
            run_id=RUN_ID, token=TOKEN, files=FILES, engine=self.engine() if engine is None else engine,
        )

    def child(self, answer: dict[str, Any] | BaseException = PAYLOAD) -> None:
        self.service.child(run_id=RUN_ID, token=TOKEN, report=FILES.report, engine=self.engine(answer))


def test_the_child_is_detached_only_after_the_hold_is_closed_then_pointed_at_then_let_go():
    rig = Rig()
    rig.handed_off()

    payload = rig.hand_off()

    assert (list(payload.items()), rig.journal) == (
        [("run_id", RUN_ID), ("pid", PID), ("log", str(FILES.log)), ("detached", True)],
        [
            ("hold", RUN_ID, ("card:c1",)),
            ("hand_off", TOKEN),
            ("close", TOKEN),
            ("detach", FILES.log),
            ("set_holder", RUN_ID, TOKEN, PID),
            ("go", PID),
        ],
    )


def test_a_refused_detach_releases_the_handed_off_lease_and_raises():
    rig = Rig()
    refused = DetachRefusedError("BlockingIOError", "[Errno 11] Resource temporarily unavailable")
    rig.detacher.refusals["detach"] = refused

    with pytest.raises(DetachRefusedError) as caught:
        rig.hand_off()

    assert (caught.value, rig.journal) == (refused, [("detach", FILES.log), ("release_handed_off", RUN_ID, TOKEN)])


def test_a_failed_holder_update_aborts_the_child_and_releases():
    locked = RuntimeError("database is locked")
    rig = Rig(holder_refusal=locked)

    with pytest.raises(RuntimeError) as caught:
        rig.hand_off()

    assert (caught.value, rig.journal) == (
        locked,
        [
            ("detach", FILES.log),
            ("set_holder", RUN_ID, TOKEN, PID),
            ("abort", PID),
            ("release_handed_off", RUN_ID, TOKEN),
        ],
    )


def test_the_detached_body_is_the_child_of_this_run():
    rig = Rig()
    rig.hand_off()

    rig.detacher.bodies[0]()

    assert rig.journal[3:] == [
        ("adopt", RUN_ID, TOKEN),
        ("engine",),
        ("write_report", FILES.report, ok_report(PAYLOAD)),
        ("release", TOKEN),
    ]


def test_the_child_adopts_runs_the_engine_reports_then_releases():
    rig = Rig()

    rig.child()

    assert (rig.journal, rig.detacher.reports) == (
        [("adopt", RUN_ID, TOKEN), ("engine",), ("write_report", FILES.report, ok_report(PAYLOAD)), ("release", TOKEN)],
        {FILES.report: ok_report(PAYLOAD)},
    )


@pytest.mark.parametrize("error", [
    pytest.param(ValueError("max_concurrent must be at least 1, got 0"), id="a-value-error"),
    pytest.param(ClaimedError(CLAIM, NOW), id="a-claim"),
    pytest.param(RecordsRefusedError("StoreBusyError", "the store is busy"), id="a-refused-store"),
])
def test_the_child_reports_a_reported_error_under_the_lease_and_returns(error):
    rig = Rig()

    answer = rig.child(error)

    assert (answer, rig.journal) == (
        None,
        [("adopt", RUN_ID, TOKEN), ("engine",), ("write_report", FILES.report, error_report(error)), ("release", TOKEN)],
    )


def test_a_crashing_child_writes_no_report_and_still_releases():
    rig = Rig()
    bug = RuntimeError("engine bug")

    with pytest.raises(RuntimeError) as caught:
        rig.child(bug)

    assert (caught.value, rig.journal, rig.detacher.reports) == (
        bug, [("adopt", RUN_ID, TOKEN), ("engine",), ("release", TOKEN)], {},
    )


def test_a_refused_adopt_runs_no_engine_and_writes_no_report():
    lost = RuntimeError("the lease is no longer under lease-token")
    rig = Rig(adopt_refusal=lost)

    with pytest.raises(RuntimeError) as caught:
        rig.child()

    assert (caught.value, rig.journal, rig.detacher.reports) == (lost, [("adopt", RUN_ID, TOKEN)], {})


def test_a_refused_report_write_propagates_and_still_releases():
    rig = Rig()
    full = DetachRefusedError("OSError", "[Errno 28] No space left on device")
    rig.detacher.refusals["write_report"] = full

    with pytest.raises(DetachRefusedError) as caught:
        rig.child()

    assert (caught.value, rig.journal) == (
        full,
        [("adopt", RUN_ID, TOKEN), ("engine",), ("write_report", FILES.report, ok_report(PAYLOAD)), ("release", TOKEN)],
    )
```

- [ ] **Step 2: Run them to see them fail**

Run: `timeout 300 uv run pytest -q tests/modules/runs/application/ports/test_run_detacher.py tests/modules/runs/application/services/test_hand_off_service.py`
Expected: collection errors, `ModuleNotFoundError: No module named 'tests.fakes.fake_run_detacher'` and
`No module named 'unlit.modules.runs.application.services.hand_off_service'`.

- [ ] **Step 3: Write the port, the fake and the service**

Create `unlit/modules/runs/application/ports/run_detacher.py`:

```python
from collections.abc import Callable
from pathlib import Path
from typing import Protocol

from unlit.modules.runs.domain.detach import Child, RunFiles


class RunDetacher(Protocol):
    """The files of a detached run and the child process that runs it."""

    def open_run_log(self, run_id: str) -> RunFiles:
        """The files of the detached run `run_id`: its log exists (created when missing, its content kept, mode 0600,
        in the run's folder) and its report is named, not written. `DetachRefusedError` when the folder or the file
        cannot be had."""
        ...

    def open_board_log(self, stem: str) -> RunFiles:
        """The files of a detached board run: its log `<stem>.log` is created empty and exclusively in the boards
        folder, and its report `<stem>.report.json` there is named, not written. `BoardLogExistsError(log)` when that
        log already exists, left as it was; `DetachRefusedError` when the folder or the file cannot be had."""
        ...

    def write_report(self, report: Path, text: str) -> None:
        """The report at `report` holds `text` and one newline, replaced whole, at mode 0600. `DetachRefusedError` when
        it cannot be written."""
        ...

    def detach(self, body: Callable[[], None], log: Path) -> Child:
        """A child in its own session that runs `body` once told to go, its output appended to `log`; it has not run
        `body`. The caller holds no open records and no heartbeat when it calls this. `DetachRefusedError` when nothing
        could be spawned."""
        ...
```

Create `tests/fakes/fake_run_detacher.py`:

```python
from collections.abc import Callable, Collection, Mapping
from pathlib import Path

from unlit.modules.runs.domain.detach import Child, RunFiles
from unlit.modules.runs.domain.errors import BoardLogExistsError


class FakeRunDetacher:
    """`RunDetacher` in memory: each call appends its entry to `journal`, the list given, kept as that very object, else
    a new list, then raises `refusals[<its method name>]` when there is one.

    `open_run_log(run_id)` appends `("open_run_log", run_id)` and answers `RunFiles(folder / "runs" / run_id /
    "run.log", folder / "runs" / run_id / "report.json")`. `open_board_log(stem)` appends `("open_board_log", stem)`;
    a stem in `taken` raises `BoardLogExistsError(folder / "boards" / f"{stem}.log")`, else it answers
    `RunFiles(folder / "boards" / f"{stem}.log", folder / "boards" / f"{stem}.report.json")`.
    `write_report(report, text)` appends `("write_report", report, text)` and keeps `reports[report] = text`.
    `detach(body, log)` appends `("detach", log)`, keeps `body` in `bodies`, and answers `Child(pid, go, abort)` whose
    `go` appends `("go", pid)` and `abort` `("abort", pid)`. No body ever runs unless a test calls it.
    """

    def __init__(
        self,
        journal: list[tuple] | None = None,
        *,
        folder: Path = Path("/data"),
        pid: int = 4242,
        taken: Collection[str] = (),
        refusals: Mapping[str, Exception] | None = None,
    ) -> None:
        self.journal: list[tuple] = journal if journal is not None else []
        self.folder = folder
        self.pid = pid
        self.taken: set[str] = set(taken)
        self.refusals: dict[str, Exception] = dict(refusals or {})
        self.reports: dict[Path, str] = {}
        self.bodies: list[Callable[[], None]] = []

    def open_run_log(self, run_id: str) -> RunFiles:
        self.journal.append(("open_run_log", run_id))
        self._refuse("open_run_log")
        folder = self.folder / "runs" / run_id
        return RunFiles(folder / "run.log", folder / "report.json")

    def open_board_log(self, stem: str) -> RunFiles:
        self.journal.append(("open_board_log", stem))
        self._refuse("open_board_log")
        boards = self.folder / "boards"
        if stem in self.taken:
            raise BoardLogExistsError(boards / f"{stem}.log")
        return RunFiles(boards / f"{stem}.log", boards / f"{stem}.report.json")

    def write_report(self, report: Path, text: str) -> None:
        self.journal.append(("write_report", report, text))
        self._refuse("write_report")
        self.reports[report] = text

    def detach(self, body: Callable[[], None], log: Path) -> Child:
        self.journal.append(("detach", log))
        self._refuse("detach")
        self.bodies.append(body)
        return Child(self.pid, self._go, self._abort)

    def _refuse(self, method: str) -> None:
        refusal = self.refusals.get(method)
        if refusal is not None:
            raise refusal

    def _go(self) -> None:
        self.journal.append(("go", self.pid))

    def _abort(self) -> None:
        self.journal.append(("abort", self.pid))
```

Create `unlit/modules/runs/application/services/hand_off_service.py`:

```python
from collections.abc import Callable
from pathlib import Path
from typing import Any

from unlit.modules.runs.application.logic.report_text import error_report, ok_report
from unlit.modules.runs.application.logic.reported_errors import REPORTED_ERRORS
from unlit.modules.runs.application.ports.run_detacher import RunDetacher
from unlit.modules.runs.application.ports.run_records import RunRecords
from unlit.modules.runs.domain.detach import RunFiles

Engine = Callable[[], dict[str, Any]]
"""Stage 3 of a recorded run: drives it under the lease the child adopted and answers the run's payload."""


class HandOffService:
    """Hands a recorded run, its lease already handed off, to a detached child, and is what that child runs. Writes the
    lease through `RunRecords` and reaches the child and the report through `RunDetacher`. Construction does nothing."""

    def __init__(self, records: RunRecords, detacher: RunDetacher) -> None:
        self._records = records
        self._detacher = detacher

    def hand_off(self, *, run_id: str, token: str, files: RunFiles, engine: Engine) -> dict[str, Any]:
        """Start the child that runs `engine` for the run `run_id`, point the lease `token` at it, let it go, and answer
        `{"run_id", "pid", "log", "detached": True}`, `log` as text.

        Called once the hold that yielded `token` handed it off and exited, so no records are open. The child is
        detached with its output appended to `files.log`; when that raises, any `BaseException` included, the claims and
        the lease are released through `release_handed_off` and the error propagates. The child's pid is then recorded
        as the lease's holder; when that raises, the child is aborted, the claims and the lease are released, and the
        error propagates. Only then is the child let go.
        """

        def body() -> None:
            self.child(run_id=run_id, token=token, report=files.report, engine=engine)

        try:
            child = self._detacher.detach(body, files.log)
        except BaseException:
            self._records.release_handed_off(run_id, token)
            raise
        try:
            self._records.set_holder(run_id, token, child.pid)
        except BaseException:
            child.abort()
            self._records.release_handed_off(run_id, token)
            raise
        child.go()
        return {"run_id": run_id, "pid": child.pid, "log": str(files.log), "detached": True}

    def child(self, *, run_id: str, token: str, report: Path, engine: Engine) -> None:
        """What the detached child of the run `run_id` runs: `engine` under the adopted lease `token`, then its report.

        The engine's payload is written to `report` as `ok_report`, and an error of `REPORTED_ERRORS` it raises as
        `error_report`, after which the child returns normally; both are written while the lease is held. Any other
        exception of the engine propagates with no report written; a refused adopt propagates with the engine not run
        and nothing reported, and a refused report write propagates. On every exit the adopted lease is released as
        `RunRecords.adopt` says.
        """
        with self._records.adopt(run_id, token):
            try:
                payload = engine()
            except REPORTED_ERRORS as error:
                self._detacher.write_report(report, error_report(error))
                return
            self._detacher.write_report(report, ok_report(payload))
```

- [ ] **Step 4: Run the tests and the gates**

Run: `timeout 300 uv run pytest -q tests/modules/runs/application/ports/test_run_detacher.py tests/modules/runs/application/services/test_hand_off_service.py`
Expected: PASS (9 + 11 tests).
Run: `uv run ruff check && timeout 600 uv run xarch check --strict`
Expected: `All checks passed!` and `OK: no violations`. (Without `hand_off_service.py`, `xarch` reports
`RunDetacher is a port that nothing else in the app names (dead-code)`.)

- [ ] **Step 5: Commit**

```bash
git add unlit/modules/runs/application/ports/run_detacher.py tests/fakes/fake_run_detacher.py unlit/modules/runs/application/services/hand_off_service.py tests/modules/runs/application/ports/test_run_detacher.py tests/modules/runs/application/services/test_hand_off_service.py
git commit -m "feat(runs): RunDetacher and HandOffService, the child detached only after the hold closed, pointed at, then let go"
```

---

### Task 5: `DetachRunService`: the detached card, story and milestone runs

**Files:**
- Create: `unlit/modules/runs/application/logic/assert_fresh_milestone_run.py`,
  `unlit/modules/runs/application/services/detach_run_service.py`
- Modify: `unlit/modules/runs/application/services/milestone_run_service.py` (calls the moved checks),
  `tests/modules/runs/application/services/story_rig.py` (the detacher, `hand_offs`, `detach_runs`)
- Test: `tests/modules/runs/application/logic/test_assert_fresh_milestone_run.py` (`AF`),
  `tests/modules/runs/application/services/test_detach_run_service.py` (`DX`)

**Interfaces:**
- Consumes: Task 3's `CardRunService.recorded` / `.engine`; Task 4's `HandOffService.hand_off`, `RunDetacher`,
  `FakeRunDetacher`; `MilestoneEngineService.recorded(pre) -> AbstractContextManager[RecordedMilestoneRun]` and
  `async run(pre, recorded, *, commands, allow_no_verification, slots=None)`; `StoryPreflightService.preflight`,
  `MilestonePreflightService.preflight`, `CardPreflightService.preflight`; `RunRecords.hand_off`.
- Produces:
  - `assert_fresh_milestone_run(milestone: str | None, *, base_branch: str | None, branch_prefix: str | None,
    max_concurrent: int) -> None`.
  - `DetachRunService(cards, card_preflight, story_preflight, milestone_preflight, engine, records, detacher, hand_offs)`
    with `card(card_id, *, root, branch_prefix, base_branch="master", commands=(), allow_no_verification=False,
    launcher=None, isolation_warning=None, harness_timeout=None, harness_timeouts=None)`, `story(story, *, root,
    base_branch, branch_prefix, ...same...)`, `milestone(milestone, *, root, base_branch, branch_prefix,
    max_concurrent=1, ...same...)`, each `-> dict[str, Any]` (the hand-off payload).
  - On the rig: field `detacher: FakeRunDetacher` (sharing the rig's journal in `a_bare_rig`), `hand_offs() ->
    HandOffService`, `detach_runs() -> DetachRunService`.

- [ ] **Step 1: Move the fresh milestone checks into a rule, test first**

Create `tests/modules/runs/application/logic/test_assert_fresh_milestone_run.py`:

```python
import pytest

from unlit.modules.runs.application.logic.assert_fresh_milestone_run import assert_fresh_milestone_run

GIVEN = {"milestone": "m3", "base_branch": "main", "branch_prefix": "m3", "max_concurrent": 1}
MISSING = "a fresh milestone run needs a milestone, a base branch and a branch prefix"


@pytest.mark.parametrize("overrides, message", [
    pytest.param({"max_concurrent": 0}, "max_concurrent must be at least 1, got 0", id="bound-zero"),
    pytest.param({"max_concurrent": -1}, "max_concurrent must be at least 1, got -1", id="bound-negative"),
    pytest.param({"milestone": None}, MISSING, id="no-milestone"),
    pytest.param({"base_branch": None}, MISSING, id="no-base"),
    pytest.param({"branch_prefix": None}, MISSING, id="no-prefix"),
    pytest.param({"max_concurrent": 0, "milestone": None}, "max_concurrent must be at least 1, got 0",
                 id="the-bound-first"),
])
def test_a_bad_fresh_milestone_run_is_refused(overrides, message):
    given = {**GIVEN, **overrides}
    milestone = given.pop("milestone")

    with pytest.raises(ValueError, match="max_concurrent|a fresh milestone run") as caught:
        assert_fresh_milestone_run(milestone, **given)

    assert str(caught.value) == message


def test_good_arguments_pass():
    given = dict(GIVEN)
    milestone = given.pop("milestone")

    assert assert_fresh_milestone_run(milestone, **given) is None
```

Run: `timeout 300 uv run pytest -q tests/modules/runs/application/logic/test_assert_fresh_milestone_run.py`
Expected: collection error, `ModuleNotFoundError: No module named 'unlit.modules.runs.application.logic.assert_fresh_milestone_run'`.

Create `unlit/modules/runs/application/logic/assert_fresh_milestone_run.py`:

```python
def assert_fresh_milestone_run(
    milestone: str | None, *, base_branch: str | None, branch_prefix: str | None, max_concurrent: int,
) -> None:
    """Refuse the arguments of a fresh milestone run, the first match winning: `ValueError("max_concurrent must be at
    least 1, got <n>")` for a `max_concurrent` below 1, then `ValueError("a fresh milestone run needs a milestone, a
    base branch and a branch prefix")` when any of the three is `None`."""
    if max_concurrent < 1:
        raise ValueError(f"max_concurrent must be at least 1, got {max_concurrent}")
    if milestone is None or base_branch is None or branch_prefix is None:
        raise ValueError("a fresh milestone run needs a milestone, a base branch and a branch prefix")
```

In `unlit/modules/runs/application/services/milestone_run_service.py`, add
`from unlit.modules.runs.application.logic.assert_fresh_milestone_run import assert_fresh_milestone_run` above the
`harness_override` import, and replace

```python
        if resume_run_id is None:
            if max_concurrent < 1:
                raise ValueError(f"max_concurrent must be at least 1, got {max_concurrent}")
            if milestone is None or base_branch is None or branch_prefix is None:
                raise ValueError("a fresh milestone run needs a milestone, a base branch and a branch prefix")
```

with

```python
        if resume_run_id is None:
            assert_fresh_milestone_run(
                milestone, base_branch=base_branch, branch_prefix=branch_prefix, max_concurrent=max_concurrent,
            )
```

Run: `timeout 300 uv run pytest -q tests/modules/runs/application/logic/test_assert_fresh_milestone_run.py tests/modules/runs/application/services/test_milestone_run_service.py`
Expected: PASS (59 tests): `MilestoneRunService.run` refuses exactly as before.

- [ ] **Step 2: Give the rig a detacher and the two builders**

In `tests/modules/runs/application/services/story_rig.py`:

- add `from tests.fakes.fake_run_detacher import FakeRunDetacher` after the `fake_outbox_records` import;
- add `from unlit.modules.runs.application.services.detach_run_service import DetachRunService` and
  `from unlit.modules.runs.application.services.hand_off_service import HandOffService` after the
  `comment_outbox_service` import;
- add the field `detacher: FakeRunDetacher = field(default_factory=FakeRunDetacher)` right after
  `graph: FakeGraphRunner = field(default_factory=FakeGraphRunner)`;
- add these two methods right before `def resume_milestone`:

```python
    def hand_offs(self) -> HandOffService:
        return HandOffService(self.records, self.detacher)

    def detach_runs(self) -> DetachRunService:
        return DetachRunService(
            self.card_runs(),
            CardPreflightService(self.records, self.board, self.clock),
            self.preflights(),
            self.milestone_preflights(),
            self.engine(),
            self.records,
            self.detacher,
            self.hand_offs(),
        )
```

- in `a_bare_rig`, pass the shared journal to the detacher: the `Rig(...)` call ends

```python
        FakeOutboxRecords(witness=lambda: len(journal)),
        FakeClock(NOW),
        detacher=FakeRunDetacher(journal),
    )
```

- [ ] **Step 3: Write the failing service tests**

Create `tests/modules/runs/application/services/test_detach_run_service.py`:

```python
import asyncio
from datetime import timedelta
from pathlib import Path
from typing import Any

import pytest

from tests.modules.runs.application.services.board_seeds import MILESTONE, PREFIX, seed_story
from tests.modules.runs.application.services.story_rig import (
    A1,
    A2,
    B1,
    MILESTONE_CLEAN,
    MILESTONE_RUN_ID,
    NOW,
    ROOT,
    RUN_ID,
    TOKEN,
    A,
    B,
    Rig,
    a_milestone_rig,
    a_rig,
    started_run,
)
from tests.modules.runs.builders import a_plan_id
from unlit.modules.runs.application.logic.report_text import ok_report
from unlit.modules.runs.application.logic.run_id import mint_run_id
from unlit.modules.runs.domain.claims import ClaimHolder
from unlit.modules.runs.domain.errors import (
    CensusOrderError,
    ClaimedError,
    DetachRefusedError,
    MilestoneNotFoundError,
    ParentlessCardError,
    StoryBlockedError,
    StoryNotFoundError,
)

C, D = a_plan_id(3), a_plan_id(4)
PID = 4242
CARD_RUN_ID = mint_run_id(A1, NOW)
OTHER_RUN = "20260930T075900Z-0000beef"
REFUSED = DetachRefusedError("PermissionError", "[Errno 13] Permission denied")
HELD = frozenset({"hold", "open_run_log", "detach", "go"})
EVERY_ARGUMENT: dict[str, Any] = {
    "commands": ["uv run pytest"],
    "allow_no_verification": True,
    "launcher": "bwrap",
    "isolation_warning": "isolation unavailable: bwrap not found; running direct",
    "harness_timeout": 600.0,
    "harness_timeouts": {"review": 900.0},
}


def log_of(run_id: str) -> Path:
    return Path(f"/data/runs/{run_id}/run.log")


def report_of(run_id: str) -> Path:
    return Path(f"/data/runs/{run_id}/report.json")


def handed(run_id: str) -> dict[str, Any]:
    return {"run_id": run_id, "pid": PID, "log": str(log_of(run_id)), "detached": True}


def names(rig: Rig) -> list[str]:
    return [entry[0] for entry in rig.journal]


def detach_card(rig: Rig, card_id: str = A1, **overrides: Any) -> dict[str, Any]:
    return rig.detach_runs().card(card_id, root=ROOT, branch_prefix=PREFIX, base_branch="main", **overrides)


def run_card(rig: Rig, card_id: str = A1, **overrides: Any) -> dict[str, Any]:
    return rig.card_runs().run(card_id, root=ROOT, branch_prefix=PREFIX, base_branch="main", **overrides)


def detach_story(rig: Rig, story: str = A) -> dict[str, Any]:
    return rig.detach_runs().story(story, root=ROOT, base_branch="main", branch_prefix=PREFIX)


def detach_milestone(rig: Rig, milestone: str | None = MILESTONE, **overrides: Any) -> dict[str, Any]:
    given: dict[str, Any] = {"root": ROOT, "base_branch": "main", "branch_prefix": PREFIX}
    given.update(overrides)
    return rig.detach_runs().milestone(milestone, **given)


def a_claimed_card() -> Rig:
    rig = a_rig()
    rig.records.claims = (
        ClaimHolder(key=f"card:{A1}", run_id=OTHER_RUN, pid=PID, host="box", heartbeat_at=NOW - timedelta(seconds=5)),
    )
    return rig


def a_blocked_story() -> Rig:
    rig = a_rig()
    seed_story(rig.board.board, MILESTONE, 3, subtasks=1, blocked_by=[A])
    return rig


def a_sibling_cycle() -> Rig:
    rig = a_milestone_rig()
    seed_story(rig.board.board, MILESTONE, 3, subtasks=1, blocked_by=[D])
    seed_story(rig.board.board, MILESTONE, 4, subtasks=1, blocked_by=[C])
    return rig


def test_a_detached_card_run_records_holds_opens_hands_off_and_detaches_driving_nothing():
    rig = a_rig()

    payload = detach_card(rig)

    assert (list(payload.items()), names(rig), rig.outbox.calls, [run.status for run in rig.runs()]) == (
        list(handed(CARD_RUN_ID).items()),
        [
            "hold", "record_run", "record_story", "record_subtask", "open_run_log", "hand_off", "close", "detach",
            "set_holder", "go",
        ],
        [],
        ["started"],
    )
    assert rig.journal[-3:] == [("detach", log_of(CARD_RUN_ID)), ("set_holder", CARD_RUN_ID, TOKEN, PID), ("go", PID)]


def test_the_detached_card_child_reports_the_foreground_payload_then_releases():
    rig, foreground = a_rig(), a_rig()
    detach_card(rig)
    handed_off = len(rig.journal)

    rig.detacher.bodies[0]()

    child = rig.journal[handed_off:]
    assert (child[0], [entry[0] for entry in child][1:4], child[-2:], len(rig.driven())) == (
        ("adopt", CARD_RUN_ID, TOKEN),
        ["drivers", "controlled", "drive"],
        [("write_report", report_of(CARD_RUN_ID), ok_report(run_card(foreground))), ("release", TOKEN)],
        1,
    )


@pytest.mark.parametrize("make, card_id, error", [
    pytest.param(a_rig, MILESTONE, ParentlessCardError, id="parentless"),
    pytest.param(a_claimed_card, A1, ClaimedError, id="claimed"),
])
def test_a_card_preflight_refusal_opens_and_detaches_nothing(make, card_id, error):
    rig, foreground = make(), make()
    with pytest.raises(error) as expected:
        run_card(foreground, card_id)

    with pytest.raises(error) as caught:
        detach_card(rig, card_id)

    assert (str(caught.value), set(names(rig)) & HELD, rig.detacher.bodies) == (str(expected.value), set(), [])


def test_a_run_log_that_cannot_be_opened_releases_through_the_recorded_stage():
    rig = a_rig()
    rig.detacher.refusals["open_run_log"] = REFUSED

    with pytest.raises(DetachRefusedError) as caught:
        detach_card(rig)

    assert (caught.value, names(rig), [run.status for run in rig.runs()]) == (
        REFUSED,
        ["hold", "record_run", "record_story", "record_subtask", "open_run_log", "release"],
        ["started"],
    )


def test_a_failed_detach_releases_the_claims_and_lease():
    rig = a_rig()
    rig.detacher.refusals["detach"] = REFUSED

    with pytest.raises(DetachRefusedError) as caught:
        detach_card(rig)

    assert (caught.value, names(rig)[4:], rig.journal[-1]) == (
        REFUSED,
        ["open_run_log", "hand_off", "close", "detach", "release_handed_off"],
        ("release_handed_off", CARD_RUN_ID, TOKEN),
    )


def test_every_run_argument_reaches_the_card_preflight():
    rig, foreground = a_rig(), a_rig()

    detach_card(rig, **EVERY_ARGUMENT)
    run_card(foreground, **EVERY_ARGUMENT)

    recorded = rig.runs()[0]
    assert (recorded, recorded.config.launcher, recorded.config.verify, recorded.config.harness_timeouts) == (
        foreground.runs()[0], "bwrap", ["uv run pytest"], {"review": 900.0},
    )


def test_a_detached_story_run_records_the_plan_and_drives_nothing_here():
    rig, foreground = a_rig(), a_rig()
    foreground.run_story()

    payload = detach_story(rig)

    hold = next(entry for entry in rig.journal if entry[0] == "hold")
    assert (
        list(payload.items()), rig.runs(), rig.statuses(), hold,
        [entry for entry in rig.journal if entry[0] == "refresh_repository"], rig.driven(), rig.built,
        names(rig).count("detach"), names(rig).count("go"),
    ) == (
        list(handed(RUN_ID).items()),
        [started_run()],
        {"run": "started", A: "pending", A1: "pending", A2: "pending"},
        next(entry for entry in foreground.journal if entry[0] == "hold"),
        [("refresh_repository", ROOT)],
        [],
        [],
        1,
        1,
    )


def test_the_detached_story_child_drives_only_the_story_and_reports_no_integrate():
    rig, foreground = a_rig(), a_rig()
    report = foreground.run_story()
    detach_story(rig)

    rig.detacher.bodies[0]()

    assert (
        [entry[1] for entry in rig.driven()], "integrations" in names(rig), rig.detacher.reports, rig.runs()[-1].status,
        rig.journal[-1], "integrated" in report,
    ) == (
        [A1, A2], False, {report_of(RUN_ID): ok_report(report)}, "done", ("release", TOKEN), False,
    )


@pytest.mark.parametrize("make, story, error", [
    pytest.param(a_blocked_story, C, StoryBlockedError, id="blocked"),
    pytest.param(a_rig, "no such story", StoryNotFoundError, id="unknown"),
])
def test_a_refused_detached_story_run_forks_nothing(make, story, error):
    rig = make()

    with pytest.raises(error):
        detach_story(rig, story)

    assert (set(names(rig)) & HELD, rig.detacher.bodies, rig.outbox.calls) == (set(), [], [])


def test_a_detached_milestone_run_records_and_leases_the_plan_and_drives_nothing_here():
    rig, foreground = a_milestone_rig(), a_milestone_rig()
    foreground.run_milestone()

    async def inside() -> dict[str, Any]:
        return detach_milestone(rig)

    payload = asyncio.run(inside())

    hold = next(entry for entry in rig.journal if entry[0] == "hold")
    assert (
        list(payload.items()), [run.status for run in rig.runs()], rig.statuses(), hold, rig.driven(), rig.built,
        names(rig)[-6:],
    ) == (
        list(handed(MILESTONE_RUN_ID).items()),
        ["started"],
        {"run": "started", A: "pending", A1: "pending", A2: "pending", B: "pending", B1: "pending"},
        next(entry for entry in foreground.journal if entry[0] == "hold"),
        [],
        [],
        ["open_run_log", "hand_off", "close", "detach", "set_holder", "go"],
    )


def test_the_detached_milestone_child_drives_the_recorded_plan_and_reports_it():
    rig = a_milestone_rig()
    detach_milestone(rig)

    rig.detacher.bodies[0]()

    assert (
        [entry[1] for entry in rig.driven()], names(rig).count("integrations"), rig.detacher.reports,
        rig.runs()[-1].status, rig.journal[-1], names(rig).count("hold"), names(rig).count("adopt"),
    ) == (
        [A1, A2, B1], 1, {report_of(MILESTONE_RUN_ID): ok_report(MILESTONE_CLEAN)}, "done", ("release", TOKEN), 1, 1,
    )


@pytest.mark.parametrize("make, milestone, overrides, error", [
    pytest.param(a_milestone_rig, "no such milestone", {}, MilestoneNotFoundError, id="unknown"),
    pytest.param(a_sibling_cycle, MILESTONE, {}, CensusOrderError, id="sibling-cycle"),
    pytest.param(a_milestone_rig, MILESTONE, {"max_concurrent": 0}, ValueError, id="bound-zero"),
    pytest.param(a_milestone_rig, MILESTONE, {"branch_prefix": None}, ValueError, id="missing-prefix"),
])
def test_a_refused_detached_milestone_run_forks_nothing(make, milestone, overrides, error):
    rig, foreground = make(), make()
    with pytest.raises(error) as expected:
        foreground.run_milestone(milestone, **overrides)

    with pytest.raises(error) as caught:
        detach_milestone(rig, milestone, **overrides)

    assert (type(caught.value), str(caught.value), set(names(rig)) & HELD, rig.detacher.bodies) == (
        type(expected.value), str(expected.value), set(), [],
    )
```

Run: `timeout 300 uv run pytest -q tests/modules/runs/application/services/test_detach_run_service.py`
Expected: collection error, `ModuleNotFoundError: No module named 'unlit.modules.runs.application.services.detach_run_service'`
(raised from `story_rig.py`).

- [ ] **Step 4: Write the service**

Create `unlit/modules/runs/application/services/detach_run_service.py`:

```python
import asyncio
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

from unlit.modules.runs.application.logic.assert_fresh_milestone_run import assert_fresh_milestone_run
from unlit.modules.runs.application.ports.run_detacher import RunDetacher
from unlit.modules.runs.application.ports.run_records import RunRecords
from unlit.modules.runs.application.services.card_preflight_service import CardPreflightService
from unlit.modules.runs.application.services.card_run_service import CardRunService
from unlit.modules.runs.application.services.hand_off_service import HandOffService
from unlit.modules.runs.application.services.milestone_engine_service import MilestoneEngineService
from unlit.modules.runs.application.services.milestone_preflight_service import MilestonePreflightService
from unlit.modules.runs.application.services.story_preflight_service import StoryPreflightService
from unlit.modules.runs.domain.models import Launcher
from unlit.modules.runs.domain.preflight import MilestonePreflight


class DetachRunService:
    """A fresh card, story or milestone run whose preflight and recorded stage run here and whose engine runs in a
    detached child: the run is recorded and leased, its log opened, its lease handed off, and the child started by
    `HandOffService`. The child drives the run with the very services that recorded it. Construction does nothing."""

    def __init__(
        self,
        cards: CardRunService,
        card_preflight: CardPreflightService,
        story_preflight: StoryPreflightService,
        milestone_preflight: MilestonePreflightService,
        engine: MilestoneEngineService,
        records: RunRecords,
        detacher: RunDetacher,
        hand_offs: HandOffService,
    ) -> None:
        self._cards = cards
        self._card_preflight = card_preflight
        self._story_preflight = story_preflight
        self._milestone_preflight = milestone_preflight
        self._engine = engine
        self._records = records
        self._detacher = detacher
        self._hand_offs = hand_offs

    def card(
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
        """Start a run of the card `card_id` whose drive runs in a detached child, and answer the hand-off's payload.

        The card preflight runs with every argument, as `CardRunService.run` runs it; its refusals propagate with
        nothing held, opened or detached. The run is then recorded `started` under its lease, as
        `CardRunService.recorded` says, refusals included. Under the hold the run's log is opened and the lease handed
        off; a refused open propagates out of the hold, which releases the claims and the lease, the `started` rows
        staying and nothing detached. The child is then started as `HandOffService.hand_off` says, its engine
        `CardRunService.engine` on this preflight and token with `commands` and `allow_no_verification`. Nothing is
        driven, no driver is built and no comment is queued here.
        """
        pre = self._card_preflight.preflight(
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
        with self._cards.recorded(pre) as token:
            files = self._detacher.open_run_log(pre.run_id)
            self._records.hand_off(token)
        return self._hand_offs.hand_off(
            run_id=pre.run_id,
            token=token,
            files=files,
            engine=lambda: self._cards.engine(
                pre, token, commands=commands, allow_no_verification=allow_no_verification,
            ),
        )

    def story(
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
        """Start a run of the story `story` whose engine runs in a detached child, and answer the hand-off's payload.

        The story preflight runs with every argument, as `StoryRunService.run` runs it; its refusals propagate with
        nothing held, opened or detached. Then the recorded hand-off: `milestone` says what it does. The child's
        report is the story run's, with no `integrated`.
        """
        pre = self._story_preflight.preflight(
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
        return self._recorded(pre, commands=commands, allow_no_verification=allow_no_verification)

    def milestone(
        self,
        milestone: str | None,
        *,
        root: Path,
        base_branch: str | None,
        branch_prefix: str | None,
        max_concurrent: int = 1,
        commands: Sequence[str] = (),
        allow_no_verification: bool = False,
        launcher: Launcher | None = None,
        isolation_warning: str | None = None,
        harness_timeout: float | None = None,
        harness_timeouts: Mapping[str, float] | None = None,
    ) -> dict[str, Any]:
        """Start a fresh run of the milestone `milestone` whose engine runs in a detached child, and answer the
        hand-off's payload.

        Its arguments are refused first, as `MilestoneRunService.run` refuses a fresh run's, before anything is read.
        The milestone preflight then runs with every argument; its refusals propagate with nothing held, opened or
        detached. Then the recorded hand-off: the run and its plan are recorded under the run's lease as
        `MilestoneEngineService.recorded` says, refusals included; under that hold the run's log is opened and the lease
        handed off, a refused open propagating out of the hold, which releases the claims and the lease. The child is
        then started as `HandOffService.hand_off` says, its engine `MilestoneEngineService.run` on this preflight and
        recorded run, in an event loop of the child's own. No event loop starts here.
        """
        assert_fresh_milestone_run(
            milestone, base_branch=base_branch, branch_prefix=branch_prefix, max_concurrent=max_concurrent,
        )
        pre = self._milestone_preflight.preflight(
            milestone,
            root=root,
            base_branch=base_branch,
            branch_prefix=branch_prefix,
            max_concurrent=max_concurrent,
            commands=commands,
            allow_no_verification=allow_no_verification,
            launcher=launcher,
            isolation_warning=isolation_warning,
            harness_timeout=harness_timeout,
            harness_timeouts=harness_timeouts,
        )
        return self._recorded(pre, commands=commands, allow_no_verification=allow_no_verification)

    def _recorded(
        self, pre: MilestonePreflight, *, commands: Sequence[str], allow_no_verification: bool,
    ) -> dict[str, Any]:
        with self._engine.recorded(pre) as recorded:
            files = self._detacher.open_run_log(pre.run_id)
            self._records.hand_off(recorded.token)
        return self._hand_offs.hand_off(
            run_id=pre.run_id,
            token=recorded.token,
            files=files,
            engine=lambda: asyncio.run(self._engine.run(
                pre, recorded, commands=commands, allow_no_verification=allow_no_verification,
            )),
        )
```

- [ ] **Step 5: Run the tests and the gates**

Run: `timeout 300 uv run pytest -q tests/modules/runs`
Expected: PASS (17 tests in `test_detach_run_service.py`; every other `runs` test unchanged: no existing test reads the
detacher's journal entries, and none calls a detach method).
Run: `uv run ruff check && timeout 600 uv run xarch check --strict`
Expected: `All checks passed!` and `OK: no violations`.

- [ ] **Step 6: Commit**

```bash
git add unlit/modules/runs/application/logic/assert_fresh_milestone_run.py unlit/modules/runs/application/services/milestone_run_service.py unlit/modules/runs/application/services/detach_run_service.py tests/modules/runs/application/logic/test_assert_fresh_milestone_run.py tests/modules/runs/application/services/story_rig.py tests/modules/runs/application/services/test_detach_run_service.py
git commit -m "feat(runs): DetachRunService, a card, story or milestone run recorded here and driven in a detached child"
```

---

### Task 6: `DetachBoardService`: the detached board run

**Files:**
- Create: `unlit/modules/runs/application/services/detach_board_service.py`
- Modify: `tests/modules/runs/application/services/story_rig.py` (`detach_boards`)
- Test: `tests/modules/runs/application/services/test_detach_board_service.py` (`DB`)

**Interfaces:**
- Consumes: `BoardPreflightService.preflight(*, root, base_branch, branch_prefix_of, max_concurrent=1) ->
  BoardPreflight`; `BoardRunService.engine(pre, *, commands, allow_no_verification, launcher, isolation_warning,
  harness_timeout, harness_timeouts) -> dict[str, Any]`; Task 1's `board_stem`, `ok_report`, `error_report`,
  `REPORTED_ERRORS`; Task 4's `RunDetacher`; `Clock.now()`.
- Produces: `DetachBoardService(preflight: BoardPreflightService, boards: BoardRunService, detacher: RunDetacher,
  clock: Clock)` with `run(*, root, base_branch, branch_prefix_of, max_concurrent=1, commands=(),
  allow_no_verification=False, launcher=None, isolation_warning=None, harness_timeout=None, harness_timeouts=None) ->
  dict[str, Any]` answering `{"board": True, "detached": True, "pid", "log", "report", "levels"}`. On the rig:
  `detach_boards(milestones: MilestoneRun | None = None) -> DetachBoardService`.

- [ ] **Step 1: Give the rig its builder**

In `tests/modules/runs/application/services/story_rig.py`, add
`from unlit.modules.runs.application.services.detach_board_service import DetachBoardService` before the
`detach_run_service` import, and this method right after `detach_runs`:

```python
    def detach_boards(self, milestones: MilestoneRun | None = None) -> DetachBoardService:
        return DetachBoardService(self.board_preflights(), self.board_runs(milestones), self.detacher, self.clock)
```

- [ ] **Step 2: Write the failing tests**

Create `tests/modules/runs/application/services/test_detach_board_service.py`:

```python
import json
from collections.abc import Sequence
from pathlib import Path
from typing import Any

import pytest

from tests.fakes.fake_graph_runner import FakeGraphRunner
from tests.modules.runs.application.services.board_seeds import board_prefix, board_tip, seed_board_milestone
from tests.modules.runs.application.services.story_rig import CLEAN_MERGE, NOW, ROOT, Rig, a_bare_rig
from tests.modules.runs.builders import a_board_prefix, a_plan_id
from unlit.modules.runs.application.logic.board_stem import board_stem
from unlit.modules.runs.application.logic.report_text import ok_report
from unlit.modules.runs.application.ports.graph_runner import GraphNode, GraphRun
from unlit.modules.runs.domain.claims import ClaimHolder
from unlit.modules.runs.domain.errors import (
    BoardLogExistsError,
    ClaimedError,
    DependencyCycleError,
    DetachRefusedError,
    MilestoneBlockersError,
)

M1, M2, M3 = a_plan_id(901), a_plan_id(902), a_plan_id(903)
STORIES = {901: 51, 902: 52, 903: 53}
PID = 4242
STEM = board_stem(NOW, ROOT)
LOG = Path(f"/data/boards/{STEM}.log")
REPORT = Path(f"/data/boards/{STEM}.report.json")
OTHER_RUN = "20260930T075900Z-0000beef"
REFUSED = DetachRefusedError("BlockingIOError", "[Errno 11] Resource temporarily unavailable")
EVERY_ARGUMENT: dict[str, Any] = {
    "commands": ["uv run pytest"],
    "allow_no_verification": True,
    "launcher": "bwrap",
    "isolation_warning": "bwrap is old",
    "harness_timeout": 600.0,
    "harness_timeouts": {"review": 900.0},
}


class RecordingMilestones:
    """A `MilestoneRun` that notes each call's keyword arguments, then raises `raises[id]` for a milestone that has an
    entry, and otherwise delegates to `run`."""

    def __init__(self, run: Any) -> None:
        self.run = run
        self.calls: dict[str, dict[str, Any]] = {}
        self.raises: dict[str, BaseException] = {}

    async def __call__(self, milestone: str, **given: Any) -> dict[str, Any]:
        self.calls[milestone] = given
        if milestone in self.raises:
            raise self.raises[milestone]
        return await self.run(milestone, **given)


class RaisingGraph(FakeGraphRunner):
    """A `GraphRunner` whose every run appends its nodes to `graphs`, then raises `error`."""

    def __init__(self, error: Exception) -> None:
        super().__init__()
        self.error = error

    async def run(self, nodes: Sequence[GraphNode]) -> GraphRun:
        self.graphs.append(tuple(nodes))
        raise self.error


def a_board(*milestones: tuple[int, tuple[int, ...]]) -> Rig:
    rig = a_bare_rig()
    for n, blocked_by in milestones:
        seed_board_milestone(rig.board.board, n, STORIES[n], blocked_by=blocked_by)
        rig.steps.merges[board_tip(rig.board.board, n, STORIES[n])] = CLEAN_MERGE
    return rig


def a_milestone_cycle() -> Rig:
    return a_board((901, (902,)), (902, (901,)))


def two_open_blockers() -> Rig:
    return a_board((901, ()), (902, ()), (903, (901, 902)))


def a_claimed_board() -> Rig:
    rig = a_board((901, ()))
    rig.records.claims = (ClaimHolder(key=f"card:{M1}", run_id=OTHER_RUN, pid=PID, host="box", heartbeat_at=NOW),)
    return rig


def a_chain() -> Rig:
    return a_board((901, ()), (902, (901,)))


def detach_board(rig: Rig, milestones: RecordingMilestones | None = None, **overrides: Any) -> dict[str, Any]:
    given: dict[str, Any] = {"root": ROOT, "base_branch": "main", "branch_prefix_of": a_board_prefix}
    given.update(overrides)
    return rig.detach_boards(milestones).run(**given)


def names(rig: Rig) -> list[str]:
    return [entry[0] for entry in rig.journal]


@pytest.mark.parametrize("make, overrides, error", [
    pytest.param(a_milestone_cycle, {}, DependencyCycleError, id="cycle"),
    pytest.param(two_open_blockers, {}, MilestoneBlockersError, id="two-open-blockers"),
    pytest.param(a_claimed_board, {}, ClaimedError, id="claim-conflict"),
    pytest.param(a_chain, {"max_concurrent": 0}, ValueError, id="max-concurrent-0"),
])
def test_a_board_preflight_refusal_detaches_nothing(make, overrides, error):
    rig, foreground = make(), make()
    with pytest.raises(error) as expected:
        foreground.board_preflights().preflight(
            root=ROOT, base_branch="main", branch_prefix_of=a_board_prefix, **overrides,
        )

    with pytest.raises(error) as caught:
        detach_board(rig, **overrides)

    assert (
        type(caught.value), str(caught.value), {"open_board_log", "detach"} & set(names(rig)), rig.runs(),
        rig.detacher.bodies,
    ) == (type(expected.value), str(expected.value), set(), [], [])


def test_the_board_is_handed_to_a_child_that_has_not_run():
    rig = a_chain()
    pre = a_chain().board_preflights().preflight(root=ROOT, base_branch="main", branch_prefix_of=a_board_prefix)

    payload = detach_board(rig)

    assert (list(payload.items()), rig.detacher.journal[-3:], rig.runs(), rig.detacher.reports, rig.graph.graphs) == (
        [
            ("board", True), ("detached", True), ("pid", PID), ("log", str(LOG)), ("report", str(REPORT)),
            ("levels", pre.levels_payload),
        ],
        [("open_board_log", STEM), ("detach", LOG), ("go", PID)],
        [],
        {},
        [],
    )


def test_the_board_child_writes_the_envelope_a_foreground_board_run_answers():
    rig, foreground = a_chain(), a_chain()
    answer = foreground.board_runs().run(root=ROOT, base_branch="main", branch_prefix_of=a_board_prefix)
    detach_board(rig)

    rig.detacher.bodies[0]()

    assert (rig.detacher.reports, answer["ok"], rig.journal[-1]) == ({REPORT: ok_report(answer)}, True, (
        "write_report", REPORT, ok_report(answer),
    ))


def test_the_board_child_forwards_every_run_argument_to_each_milestone():
    rig = a_chain()
    milestones = RecordingMilestones(rig.milestone_runs().run_async)
    detach_board(rig, milestones, max_concurrent=3, **EVERY_ARGUMENT)

    rig.detacher.bodies[0]()

    common = {"root": ROOT, **EVERY_ARGUMENT, "max_concurrent": 3}
    called = {milestone: {key: value for key, value in given.items() if key != "slots"}
              for milestone, given in milestones.calls.items()}
    assert (called, json.loads(rig.detacher.reports[REPORT])["data"]["ok"]) == (
        {
            M1: {**common, "base_branch": "main", "branch_prefix": board_prefix(901)},
            M2: {**common, "base_branch": f"{board_prefix(901)}-integrate", "branch_prefix": board_prefix(902)},
        },
        True,
    )


@pytest.mark.parametrize("raised", [
    pytest.param(RuntimeError("boom"), id="milestone-raises"),
    pytest.param(ClaimedError(ClaimHolder(key=f"card:{M1}", run_id=OTHER_RUN, pid=PID, host="box", heartbeat_at=NOW), NOW),
                 id="late-claim"),
])
def test_the_board_child_reports_an_escalated_milestone_inside_an_ok_envelope(raised):
    rig = a_chain()
    milestones = RecordingMilestones(rig.milestone_runs().run_async)
    milestones.raises[M1] = raised
    detach_board(rig, milestones)

    rig.detacher.bodies[0]()

    report = json.loads(rig.detacher.reports[REPORT])
    assert (report["ok"], report["data"]["ok"], report["data"]["milestones"]) == (
        True,
        False,
        [
            {"milestone_id": M1, "status": "escalated", "error": f"{type(raised).__name__}: {raised}"},
            {"milestone_id": M2, "status": "blocked", "blocked_by": [M1]},
        ],
    )


def test_a_reported_board_engine_error_is_an_error_report():
    rig = a_chain()
    rig.graph = RaisingGraph(ValueError("x"))
    detach_board(rig)

    answer = rig.detacher.bodies[0]()

    assert (answer, json.loads(rig.detacher.reports[REPORT])) == (
        None, {"ok": False, "error": {"type": "ValueError", "message": "x"}},
    )


def test_an_unreported_board_engine_error_writes_no_report():
    rig = a_chain()
    bug = RuntimeError("engine bug")
    rig.graph = RaisingGraph(bug)
    detach_board(rig)

    with pytest.raises(RuntimeError) as caught:
        rig.detacher.bodies[0]()

    assert (caught.value, rig.detacher.reports, "write_report" in names(rig)) == (bug, {}, False)


def test_a_board_with_nothing_open_still_hands_off():
    rig = a_bare_rig()

    payload = detach_board(rig)
    rig.detacher.bodies[0]()

    assert (
        payload["levels"], names(rig).count("detach"), names(rig).count("go"),
        json.loads(rig.detacher.reports[REPORT]), rig.runs(), rig.graph.graphs,
    ) == (
        [], 1, 1, {"ok": True, "data": {"ok": True, "board": True, "levels": [], "milestones": []}}, [], [],
    )


def test_an_existing_board_log_is_refused_and_nothing_is_detached():
    rig = a_chain()
    rig.detacher.taken.add(STEM)

    with pytest.raises(BoardLogExistsError) as caught:
        detach_board(rig)

    assert (caught.value.log, isinstance(caught.value, ValueError), rig.detacher.journal[-1], rig.detacher.bodies,
            rig.detacher.reports) == (LOG, True, ("open_board_log", STEM), [], {})


def test_a_refused_board_detach_raises_and_lets_nothing_go():
    rig = a_chain()
    rig.detacher.refusals["detach"] = REFUSED

    with pytest.raises(DetachRefusedError) as caught:
        detach_board(rig)

    assert (caught.value, rig.detacher.journal[-2:], "go" in names(rig), rig.detacher.reports) == (
        REFUSED, [("open_board_log", STEM), ("detach", LOG)], False, {},
    )
```

Run: `timeout 300 uv run pytest -q tests/modules/runs/application/services/test_detach_board_service.py`
Expected: collection error, `ModuleNotFoundError: No module named 'unlit.modules.runs.application.services.detach_board_service'`.

- [ ] **Step 3: Write the service**

Create `unlit/modules/runs/application/services/detach_board_service.py`:

```python
from collections.abc import Callable, Mapping, Sequence
from pathlib import Path
from typing import Any

from unlit.kernel.time import Clock
from unlit.modules.runs.application.logic.board_stem import board_stem
from unlit.modules.runs.application.logic.report_text import error_report, ok_report
from unlit.modules.runs.application.logic.reported_errors import REPORTED_ERRORS
from unlit.modules.runs.application.ports.run_detacher import RunDetacher
from unlit.modules.runs.application.services.board_preflight_service import BoardPreflightService
from unlit.modules.runs.application.services.board_run_service import BoardRunService
from unlit.modules.runs.domain.models import Launcher
from unlit.modules.runs.domain.published import CardNode


class DetachBoardService:
    """A board run whose preflight runs here and whose engine runs in a detached child that writes the board's report.
    A board run has no run id, lease or record of its own. Reaches the files and the child through `RunDetacher`, with
    time from `Clock`. Construction does nothing."""

    def __init__(
        self, preflight: BoardPreflightService, boards: BoardRunService, detacher: RunDetacher, clock: Clock,
    ) -> None:
        self._preflight = preflight
        self._boards = boards
        self._detacher = detacher
        self._clock = clock

    def run(
        self,
        *,
        root: Path,
        base_branch: str | None,
        branch_prefix_of: Callable[[CardNode], str],
        max_concurrent: int = 1,
        commands: Sequence[str] = (),
        allow_no_verification: bool = False,
        launcher: Launcher | None = None,
        isolation_warning: str | None = None,
        harness_timeout: float | None = None,
        harness_timeouts: Mapping[str, float] | None = None,
    ) -> dict[str, Any]:
        """Start a board run of the repository at `root` whose engine runs in a detached child, and answer
        `{"board": True, "detached": True, "pid", "log", "report", "levels"}`, `log` and `report` as text and `levels`
        the preflight's `levels_payload`.

        The board preflight runs first with `root`, `base_branch`, `branch_prefix_of` and `max_concurrent`, as
        `BoardRunService.run` runs it; its refusals propagate unchanged with nothing opened or detached. The board's
        log is then created under the stem `board_stem(<the clock read once>, root)`: `BoardLogExistsError` when it
        exists propagates with nothing detached. The child is detached with its output appended to that log; a
        `DetachRefusedError` propagates, the log staying as created. The child is then let go.

        The child runs `BoardRunService.engine` on this very preflight with the run arguments, no second board read and
        no claim check, and writes its answer to the report as `ok_report`; an error of `REPORTED_ERRORS` the engine
        raises is written as `error_report` and the child returns normally; any other exception propagates with no
        report written.
        """
        pre = self._preflight.preflight(
            root=root, base_branch=base_branch, branch_prefix_of=branch_prefix_of, max_concurrent=max_concurrent,
        )
        files = self._detacher.open_board_log(board_stem(self._clock.now(), pre.root))

        def body() -> None:
            try:
                payload = self._boards.engine(
                    pre,
                    commands=commands,
                    allow_no_verification=allow_no_verification,
                    launcher=launcher,
                    isolation_warning=isolation_warning,
                    harness_timeout=harness_timeout,
                    harness_timeouts=harness_timeouts,
                )
            except REPORTED_ERRORS as error:
                self._detacher.write_report(files.report, error_report(error))
                return
            self._detacher.write_report(files.report, ok_report(payload))

        child = self._detacher.detach(body, files.log)
        child.go()
        return {
            "board": True,
            "detached": True,
            "pid": child.pid,
            "log": str(files.log),
            "report": str(files.report),
            "levels": pre.levels_payload,
        }
```

- [ ] **Step 4: Run the tests and the gates**

Run: `timeout 300 uv run pytest -q tests/modules/runs`
Expected: PASS (14 tests in `test_detach_board_service.py`).
Run: `uv run ruff check && timeout 600 uv run xarch check --strict`
Expected: `All checks passed!` and `OK: no violations`.

- [ ] **Step 5: Commit**

```bash
git add unlit/modules/runs/application/services/detach_board_service.py tests/modules/runs/application/services/story_rig.py tests/modules/runs/application/services/test_detach_board_service.py
git commit -m "feat(runs): DetachBoardService, the board's preflight here and its engine in a detached child that reports"
```

---

### Task 7: The `Run` use case takes `detach`

Commit this task whole: the controller's constructor gains two arguments that `test_run.py`'s `controller(rig)` passes.

**Files:**
- Modify: `unlit/modules/runs/contract/commands.py`, `unlit/modules/runs/contract/results.py`,
  `unlit/modules/runs/contract/__init__.py`, `unlit/modules/runs/application/controller.py`
- Test: `tests/modules/runs/application/test_run.py` (`RN`), `tests/modules/runs/contract/test_commands.py`,
  `tests/modules/runs/contract/test_results.py`

**Interfaces:**
- Consumes: Task 5's `DetachRunService.card` / `.story` / `.milestone`, Task 6's `DetachBoardService.run`, the rig's
  `detach_runs()` and `detach_boards()`.
- Produces: `StartRun.detach: bool = False` (last field); `RunDetached(payload: dict[str, object])`, exported from
  `unlit.modules.runs.contract` and a member of `RunResult`; `RunsController(card, story, milestone, board, detached:
  DetachRunService, detached_board: DetachBoardService)`.

- [ ] **Step 1: Write the failing contract tests**

In `tests/modules/runs/contract/test_commands.py`:

- `FIELDS` ends `"harness_timeout", "harness_timeouts", "detach"]`;
- in `test_start_run_defaults_and_field_order`, the second assert becomes

```python
    assert (first.commands, first.allow_no_verification, first.launcher, first.isolation_warning, first.harness_timeout,
            first.harness_timeouts, first.detach) == ((), False, None, None, None, {}, False)
```

- in `test_commands_differ_by_any_field`, add `start != dataclasses.replace(start, detach=True),` after the
  `harness_timeouts` line, and the list ends `] == [True] * 9`.

In `tests/modules/runs/contract/test_results.py`:

- add `from typing import get_args` (with a blank line before `import pytest`), and `RunDetached,` (after
  `RepositoryBusy,`) and `RunResult,` (after `RunReported,`) to the contract import;
- add this row first after the `a report` row of `test_run_result_variants_compare_by_value`:

```python
    pytest.param(lambda: RunDetached({"run_id": "r1", "pid": 4242, "log": "/data/runs/r1/run.log", "detached": True}),
                 id="a detached run"),
```

- add these two lines after `RunReported({"ok": True}) != RunReported({"ok": False}),` in
  `test_run_results_differ_by_any_field`, and make it end `] == [True] * 27`:

```python
        RunDetached({"pid": 1}) != RunDetached({"pid": 2}),
        RunDetached({"pid": 1}) != RunReported({"pid": 1}),
```

- append:

```python


def test_a_detached_run_is_a_run_result():
    assert RunDetached in get_args(RunResult)
```

- [ ] **Step 2: Write the failing use case tests**

In `tests/modules/runs/application/test_run.py`:

- add `import dataclasses` before `from datetime import timedelta`;
- add `from unlit.modules.runs.application.logic.board_stem import board_stem` after the controller import;
- add `RunDetached,` after `RunCard,` in the contract import, and `BoardLogExistsError,` (before
  `CheckpointMismatchError,`) and `DetachRefusedError,` (after it) in the `domain.errors` import;
- add these helpers right before `def a_blocked_story`:

```python
def handed(run_id: str) -> dict[str, object]:
    return {"run_id": run_id, "pid": 4242, "log": f"/data/runs/{run_id}/run.log", "detached": True}


def board_handed(levels: list[dict[str, object]]) -> dict[str, object]:
    stem = board_stem(NOW, ROOT)
    return {
        "board": True, "detached": True, "pid": 4242, "log": f"/data/boards/{stem}.log",
        "report": f"/data/boards/{stem}.report.json", "levels": levels,
    }


def a_claimed_card() -> Rig:
    rig = a_rig()
    rig.records.claims = (ClaimHolder(key=f"card:{A1}", run_id=OTHER_RUN, pid=4242, host="box", heartbeat_at=BEAT),)
    return rig
```

- `controller(rig)` passes the two new services:

```python
def controller(rig: Rig) -> RunsController:
    return RunsController(
        rig.card_runs(), StoryRunService(rig.preflights(), rig.engine()), rig.milestone_runs(), rig.board_runs(),
        rig.detach_runs(), rig.detach_boards(),
    )
```

- add, right before `CLAIMED = (`:

```python
CARD_CLAIMED = (
    f"card {A1} is being driven by run {OTHER_RUN} (pid 4242 on box, heartbeat 12s ago); wait for it, or"
    f" `unlit pause {OTHER_RUN}`"
)
```

- in `RUN`, after the row `a board run with one milestone done is reported`, add:

```python
    pytest.param(a_rig, start(RunCard(A1, PREFIX), detach=True), RunDetached(handed(CARD_RUN_ID)),
                 id="a detached card run is handed off"),
    pytest.param(a_rig, start(RunStory(A, PREFIX), detach=True), RunDetached(handed(RUN_ID)),
                 id="a detached story run is handed off"),
    pytest.param(a_milestone_rig, start(MILESTONE_RUN, detach=True), RunDetached(handed(MILESTONE_RUN_ID)),
                 id="a detached milestone run is handed off"),
    pytest.param(a_one_milestone_board, start(RunBoard(a_board_prefix), detach=True),
                 RunDetached(board_handed([{"level": 0, "milestones": [M1]}])),
                 id="a detached board run is handed off"),
    pytest.param(a_bare_rig, start(RunBoard(a_board_prefix), detach=True), RunDetached(board_handed([])),
                 id="a detached board with nothing open is handed off"),
```

- in `RUN`, right before the row `a milestone another run claims`, add:

```python
    pytest.param(a_claimed_card, start(RunCard(A1, PREFIX)), Claimed(f"card:{A1}", OTHER_RUN, CARD_CLAIMED),
                 id="a card another run claims"),
```

- append at the end of the file:

```python
REFUSED_BEFORE_THE_HAND_OFF = [
    "an unknown story",
    "a story behind an open blocker",
    "an unknown milestone",
    "stories that block each other",
    "milestones that block each other",
    "a milestone behind two open milestones",
    "milestone-bound-zero",
    "board-blank-base",
    "relative-root",
    "a card with no parent",
    "a card another run claims",
    "a milestone another run claims",
    "a run another live process holds",
    "a board that is down",
    "a busy repository",
    "a failed fetch",
]
"""The ids of the `RUN` rows whose refusal comes before anything is opened or detached."""


@pytest.mark.parametrize("row", REFUSED_BEFORE_THE_HAND_OFF)
def test_a_refusal_is_the_same_with_or_without_detach(row):
    given, when, then = next(each.values for each in RUN if each.id == row)
    rig = given()

    answer = controller(rig).run(dataclasses.replace(when, detach=True))

    assert (answer, {"open_run_log", "open_board_log", "detach"} & {entry[0] for entry in rig.journal}) == (then, set())


def test_an_existing_board_log_is_a_refused_run():
    rig = a_one_milestone_board()
    rig.detacher.taken.add(board_stem(NOW, ROOT))

    answer = controller(rig).run(start(RunBoard(a_board_prefix), detach=True))

    assert answer == RunRefused(str(BoardLogExistsError(Path(f"/data/boards/{board_stem(NOW, ROOT)}.log"))))


def test_a_refused_detach_propagates_from_run():
    rig = a_rig()
    refused = DetachRefusedError("BlockingIOError", "[Errno 11] Resource temporarily unavailable")
    rig.detacher.refusals["detach"] = refused

    with pytest.raises(DetachRefusedError) as caught:
        controller(rig).run(start(RunCard(A1, PREFIX), detach=True))

    assert (caught.value, rig.journal[-1]) == (refused, ("release_handed_off", CARD_RUN_ID, "lease-token"))
```

- [ ] **Step 3: Run them to see them fail**

Run: `timeout 300 uv run pytest -q tests/modules/runs/contract tests/modules/runs/application/test_run.py`
Expected: collection errors, `ImportError: cannot import name 'RunDetached' from 'unlit.modules.runs.contract'`.

- [ ] **Step 4: Write the contract**

In `unlit/modules/runs/contract/commands.py`, the end of `StartRun`'s docstring becomes

```python
    attempt timeout in seconds, or `None`, and `harness_timeouts` its overrides per phase name. Each command has its own
    `harness_timeouts`. With `detach`, a fresh run's engine runs in a detached child and the start answers at once.
    """
```

and the field `detach: bool = False` is added as the last field, after
`harness_timeouts: Mapping[str, float] = field(default_factory=dict)`.

In `unlit/modules/runs/contract/results.py`, add before `class StoryNotFound`:

```python
@dataclass(frozen=True)
class RunDetached:
    """The run was handed to a detached child, and `payload` says where: a card, story or milestone run's `run_id`,
    `pid`, `log` and `detached`; a board run's `board`, `detached`, `pid`, `log`, `report` and `levels`."""

    payload: dict[str, object]


```

add `| RunDetached` as the second member of `RunResult` (right after `RunReported`), and make its docstring:

```python
"""What starting a run answers: `RunReported` with the run's report, `RunDetached` with a detached run's hand-off, or the
one variant naming why it stopped short."""
```

In `unlit/modules/runs/contract/__init__.py`, add `RunDetached,` to the `from unlit.modules.runs.contract.results
import (...)` list right before `RunIsLive,`, and `"RunDetached",` to `__all__` right after `"RunConfig",`.

- [ ] **Step 5: Write the controller**

Replace `unlit/modules/runs/application/controller.py` whole with:

```python
import asyncio
from typing import Any

from unlit.modules.runs.application.services.board_run_service import BoardRunService
from unlit.modules.runs.application.services.card_run_service import CardRunService
from unlit.modules.runs.application.services.detach_board_service import DetachBoardService
from unlit.modules.runs.application.services.detach_run_service import DetachRunService
from unlit.modules.runs.application.services.milestone_run_service import MilestoneRunService
from unlit.modules.runs.application.services.story_run_service import StoryRunService
from unlit.modules.runs.contract import (
    BlockerCycle,
    BoardFailed,
    CheckpointMismatched,
    Claimed,
    MilestoneBlockers,
    MilestoneNotFound,
    ParentlessCard,
    RecordsRefused,
    RepositoryBusy,
    RunCard,
    RunDetached,
    RunIsLive,
    RunMilestone,
    RunRefused,
    RunReported,
    RunResult,
    RunStory,
    SiblingsUnordered,
    StartRun,
    StoryBlocked,
    StoryNotFound,
    WalkFailed,
    WorkflowStepFailed,
)
from unlit.modules.runs.domain.errors import (
    BoardError,
    CensusOrderError,
    CheckpointMismatchError,
    ClaimedError,
    DependencyCycleError,
    MilestoneBlockersError,
    MilestoneNotFoundError,
    ParentlessCardError,
    RecordsRefusedError,
    RepositoryBusyError,
    RunIsLiveError,
    StoryBlockedError,
    StoryNotFoundError,
    SubtaskWalkError,
    WorkflowStepError,
)


class RunsController:
    """The runs module's use cases. Construction does nothing."""

    def __init__(
        self,
        card: CardRunService,
        story: StoryRunService,
        milestone: MilestoneRunService,
        board: BoardRunService,
        detached: DetachRunService,
        detached_board: DetachBoardService,
    ) -> None:
        self._card = card
        self._story = story
        self._milestone = milestone
        self._board = board
        self._detached = detached
        self._detached_board = detached_board

    def run(self, cmd: StartRun) -> RunResult:
        """Run `cmd`'s target once, fresh, to its end, and answer `RunReported` with its report, or the variant naming
        why it stopped short.

        A card, a milestone and a board run start no event loop of their own before their arguments are checked; a
        story run is driven in one event loop of its own, so calling `run` with a story target inside a running loop
        raises `RuntimeError`. With `cmd.detach` the run's engine runs in a detached child instead and the answer is
        `RunDetached` with the hand-off's payload; a detached run, a story run included, starts no event loop here.
        Every refusal and what is written are the run's, with or without `detach`: each `runs` error a fresh run can
        raise becomes its variant, its message `str(error)`; any other exception, `DetachRefusedError` included, and
        every `BaseException` that is not an `Exception`, propagates unchanged.
        """
        try:
            if cmd.detach:
                return RunDetached(self._detach(cmd))
            return RunReported(self._started(cmd))
        except StoryNotFoundError as error:
            return StoryNotFound(str(error))
        except StoryBlockedError as error:
            return StoryBlocked(error.story_id, error.blockers, str(error))
        except MilestoneNotFoundError as error:
            return MilestoneNotFound(str(error))
        except CensusOrderError as error:
            return SiblingsUnordered(str(error))
        except DependencyCycleError as error:
            return BlockerCycle(str(error))
        except MilestoneBlockersError as error:
            return MilestoneBlockers(str(error))
        except ValueError as error:
            return RunRefused(str(error))
        except ParentlessCardError as error:
            return ParentlessCard(str(error))
        except ClaimedError as error:
            return Claimed(error.key, error.run_id, str(error))
        except RunIsLiveError as error:
            return RunIsLive(error.run_id, str(error))
        except BoardError as error:
            return BoardFailed(str(error), error.error_type)
        except RecordsRefusedError as error:
            return RecordsRefused(error.kind, str(error))
        except RepositoryBusyError as error:
            return RepositoryBusy(error.repo, str(error))
        except WorkflowStepError as error:
            return WorkflowStepFailed(str(error))
        except SubtaskWalkError as error:
            return WalkFailed(str(error))
        except CheckpointMismatchError as error:
            return CheckpointMismatched(str(error))

    def _started(self, cmd: StartRun) -> dict[str, Any]:
        given = _arguments(cmd)
        target = cmd.target
        if isinstance(target, RunCard):
            return self._card.run(target.card_id, branch_prefix=target.branch_prefix, **given)
        if isinstance(target, RunStory):
            return asyncio.run(self._story.run(target.story, branch_prefix=target.branch_prefix, **given))
        if isinstance(target, RunMilestone):
            return self._milestone.run(
                target.milestone, branch_prefix=target.branch_prefix, max_concurrent=target.max_concurrent, **given,
            )
        return self._board.run(branch_prefix_of=target.branch_prefix_of, max_concurrent=target.max_concurrent, **given)

    def _detach(self, cmd: StartRun) -> dict[str, Any]:
        given = _arguments(cmd)
        target = cmd.target
        if isinstance(target, RunCard):
            return self._detached.card(target.card_id, branch_prefix=target.branch_prefix, **given)
        if isinstance(target, RunStory):
            return self._detached.story(target.story, branch_prefix=target.branch_prefix, **given)
        if isinstance(target, RunMilestone):
            return self._detached.milestone(
                target.milestone, branch_prefix=target.branch_prefix, max_concurrent=target.max_concurrent, **given,
            )
        return self._detached_board.run(
            branch_prefix_of=target.branch_prefix_of, max_concurrent=target.max_concurrent, **given,
        )


def _arguments(cmd: StartRun) -> dict[str, Any]:
    return {
        "root": cmd.root,
        "base_branch": cmd.base_branch,
        "commands": cmd.commands,
        "allow_no_verification": cmd.allow_no_verification,
        "launcher": cmd.launcher,
        "isolation_warning": cmd.isolation_warning,
        "harness_timeout": cmd.harness_timeout,
        "harness_timeouts": cmd.harness_timeouts,
    }
```

(`_arguments` is the argument dict `_started` built inline before; `_started` now calls it too.)

- [ ] **Step 6: Run the tests and the gates**

Run: `timeout 300 uv run pytest -q tests/modules/runs`
Expected: PASS (`test_run.py` 49 tests: `test_run` 29 rows, 16 rows of the detach refusal table, four more;
contract tests 28).
Run: `uv run ruff check && timeout 600 uv run xarch check --strict`
Expected: `All checks passed!` and `OK: no violations`. (A parametrize table written as a comprehension over `RUN`
fails `scenario-coverage`: keep `REFUSED_BEFORE_THE_HAND_OFF` a literal list.)

- [ ] **Step 7: Commit**

```bash
git add unlit/modules/runs/contract/commands.py unlit/modules/runs/contract/results.py unlit/modules/runs/contract/__init__.py unlit/modules/runs/application/controller.py tests/modules/runs/application/test_run.py tests/modules/runs/contract/test_commands.py tests/modules/runs/contract/test_results.py
git commit -m "feat(runs): StartRun.detach answered as RunDetached, every refusal the same with or without it"
```

---

### Task 8: The test map, the findings, the README counts and the deviation

**Files:**
- Modify: `docs/project/engine-test-map/test_orchestrate.md`, `docs/project/engine-test-map/test_cli.md`,
  `docs/project/engine-test-map/test_detach.md`, `docs/project/engine-test-map/README.md`,
  `docs/project/engine-deviations.md`

**Interfaces:**
- Consumes: every test name of Tasks 1-7.
- Produces: no code. The three meta-tests of `tests/architecture/` hold the result.

- [ ] **Step 1: Rewrite the map rows, findings and names**

Run from the repository root (not committed); it asserts each anchor it replaces exists exactly once:

```bash
python3 - <<'PYEOF'
import re
from pathlib import Path

ORCH = Path("docs/project/engine-test-map/test_orchestrate.md")
CLI = Path("docs/project/engine-test-map/test_cli.md")
DETACH = Path("docs/project/engine-test-map/test_detach.md")

ORCH_ROWS = {
    9875: ("reshaped", "`RN::test_a_refusal_is_the_same_with_or_without_detach`, `DX::test_a_refused_detached_milestone_run_forks_nothing`", "`RN` row `an unknown milestone`, `DX` row `unknown`: the same variant and text with `detach`, nothing opened or detached"),
    9897: ("reshaped", "`RN::test_a_refusal_is_the_same_with_or_without_detach`, `DX::test_a_refused_detached_milestone_run_forks_nothing`", "`RN` row `stories that block each other`, `DX` row `sibling-cycle`"),
    9923: ("reshaped", "`DX::test_a_detached_milestone_run_records_and_leases_the_plan_and_drives_nothing_here`", "the lease's pid is `set_holder`'s journal entry; the log's mode is `harness`'s (`test_detach.md`), the real lease row the replay's (Finding 48)"),
    9963: ("reshaped", "`DX::test_the_detached_milestone_child_drives_the_recorded_plan_and_reports_it`", "the child's body is run in the test; a real fork is the replay's (Finding 48)"),
    10090: ("reshaped", "`DB::test_a_board_preflight_refusal_detaches_nothing`", "rows `cycle`, `two-open-blockers`, `claim-conflict`, `max-concurrent-0`"),
    10112: ("reshaped", "`DB::test_the_board_is_handed_to_a_child_that_has_not_run`", "the stem is `BS`'s; the files' folder and mode are `harness`'s (`test_detach.md`)"),
    10144: ("reshaped", "`DB::test_the_board_child_writes_the_envelope_a_foreground_board_run_answers`", "the report's text is `TX`'s; the file on disk is `harness`'s"),
    10169: ("reshaped", "`DB::test_the_board_child_forwards_every_run_argument_to_each_milestone`", "the bound too"),
    10210: ("reshaped", "`DB::test_the_board_child_reports_an_escalated_milestone_inside_an_ok_envelope`", "rows `milestone-raises`, `late-claim`"),
    10232: ("reshaped", "`DB::test_a_reported_board_engine_error_is_an_error_report`", "`am`'s `HANDLED` is `REPORTED_ERRORS` (`RE`)"),
    10254: ("reshaped", "`DB::test_an_unreported_board_engine_error_writes_no_report`", "the traceback in the log is the replay's (Finding 48)"),
    10273: ("reshaped", "`DB::test_a_board_with_nothing_open_still_hands_off`", ""),
    10292: ("reshaped", "`DB::test_an_existing_board_log_is_refused_and_nothing_is_detached`", "the exclusive create is `harness`'s"),
    10842: ("reshaped", "`DX::test_the_detached_story_child_drives_only_the_story_and_reports_no_integrate`", "the child's body is run in the test; a real fork is the replay's (Finding 48)"),
    10901: ("reshaped", "`DX::test_a_refused_detached_story_run_forks_nothing`", "row `blocked`"),
    10943: ("reshaped", "`DX::test_a_detached_story_run_records_the_plan_and_drives_nothing_here`", "the launcher `bwrap` the command resolved is card `6770729a`'s"),
    10995: ("reshaped", "`DX::test_a_refused_detached_story_run_forks_nothing`, `RN::test_a_refusal_is_the_same_with_or_without_detach`", "`DX` rows `blocked`, `unknown`; `RN` rows `a story behind an open blocker`, `an unknown story`"),
    11017: ("reshaped", "`BR::test_every_run_argument_reaches_each_milestone`, `DB::test_the_board_child_forwards_every_run_argument_to_each_milestone`", "the board half is `BR`'s, the `detach_board` half `DB`'s"),
}

CLI_ROWS = {
    13966: ("reshaped", "`KR::test_a_card_run_ends`, `KR::test_commands_given_as_a_list_reach_the_driver_as_a_tuple_and_the_run_row_as_a_list`, `DX::test_every_run_argument_reaches_the_card_preflight`", "the `run_card` half: `KR` (the service hands every flag to the preflight); the detach half: `DX`"),
    13993: ("reshaped", "`KR::test_the_driver_is_built_once_from_the_recorded_started_run`, `DX::test_every_run_argument_reaches_the_card_preflight`", "the `run_card` half: `KR` row `launcher-and-warning`; the detach half: `DX`"),
    17678: ("reshaped", "`KR::test_the_driver_is_built_once_from_the_recorded_started_run`, `DX::test_every_run_argument_reaches_the_card_preflight`", "the `run_card` half: `KR` rows `default-and-per-phase`, `per-phase-alone`; the detach half: `DX`"),
    14498: ("reshaped", "`HO::test_the_child_adopts_runs_the_engine_reports_then_releases`", "the records closed after the release are `RunRecords.adopt`'s contract; the adapter is card `67fd98f3`'s (`test_orchestrate.md` Finding 46)"),
    14537: ("reshaped", "`HO::test_the_child_reports_a_reported_error_under_the_lease_and_returns`", "`am`'s `UnknownCardError` is not a `runs` error: rows `a-value-error`, `a-claim`, `a-refused-store` stand for `HANDLED`"),
    14559: ("reshaped", "`HO::test_a_crashing_child_writes_no_report_and_still_releases`", ""),
    14580: ("reshaped", "`HO::test_a_refused_detach_releases_the_handed_off_lease_and_raises`, `PR::test_release_handed_off_is_journalled`", "claims, then lease, then the records closed is the adapter's (`test_orchestrate.md` Finding 46)"),
    15651: ("reshaped", "`DX::test_the_detached_card_child_reports_the_foreground_payload_then_releases`", "the report is `ok_report` of the payload a foreground run of the same board answers"),
    15691: ("reshaped", "`RN::test_a_refusal_is_the_same_with_or_without_detach`, `DX::test_a_card_preflight_refusal_opens_and_detaches_nothing`", "`RN` row `a card with no parent`, `DX` row `parentless`"),
    15709: ("reshaped", "`RN::test_a_refusal_is_the_same_with_or_without_detach`, `DX::test_a_card_preflight_refusal_opens_and_detaches_nothing`", "`RN` row `a card another run claims`, `DX` row `claimed`"),
    15741: ("reshaped", "`DX::test_a_failed_detach_releases_the_claims_and_lease`, `HO::test_a_refused_detach_releases_the_handed_off_lease_and_raises`", "the error is `DetachRefusedError`, not an `OSError` ([engine-deviations.md](../engine-deviations.md#a-refused-detach-raises-detachrefusederror)); no envelope is the `run` command's, card `76c49443`"),
    15761: ("reshaped", "`DX::test_a_run_log_that_cannot_be_opened_releases_through_the_recorded_stage`", "the error is `DetachRefusedError`, not an `OSError` ([engine-deviations.md](../engine-deviations.md#a-refused-detach-raises-detachrefusederror))"),
    15788: ("reshaped", "`HO::test_a_failed_holder_update_aborts_the_child_and_releases`", ""),
    15597: ("left", "", "the listing it reads is `RR::test_a_projects_runs_newest_first_with_progress_and_project`'s; the hand-off's order and payload are `DX::test_a_detached_card_run_records_holds_opens_hands_off_and_detaches_driving_nothing` and `HO::test_the_child_is_detached_only_after_the_hold_is_closed_then_pointed_at_then_let_go`; one envelope on stdout is card `76c49443`'s, the host in the lease row card `67fd98f3`'s"),
}

CLI_RENOTED = [14288, 14304, 14321, 14334, 14398, 14420, 14458, 14473, 15636, 15812, 15833, 15953, 15962, 16582, 16858]


def rewrite_rows(text: str, rows: dict[int, tuple[str, str, str]]) -> str:
    lines = text.split("\n")
    seen: set[int] = set()
    for index, line in enumerate(lines):
        found = re.match(r"\| `(test_\w+):(\d+)` \|", line)
        if found is None or int(found[2]) not in rows:
            continue
        verdict, unlit, note = rows[int(found[2])]
        lines[index] = f"| `{found[1]}:{found[2]}` | {verdict} | {unlit} | {note} |".replace("|  |", "| |")
        seen.add(int(found[2]))
    missing = set(rows) - seen
    assert not missing, missing
    return "\n".join(lines)


def renote(text: str, numbers: list[int], note: str) -> str:
    lines = text.split("\n")
    seen: set[int] = set()
    for index, line in enumerate(lines):
        found = re.match(r"\| `(test_\w+):(\d+)` \| left \| \| (.*) \|$", line)
        if found is None or int(found[2]) not in numbers:
            continue
        lines[index] = f"| `{found[1]}:{found[2]}` | left | | {note} |"
        seen.add(int(found[2]))
    missing = set(numbers) - seen
    assert not missing, missing
    return "\n".join(lines)


def replace_once(text: str, old: str, new: str) -> str:
    assert text.count(old) == 1, old
    return text.replace(old, new)


orch = ORCH.read_text()
orch = replace_once(orch, "`74a873fc`, `736d7362`, `75120e02`, `87bdacd7`.", "`74a873fc`, `736d7362`, `75120e02`, `87bdacd7`,\n`bfe79a91`.")
orch = replace_once(orch, "`RN` is\n`tests/modules/runs/application/test_run.py`.", """`RN` is
`tests/modules/runs/application/test_run.py`, `KR` is
`tests/modules/runs/application/services/test_card_run_service.py`, `HO` is
`tests/modules/runs/application/services/test_hand_off_service.py`, `DX` is
`tests/modules/runs/application/services/test_detach_run_service.py`, `DB` is
`tests/modules/runs/application/services/test_detach_board_service.py`, `RD` is
`tests/modules/runs/application/ports/test_run_detacher.py`, `BS` is
`tests/modules/runs/application/logic/test_board_stem.py`, `TX` is
`tests/modules/runs/application/logic/test_report_text.py`, `RE` is
`tests/modules/runs/application/logic/test_reported_errors.py`, `AF` is
`tests/modules/runs/application/logic/test_assert_fresh_milestone_run.py`, `DT` is
`tests/modules/runs/domain/test_detach.py`.""")
orch = replace_once(orch, """44. The `Run` use case takes resolved values only and starts a fresh run only (`RN::test_run`): `--dry-run`,
    `--detach`, the profile's values and the `Resume` use case are S7's and S8's. Closed by card `76c49443`.""", """44. The `Run` use case takes resolved values only and starts a fresh run only (`RN::test_run`): `--dry-run`, the
    `run` command's `--detach` flag and its usage errors, the profile's values and the `Resume` use case are S7's and
    S8's; the `Run` use case's `detach` is card `bfe79a91`'s
    (`RN::test_a_refusal_is_the_same_with_or_without_detach`). Closed by card `76c49443`.""")
orch = replace_once(orch, """    exit code; the `run` command does that. Closed by card `76c49443`.
""", """    exit code; the `run` command does that. Closed by card `76c49443`.
46. `RunRecords.hand_off`, `adopt`, `set_holder` and `release_handed_off` have a fake and no adapter (`RP`); `runstore`'s
    contract has no use case for them, and its `Lease` already adopts and sets a holder. Closed by card `67fd98f3`.
47. The child's report renders the envelope as `am`'s `render` did, with `type` the raised error's class name (`TX`);
    the `run` command's foreground envelope for the same refusal must render and name it the same, or a detached and a
    foreground refusal differ. Closed by card `76c49443`.
48. The real fork, the real `run.log` and `report.json` at mode 0600, a lease row naming the child's pid and this host,
    and a child that adopts the lease over its own store are proved together only end to end (`detached_*`,
    `story_detached_*`, `detached_board*`). Milestone 5: the replay.
49. The adapter `HarnessRunDetacher`, which would carry `RunDetacher` to `harness`'s `OpenRunLog`, `OpenBoardLog`,
    `WriteReport` and `Detach` (`LogOpened` as `RunFiles`, `BoardLogTaken` as `BoardLogExistsError`, `DetachRefused` as
    `DetachRefusedError`, `Detached` as `Child`), is not built: its import of `unlit.modules.harness.contract` closes the
    import cycle `runs → harness → runstore → runs` of [test_runs.md, Finding 4](test_runs.md#findings), which
    `xarch check --strict` refuses. `RunDetacher` is proved over `FakeRunDetacher` (`RD`), and every service over it.
    Closed by card `67fd98f3`.
""")
orch = replace_once(orch, """| (none: `am`'s entries were functions) | the `Run` use case: one fresh run of a card, a story, a milestone or the board, answered as a result | `runs/application/controller.py`: `RunsController.run`; command `StartRun`, result `RunResult` (`runs/contract/`) |
""", """| (none: `am`'s entries were functions) | the `Run` use case: one fresh run of a card, a story, a milestone or the board, answered as a result | `runs/application/controller.py`: `RunsController.run`; command `StartRun`, result `RunResult` (`runs/contract/`) |
| `_detach_recorded` (2566), `detach_milestone` (2608), `detach_story` (2658) | a fresh story or milestone run recorded here, its engine in a detached child | `runs/application/services/detach_run_service.py`: `DetachRunService.story`, `.milestone` and its private recorded hand-off; the fresh run's checks in `runs/application/logic/assert_fresh_milestone_run.py`; the child in `HandOffService` |
| `BoardLogExistsError` (3120) | a board log that already exists | `runs/domain/errors.py` |
| `detach_board` (3130) | a board run whose engine runs in a detached child | `runs/application/services/detach_board_service.py`: `DetachBoardService.run`; the stem in `runs/application/logic/board_stem.py` |
""")
orch = rewrite_rows(orch, ORCH_ROWS)
ADDED_ORCH = """| `BS::test_the_stem_is_the_run_id_time_a_dash_and_the_roots_project_digest` | the board's stem |
| `BS::test_two_roots_or_two_seconds_give_two_stems` | the stem tells repositories and seconds apart |
| `TX::test_an_ok_report_is_one_line_of_sorted_json_with_a_path_as_its_text` | the ok report's rendering |
| `TX::test_an_error_report_names_the_errors_own_class_and_its_text` | rows `a-builtin-error`, `a-runs-error` |
| `RE::test_reported_errors` | the errors a child reports, one row per error the controller maps, and three it does not |
| `AF::test_a_bad_fresh_milestone_run_is_refused` | the fresh milestone run's checks, moved out of `MilestoneRunService.run` |
| `AF::test_good_arguments_pass` | good arguments pass the checks |
| `DT::test_a_detach_value_is_equal_by_value_and_frozen` | `RunFiles` and `Child` |
| `DT::test_detach_values_differ_by_any_field` | `RunFiles` and `Child` differ by any field |
| `DE::test_an_existing_board_log_is_a_value_error_naming_the_log` | `BoardLogExistsError` |
| `DE::test_a_refused_detach_keeps_its_kind_and_message` | `DetachRefusedError` |
| `RP::test_a_handed_off_hold_closes_on_exit_and_releases_nothing` | the fake's `hand_off` |
| `RP::test_an_adopted_lease_is_released_on_every_exit` | the fake's `adopt`, rows `clean`, `exception` |
| `RP::test_a_refused_adopt_raises_and_releases_nothing` | the fake's refused `adopt` |
| `RP::test_set_holder_is_journalled_and_raises_its_refusal` | the fake's `set_holder` |
| `RP::test_release_handed_off_is_journalled` | the fake's `release_handed_off` |
| `RD::test_a_run_log_is_named_in_the_runs_folder` | the fake's `open_run_log` |
| `RD::test_a_board_log_is_named_in_the_boards_folder` | the fake's `open_board_log` |
| `RD::test_a_taken_stem_raises_board_log_exists_naming_the_existing_log` | the fake's taken stem |
| `RD::test_a_report_is_kept_by_its_path` | the fake's `write_report` |
| `RD::test_a_detached_child_keeps_its_body_and_journals_go_and_abort_with_its_pid` | the fake's `detach`, `go` and `abort` |
| `RD::test_a_refusal_is_raised_after_its_entry_is_appended` | the fake's refusals, one row per method |
| `KR::test_recorded_holds_then_records_started_and_yields_the_token` | `CardRunService.recorded` |
| `KR::test_engine_inside_recorded_answers_what_run_answers` | `recorded` then `engine` is `run` |
| `HO::test_the_detached_body_is_the_child_of_this_run` | the body handed to `detach` runs `child` for this run |
| `HO::test_a_refused_adopt_runs_no_engine_and_writes_no_report` | a refused adopt |
| `HO::test_a_refused_report_write_propagates_and_still_releases` | a refused report write |
| `DB::test_a_refused_board_detach_raises_and_lets_nothing_go` | a refused board detach |
| `RN::test_an_existing_board_log_is_a_refused_run` | `BoardLogExistsError` is `RunRefused` through `Run` |
| `RN::test_a_refused_detach_propagates_from_run` | `DetachRefusedError` leaves the controller, the lease released |
| `tests/modules/runs/contract/test_results.py::test_a_detached_run_is_a_run_result` | `RunDetached` is a `RunResult` |
"""
orch = orch.rstrip("\n") + "\n" + ADDED_ORCH
ORCH.write_text(orch)

cli = CLI.read_text()
cli = replace_once(cli, "`ad21bc77`, `0a562e16`.", "`ad21bc77`, `0a562e16`, `bfe79a91`.")
cli = replace_once(cli, "`PW` is `tests/modules/runs/application/ports/test_subtask_walker.py`.", """`PW` is `tests/modules/runs/application/ports/test_subtask_walker.py`.

For the detached runs: `HO` is `tests/modules/runs/application/services/test_hand_off_service.py`; `DX` is
`tests/modules/runs/application/services/test_detach_run_service.py`; `RN` is
`tests/modules/runs/application/test_run.py`.""")
cli = replace_once(cli, """| `card_run_status` | `unlit/modules/runs/application/logic/card_run_status.py` |
""", """| `card_run_status` | `unlit/modules/runs/application/logic/card_run_status.py` |
| `release_handed_off` | `RunRecords.release_handed_off`, called by `HandOffService.hand_off` (`test_orchestrate.md` Finding 46) |
| `run_detached_child` | `HandOffService.child` in `unlit/modules/runs/application/services/hand_off_service.py` |
| `hand_off_to_child` | `HandOffService.hand_off` |
| `detach_card` | `DetachRunService.card` in `unlit/modules/runs/application/services/detach_run_service.py`, over `CardRunService.recorded` and `.engine` |
""")
cli = rewrite_rows(cli, CLI_ROWS)
cli = renote(cli, CLI_RENOTED, "card 03.5.8.5: the `run` command")
CLI.write_text(cli)

detach = DETACH.read_text()
detach = replace_once(detach, """   `cli.py` (`hand_off_to_child`, `run_detached_child`) and `orchestrate.py` (`detach_board`, `_detach_recorded`).
   Milestone 5.""", """   `cli.py` (`hand_off_to_child`, `run_detached_child`) and `orchestrate.py` (`detach_board`, `_detach_recorded`).
   `runs` carries them now: `HandOffService` (`test_hand_off_service.py`), `DetachRunService`
   (`test_detach_run_service.py`), `DetachBoardService` (`test_detach_board_service.py`) and `board_stem`
   (`test_board_stem.py`). Closed by card `bfe79a91`.""")
detach = replace_once(detach, """   the port `Detacher`, unchecked. Milestone 5.""", """   the port `Detacher`, unchecked. `HandOffService.hand_off` is called only after the hold handed the lease off and
   closed its records (`test_hand_off_service.py::test_the_child_is_detached_only_after_the_hold_is_closed_then_pointed_at_then_let_go`).
   Closed by card `bfe79a91`.""")
detach = replace_once(detach, """   command, and no command calls them yet. Milestone 5.""", """   command, and no command calls them yet. Closed by card `67fd98f3`.""")
DETACH.write_text(detach)
PYEOF
```

It rewrites the 18 `card 03.5.7.1` rows of `test_orchestrate.md` (17 `left` → `reshaped`, and `t:11017`'s
`detach_board` half), adds the abbreviations `KR`, `HO`, `DX`, `DB`, `RD`, `BS`, `TX`, `RE`, `AF`, `DT`, the
`## Where each name went` rows for `_detach_recorded`, `detach_milestone`, `detach_story`, `BoardLogExistsError` and
`detach_board`, Findings 46-49, the amended Finding 44 and 31 `## Added` rows; in `test_cli.md` the 14 rows of §7, the
fifteen re-noted `card 03.5.8.5` rows, the abbreviations `HO`, `DX`, `RN` and four `## Where each name went` rows; and
the endings of `test_detach.md` Findings 1-3.

- [ ] **Step 2: Run the map meta-tests**

Run: `timeout 300 uv run pytest -q tests/architecture/test_map_rows_name_real_tests.py tests/architecture/test_findings_name_their_closing.py tests/architecture/test_no_wall_clock.py`
Expected: PASS.

- [ ] **Step 3: The README and the deviation**

Run from the repository root (not committed); it needs Task 4 committed, for the deviation's commit:

```bash
python3 - <<'PYEOF'
import subprocess
from pathlib import Path

README = Path("docs/project/engine-test-map/README.md")
DEVIATIONS = Path("docs/project/engine-deviations.md")


def replace_once(text: str, old: str, new: str) -> str:
    assert text.count(old) == 1, old
    return text.replace(old, new)


readme = README.read_text()
readme = replace_once(readme, """3. Nothing calls the detach use cases yet: the `--detach` hand-off, the lease hand-off, the board stem and the
   `BoardLogExistsError` message live in `am`'s `cli.py` and `orchestrate.py`. Milestone 5.
   [test_detach.md, Finding 1](test_detach.md#findings)
4. `am`'s caller rule that no sqlite connection and no heartbeat thread is alive at the fork is a docstring obligation
   on the port `Detacher`, unchecked. Milestone 5. [test_detach.md, Finding 2](test_detach.md#findings)
5. The bootstrap wiring of `HarnessController`'s detach use cases to `runstore` has no test, since no command calls
   them yet. Milestone 5. [test_detach.md, Finding 3](test_detach.md#findings)""", """3. Nothing calls the detach use cases yet: the `--detach` hand-off, the lease hand-off, the board stem and the
   `BoardLogExistsError` message live in `am`'s `cli.py` and `orchestrate.py`. `runs` carries them now. Closed by card
   `bfe79a91`. [test_detach.md, Finding 1](test_detach.md#findings)
4. `am`'s caller rule that no sqlite connection and no heartbeat thread is alive at the fork is a docstring obligation
   on the port `Detacher`; `HandOffService` detaches only after the hold closed its records. Closed by card
   `bfe79a91`. [test_detach.md, Finding 2](test_detach.md#findings)
5. The bootstrap wiring of `HarnessController`'s detach use cases to `runstore` has no test, since no command calls
   them yet. Closed by card `67fd98f3`. [test_detach.md, Finding 3](test_detach.md#findings)""")
readme = replace_once(readme, "| [test_cli.md](test_cli.md) | `tests/test_cli.py`, its milestone-5 rows | `7cccc24d`, `ad21bc77`, `0a562e16` | 58 | 45 | 13 | 22 |",
                      "| [test_cli.md](test_cli.md) | `tests/test_cli.py`, its milestone-5 rows | `7cccc24d`, `ad21bc77`, `0a562e16`, `bfe79a91` | 69 | 58 | 11 | 22 |")
readme = replace_once(readme, "| [test_orchestrate.md](test_orchestrate.md) | `tests/test_orchestrate.py` | `74a873fc`, `8742a042`, `977475a8`, `2fe248df`, `736d7362`, `75120e02`, `87bdacd7` | 376 | 337 | 39 | 191 |",
                      "| [test_orchestrate.md](test_orchestrate.md) | `tests/test_orchestrate.py` | `74a873fc`, `8742a042`, `977475a8`, `2fe248df`, `736d7362`, `75120e02`, `87bdacd7`, `bfe79a91` | 376 | 354 | 22 | 222 |")
readme = replace_once(readme, """The `test_cli.md` row counts only the `test_cli` rows milestone-5 cards have mapped (three by `7cccc24d`, ten by
`ad21bc77`, forty-five by `0a562e16`, thirteen of them `left`, with 22 `## Added` rows); later cards add theirs.""", """The `test_cli.md` row counts only the `test_cli` rows milestone-5 cards have mapped (three by `7cccc24d`, ten by
`ad21bc77`, forty-five by `0a562e16`, eleven by `bfe79a91`, eleven of them `left`, with 22 `## Added` rows); later
cards add theirs. The `left` rows `bfe79a91` only re-noted for card 03.5.8.5 are not counted.""")
README.write_text(readme)

commit = subprocess.run(
    ["git", "log", "--format=%h", "-1", "--", "unlit/modules/runs/application/services/hand_off_service.py"],
    capture_output=True, text=True, check=True,
).stdout.strip()
assert commit, "commit Task 4 (hand_off_service.py) before running this script"
DEVIATIONS.write_text(DEVIATIONS.read_text().rstrip("\n") + f"""

## A refused detach raises `DetachRefusedError`

- **`am`.** A run log that cannot be created, or a fork that fails, propagates its `OSError` (`PermissionError`,
  `BlockingIOError`, ...) out of `detach_card`, `_detach_recorded` and `detach_board`, after releasing the claims and
  the lease where one is held.
- **`unlit`.** `harness` answers `DetachRefused`, and `runs` raises `DetachRefusedError(kind, message)`, its text
  `<kind>: <message>`, after the same releases; the `Run` use case lets it propagate.
- **Differs from.** `test_cli` `t:15741` and `t:15761` assert `isinstance(result.exception, OSError)`. The pins are
  `tests/modules/runs/application/services/test_detach_run_service.py::test_a_run_log_that_cannot_be_opened_releases_through_the_recorded_stage`
  and
  `tests/modules/runs/application/services/test_hand_off_service.py::test_a_refused_detach_releases_the_handed_off_lease_and_raises`.
- **Commit.** `{commit}`.
- **Milestone 5.** No recording holds a failed fork; the replay expects nothing.
""")
PYEOF
```

It closes the README's "Milestone 3: findings" entries 3-5 (`test_detach.md`), moves the milestone-5 counts
(`test_cli.md` 69 | 58 | 11 | 22, `test_orchestrate.md` 376 | 354 | 22 | 222, both adding card `bfe79a91`), and appends
the section "A refused detach raises `DetachRefusedError`" to `docs/project/engine-deviations.md`, its anchor
`#a-refused-detach-raises-detachrefusederror` being the one `test_cli.md`'s rows `t:15741` and `t:15761` link to.

- [ ] **Step 4: Run every gate**

Run: `timeout 900 uv run pytest -q && uv run ruff check && timeout 600 uv run xarch check --strict`
Expected: `11754 passed`, `All checks passed!`, `OK: no violations`.

- [ ] **Step 5: Commit**

```bash
git add docs/project/engine-test-map/test_orchestrate.md docs/project/engine-test-map/test_cli.md docs/project/engine-test-map/test_detach.md docs/project/engine-test-map/README.md docs/project/engine-deviations.md
git commit -m "docs(test-map): the detached runs' rows, Findings 46-49, test_detach Findings 1-3 closed, one deviation"
```

---

## Self-review

1. **Spec coverage.** §4.1 → Task 2; §4.2 the values and errors → Task 1, the port and fake → Task 4, the adapter →
   not built (Notes, deviation 1; Finding 49); §4.3 → Task 3; §4.4 → Task 4; §4.5 → Task 5; §4.6 → Task 6; §4.7 →
   Task 1; §4.8 → Task 7; §6's tests → Tasks 1-7 under the names §6 gives, `DR` written `DX` and `RT` written `TX`
   (Notes, deviation 3), `HD` dropped with the adapter; §7 → Task 8 Steps 1 and 3; §8 → Task 8 Step 3. `t:15597` stays
   `left` naming `DX` and `HO`; `t:14537`'s row says `UnknownCardError` is not a `runs` error.
2. **Placeholder scan.** Every code step carries the code that ran in the dry run; the deviation's commit is computed
   by the script from `git log`, which is why Task 8 needs Task 4 committed.
3. **Type consistency.** `RunFiles(log, report)`, `Child(pid, go, abort)`, `hand_off(*, run_id, token, files, engine)`,
   `child(*, run_id, token, report, engine)`, `DetachRunService(cards, card_preflight, story_preflight,
   milestone_preflight, engine, records, detacher, hand_offs)`, `DetachBoardService(preflight, boards, detacher, clock)`,
   `RunsController(card, story, milestone, board, detached, detached_board)` and the journal names (`hand_off`, `close`,
   `adopt`, `set_holder`, `release_handed_off`, `open_run_log`, `open_board_log`, `write_report`, `detach`, `go`,
   `abort`) are the same in every task that names them.
4. **Review Focus.** Each of its five lines names the test that pins it, in the task that owns the code.
<!-- task-pipeline: validated -->
