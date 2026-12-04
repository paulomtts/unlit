# 03.5.8.3 runs: resume — design spec

Card `37e1719b`, the third card of story S8 of milestone 5. Parent designs: the milestone spec
`docs/superpowers/specs/2026-12-03-phase-03-milestone-5-runs-design.md` (cited **M** with its line numbers) and the phase
design `docs/superpowers/specs/2026-11-30-phase-03-engine-design.md` (cited **P** with its section). Sibling precedent:
card `625b4209` (03.5.8.2, reset), spec `docs/superpowers/specs/03-5-8-2-runs-reset-625b4209.md` (cited **S2**), commits
`6988e7e`, `43198ae`, `cce788c`, `d2c5faa`, `ae37a9b`. Source: `am` at `74cc2a0` (`/home/mtts/Code/agent-manager-pin`,
read only): `src/agent_manager/cli.py` l. 637-688 (`checkpoint_resume_phase`), l. 3793-3945 (`_resume_from_checkpoint`),
l. 3948-4097 (`resume_run`), l. 4100-4198 (the `resume` command), and `runtime/engine.py` l. 59-80 (`kept_commands`).
Tests: the resume rows of `am`'s `tests/test_cli.py` (§7) and one row of `tests/test_runs.py`. Recording that shows the
command: `tests/scenario/recordings/contract_resume.json` (read only).

## 1. What this card delivers

