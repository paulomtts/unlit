# 03.5.5.4 runs: the graph of lanes and supervise

Card `2fe248df`, story S5 ("The lanes") of milestone 5, after card `008d8ced` (the lane). Parent design:
`docs/superpowers/specs/2026-12-03-phase-03-milestone-5-runs-design.md` (cited as **M5**), and the phase design
`docs/superpowers/specs/2026-11-30-phase-03-engine-design.md` (cited as **P3**), sections 5, 6 and 7. Sibling specs:
`03-5-5-3-runs-the-lane-008d8ced.md` (the lane this card runs; its §4.5 hands the slot here) and
`03-5-5-2-runs-the-06229e10.md` (the base-only lane). Source: `am` at `74cc2a0`,
`/home/mtts/Code/agent-manager-pin/src/agent_manager/orchestrate.py` l. 1366-1538 (`run_until_killed`, `build_dag_tree`,
`supervise`), l. 99-101 (`GRAFO_LOGGER`), l. 1051-1080 and 1125-1215 (where `am`'s lanes take their slot), read only,
never imported. `orch:N` is a line of `orchestrate.py`, `t:N` a line of `am`'s `tests/test_orchestrate.py`. `grafo` is
the installed `0.3.6`.

## 1. Goal

Run a milestone's lanes as a graph: one node per census story, one edge per in-milestone blocker, every ready lane at
once under a shared budget of slots, a dependent started only when every blocker answered, an escalation or stop folded
into the outcomes, and a lane's `BaseException` ending the whole call at once.

| `am` name | What it is | `unlit` place |
|---|---|---|
| `build_dag_tree` (`orch:1398`) | `grafo` nodes, edges and roots from items | inside the adapter `GrafoGraphRunner.run` (§4.3) |
| `run_until_killed` (`orch:1366`) | await the tree unless a lane dies of a `BaseException` | inside the adapter `GrafoGraphRunner.run` (§4.3) |
| `supervise`'s node wrapper (`orch:1490-1510`) | record a lane's fatal `BaseException` and fire `killed` | inside the adapter (§4.3): it is how `grafo` is kept from dropping it |
| `GRAFO_LOGGER` (`orch:99`), the logger window (`orch:1486`, `1537`) | `grafo` silenced for exactly the call | inside the adapter (§4.3) |
| `supervise` (`orch:1439`) | the sequence: plan → graph → outcomes, each lane under its slot | `runs/application/services/supervise_service.py`: `SuperviseService.supervise` |
| (the slot check inside `lane` and `base_only_lane`) | which stories take a slot | `runs/application/logic/lane_slot.py`: `takes_a_slot` |
| (none: `grafo` itself) | the seam | `runs/application/ports/graph_runner.py`: `GraphRunner`, `GraphNode`, `GraphRun` |

About 175 lines of `am` source; one card.

## 2. Inherited constraints

- **Placement by the profile** (M5 §3 l. 54-60, 76-78). `uv run xarch where` answers (checked while writing this spec):
  - `runs/application/ports/graph_runner.py`: `application/ports/`, may import `ports/`, `domain/`, `kernel/`,
    `libraries: none`; integration tier `tests/modules/runs/application/ports/test_graph_runner.py`;
  - `runs/adapters/grafo_graph_runner.py`: `adapters/`, `libraries: sqlmodel, pygents, grafo`; **unit** tier
    `tests/modules/runs/adapters/test_grafo_graph_runner.py`, which may not import fakes;
  - `runs/application/services/supervise_service.py`: `application/services/`, `libraries: none`; integration tier
    `tests/modules/runs/application/services/test_supervise_service.py`, which may import `tests/fakes/` but not
    `adapters/`;
  - `runs/application/logic/lane_slot.py`: `application/logic/`; unit tier
    `tests/modules/runs/application/logic/test_lane_slot.py`;
  - `tests/fakes/fake_graph_runner.py`: a fake.
  The executor runs `xarch where` again before creating each file and follows its answer if it differs.
- **`grafo` only in `runs/adapters/`** (M5 §3 l. 76-78; P3 §3 l. 57-59; the profile's `grafo-only-in-runs`,
  `architecture/unlit/unlit.yaml:405`). The service, the port, the logic file and the fake never import it. `asyncio`
  is a standard library and is not fenced: the service uses `asyncio.Semaphore` and `asyncio.to_thread`.
- **A port lands in the card whose own code first uses it** (M5 §3 l. 79-80). `GraphRunner` is named by
  `SuperviseService` in this card. If the dead-code guard still refuses it, the executor stops and says so.
- **Other modules only through their `contract/`** (M5 §3 l. 61-63; P3 §6). Nothing outside `runs`, `unlit/kernel/stop.py`
  and `unlit/kernel/logic/short_id.py` is imported.
- **A move reshapes layout, never behaviour** (M5 §3 l. 83-84; M5 §10 Call 8), except an obvious defect, recorded in
  `docs/project/engine-deviations.md`. This card changes no recorded behaviour (§6).
- **The engine speaks as `unlit`** (P3 §5): nothing here writes text a person sees.
- **Tests** (M5 §6 l. 124-135; `docs/project/testing.md`): each in its folder's tier; no private name (of `unlit` or of
  `grafo`: no `_timeout`, `_parent_events`, `_forward_map`); nothing skipped or xfailed; no wall clock. Async tests use
  `asyncio.run` (no asyncio plugin: `pyproject.toml` l. 29). Waits are on `asyncio.Event`, `asyncio.Barrier`,
  `threading.Event` or `threading.Barrier`; a thread-side wait carries the hang guard `HANG_GUARD = 30` seconds only so
  a broken test fails instead of hanging (the shape of `tests/acceptance/test_workflow_board.py:513`), and no assertion
  depends on how long anything took. `asyncio.sleep(0)` (one loop turn) is allowed; any other sleep is not.
