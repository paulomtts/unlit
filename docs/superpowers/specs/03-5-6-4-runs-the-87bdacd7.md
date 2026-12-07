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
