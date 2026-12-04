# 03.5.8.6 bootstrap: the composition root and the debts of milestone 4 — design spec

Card `67fd98f3`, the sixth and last card of story S8 of milestone 5. Parent designs: the milestone spec
`docs/superpowers/specs/2026-12-03-phase-03-milestone-5-runs-design.md` (cited **M** with its line numbers) and the phase
design `docs/superpowers/specs/2026-11-30-phase-03-engine-design.md` (cited **P** with its section). Sibling precedent:
card `76c49443` (03.5.8.5, the run command), spec `docs/superpowers/specs/03-5-8-5-runs-the-run-76c49443.md` (cited
**S5**). Repository rules: `CLAUDE.md`, `AGENTS.md`, `docs/project/testing.md`.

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