- **The test map** (M5 §6 l. 129-132): every non-`left` row names a test that exists; every Findings entry ends with
  `Closed by card \`<8 hex>\``, `the replay`, `the maintainer's call` or `None, by design`.
- **Project rules** (`CLAUDE.md`): no `#` comments; contract-only docstrings (no `am`, no card ids, no history); never
  loosen a guard, gate or test; nothing under `tests/scenario/` changes; the pin is read only.
- **Gates**: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`, all green at the end of the card.

## 3. What exists and is reused

- `LaneService.run(story, *, plan, repo_dir, commands, allow_no_verification, task_digest, stop, finished) -> str`
  (`runs/application/services/lane_service.py`): synchronous, takes no slot, raises `LaneEscalated`/`LaneStopped`,
  writes `finished[story.id]` only on success, lets a `BaseException` that is not an `Exception` through, raises
  `KeyError` for a story missing from `plan.roots` before writing anything, and answers `plan.tips[story.id]` with nothing
  done for a story with nothing left.
- `collect_outcomes(plan, succeeded: Collection[str], errors: Sequence[BaseException], finished)`
  (`logic/collect_outcomes.py`): takes the **ids** of the nodes that produced an output (Finding 5).
- `builds_a_base_alone(story, root_plan)` (`logic/builds_a_base_alone.py`).
- `SupervisorPlan`, `PlannedStory` (`domain/supervisor_plan.py`); `RootPlan.blockers` (`domain/stack.py`) are a story's
  in-milestone blockers; `LaneOutcome`, `LaneEscalated`, `LaneStopped` (`domain/lane.py`); `StopSignal`
  (`unlit/kernel/stop.py`: `trigger`, `request`, `register(agent)` whose `pause()` is called when it fires).
- `short_id(card_id)` (`unlit/kernel/logic/short_id.py`).
- Fakes and builders: `FakeRunRecords`, `FakeRunsBoard`, `FakeWorkflowSteps`, `FakeSubtaskWalker`,
  `FakeSubtaskDriver`; `tests/modules/runs/builders.py` (`a_story_plan`, `a_subtask_plan`); the plan-building shape of
  `tests/modules/runs/application/services/test_lane_service.py`.

## 4. Observable behaviour

### 4.1 The port (`runs/application/ports/graph_runner.py`)

```python
NodeWork = Callable[..., Awaitable[str | None]]

@dataclass(frozen=True)
class GraphNode:
    id: str
    blockers: tuple[str, ...]
    work: NodeWork
    forward_as: str | None = None

@dataclass(frozen=True)
class GraphRun:
    succeeded: frozenset[str]
    errors: tuple[BaseException, ...]

class GraphRunner(Protocol):
    async def run(self, nodes: Sequence[GraphNode]) -> GraphRun: ...
