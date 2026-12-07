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
