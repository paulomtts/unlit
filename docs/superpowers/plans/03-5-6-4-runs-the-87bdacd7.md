# 03.5.6.4 runs: the milestone run and the board run — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Compose the existing preflights and engine into whole runs: `MilestoneRunService` (a fresh or resumed milestone run with one event loop of its own, or awaited in the caller's), `BoardRunService` (every open milestone as one graph node over `GraphRunner`, one shared slot budget), the `runs` contract for the `Run` use case (`StartRun`, `RunResult`) and `RunsController.run`, and the test-map rows that this moves.

**Architecture:** Everything lives in the `runs` module. The two new sequences are services in `application/services/`; the board reaches each milestone through a `MilestoneRun` callable (production passes `MilestoneRunService.run_async`) and runs its graph over the existing `GraphRunner` port. The command and its result union live in `contract/`; the controller (`application/controller.py`, today empty) dispatches on the target and turns each `runs` error into its variant. No port, no adapter and no composition-root change.

**Tech Stack:** Python 3.12+, asyncio, pytest, ruff, `xarch` (the architecture checker), `uv`.

**Spec:** `docs/superpowers/specs/03-5-6-4-runs-the-87bdacd7.md` (reproduced verbatim below the `---`).

## Global Constraints

- No `#` comments in `unlit/` or `tests/`; tool directives (`# noqa`, `# type: ignore`, `# pragma:`) stay. The `xarch` guard `no-comments` enforces it.
- Docstrings state the contract only (what a caller can rely on), not history, implementation or a comparison with `am`.
- Run `uv run xarch where <path>` before creating any file.
- Never edit `tests/scenario/` or the `am` pin (`/home/mtts/Code/agent-manager-pin`).
- Never loosen the profile, a guard, a gate or an existing test.
- No test asserts on the wall clock: wait on an event, a pipe or a file, or count scheduler turns; never a time budget.
- Gates, all green at the end of every task: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`.
- Run long tests under `timeout` (for example `timeout 900 uv run pytest -q`).
- The engine speaks as `unlit` (`unlit run`, `unlit resume`, `unlit-key:`); the event line and the envelope are not touched.
- No change to `MilestoneEngineService`'s behaviour, `runstore`, `workflow`, `harness`, `board`, `kernel`, `unlit/bootstrap/` or `tests/scenario/`.
- Process safety: never `pkill`/`killall`/`kill` by pattern; stop a stuck test with `timeout` or the PID you recorded.

## Review Focus

1. A board milestone that raises an `Exception` must never stop the graph: the node catches it and answers its id, so its siblings run and its dependents are recorded `blocked`, not left out of `milestones`. Pinned by Task 3's `test_a_milestone_that_raises_is_escalated_and_blocks_only_its_dependents`.
2. A non-`Exception` `BaseException` from one milestone ends the board run promptly and propagates; nothing waits on a milestone that will never finish. Pinned by Task 3's `test_a_base_exception_from_one_milestone_ends_the_board_and_propagates` (the other milestone waits on an `asyncio.Event` that is never set) and, through the controller, Task 4's `test_a_base_exception_propagates_from_run`.
3. Fresh-run argument refusals come before any loop, read or write, even called inside a running loop; a resume skips them and uses the recorded values. Pinned by Task 1's `test_a_fresh_run_with_bad_arguments_is_refused_before_anything` and `test_bad_arguments_are_refused_inside_a_running_loop_without_starting_one`, and Task 2's `test_a_resume_reuses_the_recorded_settings_and_hands_each_open_checkpoint_on`.
4. Every `runs` error class of spec §4.3 becomes its variant in the controller, subclasses before their bases (`StoryNotFoundError` before `ValueError`, `RepositoryBusyError` before `WorkflowStepError`); nothing else is swallowed. Pinned by Task 4's `test_run` (one row per variant; rows `a busy repository` and `a failed fetch` tell the subclass from its base, rows `an unknown story` and `relative-root` tell `StoryNotFoundError` from a plain `ValueError`).
5. `slots` handed to `run_async` bounds the lanes while the run row still records `max_concurrent`; the board shares one semaphore across every milestone. Pinned by Task 1's `test_the_lanes_share_the_callers_slots` and Task 3's `test_every_milestone_runs_on_one_shared_semaphore`.

## Notes for the executor (read once)

- This plan was dry-run before it was written: every file below was created in this worktree, each task's end state was
  checked with all three gates (11632 tests passed at the end of Task 5), then everything was reverted. The code and
  the expected values are the ones that ran.
- Placement (from `uv run xarch where`): `application/services/*.py` may import only `runs`' own services, logic,
  domain, ports and contract and `kernel/`, and no library; their tests are the integration tier in
  `tests/modules/runs/application/services/`. `contract/` may import only its own `contract/`, `domain/published` and
  `kernel/`, and never `typing.Any`. The controller's test is `tests/modules/runs/application/test_run.py` (integration
  tier, test code from `tests/modules/runs/` only).
- The shared rig is `tests/modules/runs/application/services/story_rig.py`. Extend it; do not copy it.
  `FakeRunRecords`, `FakeWorkflowSteps`, `FakeSubtaskDriver` and `FakeSubtaskWalker` share one `journal` in the rig;
  `rig.names(kept)` filters it by entry name, `rig.runs()` lists the recorded run rows, `rig.posts()` the board comments.
- Deviations from the spec's letter, each found while dry-running:
  1. `controller()` is not a rig method. `xarch` refuses `story_rig.py` (a services-tier file) importing
     `application/controller.py`, so `test_run.py` builds the controller with a local `controller(rig)` helper.
  2. `BR::test_a_milestone_that_raises_is_escalated_and_blocks_only_its_dependents` fails the milestone through
     `FakeRunsBoard.failing` (a knob that already fails one card's own `tree` read), not a recording `MilestoneRun`: the
     milestone's real preflight raises the `BoardError`. The recording `MilestoneRun` is still used where the spec needs
     it (slots, arguments, the `BaseException`, the two-blocker rows, the no-reread row).
  3. `BR::test_a_two_blocker_milestone` hands `engine` a hand-built `BoardPreflight`: the board preflight refuses a
     milestone with two open blockers (`MilestoneBlockersError`), so this shape only reaches the engine directly, as
     `am`'s test called `_run_board_async`.
  4. The `t:3123` note names the tests that prove Integrate never runs after a lane's `BaseException`
     (`ME::test_the_lanes_raising_leaves_no_final_row_and_no_comment`,
     `MN::test_a_lane_crash_after_a_pause_propagates_releases_and_records_neither`), not the nothing-left test the spec
     names: that test does not prove it, and a row is never mapped to a test that does not prove it. `t:3301` names the
     nothing-left test, as the spec says.
  5. `t:6831` (a cancel while a base builds) is mapped to `LS::test_a_base_whose_resolver_a_stop_parked_posts_no_comment`,
     `BO::test_a_stopped_resolver_posts_no_comment` and the `parked` row of `MN`: the rig's walker is fixed per run, so
     a cancel cannot be scripted mid-resolver through `run`.
  6. Card 03.5.8.5 is `76c49443`; the closing meta-test needs the hash, so Findings 44 and 45 end
     ``Closed by card `76c49443`.``
  7. No fake gains a knob: every `RN` error row is reached through an existing one (`board.down`, `records.claims`,
     `records.refusal`, `outbox.errors`, `steps.refreshed`, `steps.merges` with `integrate_ends`).
- Task 2's tests pass the moment `resume_milestone` exists: they prove the existing services through `run`. A failure
  there is a finding about the existing services: fix it with a failing test first and give it a section in
  `docs/project/engine-deviations.md`.
- Task 4 must be committed whole: between `contract/results.py` and `test_run.py` `xarch` reports
  `scenario-coverage` (`RunResult has no test file test_run.py`) and a weak `controller.py`; both clear once
  `test_run.py` exists.
- The two scripts of Task 5 are run from the repository root and not committed.

---

# 03.5.6.4 runs: the milestone run and the board run — design spec

Card `87bdacd7`, the last card of story S6 of milestone 5. Parent designs: the milestone spec
`docs/superpowers/specs/2026-12-03-phase-03-milestone-5-runs-design.md` (cited **M** with its line numbers) and the phase
design `docs/superpowers/specs/2026-11-30-phase-03-engine-design.md` (cited **P** with its section). Source: `am` at
`74cc2a0`, `src/agent_manager/orchestrate.py` l. 2243-2470 (`run_milestone`, `_in_thread_to_completion`,
`_run_milestone_async`), l. 2984-3120 (`run_board_engine`, `run_board`) and l. 3217-3334 (`_run_board_async`). Tests:
the 81 rows of `docs/project/engine-test-map/test_orchestrate.md` tagged `card 03.5.6.4`.

## 1. What this card delivers

Card 03.5.6.3 (`75120e02`) finished `MilestoneEngineService` (stages 2 and 3 of a milestone run, with Integrate, the
resume half and the private thread wait that is `am`'s `_in_thread_to_completion`, Finding 42). The preflights of all
four run kinds exist, as do `CardRunService` (sync) and `StoryRunService` (async). What is missing is the layer that
composes them into whole runs, and the module's controller.

1. **`MilestoneRunService`**: `am`'s `run_milestone` (argument checks, then one `asyncio.run`) and
   `_run_milestone_async` (preflight, recorded stage, engine; `slots` forwarded), fresh or resumed.
2. **`BoardRunService`**: `am`'s `run_board` (preflight, then the engine), `run_board_engine` (the run of an approved
   `BoardPreflight`; no event loop when nothing is open) and `_run_board_async` (every open milestone as one node of a
   graph over the `GraphRunner` port, one shared slot budget).
3. **The module's contract and controller, use case `run`**: a command `StartRun` with one target per run kind (card,
   story, milestone, board), a result union `RunResult` with one success variant and one variant per failure, and
   `RunsController.run`.
4. The test-map rows, findings, "Where each name went" rows and `README.md` counts this work moves.

`_in_thread_to_completion` is not brought over again: it is `MilestoneEngineService`'s private wait (Finding 42); only
its map entry is already right.

## 2. Inherited constraints

| Constraint | Source |
|---|---|
| Module `runs`; placement by `uv run xarch where <path>`, not by `am`'s folders | M §3 l. 56-57; `AGENTS.md` |
| Sequences in `application/services/`, one service per run kind; a split may move code, never change what it does | M §3 l. 81-84; P §6 |
| `grafo` only in `runs/adapters/`; what lives below the graph (deciding what a node does, folding its outcome) is `application/` | M §3 l. 76-78 |
| A port lands in the card whose own code first uses it; the dead-code guard refuses an unused Protocol; a card that cannot place a port stops and says so | M §3 l. 79-80 |
| The controller gains one use case per command, each a command and a result variant per failure in the module's `contract/`; the `cli/` layer maps results to the envelope and exit codes | M §3 l. 85-88 |
| The controller's use cases land with the last card of the story that makes each one possible; earlier cards and this one test through the controller built in the test, never through the composition root; S8 is the first to touch `unlit/bootstrap/` | M §8 l. 195-197 |
| `run` reads the profile once and records the settings it resolved; a flag beats the profile: that resolution is S8's, so `Run` here takes resolved values | M §4 l. 99-104 |
| The run kinds and what each locks, the claim keys, the lease, the cancel and pause semantics are carried, not redesigned | M §4 l. 106-108 |
| The engine speaks as `unlit` (`unlit run`, `unlit resume`, `unlit-key:`); the event line and the envelope with exit codes 0, 1, 3 are frozen (this card touches neither) | M §4 l. 95-97; P §5 |
| `orchestrate.py` is cut at its function groups; the engines are one group | M §10 Call 8 l. 218-219 |
| Tests reshaped to the repository's rules, each in its folder's tier, no private names, nothing skipped; every Findings entry ends with what closes it; later cards replace the `left` rows that name them | M §6 l. 126-132 |
| What `am`'s `brd` tier tested runs against the board module or the fakes | M §6 l. 134-135 |
| What only real git, real processes and a real store show (a real lease taken over, a control request under another token, the board families end to end) is the replay's | M §7 l. 139-167 |
| No `#` comments; contract-only docstrings; `tests/scenario/` untouched; `am` pin read-only; an obvious defect is fixed and recorded in `docs/project/engine-deviations.md` | `CLAUDE.md`, "Rules for every card" |
| No test asserts on the wall clock: wait on an event, a pipe or a file, or count scheduler turns; never a time budget | `CLAUDE.md`, "The audit" 1; `tests/architecture/test_no_wall_clock.py` |
| Gates: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`, all green on this card alone | `CLAUDE.md`, "Gates" |

`xarch where` was run for every new path (§6). It says: services are `application/services/`, tested in the
integration tier at `tests/modules/runs/application/services/test_<name>.py`; the controller may import only its own
module's services, logic, domain, ports and contract and `kernel/`, with no third-party library; `contract/` may import
only its own `contract/`, `domain/published` and `kernel/`, and never uses `typing.Any`; the use case's test is
`tests/modules/runs/application/test_run.py` (integration tier, a Given/When/Then table through the real controller,
one row per `Result` variant at least, test code imported from `tests/modules/runs/` only); the contract's tests are
`tests/modules/runs/contract/test_commands.py` and `test_results.py`.

## 3. Decisions that shape the card

**D1. The sync boundary sits where `am` put it, plus the story's in the controller.** `MilestoneRunService.run` and
`BoardRunService.run`/`.engine` are synchronous and own their one `asyncio.run`, as `am`'s `run_milestone` and
`run_board_engine` do, because two `am` behaviours hang on it: bad arguments are refused before an event loop starts
(`t:2675`), and an empty board starts no loop (`t:8437`). `StoryRunService.run` stays `async` (card 03.5.6.2); the map
already says its synchronous form is the `Run` use case's, so the controller awaits it with `asyncio.run` (stdlib;
the controller's "no library" rule is about third-party packages). `CardRunService.run` is already synchronous.

**D2. The board's milestones run over the `GraphRunner` port, not `grafo`.** `am` builds the tree with
`build_dag_tree` and waits with `run_until_killed`; here each open milestone is one `GraphNode` (blockers: its
`blocked_by` restricted to the open milestones, de-duplicated, in order; `forward_as=None`), and the adapter
(`GrafoGraphRunner`) already does the logger silencing and the `BaseException` kill. The port's contract fits `am`'s
board exactly as long as a node never raises an `Exception` and always answers its id: so a node catches every
`Exception` of its milestone run and records it as an `escalated` entry, and answers `card.id` even when it recorded
`blocked`. A non-`Exception` `BaseException` (not a cancellation) ends the whole graph through the port's kill and
propagates (`t:7970`). No new port.

**D3. The board reaches each milestone through a callable, as the engine reaches its per-run parts.**
`BoardRunService` takes `milestones: MilestoneRun`, an alias in `board_run_service.py`:

```
MilestoneRun = Callable[..., Awaitable[dict[str, Any]]]
"""Runs one fresh milestone in the caller's event loop and answers its report, awaited with the keyword arguments of
`MilestoneRunService.run_async` (`slots` included); production passes that very method."""
```

This is the shape of `SuperviseFactory`, `PosterFactory`, `IntegrationFactory` and `DriverFactory`. It lets a test
observe the slots each milestone was handed and make one milestone raise an `Exception` or a `BaseException`, without a private name and
without a stub of a service. Every other board test passes the real `MilestoneRunService.run_async` over the rig.

**D4. The command is `StartRun`, not `Run`.** `contract/__init__.py` already re-exports the published run record as
`Run`, so the command is named `StartRun`; the use case (controller method and test file) is `run`, as M §3 l. 85
names it. One command carries one of four targets, each holding only what its kind reads:

| Target | Fields | Service |
|---|---|---|
| `RunCard` | `card_id: str`, `branch_prefix: str` | `CardRunService.run` |
| `RunStory` | `story: str`, `branch_prefix: str` | `StoryRunService.run` under `asyncio.run` |
| `RunMilestone` | `milestone: str`, `branch_prefix: str`, `max_concurrent: int = 1` | `MilestoneRunService.run` |
| `RunBoard` | `branch_prefix_of: Callable[[CardNode], str]`, `max_concurrent: int = 1` | `BoardRunService.run` |

`branch_prefix_of` stays a callable: deriving a milestone's prefix from `--branch-prefix` is the command's (Finding 25,
card `76c49443`).

**D5. `Run` is fresh only.** Resuming is the `Resume` use case (S8). `MilestoneRunService` still takes
`resume_run_id` and `harness_override`, because `am`'s `run_milestone` does and this card's resume rows are proved
there; the controller never passes them. No dry run, no detach (S7), no profile or flag resolution (S8): every value
of `StartRun` is already resolved.

**D6. One failure variant per error class a fresh run can raise; nothing else.** The `run` command (card 03.5.8.5)
renders the envelope's `type` from the variant, so each variant stands for exactly one `runs` error class (plain
`ValueError` included). Errors only a resume, the profile or the base-branch derivation raise (`UnknownRunError`,
`NotResumableError`, `BaseBranchError`, `InvalidProfileError`, `UnreadableProfileError`) are not variants of `run`;
their use cases are S8's. Errors the run catches inside itself (`BoardLockError`, `CardStatusError`,
`UnfinishedMergeError`, all turned into warnings or escalations) are not variants either. `LeaseHeldError`,
`ClaimHeldError` and `BaseFailed` are internal and never leave a service.

## 4. Observable behaviour

### 4.1 `MilestoneRunService`

`unlit/modules/runs/application/services/milestone_run_service.py`:

```
MilestoneRunService(preflight: MilestonePreflightService, engine: MilestoneEngineService)

run(milestone: str | None, *, root: Path, base_branch: str | None = None, branch_prefix: str | None = None,
    commands: Sequence[str] = (), allow_no_verification: bool = False, launcher: Launcher | None = None,
    isolation_warning: str | None = None, max_concurrent: int = 1, resume_run_id: str | None = None,
    harness_timeout: float | None = None, harness_timeouts: Mapping[str, float] | None = None,
    harness_override: HarnessOverride | None = None) -> dict[str, Any]

async run_async(<the same parameters>, slots: asyncio.Semaphore | None = None) -> dict[str, Any]
```

Construction does nothing.

`run`, on a fresh run (`resume_run_id is None`), refuses before anything else, before an event loop starts, the board
read, git run or the clock read:

- `max_concurrent < 1`: `ValueError("max_concurrent must be at least 1, got <n>")`;
- `milestone`, `base_branch` or `branch_prefix` is `None`: `ValueError("a fresh milestone run needs a milestone, a
  base branch and a branch prefix")`.

A resume skips both checks (the bound, base and prefix are the recorded run's). Then `run` answers
`asyncio.run(self.run_async(...same arguments..., slots=None))`. Called inside a running event loop, a refused `run`
raises its `ValueError` (not `RuntimeError`), because no loop is started.

`run_async` does not validate (a caller that skips `run` checks its own arguments, as `am` says). In order:

1. `pre = preflight.preflight(milestone, root=..., base_branch=..., branch_prefix=..., max_concurrent=..., commands=...,
   allow_no_verification=..., launcher=..., isolation_warning=..., resume_run_id=..., harness_timeout=...,
   harness_timeouts=..., harness_override=...)`. Every preflight refusal propagates unchanged, nothing held, recorded
   or driven.
2. `with engine.recorded(pre) as recorded: return await engine.run(pre, recorded, commands=commands,
   allow_no_verification=allow_no_verification, slots=slots)`.

So: every preflight input reaches the preflight unchanged (the suite, the opt-out, the launcher and its warning, the
bound, the harness timeouts; `t:8771`, `t:8895`, `t:8941`); the run is recorded with `max_concurrent` as its bound even
when `slots` is given (`t:2374`); the lanes are bounded by `slots` when given, else by a semaphore of `pre.max_concurrent`
(`t:2701`); the engine runs under the recorded stage's token (`t:9784`); and the report is the engine's, unchanged.
Every refusal and exception of the engine propagates unchanged; the recorded stage releases the hold on every exit.

### 4.2 `BoardRunService`

`unlit/modules/runs/application/services/board_run_service.py`:

```
MilestoneRun = Callable[..., Awaitable[dict[str, Any]]]   (D3)

BoardRunService(preflight: BoardPreflightService, milestones: MilestoneRun, graph: GraphRunner)

run(*, root: Path, base_branch: str | None, branch_prefix_of: Callable[[CardNode], str], max_concurrent: int = 1,
    commands: Sequence[str] = (), allow_no_verification: bool = False, launcher: Launcher | None = None,
    isolation_warning: str | None = None, harness_timeout: float | None = None,
    harness_timeouts: Mapping[str, float] | None = None) -> dict[str, Any]

engine(pre: BoardPreflight, *, commands=(), allow_no_verification=False, launcher=None, isolation_warning=None,
       harness_timeout=None, harness_timeouts=None) -> dict[str, Any]
```

Construction does nothing.

`run` is `engine(preflight.preflight(root=root, base_branch=base_branch, branch_prefix_of=branch_prefix_of,
max_concurrent=max_concurrent), ...the run arguments...)`. Every preflight refusal propagates unchanged and no
milestone starts (the preflight's order: `ValueError` for the bound, the base and a relative root, `BoardError`,
`DependencyCycleError`, the prefixes, `WorkflowStepError` of a lookup, `MilestoneBlockersError`, `ClaimedError`).

`engine(pre)` reads nothing from the board, derives no prefix or base and checks no claim (that is the preflight's);
it does not change `pre`.

- **Nothing open** (`pre.milestones` empty): answers `{"ok": True, "board": True, "levels": pre.levels_payload,
  "milestones": []}` and starts no event loop (so it answers normally when called inside a running loop).
- **Otherwise** one `asyncio.run` over the board's graph, then `{"ok": <every entry's status is "done">, "board":
  True, "levels": pre.levels_payload, "milestones": [<one entry per open milestone, in pre.milestones order>]}`.
  There is no board-level run row: each milestone keeps its own.

Inside the loop:

- one `asyncio.Semaphore(pre.max_concurrent)` is made and handed, as `slots`, to every milestone run, so all their
  lanes share one budget;
- one `GraphNode` per open milestone, in `pre.milestones` order: id the milestone's id, blockers its `blocked_by`
  restricted to the open milestones' ids, duplicates dropped, order kept; `forward_as=None`. A blocker that is done
  (not open) is not a blocker, so it is satisfied (`t:7918`);
- a node, once every blocker's node returned, looks at its blockers' entries: each blocker whose entry is not `done` is
  *unclean*. With any unclean blocker, its entry is `{"milestone_id": id, "status": "blocked", "blocked_by":
  [unclean ids, in blocker order]}` and nothing is run for it. Otherwise it awaits
  `milestones(id, root=pre.root, base_branch=pre.bases[id], branch_prefix=pre.prefixes[id], commands=commands,
  allow_no_verification=..., launcher=..., isolation_warning=..., max_concurrent=pre.max_concurrent,
  harness_timeout=..., harness_timeouts=..., slots=<the shared semaphore>)`:
  - answered: entry `{"milestone_id": id, "status": milestone_status(payload), **payload}`;
  - raised an `Exception` (a missing `bases` or `prefixes` key included): entry `{"milestone_id": id, "status":
    "escalated", "error": "<Type name>: <str(error)>"}`; its siblings are not disturbed, and its dependents are
    `blocked` on it (`t:7817`);
  - in every case the node answers the milestone's id, so the port starts its dependents.
- A non-`Exception` `BaseException` from a milestone run (a cancellation excepted) ends the graph through the port:
  the other running milestones are cancelled and that very exception propagates from `engine`, with no answer
  (`t:7970`). A cancellation propagates.

### 4.3 The contract

`unlit/modules/runs/contract/commands.py` (frozen dataclasses; may import `domain/published` and `kernel/` only):

```
RunCard(card_id: str, branch_prefix: str)
RunStory(story: str, branch_prefix: str)
RunMilestone(milestone: str, branch_prefix: str, max_concurrent: int = 1)
RunBoard(branch_prefix_of: Callable[[CardNode], str], max_concurrent: int = 1)

StartRun(target: RunCard | RunStory | RunMilestone | RunBoard, root: Path, base_branch: str,
         commands: tuple[str, ...] = (), allow_no_verification: bool = False, launcher: Launcher | None = None,
         isolation_warning: str | None = None, harness_timeout: float | None = None,
         harness_timeouts: Mapping[str, float] = field(default_factory=dict))
```

`StartRun`'s docstring states: one fresh run of the target's kind, in the repository at `root`, an absolute path; every
value already resolved (no profile read, no default derived); each instance has its own `harness_timeouts`.

`unlit/modules/runs/contract/results.py` (frozen dataclasses; no `typing.Any`, so a report is `dict[str, object]`):

| Variant | Fields | Raised as (caught in this order) |
|---|---|---|
| `RunReported` | `report: dict[str, object]` | success: the service's report, unchanged (a card run's payload, a story or milestone run's report, a board run's payload, `ok: false` included) |
| `StoryNotFound` | `message` | `StoryNotFoundError` |
| `StoryBlocked` | `story_id`, `blockers: tuple[str, ...]`, `message` | `StoryBlockedError` |
| `MilestoneNotFound` | `message` | `MilestoneNotFoundError` |
| `SiblingsUnordered` | `message` | `CensusOrderError` |
| `BlockerCycle` | `message` | `DependencyCycleError` |
| `MilestoneBlockers` | `message` | `MilestoneBlockersError` |
| `RunRefused` | `message` | any other `ValueError` (a bad argument, a relative root, a blank or shared prefix, a refused step input) |
| `ParentlessCard` | `message` | `ParentlessCardError` |
| `Claimed` | `key`, `run_id`, `message` | `ClaimedError` |
| `RunIsLive` | `run_id`, `message` | `RunIsLiveError` |
| `BoardFailed` | `message`, `error_type: str \| None` | `BoardError` |
| `RecordsRefused` | `kind`, `message` | `RecordsRefusedError` |
| `RepositoryBusy` | `repo`, `message` | `RepositoryBusyError` |
| `WorkflowStepFailed` | `message` | any other `WorkflowStepError` |
| `WalkFailed` | `message` | `SubtaskWalkError` |
| `CheckpointMismatched` | `message` | `CheckpointMismatchError` |

`RunResult = RunReported | StoryNotFound | ... | CheckpointMismatched`, with a docstring saying what running answers.
Every `message` is `str(error)`. `contract/__init__.py` re-exports every new name and keeps the published ones.

### 4.4 `RunsController.run`

`unlit/modules/runs/application/controller.py` (today an empty file):

```
RunsController(card: CardRunService, story: StoryRunService, milestone: MilestoneRunService, board: BoardRunService)
run(cmd: StartRun) -> RunResult
```

Construction does nothing. `run` dispatches on the target's type:

- `RunCard`: `card.run(card_id, root=cmd.root, branch_prefix=..., base_branch=cmd.base_branch, commands=...,
  allow_no_verification=..., launcher=..., isolation_warning=..., harness_timeout=..., harness_timeouts=...)`;
- `RunStory`: `asyncio.run(story.run(story, root=..., base_branch=..., branch_prefix=..., <the same run values>))`;
- `RunMilestone`: `milestone.run(milestone, root=..., base_branch=..., branch_prefix=..., max_concurrent=...,
  <the same run values>)` (no `resume_run_id`, no `harness_override`);
- `RunBoard`: `board.run(root=..., base_branch=..., branch_prefix_of=..., max_concurrent=..., <the same run values>)`.

Success is `RunReported(report)`. Each error of §4.3 becomes its variant; no `runs` error class of §4.3 leaves the
controller. Any other exception (a bug) and every `BaseException` that is not an `Exception` propagate unchanged.
The controller decides no rule: refusals, their order and what is written are the services'.

## 5. Error paths, summarised

| Condition | Observable result |
|---|---|
| Fresh milestone run, `max_concurrent < 1` or a missing milestone, base or prefix | `ValueError` from `run`, no loop started, nothing read or written; through `Run`, `RunRefused` |
| Milestone preflight refusal (no milestone, cycle, claim, failed refresh) | propagates from `run`/`run_async`, nothing held or recorded; through `Run`, its variant |
| Milestone engine refusal on entry (`RunIsLiveError`, `ClaimedError`) | propagates; nothing written; through `Run`, `RunIsLive`/`Claimed` |
| Milestone engine exception (lanes, Integrate, a record, a flush) | propagates; no final run row, hold released; through `Run`, its variant or, for a non-`runs` error, unchanged |
| Board preflight refusal | propagates, no milestone started, no run row |
| Nothing open on the board | `ok: true`, `milestones: []`, no event loop |
| One milestone raises an `Exception` | that entry `escalated` with `"<Type>: <msg>"`; siblings unchanged; dependents `blocked` on it; `ok: false` |
| A milestone ends not `done` | its dependents `blocked`, naming only the unclean blockers; `ok: false` |
| A milestone raises a non-`Exception` `BaseException` | the graph is killed, the others cancelled, the exception propagates from `engine`/`run` and from the controller |
| `RunStory` from inside a running event loop | `asyncio.run`'s `RuntimeError` propagates (the controller is a synchronous boundary; the CLI never calls it from a loop) |

## 6. Tests that prove it

Every test is in the tier its folder gives it. No wall clock, no sleep, no private name. The rig
`tests/modules/runs/application/services/story_rig.py` is extended, not copied. It gains:

- `milestone_runs() -> MilestoneRunService` over `milestone_preflights()` and `engine()`;
- `run_milestone(milestone=MILESTONE, **overrides) -> dict` (`root`, `base_branch="main"`, `branch_prefix=PREFIX` by
  default), calling `milestone_runs().run`;
- `board_preflights() -> BoardPreflightService` over the rig's records, board, steps and clock;
- `board_runs(milestones: MilestoneRun | None = None) -> BoardRunService`, defaulting to `milestone_runs().run_async`,
  with the rig's `graph`;
- `card_runs() -> CardRunService`, built as `test_card_run_service.py` builds it (move that builder into the rig if it
  is local to the test file, and point the test file at it);
- `controller() -> RunsController` over the four.

A board with several milestones is seeded with `board_seeds.seed_milestone(board, n, title)` and `seed_story` under
each; a milestone's `blocked_by` is set through the fake board as `test_board_preflight_service.py` does.

### Integration tier: `tests/modules/runs/application/services/test_milestone_run_service.py` (`MN`)

- `test_a_fresh_run_with_bad_arguments_is_refused_before_anything`: table, rows `bound-zero`, `bound-negative`,
  `no-milestone`, `no-base`, `no-prefix`; the `ValueError` message; the journal, the board's reads and the clock are
  untouched (`t:2360`, `t:5190`).
- `test_bad_arguments_are_refused_inside_a_running_loop_without_starting_one`: `run` with `max_concurrent=0` called
  from inside a coroutine under `asyncio.run` raises `ValueError`, never `RuntimeError` (`t:2675`).
- `test_a_clean_milestone_run_drives_in_order_integrates_and_reports`: the whole run through `run`: subtasks driven in
  census order, each on the one before; the report `done_payload`'s with `integrated` last; the run row's
  `milestone_id` is the milestone's full id; the journal order `hold` → `record_run(started)` → plan → `controlled` →
  drives → merges → `record_run(done)` → `release` (`t:1517`, `t:1799`, `t:2384`, `t:3442`, `t:5256`, `t:6274`).
- `test_every_run_input_reaches_the_recorded_run`: table over `commands` (a list, recorded as a list and handed on as
  a tuple), `allow_no_verification`, `launcher` with `isolation_warning`, `max_concurrent=3`, `harness_timeout(s)`; the
  recorded run row's `config` holds each (`t:2374`, `t:8771`, `t:8895`).
- `test_a_done_subtask_is_skipped_but_anchors_the_next_and_a_done_story_roots_its_dependent` (`t:1626`, `t:1644`).
- `test_every_drives_warnings_reach_the_report_in_census_order`: two stories, `max_concurrent=2`, the second story's
  drive finishing first (gated on a `threading.Event` the first sets); `warnings` and `completed` follow census order
  (`t:1665`, `t:3195`).
- `test_an_escalation_stops_the_run_and_reports_its_level`: table, rows `first-level` and `later-level` (`t:2035`,
  `t:2073`); `test_two_escalations_in_one_tick_give_one_primary` with both drives meeting on a `threading.Barrier(2)`
  (`t:2913`).
- `test_an_integrate_escalation_is_recorded_reported_and_commented`: rows `conflict` and `final-verification`; the
  report keeps any `bases` built (`t:1747`, `t:1837`, `t:4150`, `t:6296`).
- `test_an_integrate_that_raises_propagates_and_the_run_is_never_done` (`t:1782`).
- `test_a_milestone_with_nothing_left_records_done_and_still_integrates` (`t:1887`, `t:2007`).
- `test_a_relaunch_after_an_integrate_escalation_retries_integrate` and
  `test_relaunching_an_integrated_milestone_integrates_again_from_its_tip` (`t:1925`, `t:1973`): two `run` calls over
  one rig, the second with a later clock.
- `test_a_lane_that_escalates_after_building_its_base_still_lists_it` (`t:4133`).
- `test_a_pause_or_cancel_ends_the_run_before_integrate`: table, rows `pause` (recorded `stopped`), `pause-after-last-lane`,
  `cancel` (recorded `canceled`, never the legacy spelling), `cancel-after-pause`, `escalation-under-pause` (`escalated`,
  `control: pause`), `cancel-with-an-escalated-lane`; each with its run-end comment, Integrate never built (`t:5399`,
  `t:5436`, `t:5512`, `t:5559`, `t:5577`, `t:5603`, `t:5648`, `t:6890`).
- `test_a_lane_crash_after_a_pause_propagates_releases_and_records_neither` (`t:5299`).
- `test_a_cancel_comments_each_parked_subtask_and_the_milestone`: table, rows `parked`, `beside-an-escalated-lane`,
  `waiting-for-a-slot` (no phase), `while-a-base-builds` (no story comment), `board-refuses` (warnings, still
  `canceled`) (`t:6709`, `t:6758`, `t:6796`, `t:6831`, `t:6862`).
- `test_a_lane_escalation_comments_its_subtask_and_the_run_end_names_the_parked` (`t:6323`).
- `test_a_board_that_is_down_changes_only_warnings_and_a_relaunch_posts_the_rows` (`t:6581`) and
  `test_a_start_flush_that_fails_reports_its_warnings_and_the_run_goes_on` (`t:6619`).
- `test_the_engine_runs_under_the_recorded_stages_token`: the `controlled` journal entry carries the token `hold`
  yielded, and the report's `run_id` is the recorded run's (`t:9784`).
- `test_the_lanes_share_the_callers_slots`: `run_async` with an `asyncio.Semaphore(1)` given, inside `asyncio.run`; a
  scripted drive records `slots.locked()` from its thread (`True`), and the run row's bound is still `max_concurrent`
  (`t:2658`, `t:2701`).
- Resume, each via `run(None, root=ROOT, resume_run_id=...)` over a run recorded in the fakes:
  - `test_a_resume_reuses_the_recorded_settings_and_hands_each_open_checkpoint_on`: base, prefix and bound are the
    recorded run's whatever is passed; each open checkpoint reaches its drive as `resume_from` (`t:4982`);
  - `test_a_resume_hands_its_launcher_and_warning_to_the_preflight` (`t:8941`);
  - `test_a_resume_reuses_the_interrupted_runs_merged_base` (`t:5101`);
  - `test_a_card_finished_by_hand_since_the_interrupt_is_neither_checked_nor_driven` (`t:5134`);
  - `test_a_resume_after_an_integrate_escalation_retries_integrate` (`t:5154`);
  - `test_every_resumed_report_says_resumed`: rows `escalated`, `paused` (with `bases`) (`t:5177`, `t:5698`);
  - `test_resuming_a_run_recorded_before_milestone_id_stamps_it` (`t:5345`);
  - `test_a_paused_then_resumed_run_leaves_a_paused_then_a_done_run_end` (`t:6920`);
  - `test_resuming_a_story_run_finishes_only_that_story`: rows `escalated`, `paused`, and
    `finished-by-hand` (nothing driven, `done`) (`t:10702`, `t:10728`, `t:10762`).

Rows that assert only what the engine does (a precedence, a payload shape) may instead be mapped to the existing `ME`
test that proves it; the planner maps each row to the test whose assertions prove the `am` test's, and adds the
assertion or row where none does. A row is never mapped to a test that does not prove it.

### Integration tier: `tests/modules/runs/application/services/test_board_run_service.py` (`BR`)

- `test_a_board_with_nothing_open_is_ok_and_runs_nothing`: the payload; no milestone run, no run row, `graph.graphs`
  empty (`t:7712`).
- `test_an_empty_preflight_answers_inside_a_running_loop_without_starting_one` (`t:8437`).
- `test_a_preflight_refusal_starts_no_milestone` (Finding 26).
- `test_every_milestone_runs_on_one_shared_semaphore`: a recording `MilestoneRun` that notes each call's `slots` and
  delegates to the rig's `run_async`; every call got the same object; with `max_concurrent=2` it is not `locked()`
  after the run and is after two acquires (`t:7761`, `t:8398`).
- `test_every_run_argument_reaches_each_milestone`: the recording `MilestoneRun` sees, per milestone, its own base
  from `pre.bases` and prefix from `pre.prefixes`, the suite, opt-out, launcher, warning, bound and harness timeouts;
  the milestones' recorded run rows carry the launcher and the warning (`t:7788`, `t:8398`, `t:11017`).
- `test_a_milestone_that_raises_is_escalated_and_blocks_only_its_dependents`: the `FakeBoardPort` has no knob that
  fails one milestone's own reads, so a recording `MilestoneRun` raises a `BoardError` for one milestone and delegates
  to the rig's `run_async` for the others; the raising milestone's entry is `{"milestone_id", "status": "escalated",
  "error": "BoardError: <msg>"}`, a sibling ends `done`, its dependent is `blocked` on it, `ok` false (`t:7817`).
- `test_a_milestone_that_does_not_finish_done_blocks_its_dependent`: one milestone's subtask escalates (`t:7850`).
- `test_a_two_blocker_milestone`: table, rows `both-done` (it runs after both) and `one-unclean` (blocked on that one
  only) (`t:7889`, `t:7901`).
- `test_an_already_done_blocker_is_satisfied` (`t:7918`).
- `test_the_payload_has_one_entry_per_milestone_in_level_order_and_no_board_run`: one run row per milestone, none for
  the board; `levels` is `pre.levels_payload` (`t:7931`).
- `test_a_base_exception_from_one_milestone_ends_the_board_and_propagates`: the recording `MilestoneRun` raises a
  test-local `BaseException` subclass for one milestone while another waits on an `asyncio.Event` that is never set;
  `engine` raises that very exception and returns (no hang; no time budget: the waiting milestone is cancelled by the
  port) (`t:7970`).
- `test_engine_reads_nothing_from_the_board_again`: after a preflight, the board's reads are counted; `engine` adds
  none beyond the milestones' own preflights (`t:8347`).
- `test_engine_gives_the_payload_run_gives`: same rig state, `run(...)` and `engine(preflight(...))` answer equal
  payloads (`t:8377`).

### Integration tier: `tests/modules/runs/application/test_run.py` (`RN`)

One table `test_run(given, when, then)`: `given` a function that arranges the rig (seeds, scripted drives, fake
refusals), `when` a `StartRun`, `then` the `RunResult`; the body is `given(rig)` then `assert rig.controller().run(when)
== then`, no branch. Rows, at least one per variant:

- `RunReported`: a clean card run, a clean story run, a clean milestone run, a board run with nothing open, a board run
  with one milestone done (each `report` written out as the payload, the rig's clock fixed);
- `StoryNotFound`, `StoryBlocked`, `MilestoneNotFound`, `SiblingsUnordered`, `BlockerCycle`, `MilestoneBlockers`,
  `RunRefused` (rows `milestone-bound-zero`, `board-blank-base`, `relative-root`), `ParentlessCard`, `Claimed`,
  `RunIsLive`, `BoardFailed`, `RecordsRefused`, `RepositoryBusy`, `WorkflowStepFailed`, `WalkFailed`,
  `CheckpointMismatched` (the last two from Integrate's walker, through `rig.integrate_ends`).

If a fake has no knob to raise one of these errors, the knob is added to that fake with one docstring line, never a
monkeypatch. Standalone, beside the table:

- `test_a_base_exception_propagates_from_run` (a drive raising a test-local `BaseException`).
- `test_a_board_run_with_a_failed_milestone_is_still_reported`: `RunReported` with `ok` false.

### Integration tier: `tests/modules/runs/contract/test_commands.py` and `test_results.py`

As `tests/modules/workflow/contract/`: the defaults of `StartRun` and the targets; each `StartRun` has its own
`harness_timeouts`; the field order of `StartRun`; every variant equal by value and different by any field.

## 7. The test map

All in `docs/project/engine-test-map/`.

`test_orchestrate.md`:

- `Source:` gains card `87bdacd7`. New abbreviations: `MN`, `BR`, `RN` (unused today).
- Every row tagged `card 03.5.6.4` becomes `moved`, `reshaped` or `left` with a reason, per §6. Those stay `left`:
  - `t:1676` and `t:1703` (the default driver and runner resolved at call time): the drivers and the integration's
    walker are the composition root's factories (Finding 43). Note: "card `67fd98f3`".
  - `t:5368` (a request under an earlier lease never reaches the resumed run): the token filter is the
    `controlled_async` adapter's over `runstore` (Finding 41). Note: "card `67fd98f3`".
  - `t:11017` is split: the board half `reshaped` to `BR::test_every_run_argument_reaches_each_milestone`, and the
    `detach_board` half noted as card 03.5.7.1's; the row's verdict stays `reshaped` and the note says so.
  - Any other row the planner finds that a fake cannot prove is `left`, with the reason and the card or the replay
    family that closes it.
- `t:3301` and `t:3123` (already `reshaped`): their notes that name card 03.5.6.4 for the engine's clean `done` name
  `MN::test_a_milestone_with_nothing_left_records_done_and_still_integrates` instead.
- Findings:
  - 26 names the `BR` tests (`test_a_preflight_refusal_starts_no_milestone`,
    `test_every_run_argument_reaches_each_milestone`) and stays closed by card `87bdacd7`.
  - 42's last sentence names `RN` for the `Run` use case above the engine.
  - New 44: the `Run` use case takes resolved values only, and is fresh only (D5); `--dry-run`, `--detach`, the
    profile's values and `Resume` are S7 and S8's. Closed by card 03.5.8.5.
  - New 45: the `RunResult` variants (D6) are rendered as the envelope's `type` and exit code by the `run` command.
    Closed by card 03.5.8.5.
- `## Where each name went`:
  - `run_milestone` (2243), `_run_milestone_async` (2399): `runs/application/services/milestone_run_service.py`:
    `MilestoneRunService.run`, `.run_async`.
  - `run_board_engine` (2984), `run_board` (3039): `runs/application/services/board_run_service.py`:
    `BoardRunService.engine`, `.run`.
  - `_run_board_async` (3217): inside `BoardRunService.engine`, over `GraphRunner` (D2); the milestone runs through
    `MilestoneRun` (D3).
  - `run_story`'s row: the synchronous form is `RunsController.run` with a `RunStory` target.
  - New row: the controller's `Run` use case, `runs/application/controller.py`: `RunsController.run`, command
    `StartRun`, result `RunResult` (`runs/contract/`).
  (The numbers are the `def` lines in the pin.)
- `## Added` gains a row for each §6 test with no `am` test behind it (the contract tests, `RN`, the refusal-starts-
  nothing board test, the inside-a-loop tests where they go beyond the `am` test).

`README.md`, section "Milestone 5: the files mapped": the `test_orchestrate.md` row gains card `87bdacd7`, and its
`Mapped`, `Left` and `Added` counts move by this card's rows, counted as that README says.

All three meta-tests must pass.

## 8. Deviations

None planned. `MilestoneRunService` and `BoardRunService` carry `am`'s order of checks, payloads and isolation rules;
the board graph over the port behaves as `grafo` did (D2). If the implementer finds an obvious defect in the source, it
is fixed with a failing test first and given a section in `docs/project/engine-deviations.md`, in that file's style
(the `am` behaviour, the `unlit` behaviour, what it differs from, the commit, what the replay must expect).

## 9. Out of scope

- The detached runs and the dry runs (S7, card 03.5.7.1 and its siblings), including `detach_board`'s half of `t:11017`.
- Resolving settings and flags (`--branch-prefix` to `branch_prefix_of`, the profile, the base-branch derivation,
  `--verify-from-env`): card `76c49443` and the S8 settings card.
- The `run` command, the envelope and `HANDLED`: card 03.5.8.5. `Resume`, `Pause`, `Cancel`, `Reset`: S8.
- Every adapter and the composition root (`unlit/bootstrap/`): card `67fd98f3`.
- Which recorded harness timeouts the lanes and Integrate bind (`t:11330`): card 03.5.8.4.
- Any change to `MilestoneEngineService`'s behaviour, `runstore`, `workflow`, `harness`, `board`, `kernel` or
  `tests/scenario/`.

## 10. For the planner

Suggested tasks, each with its own test cycle and gate (the card is large; keep each task's reading narrow):

1. **`MilestoneRunService`** and the rig's `milestone_runs`/`run_milestone`, with the fresh `MN` tests.
2. **The resume rows of `MN`** (no new code expected beyond the rig; a failure here is a finding about the existing
   services, fixed with a failing test first).
3. **`BoardRunService`** and the rig's `board_preflights`/`board_runs`, with the `BR` tests.
4. **The contract and the controller**: `contract/commands.py`, `contract/results.py`, `contract/__init__.py`,
   `application/controller.py`, the rig's `card_runs`/`controller`, the contract tests and `RN`.
5. **The map**: `test_orchestrate.md` and `README.md`, as in §7.

Global constraints to copy verbatim:

- no `#` comments in `unlit/` or `tests/`;
- docstrings state the contract only;
- run `uv run xarch where <path>` before creating any file;
- never edit `tests/scenario/` or the `am` pin;
- never loosen the profile, a guard, a gate or a test;
- no test asserts on the wall clock;
- gates: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`;
- run long tests under `timeout`.

Review focus, most likely first:

1. A board milestone that raises an `Exception` must never stop the graph: the node catches it and answers its id, so
   its siblings run and its dependents are recorded `blocked`, not left out of `milestones`.
2. A non-`Exception` `BaseException` from one milestone ends the board run promptly and propagates; nothing waits on a
   milestone that will never finish.
3. Fresh-run argument refusals come before any loop, read or write; a resume skips them and uses the recorded values.
4. Every `runs` error class of §4.3 becomes its variant in the controller, subclasses before their bases
   (`StoryNotFoundError` before `ValueError`, `RepositoryBusyError` before `WorkflowStepError`); nothing else is
   swallowed.
5. `slots` handed to `run_async` bounds the lanes while the run row still records `max_concurrent`; the board shares
   one semaphore across every milestone.

---

## File structure

| File | Task | Responsibility |
|---|---|---|
| `unlit/modules/runs/application/services/milestone_run_service.py` (new) | 1 | `MilestoneRunService`: the fresh-run checks and one `asyncio.run` (`run`); preflight, recorded stage, engine (`run_async`) |
| `tests/modules/runs/application/services/test_milestone_run_service.py` (new, `MN`) | 1, 2 | the milestone run through `run`/`run_async`, fresh (Task 1) and resumed (Task 2) |
| `unlit/modules/runs/application/services/board_run_service.py` (new) | 3 | `MilestoneRun`, `BoardRunService`: the board preflight, then each open milestone as a graph node |
| `tests/modules/runs/application/services/test_board_run_service.py` (new, `BR`) | 3 | the board run |
| `unlit/modules/runs/contract/commands.py` (new) | 4 | `RunCard`, `RunStory`, `RunMilestone`, `RunBoard`, `StartRun` |
| `unlit/modules/runs/contract/results.py` (new) | 4 | `RunReported` and the sixteen failure variants, `RunResult` |
| `unlit/modules/runs/contract/__init__.py` | 4 | re-exports the new names beside the published ones |
| `unlit/modules/runs/application/controller.py` (today empty) | 4 | `RunsController.run` |
| `tests/modules/runs/contract/__init__.py`, `test_commands.py`, `test_results.py` (new) | 4 | the contract's tests |
| `tests/modules/runs/application/test_run.py` (new, `RN`) | 4 | the `Run` use case, one row per variant |
| `tests/modules/runs/application/services/story_rig.py` | 1-4 | `INTEGRATED`, `MILESTONE_CLEAN`, `milestone_runs`, `run_milestone`, `resume_milestone`, `board_preflights`, `board_runs`, `drivers`, `card_runs`, `card_run_service` |
| `tests/modules/runs/application/services/board_seeds.py` | 3 | `seed_board_milestone`, `board_prefix`, `board_tip` |
| `tests/modules/runs/application/services/test_card_run_service.py` | 4 | builds its service through `card_run_service` |
| `docs/project/engine-test-map/test_orchestrate.md`, `README.md` | 5 | the card's rows, findings, names, added tests and counts |

---

### Task 1: `MilestoneRunService` and the fresh milestone run

**Files:**
- Create: `unlit/modules/runs/application/services/milestone_run_service.py`
- Create: `tests/modules/runs/application/services/test_milestone_run_service.py`
- Modify: `tests/modules/runs/application/services/story_rig.py` (imports; constants after `CLEAN_MERGE`; two methods before `resumed_preflight`)

**Interfaces:**
- Consumes: `MilestonePreflightService.preflight(milestone, *, root, base_branch, branch_prefix, max_concurrent, commands, allow_no_verification, launcher, isolation_warning, resume_run_id, harness_timeout, harness_timeouts, harness_override) -> MilestonePreflight`; `MilestoneEngineService.recorded(pre)` (context manager yielding `RecordedMilestoneRun`) and `async MilestoneEngineService.run(pre, recorded, *, commands, allow_no_verification, slots) -> dict[str, Any]`.
- Produces: `MilestoneRunService(preflight: MilestonePreflightService, engine: MilestoneEngineService)`, `.run(milestone: str | None, *, root: Path, base_branch: str | None = None, branch_prefix: str | None = None, commands: Sequence[str] = (), allow_no_verification: bool = False, launcher: Launcher | None = None, isolation_warning: str | None = None, max_concurrent: int = 1, resume_run_id: str | None = None, harness_timeout: float | None = None, harness_timeouts: Mapping[str, float] | None = None, harness_override: HarnessOverride | None = None) -> dict[str, Any]` and `async .run_async(<the same>, slots: asyncio.Semaphore | None = None) -> dict[str, Any]`. Rig: `INTEGRATED`, `MILESTONE_CLEAN` (module constants), `Rig.milestone_runs() -> MilestoneRunService`, `Rig.run_milestone(milestone: str | None = MILESTONE, **overrides) -> dict[str, Any]` (defaults `root=ROOT`, `base_branch="main"`, `branch_prefix=PREFIX`).

- [ ] **Step 1: Write the failing tests**

Run `uv run xarch where tests/modules/runs/application/services/test_milestone_run_service.py` (integration tier), then create the file with exactly:

```python
import asyncio
import threading
from collections.abc import Callable
from typing import Any

import pytest

from tests.modules.runs.application.services.board_seeds import MILESTONE, PREFIX, branch_of, seed_story
from tests.modules.runs.application.services.story_rig import (
    A1,
    A1_BRANCH,
    A2,
    A2_BRANCH,
    B1,
    B1_BRANCH,
    CLEAN_MERGE,
    INTEGRATED,
    INTEGRATION,
    MILESTONE_CLEAN,
    MILESTONE_RUN_ID,
    ROOT,
    TOKEN,
    A,
    B,
    Rig,
    a_bare_rig,
    a_milestone_rig,
    post,
    run_end,
)
from tests.modules.runs.builders import a_plan_id
from tests.modules.runs.graph_works import Killed
from unlit.kernel.stop import Command, StopSignal
from unlit.modules.runs.application.logic.comments import compose_canceled, compose_escalated
from unlit.modules.runs.domain.errors import BoardLockError
from unlit.modules.runs.domain.steps import SubtaskDrive, SuiteVerdict, TipMerge, WalkEnd

C, C1 = a_plan_id(3), a_plan_id(31)
ESCALATED = SubtaskDrive("escalated", "review", "gave up")
STOPPED_AT_IMPLEMENT = SubtaskDrive("stopped", before_phase="implement")
STOPPED_AT_REVIEW = SubtaskDrive("stopped", before_phase="review")
CONFLICT = TipMerge(conflict=True, already_merged=False, files=("src/app.py",))
GAVE_UP = WalkEnd("escalated", "resolve", "could not finish the merge")
RED = SuiteVerdict("failed", "verification failed: uv run pytest — exit 1 — 1 failed")
LOCK_BUSY = BoardLockError("the board lock is busy", kind="LockTimeoutError")
RELAUNCH = f"unlit run --milestone {MILESTONE}"
INTEGRATE_NAMES = frozenset({"integrations", "merge_tip", "verify_suite"})
CLEAN_ORDER = frozenset({
    "refresh_repository", "hold", "record_run", "controlled", "drive", "closed", "merge_tip", "verify_suite", "release",
})


def requesting(*commands: Command, answer: SubtaskDrive) -> Callable[[StopSignal], SubtaskDrive]:
    def drive(stop: StopSignal) -> SubtaskDrive:
        for command in commands:
            stop.request(command)
        return answer

    return drive


def a_based_rig() -> Rig:
    rig = a_milestone_rig()
    seed_story(rig.board.board, MILESTONE, 3, subtasks=1, blocked_by=[A, B])
    rig.steps.refs.update({A2_BRANCH: True, B1_BRANCH: True})
    rig.steps.merges[branch_of(rig.board.board, C1)] = CLEAN_MERGE
    return rig


def base_of_c(rig: Rig) -> dict[str, Any]:
    return {"story": C, "branch": f"{PREFIX}/base-{C[:8]}", "blockers": [A, B]}


def turning_red(rig: Rig) -> Callable[[StopSignal], SubtaskDrive]:
    def drive(stop: StopSignal) -> SubtaskDrive:
        rig.steps.verdict = RED
        return SubtaskDrive("done")

    return drive


def refused(key: str, card: str) -> str:
    return f"board comment {key} on card {card} not posted (attempt 1 of 3), will retry: the board lock is busy"


def finish_on_board(rig: Rig, *card_ids: str) -> None:
    for card_id in card_ids:
        rig.board.board.cards[card_id].status = "done"


def driven_on(rig: Rig) -> list[tuple[str, str]]:
    return [(entry[1], entry[3].base_branch) for entry in rig.driven()]


def run_ends(rig: Rig) -> list[str]:
    return [write[2] for write in rig.posts() if write[1] == MILESTONE]


@pytest.mark.parametrize("overrides, message", [
    pytest.param({"max_concurrent": 0}, "max_concurrent must be at least 1, got 0", id="bound-zero"),
    pytest.param({"max_concurrent": -1}, "max_concurrent must be at least 1, got -1", id="bound-negative"),
    pytest.param({"milestone": None}, "a fresh milestone run needs a milestone, a base branch and a branch prefix",
                 id="no-milestone"),
    pytest.param({"base_branch": None}, "a fresh milestone run needs a milestone, a base branch and a branch prefix",
                 id="no-base"),
    pytest.param({"branch_prefix": None}, "a fresh milestone run needs a milestone, a base branch and a branch prefix",
                 id="no-prefix"),
])
def test_a_fresh_run_with_bad_arguments_is_refused_before_anything(overrides, message):
    rig = a_milestone_rig()

    with pytest.raises(ValueError, match="max_concurrent|a fresh milestone run") as caught:
        rig.run_milestone(**overrides)

    assert (str(caught.value), rig.journal, rig.board.board.calls, rig.clock.reads, rig.outbox.calls) == (
        message, [], [], 0, [],
    )


def test_bad_arguments_are_refused_inside_a_running_loop_without_starting_one():
    rig = a_milestone_rig()

    async def inside() -> str:
        with pytest.raises(ValueError, match="max_concurrent") as caught:
            rig.run_milestone(max_concurrent=0)
        return str(caught.value)

    assert (asyncio.run(inside()), rig.journal) == ("max_concurrent must be at least 1, got 0", [])


def test_a_clean_milestone_run_drives_in_order_integrates_and_reports():
    rig = a_milestone_rig()

    report = rig.run_milestone()

    assert list(report.items()) == list(MILESTONE_CLEAN.items())
    assert driven_on(rig) == [(A1, "main"), (A2, A1_BRANCH), (B1, "main")]
    assert rig.names(CLEAN_ORDER) == [
        "refresh_repository", "hold", "record_run", "controlled", "drive", "drive", "drive", "closed", "merge_tip",
        "merge_tip", "verify_suite", "record_run", "release",
    ]
    assert [(run.id, run.milestone_id, run.status) for run in rig.runs()] == [
        (MILESTONE_RUN_ID, MILESTONE, "started"), (MILESTONE_RUN_ID, MILESTONE, "done"),
    ]
    assert run_ends(rig) == [run_end(report, total=3, run_id=MILESTONE_RUN_ID).body]


@pytest.mark.parametrize("overrides, config, handed", [
    pytest.param({"commands": ["uv run pytest", "uv run ruff check"]},
                 {"verify": ["uv run pytest", "uv run ruff check"]}, (("uv run pytest", "uv run ruff check"), False),
                 id="suite"),
    pytest.param({"allow_no_verification": True}, {"allow_no_verification": True}, ((), True), id="opt-out"),
    pytest.param({"launcher": "bwrap", "isolation_warning": "bwrap is old"},
                 {"launcher": "bwrap", "isolation_warning": "bwrap is old"}, ((), False), id="launcher"),
    pytest.param({"max_concurrent": 3}, {"max_concurrent_stories": 3}, ((), False), id="bound"),
    pytest.param({"harness_timeout": 600.0, "harness_timeouts": {"review": 900.0}},
                 {"harness_timeout": 600.0, "harness_timeouts": {"review": 900.0}}, ((), False), id="harness-timeouts"),
])
def test_every_run_input_reaches_the_recorded_run(overrides, config, handed):
    rig = a_milestone_rig()

    rig.run_milestone(**overrides)

    recorded = rig.runs()[0].config.model_dump(include=set(config))
    assert (recorded, {(entry[5], entry[6]) for entry in rig.driven()}) == (config, {handed})


def test_a_done_subtask_is_skipped_but_anchors_the_next_and_a_done_story_roots_its_dependent():
    rig = a_bare_rig()
    seed_story(rig.board.board, MILESTONE, 1, subtasks=2)
    finish_on_board(rig, A1)
    seed_story(rig.board.board, MILESTONE, 2, subtasks=1, status="done")
    seed_story(rig.board.board, MILESTONE, 3, subtasks=1, blocked_by=[B])
    c1_branch = branch_of(rig.board.board, C1)
    rig.steps.merges.update({A2_BRANCH: CLEAN_MERGE, B1_BRANCH: CLEAN_MERGE, c1_branch: CLEAN_MERGE})

    report = rig.run_milestone()

    assert (driven_on(rig), report["completed"], report["done"]) == (
        [(A2, A1_BRANCH), (C1, B1_BRANCH)], [A2, C1], True,
    )


def test_every_drives_warnings_reach_the_report_in_census_order():
    rig = a_bare_rig()
    seed_story(rig.board.board, MILESTONE, 1, subtasks=1)
    seed_story(rig.board.board, MILESTONE, 2, subtasks=1)
    rig.steps.merges.update({A1_BRANCH: CLEAN_MERGE, B1_BRANCH: CLEAN_MERGE})
    second_done = threading.Event()

    def first(stop: StopSignal) -> SubtaskDrive:
        second_done.wait()
        return SubtaskDrive("done", warnings=("from a1",))

    def second(stop: StopSignal) -> SubtaskDrive:
        second_done.set()
        return SubtaskDrive("done", warnings=("from b1",))

    rig.driver.drives.update({A1: first, B1: second})

    report = rig.run_milestone(max_concurrent=2)

    assert (report["warnings"], report["completed"]) == (["from a1", "from b1"], [A1, B1])


@pytest.mark.parametrize("failing, driven, level, story", [
    pytest.param(A1, [A1], 0, A, id="first-level"),
    pytest.param(B1, [A1, A2, B1], 1, B, id="later-level"),
])
def test_an_escalation_stops_the_run_and_reports_its_level(failing, driven, level, story):
    rig = a_bare_rig()
    seed_story(rig.board.board, MILESTONE, 1, subtasks=2)
    seed_story(rig.board.board, MILESTONE, 2, subtasks=1, blocked_by=[A])
    rig.driver.drives[failing] = ESCALATED

    report = rig.run_milestone()

    assert (
        [entry[1] for entry in rig.driven()], report["escalated"], report["level"], report["story"],
        report["subtask"], rig.names(INTEGRATE_NAMES), rig.runs()[-1].status,
    ) == (driven, True, level, story, failing, [], "escalated")


def test_two_escalations_in_one_tick_give_one_primary():
    rig = a_bare_rig()
    seed_story(rig.board.board, MILESTONE, 1, subtasks=1)
    seed_story(rig.board.board, MILESTONE, 2, subtasks=1)
    together = threading.Barrier(2)

    def escalating(stop: StopSignal) -> SubtaskDrive:
        together.wait()
        return ESCALATED

    rig.driver.drives.update({A1: escalating, B1: escalating})

    report = rig.run_milestone(max_concurrent=2)

    named = [report["story"], *(each["story"] for each in report["also_escalated"])]
    assert (report["escalated"], sorted(named), len(report["also_escalated"])) == (True, sorted([A, B]), 1)


@pytest.mark.parametrize("arrange, story, files", [
    pytest.param(lambda rig: (rig.steps.merges.update({branch_of(rig.board.board, C1): CONFLICT}),
                              rig.integrate_ends.append(GAVE_UP)), C, ["src/app.py"], id="conflict"),
    pytest.param(lambda rig: rig.driver.drives.update({C1: turning_red(rig)}), None, [], id="final-verification"),
])
def test_an_integrate_escalation_is_recorded_reported_and_commented(arrange, story, files):
    rig = a_based_rig()
    arrange(rig)

    report = rig.run_milestone()

    assert (
        report["escalated"], report["phase"], report["story"], report["files"], report["bases"],
        rig.runs()[-1].status,
    ) == (True, "integrate", story, files, [base_of_c(rig)], "escalated")
    assert run_ends(rig) == [run_end(report, total=4, run_id=MILESTONE_RUN_ID).body]


def test_an_integrate_that_raises_propagates_and_the_run_is_never_done():
    rig = a_milestone_rig()
    raised = RuntimeError("git fell over")
    rig.steps.merges[A2_BRANCH] = raised

    with pytest.raises(RuntimeError) as caught:
        rig.run_milestone()

    assert (caught.value, [run.status for run in rig.runs()], run_ends(rig), rig.journal[-1]) == (
        raised, ["started"], [], ("release", TOKEN),
    )


def test_a_milestone_with_nothing_left_records_done_and_still_integrates():
    rig = a_bare_rig()
    seed_story(rig.board.board, MILESTONE, 1, subtasks=2, status="done")
    rig.steps.merges[A2_BRANCH] = CLEAN_MERGE

    report = rig.run_milestone()

    assert (
        report["done"], report["levels"], report["completed"], report["integrated"]["merged"], rig.driven(),
        [run.status for run in rig.runs()],
    ) == (True, [], [], [A], [], ["started", "done"])


def test_a_relaunch_after_an_integrate_escalation_retries_integrate():
    rig = a_milestone_rig()
    rig.steps.verdict = RED
    first = rig.run_milestone()
    rig.steps.verdict = SuiteVerdict("verified")
    rig.clock.advance(60)

    again = rig.run_milestone()

    assert (first["escalated"], first["phase"], again["done"], again["integrated"], again["run_id"] != first["run_id"]) == (
        True, "integrate", True, INTEGRATED, True,
    )
    assert [run.status for run in rig.runs()] == ["started", "escalated", "started", "done"]


def test_relaunching_an_integrated_milestone_integrates_again_from_its_tip():
    rig = a_milestone_rig()
    first = rig.run_milestone()
    rig.clock.advance(60)

    again = rig.run_milestone()

    merged = [entry[3:] for entry in rig.journal if entry[0] == "merge_tip"]
    assert (first["integrated"], again["integrated"]) == (INTEGRATED, INTEGRATED)
    assert merged == [(INTEGRATION, "main", A2_BRANCH), (INTEGRATION, "main", B1_BRANCH)] * 2


def test_a_lane_that_escalates_after_building_its_base_still_lists_it():
    rig = a_based_rig()
    rig.driver.drives[C1] = ESCALATED

    report = rig.run_milestone()

    assert (report["escalated"], report["story"], report["bases"], rig.names(frozenset({"verify_suite"}))) == (
        True, C, [base_of_c(rig)], ["verify_suite"],
    )


def pause_after_the_last_drive(rig: Rig) -> None:
    def drive(stop: StopSignal) -> SubtaskDrive:
        if len(rig.driven()) == 3:
            stop.request("pause")
        return SubtaskDrive("done")

    rig.driver.drives.update({A1: drive, A2: drive, B1: drive})


@pytest.mark.parametrize("arrange, status, shape", [
    pytest.param(lambda rig: setattr(rig.records, "controls", ("pause",)), "stopped", {"paused": True}, id="pause"),
    pytest.param(pause_after_the_last_drive, "stopped", {"paused": True}, id="pause-after-last-lane"),
    pytest.param(lambda rig: rig.driver.drives.update({A1: requesting("cancel", answer=STOPPED_AT_IMPLEMENT)}),
                 "canceled", {"canceled": True}, id="cancel"),
    pytest.param(lambda rig: rig.driver.drives.update({A1: requesting("pause", "cancel", answer=STOPPED_AT_IMPLEMENT)}),
                 "canceled", {"canceled": True}, id="cancel-after-pause"),
    pytest.param(lambda rig: rig.driver.drives.update({A1: requesting("pause", answer=ESCALATED)}),
                 "escalated", {"escalated": True, "control": "pause"}, id="escalation-under-pause"),
    pytest.param(lambda rig: rig.driver.drives.update({A1: requesting("cancel", answer=ESCALATED)}),
                 "canceled", {"canceled": True}, id="cancel-with-an-escalated-lane"),
])
def test_a_pause_or_cancel_ends_the_run_before_integrate(arrange, status, shape):
    rig = a_milestone_rig()
    arrange(rig)

    report = rig.run_milestone()

    assert (
        {key: report.get(key) for key in shape}, [run.status for run in rig.runs()], rig.names(INTEGRATE_NAMES),
        "integrated" in report, run_ends(rig),
    ) == (shape, ["started", status], [], False, [run_end(report, total=3, run_id=MILESTONE_RUN_ID).body])


def test_a_cancel_with_an_escalated_lane_lists_its_escalation():
    rig = a_milestone_rig()
    rig.driver.drives[A1] = requesting("cancel", answer=ESCALATED)

    report = rig.run_milestone()

    assert report["escalations"] == [
        {"level": 0, "story": A, "subtask": A1, "failed_phase": "review", "detail": "gave up"},
    ]


def test_a_lane_crash_after_a_pause_propagates_releases_and_records_neither():
    rig = a_milestone_rig()

    def crashing(stop: StopSignal) -> SubtaskDrive:
        stop.request("pause")
        raise Killed()

    rig.driver.drives[A1] = crashing

    with pytest.raises(Killed):
        rig.run_milestone()

    assert ([run.status for run in rig.runs()], run_ends(rig), rig.journal[-1]) == (
        ["started"], [], ("release", TOKEN),
    )


def canceled_on(card_id: str, before_phase: str | None, branch: str) -> tuple:
    return post(compose_canceled(
        run_id=MILESTONE_RUN_ID, card_id=card_id, before_phase=before_phase, branch=branch, relaunch=RELAUNCH,
    ))


def beside_an_escalated_lane(rig: Rig) -> None:
    together = threading.Barrier(2)

    def escalating(stop: StopSignal) -> SubtaskDrive:
        together.wait()
        stop.request("cancel")
        return ESCALATED

    def parked(stop: StopSignal) -> SubtaskDrive:
        together.wait()
        return STOPPED_AT_REVIEW

    rig.driver.drives.update({A1: escalating, B1: parked})


def a_parked_story() -> Rig:
    rig = a_bare_rig()
    seed_story(rig.board.board, MILESTONE, 1, subtasks=2)
    rig.driver.drives[A1] = requesting("cancel", answer=STOPPED_AT_IMPLEMENT)
    return rig


def a_parked_lane_and_a_waiting_one() -> Rig:
    rig = a_milestone_rig()
    rig.driver.drives[A1] = requesting("cancel", answer=STOPPED_AT_IMPLEMENT)
    return rig


def a_parked_lane_beside_an_escalated_one() -> Rig:
    rig = a_milestone_rig()
    beside_an_escalated_lane(rig)
    return rig


ESCALATION_A1 = post(compose_escalated(
    run_id=MILESTONE_RUN_ID, card_id=A1, token=TOKEN, failed_phase="review", detail="gave up", reason=None,
))


@pytest.mark.parametrize("given, bound, total, comments", [
    pytest.param(a_parked_story, 1, 2, [canceled_on(A1, "implement", A1_BRANCH)], id="parked"),
    pytest.param(a_parked_lane_beside_an_escalated_one, 2, 3, [ESCALATION_A1, canceled_on(B1, "review", B1_BRANCH)],
                 id="beside-an-escalated-lane"),
    pytest.param(a_parked_lane_and_a_waiting_one, 1, 3,
                 [canceled_on(A1, "implement", A1_BRANCH), canceled_on(B1, None, B1_BRANCH)], id="waiting-for-a-slot"),
])
def test_a_cancel_comments_each_parked_subtask_and_the_milestone(given, bound, total, comments):
    rig = given()

    report = rig.run_milestone(max_concurrent=bound)

    assert (report["canceled"], rig.runs()[-1].status, rig.posts()) == (
        True, "canceled", [*comments, post(run_end(report, total=total, run_id=MILESTONE_RUN_ID))],
    )


def test_a_cancel_whose_comments_the_board_refuses_is_still_canceled_with_warnings():
    rig = a_parked_story()
    rig.board.lock_error = LOCK_BUSY
    cancel = compose_canceled(
        run_id=MILESTONE_RUN_ID, card_id=A1, before_phase="implement", branch=A1_BRANCH, relaunch=RELAUNCH,
    )

    report = rig.run_milestone()

    assert (report["canceled"], rig.runs()[-1].status, rig.posts(), report["warnings"]) == (
        True, "canceled", [], [refused(cancel.key, A1), refused(f"{MILESTONE_RUN_ID}/{MILESTONE}/run-end:{TOKEN}", MILESTONE)],
    )


def test_a_board_that_is_down_changes_only_warnings_and_a_relaunch_posts_the_rows():
    rig = a_milestone_rig()
    rig.board.lock_error = LOCK_BUSY
    first = rig.run_milestone()
    rig.board.lock_error = None
    rig.clock.advance(60)

    again = rig.run_milestone()

    assert (first["done"], first["completed"], len(first["warnings"]), again["done"], again["warnings"]) == (
        True, [A1, A2, B1], 4, True, [],
    )
    assert [write[1] for write in rig.posts()] == [A1, A2, B1, MILESTONE, A1, A2, B1, MILESTONE]


def test_the_engine_runs_under_the_recorded_stages_token():
    rig = a_milestone_rig()
    rig.records.token = "token-9"

    report = rig.run_milestone()

    assert (
        rig.names(frozenset({"hold", "controlled", "closed", "release"})),
        [entry[1] for entry in rig.journal if entry[0] in {"controlled", "closed", "release"}],
        [(poster.run_id, poster.token) for poster in rig.posters], report["run_id"], rig.runs()[0].id,
    ) == (
        ["hold", "controlled", "closed", "release"], ["token-9"] * 3, [(MILESTONE_RUN_ID, "token-9")],
        MILESTONE_RUN_ID, MILESTONE_RUN_ID,
    )


def test_the_lanes_share_the_callers_slots():
    rig = a_milestone_rig()
    seen: list[bool] = []
    slots = asyncio.Semaphore(1)

    def holding(stop: StopSignal) -> SubtaskDrive:
        seen.append(slots.locked())
        return SubtaskDrive("done")

    rig.driver.drives.update({A1: holding, A2: holding, B1: holding})

    async def shared() -> dict[str, Any]:
        return await rig.milestone_runs().run_async(
            MILESTONE, root=ROOT, base_branch="main", branch_prefix=PREFIX, max_concurrent=3, slots=slots,
        )

    report = asyncio.run(shared())

    assert (report["done"], seen, rig.runs()[0].config.max_concurrent_stories, slots.locked()) == (
        True, [True, True, True], 3, False,
    )


def test_a_lane_escalation_comments_its_subtask_and_the_run_end_names_the_parked():
    rig = a_milestone_rig()
    together = threading.Barrier(2)

    def escalating(stop: StopSignal) -> SubtaskDrive:
        together.wait()
        return ESCALATED

    def parked(stop: StopSignal) -> SubtaskDrive:
        together.wait()
        return STOPPED_AT_REVIEW

    rig.driver.drives.update({A1: escalating, B1: parked})

    report = rig.run_milestone(max_concurrent=2)

    end = run_end(report, total=3, run_id=MILESTONE_RUN_ID)
    assert (report["escalated"], report["stopped"], rig.posts()) == (
        True, [{"story": B, "subtask": B1, "before_phase": "review"}], [ESCALATION_A1, post(end)],
    )
    assert f"parked: [[{B1}]]" in end.body.splitlines()
```

How the tricky rows work: `a_based_rig()` adds story 3 blocked by stories 1 and 2, so its lane builds a merged base
`m3/base-00000003` (both tips must exist: `steps.refs`). `turning_red` turns the suite red only after the base was
built, so the base passes and Integrate's final verification fails. Every concurrent case uses `threading.Event` or
`threading.Barrier(2)` across the drives' worker threads, never a sleep.

- [ ] **Step 2: Run the tests to see them fail**

Run: `timeout 300 uv run pytest -q tests/modules/runs/application/services/test_milestone_run_service.py`
Expected: a collection error, `ImportError: cannot import name 'INTEGRATED' from 'tests.modules.runs.application.services.story_rig'`.

- [ ] **Step 3: Write the service**

Run `uv run xarch where unlit/modules/runs/application/services/milestone_run_service.py`, then create it:

```python
import asyncio
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

from unlit.modules.runs.application.logic.harness_override import HarnessOverride
from unlit.modules.runs.application.services.milestone_engine_service import MilestoneEngineService
from unlit.modules.runs.application.services.milestone_preflight_service import MilestonePreflightService
from unlit.modules.runs.domain.models import Launcher


class MilestoneRunService:
    """One run of one milestone, fresh or resumed: its preflight, then the milestone engine's recorded stage and engine.
    Construction does nothing."""

    def __init__(self, preflight: MilestonePreflightService, engine: MilestoneEngineService) -> None:
        self._preflight = preflight
        self._engine = engine

    def run(
        self,
        milestone: str | None,
        *,
        root: Path,
        base_branch: str | None = None,
        branch_prefix: str | None = None,
        commands: Sequence[str] = (),
        allow_no_verification: bool = False,
        launcher: Launcher | None = None,
        isolation_warning: str | None = None,
        max_concurrent: int = 1,
        resume_run_id: str | None = None,
        harness_timeout: float | None = None,
        harness_timeouts: Mapping[str, float] | None = None,
        harness_override: HarnessOverride | None = None,
    ) -> dict[str, Any]:
        """Run the milestone `milestone` of the repository at `root` in one event loop of its own, and answer the report.

        A fresh run (`resume_run_id` is `None`) is refused first, before any event loop starts, the board is read, git
        runs or the clock is read: `ValueError("max_concurrent must be at least 1, got <n>")` for a `max_concurrent`
        below 1, then `ValueError("a fresh milestone run needs a milestone, a base branch and a branch prefix")` when
        any of the three is `None`. A resume skips both checks: its bound, base and prefix are the recorded run's.
        Otherwise it answers what `run_async` answers for the same arguments with no `slots`, and raises what it
        raises; called inside a running event loop, a run that passes both checks raises `RuntimeError`.
        """
        if resume_run_id is None:
            if max_concurrent < 1:
                raise ValueError(f"max_concurrent must be at least 1, got {max_concurrent}")
            if milestone is None or base_branch is None or branch_prefix is None:
                raise ValueError("a fresh milestone run needs a milestone, a base branch and a branch prefix")
        return asyncio.run(self.run_async(
            milestone,
            root=root,
            base_branch=base_branch,
            branch_prefix=branch_prefix,
            commands=commands,
            allow_no_verification=allow_no_verification,
            launcher=launcher,
            isolation_warning=isolation_warning,
            max_concurrent=max_concurrent,
            resume_run_id=resume_run_id,
            harness_timeout=harness_timeout,
            harness_timeouts=harness_timeouts,
            harness_override=harness_override,
        ))

    async def run_async(
        self,
        milestone: str | None,
        *,
        root: Path,
        base_branch: str | None = None,
        branch_prefix: str | None = None,
        commands: Sequence[str] = (),
        allow_no_verification: bool = False,
        launcher: Launcher | None = None,
        isolation_warning: str | None = None,
        max_concurrent: int = 1,
        resume_run_id: str | None = None,
        harness_timeout: float | None = None,
        harness_timeouts: Mapping[str, float] | None = None,
        harness_override: HarnessOverride | None = None,
        slots: asyncio.Semaphore | None = None,
    ) -> dict[str, Any]:
        """Run the milestone `milestone` of the repository at `root` in the caller's event loop, and answer the report.

        The arguments are not checked: a caller that skips `run` checks them itself. Every argument but `slots` reaches
        the milestone preflight unchanged, and its refusals propagate unchanged, nothing held, recorded or driven. The
        run is then recorded under its lease and driven by the engine with the given suite and opt-out: its lanes are
        bounded by `slots` when given, several runs sharing one semaphore that way, else by `max_concurrent` (the
        recorded bound on a resume), and the run row records `max_concurrent` whether or not `slots` is given. The
        report is the engine's, unchanged; the engine's refusals and exceptions propagate unchanged, and the lease is
        released on every exit.
        """
        pre = self._preflight.preflight(
            milestone,
            root=root,
            base_branch=base_branch,
            branch_prefix=branch_prefix,
            max_concurrent=max_concurrent,
            commands=commands,
            allow_no_verification=allow_no_verification,
            launcher=launcher,
            isolation_warning=isolation_warning,
            resume_run_id=resume_run_id,
            harness_timeout=harness_timeout,
            harness_timeouts=harness_timeouts,
            harness_override=harness_override,
        )
        with self._engine.recorded(pre) as recorded:
            return await self._engine.run(
                pre, recorded, commands=commands, allow_no_verification=allow_no_verification, slots=slots,
            )
```

- [ ] **Step 4: Extend the rig**

In `tests/modules/runs/application/services/story_rig.py`:

(a) after the line `from unlit.modules.runs.application.services.milestone_resume_service import MilestoneResumeService` add:

```python
from unlit.modules.runs.application.services.milestone_run_service import MilestoneRunService
```

(b) after the line `CLEAN_MERGE = TipMerge(conflict=False, already_merged=False, files=())` add:

```python
INTEGRATED = {"branch": INTEGRATION, "worktree": str(INTEGRATION_WORKTREE), "merged": [A, B], "resolved": []}
MILESTONE_CLEAN = {
    "done": True,
    "run_id": MILESTONE_RUN_ID,
    "levels": [{"level": 0, "stories": [A, B]}],
    "completed": [A1, A2, B1],
    "tips": [{"story": A, "tip": A2_BRANCH}, {"story": B, "tip": B1_BRANCH}],
    "warnings": [],
    "integrated": INTEGRATED,
}
```

(c) in `class Rig`, directly before `def resumed_preflight(self, run: Run) -> MilestonePreflight:`, add:

```python
    def milestone_runs(self) -> MilestoneRunService:
        return MilestoneRunService(self.milestone_preflights(), self.engine())

    def run_milestone(self, milestone: str | None = MILESTONE, **overrides: Any) -> dict[str, Any]:
        given: dict[str, Any] = {"root": ROOT, "base_branch": "main", "branch_prefix": PREFIX}
        given.update(overrides)
        return self.milestone_runs().run(milestone, **given)

```

- [ ] **Step 5: Run the tests to see them pass**

Run: `timeout 300 uv run pytest -q tests/modules/runs/application/services/test_milestone_run_service.py`
Expected: every test passes.

- [ ] **Step 6: Run the gates**

Run: `uv run ruff check && timeout 600 uv run xarch check --strict && timeout 900 uv run pytest -q`
Expected: `All checks passed!`, `OK: no violations`, every test passes.

- [ ] **Step 7: Commit**

```bash
git add unlit/modules/runs/application/services/milestone_run_service.py tests/modules/runs/application/services/test_milestone_run_service.py tests/modules/runs/application/services/story_rig.py
git commit -m "feat(runs): MilestoneRunService, one milestone run checked before its own event loop or awaited in the caller's"
```

---

### Task 2: The resumed milestone run

**Files:**
- Modify: `tests/modules/runs/application/services/story_rig.py` (one method before `resumed_preflight`)
- Modify: `tests/modules/runs/application/services/test_milestone_run_service.py` (imports, two constants, nine tests appended)

**Interfaces:**
- Consumes: `MilestoneRunService.run` (Task 1) with `milestone=None` and `resume_run_id`; `a_recorded_milestone_run(stories=())` (an `escalated` milestone run `MILESTONE_RUN_ID`) and `started_run(story)` (a `started` story run `mint_run_id(story, NOW)`) from the rig.
- Produces: `Rig.resume_milestone(run: Run, **overrides) -> dict[str, Any]`: puts `run` into `records.runs` and calls `milestone_runs().run(None, root=ROOT, resume_run_id=run.id, **overrides)`.

- [ ] **Step 1: Write the resume tests**

In `tests/modules/runs/application/services/test_milestone_run_service.py`:

(a) in the `story_rig` import list, add `RUN_ID,` and `TASK_DIGEST,` after `ROOT,`, `a_recorded_milestone_run,` after `a_milestone_rig,`, and `started_run,` after `run_end,`;

(b) change `from tests.modules.runs.builders import a_plan_id` to `from tests.modules.runs.builders import a_checkpoint, a_plan_id`;

(c) change `from unlit.modules.runs.application.logic.comments import compose_canceled, compose_escalated` to
`from unlit.modules.runs.application.logic.comments import compose_canceled, compose_escalated, compose_run_end`;

(d) after the line `INTEGRATE_NAMES = frozenset({"integrations", "merge_tip", "verify_suite"})` add:

```python
TURN_A1 = a_checkpoint(A1, 4, "turn", phase="review", digest=TASK_DIGEST, run_id=MILESTONE_RUN_ID)
STALE_A1 = a_checkpoint(A1, 4, "turn", phase="review", digest="task-digest-0", run_id=MILESTONE_RUN_ID)
```

(e) append at the end of the file:

```python
def test_a_resume_reuses_the_recorded_settings_and_hands_each_open_checkpoint_on():
    rig = a_milestone_rig()
    rig.records.checkpoints = (TURN_A1,)

    report = rig.resume_milestone(a_recorded_milestone_run())

    recorded = rig.runs()[0]
    assert (recorded.base_branch, recorded.branch_prefix, recorded.config.max_concurrent_stories) == ("main", PREFIX, 1)
    assert ([(entry[1], entry[-1]) for entry in rig.driven()], report["resumed"], report["done"]) == (
        [(A1, TURN_A1), (A2, None), (B1, None)], True, True,
    )


def test_a_resume_hands_its_launcher_and_warning_to_the_preflight():
    rig = a_milestone_rig()

    rig.resume_milestone(a_recorded_milestone_run(), launcher="bwrap", isolation_warning="bwrap is old")

    assert rig.runs()[0].config.model_dump(include={"launcher", "isolation_warning"}) == {
        "launcher": "bwrap", "isolation_warning": "bwrap is old",
    }


def test_a_resume_reuses_the_interrupted_runs_merged_base():
    rig = a_based_rig()
    rig.driver.drives[C1] = ESCALATED
    first = rig.run_milestone()
    finish_on_board(rig, A1, A2, A, B1, B)
    rig.driver.drives[C1] = SubtaskDrive("done")
    before = len(rig.journal)

    again = rig.resume_milestone(rig.runs()[-1])

    assert (first["bases"], again["done"], again["resumed"], again["completed"], driven_on(rig)[-1:], again["bases"]) == (
        [base_of_c(rig)], True, True, [C1], [(C1, base_of_c(rig)["branch"])], [base_of_c(rig)],
    )
    assert [entry[1:3] for entry in rig.journal[before:] if entry[0] == "ensure_worktree"] == [
        (base_of_c(rig)["branch"], A2_BRANCH),
    ]


def test_a_card_finished_by_hand_since_the_interrupt_is_neither_checked_nor_driven():
    rig = a_bare_rig()
    seed_story(rig.board.board, MILESTONE, 1, subtasks=2)
    rig.steps.merges[A2_BRANCH] = CLEAN_MERGE
    rig.records.checkpoints = (STALE_A1,)
    finish_on_board(rig, A1)

    report = rig.resume_milestone(a_recorded_milestone_run())

    assert (report["done"], report["resumed"], [entry[1] for entry in rig.driven()], report["completed"]) == (
        True, True, [A2], [A2],
    )


def test_a_resume_after_an_integrate_escalation_retries_integrate():
    rig = a_bare_rig()
    seed_story(rig.board.board, MILESTONE, 1, subtasks=1)
    rig.steps.merges[A1_BRANCH] = CLEAN_MERGE
    rig.steps.verdict = RED
    first = rig.run_milestone()
    finish_on_board(rig, A1, A)
    rig.steps.verdict = SuiteVerdict("verified")

    again = rig.resume_milestone(rig.runs()[-1])

    assert (first["phase"], again["done"], again["resumed"], again["completed"], again["run_id"]) == (
        "integrate", True, True, [], first["run_id"],
    )
    assert (len(rig.driven()), rig.names(frozenset({"integrations"})), rig.runs()[-1].status) == (
        1, ["integrations", "integrations"], "done",
    )


def pause_after_the_base(rig: Rig) -> None:
    rig.driver.drives[C1] = requesting("pause", answer=STOPPED_AT_REVIEW)


@pytest.mark.parametrize("arrange, shape", [
    pytest.param(lambda rig: rig.driver.drives.update({C1: ESCALATED}), {"escalated": True, "detail": "gave up"},
                 id="escalated"),
    pytest.param(pause_after_the_base, {"paused": True}, id="paused"),
])
def test_every_resumed_report_says_resumed(arrange, shape):
    rig = a_based_rig()
    arrange(rig)

    report = rig.resume_milestone(a_recorded_milestone_run())

    assert ({key: report[key] for key in shape}, report["resumed"], report["run_id"], report["bases"]) == (
        shape, True, MILESTONE_RUN_ID, [base_of_c(rig)],
    )
    assert list(report)[-2:] == ["resumed", "bases"]


def test_resuming_a_run_recorded_before_milestone_id_stamps_it():
    rig = a_milestone_rig()

    rig.resume_milestone(a_recorded_milestone_run().model_copy(update={"milestone_id": None}))

    assert [run.milestone_id for run in rig.runs()] == [MILESTONE, MILESTONE]


def test_a_paused_then_resumed_run_leaves_a_paused_then_a_done_run_end():
    rig = a_milestone_rig()
    rig.records.controls = ("pause",)
    first = rig.run_milestone()
    rig.records.controls = ()
    rig.records.token = "lease-token-2"

    again = rig.resume_milestone(rig.runs()[-1])

    first_end = run_end(first, total=3, run_id=MILESTONE_RUN_ID)
    again_end = compose_run_end(
        run_id=MILESTONE_RUN_ID, milestone_id=MILESTONE, token="lease-token-2", payload={**again, "total": 3},
    )
    assert (first["paused"], again["done"], run_ends(rig)) == (True, True, [first_end.body, again_end.body])


@pytest.mark.parametrize("status, finished, driven", [
    pytest.param("escalated", (), [A1, A2], id="escalated"),
    pytest.param("stopped", (), [A1, A2], id="paused"),
    pytest.param("escalated", (A1, A2), [], id="finished-by-hand"),
])
def test_resuming_a_story_run_finishes_only_that_story(status, finished, driven):
    rig = a_milestone_rig()
    finish_on_board(rig, *finished)

    report = rig.resume_milestone(started_run(A).model_copy(update={"status": status}))

    assert (
        report["done"], report["resumed"], report["run_id"], [entry[1] for entry in rig.driven()], report["completed"],
        "integrated" in report, rig.names(INTEGRATE_NAMES), rig.runs()[-1].status,
    ) == (True, True, RUN_ID, driven, driven, False, [], "done")
```

The fakes do not finish a card on the board when a drive ends `done`; `finish_on_board` stands in for the rollup a
real run (or a person) does between the first run and the resume. `test_a_paused_then_resumed_run_leaves_a_paused_then_a_done_run_end`
sets a second lease token before the resume, as a new lease would hold one; with the same token the two run-end
comments would share one outbox key.

- [ ] **Step 2: Run the tests to see the new ones fail**

Run: `timeout 300 uv run pytest -q tests/modules/runs/application/services/test_milestone_run_service.py`
Expected: the nine new tests (with their rows) FAIL with `AttributeError: 'Rig' object has no attribute 'resume_milestone'`; the Task 1 tests pass.

- [ ] **Step 3: Add `resume_milestone` to the rig**

In `tests/modules/runs/application/services/story_rig.py`, in `class Rig`, directly before `def resumed_preflight(self, run: Run) -> MilestonePreflight:`, add:

```python
    def resume_milestone(self, run: Run, **overrides: Any) -> dict[str, Any]:
        self.records.runs[run.id] = run
        return self.milestone_runs().run(None, root=ROOT, resume_run_id=run.id, **overrides)

```

- [ ] **Step 4: Run the tests to see them pass**

Run: `timeout 300 uv run pytest -q tests/modules/runs/application/services/test_milestone_run_service.py`
Expected: every test passes. (A failure here is a finding about the existing services: see the notes.)

- [ ] **Step 5: Run the gates**

Run: `uv run ruff check && timeout 600 uv run xarch check --strict && timeout 900 uv run pytest -q`
Expected: all green.

- [ ] **Step 6: Commit**

```bash
git add tests/modules/runs/application/services/test_milestone_run_service.py tests/modules/runs/application/services/story_rig.py
git commit -m "test(runs): a resumed milestone or story run through MilestoneRunService.run"
```

---

### Task 3: `BoardRunService`

**Files:**
- Create: `unlit/modules/runs/application/services/board_run_service.py`
- Create: `tests/modules/runs/application/services/test_board_run_service.py`
- Modify: `tests/modules/runs/application/services/board_seeds.py` (three helpers before `branch_of`)
- Modify: `tests/modules/runs/application/services/story_rig.py` (imports; two methods before `resume_milestone`)

**Interfaces:**
- Consumes: `BoardPreflightService(records, board, steps, clock).preflight(*, root, base_branch, branch_prefix_of, max_concurrent=1) -> BoardPreflight` (fields `root`, `base_branch`, `max_concurrent`, `levels`, `milestones`, `prefixes`, `bases`, `levels_payload`); `GraphRunner.run(nodes: Sequence[GraphNode]) -> GraphRun` and `GraphNode(id, blockers, work, forward_as=None)`; `milestone_status(payload) -> BoardStatus`; `MilestoneRunService.run_async` (Task 1).
- Produces: `MilestoneRun = Callable[..., Awaitable[dict[str, Any]]]`; `BoardRunService(preflight: BoardPreflightService, milestones: MilestoneRun, graph: GraphRunner)`, `.run(*, root, base_branch, branch_prefix_of, max_concurrent=1, commands=(), allow_no_verification=False, launcher=None, isolation_warning=None, harness_timeout=None, harness_timeouts=None) -> dict[str, Any]`, `.engine(pre: BoardPreflight, *, commands=(), allow_no_verification=False, launcher=None, isolation_warning=None, harness_timeout=None, harness_timeouts=None) -> dict[str, Any]`. Rig: `Rig.board_preflights() -> BoardPreflightService`, `Rig.board_runs(milestones: MilestoneRun | None = None) -> BoardRunService` (default `milestone_runs().run_async`, the rig's `graph`). Seeds: `seed_board_milestone(board, n, story, *, blocked_by=(), status="todo") -> str` (milestone `a_plan_id(n)` titled `Milestone <n>`, one story `a_plan_id(story)` with one subtask `a_plan_id(10 * story + 1)`), `board_prefix(n) -> str` (`p<n as 8 hex digits>`, what `a_board_prefix` gives that card), `board_tip(board, n, story) -> str` (that subtask's branch under `board_prefix(n)`).

- [ ] **Step 1: Write the failing tests**

Run `uv run xarch where tests/modules/runs/application/services/test_board_run_service.py`, then create it:

```python
import asyncio
from typing import Any

import pytest

from tests.modules.runs.application.services.board_seeds import board_prefix, board_tip, seed_board_milestone
from tests.modules.runs.application.services.story_rig import CLEAN_MERGE, NOW, ROOT, Rig, a_bare_rig
from tests.modules.runs.builders import a_board_prefix, a_plan_id
from tests.modules.runs.graph_works import Killed
from unlit.modules.runs.application.logic.run_id import mint_run_id
from unlit.modules.runs.domain.claims import ClaimHolder
from unlit.modules.runs.domain.errors import ClaimedError
from unlit.modules.runs.domain.preflight import BoardPreflight
from unlit.modules.runs.domain.steps import SubtaskDrive

M1, M2, M3 = a_plan_id(901), a_plan_id(902), a_plan_id(903)
S1, S2, S3 = a_plan_id(511), a_plan_id(521), a_plan_id(531)
STORIES = {901: 51, 902: 52, 903: 53}
ESCALATED = SubtaskDrive("escalated", "review", "gave up")


class RecordingMilestones:
    """A `MilestoneRun` that notes each call's keyword arguments, then raises `raises[id]` for a milestone that has an
    entry, waits on `held` for one in `waiting`, answers `answers[id]` when there is one, and otherwise delegates to
    `run`."""

    def __init__(self, run: Any = None) -> None:
        self.run = run
        self.calls: dict[str, dict[str, Any]] = {}
        self.raises: dict[str, BaseException] = {}
        self.answers: dict[str, dict[str, Any]] = {}
        self.waiting: set[str] = set()
        self.held = asyncio.Event()

    async def __call__(self, milestone: str, **given: Any) -> dict[str, Any]:
        self.calls[milestone] = given
        if milestone in self.raises:
            raise self.raises[milestone]
        if milestone in self.waiting:
            await self.held.wait()
        if milestone in self.answers:
            return self.answers[milestone]
        return await self.run(milestone, **given)


def a_board(*milestones: tuple[int, tuple[int, ...]], done: tuple[int, ...] = ()) -> Rig:
    rig = a_bare_rig()
    for n, blocked_by in milestones:
        seed_board_milestone(rig.board.board, n, STORIES[n], blocked_by=blocked_by, status="done" if n in done else "todo")
        rig.steps.merges[board_tip(rig.board.board, n, STORIES[n])] = CLEAN_MERGE
    for n in done:
        rig.steps.refs[f"refs/heads/{board_prefix(n)}-integrate"] = False
    return rig


def run_board(rig: Rig, milestones: Any = None, **overrides: Any) -> dict[str, Any]:
    given: dict[str, Any] = {"root": ROOT, "base_branch": "main", "branch_prefix_of": a_board_prefix}
    given.update(overrides)
    return rig.board_runs(milestones).run(**given)


def statuses(payload: dict[str, Any]) -> list[tuple[str, str]]:
    return [(entry["milestone_id"], entry["status"]) for entry in payload["milestones"]]


def test_a_board_with_nothing_open_is_ok_and_runs_nothing():
    rig = a_bare_rig()

    payload = run_board(rig)

    assert (payload, rig.runs(), rig.graph.graphs) == (
        {"ok": True, "board": True, "levels": [], "milestones": []}, [], [],
    )


def test_an_empty_preflight_answers_inside_a_running_loop_without_starting_one():
    rig = a_bare_rig()
    pre = rig.board_preflights().preflight(root=ROOT, base_branch="main", branch_prefix_of=a_board_prefix)

    async def inside() -> dict[str, Any]:
        return rig.board_runs().engine(pre)

    assert asyncio.run(inside()) == {"ok": True, "board": True, "levels": [], "milestones": []}


def test_a_preflight_refusal_starts_no_milestone():
    rig = a_board((901, ()), (902, ()))
    rig.records.claims = (ClaimHolder(key=f"card:{M2}", run_id="20260930T075900Z-0000beef", pid=4242, host="box",
                                      heartbeat_at=NOW),)
    milestones = RecordingMilestones(rig.milestone_runs().run_async)

    with pytest.raises(ClaimedError):
        run_board(rig, milestones)

    assert (milestones.calls, rig.runs(), rig.graph.graphs) == ({}, [], [])


def test_every_milestone_runs_on_one_shared_semaphore():
    rig = a_board((901, ()), (902, ()))
    milestones = RecordingMilestones(rig.milestone_runs().run_async)

    payload = run_board(rig, milestones, max_concurrent=2)

    shared = [given["slots"] for given in milestones.calls.values()]
    assert (statuses(payload), shared[0] is shared[1], shared[0].locked()) == (
        [(M1, "done"), (M2, "done")], True, False,
    )


def test_every_run_argument_reaches_each_milestone():
    rig = a_board((901, ()), (902, (901,)))
    milestones = RecordingMilestones(rig.milestone_runs().run_async)

    payload = run_board(
        rig, milestones, max_concurrent=3, commands=["uv run pytest"], allow_no_verification=True, launcher="bwrap",
        isolation_warning="bwrap is old", harness_timeout=600.0, harness_timeouts={"review": 900.0},
    )

    common = {
        "root": ROOT, "commands": ["uv run pytest"], "allow_no_verification": True, "launcher": "bwrap",
        "isolation_warning": "bwrap is old", "max_concurrent": 3, "harness_timeout": 600.0,
        "harness_timeouts": {"review": 900.0},
    }
    called = {milestone: {key: value for key, value in given.items() if key != "slots"}
              for milestone, given in milestones.calls.items()}
    assert (statuses(payload), called) == (
        [(M1, "done"), (M2, "done")],
        {
            M1: {**common, "base_branch": "main", "branch_prefix": board_prefix(901)},
            M2: {**common, "base_branch": f"{board_prefix(901)}-integrate", "branch_prefix": board_prefix(902)},
        },
    )
    assert [(run.config.launcher, run.config.isolation_warning) for run in rig.runs()] == [("bwrap", "bwrap is old")] * 4


def test_a_milestone_that_raises_is_escalated_and_blocks_only_its_dependents():
    rig = a_board((901, ()), (902, ()), (903, (901,)))
    rig.board.failing.add(M1)

    payload = run_board(rig)

    assert (payload["ok"], statuses(payload), payload["milestones"][0], payload["milestones"][2]) == (
        False,
        [(M1, "escalated"), (M2, "done"), (M3, "blocked")],
        {"milestone_id": M1, "status": "escalated", "error": f"BoardError: card {M1} is failing"},
        {"milestone_id": M3, "status": "blocked", "blocked_by": [M1]},
    )
    assert [run.milestone_id for run in rig.runs()] == [M2, M2]


def test_a_milestone_that_does_not_finish_done_blocks_its_dependent():
    rig = a_board((901, ()), (902, (901,)))
    rig.driver.drives[S1] = ESCALATED

    payload = run_board(rig)

    assert (payload["ok"], statuses(payload), payload["milestones"][0]["escalated"], payload["milestones"][1]) == (
        False, [(M1, "escalated"), (M2, "blocked")], True, {"milestone_id": M2, "status": "blocked", "blocked_by": [M1]},
    )


def a_two_blocker_preflight(rig: Rig) -> BoardPreflight:
    nodes = {node.id: node for node in rig.board.roots(repo_dir=ROOT)}
    m1, m2, m3 = nodes[M1], nodes[M2], nodes[M3]
    return BoardPreflight(
        root=ROOT,
        base_branch="main",
        max_concurrent=1,
        levels=[[m1, m2], [m3]],
        milestones=[m1, m2, m3],
        prefixes={M1: board_prefix(901), M2: board_prefix(902), M3: board_prefix(903)},
        bases={M1: "main", M2: "main", M3: "main"},
        levels_payload=[{"level": 0, "milestones": [M1, M2]}, {"level": 1, "milestones": [M3]}],
    )


@pytest.mark.parametrize("second, called, third", [
    pytest.param({"done": True}, [M1, M2, M3], {"milestone_id": M3, "status": "done", "done": True}, id="both-done"),
    pytest.param({"escalated": True}, [M1, M2], {"milestone_id": M3, "status": "blocked", "blocked_by": [M2]},
                 id="one-unclean"),
])
def test_a_two_blocker_milestone(second, called, third):
    rig = a_board((901, ()), (902, ()), (903, (901, 902)))
    milestones = RecordingMilestones()
    milestones.answers = {M1: {"done": True}, M2: second, M3: {"done": True}}

    payload = rig.board_runs(milestones).engine(a_two_blocker_preflight(rig))

    assert (list(milestones.calls), payload["milestones"][2]) == (called, third)


def test_an_already_done_blocker_is_satisfied():
    rig = a_board((901, ()), (902, (901,)), done=(901,))
    milestones = RecordingMilestones(rig.milestone_runs().run_async)

    payload = run_board(rig, milestones)

    assert (payload["ok"], statuses(payload), milestones.calls[M2]["base_branch"]) == (True, [(M2, "done")], "main")


def test_the_payload_has_one_entry_per_milestone_in_level_order_and_no_board_run():
    rig = a_board((901, ()), (902, (901,)), (903, ()))

    payload = run_board(rig)

    assert (payload["levels"], statuses(payload)) == (
        [{"level": 0, "milestones": [M1, M3]}, {"level": 1, "milestones": [M2]}],
        [(M1, "done"), (M3, "done"), (M2, "done")],
    )
    assert sorted({run.id for run in rig.runs()}) == sorted(mint_run_id(each, NOW) for each in (M1, M2, M3))
    assert all(entry["run_id"] == mint_run_id(entry["milestone_id"], NOW) for entry in payload["milestones"])


def test_a_base_exception_from_one_milestone_ends_the_board_and_propagates():
    rig = a_board((901, ()), (902, ()))
    milestones = RecordingMilestones()
    killed = Killed()
    milestones.raises[M1] = killed
    milestones.waiting.add(M2)

    with pytest.raises(Killed) as caught:
        run_board(rig, milestones)

    assert (caught.value, sorted(milestones.calls), milestones.held.is_set()) == (killed, sorted([M1, M2]), False)


def test_engine_reads_nothing_from_the_board_again():
    rig = a_board((901, ()), (902, (901,)))
    pre = rig.board_preflights().preflight(root=ROOT, base_branch="main", branch_prefix_of=a_board_prefix)
    read = list(rig.board.board.calls)
    milestones = RecordingMilestones()
    milestones.answers = {M1: {"done": True}, M2: {"done": True}}

    payload = rig.board_runs(milestones).engine(pre)

    assert (payload["ok"], rig.board.board.calls, list(milestones.calls)) == (True, read, [M1, M2])


def test_engine_gives_the_payload_run_gives():
    first, second = a_board((901, ()), (902, (901,))), a_board((901, ()), (902, (901,)))

    through_run = run_board(first)
    pre = second.board_preflights().preflight(root=ROOT, base_branch="main", branch_prefix_of=a_board_prefix)
    through_engine = second.board_runs().engine(pre)

    assert (through_engine, through_engine["ok"]) == (through_run, True)
```

The board milestones are `901`, `902`, `903` (stories `51`, `52`, `53`); `a_bare_rig()`'s own milestone (`900`) has no
story, so it is never open and never runs. Each milestone of `a_board` runs for real through the rig
(`MilestoneRunService.run_async`) unless the test passes a `RecordingMilestones`.

- [ ] **Step 2: Run the tests to see them fail**

Run: `timeout 300 uv run pytest -q tests/modules/runs/application/services/test_board_run_service.py`
Expected: a collection error, `ImportError: cannot import name 'board_prefix' from 'tests.modules.runs.application.services.board_seeds'`.

- [ ] **Step 3: Add the board seeds**

In `tests/modules/runs/application/services/board_seeds.py`, directly before `def branch_of(board: FakeBoardPort, card_id: str) -> str:`, add:

```python
def seed_board_milestone(
    board: FakeBoardPort, n: int, story: int, *, blocked_by: Sequence[int] = (), status: str = "todo",
) -> str:
    milestone = board.add_card(
        f"Milestone {n}", card_id=a_plan_id(n), status=status, blocked_by=[a_plan_id(each) for each in blocked_by],
    )
    seed_story(board, milestone, story, subtasks=1, status="done" if is_finished(status) else "todo")
    return milestone


def board_prefix(n: int) -> str:
    return f"p{n:08x}"


def board_tip(board: FakeBoardPort, n: int, story: int) -> str:
    card = board.cards[a_plan_id(10 * story + 1)]
    return subtask_branch(board_prefix(n), SubtaskPlan(card.id, card.title, card.status))


```

(`Sequence`, `a_plan_id`, `is_finished`, `subtask_branch` and `SubtaskPlan` are already imported there.)

- [ ] **Step 4: Write the service**

Run `uv run xarch where unlit/modules/runs/application/services/board_run_service.py`, then create it:

```python
import asyncio
from collections.abc import Awaitable, Callable, Mapping, Sequence
from pathlib import Path
from typing import Any

from unlit.modules.runs.application.logic.milestone_status import milestone_status
from unlit.modules.runs.application.ports.graph_runner import GraphNode, GraphRunner
from unlit.modules.runs.application.services.board_preflight_service import BoardPreflightService
from unlit.modules.runs.domain.models import Launcher
from unlit.modules.runs.domain.preflight import BoardPreflight
from unlit.modules.runs.domain.published import CardNode

MilestoneRun = Callable[..., Awaitable[dict[str, Any]]]
"""Runs one fresh milestone in the caller's event loop and answers its report, awaited with the keyword arguments of
`MilestoneRunService.run_async` (`slots` included); production passes that very method."""


class BoardRunService:
    """One run of every open milestone on the board: the board preflight, then each open milestone run through
    `milestones` as one node of a graph run by `GraphRunner`, all their lanes sharing one slot budget. A board run has
    no run row of its own: each milestone keeps its own. Construction does nothing."""

    def __init__(self, preflight: BoardPreflightService, milestones: MilestoneRun, graph: GraphRunner) -> None:
        self._preflight = preflight
        self._milestones = milestones
        self._graph = graph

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
        """Run every open milestone of the board of the repository at `root`, and answer the board's payload.

        The board preflight runs first with `root`, `base_branch`, `branch_prefix_of` and `max_concurrent`; its
        refusals propagate unchanged and no milestone starts. Then it answers what `engine` answers for that preflight
        and the run arguments.
        """
        pre = self._preflight.preflight(
            root=root, base_branch=base_branch, branch_prefix_of=branch_prefix_of, max_concurrent=max_concurrent,
        )
        return self.engine(
            pre,
            commands=commands,
            allow_no_verification=allow_no_verification,
            launcher=launcher,
            isolation_warning=isolation_warning,
            harness_timeout=harness_timeout,
            harness_timeouts=harness_timeouts,
        )

    def engine(
        self,
        pre: BoardPreflight,
        *,
        commands: Sequence[str] = (),
        allow_no_verification: bool = False,
        launcher: Launcher | None = None,
        isolation_warning: str | None = None,
        harness_timeout: float | None = None,
        harness_timeouts: Mapping[str, float] | None = None,
    ) -> dict[str, Any]:
        """Run the open milestones `pre` approved, and answer `{"ok", "board": True, "levels", "milestones"}`.

        Nothing is read from the board, no prefix or base is derived and no claim is checked; `pre` is not changed.
        With no open milestone it answers `ok` true and no milestones, and starts no event loop. Otherwise one event
        loop runs one node per open milestone, in `pre.milestones` order, under one `asyncio.Semaphore(
        pre.max_concurrent)` that every milestone's lanes share. A milestone starts once every open milestone of its
        `blocked_by` has ended; a blocker that is not open is satisfied. With a blocker that did not end `done` it is
        not run and its entry is `{"milestone_id", "status": "blocked", "blocked_by": [those blockers, in order]}`.
        Otherwise it is awaited through `milestones` with its id, `root=pre.root`, its own base from `pre.bases` and
        prefix from `pre.prefixes`, the bound `pre.max_concurrent`, the shared semaphore as `slots`, and every run
        argument given; its entry is `{"milestone_id", "status": milestone_status(report), **report}`. A milestone
        that raises an `Exception`, a missing base or prefix included, is `{"milestone_id", "status": "escalated",
        "error": "<type name>: <message>"}`, its siblings undisturbed and its dependents blocked on it.

        `levels` is `pre.levels_payload`, `milestones` holds one entry per open milestone in `pre.milestones` order,
        and `ok` is true only when every entry is `done`. A `BaseException` from a milestone that is not an
        `Exception` ends the run: every other running milestone is cancelled and that exception propagates, with no
        answer.
        """
        if not pre.milestones:
            return {"ok": True, "board": True, "levels": pre.levels_payload, "milestones": []}
        given: dict[str, Any] = {
            "commands": commands,
            "allow_no_verification": allow_no_verification,
            "launcher": launcher,
            "isolation_warning": isolation_warning,
            "max_concurrent": pre.max_concurrent,
            "harness_timeout": harness_timeout,
            "harness_timeouts": harness_timeouts,
        }
        entries = asyncio.run(self._board(pre, given))
        milestones = [entries[card.id] for card in pre.milestones]
        return {
            "ok": all(entry["status"] == "done" for entry in milestones),
            "board": True,
            "levels": pre.levels_payload,
            "milestones": milestones,
        }

    async def _board(self, pre: BoardPreflight, given: dict[str, Any]) -> dict[str, dict[str, Any]]:
        slots = asyncio.Semaphore(pre.max_concurrent)
        open_ids = {card.id for card in pre.milestones}
        entries: dict[str, dict[str, Any]] = {}

        def node(card: CardNode) -> GraphNode:
            blockers = tuple(blocker for blocker in dict.fromkeys(card.blocked_by) if blocker in open_ids)

            async def work() -> str:
                unclean = [blocker for blocker in blockers if entries[blocker]["status"] != "done"]
                if unclean:
                    entries[card.id] = {"milestone_id": card.id, "status": "blocked", "blocked_by": unclean}
                else:
                    entries[card.id] = await self._dispatch(pre, card, given, slots)
                return card.id

            return GraphNode(id=card.id, blockers=blockers, work=work)

        await self._graph.run([node(card) for card in pre.milestones])
        return entries

    async def _dispatch(
        self, pre: BoardPreflight, card: CardNode, given: dict[str, Any], slots: asyncio.Semaphore,
    ) -> dict[str, Any]:
        try:
            report = await self._milestones(
                card.id,
                root=pre.root,
                base_branch=pre.bases[card.id],
                branch_prefix=pre.prefixes[card.id],
                slots=slots,
                **given,
            )
        except Exception as error:
            return {"milestone_id": card.id, "status": "escalated", "error": f"{type(error).__name__}: {error}"}
        return {"milestone_id": card.id, "status": milestone_status(report), **report}
```

- [ ] **Step 5: Extend the rig**

In `tests/modules/runs/application/services/story_rig.py`:

(a) after the line `from unlit.modules.runs.application.services.bases_service import BasesService` add:

```python
from unlit.modules.runs.application.services.board_preflight_service import BoardPreflightService
from unlit.modules.runs.application.services.board_run_service import BoardRunService, MilestoneRun
```

(b) in `class Rig`, directly before `def resume_milestone(self, run: Run, **overrides: Any) -> dict[str, Any]:`, add:

```python
    def board_preflights(self) -> BoardPreflightService:
        return BoardPreflightService(self.records, self.board, self.steps, self.clock)

    def board_runs(self, milestones: MilestoneRun | None = None) -> BoardRunService:
        run = self.milestone_runs().run_async if milestones is None else milestones
        return BoardRunService(self.board_preflights(), run, self.graph)

```

- [ ] **Step 6: Run the tests to see them pass**

Run: `timeout 300 uv run pytest -q tests/modules/runs/application/services/test_board_run_service.py`
Expected: every test passes, `test_a_base_exception_from_one_milestone_ends_the_board_and_propagates` included (it
returns at once: the port cancels the waiting milestone).

- [ ] **Step 7: Run the gates**

Run: `uv run ruff check && timeout 600 uv run xarch check --strict && timeout 900 uv run pytest -q`
Expected: all green.

- [ ] **Step 8: Commit**

```bash
git add unlit/modules/runs/application/services/board_run_service.py tests/modules/runs/application/services/test_board_run_service.py tests/modules/runs/application/services/board_seeds.py tests/modules/runs/application/services/story_rig.py
git commit -m "feat(runs): BoardRunService, every open milestone as one graph node on one shared semaphore"
```

---

### Task 4: The `Run` use case: contract and controller

**Files:**
- Create: `unlit/modules/runs/contract/commands.py`, `unlit/modules/runs/contract/results.py`
- Modify: `unlit/modules/runs/contract/__init__.py` (whole file)
- Modify: `unlit/modules/runs/application/controller.py` (today empty; whole file)
- Create: `tests/modules/runs/contract/__init__.py` (empty), `tests/modules/runs/contract/test_commands.py`, `tests/modules/runs/contract/test_results.py`
- Create: `tests/modules/runs/application/test_run.py`
- Modify: `tests/modules/runs/application/services/story_rig.py` (imports; two methods before `resume_milestone`; one function before `a_bare_rig`)
- Modify: `tests/modules/runs/application/services/test_card_run_service.py` (its `Rig.service` and imports)

**Interfaces:**
- Consumes: `CardRunService.run(card_id, *, root, branch_prefix, base_branch="master", commands, allow_no_verification, launcher, isolation_warning, harness_timeout, harness_timeouts)` (sync); `async StoryRunService.run(story, *, root, base_branch, branch_prefix, commands, allow_no_verification, launcher, isolation_warning, harness_timeout, harness_timeouts)`; `MilestoneRunService.run` (Task 1); `BoardRunService.run` (Task 3); the errors of `unlit/modules/runs/domain/errors.py`.
- Produces: `RunCard(card_id: str, branch_prefix: str)`, `RunStory(story: str, branch_prefix: str)`, `RunMilestone(milestone: str, branch_prefix: str, max_concurrent: int = 1)`, `RunBoard(branch_prefix_of: Callable[[CardNode], str], max_concurrent: int = 1)`, `StartRun(target, root: Path, base_branch: str, commands: tuple[str, ...] = (), allow_no_verification: bool = False, launcher: Launcher | None = None, isolation_warning: str | None = None, harness_timeout: float | None = None, harness_timeouts: Mapping[str, float] = {})`; `RunReported(report: dict[str, object])`, `StoryNotFound(message)`, `StoryBlocked(story_id, blockers: tuple[str, ...], message)`, `MilestoneNotFound(message)`, `SiblingsUnordered(message)`, `BlockerCycle(message)`, `MilestoneBlockers(message)`, `RunRefused(message)`, `ParentlessCard(message)`, `Claimed(key, run_id, message)`, `RunIsLive(run_id, message)`, `BoardFailed(message, error_type: str | None)`, `RecordsRefused(kind, message)`, `RepositoryBusy(repo, message)`, `WorkflowStepFailed(message)`, `WalkFailed(message)`, `CheckpointMismatched(message)`, `RunResult` (all from `unlit.modules.runs.contract`); `RunsController(card, story, milestone, board).run(cmd: StartRun) -> RunResult`. Rig: `Rig.drivers(run: Run) -> FakeSubtaskDriver`, `Rig.card_runs() -> CardRunService`, `card_run_service(records, board, drivers, outbox, clock) -> CardRunService` (module function).

- [ ] **Step 1: Write the failing contract tests**

Run `uv run xarch where tests/modules/runs/contract/test_commands.py` and `uv run xarch where unlit/modules/runs/contract/commands.py`. Create `tests/modules/runs/contract/__init__.py` empty (as `tests/modules/workflow/contract/__init__.py` is). Create `tests/modules/runs/contract/test_commands.py`:

```python
"""Contract: what a caller sends to start a run."""

import dataclasses
from pathlib import Path

import pytest

from unlit.modules.runs.contract import CardNode, RunBoard, RunCard, RunMilestone, RunStory, StartRun

FIELDS = ["target", "root", "base_branch", "commands", "allow_no_verification", "launcher", "isolation_warning",
          "harness_timeout", "harness_timeouts"]


def prefix_of(card: CardNode) -> str:
    return f"p-{card.id}"


def test_start_run_defaults_and_field_order():
    first, second = StartRun(RunCard("c1", "m1"), Path("/abs/repo"), "main"), StartRun(RunCard("c1", "m1"), Path("/abs/repo"), "main")

    assert [each.name for each in dataclasses.fields(StartRun)] == FIELDS
    assert (first.commands, first.allow_no_verification, first.launcher, first.isolation_warning, first.harness_timeout,
            first.harness_timeouts) == ((), False, None, None, None, {})
    assert first.harness_timeouts is not second.harness_timeouts


def test_the_bounded_targets_default_to_one_lane():
    assert (RunMilestone("m", "m1").max_concurrent, RunBoard(prefix_of).max_concurrent) == (1, 1)


@pytest.mark.parametrize("make", [
    pytest.param(lambda: RunCard("c1", "m1"), id="a card"),
    pytest.param(lambda: RunStory("Story 1", "m1"), id="a story"),
    pytest.param(lambda: RunMilestone("Milestone 3", "m3", 2), id="a milestone"),
    pytest.param(lambda: RunBoard(prefix_of, 2), id="the board"),
    pytest.param(lambda: StartRun(RunStory("s", "m1"), Path("/abs/repo"), "main", ("uv run pytest",), True, "bwrap",
                                  "bwrap is old", 600.0, {"review": 900.0}), id="a start with every value"),
])
def test_a_command_compares_by_value(make):
    assert make() == make()


def test_commands_differ_by_any_field():
    start = StartRun(RunCard("c1", "m1"), Path("/abs/repo"), "main")

    assert [
        RunCard("c1", "m1") != RunCard("c2", "m1"),
        RunCard("c1", "m1") != RunCard("c1", "m2"),
        RunStory("s", "m1") != RunStory("t", "m1"),
        RunMilestone("m", "m1") != RunMilestone("m", "m1", 2),
        RunBoard(prefix_of) != RunBoard(prefix_of, 2),
        start != dataclasses.replace(start, base_branch="trunk"),
        start != dataclasses.replace(start, commands=("uv run pytest",)),
        start != dataclasses.replace(start, harness_timeouts={"review": 900.0}),
    ] == [True] * 8
```

and `tests/modules/runs/contract/test_results.py`:

```python
"""Contract: what comes back from starting a run."""

import pytest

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
    RunIsLive,
    RunRefused,
    RunReported,
    SiblingsUnordered,
    StoryBlocked,
    StoryNotFound,
    WalkFailed,
    WorkflowStepFailed,
)


@pytest.mark.parametrize("make", [
    pytest.param(lambda: RunReported({"ok": False, "board": True, "levels": [], "milestones": []}), id="a report"),
    pytest.param(lambda: StoryNotFound("m"), id="an unknown story"),
    pytest.param(lambda: StoryBlocked("s1", ("s0",), "m"), id="a blocked story"),
    pytest.param(lambda: MilestoneNotFound("m"), id="an unknown milestone"),
    pytest.param(lambda: SiblingsUnordered("m"), id="unordered siblings"),
    pytest.param(lambda: BlockerCycle("m"), id="a blocker cycle"),
    pytest.param(lambda: MilestoneBlockers("m"), id="too many blockers"),
    pytest.param(lambda: RunRefused("m"), id="a refused input"),
    pytest.param(lambda: ParentlessCard("m"), id="a parentless card"),
    pytest.param(lambda: Claimed("card:c1", "r1", "m"), id="a claim"),
    pytest.param(lambda: RunIsLive("r1", "m"), id="a live run"),
    pytest.param(lambda: BoardFailed("m", "LockTimeoutError"), id="a board failure"),
    pytest.param(lambda: RecordsRefused("StoreBusyError", "m"), id="a refused store"),
    pytest.param(lambda: RepositoryBusy("/abs/repo", "m"), id="a busy repository"),
    pytest.param(lambda: WorkflowStepFailed("m"), id="a failed step"),
    pytest.param(lambda: WalkFailed("m"), id="a failed walk"),
    pytest.param(lambda: CheckpointMismatched("m"), id="a mismatched checkpoint"),
])
def test_run_result_variants_compare_by_value(make):
    assert make() == make()


def test_run_results_differ_by_any_field():
    assert [
        RunReported({"ok": True}) != RunReported({"ok": False}),
        StoryNotFound("a") != StoryNotFound("b"),
        StoryBlocked("s1", ("s0",), "m") != StoryBlocked("s2", ("s0",), "m"),
        StoryBlocked("s1", ("s0",), "m") != StoryBlocked("s1", ("s9",), "m"),
        StoryBlocked("s1", ("s0",), "m") != StoryBlocked("s1", ("s0",), "n"),
        MilestoneNotFound("a") != MilestoneNotFound("b"),
        SiblingsUnordered("a") != SiblingsUnordered("b"),
        BlockerCycle("a") != BlockerCycle("b"),
        MilestoneBlockers("a") != MilestoneBlockers("b"),
        RunRefused("a") != RunRefused("b"),
        ParentlessCard("a") != ParentlessCard("b"),
        Claimed("card:c1", "r1", "m") != Claimed("card:c2", "r1", "m"),
        Claimed("card:c1", "r1", "m") != Claimed("card:c1", "r2", "m"),
        Claimed("card:c1", "r1", "m") != Claimed("card:c1", "r1", "n"),
        RunIsLive("r1", "m") != RunIsLive("r2", "m"),
        RunIsLive("r1", "m") != RunIsLive("r1", "n"),
        BoardFailed("m", None) != BoardFailed("n", None),
        BoardFailed("m", None) != BoardFailed("m", "LockTimeoutError"),
        RecordsRefused("StoreBusyError", "m") != RecordsRefused("NoRunOpenError", "m"),
        RecordsRefused("StoreBusyError", "m") != RecordsRefused("StoreBusyError", "n"),
        RepositoryBusy("/a", "m") != RepositoryBusy("/b", "m"),
        RepositoryBusy("/a", "m") != RepositoryBusy("/a", "n"),
        WorkflowStepFailed("a") != WorkflowStepFailed("b"),
        WalkFailed("a") != WalkFailed("b"),
        CheckpointMismatched("a") != CheckpointMismatched("b"),
    ] == [True] * 25
```

- [ ] **Step 2: Run them to see them fail**

Run: `timeout 300 uv run pytest -q tests/modules/runs/contract`
Expected: collection errors, `ImportError: cannot import name 'RunBoard' from 'unlit.modules.runs.contract'` (and `'BlockerCycle'` for the results).

- [ ] **Step 3: Write the contract**

Create `unlit/modules/runs/contract/commands.py`:

```python
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from pathlib import Path

from unlit.modules.runs.domain.published import CardNode, Launcher


@dataclass(frozen=True)
class RunCard:
    """Run the one card `card_id`, a subtask of a story, on a task branch under `branch_prefix`."""

    card_id: str
    branch_prefix: str


@dataclass(frozen=True)
class RunStory:
    """Run every remaining subtask of the one story `story` names (an id, a title or a part of one), on branches under
    `branch_prefix`, one lane at a time and with no Integrate."""

    story: str
    branch_prefix: str


@dataclass(frozen=True)
class RunMilestone:
    """Run every remaining subtask of the one milestone `milestone` names (an id, a title or a part of one), on
    branches under `branch_prefix`, at most `max_concurrent` stories at once, then integrate it."""

    milestone: str
    branch_prefix: str
    max_concurrent: int = 1


@dataclass(frozen=True)
class RunBoard:
    """Run every open milestone on the board, each on the branch prefix `branch_prefix_of` gives its card, all of them
    sharing at most `max_concurrent` lanes at once."""

    branch_prefix_of: Callable[[CardNode], str]
    max_concurrent: int = 1


@dataclass(frozen=True)
class StartRun:
    """Start one fresh run of the target's kind in the repository at `root`, an absolute path, from `base_branch`.

    Every value is already resolved: nothing is read from a profile and no default is derived. `commands` is the
    verification suite and `allow_no_verification` lets an empty suite pass; `launcher` contains each agent (`direct`
    when `None`), `isolation_warning` says why it is weaker than asked, or is `None`; `harness_timeout` is the default
    attempt timeout in seconds, or `None`, and `harness_timeouts` its overrides per phase name. Each command has its own
    `harness_timeouts`.
    """

    target: RunCard | RunStory | RunMilestone | RunBoard
    root: Path
    base_branch: str
    commands: tuple[str, ...] = ()
    allow_no_verification: bool = False
    launcher: Launcher | None = None
    isolation_warning: str | None = None
    harness_timeout: float | None = None
    harness_timeouts: Mapping[str, float] = field(default_factory=dict)
```

Create `unlit/modules/runs/contract/results.py`:

```python
from dataclasses import dataclass


@dataclass(frozen=True)
class RunReported:
    """The run ended and `report` is its report, whatever its end: a card run's payload, a story or milestone run's
    report, or a board run's payload, `ok` false included."""

    report: dict[str, object]


@dataclass(frozen=True)
class StoryNotFound:
    """No story card, or more than one, matches what was asked, or the card it names is not a story; nothing ran."""

    message: str


@dataclass(frozen=True)
class StoryBlocked:
    """The story `story_id` has a direct blocker that is still open, the ids in `blockers`; nothing ran."""

    story_id: str
    blockers: tuple[str, ...]
    message: str


@dataclass(frozen=True)
class MilestoneNotFound:
    """No root card, or more than one, matches the milestone asked for; nothing ran."""

    message: str


@dataclass(frozen=True)
class SiblingsUnordered:
    """Some sibling cards could not be ordered: their `blocked_by` edges form a cycle; nothing ran."""

    message: str


@dataclass(frozen=True)
class BlockerCycle:
    """The `blocked_by` edges among the stories, or among the milestones, form a cycle; nothing ran."""

    message: str


@dataclass(frozen=True)
class MilestoneBlockers:
    """A milestone would stack on two or more blockers at once; nothing ran."""

    message: str


@dataclass(frozen=True)
class RunRefused:
    """An input was refused before anything ran: a bad bound, a missing or relative input, a blank or shared prefix, or
    a refused step input; `message` says which and why."""

    message: str


@dataclass(frozen=True)
class ParentlessCard:
    """The card asked for has no parent card, so it cannot be run alone; nothing ran."""

    message: str


@dataclass(frozen=True)
class Claimed:
    """A card or branch the run needs, the claim `key`, is held by the live run `run_id`; nothing ran."""

    key: str
    run_id: str
    message: str


@dataclass(frozen=True)
class RunIsLive:
    """The run `run_id` is still driven by another live process; nothing ran."""

    run_id: str
    message: str


@dataclass(frozen=True)
class BoardFailed:
    """A board operation failed; `error_type` names the board's kind of failure, or is `None`."""

    message: str
    error_type: str | None


@dataclass(frozen=True)
class RecordsRefused:
    """The run store refused a write or a read; `kind` is the refusal's name as the store reports it."""

    kind: str
    message: str


@dataclass(frozen=True)
class RepositoryBusy:
    """The repository's git lock was not obtained within its wait; `repo` is the repository as the lock was asked for
    it."""

    repo: str
    message: str


@dataclass(frozen=True)
class WorkflowStepFailed:
    """A workflow step failed: git failed or a verification command could not start."""

    message: str


@dataclass(frozen=True)
class WalkFailed:
    """The workflow refused a walk, or a journal write of the walk gave up."""

    message: str


@dataclass(frozen=True)
class CheckpointMismatched:
    """A checkpoint to continue was saved under another digest of its workflow."""

    message: str


RunResult = (
    RunReported
    | StoryNotFound
    | StoryBlocked
    | MilestoneNotFound
    | SiblingsUnordered
    | BlockerCycle
    | MilestoneBlockers
    | RunRefused
    | ParentlessCard
    | Claimed
    | RunIsLive
    | BoardFailed
    | RecordsRefused
    | RepositoryBusy
    | WorkflowStepFailed
    | WalkFailed
    | CheckpointMismatched
)
"""What starting a run answers: `RunReported` with the run's report, or the one variant naming why it stopped short."""
```

Replace the whole of `unlit/modules/runs/contract/__init__.py` with:

```python
from unlit.modules.runs.contract.commands import RunBoard, RunCard, RunMilestone, RunStory, StartRun
from unlit.modules.runs.contract.results import (
    BlockerCycle,
    BoardFailed,
    CheckpointMismatched,
    Claimed,
    MilestoneBlockers,
    MilestoneNotFound,
    ParentlessCard,
    RecordsRefused,
    RepositoryBusy,
    RunIsLive,
    RunRefused,
    RunReported,
    RunResult,
    SiblingsUnordered,
    StoryBlocked,
    StoryNotFound,
    WalkFailed,
    WorkflowStepFailed,
)
from unlit.modules.runs.domain.published import (
    Attempt,
    Card,
    CardNode,
    Dispatch,
    HarnessAssignment,
    Launcher,
    PhaseRun,
    Run,
    RunConfig,
    Status,
    StoryRun,
    SubtaskRun,
)

__all__ = [
    "Attempt",
    "BlockerCycle",
    "BoardFailed",
    "Card",
    "CardNode",
    "CheckpointMismatched",
    "Claimed",
    "Dispatch",
    "HarnessAssignment",
    "Launcher",
    "MilestoneBlockers",
    "MilestoneNotFound",
    "ParentlessCard",
    "PhaseRun",
    "RecordsRefused",
    "RepositoryBusy",
    "Run",
    "RunBoard",
    "RunCard",
    "RunConfig",
    "RunIsLive",
    "RunMilestone",
    "RunRefused",
    "RunReported",
    "RunResult",
    "RunStory",
    "SiblingsUnordered",
    "StartRun",
    "Status",
    "StoryBlocked",
    "StoryNotFound",
    "StoryRun",
    "SubtaskRun",
    "WalkFailed",
    "WorkflowStepFailed",
]
```

Run: `timeout 300 uv run pytest -q tests/modules/runs/contract`
Expected: every test passes. (`xarch check --strict` now reports `scenario-coverage` for `RunResult`; Step 8 clears it.)

- [ ] **Step 4: Write the failing use-case test**

Run `uv run xarch where tests/modules/runs/application/test_run.py`, then create it:

```python
"""Integration: one fresh run of a card, a story, a milestone or the board, answered as a result through the
controller."""

from datetime import timedelta
from pathlib import Path

import pytest

from tests.modules.runs.application.services.board_seeds import (
    MILESTONE,
    MILESTONE_TITLE,
    PREFIX,
    board_prefix,
    board_tip,
    seed_board_milestone,
    seed_story,
)
from tests.modules.runs.application.services.story_rig import (
    A1,
    A1_BRANCH,
    A2,
    A2_BRANCH,
    CLEAN_MERGE,
    MILESTONE_CLEAN,
    MILESTONE_RUN_ID,
    NOW,
    ROOT,
    RUN_ID,
    A,
    Rig,
    a_bare_rig,
    a_milestone_rig,
    a_rig,
)
from tests.modules.runs.builders import a_board_prefix, a_plan_id
from tests.modules.runs.graph_works import Killed
from unlit.modules.runs.application.controller import RunsController
from unlit.modules.runs.application.logic.integration_order import integration_branch
from unlit.modules.runs.application.logic.run_id import mint_run_id
from unlit.modules.runs.application.logic.worktree_path import worktree_for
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
    RunBoard,
    RunCard,
    RunIsLive,
    RunMilestone,
    RunRefused,
    RunReported,
    RunStory,
    SiblingsUnordered,
    StartRun,
    StoryBlocked,
    StoryNotFound,
    WalkFailed,
    WorkflowStepFailed,
)
from unlit.modules.runs.domain.claims import ClaimHolder, LeaseHolder
from unlit.modules.runs.domain.errors import (
    CheckpointMismatchError,
    RecordsRefusedError,
    RepositoryBusyError,
    SubtaskWalkError,
    WorkflowStepError,
)
from unlit.modules.runs.domain.steps import SubtaskDrive, TipMerge

C, D = a_plan_id(3), a_plan_id(4)
M1, M2, M3 = a_plan_id(901), a_plan_id(902), a_plan_id(903)
S1 = a_plan_id(511)
OTHER_RUN = "20260930T075900Z-0000beef"
BEAT = NOW - timedelta(seconds=12.9)
CONFLICT = TipMerge(conflict=True, already_merged=False, files=("src/app.py",))
CARD_RUN_ID = mint_run_id(A1, NOW)
M1_RUN_ID = mint_run_id(M1, NOW)
M1_INTEGRATION = integration_branch(board_prefix(901))
NOTHING_OPEN = {"ok": True, "board": True, "levels": [], "milestones": []}
CARD_DONE = {
    "run_id": CARD_RUN_ID,
    "card_id": A1,
    "story_id": A,
    "branch": A1_BRANCH,
    "base_branch": "main",
    "worktree": str(worktree_for(ROOT, A1_BRANCH)),
    "status": "done",
    "failed_phase": None,
    "detail": None,
    "skipped": [],
    "warnings": [],
}
STORY_DONE = {
    "done": True,
    "run_id": RUN_ID,
    "levels": [{"level": 0, "stories": [A]}],
    "completed": [A1, A2],
    "tips": [{"story": A, "tip": A2_BRANCH}],
    "warnings": [],
}


def a_one_milestone_board() -> Rig:
    rig = a_bare_rig()
    seed_board_milestone(rig.board.board, 901, 51)
    rig.steps.merges[board_tip(rig.board.board, 901, 51)] = CLEAN_MERGE
    return rig


def board_done(rig: Rig) -> dict[str, object]:
    tip = board_tip(rig.board.board, 901, 51)
    report = {
        "done": True,
        "run_id": M1_RUN_ID,
        "levels": [{"level": 0, "stories": [a_plan_id(51)]}],
        "completed": [S1],
        "tips": [{"story": a_plan_id(51), "tip": tip}],
        "warnings": [],
        "integrated": {
            "branch": M1_INTEGRATION, "worktree": str(worktree_for(ROOT, M1_INTEGRATION)), "merged": [a_plan_id(51)],
            "resolved": [],
        },
    }
    return {
        "ok": True,
        "board": True,
        "levels": [{"level": 0, "milestones": [M1]}],
        "milestones": [{"milestone_id": M1, "status": "done", **report}],
    }


def a_blocked_story() -> Rig:
    rig = a_rig()
    seed_story(rig.board.board, MILESTONE, 3, subtasks=1, blocked_by=[A])
    return rig


def a_sibling_cycle() -> Rig:
    rig = a_milestone_rig()
    seed_story(rig.board.board, MILESTONE, 3, subtasks=1, blocked_by=[D])
    seed_story(rig.board.board, MILESTONE, 4, subtasks=1, blocked_by=[C])
    return rig


def a_milestone_cycle() -> Rig:
    rig = a_bare_rig()
    seed_board_milestone(rig.board.board, 901, 51, blocked_by=(902,))
    seed_board_milestone(rig.board.board, 902, 52, blocked_by=(901,))
    return rig


def two_open_blockers() -> Rig:
    rig = a_bare_rig()
    seed_board_milestone(rig.board.board, 901, 51)
    seed_board_milestone(rig.board.board, 902, 52)
    seed_board_milestone(rig.board.board, 903, 53, blocked_by=(901, 902))
    return rig


def a_claimed_milestone() -> Rig:
    rig = a_milestone_rig()
    rig.records.claims = (ClaimHolder(key=f"card:{MILESTONE}", run_id=OTHER_RUN, pid=4242, host="box", heartbeat_at=BEAT),)
    return rig


def a_live_milestone_run() -> Rig:
    rig = a_milestone_rig()
    rig.records.refusal = LeaseHolder(run_id=MILESTONE_RUN_ID, pid=4242, host="box", heartbeat_at=BEAT)
    return rig


def a_board_that_is_down() -> Rig:
    rig = a_milestone_rig()
    rig.board.down = True
    return rig


def a_busy_store() -> Rig:
    rig = a_milestone_rig()
    rig.outbox.errors["pending_comments"] = [RecordsRefusedError("StoreBusyError", "the store is busy")]
    return rig


def a_busy_repository() -> Rig:
    rig = a_milestone_rig()
    rig.steps.refreshed = RepositoryBusyError(str(ROOT), f"the git lock of {ROOT} is held by another holder")
    return rig


def a_failed_fetch() -> Rig:
    rig = a_milestone_rig()
    rig.steps.refreshed = WorkflowStepError("fatal: could not fetch origin")
    return rig


def an_integrate_walk_ending(error: Exception) -> Rig:
    rig = a_milestone_rig()
    rig.steps.merges[A2_BRANCH] = CONFLICT
    rig.integrate_ends.append(error)
    return rig


def controller(rig: Rig) -> RunsController:
    return RunsController(
        rig.card_runs(), StoryRunService(rig.preflights(), rig.engine()), rig.milestone_runs(), rig.board_runs(),
    )


def start(target: RunCard | RunStory | RunMilestone | RunBoard, **changes: object) -> StartRun:
    given: dict[str, object] = {"root": ROOT, "base_branch": "main"}
    given.update(changes)
    return StartRun(target, **given)


MILESTONE_RUN = RunMilestone(MILESTONE, PREFIX)
STORY_3_BLOCKED = f'story "Story 3" ({C}) is blocked by "Story 1" ({A}) — run them first, or run the milestone'
CLAIMED = (
    f"card {MILESTONE} is being driven by run {OTHER_RUN} (pid 4242 on box, heartbeat 12s ago); wait for it, or"
    f" `unlit pause {OTHER_RUN}`"
)
LIVE = (
    f"run {MILESTONE_RUN_ID} is still running in pid 4242 on box (heartbeat 12s ago); wait for it to exit, or"
    f" `unlit status {MILESTONE_RUN_ID}`"
)
TWO_BLOCKERS = (
    f"milestone {M3} is blocked by 2 milestones that are not landed ({M1}, {M2}); a milestone stacks on at most one:"
    " chain them (A <- B <- C)"
)
PARENTLESS = (
    f"card {MILESTONE} ({MILESTONE_TITLE!r}) has no parent card; `run --card` drives a subtask of a story, and the story"
    " is what every run record is keyed by"
)

RUN = [
    pytest.param(a_rig, start(RunCard(A1, PREFIX)), RunReported(CARD_DONE), id="a clean card run is reported"),
    pytest.param(a_rig, start(RunStory(A, PREFIX)), RunReported(STORY_DONE), id="a clean story run is reported"),
    pytest.param(a_milestone_rig, start(MILESTONE_RUN), RunReported(MILESTONE_CLEAN),
                 id="a clean milestone run is reported"),
    pytest.param(a_bare_rig, start(RunBoard(a_board_prefix)), RunReported(NOTHING_OPEN),
                 id="a board with nothing open is reported"),
    pytest.param(a_one_milestone_board, start(RunBoard(a_board_prefix)), RunReported(board_done(a_one_milestone_board())),
                 id="a board run with one milestone done is reported"),
    pytest.param(a_rig, start(RunStory("no such story", PREFIX)),
                 StoryNotFound('no story card matching "no such story" — stories are: Story 1, Story 2'),
                 id="an unknown story"),
    pytest.param(a_blocked_story, start(RunStory(C, PREFIX)), StoryBlocked(C, (A,), STORY_3_BLOCKED),
                 id="a story behind an open blocker"),
    pytest.param(a_rig, start(RunMilestone("no such milestone", PREFIX)),
                 MilestoneNotFound(f'no milestone card matching "no such milestone" — root cards are: {MILESTONE_TITLE}'),
                 id="an unknown milestone"),
    pytest.param(a_sibling_cycle, start(MILESTONE_RUN),
                 SiblingsUnordered(f"census: 2 card(s) could not be ordered — cyclic blocked_by among siblings: {C}, {D}"),
                 id="stories that block each other"),
    pytest.param(a_milestone_cycle, start(RunBoard(a_board_prefix)),
                 BlockerCycle(f"dag: dependency cycle among milestones #{M1}, #{M2}"),
                 id="milestones that block each other"),
    pytest.param(two_open_blockers, start(RunBoard(a_board_prefix)), MilestoneBlockers(TWO_BLOCKERS),
                 id="a milestone behind two open milestones"),
    pytest.param(a_milestone_rig, start(RunMilestone(MILESTONE, PREFIX, max_concurrent=0)),
                 RunRefused("max_concurrent must be at least 1, got 0"), id="milestone-bound-zero"),
    pytest.param(a_bare_rig, start(RunBoard(a_board_prefix), base_branch=""),
                 RunRefused("a board run needs a base branch"), id="board-blank-base"),
    pytest.param(a_rig, start(RunCard(A1, PREFIX), root=Path("repo")),
                 RunRefused("preflight needs an absolute root, got PosixPath('repo')"), id="relative-root"),
    pytest.param(a_rig, start(RunCard(MILESTONE, PREFIX)), ParentlessCard(PARENTLESS), id="a card with no parent"),
    pytest.param(a_claimed_milestone, start(MILESTONE_RUN), Claimed(f"card:{MILESTONE}", OTHER_RUN, CLAIMED),
                 id="a milestone another run claims"),
    pytest.param(a_live_milestone_run, start(MILESTONE_RUN), RunIsLive(MILESTONE_RUN_ID, LIVE),
                 id="a run another live process holds"),
    pytest.param(a_board_that_is_down, start(MILESTONE_RUN), BoardFailed("the board is down", None),
                 id="a board that is down"),
    pytest.param(a_busy_store, start(MILESTONE_RUN),
                 RecordsRefused("StoreBusyError", "StoreBusyError: the store is busy"), id="a busy run store"),
    pytest.param(a_busy_repository, start(MILESTONE_RUN),
                 RepositoryBusy(str(ROOT), f"the git lock of {ROOT} is held by another holder"),
                 id="a busy repository"),
    pytest.param(a_failed_fetch, start(MILESTONE_RUN), WorkflowStepFailed("fatal: could not fetch origin"),
                 id="a failed fetch"),
    pytest.param(lambda: an_integrate_walk_ending(SubtaskWalkError("the workflow refused the walk")),
                 start(MILESTONE_RUN), WalkFailed("the workflow refused the walk"), id="a refused integrate walk"),
    pytest.param(lambda: an_integrate_walk_ending(CheckpointMismatchError("saved under another digest")),
                 start(MILESTONE_RUN), CheckpointMismatched("saved under another digest"),
                 id="a mismatched integrate checkpoint"),
]


@pytest.mark.parametrize("given, when, then", RUN)
def test_run(given, when, then):
    assert controller(given()).run(when) == then


def test_a_base_exception_propagates_from_run():
    rig = a_milestone_rig()
    killed = Killed()
    rig.driver.drives[A1] = killed

    with pytest.raises(Killed) as caught:
        controller(rig).run(start(MILESTONE_RUN))

    assert caught.value is killed


def test_a_board_run_with_a_failed_milestone_is_still_reported():
    rig = a_one_milestone_board()
    rig.driver.drives[S1] = SubtaskDrive("escalated", "review", "gave up")

    answer = controller(rig).run(start(RunBoard(a_board_prefix)))

    assert (type(answer), answer.report["ok"], answer.report["milestones"][0]["status"]) == (
        RunReported, False, "escalated",
    )
```

Every row arranges a fresh rig (`given` builds and answers it), sends one `StartRun` and compares the whole result.
The messages are the services' own; each was read off the error class or the rule that raises it.

- [ ] **Step 5: Run it to see it fail**

Run: `timeout 300 uv run pytest -q tests/modules/runs/application/test_run.py`
Expected: a collection error, `ImportError: cannot import name 'RunsController' from 'unlit.modules.runs.application.controller'`.

- [ ] **Step 6: Give the rig the card run, and point the card test at it**

In `tests/modules/runs/application/services/story_rig.py`:

(a) after the line `from unlit.modules.runs.application.services.bases_service import BasesService` and the two board imports of Task 3, directly before `from unlit.modules.runs.application.services.comment_outbox_service import CommentOutboxService`, add:

```python
from unlit.modules.runs.application.services.card_preflight_service import CardPreflightService
from unlit.modules.runs.application.services.card_run_service import CardRunService, DriverFactory
```

(b) in `class Rig`, directly before `def resume_milestone(self, run: Run, **overrides: Any) -> dict[str, Any]:`, add:

```python
    def drivers(self, run: Run) -> FakeSubtaskDriver:
        self.journal.append(("drivers", run.id))
        return self.driver

    def card_runs(self) -> CardRunService:
        return card_run_service(self.records, self.board, self.drivers, self.outbox, self.clock)

```

(c) directly before `def a_bare_rig() -> Rig:`, add:

```python
def card_run_service(
    records: FakeRunRecords, board: FakeRunsBoard, drivers: DriverFactory, outbox: FakeOutboxRecords, clock: FakeClock,
) -> CardRunService:
    return CardRunService(
        CardPreflightService(records, board, clock), records, drivers, CommentOutboxService(outbox, board, clock), clock,
    )


```

In `tests/modules/runs/application/services/test_card_run_service.py`:

(a) replace the body of `Rig.service`:

```python
        return CardRunService(
            CardPreflightService(self.records, self.board, self.clock),
            self.records,
            self.drivers,
            CommentOutboxService(self.outbox, self.board, self.clock),
            self.clock,
        )
```

with:

```python
        return card_run_service(self.records, self.board, self.drivers, self.outbox, self.clock)
```

(b) add `from tests.modules.runs.application.services.story_rig import card_run_service` directly before
`from tests.modules.runs.builders import a_plan_id`, and delete the two imports it no longer uses:
`from unlit.modules.runs.application.services.card_preflight_service import CardPreflightService` and
`from unlit.modules.runs.application.services.comment_outbox_service import CommentOutboxService`.

Run: `timeout 300 uv run pytest -q tests/modules/runs/application/services/test_card_run_service.py`
Expected: every test passes, unchanged.

- [ ] **Step 7: Write the controller**

Run `uv run xarch where unlit/modules/runs/application/controller.py`, then replace the (empty) file with:

```python
import asyncio
from typing import Any

from unlit.modules.runs.application.services.board_run_service import BoardRunService
from unlit.modules.runs.application.services.card_run_service import CardRunService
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
    ) -> None:
        self._card = card
        self._story = story
        self._milestone = milestone
        self._board = board

    def run(self, cmd: StartRun) -> RunResult:
        """Run `cmd`'s target once, fresh, to its end, and answer `RunReported` with its report, or the variant naming
        why it stopped short.

        A card, a milestone and a board run start no event loop of their own before their arguments are checked; a
        story run is driven in one event loop of its own, so calling `run` with a story target inside a running loop
        raises `RuntimeError`. Every refusal and what is written are the run's: each `runs` error a fresh run can raise
        becomes its variant, its message `str(error)`; any other exception, and every `BaseException` that is not an
        `Exception`, propagates unchanged.
        """
        try:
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
        given: dict[str, Any] = {
            "root": cmd.root,
            "base_branch": cmd.base_branch,
            "commands": cmd.commands,
            "allow_no_verification": cmd.allow_no_verification,
            "launcher": cmd.launcher,
            "isolation_warning": cmd.isolation_warning,
            "harness_timeout": cmd.harness_timeout,
            "harness_timeouts": cmd.harness_timeouts,
        }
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
```

The `except` order is the contract: the six `ValueError` subclasses before `ValueError`, `RepositoryBusyError` before
`WorkflowStepError`. `ClaimedError`, `RunIsLiveError`, `BoardError` and the rest are unrelated `RuntimeError`s, so
their order among themselves does not matter, but keep it as written.

- [ ] **Step 8: Run the tests to see them pass**

Run: `timeout 300 uv run pytest -q tests/modules/runs/application/test_run.py tests/modules/runs/contract`
Expected: every test passes.

- [ ] **Step 9: Run the gates**

Run: `uv run ruff check && timeout 600 uv run xarch check --strict && timeout 900 uv run pytest -q`
Expected: all green; `xarch` no longer reports `scenario-coverage` or a weak `controller.py`.

- [ ] **Step 10: Commit**

```bash
git add unlit/modules/runs/contract/commands.py unlit/modules/runs/contract/results.py unlit/modules/runs/contract/__init__.py unlit/modules/runs/application/controller.py tests/modules/runs/contract/__init__.py tests/modules/runs/contract/test_commands.py tests/modules/runs/contract/test_results.py tests/modules/runs/application/test_run.py tests/modules/runs/application/services/story_rig.py tests/modules/runs/application/services/test_card_run_service.py
git commit -m "feat(runs): the Run use case, StartRun answered as a RunResult through RunsController.run"
```

---

### Task 5: The test map

**Files:**
- Modify: `docs/project/engine-test-map/test_orchestrate.md`
- Modify: `docs/project/engine-test-map/README.md`

**Interfaces:**
- Consumes: the test names of Tasks 1-4 (`MN`, `BR`, `RN`, the contract tests), and the existing `ME`, `LS`, `BO`, `YR` tests named below.
- Produces: no code. The three meta-tests of `tests/architecture/` hold the result.

- [ ] **Step 1: Rewrite the card's `left` rows**

Every row of `## Tests` that today reads `| left | — | card 03.5.6.4: ...` (79 rows) is rewritten from this table, keyed by
the `am` line number. Three stay `left`, each naming the card that closes it. Run from the repository root:

```bash
python3 - <<'PYEOF'
from pathlib import Path

MAP = Path("docs/project/engine-test-map/test_orchestrate.md")
ROWS = {
    1517: ("reshaped", "`MN::test_a_clean_milestone_run_drives_in_order_integrates_and_reports`", "each drive's base is the subtask before it; Integrate before the `done` row"),
    1626: ("reshaped", "`MN::test_a_done_subtask_is_skipped_but_anchors_the_next_and_a_done_story_roots_its_dependent`", "with `t:1644` in one test"),
    1644: ("reshaped", "`MN::test_a_done_subtask_is_skipped_but_anchors_the_next_and_a_done_story_roots_its_dependent`", "with `t:1626` in one test"),
    1665: ("reshaped", "`MN::test_every_drives_warnings_reach_the_report_in_census_order`", "the second story finishes first, gated on a `threading.Event`"),
    1676: ("left", "—", "card `67fd98f3`: the drivers are the composition root's `SuperviseFactory`, never read at call time (Finding 43)"),
    1703: ("left", "—", "card `67fd98f3`: Integrate's walker is the composition root's `IntegrationFactory` (Finding 43)"),
    1747: ("reshaped", "`MN::test_an_integrate_escalation_is_recorded_reported_and_commented`, `ME::test_an_integrate_escalation_records_escalated_and_reports_its_payload`", "row `conflict`"),
    1782: ("moved", "`MN::test_an_integrate_that_raises_propagates_and_the_run_is_never_done`", ""),
    1799: ("reshaped", "`MN::test_a_clean_milestone_run_drives_in_order_integrates_and_reports`", "the journal: `merge_tip`, `verify_suite`, then `record_run(done)`"),
    1837: ("reshaped", "`MN::test_an_integrate_escalation_is_recorded_reported_and_commented`", "the branch left in git is the replay's; here the run row ends `escalated`"),
    1887: ("moved", "`MN::test_a_milestone_with_nothing_left_records_done_and_still_integrates`", ""),
    1925: ("moved", "`MN::test_a_relaunch_after_an_integrate_escalation_retries_integrate`", ""),
    1973: ("reshaped", "`MN::test_relaunching_an_integrated_milestone_integrates_again_from_its_tip`", "the integration tip in git is the replay's; here both runs merge every tip into one integration branch"),
    2007: ("moved", "`MN::test_a_milestone_with_nothing_left_records_done_and_still_integrates`", ""),
    2035: ("reshaped", "`MN::test_an_escalation_stops_the_run_and_reports_its_level`", "row `first-level`"),
    2073: ("reshaped", "`MN::test_an_escalation_stops_the_run_and_reports_its_level`", "row `later-level`"),
    2360: ("reshaped", "`MN::test_a_fresh_run_with_bad_arguments_is_refused_before_anything`", "rows `bound-zero`, `bound-negative`"),
    2374: ("reshaped", "`MN::test_every_run_input_reaches_the_recorded_run`, `MN::test_the_lanes_share_the_callers_slots`", "row `bound`; the bound is recorded when `slots` is given too"),
    2384: ("reshaped", "`MN::test_a_clean_milestone_run_drives_in_order_integrates_and_reports`", "both run rows carry the milestone's full id"),
    2658: ("reshaped", "`MN::test_the_lanes_share_the_callers_slots`", "`run_async` takes `run`'s parameters plus `slots`"),
    2675: ("moved", "`MN::test_bad_arguments_are_refused_inside_a_running_loop_without_starting_one`", ""),
    2701: ("reshaped", "`MN::test_the_lanes_share_the_callers_slots`", "each drive sees the caller's semaphore held"),
    2913: ("moved", "`MN::test_two_escalations_in_one_tick_give_one_primary`", "the two drives meet on a `threading.Barrier(2)`"),
    3195: ("reshaped", "`MN::test_every_drives_warnings_reach_the_report_in_census_order`", "`completed` too"),
    3442: ("reshaped", "`MN::test_a_clean_milestone_run_drives_in_order_integrates_and_reports`", "`levels` in the whole report"),
    4133: ("moved", "`MN::test_a_lane_that_escalates_after_building_its_base_still_lists_it`", ""),
    4150: ("reshaped", "`MN::test_an_integrate_escalation_is_recorded_reported_and_commented`", "both rows keep `bases`"),
    4982: ("moved", "`MN::test_a_resume_reuses_the_recorded_settings_and_hands_each_open_checkpoint_on`", ""),
    5101: ("reshaped", "`MN::test_a_resume_reuses_the_interrupted_runs_merged_base`", "the commits left unmoved are the replay's; here only `c1` is driven, on the base, and the base is cut again from the same tip"),
    5134: ("reshaped", "`MN::test_a_card_finished_by_hand_since_the_interrupt_is_neither_checked_nor_driven`", "the card is finished on the fake board"),
    5154: ("moved", "`MN::test_a_resume_after_an_integrate_escalation_retries_integrate`", "the finished cards are marked on the fake board, as the lanes' rollup would"),
    5177: ("reshaped", "`MN::test_every_resumed_report_says_resumed`", "row `escalated`"),
    5190: ("reshaped", "`MN::test_a_fresh_run_with_bad_arguments_is_refused_before_anything`", "row `no-prefix`"),
    5256: ("reshaped", "`MN::test_a_clean_milestone_run_drives_in_order_integrates_and_reports`", "a run with no control request is the clean run"),
    5299: ("moved", "`MN::test_a_lane_crash_after_a_pause_propagates_releases_and_records_neither`", ""),
    5345: ("moved", "`MN::test_resuming_a_run_recorded_before_milestone_id_stamps_it`", ""),
    5368: ("left", "—", "card `67fd98f3`: the token filter is the `controlled_async` adapter's over `runstore` (Finding 41)"),
    5399: ("reshaped", "`MN::test_a_pause_or_cancel_ends_the_run_before_integrate`", "row `pause`"),
    5436: ("reshaped", "`MN::test_a_pause_or_cancel_ends_the_run_before_integrate`", "row `pause-after-last-lane`"),
    5512: ("reshaped", "`MN::test_a_pause_or_cancel_ends_the_run_before_integrate`", "row `cancel`"),
    5559: ("reshaped", "`MN::test_a_pause_or_cancel_ends_the_run_before_integrate`", "row `cancel`: the run rows are exactly `started`, `canceled`"),
    5577: ("reshaped", "`MN::test_a_pause_or_cancel_ends_the_run_before_integrate`", "row `cancel-after-pause`"),
    5603: ("reshaped", "`MN::test_a_pause_or_cancel_ends_the_run_before_integrate`", "row `escalation-under-pause`"),
    5648: ("reshaped", "`MN::test_a_pause_or_cancel_ends_the_run_before_integrate`, `MN::test_a_cancel_with_an_escalated_lane_lists_its_escalation`", "row `cancel-with-an-escalated-lane`"),
    5698: ("reshaped", "`MN::test_every_resumed_report_says_resumed`", "row `paused`, with `bases` last"),
    6274: ("reshaped", "`MN::test_a_clean_milestone_run_drives_in_order_integrates_and_reports`", "one run-end comment on the milestone"),
    6296: ("reshaped", "`MN::test_an_integrate_escalation_is_recorded_reported_and_commented`, `ME::test_an_integrate_escalation_records_escalated_and_reports_its_payload`", "the `integrate failed at` line is `ME`'s"),
    6323: ("moved", "`MN::test_a_lane_escalation_comments_its_subtask_and_the_run_end_names_the_parked`", ""),
    6581: ("moved", "`MN::test_a_board_that_is_down_changes_only_warnings_and_a_relaunch_posts_the_rows`", ""),
    6619: ("reshaped", "`ME::test_a_start_flush_the_board_refuses_is_a_warning_and_the_run_goes_on`", "the start flush is the engine's"),
    6709: ("reshaped", "`MN::test_a_cancel_comments_each_parked_subtask_and_the_milestone`", "rows `parked`, `waiting-for-a-slot`"),
    6758: ("reshaped", "`MN::test_a_cancel_comments_each_parked_subtask_and_the_milestone`", "row `beside-an-escalated-lane`"),
    6796: ("reshaped", "`MN::test_a_cancel_comments_each_parked_subtask_and_the_milestone`", "row `waiting-for-a-slot`"),
    6831: ("reshaped", "`LS::test_a_base_whose_resolver_a_stop_parked_posts_no_comment`, `BO::test_a_stopped_resolver_posts_no_comment`, `MN::test_a_cancel_comments_each_parked_subtask_and_the_milestone`", "a cancel reaching a base parks its resolver with no story comment; the run then ends as any cancel does (row `parked`)"),
    6862: ("moved", "`MN::test_a_cancel_whose_comments_the_board_refuses_is_still_canceled_with_warnings`", ""),
    6890: ("reshaped", "`MN::test_a_pause_or_cancel_ends_the_run_before_integrate`", "row `pause`: exactly one run-end comment"),
    6920: ("reshaped", "`MN::test_a_paused_then_resumed_run_leaves_a_paused_then_a_done_run_end`", "the resume holds a new lease token, as a new lease would"),
    7712: ("moved", "`BR::test_a_board_with_nothing_open_is_ok_and_runs_nothing`", ""),
    7761: ("reshaped", "`BR::test_every_milestone_runs_on_one_shared_semaphore`", "a recording `MilestoneRun` notes each call's `slots`"),
    7788: ("reshaped", "`BR::test_every_run_argument_reaches_each_milestone`", "a recording `MilestoneRun`"),
    7817: ("reshaped", "`BR::test_a_milestone_that_raises_is_escalated_and_blocks_only_its_dependents`", "the fake board's `failing` fails the milestone's own `tree` read"),
    7850: ("moved", "`BR::test_a_milestone_that_does_not_finish_done_blocks_its_dependent`", ""),
    7889: ("reshaped", "`BR::test_a_two_blocker_milestone`", "row `both-done`; the preflight refuses two open blockers, so `engine` gets a hand-built `BoardPreflight`, as `am` called `_run_board_async`"),
    7901: ("reshaped", "`BR::test_a_two_blocker_milestone`", "row `one-unclean`"),
    7918: ("moved", "`BR::test_an_already_done_blocker_is_satisfied`", ""),
    7931: ("moved", "`BR::test_the_payload_has_one_entry_per_milestone_in_level_order_and_no_board_run`", ""),
    7970: ("reshaped", "`BR::test_a_base_exception_from_one_milestone_ends_the_board_and_propagates`", "no time budget: the other milestone waits on an event never set and the port cancels it"),
    8347: ("reshaped", "`BR::test_engine_reads_nothing_from_the_board_again`", "the fake board's `calls` are unchanged by `engine`"),
    8377: ("moved", "`BR::test_engine_gives_the_payload_run_gives`", ""),
    8398: ("reshaped", "`BR::test_every_run_argument_reaches_each_milestone`, `BR::test_every_milestone_runs_on_one_shared_semaphore`", "the bound is the preflight's"),
    8437: ("moved", "`BR::test_an_empty_preflight_answers_inside_a_running_loop_without_starting_one`", ""),
    8771: ("reshaped", "`MN::test_every_run_input_reaches_the_recorded_run`, `YR::test_commands_given_as_a_list_reach_the_lanes_as_a_tuple_and_the_run_row_as_a_list`, `BR::test_every_run_argument_reaches_each_milestone`", "one test per entry; row `suite`"),
    8895: ("reshaped", "`MN::test_every_run_input_reaches_the_recorded_run`, `YR::test_the_supervisor_is_built_once_from_the_recorded_started_run_row`, `BR::test_every_run_argument_reaches_each_milestone`", "one test per entry; row `launcher`"),
    8941: ("moved", "`MN::test_a_resume_hands_its_launcher_and_warning_to_the_preflight`", ""),
    9784: ("reshaped", "`MN::test_the_engine_runs_under_the_recorded_stages_token`", "the store is the records' binding"),
    10702: ("reshaped", "`MN::test_resuming_a_story_run_finishes_only_that_story`", "row `escalated`"),
    10728: ("reshaped", "`MN::test_resuming_a_story_run_finishes_only_that_story`", "row `paused`"),
    10762: ("reshaped", "`MN::test_resuming_a_story_run_finishes_only_that_story`", "row `finished-by-hand`"),
    11017: ("reshaped", "`BR::test_every_run_argument_reaches_each_milestone`", "the board half; the `detach_board` half is card 03.5.7.1's"),
}

lines = MAP.read_text().splitlines()
seen = set()
for index, line in enumerate(lines):
    if not line.startswith("| `test_") or "| left | — | card 03.5.6.4" not in line:
        continue
    name = line.split("`")[1]
    number = int(name.rsplit(":", 1)[1])
    verdict, tests, note = ROWS[number]
    lines[index] = f"| `{name}` | {verdict} | {tests} | {note} |"
    seen.add(number)
missing = sorted(set(ROWS) - seen)
assert not missing, f"rows not found in the map: {missing}"
MAP.write_text("\n".join(lines) + "\n")
print(f"rewrote {len(seen)} rows, {sum(1 for each in seen if ROWS[each][0] == 'left')} left")
PYEOF
```

Expected: `rewrote 79 rows, 3 left`.

- [ ] **Step 2: Edit the header, the two reshaped notes, the findings, the names and `## Added`; move the counts**

Run from the repository root:

```bash
python3 - <<'PYEOF'
from pathlib import Path

MAP = Path("docs/project/engine-test-map/test_orchestrate.md")
README = Path("docs/project/engine-test-map/README.md")


def swap(text: str, old: str, new: str) -> str:
    assert text.count(old) == 1, f"expected exactly one {old!r}"
    return text.replace(old, new)


text = MAP.read_text()
text = swap(
    text,
    "| Integrate never running is the engine's (card 03.5.6.4) |",
    "| Integrate never running is the engine's: `ME::test_the_lanes_raising_leaves_no_final_row_and_no_comment`,"
    " `MN::test_a_lane_crash_after_a_pause_propagates_releases_and_records_neither` |",
)
text = swap(
    text,
    "| the clean `done` that integrates is the engine's (card 03.5.6.4) |",
    "| the clean `done` that integrates is the engine's:"
    " `MN::test_a_milestone_with_nothing_left_records_done_and_still_integrates` |",
)
text = swap(text, "Cards\n`74a873fc`, `736d7362`, `75120e02`.", "Cards\n`74a873fc`, `736d7362`, `75120e02`, `87bdacd7`.")
text = swap(
    text,
    "`RT` is\n`tests/modules/runs/application/logic/test_resume_report.py`.",
    "`RT` is\n`tests/modules/runs/application/logic/test_resume_report.py`, `MN` is\n"
    "`tests/modules/runs/application/services/test_milestone_run_service.py`, `BR` is\n"
    "`tests/modules/runs/application/services/test_board_run_service.py`, `RN` is\n"
    "`tests/modules/runs/application/test_run.py`.",
)
text = swap(
    text,
    "26. What a board run dispatches after its preflight (each milestone run, its `base_branch`, the order, nothing dispatched\n"
    "    after a refusal) is the board run's; the `run_board` rows prove only the preflight half here. Closed by card\n"
    "    `87bdacd7`.",
    "26. What a board run dispatches after its preflight (each milestone run, its `base_branch`, the order, nothing dispatched\n"
    "    after a refusal) is the board run's: `BR::test_a_preflight_refusal_starts_no_milestone` and\n"
    "    `BR::test_every_run_argument_reaches_each_milestone`. Closed by card `87bdacd7`.",
)
text = swap(
    text,
    "`_run_milestone_async`; the wait is the engine's, and the `Run` use case above it is card 03.5.6.4's. None, by\n"
    "    design.",
    "`_run_milestone_async`; the wait is the engine's, and the `Run` use case above it is\n"
    "    `RN::test_run`'s. None, by design.",
)
text = swap(
    text,
    "engine is proved over `FakeRunRecords` and `IntegrationService` on `FakeSubtaskWalker`. Closed by card `67fd98f3`.\n",
    "engine is proved over `FakeRunRecords` and `IntegrationService` on `FakeSubtaskWalker`. Closed by card `67fd98f3`.\n"
    "44. The `Run` use case takes resolved values only and starts a fresh run only (`RN::test_run`): `--dry-run`,\n"
    "    `--detach`, the profile's values and the `Resume` use case are S7's and S8's. Closed by card `76c49443`.\n"
    "45. The `RunResult` variants (`RN::test_run`, one row per variant) are not yet rendered as the envelope's `type` and\n"
    "    exit code; the `run` command does that. Closed by card `76c49443`.\n",
)
text = swap(
    text,
    "`runs/application/services/story_run_service.py`: `StoryRunService.run` (async; the synchronous form is the `Run` use case's, card `87bdacd7`) |\n",
    "`runs/application/services/story_run_service.py`: `StoryRunService.run` (async; the synchronous form is `RunsController.run` with a `RunStory` target) |\n"
    "| `run_milestone` (2243), `_run_milestone_async` (2399) | one milestone run, fresh or resumed: the argument checks and its one event loop; the body in the caller's loop | `runs/application/services/milestone_run_service.py`: `MilestoneRunService.run`, `.run_async` |\n"
    "| `run_board_engine` (2984), `run_board` (3039) | a board run of an approved preflight; the preflight then that run | `runs/application/services/board_run_service.py`: `BoardRunService.engine`, `.run` |\n"
    "| `_run_board_async` (3217) | every open milestone as one graph node on one shared semaphore | inside `BoardRunService.engine`, over `GraphRunner`; each milestone through the `MilestoneRun` it is given |\n"
    "| (none: `am`'s entries were functions) | the `Run` use case: one fresh run of a card, a story, a milestone or the board, answered as a result | `runs/application/controller.py`: `RunsController.run`; command `StartRun`, result `RunResult` (`runs/contract/`) |\n",
)
text = text.rstrip("\n") + "\n" + "".join(
    f"| `{test}` | {adds} |\n"
    for test, adds in [
        ("tests/modules/runs/contract/test_commands.py::test_start_run_defaults_and_field_order", "`StartRun`'s field order and defaults, a new `harness_timeouts` per command"),
        ("tests/modules/runs/contract/test_commands.py::test_the_bounded_targets_default_to_one_lane", "`RunMilestone` and `RunBoard` default to one lane"),
        ("tests/modules/runs/contract/test_commands.py::test_a_command_compares_by_value", "the run commands compare by value"),
        ("tests/modules/runs/contract/test_commands.py::test_commands_differ_by_any_field", "a run command differs by any field"),
        ("tests/modules/runs/contract/test_results.py::test_run_result_variants_compare_by_value", "every `RunResult` variant compares by value"),
        ("tests/modules/runs/contract/test_results.py::test_run_results_differ_by_any_field", "a `RunResult` variant differs by any field"),
        ("RN::test_run", "the `Run` use case: one row per `RunResult` variant, through the controller"),
        ("RN::test_a_base_exception_propagates_from_run", "a `BaseException` leaves the controller unchanged"),
        ("RN::test_a_board_run_with_a_failed_milestone_is_still_reported", "a board run with `ok` false is `RunReported`"),
        ("BR::test_a_preflight_refusal_starts_no_milestone", "a board preflight refusal starts no milestone (Finding 26)"),
    ]
)
MAP.write_text(text)

readme = README.read_text()
readme = swap(
    readme,
    "| [test_orchestrate.md](test_orchestrate.md) | `tests/test_orchestrate.py` | `74a873fc`, `8742a042`, `977475a8`, `2fe248df`, `736d7362`, `75120e02` | 376 | 261 | 115 | 181 |",
    "| [test_orchestrate.md](test_orchestrate.md) | `tests/test_orchestrate.py` | `74a873fc`, `8742a042`, `977475a8`, `2fe248df`, `736d7362`, `75120e02`, `87bdacd7` | 376 | 337 | 39 | 191 |",
)
README.write_text(readme)
print("ok")
PYEOF
```

Expected: `ok`. What it changed, to check by eye with `git diff docs/`:
- `Source:` names card `87bdacd7`; the abbreviations gain `MN`, `BR`, `RN`.
- `t:3123`'s note names the two tests that prove Integrate never runs after a lane's `BaseException`; `t:3301`'s names
  `MN::test_a_milestone_with_nothing_left_records_done_and_still_integrates`.
- Finding 26 names the two `BR` tests and stays closed by card `87bdacd7`; Finding 42's last sentence names `RN::test_run`.
- New Findings 44 (the `Run` use case is fresh only, on resolved values) and 45 (the variants are not yet rendered as the
  envelope), each closed by card `76c49443` (03.5.8.5).
- `## Where each name went`: `run_story`'s row names `RunsController.run` with a `RunStory` target; four new rows for
  `run_milestone`/`_run_milestone_async`, `run_board_engine`/`run_board`, `_run_board_async` and the `Run` use case.
- `## Added` gains ten rows: the six contract tests, the three `RN` tests and
  `BR::test_a_preflight_refusal_starts_no_milestone`.
- `README.md`'s milestone-5 `test_orchestrate.md` row names card `87bdacd7`; `Mapped` 261 → 337 (+76), `Left` 115 → 39
  (−76), `Added` 181 → 191 (+10); `Tests` stays 376.

- [ ] **Step 3: Run the meta-tests**

Run: `timeout 300 uv run pytest -q tests/architecture/test_map_rows_name_real_tests.py tests/architecture/test_findings_name_their_closing.py tests/architecture/test_no_wall_clock.py`
Expected: every test passes.

- [ ] **Step 4: Run the gates**

Run: `uv run ruff check && timeout 600 uv run xarch check --strict && timeout 900 uv run pytest -q`
Expected: all green.

- [ ] **Step 5: Commit**

```bash
git add docs/project/engine-test-map/test_orchestrate.md docs/project/engine-test-map/README.md
git commit -m "docs(test-map): the milestone run, board run and Run use case rows, Findings 26 and 42 re-pointed, 44-45 added"
```

---

## Self-review

- **Spec coverage.** §4.1 → Task 1 (fresh) and Task 2 (resume); §4.2 → Task 3; §4.3 and §4.4 → Task 4; §5's table →
  the `MN`, `BR` and `RN` tests named in the Review Focus and in each task (the `RunStory` inside a running loop row is
  `asyncio.run`'s own `RuntimeError`, stated in the controller's docstring and not tested, as the CLI never calls it
  from a loop); §6 → every listed test exists, under the spec's name, except where the notes say why
  (`controller(rig)` in place of `rig.controller()`; the cancel-while-a-base-builds row mapped to `LS`/`BO`); §7 →
  Task 5; §8 → no deviation was needed while dry-running; §9 → nothing out of scope is touched.
- **Placeholders.** None: every step carries its code or its command.
- **Type consistency.** `MilestoneRun`, `run_async`'s keywords and the board's `milestones(...)` call agree (the
  recording `MilestoneRun` of `BR` delegates to `run_async` with them); `card_run_service`, `Rig.card_runs`,
  `Rig.board_runs` and `controller(rig)` agree across Tasks 3 and 4.
- **Review Focus.** Each of the five lines is pinned by a named test.
<!-- task-pipeline: validated -->