```

The contract (the Protocol's and the dataclasses' docstrings say it):

1. **Shape.** Each node's `work` is awaited at most once. A node with no blockers is ready at once; a node is ready once
   every one of its blockers' `work` returned. Every ready node starts at once (there is no bound on how many run
   together: a bound is the caller's), roots in `nodes` order.
2. **Forwarding.** A node is awaited with one keyword argument per blocker whose `forward_as` is not `None`, named
   `forward_as`, valued that blocker's answer; a blocker with `forward_as=None` adds nothing. A node with two or more
   blockers is a join: it runs once, after all of them, with each one's argument.
3. **An error.** A `work` that raises an `Exception` (a `LaneEscalated`, a `LaneStopped`, a lane bug): the exception is
   added to `errors`, in the order raised, as the very object raised; the node's dependents never start, nor theirs. From
   then on **no node that has not started starts**, even one whose blockers all answered; nodes already running run to
   their own end. `run` returns once no node is running.
4. **`succeeded`** is the set of ids whose `work` returned a value that is not `None`.
5. **A kill.** A `work` that raises a `BaseException` that is neither an `Exception` nor an `asyncio.CancelledError`
   (`KeyboardInterrupt`, `SystemExit`, any other) ends `run` at once: every other running node is cancelled, `run` does
   not wait for any of them to finish on their own, and that exception (the first, when several) propagates from `run`
   as the very object raised.
6. **Cancellation.** Cancelling the task awaiting `run` cancels every running node; the `CancelledError` propagates.
7. **No time limit.** No node is ever cancelled for running long.
8. **Empty.** `run([])` is `GraphRun(frozenset(), ())`, nothing run.
9. **A bad graph.** A blocker id that names no node raises `KeyError` before any `work` is awaited. Duplicate ids and
   cycles are the caller's to avoid (the plan refused cycles before; nothing here checks them).
10. **Silence.** `run` writes nothing to any log, whatever its nodes do.

### 4.2 The fake (`tests/fakes/fake_graph_runner.py`)

`FakeGraphRunner()`: a plain-`asyncio` implementation of §4.1 (no `grafo`), so service tests run lanes side by side.
It keeps `graphs: list[tuple[GraphNode, ...]]` (each `run` appends its `nodes`, first, before the §4.1.9 check) and
`calls: dict[str, dict[str, object]]` (each node's keyword arguments, recorded as it starts). Starting nodes in `nodes`
order as asyncio tasks, a node's task created when its last blocker answered and no node has raised (§4.1.3), the
kill (§4.1.5) and the cancellation (§4.1.6) are all as the contract says.

### 4.3 The adapter (`runs/adapters/grafo_graph_runner.py`)

`GrafoGraphRunner()`, construction does nothing; `async def run(self, nodes) -> GraphRun` implements §4.1 over `grafo`:

1. The `grafo` logger (`logging.getLogger("grafo")`) is set to `CRITICAL` first, before any node is built (building a
   node with no timeout logs a warning), and its previous level is restored on every exit: a return, an `Exception` (the
   `KeyError` of §4.1.9), a kill, a cancellation.
2. The graph (`am`'s `build_dag_tree`): one `grafo.Node(coroutine=<wrapped work>, uuid=node.id, timeout=None)` per node in
   `nodes` order; for each node, for each blocker in `blockers` order, `await blocker_node.connect(node,
   forward=blocker.forward_as)` (a `None` forwards nothing on that edge); the roots are the nodes with no blockers, in
   `nodes` order. `grafo` is used as a module (`import grafo`; `grafo.Node`, `grafo.TreeExecutor`), so a test can
   observe construction with a recording subclass set on the module.
3. The wrapper around each `work` (`am`'s node coroutine): awaits it with the forwarded keywords and returns its answer;
   a `BaseException` that is neither an `Exception` nor an `asyncio.CancelledError` is appended to a `fatal` list and a
   `killed` `asyncio.Event` is set before it is re-raised (`grafo`'s workers catch only `Exception`; such an exception
   would otherwise be lost and hang the executor's `gather`).
4. No roots: no `grafo.TreeExecutor` is built; the answer is `GraphRun(frozenset(), ())`.
5. Otherwise `executor = grafo.TreeExecutor(roots=roots)`, awaited as `am`'s `run_until_killed` does: `running =
   asyncio.ensure_future(executor.run())`, `watcher = asyncio.ensure_future(killed.wait())`, `asyncio.wait({running,
   watcher}, return_when=FIRST_COMPLETED)`; a `BaseException` while waiting (the caller cancelled) cancels `running` and
   propagates; the watcher is cancelled on every exit; when `fatal` holds an exception, `running` is cancelled and
   `fatal[0]` raised; else `running` is awaited.
6. The answer: `succeeded` = the ids whose `grafo.Node.output` is not `None`; `errors` = `tuple(executor.errors)`.

`grafo`'s own behaviour gives §4.1.3 (a worker that caught an error sets the executor's stop, so a node dequeued after
it never runs, and children are enqueued only when every parent event is set) and §4.1.1 (one worker per root).

### 4.4 Which lane takes a slot (`runs/application/logic/lane_slot.py`)

`takes_a_slot(story: StoryPlan, plan: SupervisorPlan) -> bool`: `True` when `story.id` is in `plan.planned` (a lane that
drives subtasks) or `builds_a_base_alone(story, plan.roots[story.id])` (a base-only lane); `False` for a story with
nothing left. A story missing from `plan.roots` raises `KeyError` (only reached for a story not in `plan.planned`).

This keeps `am`'s rule (`orch:1190-1191` returns the tip before `async with slots` at `orch:1211`; `base_only_lane` enters it at
`orch:1077`): a story with nothing left answers its tip without waiting for a slot, so its dependents are never held
behind lanes that have nothing to do with them.

### 4.5 `SuperviseService` (`runs/application/services/supervise_service.py`)

`SuperviseService(graph: GraphRunner, lane: LaneService)`. Construction does nothing.

```python
async def supervise(
    self,
    plan: SupervisorPlan,
    *,
    repo_dir: Path,
    commands: Sequence[str],
    allow_no_verification: bool,
    task_digest: str,
    max_concurrent: int,
    stop: StopSignal,
    slots: asyncio.Semaphore | None = None,
) -> list[LaneOutcome]:
```

In order:

1. **The slots.** `slots` when given, used as is: calls handed the same one share one budget, and `max_concurrent`
   sizes nothing. Otherwise a new `asyncio.Semaphore(max_concurrent)` for this call.
2. **The nodes.** `finished: dict[str, LaneOutcome] = {}`. One `GraphNode` per story of `plan.stories`, in census
   order: `id=story.id`, `blockers=plan.roots[story.id].blockers` (their order kept; a story missing from `plan.roots`
   raises `KeyError` here, before the graph runs and before any lane), `forward_as=f"tip_{short_id(story.id)}"`, and
   `work` the story's lane (step 3). A done story is a node too: it answers its tip, so its dependents sit behind it
   and, through it, behind its own blockers.
3. **A node's work** (`async def work(**tips: str) -> str`; the forwarded tips are not read: the lane reads
   `plan.tips`):
   - not `takes_a_slot(story, plan)`: answers `lane.run(story, ...)` called directly, on the loop, with no slot (it
     reads only the plan);
   - otherwise: `async with slots:` then `await asyncio.to_thread(lane.run, story, plan=plan, repo_dir=repo_dir,
     commands=commands, allow_no_verification=allow_no_verification, task_digest=task_digest, stop=stop,
     finished=finished)`: the slot is held for the whole lane, the lane runs on a worker thread so the loop keeps every
     other lane moving, and a lane waits for its slot only after every blocker answered (grafo starts it then), so a
     chain never holds a slot while it waits.
   - its exceptions pass through unchanged (the graph folds them, §4.1.3 and §4.1.5).
4. **The graph.** `run = await graph.run(nodes)`. A kill or a cancellation propagates from here (§4.1.5, §4.1.6);
   nothing below runs.
5. **The outcomes.** `return collect_outcomes(plan, run.succeeded, run.errors, finished)`.

What follows from it, and the tests prove: a lane waiting for its slot when the stop fires (an escalation, a pause or a
cancel) takes the slot, sees the stop on entry and ends `stopped` at its first subtask without being driven (the lane's
§4.4 step 6.1); a dependent of a lane that escalated or stopped stays `pending`; once a lane escalates, a ready lane
whose node has not started never starts and stays `pending` (§4.1.3); a lane already running sees the stop at its next
check and parks.

**A cancelled lane's thread.** A worker thread cannot be stopped: when the graph's run is killed or cancelled, the
lane's coroutine is cancelled at once and `supervise` does not wait for its thread, which runs on to its next stop check
or its end (Finding 38).

Docstrings: the class and `supervise` state this contract (the slot rule, the shared budget, that lanes run on worker
threads and a cancelled one is not waited for, what `finished` and the outcomes are), with no `am`, no card, no history.
`LaneService`'s class docstring changes one clause: "the caller holds one around `run` when the lane runs work" in place
of "when it needs one, the paths that run no lane included" (the contract becomes what §4.4 says).

## 5. Tests

Abbreviations for the map: `GR` is `tests/modules/runs/application/ports/test_graph_runner.py`, `GG` is
`tests/modules/runs/adapters/test_grafo_graph_runner.py`, `SU` is
`tests/modules/runs/application/services/test_supervise_service.py`, `TS` is
`tests/modules/runs/application/logic/test_lane_slot.py`.

### 5.1 Unit: `TS` (the slot rule)

| # | Test | Proves |
|---|---|---|
| TS1 | `test_takes_a_slot` | parametrized: `a planned story` → `True`; `an open subtask-less story on a merged root` → `True`; `a done story` → `False`; `a closed subtask-less story on a merged root` → `False`; `an open subtask-less story on a tip root` → `False` |

### 5.2 Unit: `GG` (the real `grafo`, plain async node functions defined in the test, no fakes)

Each test builds `GraphNode`s whose `work` records its keyword arguments in a dict and answers `f"out-{id}"`;
`forward_as=f"from_{id}"` unless the row says otherwise; `asyncio.run` drives `GrafoGraphRunner().run(nodes)`.

| # | Test | Proves |
|---|---|---|
| GG1 | `test_a_blocker_forwards_its_answer_to_its_dependent` | `a ← b`: calls `{"a": {}, "b": {"from_a": "out-a"}}`; `succeeded == {"a", "b"}`, `errors == ()` |
| GG2 | `test_a_join_runs_once_after_every_blocker_with_each_answer` | `a`, `b` → `c` → `d`: `c` called once with `from_a` and `from_b`; `d` with `from_c` |
| GG3 | `test_a_blocker_with_no_forward_name_forwards_nothing` | `a` (`forward_as=None`) ← `b`, `c` ← `d`: `b` called with `{}`, `d` with `{"from_c": "out-c"}` |
| GG4 | `test_every_root_starts_at_once_in_nodes_order` | nodes listed `a`, `c(a, b)`, `b`, `e`: the roots `a`, `b`, `e` meet at an `asyncio.Barrier(3)` (they run together), their start order is `["a", "b", "e"]`, and `c` starts after `a` and `b` answered |
| GG5 | `test_a_dependent_starts_when_its_blocker_answers_while_another_root_still_runs` | `a`, `b` roots, `c ← a`: `b` awaits an `asyncio.Event` that `c` sets on start; all three answer |
| GG6 | `test_a_node_whose_blocker_raised_never_runs` | `a` raises `RuntimeError` after one `asyncio.sleep(0)`, `b` answers, `c(a, b)`, `e ← c`: `c` and `e` never called; `succeeded == {"b"}`; `errors == (the error,)`, the same object |
| GG7 | `test_after_an_error_no_node_that_has_not_started_starts` | `a` raises once `b` has started (an `asyncio.Event`); `b` awaits an event `a` sets just before raising, then answers; `d ← b` never called; `succeeded == {"b"}` |
| GG8 | `test_a_node_answering_none_is_not_succeeded` | `a` answers `None`, `b ← a` answers: `b` called with `{"from_a": None}`; `succeeded == {"b"}` |
| GG9 | `test_the_four_node_shape_completes` | `a`, `b` roots, `d ← a`, `c(b, d)`: `a` awaits an event `b` sets just before answering, then yields the loop ten times (`asyncio.sleep(0)`), so `d` is ready only after `b`'s worker finished; every node answers, `c` gets `from_b` and `from_d` |
| GG10 | `test_every_node_is_built_with_no_time_limit_and_its_id` | `monkeypatch.setattr(grafo, "Node", Recording)`, a subclass recording each construction's `uuid` and `timeout`: one record per node, `timeout is None` for all, `uuid` the node ids in order |
| GG11 | `test_an_empty_graph_builds_no_executor` | `monkeypatch.setattr(grafo, "TreeExecutor", Recording)`: `run([]) == GraphRun(frozenset(), ())` and no executor was built; a one-node graph builds exactly one |
| GG12 | `test_a_base_exception_ends_the_run_at_once_and_cancels_the_other_nodes` | params `a KeyboardInterrupt`, `a plain BaseException` (`class Killed(BaseException)` in the test): `a` raises it once `b` is running; `b` awaits an event never set; `run` raises the very object; `b` saw `asyncio.CancelledError`; `b`'s dependent never called |
| GG13 | `test_cancelling_the_run_cancels_every_running_node` | the run's task cancelled once `a` is running: `a` saw `CancelledError`; awaiting the task raises `CancelledError` |
| GG14 | `test_a_blocker_that_names_no_node_raises_key_error_before_any_work` | `b ← "x"`: `KeyError`; no work called |
| GG15 | `test_the_run_logs_nothing_and_restores_the_grafo_logger_level` | params `a node raises`, `a node is killed`, `the run is cancelled`, `a blocker names no node`: the `grafo` logger set to `DEBUG` with a capturing handler (`logging.Handler` subclass in the test) before; no record captured; the level is `DEBUG` again after (the test restores its own handler and level in `finally`) |

### 5.3 Integration: `GR` (the fake against the port)

| # | Test | Proves |
|---|---|---|
| GR1 | `test_the_graph_forwards_answers_and_joins` | §4.1.1-2: `a`, `b` → `c` (join) → `d`, one blocker with `forward_as=None`: `calls`, `succeeded`; `graphs == [tuple(nodes)]` |
| GR2 | `test_an_error_stops_new_starts_and_gates_dependents` | §4.1.3-4: as GG6 and GG7 in one graph |
| GR3 | `test_a_base_exception_ends_the_run_at_once` | §4.1.5: params as GG12 |
| GR4 | `test_an_empty_graph_and_a_bad_blocker` | §4.1.8-9: `run([])` answers empty; a blocker naming no node raises `KeyError` with no work called, the graph still journalled |

### 5.4 Integration: `SU` (the service over `FakeGraphRunner` and a real `LaneService` over fakes)

The service is built as `SuperviseService(FakeGraphRunner(), LaneService(...))`, the lane over one shared journal
exactly as `test_lane_service.py` builds it (`FakeRunRecords`, `FakeRunsBoard` seeded with the cards,
`BasesService(FakeWorkflowSteps, FakeSubtaskWalker, FakeRunRecords)`, `BaseOnlyLaneService`, `FakeSubtaskDriver`,
`StoryRecorderService`). Plans are built with `SupervisorPlan(...)` and `PlannedStory(...)` directly. Every test runs
`asyncio.run(service.supervise(plan, repo_dir=REPO, commands=SUITE, allow_no_verification=False,
task_digest=TASK_DIGEST, max_concurrent=..., stop=stop))` and asserts the outcomes (a list of `LaneOutcome`), the
journal's drive order and `stop`.

Two test helpers, in the test file:

- `CountingSlots(asyncio.Semaphore)`: overrides `acquire` and `release` (public methods) to count `held` (acquired and
  not released), `peak` (the most ever held), `acquired` (total) and `waiting` (callers inside `acquire` while it is
  locked), and sets a `threading.Event` `someone_waits` when a caller starts waiting.
- `FakeSubtaskDriver` gains a scripted answer that is a callable (§5.5): the gates below are those callables.

| # | Test | Proves |
|---|---|---|
| SU1 | `test_every_ready_story_runs_at_once_and_each_keeps_its_subtask_order` | `A` (`a1`, `a2`), `B` (`b1`), `C` (`c1`), no blockers, `max_concurrent=3`: `a1`, `b1`, `c1` meet at a `threading.Barrier(3)`; `a1` driven before `a2`; every outcome `done` in wave order with its `completed`; `stop` untouched |
| SU2 | `test_no_more_than_max_concurrent_lanes_run` | four ready one-subtask stories, `max_concurrent=2`, `slots` not given: each drive counts the drives in flight on entry and meets one other at a cyclic `threading.Barrier(2)`; the peak is exactly 2; all `done` |
| SU3 | `test_two_calls_sharing_one_semaphore_never_exceed_it_combined` | two plans of three ready stories, `CountingSlots(2)` given to both, `max_concurrent=3` each, run under one `asyncio.gather`: at every drive's entry the drives in flight are at most `slots.held`, and `held <= 2`; `peak == 2`; `acquired == 6`; all six `done`; `held == 0` after |
| SU4 | `test_an_escalation_in_one_sharing_call_leaves_the_other_its_slots` | plan X (one story, its drive `escalated`) and plan Y (three stories), each with its own `StopSignal`, `CountingSlots(2)` shared: X's outcome `escalated`, `primary`; Y's three `done`; Y's stop untouched; `peak == 2`; `held == 0` after |
| SU5 | `test_an_escalation_parks_the_running_lane_and_its_dependent_stays_pending` | `A` (`a1`), `B` (`b1`, `b2`), `C ← A` (`c1`): `b1`'s gate registers an agent on the stop whose `pause()` sets an event, signals `a1` it is running, waits for the pause and answers `stopped` before `"verify"`; `a1` waits for that signal and answers `escalated`; outcomes `A` escalated `primary`, `B` stopped at `b1` before `"verify"`, `C` `pending`; `b2` and `c1` never driven; `stop.primary == "A"` |
| SU6 | `test_a_lane_waiting_for_a_slot_when_the_stop_fires_ends_stopped` | params `an escalation` (`first`'s drive answers `escalated`), `a pause` (`first`'s gate calls `stop.request("pause")` and answers `stopped`): three ready stories `first`, `second`, `queued`, `CountingSlots(2)`; `first`'s gate waits on `someone_waits` before answering; `queued` ends `stopped` at its first subtask with `before_phase=None`, its subtask never driven; `second` `done` |
| SU7 | `test_a_base_exception_in_one_lane_ends_supervise_at_once` | params `a KeyboardInterrupt`, a plain `BaseException`: `a1`'s gate waits until `b1`'s gate is running, then raises it; `b1`'s gate waits on a `threading.Event` `release`; `asyncio.run(...)` raises the very object while `b1` has not returned (a flag). A `KeyboardInterrupt` raised in a lane's task or worker thread may leave through the event loop itself (asyncio re-raises it out of `run_until_complete`) rather than through `supervise`'s own `raise`, so the assertion is on what `asyncio.run` raises, never on a `supervise` frame. `release` is set by a `finally` inside the coroutine handed to `asyncio.run` (a small `async def` wrapping `supervise`) and again in the test's own `finally`, so `b1`'s thread ends before the loop's executor shutdown can wait on it; `A` never escalated (no `escalated` row for it in the journal); `stop` untouched |
| SU8 | `test_a_story_starts_when_its_blocker_finishes_not_after_its_wave` | `A` (`a1`), `B` (`b1`), `C ← A` (`c1`), `max_concurrent=3`: `b1`'s gate waits until `c1`'s gate has started; all `done` |
| SU9 | `test_a_chain_finishes_with_one_slot` | `A ← B ← C`, one subtask each, `max_concurrent=1`: drives `a1`, `b1`, `c1` in that order; all `done` |
| SU10 | `test_a_story_behind_a_subtask_less_story_waits_for_the_blocker_beneath` | `A` (`a1`), `J ← A` (no subtasks, tip root), `C ← J` (`c1`): `c1` driven after `a1`'s drive returned; `A`, `C` `done` |
| SU11 | `test_a_story_with_nothing_left_takes_no_slot` | stories `a`, `b` (done), `J0 ← a, b` (open, subtask-less, merged root: base-only), `D ← a` (done), `S` (open), `CountingSlots(1)`: `acquired == 2` (`J0` and `S`); `J0`'s base built; `S` `done` |
| SU12 | `test_a_milestone_with_no_stories_has_nothing_to_run` | a plan with no stories: outcomes `[]`; `graph.graphs == [()]`; nothing journalled |
| SU13 | `test_each_story_is_a_node_forwarding_its_tip_to_its_dependents` | `a` (done), `B ← a` (open), `C ← a, B` (merged): `graph.graphs[0]` is one node per story in census order, `blockers` as `plan.roots`' in order, `forward_as == f"tip_{short_id(id)}"`; `graph.calls["C"] == {"tip_<a>": plan.tips["a"], "tip_<B>": PLANNED_B.tip}` (a done blocker forwards its plan tip, a pending one the tip its lane finished) |
| SU14 | `test_a_failed_blocker_leaves_the_stories_behind_it_pending_and_builds_no_base` | params `a merged story` (`C ← A, B` with `c1`, `E ← C`; `B` `done`, `A` escalates): `C`, `E` `pending`, no base step in the journal, `c1`, `e1` never driven; `a subtask-less merged story` (`J0 ← A, B`, `D ← J0` with `d1`; `A` escalates): no base built, `D` `pending`, `J0` absent from the outcomes |
| SU15 | `test_a_merged_story_runs_after_every_blocker_and_its_dependent_after_it` | `A`, `B` roots, `D ← A`, `C ← B, D` (merged root, `c1`): `b1`'s gate sets an event `a1`'s gate waits on, so `D` is ready after `B` answered; the base of `C` is built after the drives of `b1` and `d1`, then `c1`; all `done`, `C`'s outcome carries its base |
| SU16 | `test_a_done_merged_storys_dependent_waits_for_its_blockers` | `A` done, `B` (`b1`), `C ← A, B` done (closed, merged), `E ← C` (`e1`); params `B finishes`: `e1` driven after `b1`, `E` `done`; `B escalates`: `e1` never driven, `E` `pending` |
| SU17 | `test_a_story_missing_from_the_plans_roots_raises_before_any_lane` | `KeyError`; `graph.graphs == []`; nothing journalled |

### 5.5 Integration: `SD` (existing `tests/modules/runs/application/ports/test_subtask_driver.py`)

`FakeSubtaskDriver`'s `drives` values may also be a callable `Callable[[StopSignal], SubtaskDrive]`: called with the
drive's `stop` after the journal entry and the trigger, on the drive's own thread; its answer is the drive's, and what it
raises propagates. Nothing the fake accepted before changes.

| # | Test | Proves |
|---|---|---|
| SD4 | `test_a_callable_answer_is_called_with_the_stop_after_the_journal_entry` | the callable sees the journal entry already written, gets the drive's stop, its answer is the drive's; a callable that raises `KeyboardInterrupt` raises it |

### 5.6 What no test here proves

Real agents pausing mid-phase side by side (`t:3559`) and the run's stdout being one JSON line through the command line
(`t:3479`): the replay's `parallel_*`, `signals_*` and `live_*` families. A killed run's abandoned lane thread
(Finding 38).

## 6. Deviations

None. The slot rule is `am`'s (§4.4). `collect_outcomes` by ids (Finding 5) and the lanes on worker threads are cuts
inside the port, not behaviour a finished milestone shows differently; the one place they could show is Finding 38,
recorded and not decided here.

## 7. The test map (`docs/project/engine-test-map/test_orchestrate.md`)

Abbreviations paragraph: add `GR`, `GG`, `SU`, `TS` as in §5.

Replace the 35 rows that say `card 03.5.5.4` (the executor keeps each row's exact `am` name and line as in the file):

| `am` test | verdict | `unlit` test | note |
|---|---|---|---|
| `t:217` single blocker wires edge | reshaped | `GG::test_a_blocker_forwards_its_answer_to_its_dependent`, `GG::test_every_node_is_built_with_no_time_limit_and_its_id` | the edge and roots by behaviour, not `grafo`'s private fields |
| `t:238` multi-blocker gets an edge from every parent | reshaped | `GG::test_a_join_runs_once_after_every_blocker_with_each_answer` | |
| `t:260` no forward connects without kwarg | reshaped | `GG::test_a_blocker_with_no_forward_name_forwards_nothing` | `forward` is each node's `forward_as` |
| `t:277` forward returning None | reshaped | `GG::test_a_blocker_with_no_forward_name_forwards_nothing` | |
| `t:298` roots follow items order | reshaped | `GG::test_every_root_starts_at_once_in_nodes_order` | |
| `t:313` merged item still forwards to its dependent | reshaped | `GG::test_a_join_runs_once_after_every_blocker_with_each_answer` | |
| `t:331` empty items | reshaped | `GG::test_an_empty_graph_builds_no_executor` | |
| `t:335` never runs an item whose blocker raised | reshaped | `GG::test_a_node_whose_blocker_raised_never_runs` | |
| `t:370` four-node shape completes | reshaped | `GG::test_the_four_node_shape_completes` | the wall-clock gap is an event and loop turns |
| `t:2394` every story of a level at once | reshaped | `SU::test_every_ready_story_runs_at_once_and_each_keeps_its_subtask_order` | |
| `t:2434` at most `max_concurrent` | reshaped | `SU::test_no_more_than_max_concurrent_lanes_run` | the window is a barrier |
| `t:2534` two calls share one semaphore | reshaped | `SU::test_two_calls_sharing_one_semaphore_never_exceed_it_combined` | |
| `t:2598` escalation in one sharing call | reshaped | `SU::test_an_escalation_in_one_sharing_call_leaves_the_other_its_slots` | |
| `t:2837` escalation parks the other lane, dependent pending | reshaped | `SU::test_an_escalation_parks_the_running_lane_and_its_dependent_stays_pending` | |
| `t:3002` stop while waiting for a slot | reshaped | `SU::test_a_lane_waiting_for_a_slot_when_the_stop_fires_ends_stopped` | row `an escalation` |
| `t:3037` KeyboardInterrupt cancels the other | reshaped | `GG::test_a_base_exception_ends_the_run_at_once_and_cancels_the_other_nodes`, `SU::test_a_base_exception_in_one_lane_ends_supervise_at_once` | the other lane's thread is not stopped (Finding 38) |
| `t:3123` plain BaseException cancels the other | reshaped | `GG::test_a_base_exception_ends_the_run_at_once_and_cancels_the_other_nodes`, `SU::test_a_base_exception_in_one_lane_ends_supervise_at_once` | Integrate never running is the engine's (card 03.5.6.4) |
| `t:3166` cancelling cancels the work | reshaped | `GG::test_cancelling_the_run_cancels_every_running_node` | |
| `t:3223` starts when its blocker finishes | reshaped | `GG::test_a_dependent_starts_when_its_blocker_answers_while_another_root_still_runs`, `SU::test_a_story_starts_when_its_blocker_finishes_not_after_its_wave` | |
| `t:3255` chain with one slot | moved | `SU::test_a_chain_finishes_with_one_slot` | |
| `t:3279` behind a subtask-less story | reshaped | `SU::test_a_story_behind_a_subtask_less_story_waits_for_the_blocker_beneath` | |
| `t:3301` no stories, no tree | reshaped | `SU::test_a_milestone_with_no_stories_has_nothing_to_run`, `GG::test_an_empty_graph_builds_no_executor` | the clean `done` that integrates is the engine's (card 03.5.6.4) |
| `t:3344` every node has no timeout | reshaped | `GG::test_every_node_is_built_with_no_time_limit_and_its_id` | |
| `t:3371` each blocker forwards its tip | reshaped | `SU::test_each_story_is_a_node_forwarding_its_tip_to_its_dependents` | |
| `t:3420` outlives the default timeout | reshaped | `GG::test_every_node_is_built_with_no_time_limit_and_its_id` | no wall clock: a node built with `timeout=None` is never timed out by `grafo` |
| `t:3460` only orchestrate imports grafo | left | — | held by `xarch check --strict`: `grafo-only-in-runs` (`architecture/unlit/unlit.yaml:405`) and `adapters/`' libraries (l. 112); the service and the port are `libraries: none` |
| `t:3479` stdout stays one JSON line | reshaped | `GG::test_the_run_logs_nothing_and_restores_the_grafo_logger_level` | stdout through the command line is the replay's |
| `t:3559` escalation parks running lanes, blocks new ones | reshaped | `SU::test_an_escalation_parks_the_running_lane_and_its_dependent_stays_pending`, `GG::test_after_an_error_no_node_that_has_not_started_starts` | the parked agent is a registered stand-in; real pygents agents are the replay's |
| `t:4014` merged root, one escalated blocker | reshaped | `SU::test_a_failed_blocker_leaves_the_stories_behind_it_pending_and_builds_no_base` | row `a merged story` |
| `t:4047` merged root behind an edge child | reshaped | `SU::test_a_merged_story_runs_after_every_blocker_and_its_dependent_after_it`, `GG::test_the_four_node_shape_completes` | |
| `t:4334` failed blocker, no base | reshaped | `SU::test_a_failed_blocker_leaves_the_stories_behind_it_pending_and_builds_no_base` | row `a merged story` |
| `t:4455` merged story's dependent pending | reshaped | `SU::test_a_failed_blocker_leaves_the_stories_behind_it_pending_and_builds_no_base` | row `a merged story`: `E` |
| `t:4480` subtask-less merged story's dependent pending | reshaped | `SU::test_a_failed_blocker_leaves_the_stories_behind_it_pending_and_builds_no_base` | row `a subtask-less merged story` |
| `t:4506` done merged story's dependent waits | reshaped | `SU::test_a_done_merged_storys_dependent_waits_for_its_blockers` | |
| `t:5473` waiting for a slot on a pause | reshaped | `SU::test_a_lane_waiting_for_a_slot_when_the_stop_fires_ends_stopped` | row `a pause` |

`## Where each name went`: add rows