`unlit resume RUN_ID` picks a stopped, escalated or killed run back up from its checkpoints and drives it to the end,
under the same run id. A `task` run (one card) continues its one in-flight subtask from that card's newest checkpoint; a
`milestone` run is handed to the milestone run that already exists (`MilestoneRunService.run(resume_run_id=...)`). The
settings are the run's recorded ones: only the flags given override them, and no profile is read (M l. 101). Every
refusal that can be decided before the run's lease is taken writes nothing and holds nothing; a refusal decided under the
lease (the checkpoint's) writes no row.

1. **`runs` gains the use case `Resume`**: contract command `ResumeRun`, result variants `RunResumed` and
   `ResumeRefused`, the alias `ResumeResult`, `RunsController.resume`, two services (`ResumeService`, the dispatcher of
   `am`'s `resume_run`; `TaskResumeService`, `am`'s `_resume_from_checkpoint`), five pure rules, one domain error
   (`IsolationUnavailableError`), and one port with its adapter and fake (`IsolationProbe`, `HarnessIsolation`,
   `FakeIsolationProbe`) (§3 D1-D5).
2. **One command file**, `unlit/cli/commands/resume.py`, and in `unlit/cli/terminal.py` the escalated exit
   (`EXIT_ESCALATED = 1`, `engine_report`) that `run` (card `76c49443`) will share (§3 D6).
3. The resume rows of `test_cli.md` and the one row of `test_runs.md`, their Findings, the findings of `test_engine.md`
   (2) and `test_exactly_once.md` (1) that name the resume, and the README's counts (§7).

Out of scope, each with the card that owns it:

- `--harness-timeout` and `--verify-from-env` on `resume`, their parsers (`parse_harness_timeouts`, `verify_commands`),
  `run_agent_phases` and the refusal of a per-phase timeout the loaded run cannot dispatch
  (`refuse_undispatchable_harness_phases`): card `6770729a` (03.5.8.4), whose card text names them. This card's
  `ResumeRun` already carries `harness_override` and applies it; 03.5.8.4 adds the options and inserts its check into
  `ResumeService` at the point §4.6 marks (Finding 53).
- `add_argv_warnings` (the argv warning that ends a payload's `warnings`) and the write side's `HANDLED` envelope: card
  `76c49443` (03.5.8.5) (Findings 54, 55).
- The `RunRecords` adapter, building `RunsController` and `HarnessIsolation` in `unlit/bootstrap/app.py`, registering
  `resume` in `_cli()`, and an acceptance test: card `67fd98f3` (03.5.8.6) (Findings 50, 51).
- The walk itself: continuing at the pending phase, re-adding a deleted worktree, declining a checkpoint whose branch is
  gone. Already `workflow`'s (`WS::test_walk_subtask`, milestone 4); `runs` hands the checkpoint on and reports what the
  drive says.
- The milestone resume itself (checkpoints per card, reopened rows, the merged bases, Integrate): already built
  (`MilestoneRunService`, `MilestonePreflightService`, `MilestoneEngineService`, `MilestoneResumeService`, cards of S4-S6).
- The replay of `contract_resume`, `resume_killed_milestone` and the `*_pause_resume` scenarios (story S9).
- `unlit/bootstrap/`, `runstore`, `workflow`, `harness` (no contract changes: `harness`'s `ResolveIsolation` already
  exists), `tests/scenario/`, the `am` pin.

## 2. Inherited constraints

- **Placement** follows the profile (`uv run xarch where <path>`), not `am`'s folders (M l. 54-57). Pure rules go to
  `application/logic/` (one file per rule); a sequence is a service (M l. 81-84: "one per control command (pause and
  cancel, reset, resume)"); code that touches another module goes behind a port with an adapter (M l. 59-63). Every new
  path in §4.11 was checked with `xarch where`.
- **Another module is reached only through its `contract/`**, by a port of this module with an adapter over that
  module's controller (M l. 61-63; P §6). The isolation probe is `harness`'s `ResolveIsolation`, so `runs` gets a port
  (`IsolationProbe`) and an adapter over `harness`'s controller, the shape of `workflow`'s `HarnessLauncher`.
- **`RunRecords` is the read side for `resume`** (M l. 64-66): every store read of this card goes through it; no new
  method is needed (`locate`, `load_run`, `live_lease`, `live_claim`, `hold`, `took_over`, `latest_checkpoint`,
  `controlled`, `record_*` exist).
- **A port lands in the card whose own code first uses it** (M l. 79-80): `IsolationProbe` is first used by
  `ResumeService`, in this card. (`run`'s own isolation resolution, card `6770729a`/`76c49443`, will reuse it.)
- **`resume` uses the recorded settings and only flags override them; it does not read the profile again** (M l. 101).
  The controller's `Resume` takes no `RunSettings` port (D3).
- **`run --verify` and every `resume --verify` keep their meaning** (M l. 103-104).
- **The exactly-once resume is carried, not redesigned** (M l. 106-108).
- **Controller and contract**: one use case per command, a command and result variants in `contract/`; `cli/` maps
  results to the envelope, the exit codes (0, 1, 3) and `--pretty` (M l. 85-88).
- **The engine speaks as `unlit`** (P §5; M l. 95-97): texts say `unlit run --card`, `unlit run --milestone`,
  `unlit status`. No other word changes.
- **Frozen**: the envelope `{"ok": true, "data": ...}` / `{"ok": false, "error": {"type", "message"}}`; exit codes 0, 1,
  3 (and Typer's 2 for usage errors); the error `type` keeps `am`'s class names.
- **Code is brought over largely as it is**; an obvious defect is fixed and recorded in
  `docs/project/engine-deviations.md` (card rule; CLAUDE.md). This card fixes none (§7.5); two questionable `am`
  behaviours are carried and named for the maintainer (Findings 57, 58).
- **Tests** are reshaped to `docs/project/testing.md` (M l. 124-128; P §7): each in its folder's tier and shape, no private
  names, nothing skipped, no wall clock (`FakeClock`).
- **The test map**: one row per `am` test of this card; a behaviour no `unlit` test proves is a Finding ending with its
  closing (M l. 126-132).
- **`bootstrap` is not touched**: the composition root is S8's last card (M l. 195-197).
- **No `#` comments; contract-only docstrings**; never loosen the profile, a guard, a gate or a test (CLAUDE.md).
- **Gates**: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`, all green at the card's end.

## 3. Decisions that shape the card

**D1. Two services, split as `am` splits them.** `ResumeService` carries `resume_run`: locate the repository, the
read-only refusals, the workflow check, the isolation decision, the record copy, the dispatch, and the two trailing
warnings. `TaskResumeService` carries `_resume_from_checkpoint`: the one-subtask resume under the run's lease. The
milestone branch calls the existing `MilestoneRunService.run(None, ..., resume_run_id=run.id, ...)`; nothing of the
milestone resume is rebuilt.

**D2. The current `task` digest is injected**, as the milestone engine's `digests` already are
(`MilestoneEngineService(..., digests=...)`): `TaskResumeService(..., task_digest: str)`. No `workflow` contract change;
the composition root (card `67fd98f3`) passes the declared `task` workflow's digest, the same value it passes the
milestone engine as `digests["task"]`.

**D3. The recorded settings are the run's `RunConfig`.** What a run records today is `Run` and `RunConfig` (verify,
opt-out, launcher, isolation warning, harness timeouts, limit wait, story, bound), not a `RecordedSettings` object, so
the resume rule is applied to `RunConfig`, exactly as `am` applies it: an explicit `--verify` replaces the recorded
suite, `--allow-no-verification` can only add the opt-out, `--isolation none` replaces the launcher with `direct` and no
warning, a harness override replaces both timeouts; everything else, base branch and branch prefix included, is the
record's. The rule is the pure `resumed_run` (§4.3). No profile port is reachable from `Resume`. The existing
`resumed_run_settings` over `RecordedSettings` keeps no user here (Finding 56).

**D4. One refusal variant, carrying the kind** (as S2 D3): `ResumeRefused(kind, message)`, `kind` the envelope `type`,
the refusing `runs` error's class name (or the store's kind for `RecordsRefusedError`). A resume can end in a refusal of
either branch (the task branch's own, and everything the milestone run raises), so one variant keeps the contract small
and the command file one `match`.

**D5. The isolation probe is a port over `harness`.** `am` re-probes a recorded `bwrap` or `unshare` launcher
(`launcher.resolve_isolation`) and refuses with `IsolationUnavailableError` when this host can no longer start it.
`runs` asks `IsolationProbe.resolve(requested)`; `HarnessIsolation` sends `ResolveIsolation(requested)` to `harness`'s
controller and turns `IsolationUnavailable(mode, detail)` into `runs`' `IsolationUnavailableError(mode, detail)`.

**D6. The escalated exit lives in `cli/terminal.py`.** `am` exits 1 (`EXIT_ESCALATED`) with an ok envelope when the
payload says `status == "escalated"` or `escalated is True`, else 0. `engine_show` only exits 0, and `run` (card
`76c49443`) needs the same rule, so this card adds `engine_report` beside `engine_show` and both commands use it.

**D7. No acceptance test and no `_cli()` registration**, for S2 D4's reason: `bootstrap` builds no `RunsController`.
`resume` is registered in `tests/cli/conftest.py`'s `client` only (Finding 51).

## 4. Observable behaviour

### 4.1 Domain error (`unlit/modules/runs/domain/errors.py`)

`IsolationUnavailableError(mode: str, detail: str)`, a `ValueError` (as `am`'s), keeping `mode` and `detail`;
`str(error)` is `f"isolation {mode} is unavailable: {detail} — pass --isolation none to run without it"` (the em dash as
in `harness`'s class). `NotResumableError`, `CheckpointMismatchError`, `UnknownRunError`, `RunIsLiveError`,
`ClaimedError`, `RecordsRefusedError` are reused unchanged.

### 4.2 `checkpoint_resume_phase` (`application/logic/checkpoint_resume_phase.py`)

`checkpoint_resume_phase(checkpoint: RunCheckpoint | None, *, card_id: str, run_id: str, task_digest: str) -> str`,
pure: the phase the resume continues `card_id` at, or a refusal. In this order (an earlier one wins):

| Condition | Raises | Exact message |
|---|---|---|
| `checkpoint is None` | `NotResumableError` | ``card C in run 'R' has no checkpoint to resume from: the run died before its first turn, or it predates checkpoints; start a fresh run with `unlit run --card` `` |
| `checkpoint.reason == "done"` (its digest not read) | `NotResumableError` | ``the newest checkpoint of card C in run 'R' is 'done', so there is no turn to continue -- only the final status write was lost; start a fresh run with `unlit run --card` if the card still needs work`` |
| `checkpoint.digest != task_digest` | `CheckpointMismatchError` | ``workflow changed since checkpoint: checkpoint #S of card C in run 'R' was saved under digest D, but workflow 'task' now has digest T; start a fresh run with `unlit run --card` `` |
| `pending_phase(checkpoint.agent) is None` | `NotResumableError` | ``the newest checkpoint of card C in run 'R' is 'X' with no turn left to run: a phase escalated and ended the walk; start a fresh run with `unlit run --card` `` |

(`C` the card id, `'R'` the run id's `repr`, `S` the seq, `D` the checkpoint's digest, `T` `task_digest`, `'X'` the
reason's `repr`; each message ends at the closing backtick, no trailing space.) Otherwise it answers
`pending_phase(checkpoint.agent)`: the turn in flight when set, else the queue head (the existing
`continuable_checkpoint.pending_phase`). The existing `refuse_changed_workflow` (milestone wording) is not changed.

### 4.3 The other pure rules (`application/logic/`)

- **`kept_suite.py`**: `kept_suite(agent: Mapping[str, Any]) -> list[str] | None`: the `commands` of the first item of
  `agent["context_pool"]["items"]` whose `id` is `"subtask"`, as a new list. `None` when there is no pool, the pool is not
  a mapping, `items` is not a list, no item has that id, its `content` is not a mapping, it has no `commands`, or
  `commands` is not a list. An item that is not a mapping is skipped. Never raises on a malformed state (the rule of
  `workflow`'s `SavedCheckpoint.kept_commands`, which `runs` may not import).
- **`suite_warnings.py`**:
  - `kept_suite_warnings(commands: Sequence[str], kept: list[str] | None) -> list[str]`:
    `[f"verification: kept from checkpoint: {kept!r}"]` when `commands` is not empty, `kept` is not `None` and
    `list(commands) != kept`; else `[]`.
  - `replaced_suite_warning(commands: Sequence[str], recorded: Sequence[str]) -> str | None`:
    `f"verification: replaced in run record: {list(recorded)!r}"` when `commands` is not empty and
    `list(commands) != list(recorded)`; else `None`.
- **`resumed_run.py`**: `resumed_run(run: Run, *, commands: Sequence[str], allow_no_verification: bool, launcher:
  Launcher, isolation_warning: str | None, harness_override: HarnessOverride | None) -> Run`: a copy of
  `with_harness_override(run, harness_override)` whose config's `verify` is `list(commands)` when `commands` is not empty,
  else the recorded `verify` (a new list); `allow_no_verification` is the flag `or` the recorded value; `launcher` and
  `isolation_warning` are the ones given. Every other field (status included) is kept; `run` is not changed.
- **`resume_refusals.py`**:
  - `refuse_canceled(run: Run) -> None`: a run canceled in either spelling raises
    `NotResumableError(f"run {run.id} was canceled; start new work with `unlit run --milestone`")` (whatever its
    workflow, as `am`; Finding 57).
  - `refuse_unresumable_workflow(run: Run) -> None`: a `workflow` other than `task` and `milestone` raises
    `NotResumableError(f"run {run.id!r} records workflow {run.workflow!r}, and `resume` continues only 'task' and 'milestone' runs")`.
- **`task_resume_payload.py`**: `task_resume_payload(*, run_id: str, story_id: str, subtask: SubtaskRun, status: str,
  drive: SubtaskDrive, warnings: Sequence[str], discarded: Sequence[tuple[PhaseRun, Attempt]], took_over: LeaseHolder |
  None) -> dict[str, Any]`, keys in this order: `run_id`; `card_id` (`subtask.card_id`); `story_id`; `branch`,
  `base_branch` (the subtask row's); `worktree` (`str(subtask.worktree_path)`, or `None` when it has none); `status`;
  `failed_phase`, `detail` (the drive's); `skipped` (a list of the drive's); `warnings` (a new list); `resumed_from`
  (`drive.resumed_at`); `discarded_attempts` (`[{"phase": phase.name, "n": attempt.n}, ...]` in order); then
  `took_over` only when `took_over` is not `None`: `{"pid", "host", "heartbeat_at": heartbeat_at.isoformat()}`.

### 4.4 Port, adapter and fake

- **`IsolationProbe`** (`application/ports/isolation_probe.py`), one method
  `resolve(requested: str) -> tuple[Launcher, str | None]`: the launcher mode the isolation request `requested` gives on
  this host and the warning to show, if any. `none` is `direct` with no warning and probes nothing; `bwrap` or
  `unshare` probes only itself and never falls back: one this host cannot start raises
  `IsolationUnavailableError(requested, detail)`, `detail` the probe's reason, starting with its argv.
- **`HarnessIsolation`** (`adapters/harness_isolation.py`), over a private Protocol with
  `resolve_isolation(cmd: ResolveIsolation) -> ResolveIsolationResult`: sends `ResolveIsolation(requested)` once and
  answers `(isolation.mode, isolation.warning)` for `IsolationResolved(isolation)`; raises
  `IsolationUnavailableError(mode, detail)` for `IsolationUnavailable(mode, detail)`. Anything else propagates.
- **`FakeIsolationProbe`** (`tests/fakes/fake_isolation_probe.py`): `FakeIsolationProbe(answers: Mapping[str,
  tuple[Launcher, str | None] | IsolationUnavailableError] | None = None)`; `resolve` appends `requested` to `asked` (a
  list), raises the answer when it is an error, answers it otherwise, and answers `(requested, None)` for a request with
  no entry.

### 4.5 `TaskResumeService` (`application/services/task_resume_service.py`)

`TaskResumeService(records: RunRecords, board: RunsBoard, drivers: DriverFactory, comments: CommentOutboxService,
clock: Clock, task_digest: str)` (`DriverFactory` is `card_run_service`'s), one method
`resume(run: Run, *, root: Path, commands: Sequence[str]) -> dict[str, Any]`. `run` is the record as `ResumeService`
copied it (§4.3 `resumed_run`): its config is what the walk is driven with and what is written back. `commands` is the
`--verify` as passed, read for the kept-suite warning only. In this order:

1. `story, subtask = select_resumable(run)`; its `NotResumableError` propagates.
2. `card = board.show(subtask.card_id, repo_dir=root)`, then `parent = board.show(story.card_id, repo_dir=root)`; a
   `BoardError` propagates.
3. `discarded = orphan_attempts(subtask)`; `resumed = subtask` copied with status `started`; claims
   `[card_claim(subtask.card_id)]`.
4. `records.live_claim(claims, excluding=run.id)`: a holder raises `ClaimedError(holder, clock.now())`.
   Steps 1-4 hold nothing and write nothing.
5. Enter `records.hold(run.id, claims)`: `LeaseHeldError` raises `RunIsLiveError(error.holder, clock.now())`,
   `ClaimHeldError` raises `ClaimedError(error.holder, clock.now())`, each chained; any other refusal on entry
   propagates. Inside the hold:
   1. `displaced = records.took_over(token)`;
   2. `checkpoint = records.latest_checkpoint(subtask.card_id)`;
   3. `checkpoint_resume_phase(checkpoint, card_id=subtask.card_id, run_id=run.id, task_digest=task_digest)`; its
      refusal propagates and nothing is written (the hold releases);
   4. `kept = kept_suite_warnings(commands, kept_suite(checkpoint.agent))`;
   5. `flushed = comments.flush(root, run_id=run.id)` (a board failure is a warning, never a refusal);
   6. for each `(phase, attempt)` of `discarded`, in order: `records.record_attempt(story.card_id, subtask.card_id,
      phase.name, attempt copied with status harness_error)`;
   7. `record_run(run copied with status started)`, `record_story(story copied with status started)`,
      `record_subtask(story.card_id, resumed)`;
   8. `driver = drivers(<the started run record>)`; a new `StopSignal`; `drive = records.controlled(lambda:
      driver.drive(card=card, parent=parent, subtask=resumed, repo_dir=root, commands=tuple(run.config.verify),
      allow_no_verification=run.config.allow_no_verification, stop=stop, resume_from=checkpoint), token=token,
      stop=stop)`; an exception of the drive propagates with no outcome row (the `started` rows stay);
   9. `status = card_run_status(drive.status, stop)`; `record_run(run copied with status status)`,
      `record_story(story copied with status drive.status)`, `record_subtask(story.card_id, resumed copied with status
      drive.status)`.
6. Answer `task_resume_payload(run_id=run.id, story_id=story.card_id, subtask=subtask, status=status, drive=drive,
   warnings=[*flushed, *kept, *drive.warnings], discarded=discarded, took_over=displaced)`.

The clock is read only to word a refusal. No outcome comment is queued after the walk (as `am`; Finding 58). The hold is
released on every exit.

### 4.6 `ResumeService` (`application/services/resume_service.py`)

`ResumeService(records: RunRecords, clock: Clock, isolation: IsolationProbe, tasks: TaskResumeService, milestones:
MilestoneRunService)`, one method `resume(run_id: str, repo_dir: Path, *, commands: Sequence[str] = (),
allow_no_verification: bool = False, isolation: Literal["none"] | None = None, harness_override: HarnessOverride | None =
None) -> dict[str, Any]`. In this order:

1. `root = records.locate(repo_dir)`; its `RecordsRefusedError` propagates, nothing else read.
2. `run = records.load_run(run_id)`; `None` raises `UnknownRunError(run_id, root)`.
3. `refuse_canceled(run)`.
4. `holder = records.live_lease(run_id)`; a holder raises `RunIsLiveError(holder, clock.now())`.
5. `refuse_unresumable_workflow(run)`.
6. *(Card `6770729a` inserts its undispatchable-phase check here, after the refusals above and before anything is
   probed or written.)*
7. The launcher: `isolation == "none"` gives `("direct", None)` and probes nothing; else a recorded `bwrap` or
   `unshare` launcher gives `isolation.resolve(<that launcher>)` (its `IsolationUnavailableError` propagates); else the
   recorded launcher and recorded `isolation_warning`, no probe.
   Steps 1-7 hold nothing and write nothing.
8. `resumed = resumed_run(run, commands=commands, allow_no_verification=allow_no_verification, launcher=mode,
   isolation_warning=warning, harness_override=harness_override)`;
   `replaced = replaced_suite_warning(commands, run.config.verify)`.
9. Dispatch: a `task` run answers `tasks.resume(resumed, root=root, commands=commands)`; a `milestone` run answers
   `milestones.run(None, root=root, commands=list(resumed.config.verify),
   allow_no_verification=resumed.config.allow_no_verification, launcher=mode, isolation_warning=warning,
   resume_run_id=run.id, harness_override=harness_override)`. What either raises propagates unchanged.
10. When `warning` is not `None`, it is appended to the payload's `warnings` (the key created when missing); then
    `replaced`, when not `None`, the same way. The payload is answered.

It reads no profile and no setting other than the record (D3). A milestone resume starts one event loop of its own
(`MilestoneRunService.run`), so `resume` of a milestone run inside a running loop raises `RuntimeError`.

### 4.7 Contract and controller

Contract (`unlit/modules/runs/contract/`), all exported from `unlit.modules.runs.contract`:

- `ResumeRun(run_id: str, repo_dir: Path, verify: tuple[str, ...] = (), allow_no_verification: bool = False, isolation:
  Literal["none"] | None = None, harness_override: tuple[float | None, Mapping[str, float]] | None = None)`, frozen:
  continue the run `run_id` of the repository `repo_dir` (as typed) from its checkpoints; `verify` replaces the recorded
  suite when not empty; `allow_no_verification` adds the opt-out; `isolation="none"` runs the rest direct; a
  `harness_override` (run default, per-phase map) replaces both recorded timeouts.
- `RunResumed(data: dict[str, object])`: the resumed run's report (the task payload of §4.5 or the milestone report,
  with §4.6's trailing warnings).
- `ResumeRefused(kind: str, message: str)`: the resume was refused or stopped short; `kind` the envelope `type`.
- `ResumeResult = RunResumed | ResumeRefused`, with a docstring.

`RunsController.__init__` gains a keyword `resume: ResumeService`; construction still does nothing.
`RunsController.resume(cmd: ResumeRun) -> ResumeResult` calls `ResumeService.resume(cmd.run_id, cmd.repo_dir,
commands=cmd.verify, allow_no_verification=cmd.allow_no_verification, isolation=cmd.isolation,
harness_override=cmd.harness_override)` and answers `RunResumed(payload)`, or:

| Raised | Answer |
|---|---|
| `RecordsRefusedError` | `ResumeRefused(error.kind, error.message)` |
| `UnknownRunError`, `NotResumableError`, `RunIsLiveError`, `ClaimedError`, `CheckpointMismatchError`, `BoardError`, `RepositoryBusyError`, `WorkflowStepError`, `SubtaskWalkError`, and every `ValueError` (`IsolationUnavailableError`, `StoryBlockedError`, `CensusOrderError`, `DependencyCycleError` among them) | `ResumeRefused(type(error).__name__, str(error))` |

Any other exception propagates. It reads no profile.

### 4.8 The command (`unlit/cli/commands/resume.py`)

Same name, argument and options as `am` (P §5), less the two of card `6770729a`:

- `resume RUN_ID [--repo-dir PATH] [--allow-no-verification] [--verify CMD]... [--isolation none] [--pretty]`;
  docstring: ``Continue a stopped, escalated or killed run from its checkpoints, and drive it to the end.``, a blank line,
  then ``No `--base-branch` and no `--branch-prefix`: both were decided when the run started and are recorded. A `task`
  run continues its one subtask; a `milestone` run continues the whole milestone under the same run id.``
- helps, from `am` with `brd` spoken as `unlit`: `RUN_ID` metavar `RUN_ID`, `The run to pick back up.`; `--repo-dir`
  default `.`, `The repository and unlit board to work in.`; `--allow-no-verification` `A run started with the opt-out
  keeps it. Passed, this adds the opt-out to a run that lacked it, and the run records it.`; `--verify` repeatable,
  `Omitted, the run's recorded suite is used. Passed, it replaces the recorded suite for what starts afresh and is
  recorded. A walk continued from a checkpoint still keeps the checkpoint's suite, and says so in `warnings` when a
  passed one differs.`; `--isolation` accepting only `none`, `Omitted, the run's recorded launcher is restored and
  re-probed, and a run recorded isolated is refused if this host can no longer start it. `none` runs the rest of it
  without isolation, on purpose, and records that.`; `--pretty` `Indent the JSON envelope.`
- it sends `ResumeRun(run_id, repo_dir, verify=tuple(verify), allow_no_verification=..., isolation=...)` with
  `repo_dir` as typed and `harness_override` `None`. `RunResumed(data)` is printed by `engine_report` (exit 0, or 1 when
  escalated); `ResumeRefused(kind, message)` by `engine_fail` (exit 3). A missing `RUN_ID`, an `--isolation` other than
  `none`, or an unknown option (`--engine`) is Typer's usage error (exit 2) and the controller is not called.
- `register(cli)` adds it at the top level; `tests/cli/conftest.py`'s `client` registers it beside `reset`.

### 4.9 `cli/terminal.py`

`EXIT_ESCALATED = 1` (docstring: the exit of an engine command whose run escalated, with an ok envelope) and
`engine_report(data: Mapping[str, object], *, pretty: bool) -> None`: prints as `engine_show` does, then raises
`typer.Exit(EXIT_ESCALATED)` when `data.get("status") == "escalated"` or `data.get("escalated") is True`; returns
otherwise (exit 0: `stopped`, `done`, `canceled`, `escalated: False`, or `escalated: "yes"` all exit 0).

### 4.10 Test helpers

`tests/modules/runs/application/services/story_rig.py`: `Rig.task_resumes()` builds `TaskResumeService(self.records,
self.board, self.drivers, CommentOutboxService(self.outbox, self.board, self.clock), self.clock, TASK_DIGEST)` and
`Rig.resumes(isolation: FakeIsolationProbe | None = None)` builds `ResumeService(self.records, self.clock, isolation or
FakeIsolationProbe(), self.task_resumes(), self.milestone_runs())`. `tests/modules/runs/application/helpers.py`'s
`controller(rig)` passes `resume=rig.resumes()`. A builder for a recorded `task` run with one in-flight subtask (and its
checkpoint) is added where the rig's other run builders live (`started_run` is the card-run shape to start from).

### 4.11 New and touched files (each checked with `xarch where`)

New, with their tests and tiers:

| File | Test (tier) |
|---|---|
| `unlit/modules/runs/application/logic/checkpoint_resume_phase.py` | `tests/modules/runs/application/logic/test_checkpoint_resume_phase.py` (unit) |
| `.../logic/kept_suite.py` | `.../logic/test_kept_suite.py` (unit) |
| `.../logic/suite_warnings.py` | `.../logic/test_suite_warnings.py` (unit) |
| `.../logic/resumed_run.py` | `.../logic/test_resumed_run.py` (unit) |
| `.../logic/resume_refusals.py` | `.../logic/test_resume_refusals.py` (unit) |
| `.../logic/task_resume_payload.py` | `.../logic/test_task_resume_payload.py` (unit) |
| `unlit/modules/runs/application/ports/isolation_probe.py` | `tests/modules/runs/application/ports/test_isolation_probe.py` (integration, the fake) |
| `unlit/modules/runs/adapters/harness_isolation.py` | `tests/modules/runs/adapters/test_harness_isolation.py` (unit, a stub controller) |
| `unlit/modules/runs/application/services/task_resume_service.py` | `tests/modules/runs/application/services/test_task_resume_service.py` (integration) |
| `unlit/modules/runs/application/services/resume_service.py` | `tests/modules/runs/application/services/test_resume_service.py` (integration) |
| — | `tests/modules/runs/application/test_resume.py` (integration, through the controller) |
| `unlit/cli/commands/resume.py` | `tests/cli/commands/test_resume.py` (rendering) |
| `tests/fakes/fake_isolation_probe.py` | (fake) |

Touched: `domain/errors.py` and `tests/modules/runs/domain/test_errors.py`; `controller.py`; `contract/commands.py`,
`results.py`, `__init__.py` and `tests/modules/runs/contract/test_commands.py`, `test_results.py`; `unlit/cli/terminal.py`
and `tests/cli/test_terminal.py`; `tests/cli/conftest.py`; `story_rig.py`, `helpers.py`; the map files of §7.

## 5. Error paths, collected

| Situation | Decided by | Envelope `type` | Written / held |
|---|---|---|---|
| `--repo-dir` names no folder | `locate` | `RepoDirError` | nothing; nothing else read |
| run unknown to the repository's project | §4.6 step 2 | `UnknownRunError` | nothing |
| run canceled, either spelling (a reset run included), either workflow | step 3 | `NotResumableError` (`unlit run --milestone`) | nothing |
| a live process holds the lease | step 4 | `RunIsLiveError` (`unlit status`) | nothing |
| canceled and live | step 3 before 4 | `NotResumableError` | nothing |
| workflow neither `task` nor `milestone` | step 5 | `NotResumableError` naming the workflow | nothing |
| recorded `bwrap`/`unshare` this host cannot start, no `--isolation none` | step 7 | `IsolationUnavailableError` (names the probe, `--isolation none`) | nothing |
| `task`: no subtask in flight (a `done` or `escalated` run) or several | §4.5 step 1 | `NotResumableError` (`unlit status`) | nothing |
| `task`: the board lost the card or its parent | step 2 | `BoardError` | nothing |
| `task`: another live run claims the card | step 4 | `ClaimedError` | nothing |
| `task`: a live holder or claim met on entering the hold | step 5 | `RunIsLiveError` / `ClaimedError` | nothing; hold not entered |
| `task`: no checkpoint; newest `done`; other digest; escalated with no turn | step 5.3 | `NotResumableError` / `CheckpointMismatchError` | lease taken and released; no row, no comment posted |
| `task`: the drive raises | step 5.8 | its kind, or propagates | orphans and `started` rows stay; lease released |
| `milestone`: `done`; milestone gone from the board; a story left it; blocker reopened; another run's claim; stale checkpoint | the milestone run (existing) | its kind | as the milestone run says |
| resumed walk escalates | — | ok, exit 1 | outcome rows |
| resumed walk stops (pause) or is canceled | — | ok, exit 0, `status` `stopped` / `canceled` | outcome rows |

## 6. Tests

Aliases as §7 adds them. Every table has an `id` per row; times come from a fixed `NOW` and `FakeClock`; no test reads
the wall clock or sleeps.

### 6.1 Unit tier

- **`DE`** (`tests/modules/runs/domain/test_errors.py`, existing): `test_an_unavailable_isolation_names_the_probe_and_the_way_out`:
  exact text, `mode` and `detail` kept, a `ValueError`.
- **`VP`** `test_checkpoint_resume_phase`, rows: `parked-queue-head` (queue head `plan`), `turn-in-flight-wins`
  (`current_turn` `implement` over queue `plan`), `escalated-with-a-turn` (continues), `no-checkpoint`, `done-before-digest`
  (a `done` row under another digest is the `done` refusal), `changed-workflow` (`CheckpointMismatchError`),
  `escalated-no-turn`: the answer or the exact error and text of §4.2.
- **`VK`** `test_kept_suite`, rows: `commands`, `stored-order`, `opted-out` (`[]`), `no-commands`, `commands-not-a-list`,
  `no-pool`, `pool-not-a-mapping`, `items-not-a-list`, `no-subtask-item`, `content-not-a-mapping`, `item-not-a-mapping`
  (skipped, the next one read); plus `test_the_kept_suite_is_a_new_list`.
- **`VW`** `test_kept_suite_warnings`, rows: `differs`, `same` (none), `no-verify` (none), `reordered`, `respaced`
  (`"a  b"` vs `"a b"`), `opted-out-kept-empty` (`verification: kept from checkpoint: []`), `kept-unknown` (none);
  `test_replaced_suite_warning`, rows: `differs`, `same`, `no-verify`, `empty-string` (`[""]` replaces `["x"]`),
  `recorded-empty` (`[]`).
- **`VR`** `test_resumed_run`, rows: `no-flags` (record kept, verify a new list), `verify-replaces`, `opt-out-widens`,
  `opt-out-never-narrows`, `launcher-and-warning-replaced`, `override-replaces-both-timeouts`, `status-and-rest-kept`;
  plus `test_the_loaded_run_is_not_changed`.
- **`VF`** `test_refuse_canceled` rows `canceled`, `cancelled`, `task-run`, `stopped` (returns); `test_refuse_unresumable_workflow`
  rows `task`, `milestone` (return), `integrate` (refused, text names `'integrate'`).
- **`VY`** `test_the_payload_reports_the_resume`, rows: `keys-in-order` (`list(d)` equals the thirteen keys of §4.3),
  `no-worktree` (`null`), `declined` (`resumed_from` `null`), `discarded` (two orphans in order), `took-over` (fourteenth
  key `took_over`, `heartbeat_at` isoformat; absent elsewhere), `warnings-a-new-list`.
- **`VI`** (`tests/modules/runs/adapters/test_harness_isolation.py`), a stub controller recording what it got:
  `test_a_resolved_request_answers_its_mode_and_warning` rows `bwrap`, `direct-with-warning`;
  `test_an_unavailable_mode_raises_the_runs_error` (mode, detail, text); `test_the_request_is_sent_once_as_given`.

### 6.2 Integration tier

- **`VQ`** (`tests/modules/runs/application/ports/test_isolation_probe.py`): `test_the_fake_answers_records_and_raises`
  rows `scripted`, `unscripted`, `unavailable`.
- **`VT`** (`tests/modules/runs/application/services/test_task_resume_service.py`), over the rig's fakes, a recorded
  `task` run with one subtask `stopped` (or `started`) and its checkpoint:
  - `test_a_resume_holds_flushes_marks_records_and_drives_from_the_checkpoint`: the journal order is exactly `hold`
    (claims `["card:<id>"]`), the orphans `record_attempt` (`harness_error`), `record_run` (`started`), `record_story`,
    `record_subtask` (`started`), the drive (with `resume_from` the checkpoint), the three outcome rows, the release; the
    outbox's `pending_comments` asked before the drive; the payload's `resumed_from` is the drive's `resumed_at`.
  - `test_the_walk_gets_the_recorded_suite_and_the_run_s_opt_out`: rows `recorded-suite` (drive `commands` = the run's
    `verify` as a tuple), `passed-verify-differs` (drive still gets the run's `verify`, which `ResumeService` replaced;
    `commands` here reads only the warning), `opted-out`.
  - `test_the_payload_s_warnings_are_the_flush_s_then_the_kept_suite_s_then_the_drive_s`: rows `all-three` (order),
    `flush-fails` (a board failure posting a leftover is one warning and the walk still runs), `same-verify` (no kept
    warning), `no-verify`, `refused-says-nothing` (a refused resume answers no payload at all).
  - `test_the_run_ends_as_the_walk_and_the_stop_say`: rows `done`, `escalated`, `paused` (`stopped`), `canceled`
    (run row `canceled`, story and subtask the walk's), `parked-checkpoint-to-done`.
  - `test_a_refused_checkpoint_writes_nothing_under_the_released_hold`: rows `no-checkpoint`, `done`, `changed-digest`,
    `escalated-no-turn`: the error of §4.2, journal exactly `[hold, release]`, the board not posted to, the driver not
    built.
  - `test_a_refusal_before_the_hold_holds_and_writes_nothing`: rows `nothing-in-flight` (a `done` and an `escalated`
    run), `two-in-flight`, `card-gone`, `parent-gone` (`BoardError`), `claimed` (`ClaimedError`, its text from
    `FakeClock`; journal `[]`, `hold` never asked).
  - `test_a_live_holder_or_claim_met_on_entry_is_refused_with_nothing_written`: rows `lease` (`RunIsLiveError`),
    `claim` (`ClaimedError`), each chained; journal `[("hold", ...)]`.
  - `test_a_displaced_dead_holder_is_reported_under_took_over`.
  - `test_an_orphan_attempt_is_discarded_and_reported`: `discarded_attempts == [{"phase": "plan", "n": 1}]`, the attempt
    recorded `harness_error` before the run row.
  - `test_the_driver_is_built_from_the_started_record`: rows `recorded-timeouts` (the driver factory got the record with
    the run's `harness_timeout`/`harness_timeouts`), `no-timeout`, `overridden` (the record as `ResumeService` replaced
    it).
  - `test_a_drive_that_raises_releases_the_hold_and_leaves_the_started_rows`: no outcome row; the error propagates.
  - `test_no_outcome_comment_is_queued_after_the_walk` (as `am`; Finding 58).
- **`VS`** (`tests/modules/runs/application/services/test_resume_service.py`), over `rig.resumes(...)`:
  - `test_a_refused_resume_reads_no_more_and_writes_nothing`: rows `repo-dir` (`RecordsRefusedError` kind
    `RepoDirError`), `unknown-run` (`UnknownRunError` naming the located root), `canceled`, `cancelled`,
    `reset-run` (a run reset closed: `canceled`), `canceled-and-live` (the canceled refusal wins), `live`
    (`RunIsLiveError` with `heartbeat 5s ago`), `other-workflow` (`'integrate'`), `canceled-with-differing-verify` (the
    record keeps its suite): the error, the journal `[]`, the probe not asked, no driver built.
  - `test_a_dead_lease_does_not_block_a_resume`.
  - `test_a_task_run_goes_to_the_task_resume_and_a_milestone_run_to_the_milestone_run`: rows `task` (the drive happened,
    the payload is the task payload), `milestone` (the milestone run recorded `started` under the same run id, its
    report answered).
  - `test_the_recorded_suite_and_opt_out_are_used_and_a_passed_one_replaces_them`: rows over both workflows:
    `no-verify` (the record's suite drives and nothing is warned), `same-verify` (no warning), `differs` (the started
    record carries the new suite; last warning `verification: replaced in run record: ['old']`), `recorded-none`
    (`[]` in the warning), `empty-string`, `opt-out-widens`, `opt-out-kept`.
  - `test_the_replacement_warning_comes_last_and_creates_a_missing_key`: a milestone report with warnings keeps them
    first; one with no `warnings` key gets one.
  - `test_the_isolation_is_decided_before_anything_is_written`: rows `bwrap-re-probed` (probe asked `["bwrap"]`, record
    `bwrap`, no warning), `unshare-re-probed`, `unavailable` (`IsolationUnavailableError`, journal `[]`), `none-skips-the-probe`
    (an isolated run goes `direct`, warning `None`, probe not asked), `none-clears-a-fallback-warning`,
    `direct-keeps-its-fallback-warning` (no probe; warnings `[FALLBACK, "verification: replaced in run record: []"]` in
    that order when a suite is passed), each for the workflow named in its id.
  - `test_a_harness_override_replaces_both_recorded_timeouts`: rows `task` (the started record carries it), `milestone`
    (it reaches the milestone run's record).
- **`VC`** (`tests/modules/runs/application/test_resume.py`): `test_resume`, one Given/When/Then table through
  `controller(rig)`: `task-done` (`RunResumed` with the whole payload), `milestone`, `escalated` (`RunResumed`, `status`
  `escalated`), and one `ResumeRefused` row per kind of §4.7's table that a resume can reach over the fakes
  (`RepoDirError` with the message alone, `UnknownRunError`, `NotResumableError`, `RunIsLiveError`, `ClaimedError`,
  `CheckpointMismatchError`, `IsolationUnavailableError`, `BoardError`, `StoreBusyError` from a hold refusal).
  Plus `test_a_resume_locates_the_folder_as_given` (`Path("rel/repo")` reaches `locate` as typed).
- **Contract** (`tests/modules/runs/contract/test_commands.py`, `test_results.py`): `ResumeRun` (defaults as §4.7),
  `RunResumed`, `ResumeRefused` frozen and equal by value; `ResumeResult`'s members are exactly the two variants.

### 6.3 Rendering tier

- **`CV`** (`tests/cli/commands/test_resume.py`), the `client` fixture with a `Mock` runs controller:
  `test_resume_renders_the_controllers_answer` rows `done` (compact, exit 0, sent
  `ResumeRun("r1", Path("."))`), `stopped` (exit 0), `escalated-status` (exit 1, ok envelope), `milestone-done`
  (`{"done": true}`, exit 0), `milestone-escalated` (`{"escalated": true}`, exit 1), `pretty`, `refused` (exit 3),
  `refused-pretty`, `workflow-changed` (`CheckpointMismatchError`, exit 3);
  `test_the_options_reach_the_command` rows `repo-dir`, `verify-repeated-in-order`, `verify-empty-string`,
  `opt-out`, `isolation-none`, `no-isolation` (`isolation=None`, `harness_override=None`);
  `test_a_usage_error_calls_nothing` rows `no-run-id`, `isolation-bwrap`, `isolation-unshare`, `isolation-auto`,
  `isolation-bogus`, `engine-flag` (exit 2, controller not called, no `"ok"` printed);
  `test_resume_help_says_the_recorded_settings_are_used` (both docstring paragraphs, each help, `RUN_ID`, every option).
- **`TL`** (`tests/cli/test_terminal.py`, existing): `test_engine_report_prints_and_exits_by_the_report` rows `done`,
  `stopped`, `escalated` (exit 1), `escalated-flag` (exit 1), `escalated-false`, `escalated-truthy-string` (exit 0),
  `pretty`.

## 7. The test map

### 7.1 `docs/project/engine-test-map/test_cli.md`

- `Source:` gains card `37e1719b`.
- Aliases, after the reset paragraph: "For resume: `VP` is `tests/modules/runs/application/logic/test_checkpoint_resume_phase.py`;
  `VK` is `.../logic/test_kept_suite.py`; `VW` is `.../logic/test_suite_warnings.py`; `VR` is `.../logic/test_resumed_run.py`;
  `VF` is `.../logic/test_resume_refusals.py`; `VY` is `.../logic/test_task_resume_payload.py`; `VI` is
  `tests/modules/runs/adapters/test_harness_isolation.py`; `VQ` is `tests/modules/runs/application/ports/test_isolation_probe.py`;
  `VT` is `tests/modules/runs/application/services/test_task_resume_service.py`; `VS` is
  `tests/modules/runs/application/services/test_resume_service.py`; `VC` is `tests/modules/runs/application/test_resume.py`;
  `CV` is `tests/cli/commands/test_resume.py`; `MN` is `tests/modules/runs/application/services/test_milestone_run_service.py`;
  `MP` is `tests/modules/runs/application/services/test_milestone_preflight_service.py`; `WS` is
  `tests/modules/workflow/application/test_walk_subtask.py`." (Written with full paths in the map.)
- Rows (by their current line; each `left` replaced; every named test is checked against the file before the map is
  written, the meta-test requires each to exist):

| Line(s) | `am` test (short) | verdict | `unlit` tests | note |
|---|---|---|---|---|
| 327-329 | `find_subtask_*` | reshaped | `LL::test_find_subtask` rows `owning-story`, `absent`, `first-match` | not resume: brought over with `logs` (milestone 2); the label was wrong |
| 336-346 | `select_attempt_*`, `an_explicit_*`, `an_unknown_*`, `an_empty_list_*`, `the_default_attempt_*`, `a_card_with_no_attempts_*`, `a_non_positive_*` | reshaped | `LL::test_select_attempt` (the row proving each) | same; where no `LL` row proves one, a row is added to `LL`'s table |
| 601 | `resume_of_an_unknown_run_is_an_envelope` | reshaped | `VS::test_a_refused_resume_reads_no_more_and_writes_nothing`, `VC::test_resume` | row `unknown-run` |
| 602 | `..._with_nothing_in_flight_is_an_envelope` | reshaped | `VT::test_a_refusal_before_the_hold_holds_and_writes_nothing`, `SR::test_select_resumable_refuses_a_run_with_nothing_in_flight` | row `nothing-in-flight` |
| 603 | `..._repo_dir_that_is_not_a_directory_...` | reshaped | `VS::...` row `repo-dir`, `VC::test_resume` | the located text is the adapter's (Finding 50) |
| 604 | `resume_writes_nothing_when_it_refuses` | reshaped | `VS::test_a_refused_resume_reads_no_more_and_writes_nothing` | journal `[]` |
| 607 | `a_resumed_walk_that_stops_is_ok_true_and_exit_zero` | reshaped | `CV::test_resume_renders_the_controllers_answer`, `TL::test_engine_report_prints_and_exits_by_the_report` | row `stopped` |
| 614-620 | `checkpoint_resume_phase_*` (7) | moved | `VP::test_checkpoint_resume_phase` | one row each |
| 622 | `a_pygents_run_killed_in_plan_resumes_at_plan_...` | reshaped | `VT::test_a_resume_holds_flushes_marks_records_and_drives_from_the_checkpoint`, `WS::test_walk_subtask` | row `a kept resume continues at its pending phase`; the `run` half is the setup |
| 623 | `..._worktree_deleted_re_adds_it_...` | reshaped | `VT::test_the_payload_s_warnings_...` row `all-three`, `WS::test_walk_subtask` | row `a missing worktree on a surviving branch is re-added` |
| 624 | `..._worktree_and_branch_gone_declines_...` | reshaped | `VY::test_the_payload_reports_the_resume` row `declined`, `WS::test_walk_subtask` | row `a missing worktree on a gone branch starts over` |
| 625 | `..._marks_the_orphan_attempt_harness_error` | reshaped | `VT::test_an_orphan_attempt_is_discarded_and_reported` | |
| 626 | `a_task_resume_posts_its_runs_pending_comments_...` | reshaped | `VT::test_a_resume_holds_flushes_marks_records_and_drives_from_the_checkpoint` | the flush before the drive |
| 627 | `..._start_flush_fails_warns_and_still_walks` | reshaped | `VT::test_the_payload_s_warnings_...` | row `flush-fails` |
| 628-634 | the kept-suite rows | reshaped | `VW::test_kept_suite_warnings`, `VT::test_the_payload_s_warnings_...`, `VK::test_kept_suite` | rows `differs`, `same`, `no-verify`, `reordered`/`respaced`, `opted-out-kept-empty`, `all-three`, `refused-says-nothing` |
| 635 | `..._different_verify_writes_it_back_to_the_record` | reshaped | `VS::test_the_recorded_suite_...` row `differs` | |
| 636 | `..._without_verify_after_a_replacement_...` | reshaped | `VW::test_kept_suite_warnings` row `no-verify` | |
| 637 | `a_refused_resume_with_a_differing_verify_leaves_...` | reshaped | `VS::test_a_refused_resume_...` row `canceled-with-differing-verify` | |
| 638 | `..._without_verify_hands_the_walk_the_recorded_suite` | reshaped | `VT::test_the_walk_gets_the_recorded_suite_and_the_run_s_opt_out` | row `recorded-suite` |
| 641 | `a_parked_milestone_subtask_resumes_on_pygents_...` | reshaped | `VP::test_checkpoint_resume_phase` row `parked-queue-head`, `VT::test_the_run_ends_as_the_walk_and_the_stop_say` row `parked-checkpoint-to-done` | the planner reads the `am` test and adds a `VT` row if it proves more |
| 642-644 | done checkpoint / phase escalation / workflow change writes nothing | reshaped | `VT::test_a_refused_checkpoint_writes_nothing_under_the_released_hold` | rows `done`, `escalated-no-turn`, `changed-digest` |
| 645 | `..._workflow_change_is_an_envelope_at_exit_three` | reshaped | `VC::test_resume`, `CV::...` row `workflow-changed` | |
| 646, 647 | command ok exit 0; escalated exit 1 | reshaped | `CV::test_resume_renders_the_controllers_answer`, `TL::...` | rows `done`, `escalated-status` |
| 648 | `resume_launches_no_harness` | left | | the walk is a port of `runs` (`SubtaskDriver`); no harness is reachable from these tests. None, by design |
| 649 | `the_removed_engine_flag_is_a_usage_error_...` | reshaped | `CV::test_a_usage_error_calls_nothing` | row `engine-flag` |
| 651 | `resume_help_says_the_recorded_suite_is_used` | reshaped | `CV::test_resume_help_says_the_recorded_settings_are_used` | |
| 652, 653 | milestone escalated resumes under its own id; marks an orphan | reshaped | `VS::test_a_task_run_goes_to_...` row `milestone`, `MN::test_a_resume_reuses_the_recorded_settings_and_hands_each_open_checkpoint_on`, `tests/modules/runs/application/services/test_milestone_resume_service.py::test_reopening_marks_orphans_harness_error_and_open_rows_started` | |
| 654, 655 | milestone workflow change / finished milestone: exit 3, nothing written | reshaped | `tests/modules/runs/application/services/test_milestone_engine_service.py::test_a_stale_checkpoint_refuses_the_resume_before_the_hold`, `MP::test_a_refusal_leaves_nothing_behind`, `VC::test_resume` | `MP` row `a resume of a finished run`; the `CheckpointMismatchError` row of `VC` |
| 656, 657 | routing | reshaped | `VS::test_a_task_run_goes_to_the_task_resume_and_a_milestone_run_to_the_milestone_run` | |
| 658-666 | suite rows | reshaped | `VS::test_the_recorded_suite_...`, `VS::test_the_replacement_warning_comes_last_and_creates_a_missing_key`, `VR::test_resumed_run`, `VW::test_replaced_suite_warning` | the row named in each |
| 667 | `resume_refuses_a_run_of_a_workflow_it_does_not_know` | reshaped | `VF::test_refuse_unresumable_workflow`, `VS::...` row `other-workflow` | |
| 668 | `..._reads_a_milestone_payloads_escalated_flag` | reshaped | `CV::...` rows `milestone-done`, `milestone-escalated`; `TL::...` | |
| 690 | `resume_refuses_run_canceled_in_either_spelling` | reshaped | `VF::test_refuse_canceled`, `VS::...` rows `canceled`, `cancelled` | |
| 691 | `..._lease_is_live_and_writes_nothing` | reshaped | `VS::...` row `live` | liveness over real rows: Finding 44 |
| 692 | `resume_is_not_blocked_by_a_dead_lease` | reshaped | `VS::test_a_dead_lease_does_not_block_a_resume` | |
| 695 | `a_paused_card_run_resumes_from_the_parked_phase_to_done` | reshaped | `VT::test_the_run_ends_as_the_walk_and_the_stop_say` row `parked-checkpoint-to-done` | the `run` half is the setup |
| 696 | `a_cancelled_card_run_closes_the_run_and_resume_refuses_it` | reshaped | `VS::...` row `canceled` | the cancel half is `KR`'s (card run) |
| 702, 703, 704 | resumed run paused / canceled mid-phase; walk raises | reshaped | `VT::test_the_run_ends_as_...` rows `paused`, `canceled`; `VT::test_a_drive_that_raises_releases_the_hold_and_leaves_the_started_rows` | labelled `run`, but the subject is the resume |
| 718-721 | dead lease taken over; claimed card; claimed before the store; lease race | reshaped | `VT::test_a_displaced_dead_holder_is_reported_under_took_over`, `VT::test_a_refusal_before_the_hold_...` row `claimed`, `VT::test_a_live_holder_or_claim_met_on_entry_...` row `lease` | same |
| 825 | `resume_refuses_a_reset_run_as_cancelled_and_writes_nothing` | reshaped | `ZS::test_an_already_canceled_run_is_held_and_released_with_nothing_written`, `VS::...` row `reset-run` | both halves now proved |
| 876, 879 | `resume_verify_from_env_*` | left | | card 03.5.8.4 (`6770729a`): `--verify-from-env` |
| 883 | `verify_from_env_is_hidden_from_help` | left | | card 03.5.8.4 (`6770729a`) |
| 886, 887 | argv warning on a resume payload; no `obj` | left | | card 03.5.8.5 (`76c49443`): `add_argv_warnings` |
| 902-908 | isolation on resume | reshaped | `VS::test_the_isolation_is_decided_before_anything_is_written`, `VI::...`, `DE::test_an_unavailable_isolation_names_the_probe_and_the_way_out`, `VC::test_resume` | the row named in each id |
| 909 | `resume_isolation_accepts_only_none` | reshaped | `CV::test_a_usage_error_calls_nothing` | rows `isolation-*` |
| 910 | `resume_without_isolation_hands_none_to_resume_run` | reshaped | `CV::test_the_options_reach_the_command` | row `no-isolation` |
| 932, 933 | `resume_*_harness_timeout` | left | | card 03.5.8.4 (`6770729a`): `--harness-timeout` |
| 944, 945, 946 | resumed task run keeps / has no timeout / override recorded | reshaped | `VT::test_the_driver_is_built_from_the_started_record` rows `recorded-timeouts`, `no-timeout`, `overridden`; `VS::test_a_harness_override_replaces_both_recorded_timeouts` row `task` | the driver is always built from the record (no `None` factory, as `KR`'s rows) |
| 947, 948 | override reaches the task / milestone path | reshaped | `VS::test_a_harness_override_replaces_both_recorded_timeouts` | rows `task`, `milestone` |
| 949-952 | undispatchable phase; `resolve` on a milestone; order; exit 2 | left | | card 03.5.8.4 (`6770729a`): `refuse_undispatchable_harness_phases` (Finding 53) |

Rows that a `left` note above sends to 03.5.8.4 or 03.5.8.5 keep `left`, with the new note. Rows labelled `resume` and
`run` whose `am` test this card does not reshape keep `left` with `run`'s note (`card 03.5.8.5`), as `bfe79a91` did.

- `## Added`: every `VP`, `VK`, `VW`, `VR`, `VF`, `VY`, `VI`, `VQ`, `VT`, `VS`, `VC`, `CV` and `TL` test of §6 no row
  names, and `DE::test_an_unavailable_isolation_names_the_probe_and_the_way_out`, one line each.
- `## Where each name went`: `checkpoint_resume_phase` → `application/logic/checkpoint_resume_phase.py`;
  `runtime_engine.kept_commands` (for the resume report) → `kept_suite`; the `kept from checkpoint` and `replaced in run
  record` warnings → `suite_warnings.py`; `resume_run`'s config copy → `resumed_run`; its canceled and workflow refusals
  → `resume_refusals.py`; `resume_run` → `ResumeService.resume`; `_resume_from_checkpoint` → `TaskResumeService.resume`;
  its payload → `task_resume_payload`; `launcher.resolve_isolation` (for `resume`) → `IsolationProbe.resolve` over
  `HarnessIsolation`; `IsolationUnavailableError` → `runs/domain/errors.py`; `EXIT_ESCALATED` and the escalated exit →
  `cli/terminal.py` (`engine_report`); `resume` (the command) → `unlit/cli/commands/resume.py`; `HANDLED` (for `resume`)
  → `RunsController.resume`'s mapping.

### 7.2 Findings of `test_cli.md` (after 49)

50. What a resume leaves in the store over real rows (the orphan `attempt_upsert` events before the `run_upsert`, the
    lease taken and released around a checkpoint refusal with no event, nothing written for a refusal before the hold,
    the located `RepoDirError` text) is the `RunRecords` adapter's; `VT` and `VS` prove the calls and their order.
    Closed by card `67fd98f3`.
51. No acceptance test runs `unlit resume` through the real wiring, and `HarnessIsolation` is built by no composition:
    `bootstrap` builds no `RunsController`, so the command is registered in the rendering tests' `client` only. Closed by
    card `67fd98f3`.
52. A resumed `task` walk's worktree re-check, its continue-at-the-pending-phase and its declined checkpoint are
    `workflow`'s walk (`WS::test_walk_subtask`); `runs` hands the checkpoint on and reports `resumed_at` and the walk's
    warnings. None, by design.
53. `resume --harness-timeout` and `--verify-from-env`, and the usage error for a per-phase timeout the loaded run cannot
    dispatch, are not in this card: `ResumeRun.harness_override` is applied as given. Closed by card `6770729a`.
54. The argv warning that ends a resume payload's `warnings` (`add_argv_warnings`) is not added. Closed by card
    `76c49443`.
55. A refusal's envelope `type` is the refusing `runs` error's class name; where `am`'s class for the same refusal had
    another name (a git lock timeout, a walk failure), the write side's `HANDLED` mapping aligns it. Closed by card
    `76c49443`, checked by the replay.
56. The resume reads the record as `Run`/`RunConfig`, the settings a run records today; `resumed_run_settings` (over
    `RecordedSettings`, which no run stores) has no caller. `Resume` reaches no `RunSettings`, so the profile is never
    read; this holds by construction (`ResumeService` takes no `RunSettings`, and `controller(rig)` gives `Resume` none),
    not by a test of a call never made. Whether a run should record `RecordedSettings`: the maintainer's call.
57. A canceled run is refused with ``start new work with `unlit run --milestone` `` whatever its workflow, as `am` (and
    five recordings) word it, though a canceled `task` run's new work is `unlit run --card`. The maintainer's call.
58. A resumed `task` run posts no outcome comment on its card after the walk (a fresh card run does); only the run's
    leftover comments are flushed before the walk, as in `am` (`VT::test_no_outcome_comment_is_queued_after_the_walk`).
    The maintainer's call.
59. The resume texts name `unlit run --card`, `unlit run --milestone` and `unlit status` where `am` named `am` and
    `agent-manager` (design §5) (`VP`, `VF`). None, by design.
60. Every resume refusal is one variant, `ResumeRefused(kind, message)`, as reset's (`VC::test_resume`). None, by design.

### 7.3 Other maps

- **`test_runs.md`** l. 106, `test_checkpoint_resume_phase_stays_in_cli:427`: `reshaped`, `VP::test_checkpoint_resume_phase`
  (full path), note: lives in `runs`' logic, not a `cli` re-export. Its `Source:` gains `37e1719b`.
- **`test_engine.md`** Finding 2: rewritten to end "the resume report reads the kept suite with `runs`' `kept_suite`
  (same rule over `RunCheckpoint.agent`, `VK`), because `runs` may not import `workflow`'s domain;
  `SavedCheckpoint.kept_commands` stays `workflow`'s. None, by design." README Finding 55 the same.
- **`test_exactly_once.md`** Finding 1: "a `task` resume marks each orphan attempt `harness_error` before the run row
  (`VT::test_an_orphan_attempt_is_discarded_and_reported`); a milestone resume does so in `reopen_rows`
  (`tests/modules/runs/application/services/test_milestone_resume_service.py::test_reopening_marks_orphans_harness_error_and_open_rows_started`). Closed by card `37e1719b`." README Finding 60 the same.

### 7.4 `README.md`

- The milestone-5 table: `test_cli.md` row gains `37e1719b` and its counts move by this card's rows (recount `Tests`,
  `Mapped`, `Left`, `Added` from the file after editing); the sentence under it adds "N by `37e1719b`". `test_runs.md` row
  gains `37e1719b`; `Mapped` 23 → 24, `Left` 9 → 8.
- The findings index lists Findings 50-60 of `test_cli.md` in the existing style, and updates entries 55 and 60.

### 7.5 Deviations

`docs/project/engine-deviations.md`: no section. The `am` → `unlit` words are design §5's rename (Finding 59); the two
carried oddities are left to the maintainer (Findings 57, 58), not fixed.

## 8. Review focus

The five inputs this spec implies that a reader might expect to break, most likely first, each pinned by a row:

1. A refused checkpoint after the hold was taken: no orphan marked, no row written, no leftover comment posted, the hold
   released (`VT::test_a_refused_checkpoint_writes_nothing_under_the_released_hold`).
2. A passed `--verify` that differs on a `task` resume: the walk keeps the checkpoint's suite (warned), the record
   carries the passed one (warned last), and the drive gets the record's (`VT` row `passed-verify-differs`, `VS` row
   `differs`).
3. A run both canceled and live: the canceled refusal, nothing probed (`VS` row `canceled-and-live`).
4. A recorded `direct` run with a fallback warning resumed with a new suite: no probe, warnings in the order
   `[fallback, replaced]` (`VS` row `direct-keeps-its-fallback-warning`).
5. A milestone report without a `warnings` key, or with `escalated: true`: the key created, and exit 1 only for
   `escalated is True` (`VS::test_the_replacement_warning_comes_last_and_creates_a_missing_key`, `TL` rows
   `escalated-flag`, `escalated-truthy-string`).

---

# 03.5.8.3 runs: resume — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** `unlit resume RUN_ID` picks a stopped, escalated or killed run back up from its checkpoints under the same run
id, with the run's recorded settings and only the passed flags over them, through a new `runs` use case `Resume` and one
CLI command file.

**Architecture:** `ResumeService` (the dispatcher: locate, read-only refusals, isolation decision, the record copy, the
dispatch, the trailing warnings) hands a `task` run to `TaskResumeService` (the one-subtask resume under the run's lease)
and a `milestone` run to the existing `MilestoneRunService.run(None, ..., resume_run_id=...)`. Six pure rules in
`application/logic/` carry the decisions and texts; a new port `IsolationProbe` (adapter `HarnessIsolation` over
`harness`'s `ResolveIsolation`, fake `FakeIsolationProbe`) re-probes a recorded isolated launcher.
`RunsController.resume` maps every refusal to `ResumeRefused(kind, message)`; `unlit/cli/commands/resume.py` renders it
through a new `engine_report` (exit 1 when the run escalated) in `cli/terminal.py`.

**Tech Stack:** Python 3.13, pydantic (domain models only), Typer 0.29, pytest, ruff, `xarch` (profile
`architecture/unlit/unlit.yaml`).

**Spec:** `docs/superpowers/specs/03-5-8-3-runs-resume-37e1719b.md` (prepended above, verbatim).

## Global Constraints

- Gates, all green at the end of every task: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`.
- No `#` comments in `unlit/` or `tests/` (tool directives `# noqa`, `# type: ignore`, `# pragma:` stay; a `#` inside a
  string literal is not a comment).
- Docstrings state the contract only (what a caller can rely on), never history, implementation or a comparison with
  `am`.
- `tests/scenario/` is frozen; the `am` pin `/home/mtts/Code/agent-manager-pin` is read, never edited.
- Never loosen the profile, a guard, a gate or an existing test. If a guard refuses a step, stop and report it.
- `unlit/bootstrap/`, `runstore`, `workflow`, `harness` are not touched (no contract change); the `RunRecords` port gets
  no new method.
- The engine speaks as `unlit`: texts name `unlit run --card`, `unlit run --milestone`, `unlit status`; never `am` or
  `agent-manager`.
- Frozen envelope `{"ok": true, "data": ...}` / `{"ok": false, "error": {"type", "message"}}`; exit codes 0, 1
  (escalated, ok envelope), 3 (refused), Typer's 2 for usage errors; the error `type` keeps `am`'s class names.
- `resume` uses the recorded settings and only flags override them; it reads no profile (no `RunSettings` reaches
  `Resume`).
- Tests: no wall clock (fixed `NOW`, `FakeClock`), no sleeping, nothing skipped, every `pytest.param` has an `id`. The
  use-case table `tests/modules/runs/application/test_resume.py::test_resume` has the columns exactly `given, when, then`
  and its body has no `if`, `match`, `try`, `for`, `while` and no `if` expression (`scenario-coverage` guard).
- Line length 140; `pytest.mark.parametrize` names as one comma-separated string, values as a list, rows as tuples or
  `pytest.param`.
- Import lists stay sorted as ruff's isort wants them; when `uv run ruff check` reports only an import order (`I001`),
  `uv run ruff check --fix` settles it.
- Every new path was checked with `uv run xarch where <path>` (spec §4.11): logic files are `application/logic/` of
  `runs` (unit tier), the port `application/ports/` (its test is the integration tier, over the fake), the adapter
  `adapters/` (unit tier, may import `harness`'s `contract/`), services `application/services/` (integration tier),
  `unlit/cli/commands/resume.py` `cli/` (rendering tier), `tests/fakes/fake_isolation_probe.py` a fake.

## Review Focus

1. A checkpoint refused after the hold was taken (none, `done`, another digest, escalated with no turn): no orphan
   marked, no row, no leftover comment posted, the hold released, the driver not built —
   `VT::test_a_refused_checkpoint_writes_nothing_under_the_released_hold` (Task 9).
2. A passed `--verify` that differs on a `task` resume: the walk keeps the checkpoint's suite (warned), the record
   carries the passed one (warned last), the drive gets the record's — `VT` row `passed-verify-differs` (Task 9), `VS`
   row `task-differs` (Task 10).
3. A run both canceled and live: the canceled refusal, nothing probed, nothing written — `VS` row `canceled-and-live`
   (Task 10).
4. A recorded `direct` run with a fallback warning resumed with a new suite: no probe, warnings `[fallback, replaced]`
   in that order — `VS` row `milestone-direct-keeps-its-fallback-warning` (Task 10).
5. A report with no `warnings` key, or with `escalated: true` / a truthy non-`True` `escalated`: the key created only
   when something is appended, exit 1 only for `escalated is True` — `VW::test_with_trailing_warnings` rows
   `missing-key-created`, `no-key-nothing-to-add` (Task 4), `TL` rows `escalated-flag`, `escalated-truthy-string`
   (Task 12).

## Deviations from the spec's letter (each keeps its intent)

- **`with_trailing_warnings`** is added to `suite_warnings.py` (§4.6 step 10 as a pure rule). Every milestone and task
  report `unlit` builds already has a `warnings` key, so the "creates a missing key" half is unreachable through the
  services; the rule's unit test pins it (`VW::test_with_trailing_warnings`), and
  `VS::test_the_trailing_warnings_follow_a_milestone_report_s_own` pins the order through the service. The spec's name
  `VS::test_the_replacement_warning_comes_last_and_creates_a_missing_key` is replaced by these two.
- **`Rig.isolation`** (a field, default a fresh `FakeIsolationProbe`) is what `Rig.resumes()` uses when no probe is
  passed, so `controller(rig)` can be given a scripted probe for `VC`'s `IsolationUnavailableError` row.
- **`Rig.driven_from`** (a list) records each run `Rig.drivers` built a driver from, so `VT` can prove the driver is
  built from the `started` record.
- The isolation-unavailable rows of `VS` are their own test,
  `VS::test_an_isolation_this_host_cannot_start_is_refused_before_anything_is_written` (rows `task`, `milestone`), since
  they raise; the refused-suite row of `VT` is `VT::test_a_refused_resume_with_a_differing_verify_answers_no_payload`.
- **Findings 56, 57, 58** end with "Milestone 5, the maintainer's call." (not "The maintainer's call."): the meta-test
  `tests/architecture/test_findings_name_their_closing.py` accepts only its closing forms.
- **README findings index:** the README has no milestone-5 findings index (the reset card's Findings 44-49 are not
  indexed either); only entries 55 and 60 of the milestone-4 index, which name the resume, are rewritten.

## File map

| File | What it holds | Task |
|---|---|---|
| `unlit/modules/runs/domain/errors.py` | `IsolationUnavailableError` | 1 |
| `unlit/modules/runs/application/logic/checkpoint_resume_phase.py` | the phase a task resume continues at, or the refusal | 2 |
| `unlit/modules/runs/application/logic/kept_suite.py` | the suite a checkpoint keeps | 3 |
| `unlit/modules/runs/application/logic/suite_warnings.py` | the kept / replaced warnings and `with_trailing_warnings` | 4 |
| `unlit/modules/runs/application/logic/resumed_run.py` | the record copy a resume runs with | 5 |
| `unlit/modules/runs/application/logic/resume_refusals.py` | canceled and workflow refusals | 6 |
| `unlit/modules/runs/application/logic/task_resume_payload.py` | the task resume's payload | 7 |
| `unlit/modules/runs/application/ports/isolation_probe.py`, `adapters/harness_isolation.py`, `tests/fakes/fake_isolation_probe.py` | the probe port, adapter, fake | 8 |
| `unlit/modules/runs/application/services/task_resume_service.py` | the one-subtask resume | 9 |
| `unlit/modules/runs/application/services/resume_service.py` | the dispatcher | 10 |
| `unlit/modules/runs/contract/commands.py`, `results.py`, `__init__.py`, `application/controller.py` | `ResumeRun`, `RunResumed`, `ResumeRefused`, `ResumeResult`, `RunsController.resume` | 11 |
| `unlit/cli/terminal.py` | `EXIT_ESCALATED`, `engine_report` | 12 |
| `unlit/cli/commands/resume.py` | the command | 13 |
| `docs/project/engine-test-map/*.md`, `tests/modules/runstore/application/logic/test_logs.py` | the map and four `LL` rows | 14 |

---

### Task 1: `IsolationUnavailableError`

**Files:**
- Modify: `unlit/modules/runs/domain/errors.py` (add the class right after `CheckpointMismatchError`)
- Test: `tests/modules/runs/domain/test_errors.py`

**Interfaces:**
- Consumes: nothing.
- Produces: `IsolationUnavailableError(mode: str, detail: str)`, a `ValueError`, attributes `mode`, `detail`;
  `str(error) == f"isolation {mode} is unavailable: {detail} — pass --isolation none to run without it"` (an em dash).

- [ ] **Step 1: Write the failing test**

Add `IsolationUnavailableError` to the `from unlit.modules.runs.domain.errors import (...)` list of
`tests/modules/runs/domain/test_errors.py` (between `InvalidProfileError` and `LeaseHeldError`), and append:

```python
def test_an_unavailable_isolation_names_the_probe_and_the_way_out():
    error = IsolationUnavailableError("bwrap", "bwrap --ro-bind / / true: exit 1")

    assert (str(error), error.mode, error.detail, isinstance(error, ValueError)) == (
        "isolation bwrap is unavailable: bwrap --ro-bind / / true: exit 1 — pass --isolation none to run without it",
        "bwrap",
        "bwrap --ro-bind / / true: exit 1",
        True,
    )
```

- [ ] **Step 2: Run it to see it fail**

Run: `uv run pytest tests/modules/runs/domain/test_errors.py -q`
Expected: collection error, `ImportError: cannot import name 'IsolationUnavailableError'`.

- [ ] **Step 3: Implement**

In `unlit/modules/runs/domain/errors.py`, right after `class CheckpointMismatchError`:

```python
class IsolationUnavailableError(ValueError):
    """An isolation mode a run records cannot start on this host; nothing was written.

    `mode` is the mode and `detail` the failed probe's reason, which starts with the probe's argv; both are kept as
    given. The message is `isolation <mode> is unavailable: <detail> — pass --isolation none to run without it`.
    """

    def __init__(self, mode: str, detail: str) -> None:
        self.mode = mode
        self.detail = detail
        super().__init__(f"isolation {mode} is unavailable: {detail} — pass --isolation none to run without it")
```

- [ ] **Step 4: Run it to see it pass**

Run: `uv run pytest tests/modules/runs/domain/test_errors.py -q && uv run ruff check && uv run xarch check --strict`
Expected: all pass.

- [ ] **Step 5: Commit**

```bash
git add unlit/modules/runs/domain/errors.py tests/modules/runs/domain/test_errors.py
git commit -m "feat(runs): IsolationUnavailableError names the probe and --isolation none"
```

---

### Task 2: `checkpoint_resume_phase`

**Files:**
- Create: `unlit/modules/runs/application/logic/checkpoint_resume_phase.py`
- Test: `tests/modules/runs/application/logic/test_checkpoint_resume_phase.py`

**Interfaces:**
- Consumes: `pending_phase(agent) -> str | None` (`unlit/modules/runs/application/logic/continuable_checkpoint.py`),
  `RunCheckpoint` and `CARD_WORKFLOW` (`unlit/modules/runs/domain/resume.py`), `NotResumableError`,
  `CheckpointMismatchError` (`domain/errors.py`).
- Produces: `checkpoint_resume_phase(checkpoint: RunCheckpoint | None, *, card_id: str, run_id: str, task_digest: str) -> str`.

- [ ] **Step 1: Write the failing test**

`tests/modules/runs/application/logic/test_checkpoint_resume_phase.py`:

```python
from collections.abc import Sequence

import pytest

from unlit.modules.runs.application.logic.checkpoint_resume_phase import checkpoint_resume_phase
from unlit.modules.runs.domain.errors import CheckpointMismatchError, NotResumableError
from unlit.modules.runs.domain.resume import RunCheckpoint

CARD = "card-1"
RUN = "r1"
DIGEST = "task-digest"
FRESH = "start a fresh run with `unlit run --card`"


def turn(phase: str) -> dict[str, object]:
    return {"kwargs": {"phase": phase, "loop": 0}}


def a_row(reason: str, *, current: str | None = None, queue: Sequence[str] = (), digest: str = DIGEST) -> RunCheckpoint:
    agent = {"current_turn": None if current is None else turn(current), "queue": [turn(each) for each in queue]}
    return RunCheckpoint(run_id=RUN, card_id=CARD, seq=4, workflow="task", digest=digest, reason=reason, agent=agent)


def judged(checkpoint: RunCheckpoint | None) -> object:
    try:
        return checkpoint_resume_phase(checkpoint, card_id=CARD, run_id=RUN, task_digest=DIGEST)
    except (NotResumableError, CheckpointMismatchError) as error:
        return type(error).__name__, str(error)


@pytest.mark.parametrize("checkpoint, answer", [
    pytest.param(a_row("parked", queue=["plan", "implement"]), "plan", id="parked-queue-head"),
    pytest.param(a_row("turn", current="implement", queue=["plan"]), "implement", id="turn-in-flight-wins"),
    pytest.param(a_row("escalated", current="review"), "review", id="escalated-with-a-turn"),
    pytest.param(
        None,
        ("NotResumableError", f"card card-1 in run 'r1' has no checkpoint to resume from: the run died before its first"
                              f" turn, or it predates checkpoints; {FRESH}"),
        id="no-checkpoint",
    ),
    pytest.param(
        a_row("done", digest="another-digest"),
        ("NotResumableError", f"the newest checkpoint of card card-1 in run 'r1' is 'done', so there is no turn to"
                              f" continue -- only the final status write was lost; {FRESH} if the card still needs work"),
        id="done-before-digest",
    ),
    pytest.param(
        a_row("turn", queue=["plan"], digest="old-digest"),
        ("CheckpointMismatchError", f"workflow changed since checkpoint: checkpoint #4 of card card-1 in run 'r1' was"
                                    f" saved under digest old-digest, but workflow 'task' now has digest task-digest;"
                                    f" {FRESH}"),
        id="changed-workflow",
    ),
    pytest.param(
        a_row("escalated"),
        ("NotResumableError", f"the newest checkpoint of card card-1 in run 'r1' is 'escalated' with no turn left to"
                              f" run: a phase escalated and ended the walk; {FRESH}"),
        id="escalated-no-turn",
    ),
])
def test_checkpoint_resume_phase(checkpoint, answer):
    assert judged(checkpoint) == answer
```

- [ ] **Step 2: Run it to see it fail**

Run: `uv run pytest tests/modules/runs/application/logic/test_checkpoint_resume_phase.py -q`
Expected: `ModuleNotFoundError: No module named 'unlit.modules.runs.application.logic.checkpoint_resume_phase'`.

- [ ] **Step 3: Implement**

`unlit/modules/runs/application/logic/checkpoint_resume_phase.py`:

```python
from unlit.modules.runs.application.logic.continuable_checkpoint import pending_phase
from unlit.modules.runs.domain.errors import CheckpointMismatchError, NotResumableError
from unlit.modules.runs.domain.resume import CARD_WORKFLOW, RunCheckpoint


def checkpoint_resume_phase(checkpoint: RunCheckpoint | None, *, card_id: str, run_id: str, task_digest: str) -> str:
    """The phase a resume continues the card `card_id` of the run `run_id` at, from the card's newest checkpoint
    `checkpoint`: its turn in flight when set, else its queue head.

    Refused, the first that applies: no checkpoint (`NotResumableError`); a checkpoint saved `done`, its digest not read
    (`NotResumableError`); a digest other than `task_digest` (`CheckpointMismatchError`, naming the seq and both
    digests); a checkpoint that holds no turn (`NotResumableError`). Each message names the card and the run (as its
    `repr`) and points at `unlit run --card`.
    """
    if checkpoint is None:
        raise NotResumableError(
            f"card {card_id} in run {run_id!r} has no checkpoint to resume from: the run died before its first turn, or"
            " it predates checkpoints; start a fresh run with `unlit run --card`"
        )
    if checkpoint.reason == "done":
        raise NotResumableError(
            f"the newest checkpoint of card {card_id} in run {run_id!r} is 'done', so there is no turn to continue --"
            " only the final status write was lost; start a fresh run with `unlit run --card` if the card still needs"
            " work"
        )
    if checkpoint.digest != task_digest:
        raise CheckpointMismatchError(
            f"workflow changed since checkpoint: checkpoint #{checkpoint.seq} of card {card_id} in run {run_id!r} was"
            f" saved under digest {checkpoint.digest}, but workflow {CARD_WORKFLOW!r} now has digest {task_digest};"
            " start a fresh run with `unlit run --card`"
        )
    phase = pending_phase(checkpoint.agent)
    if phase is None:
        raise NotResumableError(
            f"the newest checkpoint of card {card_id} in run {run_id!r} is {checkpoint.reason!r} with no turn left to"
            " run: a phase escalated and ended the walk; start a fresh run with `unlit run --card`"
        )
    return phase
```

- [ ] **Step 4: Run it to see it pass**

Run: `uv run pytest tests/modules/runs/application/logic/test_checkpoint_resume_phase.py -q && uv run ruff check && uv run xarch check --strict`
Expected: 7 passed; ruff and xarch clean.

- [ ] **Step 5: Commit**

```bash
git add unlit/modules/runs/application/logic/checkpoint_resume_phase.py tests/modules/runs/application/logic/test_checkpoint_resume_phase.py
git commit -m "feat(runs): checkpoint_resume_phase names the phase a task resume continues at"
```

---

### Task 3: `kept_suite`

**Files:**
- Create: `unlit/modules/runs/application/logic/kept_suite.py`
- Test: `tests/modules/runs/application/logic/test_kept_suite.py`

**Interfaces:**
- Produces: `kept_suite(agent: Mapping[str, Any]) -> list[str] | None`.

- [ ] **Step 1: Write the failing test**

`tests/modules/runs/application/logic/test_kept_suite.py`:

```python
import pytest

from unlit.modules.runs.application.logic.kept_suite import kept_suite


def pooled(*items: object) -> dict[str, object]:
    return {"current_turn": None, "queue": [], "context_pool": {"items": list(items)}}


def subtask(content: object) -> dict[str, object]:
    return {"id": "subtask", "content": content}


@pytest.mark.parametrize("agent, kept", [
    pytest.param(pooled(subtask({"commands": ["uv run pytest", "ruff check"]})), ["uv run pytest", "ruff check"],
                 id="commands"),
    pytest.param(pooled({"id": "spec", "content": {"commands": ["x"]}}, subtask({"commands": ["b", "a"]})), ["b", "a"],
                 id="stored-order"),
    pytest.param(pooled(subtask({"commands": []})), [], id="opted-out"),
    pytest.param(pooled(subtask({"title": "t"})), None, id="no-commands"),
    pytest.param(pooled(subtask({"commands": "uv run pytest"})), None, id="commands-not-a-list"),
    pytest.param({"current_turn": None, "queue": []}, None, id="no-pool"),
    pytest.param({"context_pool": ["x"]}, None, id="pool-not-a-mapping"),
    pytest.param({"context_pool": {"items": {"id": "subtask"}}}, None, id="items-not-a-list"),
    pytest.param(pooled({"id": "spec", "content": {"commands": ["x"]}}), None, id="no-subtask-item"),
    pytest.param(pooled(subtask(["x"])), None, id="content-not-a-mapping"),
    pytest.param(pooled("subtask", subtask({"commands": ["x"]})), ["x"], id="item-not-a-mapping"),
])
def test_kept_suite(agent, kept):
    assert kept_suite(agent) == kept


def test_the_kept_suite_is_a_new_list():
    stored = ["a"]

    kept = kept_suite(pooled(subtask({"commands": stored})))
    kept.append("b")

    assert (kept is stored, stored) == (False, ["a"])
```

- [ ] **Step 2: Run it to see it fail**

Run: `uv run pytest tests/modules/runs/application/logic/test_kept_suite.py -q`
Expected: `ModuleNotFoundError` for `kept_suite`.

- [ ] **Step 3: Implement**

`unlit/modules/runs/application/logic/kept_suite.py`:

```python
from collections.abc import Mapping
from typing import Any


def kept_suite(agent: Mapping[str, Any]) -> list[str] | None:
    """The verification suite the saved agent state `agent` keeps: the `commands` of the first item of
    `agent["context_pool"]["items"]` whose `id` is `subtask`, as a new list. An item that is not a mapping is skipped.
    `None` when there is no pool, the pool is not a mapping, its `items` is not a list, no item has that id, that item's
    `content` is not a mapping, it has no `commands`, or its `commands` is not a list. Never raises on a malformed
    state."""
    pool = agent.get("context_pool")
    items = pool.get("items") if isinstance(pool, Mapping) else None
    if not isinstance(items, list):
        return None
    for item in items:
        if not isinstance(item, Mapping) or item.get("id") != "subtask":
            continue
        content = item.get("content")
        commands = content.get("commands") if isinstance(content, Mapping) else None
        return list(commands) if isinstance(commands, list) else None
    return None
```

- [ ] **Step 4: Run it to see it pass**

Run: `uv run pytest tests/modules/runs/application/logic/test_kept_suite.py -q && uv run ruff check && uv run xarch check --strict`
Expected: 12 passed; clean.

- [ ] **Step 5: Commit**

```bash
git add unlit/modules/runs/application/logic/kept_suite.py tests/modules/runs/application/logic/test_kept_suite.py
git commit -m "feat(runs): kept_suite reads the suite a saved checkpoint keeps"
```

---

### Task 4: `suite_warnings`

**Files:**
- Create: `unlit/modules/runs/application/logic/suite_warnings.py`
- Test: `tests/modules/runs/application/logic/test_suite_warnings.py`

**Interfaces:**
- Produces:
  - `kept_suite_warnings(commands: Sequence[str], kept: list[str] | None) -> list[str]`
  - `replaced_suite_warning(commands: Sequence[str], recorded: Sequence[str]) -> str | None`
  - `with_trailing_warnings(payload: Mapping[str, Any], *warnings: str | None) -> dict[str, Any]`

- [ ] **Step 1: Write the failing test**

`tests/modules/runs/application/logic/test_suite_warnings.py`:

```python
import pytest

from unlit.modules.runs.application.logic.suite_warnings import (
    kept_suite_warnings,
    replaced_suite_warning,
    with_trailing_warnings,
)


@pytest.mark.parametrize("commands, kept, warnings", [
    pytest.param(("make test",), ["uv run pytest"], ["verification: kept from checkpoint: ['uv run pytest']"],
                 id="differs"),
    pytest.param(("uv run pytest",), ["uv run pytest"], [], id="same"),
    pytest.param((), ["uv run pytest"], [], id="no-verify"),
    pytest.param(("b", "a"), ["a", "b"], ["verification: kept from checkpoint: ['a', 'b']"], id="reordered"),
    pytest.param(("a  b",), ["a b"], ["verification: kept from checkpoint: ['a b']"], id="respaced"),
    pytest.param(("x",), [], ["verification: kept from checkpoint: []"], id="opted-out-kept-empty"),
    pytest.param(("x",), None, [], id="kept-unknown"),
])
def test_kept_suite_warnings(commands, kept, warnings):
    assert kept_suite_warnings(commands, kept) == warnings


@pytest.mark.parametrize("commands, recorded, warning", [
    pytest.param(("new",), ["old"], "verification: replaced in run record: ['old']", id="differs"),
    pytest.param(("old",), ["old"], None, id="same"),
    pytest.param((), ["old"], None, id="no-verify"),
    pytest.param(("",), ["x"], "verification: replaced in run record: ['x']", id="empty-string"),
    pytest.param(("new",), [], "verification: replaced in run record: []", id="recorded-empty"),
])
def test_replaced_suite_warning(commands, recorded, warning):
    assert replaced_suite_warning(commands, recorded) == warning


@pytest.mark.parametrize("payload, warnings, answer", [
    pytest.param({"status": "done", "warnings": ["w1"]}, ("fallback", "replaced"),
                 {"status": "done", "warnings": ["w1", "fallback", "replaced"]}, id="appended-in-order"),
    pytest.param({"warnings": ["w1"]}, (None, "replaced"), {"warnings": ["w1", "replaced"]}, id="none-skipped"),
    pytest.param({"done": True}, (None, "replaced"), {"done": True, "warnings": ["replaced"]}, id="missing-key-created"),
    pytest.param({"warnings": []}, (None, None), {"warnings": []}, id="nothing-to-add"),
    pytest.param({"done": True}, (None, None), {"done": True}, id="no-key-nothing-to-add"),
    pytest.param({"warnings": ["w1"], "done": True}, ("x",), {"warnings": ["w1", "x"], "done": True},
                 id="key-kept-in-place"),
])
def test_with_trailing_warnings(payload, warnings, answer):
    result = with_trailing_warnings(payload, *warnings)

    assert (result, list(result)) == (answer, list(answer))


def test_the_payload_is_not_changed():
    payload = {"warnings": ["w1"]}

    result = with_trailing_warnings(payload, "x")

    assert (payload, result["warnings"] is payload["warnings"]) == ({"warnings": ["w1"]}, False)
```

- [ ] **Step 2: Run it to see it fail**

Run: `uv run pytest tests/modules/runs/application/logic/test_suite_warnings.py -q`
Expected: `ModuleNotFoundError` for `suite_warnings`.

- [ ] **Step 3: Implement**

`unlit/modules/runs/application/logic/suite_warnings.py`:

```python
from collections.abc import Mapping, Sequence
from typing import Any


def kept_suite_warnings(commands: Sequence[str], kept: list[str] | None) -> list[str]:
    """`[f"verification: kept from checkpoint: {kept!r}"]` when `commands` is not empty, `kept` is not `None` and
    `list(commands)` differs from `kept`; else `[]`."""
    if commands and kept is not None and list(commands) != kept:
        return [f"verification: kept from checkpoint: {kept!r}"]
    return []


def replaced_suite_warning(commands: Sequence[str], recorded: Sequence[str]) -> str | None:
    """`f"verification: replaced in run record: {list(recorded)!r}"` when `commands` is not empty and differs from
    `recorded`, compared as lists; else `None`."""
    if commands and list(commands) != list(recorded):
        return f"verification: replaced in run record: {list(recorded)!r}"
    return None


def with_trailing_warnings(payload: Mapping[str, Any], *warnings: str | None) -> dict[str, Any]:
    """A copy of `payload`. When any of `warnings` is not `None`, the copy's `warnings` is a new list: `payload`'s own
    (none when it has no `warnings` key), then each of `warnings` that is not `None`, in order; a missing key is added
    last. Every other key is kept in place, and `payload` is not changed."""
    added = [each for each in warnings if each is not None]
    if not added:
        return dict(payload)
    return {**payload, "warnings": [*payload.get("warnings", []), *added]}
```

- [ ] **Step 4: Run it to see it pass**

Run: `uv run pytest tests/modules/runs/application/logic/test_suite_warnings.py -q && uv run ruff check && uv run xarch check --strict`
Expected: 19 passed; clean.

- [ ] **Step 5: Commit**

```bash
git add unlit/modules/runs/application/logic/suite_warnings.py tests/modules/runs/application/logic/test_suite_warnings.py
git commit -m "feat(runs): the kept and replaced suite warnings and the trailing-warnings rule"
```

---

### Task 5: `resumed_run`

**Files:**
- Create: `unlit/modules/runs/application/logic/resumed_run.py`
- Test: `tests/modules/runs/application/logic/test_resumed_run.py`

**Interfaces:**
- Consumes: `HarnessOverride`, `with_harness_override` (`application/logic/harness_override.py`); `Launcher`, `Run`
  (`domain/models.py`).
- Produces: `resumed_run(run: Run, *, commands: Sequence[str], allow_no_verification: bool, launcher: Launcher,
  isolation_warning: str | None, harness_override: HarnessOverride | None) -> Run`.

- [ ] **Step 1: Write the failing test**

`tests/modules/runs/application/logic/test_resumed_run.py`:

```python
from pathlib import Path
from typing import Any

import pytest

from tests.modules.runs.builders import a_story_run, a_subtask_run
from unlit.modules.runs.application.logic.resumed_run import resumed_run
from unlit.modules.runs.domain.models import Run, RunConfig

RECORDED = Run(
    id="r1",
    workflow="task",
    repo_dir=Path("/repo"),
    base_branch="main",
    branch_prefix="m3",
    status="stopped",
    config=RunConfig(
        max_concurrent_stories=2, launcher="bwrap", verify=["old"], harness_timeout=600.0,
        harness_timeouts={"plan": 900.0},
    ),
)
OPTED = RECORDED.model_copy(update={"config": RECORDED.config.model_copy(update={"allow_no_verification": True})})
WITH_STORIES = RECORDED.model_copy(update={"stories": [a_story_run("s1", [a_subtask_run("c1", "stopped")])]})


def recorded_with(run: Run = RECORDED, **config: Any) -> Run:
    return run.model_copy(update={"config": run.config.model_copy(update=config)})


def resumed(run: Run, **given: Any) -> Run:
    arguments: dict[str, Any] = {
        "commands": (), "allow_no_verification": False, "launcher": "bwrap", "isolation_warning": None,
        "harness_override": None,
    }
    arguments.update(given)
    return resumed_run(run, **arguments)


@pytest.mark.parametrize("run, given, answer", [
    pytest.param(RECORDED, {}, RECORDED, id="no-flags"),
    pytest.param(RECORDED, {"commands": ("new", "")}, recorded_with(verify=["new", ""]), id="verify-replaces"),
    pytest.param(RECORDED, {"allow_no_verification": True}, recorded_with(allow_no_verification=True),
                 id="opt-out-widens"),
    pytest.param(OPTED, {"allow_no_verification": False}, OPTED, id="opt-out-never-narrows"),
    pytest.param(RECORDED, {"launcher": "direct", "isolation_warning": "fallback"},
                 recorded_with(launcher="direct", isolation_warning="fallback"), id="launcher-and-warning-replaced"),
    pytest.param(RECORDED, {"harness_override": (None, {"review": 60.0})},
                 recorded_with(harness_timeout=None, harness_timeouts={"review": 60.0}),
                 id="override-replaces-both-timeouts"),
    pytest.param(WITH_STORIES, {"commands": ("new",)}, recorded_with(WITH_STORIES, verify=["new"]),
                 id="status-and-rest-kept"),
])
def test_resumed_run(run, given, answer):
    assert resumed(run, **given) == answer


def test_the_loaded_run_is_not_changed():
    before = RECORDED.model_copy(deep=True)

    plain = resumed(RECORDED)
    replaced = resumed(RECORDED, commands=("new",), harness_override=(1.0, {}))
    plain.config.verify.append("x")

    assert (RECORDED == before, plain.config.verify is RECORDED.config.verify, replaced.config.verify) == (
        True, False, ["new"],
    )
```

- [ ] **Step 2: Run it to see it fail**

Run: `uv run pytest tests/modules/runs/application/logic/test_resumed_run.py -q`
Expected: `ModuleNotFoundError` for `resumed_run`.

- [ ] **Step 3: Implement**

`unlit/modules/runs/application/logic/resumed_run.py`:

```python
from collections.abc import Sequence

from unlit.modules.runs.application.logic.harness_override import HarnessOverride, with_harness_override
from unlit.modules.runs.domain.models import Launcher, Run


def resumed_run(
    run: Run,
    *,
    commands: Sequence[str],
    allow_no_verification: bool,
    launcher: Launcher,
    isolation_warning: str | None,
    harness_override: HarnessOverride | None,
) -> Run:
    """The record a resume of `run` runs with and writes: a copy of `run` with `harness_override` applied (both recorded
    timeouts replaced when it is given), whose config's `verify` is `list(commands)` when `commands` is not empty, else a
    new list of the recorded suite; whose `allow_no_verification` is the flag or the recorded value; and whose
    `launcher` and `isolation_warning` are the ones given. Every other field, the status included, is kept, and `run`
    is not changed."""
    overridden = with_harness_override(run, harness_override)
    config = overridden.config.model_copy(update={
        "verify": list(commands) if commands else list(overridden.config.verify),
        "allow_no_verification": allow_no_verification or overridden.config.allow_no_verification,
        "launcher": launcher,
        "isolation_warning": isolation_warning,
    })
    return overridden.model_copy(update={"config": config})
```

- [ ] **Step 4: Run it to see it pass**

Run: `uv run pytest tests/modules/runs/application/logic/test_resumed_run.py -q && uv run ruff check && uv run xarch check --strict`
Expected: 8 passed; clean.

- [ ] **Step 5: Commit**

```bash
git add unlit/modules/runs/application/logic/resumed_run.py tests/modules/runs/application/logic/test_resumed_run.py
git commit -m "feat(runs): resumed_run copies the record with only the passed flags over it"
```

---

### Task 6: `resume_refusals`

**Files:**
- Create: `unlit/modules/runs/application/logic/resume_refusals.py`
- Test: `tests/modules/runs/application/logic/test_resume_refusals.py`

**Interfaces:**
- Consumes: `is_canceled` (`unlit/kernel/logic/canceled.py`), `CARD_WORKFLOW`, `MILESTONE_WORKFLOW`
  (`domain/resume.py`), `NotResumableError`.
- Produces: `refuse_canceled(run: Run) -> None`, `refuse_unresumable_workflow(run: Run) -> None`.

- [ ] **Step 1: Write the failing test**

`tests/modules/runs/application/logic/test_resume_refusals.py`:

```python
from collections.abc import Callable

import pytest

from tests.modules.runs.builders import a_milestone_run
from unlit.modules.runs.application.logic.resume_refusals import refuse_canceled, refuse_unresumable_workflow
from unlit.modules.runs.domain.errors import NotResumableError
from unlit.modules.runs.domain.models import Run

CANCELED = "run r1 was canceled; start new work with `unlit run --milestone`"


def refusal(rule: Callable[[Run], None], run: Run) -> str | None:
    try:
        rule(run)
    except NotResumableError as error:
        return str(error)
    return None


@pytest.mark.parametrize("run, answer", [
    pytest.param(a_milestone_run("r1", status="canceled"), CANCELED, id="canceled"),
    pytest.param(a_milestone_run("r1", status="stopped").model_copy(update={"status": "cancelled"}), CANCELED,
                 id="cancelled"),
    pytest.param(a_milestone_run("r1", status="canceled", workflow="task"), CANCELED, id="task-run"),
    pytest.param(a_milestone_run("r1", status="stopped"), None, id="stopped"),
])
def test_refuse_canceled(run, answer):
    assert refusal(refuse_canceled, run) == answer


@pytest.mark.parametrize("workflow, answer", [
    pytest.param("task", None, id="task"),
    pytest.param("milestone", None, id="milestone"),
    pytest.param(
        "integrate", "run 'r1' records workflow 'integrate', and `resume` continues only 'task' and 'milestone' runs",
        id="integrate",
    ),
])
def test_refuse_unresumable_workflow(workflow, answer):
    assert refusal(refuse_unresumable_workflow, a_milestone_run("r1", status="stopped", workflow=workflow)) == answer
```

- [ ] **Step 2: Run it to see it fail**

Run: `uv run pytest tests/modules/runs/application/logic/test_resume_refusals.py -q`
Expected: `ModuleNotFoundError` for `resume_refusals`.

- [ ] **Step 3: Implement**

`unlit/modules/runs/application/logic/resume_refusals.py`:

```python
from unlit.kernel.logic.canceled import is_canceled
from unlit.modules.runs.domain.errors import NotResumableError
from unlit.modules.runs.domain.models import Run
from unlit.modules.runs.domain.resume import CARD_WORKFLOW, MILESTONE_WORKFLOW


def refuse_canceled(run: Run) -> None:
    """Raise `NotResumableError` when `run` is canceled, in either spelling, whatever its workflow: `run <id> was
    canceled; start new work with `unlit run --milestone``. Return otherwise."""
    if is_canceled(run.status):
        raise NotResumableError(f"run {run.id} was canceled; start new work with `unlit run --milestone`")


def refuse_unresumable_workflow(run: Run) -> None:
    """Raise `NotResumableError` naming the run and its workflow when `run` records a workflow other than `task` and
    `milestone`, the only two a resume continues. Return otherwise."""
    if run.workflow not in (CARD_WORKFLOW, MILESTONE_WORKFLOW):
        raise NotResumableError(
            f"run {run.id!r} records workflow {run.workflow!r}, and `resume` continues only {CARD_WORKFLOW!r} and"
            f" {MILESTONE_WORKFLOW!r} runs"
        )
```

- [ ] **Step 4: Run it to see it pass**

Run: `uv run pytest tests/modules/runs/application/logic/test_resume_refusals.py -q && uv run ruff check && uv run xarch check --strict`
Expected: 7 passed; clean.

- [ ] **Step 5: Commit**

```bash
git add unlit/modules/runs/application/logic/resume_refusals.py tests/modules/runs/application/logic/test_resume_refusals.py
git commit -m "feat(runs): resume refuses a canceled run and a workflow it does not continue"
```

---

### Task 7: `task_resume_payload`

**Files:**
- Create: `unlit/modules/runs/application/logic/task_resume_payload.py`
- Test: `tests/modules/runs/application/logic/test_task_resume_payload.py`

**Interfaces:**
- Consumes: `LeaseHolder` (`domain/claims.py`), `Attempt`, `PhaseRun`, `SubtaskRun` (`domain/models.py`),
  `SubtaskDrive` (`domain/steps.py`).
- Produces: `task_resume_payload(*, run_id: str, story_id: str, subtask: SubtaskRun, status: str, drive: SubtaskDrive,
  warnings: Sequence[str], discarded: Sequence[tuple[PhaseRun, Attempt]], took_over: LeaseHolder | None) -> dict[str, Any]`,
  keys `run_id, card_id, story_id, branch, base_branch, worktree, status, failed_phase, detail, skipped, warnings,
  resumed_from, discarded_attempts` and then `took_over` only when given.

- [ ] **Step 1: Write the failing test**

`tests/modules/runs/application/logic/test_task_resume_payload.py`:

```python
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pytest

from tests.modules.runs.builders import a_phase_run, a_subtask_run, an_attempt
from unlit.modules.runs.application.logic.task_resume_payload import task_resume_payload
from unlit.modules.runs.domain.claims import LeaseHolder
from unlit.modules.runs.domain.steps import SubtaskDrive

WORKTREE = Path("/w/repo/.worktrees/m1-task-card-1")
SUBTASK = a_subtask_run("card-1", "stopped").model_copy(update={"worktree_path": WORKTREE})
DRIVE = SubtaskDrive("escalated", failed_phase="review", detail="gave up", resumed_at="implement", skipped=("plan",))
DEAD = LeaseHolder(run_id="r1", pid=7, host="old", heartbeat_at=datetime(2026, 9, 30, 7, 50, tzinfo=UTC))
ORPHANS = [(a_phase_run("plan"), an_attempt(1, "started")), (a_phase_run("implement"), an_attempt(2, "started"))]
BASE = {
    "run_id": "r1",
    "card_id": "card-1",
    "story_id": "story-1",
    "branch": "m1/task-card-1",
    "base_branch": "main",
    "worktree": str(WORKTREE),
    "status": "escalated",
    "failed_phase": "review",
    "detail": "gave up",
    "skipped": ["plan"],
    "warnings": ["w1"],
    "resumed_from": "implement",
    "discarded_attempts": [],
}


def payload(**given: Any) -> dict[str, Any]:
    arguments: dict[str, Any] = {
        "run_id": "r1", "story_id": "story-1", "subtask": SUBTASK, "status": "escalated", "drive": DRIVE,
        "warnings": ["w1"], "discarded": [], "took_over": None,
    }
    arguments.update(given)
    return task_resume_payload(**arguments)


@pytest.mark.parametrize("given, answer", [
    pytest.param({}, BASE, id="keys-in-order"),
    pytest.param({"subtask": a_subtask_run("card-1", "stopped")}, {**BASE, "worktree": None}, id="no-worktree"),
    pytest.param({"drive": SubtaskDrive("escalated", failed_phase="review", detail="gave up", skipped=("plan",))},
                 {**BASE, "resumed_from": None}, id="declined"),
    pytest.param({"discarded": ORPHANS},
                 {**BASE, "discarded_attempts": [{"phase": "plan", "n": 1}, {"phase": "implement", "n": 2}]},
                 id="discarded"),
    pytest.param({"took_over": DEAD},
                 {**BASE, "took_over": {"pid": 7, "host": "old", "heartbeat_at": "2026-09-30T07:50:00+00:00"}},
                 id="took-over"),
])
def test_the_payload_reports_the_resume(given, answer):
    result = payload(**given)

    assert (result, list(result)) == (answer, list(answer))


def test_the_payload_s_lists_are_new():
    warnings = ["w1"]

    result = payload(warnings=warnings)
    warnings.append("w2")

    assert (result["warnings"], result["skipped"]) == (["w1"], ["plan"])
```

- [ ] **Step 2: Run it to see it fail**

Run: `uv run pytest tests/modules/runs/application/logic/test_task_resume_payload.py -q`
Expected: `ModuleNotFoundError` for `task_resume_payload`.

- [ ] **Step 3: Implement**

`unlit/modules/runs/application/logic/task_resume_payload.py`:

```python
from collections.abc import Sequence
from typing import Any

from unlit.modules.runs.domain.claims import LeaseHolder
from unlit.modules.runs.domain.models import Attempt, PhaseRun, SubtaskRun
from unlit.modules.runs.domain.steps import SubtaskDrive


def task_resume_payload(
    *,
    run_id: str,
    story_id: str,
    subtask: SubtaskRun,
    status: str,
    drive: SubtaskDrive,
    warnings: Sequence[str],
    discarded: Sequence[tuple[PhaseRun, Attempt]],
    took_over: LeaseHolder | None,
) -> dict[str, Any]:
    """The payload of a resumed `task` run, keys in this order: `run_id`, `card_id` (the subtask's), `story_id`,
    `branch` and `base_branch` (the subtask row's), `worktree` (the subtask's worktree as text, `None` when it has
    none), `status`, `failed_phase` and `detail` (the drive's), `skipped` (a list of the drive's), `warnings` (a new
    list), `resumed_from` (the phase the drive continued at, `None` when it started over), `discarded_attempts` (each
    `{"phase", "n"}` of `discarded`, in order); then, only when `took_over` is given, `took_over`: its `pid`, `host` and
    `heartbeat_at` as `isoformat()`."""
    payload: dict[str, Any] = {
        "run_id": run_id,
        "card_id": subtask.card_id,
        "story_id": story_id,
        "branch": subtask.branch,
        "base_branch": subtask.base_branch,
        "worktree": None if subtask.worktree_path is None else str(subtask.worktree_path),
        "status": status,
        "failed_phase": drive.failed_phase,
        "detail": drive.detail,
        "skipped": list(drive.skipped),
        "warnings": list(warnings),
        "resumed_from": drive.resumed_at,
        "discarded_attempts": [{"phase": phase.name, "n": attempt.n} for phase, attempt in discarded],
    }
    if took_over is not None:
        payload["took_over"] = {
            "pid": took_over.pid,
            "host": took_over.host,
            "heartbeat_at": took_over.heartbeat_at.isoformat(),
        }
    return payload
```

- [ ] **Step 4: Run it to see it pass**

Run: `uv run pytest tests/modules/runs/application/logic/test_task_resume_payload.py -q && uv run ruff check && uv run xarch check --strict`
Expected: 6 passed; clean.

- [ ] **Step 5: Commit**

```bash
git add unlit/modules/runs/application/logic/task_resume_payload.py tests/modules/runs/application/logic/test_task_resume_payload.py
git commit -m "feat(runs): task_resume_payload reports a resumed task run"
```

---

### Task 8: `IsolationProbe`, `FakeIsolationProbe`, `HarnessIsolation`

**Files:**
- Create: `unlit/modules/runs/application/ports/isolation_probe.py`
- Create: `tests/fakes/fake_isolation_probe.py`
- Create: `unlit/modules/runs/adapters/harness_isolation.py`
- Test: `tests/modules/runs/application/ports/test_isolation_probe.py` (integration, over the fake)
- Test: `tests/modules/runs/adapters/test_harness_isolation.py` (unit, a stub controller)

**Interfaces:**
- Consumes: `IsolationUnavailableError` (Task 1); `harness`'s contract `ResolveIsolation`, `ResolveIsolationResult`,
  `IsolationResolved`, `IsolationUnavailable`, `Isolation`.
- Produces: `IsolationProbe.resolve(requested: str) -> tuple[Launcher, str | None]`;
  `FakeIsolationProbe(answers: Mapping[str, tuple[Launcher, str | None] | IsolationUnavailableError] | None = None)`
  with `asked: list[str]`; `HarnessIsolation(harness)` with `resolve`.

- [ ] **Step 1: Write the failing tests**

`tests/modules/runs/application/ports/test_isolation_probe.py`:

```python
import pytest

from tests.fakes.fake_isolation_probe import FakeIsolationProbe
from unlit.modules.runs.application.ports.isolation_probe import IsolationProbe
from unlit.modules.runs.domain.errors import IsolationUnavailableError

UNAVAILABLE = IsolationUnavailableError("bwrap", "bwrap --ro-bind / / true: exit 1")


def answered(port: IsolationProbe, requested: str) -> object:
    try:
        return port.resolve(requested)
    except IsolationUnavailableError as error:
        return error


@pytest.mark.parametrize("answers, requested, answer", [
    pytest.param({"auto": ("direct", "isolation unavailable: no bwrap; running direct")}, "auto",
                 ("direct", "isolation unavailable: no bwrap; running direct"), id="scripted"),
    pytest.param({}, "unshare", ("unshare", None), id="unscripted"),
    pytest.param({"bwrap": UNAVAILABLE}, "bwrap", UNAVAILABLE, id="unavailable"),
])
def test_the_fake_answers_records_and_raises(answers, requested, answer):
    fake = FakeIsolationProbe(answers)
    port: IsolationProbe = fake

    assert (answered(port, requested), fake.asked) == (answer, [requested])
```

`tests/modules/runs/adapters/test_harness_isolation.py`:

```python
import pytest

from unlit.modules.harness.contract import (
    Isolation,
    IsolationResolved,
    IsolationUnavailable,
    ResolveIsolation,
    ResolveIsolationResult,
)
from unlit.modules.runs.adapters.harness_isolation import HarnessIsolation
from unlit.modules.runs.domain.errors import IsolationUnavailableError

DETAIL = "unshare --user --map-root-user true: exit 1"
FALLBACK = "isolation unavailable: bwrap not found; running direct"


class Answering:
    def __init__(self, answer: ResolveIsolationResult) -> None:
        self.answer = answer
        self.sent: list[ResolveIsolation] = []

    def resolve_isolation(self, command: ResolveIsolation) -> ResolveIsolationResult:
        self.sent.append(command)
        return self.answer


@pytest.mark.parametrize("answer, resolved", [
    pytest.param(IsolationResolved(Isolation("bwrap", None)), ("bwrap", None), id="bwrap"),
    pytest.param(IsolationResolved(Isolation("direct", FALLBACK)), ("direct", FALLBACK), id="direct-with-warning"),
])
def test_a_resolved_request_answers_its_mode_and_warning(answer, resolved):
    assert HarnessIsolation(Answering(answer)).resolve("bwrap") == resolved


def test_an_unavailable_mode_raises_the_runs_error():
    with pytest.raises(IsolationUnavailableError) as caught:
        HarnessIsolation(Answering(IsolationUnavailable("unshare", DETAIL))).resolve("unshare")

    assert (caught.value.mode, caught.value.detail, str(caught.value)) == (
        "unshare", DETAIL, f"isolation unshare is unavailable: {DETAIL} — pass --isolation none to run without it",
    )


def test_the_request_is_sent_once_as_given():
    harness = Answering(IsolationResolved(Isolation("bwrap", None)))

    HarnessIsolation(harness).resolve("bwrap")

    assert harness.sent == [ResolveIsolation("bwrap")]
```

- [ ] **Step 2: Run them to see them fail**

Run: `uv run pytest tests/modules/runs/application/ports/test_isolation_probe.py tests/modules/runs/adapters/test_harness_isolation.py -q`
Expected: two collection errors (`ModuleNotFoundError`).

- [ ] **Step 3: Implement the port, the fake and the adapter**

`unlit/modules/runs/application/ports/isolation_probe.py`:

```python
from typing import Protocol

from unlit.modules.runs.domain.models import Launcher


class IsolationProbe(Protocol):
    """How this host can contain a harness process."""

    def resolve(self, requested: str) -> tuple[Launcher, str | None]:
        """The launcher mode the isolation request `requested` gives on this host, and the warning to show, if any.

        `none` is `direct` with no warning and probes nothing. `bwrap` or `unshare` probes only that mode and never falls
        back: one this host cannot start raises `IsolationUnavailableError(requested, detail)`, `detail` the probe's
        reason, starting with its argv.
        """
        ...
```

`tests/fakes/fake_isolation_probe.py`:

```python
from collections.abc import Mapping

from unlit.modules.runs.domain.errors import IsolationUnavailableError
from unlit.modules.runs.domain.models import Launcher

Answer = tuple[Launcher, str | None] | IsolationUnavailableError


class FakeIsolationProbe:
    """`IsolationProbe` answering from `answers`, keyed by the request.

    `resolve(requested)` appends `requested` to `asked` (a list), then raises the answer when it is an
    `IsolationUnavailableError`, answers it otherwise, and answers `(requested, None)` for a request with no entry.
    """

    def __init__(self, answers: Mapping[str, Answer] | None = None) -> None:
        self.answers: dict[str, Answer] = dict(answers or {})
        self.asked: list[str] = []

    def resolve(self, requested: str) -> tuple[Launcher, str | None]:
        self.asked.append(requested)
        answer = self.answers.get(requested)
        if answer is None:
            return requested, None
        if isinstance(answer, IsolationUnavailableError):
            raise answer
        return answer
```

`unlit/modules/runs/adapters/harness_isolation.py`:

```python
from typing import Protocol

from unlit.modules.harness.contract import (
    IsolationResolved,
    IsolationUnavailable,
    ResolveIsolation,
    ResolveIsolationResult,
)
from unlit.modules.runs.application.ports.isolation_probe import IsolationProbe
from unlit.modules.runs.domain.errors import IsolationUnavailableError
from unlit.modules.runs.domain.models import Launcher


class _Harness(Protocol):
    def resolve_isolation(self, command: ResolveIsolation) -> ResolveIsolationResult: ...


class HarnessIsolation(IsolationProbe):
    """`IsolationProbe` over the `harness` module's controller. Construction does nothing."""

    def __init__(self, harness: _Harness) -> None:
        self._harness = harness

    def resolve(self, requested: str) -> tuple[Launcher, str | None]:
        """Send `ResolveIsolation(requested)` to `harness` once: `IsolationResolved(isolation)` answers
        `(isolation.mode, isolation.warning)`; `IsolationUnavailable(mode, detail)` raises
        `IsolationUnavailableError(mode, detail)`. Any other exception propagates."""
        match self._harness.resolve_isolation(ResolveIsolation(requested)):
            case IsolationResolved(isolation):
                return isolation.mode, isolation.warning
            case IsolationUnavailable(mode, detail):
                raise IsolationUnavailableError(mode, detail)
```

- [ ] **Step 4: Run them to see them pass**

Run: `uv run pytest tests/modules/runs/application/ports/test_isolation_probe.py tests/modules/runs/adapters/test_harness_isolation.py -q && uv run ruff check && uv run xarch check --strict`
Expected: 7 passed; clean. If `xarch check --strict` reports `HarnessIsolation.resolve` or the fake as anything (a
weak finding included), fix it by its `fix:` line; do not loosen the profile.

- [ ] **Step 5: Commit**

```bash
git add unlit/modules/runs/application/ports/isolation_probe.py unlit/modules/runs/adapters/harness_isolation.py tests/fakes/fake_isolation_probe.py tests/modules/runs/application/ports/test_isolation_probe.py tests/modules/runs/adapters/test_harness_isolation.py
git commit -m "feat(runs): IsolationProbe port, HarnessIsolation over harness, and its fake"
```

---

### Task 9: `TaskResumeService` and the rig's task-run builders

**Files:**
- Create: `unlit/modules/runs/application/services/task_resume_service.py`
- Modify: `tests/modules/runs/application/services/story_rig.py`
- Test: `tests/modules/runs/application/services/test_task_resume_service.py`

**Interfaces:**
- Consumes: `select_resumable`, `orphan_attempts` (`application/logic/resume_selection.py`), `card_claim`
  (`application/logic/claim_keys.py`), `card_run_status` (`application/logic/card_run_status.py`),
  `checkpoint_resume_phase` (Task 2), `kept_suite` (Task 3), `kept_suite_warnings` (Task 4), `task_resume_payload`
  (Task 7), `RunRecords`, `RunsBoard`, `DriverFactory` (`application/services/card_run_service.py`),
  `CommentOutboxService`, `Clock`, `StopSignal`.
- Produces:
  - `TaskResumeService(records: RunRecords, board: RunsBoard, drivers: DriverFactory, comments: CommentOutboxService,
    clock: Clock, task_digest: str)` with `resume(run: Run, *, root: Path, commands: Sequence[str] = ()) -> dict[str, Any]`.
  - In `story_rig.py`: `TASK_RUN_ID = mint_run_id(A1, NOW)`, `A1_WORKTREE = worktree_for(ROOT, A1_BRANCH)`,
    `Rig.driven_from: list[Run]`, `Rig.task_resumes() -> TaskResumeService`,
    `an_in_flight_subtask(status="stopped", *, phases=(), worktree=A1_WORKTREE) -> SubtaskRun`,
    `a_recorded_task_run(subtasks=None, *, status="stopped", config=None) -> Run`,
    `a_task_checkpoint(reason="turn", *, current="implement", queue=(), digest=TASK_DIGEST, kept=None) -> RunCheckpoint`.

- [ ] **Step 1: Add the rig's builders and `task_resumes`**

In `tests/modules/runs/application/services/story_rig.py`:

1. Add imports (ruff `--fix` sorts them):

```python
from unlit.modules.runs.application.services.task_resume_service import TaskResumeService
from unlit.modules.runs.domain.models import PhaseRun, Run, RunConfig, StoryRun, SubtaskRun
from unlit.modules.runs.domain.resume import CARD_WORKFLOW, MILESTONE_WORKFLOW, RunCheckpoint
```

(replace the existing `from unlit.modules.runs.domain.models import Run, RunConfig, StoryRun` and
`from unlit.modules.runs.domain.resume import MILESTONE_WORKFLOW` lines with these two.)

2. After the line `MILESTONE_RUN_ID = mint_run_id(MILESTONE, NOW)`, add:

```python
TASK_RUN_ID = mint_run_id(A1, NOW)
A1_WORKTREE = worktree_for(ROOT, A1_BRANCH)
```

3. Add a field to `Rig`, after `integration_error`:

```python
    driven_from: list[Run] = field(default_factory=list)
```

4. Replace `Rig.drivers` with:

```python
    def drivers(self, run: Run) -> FakeSubtaskDriver:
        self.journal.append(("drivers", run.id))
        self.driven_from.append(run)
        return self.driver
```

5. Add a method to `Rig`, right after `card_runs`:

```python
    def task_resumes(self) -> TaskResumeService:
        return TaskResumeService(
            self.records, self.board, self.drivers, CommentOutboxService(self.outbox, self.board, self.clock),
            self.clock, TASK_DIGEST,
        )
```

6. Add these builders after `a_recorded_milestone_run`:

```python
def an_in_flight_subtask(
    status: str = "stopped", *, phases: Sequence[PhaseRun] = (), worktree: Path | None = A1_WORKTREE,
) -> SubtaskRun:
    return SubtaskRun(
        card_id=A1, branch=A1_BRANCH, base_branch="main", status=status, worktree_path=worktree, phases=list(phases),
    )


def a_recorded_task_run(
    subtasks: Sequence[SubtaskRun] | None = None, *, status: str = "stopped", config: RunConfig | None = None,
) -> Run:
    story = StoryRun(
        card_id=A, title="Story 1", level=0, status="started",
        subtasks=[an_in_flight_subtask()] if subtasks is None else list(subtasks),
    )
    return Run(
        id=TASK_RUN_ID,
        workflow=CARD_WORKFLOW,
        repo_dir=ROOT,
        base_branch="main",
        branch_prefix=PREFIX,
        status=status,
        started_at=NOW,
        config=RunConfig() if config is None else config,
        stories=[story],
    )


def a_task_checkpoint(
    reason: str = "turn",
    *,
    current: str | None = "implement",
    queue: Sequence[str] = (),
    digest: str = TASK_DIGEST,
    kept: Sequence[str] | None = None,
) -> RunCheckpoint:
    agent: dict[str, Any] = {
        "current_turn": None if current is None else {"kwargs": {"phase": current, "loop": 0}},
        "queue": [{"kwargs": {"phase": phase, "loop": 0}} for phase in queue],
    }
    if kept is not None:
        agent["context_pool"] = {"items": [{"id": "subtask", "content": {"commands": list(kept)}}]}
    return RunCheckpoint(
        run_id=TASK_RUN_ID, card_id=A1, seq=3, workflow=CARD_WORKFLOW, digest=digest, reason=reason, agent=agent,
    )
```

- [ ] **Step 2: Write the failing service test**

`tests/modules/runs/application/services/test_task_resume_service.py`:

```python
from collections.abc import Sequence
from datetime import timedelta
from typing import Any

import pytest

from tests.modules.runs.application.services.story_rig import (
    A,
    A1,
    A2,
    A2_BRANCH,
    NOW,
    ROOT,
    TASK_DIGEST,
    TASK_RUN_ID,
    TOKEN,
    Rig,
    a_recorded_task_run,
    a_rig,
    a_task_checkpoint,
    an_in_flight_subtask,
)
from tests.modules.runs.builders import an_attempt
from unlit.kernel.stop import StopSignal
from unlit.modules.runs.application.logic.resumed_run import resumed_run
from unlit.modules.runs.domain.claims import ClaimHolder, LeaseHolder
from unlit.modules.runs.domain.errors import (
    BoardError,
    BoardLockError,
    CheckpointMismatchError,
    ClaimedError,
    ClaimHeldError,
    LeaseHeldError,
    NotResumableError,
    RunIsLiveError,
    SubtaskWalkError,
)
from unlit.modules.runs.domain.models import PhaseRun, Run, RunConfig, SubtaskRun
from unlit.modules.runs.domain.steps import SubtaskDrive

CLAIM = f"card:{A1}"
OTHER_RUN = "20260930T075900Z-0000beef"
BEAT = NOW - timedelta(seconds=5)
DEAD = LeaseHolder(run_id=TASK_RUN_ID, pid=7, host="old", heartbeat_at=NOW - timedelta(minutes=10))
LIVE = LeaseHolder(run_id=TASK_RUN_ID, pid=41, host="h", heartbeat_at=BEAT)
CLAIMED = ClaimHolder(key=CLAIM, run_id=OTHER_RUN, pid=41, host="h", heartbeat_at=BEAT)
CLAIMED_TEXT = (
    f"card {A1} is being driven by run {OTHER_RUN} (pid 41 on h, heartbeat 5s ago); wait for it, or"
    f" `unlit pause {OTHER_RUN}`"
)
LIVE_TEXT = (
    f"run {TASK_RUN_ID} is still running in pid 41 on h (heartbeat 5s ago); wait for it to exit, or"
    f" `unlit status {TASK_RUN_ID}`"
)
CHECKPOINT = a_task_checkpoint()
ORPHAN = an_attempt(1, "started")
PLAN = PhaseRun(name="plan", kind="agent", status="started", attempts=[ORPHAN])
A2_ROW = SubtaskRun(card_id=A2, branch=A2_BRANCH, base_branch="main", status="started")
DONE = SubtaskDrive("done")
ESCALATED = SubtaskDrive("escalated", "review", "gave up")
LOCK_BUSY = BoardLockError("the board lock is busy", kind="LockTimeoutError")
FLUSH_WARNING = f"board comment k1 on card {A1} not posted (attempt 1 of 3), will retry: the board lock is busy"
FRESH = "start a fresh run with `unlit run --card`"
ORDER = frozenset({
    "hold", "pending_comments", "record_attempt", "record_run", "record_story", "record_subtask", "drivers",
    "controlled", "drive", "closed", "release",
})


def a_resume_rig(checkpoints: Sequence[Any] = (CHECKPOINT,), drive: Any = DONE) -> Rig:
    rig = a_rig()
    rig.records.checkpoints = tuple(checkpoints)
    rig.driver.drives[A1] = drive
    return rig


def resume(rig: Rig, run: Run, commands: Sequence[str] = ()) -> dict[str, Any]:
    return rig.task_resumes().resume(run, root=ROOT, commands=commands)


def queue_a_leftover(rig: Rig) -> None:
    rig.outbox.enqueue_comment(run_id=TASK_RUN_ID, card_id=A1, key="k1", body="leftover", now=NOW)


def stopped_when_requested(stop: StopSignal) -> SubtaskDrive:
    return SubtaskDrive("stopped", before_phase="review") if stop.requested else DONE


def test_a_resume_holds_flushes_marks_records_and_drives_from_the_checkpoint():
    rig = a_resume_rig(drive=SubtaskDrive("done", resumed_at="implement"))
    run = a_recorded_task_run([an_in_flight_subtask(phases=[PLAN])], config=RunConfig(verify=["uv run pytest"]))

    payload = resume(rig, run)

    resumed = run.stories[0].subtasks[0].model_copy(update={"status": "started"})
    drive = rig.driven()[0]
    assert rig.timeline(ORDER) == [
        "hold", "pending_comments", "record_attempt", "record_run", "record_story", "record_subtask", "drivers",
        "controlled", "drive", "closed", "record_run", "record_story", "record_subtask", "release",
    ]
    assert (rig.journal[0], drive[3], drive[4], drive[5], drive[8], payload["resumed_from"]) == (
        ("hold", TASK_RUN_ID, (CLAIM,)), resumed, ROOT, ("uv run pytest",), CHECKPOINT, "implement",
    )


@pytest.mark.parametrize("config, commands, driven", [
    pytest.param(RunConfig(verify=["uv run pytest"]), (), (("uv run pytest",), False), id="recorded-suite"),
    pytest.param(RunConfig(verify=["uv run pytest"]), ("make test",), (("uv run pytest",), False),
                 id="passed-verify-differs"),
    pytest.param(RunConfig(allow_no_verification=True), (), ((), True), id="opted-out"),
])
def test_the_walk_gets_the_recorded_suite_and_the_run_s_opt_out(config, commands, driven):
    rig = a_resume_rig()

    resume(rig, a_recorded_task_run(config=config), commands)

    drive = rig.driven()[0]
    assert (drive[5], drive[6]) == driven


@pytest.mark.parametrize("lock_error, kept, commands, drive_warnings, warnings", [
    pytest.param(LOCK_BUSY, ["uv run pytest"], ("make test",), ("w1",),
                 [FLUSH_WARNING, "verification: kept from checkpoint: ['uv run pytest']", "w1"], id="all-three"),
    pytest.param(LOCK_BUSY, None, (), (), [FLUSH_WARNING], id="flush-fails"),
    pytest.param(None, ["uv run pytest"], ("uv run pytest",), (), [], id="same-verify"),
    pytest.param(None, ["uv run pytest"], (), (), [], id="no-verify"),
])
def test_the_payload_s_warnings_are_the_flush_s_then_the_kept_suite_s_then_the_drive_s(
    lock_error, kept, commands, drive_warnings, warnings,
):
    rig = a_resume_rig([a_task_checkpoint(kept=kept)], SubtaskDrive("done", warnings=drive_warnings))
    queue_a_leftover(rig)
    rig.board.lock_error = lock_error

    payload = resume(rig, a_recorded_task_run(), commands)

    assert (payload["warnings"], len(rig.driven())) == (warnings, 1)


def test_a_refused_resume_with_a_differing_verify_answers_no_payload():
    rig = a_resume_rig([a_task_checkpoint(kept=["uv run pytest"], digest="old-digest")])

    with pytest.raises(CheckpointMismatchError):
        resume(rig, a_recorded_task_run(), ("make test",))

    assert rig.driven() == []


@pytest.mark.parametrize("checkpoint, drive, controls, statuses, resumed_from", [
    pytest.param(CHECKPOINT, SubtaskDrive("done", resumed_at="implement"), (),
                 {"run": "done", A: "done", A1: "done"}, "implement", id="done"),
    pytest.param(CHECKPOINT, ESCALATED, (), {"run": "escalated", A: "escalated", A1: "escalated"}, None,
                 id="escalated"),
    pytest.param(CHECKPOINT, stopped_when_requested, ("pause",), {"run": "stopped", A: "stopped", A1: "stopped"}, None,
                 id="paused"),
    pytest.param(CHECKPOINT, stopped_when_requested, ("cancel",), {"run": "canceled", A: "stopped", A1: "stopped"},
                 None, id="canceled"),
    pytest.param(a_task_checkpoint("parked", current=None, queue=["review"]), SubtaskDrive("done", resumed_at="review"),
                 (), {"run": "done", A: "done", A1: "done"}, "review", id="parked-checkpoint-to-done"),
])
def test_the_run_ends_as_the_walk_and_the_stop_say(checkpoint, drive, controls, statuses, resumed_from):
    rig = a_resume_rig([checkpoint], drive)
    rig.records.controls = controls

    payload = resume(rig, a_recorded_task_run())

    assert (rig.statuses(), payload["status"], payload["resumed_from"]) == (statuses, statuses["run"], resumed_from)


@pytest.mark.parametrize("checkpoints, error, message", [
    pytest.param(
        (), NotResumableError,
        f"card {A1} in run {TASK_RUN_ID!r} has no checkpoint to resume from: the run died before its first turn, or it"
        f" predates checkpoints; {FRESH}",
        id="no-checkpoint",
    ),
    pytest.param(
        (a_task_checkpoint("done", current=None),), NotResumableError,
        f"the newest checkpoint of card {A1} in run {TASK_RUN_ID!r} is 'done', so there is no turn to continue -- only"
        f" the final status write was lost; {FRESH} if the card still needs work",
        id="done",
    ),
    pytest.param(
        (a_task_checkpoint(digest="old-digest"),), CheckpointMismatchError,
        f"workflow changed since checkpoint: checkpoint #3 of card {A1} in run {TASK_RUN_ID!r} was saved under digest"
        f" old-digest, but workflow 'task' now has digest {TASK_DIGEST}; {FRESH}",
        id="changed-digest",
    ),
    pytest.param(
        (a_task_checkpoint("escalated", current=None),), NotResumableError,
        f"the newest checkpoint of card {A1} in run {TASK_RUN_ID!r} is 'escalated' with no turn left to run: a phase"
        f" escalated and ended the walk; {FRESH}",
        id="escalated-no-turn",
    ),
])
def test_a_refused_checkpoint_writes_nothing_under_the_released_hold(checkpoints, error, message):
    rig = a_resume_rig(checkpoints)
    queue_a_leftover(rig)

    with pytest.raises(error) as caught:
        resume(rig, a_recorded_task_run([an_in_flight_subtask(phases=[PLAN])]))

    assert (str(caught.value), rig.journal, rig.posts(), rig.outbox.rows["k1"].state) == (
        message, [("hold", TASK_RUN_ID, (CLAIM,)), ("release", TOKEN)], [], "pending",
    )


@pytest.mark.parametrize("subtasks, failing, claims, error, message", [
    pytest.param(
        [an_in_flight_subtask("done")], (), (), NotResumableError,
        f"run {TASK_RUN_ID!r} has no subtask recorded 'started' or 'stopped', so there is no work in flight to pick up"
        f" (found: {A1}=done); `unlit status {TASK_RUN_ID}` shows the run as it stands",
        id="nothing-in-flight-done",
    ),
    pytest.param(
        [an_in_flight_subtask("escalated")], (), (), NotResumableError,
        f"run {TASK_RUN_ID!r} has no subtask recorded 'started' or 'stopped', so there is no work in flight to pick up"
        f" (found: {A1}=escalated); `unlit status {TASK_RUN_ID}` shows the run as it stands",
        id="nothing-in-flight-escalated",
    ),
    pytest.param(
        [an_in_flight_subtask(), A2_ROW], (), (), NotResumableError,
        f"run {TASK_RUN_ID!r} has 2 subtasks recorded 'started' or 'stopped' ({A1}, {A2}), and `resume` drives one"
        f" subtask the way `run --card` does; `unlit status {TASK_RUN_ID}` shows all of them",
        id="two-in-flight",
    ),
    pytest.param(None, (A1,), (), BoardError, f"card {A1} is failing", id="card-gone"),
    pytest.param(None, (A,), (), BoardError, f"card {A} is failing", id="parent-gone"),
    pytest.param(None, (), (CLAIMED,), ClaimedError, CLAIMED_TEXT, id="claimed"),
])
def test_a_refusal_before_the_hold_holds_and_writes_nothing(subtasks, failing, claims, error, message):
    rig = a_resume_rig()
    rig.board.failing.update(failing)
    rig.records.claims = claims

    with pytest.raises(error) as caught:
        resume(rig, a_recorded_task_run(subtasks))

    assert (str(caught.value), rig.journal) == (message, [])


@pytest.mark.parametrize("refusal, error, cause, message", [
    pytest.param(LIVE, RunIsLiveError, LeaseHeldError, LIVE_TEXT, id="lease"),
    pytest.param(CLAIMED, ClaimedError, ClaimHeldError, CLAIMED_TEXT, id="claim"),
])
def test_a_live_holder_or_claim_met_on_entry_is_refused_with_nothing_written(refusal, error, cause, message):
    rig = a_resume_rig()
    rig.records.refusal = refusal

    with pytest.raises(error) as caught:
        resume(rig, a_recorded_task_run())

    assert (str(caught.value), type(caught.value.__cause__), rig.journal) == (
        message, cause, [("hold", TASK_RUN_ID, (CLAIM,))],
    )


def test_a_displaced_dead_holder_is_reported_under_took_over():
    rig = a_resume_rig()
    rig.records.displaced = DEAD

    payload = resume(rig, a_recorded_task_run())

    assert (list(payload)[-1], payload["took_over"]) == (
        "took_over", {"pid": 7, "host": "old", "heartbeat_at": DEAD.heartbeat_at.isoformat()},
    )


def test_an_orphan_attempt_is_discarded_and_reported():
    rig = a_resume_rig()

    payload = resume(rig, a_recorded_task_run([an_in_flight_subtask(phases=[PLAN])]))

    marked = next(entry for entry in rig.journal if entry[0] == "record_attempt")
    assert (payload["discarded_attempts"], marked, rig.names({"record_attempt", "record_run"})[:2]) == (
        [{"phase": "plan", "n": 1}],
        ("record_attempt", A, A1, "plan", ORPHAN.model_copy(update={"status": "harness_error"})),
        ["record_attempt", "record_run"],
    )


@pytest.mark.parametrize("run, timeouts", [
    pytest.param(a_recorded_task_run(config=RunConfig(harness_timeout=600.0, harness_timeouts={"review": 900.0})),
                 (600.0, {"review": 900.0}), id="recorded-timeouts"),
    pytest.param(a_recorded_task_run(), (None, {}), id="no-timeout"),
    pytest.param(
        resumed_run(
            a_recorded_task_run(config=RunConfig(harness_timeout=600.0)), commands=(), allow_no_verification=False,
            launcher="direct", isolation_warning=None, harness_override=(120.0, {"plan": 300.0}),
        ),
        (120.0, {"plan": 300.0}),
        id="overridden",
    ),
])
def test_the_driver_is_built_from_the_started_record(run, timeouts):
    rig = a_resume_rig()

    resume(rig, run)

    built = rig.driven_from[0]
    assert (built.status, (built.config.harness_timeout, built.config.harness_timeouts), built == rig.runs()[0]) == (
        "started", timeouts, True,
    )


def test_a_drive_that_raises_releases_the_hold_and_leaves_the_started_rows():
    rig = a_resume_rig(drive=SubtaskWalkError("the walk refused"))

    with pytest.raises(SubtaskWalkError):
        resume(rig, a_recorded_task_run())

    assert (rig.names(ORDER), rig.statuses()) == (
        ["hold", "record_run", "record_story", "record_subtask", "drivers", "controlled", "drive", "release"],
        {"run": "started", A: "started", A1: "started"},
    )


def test_no_outcome_comment_is_queued_after_the_walk():
    rig = a_resume_rig(drive=ESCALATED)

    resume(rig, a_recorded_task_run())

    assert ([call[0] for call in rig.outbox.calls], rig.posts()) == (["pending_comments"], [])
```

- [ ] **Step 3: Run it to see it fail**

Run: `uv run pytest tests/modules/runs/application/services/test_task_resume_service.py -q`
Expected: collection error, `ModuleNotFoundError: No module named 'unlit.modules.runs.application.services.task_resume_service'`
(raised from `story_rig.py`'s import).

- [ ] **Step 4: Implement**

`unlit/modules/runs/application/services/task_resume_service.py`:

```python
from collections.abc import Sequence
from contextlib import ExitStack
from pathlib import Path
from typing import Any

from unlit.kernel.stop import StopSignal
from unlit.kernel.time import Clock
from unlit.modules.runs.application.logic.card_run_status import card_run_status
from unlit.modules.runs.application.logic.checkpoint_resume_phase import checkpoint_resume_phase
from unlit.modules.runs.application.logic.claim_keys import card_claim
from unlit.modules.runs.application.logic.kept_suite import kept_suite
from unlit.modules.runs.application.logic.resume_selection import orphan_attempts, select_resumable
from unlit.modules.runs.application.logic.suite_warnings import kept_suite_warnings
from unlit.modules.runs.application.logic.task_resume_payload import task_resume_payload
from unlit.modules.runs.application.ports.run_records import RunRecords
from unlit.modules.runs.application.ports.runs_board import RunsBoard
from unlit.modules.runs.application.services.card_run_service import DriverFactory
from unlit.modules.runs.application.services.comment_outbox_service import CommentOutboxService
from unlit.modules.runs.domain.errors import ClaimedError, ClaimHeldError, LeaseHeldError, RunIsLiveError
from unlit.modules.runs.domain.models import Run


class TaskResumeService:
    """The resume of a `task` run: its one in-flight subtask continued from the card's newest checkpoint, under the
    run's own lease, with the walk's `task` digest `task_digest`. Construction does nothing."""

    def __init__(
        self,
        records: RunRecords,
        board: RunsBoard,
        drivers: DriverFactory,
        comments: CommentOutboxService,
        clock: Clock,
        task_digest: str,
    ) -> None:
        self._records = records
        self._board = board
        self._drivers = drivers
        self._comments = comments
        self._clock = clock
        self._task_digest = task_digest

    def resume(self, run: Run, *, root: Path, commands: Sequence[str] = ()) -> dict[str, Any]:
        """Continue the one subtask of `run` in flight, in the repository at `root`, and answer its
        `task_resume_payload`.

        `run` is the record the resume runs with: its config drives the walk (its suite and opt-out) and is written
        back. `commands` is the `--verify` as passed, read only to warn when it differs from the suite the checkpoint
        keeps.

        Refused before anything is held or written, in this order: no subtask in flight, or several
        (`NotResumableError`); the board's refusal to show the card or its story (`BoardError`); another live run
        claiming the card (`ClaimedError`). Then the run's lease is held with the card's claim: a live holder met on
        entry is `RunIsLiveError`, a claim taken since is `ClaimedError`, each chained from the records' refusal, and
        any other refusal on entry propagates. Under the hold, the card's newest checkpoint is judged
        (`checkpoint_resume_phase`): its refusal propagates with nothing written. Otherwise the run's leftover comments
        are posted (a board refusal is a warning), each attempt left `started` is recorded `harness_error`, the run,
        story and subtask rows are recorded `started`, the driver is built from the `started` run row, and the card is
        driven once from the checkpoint under live control. The run row then ends `canceled` on a cancel, else with
        the walk's status; the story and subtask rows end with the walk's status. An exception of the drive propagates
        with the `started` rows left and no outcome row. No comment is queued after the walk; the clock is read only to
        word a refusal; the hold is released on every exit.

        The payload's `warnings` are the posting's, then the kept-suite warning, then the drive's; `took_over` is the
        dead holder the hold displaced, when there was one.
        """
        story, subtask = select_resumable(run)
        card = self._board.show(subtask.card_id, repo_dir=root)
        parent = self._board.show(story.card_id, repo_dir=root)
        discarded = orphan_attempts(subtask)
        resumed = subtask.model_copy(update={"status": "started"})
        claims = [card_claim(subtask.card_id)]
        claimed = self._records.live_claim(claims, excluding=run.id)
        if claimed is not None:
            raise ClaimedError(claimed, self._clock.now())
        with ExitStack() as stack:
            try:
                token = stack.enter_context(self._records.hold(run.id, claims))
            except LeaseHeldError as error:
                raise RunIsLiveError(error.holder, self._clock.now()) from error
            except ClaimHeldError as error:
                raise ClaimedError(error.holder, self._clock.now()) from error
            displaced = self._records.took_over(token)
            checkpoint = self._records.latest_checkpoint(subtask.card_id)
            checkpoint_resume_phase(checkpoint, card_id=subtask.card_id, run_id=run.id, task_digest=self._task_digest)
            kept = kept_suite_warnings(commands, kept_suite(checkpoint.agent))
            flushed = self._comments.flush(root, run_id=run.id)
            for phase, attempt in discarded:
                self._records.record_attempt(
                    story.card_id, subtask.card_id, phase.name, attempt.model_copy(update={"status": "harness_error"}),
                )
            started = run.model_copy(update={"status": "started"})
            self._records.record_run(started)
            self._records.record_story(story.model_copy(update={"status": "started"}))
            self._records.record_subtask(story.card_id, resumed)
            driver = self._drivers(started)
            stop = StopSignal()
            drive = self._records.controlled(
                lambda: driver.drive(
                    card=card,
                    parent=parent,
                    subtask=resumed,
                    repo_dir=root,
                    commands=tuple(run.config.verify),
                    allow_no_verification=run.config.allow_no_verification,
                    stop=stop,
                    resume_from=checkpoint,
                ),
                token=token,
                stop=stop,
            )
            status = card_run_status(drive.status, stop)
            self._records.record_run(run.model_copy(update={"status": status}))
            self._records.record_story(story.model_copy(update={"status": drive.status}))
            self._records.record_subtask(story.card_id, resumed.model_copy(update={"status": drive.status}))
        return task_resume_payload(
            run_id=run.id,
            story_id=story.card_id,
            subtask=subtask,
            status=status,
            drive=drive,
            warnings=[*flushed, *kept, *drive.warnings],
            discarded=discarded,
            took_over=displaced,
        )
```

- [ ] **Step 5: Run it to see it pass**

Run: `uv run ruff check --fix tests/modules/runs/application/services/story_rig.py && uv run pytest tests/modules/runs/application/services/test_task_resume_service.py -q`
Expected: 33 passed.

Then the whole `runs` suite (the rig changed): `uv run pytest tests/modules/runs -q`
Expected: all pass.

- [ ] **Step 6: Gates**

Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green.

- [ ] **Step 7: Commit**

```bash
git add unlit/modules/runs/application/services/task_resume_service.py tests/modules/runs/application/services/story_rig.py tests/modules/runs/application/services/test_task_resume_service.py
git commit -m "feat(runs): TaskResumeService continues a task run's one subtask from its checkpoint"
```

---

### Task 10: `ResumeService` and the rig's `resumes`

**Files:**
- Create: `unlit/modules/runs/application/services/resume_service.py`
- Modify: `tests/modules/runs/application/services/story_rig.py`
- Test: `tests/modules/runs/application/services/test_resume_service.py`

**Interfaces:**
- Consumes: `refuse_canceled`, `refuse_unresumable_workflow` (Task 6), `resumed_run` (Task 5),
  `replaced_suite_warning`, `with_trailing_warnings` (Task 4), `IsolationProbe` (Task 8), `TaskResumeService` (Task 9),
  `MilestoneRunService.run(None, *, root, commands, allow_no_verification, launcher, isolation_warning, resume_run_id,
  harness_override)`, `HarnessOverride`, `RunRecords.locate`, `load_run`, `live_lease`.
- Produces:
  - `ResumeService(records: RunRecords, clock: Clock, isolation: IsolationProbe, tasks: TaskResumeService, milestones:
    MilestoneRunService)` with `resume(run_id: str, repo_dir: Path, *, commands: Sequence[str] = (),
    allow_no_verification: bool = False, isolation: Literal["none"] | None = None, harness_override: HarnessOverride |
    None = None) -> dict[str, Any]`.
  - In `story_rig.py`: `Rig.isolation: FakeIsolationProbe`, `Rig.resumes(isolation: FakeIsolationProbe | None = None)
    -> ResumeService`, `a_task_resume_rig(**settings) -> Rig`, `a_milestone_resume_rig(**settings) -> Rig`.

- [ ] **Step 1: Add `resumes` and the two rig builders**

In `tests/modules/runs/application/services/story_rig.py`:

1. Imports:

```python
from tests.fakes.fake_isolation_probe import FakeIsolationProbe
from unlit.modules.runs.application.services.resume_service import ResumeService
```

2. A field on `Rig`, after `driven_from`:

```python
    isolation: FakeIsolationProbe = field(default_factory=FakeIsolationProbe)
```

3. A method on `Rig`, right after `task_resumes`:

```python
    def resumes(self, isolation: FakeIsolationProbe | None = None) -> ResumeService:
        return ResumeService(
            self.records, self.clock, self.isolation if isolation is None else isolation, self.task_resumes(),
            self.milestone_runs(),
        )
```

4. Two builders after `a_task_checkpoint`:

```python
def a_task_resume_rig(**settings: Any) -> Rig:
    rig = a_rig()
    run = a_recorded_task_run(config=RunConfig(**settings))
    rig.records.runs[run.id] = run
    rig.records.checkpoints = (a_task_checkpoint(),)
    rig.records.located = ROOT
    return rig


def a_milestone_resume_rig(**settings: Any) -> Rig:
    rig = a_milestone_rig()
    run = a_recorded_milestone_run()
    rig.records.runs[run.id] = run.model_copy(update={"config": run.config.model_copy(update=settings)})
    rig.records.located = ROOT
    return rig
```

- [ ] **Step 2: Write the failing service test**

`tests/modules/runs/application/services/test_resume_service.py`:

```python
from datetime import timedelta
from pathlib import Path
from typing import Any

import pytest

from tests.fakes.fake_isolation_probe import FakeIsolationProbe
from tests.fakes.fake_run_records import FakeRunRecords
from tests.modules.runs.application.services.story_rig import (
    A1,
    A2,
    B1,
    MILESTONE_RUN_ID,
    NOW,
    TASK_RUN_ID,
    Rig,
    a_bare_rig,
    a_milestone_resume_rig,
    a_task_resume_rig,
)
from tests.modules.runs.builders import a_milestone_run
from unlit.modules.runs.domain.claims import LeaseHolder
from unlit.modules.runs.domain.errors import (
    BoardLockError,
    IsolationUnavailableError,
    NotResumableError,
    RecordsRefusedError,
    RunIsLiveError,
    UnknownRunError,
)
from unlit.modules.runs.domain.models import Run, RunConfig

FOLDER = Path("rel/repo")
LIVE = LeaseHolder(run_id="r1", pid=41, host="h", heartbeat_at=NOW - timedelta(seconds=5))
DEAD = LeaseHolder(run_id=TASK_RUN_ID, pid=7, host="old", heartbeat_at=NOW - timedelta(minutes=10))
REPO_DIR = "--repo-dir 'rel/repo' is not a directory (resolved to /work/rel/repo)"
UNKNOWN_TEXT = "run 'r1' is not in the projection for /repo (`unlit runs` lists the ones that are)"
CANCELED_TEXT = "run r1 was canceled; start new work with `unlit run --milestone`"
LIVE_TEXT = "run r1 is still running in pid 41 on h (heartbeat 5s ago); wait for it to exit, or `unlit status r1`"
WORKFLOW_TEXT = "run 'r1' records workflow 'integrate', and `resume` continues only 'task' and 'milestone' runs"
FALLBACK = "isolation unavailable: bwrap not found; running direct"
DETAIL = "bwrap --ro-bind / / true: exit 1"
UNAVAILABLE_TEXT = f"isolation bwrap is unavailable: {DETAIL} — pass --isolation none to run without it"
REPLACED_OLD = "verification: replaced in run record: ['old']"
LOCK_BUSY = BoardLockError("the board lock is busy", kind="LockTimeoutError")


def a_stored_run(status: str, workflow: str = "task") -> Run:
    return a_milestone_run("r1", status=status, workflow=workflow).model_copy(
        update={"config": RunConfig(launcher="bwrap", verify=["old"])},
    )


def resumed(rig: Rig, probe: FakeIsolationProbe | None = None, **given: Any) -> dict[str, Any]:
    (run_id,) = rig.records.runs
    return rig.resumes(probe).resume(run_id, FOLDER, **given)


@pytest.mark.parametrize("given, commands, error, message", [
    pytest.param({"located": RecordsRefusedError("RepoDirError", REPO_DIR)}, (), RecordsRefusedError,
                 f"RepoDirError: {REPO_DIR}", id="repo-dir"),
    pytest.param({}, (), UnknownRunError, UNKNOWN_TEXT, id="unknown-run"),
    pytest.param({"runs": {"r1": a_stored_run("canceled")}}, (), NotResumableError, CANCELED_TEXT, id="canceled"),
    pytest.param({"runs": {"r1": a_stored_run("cancelled")}}, (), NotResumableError, CANCELED_TEXT, id="cancelled"),
    pytest.param({"runs": {"r1": a_stored_run("canceled", "milestone")}}, (), NotResumableError, CANCELED_TEXT,
                 id="reset-run"),
    pytest.param({"runs": {"r1": a_stored_run("canceled")}, "leases": [LIVE]}, (), NotResumableError, CANCELED_TEXT,
                 id="canceled-and-live"),
    pytest.param({"runs": {"r1": a_stored_run("stopped")}, "leases": [LIVE]}, (), RunIsLiveError, LIVE_TEXT,
                 id="live"),
    pytest.param({"runs": {"r1": a_stored_run("stopped", "integrate")}}, (), NotResumableError, WORKFLOW_TEXT,
                 id="other-workflow"),
    pytest.param({"runs": {"r1": a_stored_run("canceled")}}, ("new",), NotResumableError, CANCELED_TEXT,
                 id="canceled-with-differing-verify"),
])
def test_a_refused_resume_reads_no_more_and_writes_nothing(given, commands, error, message):
    rig = a_bare_rig()
    rig.records = FakeRunRecords(rig.journal, **given)
    probe = FakeIsolationProbe()

    with pytest.raises(error) as caught:
        rig.resumes(probe).resume("r1", FOLDER, commands=commands)

    assert (str(caught.value), rig.journal, probe.asked) == (message, [], [])


def test_a_dead_lease_does_not_block_a_resume():
    rig = a_task_resume_rig()
    rig.records.displaced = DEAD

    payload = resumed(rig)

    assert (payload["status"], payload["took_over"]) == (
        "done", {"pid": 7, "host": "old", "heartbeat_at": DEAD.heartbeat_at.isoformat()},
    )


@pytest.mark.parametrize("build, started, driven, answered", [
    pytest.param(a_task_resume_rig, (TASK_RUN_ID, "task", "started"), [A1], {"card_id": A1, "status": "done"},
                 id="task"),
    pytest.param(a_milestone_resume_rig, (MILESTONE_RUN_ID, "milestone", "started"), [A1, A2, B1],
                 {"done": True, "resumed": True}, id="milestone"),
])
def test_a_task_run_goes_to_the_task_resume_and_a_milestone_run_to_the_milestone_run(build, started, driven, answered):
    rig = build()

    payload = resumed(rig)

    first = rig.runs()[0]
    assert (
        (first.id, first.workflow, first.status), [entry[1] for entry in rig.driven()],
        {key: payload.get(key) for key in answered},
    ) == (started, driven, answered)


@pytest.mark.parametrize("build, settings, given, recorded, warnings", [
    pytest.param(a_task_resume_rig, {"verify": ["old"]}, {}, (["old"], False), [], id="task-no-verify"),
    pytest.param(a_milestone_resume_rig, {"verify": ["old"]}, {}, (["old"], False), [], id="milestone-no-verify"),
    pytest.param(a_task_resume_rig, {"verify": ["old"]}, {"commands": ("old",)}, (["old"], False), [],
                 id="task-same-verify"),
    pytest.param(a_milestone_resume_rig, {"verify": ["old"]}, {"commands": ("old",)}, (["old"], False), [],
                 id="milestone-same-verify"),
    pytest.param(a_task_resume_rig, {"verify": ["old"]}, {"commands": ("new",)}, (["new"], False), [REPLACED_OLD],
                 id="task-differs"),
    pytest.param(a_milestone_resume_rig, {"verify": ["old"]}, {"commands": ("new",)}, (["new"], False),
                 [REPLACED_OLD], id="milestone-differs"),
    pytest.param(a_task_resume_rig, {}, {"commands": ("new",)}, (["new"], False),
                 ["verification: replaced in run record: []"], id="task-recorded-none"),
    pytest.param(a_milestone_resume_rig, {}, {"commands": ("new",)}, (["new"], False),
                 ["verification: replaced in run record: []"], id="milestone-recorded-none"),
    pytest.param(a_task_resume_rig, {"verify": ["x"]}, {"commands": ("",)}, ([""], False),
                 ["verification: replaced in run record: ['x']"], id="task-empty-string"),
    pytest.param(a_milestone_resume_rig, {"verify": ["x"]}, {"commands": ("",)}, ([""], False),
                 ["verification: replaced in run record: ['x']"], id="milestone-empty-string"),
    pytest.param(a_task_resume_rig, {}, {"allow_no_verification": True}, ([], True), [], id="task-opt-out-widens"),
    pytest.param(a_milestone_resume_rig, {}, {"allow_no_verification": True}, ([], True), [],
                 id="milestone-opt-out-widens"),
    pytest.param(a_task_resume_rig, {"allow_no_verification": True}, {}, ([], True), [], id="task-opt-out-kept"),
    pytest.param(a_milestone_resume_rig, {"allow_no_verification": True}, {}, ([], True), [],
                 id="milestone-opt-out-kept"),
])
def test_the_recorded_suite_and_opt_out_are_used_and_a_passed_one_replaces_them(build, settings, given, recorded, warnings):
    rig = build(**settings)

    payload = resumed(rig, **given)

    first = rig.runs()[0]
    assert ((first.config.verify, first.config.allow_no_verification), payload["warnings"]) == (recorded, warnings)


def test_the_trailing_warnings_follow_a_milestone_report_s_own():
    rig = a_milestone_resume_rig(verify=["old"])
    rig.board.lock_error = LOCK_BUSY

    payload = resumed(rig, commands=("new",))

    assert ([warning.startswith("board comment ") for warning in payload["warnings"]], payload["warnings"][-1]) == (
        [True, True, True, True, False], REPLACED_OLD,
    )


@pytest.mark.parametrize("build, settings, isolation, commands, asked, launcher, warnings", [
    pytest.param(a_task_resume_rig, {"launcher": "bwrap"}, None, (), ["bwrap"], ("bwrap", None), [],
                 id="task-bwrap-re-probed"),
    pytest.param(a_milestone_resume_rig, {"launcher": "unshare"}, None, (), ["unshare"], ("unshare", None), [],
                 id="milestone-unshare-re-probed"),
    pytest.param(a_task_resume_rig, {"launcher": "bwrap"}, "none", (), [], ("direct", None), [],
                 id="task-none-skips-the-probe"),
    pytest.param(a_milestone_resume_rig, {"launcher": "bwrap"}, "none", (), [], ("direct", None), [],
                 id="milestone-none-skips-the-probe"),
    pytest.param(a_task_resume_rig, {"isolation_warning": FALLBACK}, "none", (), [], ("direct", None), [],
                 id="task-none-clears-a-fallback-warning"),
    pytest.param(a_milestone_resume_rig, {"isolation_warning": FALLBACK}, None, ("new",), [], ("direct", FALLBACK),
                 [FALLBACK, "verification: replaced in run record: []"],
                 id="milestone-direct-keeps-its-fallback-warning"),
])
def test_the_isolation_is_decided_before_anything_is_written(build, settings, isolation, commands, asked, launcher, warnings):
    rig = build(**settings)
    probe = FakeIsolationProbe()

    payload = resumed(rig, probe, commands=commands, isolation=isolation)

    first = rig.runs()[0]
    assert (probe.asked, (first.config.launcher, first.config.isolation_warning), payload["warnings"]) == (
        asked, launcher, warnings,
    )


@pytest.mark.parametrize("build", [
    pytest.param(a_task_resume_rig, id="task"),
    pytest.param(a_milestone_resume_rig, id="milestone"),
])
def test_an_isolation_this_host_cannot_start_is_refused_before_anything_is_written(build):
    rig = build(launcher="bwrap")
    probe = FakeIsolationProbe({"bwrap": IsolationUnavailableError("bwrap", DETAIL)})

    with pytest.raises(IsolationUnavailableError) as caught:
        resumed(rig, probe)

    assert (str(caught.value), probe.asked, rig.journal) == (UNAVAILABLE_TEXT, ["bwrap"], [])


@pytest.mark.parametrize("build", [
    pytest.param(a_task_resume_rig, id="task"),
    pytest.param(a_milestone_resume_rig, id="milestone"),
])
def test_a_harness_override_replaces_both_recorded_timeouts(build):
    rig = build(harness_timeout=600.0, harness_timeouts={"review": 900.0})

    resumed(rig, harness_override=(120.0, {"plan": 300.0}))

    first = rig.runs()[0]
    assert (first.config.harness_timeout, first.config.harness_timeouts) == (120.0, {"plan": 300.0})
```

- [ ] **Step 3: Run it to see it fail**

Run: `uv run pytest tests/modules/runs/application/services/test_resume_service.py -q`
Expected: collection error, `ModuleNotFoundError: No module named 'unlit.modules.runs.application.services.resume_service'`.

- [ ] **Step 4: Implement**

`unlit/modules/runs/application/services/resume_service.py`:

```python
from collections.abc import Sequence
from pathlib import Path
from typing import Any, Literal

from unlit.kernel.time import Clock
from unlit.modules.runs.application.logic.harness_override import HarnessOverride
from unlit.modules.runs.application.logic.resume_refusals import refuse_canceled, refuse_unresumable_workflow
from unlit.modules.runs.application.logic.resumed_run import resumed_run
from unlit.modules.runs.application.logic.suite_warnings import replaced_suite_warning, with_trailing_warnings
from unlit.modules.runs.application.ports.isolation_probe import IsolationProbe
from unlit.modules.runs.application.ports.run_records import RunRecords
from unlit.modules.runs.application.services.milestone_run_service import MilestoneRunService
from unlit.modules.runs.application.services.task_resume_service import TaskResumeService
from unlit.modules.runs.domain.errors import RunIsLiveError, UnknownRunError
from unlit.modules.runs.domain.models import Launcher, Run
from unlit.modules.runs.domain.resume import CARD_WORKFLOW

ISOLATED: tuple[Launcher, ...] = ("bwrap", "unshare")
"""The recorded launchers a resume probes again before it uses them."""


class ResumeService:
    """Picks a stopped, escalated or killed run back up from its checkpoints under the same run id, with the run's
    recorded settings and only the passed flags over them: a `task` run through `TaskResumeService`, a `milestone` run
    through `MilestoneRunService`. Construction does nothing."""

    def __init__(
        self,
        records: RunRecords,
        clock: Clock,
        isolation: IsolationProbe,
        tasks: TaskResumeService,
        milestones: MilestoneRunService,
    ) -> None:
        self._records = records
        self._clock = clock
        self._isolation = isolation
        self._tasks = tasks
        self._milestones = milestones

    def resume(
        self,
        run_id: str,
        repo_dir: Path,
        *,
        commands: Sequence[str] = (),
        allow_no_verification: bool = False,
        isolation: Literal["none"] | None = None,
        harness_override: HarnessOverride | None = None,
    ) -> dict[str, Any]:
        """Resume the run `run_id` of the repository `repo_dir` (as typed) and answer its report.

        Refused before anything is held or written, in this order: the records' refusal to locate `repo_dir`
        (`RecordsRefusedError`, nothing else read); a run the records do not hold (`UnknownRunError`, naming the located
        repository); a canceled run, either spelling (`NotResumableError`); a run whose lease is live
        (`RunIsLiveError`); a workflow other than `task` and `milestone` (`NotResumableError`). Then the launcher is
        decided: `isolation="none"` is `direct` with no warning and probes nothing; a recorded `bwrap` or `unshare` is
        probed again, and one this host cannot start is `IsolationUnavailableError`, nothing written; any other
        recorded launcher is kept with its recorded warning.

        The run then goes on with its record (`resumed_run`): a non-empty `commands` replaces the recorded suite,
        `allow_no_verification` can only add the opt-out, the launcher and warning are the decided ones, and
        `harness_override` replaces both recorded timeouts. A `task` run is resumed by `TaskResumeService` (`commands`
        as passed); a `milestone` run is run by `MilestoneRunService` as a resume of `run_id`, in one event loop of its
        own. What either raises propagates unchanged. The report's `warnings` end with the decided isolation warning,
        when there is one, then `verification: replaced in run record: [...]` when a passed suite differs from the
        recorded one; the key is created when missing. No profile and no other setting is read.
        """
        root = self._records.locate(repo_dir)
        run = self._records.load_run(run_id)
        if run is None:
            raise UnknownRunError(run_id, root)
        refuse_canceled(run)
        holder = self._records.live_lease(run_id)
        if holder is not None:
            raise RunIsLiveError(holder, self._clock.now())
        refuse_unresumable_workflow(run)
        mode, warning = self._launcher(run, isolation)
        resumed = resumed_run(
            run,
            commands=commands,
            allow_no_verification=allow_no_verification,
            launcher=mode,
            isolation_warning=warning,
            harness_override=harness_override,
        )
        replaced = replaced_suite_warning(commands, run.config.verify)
        if run.workflow == CARD_WORKFLOW:
            payload = self._tasks.resume(resumed, root=root, commands=commands)
        else:
            payload = self._milestones.run(
                None,
                root=root,
                commands=list(resumed.config.verify),
                allow_no_verification=resumed.config.allow_no_verification,
                launcher=mode,
                isolation_warning=warning,
                resume_run_id=run.id,
                harness_override=harness_override,
            )
        return with_trailing_warnings(payload, warning, replaced)

    def _launcher(self, run: Run, isolation: Literal["none"] | None) -> tuple[Launcher, str | None]:
        if isolation == "none":
            return "direct", None
        if run.config.launcher in ISOLATED:
            return self._isolation.resolve(run.config.launcher)
        return run.config.launcher, run.config.isolation_warning
```

- [ ] **Step 5: Run it to see it pass**

Run: `uv run ruff check --fix tests/modules/runs/application/services/story_rig.py && uv run pytest tests/modules/runs/application/services/test_resume_service.py -q`
Expected: 37 passed.

- [ ] **Step 6: Gates**

Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green.

- [ ] **Step 7: Commit**

```bash
git add unlit/modules/runs/application/services/resume_service.py tests/modules/runs/application/services/story_rig.py tests/modules/runs/application/services/test_resume_service.py
git commit -m "feat(runs): ResumeService dispatches a resume with the recorded settings"
```

---

### Task 11: The contract and `RunsController.resume`

**Files:**
- Modify: `unlit/modules/runs/contract/commands.py`, `unlit/modules/runs/contract/results.py`,
  `unlit/modules/runs/contract/__init__.py`, `unlit/modules/runs/application/controller.py`
- Modify: `tests/modules/runs/application/helpers.py`
- Test: `tests/modules/runs/contract/test_commands.py`, `tests/modules/runs/contract/test_results.py`
- Test: `tests/modules/runs/application/test_resume.py` (create)

**Interfaces:**
- Consumes: `ResumeService.resume` (Task 10).
- Produces: `ResumeRun(run_id, repo_dir, verify=(), allow_no_verification=False, isolation=None,
  harness_override=None)`, `RunResumed(data)`, `ResumeRefused(kind, message)`, `ResumeResult`;
  `RunsController(..., *, control, reset, resume)`; `RunsController.resume(cmd: ResumeRun) -> ResumeResult`.

- [ ] **Step 1: Write the failing contract tests**

In `tests/modules/runs/contract/test_commands.py` add `ResumeRun` to the `from unlit.modules.runs.contract import (...)`
list and append:

```python
def test_the_resume_command_is_frozen_and_compares_by_value():
    resume = ResumeRun("r1", Path("."))

    with pytest.raises(dataclasses.FrozenInstanceError):
        resume.run_id = "r2"

    assert [
        (resume.verify, resume.allow_no_verification, resume.isolation, resume.harness_override) == ((), False, None, None),
        resume == ResumeRun("r1", Path(".")),
        resume != ResumeRun("r2", Path(".")),
        resume != ResumeRun("r1", Path("."), verify=("x",)),
        resume != ResumeRun("r1", Path("."), allow_no_verification=True),
        resume != ResumeRun("r1", Path("."), isolation="none"),
        resume != ResumeRun("r1", Path("."), harness_override=(60.0, {})),
        resume != ResetRun("r1", Path(".")),
    ] == [True] * 8
```

In `tests/modules/runs/contract/test_results.py` add `ResumeRefused`, `ResumeResult`, `RunResumed` to the import list
and append:

```python
def test_the_resume_results_are_frozen_and_compare_by_value():
    with pytest.raises(dataclasses.FrozenInstanceError):
        ResumeRefused("NotResumableError", "m").kind = "UnknownRunError"

    assert [
        RunResumed({"run_id": "r1"}) == RunResumed({"run_id": "r1"}),
        RunResumed({"run_id": "r1"}) != RunResumed({"run_id": "r2"}),
        ResumeRefused("NotResumableError", "m") == ResumeRefused("NotResumableError", "m"),
        ResumeRefused("NotResumableError", "m") != ResumeRefused("UnknownRunError", "m"),
        ResumeRefused("NotResumableError", "m") != ResumeRefused("NotResumableError", "n"),
        ResumeRefused("NotResumableError", "m") != ResetRefused("NotResumableError", "m"),
    ] == [True] * 6


def test_a_resume_is_resumed_or_refused():
    assert set(get_args(ResumeResult)) == {RunResumed, ResumeRefused}
```

- [ ] **Step 2: Write the failing use-case test**

`tests/modules/runs/application/test_resume.py`:

```python
"""Use case: pick a stopped, escalated or killed run back up from its checkpoints."""

from collections.abc import Callable
from datetime import timedelta
from functools import partial
from pathlib import Path
from typing import Any

import pytest

from tests.fakes.fake_isolation_probe import FakeIsolationProbe
from tests.modules.runs.application.helpers import controller
from tests.modules.runs.application.services.story_rig import (
    A,
    A1,
    A1_BRANCH,
    A1_WORKTREE,
    MILESTONE_CLEAN,
    MILESTONE_RUN_ID,
    NOW,
    ROOT,
    TASK_DIGEST,
    TASK_RUN_ID,
    Rig,
    a_milestone_resume_rig,
    a_recorded_task_run,
    a_task_checkpoint,
    a_task_resume_rig,
)
from unlit.modules.runs.contract import ResumeRefused, ResumeRun, RunResumed
from unlit.modules.runs.domain.claims import ClaimHolder, LeaseHolder
from unlit.modules.runs.domain.errors import IsolationUnavailableError, RecordsRefusedError
from unlit.modules.runs.domain.steps import SubtaskDrive

FOLDER = Path("rel/repo")
BEAT = NOW - timedelta(seconds=5)
BUSY = "the store stayed busy"
REPO_DIR = "--repo-dir 'rel/repo' is not a directory (resolved to /work/rel/repo)"
DETAIL = "bwrap --ro-bind / / true: exit 1"
FRESH = "start a fresh run with `unlit run --card`"
TASK_DONE = {
    "run_id": TASK_RUN_ID,
    "card_id": A1,
    "story_id": A,
    "branch": A1_BRANCH,
    "base_branch": "main",
    "worktree": str(A1_WORKTREE),
    "status": "done",
    "failed_phase": None,
    "detail": None,
    "skipped": [],
    "warnings": [],
    "resumed_from": "implement",
    "discarded_attempts": [],
}


def rigged(
    build: Callable[[], Rig] = a_task_resume_rig,
    drive: SubtaskDrive | None = None,
    probe: FakeIsolationProbe | None = None,
    failing: tuple[str, ...] = (),
    **records: Any,
) -> Rig:
    rig = build()
    for name, value in records.items():
        setattr(rig.records, name, value)
    if drive is not None:
        rig.driver.drives[A1] = drive
    if probe is not None:
        rig.isolation = probe
    rig.board.failing.update(failing)
    return rig


@pytest.mark.parametrize("given, when, then", [
    pytest.param({"drive": SubtaskDrive("done", resumed_at="implement")}, ResumeRun(TASK_RUN_ID, FOLDER),
                 RunResumed(TASK_DONE), id="task-done"),
    pytest.param({"build": a_milestone_resume_rig}, ResumeRun(MILESTONE_RUN_ID, FOLDER),
                 RunResumed({**MILESTONE_CLEAN, "resumed": True}), id="milestone"),
    pytest.param(
        {"drive": SubtaskDrive("escalated", "review", "gave up")}, ResumeRun(TASK_RUN_ID, FOLDER),
        RunResumed({**TASK_DONE, "status": "escalated", "failed_phase": "review", "detail": "gave up",
                    "resumed_from": None}),
        id="escalated",
    ),
    pytest.param({"located": RecordsRefusedError("RepoDirError", REPO_DIR)}, ResumeRun(TASK_RUN_ID, FOLDER),
                 ResumeRefused("RepoDirError", REPO_DIR), id="repo-dir"),
    pytest.param(
        {}, ResumeRun("r-missing", FOLDER),
        ResumeRefused("UnknownRunError",
                      f"run 'r-missing' is not in the projection for {ROOT} (`unlit runs` lists the ones that are)"),
        id="unknown-run",
    ),
    pytest.param(
        {"runs": {TASK_RUN_ID: a_recorded_task_run(status="canceled")}}, ResumeRun(TASK_RUN_ID, FOLDER),
        ResumeRefused("NotResumableError", f"run {TASK_RUN_ID} was canceled; start new work with `unlit run --milestone`"),
        id="canceled",
    ),
    pytest.param(
        {"leases": (LeaseHolder(run_id=TASK_RUN_ID, pid=41, host="h", heartbeat_at=BEAT),)},
        ResumeRun(TASK_RUN_ID, FOLDER),
        ResumeRefused("RunIsLiveError", f"run {TASK_RUN_ID} is still running in pid 41 on h (heartbeat 5s ago); wait"
                                        f" for it to exit, or `unlit status {TASK_RUN_ID}`"),
        id="live",
    ),
    pytest.param(
        {"claims": (ClaimHolder(key=f"card:{A1}", run_id="other-run", pid=41, host="h", heartbeat_at=BEAT),)},
        ResumeRun(TASK_RUN_ID, FOLDER),
        ResumeRefused("ClaimedError", f"card {A1} is being driven by run other-run (pid 41 on h, heartbeat 5s ago);"
                                      " wait for it, or `unlit pause other-run`"),
        id="claimed",
    ),
    pytest.param(
        {"checkpoints": (a_task_checkpoint(digest="old-digest"),)}, ResumeRun(TASK_RUN_ID, FOLDER),
        ResumeRefused("CheckpointMismatchError", f"workflow changed since checkpoint: checkpoint #3 of card {A1} in run"
                                                 f" {TASK_RUN_ID!r} was saved under digest old-digest, but workflow"
                                                 f" 'task' now has digest {TASK_DIGEST}; {FRESH}"),
        id="checkpoint-mismatch",
    ),
    pytest.param(
        {"build": partial(a_task_resume_rig, launcher="bwrap"),
         "probe": FakeIsolationProbe({"bwrap": IsolationUnavailableError("bwrap", DETAIL)})},
        ResumeRun(TASK_RUN_ID, FOLDER),
        ResumeRefused("IsolationUnavailableError",
                      f"isolation bwrap is unavailable: {DETAIL} — pass --isolation none to run without it"),
        id="isolation-unavailable",
    ),
    pytest.param({"failing": (A1,)}, ResumeRun(TASK_RUN_ID, FOLDER), ResumeRefused("BoardError", f"card {A1} is failing"),
                 id="board-error"),
    pytest.param({"hold_refusal": RecordsRefusedError("StoreBusyError", BUSY)}, ResumeRun(TASK_RUN_ID, FOLDER),
                 ResumeRefused("StoreBusyError", BUSY), id="store-busy"),
])
def test_resume(given, when, then):
    assert controller(rigged(**given)).resume(when) == then


def test_a_resume_locates_the_folder_as_given():
    rig = a_task_resume_rig()

    controller(rig).resume(ResumeRun(TASK_RUN_ID, FOLDER))

    assert rig.records.located_from == [FOLDER]
```

- [ ] **Step 3: Run them to see them fail**

Run: `uv run pytest tests/modules/runs/contract tests/modules/runs/application/test_resume.py -q`
Expected: `ImportError: cannot import name 'ResumeRun'` (and the results names).

- [ ] **Step 4: Implement the contract**

`unlit/modules/runs/contract/commands.py`: add `from typing import Literal` to the imports, and append:

```python
@dataclass(frozen=True)
class ResumeRun:
    """Continue the run `run_id` of the repository `repo_dir` (as typed) from its checkpoints, with its recorded
    settings: a non-empty `verify` replaces the recorded suite; `allow_no_verification` adds the opt-out;
    `isolation="none"` runs the rest direct; a `harness_override` (run default, per-phase map) replaces both recorded
    timeouts."""

    run_id: str
    repo_dir: Path
    verify: tuple[str, ...] = ()
    allow_no_verification: bool = False
    isolation: Literal["none"] | None = None
    harness_override: tuple[float | None, Mapping[str, float]] | None = None
```

`unlit/modules/runs/contract/results.py`: append:

```python
@dataclass(frozen=True)
class RunResumed:
    """The run was picked back up and driven to an end: `data` is its report. A `task` run's has `run_id`, `card_id`,
    `story_id`, `branch`, `base_branch`, `worktree`, `status`, `failed_phase`, `detail`, `skipped`, `warnings`,
    `resumed_from`, `discarded_attempts`, and `took_over` when a dead holder's lease was taken over; a `milestone` run's
    is its run's report with `resumed: true`. Either's `warnings` ends with the isolation warning, then the
    replaced-suite warning, when there are."""

    data: dict[str, object]


@dataclass(frozen=True)
class ResumeRefused:
    """The resume was refused or stopped short: `kind` is the envelope's error type, `message` its text."""

    kind: str
    message: str


ResumeResult = RunResumed | ResumeRefused
"""What picking a run back up from its checkpoints answers."""
```

`unlit/modules/runs/contract/__init__.py`: import `ResumeRun` from `.commands` (add it to the existing one-line import,
which then needs wrapping as ruff's isort wants: run `uv run ruff check --fix`), and `ResumeRefused`, `ResumeResult`,
`RunResumed` from `.results`; add `"ResumeRefused"`, `"ResumeResult"`, `"ResumeRun"`, `"RunResumed"` to `__all__` (after
`"ResetRun"` and after `"RunReset"` respectively).

- [ ] **Step 5: Implement the controller**

In `unlit/modules/runs/application/controller.py`:

1. Add `from unlit.modules.runs.application.services.resume_service import ResumeService`.
2. Add `ResumeRefused`, `ResumeResult`, `ResumeRun`, `RunResumed` to the `from unlit.modules.runs.contract import (...)`
   list, and `NotResumableError` to the `from unlit.modules.runs.domain.errors import (...)` list
   (`CheckpointMismatchError`, `ClaimedError`, `BoardError`, `RepositoryBusyError`, `RunIsLiveError`,
   `SubtaskWalkError`, `UnknownRunError`, `WorkflowStepError`, `RecordsRefusedError` are already imported).
3. In `__init__`, add the keyword `resume: ResumeService` after `reset: ResetService`, and `self._resume = resume` after
   `self._reset = reset`.
4. Add after the `reset` method:

```python
    def resume(self, cmd: ResumeRun) -> ResumeResult:
        """Pick the run `cmd.run_id` of the repository `cmd.repo_dir` (as typed) back up from its checkpoints and drive
        it to an end, with the run's recorded settings and only `cmd`'s flags over them: `RunResumed` with its report,
        or `ResumeRefused` with the refusal's kind and message.

        The kinds are the store's own (`RepoDirError`, `StoreBusyError`, ...) with its message alone, and otherwise the
        refusing error's class name with its text: `UnknownRunError`, `NotResumableError`, `RunIsLiveError`,
        `ClaimedError`, `CheckpointMismatchError`, `BoardError`, `RepositoryBusyError`, `WorkflowStepError`,
        `SubtaskWalkError`, and every `ValueError` (`IsolationUnavailableError` among them). Reads no profile. A
        milestone run is driven in one event loop of its own, so resuming one inside a running loop raises
        `RuntimeError`; any other exception propagates.
        """
        try:
            return RunResumed(self._resume.resume(
                cmd.run_id,
                cmd.repo_dir,
                commands=cmd.verify,
                allow_no_verification=cmd.allow_no_verification,
                isolation=cmd.isolation,
                harness_override=cmd.harness_override,
            ))
        except RecordsRefusedError as error:
            return ResumeRefused(error.kind, error.message)
        except (
            UnknownRunError,
            NotResumableError,
            RunIsLiveError,
            ClaimedError,
            CheckpointMismatchError,
            BoardError,
            RepositoryBusyError,
            WorkflowStepError,
            SubtaskWalkError,
            ValueError,
        ) as error:
            return ResumeRefused(type(error).__name__, str(error))
```

5. In `tests/modules/runs/application/helpers.py`, pass `resume=rig.resumes()` after `reset=ResetService(...)`, and
   widen the docstring to "A `RunsController` over `rig`'s fakes, its control requests, resets and resumes asked of
   `rig.records`, a resume's isolation of `rig.isolation`."

- [ ] **Step 6: Run them to see them pass**

Run: `uv run ruff check --fix unlit/modules/runs/contract/__init__.py unlit/modules/runs/application/controller.py && uv run pytest tests/modules/runs/contract tests/modules/runs/application -q`
Expected: all pass (`test_resume` 12 rows, the locate test, the three contract tests, and every existing test).

- [ ] **Step 7: Gates**

Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green. (`scenario-coverage` now sees `test_resume.py` with its `given, when, then` table.)

- [ ] **Step 8: Commit**

```bash
git add unlit/modules/runs/contract unlit/modules/runs/application/controller.py tests/modules/runs/application/helpers.py tests/modules/runs/application/test_resume.py tests/modules/runs/contract/test_commands.py tests/modules/runs/contract/test_results.py
git commit -m "feat(runs): RunsController.resume and the Resume contract"
```

---

### Task 12: `engine_report` and `EXIT_ESCALATED`

**Files:**
- Modify: `unlit/cli/terminal.py`
- Test: `tests/cli/test_terminal.py`

**Interfaces:**
- Produces: `EXIT_ESCALATED = 1`; `engine_report(data: Mapping[str, object], *, pretty: bool) -> None`.

- [ ] **Step 1: Write the failing test**

In `tests/cli/test_terminal.py`, add `EXIT_ESCALATED` and `engine_report` to the `from unlit.cli.terminal import (...)`
list, and append:

```python
def _exit_of(data: dict[str, object], pretty: bool) -> int:
    try:
        engine_report(data, pretty=pretty)
    except typer.Exit as stopped:
        return stopped.exit_code
    return 0


@pytest.mark.parametrize("data, pretty, printed, code", [
    pytest.param({"status": "done"}, False, '{"data":{"status":"done"},"ok":true}\n', 0, id="done"),
    pytest.param({"status": "stopped"}, False, '{"data":{"status":"stopped"},"ok":true}\n', 0, id="stopped"),
    pytest.param({"status": "escalated"}, False, '{"data":{"status":"escalated"},"ok":true}\n', 1, id="escalated"),
    pytest.param({"escalated": True}, False, '{"data":{"escalated":true},"ok":true}\n', 1, id="escalated-flag"),
    pytest.param({"escalated": False}, False, '{"data":{"escalated":false},"ok":true}\n', 0, id="escalated-false"),
    pytest.param({"escalated": "yes"}, False, '{"data":{"escalated":"yes"},"ok":true}\n', 0,
                 id="escalated-truthy-string"),
    pytest.param({"status": "escalated"}, True, '{\n  "data": {\n    "status": "escalated"\n  },\n  "ok": true\n}\n', 1,
                 id="pretty"),
])
def test_engine_report_prints_and_exits_by_the_report(capsys, data, pretty, printed, code):
    assert (_exit_of(data, pretty), capsys.readouterr().out, EXIT_ESCALATED) == (code, printed, 1)
```

- [ ] **Step 2: Run it to see it fail**

Run: `uv run pytest tests/cli/test_terminal.py -q`
Expected: `ImportError: cannot import name 'EXIT_ESCALATED'`.

- [ ] **Step 3: Implement**

In `unlit/cli/terminal.py`, after `EXIT_ERROR`'s docstring:

```python
EXIT_ESCALATED = 1
"""The exit code of an engine command whose run escalated; its envelope is still `{"ok": true, ...}`."""
```

and after `engine_show`:

```python
def engine_report(data: Mapping[str, object], *, pretty: bool) -> None:
    """Show an engine command's run report as `engine_show` does; then exit with `EXIT_ESCALATED` when the report's
    `status` is `escalated` or its `escalated` is `True` (that very value), and return otherwise."""
    engine_show(data, pretty=pretty)
    if data.get("status") == "escalated" or data.get("escalated") is True:
        raise typer.Exit(EXIT_ESCALATED)
```

- [ ] **Step 4: Run it to see it pass**

Run: `uv run pytest tests/cli/test_terminal.py -q && uv run ruff check && uv run xarch check --strict`
Expected: all pass.

- [ ] **Step 5: Commit**

```bash
git add unlit/cli/terminal.py tests/cli/test_terminal.py
git commit -m "feat(cli): engine_report exits 1 with an ok envelope when the run escalated"
```

---

### Task 13: The `resume` command

**Files:**
- Create: `unlit/cli/commands/resume.py`
- Modify: `tests/cli/conftest.py`
- Test: `tests/cli/commands/test_resume.py`

**Interfaces:**
- Consumes: `ResumeRun`, `RunResumed`, `ResumeRefused` (Task 11), `engine_report` (Task 12), `engine_fail`,
  `runs_controller` (`unlit/cli/dependencies.py`).
- Produces: `resume(...)` Typer command; `register(cli: typer.Typer) -> None`.

- [ ] **Step 1: Register the command in the rendering tests' client**

In `tests/cli/conftest.py`, add `from unlit.cli.commands import resume as resume_commands` (sorted after `reset`) and,
inside `build`, `resume_commands.register(cli)` right after `reset_commands.register(cli)`.

- [ ] **Step 2: Write the failing test**

`tests/cli/commands/test_resume.py`:

```python
import re
from pathlib import Path
from unittest.mock import Mock

import pytest

from unlit.modules.runs.contract import ResumeRefused, ResumeRun, RunResumed


def _done(cmd: ResumeRun) -> RunResumed:
    return RunResumed({"run_id": cmd.run_id, "status": "done"})


def _stopped(cmd: ResumeRun) -> RunResumed:
    return RunResumed({"run_id": cmd.run_id, "status": "stopped"})


def _escalated(cmd: ResumeRun) -> RunResumed:
    return RunResumed({"run_id": cmd.run_id, "status": "escalated"})


def _milestone_done(cmd: ResumeRun) -> RunResumed:
    return RunResumed({"done": True, "run_id": cmd.run_id})


def _milestone_escalated(cmd: ResumeRun) -> RunResumed:
    return RunResumed({"escalated": True, "run_id": cmd.run_id})


def _refused(cmd: ResumeRun) -> ResumeRefused:
    return ResumeRefused("NotResumableError", f"run {cmd.run_id} was canceled")


def _changed(cmd: ResumeRun) -> ResumeRefused:
    return ResumeRefused("CheckpointMismatchError", "workflow changed since checkpoint")


def _plain(output: str) -> str:
    return " ".join(re.sub(r"\x1b\[[0-9;]*m", "", output).replace("│", " ").split())


@pytest.mark.parametrize("answer, args, code, printed", [
    pytest.param(_done, ["resume", "r1"], 0, '{"data":{"run_id":"r1","status":"done"},"ok":true}\n', id="done"),
    pytest.param(_stopped, ["resume", "r1"], 0, '{"data":{"run_id":"r1","status":"stopped"},"ok":true}\n',
                 id="stopped"),
    pytest.param(_escalated, ["resume", "r1"], 1, '{"data":{"run_id":"r1","status":"escalated"},"ok":true}\n',
                 id="escalated-status"),
    pytest.param(_milestone_done, ["resume", "r1"], 0, '{"data":{"done":true,"run_id":"r1"},"ok":true}\n',
                 id="milestone-done"),
    pytest.param(_milestone_escalated, ["resume", "r1"], 1, '{"data":{"escalated":true,"run_id":"r1"},"ok":true}\n',
                 id="milestone-escalated"),
    pytest.param(_done, ["resume", "r1", "--pretty"], 0,
                 '{\n  "data": {\n    "run_id": "r1",\n    "status": "done"\n  },\n  "ok": true\n}\n', id="pretty"),
    pytest.param(_refused, ["resume", "r1"], 3,
                 '{"error":{"message":"run r1 was canceled","type":"NotResumableError"},"ok":false}\n', id="refused"),
    pytest.param(_refused, ["resume", "r1", "--pretty"], 3,
                 '{\n  "error": {\n    "message": "run r1 was canceled",\n    "type": "NotResumableError"\n  },\n'
                 '  "ok": false\n}\n',
                 id="refused-pretty"),
    pytest.param(_changed, ["resume", "r1"], 3,
                 '{"error":{"message":"workflow changed since checkpoint","type":"CheckpointMismatchError"},"ok":false}\n',
                 id="workflow-changed"),
])
def test_resume_renders_the_controllers_answer(client, answer, args, code, printed):
    runs = Mock(resume=Mock(side_effect=answer))

    result = client(runs=runs)(args)

    assert (result.exit_code, result.stdout, runs.resume.call_args.args) == (code, printed, (ResumeRun("r1", Path(".")),))


@pytest.mark.parametrize("args, sent", [
    pytest.param(["resume", "r1", "--repo-dir", "rel/dir"], ResumeRun("r1", Path("rel/dir")), id="repo-dir"),
    pytest.param(["resume", "r1", "--verify", "uv run pytest", "--verify", "ruff check"],
                 ResumeRun("r1", Path("."), verify=("uv run pytest", "ruff check")), id="verify-repeated-in-order"),
    pytest.param(["resume", "r1", "--verify", ""], ResumeRun("r1", Path("."), verify=("",)), id="verify-empty-string"),
    pytest.param(["resume", "r1", "--allow-no-verification"], ResumeRun("r1", Path("."), allow_no_verification=True),
                 id="opt-out"),
    pytest.param(["resume", "r1", "--isolation", "none"], ResumeRun("r1", Path("."), isolation="none"),
                 id="isolation-none"),
    pytest.param(["resume", "r1"], ResumeRun("r1", Path("."), isolation=None, harness_override=None), id="no-isolation"),
])
def test_the_options_reach_the_command(client, args, sent):
    runs = Mock(resume=Mock(side_effect=_done))

    result = client(runs=runs)(args)

    assert (result.exit_code, runs.resume.call_args.args) == (0, (sent,))


@pytest.mark.parametrize("args", [
    pytest.param(["resume"], id="no-run-id"),
    pytest.param(["resume", "r1", "--isolation", "bwrap"], id="isolation-bwrap"),
    pytest.param(["resume", "r1", "--isolation", "unshare"], id="isolation-unshare"),
    pytest.param(["resume", "r1", "--isolation", "auto"], id="isolation-auto"),
    pytest.param(["resume", "r1", "--isolation", "bogus"], id="isolation-bogus"),
    pytest.param(["resume", "r1", "--engine", "pygents"], id="engine-flag"),
])
def test_a_usage_error_calls_nothing(client, args):
    runs = Mock()

    result = client(runs=runs)(args)

    assert (result.exit_code, runs.resume.called, '"ok"' in result.stdout) == (2, False, False)


def test_resume_help_says_the_recorded_settings_are_used(client):
    shown = _plain(client()(["resume", "--help"]).output)
    texts = (
        "Continue a stopped, escalated or killed run from its checkpoints, and drive it to the end.",
        "No `--base-branch` and no `--branch-prefix`: both were decided when the run started and are recorded. A `task`"
        " run continues its one subtask; a `milestone` run continues the whole milestone under the same run id.",
        "The run to pick back up.",
        "The repository and unlit board to work in.",
        "A run started with the opt-out keeps it. Passed, this adds the opt-out to a run that lacked it, and the run"
        " records it.",
        "Omitted, the run's recorded suite is used. Passed, it replaces the recorded suite for what starts afresh and is"
        " recorded. A walk continued from a checkpoint still keeps the checkpoint's suite, and says so in `warnings`"
        " when a passed one differs.",
        "Omitted, the run's recorded launcher is restored and re-probed, and a run recorded isolated is refused if this"
        " host can no longer start it. `none` runs the rest of it without isolation, on purpose, and records that.",
        "Indent the JSON envelope.",
    )
    flags = ("RUN_ID", "--repo-dir", "--allow-no-verification", "--verify", "--isolation", "--pretty")
    assert ([text in shown for text in texts], [flag in shown for flag in flags]) == ([True] * 8, [True] * 6)
```

- [ ] **Step 3: Run it to see it fail**

Run: `uv run pytest tests/cli -q`
Expected: collection error in `tests/cli/conftest.py`: `ImportError: cannot import name 'resume' from 'unlit.cli.commands'`.

- [ ] **Step 4: Implement**

`unlit/cli/commands/resume.py`:

```python
from pathlib import Path
from typing import Literal

import typer

from unlit.cli.dependencies import runs_controller
from unlit.cli.terminal import engine_fail, engine_report
from unlit.modules.runs.contract import ResumeRefused, ResumeRun, RunResumed


def resume(
    ctx: typer.Context,
    run_id: str = typer.Argument(..., metavar="RUN_ID", help="The run to pick back up."),
    repo_dir: Path = typer.Option(Path("."), "--repo-dir", help="The repository and unlit board to work in."),
    allow_no_verification: bool = typer.Option(
        False,
        "--allow-no-verification",
        help=(
            "A run started with the opt-out keeps it. Passed, this adds the opt-out to a run that lacked it, and the run"
            " records it."
        ),
    ),
    verify: list[str] = typer.Option(
        [],
        "--verify",
        help=(
            "Omitted, the run's recorded suite is used. Passed, it replaces the recorded suite for what starts afresh"
            " and is recorded. A walk continued from a checkpoint still keeps the checkpoint's suite, and says so in"
            " `warnings` when a passed one differs."
        ),
    ),
    isolation: Literal["none"] | None = typer.Option(
        None,
        "--isolation",
        help=(
            "Omitted, the run's recorded launcher is restored and re-probed, and a run recorded isolated is refused if"
            " this host can no longer start it. `none` runs the rest of it without isolation, on purpose, and records"
            " that."
        ),
    ),
    pretty: bool = typer.Option(False, "--pretty", help="Indent the JSON envelope."),
) -> None:
    """Continue a stopped, escalated or killed run from its checkpoints, and drive it to the end.

    No `--base-branch` and no `--branch-prefix`: both were decided when the run started and are recorded. A `task` run
    continues its one subtask; a `milestone` run continues the whole milestone under the same run id.
    """
    cmd = ResumeRun(
        run_id, repo_dir, verify=tuple(verify), allow_no_verification=allow_no_verification, isolation=isolation,
    )
    match runs_controller(ctx).resume(cmd):
        case RunResumed(data):
            engine_report(data, pretty=pretty)
        case ResumeRefused(kind, message):
            engine_fail(kind, message, pretty=pretty)


def register(cli: typer.Typer) -> None:
    """Add `resume` to `cli` as a top-level command."""
    cli.command()(resume)
```

- [ ] **Step 5: Run it to see it pass**

Run: `uv run pytest tests/cli -q`
Expected: all pass (`test_resume.py`: 22 passed). If a help fragment fails only because the terminal wrapped a word at
a hyphen, run with `COLUMNS=200` to confirm, then shorten that fragment to the words on one side of the hyphen; never
drop a fragment.

- [ ] **Step 6: Gates**

Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green.

- [ ] **Step 7: Commit**

```bash
git add unlit/cli/commands/resume.py tests/cli/conftest.py tests/cli/commands/test_resume.py
git commit -m "feat(cli): unlit resume renders the runs controller's answer"
```

---

### Task 14: The test map, Findings 50-60, the `LL` rows and the README

**Files:**
- Modify: `tests/modules/runstore/application/logic/test_logs.py` (four rows in `test_select_attempt`)
- Modify: `docs/project/engine-test-map/test_cli.md`
- Modify: `docs/project/engine-test-map/test_runs.md`
- Modify: `docs/project/engine-test-map/test_engine.md`
- Modify: `docs/project/engine-test-map/test_exactly_once.md`
- Modify: `docs/project/engine-test-map/README.md`

Guards that check this task: `tests/architecture/test_map_rows_name_real_tests.py` (every row not `left` names tests
that exist; an alias must be defined as `` `XX` is `tests/....py` `` in the same file) and
`tests/architecture/test_findings_name_their_closing.py` (every Findings entry's last sentence is a closing: `Closed by
card `xxxxxxxx`…`, `Milestone 5…`, `Milestone N, the maintainer's call…` or `None, by design…`).

- [ ] **Step 1: Add the four `LL` rows**

In `tests/modules/runstore/application/logic/test_logs.py`, in the parametrize list of `test_select_attempt`, after the
row `id="phase-and-attempt"`, add:

```python
    pytest.param(SHUFFLED, "spec", None, ("spec", 1), id="explicit-phase-over-a-later-one"),
    pytest.param(
        _subtask("card-1", _phase("implement", _attempt(2), _attempt(1, "gate_failed"))), None, None, ("implement", 2),
        id="default-is-the-highest-n",
    ),
    pytest.param(
        SHUFFLED, "spec", 0, ("UnknownAttemptError", "phase 'spec' of card 'card-1' has no attempt 0; recorded attempts: 1"),
        id="attempt-zero",
    ),
    pytest.param(
        SHUFFLED, "spec", -1,
        ("UnknownAttemptError", "phase 'spec' of card 'card-1' has no attempt -1; recorded attempts: 1"),
        id="attempt-negative",
    ),
```

Run: `uv run pytest tests/modules/runstore/application/logic/test_logs.py -q`
Expected: all pass (these rows pin behaviour `select_attempt` already has).

- [ ] **Step 2: `test_cli.md` — Source and aliases**

1. The `Source:` line: after `` `625b4209` `` add `` , `37e1719b` `` (before the final `.`).
2. After the reset paragraph (the one starting "For reset: `ZL` is", ending with "`tests/modules/runstore/domain/test_lease_row.py`."),
   add a blank line and:

```markdown
For resume: `VP` is `tests/modules/runs/application/logic/test_checkpoint_resume_phase.py`; `VK` is
`tests/modules/runs/application/logic/test_kept_suite.py`; `VW` is `tests/modules/runs/application/logic/test_suite_warnings.py`;
`VR` is `tests/modules/runs/application/logic/test_resumed_run.py`; `VF` is
`tests/modules/runs/application/logic/test_resume_refusals.py`; `VY` is
`tests/modules/runs/application/logic/test_task_resume_payload.py`; `VI` is
`tests/modules/runs/adapters/test_harness_isolation.py`; `VQ` is `tests/modules/runs/application/ports/test_isolation_probe.py`;
`VT` is `tests/modules/runs/application/services/test_task_resume_service.py`; `VS` is
`tests/modules/runs/application/services/test_resume_service.py`; `VC` is `tests/modules/runs/application/test_resume.py`;
`CV` is `tests/cli/commands/test_resume.py`; `MN` is `tests/modules/runs/application/services/test_milestone_run_service.py`;
`MP` is `tests/modules/runs/application/services/test_milestone_preflight_service.py`; `WS` is
`tests/modules/workflow/application/test_walk_subtask.py`.
```

- [ ] **Step 3: `test_cli.md` — the rows**

For each row below, find the line of `test_cli.md` whose first cell is the `am` test named (search for its name; each
is unique) and replace the whole line with the line given.

```markdown
| `test_find_subtask_looks_past_the_first_story:420` | reshaped | `LL::test_find_subtask` | row `owning-story`; brought over with `logs` (milestone 2), not `resume` |
| `test_find_subtask_returns_none_for_a_card_that_is_not_in_the_tree:439` | reshaped | `LL::test_find_subtask` | row `absent`; brought over with `logs` (milestone 2), not `resume` |
| `test_find_subtask_takes_the_first_match_when_a_card_id_is_duplicated:445` | reshaped | `LL::test_find_subtask` | row `first-match`; brought over with `logs` (milestone 2), not `resume` |
| `test_select_attempt_defaults_to_the_last_phase_with_attempts_and_its_highest_n:572` | reshaped | `LL::test_select_attempt` | row `latest-of-last-phase-with-attempts`; brought over with `logs` (milestone 2), not `resume` |
| `test_select_attempt_skips_a_trailing_phase_that_has_no_attempts:594` | reshaped | `LL::test_select_attempt` | row `latest-of-last-phase-with-attempts` (its trailing `review` has none); brought over with `logs` |
| `test_an_explicit_phase_wins_over_a_later_phase_that_also_has_attempts:630` | reshaped | `LL::test_select_attempt` | row `explicit-phase-over-a-later-one`; brought over with `logs` |
| `test_an_explicit_attempt_selects_that_n_and_not_the_highest:637` | reshaped | `LL::test_select_attempt` | row `phase-and-attempt`; brought over with `logs` |
| `test_an_unknown_phase_name_is_refused_and_names_the_phases_that_exist:645` | reshaped | `LL::test_select_attempt` | row `unknown-phase`; brought over with `logs` |
| `test_an_unknown_attempt_number_is_refused_and_names_the_attempts_that_exist:655` | reshaped | `LL::test_select_attempt` | row `unknown-attempt`; brought over with `logs` |
| `test_an_empty_list_in_a_refusal_reads_as_none_rather_than_a_dangling_colon:665` | reshaped | `LL::test_select_attempt` | rows `unknown-phase-no-phases`, `unknown-attempt-none-recorded`; brought over with `logs` |
| `test_an_explicit_phase_with_no_attempts_is_the_attempt_refusal:683` | reshaped | `LL::test_select_attempt` | row `phase-without-attempts`; brought over with `logs` |
| `test_the_default_attempt_is_the_highest_n_not_the_last_recorded:706` | reshaped | `LL::test_select_attempt` | row `default-is-the-highest-n`; brought over with `logs` |
| `test_a_card_with_no_attempts_at_all_is_the_attempt_refusal:727` | reshaped | `LL::test_select_attempt` | row `no-attempt-at-all`; brought over with `logs` |
| `test_a_non_positive_attempt_number_is_refused_rather_than_defaulting:747` | reshaped | `LL::test_select_attempt` | rows `attempt-zero`, `attempt-negative`; brought over with `logs` |
| `test_resume_of_an_unknown_run_is_an_envelope:8418` | reshaped | `VS::test_a_refused_resume_reads_no_more_and_writes_nothing`, `VC::test_resume` | row `unknown-run`; row `unknown-run` |
| `test_resume_of_a_run_with_nothing_in_flight_is_an_envelope:8431` | reshaped | `VT::test_a_refusal_before_the_hold_holds_and_writes_nothing`, `SR::test_select_resumable_refuses_a_run_with_nothing_in_flight` | rows `nothing-in-flight-done`, `nothing-in-flight-escalated`; row `done` |
| `test_resume_with_a_repo_dir_that_is_not_a_directory_is_an_envelope:8447` | reshaped | `VS::test_a_refused_resume_reads_no_more_and_writes_nothing`, `VC::test_resume` | row `repo-dir`; row `repo-dir`; the located text is the adapter's (Finding 50) |
| `test_resume_writes_nothing_when_it_refuses:8462` | reshaped | `VS::test_a_refused_resume_reads_no_more_and_writes_nothing` | every row: journal `[]`, the probe not asked |
| `test_a_resumed_walk_that_stops_is_ok_true_and_exit_zero:8528` | reshaped | `CV::test_resume_renders_the_controllers_answer`, `TL::test_engine_report_prints_and_exits_by_the_report` | row `stopped`; row `stopped` |
| `test_checkpoint_resume_phase_is_the_queue_head_of_a_parked_row:8651` | moved | `VP::test_checkpoint_resume_phase` | row `parked-queue-head` |
| `test_checkpoint_resume_phase_prefers_the_turn_in_flight:8661` | moved | `VP::test_checkpoint_resume_phase` | row `turn-in-flight-wins` |
| `test_checkpoint_resume_phase_refuses_a_card_with_no_checkpoint:8671` | moved | `VP::test_checkpoint_resume_phase` | row `no-checkpoint`; `unlit run --card` (Finding 59) |
| `test_checkpoint_resume_phase_refuses_a_done_row_before_judging_its_digest:8680` | moved | `VP::test_checkpoint_resume_phase` | row `done-before-digest` |
| `test_checkpoint_resume_phase_refuses_a_changed_workflow_as_a_checkpoint_mismatch:8692` | moved | `VP::test_checkpoint_resume_phase` | row `changed-workflow`; the digest is injected (`task_digest`) |
| `test_checkpoint_resume_phase_refuses_an_escalated_row_with_no_turn_left:8708` | moved | `VP::test_checkpoint_resume_phase` | row `escalated-no-turn` |
| `test_checkpoint_resume_phase_continues_an_escalated_row_that_still_holds_a_turn:8719` | moved | `VP::test_checkpoint_resume_phase` | row `escalated-with-a-turn` |
| `test_a_pygents_run_killed_in_plan_resumes_at_plan_from_its_checkpoint:8980` | reshaped | `VT::test_a_resume_holds_flushes_marks_records_and_drives_from_the_checkpoint`, `WS::test_walk_subtask` | the checkpoint reaches the drive as `resume_from`; row `a kept resume continues at its pending phase`; the `run` half is the setup |
| `test_a_pygents_resume_with_its_worktree_deleted_re_adds_it_and_resumes_at_implement:9023` | reshaped | `VT::test_the_payload_s_warnings_are_the_flush_s_then_the_kept_suite_s_then_the_drive_s`, `WS::test_walk_subtask` | row `all-three` (the walk's warnings reach the payload); row `a missing worktree on a surviving branch is re-added` (Finding 52) |
| `test_a_pygents_resume_with_worktree_and_branch_gone_declines_the_checkpoint:9047` | reshaped | `VY::test_the_payload_reports_the_resume`, `WS::test_walk_subtask` | row `declined`; row `a missing worktree on a gone branch starts over` (Finding 52) |
| `test_a_pygents_resume_marks_the_orphan_attempt_harness_error:9075` | reshaped | `VT::test_an_orphan_attempt_is_discarded_and_reported` | recorded `harness_error` before the run row |
| `test_a_task_resume_posts_its_runs_pending_comments_before_the_walk_goes_on:9088` | reshaped | `VT::test_a_resume_holds_flushes_marks_records_and_drives_from_the_checkpoint` | `pending_comments` asked between the hold and the first write |
| `test_a_task_resume_whose_start_flush_fails_warns_and_still_walks:9129` | reshaped | `VT::test_the_payload_s_warnings_are_the_flush_s_then_the_kept_suite_s_then_the_drive_s` | row `flush-fails` |
| `test_a_task_resume_with_a_different_verify_announces_the_kept_suite:9173` | reshaped | `VW::test_kept_suite_warnings`, `VT::test_the_payload_s_warnings_are_the_flush_s_then_the_kept_suite_s_then_the_drive_s` | row `differs`; row `all-three` |
| `test_a_task_resume_with_the_same_verify_says_nothing_of_the_suite:9190` | reshaped | `VW::test_kept_suite_warnings`, `VT::test_the_payload_s_warnings_are_the_flush_s_then_the_kept_suite_s_then_the_drive_s` | row `same`; row `same-verify` |
| `test_a_task_resume_with_no_verify_says_nothing_of_the_suite:9203` | reshaped | `VW::test_kept_suite_warnings`, `VT::test_the_payload_s_warnings_are_the_flush_s_then_the_kept_suite_s_then_the_drive_s` | row `no-verify`; row `no-verify` |
| `test_a_task_resume_with_a_reordered_or_respaced_verify_announces_the_kept_suite:9222` | reshaped | `VW::test_kept_suite_warnings` | rows `reordered`, `respaced` |
| `test_an_opted_out_task_resume_with_a_verify_announces_an_empty_kept_suite:9239` | reshaped | `VW::test_kept_suite_warnings`, `VK::test_kept_suite` | row `opted-out-kept-empty`; row `opted-out` |
| `test_the_kept_suite_warning_follows_the_flush_warnings:9257` | reshaped | `VT::test_the_payload_s_warnings_are_the_flush_s_then_the_kept_suite_s_then_the_drive_s` | row `all-three` |
| `test_a_refused_task_resume_with_a_differing_verify_says_nothing_of_the_suite:9298` | reshaped | `VT::test_a_refused_resume_with_a_differing_verify_answers_no_payload` | |
| `test_a_task_resume_with_a_different_verify_writes_it_back_to_the_record:9334` | reshaped | `VS::test_the_recorded_suite_and_opt_out_are_used_and_a_passed_one_replaces_them` | row `task-differs` |
| `test_a_task_resume_without_verify_after_a_replacement_says_nothing_of_the_suite:9354` | reshaped | `VW::test_kept_suite_warnings`, `VS::test_the_recorded_suite_and_opt_out_are_used_and_a_passed_one_replaces_them` | row `no-verify`; row `task-no-verify` |
| `test_a_refused_resume_with_a_differing_verify_leaves_the_record_unchanged:9370` | reshaped | `VS::test_a_refused_resume_reads_no_more_and_writes_nothing` | row `canceled-with-differing-verify` |
| `test_a_task_resume_without_verify_hands_the_walk_the_recorded_suite:9391` | reshaped | `VT::test_the_walk_gets_the_recorded_suite_and_the_run_s_opt_out` | row `recorded-suite` |
| `test_a_parked_milestone_subtask_resumes_on_pygents_instead_of_being_refused:9438` | reshaped | `VS::test_a_task_run_goes_to_the_task_resume_and_a_milestone_run_to_the_milestone_run`, `MN::test_a_resume_reuses_the_recorded_settings_and_hands_each_open_checkpoint_on` | row `milestone`; the open checkpoint handed on; the `run` half is the setup |
| `test_a_pygents_resume_of_a_done_checkpoint_writes_nothing:9462` | reshaped | `VT::test_a_refused_checkpoint_writes_nothing_under_the_released_hold` | row `done` |
| `test_a_pygents_resume_refuses_a_phase_escalation_and_writes_nothing:9487` | reshaped | `VT::test_a_refused_checkpoint_writes_nothing_under_the_released_hold` | row `escalated-no-turn` |
| `test_a_pygents_resume_across_a_workflow_change_writes_nothing:9515` | reshaped | `VT::test_a_refused_checkpoint_writes_nothing_under_the_released_hold` | row `changed-digest` |
| `test_a_pygents_resume_across_a_workflow_change_is_an_envelope_at_exit_three:9537` | reshaped | `VC::test_resume`, `CV::test_resume_renders_the_controllers_answer` | row `checkpoint-mismatch`; row `workflow-changed` |
| `test_the_resume_command_prints_an_ok_envelope_and_exits_zero:9559` | reshaped | `CV::test_resume_renders_the_controllers_answer`, `TL::test_engine_report_prints_and_exits_by_the_report` | row `done`; row `done` |
| `test_a_resumed_walk_that_escalates_is_ok_true_and_exit_one:9578` | reshaped | `CV::test_resume_renders_the_controllers_answer`, `TL::test_engine_report_prints_and_exits_by_the_report` | row `escalated-status`; row `escalated` |
| `test_resume_launches_no_harness:9597` | left | | the walk is a port of `runs` (`SubtaskDriver`); no harness is reachable from these tests. None, by design |
| `test_the_removed_engine_flag_is_a_usage_error_that_starts_nothing:9615` | reshaped | `CV::test_a_usage_error_calls_nothing` | row `engine-flag` |
| `test_resume_help_says_the_recorded_suite_is_used:9644` | reshaped | `CV::test_resume_help_says_the_recorded_settings_are_used` | |
| `test_a_milestone_that_escalated_resumes_under_its_own_run_id:9802` | reshaped | `VS::test_a_task_run_goes_to_the_task_resume_and_a_milestone_run_to_the_milestone_run`, `MN::test_a_resume_reuses_the_recorded_settings_and_hands_each_open_checkpoint_on` | row `milestone` |
| `test_a_milestone_resume_marks_an_orphan_attempt_harness_error:9841` | reshaped | `tests/modules/runs/application/services/test_milestone_resume_service.py::test_reopening_marks_orphans_harness_error_and_open_rows_started` | |
| `test_a_milestone_resume_across_a_workflow_change_is_exit_three_and_writes_nothing:9859` | reshaped | `tests/modules/runs/application/services/test_milestone_engine_service.py::test_a_stale_checkpoint_refuses_the_resume_before_the_hold`, `VC::test_resume` | row `checkpoint-mismatch` of `VC` |
| `test_resuming_a_finished_milestone_run_is_exit_three_and_writes_nothing:9888` | reshaped | `MP::test_a_refusal_leaves_nothing_behind` | row `a resume of a finished run` |
| `test_resume_routes_a_task_run_to_the_single_subtask_path:9909` | reshaped | `VS::test_a_task_run_goes_to_the_task_resume_and_a_milestone_run_to_the_milestone_run` | row `task` |
| `test_resume_routes_a_milestone_run_to_run_milestone_under_its_own_id:9939` | reshaped | `VS::test_a_task_run_goes_to_the_task_resume_and_a_milestone_run_to_the_milestone_run` | row `milestone` |
| `test_a_task_resume_without_verify_drives_the_recorded_suite:10022` | reshaped | `VS::test_the_recorded_suite_and_opt_out_are_used_and_a_passed_one_replaces_them`, `VT::test_the_walk_gets_the_recorded_suite_and_the_run_s_opt_out` | row `task-no-verify`; row `recorded-suite` |
| `test_a_milestone_resume_without_verify_passes_the_recorded_suite:10044` | reshaped | `VS::test_the_recorded_suite_and_opt_out_are_used_and_a_passed_one_replaces_them` | row `milestone-no-verify` |
| `test_a_milestone_resume_with_a_different_verify_passes_it_and_warns_last:10064` | reshaped | `VS::test_the_recorded_suite_and_opt_out_are_used_and_a_passed_one_replaces_them`, `VS::test_the_trailing_warnings_follow_a_milestone_report_s_own` | row `milestone-differs` |
| `test_a_resume_with_the_recorded_verify_does_not_warn:10084` | reshaped | `VS::test_the_recorded_suite_and_opt_out_are_used_and_a_passed_one_replaces_them`, `VW::test_replaced_suite_warning` | rows `task-same-verify`, `milestone-same-verify`; row `same` |
| `test_a_resume_of_a_run_recorded_without_verify_behaves_as_before:10100` | reshaped | `VS::test_the_recorded_suite_and_opt_out_are_used_and_a_passed_one_replaces_them`, `VR::test_resumed_run` | rows `task-recorded-none`, `milestone-recorded-none`; row `no-flags` |
| `test_the_opt_out_flag_widens_a_recorded_false:10118` | reshaped | `VS::test_the_recorded_suite_and_opt_out_are_used_and_a_passed_one_replaces_them`, `VR::test_resumed_run` | rows `task-opt-out-widens`, `milestone-opt-out-widens`, `task-opt-out-kept`, `milestone-opt-out-kept`; rows `opt-out-widens`, `opt-out-never-narrows` |
| `test_an_empty_string_verify_replaces_the_record_verbatim:10131` | reshaped | `VS::test_the_recorded_suite_and_opt_out_are_used_and_a_passed_one_replaces_them`, `VW::test_replaced_suite_warning` | rows `task-empty-string`, `milestone-empty-string`; row `empty-string` |
| `test_a_refused_resume_with_a_differing_verify_keeps_the_record:10144` | reshaped | `VS::test_a_refused_resume_reads_no_more_and_writes_nothing` | row `canceled-with-differing-verify` |
| `test_the_replacement_warning_creates_a_missing_warnings_key:10156` | reshaped | `VW::test_with_trailing_warnings`, `VS::test_the_trailing_warnings_follow_a_milestone_report_s_own` | rows `missing-key-created`, `no-key-nothing-to-add`; every report `unlit` builds has `warnings`, so the missing key is the rule's |
| `test_resume_refuses_a_run_of_a_workflow_it_does_not_know:10170` | reshaped | `VF::test_refuse_unresumable_workflow`, `VS::test_a_refused_resume_reads_no_more_and_writes_nothing` | row `integrate`; row `other-workflow` |
| `test_the_resume_command_reads_a_milestone_payloads_escalated_flag:10188` | reshaped | `CV::test_resume_renders_the_controllers_answer`, `TL::test_engine_report_prints_and_exits_by_the_report` | rows `milestone-done`, `milestone-escalated`; rows `escalated-flag`, `escalated-false`, `escalated-truthy-string` |
| `test_resume_refuses_run_canceled_in_either_spelling:10898` | reshaped | `VF::test_refuse_canceled`, `VS::test_a_refused_resume_reads_no_more_and_writes_nothing` | rows `canceled`, `cancelled`; rows `canceled`, `cancelled` |
| `test_resume_refuses_a_run_whose_lease_is_live_and_writes_nothing:10926` | reshaped | `VS::test_a_refused_resume_reads_no_more_and_writes_nothing` | row `live`; liveness over real rows: Finding 44 |
| `test_resume_is_not_blocked_by_a_dead_lease:10952` | reshaped | `VS::test_a_dead_lease_does_not_block_a_resume` | |
| `test_a_paused_card_run_resumes_from_the_parked_phase_to_done:11146` | reshaped | `VT::test_the_run_ends_as_the_walk_and_the_stop_say` | row `parked-checkpoint-to-done`; the `run` half is the setup |
| `test_a_cancelled_card_run_closes_the_run_and_resume_refuses_it:11172` | reshaped | `VS::test_a_refused_resume_reads_no_more_and_writes_nothing` | row `canceled`; the cancel half is `KR`'s (card run) |
| `test_a_resumed_card_run_paused_mid_phase_parks_and_releases_its_lease:11368` | reshaped | `VT::test_the_run_ends_as_the_walk_and_the_stop_say` | row `paused`; labelled `run`, but the subject is the resume |
| `test_a_resumed_card_run_cancelled_mid_phase_is_closed_for_good:11402` | reshaped | `VT::test_the_run_ends_as_the_walk_and_the_stop_say` | row `canceled` |
| `test_a_resumed_card_walk_that_raises_releases_its_lease:11428` | reshaped | `VT::test_a_drive_that_raises_releases_the_hold_and_leaves_the_started_rows` | labelled `run`, but the subject is the resume |
| `test_resume_takes_over_a_dead_lease_and_says_so:11919` | reshaped | `VT::test_a_displaced_dead_holder_is_reported_under_took_over`, `VS::test_a_dead_lease_does_not_block_a_resume` | |
| `test_a_resume_refuses_a_card_another_live_run_claims_and_writes_nothing:11946` | reshaped | `VT::test_a_refusal_before_the_hold_holds_and_writes_nothing` | row `claimed` |
| `test_a_resume_refuses_a_claimed_card_before_opening_the_store:11981` | reshaped | `VT::test_a_refusal_before_the_hold_holds_and_writes_nothing` | row `claimed`: `hold` never asked |
| `test_a_resume_that_loses_the_lease_race_is_run_is_live_and_writes_nothing:12007` | reshaped | `VT::test_a_live_holder_or_claim_met_on_entry_is_refused_with_nothing_written` | row `lease` |
| `test_resume_refuses_a_reset_run_as_cancelled_and_writes_nothing:15219` | reshaped | `ZS::test_an_already_canceled_run_is_held_and_released_with_nothing_written`, `VS::test_a_refused_resume_reads_no_more_and_writes_nothing` | the reset half; row `reset-run` |
| `test_resume_verify_from_env_reaches_resume_run:16707` | left | | card 03.5.8.4 (`6770729a`): `--verify-from-env` |
| `test_resume_verify_from_env_with_a_bad_value_is_a_usage_error:16760` | left | | card 03.5.8.4 (`6770729a`): `--verify-from-env` |
| `test_verify_from_env_is_hidden_from_help:16811` | left | | card 03.5.8.4 (`6770729a`): `--verify-from-env`; `run`: card 03.5.8.5 |
| `test_the_argv_warning_ends_a_resume_payloads_warnings:16879` | left | | card 03.5.8.5 (`76c49443`): `add_argv_warnings` |
| `test_without_an_obj_payloads_are_unchanged:16891` | left | | card 03.5.8.5 (`76c49443`): `add_argv_warnings` |
| `test_a_task_resume_re_probes_the_recorded_mode_and_keeps_it:17327` | reshaped | `VS::test_the_isolation_is_decided_before_anything_is_written`, `VI::test_a_resolved_request_answers_its_mode_and_warning` | row `task-bwrap-re-probed`; row `bwrap` |
| `test_a_milestone_resume_re_probes_the_recorded_mode_and_hands_it_on:17343` | reshaped | `VS::test_the_isolation_is_decided_before_anything_is_written` | row `milestone-unshare-re-probed` |
| `test_a_resume_whose_recorded_mode_cannot_start_is_refused_and_writes_nothing:17361` | reshaped | `VS::test_an_isolation_this_host_cannot_start_is_refused_before_anything_is_written`, `VI::test_an_unavailable_mode_raises_the_runs_error`, `DE::test_an_unavailable_isolation_names_the_probe_and_the_way_out`, `VC::test_resume` | rows `task`, `milestone`; row `isolation-unavailable` |
| `test_resume_isolation_none_runs_an_isolated_task_run_direct_without_probing:17400` | reshaped | `VS::test_the_isolation_is_decided_before_anything_is_written` | row `task-none-skips-the-probe` |
| `test_resume_isolation_none_hands_direct_to_a_milestone_resume:17417` | reshaped | `VS::test_the_isolation_is_decided_before_anything_is_written` | row `milestone-none-skips-the-probe` |
| `test_resume_isolation_none_clears_a_recorded_fallback_warning:17442` | reshaped | `VS::test_the_isolation_is_decided_before_anything_is_written` | row `task-none-clears-a-fallback-warning` |
| `test_a_resume_of_an_auto_fallback_run_keeps_its_warning_before_the_replaced_suite:17461` | reshaped | `VS::test_the_isolation_is_decided_before_anything_is_written`, `VW::test_with_trailing_warnings` | row `milestone-direct-keeps-its-fallback-warning`; row `appended-in-order` |
| `test_resume_isolation_accepts_only_none:17485` | reshaped | `CV::test_a_usage_error_calls_nothing` | rows `isolation-bwrap`, `isolation-unshare`, `isolation-auto`, `isolation-bogus` |
| `test_resume_without_isolation_hands_none_to_resume_run:17498` | reshaped | `CV::test_the_options_reach_the_command` | row `no-isolation` |
| `test_resume_accepts_and_validates_harness_timeout:17941` | left | | card 03.5.8.4 (`6770729a`): `--harness-timeout` |
| `test_resume_refuses_a_bad_harness_timeout_with_exit_2_and_loads_nothing:17976` | left | | card 03.5.8.4 (`6770729a`): `--harness-timeout` |
| `test_a_resumed_task_run_keeps_its_recorded_harness_timeout:18217` | reshaped | `VT::test_the_driver_is_built_from_the_started_record` | row `recorded-timeouts` |
| `test_a_resumed_task_run_without_a_timeout_hands_on_no_factory:18239` | reshaped | `VT::test_the_driver_is_built_from_the_started_record` | row `no-timeout`; the driver is always built from the record (no `None` factory, as `KR`'s rows) |
| `test_a_task_resume_override_replaces_both_values_and_is_recorded:18261` | reshaped | `VT::test_the_driver_is_built_from_the_started_record`, `VS::test_a_harness_override_replaces_both_recorded_timeouts` | row `overridden`; row `task` |
| `test_resume_run_hands_a_harness_override_to_the_task_path:18296` | reshaped | `VS::test_a_harness_override_replaces_both_recorded_timeouts` | row `task` |
| `test_resume_run_hands_a_harness_override_to_the_milestone_path:18314` | reshaped | `VS::test_a_harness_override_replaces_both_recorded_timeouts` | row `milestone` |
| `test_resume_run_refuses_a_phase_the_run_cannot_dispatch:18335` | left | | card 03.5.8.4 (`6770729a`): `refuse_undispatchable_harness_phases` (Finding 53) |
| `test_resume_run_accepts_resolve_on_a_milestone_run:18365` | left | | card 03.5.8.4 (`6770729a`): `refuse_undispatchable_harness_phases` (Finding 53) |
| `test_resume_run_refuses_an_unknown_or_canceled_run_before_judging_the_override:18379` | left | | card 03.5.8.4 (`6770729a`): `refuse_undispatchable_harness_phases` (Finding 53) |
| `test_am_resume_of_a_task_run_refuses_resolve_with_exit_2_and_writes_nothing:18394` | left | | card 03.5.8.4 (`6770729a`): `refuse_undispatchable_harness_phases` (Finding 53) |
```

Then check that no row still reads `` `resume`: milestone 5 ``:

Run: `grep -n '`resume`: milestone 5' docs/project/engine-test-map/test_cli.md`
Expected: no output. If a line remains, it is a row the spec's table missed: give it `left` and the note
`card 03.5.8.5 (`76c49443`): the `run` command` when its subject is `run`, else stop and report it.

- [ ] **Step 4: `test_cli.md` — Findings 50-60**

After Finding 49 (the entry ending "… can be scripted. None, by design."), add:

```markdown
50. What a resume leaves in the store over real rows (the orphan `attempt_upsert` events before the `run_upsert`, the
    lease taken and released around a checkpoint refusal with no event, nothing written for a refusal before the hold,
    the located `RepoDirError` text) is the `RunRecords` adapter's; `VT` and `VS` prove the calls and their order.
    Closed by card `67fd98f3`.
51. No acceptance test runs `unlit resume` through the real wiring, and `HarnessIsolation` is built by no composition:
    `bootstrap` builds no `RunsController`, so the command is registered in the rendering tests' `client` only. Closed by
    card `67fd98f3`.
52. A resumed `task` walk's worktree re-check, its continue-at-the-pending-phase and its declined checkpoint are
    `workflow`'s walk (`WS::test_walk_subtask`); `runs` hands the checkpoint on and reports `resumed_at` and the walk's
    warnings. None, by design.
53. `resume --harness-timeout` and `--verify-from-env`, and the usage error for a per-phase timeout the loaded run cannot
    dispatch, are not in this card: `ResumeRun.harness_override` is applied as given. Closed by card `6770729a`.
54. The argv warning that ends a resume payload's `warnings` (`add_argv_warnings`) is not added. Closed by card
    `76c49443`.
55. A refusal's envelope `type` is the refusing `runs` error's class name; where `am`'s class for the same refusal had
    another name (a git lock timeout, a walk failure), the write side's `HANDLED` mapping aligns it. Closed by card
    `76c49443`, checked by the replay.
56. The resume reads the record as `Run`/`RunConfig`, the settings a run records today; `resumed_run_settings` (over
    `RecordedSettings`, which no run stores) has no caller. `Resume` reaches no `RunSettings`, so the profile is never
    read; this holds by construction (`ResumeService` takes no `RunSettings`, and `controller(rig)` gives `Resume` none),
    not by a test of a call never made. Whether a run should record `RecordedSettings` is open. Milestone 5, the
    maintainer's call.
57. A canceled run is refused with ``start new work with `unlit run --milestone` `` whatever its workflow, as `am` (and
    five recordings) word it, though a canceled `task` run's new work is `unlit run --card`. Milestone 5, the
    maintainer's call.
58. A resumed `task` run posts no outcome comment on its card after the walk (a fresh card run does); only the run's
    leftover comments are flushed before the walk, as in `am` (`VT::test_no_outcome_comment_is_queued_after_the_walk`).
    Milestone 5, the maintainer's call.
59. The resume texts name `unlit run --card`, `unlit run --milestone` and `unlit status` where `am` named `am` and
    `agent-manager` (design §5) (`VP`, `VF`). None, by design.
60. Every resume refusal is one variant, `ResumeRefused(kind, message)`, as reset's (`VC::test_resume`). The trailing
    warnings are the pure rule `with_trailing_warnings`, since every report `unlit` builds already has a `warnings`
    key. None, by design.
```

- [ ] **Step 5: `test_cli.md` — Where each name went**

After the row `` | `reset` (the command) | `unlit/cli/commands/reset.py` | `` of `## Where each name went`, add:

```markdown
| `checkpoint_resume_phase` | `unlit/modules/runs/application/logic/checkpoint_resume_phase.py` (the digest injected as `task_digest`) |
| `runtime_engine.kept_commands` (for the resume report) | `kept_suite` in `unlit/modules/runs/application/logic/kept_suite.py` |
| `kept from checkpoint` and `replaced in run record` (the warnings), and their `setdefault` | `kept_suite_warnings`, `replaced_suite_warning`, `with_trailing_warnings` in `unlit/modules/runs/application/logic/suite_warnings.py` |
| `resume_run`'s config copy | `resumed_run` in `unlit/modules/runs/application/logic/resumed_run.py` |
| `resume_run`'s canceled and workflow refusals | `refuse_canceled`, `refuse_unresumable_workflow` in `unlit/modules/runs/application/logic/resume_refusals.py` |
| `resume_run` | `ResumeService.resume` in `unlit/modules/runs/application/services/resume_service.py`, answered by `RunsController.resume` |
| `_resume_from_checkpoint` | `TaskResumeService.resume` in `unlit/modules/runs/application/services/task_resume_service.py` |
| `_resume_from_checkpoint`'s payload | `task_resume_payload` in `unlit/modules/runs/application/logic/task_resume_payload.py` |
| `launcher.resolve_isolation` (for `resume`) | `IsolationProbe.resolve` over `HarnessIsolation` (`harness`'s `ResolveIsolation`) |
| `IsolationUnavailableError` (for `resume`) | `unlit/modules/runs/domain/errors.py` |
| `EXIT_ESCALATED` and the escalated exit | `EXIT_ESCALATED`, `engine_report` in `unlit/cli/terminal.py` |
| `resume` (the command) | `unlit/cli/commands/resume.py` |
| `HANDLED` (for `resume`) | `RunsController.resume`'s mapping |
```

- [ ] **Step 6: `test_cli.md` — Added**

At the end of the `## Added` table (after the row naming `test_a_reset_is_done_or_refused`), add:

```markdown
| `DE::test_an_unavailable_isolation_names_the_probe_and_the_way_out` | `IsolationUnavailableError`'s text, `mode`, `detail`; a `ValueError` |
| `VK::test_the_kept_suite_is_a_new_list` | the kept suite is a copy |
| `VW::test_the_payload_is_not_changed` | `with_trailing_warnings` copies the report and its list |
| `VR::test_the_loaded_run_is_not_changed` | `resumed_run` leaves the loaded run as it was |
| `VY::test_the_payload_s_lists_are_new` | the payload's `warnings` and `skipped` are copies |
| `VI::test_the_request_is_sent_once_as_given` | one `ResolveIsolation`, the request as given |
| `VQ::test_the_fake_answers_records_and_raises` | `FakeIsolationProbe` answers, records each request and raises |
| `VT::test_no_outcome_comment_is_queued_after_the_walk` | a resumed task run queues no outcome comment (Finding 58) |
| `VC::test_a_resume_locates_the_folder_as_given` | `--repo-dir` reaches `locate` as typed |
| `tests/modules/runs/contract/test_commands.py::test_the_resume_command_is_frozen_and_compares_by_value` | `ResumeRun` and its defaults |
| `tests/modules/runs/contract/test_results.py::test_the_resume_results_are_frozen_and_compare_by_value` | `RunResumed`, `ResumeRefused` |
| `tests/modules/runs/contract/test_results.py::test_a_resume_is_resumed_or_refused` | the members of `ResumeResult` |
```

- [ ] **Step 7: `test_runs.md`**

1. `Source:` line: `Cards `7cccc24d`, `ad21bc77`.` becomes `Cards `7cccc24d`, `ad21bc77`, `37e1719b`.`
2. Replace the row of `test_checkpoint_resume_phase_stays_in_cli:427` with:

```markdown
| `test_checkpoint_resume_phase_stays_in_cli:427` | reshaped | `tests/modules/runs/application/logic/test_checkpoint_resume_phase.py::test_checkpoint_resume_phase` | lives in `runs`' logic, not a `cli` re-export |
```

- [ ] **Step 8: `test_engine.md` and `test_exactly_once.md`**

`test_engine.md`, Finding 2 becomes:

```markdown
2. `SavedCheckpoint.kept_commands` has no caller outside tests: the resume report reads the kept suite with `runs`'
   `kept_suite` (same rule over `RunCheckpoint.agent`,
   `tests/modules/runs/application/logic/test_kept_suite.py::test_kept_suite`), because `runs` may not import
   `workflow`'s domain; `SavedCheckpoint.kept_commands` stays `workflow`'s. None, by design.
```

`test_exactly_once.md`, Finding 1 becomes:

```markdown
1. Orphaned `started` attempts are marked `harness_error` on resume: a `task` resume marks each before the run row
   (`tests/modules/runs/application/services/test_task_resume_service.py::test_an_orphan_attempt_is_discarded_and_reported`);
   a milestone resume does so in `reopen_rows`
   (`tests/modules/runs/application/services/test_milestone_resume_service.py::test_reopening_marks_orphans_harness_error_and_open_rows_started`).
   Here a `started` attempt is proved never adopted (`WX::test_a_crash_mid_dispatch_dispatches_again`). Closed by card
   `37e1719b`.
```

- [ ] **Step 9: `README.md`**

1. In `## Milestone 5: the files mapped`, the `test_runs.md` row becomes:

```markdown
| [test_runs.md](test_runs.md) | `tests/test_runs.py` | `7cccc24d`, `ad21bc77`, `37e1719b` | 32 | 24 | 8 | 9 |
```

2. The `test_cli.md` row becomes (96 rows mapped by this card: 95 `reshaped`/`moved`, `:9597` `left`; `:15219`, counted
   `left` by `625b4209`, is now `reshaped`; 12 `## Added` rows):

```markdown
| [test_cli.md](test_cli.md) | `tests/test_cli.py`, its milestone-5 rows | `7cccc24d`, `ad21bc77`, `0a562e16`, `bfe79a91`, `2dbf639c`, `625b4209`, `37e1719b` | 204 | 191 | 13 | 63 |
```

3. The sentence under the table becomes:

```markdown
The `test_cli.md` row counts only the `test_cli` rows milestone-5 cards have mapped (three by `7cccc24d`, ten by
`ad21bc77`, forty-five by `0a562e16`, eleven by `bfe79a91`, eighteen by `2dbf639c`, twenty-one by `625b4209`,
ninety-six by `37e1719b`, thirteen of them `left`, with 63 `## Added` rows); later cards add theirs. The `left` rows
`bfe79a91` and `37e1719b` only re-noted for cards 03.5.8.4 and 03.5.8.5 are not counted.
```

4. Confirm the counts against the file: Step 3 replaced 108 lines (the 96 counted rows, `:15219`, and 11 rows only
   re-noted `left` for cards 03.5.8.4 and 03.5.8.5), Step 5 added 13 lines and Step 6 added 12. Run
   `git diff -U0 docs/project/engine-test-map/test_cli.md | grep -c '^+| `'`; expected `133` (108 + 13 + 12). If it
   differs, a row of Step 3 was missed or doubled: find it with
   `git diff -U0 docs/project/engine-test-map/test_cli.md | grep '^[-+]| `'` and fix the map, not the numbers.

5. In `## Milestone 4: findings`, entry 55 becomes:

```markdown
55. `SavedCheckpoint.kept_commands` has no caller outside tests: the resume report reads the kept suite with `runs`'
    `kept_suite`, the same rule, because `runs` may not import `workflow`'s domain. None, by design.
    [test_engine.md, Finding 2](test_engine.md#findings)
```

   and entry 60 becomes:

```markdown
60. Orphaned `started` attempts are marked `harness_error` on resume, by the task resume and by the milestone resume's
    `reopen_rows`; a `started` attempt is proved never adopted. Closed by card `37e1719b`.
    [test_exactly_once.md, Finding 1](test_exactly_once.md#findings)
```

- [ ] **Step 10: Run the map guards and every gate**

Run: `uv run pytest tests/architecture -q`
Expected: pass. A failure names the map, the line and why (an alias not defined, a test that does not exist, a Finding
without a closing): fix the map line, never the guard.

Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green.

- [ ] **Step 11: Commit**

```bash
git add docs/project/engine-test-map tests/modules/runstore/application/logic/test_logs.py
git commit -m "docs(test-map): resume rows, Findings 50-60, aliases VP VK VW VR VF VY VI VQ VT VS VC CV MN MP WS"
```

---

### Task 15: Final verification

- [ ] **Step 1: Every gate, from a clean state**

Run: `git status --short` (expected: nothing but the untracked spec, if the workflow has not committed it yet), then
`uv run pytest -q && uv run ruff check && uv run xarch check --strict`.
Expected: all green.

- [ ] **Step 2: No comment, no wall clock, nothing touched that is frozen**

Run: `git diff --name-only main... -- tests/scenario unlit/bootstrap unlit/modules/runstore unlit/modules/workflow unlit/modules/harness`
Expected: no output.

Run: `grep -rn "datetime.now\|time.time\|sleep(" tests/modules/runs/application/services/test_task_resume_service.py tests/modules/runs/application/services/test_resume_service.py tests/modules/runs/application/test_resume.py tests/cli/commands/test_resume.py`
Expected: no output.

- [ ] **Step 3: The advisory second reading (optional)**

Run: `git diff --name-only main... | uv run xarch review --files-from - --pieces --format json` when its key is set; with
no key it exits 2: skip it. For a file it reads as doubtful, read `uv run xarch where <path>`'s litmus and either leave it
or move what does not fit, and say why in one line in the final report.
<!-- task-pipeline: validated -->
