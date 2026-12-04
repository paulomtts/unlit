<!-- The spec this plan implements, prepended verbatim. The plan starts at the next level-1 heading. -->

# 03.5.8.6 bootstrap: the composition root and the debts of milestone 4 — design spec

Card `67fd98f3`, the sixth and last card of story S8 of milestone 5. Parent designs: the milestone spec
`docs/superpowers/specs/2026-12-03-phase-03-milestone-5-runs-design.md` (cited **M** with its line numbers) and the phase
design `docs/superpowers/specs/2026-11-30-phase-03-engine-design.md` (cited **P** with its section). Sibling precedent:
card `76c49443` (03.5.8.5, the run command), spec `docs/superpowers/specs/03-5-8-5-runs-the-run-76c49443.md` (cited
**S5**). Repository rules: `CLAUDE.md`, `AGENTS.md`, `docs/project/testing.md`.

## 0a. Amendment after the Task 5 escalation: the import cycle (this overrides everything below it)

`runstore`'s adapters already import the run models from `unlit.modules.runs.contract` (`Run`, `StoryRun`, `SubtaskRun`,
`PhaseRun`, `Attempt`, `RunConfig`). An adapter of `runs` that imports `unlit.modules.runstore.contract` therefore makes
`xarch check --strict` report the `cycles` guard (`modules/runs and modules/runstore import each other in a cycle`).
Do not loosen the guard, do not move the run models, do not copy them.

**Decision (D8).** The two adapters that wrap `RunstoreController` (`RunstoreRunRecords`, `RunstoreOutboxRecords`) live in
`unlit/bootstrap/`, not in `unlit/modules/runs/adapters/`: the profile's litmus for `bootstrap/` says it is where "one
module's controller is wrapped in another's adapter", and a wrap that would close a cycle between two modules has no
other legal home. Read every "unlit/modules/runs/adapters/runstore_run_records.py" and
"unlit/modules/runs/adapters/runstore_outbox_records.py" in this plan as "unlit/bootstrap/runstore_run_records.py" and
"unlit/bootstrap/runstore_outbox_records.py". They import `runs`' ports and domain types and `runstore`'s contract; neither
module imports them. Everything else of Tasks 5 and 6 (the behaviour, the error translation, `RunCheckpoint.saved_at` and
`floor`, the runstore use cases of Tasks 1-4, which stay as written) is unchanged. The other five adapters of Part B wrap
`board`, `harness` and `workflow`, which do not import `runs`, so they stay in `runs/adapters/`.

**Tests.** `bootstrap/` has no tier of its own. For each of the two adapters ask `uv run xarch where` which tier its tests
fall in and put them where the profile allows: first choice, an acceptance test through `build_app` with the real
`RunstoreController` over a temporary data folder (it proves the lost-lease, refusal and error translations end to end);
a unit test with a fake controller only where `xarch where` allows it. If neither is possible, stop and escalate with the
exact `xarch` message; never edit the profile. The dead-code guard follows the move: the two adapters are called from
Task 12's `_runs`, so commit them with Task 12 as the guard section above says.

## 0. Size: read this first

The card reads as "wire two controllers into `app.py`". It is not. What the code holds today (checked on this branch):

- `unlit/modules/runs/adapters/` holds two adapters (`GrafoGraphRunner`, `ProfileRunSettings`). Seven ports of `runs`
  have no adapter: `RunRecords` (22 methods: leases, heartbeat, claims, control, rows, checkpoints, reads),
  `OutboxRecords`, `RunsBoard`, `RunDetacher`, `IsolationProbe`, `SubtaskWalker`, `WorkflowSteps`.
- `runstore`'s contract has twelve use cases, all reads plus `RecordPhase`, `RecordSubtask`, `SaveCheckpoint`,
  `RequestControl`. It has no use case to hold a run (lease, claims, heartbeat, the journal of the held run), to record a
  run, story or attempt row, to read a run, a recorded run or a checkpoint, to find a live claim or lease, or to use the
  outbox. The machinery exists below the contract (`DbRunStore`, `Lease`, `LiveControl`, `StoreRunJournal`, `DbOutbox`,
  `DbCheckpoints` in `runstore/adapters/`), but `runs` may reach it only through the contract (M:62-66; card rules).
  `RunstoreController`'s journal is `JournalService(ClosedRunJournal())` today: every phase a walk records raises
  `NoRunOpenError`.
- `workflow` has no adapter for `RecordedRuns`, `PhaseJournal` or `RepositoryLock`, and publishes no workflow digest,
  which `MilestoneEngineService` (`digests`) and `TaskResumeService` (`task_digest`) need.

- Earlier cards of this milestone deferred about 27 Findings and 7 `left` map rows to this card (`grep -rn 67fd98f3
  docs/project/engine-test-map/`; §7), mostly proofs over real rows that only the `RunRecords` adapter can give.