- `| \`GRAFO_LOGGER\` (99) | the logger silenced for a graph's run | inside \`runs/adapters/grafo_graph_runner.py\`: \`GrafoGraphRunner.run\` |`
- `| \`run_until_killed\` (1366), \`build_dag_tree\` (1398) | the graph's wait and its nodes and edges | inside \`runs/adapters/grafo_graph_runner.py\`: \`GrafoGraphRunner.run\`, behind \`runs/application/ports/graph_runner.py\`: \`GraphRunner\` |`
- `| \`supervise\` (1439) | every lane as a graph node under the slots; the outcomes | \`runs/application/services/supervise_service.py\`: \`SuperviseService.supervise\`; the slot rule \`runs/application/logic/lane_slot.py\`: \`takes_a_slot\` (Findings 5, 33, 38) |`

`## Added`: one row per test not named in a reshaped row above: `TS1`, `GG8`, `GG14`, `GR1`-`GR4`, `SU11`, `SU17`,
`SD4`.

`## Findings`:

- Rewrite **5**: `collect_outcomes` takes the ids of the nodes that produced an output, not the `grafo` nodes; the
  adapter answers exactly those (`GG::test_a_node_answering_none_is_not_succeeded`). `Closed by card \`2fe248df\`.`
- Rewrite **33**: the lane and the base-only lane are synchronous and take no slot; `SuperviseService` takes one around
  every lane that drives subtasks or builds a base alone, for the whole call, and runs it on a worker thread; a story
  with nothing left answers its tip on the loop with no slot (`SU::test_a_story_with_nothing_left_takes_no_slot`).
  Every stop check `am`'s lanes made after taking the slot is made on entry. `Closed by card \`2fe248df\`.`
- Keep **34**'s text, its closing naming this card, and add the tests that close it:
  `SU::test_a_failed_blocker_leaves_the_stories_behind_it_pending_and_builds_no_base`,
  `SU::test_a_merged_story_runs_after_every_blocker_and_its_dependent_after_it`,
  `SU::test_a_done_merged_storys_dependent_waits_for_its_blockers`. `Closed by card \`2fe248df\`.`
- Add **38**: a lane runs on a worker thread, which cannot be stopped. When the graph's run is killed (a lane's
  `KeyboardInterrupt` or other `BaseException`) or cancelled, `supervise` ends at once, but another lane's thread runs on
  to its next stop check or its end, writing its rows, and the process's executor waits for it at exit; `am` cancelled
  that lane's agent where it stood and its rows stayed as they were. Whether the engine kills the walk's agents of an
  abandoned lane (through the stop, or a launch handle reaching the driver) belongs to whoever owns the process's exit.
  `the maintainer's call`.

## 8. Out of scope

- The milestone engine that calls `supervise` under `asyncio.run`, its `KeyboardInterrupt` handling, the integration
  after the graph, the run's payload and statuses: card 03.5.6.4 (`run_milestone`). The comments, `run_id` and
  `lease_token`: card `75120e02` (Finding 32).
- The adapter of `SubtaskDriver` (card `0a562e16`) and of `RunRecords` (card `67fd98f3`).
- Wiring `GrafoGraphRunner` and `SuperviseService` into the controller or the composition root: story S8.
- Killing an abandoned lane's agents on a kill (Finding 38).

## 9. Review focus (for the planner)

1. A lane waiting for its slot when the stop fires must still take the slot and end `stopped` without a drive, never
   `pending` and never driven (SU6): the slot is taken inside the node's work, after the graph started it.
2. A lane's `BaseException` must reach the caller at once through real `grafo`, which would otherwise swallow it and
   hang (GG12, SU7); a `CancelledError` must never be recorded as fatal.
3. The `grafo` logger is silenced before the first `grafo.Node` is built and restored on every exit, the `KeyError` of a
   bad blocker and a cancellation included (GG15).
4. A story with nothing left takes no slot and never runs on a thread, so `max_concurrent=1` never deadlocks behind it
   (SU9, SU10, SU11).
5. `finished` is one dict shared by every lane of one call and never by two calls; two calls share only `slots` (SU3,
   SU4).