So the card is about a dozen use cases in `runstore`, ten adapters, two compositions, five command registrations, the
acceptance tests, one scenario and some 34 map entries. That is far beyond M:178-180 ("each one slice an agent can plan, implement and gate in
under thirty minutes"). **Recommendation: split the card along the parts of §4**, one card per part, in the order given;
each part ends with all three gates green on its own. Parts A and B must land together or B first within one card where
a new `runstore` use case would otherwise have no caller (see §3, D3). If the card is not split, the plan follows the
same parts as its tasks, in the same order.

## 1. What this card delivers

1. **`unlit run`, `resume`, `pause`, `cancel`, `reset` work through the real program** (and as `un`, already declared
   in `pyproject.toml` `[project.scripts]`): `App` gains `workflow: WorkflowController` and `runs: RunsController`,
   built in `build_app`, and `_cli()` registers the five commands (M:89-91, M:191).
2. **The four debts of milestone 4** (M:110-119; `docs/project/engine-test-map/README.md`, section "Milestone 4: left
   for the composition root, milestone 5"):
   1. `cancelled=ThreadBridge.cancelled` given to both `AgentRunnerService` and `StepRunnerService`;
   2. `CheckpointService` and the agent runner given the same `RecordedRuns` adapter;
   3. `WalkService` built with the `RepoDocReader` adapter, `LocalRepoDocReader` (already written; the rest of `am`'s
      `prompt.py` is already brought over: `test_prompt.md` Finding 1 says so; nothing more of `prompt.py` is owed);
   4. the adapters `HarnessRepositoryLock` (`RepositoryLock` over `harness`'s `HoldProjectLock`), `RunstoreRecordedRuns`
      (`RecordedRuns`), and the `PhaseJournal` adapter.
3. **The use cases those adapters need**, added to `runstore`'s and `workflow`'s contracts (§4 A, C).
4. **The adapters of `runs`** (§4 B).
5. **Tests that build the real controllers** for every wiring (§6), and one card run end to end through the real
   composition with the scripted stand-in `tests/scenario/fake_claude.py`, as a new scenario-tier file.
6. **Docs**: each closed README entry's closing becomes `Closed by card 03.5.8.6`; `test_detach.md` Finding 3 and its
   README entry are closed; the map rows of §7; a deviation section for any deviation made.

Out of scope:

- The replay of the 70 recordings and its subject abstraction: story S9 (M:137-167, M:192). This card's scenario file
  runs one card; it does not compare with a recording.
- The milestone's report and the done-when list: story S10 (M:193).
- Changing any run service's behaviour. Services of `runs` and `workflow` are used as built; a defect found while wiring
  is fixed under the standing rule, with a failing test first and a deviation section.
- The carried attempt declined in a narrow window (M:121-122): left to the replay, unless the scenario of this card
  reaches it.

## 2. Inherited constraints

- The composition root `unlit/bootstrap/app.py` is the only place modules meet their adapters (M:89-91). Modules reach
  each other only through a port of their own with an adapter over the other module's controller and `contract/`
  (M:61-78; P §6 "An arrow means...").
- A use case missing from another module's contract is added there as a small change with its own test, said in the map
  (card rules; M:68-70).
- A port lands in the card whose own code first uses it (M:79-80). Every port this card implements already has users.
- `runs` reaches git only through `workflow` (M:210-211, Call 2); the board through its own port `RunsBoard` (M:71-73,
  Call 3); the profile through `RunSettings` (M:74-75, Call 4).
- The engine speaks as `unlit` (P §5; M:95-97): `unlit-key:`, `UNLIT_RUN_ID`, `UNLIT_CARD_ID`, `UNLIT_VERIFY_JSON`.
- The event line, the envelope `{"ok": true, "data"}` / `{"ok": false, "error": {"type", "message"}}` and the exit
  codes 0, 1, 3 are frozen (card rules; M:171-174). The rendering is already in `unlit/cli/commands/*.py` and
  `unlit/cli/terminal.py` (S5 §4.3-§4.5).
- `run` reads the profile once at start from `--repo-dir`; `resume` uses the recorded settings; `pause`, `cancel`,
  `reset` read no settings (M:99-104). Already implemented in the services; the wiring must not add a profile read.
- Tests: each in its folder's tier and shape; no private names; nothing skipped; no wall-clock assertion (wait on an
  event, a pipe, a file, or `wait_until` of `tests/modules/runstore/wait.py`) (M:124-132; `CLAUDE.md` "The audit").
- `tests/scenario/` is frozen: this card adds one new file there and edits nothing (M:147-151, M:215).
- No `#` comments in `unlit/` or `tests/`; docstrings state the contract only.
- `grafo` only in `runs/adapters/`; `pygents` not in `runs` (M:76-78).
- Gates: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`; the scenario file runs separately
  (`timeout 900 uv run pytest tests/scenario/<new file> -q`).

## 3. Decisions that shape the card

- **D1. A held run opens the runstore journal.** `runs` holds a run through `RunRecords.hold` (or `adopt`); inside that
  block every walk of the run writes its phases, subtasks, attempts and checkpoints through `workflow`'s journal
  adapters to `runstore`'s `RecordPhase` / `RecordSubtask` / `SaveCheckpoint` / the new `RecordAttempt`. So `runstore`'s
  "journal of the run this process holds" must be the held run's while the hold is open, and closed (`NoRunOpenError`)
  outside it. The hold use case owns that switch; no other path opens the journal. The writes stay fenced by the hold's
  lease token and go through the store's single writer (P §6, `runstore` row: "the single writer thread, the lease fence
  and savepoint batching are carried as they are").
- **D2. `RunRecords` is bound to one repository by `locate`.** Its reads and writes are "that repository's"
  (`run_records.py`, `locate`). The adapter is built once in bootstrap; the repository it serves is the one the command
  names (`--repo-dir`), passed on every `runstore` command the adapter sends. One process serves one command, so one
  repository; the adapter refuses a write before any repository is known with `RecordsRefusedError` (kind
  `RepoDirError`).
- **D3. New `runstore` use cases land with their caller.** Every use case added to `runstore` in part A has its caller
  (the `runs` adapter of part B) in the same card. If the card is split, part A's use cases and the adapter methods that
  call them go in the same card; the split is then A+B1 (records), A+B2 (outbox), and B3 (the adapters over `board`,
  `harness`, `workflow`).
- **D4. Errors cross a module boundary as result variants.** Each new controller method answers a variant per refusal
  (the pattern of `hold_project_lock`, `record_phase`); the adapter turns each variant back into the port's documented
  error (`LeaseHeldError`, `ClaimHeldError`, `RecordsRefusedError`, `ControlRefusedError`, `JournalBusy`,
  `RepositoryLockTimeoutError`, `RecordedRunUnreadable`). `LeaseLostError` raised under a run reaches the runs controller
  untranslated, as S5 §1 left to this card (S5 l. 38-39).
- **D5. Workflow digests are a `workflow` use case.** `DescribeWorkflows` answers each declared workflow's name and
  current digest (from `DeclaredWorkflowsService`); `runs`' composition reads it once, not at `build_app` but inside the factory closures that build
  `MilestoneEngineService` and `TaskResumeService` (so `_runs` builds those two services lazily, per command), and
  hands `digests` / `task_digest` to them. Building the app must not fail when the declared workflows cannot be
  compiled: a failure there is the run's refusal (its envelope), not a crash of `unlit status`.
- **D6. The debt proofs are acceptance tests over `build_app`.** `xarch where` puts `tests/acceptance/` in the tier that
  "may touch the app built by `bootstrap/`" and may not import fakes; `tests/acceptance/test_workflow_board.py` already
  proves a wiring that way (calling `app.workflow_board` through `build_app`). A wiring proof builds the app with
  `build_app(Settings.from_env({"XDG_DATA_HOME": str(tmp_path)}))`, then drives `app.workflow` / `app.runs` /
  `app.harness` / `app.runstore` and asserts what is observable from outside. `tests/bootstrap/` lies in no tier and is
  not used.
- **D7. The end-to-end run is a scenario test** in a new file `tests/scenario/test_bootstrap_card_run.py` (scenario
  tier per `xarch where`: "a whole run works through the real wiring, over real git and the real board, with a scripted
  stand-in for the agent"). It imports `tests/scenario/sandbox.py`, `drive.py`, `fake_claude.py` helpers as they are, and
  drives `uv run unlit ...` in place of `am`. The name avoids `test_replay_*`, which S9 owns (M:150-152).

## 4. Observable behaviour, by part

### Part A — `runstore`: the held run, its rows, its reads, its outbox

New commands in `unlit/modules/runstore/contract/commands.py`, results in `contract/results.py`, methods on
`RunstoreController`, each a thin call to a service over the existing adapters (`DbRunStore`, `Lease`, `LiveControl`,
`StoreRunJournal`, `DbOutbox`, `DbCheckpoints`, `DbLeases`). Every command names its repository (`repo_dir: Path`). The
behaviour of each is the behaviour of the `RunRecords` / `OutboxRecords` method of the same meaning (the port docstrings
in `unlit/modules/runs/application/ports/run_records.py` and `outbox_records.py` are the specification; the fakes
`tests/fakes/fake_run_records.py` and `fake_outbox_records.py` are their executable form):

| Use case | Behaviour | Refusals (variants) |
|---|---|---|
| `HoldRun(repo_dir, run_id, claims)` | answers a held context; entering takes the lease and the claims in order, starts the heartbeat, and opens the journal of the held run (D1); exit releases claims then lease then closes, unless handed off | `LeaseHeld(holder)`, `ClaimHeld(holder)`, `RecordsRefused(kind, message)`; nothing written or held |
| `HandOffRun(token)` | inside a hold: exit releases nothing, heartbeat stops | — |
| `AdoptRun(repo_dir, run_id, token)` | held context over an existing lease, no new claim; journal open as for `HoldRun` | `LeaseNotHeld(kind, message)` |
| `SetLeaseHolder(repo_dir, run_id, token, pid)` | records `pid` on this host | errors propagate |
| `ReleaseHandedOff(repo_dir, run_id, token)` | releases claims then lease; lease released even when claims raise | errors propagate |
| `ShowTakeover(token)` | the displaced holder, or none | — |
| `ApplyControls(token, stop)` | runs work while applying control requests (sync and async forms), per `controlled` / `controlled_async` | work's error propagates |
| `RecordRun`, `RecordStory`, `RecordSubtaskRow`, `RecordAttempt` | insert or update the row inside the held run | `RecordRefused(kind, message)`, `NoRunOpen` outside a hold |
| `LoadRun(repo_dir, run_id)` | the run with stories, subtasks, phases, attempts, or none (another project's run is none) | `RecordsRefused` |
| `ReadRecordedRun(repo_dir, run_id)` | the run as its events last recorded it, never a projection | `RecordedRunUnreadable(reason="<class>: <text>")`, a run with no events included |
| `LatestCheckpoint`, `LatestTurnCheckpoint`, `LatestOpenCheckpoint`, `CheckpointCards` | per the port docstrings | `RecordsRefused` |
| `FindLiveClaim(repo_dir, keys, excluding)`, `ShowLiveLease(repo_dir, run_id)` | read only; never creates the project | `RecordsRefused` |
| `LocateRepo(repo_dir)` | `~` expanded, absolute, symlinks followed | `RecordsRefused("RepoDirError", "--repo-dir '<repo_dir>' is not a directory (resolved to <absolute>)")` |
| `EnqueueComment`, `PendingComments`, `MarkCommentPosted`, `RecordCommentFailure` | per `outbox_records.py` | `RecordsRefused` |

The names above are the spec's; the planner may rename to the contract's existing style, keeping one command per
behaviour. `RequestControl` exists and is reused. The journal written by `RecordPhase` / `RecordSubtask` /
`SaveCheckpoint` / `RecordAttempt` inside a hold lands in the held run's rows and events; outside a hold each still
answers the `NoRunOpenError` variant (today's behaviour, unchanged).

### Part B — the adapters of `runs` (`unlit/modules/runs/adapters/`)

Each declares a private `Protocol` for the little it calls of the controller it wraps, sends that controller's contract
commands, and turns each result variant into the port's answer or documented error (the pattern of
`workflow/adapters/board_module_board.py` and `runstore_journal.py`):

| Adapter | Port | Over |
|---|---|---|
| `RunstoreRunRecords` | `RunRecords` | `RunstoreController` (part A); bound to the repository of `locate` (D2) |
| `RunstoreOutboxRecords` | `OutboxRecords` | `RunstoreController` (part A) |
| `BoardModuleRunsBoard` | `RunsBoard` | `BoardController` and `HarnessController` (the write lock), as `BoardModuleBoard` does |
| `HarnessRunDetacher` | `RunDetacher` | `HarnessController`'s `OpenRunLog`, `OpenBoardLog`, `WriteReport`, `Detach` |
| `HarnessIsolationProbe` | `IsolationProbe` | `HarnessController`'s isolation use case |
| `WorkflowSubtaskWalker` | `SubtaskWalker` | `WorkflowController.walk_subtask` (`workflow="task"` / `"integrate"`) |
| `WorkflowControllerSteps` | `WorkflowSteps` | `WorkflowController`'s `run_git`, `check_ref`, `refresh_repository`, `ensure_worktree`, `merge_tip`, `measure_merge`, `verify_suite`, `set_card_status` |

`SubtaskDriver` is served by `SubtaskDriveService` over the walker; no adapter. `RunSettings` is served by the existing
`ProfileRunSettings`; `GraphRunner` by `GrafoGraphRunner`.

`FakeBoardPort` serves `RunsBoard` through a thin conformance test (M:71-73, Call 3) if one does not already exist.

### Part C — `workflow`: the three adapters and the digests

- `HarnessRepositoryLock` (`RepositoryLock`): `held(repo)` sends `HoldProjectLock(Path(repo), "git")`; `LockHeld` →
  enter the lock for the block; `LockTimedOut(path, timeout)` → `RepositoryLockTimeoutError`, nothing held; `LockRefused`
  → the port's documented error, nothing held. One lock per repository across spellings, threads and processes (the
  port's docstring), which the harness lock already guarantees.
- `RunstoreRecordedRuns` (`RecordedRuns`): `read(run_id)` → `ReadRecordedRun`; the unreadable variant →
  `RecordedRunUnreadable(reason)`. The repository is the walk's (the adapter is built per walk from `RunPlace`, or bound
  as D2; the planner picks one and states it).
- The `PhaseJournal` adapter: `record_phase` reuses `RunstoreJournal`'s `RecordPhase`; `record_attempt` sends
  `RecordAttempt`. A busy refusal → `JournalBusy`; others propagate as `RunstoreJournal._settle` does. Extending
  `RunstoreJournal` to implement `PhaseJournal` too is acceptable and preferred over a second class.
- `DescribeWorkflows` (D5) in `workflow`'s contract and controller, with an integration test.

### Part D — the composition (`unlit/bootstrap/app.py`)

- `_workflow(...) -> WorkflowController`, in the style of `_runstore` / `_harness`, building the shape that
  `tests/modules/workflow/walk_rig.py` builds with fakes, with real adapters: `GitCli`, `DiskFiles`,
  `SubprocessCommandRunner`, `SystemSleeper`, `TempScratch`, `PackagedRoleFiles`, `LocalDispatchFiles`,
  `LocalSuiteLogs`, `HarnessLauncher`, `PygentsEngine`, `WorkflowCompiler`, `BoardModuleBoard` (the existing
  `workflow_board`), `RunstoreJournal`, `CheckpointHooks`, and the three adapters of part C. The four debts:
  - `AgentRunnerService(..., cancelled=ThreadBridge.cancelled, recorded=<R>)` and
    `StepRunnerService(..., cancelled=ThreadBridge.cancelled)`;
  - `CheckpointService(..., recorded=<R>)`, `<R>` the very same `RecordedRuns` object the agent runner gets;
  - `WalkService(..., repo_docs=LocalRepoDocReader(...))`;
  - `HarnessRepositoryLock` wherever the walk rig passes a `RepositoryLock`.
- `_runs(...) -> RunsController`, building every service of `runs/application/services/` the controller's constructor
  needs, with the adapters of part B and the factories (`DriverFactory`, `RecorderFactory`, `PosterFactory`,
  `SuperviseFactory`, `IntegrationFactory`) as closures over them, `AgentPhases` from the declared `task` workflow, the
  digests of D5, `SystemClock`.
- `App` gains `workflow` and `runs`; `_cli()` registers `run`, `resume`, `pause`, `cancel`, `reset` through each
  command module's `register`. `unlit/cli/dependencies.py` `runs_controller` then resolves.
- Building the app does no I/O beyond what it does today: no store opened, no profile read, no workflow compiled at
  build (`unlit --help` and `unlit status` stay as fast and as side-effect-free as now).

### Part E — the commands through the real program

- `unlit run`, `resume`, `pause`, `cancel`, `reset` appear in `unlit --help` and `un --help`.
- Each refusal that needs no agent answers its frozen envelope and exit code through the real wiring, for example:
  `unlit pause <unknown run>` → `{"ok": false, "error": {"type": "UnknownRunError", ...}}`, exit 3; `unlit reset` of a
  run whose lease is live → its refusal envelope; `unlit run --card <id>` with no `--verify` and no profile
  `verify.commands` and no `--allow-no-verification` → the refusal envelope (M:103-104); `unlit run --dry-run --story`
  over a seeded board → `RunPreviewed` payload, exit 0, nothing written to the store. The exact `type` strings are those
  of `HANDLED` in `unlit/cli/` (S5 §4.4).

### Part F — one card end to end

In `tmp_path`: a git repository with an initial commit and a `unlit.toml` naming one cheap verify command; a board
project with one milestone, one story and one subtask card, seeded through `unlit` commands; `fake_claude.py` first on
`PATH` as the sandbox puts it, scripted to pass every phase. `uv run unlit run --card <subtask> --repo-dir <repo>
--verify <cmd>` exits 0 with an ok envelope; afterwards: `unlit status <run>` shows the subtask done; `unlit events
<run>` shows the run's phases in order with the frozen event line; the board card's status is the done status the
workflow rolls up; the repository holds the subtask's branch with the agent's commit. No time budget is asserted;
waits are on the child's exit.

## 5. Error paths, end to end

- A walk inside a hold whose lease is lost mid-run: `LeaseLostError` reaches `RunsController` untranslated and renders
  as its envelope (S5 §4.9); the adapter does not swallow it.
- A cancelled walk (`pause`/`cancel` delivered at a phase boundary, or the thread bridge's cancel): the runners see
  `ThreadBridge.cancelled()` and open no folder, launch nothing, write nothing (debt 1).
- A relaunched run that dies twice: the floor names the relaunch when the earlier run recorded no `ok` attempt
  (debt 2; `engine-deviations.md#a-phase-finished-in-a-relaunch-is-adopted-from-the-relaunch`).
- A repository's git lock held by another `unlit` process: the step waits, then `RepositoryLockTimeoutError` as the
  workflow already maps it (debt 4).
- A record write outside a hold: `NoRunOpenError`'s variant, unchanged.
- `--repo-dir` naming no folder: `RecordsRefused` with `RepoDirError` and the store's message.

## 6. Tests

| Test | Tier (and why) | Proves |
|---|---|---|
| `tests/modules/runstore/application/test_controller_*.py` (one table per new use case; extend existing files where one fits) | integration: drives `RunstoreController` built in the test (`xarch where` gives integration for `tests/modules/runstore/application/`) | each use case of part A, one row per result variant |
| `tests/modules/runstore/adapters/test_*` for any adapter changed to serve part A | unit (adapters mirror) | the changed adapter alone |
| `tests/modules/runs/adapters/test_runstore_run_records.py`, `test_runstore_outbox_records.py`, `test_board_module_runs_board.py`, `test_harness_run_detacher.py`, `test_harness_isolation_probe.py`, `test_workflow_subtask_walker.py`, `test_workflow_controller_steps.py` | unit (adapters mirror; may import contracts, not fakes): a stub controller answers each variant | each command sent and each variant translated to the port's answer or error |
| `tests/modules/workflow/adapters/test_harness_repository_lock.py`, `test_runstore_recorded_runs.py`, the journal's `record_attempt` rows in `test_runstore_journal.py` | unit | part C translations |
| `tests/modules/workflow/application/test_controller_describe_workflows.py` (or the controller's existing test file) | integration | `DescribeWorkflows` |
| `tests/acceptance/test_composition.py` | acceptance (D6) | debt 1: a walk cancelled through the thread bridge writes no attempt folder and launches nothing; debt 2: the checkpoint floor and the agent runner read through the same `RecordedRuns` (a relaunch's floor names the relaunch); debt 3: a walk's binding carries `repo_documents` read from the repository's `CLAUDE.md`; debt 4: `HarnessRepositoryLock` contends with a second process holding `harness`'s `git` lock (subprocess holder, as `test_workflow_board.py` does); `test_detach.md` Finding 3: a detach through `app.runs` reaches `runstore`'s run folder |
| `tests/acceptance/test_run.py` (and `test_pause.py`, `test_cancel.py`, `test_reset.py`, `test_resume.py` where cases are many) | acceptance | part E: one command in, envelope and exit code out, through `build_app` |
| `tests/scenario/test_bootstrap_card_run.py` | scenario (D7) | part F |
| `tests/architecture/` meta-tests | gate | map rows, findings, no wall clock: unchanged and green |

Each debt test fails against today's `app.py` (no `app.workflow`) and passes after part D. A debt test asserts what a
caller sees (files, launches, rows, events), never a private attribute of a service.

## 7. Docs

- `docs/project/engine-test-map/README.md`, section "Milestone 4: left for the composition root, milestone 5": each of
  the four bullets ends `Closed by card 03.5.8.6` in place of `Milestone 5.`, naming the test of §6 that proves it.
- `docs/project/engine-test-map/test_detach.md` Finding 3 and its README entry (README l. ~865): `Closed by card
  03.5.8.6`, naming its test.
- `docs/project/engine-test-map/test_cli.md`: the write-command rows S5 left for "the acceptance tests of `unlit run`
  through the real wiring" (S5 l. 34-36) name the tests of part E; `test_cli.md` Finding 51 (commands registered only in
  `tests/cli/conftest.py`) is closed.
- **Every Findings entry and every `left` row that names card `67fd98f3`** (found with
  `grep -rn 67fd98f3 docs/project/engine-test-map/`: on this branch about 14 Findings of `test_cli.md`, 11 of
  `test_orchestrate.md`, 1 of `test_runs.md`, 1 of `test_detach.md`, and the `left` rows of `test_cli.md` l. 832-833,
  1018, 1066 and `test_orchestrate.md` l. 397, 399, 506) is settled by this card: a Finding's closing names the test of
  §6 that now proves it (adapter unit test, acceptance or scenario test), and a `left` row becomes `reshaped` or `added`
  with that test. Most of them are proved by the adapter tests of part B (liveness and own-run exclusion over real rows,
  `controlled`'s token filter, the walker's recorded launcher and default timeout) and the acceptance tests of part E.
  An entry this card cannot prove is re-pointed with its reason to the card that will (an S9 replay card), never left
  naming `67fd98f3`. The meta-test `test_findings_name_their_closing.py` must stay green.
- Every new `runstore` / `workflow` use case is said in the map of the module it was added to ("added for card
  03.5.8.6, its caller `<adapter>`").
- `docs/project/engine-deviations.md`: a section for each deviation from `am` made here, in the file's style (`am`,
  `unlit`, differs from, the commit, what the replay expects). None is planned.

## 8. Hand-off to the planner

- Order: A → B → C → D → E → F → docs. Within A, the hold (with the journal switch, D1) first, then rows, reads, outbox.
- Before creating each file, run `uv run xarch where <path>`; the tiers in §6 were checked for the paths named there.
- Read `tests/modules/workflow/walk_rig.py` and `tests/modules/workflow/application/helpers.py` for the shape of the
  workflow composition; copy the shape, not the fakes.
- Read each `runs` service's `__init__` for its exact arguments (listed in the exploration: `card_run_service`,
  `lane_service`, `milestone_engine_service`, `resume_service`, `run_flags_service`, `task_resume_service`, ...).
- Run the scenario file explicitly with `timeout`; never `pkill` by pattern.
- If the dead-code guard refuses a use case or adapter because its caller is in a later part, merge those parts into one
  task; do not add a placeholder caller.
- If the size makes a part impossible inside the card's time, stop after the last green part and say which parts
  remain; do not leave a part half-wired.

---

# 03.5.8.6 bootstrap: the composition root and the debts of milestone 4 — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or
> superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** `unlit run`, `resume`, `pause`, `cancel` and `reset` work through the real program: `runstore` gains the
held-run, read and outbox use cases, `runs` and `workflow` gain the adapters over them, and `unlit/bootstrap/app.py`
composes `WorkflowController` and `RunsController` with the four debts of milestone 4 paid.

**Architecture:** Part A adds two ports to `runstore` (`RunHolds`, `RunReads`), each served by one adapter over the
existing `DbRunStore` / `Lease` / `LiveControl` / `DbLeases` / `DbCheckpoints` / `DbOutbox` machinery, two services and
one contract command per behaviour; the adapter that holds runs is also the `RunJournal`, so the journal is open exactly
while a hold is (D1). Parts B and C are adapters that send contract commands and translate each result variant into the
port's answer or documented error. Part D composes everything in `app.py`; parts E and F prove it through the command
line and through one scripted card run.

**Tech Stack:** Python 3.12+, Typer, pydantic, SQLite (`unlit/infra/sql`), `pytest`, `xarch`, `ruff`, `uv`.

**Spec:** `docs/superpowers/specs/03-5-8-6-bootstrap-the-67fd98f3.md`, prepended in full above this plan.

## Global Constraints

- Gates on every task: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`; all three green before each
  commit.
- The scenario file runs on its own: `timeout 900 uv run pytest tests/scenario/test_bootstrap_card_run.py -q`.
- No `#` comments in `unlit/` or `tests/`; tool directives (`# noqa`, `# type: ignore`, `# pragma:`) stay.
- Docstrings state the contract only: what a caller can rely on; no history, no implementation, no comparison with `am`.
- `tests/scenario/` is frozen: this card adds exactly one new file there, `tests/scenario/test_bootstrap_card_run.py`,
  and edits nothing else in that folder.
- The pinned `am` checkout `/home/mtts/Code/agent-manager-pin` is read, never edited.
- Never loosen the profile, a guard, a gate or an existing test. Never edit `tests/architecture/test_rules.py`.
- Run `uv run xarch where <path>` before creating each file; the tiers named below were checked for these paths.
- A use case's test is one Given/When/Then table, one row per `Result` variant, each row with an `id`.
- Adapter tests (`tests/modules/*/adapters/`) are unit tier: they may import contracts, never `tests/fakes/`; a stub
  controller is a small class in the test file.
- Acceptance tests (`tests/acceptance/`) build the app with `build_app(Settings.from_env({"XDG_DATA_HOME": ...}))` and may
  not import fakes, any module's `contract/` or `domain/`, or `tests/modules/` helpers (`xarch check --strict` refuses
  each: "test code: from tests/acceptance/ only"; checked). A proof that must send a controller command runs it in a
  child `python -c` script (the `_HOLDER` shape of `tests/acceptance/test_workflow_board.py`) and the test asserts what
  the child prints; the test file itself imports only `unlit.bootstrap`, the standard library, `pytest` and `typer`. A
  wait is on a pipe, a FIFO, a thread join or `communicate(timeout=HANG_GUARD)`, never `wait_until`. The same import rule
  holds for the scenario file (Task 14).
- No test outside `tests/scenario/` asserts on the wall clock; waits use `wait_until` of `tests/modules/runstore/wait.py`,
  an event, a pipe, or a file.
- The engine speaks as `unlit`: `unlit-key:`, `UNLIT_RUN_ID`, `UNLIT_CARD_ID`, `UNLIT_VERIFY_JSON`.
- The envelope `{"ok": true, "data"}` / `{"ok": false, "error": {"type", "message"}}` and the exit codes 0, 1, 3 are
  frozen (`unlit/cli/terminal.py`: `EXIT_ERROR = 3`, `EXIT_ESCALATED = 1`).
- `run` reads the profile once from `--repo-dir`; `resume` uses the recorded settings; `pause`, `cancel`, `reset` read
  no settings. The wiring adds no profile read.
- `grafo` only in `runs/adapters/`; `pygents` not in `runs`.
- Building the app does no I/O beyond what it does today: no store opened, no profile read, no workflow compiled.
- Never run `pkill` by pattern; stop a stuck test with `timeout`.
- A deviation from `am` gets a section in `docs/project/engine-deviations.md`; none is planned.

## Review Focus

1. **A comment queued outside a hold.** `RunstoreOutboxRecords.enqueue_comment` writes through the held run's store
   (the outbox rows are fenced by the run's lease). A caller that enqueues with no hold open gets
   `RecordsRefusedError("NoRunOpenError", ...)`, never a silent drop. Pinned by
   `test_an_outbox_write_outside_a_hold_is_refused_with_nothing_written` (Task 4) and by the scenario run (Task 14),
   whose run-end comment is queued and posted under the lease.
2. **A `--repo-dir` that names a symlink, `~` or a trailing `..`.** `LocateRepo` answers the real folder, and a hold
   taken after it lands under the same `projects` row as `unlit status --repo-dir <same spelling>` reads. Pinned by
   `test_spellings_of_one_repository_share_one_project_row` (Task 1).
3. **A walk whose hold is lost mid-run.** `LeaseLostError` (a `BaseException`) from a fenced write crosses the runstore
   controller, the `runs` adapter and `RunsController` untouched, and `unlit run` renders it as the `LeaseLostError`
   envelope. Pinned by `test_a_lost_lease_crosses_the_records_adapter_untouched` (Task 5).
4. **The git lock and the board lock on one thread.** `HoldProjectLock` refuses a second, different project lock on the
   same thread (`LockRefused`). A step that takes the `git` lock must never run a board write inside it. Pinned by
   `test_a_refused_lock_is_a_lock_timeout_with_nothing_held` (Task 10) for the translation, and by the scenario run
   (Task 14), whose `worktree`, `mark_in_progress` and `mark_done` steps run in one walk.
5. **A process that holds no run and is asked to record.** Every journal write outside a hold still answers the
   `NoRunOpenError` variant, before and after a hold opened and closed in the same process. Pinned by
   `test_the_journal_is_closed_again_after_the_hold_ends` (Task 1).

---

## File structure

Part A, `runstore` (A1 hold, A2 reads, A3 outbox):

| File | Responsibility |
|---|---|
| `unlit/modules/runstore/domain/published.py` (modify) | `HolderEntry`, `ClaimEntry`, `SavedEntry`, `QueuedEntry`: values the new results hand out |
| `unlit/modules/runstore/application/ports/run_holds.py` (create) | `RunHolds`: hold, adopt, release, hand off, controls, the held run's writes and checkpoint reads, outbox writes |
| `unlit/modules/runstore/application/ports/run_reads.py` (create) | `RunReads`: reads of any run of a repository's project, the recorded run, live claims and leases, pending comments |
| `unlit/modules/runstore/adapters/db_run_holds.py` (create) | `DbRunHolds`: `RunHolds` and `RunJournal` over `DbRunStore`, `Lease`, `LiveControl` |
| `unlit/modules/runstore/adapters/db_run_reads.py` (create) | `DbRunReads`: `RunReads` over `RunsDatabase.reading()` and the row readers |
| `unlit/modules/runstore/application/services/hold_service.py` (create) | `HoldService`: locates the repository, then holds |
| `unlit/modules/runstore/application/services/record_read_service.py` (create) | `RecordReadService`: located, liveness-judged reads |
| `unlit/modules/runstore/contract/commands.py`, `results.py`, `__init__.py` (modify) | one command per behaviour, one result union per command |
| `unlit/modules/runstore/application/controller.py` (modify) | the new methods, each a variant per refusal |

Part B, `runs` (`unlit/modules/runs/adapters/`): `runstore_run_records.py`, `runstore_outbox_records.py`,
`workflow_subtask_walker.py`, `workflow_controller_steps.py`, `board_module_runs_board.py`, `harness_run_detacher.py`,
`harness_isolation_probe.py`; `unlit/modules/runs/domain/resume.py` (modify: `RunCheckpoint` gains `saved_at` and
`floor`).

Part C, `workflow`: `unlit/modules/workflow/adapters/harness_repository_lock.py`,
`unlit/modules/workflow/adapters/runstore_recorded_runs.py` (create); `runstore_journal.py` (modify: `record_attempt`);
`contract/commands.py`, `contract/results.py`, `contract/__init__.py`, `application/controller.py` (modify:
`DescribeWorkflows`).

Part D: `unlit/bootstrap/app.py` (modify). Part E: `tests/acceptance/test_composition.py`,
`tests/acceptance/test_engine_commands.py` (create). Part F: `tests/scenario/test_bootstrap_card_run.py` (create).
Docs: `docs/project/engine-test-map/README.md`, `test_cli.md`, `test_orchestrate.md`, `test_runs.md`, `test_detach.md`,
`docs/project/engine-test-map/` map of `runstore` and `workflow` (modify).

### The dead-code guard

Every use case of part A is called by an adapter of part B within this card (D3). If `uv run xarch check --strict`
refuses a controller method, a port method or an adapter of tasks 1-4 because its caller lands in task 5 or 6, do not
add a placeholder caller: implement task 5 (or 6) before committing, and commit those tasks together under the later
task's message. The same holds for the adapters of tasks 5-11 and their caller, `app.py`, in task 12.

---
### Task 1: `runstore` — the held run: values, the `RunHolds` port and `DbRunHolds`

Part A1 (D1). One adapter holds runs: entering a hold opens a `DbRunStore` for `(repository, run)`, enters a `Lease`
with the claims, and from then on the adapter's `RunJournal` methods write into that store. Leaving releases claims,
lease, then closes the store, unless the hold was handed off. Outside every hold the journal raises `NoRunOpenError`.

**Files:**
- Modify: `unlit/modules/runstore/domain/published.py` (append four values)
- Create: `unlit/modules/runstore/application/ports/run_holds.py`
- Create: `unlit/modules/runstore/adapters/db_run_holds.py`
- Test: `tests/modules/runstore/adapters/test_db_run_holds.py` (unit tier: `uv run xarch where` confirms)

**Interfaces:**
- Consumes: `DbRunStore.open(...)`, `Lease(store, clock=, ids=, processes=, claims=, adopt=)`, `Lease.hand_off()`,
  `Lease.displaced`, `LiveControl(store, stop, clock=).controlled(work, lease=)`, `StoreRunJournal(store)`.
- Produces:
  - `unlit.modules.runstore.domain.published`: `HolderEntry(run_id: str, pid: int, host: str, heartbeat_at: datetime)`,
    `ClaimEntry(key: str, holder: HolderEntry)`, `SavedEntry(run_id: str, card_id: str, seq: int, checkpoint:
    CheckpointEntry)`, `QueuedEntry(run_id: str, card_id: str, key: str, body: str, failed_attempts: int)`.
  - `RunHolds` (port) with `hold(root: Path, run_id: str, claims: Sequence[str]) -> str`,
    `adopt(root: Path, run_id: str, token: str) -> None`, `release(token: str, *, failed: bool) -> None`,
    `hand_off(token: str) -> None`, `took_over(token: str) -> LeaseRow | None`,
    `set_holder(root: Path, run_id: str, token: str, pid: int) -> None`,
    `release_handed_off(root: Path, run_id: str, token: str) -> None`,
    `controlled(token: str, work: Callable[[], T], stop: StopSignal) -> T`,
    `async controlled_async(token: str, work: Awaitable[T], stop: StopSignal) -> T`,
    `record_run(run: Mapping[str, Any])`, `record_story(story: Mapping[str, Any])`,
    `record_subtask_row(story_id: str, subtask: Mapping[str, Any])`,
    `record_attempt(story_id: str, card_id: str, phase_name: str, attempt: Mapping[str, Any])`,
    `latest_checkpoint(card_id: str, *, turn_only: bool) -> Checkpoint | None`.
  - `DbRunHolds(*, client, database, projects, leases, events, rows, checkpoints, outbox, queries, clock, ids,
    processes)`: `RunHolds` and `RunJournal`.

- [ ] **Step 1: Write the failing tests**

Create `tests/modules/runstore/adapters/test_db_run_holds.py`:

```python
import asyncio
from datetime import UTC, datetime
from pathlib import Path

import pytest

from unlit.infra.clock import SystemClock
from unlit.infra.files import LocalFiles
from unlit.infra.ids import RandomIds
from unlit.infra.processes import LocalProcesses
from unlit.infra.sql.client import SqliteClient
from unlit.kernel.stop import StopSignal
from unlit.modules.runs.contract import Run, StoryRun, SubtaskRun
from unlit.modules.runstore.adapters.db_checkpoints import DbCheckpoints
from unlit.modules.runstore.adapters.db_control_requests import DbControlRequests
from unlit.modules.runstore.adapters.db_events import DbEvents
from unlit.modules.runstore.adapters.db_leases import DbLeases
from unlit.modules.runstore.adapters.db_outbox import DbOutbox
from unlit.modules.runstore.adapters.db_projects import DbProjects
from unlit.modules.runstore.adapters.db_run_holds import DbRunHolds
from unlit.modules.runstore.adapters.db_run_rows import DbRunRows
from unlit.modules.runstore.adapters.run_queries import RunQueries
from unlit.modules.runstore.adapters.runs_database import RunsDatabase
from unlit.modules.runstore.domain.errors import ClaimHeldError, LeaseHeldError, LeaseLostError, NoRunOpenError
from unlit.modules.runstore.domain.published import CheckpointEntry, PhaseEntry, SubtaskEntry

RUN = "20261204T000000Z-aaaaaaaa"
OTHER = "20261204T000001Z-bbbbbbbb"
NOW = datetime(2026, 12, 4, 9, 0, tzinfo=UTC)
PHASE = PhaseEntry("explore", "agent", "done", NOW, NOW, None)


class World:
    """One run database under `tmp_path`, a repository folder `repo`, and the adapter under test over them."""

    def __init__(self, tmp_path: Path) -> None:
        path = tmp_path / "data" / "unlit" / "runs.db"
        self.repo = tmp_path / "repo"
        self.repo.mkdir()
        self.client = SqliteClient(path, ())
        self.database = RunsDatabase(path, RandomIds())
        self.projects = DbProjects(self.client, LocalFiles())
        self.leases = DbLeases(self.client)
        self.queries = RunQueries(self.client)
        self.holds = DbRunHolds(
            client=self.client,
            database=self.database,
            projects=self.projects,
            leases=self.leases,
            events=DbEvents(self.client),
            rows=DbRunRows(self.client),
            checkpoints=DbCheckpoints(self.client),
            outbox=DbOutbox(self.client),
            queries=self.queries,
            clock=SystemClock(),
            ids=RandomIds(),
            processes=LocalProcesses(),
        )

    def run(self, run_id: str = RUN, status: str = "started") -> dict:
        return Run(
            id=run_id, workflow="task", repo_dir=self.repo, base_branch="main", branch_prefix="m5", status=status,
            started_at=NOW,
        ).model_dump(mode="json")

    def tree(self) -> None:
        self.holds.record_run(self.run())
        self.holds.record_story(StoryRun(card_id="s1", title="Story", level=0, status="started").model_dump(mode="json"))
        self.holds.record_subtask_row(
            "s1", SubtaskRun(card_id="c1", branch="m5/c1", base_branch="main", status="started").model_dump(mode="json")
        )


@pytest.fixture
def world(tmp_path: Path) -> World:
    return World(tmp_path)


def test_a_hold_opens_the_journal_of_its_run(world: World) -> None:
    token = world.holds.hold(world.repo, RUN, ())
    world.tree()
    world.holds.record_phase("s1", "c1", PHASE)
    world.holds.release(token, failed=False)
    loaded = world.queries.load_run(RUN)
    assert loaded is not None
    assert [phase.name for phase in loaded.stories[0].subtasks[0].phases] == ["explore"]


def test_the_journal_is_closed_again_after_the_hold_ends(world: World) -> None:
    with pytest.raises(NoRunOpenError):
        world.holds.record_phase("s1", "c1", PHASE)
    token = world.holds.hold(world.repo, RUN, ())
    world.holds.release(token, failed=False)
    with pytest.raises(NoRunOpenError):
        world.holds.record_subtask("s1", SubtaskEntry("c1", "m5/c1", "main", "started", None))


def test_a_live_lease_refuses_a_second_hold_with_nothing_taken(world: World) -> None:
    token = world.holds.hold(world.repo, RUN, ())
    with pytest.raises(LeaseHeldError):
        world.holds.hold(world.repo, RUN, ())
    lease = world.leases.read_lease(RUN)
    world.holds.release(token, failed=False)
    assert (lease is not None and lease.token == token, world.leases.read_lease(RUN)) == (True, None)


def test_a_live_claim_refuses_another_runs_hold(world: World) -> None:
    token = world.holds.hold(world.repo, RUN, ("card:c1",))
    with pytest.raises(ClaimHeldError) as refused:
        world.holds.hold(world.repo, OTHER, ("card:c1",))
    world.holds.release(token, failed=False)
    assert (refused.value.key, refused.value.holder.run_id, world.leases.read_lease(OTHER)) == ("card:c1", RUN, None)


def test_release_frees_the_claims_then_the_lease(world: World) -> None:
    token = world.holds.hold(world.repo, RUN, ("card:c1", "branch:m5/c1"))
    world.holds.release(token, failed=True)
    assert (world.leases.read_lease(RUN), world.leases.held_claims(RUN, token)) == (None, [])


def test_a_handed_off_hold_releases_nothing_until_release_handed_off(world: World) -> None:
    token = world.holds.hold(world.repo, RUN, ("card:c1",))
    world.holds.hand_off(token)
    world.holds.release(token, failed=False)
    kept = world.leases.read_lease(RUN)
    world.holds.release_handed_off(world.repo, RUN, token)
    assert (kept is not None and kept.token == token, world.leases.read_lease(RUN)) == (True, None)


def test_an_adopted_lease_writes_under_its_token(world: World) -> None:
    token = world.holds.hold(world.repo, RUN, ())
    world.holds.hand_off(token)
    world.holds.release(token, failed=False)
    world.holds.adopt(world.repo, RUN, token)
    world.holds.record_run(world.run(status="done"))
    world.holds.release(token, failed=False)
    loaded = world.queries.load_run(RUN)
    assert (loaded is not None and loaded.status, world.leases.read_lease(RUN)) == ("done", None)


def test_adopting_a_lease_no_longer_held_raises_lease_lost(world: World) -> None:
    with pytest.raises(LeaseLostError):
        world.holds.adopt(world.repo, RUN, "not-the-token")
    with pytest.raises(NoRunOpenError):
        world.holds.record_phase("s1", "c1", PHASE)


def test_a_free_lease_was_taken_over_from_nobody(world: World) -> None:
    token = world.holds.hold(world.repo, RUN, ())
    displaced = world.holds.took_over(token)
    world.holds.release(token, failed=False)
    assert displaced is None


def test_set_holder_records_the_pid_on_the_handed_off_lease(world: World) -> None:
    token = world.holds.hold(world.repo, RUN, ())
    world.holds.hand_off(token)
    world.holds.release(token, failed=False)
    world.holds.set_holder(world.repo, RUN, token, 4242)
    lease = world.leases.read_lease(RUN)
    world.holds.release_handed_off(world.repo, RUN, token)
    assert lease is not None and lease.pid == 4242


def a_pause_for(world: World) -> None:
    DbControlRequests(
        client=world.client, database=world.database, projects=world.projects, queries=world.queries,
        leases=world.leases, events=DbEvents(world.client),
    ).request(RUN, "pause", world.repo, datetime.now(UTC), lambda row: True)


def test_controlled_applies_a_pending_request_and_answers_the_work(world: World) -> None:
    token = world.holds.hold(world.repo, RUN, ())
    world.tree()
    a_pause_for(world)
    stop = StopSignal()
    answer = world.holds.controlled(token, lambda: 7, stop)
    world.holds.release(token, failed=False)
    assert (answer, stop.requested) == (7, "pause")


def test_controlled_async_applies_a_pending_request_and_answers_the_work(world: World) -> None:
    token = world.holds.hold(world.repo, RUN, ())
    world.tree()
    a_pause_for(world)
    stop = StopSignal()

    async def work() -> int:
        return 8

    answer = asyncio.run(world.holds.controlled_async(token, work(), stop))
    world.holds.release(token, failed=False)
    assert (answer, stop.requested) == (8, "pause")


def test_the_latest_checkpoint_is_the_held_runs(world: World) -> None:
    token = world.holds.hold(world.repo, RUN, ())
    world.tree()
    entry = CheckpointEntry("task", "d1", "turn", {"name": "a"}, NOW, None)
    world.holds.save_checkpoint("c1", entry)
    world.holds.save_checkpoint("c1", CheckpointEntry("task", "d1", "parked", {"name": "a"}, NOW, None))
    latest = world.holds.latest_checkpoint("c1", turn_only=False)
    turn = world.holds.latest_checkpoint("c1", turn_only=True)
    world.holds.release(token, failed=False)
    assert (latest is not None and latest.seq, turn is not None and turn.seq) == (1, 0)


def test_spellings_of_one_repository_share_one_project_row(world: World, tmp_path: Path) -> None:
    link = tmp_path / "link"
    link.symlink_to(world.repo)
    token = world.holds.hold(link / ".." / "link", RUN, ())
    world.tree()
    world.holds.release(token, failed=False)
    assert world.queries.run_project_id(RUN) == world.projects.lookup(world.repo)
```

- [ ] **Step 2: Run the tests to see them fail**

Run: `uv run pytest tests/modules/runstore/adapters/test_db_run_holds.py -q`
Expected: FAIL at collection, `ModuleNotFoundError: No module named 'unlit.modules.runstore.adapters.db_run_holds'`.

- [ ] **Step 3: Add the published values**

Append to `unlit/modules/runstore/domain/published.py`:

```python
@dataclass(frozen=True)
class HolderEntry:
    """The lease that holds a run: the run, the holder's pid and host, and its last heartbeat."""

    run_id: str
    pid: int
    host: str
    heartbeat_at: datetime


@dataclass(frozen=True)
class ClaimEntry:
    """A claim key and the live lease of the run that holds it."""

    key: str
    holder: HolderEntry


@dataclass(frozen=True)
class SavedEntry:
    """One saved checkpoint as the store holds it: its run, its card, its sequence number, and the checkpoint."""

    run_id: str
    card_id: str
    seq: int
    checkpoint: CheckpointEntry


@dataclass(frozen=True)
class QueuedEntry:
    """One queued board comment: the run that queued it, its card, its key, its body as queued, and how many posts of it
    failed."""

    run_id: str
    card_id: str
    key: str
    body: str
    failed_attempts: int
```

- [ ] **Step 4: Write the port**

Create `unlit/modules/runstore/application/ports/run_holds.py`:

```python
from collections.abc import Awaitable, Callable, Mapping, Sequence
from datetime import datetime
from pathlib import Path
from typing import Any, Protocol

from unlit.kernel.stop import StopSignal
from unlit.modules.runstore.domain.checkpoint_row import Checkpoint
from unlit.modules.runstore.domain.lease_row import LeaseRow


class RunHolds(Protocol):
    """The runs this process holds: their leases, their claims, the control requests addressed to them, and the writes
    made into them. `root` is a located repository folder. A write made with no hold open raises `NoRunOpenError`;
    every write goes into the newest hold still open and is fenced by its lease, `LeaseLostError` once that is lost."""

    def hold(self, root: Path, run_id: str, claims: Sequence[str]) -> str:
        """Take the lease of `run_id` in `root`'s project with every key of `claims`, start its heartbeat, open its
        records for writing, and answer the lease's token. `LeaseHeldError` when another live process holds the lease,
        `ClaimHeldError` for the first key, in the order given, another run's live lease holds: nothing taken."""
        ...

    def adopt(self, root: Path, run_id: str, token: str) -> None:
        """Take over the lease `token` of `run_id` already holds, with no new lease and no claim, and open its records.
        `LeaseLostError` when the lease is no longer under `token`: nothing opened."""
        ...

    def release(self, token: str, *, failed: bool) -> None:
        """End the hold `token`: release its claims, then its lease, then close its records; a handed-off hold only
        closes its records. With `failed`, a busy release is logged and not raised."""
        ...

    def hand_off(self, token: str) -> None:
        """Stop the heartbeat of the open hold `token` and keep its lease and claims for an adopter."""
        ...

    def took_over(self, token: str) -> LeaseRow | None:
        """The lease the open hold `token` displaced when it was taken, or `None`."""
        ...

    def set_holder(self, root: Path, run_id: str, token: str, pid: int) -> None:
        """Record `pid` on this host as the holder of the lease `token` of `run_id`, over records open for this call."""
        ...

    def release_handed_off(self, root: Path, run_id: str, token: str) -> None:
        """Release the claims, then the lease `token` of `run_id`, the lease even when the claims raise."""
        ...

    def controlled[T](self, token: str, work: Callable[[], T], stop: StopSignal) -> T:
        """Run `work` and answer its result, applying each control request addressed to `token` as
        `stop.request(command)` while it runs, then closing the window and applying the ones still pending."""
        ...

    async def controlled_async[T](self, token: str, work: Awaitable[T], stop: StopSignal) -> T:
        """Await `work` as `controlled` runs `work`; a control never cancels it."""
        ...

    def record_run(self, run: Mapping[str, Any]) -> None:
        """Insert or update the run row of `run`, a run as `Run.model_dump(mode="json")` gives it."""
        ...

    def record_story(self, story: Mapping[str, Any]) -> None:
        """Insert or update the story row of `story`, a story as `StoryRun.model_dump(mode="json")` gives it."""
        ...

    def record_subtask_row(self, story_id: str, subtask: Mapping[str, Any]) -> None:
        """Insert or update the subtask row of `subtask` under `story_id`, as `SubtaskRun.model_dump(mode="json")`
        gives it."""
        ...

    def record_attempt(self, story_id: str, card_id: str, phase_name: str, attempt: Mapping[str, Any]) -> None:
        """Insert or update the attempt row of `attempt`, keyed by its `n`, as `Attempt.model_dump(mode="json")` gives
        it."""
        ...

    def latest_checkpoint(self, card_id: str, *, turn_only: bool) -> Checkpoint | None:
        """The highest-`seq` checkpoint of `card_id` in the held run, of reason `turn` only with `turn_only`, or
        `None`."""
        ...

    def enqueue_comment(self, *, run_id: str, card_id: str, key: str, body: str, now: datetime) -> None:
        """Queue `body` for `card_id` under `key` in the held run's project, once."""
        ...

    def mark_comment_posted(self, key: str, comment_id: str, now: datetime) -> None:
        """Record that the comment `key` is on the board as `comment_id`."""
        ...

    def record_comment_failure(self, key: str) -> int:
        """Count one failed post of `key` and answer the new count, 0 for an unknown key."""
        ...
```

(The three outbox methods are declared here and implemented in Task 4; until then `DbRunHolds` does not implement them,
which no test of this task reaches.)

- [ ] **Step 5: Write the adapter**

Create `unlit/modules/runstore/adapters/db_run_holds.py`:

```python
import asyncio
import threading
from collections.abc import Awaitable, Callable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from unlit.infra.processes import LocalProcesses
from unlit.infra.sql.client import SqliteClient
from unlit.kernel.identifiers import IdSource
from unlit.kernel.stop import StopSignal
from unlit.kernel.time import Clock
from unlit.modules.runs.contract import Attempt, Run, StoryRun, SubtaskRun
from unlit.modules.runstore.adapters.busy_retry import BusyRetry
from unlit.modules.runstore.adapters.db_checkpoints import DbCheckpoints
from unlit.modules.runstore.adapters.db_events import DbEvents
from unlit.modules.runstore.adapters.db_leases import DbLeases
from unlit.modules.runstore.adapters.db_outbox import DbOutbox
from unlit.modules.runstore.adapters.db_projects import DbProjects
from unlit.modules.runstore.adapters.db_run_rows import DbRunRows
from unlit.modules.runstore.adapters.db_run_store import DbRunStore
from unlit.modules.runstore.adapters.live_control import Lease, LiveControl
from unlit.modules.runstore.adapters.run_queries import RunQueries
from unlit.modules.runstore.adapters.run_replay import RunReplay
from unlit.modules.runstore.adapters.runs_database import RunsDatabase
from unlit.modules.runstore.adapters.store_run_journal import StoreRunJournal
from unlit.modules.runstore.domain.checkpoint_row import Checkpoint
from unlit.modules.runstore.domain.errors import NoRunOpenError
from unlit.modules.runstore.domain.lease_row import LeaseRow
from unlit.modules.runstore.domain.published import CheckpointEntry, PhaseEntry, SubtaskEntry


@dataclass
class _Held:
    store: DbRunStore
    lease: Lease


class DbRunHolds:
    """`RunHolds` and `RunJournal` over the run database: each hold is a store of its own run and a `Lease` on it, and
    every journal write goes into the newest hold still open, `NoRunOpenError` when none is. Safe to call from several
    threads."""

    def __init__(
        self,
        *,
        client: SqliteClient,
        database: RunsDatabase,
        projects: DbProjects,
        leases: DbLeases,
        events: DbEvents,
        rows: DbRunRows,
        checkpoints: DbCheckpoints,
        outbox: DbOutbox,
        queries: RunQueries,
        clock: Clock,
        ids: IdSource,
        processes: LocalProcesses,
    ) -> None:
        self._client = client
        self._database = database
        self._projects = projects
        self._leases = leases
        self._events = events
        self._rows = rows
        self._checkpoints = checkpoints
        self._outbox = outbox
        self._queries = queries
        self._clock = clock
        self._ids = ids
        self._processes = processes
        self._open: dict[str, _Held] = {}
        self._lock = threading.Lock()

    def hold(self, root: Path, run_id: str, claims: Sequence[str]) -> str:
        """Open `run_id`'s store in `root`'s project and enter a `Lease` with `claims`; answer its token. The lease's
        refusals propagate with the store closed and nothing held."""
        store = self._store(root, run_id)
        lease = Lease(store, clock=self._clock, ids=self._ids, processes=self._processes, claims=tuple(claims))
        self._enter(store, lease)
        return lease.token

    def adopt(self, root: Path, run_id: str, token: str) -> None:
        """Open `run_id`'s store and adopt the lease `token`; `LeaseLostError` propagates with the store closed."""
        store = self._store(root, run_id)
        self._enter(store, Lease(store, clock=self._clock, ids=self._ids, processes=self._processes, adopt=token))

    def release(self, token: str, *, failed: bool) -> None:
        """Exit the hold `token`'s lease, cleanly or as after a failure, then close its store whatever happens."""
        with self._lock:
            held = self._open.pop(token)
        try:
            if failed:
                held.lease.__exit__(RuntimeError, RuntimeError("the hold's block raised"), None)
            else:
                held.lease.__exit__(None, None, None)
        finally:
            held.store.close()

    def hand_off(self, token: str) -> None:
        """Hand the open hold `token`'s lease off."""
        self._held(token).lease.hand_off()

    def took_over(self, token: str) -> LeaseRow | None:
        """The lease row the open hold `token` displaced, or `None`."""
        return self._held(token).lease.displaced

    def set_holder(self, root: Path, run_id: str, token: str, pid: int) -> None:
        """Name `pid` on this host as the holder of `token`'s lease, over a store open for this call only."""
        store = self._store(root, run_id)
        try:
            store.set_lease_holder(token, pid=pid, host=self._processes.host())
        finally:
            store.close()

    def release_handed_off(self, root: Path, run_id: str, token: str) -> None:
        """Release `token`'s claims, then its lease even when the claims raise, over a store open for this call only."""
        store = self._store(root, run_id)
        try:
            try:
                store.release_claims(token)
            finally:
                store.release_lease(token)
        finally:
            store.close()

    def controlled[T](self, token: str, work: Callable[[], T], stop: StopSignal) -> T:
        """Run `work` on a worker thread under `LiveControl.controlled`, in an event loop of its own."""
        held = self._held(token)
        live = LiveControl(held.store, stop, clock=self._clock)
        return asyncio.run(live.controlled(asyncio.to_thread(work), lease=held.lease))

    async def controlled_async[T](self, token: str, work: Awaitable[T], stop: StopSignal) -> T:
        """Await `work` under `LiveControl.controlled` on the running loop."""
        held = self._held(token)
        return await LiveControl(held.store, stop, clock=self._clock).controlled(work, lease=held.lease)

    def record_run(self, run: Mapping[str, Any]) -> None:
        """Record `run` as a `Run`; its `ValidationError` propagates with nothing written."""
        self._current().record_run(Run.model_validate(run))

    def record_story(self, story: Mapping[str, Any]) -> None:
        """Record `story` as a `StoryRun`."""
        self._current().record_story(StoryRun.model_validate(story))

    def record_subtask_row(self, story_id: str, subtask: Mapping[str, Any]) -> None:
        """Record `subtask` as a `SubtaskRun` under `story_id`."""
        self._current().record_subtask(story_id, SubtaskRun.model_validate(subtask))

    def record_attempt(self, story_id: str, card_id: str, phase_name: str, attempt: Mapping[str, Any]) -> None:
        """Record `attempt` as an `Attempt` of `phase_name`."""
        self._current().record_attempt(story_id, card_id, phase_name, Attempt.model_validate(attempt))

    def latest_checkpoint(self, card_id: str, *, turn_only: bool) -> Checkpoint | None:
        """The held run's latest checkpoint of `card_id`, of reason `turn` only with `turn_only`."""
        store = self._current()
        return store.latest_turn_checkpoint(card_id) if turn_only else store.latest_checkpoint(card_id)

    def record_phase(self, story_id: str, card_id: str, phase: PhaseEntry) -> None:
        """`RunJournal.record_phase` into the newest open hold."""
        StoreRunJournal(self._current()).record_phase(story_id, card_id, phase)

    def record_subtask(self, story_id: str, subtask: SubtaskEntry) -> None:
        """`RunJournal.record_subtask` into the newest open hold."""
        StoreRunJournal(self._current()).record_subtask(story_id, subtask)

    def save_checkpoint(self, card_id: str, checkpoint: CheckpointEntry) -> None:
        """`RunJournal.save_checkpoint` into the newest open hold."""
        StoreRunJournal(self._current()).save_checkpoint(card_id, checkpoint)

    def _store(self, root: Path, run_id: str) -> DbRunStore:
        return DbRunStore.open(
            self._client, self._database, self._projects, self._leases, self._events, self._rows, self._checkpoints,
            self._outbox, self._queries, RunReplay(), self._clock, BusyRetry(), root, run_id, self._clock.now(),
        )

    def _enter(self, store: DbRunStore, lease: Lease) -> None:
        try:
            lease.__enter__()
        except BaseException:
            store.close()
            raise
        with self._lock:
            self._open[lease.token] = _Held(store, lease)

    def _held(self, token: str) -> _Held:
        with self._lock:
            return self._open[token]

    def _current(self) -> DbRunStore:
        with self._lock:
            if not self._open:
                raise NoRunOpenError()
            return next(reversed(self._open.values())).store
```

- [ ] **Step 6: Run the tests to see them pass**

Run: `uv run pytest tests/modules/runstore/adapters/test_db_run_holds.py -q`
Expected: PASS, 14 tests. If `test_controlled_*` hangs, it is the heartbeat or watcher thread: run with
`timeout 120 uv run pytest ... -q` and check that `release` is reached (each test releases before asserting).

- [ ] **Step 7: Gates**

Run: `uv run ruff check && uv run xarch check --strict && uv run pytest -q`
Expected: all green. If `xarch` reports `RunHolds` or `DbRunHolds` as dead code (nothing in `unlit/` names them yet),
continue with Task 2 before committing (see "The dead-code guard").

- [ ] **Step 8: Commit**

```bash
git add unlit/modules/runstore/domain/published.py unlit/modules/runstore/application/ports/run_holds.py \
  unlit/modules/runstore/adapters/db_run_holds.py tests/modules/runstore/adapters/test_db_run_holds.py
git commit -m "feat(runstore): DbRunHolds holds a run and opens its journal while the hold lasts"
```

---

### Task 2: `runstore` — the hold use cases on the contract, the controller and the composition

**Files:**
- Modify: `unlit/modules/runstore/contract/commands.py`, `unlit/modules/runstore/contract/results.py`,
  `unlit/modules/runstore/contract/__init__.py`
- Create: `unlit/modules/runstore/application/logic/holders.py`
- Create: `unlit/modules/runstore/application/services/hold_service.py`
- Modify: `unlit/modules/runstore/application/controller.py`
- Modify: `unlit/bootstrap/app.py` (`_runstore` only)
- Modify: `tests/modules/runstore/application/helpers.py` (a `holds` argument)
- Test: `tests/modules/runstore/application/logic/test_holders.py` (unit), `tests/modules/runstore/application/test_hold_run.py`,
  `tests/modules/runstore/application/test_held_run.py`, `tests/modules/runstore/application/test_record_rows.py`
  (integration: `xarch where` gives integration for `tests/modules/runstore/application/`)

**Interfaces:**
- Consumes: `RunHolds`, `DbRunHolds` (Task 1); `RepoFolderService` (`unlit/modules/runstore/application/services/repo_read_service.py`).
- Produces (contract, exported from `unlit.modules.runstore.contract`):
  - commands `HoldRun(repo_dir: Path, run_id: str, claims: tuple[str, ...] = ())`, `AdoptRun(repo_dir: Path, run_id: str,
    token: str)`, `ReleaseRun(token: str, failed: bool = False)`, `HandOffRun(token: str)`, `ShowTakeover(token: str)`,
    `SetLeaseHolder(repo_dir: Path, run_id: str, token: str, pid: int)`, `ReleaseHandedOff(repo_dir: Path, run_id: str,
    token: str)`, `ApplyControls(token: str, work: Callable[[], object], stop: StopSignal)`,
    `ApplyControlsAsync(token: str, work: Awaitable[object], stop: StopSignal)`, `RecordRun(run: Mapping[str, Any])`,
    `RecordStory(story: Mapping[str, Any])`, `RecordSubtaskRow(story_id: str, subtask: Mapping[str, Any])`,
    `RecordAttempt(story_id: str, card_id: str, phase_name: str, attempt: Mapping[str, Any])`,
    `ShowCheckpoint(card_id: str, turn_only: bool = False)`;
  - results `RunHeld(token)`, `LeaseHeld(holder: HolderEntry)`, `ClaimHeld(claim: ClaimEntry)`, `HoldRefused(kind,
    message)`, `HoldRunResult = RunHeld | LeaseHeld | ClaimHeld | HoldRefused`, `RunAdopted()`, `LeaseNotHeld(kind,
    message)`, `AdoptRunResult = RunAdopted | LeaseNotHeld | HoldRefused`, `Applied()`, `TakeoverShown(holder:
    HolderEntry | None)`, `ControlsApplied(value: object)`, `CheckpointShown(saved: SavedEntry | None)`,
    `ShowCheckpointResult = CheckpointShown | RecordRefused`, `RecordRowResult = Recorded | RecordRefused`; and
    `HolderEntry`, `ClaimEntry`, `SavedEntry`, `QueuedEntry` re-exported.
  - `RunstoreController` methods: `hold_run(HoldRun) -> HoldRunResult`, `adopt_run(AdoptRun) -> AdoptRunResult`,
    `release_run(ReleaseRun) -> Applied`, `hand_off_run(HandOffRun) -> Applied`, `show_takeover(ShowTakeover) ->
    TakeoverShown`, `set_lease_holder(SetLeaseHolder) -> Applied`, `release_handed_off(ReleaseHandedOff) -> Applied`,
    `apply_controls(ApplyControls) -> ControlsApplied`, `async apply_controls_async(ApplyControlsAsync) ->
    ControlsApplied`, `record_run(RecordRun) -> RecordRowResult`, `record_story(RecordStory) -> RecordRowResult`,
    `record_subtask_row(RecordSubtaskRow) -> RecordRowResult`, `record_attempt(RecordAttempt) -> RecordRowResult`,
    `show_checkpoint(ShowCheckpoint) -> ShowCheckpointResult`.
  - `RunstoreController.__init__` gains the keyword `holds: HoldService`.
  - `holder_entry(row: LeaseRow) -> HolderEntry`, `saved_entry(row: Checkpoint) -> SavedEntry` in
    `unlit/modules/runstore/application/logic/holders.py`.

- [ ] **Step 1: Write the failing logic test**

Create `tests/modules/runstore/application/logic/test_holders.py`:

```python
from datetime import UTC, datetime

from unlit.modules.runstore.application.logic.holders import holder_entry, saved_entry
from unlit.modules.runstore.domain.checkpoint_row import Checkpoint, TurnFloor
from unlit.modules.runstore.domain.lease_row import LeaseRow
from unlit.modules.runstore.domain.published import CheckpointEntry, FloorEntry, HolderEntry, SavedEntry

AT = datetime(2026, 12, 4, 9, 0, tzinfo=UTC)


def test_a_lease_row_is_its_holder() -> None:
    row = LeaseRow("r1", "t1", 41, "box", AT, AT, True)
    assert holder_entry(row) == HolderEntry("r1", 41, "box", AT)


def test_a_checkpoint_row_is_its_saved_entry_with_its_floor() -> None:
    row = Checkpoint("r1", "c1", 3, "task", "d1", "turn", {"name": "a"}, AT, TurnFloor("implement", 0, "r0", 2))
    assert saved_entry(row) == SavedEntry(
        "r1", "c1", 3, CheckpointEntry("task", "d1", "turn", {"name": "a"}, AT, FloorEntry("implement", 0, "r0", 2))
    )


def test_a_checkpoint_row_without_a_floor_has_none() -> None:
    row = Checkpoint("r1", "c1", 0, "task", "d1", "done", {}, AT)
    assert saved_entry(row).checkpoint.floor is None
```

- [ ] **Step 2: Run it to see it fail**

Run: `uv run pytest tests/modules/runstore/application/logic/test_holders.py -q`
Expected: FAIL, `ModuleNotFoundError: ... application.logic.holders`.

- [ ] **Step 3: Write the logic**

Create `unlit/modules/runstore/application/logic/holders.py`:

```python
from unlit.modules.runstore.domain.checkpoint_row import Checkpoint
from unlit.modules.runstore.domain.lease_row import LeaseRow
from unlit.modules.runstore.domain.published import CheckpointEntry, FloorEntry, HolderEntry, SavedEntry


def holder_entry(row: LeaseRow) -> HolderEntry:
    """The holder `row` names: its run, pid, host and last heartbeat."""
    return HolderEntry(row.run_id, row.pid, row.host, row.heartbeat_at)


def saved_entry(row: Checkpoint) -> SavedEntry:
    """`row` as a saved entry, its floor kept when it has one."""
    floor = row.floor
    return SavedEntry(
        row.run_id,
        row.card_id,
        row.seq,
        CheckpointEntry(
            row.workflow,
            row.digest,
            row.reason,
            row.agent,
            row.saved_at,
            None if floor is None else FloorEntry(floor.phase, floor.loop, floor.source_run, floor.floor),
        ),
    )
```

Run: `uv run pytest tests/modules/runstore/application/logic/test_holders.py -q` — Expected: PASS, 3 tests.

- [ ] **Step 4: Write the failing controller tests**

Add a `holds` argument to `tests/modules/runstore/application/helpers.py`: in the imports add
`from unlit.modules.runstore.application.ports.run_holds import RunHolds` and
`from unlit.modules.runstore.application.services.hold_service import HoldService`; in `controller(...)` add the
parameter `holds: RunHolds | None = None,` after `control_requests`, and pass to `RunstoreController(...)`:

```python
        holds=HoldService(Mock(spec=RunHolds) if holds is None else holds, folders),
```

Create `tests/modules/runstore/application/test_hold_run.py`:

```python
"""Use cases: hold a run, adopt a handed-off one."""
from datetime import UTC, datetime
from pathlib import Path
from unittest.mock import Mock, call

import pytest

from tests.fakes.fake_repo_folders import FakeRepoFolders
from tests.modules.runstore.application.helpers import controller
from unlit.modules.runstore.application.ports.run_holds import RunHolds
from unlit.modules.runstore.contract import (
    AdoptRun,
    ClaimEntry,
    ClaimHeld,
    HolderEntry,
    HoldRefused,
    HoldRun,
    LeaseHeld,
    LeaseNotHeld,
    RunAdopted,
    RunHeld,
)
from unlit.modules.runstore.domain.errors import ClaimHeldError, LeaseHeldError, LeaseLostError, StoreBusyError
from unlit.modules.runstore.domain.lease_row import LeaseRow

AT = datetime(2026, 12, 4, 9, 0, tzinfo=UTC)
GIVEN = Path("~/repo")
ROOT = Path("/home/me/repo")
ROW = LeaseRow("r1", "t0", 41, "box", AT, AT, True)
HOLDER = HolderEntry("r1", 41, "box", AT)
BUSY = StoreBusyError("take_lease", 5, 10.0)
NOT_A_FOLDER = "--repo-dir '/nowhere' is not a directory (resolved to /nowhere)"


def folders() -> FakeRepoFolders:
    return FakeRepoFolders({GIVEN: ROOT}, {ROOT})


@pytest.mark.parametrize("given, when, then", [
    pytest.param("t1", HoldRun(GIVEN, "r1", ("card:c1",)), RunHeld("t1"), id="held"),
    pytest.param(LeaseHeldError(ROW), HoldRun(GIVEN, "r1"), LeaseHeld(HOLDER), id="lease held"),
    pytest.param(
        ClaimHeldError("card:c1", ROW), HoldRun(GIVEN, "r2", ("card:c1",)), ClaimHeld(ClaimEntry("card:c1", HOLDER)),
        id="claim held",
    ),
    pytest.param(BUSY, HoldRun(GIVEN, "r1"), HoldRefused("StoreBusyError", str(BUSY)), id="refused busy"),
    pytest.param(None, HoldRun(Path("/nowhere"), "r1"), HoldRefused("RepoDirError", NOT_A_FOLDER), id="refused no folder"),
])
def test_hold_run_result(given, when, then):
    holds = Mock(spec=RunHolds)
    holds.hold.side_effect = given if isinstance(given, BaseException) else None
    holds.hold.return_value = given
    result = controller(folders=folders(), holds=holds).hold_run(when)
    expected_calls = [] if when.repo_dir != GIVEN else [call(ROOT, when.run_id, when.claims)]
    assert (result, holds.hold.call_args_list) == (then, expected_calls)


@pytest.mark.parametrize("given, when, then", [
    pytest.param(None, AdoptRun(GIVEN, "r1", "t1"), RunAdopted(), id="adopted"),
    pytest.param(
        LeaseLostError("r1", None), AdoptRun(GIVEN, "r1", "t1"),
        LeaseNotHeld("LeaseLostError", "this process lost the lease of run 'r1': no process holds it now"),
        id="lease not held",
    ),
    pytest.param(None, AdoptRun(Path("/nowhere"), "r1", "t1"), HoldRefused("RepoDirError", NOT_A_FOLDER), id="refused"),
])
def test_adopt_run_result(given, when, then):
    holds = Mock(spec=RunHolds)
    holds.adopt.side_effect = given
    assert controller(folders=folders(), holds=holds).adopt_run(when) == then
```

Create `tests/modules/runstore/application/test_held_run.py`:

```python
"""Use cases on an open hold: release, hand off, takeover, holder, controls, the held run's checkpoint."""
import asyncio
from datetime import UTC, datetime
from pathlib import Path
from unittest.mock import Mock, call

import pytest

from tests.fakes.fake_repo_folders import FakeRepoFolders
from tests.modules.runstore.application.helpers import controller
from unlit.kernel.stop import StopSignal
from unlit.modules.runstore.application.ports.run_holds import RunHolds
from unlit.modules.runstore.contract import (
    Applied,
    ApplyControls,
    ApplyControlsAsync,
    CheckpointEntry,
    CheckpointShown,
    ControlsApplied,
    HandOffRun,
    HolderEntry,
    RecordRefused,
    ReleaseHandedOff,
    ReleaseRun,
    SavedEntry,
    SetLeaseHolder,
    ShowCheckpoint,
    ShowTakeover,
    TakeoverShown,
)
from unlit.modules.runstore.domain.checkpoint_row import Checkpoint
from unlit.modules.runstore.domain.errors import NoRunOpenError
from unlit.modules.runstore.domain.lease_row import LeaseRow

AT = datetime(2026, 12, 4, 9, 0, tzinfo=UTC)
GIVEN = Path("~/repo")
ROOT = Path("/home/me/repo")
NO_RUN = "this process holds no run to record into: a run's records are written by the process that runs it"


def a_controller(holds: Mock):
    return controller(folders=FakeRepoFolders({GIVEN: ROOT}, {ROOT}), holds=holds)


def test_release_run_releases_the_hold_as_asked() -> None:
    holds = Mock(spec=RunHolds)
    result = a_controller(holds).release_run(ReleaseRun("t1", failed=True))
    assert (result, holds.release.call_args_list) == (Applied(), [call("t1", failed=True)])


def test_hand_off_run_hands_the_hold_off() -> None:
    holds = Mock(spec=RunHolds)
    assert (a_controller(holds).hand_off_run(HandOffRun("t1")), holds.hand_off.call_args_list) == (Applied(), [call("t1")])


@pytest.mark.parametrize("given, then", [
    pytest.param(None, TakeoverShown(None), id="free"),
    pytest.param(LeaseRow("r1", "t0", 41, "box", AT, AT, True), TakeoverShown(HolderEntry("r1", 41, "box", AT)), id="displaced"),
])
def test_show_takeover_result(given, then) -> None:
    holds = Mock(spec=RunHolds)
    holds.took_over.return_value = given
    assert a_controller(holds).show_takeover(ShowTakeover("t1")) == then


def test_set_lease_holder_names_the_pid_in_the_located_repository() -> None:
    holds = Mock(spec=RunHolds)
    result = a_controller(holds).set_lease_holder(SetLeaseHolder(GIVEN, "r1", "t1", 4242))
    assert (result, holds.set_holder.call_args_list) == (Applied(), [call(ROOT, "r1", "t1", 4242)])


def test_release_handed_off_releases_in_the_located_repository() -> None:
    holds = Mock(spec=RunHolds)
    result = a_controller(holds).release_handed_off(ReleaseHandedOff(GIVEN, "r1", "t1"))
    assert (result, holds.release_handed_off.call_args_list) == (Applied(), [call(ROOT, "r1", "t1")])


def test_apply_controls_answers_the_works_value() -> None:
    holds = Mock(spec=RunHolds)
    holds.controlled.return_value = 7
    stop = StopSignal()

    def work() -> int:
        return 7

    result = a_controller(holds).apply_controls(ApplyControls("t1", work, stop))
    assert (result, holds.controlled.call_args_list) == (ControlsApplied(7), [call("t1", work, stop)])


def test_apply_controls_async_answers_the_works_value() -> None:
    holds = Mock(spec=RunHolds)

    async def controlled(token, work, stop):
        return await work

    holds.controlled_async.side_effect = controlled

    async def work() -> int:
        return 8

    result = asyncio.run(a_controller(holds).apply_controls_async(ApplyControlsAsync("t1", work(), StopSignal())))
    assert result == ControlsApplied(8)


@pytest.mark.parametrize("given, then", [
    pytest.param(None, CheckpointShown(None), id="none"),
    pytest.param(
        Checkpoint("r1", "c1", 2, "task", "d1", "turn", {}, AT),
        CheckpointShown(SavedEntry("r1", "c1", 2, CheckpointEntry("task", "d1", "turn", {}, AT, None))),
        id="shown",
    ),
    pytest.param(NoRunOpenError(), RecordRefused("NoRunOpenError", NO_RUN), id="refused no run"),
])
def test_show_checkpoint_result(given, then) -> None:
    holds = Mock(spec=RunHolds)
    if isinstance(given, BaseException):
        holds.latest_checkpoint.side_effect = given
    else:
        holds.latest_checkpoint.return_value = given
    assert a_controller(holds).show_checkpoint(ShowCheckpoint("c1", turn_only=True)) == then
    assert holds.latest_checkpoint.call_args_list == [call("c1", turn_only=True)]
```

Create `tests/modules/runstore/application/test_record_rows.py`:

```python
"""Use cases: record the run, a story, a subtask row and an attempt of the run this process holds."""
from unittest.mock import Mock, call

import pytest

from tests.modules.runstore.application.helpers import controller
from unlit.modules.runstore.application.ports.run_holds import RunHolds
from unlit.modules.runstore.contract import Recorded, RecordAttempt, RecordRefused, RecordRun, RecordStory, RecordSubtaskRow
from unlit.modules.runstore.domain.errors import NoRunOpenError, StoreBusyError

BUSY = StoreBusyError("record_run", 5, 10.0)
NO_RUN = "this process holds no run to record into: a run's records are written by the process that runs it"
RUN = {"id": "r1"}
STORY = {"card_id": "s1"}
SUBTASK = {"card_id": "c1"}
ATTEMPT = {"n": 1}

CASES = [
    ("record_run", "record_run", RecordRun(RUN), call(RUN)),
    ("record_story", "record_story", RecordStory(STORY), call(STORY)),
    ("record_subtask_row", "record_subtask_row", RecordSubtaskRow("s1", SUBTASK), call("s1", SUBTASK)),
    ("record_attempt", "record_attempt", RecordAttempt("s1", "c1", "explore", ATTEMPT), call("s1", "c1", "explore", ATTEMPT)),
]


@pytest.mark.parametrize("method, port, when, sent", [pytest.param(*case, id=case[0]) for case in CASES])
@pytest.mark.parametrize("given, then", [
    pytest.param(None, Recorded(), id="recorded"),
    pytest.param(BUSY, RecordRefused("StoreBusyError", str(BUSY)), id="refused busy"),
    pytest.param(NoRunOpenError(), RecordRefused("NoRunOpenError", NO_RUN), id="refused no run"),
])
def test_record_row_result(method, port, when, sent, given, then):
    holds = Mock(spec=RunHolds)
    getattr(holds, port).side_effect = given
    result = getattr(controller(holds=holds), method)(when)
    assert (result, getattr(holds, port).call_args_list) == (then, [sent])
```

- [ ] **Step 5: Run them to see them fail**

Run: `uv run pytest tests/modules/runstore/application/test_hold_run.py tests/modules/runstore/application/test_held_run.py tests/modules/runstore/application/test_record_rows.py -q`
Expected: FAIL at collection, `ImportError: cannot import name 'AdoptRun' from 'unlit.modules.runstore.contract'`.

- [ ] **Step 6: Add the commands and results**

Append to `unlit/modules/runstore/contract/commands.py` (add `from collections.abc import Awaitable, Callable, Mapping`,
`from typing import Any` and `from unlit.kernel.stop import Command, StopSignal` to its imports):

```python
@dataclass(frozen=True)
class HoldRun:
    """Take the lease of the run `run_id` of the repository `repo_dir` (as typed) with every key of `claims`, and open
    the run's records for writing until `ReleaseRun`."""

    repo_dir: Path
    run_id: str
    claims: tuple[str, ...] = ()


@dataclass(frozen=True)
class AdoptRun:
    """Take over the handed-off lease `token` of the run `run_id` of the repository `repo_dir` (as typed), with no
    claim, and open the run's records for writing until `ReleaseRun`."""

    repo_dir: Path
    run_id: str
    token: str


@dataclass(frozen=True)
class ReleaseRun:
    """End the hold `token`: release its claims, then its lease, then close its records; a handed-off hold only closes
    its records. `failed` says the work done under the hold raised."""

    token: str
    failed: bool = False


@dataclass(frozen=True)
class HandOffRun:
    """Stop the heartbeat of the open hold `token` and keep its lease and claims for an adopter."""

    token: str


@dataclass(frozen=True)
class ShowTakeover:
    """Name the lease the open hold `token` displaced when it was taken."""

    token: str


@dataclass(frozen=True)
class SetLeaseHolder:
    """Record the process `pid` on this host as the holder of the lease `token` of the run `run_id` of the repository
    `repo_dir` (as typed)."""

    repo_dir: Path
    run_id: str
    token: str
    pid: int


@dataclass(frozen=True)
class ReleaseHandedOff:
    """Release the claims, then the lease `token` of the run `run_id` of the repository `repo_dir` (as typed)."""

    repo_dir: Path
    run_id: str
    token: str


@dataclass(frozen=True)
class ApplyControls:
    """Run `work` and answer its value, applying each control request addressed to the open hold `token` to `stop`."""

    token: str
    work: Callable[[], object]
    stop: StopSignal


@dataclass(frozen=True)
class ApplyControlsAsync:
    """Await `work` and answer its value, applying each control request addressed to the open hold `token` to `stop`;
    a control never cancels `work`."""

    token: str
    work: Awaitable[object]
    stop: StopSignal


@dataclass(frozen=True)
class RecordRun:
    """Insert or update the row of `run`, a run as `Run.model_dump(mode="json")` gives it, in the run this process
    holds."""

    run: Mapping[str, Any]


@dataclass(frozen=True)
class RecordStory:
    """Insert or update the row of `story`, as `StoryRun.model_dump(mode="json")` gives it, in the run this process
    holds."""

    story: Mapping[str, Any]


@dataclass(frozen=True)
class RecordSubtaskRow:
    """Insert or update the row of `subtask` under the story `story_id`, as `SubtaskRun.model_dump(mode="json")` gives
    it, in the run this process holds."""

    story_id: str
    subtask: Mapping[str, Any]


@dataclass(frozen=True)
class RecordAttempt:
    """Insert or update the row of `attempt`, keyed by its `n`, under the phase `phase_name` of the card `card_id` of
    the story `story_id`, as `Attempt.model_dump(mode="json")` gives it, in the run this process holds."""

    story_id: str
    card_id: str
    phase_name: str
    attempt: Mapping[str, Any]


@dataclass(frozen=True)
class ShowCheckpoint:
    """Show the highest-`seq` checkpoint of the card `card_id` in the run this process holds; of reason `turn` only
    with `turn_only`."""

    card_id: str
    turn_only: bool = False
```

Append to `unlit/modules/runstore/contract/results.py` (add `HolderEntry`, `ClaimEntry`, `SavedEntry` to its import
from `unlit.modules.runstore.domain.published`):

```python
@dataclass(frozen=True)
class RunHeld:
    """The lease is taken under `token` and the run's records are open for writing."""

    token: str


@dataclass(frozen=True)
class LeaseHeld:
    """Another live process holds the run's lease, `holder`; nothing was taken or written."""

    holder: HolderEntry


@dataclass(frozen=True)
class ClaimHeld:
    """Another run's live lease holds a claim of the hold, `claim`; nothing was taken or written."""

    claim: ClaimEntry


@dataclass(frozen=True)
class HoldRefused:
    """The store refused the hold and nothing was taken: `kind` is the refusing error's class name, `message` its
    text."""

    kind: str
    message: str


HoldRunResult = RunHeld | LeaseHeld | ClaimHeld | HoldRefused


@dataclass(frozen=True)
class RunAdopted:
    """The lease is taken over and the run's records are open for writing."""


@dataclass(frozen=True)
class LeaseNotHeld:
    """The lease is no longer under the token given; nothing was opened: `kind` is the error's class name, `message`
    its text."""

    kind: str
    message: str


AdoptRunResult = RunAdopted | LeaseNotHeld | HoldRefused


@dataclass(frozen=True)
class Applied:
    """The change happened."""


@dataclass(frozen=True)
class TakeoverShown:
    """The lease the hold displaced, `None` when the lease was free."""

    holder: HolderEntry | None


@dataclass(frozen=True)
class ControlsApplied:
    """The work's value."""

    value: object


@dataclass(frozen=True)
class CheckpointShown:
    """The checkpoint asked for, `None` when there is none."""

    saved: SavedEntry | None


ShowCheckpointResult = CheckpointShown | RecordRefused

RecordRowResult = Recorded | RecordRefused
```

In `unlit/modules/runstore/contract/__init__.py`, add every new command and result name, and `HolderEntry`,
`ClaimEntry`, `SavedEntry`, `QueuedEntry`, to the imports and to `__all__` in the file's existing alphabetical order.

- [ ] **Step 7: Write the service**

Create `unlit/modules/runstore/application/services/hold_service.py`:

```python
from unlit.modules.runstore.application.logic.holders import holder_entry, saved_entry
from unlit.modules.runstore.application.ports.run_holds import RunHolds
from unlit.modules.runstore.application.services.repo_read_service import RepoFolderService
from unlit.modules.runstore.contract import (
    AdoptRun,
    ApplyControls,
    ApplyControlsAsync,
    HandOffRun,
    HoldRun,
    RecordAttempt,
    RecordRun,
    RecordStory,
    RecordSubtaskRow,
    ReleaseHandedOff,
    ReleaseRun,
    SetLeaseHolder,
    ShowCheckpoint,
    ShowTakeover,
)
from unlit.modules.runstore.domain.published import HolderEntry, SavedEntry


class HoldService(RepoFolderService[RunHolds]):
    """The runs this process holds, each named by a repository located first (`RepoDirError` when it is no folder)."""

    def hold(self, cmd: HoldRun) -> str:
        """The token of the hold taken; the hold's refusals propagate."""
        return self._reader.hold(self._root(cmd.repo_dir), cmd.run_id, cmd.claims)

    def adopt(self, cmd: AdoptRun) -> None:
        """Adopt the command's lease; `LeaseLostError` propagates."""
        self._reader.adopt(self._root(cmd.repo_dir), cmd.run_id, cmd.token)

    def release(self, cmd: ReleaseRun) -> None:
        """End the command's hold."""
        self._reader.release(cmd.token, failed=cmd.failed)

    def hand_off(self, cmd: HandOffRun) -> None:
        """Hand the command's hold off."""
        self._reader.hand_off(cmd.token)

    def took_over(self, cmd: ShowTakeover) -> HolderEntry | None:
        """The holder the command's hold displaced, or `None`."""
        row = self._reader.took_over(cmd.token)
        return None if row is None else holder_entry(row)

    def set_holder(self, cmd: SetLeaseHolder) -> None:
        """Name the command's pid as its lease's holder."""
        self._reader.set_holder(self._root(cmd.repo_dir), cmd.run_id, cmd.token, cmd.pid)

    def release_handed_off(self, cmd: ReleaseHandedOff) -> None:
        """Release the command's handed-off lease."""
        self._reader.release_handed_off(self._root(cmd.repo_dir), cmd.run_id, cmd.token)

    def controlled(self, cmd: ApplyControls) -> object:
        """The command's work's value, its controls applied."""
        return self._reader.controlled(cmd.token, cmd.work, cmd.stop)

    async def controlled_async(self, cmd: ApplyControlsAsync) -> object:
        """The command's awaited work's value, its controls applied."""
        return await self._reader.controlled_async(cmd.token, cmd.work, cmd.stop)

    def record_run(self, cmd: RecordRun) -> None:
        """Write the command's run row."""
        self._reader.record_run(cmd.run)

    def record_story(self, cmd: RecordStory) -> None:
        """Write the command's story row."""
        self._reader.record_story(cmd.story)

    def record_subtask_row(self, cmd: RecordSubtaskRow) -> None:
        """Write the command's subtask row."""
        self._reader.record_subtask_row(cmd.story_id, cmd.subtask)

    def record_attempt(self, cmd: RecordAttempt) -> None:
        """Write the command's attempt row."""
        self._reader.record_attempt(cmd.story_id, cmd.card_id, cmd.phase_name, cmd.attempt)

    def latest_checkpoint(self, cmd: ShowCheckpoint) -> SavedEntry | None:
        """The held run's checkpoint the command asks for, or `None`."""
        row = self._reader.latest_checkpoint(cmd.card_id, turn_only=cmd.turn_only)
        return None if row is None else saved_entry(row)
```

- [ ] **Step 8: Add the controller methods**

In `unlit/modules/runstore/application/controller.py`: import `HoldService`, the new commands and results,
`ClaimEntry` (from the contract), `holder_entry` (from `application/logic/holders.py`), and `ClaimHeldError`,
`LeaseHeldError`, `LeaseLostError` from `unlit.modules.runstore.domain.errors`. Add `holds: HoldService` as a keyword
parameter after `control`, store it as `self._holds`, and add:

```python
    def hold_run(self, cmd: HoldRun) -> HoldRunResult:
        """`RunHeld(token)` once the lease is taken and the run's records are open; `LeaseHeld` when another live
        process holds the lease, `ClaimHeld` for the first claim another run's live lease holds, `HoldRefused` for a
        repository that is no folder or a store refusal; nothing taken. Any other exception propagates."""
        try:
            return RunHeld(self._holds.hold(cmd))
        except LeaseHeldError as error:
            return LeaseHeld(holder_entry(error.holder))
        except ClaimHeldError as error:
            return ClaimHeld(ClaimEntry(error.key, holder_entry(error.holder)))
        except _REFUSED as error:
            return HoldRefused(type(error).__name__, str(error))

    def adopt_run(self, cmd: AdoptRun) -> AdoptRunResult:
        """`RunAdopted()` once the lease is taken over and the run's records are open; `LeaseNotHeld` when the lease
        is no longer under the token; `HoldRefused` for a repository that is no folder or a store refusal. Any other
        exception propagates."""
        try:
            self._holds.adopt(cmd)
        except LeaseLostError as error:
            return LeaseNotHeld(type(error).__name__, str(error))
        except _REFUSED as error:
            return HoldRefused(type(error).__name__, str(error))
        return RunAdopted()

    def release_run(self, cmd: ReleaseRun) -> Applied:
        """`Applied()` once the hold is ended; every error propagates."""
        self._holds.release(cmd)
        return Applied()

    def hand_off_run(self, cmd: HandOffRun) -> Applied:
        """`Applied()` once the hold is handed off; every error propagates."""
        self._holds.hand_off(cmd)
        return Applied()

    def show_takeover(self, cmd: ShowTakeover) -> TakeoverShown:
        """The lease the hold displaced, or `None`; reads only."""
        return TakeoverShown(self._holds.took_over(cmd))

    def set_lease_holder(self, cmd: SetLeaseHolder) -> Applied:
        """`Applied()` once the holder is recorded; every error propagates."""
        self._holds.set_holder(cmd)
        return Applied()

    def release_handed_off(self, cmd: ReleaseHandedOff) -> Applied:
        """`Applied()` once the claims and the lease are released; every error propagates."""
        self._holds.release_handed_off(cmd)
        return Applied()

    def apply_controls(self, cmd: ApplyControls) -> ControlsApplied:
        """The work's value, each control addressed to the hold applied while it ran; the work's error propagates."""
        return ControlsApplied(self._holds.controlled(cmd))

    async def apply_controls_async(self, cmd: ApplyControlsAsync) -> ControlsApplied:
        """The awaited work's value, each control addressed to the hold applied while it ran; the work's error and a
        cancellation propagate."""
        return ControlsApplied(await self._holds.controlled_async(cmd))

    def record_run(self, cmd: RecordRun) -> RecordRowResult:
        """`Recorded()` once the run row is written; `RecordRefused` when the store gave up after its retries or this
        process holds no run. Any other exception, `LeaseLostError` among them, propagates."""
        try:
            self._holds.record_run(cmd)
        except (StoreBusyError, NoRunOpenError) as error:
            return RecordRefused(kind=type(error).__name__, message=str(error))
        return Recorded()

    def record_story(self, cmd: RecordStory) -> RecordRowResult:
        """`Recorded()` once the story row is written; `RecordRefused` when the store gave up after its retries or this
        process holds no run. Any other exception, `LeaseLostError` among them, propagates."""
        try:
            self._holds.record_story(cmd)
        except (StoreBusyError, NoRunOpenError) as error:
            return RecordRefused(kind=type(error).__name__, message=str(error))
        return Recorded()

    def record_subtask_row(self, cmd: RecordSubtaskRow) -> RecordRowResult:
        """`Recorded()` once the subtask row is written; `RecordRefused` when the store gave up after its retries or this
        process holds no run. Any other exception, `LeaseLostError` among them, propagates."""
        try:
            self._holds.record_subtask_row(cmd)
        except (StoreBusyError, NoRunOpenError) as error:
            return RecordRefused(kind=type(error).__name__, message=str(error))
        return Recorded()

    def record_attempt(self, cmd: RecordAttempt) -> RecordRowResult:
        """`Recorded()` once the attempt row is written; `RecordRefused` when the store gave up after its retries or this
        process holds no run. Any other exception, `LeaseLostError` among them, propagates."""
        try:
            self._holds.record_attempt(cmd)
        except (StoreBusyError, NoRunOpenError) as error:
            return RecordRefused(kind=type(error).__name__, message=str(error))
        return Recorded()

    def show_checkpoint(self, cmd: ShowCheckpoint) -> ShowCheckpointResult:
        """`CheckpointShown` with the held run's checkpoint or `None`; `RecordRefused` when this process holds no run
        or the store gave up. Any other exception propagates."""
        try:
            return CheckpointShown(self._holds.latest_checkpoint(cmd))
        except (StoreBusyError, NoRunOpenError) as error:
            return RecordRefused(kind=type(error).__name__, message=str(error))
```


- [ ] **Step 9: Wire the composition's runstore**

In `unlit/bootstrap/app.py`, `_runstore`: import `DbRunHolds` (`unlit.modules.runstore.adapters.db_run_holds`),
`DbRunRows`, `DbCheckpoints`, `DbOutbox` (their `runstore/adapters` modules) and `HoldService`; drop the
`ClosedRunJournal` import. After `processes = LocalProcesses()` add:

```python
    holds = DbRunHolds(
        client=run_store,
        database=database,
        projects=projects,
        leases=leases,
        events=events,
        rows=DbRunRows(run_store),
        checkpoints=DbCheckpoints(run_store),
        outbox=DbOutbox(run_store),
        queries=queries,
        clock=clock,
        ids=ids,
        processes=processes,
    )
```

and in the `RunstoreController(...)` call replace `journal=JournalService(ClosedRunJournal()),` with
`journal=JournalService(holds),` and add `holds=HoldService(holds, folders),`. `ClosedRunJournal` keeps its own test.

- [ ] **Step 10: Run the tests to see them pass**

Run: `uv run pytest tests/modules/runstore -q`
Expected: PASS, the new tables included.

- [ ] **Step 11: Gates**

Run: `uv run ruff check && uv run xarch check --strict && uv run pytest -q`
Expected: all green. A `strict:` finding on a `HoldService` method that only forwards: follow its `fix:` line; the
command-unpacking shape above is the one `JournalService` already passes with.

- [ ] **Step 12: Commit**

```bash
git add unlit/modules/runstore tests/modules/runstore unlit/bootstrap/app.py
git commit -m "feat(runstore): hold, adopt, release, controls and the held run's rows are use cases of the contract"
```

---

### Task 3: `runstore` — the reads: `RunReads`, `DbRunReads`, their use cases

Part A2. Reads of any run of a repository's project, made on `RunsDatabase.reading()` so a missing database file is
read as empty and never created; liveness is judged by the service (`RepoReadService._liveness`) as the read commands
already judge it.

**Files:**
- Create: `unlit/modules/runstore/application/ports/run_reads.py`
- Create: `unlit/modules/runstore/adapters/db_run_reads.py`
- Create: `unlit/modules/runstore/application/services/record_read_service.py`
- Modify: `unlit/modules/runstore/contract/commands.py`, `results.py`, `__init__.py`, `application/controller.py`,
  `tests/modules/runstore/application/helpers.py`, `unlit/bootstrap/app.py` (`_runstore`)
- Test: `tests/modules/runstore/adapters/test_db_run_reads.py` (unit), `tests/modules/runstore/application/test_record_reads.py`
  (integration)

**Interfaces:**
- Consumes: `DbRunHolds` (Task 1, to write rows in the adapter test), `holder_entry`, `saved_entry` (Task 2),
  `RepoReadService` (`_root`, `_liveness`).
- Produces:
  - `RunReads` (port): `load_run(root: Path, run_id: str) -> Mapping[str, Any] | None`,
    `recorded_run(run_id: str) -> Mapping[str, Any]`, `latest_open_checkpoint(card_id: str, workflow: str) -> Checkpoint
    | None`, `checkpoint_cards(run_id: str) -> list[tuple[str, str]]`, `live_claim(root: Path, keys: Sequence[str],
    excluding: str | None, is_live: Callable[[LeaseRow], bool]) -> tuple[str, LeaseRow] | None`,
    `live_lease(run_id: str, is_live: Callable[[LeaseRow], bool]) -> LeaseRow | None`.
  - `DbRunReads(*, database, projects, leases, events, checkpoints, outbox, queries, replay)`.
  - commands `LocateRepo(repo_dir)`, `LoadRun(repo_dir, run_id)`, `ReadRecordedRun(run_id)`,
    `ShowOpenCheckpoint(card_id, workflow)`, `ListCheckpointCards(run_id)`, `FindLiveClaim(repo_dir, keys: tuple[str,
    ...], excluding: str | None)`, `ShowLiveLease(repo_dir, run_id)`;
  - results `ReadRefused(kind, message)`, `RepoLocated(root: Path)`, `RunLoaded(run: Mapping[str, Any] | None)`,
    `RunRecorded(run: Mapping[str, Any])`, `RecordedUnreadable(reason: str)`, `CheckpointCardsShown(pairs:
    tuple[tuple[str, str], ...])`, `ClaimFound(claim: ClaimEntry | None)`, `LeaseShown(holder: HolderEntry | None)`;
    unions `LocateRepoResult = RepoLocated | ReadRefused`, `LoadRunResult = RunLoaded | ReadRefused`,
    `ReadRecordedRunResult = RunRecorded | RecordedUnreadable`, `ShowOpenCheckpointResult = CheckpointShown |
    ReadRefused`, `ListCheckpointCardsResult = CheckpointCardsShown | ReadRefused`, `FindLiveClaimResult = ClaimFound |
    ReadRefused`, `ShowLiveLeaseResult = LeaseShown | ReadRefused`.
  - `RunstoreController` methods `locate_repo`, `load_run`, `read_recorded_run`, `show_open_checkpoint`,
    `list_checkpoint_cards`, `find_live_claim`, `show_live_lease`; `__init__` gains the keyword `reads:
    RecordReadService`.

`ReadRecordedRun` names no repository: a run's events are keyed by its id alone, and the `RecordedRuns` port it serves
(Task 10) is asked by id. This is the one rename from the spec's table.

- [ ] **Step 1: Write the failing adapter tests**

Create `tests/modules/runstore/adapters/test_db_run_reads.py`:

```python
from datetime import UTC, datetime
from pathlib import Path

import pytest

from unlit.infra.clock import SystemClock
from unlit.infra.files import LocalFiles
from unlit.infra.ids import RandomIds
from unlit.infra.processes import LocalProcesses
from unlit.infra.sql.client import SqliteClient
from unlit.modules.runs.contract import Run, StoryRun, SubtaskRun
from unlit.modules.runstore.adapters.db_checkpoints import DbCheckpoints
from unlit.modules.runstore.adapters.db_events import DbEvents
from unlit.modules.runstore.adapters.db_leases import DbLeases
from unlit.modules.runstore.adapters.db_outbox import DbOutbox
from unlit.modules.runstore.adapters.db_projects import DbProjects
from unlit.modules.runstore.adapters.db_run_holds import DbRunHolds
from unlit.modules.runstore.adapters.db_run_reads import DbRunReads
from unlit.modules.runstore.adapters.db_run_rows import DbRunRows
from unlit.modules.runstore.adapters.run_queries import RunQueries
from unlit.modules.runstore.adapters.run_replay import RunReplay
from unlit.modules.runstore.adapters.runs_database import RunsDatabase
from unlit.modules.runstore.domain.errors import JournalError
from unlit.modules.runstore.domain.published import CheckpointEntry

RUN = "20261204T000000Z-aaaaaaaa"
OTHER = "20261204T000001Z-bbbbbbbb"
NOW = datetime(2026, 12, 4, 9, 0, tzinfo=UTC)


class World:
    """A run database under `tmp_path` with two repositories, `repo` and `elsewhere`, written through `holds` and read
    through `reads`."""

    def __init__(self, tmp_path: Path) -> None:
        self.path = tmp_path / "data" / "unlit" / "runs.db"
        self.repo = tmp_path / "repo"
        self.elsewhere = tmp_path / "elsewhere"
        self.repo.mkdir()
        self.elsewhere.mkdir()
        client = SqliteClient(self.path, ())
        database = RunsDatabase(self.path, RandomIds())
        projects = DbProjects(client, LocalFiles())
        parts = {
            "database": database, "projects": projects, "leases": DbLeases(client), "events": DbEvents(client),
            "checkpoints": DbCheckpoints(client), "outbox": DbOutbox(client), "queries": RunQueries(client),
        }
        self.holds = DbRunHolds(
            client=client, rows=DbRunRows(client), clock=SystemClock(), ids=RandomIds(), processes=LocalProcesses(),
            **parts,
        )
        self.reads = DbRunReads(replay=RunReplay(), **parts)

    def recorded(self, repo: Path, run_id: str = RUN, claims: tuple[str, ...] = ()) -> str:
        token = self.holds.hold(repo, run_id, claims)
        self.holds.record_run(Run(
            id=run_id, workflow="task", repo_dir=repo, base_branch="main", branch_prefix="m5", status="started",
            started_at=NOW,
        ).model_dump(mode="json"))
        self.holds.record_story(StoryRun(card_id="s1", title="Story", level=0).model_dump(mode="json"))
        self.holds.record_subtask_row("s1", SubtaskRun(card_id="c1", branch="m5/c1", base_branch="main").model_dump(mode="json"))
        return token


@pytest.fixture
def world(tmp_path: Path) -> World:
    return World(tmp_path)


def test_load_run_answers_the_projects_run_as_json(world: World) -> None:
    world.holds.release(world.recorded(world.repo), failed=False)
    loaded = world.reads.load_run(world.repo, RUN)
    assert loaded is not None and (loaded["id"], loaded["stories"][0]["subtasks"][0]["card_id"]) == (RUN, "c1")


def test_load_run_of_another_projects_run_is_none(world: World) -> None:
    world.holds.release(world.recorded(world.repo), failed=False)
    assert (world.reads.load_run(world.elsewhere, RUN), world.reads.load_run(world.repo, OTHER)) == (None, None)


def test_reads_of_a_missing_database_create_nothing(world: World) -> None:
    answers = (
        world.reads.load_run(world.repo, RUN),
        world.reads.live_claim(world.repo, ["card:c1"], None, lambda row: True),
        world.reads.live_lease(RUN, lambda row: True),
        world.reads.checkpoint_cards(RUN),
    )
    assert (answers, world.path.exists()) == ((None, None, None, []), False)


def test_the_recorded_run_is_its_events_replayed(world: World) -> None:
    world.holds.release(world.recorded(world.repo), failed=False)
    recorded = world.reads.recorded_run(RUN)
    assert (recorded["id"], [story["card_id"] for story in recorded["stories"]]) == (RUN, ["s1"])


def test_a_run_with_no_events_is_a_journal_error(world: World) -> None:
    world.holds.release(world.recorded(world.repo), failed=False)
    with pytest.raises(JournalError):
        world.reads.recorded_run(OTHER)


def test_a_live_claim_is_the_first_held_key_of_another_run(world: World) -> None:
    token = world.recorded(world.repo, claims=("card:c1",))
    found = world.reads.live_claim(world.repo, ["card:c2", "card:c1"], None, lambda row: True)
    own = world.reads.live_claim(world.repo, ["card:c1"], RUN, lambda row: True)
    dead = world.reads.live_claim(world.repo, ["card:c1"], None, lambda row: False)
    elsewhere = world.reads.live_claim(world.elsewhere, ["card:c1"], None, lambda row: True)
    world.holds.release(token, failed=False)
    assert found is not None and (found[0], found[1].run_id, own, dead, elsewhere) == ("card:c1", RUN, None, None, None)


def test_a_live_lease_is_answered_only_while_live(world: World) -> None:
    token = world.recorded(world.repo)
    live = world.reads.live_lease(RUN, lambda row: True)
    dead = world.reads.live_lease(RUN, lambda row: False)
    world.holds.release(token, failed=False)
    assert (live is not None and live.token, dead, world.reads.live_lease(RUN, lambda row: True)) == (token, None, None)


def test_checkpoint_reads_answer_the_saved_rows(world: World) -> None:
    token = world.recorded(world.repo)
    world.holds.save_checkpoint("c1", CheckpointEntry("task", "d1", "turn", {"name": "a"}, NOW, None))
    world.holds.release(token, failed=False)
    opened = world.reads.latest_open_checkpoint("c1", "task")
    assert (world.reads.checkpoint_cards(RUN), opened is not None and opened.reason) == ([("c1", "task")], "turn")
```

- [ ] **Step 2: Run them to see them fail**

Run: `uv run pytest tests/modules/runstore/adapters/test_db_run_reads.py -q`
Expected: FAIL at collection, `ModuleNotFoundError: ... adapters.db_run_reads`.

- [ ] **Step 3: Write the port and the adapter**

Create `unlit/modules/runstore/application/ports/run_reads.py`:

```python
from collections.abc import Callable, Mapping, Sequence
from pathlib import Path
from typing import Any, Protocol

from unlit.modules.runstore.domain.checkpoint_row import Checkpoint
from unlit.modules.runstore.domain.lease_row import LeaseRow


class RunReads(Protocol):
    """Reads of the run records, any process's, with no hold. `root` is a located repository folder. A missing
    database is read as empty and never created; no read writes, takes a lease or creates a project."""

    def load_run(self, root: Path, run_id: str) -> Mapping[str, Any] | None:
        """The run `run_id` of `root`'s project as its projection holds it, as `Run.model_dump(mode="json")` gives it;
        `None` when the project has no such run."""
        ...

    def recorded_run(self, run_id: str) -> Mapping[str, Any]:
        """The run `run_id` as its node events replay to, never the projection, as `Run.model_dump(mode="json")` gives
        it. `JournalError` when it has no event; a replay's own error propagates."""
        ...

    def latest_open_checkpoint(self, card_id: str, workflow: str) -> Checkpoint | None:
        """The newest open checkpoint of `card_id` under `workflow`, across every run, or `None`."""
        ...

    def checkpoint_cards(self, run_id: str) -> list[tuple[str, str]]:
        """Each `(card_id, workflow)` with a checkpoint under `run_id`, once, ordered by card then workflow."""
        ...

    def live_claim(
        self, root: Path, keys: Sequence[str], excluding: str | None, is_live: Callable[[LeaseRow], bool]
    ) -> tuple[str, LeaseRow] | None:
        """The first key of `keys` another run of `root`'s project holds under a lease `is_live` judges live, with that
        lease; the rows of `excluding` are never a conflict; `None` when no key is so held or the project is unknown."""
        ...

    def live_lease(self, run_id: str, is_live: Callable[[LeaseRow], bool]) -> LeaseRow | None:
        """The lease of `run_id` when `is_live` judges it live, else `None`."""
        ...
```

Create `unlit/modules/runstore/adapters/db_run_reads.py`:

```python
from collections.abc import Callable, Mapping, Sequence
from pathlib import Path
from typing import Any

from unlit.modules.runstore.adapters.db_checkpoints import DbCheckpoints
from unlit.modules.runstore.adapters.db_events import DbEvents
from unlit.modules.runstore.adapters.db_leases import DbLeases
from unlit.modules.runstore.adapters.db_outbox import DbOutbox
from unlit.modules.runstore.adapters.db_projects import DbProjects
from unlit.modules.runstore.adapters.run_queries import RunQueries
from unlit.modules.runstore.adapters.run_replay import RunReplay
from unlit.modules.runstore.adapters.runs_database import RunsDatabase
from unlit.modules.runstore.domain.checkpoint_row import Checkpoint
from unlit.modules.runstore.domain.errors import JournalError
from unlit.modules.runstore.domain.lease_row import LeaseRow


class DbRunReads:
    """`RunReads` over the run database, each read inside one `RunsDatabase.reading()` snapshot."""

    def __init__(
        self,
        *,
        database: RunsDatabase,
        projects: DbProjects,
        leases: DbLeases,
        events: DbEvents,
        checkpoints: DbCheckpoints,
        outbox: DbOutbox,
        queries: RunQueries,
        replay: RunReplay,
    ) -> None:
        self._database = database
        self._projects = projects
        self._leases = leases
        self._events = events
        self._checkpoints = checkpoints
        self._outbox = outbox
        self._queries = queries
        self._replay = replay

    def load_run(self, root: Path, run_id: str) -> Mapping[str, Any] | None:
        """The run of `root`'s project, dumped as JSON, or `None`."""
        with self._database.reading() as connection:
            project = self._projects.lookup(root, connection=connection)
            if project is None or self._queries.run_project_id(run_id, connection=connection) != project:
                return None
            run = self._queries.load_run(run_id, connection=connection)
        return None if run is None else run.model_dump(mode="json")

    def recorded_run(self, run_id: str) -> Mapping[str, Any]:
        """The replay of `run_id`'s node events, dumped as JSON; `JournalError` when there is none."""
        with self._database.reading() as connection:
            lines = self._events.run_lines(run_id, connection=connection)
        if not lines:
            raise JournalError(f"run {run_id!r} has no events")
        return self._replay.replay(lines).model_dump(mode="json")

    def latest_open_checkpoint(self, card_id: str, workflow: str) -> Checkpoint | None:
        """The newest open checkpoint of `card_id` under `workflow`."""
        with self._database.reading() as connection:
            return self._checkpoints.latest_open_checkpoint(card_id, workflow, connection=connection)

    def checkpoint_cards(self, run_id: str) -> list[tuple[str, str]]:
        """The `(card, workflow)` pairs `run_id` saved checkpoints under."""
        with self._database.reading() as connection:
            return self._checkpoints.checkpoint_cards(run_id, connection=connection)

    def live_claim(
        self, root: Path, keys: Sequence[str], excluding: str | None, is_live: Callable[[LeaseRow], bool]
    ) -> tuple[str, LeaseRow] | None:
        """The first live conflict of `keys` in `root`'s project, or `None`; an unknown project reads nothing more."""
        with self._database.reading() as connection:
            project = self._projects.lookup(root, connection=connection)
        if project is None:
            return None
        conflicts = self._leases.claim_conflicts(keys, project_id=project, is_live=is_live, run_id=excluding)
        return conflicts[0] if conflicts else None

    def live_lease(self, run_id: str, is_live: Callable[[LeaseRow], bool]) -> LeaseRow | None:
        """`run_id`'s lease row when live, else `None`."""
        with self._database.reading() as connection:
            row = self._leases.read_lease(run_id, connection=connection)
        return row if row is not None and is_live(row) else None
```

`is_live(row)` calls a parameter annotated as a callable. `DbLeases.claim_conflicts` and `RunsDatabase` already take
`is_live` the same way and the guard passes them in `adapters/`; if `uv run xarch check --strict` refuses
`live_lease`, pass `is_live` on to a `DbLeases` read instead of calling it (add no new guard exception).

Run: `uv run pytest tests/modules/runstore/adapters/test_db_run_reads.py -q` — Expected: PASS, 8 tests.

- [ ] **Step 4: Write the failing controller tests**

In `tests/modules/runstore/application/helpers.py` add the parameter `reads: RunReads | None = None,` after `holds`
(import `RunReads` and `RecordReadService`) and pass:

```python
        reads=RecordReadService(
            reader=Mock(spec=RunReads) if reads is None else reads, folders=folders, clock=clock, processes=processes
        ),
```

Create `tests/modules/runstore/application/test_record_reads.py`:

```python
"""Use cases: locate a repository, and read a run, its recorded events, its checkpoints, its live claims and lease."""
from datetime import UTC, datetime, timedelta
from pathlib import Path
from unittest.mock import Mock, call

import pytest

from tests.fakes.fake_clock import FakeClock
from tests.fakes.fake_processes import FakeProcesses
from tests.fakes.fake_repo_folders import FakeRepoFolders
from tests.modules.runstore.application.helpers import HERE, NOW, controller
from unlit.modules.runstore.application.ports.run_reads import RunReads
from unlit.modules.runstore.contract import (
    CheckpointCardsShown,
    CheckpointEntry,
    CheckpointShown,
    ClaimEntry,
    ClaimFound,
    FindLiveClaim,
    HolderEntry,
    LeaseShown,
    ListCheckpointCards,
    LoadRun,
    LocateRepo,
    ReadRecordedRun,
    ReadRefused,
    RecordedUnreadable,
    RepoLocated,
    RunLoaded,
    RunRecorded,
    SavedEntry,
    ShowLiveLease,
    ShowOpenCheckpoint,
)
from unlit.modules.runstore.domain.checkpoint_row import Checkpoint
from unlit.modules.runstore.domain.errors import JournalError, StoreBusyError
from unlit.modules.runstore.domain.lease_row import LeaseRow

GIVEN = Path("~/repo")
ROOT = Path("/home/me/repo")
NOWHERE = Path("/nowhere")
NOT_A_FOLDER = "--repo-dir '/nowhere' is not a directory (resolved to /nowhere)"
BUSY = StoreBusyError("read", 1, 5.0)
FRESH = LeaseRow("r9", "t9", 77, "elsewhere", NOW, NOW, True)
STALE = LeaseRow("r9", "t9", 77, "elsewhere", NOW, NOW - timedelta(minutes=5), True)


def a_controller(reads: Mock):
    return controller(
        folders=FakeRepoFolders({GIVEN: ROOT}, {ROOT}), reads=reads, clock=FakeClock(NOW),
        processes=FakeProcesses(HERE, {}),
    )


@pytest.mark.parametrize("when, then", [
    pytest.param(LocateRepo(GIVEN), RepoLocated(ROOT), id="located"),
    pytest.param(LocateRepo(NOWHERE), ReadRefused("RepoDirError", NOT_A_FOLDER), id="refused"),
])
def test_locate_repo_result(when, then):
    assert a_controller(Mock(spec=RunReads)).locate_repo(when) == then


@pytest.mark.parametrize("given, when, then", [
    pytest.param({"id": "r1"}, LoadRun(GIVEN, "r1"), RunLoaded({"id": "r1"}), id="loaded"),
    pytest.param(None, LoadRun(GIVEN, "r1"), RunLoaded(None), id="none"),
    pytest.param(BUSY, LoadRun(GIVEN, "r1"), ReadRefused("StoreBusyError", str(BUSY)), id="refused busy"),
    pytest.param(None, LoadRun(NOWHERE, "r1"), ReadRefused("RepoDirError", NOT_A_FOLDER), id="refused no folder"),
])
def test_load_run_result(given, when, then):
    reads = Mock(spec=RunReads)
    reads.load_run.side_effect = given if isinstance(given, BaseException) else None
    reads.load_run.return_value = given
    assert a_controller(reads).load_run(when) == then


@pytest.mark.parametrize("given, then", [
    pytest.param({"id": "r1"}, RunRecorded({"id": "r1"}), id="recorded"),
    pytest.param(JournalError("run 'r1' has no events"), RecordedUnreadable("JournalError: run 'r1' has no events"),
                 id="unreadable"),
    pytest.param(ValueError("bad line"), RecordedUnreadable("ValueError: bad line"), id="unreadable value"),
])
def test_read_recorded_run_result(given, then):
    reads = Mock(spec=RunReads)
    reads.recorded_run.side_effect = given if isinstance(given, BaseException) else None
    reads.recorded_run.return_value = given
    assert a_controller(reads).read_recorded_run(ReadRecordedRun("r1")) == then


@pytest.mark.parametrize("given, then", [
    pytest.param(None, CheckpointShown(None), id="none"),
    pytest.param(
        Checkpoint("r1", "c1", 1, "task", "d1", "parked", {}, NOW),
        CheckpointShown(SavedEntry("r1", "c1", 1, CheckpointEntry("task", "d1", "parked", {}, NOW, None))), id="shown",
    ),
    pytest.param(BUSY, ReadRefused("StoreBusyError", str(BUSY)), id="refused"),
])
def test_show_open_checkpoint_result(given, then):
    reads = Mock(spec=RunReads)
    reads.latest_open_checkpoint.side_effect = given if isinstance(given, BaseException) else None
    reads.latest_open_checkpoint.return_value = given
    assert a_controller(reads).show_open_checkpoint(ShowOpenCheckpoint("c1", "task")) == then


@pytest.mark.parametrize("given, then", [
    pytest.param([("c1", "task")], CheckpointCardsShown((("c1", "task"),)), id="shown"),
    pytest.param(BUSY, ReadRefused("StoreBusyError", str(BUSY)), id="refused"),
])
def test_list_checkpoint_cards_result(given, then):
    reads = Mock(spec=RunReads)
    reads.checkpoint_cards.side_effect = given if isinstance(given, BaseException) else None
    reads.checkpoint_cards.return_value = given
    assert a_controller(reads).list_checkpoint_cards(ListCheckpointCards("r1")) == then


@pytest.mark.parametrize("given, when, then", [
    pytest.param(("card:c1", FRESH), FindLiveClaim(GIVEN, ("card:c1",), None),
                 ClaimFound(ClaimEntry("card:c1", HolderEntry("r9", 77, "elsewhere", NOW))), id="found"),
    pytest.param(None, FindLiveClaim(GIVEN, ("card:c1",), "r1"), ClaimFound(None), id="none"),
    pytest.param(None, FindLiveClaim(NOWHERE, ("card:c1",), None), ReadRefused("RepoDirError", NOT_A_FOLDER), id="refused"),
])
def test_find_live_claim_result(given, when, then):
    reads = Mock(spec=RunReads)
    reads.live_claim.return_value = given
    assert a_controller(reads).find_live_claim(when) == then


def test_find_live_claim_judges_liveness_at_the_clocks_now_on_this_host():
    reads = Mock(spec=RunReads)
    reads.live_claim.return_value = None
    a_controller(reads).find_live_claim(FindLiveClaim(GIVEN, ("card:c1",), "r1"))
    (root, keys, excluding, is_live), _ = reads.live_claim.call_args
    assert ((root, keys, excluding), is_live(FRESH), is_live(STALE)) == ((ROOT, ("card:c1",), "r1"), True, False)


@pytest.mark.parametrize("given, then", [
    pytest.param(FRESH, LeaseShown(HolderEntry("r9", 77, "elsewhere", NOW)), id="live"),
    pytest.param(None, LeaseShown(None), id="none"),
    pytest.param(BUSY, ReadRefused("StoreBusyError", str(BUSY)), id="refused"),
])
def test_show_live_lease_result(given, then):
    reads = Mock(spec=RunReads)
    reads.live_lease.side_effect = given if isinstance(given, BaseException) else None
    reads.live_lease.return_value = given
    assert a_controller(reads).show_live_lease(ShowLiveLease(GIVEN, "r9")) == then
    assert reads.live_lease.call_args_list[0].args[0] == "r9"
```

(`HERE` and `NOW` are already defined in `helpers.py`; `FakeProcesses(HERE, {})` is how `helpers.controller` builds it.)

- [ ] **Step 5: Run them to see them fail**

Run: `uv run pytest tests/modules/runstore/application/test_record_reads.py -q`
Expected: FAIL at collection, `ImportError: cannot import name 'CheckpointCardsShown'`.

- [ ] **Step 6: Commands, results, service, controller**

Append to `commands.py`:

```python
@dataclass(frozen=True)
class LocateRepo:
    """Locate the repository `repo_dir` (as typed): `~` expanded, made absolute, symlinks followed."""

    repo_dir: Path


@dataclass(frozen=True)
class LoadRun:
    """Read the run `run_id` of the project of the repository `repo_dir` (as typed) as its projection holds it."""

    repo_dir: Path
    run_id: str


@dataclass(frozen=True)
class ReadRecordedRun:
    """Read the run `run_id` as its events last recorded it, never a projection."""

    run_id: str


@dataclass(frozen=True)
class ShowOpenCheckpoint:
    """Show the newest open checkpoint of the card `card_id` saved under `workflow`, across every run."""

    card_id: str
    workflow: str


@dataclass(frozen=True)
class ListCheckpointCards:
    """List each `(card_id, workflow)` the run `run_id` saved a checkpoint under."""

    run_id: str


@dataclass(frozen=True)
class FindLiveClaim:
    """Find the first key of `keys` another run of the project of `repo_dir` (as typed) holds under a live lease; the
    rows of the run `excluding` are never a conflict."""

    repo_dir: Path
    keys: tuple[str, ...]
    excluding: str | None


@dataclass(frozen=True)
class ShowLiveLease:
    """Show the lease of the run `run_id` while it is live, as the repository `repo_dir` (as typed) asks."""

    repo_dir: Path
    run_id: str
```

Append to `results.py`:

```python
@dataclass(frozen=True)
class ReadRefused:
    """The read was refused: `kind` is the refusing error's class name, `message` its text."""

    kind: str
    message: str


@dataclass(frozen=True)
class RepoLocated:
    """The repository folder, absolute and real."""

    root: Path


@dataclass(frozen=True)
class RunLoaded:
    """The run as `Run.model_dump(mode="json")` gives it, `None` when the project holds no such run."""

    run: Mapping[str, Any] | None


@dataclass(frozen=True)
class RunRecorded:
    """The run as its events last recorded it, as `Run.model_dump(mode="json")` gives it."""

    run: Mapping[str, Any]


@dataclass(frozen=True)
class RecordedUnreadable:
    """The run's records cannot be read, a run with no events included: `reason` is `"<class>: <text>"`."""

    reason: str


@dataclass(frozen=True)
class CheckpointCardsShown:
    """Each `(card_id, workflow)` pair, once, ordered by card then workflow."""

    pairs: tuple[tuple[str, str], ...]


@dataclass(frozen=True)
class ClaimFound:
    """The first key held by another run's live lease, with its holder, or `None`."""

    claim: ClaimEntry | None


@dataclass(frozen=True)
class LeaseShown:
    """The run's live lease, or `None`."""

    holder: HolderEntry | None


LocateRepoResult = RepoLocated | ReadRefused

LoadRunResult = RunLoaded | ReadRefused

ReadRecordedRunResult = RunRecorded | RecordedUnreadable

ShowOpenCheckpointResult = CheckpointShown | ReadRefused

ListCheckpointCardsResult = CheckpointCardsShown | ReadRefused

FindLiveClaimResult = ClaimFound | ReadRefused

ShowLiveLeaseResult = LeaseShown | ReadRefused
```

(Add `from collections.abc import Mapping` and `from typing import Any` to `results.py`'s imports; export every new
name from `contract/__init__.py`.)

Create `unlit/modules/runstore/application/services/record_read_service.py`:

```python
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from unlit.modules.runstore.application.logic.holders import holder_entry, saved_entry
from unlit.modules.runstore.application.ports.run_reads import RunReads
from unlit.modules.runstore.application.services.repo_read_service import RepoReadService
from unlit.modules.runstore.contract import (
    FindLiveClaim,
    ListCheckpointCards,
    LoadRun,
    LocateRepo,
    ReadRecordedRun,
    ShowLiveLease,
    ShowOpenCheckpoint,
)
from unlit.modules.runstore.domain.published import ClaimEntry, HolderEntry, SavedEntry


class RecordReadService(RepoReadService[RunReads]):
    """The reads a run's driver makes of the records, each repository located first (`RepoDirError` when it is no
    folder), each lease judged live at one clock reading on this host."""

    def locate(self, cmd: LocateRepo) -> Path:
        """The located repository."""
        return self._root(cmd.repo_dir)

    def load_run(self, cmd: LoadRun) -> Mapping[str, Any] | None:
        """The command's run in the located repository's project, or `None`."""
        return self._reader.load_run(self._root(cmd.repo_dir), cmd.run_id)

    def recorded_run(self, cmd: ReadRecordedRun) -> Mapping[str, Any]:
        """The command's run as its events replay."""
        return self._reader.recorded_run(cmd.run_id)

    def open_checkpoint(self, cmd: ShowOpenCheckpoint) -> SavedEntry | None:
        """The command's newest open checkpoint, or `None`."""
        row = self._reader.latest_open_checkpoint(cmd.card_id, cmd.workflow)
        return None if row is None else saved_entry(row)

    def checkpoint_cards(self, cmd: ListCheckpointCards) -> tuple[tuple[str, str], ...]:
        """The command's run's checkpoint pairs."""
        return tuple(self._reader.checkpoint_cards(cmd.run_id))

    def live_claim(self, cmd: FindLiveClaim) -> ClaimEntry | None:
        """The command's first live conflict, or `None`."""
        found = self._reader.live_claim(self._root(cmd.repo_dir), cmd.keys, cmd.excluding, self._liveness())
        return None if found is None else ClaimEntry(found[0], holder_entry(found[1]))

    def live_lease(self, cmd: ShowLiveLease) -> HolderEntry | None:
        """The command's run's live lease, or `None`; the repository is located first."""
        self._root(cmd.repo_dir)
        row = self._reader.live_lease(cmd.run_id, self._liveness())
        return None if row is None else holder_entry(row)
```

In the controller, add the keyword parameter `reads: RecordReadService` (stored as `self._reads`), import
`JournalError`, and add one method per command, each in this shape (only the call and the success variant change):

```python
    def locate_repo(self, cmd: LocateRepo) -> LocateRepoResult:
        """`RepoLocated(root)`; `ReadRefused` with `RepoDirError` for a repository that is no folder."""
        try:
            return RepoLocated(self._reads.locate(cmd))
        except _REFUSED as error:
            return ReadRefused(type(error).__name__, str(error))

    def load_run(self, cmd: LoadRun) -> LoadRunResult:
        """`RunLoaded` with the run or `None`; `ReadRefused` for a repository that is no folder or a store refusal."""
        try:
            return RunLoaded(self._reads.load_run(cmd))
        except _REFUSED as error:
            return ReadRefused(type(error).__name__, str(error))

    def read_recorded_run(self, cmd: ReadRecordedRun) -> ReadRecordedRunResult:
        """`RunRecorded` with the replayed run; `RecordedUnreadable("<class>: <text>")` when its records cannot be
        read, a run with no events included."""
        try:
            return RunRecorded(self._reads.recorded_run(cmd))
        except (*_REFUSED, JournalError) as error:
            return RecordedUnreadable(f"{type(error).__name__}: {error}")

    def show_open_checkpoint(self, cmd: ShowOpenCheckpoint) -> ShowOpenCheckpointResult:
        """`CheckpointShown` with the newest open checkpoint or `None`; `ReadRefused` for a store refusal."""
        try:
            return CheckpointShown(self._reads.open_checkpoint(cmd))
        except _REFUSED as error:
            return ReadRefused(type(error).__name__, str(error))

    def list_checkpoint_cards(self, cmd: ListCheckpointCards) -> ListCheckpointCardsResult:
        """`CheckpointCardsShown` with the pairs; `ReadRefused` for a store refusal."""
        try:
            return CheckpointCardsShown(self._reads.checkpoint_cards(cmd))
        except _REFUSED as error:
            return ReadRefused(type(error).__name__, str(error))

    def find_live_claim(self, cmd: FindLiveClaim) -> FindLiveClaimResult:
        """`ClaimFound` with the first live conflict or `None`; `ReadRefused` for a repository that is no folder or a
        store refusal. Never creates the project."""
        try:
            return ClaimFound(self._reads.live_claim(cmd))
        except _REFUSED as error:
            return ReadRefused(type(error).__name__, str(error))

    def show_live_lease(self, cmd: ShowLiveLease) -> ShowLiveLeaseResult:
        """`LeaseShown` with the live lease or `None`; `ReadRefused` for a repository that is no folder or a store
        refusal. Never creates the project."""
        try:
            return LeaseShown(self._reads.live_lease(cmd))
        except _REFUSED as error:
            return ReadRefused(type(error).__name__, str(error))
```

- [ ] **Step 7: Wire it**

In `app.py` `_runstore`, import `DbRunReads`, `RecordReadService` and build, after `holds`:

```python
    reads = DbRunReads(
        database=database,
        projects=projects,
        leases=leases,
        events=events,
        checkpoints=DbCheckpoints(run_store),
        outbox=DbOutbox(run_store),
        queries=queries,
        replay=RunReplay(),
    )
```

and pass `reads=RecordReadService(reader=reads, folders=folders, clock=clock, processes=processes),` to
`RunstoreController(...)`.

- [ ] **Step 8: Run the tests, then the gates**

Run: `uv run pytest tests/modules/runstore -q` — Expected: PASS.
Run: `uv run ruff check && uv run xarch check --strict && uv run pytest -q` — Expected: all green.

- [ ] **Step 9: Commit**

```bash
git add unlit/modules/runstore tests/modules/runstore unlit/bootstrap/app.py
git commit -m "feat(runstore): reads of a repository's runs, recorded events, checkpoints, live claims and leases"
```

---

### Task 4: `runstore` — the outbox

Part A3. The outbox writes go into the held run's store (fenced by its lease); the pending read is a `RunReads` read.

**Files:**
- Modify: `unlit/modules/runstore/application/ports/run_holds.py` (already declares the three writes),
  `unlit/modules/runstore/adapters/db_run_holds.py`, `unlit/modules/runstore/application/ports/run_reads.py`,
  `unlit/modules/runstore/adapters/db_run_reads.py`, `hold_service.py`, `record_read_service.py`, contract, controller
- Test: `tests/modules/runstore/adapters/test_db_run_holds.py`, `test_db_run_reads.py` (append),
  `tests/modules/runstore/application/test_outbox.py` (create)

**Interfaces:**
- Produces: commands `EnqueueComment(run_id: str, card_id: str, key: str, body: str, now: datetime)`,
  `MarkCommentPosted(key: str, comment_id: str, now: datetime)`, `RecordCommentFailure(key: str)`,
  `PendingComments(run_id: str | None, card_ids: tuple[str, ...] | None)`; results `FailureCounted(attempts: int, limit:
  int)`, `CommentsPending(comments: tuple[QueuedEntry, ...])`, `RecordCommentFailureResult = FailureCounted |
  RecordRefused`, `PendingCommentsResult = CommentsPending | ReadRefused`; `EnqueueComment` and `MarkCommentPosted`
  answer `RecordRowResult`. Controller methods `enqueue_comment`, `mark_comment_posted`, `record_comment_failure`,
  `pending_comments`. `RunReads.pending_comments(run_id: str | None, card_ids: Sequence[str] | None) -> list[CommentRow]`.

- [ ] **Step 1: Write the failing adapter tests**

Append to `tests/modules/runstore/adapters/test_db_run_holds.py`:

```python
def test_an_outbox_write_outside_a_hold_is_refused_with_nothing_written(world: World) -> None:
    world.holds.release(world.holds.hold(world.repo, RUN, ()), failed=False)
    with pytest.raises(NoRunOpenError):
        world.holds.enqueue_comment(run_id=RUN, card_id="c1", key="k1", body="hello", now=NOW)
    assert DbOutbox(world.client).pending_comments() == []


def test_a_queued_comment_is_queued_once_then_posted(world: World) -> None:
    token = world.holds.hold(world.repo, RUN, ())
    world.holds.enqueue_comment(run_id=RUN, card_id="c1", key="k1", body="hello", now=NOW)
    world.holds.enqueue_comment(run_id=RUN, card_id="c1", key="k1", body="again", now=NOW)
    pending = DbOutbox(world.client).pending_comments()
    world.holds.mark_comment_posted("k1", "cm-1", NOW)
    world.holds.release(token, failed=False)
    assert ([row.body for row in pending], DbOutbox(world.client).pending_comments()) == (["hello"], [])


def test_failures_count_up_to_abandoned(world: World) -> None:
    token = world.holds.hold(world.repo, RUN, ())
    world.holds.enqueue_comment(run_id=RUN, card_id="c1", key="k1", body="hello", now=NOW)
    counts = [world.holds.record_comment_failure("k1") for _ in range(3)]
    unknown = world.holds.record_comment_failure("nope")
    world.holds.release(token, failed=False)
    assert (counts, unknown, DbOutbox(world.client).pending_comments()) == ([1, 2, 3], 0, [])
```

Append to `tests/modules/runstore/adapters/test_db_run_reads.py`:

```python
def test_pending_comments_filter_by_run_and_cards(world: World) -> None:
    token = world.recorded(world.repo)
    world.holds.enqueue_comment(run_id=RUN, card_id="c1", key="k1", body="one", now=NOW)
    world.holds.enqueue_comment(run_id=RUN, card_id="c2", key="k2", body="two", now=NOW)
    world.holds.release(token, failed=False)
    assert (
        [row.key for row in world.reads.pending_comments(RUN, None)],
        [row.key for row in world.reads.pending_comments(None, ["c2"])],
        world.reads.pending_comments(None, []),
        world.reads.pending_comments(OTHER, None),
    ) == (["k1", "k2"], ["k2"], [], [])
```

- [ ] **Step 2: Run them to see them fail**

Run: `uv run pytest tests/modules/runstore/adapters/test_db_run_holds.py tests/modules/runstore/adapters/test_db_run_reads.py -q`
Expected: FAIL, `AttributeError: 'DbRunHolds' object has no attribute 'enqueue_comment'`.

- [ ] **Step 3: Implement the adapters' outbox**

Add to `DbRunHolds` (import `datetime`):

```python
    def enqueue_comment(self, *, run_id: str, card_id: str, key: str, body: str, now: datetime) -> None:
        """Queue the comment through the newest open hold's store, once per key."""
        self._current().enqueue_comment(run_id=run_id, card_id=card_id, key=key, body=body, now=now)

    def mark_comment_posted(self, key: str, comment_id: str, now: datetime) -> None:
        """Mark `key` posted through the newest open hold's store."""
        self._current().mark_comment_posted(key, comment_id, now)

    def record_comment_failure(self, key: str) -> int:
        """Count one failed post of `key` through the newest open hold's store."""
        return self._current().record_comment_failure(key)
```

Add to the `RunReads` port:

```python
    def pending_comments(self, run_id: str | None, card_ids: Sequence[str] | None) -> list[CommentRow]:
        """Every `pending` comment, oldest first; `run_id` and `card_ids` narrow and AND, an empty `card_ids` matching
        nothing."""
        ...
```

(import `CommentRow` from `unlit.modules.runstore.domain.comment_row`), and to `DbRunReads`:

```python
    def pending_comments(self, run_id: str | None, card_ids: Sequence[str] | None) -> list[CommentRow]:
        """The pending comments, read in one snapshot."""
        with self._database.reading() as connection:
            return self._outbox.pending_comments(run_id, card_ids, connection=connection)
```

Run the two adapter test files — Expected: PASS.

- [ ] **Step 4: Write the failing controller tests**

Create `tests/modules/runstore/application/test_outbox.py`:

```python
"""Use cases: queue a board comment, mark it posted, count a failed post, list the pending ones."""
from datetime import UTC, datetime
from unittest.mock import Mock, call

import pytest

from tests.modules.runstore.application.helpers import controller
from unlit.modules.runstore.application.ports.run_holds import RunHolds
from unlit.modules.runstore.application.ports.run_reads import RunReads
from unlit.modules.runstore.contract import (
    CommentsPending,
    EnqueueComment,
    FailureCounted,
    MarkCommentPosted,
    PendingComments,
    QueuedEntry,
    ReadRefused,
    Recorded,
    RecordCommentFailure,
    RecordRefused,
)
from unlit.modules.runstore.domain.comment_row import CommentRow
from unlit.modules.runstore.domain.errors import NoRunOpenError, StoreBusyError

AT = datetime(2026, 12, 4, 9, 0, tzinfo=UTC)
NO_RUN = "this process holds no run to record into: a run's records are written by the process that runs it"
BUSY = StoreBusyError("read", 1, 5.0)


@pytest.mark.parametrize("given, then", [
    pytest.param(None, Recorded(), id="recorded"),
    pytest.param(NoRunOpenError(), RecordRefused("NoRunOpenError", NO_RUN), id="refused no run"),
])
def test_enqueue_comment_result(given, then):
    holds = Mock(spec=RunHolds)
    holds.enqueue_comment.side_effect = given
    result = controller(holds=holds).enqueue_comment(EnqueueComment("r1", "c1", "k1", "hello", AT))
    sent = call(run_id="r1", card_id="c1", key="k1", body="hello", now=AT)
    assert (result, holds.enqueue_comment.call_args_list) == (then, [sent])


@pytest.mark.parametrize("given, then", [
    pytest.param(None, Recorded(), id="recorded"),
    pytest.param(NoRunOpenError(), RecordRefused("NoRunOpenError", NO_RUN), id="refused no run"),
])
def test_mark_comment_posted_result(given, then):
    holds = Mock(spec=RunHolds)
    holds.mark_comment_posted.side_effect = given
    assert controller(holds=holds).mark_comment_posted(MarkCommentPosted("k1", "cm-1", AT)) == then


@pytest.mark.parametrize("given, then", [
    pytest.param(2, FailureCounted(2, 3), id="counted"),
    pytest.param(NoRunOpenError(), RecordRefused("NoRunOpenError", NO_RUN), id="refused no run"),
])
def test_record_comment_failure_result(given, then):
    holds = Mock(spec=RunHolds)
    holds.record_comment_failure.side_effect = given if isinstance(given, BaseException) else None
    holds.record_comment_failure.return_value = given
    assert controller(holds=holds).record_comment_failure(RecordCommentFailure("k1")) == then


@pytest.mark.parametrize("given, then", [
    pytest.param(
        [CommentRow("r1", "c1", "k1", "hello", "pending", None, 1)],
        CommentsPending((QueuedEntry("r1", "c1", "k1", "hello", 1),)), id="pending",
    ),
    pytest.param(BUSY, ReadRefused("StoreBusyError", str(BUSY)), id="refused"),
])
def test_pending_comments_result(given, then):
    reads = Mock(spec=RunReads)
    reads.pending_comments.side_effect = given if isinstance(given, BaseException) else None
    reads.pending_comments.return_value = given
    assert controller(reads=reads).pending_comments(PendingComments("r1", ("c1",))) == then
    assert reads.pending_comments.call_args_list == [call("r1", ("c1",))]
```

Run: `uv run pytest tests/modules/runstore/application/test_outbox.py -q` — Expected: FAIL, `ImportError`.

- [ ] **Step 5: Commands, results, services, controller**

Append to `commands.py` (import `datetime`):

```python
@dataclass(frozen=True)
class EnqueueComment:
    """Queue `body` for the card `card_id` of the run `run_id` under `key`, once, in the run this process holds."""

    run_id: str
    card_id: str
    key: str
    body: str
    now: datetime


@dataclass(frozen=True)
class MarkCommentPosted:
    """Record that the comment `key` is on the board as `comment_id`, posted at `now`."""

    key: str
    comment_id: str
    now: datetime


@dataclass(frozen=True)
class RecordCommentFailure:
    """Count one failed post of the comment `key`."""

    key: str


@dataclass(frozen=True)
class PendingComments:
    """List every pending comment, oldest first; `run_id` and `card_ids` narrow, `None` meaning not given."""

    run_id: str | None
    card_ids: tuple[str, ...] | None
```

Append to `results.py` (import `QueuedEntry`):

```python
@dataclass(frozen=True)
class FailureCounted:
    """The comment's failed posts, `attempts`, and the store's `limit`; at the limit it is never posted again."""

    attempts: int
    limit: int


@dataclass(frozen=True)
class CommentsPending:
    """The pending comments, oldest first."""

    comments: tuple[QueuedEntry, ...]


RecordCommentFailureResult = FailureCounted | RecordRefused

PendingCommentsResult = CommentsPending | ReadRefused
```

Add to `HoldService`:

```python
    def enqueue_comment(self, cmd: EnqueueComment) -> None:
        """Queue the command's comment in the held run."""
        self._reader.enqueue_comment(run_id=cmd.run_id, card_id=cmd.card_id, key=cmd.key, body=cmd.body, now=cmd.now)

    def mark_comment_posted(self, cmd: MarkCommentPosted) -> None:
        """Mark the command's comment posted."""
        self._reader.mark_comment_posted(cmd.key, cmd.comment_id, cmd.now)

    def record_comment_failure(self, cmd: RecordCommentFailure) -> int:
        """Count one failed post of the command's comment; the new count."""
        return self._reader.record_comment_failure(cmd.key)
```

Add to `RecordReadService` (import `QueuedEntry`):

```python
    def pending_comments(self, cmd: PendingComments) -> tuple[QueuedEntry, ...]:
        """The command's pending comments, oldest first."""
        rows = self._reader.pending_comments(cmd.run_id, cmd.card_ids)
        return tuple(QueuedEntry(row.run_id, row.card_id, row.key, row.body, row.failed_attempts) for row in rows)
```

Add to the controller (import `COMMENT_ATTEMPTS` from `unlit.modules.runstore.domain.comment_row`):

```python
    def enqueue_comment(self, cmd: EnqueueComment) -> RecordRowResult:
        """`Recorded()` once queued (a key already queued is left as it was); `RecordRefused` when this process holds
        no run or the store gave up. Any other exception propagates."""
        try:
            self._holds.enqueue_comment(cmd)
        except (StoreBusyError, NoRunOpenError) as error:
            return RecordRefused(kind=type(error).__name__, message=str(error))
        return Recorded()

    def mark_comment_posted(self, cmd: MarkCommentPosted) -> RecordRowResult:
        """`Recorded()` once marked; an unknown key changes nothing. `RecordRefused` as `enqueue_comment`."""
        try:
            self._holds.mark_comment_posted(cmd)
        except (StoreBusyError, NoRunOpenError) as error:
            return RecordRefused(kind=type(error).__name__, message=str(error))
        return Recorded()

    def record_comment_failure(self, cmd: RecordCommentFailure) -> RecordCommentFailureResult:
        """`FailureCounted` with the new count, 0 for an unknown key, and the limit; `RecordRefused` as
        `enqueue_comment`."""
        try:
            return FailureCounted(self._holds.record_comment_failure(cmd), COMMENT_ATTEMPTS)
        except (StoreBusyError, NoRunOpenError) as error:
            return RecordRefused(kind=type(error).__name__, message=str(error))

    def pending_comments(self, cmd: PendingComments) -> PendingCommentsResult:
        """`CommentsPending` with the pending comments, oldest first; `ReadRefused` for a store refusal."""
        try:
            return CommentsPending(self._reads.pending_comments(cmd))
        except _REFUSED as error:
            return ReadRefused(type(error).__name__, str(error))
```

Export every new name from `contract/__init__.py`.

- [ ] **Step 6: Run the tests, then the gates**

Run: `uv run pytest tests/modules/runstore -q` — Expected: PASS.
Run: `uv run ruff check && uv run xarch check --strict && uv run pytest -q` — Expected: all green.

- [ ] **Step 7: Commit**

```bash
git add unlit/modules/runstore tests/modules/runstore
git commit -m "feat(runstore): the outbox's queue, post, failure and pending use cases"
```

---

### Task 5: `runs` — `RunstoreRunRecords`, and the checkpoint's saved time and floor

Part B1. The `RunRecords` adapter over `RunstoreController`, bound to the repository `locate` answered (D2).
`RunCheckpoint` gains what the walker needs to continue a checkpoint (`test_orchestrate.md` Finding 12): its saved time
and its turn floor.

**Files:**
- Modify: `unlit/modules/runs/domain/resume.py` (`CheckpointFloor`; `RunCheckpoint.saved_at`, `RunCheckpoint.floor`)
- Modify: `unlit/modules/runstore/domain/published.py` (re-export `ControlRow`), `unlit/modules/runstore/contract/__init__.py`
- Create: `unlit/modules/runs/adapters/runstore_run_records.py`
- Test: `tests/modules/runs/domain/test_resume.py` (append), `tests/modules/runs/adapters/test_runstore_run_records.py`
  (unit; may import contracts, never fakes)

**Interfaces:**
- Consumes: every `RunstoreController` method of tasks 2-3 and `request_control(RequestControl) -> RequestControlResult`.
- Produces: `CheckpointFloor(phase: str, loop: int, source_run: str, floor: int)` in `unlit.modules.runs.domain.resume`;
  `RunCheckpoint(..., saved_at: datetime | None = None, floor: CheckpointFloor | None = None)`;
  `RunstoreRunRecords(runstore)` implementing `RunRecords`.

- [ ] **Step 1: Write the failing domain test**

Append to `tests/modules/runs/domain/test_resume.py` (import `CheckpointFloor`, `RunCheckpoint` and `datetime`, `UTC`
if the file does not already):

```python
def test_a_checkpoint_names_no_saved_time_and_no_floor_unless_given() -> None:
    bare = RunCheckpoint(run_id="r1", card_id="c1", seq=0, workflow="task", digest="d1", reason="turn", agent={})
    at = datetime(2026, 12, 4, tzinfo=UTC)
    full = RunCheckpoint(
        run_id="r1", card_id="c1", seq=0, workflow="task", digest="d1", reason="turn", agent={}, saved_at=at,
        floor=CheckpointFloor("implement", 0, "r0", 2),
    )
    assert ((bare.saved_at, bare.floor), (full.saved_at, full.floor)) == (
        (None, None), (at, CheckpointFloor("implement", 0, "r0", 2))
    )
```

Run: `uv run pytest tests/modules/runs/domain/test_resume.py -q` — Expected: FAIL, `ImportError: cannot import name
'CheckpointFloor'`.

- [ ] **Step 2: Add the fields**

In `unlit/modules/runs/domain/resume.py` (import `datetime` from `datetime`), above `RunCheckpoint`:

```python
@dataclass(frozen=True)
class CheckpointFloor:
    """The agent-phase turn a checkpoint names, `phase` on loop `loop`, and the run `source_run` and attempt count
    `floor` its floor came from. Equal by value."""

    phase: str
    loop: int
    source_run: str
    floor: int
```

and append two defaulted fields to `RunCheckpoint`, after `agent`, extending its docstring with one sentence:
"`saved_at` is when it was saved and `floor` the turn floor saved beside it, each `None` when the reader did not give
it.":

```python
    saved_at: datetime | None = None
    floor: CheckpointFloor | None = None
```

Run: `uv run pytest tests/modules/runs -q` — Expected: PASS (the existing constructions give neither field).

- [ ] **Step 3: Re-export `ControlRow`**

In `unlit/modules/runstore/domain/published.py` change `from unlit.modules.runstore.domain.lease_row import ControlRow`
to `from unlit.modules.runstore.domain.lease_row import ControlRow as ControlRow`, and export `ControlRow` from
`unlit/modules/runstore/contract/__init__.py` (import and `__all__`).

- [ ] **Step 4: Write the failing adapter tests**

Create `tests/modules/runs/adapters/test_runstore_run_records.py`:

```python
import asyncio
from datetime import UTC, datetime
from pathlib import Path

import pytest

from unlit.kernel.stop import StopSignal
from unlit.modules.runs.adapters.runstore_run_records import RunstoreRunRecords
from unlit.modules.runs.contract import Attempt, Dispatch, Run, StoryRun, SubtaskRun
from unlit.modules.runs.domain.claims import ClaimHolder, LeaseHolder
from unlit.modules.runs.domain.control_request import ControlRequest
from unlit.modules.runs.domain.errors import ClaimHeldError, ControlRefusedError, LeaseHeldError, RecordsRefusedError
from unlit.modules.runs.domain.resume import CheckpointFloor, RunCheckpoint
from unlit.modules.runstore.contract import (
    AdoptRun,
    Applied,
    ApplyControls,
    CheckpointCardsShown,
    CheckpointEntry,
    CheckpointShown,
    ClaimEntry,
    ClaimFound,
    ClaimHeld,
    ControlRecord,
    ControlRecorded,
    ControlRequestRefused,
    ControlRow,
    ControlsApplied,
    FindLiveClaim,
    FloorEntry,
    HandOffRun,
    HolderEntry,
    HoldRefused,
    HoldRun,
    LeaseHeld,
    LeaseLostError,
    LeaseNotHeld,
    LeaseShown,
    ListCheckpointCards,
    LoadRun,
    LocateRepo,
    ReadRefused,
    Recorded,
    RecordAttempt,
    RecordRefused,
    RecordRun,
    ReleaseHandedOff,
    ReleaseRun,
    RepoLocated,
    RequestControl,
    RunAdopted,
    RunHeld,
    RunLoaded,
    SavedEntry,
    SetLeaseHolder,
    ShowCheckpoint,
    ShowLiveLease,
    ShowOpenCheckpoint,
    ShowTakeover,
    TakeoverShown,
)

AT = datetime(2026, 12, 4, 9, 0, tzinfo=UTC)
ROOT = Path("/home/me/repo")
HOLDER = HolderEntry("r9", 77, "box", AT)
RUN = Run(id="r1", workflow="task", repo_dir=ROOT, base_branch="main", branch_prefix="m5", status="started", started_at=AT)
NOT_LOCATED = "no repository was located before the run's records were used"


class Stub:
    """A `RunstoreController` stand-in: each method answers `answers[name]`, raising it when it is an exception, and
    appends the command it was sent to `sent`."""

    def __init__(self, **answers: object) -> None:
        self.answers = answers
        self.sent: list[object] = []

    def __getattr__(self, name: str):
        def method(cmd: object) -> object:
            self.sent.append(cmd)
            answer = self.answers[name]
            if isinstance(answer, BaseException):
                raise answer
            return answer

        return method

    async def apply_controls_async(self, cmd: object) -> object:
        self.sent.append(cmd)
        return self.answers["apply_controls_async"]


def located(stub: Stub) -> RunstoreRunRecords:
    stub.answers.setdefault("locate_repo", RepoLocated(ROOT))
    records = RunstoreRunRecords(stub)
    records.locate(Path("~/repo"))
    stub.sent.clear()
    return records


@pytest.mark.parametrize("given, then", [
    pytest.param(RepoLocated(ROOT), ROOT, id="located"),
    pytest.param(ReadRefused("RepoDirError", "--repo-dir '/x' is not a directory (resolved to /x)"),
                 RecordsRefusedError("RepoDirError", "--repo-dir '/x' is not a directory (resolved to /x)"), id="refused"),
])
def test_locate_result(given, then):
    stub = Stub(locate_repo=given)
    if isinstance(then, BaseException):
        with pytest.raises(RecordsRefusedError) as refused:
            RunstoreRunRecords(stub).locate(Path("/x"))
        assert (refused.value.kind, refused.value.message) == (then.kind, then.message)
    else:
        assert RunstoreRunRecords(stub).locate(Path("~/repo")) == then
    assert stub.sent == [LocateRepo(Path("/x") if isinstance(then, BaseException) else Path("~/repo"))]


def test_a_hold_yields_its_token_and_releases_cleanly() -> None:
    stub = Stub(hold_run=RunHeld("t1"), release_run=Applied())
    with located(stub).hold("r1", ["card:c1"]) as token:
        assert token == "t1"
    assert stub.sent == [HoldRun(ROOT, "r1", ("card:c1",)), ReleaseRun("t1", False)]


def test_a_hold_whose_block_raised_releases_as_failed() -> None:
    stub = Stub(hold_run=RunHeld("t1"), release_run=Applied())
    with pytest.raises(KeyError), located(stub).hold("r1", ()):
        raise KeyError("boom")
    assert stub.sent[-1] == ReleaseRun("t1", True)


@pytest.mark.parametrize("given, raised", [
    pytest.param(LeaseHeld(HOLDER), LeaseHeldError(LeaseHolder("r9", 77, "box", AT)), id="lease held"),
    pytest.param(ClaimHeld(ClaimEntry("card:c1", HOLDER)), ClaimHeldError(ClaimHolder("card:c1", "r9", 77, "box", AT)),
                 id="claim held"),
    pytest.param(HoldRefused("StoreBusyError", "busy"), RecordsRefusedError("StoreBusyError", "busy"), id="refused"),
])
def test_a_refused_hold_raises_the_ports_error_and_releases_nothing(given, raised):
    stub = Stub(hold_run=given)
    with pytest.raises(type(raised)) as refused, located(stub).hold("r1", ()):
        pass
    assert (str(refused.value), stub.sent) == (str(raised), [HoldRun(ROOT, "r1", ())])


def test_a_hold_before_any_locate_is_refused_with_nothing_sent() -> None:
    stub = Stub()
    with pytest.raises(RecordsRefusedError) as refused, RunstoreRunRecords(stub).hold("r1", ()):
        pass
    assert ((refused.value.kind, refused.value.message), stub.sent) == (("RepoDirError", NOT_LOCATED), [])


@pytest.mark.parametrize("given, raised", [
    pytest.param(RunAdopted(), None, id="adopted"),
    pytest.param(LeaseNotHeld("LeaseLostError", "lost"), RecordsRefusedError("LeaseLostError", "lost"), id="not held"),
])
def test_adopt_result(given, raised):
    stub = Stub(adopt_run=given, release_run=Applied())
    if raised is None:
        with located(stub).adopt("r1", "t1"):
            pass
        assert stub.sent == [AdoptRun(ROOT, "r1", "t1"), ReleaseRun("t1", False)]
    else:
        with pytest.raises(RecordsRefusedError) as refused, located(stub).adopt("r1", "t1"):
            pass
        assert ((refused.value.kind, refused.value.message), stub.sent) == (("LeaseLostError", "lost"), [AdoptRun(ROOT, "r1", "t1")])


def test_hand_off_holder_and_release_are_sent_for_the_located_repository() -> None:
    stub = Stub(hand_off_run=Applied(), set_lease_holder=Applied(), release_handed_off=Applied(),
                show_takeover=TakeoverShown(HOLDER))
    records = located(stub)
    records.hand_off("t1")
    records.set_holder("r1", "t1", 4242)
    records.release_handed_off("r1", "t1")
    assert (records.took_over("t1"), stub.sent) == (
        LeaseHolder("r9", 77, "box", AT),
        [HandOffRun("t1"), SetLeaseHolder(ROOT, "r1", "t1", 4242), ReleaseHandedOff(ROOT, "r1", "t1"), ShowTakeover("t1")],
    )


def test_controlled_answers_the_works_value() -> None:
    stub = Stub(apply_controls=ControlsApplied(5))
    stop = StopSignal()

    def work() -> int:
        return 5

    assert (located(stub).controlled(work, token="t1", stop=stop), stub.sent) == (5, [ApplyControls("t1", work, stop)])


def test_controlled_async_answers_the_works_value() -> None:
    stub = Stub(apply_controls_async=ControlsApplied(6))

    async def work() -> int:
        return 6

    assert asyncio.run(located(stub).controlled_async(work(), token="t1", stop=StopSignal())) == 6


def test_rows_are_sent_as_json_and_a_refusal_is_records_refused() -> None:
    stub = Stub(record_run=Recorded(), record_attempt=RecordRefused("NoRunOpenError", "no run"))
    records = located(stub)
    records.record_run(RUN)
    attempt = Attempt(n=1, dispatch=Dispatch(harness="claude", model="m", role="explorer", cwd=ROOT,
                                             prompt_path=ROOT / "p", result_path=ROOT / "r"))
    with pytest.raises(RecordsRefusedError) as refused:
        records.record_attempt("s1", "c1", "explore", attempt)
    assert (stub.sent, (refused.value.kind, refused.value.message)) == (
        [RecordRun(RUN.model_dump(mode="json")), RecordAttempt("s1", "c1", "explore", attempt.model_dump(mode="json"))],
        ("NoRunOpenError", "no run"),
    )


def test_a_lost_lease_crosses_the_records_adapter_untouched() -> None:
    lost = LeaseLostError("r1", None)
    stub = Stub(record_story=lost)
    with pytest.raises(LeaseLostError) as raised:
        located(stub).record_story(StoryRun(card_id="s1", title="S", level=0))
    assert raised.value is lost


@pytest.mark.parametrize("given, then", [
    pytest.param(RunLoaded(RUN.model_dump(mode="json")), RUN, id="loaded"),
    pytest.param(RunLoaded(None), None, id="none"),
])
def test_load_run_result(given, then):
    stub = Stub(load_run=given)
    assert (located(stub).load_run("r1"), stub.sent) == (then, [LoadRun(ROOT, "r1")])


SAVED = SavedEntry("r1", "c1", 3, CheckpointEntry("task", "d1", "turn", {"name": "a"}, AT, FloorEntry("implement", 0, "r0", 2)))
CHECKPOINT = RunCheckpoint(
    run_id="r1", card_id="c1", seq=3, workflow="task", digest="d1", reason="turn", agent={"name": "a"}, saved_at=AT,
    floor=CheckpointFloor("implement", 0, "r0", 2),
)


def test_checkpoint_reads_carry_the_saved_time_and_floor() -> None:
    stub = Stub(show_checkpoint=CheckpointShown(SAVED), show_open_checkpoint=CheckpointShown(None))
    records = located(stub)
    answers = (records.latest_checkpoint("c1"), records.latest_turn_checkpoint("c1"),
               records.latest_open_checkpoint("c1", "task"))
    assert (answers, stub.sent) == (
        (CHECKPOINT, CHECKPOINT, None),
        [ShowCheckpoint("c1", False), ShowCheckpoint("c1", True), ShowOpenCheckpoint("c1", "task")],
    )


def test_live_reads_and_checkpoint_cards() -> None:
    stub = Stub(find_live_claim=ClaimFound(ClaimEntry("card:c1", HOLDER)), show_live_lease=LeaseShown(None),
                list_checkpoint_cards=CheckpointCardsShown((("c1", "task"),)))
    records = located(stub)
    answers = (records.live_claim(["card:c1"], excluding="r1"), records.live_lease("r9"), records.checkpoint_cards("r1"))
    assert (answers, stub.sent) == (
        (ClaimHolder("card:c1", "r9", 77, "box", AT), None, [("c1", "task")]),
        [FindLiveClaim(ROOT, ("card:c1",), "r1"), ShowLiveLease(ROOT, "r9"), ListCheckpointCards("r1")],
    )


def test_a_read_refusal_is_records_refused() -> None:
    stub = Stub(find_live_claim=ReadRefused("StoreBusyError", "busy"))
    with pytest.raises(RecordsRefusedError) as refused:
        located(stub).live_claim(["card:c1"], excluding=None)
    assert (refused.value.kind, refused.value.message) == ("StoreBusyError", "busy")


@pytest.mark.parametrize("given, then", [
    pytest.param(
        ControlRecorded(ControlRecord(ControlRow("r1", 1, "t1", "pause", AT, None), already=False, effective="pause")),
        ControlRequest(command="pause", effective="pause", requested_at=AT, already_requested=False), id="recorded",
    ),
    pytest.param(ControlRequestRefused("NotRunningError", "run r1 is done"),
                 ControlRefusedError("NotRunningError", "run r1 is done"), id="refused"),
])
def test_request_control_result(given, then):
    stub = Stub(request_control=given)
    records = RunstoreRunRecords(stub)
    if isinstance(then, BaseException):
        with pytest.raises(ControlRefusedError) as refused:
            records.request_control("r1", "pause", Path("."))
        assert (refused.value.kind, refused.value.message) == (then.kind, then.message)
    else:
        assert records.request_control("r1", "pause", Path(".")) == then
    assert stub.sent == [RequestControl("r1", "pause", Path("."))]
```

(`SubtaskRun` is imported for symmetry with the port and may be dropped if `ruff` reports it unused.)

- [ ] **Step 5: Run them to see them fail**

Run: `uv run pytest tests/modules/runs/adapters/test_runstore_run_records.py -q`
Expected: FAIL at collection, `ModuleNotFoundError: ... runs.adapters.runstore_run_records`.

- [ ] **Step 6: Write the adapter**

Create `unlit/modules/runs/adapters/runstore_run_records.py`:

```python
from collections.abc import Awaitable, Callable, Iterator, Sequence
from contextlib import AbstractContextManager, contextmanager
from pathlib import Path
from typing import Protocol, cast

from unlit.kernel.stop import Command, StopSignal
from unlit.modules.runs.domain.claims import ClaimHolder, LeaseHolder
from unlit.modules.runs.domain.control_request import ControlRequest
from unlit.modules.runs.domain.errors import ClaimHeldError, ControlRefusedError, LeaseHeldError, RecordsRefusedError
from unlit.modules.runs.domain.models import Attempt, Run, StoryRun, SubtaskRun
from unlit.modules.runs.domain.resume import CheckpointFloor, RunCheckpoint
from unlit.modules.runstore.contract import (
    AdoptRun,
    AdoptRunResult,
    Applied,
    ApplyControls,
    ApplyControlsAsync,
    CheckpointCardsShown,
    CheckpointShown,
    ClaimFound,
    ClaimHeld,
    ControlRecorded,
    ControlRequestRefused,
    ControlsApplied,
    FindLiveClaim,
    FindLiveClaimResult,
    HandOffRun,
    HolderEntry,
    HoldRefused,
    HoldRun,
    HoldRunResult,
    LeaseHeld,
    LeaseNotHeld,
    LeaseShown,
    ListCheckpointCards,
    ListCheckpointCardsResult,
    LoadRun,
    LoadRunResult,
    LocateRepo,
    LocateRepoResult,
    ReadRefused,
    RecordAttempt,
    RecordRefused,
    RecordRowResult,
    RecordRun,
    RecordStory,
    RecordSubtaskRow,
    ReleaseHandedOff,
    ReleaseRun,
    RepoLocated,
    RequestControl,
    RequestControlResult,
    RunAdopted,
    RunHeld,
    RunLoaded,
    SavedEntry,
    SetLeaseHolder,
    ShowCheckpoint,
    ShowCheckpointResult,
    ShowLiveLease,
    ShowLiveLeaseResult,
    ShowOpenCheckpoint,
    ShowOpenCheckpointResult,
    ShowTakeover,
    TakeoverShown,
)

_NOT_LOCATED = "no repository was located before the run's records were used"


class _Runstore(Protocol):
    def locate_repo(self, cmd: LocateRepo) -> LocateRepoResult: ...

    def hold_run(self, cmd: HoldRun) -> HoldRunResult: ...

    def adopt_run(self, cmd: AdoptRun) -> AdoptRunResult: ...

    def release_run(self, cmd: ReleaseRun) -> Applied: ...

    def hand_off_run(self, cmd: HandOffRun) -> Applied: ...

    def show_takeover(self, cmd: ShowTakeover) -> TakeoverShown: ...

    def set_lease_holder(self, cmd: SetLeaseHolder) -> Applied: ...

    def release_handed_off(self, cmd: ReleaseHandedOff) -> Applied: ...

    def apply_controls(self, cmd: ApplyControls) -> ControlsApplied: ...

    async def apply_controls_async(self, cmd: ApplyControlsAsync) -> ControlsApplied: ...

    def record_run(self, cmd: RecordRun) -> RecordRowResult: ...

    def record_story(self, cmd: RecordStory) -> RecordRowResult: ...

    def record_subtask_row(self, cmd: RecordSubtaskRow) -> RecordRowResult: ...

    def record_attempt(self, cmd: RecordAttempt) -> RecordRowResult: ...

    def show_checkpoint(self, cmd: ShowCheckpoint) -> ShowCheckpointResult: ...

    def load_run(self, cmd: LoadRun) -> LoadRunResult: ...

    def show_open_checkpoint(self, cmd: ShowOpenCheckpoint) -> ShowOpenCheckpointResult: ...

    def list_checkpoint_cards(self, cmd: ListCheckpointCards) -> ListCheckpointCardsResult: ...

    def find_live_claim(self, cmd: FindLiveClaim) -> FindLiveClaimResult: ...

    def show_live_lease(self, cmd: ShowLiveLease) -> ShowLiveLeaseResult: ...

    def request_control(self, cmd: RequestControl) -> RequestControlResult: ...


class RunstoreRunRecords:
    """`RunRecords` over the `runstore` module's controller, called in-process. The records are those of the repository
    the last `locate` answered; a call that needs a repository before any `locate` raises
    `RecordsRefusedError("RepoDirError", ...)` with nothing sent. `LeaseLostError` crosses unchanged."""

    def __init__(self, runstore: _Runstore) -> None:
        self._runstore = runstore
        self._root: Path | None = None

    def locate(self, repo_dir: Path) -> Path:
        match self._runstore.locate_repo(LocateRepo(repo_dir)):
            case RepoLocated(root):
                self._root = root
                return root
            case ReadRefused(kind, message):
                raise RecordsRefusedError(kind, message)

    def hold(self, run_id: str, claims: Sequence[str]) -> AbstractContextManager[str]:
        return self._held(run_id, tuple(claims))

    @contextmanager
    def _held(self, run_id: str, claims: tuple[str, ...]) -> Iterator[str]:
        match self._runstore.hold_run(HoldRun(self._located(), run_id, claims)):
            case RunHeld(token):
                held = token
            case LeaseHeld(holder):
                raise LeaseHeldError(_lease(holder))
            case ClaimHeld(claim):
                raise ClaimHeldError(_claim(claim.key, claim.holder))
            case HoldRefused(kind, message):
                raise RecordsRefusedError(kind, message)
        failed = True
        try:
            yield held
            failed = False
        finally:
            self._runstore.release_run(ReleaseRun(held, failed))

    def hand_off(self, token: str) -> None:
        self._runstore.hand_off_run(HandOffRun(token))

    def adopt(self, run_id: str, token: str) -> AbstractContextManager[None]:
        return self._adopted(run_id, token)

    @contextmanager
    def _adopted(self, run_id: str, token: str) -> Iterator[None]:
        match self._runstore.adopt_run(AdoptRun(self._located(), run_id, token)):
            case RunAdopted():
                pass
            case LeaseNotHeld(kind, message) | HoldRefused(kind, message):
                raise RecordsRefusedError(kind, message)
        failed = True
        try:
            yield None
            failed = False
        finally:
            self._runstore.release_run(ReleaseRun(token, failed))

    def set_holder(self, run_id: str, token: str, pid: int) -> None:
        self._runstore.set_lease_holder(SetLeaseHolder(self._located(), run_id, token, pid))

    def release_handed_off(self, run_id: str, token: str) -> None:
        self._runstore.release_handed_off(ReleaseHandedOff(self._located(), run_id, token))

    def took_over(self, token: str) -> LeaseHolder | None:
        holder = self._runstore.show_takeover(ShowTakeover(token)).holder
        return None if holder is None else _lease(holder)

    def controlled[T](self, work: Callable[[], T], *, token: str, stop: StopSignal) -> T:
        return cast(T, self._runstore.apply_controls(ApplyControls(token, work, stop)).value)

    async def controlled_async[T](self, work: Awaitable[T], *, token: str, stop: StopSignal) -> T:
        applied = await self._runstore.apply_controls_async(ApplyControlsAsync(token, work, stop))
        return cast(T, applied.value)

    def record_run(self, run: Run) -> None:
        _written(self._runstore.record_run(RecordRun(run.model_dump(mode="json"))))

    def record_story(self, story: StoryRun) -> None:
        _written(self._runstore.record_story(RecordStory(story.model_dump(mode="json"))))

    def record_subtask(self, story_id: str, subtask: SubtaskRun) -> None:
        _written(self._runstore.record_subtask_row(RecordSubtaskRow(story_id, subtask.model_dump(mode="json"))))

    def record_attempt(self, story_id: str, subtask_id: str, phase_name: str, attempt: Attempt) -> None:
        _written(self._runstore.record_attempt(
            RecordAttempt(story_id, subtask_id, phase_name, attempt.model_dump(mode="json"))
        ))

    def load_run(self, run_id: str) -> Run | None:
        match self._runstore.load_run(LoadRun(self._located(), run_id)):
            case RunLoaded(run):
                return None if run is None else Run.model_validate(run)
            case ReadRefused(kind, message):
                raise RecordsRefusedError(kind, message)

    def latest_checkpoint(self, card_id: str) -> RunCheckpoint | None:
        return _shown(self._runstore.show_checkpoint(ShowCheckpoint(card_id, False)))

    def latest_turn_checkpoint(self, card_id: str) -> RunCheckpoint | None:
        return _shown(self._runstore.show_checkpoint(ShowCheckpoint(card_id, True)))

    def latest_open_checkpoint(self, card_id: str, workflow: str) -> RunCheckpoint | None:
        return _shown(self._runstore.show_open_checkpoint(ShowOpenCheckpoint(card_id, workflow)))

    def live_claim(self, keys: Sequence[str], *, excluding: str | None) -> ClaimHolder | None:
        match self._runstore.find_live_claim(FindLiveClaim(self._located(), tuple(keys), excluding)):
            case ClaimFound(claim):
                return None if claim is None else _claim(claim.key, claim.holder)
            case ReadRefused(kind, message):
                raise RecordsRefusedError(kind, message)

    def request_control(self, run_id: str, command: Command, repo_dir: Path) -> ControlRequest:
        match self._runstore.request_control(RequestControl(run_id, command, repo_dir)):
            case ControlRecorded(record):
                return ControlRequest(
                    command=command,
                    effective=record.effective,
                    requested_at=record.row.requested_at,
                    already_requested=record.already,
                )
            case ControlRequestRefused(kind, message):
                raise ControlRefusedError(kind, message)

    def live_lease(self, run_id: str) -> LeaseHolder | None:
        match self._runstore.show_live_lease(ShowLiveLease(self._located(), run_id)):
            case LeaseShown(holder):
                return None if holder is None else _lease(holder)
            case ReadRefused(kind, message):
                raise RecordsRefusedError(kind, message)

    def checkpoint_cards(self, run_id: str) -> list[tuple[str, str]]:
        match self._runstore.list_checkpoint_cards(ListCheckpointCards(run_id)):
            case CheckpointCardsShown(pairs):
                return list(pairs)
            case ReadRefused(kind, message):
                raise RecordsRefusedError(kind, message)

    def _located(self) -> Path:
        if self._root is None:
            raise RecordsRefusedError("RepoDirError", _NOT_LOCATED)
        return self._root


def _written(result: RecordRowResult) -> None:
    if isinstance(result, RecordRefused):
        raise RecordsRefusedError(result.kind, result.message)


def _shown(result: ShowCheckpointResult | ShowOpenCheckpointResult) -> RunCheckpoint | None:
    match result:
        case CheckpointShown(saved):
            return None if saved is None else _checkpoint(saved)
        case RecordRefused(kind, message) | ReadRefused(kind, message):
            raise RecordsRefusedError(kind, message)


def _checkpoint(saved: SavedEntry) -> RunCheckpoint:
    entry = saved.checkpoint
    floor = entry.floor
    return RunCheckpoint(
        run_id=saved.run_id,
        card_id=saved.card_id,
        seq=saved.seq,
        workflow=entry.workflow,
        digest=entry.digest,
        reason=entry.reason,
        agent=entry.agent,
        saved_at=entry.saved_at,
        floor=None if floor is None else CheckpointFloor(floor.phase, floor.loop, floor.source_run, floor.floor),
    )


def _lease(holder: HolderEntry) -> LeaseHolder:
    return LeaseHolder(holder.run_id, holder.pid, holder.host, holder.heartbeat_at)


def _claim(key: str, holder: HolderEntry) -> ClaimHolder:
    return ClaimHolder(key, holder.run_id, holder.pid, holder.host, holder.heartbeat_at)
```

- [ ] **Step 7: Run the tests to see them pass**

Run: `uv run pytest tests/modules/runs/adapters/test_runstore_run_records.py -q`
Expected: PASS.

- [ ] **Step 8: Gates and commit**

Run: `uv run ruff check && uv run xarch check --strict && uv run pytest -q` — Expected: all green (if the dead-code
guard names this adapter, continue to Task 12's composition before committing, per "The dead-code guard").

```bash
git add unlit/modules/runs unlit/modules/runstore/domain/published.py unlit/modules/runstore/contract/__init__.py tests/modules/runs
git commit -m "feat(runs): RunstoreRunRecords serves RunRecords over the runstore contract"
```

---

### Task 6: `runs` — `RunstoreOutboxRecords`

**Files:**
- Create: `unlit/modules/runs/adapters/runstore_outbox_records.py`
- Test: `tests/modules/runs/adapters/test_runstore_outbox_records.py` (unit)

**Interfaces:**
- Consumes: `enqueue_comment`, `mark_comment_posted`, `record_comment_failure`, `pending_comments` (Task 4).
- Produces: `RunstoreOutboxRecords(runstore)` implementing `OutboxRecords`.

- [ ] **Step 1: Write the failing tests**

Create `tests/modules/runs/adapters/test_runstore_outbox_records.py`:

```python
from datetime import UTC, datetime

import pytest

from unlit.modules.runs.adapters.runstore_outbox_records import RunstoreOutboxRecords
from unlit.modules.runs.domain.errors import RecordsRefusedError
from unlit.modules.runs.domain.outbox import FailureCount, PendingComment
from unlit.modules.runstore.contract import (
    CommentsPending,
    EnqueueComment,
    FailureCounted,
    MarkCommentPosted,
    PendingComments,
    QueuedEntry,
    ReadRefused,
    Recorded,
    RecordCommentFailure,
    RecordRefused,
)

AT = datetime(2026, 12, 4, 9, 0, tzinfo=UTC)


class Stub:
    """Answers each method by name from `answers`; `sent` lists the commands."""

    def __init__(self, **answers: object) -> None:
        self.answers = answers
        self.sent: list[object] = []

    def __getattr__(self, name: str):
        def method(cmd: object) -> object:
            self.sent.append(cmd)
            return self.answers[name]

        return method


def test_each_call_is_its_command() -> None:
    stub = Stub(
        enqueue_comment=Recorded(), mark_comment_posted=Recorded(), record_comment_failure=FailureCounted(2, 3),
        pending_comments=CommentsPending((QueuedEntry("r1", "c1", "k1", "hello", 1),)),
    )
    outbox = RunstoreOutboxRecords(stub)
    outbox.enqueue_comment(run_id="r1", card_id="c1", key="k1", body="hello", now=AT)
    outbox.mark_comment_posted("k1", "cm-1", AT)
    count = outbox.record_comment_failure("k1")
    pending = outbox.pending_comments("r1", ["c1"])
    assert (count, pending, stub.sent) == (
        FailureCount(attempts=2, limit=3),
        [PendingComment(run_id="r1", card_id="c1", key="k1", body="hello", failed_attempts=1)],
        [EnqueueComment("r1", "c1", "k1", "hello", AT), MarkCommentPosted("k1", "cm-1", AT), RecordCommentFailure("k1"),
         PendingComments("r1", ("c1",))],
    )


def test_no_card_filter_is_sent_as_none() -> None:
    stub = Stub(pending_comments=CommentsPending(()))
    RunstoreOutboxRecords(stub).pending_comments(None, None)
    assert stub.sent == [PendingComments(None, None)]


@pytest.mark.parametrize("method, answer, call", [
    pytest.param("enqueue_comment", RecordRefused("NoRunOpenError", "no run"),
                 lambda o: o.enqueue_comment(run_id="r1", card_id="c1", key="k", body="b", now=AT), id="enqueue"),
    pytest.param("mark_comment_posted", RecordRefused("StoreBusyError", "busy"),
                 lambda o: o.mark_comment_posted("k", "cm", AT), id="mark"),
    pytest.param("record_comment_failure", RecordRefused("StoreBusyError", "busy"),
                 lambda o: o.record_comment_failure("k"), id="failure"),
    pytest.param("pending_comments", ReadRefused("StoreBusyError", "busy"),
                 lambda o: o.pending_comments(None, None), id="pending"),
])
def test_a_refusal_is_records_refused(method, answer, call) -> None:
    with pytest.raises(RecordsRefusedError) as refused:
        call(RunstoreOutboxRecords(Stub(**{method: answer})))
    assert (refused.value.kind, refused.value.message) == (answer.kind, answer.message)
```

Run: `uv run pytest tests/modules/runs/adapters/test_runstore_outbox_records.py -q` — Expected: FAIL, `ModuleNotFoundError`.

- [ ] **Step 2: Write the adapter**

Create `unlit/modules/runs/adapters/runstore_outbox_records.py`:

```python
from collections.abc import Sequence
from datetime import datetime
from typing import Protocol

from unlit.modules.runs.domain.errors import RecordsRefusedError
from unlit.modules.runs.domain.outbox import FailureCount, PendingComment
from unlit.modules.runstore.contract import (
    CommentsPending,
    EnqueueComment,
    FailureCounted,
    MarkCommentPosted,
    PendingComments,
    PendingCommentsResult,
    ReadRefused,
    RecordCommentFailure,
    RecordCommentFailureResult,
    RecordRefused,
    RecordRowResult,
)


class _Runstore(Protocol):
    def enqueue_comment(self, cmd: EnqueueComment) -> RecordRowResult: ...

    def mark_comment_posted(self, cmd: MarkCommentPosted) -> RecordRowResult: ...

    def record_comment_failure(self, cmd: RecordCommentFailure) -> RecordCommentFailureResult: ...

    def pending_comments(self, cmd: PendingComments) -> PendingCommentsResult: ...


class RunstoreOutboxRecords:
    """`OutboxRecords` over the `runstore` module's controller: the writes go into the run this process holds; a
    refusal raises `RecordsRefusedError` with the store's kind and message."""

    def __init__(self, runstore: _Runstore) -> None:
        self._runstore = runstore

    def enqueue_comment(self, *, run_id: str, card_id: str, key: str, body: str, now: datetime) -> None:
        _written(self._runstore.enqueue_comment(EnqueueComment(run_id, card_id, key, body, now)))

    def pending_comments(self, run_id: str | None, card_ids: Sequence[str] | None) -> list[PendingComment]:
        match self._runstore.pending_comments(PendingComments(run_id, None if card_ids is None else tuple(card_ids))):
            case CommentsPending(comments):
                return [
                    PendingComment(run_id=each.run_id, card_id=each.card_id, key=each.key, body=each.body,
                                   failed_attempts=each.failed_attempts)
                    for each in comments
                ]
            case ReadRefused(kind, message):
                raise RecordsRefusedError(kind, message)

    def mark_comment_posted(self, key: str, comment_id: str, now: datetime) -> None:
        _written(self._runstore.mark_comment_posted(MarkCommentPosted(key, comment_id, now)))

    def record_comment_failure(self, key: str) -> FailureCount:
        match self._runstore.record_comment_failure(RecordCommentFailure(key)):
            case FailureCounted(attempts, limit):
                return FailureCount(attempts=attempts, limit=limit)
            case RecordRefused(kind, message):
                raise RecordsRefusedError(kind, message)


def _written(result: RecordRowResult) -> None:
    if isinstance(result, RecordRefused):
        raise RecordsRefusedError(result.kind, result.message)
```

- [ ] **Step 3: Run the tests, gates, commit**

Run: `uv run pytest tests/modules/runs/adapters/test_runstore_outbox_records.py -q` — Expected: PASS, 6 tests.
Run: `uv run ruff check && uv run xarch check --strict && uv run pytest -q` — Expected: all green.

```bash
git add unlit/modules/runs/adapters/runstore_outbox_records.py tests/modules/runs/adapters/test_runstore_outbox_records.py
git commit -m "feat(runs): RunstoreOutboxRecords serves OutboxRecords over the runstore contract"
```

---

### Task 7: `runs` — `WorkflowSubtaskWalker`

Part B. A walker is bound to one run: its id names the walk's `RunPlace`, its folder is given by the composition, and
its `RunConfig` gives the agent settings (launcher mode, harness map, timeouts, limit wait), which is how the recorded
launcher reaches the harness (`test_cli.md` row at l. 1018) and how a run with no timeout keeps the default (l. 1066).

**Files:**
- Create: `unlit/modules/runs/adapters/workflow_subtask_walker.py`
- Test: `tests/modules/runs/adapters/test_workflow_subtask_walker.py` (unit)

**Interfaces:**
- Consumes: `WorkflowController.walk_subtask(WalkSubtask) -> WalkSubtaskResult`; `RunCheckpoint.saved_at`, `.floor`
  (Task 5).
- Produces: `WorkflowSubtaskWalker(workflow, run: Run, folder: Path)` implementing `SubtaskWalker`.

- [ ] **Step 1: Write the failing tests**

Create `tests/modules/runs/adapters/test_workflow_subtask_walker.py`:

```python
from datetime import UTC, datetime
from pathlib import Path

import pytest

from unlit.kernel.stop import StopSignal
from unlit.modules.runs.adapters.workflow_subtask_walker import WorkflowSubtaskWalker
from unlit.modules.runs.contract import HarnessAssignment, Run, RunConfig, SubtaskRun
from unlit.modules.runs.domain.errors import CheckpointMismatchError, SubtaskWalkError
from unlit.modules.runs.domain.published import Card
from unlit.modules.runs.domain.resume import CheckpointFloor, RunCheckpoint
from unlit.modules.runs.domain.steps import SubtaskDrive, WalkEnd
from unlit.modules.workflow.contract import (
    Adoption,
    AgentSettings,
    CheckpointMismatched,
    CheckpointRecord,
    RunPlace,
    SavedCheckpoint,
    SubtaskSummary,
    SubtaskWalked,
    WalkBusy,
    WalkRefused,
    WalkSubtask,
)
from unlit.modules.workflow.contract import Card as WorkflowCard
from unlit.modules.workflow.contract import HarnessAssignment as WorkflowAssignment

AT = datetime(2026, 12, 4, 9, 0, tzinfo=UTC)
ROOT = Path("/w/repo")
FOLDER = Path("/d/unlit/runs/r1")
SUBTASK = SubtaskRun(card_id="c1", branch="m5/c1", base_branch="main", status="started")
CARD = Card(id="c1", title="Do it", status="todo", parent_id="s1")
STORY = Card(id="s1", title="Story", status="in_progress")


def a_run(config: RunConfig | None = None) -> Run:
    return Run(
        id="r1", workflow="task", repo_dir=ROOT, base_branch="main", branch_prefix="m5", status="started",
        started_at=AT, config=RunConfig() if config is None else config,
    )


class Stub:
    """Answers every walk with `answer`; `sent` lists the commands."""

    def __init__(self, answer: object) -> None:
        self.answer = answer
        self.sent: list[WalkSubtask] = []

    def walk_subtask(self, cmd: WalkSubtask) -> object:
        self.sent.append(cmd)
        return self.answer


def test_a_task_walk_sends_the_runs_place_agents_and_cards() -> None:
    summary = SubtaskSummary(status="done", results={"explore": {"ok": True}}, skipped=["plan_check"], warnings=["w1"])
    stub = Stub(SubtaskWalked(summary))
    config = RunConfig(
        launcher="bwrap", harness_map={"coder": HarnessAssignment(harness="claude", model="opus")},
        harness_timeout=900.0, harness_timeouts={"implement": 3600.0}, max_limit_wait_hours=2.0,
    )
    stop = StopSignal()
    drive = WorkflowSubtaskWalker(stub, a_run(config), FOLDER).walk_task(
        story_id="s1", subtask=SUBTASK, repo_dir=ROOT, commands=("uv run pytest",), card=CARD, parent_story=STORY,
        extra_context={"suite_cmds": ["uv run pytest"]}, stop=stop, resume_from=None,
    )
    assert drive == SubtaskDrive(status="done", results={"explore": {"ok": True}}, warnings=("w1",), skipped=("plan_check",))
    assert stub.sent == [WalkSubtask(
        workflow="task", story_id="s1", subtask=SUBTASK, repo_dir=ROOT, run=RunPlace("r1", FOLDER),
        agents=AgentSettings(
            "bwrap", {"coder": WorkflowAssignment(harness="claude", model="opus")}, 900.0, {"implement": 3600.0}, 2.0,
        ),
        commands=("uv run pytest",), card=WorkflowCard(id="c1", title="Do it", status="todo", parent_id="s1"),
        parent_story=WorkflowCard(id="s1", title="Story", status="in_progress"),
        extra_context={"suite_cmds": ["uv run pytest"]}, stop=stop, resume_from=None,
    )]


def test_a_run_with_no_timeout_walks_with_the_default() -> None:
    stub = Stub(SubtaskWalked(SubtaskSummary()))
    WorkflowSubtaskWalker(stub, a_run(), FOLDER).walk_integrate(
        story_id="s1", subtask=SUBTASK, repo_dir=ROOT, commands=(), extra_context={}, stop=None, resume_from=None,
    )
    assert stub.sent[0].agents == AgentSettings("direct")


def test_a_checkpoint_is_continued_with_its_saved_time_and_floor() -> None:
    stub = Stub(SubtaskWalked(SubtaskSummary(status="stopped", before_phase="review", resumed_at="implement")))
    checkpoint = RunCheckpoint(
        run_id="r0", card_id="c1", seq=4, workflow="task", digest="d1", reason="turn", agent={"name": "r0:c1"},
        saved_at=AT, floor=CheckpointFloor("implement", 0, "r0", 2),
    )
    drive = WorkflowSubtaskWalker(stub, a_run(), FOLDER).walk_task(
        story_id="s1", subtask=SUBTASK, repo_dir=ROOT, commands=(), card=CARD, parent_story=STORY, extra_context={},
        stop=StopSignal(), resume_from=checkpoint,
    )
    assert (drive.status, drive.before_phase, drive.resumed_at, stub.sent[0].resume_from) == (
        "stopped", "review", "implement",
        SavedCheckpoint("r0", "c1", 4, CheckpointRecord("task", "d1", "turn", {"name": "r0:c1"}, AT,
                                                        Adoption("implement", 0, "r0", 2))),
    )


def test_a_checkpoint_without_its_saved_time_is_refused_before_any_walk() -> None:
    stub = Stub(SubtaskWalked(SubtaskSummary()))
    checkpoint = RunCheckpoint(run_id="r0", card_id="c1", seq=4, workflow="task", digest="d1", reason="turn", agent={})
    with pytest.raises(ValueError, match="saved time"):
        WorkflowSubtaskWalker(stub, a_run(), FOLDER).walk_task(
            story_id="s1", subtask=SUBTASK, repo_dir=ROOT, commands=(), card=CARD, parent_story=STORY,
            extra_context={}, stop=StopSignal(), resume_from=checkpoint,
        )
    assert stub.sent == []


@pytest.mark.parametrize("answer, then", [
    pytest.param(SubtaskWalked(SubtaskSummary(status="escalated", failed_phase="verify", detail="red")),
                 WalkEnd("escalated", "verify", "red"), id="walked"),
    pytest.param(WalkRefused("explore", "no runner"), SubtaskWalkError("no runner"), id="refused"),
    pytest.param(WalkBusy("store busy"), SubtaskWalkError("store busy"), id="busy"),
    pytest.param(CheckpointMismatched("digest d0 is not d1"), CheckpointMismatchError("digest d0 is not d1"), id="mismatch"),
])
def test_walk_integrate_result(answer, then) -> None:
    walker = WorkflowSubtaskWalker(Stub(answer), a_run(), FOLDER)
    walk = lambda: walker.walk_integrate(  # noqa: E731
        story_id="s1", subtask=SUBTASK, repo_dir=ROOT, commands=(), extra_context={}, stop=None, resume_from=None,
    )
    if isinstance(then, BaseException):
        with pytest.raises(type(then), match=str(then)):
            walk()
    else:
        assert walk() == then
```

Run: `uv run pytest tests/modules/runs/adapters/test_workflow_subtask_walker.py -q` — Expected: FAIL, `ModuleNotFoundError`.

- [ ] **Step 2: Write the adapter**

Create `unlit/modules/runs/adapters/workflow_subtask_walker.py`:

```python
from collections.abc import Mapping
from pathlib import Path
from typing import Protocol

from unlit.kernel.stop import StopSignal
from unlit.modules.runs.domain.errors import CheckpointMismatchError, SubtaskWalkError
from unlit.modules.runs.domain.models import Run, SubtaskRun
from unlit.modules.runs.domain.published import Card
from unlit.modules.runs.domain.resume import RunCheckpoint
from unlit.modules.runs.domain.steps import SubtaskDrive, WalkEnd
from unlit.modules.workflow.contract import (
    Adoption,
    AgentSettings,
    CheckpointMismatched,
    CheckpointRecord,
    HarnessAssignment,
    RunPlace,
    SavedCheckpoint,
    SubtaskSummary,
    SubtaskWalked,
    WalkBusy,
    WalkRefused,
    WalkSubtask,
    WalkSubtaskResult,
)
from unlit.modules.workflow.contract import Card as WorkflowCard


class _Workflow(Protocol):
    def walk_subtask(self, cmd: WalkSubtask) -> WalkSubtaskResult: ...


class WorkflowSubtaskWalker:
    """`SubtaskWalker` over the `workflow` module's controller, bound to the run `run` whose folder is `folder`: every
    walk records into that run and runs its agents with `run.config`'s launcher, harness map, timeouts and limit wait."""

    def __init__(self, workflow: _Workflow, run: Run, folder: Path) -> None:
        self._workflow = workflow
        self._place = RunPlace(run.id, folder)
        config = run.config
        self._agents = AgentSettings(
            config.launcher,
            {role: HarnessAssignment(harness=each.harness, model=each.model) for role, each in config.harness_map.items()},
            config.harness_timeout,
            dict(config.harness_timeouts),
            config.max_limit_wait_hours,
        )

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
        summary = self._walked(WalkSubtask(
            workflow="integrate", story_id=story_id, subtask=subtask, repo_dir=repo_dir, run=self._place,
            agents=self._agents, commands=commands, extra_context=extra_context, stop=stop,
            resume_from=_saved(resume_from) if isinstance(resume_from, RunCheckpoint) else None,
        ))
        return WalkEnd(summary.status, summary.failed_phase, summary.detail)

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
        summary = self._walked(WalkSubtask(
            workflow="task", story_id=story_id, subtask=subtask, repo_dir=repo_dir, run=self._place,
            agents=self._agents, commands=commands, card=_card(card), parent_story=_card(parent_story),
            extra_context=extra_context, stop=stop, resume_from=None if resume_from is None else _saved(resume_from),
        ))
        return SubtaskDrive(
            status=summary.status,
            failed_phase=summary.failed_phase,
            detail=summary.detail,
            before_phase=summary.before_phase,
            resumed_at=summary.resumed_at,
            results=dict(summary.results),
            warnings=tuple(summary.warnings),
            skipped=tuple(summary.skipped),
        )

    def _walked(self, cmd: WalkSubtask) -> SubtaskSummary:
        match self._workflow.walk_subtask(cmd):
            case SubtaskWalked(summary):
                return summary
            case WalkRefused(_phase, message) | WalkBusy(message):
                raise SubtaskWalkError(message)
            case CheckpointMismatched(message):
                raise CheckpointMismatchError(message)


def _card(card: Card) -> WorkflowCard:
    return WorkflowCard.model_validate(card.model_dump())


def _saved(checkpoint: RunCheckpoint) -> SavedCheckpoint:
    if checkpoint.saved_at is None:
        raise ValueError(f"checkpoint {checkpoint.card_id}#{checkpoint.seq} carries no saved time to continue from")
    floor = checkpoint.floor
    return SavedCheckpoint(
        checkpoint.run_id,
        checkpoint.card_id,
        checkpoint.seq,
        CheckpointRecord(
            checkpoint.workflow,
            checkpoint.digest,
            checkpoint.reason,
            dict(checkpoint.agent),
            checkpoint.saved_at,
            None if floor is None else Adoption(floor.phase, floor.loop, floor.source_run, floor.floor),
        ),
    )
```

If `WalkRefused(_phase, message) | WalkBusy(message)` is refused by Python (an or-pattern must bind the same names),
split it into two `case` arms, each raising `SubtaskWalkError(message)`.

If `AgentSettings`'s positional order differs from `(launcher_mode, harness_map, harness_timeout, harness_timeouts,
max_limit_wait_hours)` (`unlit/modules/workflow/contract/commands.py`), pass them by keyword, in the test too.

- [ ] **Step 3: Run the tests, gates, commit**

Run: `uv run pytest tests/modules/runs/adapters/test_workflow_subtask_walker.py -q` — Expected: PASS, 8 tests.
Run: `uv run ruff check && uv run xarch check --strict && uv run pytest -q` — Expected: all green.

```bash
git add unlit/modules/runs/adapters/workflow_subtask_walker.py tests/modules/runs/adapters/test_workflow_subtask_walker.py
git commit -m "feat(runs): WorkflowSubtaskWalker walks a run's subtask with the run's recorded agent settings"
```

---

### Task 8: `runs` — `WorkflowControllerSteps`

**Files:**
- Create: `unlit/modules/runs/adapters/workflow_controller_steps.py`
- Test: `tests/modules/runs/adapters/test_workflow_controller_steps.py` (unit)

**Interfaces:**
- Consumes: `WorkflowController.run_git`, `check_ref`, `ensure_worktree`, `merge_tip`, `verify_suite`,
  `refresh_repository`, `set_card_status` and their results.
- Produces: `WorkflowControllerSteps(workflow)` implementing `WorkflowSteps`.

- [ ] **Step 1: Write the failing tests**

Create `tests/modules/runs/adapters/test_workflow_controller_steps.py`:

```python
from pathlib import Path

import pytest

from unlit.modules.runs.adapters.workflow_controller_steps import WorkflowControllerSteps
from unlit.modules.runs.domain.errors import (
    CardStatusError,
    RepositoryBusyError,
    UnfinishedMergeError,
    WorkflowStepError,
)
from unlit.modules.runs.domain.steps import SuiteVerdict, TipMerge
from unlit.modules.workflow.contract import (
    BoardFailed,
    CardStatusSet,
    CheckRef,
    EnsureWorktree,
    GitFailed,
    GitRan,
    MergeInProgress,
    MergeTip,
    RefChecked,
    RefreshRepository,
    RepositoryBusy,
    RepositoryRefreshed,
    RunGit,
    SetCardStatus,
    StepRefused,
    SuiteFailed,
    SuiteMissing,
    SuiteUnrunnable,
    SuiteVerified,
    TipMerged,
    VerifySuite,
    WorktreeEnsured,
)

REPO = Path("/w/repo")
WT = Path("/w/repo-wt")
ENSURED = WorktreeEnsured(branch="b", worktree=str(WT), branch_existed=False, worktree_existed=False, created=True,
                          commit_count=0, base_fast_forwarded=False)


class Stub:
    """Answers each method by name from `answers`; `sent` lists the commands."""

    def __init__(self, **answers: object) -> None:
        self.answers = answers
        self.sent: list[object] = []

    def __getattr__(self, name: str):
        def method(cmd: object) -> object:
            self.sent.append(cmd)
            return self.answers[name]

        return method


def steps(**answers: object) -> tuple[WorkflowControllerSteps, Stub]:
    stub = Stub(**answers)
    return WorkflowControllerSteps(stub), stub


@pytest.mark.parametrize("answer, then", [
    pytest.param(GitRan("abc\n"), "abc\n", id="ran"),
    pytest.param(GitFailed("fatal", 128), None, id="failed"),
])
def test_run_git_result(answer, then):
    adapter, stub = steps(run_git=answer)
    assert (adapter.run_git(REPO, ("status",)), stub.sent) == (then, [RunGit(REPO, ("status",))])


@pytest.mark.parametrize("answer, then", [
    pytest.param(GitRan(" abc \n"), "abc", id="resolved"),
    pytest.param(GitFailed("", 1), None, id="absent"),
])
def test_resolve_ref_result(answer, then):
    adapter, stub = steps(run_git=answer)
    assert (adapter.resolve_ref(REPO, "main"), stub.sent) == (then, [RunGit(REPO, ("rev-parse", "--verify", "--quiet", "main"))])


@pytest.mark.parametrize("method, answer, call, then", [
    pytest.param("check_ref", RefChecked(True), lambda s: s.ref_exists(REPO, "main"), True, id="ref exists"),
    pytest.param("ensure_worktree", ENSURED, lambda s: s.ensure_worktree("b", "main", WT, REPO), None, id="worktree"),
    pytest.param("merge_tip", TipMerged(created=False, conflict=True, files=("a.js",), merged=False, already_merged=False,
                                        detail=""),
                 lambda s: s.merge_tip(REPO, WT, "m5/integration", "main", "m5/tip"), TipMerge(True, False, ("a.js",)),
                 id="merge"),
    pytest.param("verify_suite", SuiteVerified(), lambda s: s.verify_suite(WT, ("t",), False), SuiteVerdict("verified"),
                 id="verified"),
    pytest.param("verify_suite", SuiteMissing("no suite"), lambda s: s.verify_suite(WT, (), False),
                 SuiteVerdict("missing", "no suite"), id="missing"),
    pytest.param("verify_suite", SuiteFailed("red"), lambda s: s.verify_suite(WT, ("t",), False),
                 SuiteVerdict("failed", "red"), id="failed"),
    pytest.param("refresh_repository", RepositoryRefreshed(True), lambda s: s.refresh_repository(REPO), True, id="refresh"),
    pytest.param("set_card_status", CardStatusSet("c1", "done"), lambda s: s.set_card_status(REPO, "c1", "done"), None,
                 id="status"),
])
def test_a_step_answers_its_value(method, answer, call, then):
    adapter, _ = steps(**{method: answer})
    assert call(adapter) == then


def test_each_step_sends_its_command():
    adapter, stub = steps(check_ref=RefChecked(False), ensure_worktree=ENSURED,
                          merge_tip=TipMerged(False, False, (), True, False, ""), verify_suite=SuiteVerified(),
                          refresh_repository=RepositoryRefreshed(False), set_card_status=CardStatusSet("c1", "done"))
    adapter.ref_exists(REPO, "main")
    adapter.ensure_worktree("b", "main", WT, REPO)
    adapter.merge_tip(REPO, WT, "m5/integration", "main", "m5/tip")
    adapter.verify_suite(WT, ("t",), True)
    adapter.refresh_repository(REPO)
    adapter.set_card_status(REPO, "c1", "done")
    assert stub.sent == [
        CheckRef(REPO, "main"), EnsureWorktree("b", "main", WT, REPO), MergeTip(REPO, WT, "m5/integration", "main", "m5/tip"),
        VerifySuite(WT, ("t",), True), RefreshRepository(REPO), SetCardStatus(REPO, "c1", "done"),
    ]


@pytest.mark.parametrize("method, answer, call, raised", [
    pytest.param("run_git", StepRefused("repo must be absolute"), lambda s: s.run_git(Path("r"), ("x",)),
                 ValueError("repo must be absolute"), id="git refused"),
    pytest.param("run_git", GitFailed("broken", 128), lambda s: s.resolve_ref(REPO, "main"),
                 WorkflowStepError("broken"), id="resolve failed"),
    pytest.param("check_ref", GitFailed("broken", 128), lambda s: s.ref_exists(REPO, "main"),
                 WorkflowStepError("broken"), id="ref failed"),
    pytest.param("ensure_worktree", RepositoryBusy("/w/repo", "lock wait ran out"),
                 lambda s: s.ensure_worktree("b", "main", WT, REPO), RepositoryBusyError("/w/repo", "lock wait ran out"),
                 id="worktree busy"),
    pytest.param("ensure_worktree", StepRefused("blank branch"), lambda s: s.ensure_worktree("", "main", WT, REPO),
                 ValueError("blank branch"), id="worktree refused"),
    pytest.param("merge_tip", MergeInProgress(str(WT), "finish the merge"),
                 lambda s: s.merge_tip(REPO, WT, "i", "main", "t"), UnfinishedMergeError(str(WT), "finish the merge"),
                 id="merge in progress"),
    pytest.param("merge_tip", GitFailed("conflict machinery broke", 2),
                 lambda s: s.merge_tip(REPO, WT, "i", "main", "t"), WorkflowStepError("conflict machinery broke"),
                 id="merge failed"),
    pytest.param("verify_suite", SuiteUnrunnable("cannot start t"), lambda s: s.verify_suite(WT, ("t",), False),
                 WorkflowStepError("cannot start t"), id="suite unrunnable"),
    pytest.param("refresh_repository", RepositoryBusy("/w/repo", "lock wait ran out"),
                 lambda s: s.refresh_repository(REPO), RepositoryBusyError("/w/repo", "lock wait ran out"),
                 id="refresh busy"),
    pytest.param("set_card_status", BoardFailed("no card with id c9"),
                 lambda s: s.set_card_status(REPO, "c9", "done"), CardStatusError("no card with id c9"), id="board failed"),
])
def test_a_refused_or_failed_step_raises_the_ports_error(method, answer, call, raised):
    adapter, _ = steps(**{method: answer})
    with pytest.raises(type(raised)) as error:
        call(adapter)
    assert str(error.value) == str(raised)
```

Run: `uv run pytest tests/modules/runs/adapters/test_workflow_controller_steps.py -q` — Expected: FAIL, `ModuleNotFoundError`.

- [ ] **Step 2: Write the adapter**

Create `unlit/modules/runs/adapters/workflow_controller_steps.py`:

```python
from pathlib import Path
from typing import Protocol

from unlit.modules.runs.domain.errors import (
    CardStatusError,
    RepositoryBusyError,
    UnfinishedMergeError,
    WorkflowStepError,
)
from unlit.modules.runs.domain.steps import SuiteVerdict, TipMerge
from unlit.modules.workflow.contract import (
    BoardFailed,
    CardStatusSet,
    CheckRef,
    CheckRefResult,
    EnsureWorktree,
    EnsureWorktreeResult,
    GitFailed,
    GitRan,
    MergeInProgress,
    MergeTip,
    MergeTipResult,
    RefChecked,
    RefreshRepository,
    RefreshRepositoryResult,
    RepositoryBusy,
    RepositoryRefreshed,
    RunGit,
    RunGitResult,
    SetCardStatus,
    SetCardStatusResult,
    StepRefused,
    SuiteFailed,
    SuiteMissing,
    SuiteUnrunnable,
    SuiteVerified,
    TipMerged,
    VerifySuite,
    VerifySuiteResult,
    WorktreeEnsured,
)


class _Workflow(Protocol):
    def run_git(self, cmd: RunGit) -> RunGitResult: ...

    def check_ref(self, cmd: CheckRef) -> CheckRefResult: ...

    def ensure_worktree(self, cmd: EnsureWorktree) -> EnsureWorktreeResult: ...

    def merge_tip(self, cmd: MergeTip) -> MergeTipResult: ...

    def verify_suite(self, cmd: VerifySuite) -> VerifySuiteResult: ...

    def refresh_repository(self, cmd: RefreshRepository) -> RefreshRepositoryResult: ...

    def set_card_status(self, cmd: SetCardStatus) -> SetCardStatusResult: ...


class WorkflowControllerSteps:
    """`WorkflowSteps` over the `workflow` module's controller, called in-process: a refusal before git runs is a
    `ValueError`, a failed step a `WorkflowStepError` (`RepositoryBusyError` for a lock wait that ran out), each with
    the workflow's message."""

    def __init__(self, workflow: _Workflow) -> None:
        self._workflow = workflow

    def run_git(self, repo: Path, argv: tuple[str, ...]) -> str | None:
        match self._workflow.run_git(RunGit(repo, argv)):
            case GitRan(stdout):
                return stdout
            case GitFailed():
                return None
            case StepRefused(message):
                raise ValueError(message)

    def ref_exists(self, repo: Path, ref: str) -> bool:
        match self._workflow.check_ref(CheckRef(repo, ref)):
            case RefChecked(exists):
                return exists
            case GitFailed(message, _code):
                raise WorkflowStepError(message)
            case StepRefused(message):
                raise ValueError(message)

    def resolve_ref(self, repo: Path, ref: str) -> str | None:
        match self._workflow.run_git(RunGit(repo, ("rev-parse", "--verify", "--quiet", ref))):
            case GitRan(stdout):
                return stdout.strip()
            case GitFailed(_message, 1):
                return None
            case GitFailed(message, _code):
                raise WorkflowStepError(message)
            case StepRefused(message):
                raise ValueError(message)

    def ensure_worktree(self, branch: str, base: str, worktree: Path, repo_dir: Path) -> None:
        match self._workflow.ensure_worktree(EnsureWorktree(branch, base, worktree, repo_dir)):
            case WorktreeEnsured():
                return
            case StepRefused(message):
                raise ValueError(message)
            case GitFailed(message, _code):
                raise WorkflowStepError(message)
            case RepositoryBusy(repo, message):
                raise RepositoryBusyError(repo, message)

    def merge_tip(self, repo_dir: Path, worktree: Path, integration_branch: str, base_branch: str, tip: str) -> TipMerge:
        match self._workflow.merge_tip(MergeTip(repo_dir, worktree, integration_branch, base_branch, tip)):
            case TipMerged() as merged:
                return TipMerge(conflict=merged.conflict, already_merged=merged.already_merged, files=merged.files)
            case MergeInProgress(where, message):
                raise UnfinishedMergeError(str(where), message)
            case StepRefused(message):
                raise ValueError(message)
            case GitFailed(message, _code):
                raise WorkflowStepError(message)
            case RepositoryBusy(repo, message):
                raise RepositoryBusyError(repo, message)

    def verify_suite(self, worktree: Path, commands: tuple[str, ...], allow_no_verification: bool) -> SuiteVerdict:
        match self._workflow.verify_suite(VerifySuite(worktree, commands, allow_no_verification)):
            case SuiteVerified():
                return SuiteVerdict("verified")
            case SuiteMissing(detail):
                return SuiteVerdict("missing", detail)
            case SuiteFailed(detail):
                return SuiteVerdict("failed", detail)
            case SuiteUnrunnable(message):
                raise WorkflowStepError(message)
            case StepRefused(message):
                raise ValueError(message)

    def refresh_repository(self, repo: Path) -> bool:
        match self._workflow.refresh_repository(RefreshRepository(repo)):
            case RepositoryRefreshed(fetched):
                return fetched
            case RepositoryBusy(where, message):
                raise RepositoryBusyError(where, message)
            case GitFailed(message, _code):
                raise WorkflowStepError(message)
            case StepRefused(message):
                raise ValueError(message)

    def set_card_status(self, repo: Path, card_id: str, status: str) -> None:
        match self._workflow.set_card_status(SetCardStatus(repo, card_id, status)):
            case CardStatusSet():
                return
            case BoardFailed(message):
                raise CardStatusError(message)
            case StepRefused(message):
                raise ValueError(message)
```

Check the field order of `GitFailed`, `RepositoryBusy` and `MergeInProgress` in
`unlit/modules/workflow/contract/results.py` (lines 41-75) before running: the patterns above assume `GitFailed(message,
exit_code)`, `RepositoryBusy(repo, message)`, `MergeInProgress(worktree, message)`, which is the order the controller
constructs them in.

- [ ] **Step 3: Run the tests, gates, commit**

Run: `uv run pytest tests/modules/runs/adapters/test_workflow_controller_steps.py -q` — Expected: PASS.
Run: `uv run ruff check && uv run xarch check --strict && uv run pytest -q` — Expected: all green.

```bash
git add unlit/modules/runs/adapters/workflow_controller_steps.py tests/modules/runs/adapters/test_workflow_controller_steps.py
git commit -m "feat(runs): WorkflowControllerSteps serves WorkflowSteps over the workflow contract"
```

---

### Task 9: `runs` — the board, the detacher and the isolation probe

**Files:**
- Create: `unlit/modules/runs/adapters/board_module_runs_board.py`, `harness_run_detacher.py`, `harness_isolation_probe.py`
- Test: `tests/modules/runs/adapters/test_board_module_runs_board.py`, `test_harness_run_detacher.py`,
  `test_harness_isolation_probe.py` (unit)

**Interfaces:**
- Consumes: `BoardController.show`, `tree`, `add_comment`, `list_comments`; `HarnessController.hold_project_lock`,
  `open_run_log`, `open_board_log`, `write_report`, `detach`, `resolve_isolation`.
- Produces: `BoardModuleRunsBoard(board, harness, paths, lock_timeout=None)` (`RunsBoard`),
  `HarnessRunDetacher(harness)` (`RunDetacher`), `HarnessIsolationProbe(harness)` (`IsolationProbe`).

`BoardModuleRunsBoard` is `unlit/modules/workflow/adapters/board_module_board.py` without `set_status`, answering
`runs`' own `Card`, `CardNode`, `BoardComment` and raising `runs`' own `BoardError` and `BoardLockError`; one module's
adapter may not import another's, so the translation is repeated, with the same messages and error types.

- [ ] **Step 1: Write the failing tests**

Create `tests/modules/runs/adapters/test_harness_run_detacher.py`:

```python
from pathlib import Path

import pytest

from unlit.modules.harness.contract import (
    BoardLogTaken,
    Detach,
    Detached,
    DetachRefused,
    LogOpened,
    OpenBoardLog,
    OpenRunLog,
    ReportWritten,
    Spawned,
    WriteReport,
)
from unlit.modules.runs.adapters.harness_run_detacher import HarnessRunDetacher
from unlit.modules.runs.domain.detach import Child, RunFiles
from unlit.modules.runs.domain.errors import BoardLogExistsError, DetachRefusedError

LOG = Path("/d/unlit/runs/r1/run.log")
REPORT = Path("/d/unlit/runs/r1/report.json")


class Stub:
    def __init__(self, **answers: object) -> None:
        self.answers = answers
        self.sent: list[object] = []

    def __getattr__(self, name: str):
        def method(cmd: object) -> object:
            self.sent.append(cmd)
            return self.answers[name]

        return method


def go() -> None:
    return None


def abort() -> None:
    return None


def body() -> None:
    return None


def test_each_call_is_its_command_and_its_answer() -> None:
    stub = Stub(open_run_log=LogOpened(LOG, REPORT), open_board_log=LogOpened(LOG, REPORT),
                write_report=ReportWritten(REPORT), detach=Detached(Spawned(4242, go, abort)))
    detacher = HarnessRunDetacher(stub)
    answers = (detacher.open_run_log("r1"), detacher.open_board_log("b1"), detacher.write_report(REPORT, "{}"),
               detacher.detach(body, LOG))
    assert (answers, stub.sent) == (
        (RunFiles(LOG, REPORT), RunFiles(LOG, REPORT), None, Child(4242, go, abort)),
        [OpenRunLog("r1"), OpenBoardLog("b1"), WriteReport(REPORT, "{}"), Detach(body, LOG)],
    )


def test_a_board_log_already_taken_is_board_log_exists() -> None:
    with pytest.raises(BoardLogExistsError) as taken:
        HarnessRunDetacher(Stub(open_board_log=BoardLogTaken(LOG))).open_board_log("b1")
    assert taken.value.log == LOG


@pytest.mark.parametrize("method, call", [
    pytest.param("open_run_log", lambda d: d.open_run_log("r1"), id="run log"),
    pytest.param("open_board_log", lambda d: d.open_board_log("b1"), id="board log"),
    pytest.param("write_report", lambda d: d.write_report(REPORT, "{}"), id="report"),
    pytest.param("detach", lambda d: d.detach(body, LOG), id="detach"),
])
def test_a_refusal_is_detach_refused(method, call) -> None:
    with pytest.raises(DetachRefusedError) as refused:
        call(HarnessRunDetacher(Stub(**{method: DetachRefused("PermissionError", "denied")})))
    assert (refused.value.kind, refused.value.message) == ("PermissionError", "denied")
```

Create `tests/modules/runs/adapters/test_harness_isolation_probe.py`:

```python
import pytest

from unlit.modules.harness.contract import Isolation, IsolationResolved, IsolationUnavailable, ResolveIsolation
from unlit.modules.runs.adapters.harness_isolation_probe import HarnessIsolationProbe
from unlit.modules.runs.domain.errors import IsolationUnavailableError


class Stub:
    def __init__(self, answer: object) -> None:
        self.answer = answer
        self.sent: list[object] = []

    def resolve_isolation(self, cmd: object) -> object:
        self.sent.append(cmd)
        return self.answer


@pytest.mark.parametrize("answer, then", [
    pytest.param(IsolationResolved(Isolation("bwrap", None)), ("bwrap", None), id="resolved"),
    pytest.param(IsolationResolved(Isolation("direct", "auto fell back")), ("direct", "auto fell back"), id="warned"),
])
def test_resolve_result(answer, then) -> None:
    stub = Stub(answer)
    assert (HarnessIsolationProbe(stub).resolve("auto"), stub.sent) == (then, [ResolveIsolation("auto")])


def test_an_unavailable_mode_is_isolation_unavailable() -> None:
    with pytest.raises(IsolationUnavailableError) as refused:
        HarnessIsolationProbe(Stub(IsolationUnavailable("bwrap", "bwrap --version: not found"))).resolve("bwrap")
    assert (refused.value.mode, refused.value.detail) == ("bwrap", "bwrap --version: not found")
```

Create `tests/modules/runs/adapters/test_board_module_runs_board.py` by copying
`tests/modules/workflow/adapters/test_board_module_board.py` and changing: the import of the adapter to
`from unlit.modules.runs.adapters.board_module_runs_board import BoardModuleRunsBoard`; the class constructed to
`BoardModuleRunsBoard`; the imports of `Card`, `CardNode` to `unlit.modules.runs.domain.published`, of `BoardComment`
to `unlit.modules.runs.domain.board`, of `BoardError`, `BoardLockError` to `unlit.modules.runs.domain.errors`; and
deleting every test of `set_status` (the `RunsBoard` port has none). Every other row, message and error type stays as it
is: the two adapters answer the same board the same way.

Run: `uv run pytest tests/modules/runs/adapters/test_harness_run_detacher.py tests/modules/runs/adapters/test_harness_isolation_probe.py tests/modules/runs/adapters/test_board_module_runs_board.py -q`
Expected: FAIL, `ModuleNotFoundError` for each adapter.

- [ ] **Step 2: Write the three adapters**

Create `unlit/modules/runs/adapters/harness_run_detacher.py`:

```python
from collections.abc import Callable
from pathlib import Path
from typing import Protocol

from unlit.modules.harness.contract import (
    BoardLogTaken,
    Detach,
    Detached,
    DetachRefused,
    DetachResult,
    LogOpened,
    OpenBoardLog,
    OpenBoardLogResult,
    OpenRunLog,
    OpenRunLogResult,
    ReportWritten,
    WriteReport,
    WriteReportResult,
)
from unlit.modules.runs.domain.detach import Child, RunFiles
from unlit.modules.runs.domain.errors import BoardLogExistsError, DetachRefusedError


class _Harness(Protocol):
    def open_run_log(self, cmd: OpenRunLog) -> OpenRunLogResult: ...

    def open_board_log(self, cmd: OpenBoardLog) -> OpenBoardLogResult: ...

    def write_report(self, cmd: WriteReport) -> WriteReportResult: ...

    def detach(self, cmd: Detach) -> DetachResult: ...


class HarnessRunDetacher:
    """`RunDetacher` over the `harness` module's controller; a refusal raises `DetachRefusedError` with harness's kind
    and message."""

    def __init__(self, harness: _Harness) -> None:
        self._harness = harness

    def open_run_log(self, run_id: str) -> RunFiles:
        match self._harness.open_run_log(OpenRunLog(run_id)):
            case LogOpened(log, report):
                return RunFiles(log, report)
            case DetachRefused(kind, message):
                raise DetachRefusedError(kind, message)

    def open_board_log(self, stem: str) -> RunFiles:
        match self._harness.open_board_log(OpenBoardLog(stem)):
            case LogOpened(log, report):
                return RunFiles(log, report)
            case BoardLogTaken(log):
                raise BoardLogExistsError(log)
            case DetachRefused(kind, message):
                raise DetachRefusedError(kind, message)

    def write_report(self, report: Path, text: str) -> None:
        match self._harness.write_report(WriteReport(report, text)):
            case ReportWritten():
                return
            case DetachRefused(kind, message):
                raise DetachRefusedError(kind, message)

    def detach(self, body: Callable[[], None], log: Path) -> Child:
        match self._harness.detach(Detach(body, log)):
            case Detached(spawned):
                return Child(spawned.pid, spawned.go, spawned.abort)
            case DetachRefused(kind, message):
                raise DetachRefusedError(kind, message)
```

Create `unlit/modules/runs/adapters/harness_isolation_probe.py`:

```python
from typing import Protocol, cast

from unlit.modules.harness.contract import (
    IsolationResolved,
    IsolationUnavailable,
    ResolveIsolation,
    ResolveIsolationResult,
)
from unlit.modules.runs.domain.errors import IsolationUnavailableError
from unlit.modules.runs.domain.models import Launcher


class _Harness(Protocol):
    def resolve_isolation(self, command: ResolveIsolation) -> ResolveIsolationResult: ...


class HarnessIsolationProbe:
    """`IsolationProbe` over the `harness` module's controller."""

    def __init__(self, harness: _Harness) -> None:
        self._harness = harness

    def resolve(self, requested: str) -> tuple[Launcher, str | None]:
        match self._harness.resolve_isolation(ResolveIsolation(requested)):
            case IsolationResolved(isolation):
                return cast(Launcher, isolation.mode), isolation.warning
            case IsolationUnavailable(mode, detail):
                raise IsolationUnavailableError(mode, detail)
```

(If `Isolation` is not exported from `unlit.modules.harness.contract`, export it there from
`unlit/modules/harness/domain/published.py` as the contract exports its other published values.)

Create `unlit/modules/runs/adapters/board_module_runs_board.py`: copy
`unlit/modules/workflow/adapters/board_module_board.py` whole, then

1. rename the class to `BoardModuleRunsBoard` and drop the `(BoardPort)` base and its import;
2. replace `from unlit.modules.workflow.domain.board import BoardComment, Card, CardNode` with
   `from unlit.modules.runs.domain.board import BoardComment` and
   `from unlit.modules.runs.domain.published import Card, CardNode`;
3. replace `from unlit.modules.workflow.domain.errors import BoardError, BoardLockError` with
   `from unlit.modules.runs.domain.errors import BoardError, BoardLockError`;
4. delete the `set_status` method and, from the `_Board` protocol and the contract import, `update`, `UpdateCard`,
   `UpdateCardResult`, `Updated`, `Derived`, `Invalid`, `Cyclic`, and the `_STATUSES` constant, which nothing else uses;
5. set the class docstring to: "`RunsBoard` over the `board` module's board, called in-process, with the `harness`
   module's project lock `board` as its write lock. `repo_dir` is made real at each call, the working directory when it
   is `None`; a failure carries the message and error type the `unlit` command line gives for the same answer.
   `lock_timeout` is the wait for the write lock, in seconds; `None` is the harness's default wait."

Check that `runs`' `BoardComment` takes `id`, `body`, `author` (`unlit/modules/runs/domain/board.py`); the copied
`comment_list` builds it with those keywords.

- [ ] **Step 3: Run the tests, gates, commit**

Run the three test files — Expected: PASS.
Run: `uv run ruff check && uv run xarch check --strict && uv run pytest -q` — Expected: all green.

```bash
git add unlit/modules/runs/adapters tests/modules/runs/adapters unlit/modules/harness/contract
git commit -m "feat(runs): the board, detacher and isolation adapters over board and harness"
```

---

### Task 10: `workflow` — the git lock, the recorded runs and the attempt journal

Part C. `HarnessRepositoryLock` (`RepositoryLock` over harness's `HoldProjectLock(repo, "git")`, debt 4),
`RunstoreRecordedRuns` (`RecordedRuns` over `ReadRecordedRun`, debt 2's object), and `RunstoreJournal.record_attempt`
so the one `RunstoreJournal` is also the `PhaseJournal` the agent runner writes through. `RunstoreRecordedRuns` is bound
to nothing: `ReadRecordedRun` names the run alone (Task 3), so one object serves every walk.

**Files:**
- Create: `unlit/modules/workflow/adapters/harness_repository_lock.py`, `unlit/modules/workflow/adapters/runstore_recorded_runs.py`
- Modify: `unlit/modules/workflow/adapters/runstore_journal.py`
- Test: `tests/modules/workflow/adapters/test_harness_repository_lock.py`, `test_runstore_recorded_runs.py` (create),
  `test_runstore_journal.py` (append) — unit

**Interfaces:**
- Consumes: `HarnessController.hold_project_lock`; `RunstoreController.read_recorded_run`, `record_attempt` (tasks 2-3).
- Produces: `HarnessRepositoryLock(harness, timeout: float | None = None)` (`RepositoryLock`);
  `RunstoreRecordedRuns(runstore)` (`RecordedRuns`); `RunstoreJournal.record_attempt(story_id, card_id, phase_name,
  attempt: AttemptRecord) -> None` (so `RunstoreJournal` serves `StepJournal`, `CheckpointJournal` and `PhaseJournal`).

- [ ] **Step 1: Write the failing tests**

Create `tests/modules/workflow/adapters/test_harness_repository_lock.py`:

```python
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

import pytest

from unlit.modules.harness.contract import HoldProjectLock, LockHeld, LockRefused, LockTimedOut
from unlit.modules.workflow.adapters.harness_repository_lock import HarnessRepositoryLock
from unlit.modules.workflow.domain.errors import RepositoryLockTimeoutError


class Stub:
    """Answers `hold_project_lock` with `answer`; `events` records the commands and the lock's enter and exit."""

    def __init__(self, answer: object | None = None) -> None:
        self.events: list[object] = []
        self.answer = LockHeld(self.lock()) if answer is None else answer

    @contextmanager
    def lock(self) -> Iterator[None]:
        self.events.append("enter")
        try:
            yield
        finally:
            self.events.append("exit")

    def hold_project_lock(self, cmd: HoldProjectLock) -> object:
        self.events.append(cmd)
        return self.answer


def test_a_held_lock_is_held_for_the_block_and_released_after_it_raised() -> None:
    stub = Stub()
    with pytest.raises(KeyError), HarnessRepositoryLock(stub).held("/w/repo"):
        stub.events.append("block")
        raise KeyError("boom")
    assert stub.events == [HoldProjectLock(Path("/w/repo"), "git", None), "enter", "block", "exit"]


def test_the_wait_is_the_one_given() -> None:
    stub = Stub()
    with HarnessRepositoryLock(stub, timeout=2.5).held("/w/repo"):
        pass
    assert stub.events[0] == HoldProjectLock(Path("/w/repo"), "git", 2.5)


@pytest.mark.parametrize("answer, message", [
    pytest.param(LockTimedOut(Path("/d/locks/git.lock"), 600.0),
                 "timed out after 600.0s waiting for the git lock /d/locks/git.lock", id="timed out"),
    pytest.param(LockRefused("RuntimeError", "this thread holds the board lock"),
                 "RuntimeError: this thread holds the board lock", id="refused"),
])
def test_a_refused_lock_is_a_lock_timeout_with_nothing_held(answer, message) -> None:
    stub = Stub(answer)
    with pytest.raises(RepositoryLockTimeoutError) as refused, HarnessRepositoryLock(stub).held("/w/repo"):
        stub.events.append("block")
    assert ((refused.value.repo, str(refused.value)), stub.events) == (
        ("/w/repo", message), [HoldProjectLock(Path("/w/repo"), "git", None)]
    )
```

Create `tests/modules/workflow/adapters/test_runstore_recorded_runs.py`:

```python
from datetime import UTC, datetime
from pathlib import Path

import pytest

from unlit.modules.runstore.contract import ReadRecordedRun, RecordedUnreadable, RunRecorded
from unlit.modules.workflow.adapters.runstore_recorded_runs import RunstoreRecordedRuns
from unlit.modules.workflow.domain.dispatch import Dispatch
from unlit.modules.workflow.domain.errors import RecordedRunUnreadable
from unlit.modules.workflow.domain.journal import AttemptRecord, PhaseRecord, RecordedPhase, RecordedRun, RecordedSubtask

AT = datetime(2026, 12, 4, 9, 0, tzinfo=UTC)
DISPATCH = {"harness": "claude", "model": "opus", "role": "coder", "cwd": "/w/wt", "prompt_path": "/d/p",
            "result_path": "/d/r", "timeout": 1800.0}
RUN = {
    "id": "r1", "stories": [{"card_id": "s1", "subtasks": [{"card_id": "c1", "phases": [{
        "name": "implement", "kind": "agent", "status": "started", "started_at": "2026-12-04T09:00:00Z",
        "ended_at": None, "detail": None, "attempts": [{
            "n": 1, "dispatch": DISPATCH, "status": "ok", "exit_code": 0, "duration": 4.5, "prompt_path": "/d/p",
            "result_path": "/d/r", "stdout_path": "/d/o",
        }],
    }]}]}],
}


class Stub:
    def __init__(self, answer: object) -> None:
        self.answer = answer
        self.sent: list[object] = []

    def read_recorded_run(self, cmd: object) -> object:
        self.sent.append(cmd)
        return self.answer


def test_a_recorded_run_is_its_subtasks_phases_and_attempts() -> None:
    stub = Stub(RunRecorded(RUN))
    attempt = AttemptRecord(1, Dispatch.model_validate(DISPATCH), "ok", 0, 4.5, Path("/d/p"), Path("/d/r"), Path("/d/o"))
    phase = RecordedPhase(PhaseRecord("implement", "agent", "started", AT, None, None), (attempt,))
    assert (RunstoreRecordedRuns(stub).read("r1"), stub.sent) == (
        RecordedRun("r1", (RecordedSubtask("s1", "c1", (phase,)),)), [ReadRecordedRun("r1")]
    )


def test_an_unreadable_run_raises_its_reason() -> None:
    with pytest.raises(RecordedRunUnreadable) as unreadable:
        RunstoreRecordedRuns(Stub(RecordedUnreadable("JournalError: run 'r1' has no events"))).read("r1")
    assert unreadable.value.reason == "JournalError: run 'r1' has no events"
```

Append to `tests/modules/workflow/adapters/test_runstore_journal.py` (add `record_attempt` to `StubRunstore` the way its
other three methods are written, and import `RecordAttempt`, `AttemptRecord` from
`unlit.modules.workflow.domain.journal` and `Dispatch` from `unlit.modules.workflow.domain.dispatch`):

```python
ATTEMPT = AttemptRecord(
    2,
    Dispatch(harness="claude", model="opus", role="coder", cwd=Path("/w/wt"), prompt_path=Path("/d/p"),
             result_path=Path("/d/r")),
    "started", None, None, Path("/d/p"), Path("/d/r"), Path("/d/o"),
)


def test_record_attempt_sends_the_attempt_as_json() -> None:
    runstore = StubRunstore(Recorded())
    RunstoreJournal(runstore).record_attempt("223f9973", "4957ac74", "implement", ATTEMPT)
    assert runstore.sent == [RecordAttempt("223f9973", "4957ac74", "implement", {
        "n": 2, "dispatch": ATTEMPT.dispatch.model_dump(mode="json"), "status": "started", "exit_code": None,
        "duration": None, "prompt_path": "/d/p", "result_path": "/d/r", "stdout_path": "/d/o",
    })]


@pytest.mark.parametrize("answer, raised", [
    pytest.param(RecordRefused("StoreBusyError", "busy"), JournalBusy, id="busy"),
    pytest.param(RecordRefused("NoRunOpenError", "no run"), EngineError, id="no run"),
])
def test_a_refused_attempt_raises_as_the_other_writes_do(answer, raised) -> None:
    with pytest.raises(raised):
        RunstoreJournal(StubRunstore(answer)).record_attempt("223f9973", "4957ac74", "implement", ATTEMPT)
```

Run: `uv run pytest tests/modules/workflow/adapters/test_harness_repository_lock.py tests/modules/workflow/adapters/test_runstore_recorded_runs.py tests/modules/workflow/adapters/test_runstore_journal.py -q`
Expected: FAIL, `ModuleNotFoundError` for the two new adapters, `AttributeError: ... 'record_attempt'` for the journal.

- [ ] **Step 2: Write the adapters**

Create `unlit/modules/workflow/adapters/harness_repository_lock.py`:

```python
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Protocol

from unlit.modules.harness.contract import HoldProjectLock, HoldProjectLockResult, LockHeld, LockRefused, LockTimedOut
from unlit.modules.workflow.domain.errors import RepositoryLockTimeoutError

_LOCK_NAME = "git"


class _Harness(Protocol):
    def hold_project_lock(self, cmd: HoldProjectLock) -> HoldProjectLockResult: ...


class HarnessRepositoryLock:
    """`RepositoryLock` over the `harness` module's project lock `git`: one lock per repository across spellings, threads
    and processes. `timeout` is the wait in seconds; `None` is the harness's default wait. A wait that ran out, and a
    lock the harness refused, raise `RepositoryLockTimeoutError` naming `repo` as given, nothing held."""

    def __init__(self, harness: _Harness, timeout: float | None = None) -> None:
        self._harness = harness
        self._timeout = timeout

    @contextmanager
    def held(self, repo: str) -> Iterator[None]:
        match self._harness.hold_project_lock(HoldProjectLock(Path(repo), _LOCK_NAME, self._timeout)):
            case LockHeld(lock):
                with lock:
                    yield
            case LockTimedOut(path, timeout):
                raise RepositoryLockTimeoutError(f"timed out after {timeout}s waiting for the git lock {path}", repo=repo)
            case LockRefused(kind, message):
                raise RepositoryLockTimeoutError(f"{kind}: {message}", repo=repo)
```

Create `unlit/modules/workflow/adapters/runstore_recorded_runs.py`:

```python
from collections.abc import Mapping
from datetime import datetime
from pathlib import Path
from typing import Any, Protocol

from unlit.modules.runstore.contract import ReadRecordedRun, ReadRecordedRunResult, RecordedUnreadable, RunRecorded
from unlit.modules.workflow.domain.dispatch import Dispatch
from unlit.modules.workflow.domain.errors import RecordedRunUnreadable
from unlit.modules.workflow.domain.journal import AttemptRecord, PhaseRecord, RecordedPhase, RecordedRun, RecordedSubtask


class _Runstore(Protocol):
    def read_recorded_run(self, cmd: ReadRecordedRun) -> ReadRecordedRunResult: ...


class RunstoreRecordedRuns:
    """`RecordedRuns` over the `runstore` module's controller: a run as its events last recorded it, its subtasks in
    story order, then subtask order."""

    def __init__(self, runstore: _Runstore) -> None:
        self._runstore = runstore

    def read(self, run_id: str) -> RecordedRun:
        match self._runstore.read_recorded_run(ReadRecordedRun(run_id)):
            case RunRecorded(run):
                return RecordedRun(run_id, tuple(
                    RecordedSubtask(story["card_id"], subtask["card_id"], tuple(_phase(each) for each in subtask["phases"]))
                    for story in run["stories"]
                    for subtask in story["subtasks"]
                ))
            case RecordedUnreadable(reason):
                raise RecordedRunUnreadable(reason)


def _phase(phase: Mapping[str, Any]) -> RecordedPhase:
    record = PhaseRecord(
        phase["name"], phase["kind"], phase["status"], _time(phase["started_at"]), _time(phase["ended_at"]),
        phase["detail"],
    )
    return RecordedPhase(record, tuple(_attempt(each) for each in phase["attempts"]))


def _attempt(attempt: Mapping[str, Any]) -> AttemptRecord:
    return AttemptRecord(
        attempt["n"],
        Dispatch.model_validate(attempt["dispatch"]),
        attempt["status"],
        attempt["exit_code"],
        attempt["duration"],
        Path(attempt["prompt_path"] or ""),
        Path(attempt["result_path"] or ""),
        Path(attempt["stdout_path"] or ""),
    )


def _time(text: str | None) -> datetime | None:
    return None if text is None else datetime.fromisoformat(text)
```

In `unlit/modules/workflow/adapters/runstore_journal.py`: import `RecordAttempt`, `RecordRowResult` from the runstore
contract and `AttemptRecord` from `unlit.modules.workflow.domain.journal`; add to `_Runstore`:

```python
    def record_attempt(self, cmd: RecordAttempt) -> RecordRowResult: ...
```

change the class docstring to "`StepJournal`, `CheckpointJournal` and `PhaseJournal` over the run store: each write is
a `runstore` command, and a refusal is raised.", add `RecordRowResult` to `_settle`'s parameter union, and add:

```python
    def record_attempt(self, story_id: str, card_id: str, phase_name: str, attempt: AttemptRecord) -> None:
        """Record `attempt` of `phase_name` of `card_id` in `story_id`. `JournalBusy` with the store's text when the
        store gave up after its retries; `EngineError` naming the refusal for any other."""
        entry = {
            "n": attempt.n,
            "dispatch": attempt.dispatch.model_dump(mode="json"),
            "status": attempt.status,
            "exit_code": attempt.exit_code,
            "duration": attempt.duration,
            "prompt_path": str(attempt.prompt_path),
            "result_path": str(attempt.result_path),
            "stdout_path": str(attempt.stdout_path),
        }
        _settle(self._runstore.record_attempt(RecordAttempt(story_id, card_id, phase_name, entry)))
```

- [ ] **Step 3: Run the tests, gates, commit**

Run the three test files — Expected: PASS.
Run: `uv run ruff check && uv run xarch check --strict && uv run pytest -q` — Expected: all green.

```bash
git add unlit/modules/workflow/adapters tests/modules/workflow/adapters
git commit -m "feat(workflow): the git lock over harness, recorded runs over runstore, and attempts in the run journal"
```

---

### Task 11: `workflow` — `DescribeWorkflows`

Part C (D5). Each declared workflow's name, current digest and agent phase names. Building `task` and `integrate` makes
Python objects only (no file read, no compile), so the composition may describe them once while it is built.

**Files:**
- Modify: `unlit/modules/workflow/contract/commands.py`, `results.py`, `__init__.py`
- Modify: `unlit/modules/workflow/application/services/declared_workflows_service.py` (`describe`)
- Modify: `unlit/modules/workflow/application/controller.py` (keyword `workflows`, method `describe_workflows`)
- Modify: `tests/modules/workflow/application/helpers.py`, `tests/modules/workflow/walk_rig.py` (pass `workflows=`)
- Test: `tests/modules/workflow/application/test_describe_workflows.py` (integration)

**Interfaces:**
- Produces: `DescribeWorkflows()`; `WorkflowDescription(name: str, digest: str, agent_phases: tuple[str, ...])`;
  `WorkflowsDescribed(workflows: tuple[WorkflowDescription, ...])`; `DeclaredWorkflowsService.describe() ->
  tuple[WorkflowDescription, ...]`; `WorkflowController.describe_workflows(DescribeWorkflows) -> WorkflowsDescribed`;
  `WorkflowController.__init__` gains the keyword `workflows: DeclaredWorkflowsService`.

- [ ] **Step 1: Write the failing test**

Create `tests/modules/workflow/application/test_describe_workflows.py`:

```python
"""Integration: the declared workflows, each with its name, current digest and agent phases, through the controller."""

from tests.modules.workflow.application.helpers import declared, walk_parts
from unlit.modules.workflow.application.logic.agent_phase_names import agent_phase_names
from unlit.modules.workflow.contract import DescribeWorkflows, WorkflowDescription, WorkflowsDescribed

TASK_AGENTS = ("explore", "spec", "validate_spec", "plan", "validate_plan", "implement", "review")


def test_the_task_then_the_integrate_workflow_with_their_digests_and_agent_phases() -> None:
    service = declared().service
    task, integrate = service.task(), service.integrate()
    described = walk_parts().controller.describe_workflows(DescribeWorkflows())
    assert described == WorkflowsDescribed((
        WorkflowDescription("task", task.digest(), TASK_AGENTS),
        WorkflowDescription("integrate", integrate.digest(), agent_phase_names(integrate)),
    ))


def test_the_integrate_workflow_dispatches_the_resolver() -> None:
    described = walk_parts().controller.describe_workflows(DescribeWorkflows())
    assert described.workflows[1].agent_phases == ("resolve",)
```

(`declared` and `walk_parts` are the existing helpers of `tests/modules/workflow/application/helpers.py`; check that
`declared` is importable from there, else import it from where `helpers.py` imports it.)

Run: `uv run pytest tests/modules/workflow/application/test_describe_workflows.py -q` — Expected: FAIL, `ImportError:
cannot import name 'DescribeWorkflows'`.

- [ ] **Step 2: Implement**

Append to `unlit/modules/workflow/contract/commands.py`:

```python
@dataclass(frozen=True)
class DescribeWorkflows:
    """Describe each declared workflow: its name, its current digest and the agent phases it dispatches."""
```

Append to `unlit/modules/workflow/contract/results.py`:

```python
@dataclass(frozen=True)
class WorkflowDescription:
    """One declared workflow: its name, its current digest, and its agent phase names in declared order."""

    name: str
    digest: str
    agent_phases: tuple[str, ...]


@dataclass(frozen=True)
class WorkflowsDescribed:
    """Every declared workflow, `task` then `integrate`."""

    workflows: tuple[WorkflowDescription, ...]
```

Export the three names from `contract/__init__.py`. Add to `DeclaredWorkflowsService` (import `agent_phase_names` from
`unlit.modules.workflow.application.logic.agent_phase_names` and `WorkflowDescription` from the contract):

```python
    def describe(self) -> tuple[WorkflowDescription, ...]:
        """`task` then `integrate`, each with its name, its digest and its agent phase names; builds the two workflows
        and nothing else."""
        return tuple(
            WorkflowDescription(each.name, each.digest(), agent_phase_names(each)) for each in (self.task(), self.integrate())
        )
```

In `WorkflowController.__init__` add the keyword parameter `workflows: DeclaredWorkflowsService` (stored as
`self._workflows`) and the method:

```python
    def describe_workflows(self, cmd: DescribeWorkflows) -> WorkflowsDescribed:
        """Every declared workflow, `task` then `integrate`, with its name, current digest and agent phase names. Reads
        no file and compiles nothing."""
        return WorkflowsDescribed(self._workflows.describe())
```

Pass the declared service where the controller is built in tests: in `tests/modules/workflow/application/helpers.py`
`walk_parts`, bind `workflows = declared().service`, pass `workflows=workflows` to `WalkService(...)` in place of
`declared().service` and `workflows=workflows` to `WorkflowController(...)`; in `tests/modules/workflow/walk_rig.py`
`Rig.controller`, bind `workflows = declared_over(self.git, self.files, self.board, self.runner, self.logs)`, pass it to
`WalkService(workflows=...)` and `WorkflowController(..., workflows=workflows)`.

- [ ] **Step 3: Run the tests, gates, commit**

Run: `uv run pytest tests/modules/workflow -q` — Expected: PASS.
Run: `uv run ruff check && uv run xarch check --strict && uv run pytest -q` — Expected: all green.

```bash
git add unlit/modules/workflow tests/modules/workflow
git commit -m "feat(workflow): DescribeWorkflows names each declared workflow's digest and agent phases"
```

---

### Task 12: the composition — `_workflow`, `_runs`, the five commands, and the debt proofs

Part D. `app.py` builds `WorkflowController` over the real adapters, with the four debts paid, and `RunsController`
over the adapters of part B; `App` gains `workflow` and `runs`; `_cli()` registers `run`, `resume`, `pause`, `cancel`,
`reset`. Building the app opens no store, reads no profile and compiles no workflow (`describe_workflows` builds the two
declared workflows as Python objects only).

**Files:**
- Modify: `unlit/bootstrap/app.py`
- Test: `tests/acceptance/test_composition.py` (acceptance: `xarch where` — builds the app with `bootstrap/`, no fakes)

**Interfaces:**
- Consumes: every adapter of tasks 1-11; `DescribeWorkflows` (Task 11).
- Produces: `App.workflow: WorkflowController`, `App.runs: RunsController`; `unlit run|resume|pause|cancel|reset`.

- [ ] **Step 1: Write the failing acceptance tests**

Create `tests/acceptance/test_composition.py`:

```python
import json
import os
import subprocess
import sys
import textwrap
import threading
from pathlib import Path

import pytest
from typer.testing import CliRunner

from unlit.bootstrap.app import App, build_app
from unlit.bootstrap.settings import Settings

HANG_GUARD = 30.0
"""How long a test waits on a thread, a pipe or a child before it calls the test broken; never compared with a
duration."""

_APP = textwrap.dedent(
    """
    import json
    import sys
    from pathlib import Path
    from unlit.bootstrap.app import build_app
    from unlit.bootstrap.settings import Settings
    app = build_app(Settings.from_env({"XDG_DATA_HOME": sys.argv[1]}))
    """
)

_LOCK_PROBE = _APP + textwrap.dedent(
    """
    from unlit.modules.harness.contract import HoldProjectLock, LockHeld
    result = app.harness.hold_project_lock(HoldProjectLock(Path(sys.argv[2]), "git", 0))
    if isinstance(result, LockHeld):
        with result.lock:
            pass
    print(type(result).__name__, flush=True)
    """
)

_WORKTREE = _APP + textwrap.dedent(
    """
    from unlit.modules.workflow.contract import EnsureWorktree
    answer = app.workflow.ensure_worktree(EnsureWorktree("m5/c1", "main", Path(sys.argv[3]), Path(sys.argv[2])))
    print(type(answer).__name__, flush=True)
    """
)

_WALK = _APP + textwrap.dedent(
    """
    from unlit.modules.runstore.contract import HoldRun, RecordRun, RecordStory, RecordSubtaskRow, ReleaseRun, RunHeld
    from unlit.modules.runstore.domain.store_layout import StoreLayout
    from unlit.modules.workflow.contract import AgentSettings, Card, RunPlace, WalkSubtask


    class Subtask:
        def __init__(self, card_id, branch, base_branch, worktree_path):
            self.card_id = card_id
            self.branch = branch
            self.base_branch = base_branch
            self.worktree_path = worktree_path


    repo, run_id = Path(sys.argv[2]), sys.argv[3]
    held = app.runstore.hold_run(HoldRun(repo, run_id))
    assert isinstance(held, RunHeld)
    folder = StoreLayout(app.settings.data_dir).run_path(run_id)
    try:
        app.runstore.record_run(RecordRun({
            "id": run_id, "workflow": "task", "repo_dir": str(repo), "base_branch": "main", "branch_prefix": "m5",
            "status": "started", "started_at": "2026-12-04T09:00:00Z",
        }))
        app.runstore.record_story(RecordStory({"card_id": "s1", "title": "Story", "level": 0, "status": "started"}))
        app.runstore.record_subtask_row(RecordSubtaskRow("s1", {
            "card_id": "c1", "branch": "m5/c1", "base_branch": "main", "status": "started",
        }))
        walked = app.workflow.walk_subtask(WalkSubtask(
            workflow="task", story_id="s1",
            subtask=Subtask("c1", "m5/c1", "main", None), repo_dir=repo, run=RunPlace(run_id, folder),
            agents=AgentSettings("direct"), commands=("git rev-parse --verify HEAD",),
            card=Card(id="c1", title="Do it", status="todo", parent_id="s1"),
            parent_story=Card(id="s1", title="Story", status="in_progress"),
            extra_context={"suite_cmds": ["git rev-parse --verify HEAD"], "allow_no_verification": False,
                           "caller_provided": True, "provided_verification": None},
        ))
    finally:
        app.runstore.release_run(ReleaseRun(held.token))
    prompts = [each.read_text(encoding="utf-8") for each in sorted(folder.rglob("prompt.txt"))]
    print(json.dumps({"walked": type(walked).__name__, "detail": repr(walked), "prompts": prompts}), flush=True)
    """
)

_RUN_LOG = _APP + textwrap.dedent(
    """
    from unlit.modules.harness.contract import LogOpened, OpenRunLog
    from unlit.modules.runstore.domain.store_layout import StoreLayout
    opened = app.harness.open_run_log(OpenRunLog(sys.argv[2]))
    assert isinstance(opened, LogOpened)
    print(json.dumps({"log": str(opened.log), "folder": str(StoreLayout(app.settings.data_dir).run_path(sys.argv[2]))}))
    """
)


def git(repo: Path, *args: str) -> str:
    return subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True, text=True).stdout


def a_repository(tmp_path: Path, files: dict[str, str] | None = None) -> Path:
    repo = tmp_path / "repo"
    repo.mkdir()
    git(repo, "init", "-b", "main")
    git(repo, "config", "user.email", "test@example.com")
    git(repo, "config", "user.name", "Test")
    for name, body in {"README.md": "base\n", **(files or {})}.items():
        (repo / name).write_text(body, encoding="utf-8")
    git(repo, "add", ".")
    git(repo, "commit", "-m", "base")
    return repo


def an_app(tmp_path: Path) -> tuple[App, Path]:
    data = tmp_path / "data"
    return build_app(Settings.from_env({"XDG_DATA_HOME": str(data)})), data


def child(script: str, *args: str, env: dict[str, str] | None = None) -> subprocess.Popen[str]:
    return subprocess.Popen(
        [sys.executable, "-c", script, *args], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
        env={**os.environ, **(env or {})},
    )


def finished(process: subprocess.Popen[str]) -> str:
    out, err = process.communicate(timeout=HANG_GUARD)
    assert process.returncode == 0, err
    return out.strip()


def probe(data: Path, repo: Path) -> str:
    return finished(child(_LOCK_PROBE, str(data), str(repo)))


def test_the_app_holds_the_workflow_and_runs_controllers_and_registers_the_engine_commands(tmp_path: Path) -> None:
    app, _ = an_app(tmp_path)
    shown = CliRunner().invoke(app.cli, ["--help"], obj=app)
    listed = {name for name in ("run", "resume", "pause", "cancel", "reset") if f" {name} " in shown.stdout}
    assert (shown.exit_code, listed, app.workflow is not None, app.runs is not None) == (
        0, {"run", "resume", "pause", "cancel", "reset"}, True, True,
    )


def test_building_the_app_creates_no_run_database(tmp_path: Path) -> None:
    app, _ = an_app(tmp_path)
    assert not (app.settings.data_dir / "runs.db").exists()


def test_a_worktree_step_holds_the_repositorys_git_lock_across_processes(tmp_path: Path) -> None:
    repo = a_repository(tmp_path)
    entered, release = tmp_path / "entered", tmp_path / "release"
    os.mkfifo(entered)
    os.mkfifo(release)
    hook = repo / ".git" / "hooks" / "post-checkout"
    hook.write_text(f"#!/bin/sh\necho in > '{entered}'\ncat '{release}' > /dev/null\n", encoding="utf-8")
    hook.chmod(0o755)
    data = tmp_path / "data"
    walking = child(_WORKTREE, str(data), str(repo), str(tmp_path / "wt"))
    reached = threading.Thread(target=lambda: entered.read_text(), daemon=True)
    reached.start()
    reached.join(HANG_GUARD)
    assert not reached.is_alive(), "the worktree step never reached its checkout hook"
    held_elsewhere = probe(data, repo)
    with release.open("w"):
        pass
    assert (held_elsewhere, finished(walking), probe(data, repo)) == ("LockTimedOut", "WorktreeEnsured", "LockHeld")


def test_a_walk_reads_the_repositorys_documents_through_the_reader(tmp_path: Path) -> None:
    repo = a_repository(tmp_path, {"CLAUDE.md": "the repository rule: every card leaves the gates green\n"})
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    stand_in = bin_dir / "claude"
    stand_in.write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
    stand_in.chmod(0o755)
    path = f"{bin_dir}{os.pathsep}{os.environ['PATH']}"
    walked = json.loads(finished(child(
        _WALK, str(tmp_path / "data"), str(repo), "20261204T090000Z-c1c1c1c1", env={"PATH": path},
    )))
    assert walked["walked"] == "SubtaskWalked", walked["detail"]
    assert walked["prompts"] and "the repository rule: every card leaves the gates green" in walked["prompts"][0]


def test_a_detached_runs_log_lands_in_runstores_run_folder(tmp_path: Path) -> None:
    opened = json.loads(finished(child(_RUN_LOG, str(tmp_path / "data"), "20261204T090000Z-d1d1d1d1")))
    assert Path(opened["log"]).parent == Path(opened["folder"])
```
```

The last test is the proof of `test_detach.md` Finding 3: the detacher the runs controller is built with opens its
log through harness, whose run folders are runstore's (`RunstoreRunFolders`).

- [ ] **Step 2: Run them to see them fail**

Run: `uv run pytest tests/acceptance/test_composition.py -q`
Expected: FAIL: `AttributeError: 'App' object has no attribute 'workflow'` (and `--help` lists no `run`).

- [ ] **Step 3: Write the composition**

In `unlit/bootstrap/app.py` add the imports (each from the module named by the class's file, as listed in the file
structure of tasks 1-11 and in `tests/modules/workflow/walk_rig.py` / `tests/modules/runs/application/services/story_rig.py`
for the services): `os`; `partial` from `functools`; the five command modules `run`, `resume`, `pause`, `cancel`,
`reset` from `unlit.cli.commands` (as `run_commands`, `resume_commands`, `pause_commands`, `cancel_commands`,
`reset_commands`); `StopSignal`; the workflow adapters `GitCli`, `DiskFiles`, `HarnessLauncher`, `LocalDispatchFiles`,
`LocalRepoDocReader`, `LocalSuiteLogs`, `PackagedRoleFiles`, `PygentsEngine`, `RunstoreJournal`,
`RunstoreRecordedRuns`, `HarnessRepositoryLock`, `SubprocessCommandRunner`, `SystemSleeper`, `TempScratch`,
`ThreadBridge`; the workflow services `AgentRunnerService`, `AttemptService`, `CheckpointService`,
`DeclaredWorkflowsService`, `DocsBackfillService`, `DocsCommitService`, `GateEvaluationService`, `IntegrateService`,
`MergeGateService`, `PlanCheckService`, `RepositoryGitService`, `RollupService`, `StaleBaseService`,
`StepRunnerService`, `SuiteVerdictService`, `VerifyService`, `WalkService`, `WorktreeService`; `WorkflowController`;
`RunnerSettings` (`unlit.modules.workflow.domain.dispatch`), `RunPlace`, `StepSettings`
(`unlit.modules.workflow.domain.step_run`); `DescribeWorkflows`; the runs adapters of tasks 5-9 plus
`GrafoGraphRunner`, `ProfileRunSettings`; every service `story_rig.py` imports from `unlit.modules.runs.application.services`
plus `SubtaskDriveService`, `ControlService` (as `RunsControlService`), `ResetService`; `RunsController`; `AgentPhases`
(`unlit.modules.runs.domain.settings`), `Run` (`unlit.modules.runs.domain.models`).

Add the two fields to `App`, after `workflow_board`:

```python
    workflow: WorkflowController
    runs: RunsController
```

In `build_app`, after `workflow_board = BoardModuleBoard(board, harness, files)`:

```python
    workflow = _workflow(files=files, clock=clock, harness=harness, runstore=runstore, board=workflow_board)
    runs = _runs(
        settings=settings, files=files, clock=clock, runstore=runstore, harness=harness, workflow=workflow, board=board,
        profile=profile,
    )
```

and pass `workflow=workflow, runs=runs,` to `App(...)`. Add the two builders after `_harness`:

```python
def _workflow(
    *, files: LocalFiles, clock: SystemClock, harness: HarnessController, runstore: RunstoreController, board: BoardModuleBoard
) -> WorkflowController:
    git = GitCli()
    disk = DiskFiles(files)
    lock = HarnessRepositoryLock(harness)
    journal = RunstoreJournal(runstore)
    recorded = RunstoreRecordedRuns(runstore)
    roles = PackagedRoleFiles(files)
    attempts = AttemptService(LocalDispatchFiles(files))
    gates = GateEvaluationService()
    launcher = HarnessLauncher(harness)
    sleeper = SystemSleeper()
    verify = VerifyService(SubprocessCommandRunner(ChildProcesses(), dict(os.environ), files), LocalSuiteLogs(files))
    worktree = WorktreeService(git, disk, lock, StaleBaseService(git, lock))
    merge_gate = MergeGateService(git, disk)
    rollup = RollupService(board)
    declared = DeclaredWorkflowsService(
        worktree,
        PlanCheckService(disk),
        DocsCommitService(git, disk, DocsBackfillService(git, TempScratch(), clock)),
        rollup,
        verify,
        merge_gate,
        roles,
    )

    def agent_runner(settings: RunnerSettings, stop: StopSignal) -> AgentRunnerService:
        return AgentRunnerService(
            roles=roles, launcher=launcher, journal=journal, attempts=attempts, gates=gates, clock=clock,
            settings=settings, sleeper=sleeper, stop=stop, recorded=recorded, cancelled=ThreadBridge.cancelled,
        )

    def checkpoints(run: RunPlace) -> CheckpointService:
        return CheckpointService(journal=journal, attempts=attempts, wall_clock=clock, run=run, recorded=recorded)

    def steps(settings: StepSettings) -> StepRunnerService:
        return StepRunnerService(
            journal=journal, attempts=attempts, gates=gates, clock=clock, settings=settings, cancelled=ThreadBridge.cancelled,
        )

    walk = WalkService(
        engine=PygentsEngine(),
        workflows=declared,
        worktree=worktree,
        files=disk,
        repo_docs=LocalRepoDocReader(files),
        agent_runner=agent_runner,
        checkpoints=checkpoints,
        steps=steps,
        clock=clock,
    )
    return WorkflowController(
        walk,
        worktree=worktree,
        integrate=IntegrateService(git, worktree),
        merge_gate=merge_gate,
        repository=RepositoryGitService(git, lock),
        suite=SuiteVerdictService(verify),
        rollup=rollup,
        workflows=declared,
    )


def _runs(
    *,
    settings: Settings,
    files: LocalFiles,
    clock: SystemClock,
    runstore: RunstoreController,
    harness: HarnessController,
    workflow: WorkflowController,
    board: BoardController,
    profile: ProfileController,
) -> RunsController:
    layout = StoreLayout(settings.data_dir)
    records = RunstoreRunRecords(runstore)
    outbox = RunstoreOutboxRecords(runstore)
    board_port = BoardModuleRunsBoard(board, harness, files)
    steps = WorkflowControllerSteps(workflow)
    detacher = HarnessRunDetacher(harness)
    isolation = HarnessIsolationProbe(harness)
    graph = GrafoGraphRunner()
    described = {each.name: each for each in workflow.describe_workflows(DescribeWorkflows()).workflows}
    digests = {name: each.digest for name, each in described.items()}
    phases = AgentPhases(
        task=described["task"].agent_phases,
        milestone=tuple(dict.fromkeys((*described["task"].agent_phases, *described["integrate"].agent_phases))),
    )

    def walker(run: Run) -> WorkflowSubtaskWalker:
        return WorkflowSubtaskWalker(workflow, run, layout.run_path(run.id))

    def drivers(run: Run) -> SubtaskDriveService:
        return SubtaskDriveService(walker(run))

    comments = CommentOutboxService(outbox, board_port, clock)
    posters = partial(RunCommentService, comments, clock)

    def supervisors(run: Run, poster: RunCommentService) -> SuperviseService:
        bases = BasesService(steps, walker(run), records)
        lane = LaneService(
            records, board_port, bases, BaseOnlyLaneService(bases, records, poster), drivers(run), StoryRecorderService,
            poster,
        )
        return SuperviseService(graph, lane)

    def integrations(run: Run) -> IntegrationService:
        return IntegrationService(steps, walker(run), records)

    upkeep = RepositoryUpkeepService(steps)
    census = StoryCensusService(steps)
    milestone_resume = MilestoneResumeService(records)
    engine = MilestoneEngineService(
        records, PlanRecordService(records), upkeep, milestone_resume, comments, posters, supervisors, integrations,
        clock, digests,
    )
    story_preflights = StoryPreflightService(records, board_port, clock, upkeep, census)
    milestone_preflights = MilestonePreflightService(records, board_port, clock, milestone_resume, upkeep, census)
    board_preflights = BoardPreflightService(records, board_port, steps, clock)
    card_preflights = CardPreflightService(records, board_port, clock)
    milestones = MilestoneRunService(milestone_preflights, engine)
    cards = CardRunService(card_preflights, records, drivers, comments, clock)
    board_runs = BoardRunService(board_preflights, milestones.run_async, graph)
    task_resumes = TaskResumeService(records, board_port, drivers, comments, clock, digests["task"])

    return RunsController(
        cards,
        StoryRunService(story_preflights, engine),
        milestones,
        board_runs,
        DetachRunService(
            cards, card_preflights, story_preflights, milestone_preflights, engine, records, detacher,
            HandOffService(records, detacher),
        ),
        DetachBoardService(board_preflights, board_runs, detacher, clock),
        DryRunService(board_port, census, board_preflights),
        control=RunsControlService(records),
        reset=ResetService(records, clock),
        resume=ResumeService(records, clock, isolation, task_resumes, milestones, phases=phases),
        flags=RunFlagsService(
            records, RunSettingsService(ProfileRunSettings(profile)), phases, isolation=isolation,
            base=BaseBranchService(steps),
        ),
    )
```

In `_cli()`, after `runs_commands.register(cli)`:

```python
    run_commands.register(cli)
    resume_commands.register(cli)
    pause_commands.register(cli)
    cancel_commands.register(cli)
    reset_commands.register(cli)
```

Every constructor's argument order above is the one `story_rig.py` uses; where a service's `__init__` differs from it,
the service's `__init__` wins (read it). `SubprocessCommandRunner`'s second argument is the environment its commands run
with; `dict(os.environ)` is the program's own, read once at build. If `xarch` refuses `os.environ` in `bootstrap/`
(`xarch where unlit/bootstrap/app.py` says "may import everything"), pass `settings`'s environment instead if it holds
one.

- [ ] **Step 4: Run the tests to see them pass**

Run: `timeout 300 uv run pytest tests/acceptance/test_composition.py -q`
Expected: PASS, 5 tests. If the repository-documents walk escalates at `worktree` rather than at `explore`, read the
walk's `detail` (the test prints `repr(walked)`) and fix the wiring it names, not the test.

- [ ] **Step 5: Gates**

Run: `uv run ruff check && uv run xarch check --strict && uv run pytest -q`
Expected: all green; the dead-code findings any earlier task deferred are now gone.

- [ ] **Step 6: Commit**

```bash
git add unlit/bootstrap/app.py tests/acceptance/test_composition.py
git commit -m "feat(bootstrap): compose the workflow and runs controllers and register run, resume, pause, cancel and reset"
```

---

### Task 13: the engine commands through the real program

Part E. One command in, envelope and exit code out, through `build_app`; no agent runs.

**Files:**
- Test: `tests/acceptance/test_engine_commands.py` (acceptance)

**Interfaces:**
- Consumes: `App.cli` with the five commands (Task 12); a child process that holds a run through `app.runstore`
  (`hold_run`, `record_run`, `release_run`) to make a live or a dead run, so the live lease is another process's pid.

- [ ] **Step 1: Write the tests**

Create `tests/acceptance/test_engine_commands.py`:

```python
import json
import subprocess
import sys
import textwrap
from pathlib import Path

import pytest
from typer.testing import CliRunner

from unlit.bootstrap.app import App, build_app
from unlit.bootstrap.settings import Settings

UNKNOWN = "20261204T090000Z-00000000"
HANG_GUARD = 30.0
"""How long a test waits on a pipe or a child before it calls the test broken; never compared with a duration."""

_HOLDER = textwrap.dedent(
    """
    import sys
    from pathlib import Path
    from unlit.bootstrap.app import build_app
    from unlit.bootstrap.settings import Settings
    from unlit.modules.runstore.contract import HoldRun, RecordRun, ReleaseRun, RunHeld
    app = build_app(Settings.from_env({"XDG_DATA_HOME": sys.argv[1]}))
    repo, run_id, stays = Path(sys.argv[2]), sys.argv[3], sys.argv[4] == "live"
    held = app.runstore.hold_run(HoldRun(repo, run_id))
    assert isinstance(held, RunHeld)
    app.runstore.record_run(RecordRun({
        "id": run_id, "workflow": "task", "repo_dir": str(repo), "base_branch": "main", "branch_prefix": "m5",
        "status": "started", "started_at": "2026-12-04T09:00:00Z",
    }))
    print("held", flush=True)
    if stays:
        sys.stdin.read()
    app.runstore.release_run(ReleaseRun(held.token))
    """
)


def git(repo: Path, *args: str) -> None:
    subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True, text=True)


def holder(app: App, repo: Path, mode: str) -> subprocess.Popen[str]:
    process = subprocess.Popen(
        [sys.executable, "-c", _HOLDER, str(app.settings.data_dir.parent), str(repo), UNKNOWN, mode],
        stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
    )
    assert process.stdout is not None
    assert process.stdout.readline() == "held\n", process.communicate(timeout=HANG_GUARD)[1]
    return process


@pytest.fixture
def repo(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    root = tmp_path / "repo"
    root.mkdir()
    git(root, "init", "-b", "main")
    git(root, "config", "user.email", "test@example.com")
    git(root, "config", "user.name", "Test")
    (root / "README.md").write_text("base\n", encoding="utf-8")
    git(root, "add", ".")
    git(root, "commit", "-m", "base")
    monkeypatch.chdir(root)
    return root


@pytest.fixture
def app(tmp_path: Path) -> App:
    return build_app(Settings.from_env({"XDG_DATA_HOME": str(tmp_path / "data")}))


def invoke(app: App, *args: str) -> tuple[int, dict]:
    result = CliRunner().invoke(app.cli, list(args), obj=app)
    return result.exit_code, json.loads(result.stdout)


def seeded(app: App) -> dict[str, str]:
    ids: dict[str, str] = {}
    assert CliRunner().invoke(app.cli, ["init"], obj=app).exit_code == 0
    for name, parent in (("Milestone 5", None), ("Story 1", "Milestone 5"), ("Subtask 1", "Story 1")):
        args = ["add", "--title", name] + ([] if parent is None else ["--parent", ids[parent]])
        ids[name] = invoke(app, *args)[1]["data"]["id"]
    return ids


@pytest.mark.parametrize("args", [
    pytest.param(("pause", UNKNOWN), id="pause"),
    pytest.param(("cancel", UNKNOWN), id="cancel"),
    pytest.param(("reset", UNKNOWN), id="reset"),
    pytest.param(("resume", UNKNOWN, "--verify", "git rev-parse --verify HEAD"), id="resume"),
])
def test_an_unknown_run_is_refused_with_its_envelope(app: App, repo: Path, args: tuple[str, ...]) -> None:
    code, envelope = invoke(app, *args, "--repo-dir", str(repo))
    assert (code, envelope["ok"], envelope["error"]["type"]) == (3, False, "UnknownRunError")


def test_a_run_in_a_folder_that_is_no_repository_is_refused(app: App, repo: Path, tmp_path: Path) -> None:
    code, envelope = invoke(app, "run", "--card", "c1", "--repo-dir", str(tmp_path / "nowhere"),
                            "--verify", "git rev-parse --verify HEAD")
    assert (code, envelope["error"]["type"]) == (3, "RepoDirError")


def test_a_reset_of_a_live_run_is_refused(app: App, repo: Path) -> None:
    holding = holder(app, repo, "live")
    try:
        code, envelope = invoke(app, "reset", UNKNOWN, "--repo-dir", str(repo))
    finally:
        holding.communicate(timeout=HANG_GUARD)
    assert (code, envelope["error"]["type"]) == (3, "RunIsLiveError")


def test_a_dry_run_of_a_story_previews_it_and_writes_no_run(app: App, repo: Path) -> None:
    seeded(app)
    code, envelope = invoke(app, "run", "--story", "Story 1", "--branch-prefix", "m5", "--dry-run", "--repo-dir", str(repo))
    _, runs = invoke(app, "runs", "--repo-dir", str(repo))
    assert (code, envelope["ok"], runs["data"]["runs"]) == (0, True, [])


def test_a_pause_of_a_run_nobody_holds_is_refused_as_the_store_says(app: App, repo: Path) -> None:
    holder(app, repo, "dead").communicate(timeout=HANG_GUARD)
    code, envelope = invoke(app, "pause", UNKNOWN, "--repo-dir", str(repo))
    assert (code, envelope["ok"], envelope["error"]["type"]) == (3, False, "DeadRunError")
```

If `unlit runs` names its list key otherwise than `runs` (`RunsShown`'s docstring says `runs`), or the board command
that registers a project is not `init` (`unlit/cli/commands/projects.py`), use the name the code gives. If the last test
answers another kind than `DeadRunError` (`ControlTarget.lease_for` in `unlit/modules/runstore/domain/control_request.py`
decides it: a run row `started` with no lease), assert the kind that function documents for "no lease", not a guess.

- [ ] **Step 2: Run them**

Run: `uv run pytest tests/acceptance/test_engine_commands.py -q`
Expected: PASS, 8 tests. A failure here is a wiring defect of Task 12: fix it there with this test as its proof, under
the standing rule (a deviation from `am` gets its section in `docs/project/engine-deviations.md`).

- [ ] **Step 3: Gates and commit**

Run: `uv run ruff check && uv run xarch check --strict && uv run pytest -q` — Expected: all green.

```bash
git add tests/acceptance/test_engine_commands.py
git commit -m "test(acceptance): run, resume, pause, cancel and reset answer their envelopes through the real wiring"
```

---

### Task 14: one card run end to end

Part F (D7). A new scenario-tier file. It builds its own sandbox from the public helpers of
`tests/scenario/sandbox.py` (`write_git_config`, `install_stand_in`, `git`) and drives the installed `unlit` script,
with the stand-in `claude` first on `PATH`. It edits nothing in `tests/scenario/`.

**Files:**
- Create: `tests/scenario/test_bootstrap_card_run.py`

- [ ] **Step 1: Write the scenario**

Create `tests/scenario/test_bootstrap_card_run.py`:

```python
"""One subtask card run end to end through the real composition: real git, the real board, the scripted stand-in for
the agent, and the `unlit` command line only."""

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from tests.scenario.sandbox import git, install_stand_in, write_git_config

UNLIT = str(Path(sys.executable).with_name("unlit"))
VERIFY = "git rev-parse --verify HEAD"
RUN_TIMEOUT = 600


class World:
    """A repository on `main` that is an `unlit` board holding one milestone, one story and one subtask, a data folder,
    and the environment every child runs with."""

    def __init__(self, base: Path) -> None:
        self.repo = base / "project"
        self.repo.mkdir(parents=True)
        gitconfig = write_git_config(base / "gitconfig")
        bin_dir = base / "bin"
        install_stand_in(bin_dir)
        self.env = {
            name: value for name, value in os.environ.items()
            if not name.startswith("FAKE_CLAUDE_") and not name.startswith("GIT_") and not name.startswith("UNLIT_")
        }
        self.env.update({
            "PATH": f"{bin_dir}{os.pathsep}{os.environ.get('PATH', '')}",
            "XDG_DATA_HOME": str(base / "data"),
            "XDG_CONFIG_HOME": str(base / "config"),
            "XDG_STATE_HOME": str(base / "state"),
            "GIT_CONFIG_GLOBAL": str(gitconfig),
            "GIT_CONFIG_NOSYSTEM": "1",
        })
        git(self.env, self.repo, "init", "-b", "main")
        (self.repo / "README.md").write_text("base\n", encoding="utf-8")
        git(self.env, self.repo, "add", "README.md")
        git(self.env, self.repo, "commit", "-m", "base")
        self.unlit("init")
        self.milestone = self.unlit("add", "--title", "Milestone 5")["data"]["id"]
        self.story = self.unlit("add", "--title", "Story 1", "--parent", self.milestone)["data"]["id"]
        self.subtask = self.unlit("add", "--title", "Subtask 1", "--parent", self.story)["data"]["id"]

    def run(self, *args: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [UNLIT, *args], cwd=self.repo, env=self.env, capture_output=True, text=True, stdin=subprocess.DEVNULL,
            timeout=RUN_TIMEOUT,
        )

    def unlit(self, *args: str) -> dict:
        completed = self.run(*args)
        assert completed.returncode == 0, completed.stdout + completed.stderr
        return json.loads(completed.stdout)


@pytest.fixture
def world(tmp_path: Path) -> World:
    return World(tmp_path)


def test_a_card_run_drives_the_subtask_to_done_through_the_real_wiring(world: World) -> None:
    completed = world.run("run", "--card", world.subtask, "--repo-dir", str(world.repo), "--verify", VERIFY)
    assert completed.returncode == 0, completed.stdout + completed.stderr
    report = json.loads(completed.stdout)
    assert (report["ok"], report["data"]["status"]) == (True, "done")
    run_id = report["data"]["run_id"]

    status = world.unlit("status", run_id, "--repo-dir", str(world.repo))["data"]
    subtasks = [subtask for story in status["stories"] for subtask in story["subtasks"]]
    assert [(subtask["card_id"], subtask["status"]) for subtask in subtasks] == [(world.subtask, "done")]

    events = world.unlit("events", run_id)["data"]["events"]
    phases = list(dict.fromkeys(event["phase"] for event in events if event.get("phase")))
    assert phases[0] == "worktree" and phases[-1] == "mark_done" and "explore" in phases and "verify" in phases

    shown = world.unlit("show", world.subtask)["data"]
    assert shown["status"] == "done"

    branch = subtasks[0]["branch"]
    log = git(world.env, world.repo, "log", "--format=%s", f"main..{branch}")
    assert log.strip() != ""
```

The keys read from the payloads (`data.status`, `data.run_id`, `stories[].subtasks[]`, `events[].phase`, `show`'s
`status`) are those of the frozen envelopes; check each against `tests/cli/` (the rendering tests of `run`, `status`,
`events`, `show`) and use what they pin when a name differs. The stand-in's switches are left unset, so every phase
passes.

Debt 1 (`cancelled=ThreadBridge.cancelled` on both runners) is proved here, by a second scenario in the same file,
because only a real `unlit cancel` of a run with a launch in flight reaches the thread bridge (an acceptance test cannot
send it a command: the tier may not import a `contract/`). Add `test_a_cancelled_run_launches_nothing_after_the_cancel`:
start `unlit run --card <subtask> --repo-dir <repo> --verify <VERIFY>` with `Popen` (the `World` env plus
`FAKE_CLAUDE_HOLD_DIR=<a folder in tmp_path>` and `FAKE_CLAUDE_HOLD_AT=<first 8 hex of the subtask id, lower case>:explore`,
the names `tests/scenario/fake_claude.py` documents as `HOLD_DIR_ENV` and `HOLD_AT_ENV`, imported from it); wait, with a
deadline (the scenario tier may use the wall clock), for `<hold dir>/<short id>.held`; read the run id from
`unlit runs --repo-dir <repo>`; run `unlit cancel <run id> --repo-dir <repo>`; write `<short id>.release`; wait for the
child to exit. Then assert, from the run's records and the stand-in's `fake-claude.log` (one line per launch, beside the
run directory): the log holds exactly one launch (`explore`), `unlit status <run id>` shows the subtask not `done`, and
no attempt folder under the run's folder for a phase after `explore` exists. Read `tests/scenario/contract_control.py`
and `test_detached_pause_resume.py` for how a held phase and a control command are driven; use their shapes, and what
the frozen `cancel` envelope pins for the exit code. This test fails against an `app.py` that omits
`cancelled=ThreadBridge.cancelled` only if the launch after the cancel would otherwise start; if it passes against that
omission (the cancel reaches the walk another way), say so in the Task 15 closing of debt 1 and keep the test as the
end-to-end proof, naming the unit tests that pin the runners' own check.

- [ ] **Step 2: Run the scenario**

Run: `timeout 900 uv run pytest tests/scenario/test_bootstrap_card_run.py -q`
Expected: PASS, 2 tests. When it fails, the run's own records say where: `unlit status <run>` and `unlit logs <run>
<card>` with the sandbox's `XDG_DATA_HOME`, and the stand-in's log beside the run folder. A failure is a wiring defect
of tasks 1-12; fix it in its task's file with a failing unit or acceptance test first. Never edit the stand-in or any
other file of `tests/scenario/`.

- [ ] **Step 3: Gates and commit**

Run: `uv run ruff check && uv run xarch check --strict && uv run pytest -q` — Expected: all green (the scenario folder is
not collected by `pytest -q`).

```bash
git add tests/scenario/test_bootstrap_card_run.py
git commit -m "test(scenario): one card run end to end through the real composition"
```

---

### Task 15: docs — the map, the debts, the findings

**Files:**
- Modify: `docs/project/engine-test-map/README.md`, `test_cli.md`, `test_orchestrate.md`, `test_runs.md`, `test_detach.md`;
  the `runstore` and `workflow` maps under `docs/project/engine-test-map/` that list each module's use cases.

- [ ] **Step 1: List what this card owes**

Run: `grep -rn 67fd98f3 docs/project/engine-test-map/`
Expected (on this branch): `test_detach.md` Finding 3 (l. 19) and its README entry (l. 866); `test_runs.md` l. 44;
`test_cli.md` Findings at l. 100, 106, 113, 133, 137, 152, 156, 160, 172, 174, 207, 211, 230, 238 and the `left` rows at
l. 832, 833, 1018, 1066; `test_orchestrate.md` Findings at l. 95, 100, 124, 133, 135, 192, 212, 215, 234, 242, 256, 271
and the `left` rows at l. 397, 399, 506.

- [ ] **Step 2: Settle every entry**

For each Finding: replace `Closed by card \`67fd98f3\`.` with `Closed by card 03.5.8.6:` followed by the test that now
proves it, named as the map names tests (`<ALIAS>::<test name>` with the file's alias, or the path). The tests, by what
the entries say:

| Entry says | Proved by |
|---|---|
| liveness, own-run exclusion over real rows, "no project row created" (`test_cli.md` 32 and rows 832-833) | `tests/modules/runstore/adapters/test_db_run_reads.py::test_a_live_claim_is_the_first_held_key_of_another_run`, `::test_reads_of_a_missing_database_create_nothing` |
| `locate`, the repository the records belong to (`test_cli.md` l. 152) | `tests/modules/runs/adapters/test_runstore_run_records.py::test_locate_result`, `::test_a_hold_before_any_locate_is_refused_with_nothing_sent` |
| `ControlRefusedError(kind, message)`, the pause/cancel refusals (`test_cli.md` l. 133, 137) | `test_runstore_run_records.py::test_request_control_result`, `tests/acceptance/test_engine_commands.py::test_an_unknown_run_is_refused_with_its_envelope`, `::test_a_pause_of_a_run_nobody_holds_is_refused_as_the_store_says` |
| `latest_open_checkpoint` over real rows (`test_cli.md` l. 160) | `test_db_run_reads.py::test_checkpoint_reads_answer_the_saved_rows` |
| commands registered only in the rendering tests' `client` (`test_cli.md` Finding 51, l. 172-174) | `tests/acceptance/test_composition.py::test_the_app_holds_the_workflow_and_runs_controllers_and_registers_the_engine_commands` |
| isolation over harness's `ResolveIsolation` (`test_cli.md` l. 207) | `tests/modules/runs/adapters/test_harness_isolation_probe.py` |
| the `task` and `integrate` digests (`test_cli.md` l. 211) | `tests/modules/workflow/application/test_describe_workflows.py` |
| `unlit run` through the real wiring (`test_cli.md` l. 230, 238) | `test_engine_commands.py` and `tests/scenario/test_bootstrap_card_run.py::test_a_card_run_drives_the_subtask_to_done_through_the_real_wiring` |
| the recorded launcher, the default timeout (rows 1018, 1066) | `tests/modules/runs/adapters/test_workflow_subtask_walker.py::test_a_task_walk_sends_the_runs_place_agents_and_cards`, `::test_a_run_with_no_timeout_walks_with_the_default` |
| the walker's saved time and floor (`test_orchestrate.md` Finding 12, l. 124) | `test_workflow_subtask_walker.py::test_a_checkpoint_is_continued_with_its_saved_time_and_floor`, `test_runstore_run_records.py::test_checkpoint_reads_carry_the_saved_time_and_floor` |
| `controlled`/`controlled_async`'s token filter (`test_orchestrate.md` l. 234, row 506) | `tests/modules/runstore/adapters/test_db_run_holds.py::test_controlled_applies_a_pending_request_and_answers_the_work`, `::test_controlled_async_applies_a_pending_request_and_answers_the_work` (the token filter itself is `LiveControl`'s, `tests/modules/runstore/adapters/test_live_control.py`) |
| adopt and set a holder, the hand-off (`test_orchestrate.md` l. 256) | `test_db_run_holds.py::test_an_adopted_lease_writes_under_its_token`, `::test_set_holder_records_the_pid_on_the_handed_off_lease`, `::test_a_handed_off_hold_releases_nothing_until_release_handed_off` |
| the composition root's `SuperviseFactory` / `IntegrationFactory` (rows 397, 399; `test_orchestrate.md` l. 242) | `unlit/bootstrap/app.py` `_runs` and the scenario test; the factories' own behaviour stays proved by `ME::` rows |
| the walker adapter's part (`test_runs.md` l. 44) | `test_workflow_subtask_walker.py` |
| `test_detach.md` Finding 3 and README l. 866 | `test_composition.py::test_a_detached_runs_log_lands_in_runstores_run_folder` |

Read each entry before closing it: where its own text names what proves it and that differs from the table, the entry's
text wins and the test named must exist. A `left` row becomes `reshaped` with the test in its third column. An entry no
test of this card proves (for example one about a recording's replay) is re-pointed, its text saying why, to "the S9
replay card", never left naming `67fd98f3`.

- [ ] **Step 3: The four debts of milestone 4**

In `docs/project/engine-test-map/README.md`, section "Milestone 4: left for the composition root, milestone 5", end
each bullet with `Closed by card 03.5.8.6:` in place of `Milestone 5.`, naming:

1. `cancelled=ThreadBridge.cancelled`: the wiring in `unlit/bootstrap/app.py` `_workflow` (both runners), the behaviour
   by the deviation's existing runner tests (the section the bullet links names them), and end to end by
   `tests/scenario/test_bootstrap_card_run.py::test_a_cancelled_run_launches_nothing_after_the_cancel` (Task 14).
2. one `RecordedRuns` for `CheckpointService` and the agent runner: `_workflow`'s single `recorded`; the floor behaviour
   by the deviation's existing tests; the relaunch case is the S9 replay's.
3. `LocalRepoDocReader`: `test_composition.py::test_a_walk_reads_the_repositorys_documents_through_the_reader`.
4. `HarnessRepositoryLock`, `RunstoreRecordedRuns`, the `PhaseJournal` adapter: `test_harness_repository_lock.py`,
   `test_runstore_recorded_runs.py`, `test_runstore_journal.py::test_record_attempt_sends_the_attempt_as_json`, and
   `test_composition.py::test_a_worktree_step_holds_the_repositorys_git_lock_across_processes`.

- [ ] **Step 4: The new use cases in their modules' maps**

In the map that lists `runstore`'s use cases, add one line per command of tasks 2-4 (`HoldRun`, `AdoptRun`,
`ReleaseRun`, `HandOffRun`, `ShowTakeover`, `SetLeaseHolder`, `ReleaseHandedOff`, `ApplyControls`,
`ApplyControlsAsync`, `RecordRun`, `RecordStory`, `RecordSubtaskRow`, `RecordAttempt`, `ShowCheckpoint`, `LocateRepo`,
`LoadRun`, `ReadRecordedRun`, `ShowOpenCheckpoint`, `ListCheckpointCards`, `FindLiveClaim`, `ShowLiveLease`,
`EnqueueComment`, `MarkCommentPosted`, `RecordCommentFailure`, `PendingComments`): "added for card 03.5.8.6, its caller
`RunstoreRunRecords`" (`RunstoreOutboxRecords` for the four outbox ones, `RunstoreRecordedRuns` for `ReadRecordedRun`,
`RunstoreJournal` for `RecordAttempt` too). In `workflow`'s: `DescribeWorkflows`, "added for card 03.5.8.6, its caller
the composition root's `_runs`". Find the two maps with `grep -rln "RequestControl\|RecordPhase" docs/project/engine-test-map/`
and `grep -rln "WalkSubtask" docs/project/engine-test-map/`.

- [ ] **Step 5: Run the meta-tests and the gates**

Run: `uv run pytest tests/architecture -q`
Expected: PASS (`test_map_rows_name_real_tests.py`, `test_findings_name_their_closing.py`, `test_no_wall_clock.py`).
Run: `grep -rn 67fd98f3 docs/project/engine-test-map/` — Expected: no output.
Run: `uv run ruff check && uv run xarch check --strict && uv run pytest -q` — Expected: all green.

- [ ] **Step 6: Commit**

```bash
git add docs/project/engine-test-map
git commit -m "docs(test-map): close the composition root's debts and every entry left to card 03.5.8.6"
```

---

## Self-review against the spec

- §1.1 commands through the real program: Task 12 (registration, `App.workflow`, `App.runs`), Task 13, Task 14.
- §1.2 the four debts: Task 12 (`_workflow`: `cancelled=ThreadBridge.cancelled` on both runners; one `recorded` for both;
  `LocalRepoDocReader`; `HarnessRepositoryLock`, `RunstoreRecordedRuns`, `RunstoreJournal` as `PhaseJournal`), Task 10.
- §1.3 / §4 A: tasks 1-4 (hold with the journal switch first, then rows, reads, outbox). §4 B: tasks 5-9. §4 C: tasks
  10-11. §4 D: Task 12. §4 E: Task 13. §4 F: Task 14. §7: Task 15.
- §1.2 debt 2 (one `RecordedRuns`) has no command-line cause either; its relaunch case is proved by the S9 replay and
  stays re-pointed there (Task 15, step 3), the wiring itself fixed in Task 12's `_workflow` (`recorded`).
- §5 error paths: lost lease (Task 5 `test_a_lost_lease_crosses_the_records_adapter_untouched`, rendered by the existing
  `run`/`resume` command code); git lock held by another process (Task 12); write outside a hold (tasks 1, 2, 4);
  `--repo-dir` naming no folder (tasks 3, 5, 13). The cancelled walk and the relaunch dying twice are wired in Task 12
  and, having no command-line cause, are closed by their existing tests and re-pointed to the replay where the spec's
  acceptance test cannot be written (Task 15, step 3).
- Spec deviations made deliberately: `ReadRecordedRun` names no repository (Task 3, said there); the workflow digests are
  described at build (Task 11/12) because `MilestoneEngineService` and `TaskResumeService` take them at construction and
  the services are used as built, and describing builds Python objects only, so building the app still cannot fail on
  a workflow; `RunCheckpoint` gains `saved_at` and `floor` (Task 5), as `test_orchestrate.md` Finding 12 asks.

---

<!-- task-pipeline: validated -->
