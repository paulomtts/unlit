# 03.5.5.4 runs: the graph of lanes and supervise — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Run a milestone's lanes as a graph — one node per census story, one edge per in-milestone blocker, every ready
lane at once under a shared budget of slots — behind a `GraphRunner` port with a plain-`asyncio` fake and a `grafo`
adapter, and fold what the lanes did into their outcomes in `SuperviseService.supervise`.

**Architecture:** A port (`runs/application/ports/graph_runner.py`: `GraphNode`, `GraphRun`, `GraphRunner`) states the
graph contract; `tests/fakes/fake_graph_runner.py` implements it in plain `asyncio`, `runs/adapters/grafo_graph_runner.py`
over `grafo` (silenced logger, `BaseException` kill, no node time limit). `runs/application/logic/lane_slot.py` decides
which story takes a slot; `runs/application/services/supervise_service.py` builds one node per story whose work runs
`LaneService.run` directly (no slot) or under `async with slots` on a worker thread, then calls `collect_outcomes`.

**Tech Stack:** Python 3.13, `asyncio` (`Semaphore`, `to_thread`, `Barrier`), `grafo` 0.3.6, pytest (no asyncio plugin:
tests drive coroutines with `asyncio.run`), `uv`, `ruff`, `xarch`.

**Spec:** `docs/superpowers/specs/03-5-5-4-runs-the-graph-2fe248df.md` (copied below under "The spec").

## Global Constraints

- Gates, all green at the end of the card: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`.
- No `#` comments in `unlit/` or `tests/` (tool directives `# noqa`, `# type: ignore`, `# pragma:` stay).
- Docstrings state the contract only: no `am`, no card ids, no history, no comparison.
- `grafo` is imported only in `unlit/modules/runs/adapters/`. The port, the service, the logic file and the fake never
  import it.
- Nothing outside `runs`, `unlit/kernel/stop.py` and `unlit/kernel/logic/short_id.py` is imported by the new app code.
- Tests: no private name (of `unlit` or of `grafo`: no `_timeout`, `_parent_events`, `_forward_map`); nothing skipped
  or xfailed; no wall clock; async tests use `asyncio.run`; waits are on `asyncio.Event`, `asyncio.Barrier`,
  `threading.Event` or `threading.Barrier`; a thread-side wait carries `HANG_GUARD = 30.0` seconds only so a broken
  test fails instead of hanging; no assertion depends on how long anything took; `asyncio.sleep(0)` is the only sleep.
- `tests/scenario/` is never edited; the pin `/home/mtts/Code/agent-manager-pin` is read only.
- Never loosen the profile, a guard, a gate or an existing test.
- Run `uv run xarch where <path>` before creating each new file; follow its answer if it differs from this plan.
- Every non-`left` row of `docs/project/engine-test-map/test_orchestrate.md` names tests that exist; every Findings
  entry ends with `Closed by card \`<8 hex>\``, `Milestone 5, the maintainer's call`, `Milestone 5: the replay` or
  `None, by design` (the regex in `tests/architecture/test_findings_name_their_closing.py`).
- Never run `pkill`/`killall`; stop a stuck test with `timeout 300 uv run pytest ...`.

## Review Focus

1. **A kill cancels the other running nodes before `run` raises**, not only when the event loop closes: `grafo`
   creates its worker tasks itself, so cancelling `executor.run()` leaves them running. The adapter tracks every node
   task it wraps and cancels them on a kill. Pinned by `GG::test_a_killed_run_has_cancelled_every_other_running_node_when_it_raises`
   (Task 4) and `GR::test_a_killed_run_has_cancelled_every_other_running_node_when_it_raises` (Task 3).
2. **Cancelling the caller cancels every running node before the cancelled `await` returns**, for the same reason.
   Pinned by `GG::test_cancelling_the_run_cancels_every_running_node`, which asserts inside the loop (Task 4).
3. **Errors are kept in the order they were raised, not the order of the nodes**: the first is the run's primary
   escalation. Pinned by `GR::test_errors_keep_the_order_they_were_raised_in` (Task 3).
4. **A slot is given back on every lane exit** (escalated, stopped, done, after waiting), so a budget shared by two
   calls never leaks. Pinned by `held == 0` in SU4 and `(held, waiting) == (0, 0)` in SU6 (Task 5).
5. **A blocker that names no census story** raises `KeyError` before any lane runs and nothing is journalled. Pinned
   by `SU::test_a_blocker_that_is_no_story_raises_before_any_lane` (Task 5).

---

## The spec

## 03.5.5.4 runs: the graph of lanes and supervise

Card `2fe248df`, story S5 ("The lanes") of milestone 5, after card `008d8ced` (the lane). Parent design:
`docs/superpowers/specs/2026-12-03-phase-03-milestone-5-runs-design.md` (cited as **M5**), and the phase design
`docs/superpowers/specs/2026-11-30-phase-03-engine-design.md` (cited as **P3**), sections 5, 6 and 7. Sibling specs:
`03-5-5-3-runs-the-lane-008d8ced.md` (the lane this card runs; its §4.5 hands the slot here) and
`03-5-5-2-runs-the-06229e10.md` (the base-only lane). Source: `am` at `74cc2a0`,
`/home/mtts/Code/agent-manager-pin/src/agent_manager/orchestrate.py` l. 1366-1538 (`run_until_killed`, `build_dag_tree`,
`supervise`), l. 99-101 (`GRAFO_LOGGER`), l. 1051-1080 and 1125-1215 (where `am`'s lanes take their slot), read only,
never imported. `orch:N` is a line of `orchestrate.py`, `t:N` a line of `am`'s `tests/test_orchestrate.py`. `grafo` is
the installed `0.3.6`.

### 1. Goal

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

### 2. Inherited constraints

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

### 3. What exists and is reused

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

### 4. Observable behaviour

#### 4.1 The port (`runs/application/ports/graph_runner.py`)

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

#### 4.2 The fake (`tests/fakes/fake_graph_runner.py`)

`FakeGraphRunner()`: a plain-`asyncio` implementation of §4.1 (no `grafo`), so service tests run lanes side by side.
It keeps `graphs: list[tuple[GraphNode, ...]]` (each `run` appends its `nodes`, first, before the §4.1.9 check) and
`calls: dict[str, dict[str, object]]` (each node's keyword arguments, recorded as it starts). Starting nodes in `nodes`
order as asyncio tasks, a node's task created when its last blocker answered and no node has raised (§4.1.3), the
kill (§4.1.5) and the cancellation (§4.1.6) are all as the contract says.

#### 4.3 The adapter (`runs/adapters/grafo_graph_runner.py`)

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

#### 4.4 Which lane takes a slot (`runs/application/logic/lane_slot.py`)

`takes_a_slot(story: StoryPlan, plan: SupervisorPlan) -> bool`: `True` when `story.id` is in `plan.planned` (a lane that
drives subtasks) or `builds_a_base_alone(story, plan.roots[story.id])` (a base-only lane); `False` for a story with
nothing left. A story missing from `plan.roots` raises `KeyError` (only reached for a story not in `plan.planned`).

This keeps `am`'s rule (`orch:1190-1191` returns the tip before `async with slots` at `orch:1211`; `base_only_lane` enters it at
`orch:1077`): a story with nothing left answers its tip without waiting for a slot, so its dependents are never held
behind lanes that have nothing to do with them.

#### 4.5 `SuperviseService` (`runs/application/services/supervise_service.py`)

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

### 5. Tests

Abbreviations for the map: `GR` is `tests/modules/runs/application/ports/test_graph_runner.py`, `GG` is
`tests/modules/runs/adapters/test_grafo_graph_runner.py`, `SU` is
`tests/modules/runs/application/services/test_supervise_service.py`, `TS` is
`tests/modules/runs/application/logic/test_lane_slot.py`.

#### 5.1 Unit: `TS` (the slot rule)

| # | Test | Proves |
|---|---|---|
| TS1 | `test_takes_a_slot` | parametrized: `a planned story` → `True`; `an open subtask-less story on a merged root` → `True`; `a done story` → `False`; `a closed subtask-less story on a merged root` → `False`; `an open subtask-less story on a tip root` → `False` |

#### 5.2 Unit: `GG` (the real `grafo`, plain async node functions defined in the test, no fakes)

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

#### 5.3 Integration: `GR` (the fake against the port)

| # | Test | Proves |
|---|---|---|
| GR1 | `test_the_graph_forwards_answers_and_joins` | §4.1.1-2: `a`, `b` → `c` (join) → `d`, one blocker with `forward_as=None`: `calls`, `succeeded`; `graphs == [tuple(nodes)]` |
| GR2 | `test_an_error_stops_new_starts_and_gates_dependents` | §4.1.3-4: as GG6 and GG7 in one graph |
| GR3 | `test_a_base_exception_ends_the_run_at_once` | §4.1.5: params as GG12 |
| GR4 | `test_an_empty_graph_and_a_bad_blocker` | §4.1.8-9: `run([])` answers empty; a blocker naming no node raises `KeyError` with no work called, the graph still journalled |

#### 5.4 Integration: `SU` (the service over `FakeGraphRunner` and a real `LaneService` over fakes)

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

#### 5.5 Integration: `SD` (existing `tests/modules/runs/application/ports/test_subtask_driver.py`)

`FakeSubtaskDriver`'s `drives` values may also be a callable `Callable[[StopSignal], SubtaskDrive]`: called with the
drive's `stop` after the journal entry and the trigger, on the drive's own thread; its answer is the drive's, and what it
raises propagates. Nothing the fake accepted before changes.

| # | Test | Proves |
|---|---|---|
| SD4 | `test_a_callable_answer_is_called_with_the_stop_after_the_journal_entry` | the callable sees the journal entry already written, gets the drive's stop, its answer is the drive's; a callable that raises `KeyboardInterrupt` raises it |

#### 5.6 What no test here proves

Real agents pausing mid-phase side by side (`t:3559`) and the run's stdout being one JSON line through the command line
(`t:3479`): the replay's `parallel_*`, `signals_*` and `live_*` families. A killed run's abandoned lane thread
(Finding 38).

### 6. Deviations

None. The slot rule is `am`'s (§4.4). `collect_outcomes` by ids (Finding 5) and the lanes on worker threads are cuts
inside the port, not behaviour a finished milestone shows differently; the one place they could show is Finding 38,
recorded and not decided here.

### 7. The test map (`docs/project/engine-test-map/test_orchestrate.md`)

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

### 8. Out of scope

- The milestone engine that calls `supervise` under `asyncio.run`, its `KeyboardInterrupt` handling, the integration
  after the graph, the run's payload and statuses: card 03.5.6.4 (`run_milestone`). The comments, `run_id` and
  `lease_token`: card `75120e02` (Finding 32).
- The adapter of `SubtaskDriver` (card `0a562e16`) and of `RunRecords` (card `67fd98f3`).
- Wiring `GrafoGraphRunner` and `SuperviseService` into the controller or the composition root: story S8.
- Killing an abandoned lane's agents on a kill (Finding 38).

### 9. Review focus (for the planner)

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

---

## Files

| File | Change | Responsibility |
|---|---|---|
| `unlit/modules/runs/application/logic/lane_slot.py` | create | `takes_a_slot(story, plan)`: which story's lane takes a slot |
| `tests/modules/runs/application/logic/test_lane_slot.py` | create | TS1 and the `KeyError` row |
| `tests/fakes/fake_subtask_driver.py` | modify | a scripted answer may be a callable `Callable[[StopSignal], SubtaskDrive]` |
| `tests/modules/runs/application/ports/test_subtask_driver.py` | modify | SD4 |
| `unlit/modules/runs/application/ports/graph_runner.py` | create | `NodeWork`, `GraphNode`, `GraphRun`, `GraphRunner` (the contract) |
| `tests/fakes/fake_graph_runner.py` | create | `FakeGraphRunner`: the contract in plain `asyncio` |
| `tests/modules/runs/graph_works.py` | create | test support: node works that record a timeline, steps, `Killed` |
| `tests/modules/runs/application/ports/test_graph_runner.py` | create | GR1-GR6 (the fake against the port) |
| `unlit/modules/runs/adapters/grafo_graph_runner.py` | create | `GrafoGraphRunner`: the contract over `grafo` |
| `tests/modules/runs/adapters/test_grafo_graph_runner.py` | create | GG1-GG16 (real `grafo`) |
| `unlit/modules/runs/application/services/supervise_service.py` | create | `SuperviseService.supervise` |
| `unlit/modules/runs/application/services/lane_service.py` | modify | one docstring clause |
| `tests/modules/runs/application/services/test_supervise_service.py` | create | SU1-SU18 |
| `docs/project/engine-test-map/test_orchestrate.md` | modify | abbreviations, 35 rows, where each name went, Added, Findings 5, 33, 34, 38 |
| `docs/project/engine-test-map/README.md` | modify | the `test_orchestrate.md` count row |

Task order: the port's only app user is `SuperviseService` (Task 5). After Tasks 3 and 4, `uv run xarch check --strict`
reports exactly one violation, `GraphRunner is a port that nothing else in the app names (dead-code)`, and so does
`tests/architecture/test_rules.py::test_the_architecture_holds` inside `uv run pytest -q`; Task 5 clears both. Every
other gate is green after every task.

---

### Task 1: The slot rule (`takes_a_slot`)

**Files:**
- Create: `unlit/modules/runs/application/logic/lane_slot.py`
- Test: `tests/modules/runs/application/logic/test_lane_slot.py`

**Interfaces:**
- Consumes: `builds_a_base_alone(story: StoryPlan, root_plan: RootPlan) -> bool`
  (`unlit/modules/runs/application/logic/builds_a_base_alone.py`); `SupervisorPlan.planned` (dict by story id) and
  `SupervisorPlan.roots`.
- Produces: `takes_a_slot(story: StoryPlan, plan: SupervisorPlan) -> bool` in
  `unlit.modules.runs.application.logic.lane_slot`.

- [ ] **Step 1: Check the placement**

Run: `uv run xarch where unlit/modules/runs/application/logic/lane_slot.py`
Expected: `part: application/logic/ in module 'runs'`, `tested by: unit tier: tests/modules/runs/application/logic/test_lane_slot.py`.

- [ ] **Step 2: Write the failing test**

Create `tests/modules/runs/application/logic/test_lane_slot.py`:

```python
import pytest

from tests.modules.runs.builders import a_story_plan, a_subtask_plan
from unlit.modules.runs.application.logic.lane_slot import takes_a_slot
from unlit.modules.runs.domain.stack import RootPlan
from unlit.modules.runs.domain.supervisor_plan import PlannedStory, SupervisorPlan

TIP = RootPlan(kind="tip", branch="m7/a1", blockers=("a",))
MERGED = RootPlan(kind="merged", branch="m7/base-j", blockers=("a", "b"))
PLANNED = a_story_plan("S", ["a"], "todo", [a_subtask_plan("s1")])
OPEN_ALONE = a_story_plan("J", ["a", "b"], "todo", [])
DONE = a_story_plan("D", ["a"], "done", [a_subtask_plan("d1", "done")])
CLOSED_ALONE = a_story_plan("C", ["a", "b"], "done", [])
TIP_ALONE = a_story_plan("T", ["a"], "todo", [])
MISSING = a_story_plan("M", ["a"], "todo", [])
PLAN = SupervisorPlan(
    stories=(PLANNED, OPEN_ALONE, DONE, CLOSED_ALONE, TIP_ALONE, MISSING),
    levels=((PlannedStory(story=PLANNED, level=1, bases={"s1": "m7/a1"}, tip="m7/s1"),),),
    roots={"S": TIP, "J": MERGED, "D": TIP, "C": MERGED, "T": TIP},
    tips={},
    rows={},
)


@pytest.mark.parametrize("story, takes", [
    pytest.param(PLANNED, True, id="a planned story"),
    pytest.param(OPEN_ALONE, True, id="an open subtask-less story on a merged root"),
    pytest.param(DONE, False, id="a done story"),
    pytest.param(CLOSED_ALONE, False, id="a closed subtask-less story on a merged root"),
    pytest.param(TIP_ALONE, False, id="an open subtask-less story on a tip root"),
])
def test_takes_a_slot(story, takes):
    assert takes_a_slot(story, PLAN) is takes


def test_a_story_missing_from_the_roots_raises_key_error():
    with pytest.raises(KeyError):
        takes_a_slot(MISSING, PLAN)
```

- [ ] **Step 3: Run it to verify it fails**

Run: `uv run pytest tests/modules/runs/application/logic/test_lane_slot.py -q`
Expected: FAIL, `ModuleNotFoundError: No module named 'unlit.modules.runs.application.logic.lane_slot'`.

- [ ] **Step 4: Write the implementation**

Create `unlit/modules/runs/application/logic/lane_slot.py`:

```python
from unlit.modules.runs.application.logic.builds_a_base_alone import builds_a_base_alone
from unlit.modules.runs.domain.census import StoryPlan
from unlit.modules.runs.domain.supervisor_plan import SupervisorPlan


def takes_a_slot(story: StoryPlan, plan: SupervisorPlan) -> bool:
    """Whether the lane of `story` holds a concurrency slot while it runs.

    True for a story `plan` holds a pending entry for (a lane that drives subtasks) and for a story that must build its
    merged base alone; False for a story with nothing left, which answers its tip without waiting for a slot. A story
    with no pending entry and missing from `plan.roots` raises `KeyError`.
    """
    return story.id in plan.planned or builds_a_base_alone(story, plan.roots[story.id])
```

- [ ] **Step 5: Run the tests and the gates**

Run: `uv run pytest tests/modules/runs/application/logic/test_lane_slot.py -q && uv run ruff check && uv run xarch check --strict`
Expected: `6 passed`; ruff `All checks passed!`; xarch `OK: no violations`.

- [ ] **Step 6: Commit**

```bash
git add unlit/modules/runs/application/logic/lane_slot.py tests/modules/runs/application/logic/test_lane_slot.py
git commit -m "feat(runs): takes_a_slot, the rule of which lane holds a concurrency slot"
```

---

### Task 2: `FakeSubtaskDriver` takes a callable answer

**Files:**
- Modify: `tests/fakes/fake_subtask_driver.py` (whole file)
- Test: `tests/modules/runs/application/ports/test_subtask_driver.py` (append SD4)

**Interfaces:**
- Consumes: nothing new.
- Produces: `FakeSubtaskDriver(drives: Mapping[str, SubtaskDrive | BaseException | Callable[[StopSignal], SubtaskDrive]] | None = None, journal: list[tuple] | None = None, triggers: Mapping[str, str] | None = None)`.
  A callable answer is called with the drive's `stop`, on the drive's own thread, after the journal entry and the
  trigger; its answer is the drive's, and what it raises propagates. Task 5's gates are such callables.

- [ ] **Step 1: Write the failing test**

Append to `tests/modules/runs/application/ports/test_subtask_driver.py`:

```python
def test_a_callable_answer_is_called_with_the_stop_after_the_journal_entry():
    journal: list[tuple] = []
    stop = StopSignal()
    interrupt = KeyboardInterrupt()
    seen: list[tuple[int, StopSignal, str | None]] = []

    def answering(given: StopSignal) -> SubtaskDrive:
        seen.append((len(journal), given, given.primary))
        return ESCALATED

    def interrupting(given: StopSignal) -> SubtaskDrive:
        raise interrupt

    port = FakeSubtaskDriver({"s1": answering, "s2": interrupting}, journal, triggers={"s1": "K"})

    answer = drive(port, "s1", stop)
    with pytest.raises(KeyboardInterrupt) as caught:
        drive(port, "s2", stop)

    assert answer is ESCALATED
    assert seen == [(1, stop, "K")]
    assert seen[0][1] is stop
    assert caught.value is interrupt
    assert [entry[1] for entry in journal] == ["s1", "s2"]
```

- [ ] **Step 2: Run it to verify it fails**

Run: `uv run pytest tests/modules/runs/application/ports/test_subtask_driver.py -q`
Expected: FAIL in `test_a_callable_answer_is_called_with_the_stop_after_the_journal_entry`: `assert answer is ESCALATED`
fails because the fake answers the function object itself.

- [ ] **Step 3: Write the implementation**

Replace `tests/fakes/fake_subtask_driver.py` with:

```python
from collections.abc import Callable, Mapping
from pathlib import Path

from unlit.kernel.stop import StopSignal
from unlit.modules.runs.domain.models import SubtaskRun
from unlit.modules.runs.domain.published import Card
from unlit.modules.runs.domain.resume import RunCheckpoint
from unlit.modules.runs.domain.steps import SubtaskDrive

ScriptedDrive = SubtaskDrive | BaseException | Callable[[StopSignal], SubtaskDrive]


class FakeSubtaskDriver:
    """`SubtaskDriver` answering each drive from `drives`, keyed by the subtask's card id.

    Each drive first appends `("drive", card.id, parent.id, subtask, repo_dir, commands, allow_no_verification, stop,
    resume_from)` to `journal` (the list given, kept as that very object, else a new list); then, when `card.id` is in
    `triggers`, triggers `stop` for the story `triggers[card.id]`, as another lane's escalation landing during the
    drive; then answers `drives[card.id]`: raising it when it is a `BaseException`, calling it with `stop` when it is
    callable (on the drive's own thread; its answer is the drive's and what it raises propagates), and
    `SubtaskDrive("done")` when the card has no entry.
    """

    def __init__(
        self,
        drives: Mapping[str, ScriptedDrive] | None = None,
        journal: list[tuple] | None = None,
        triggers: Mapping[str, str] | None = None,
    ) -> None:
        self.drives: dict[str, ScriptedDrive] = dict(drives or {})
        self.journal: list[tuple] = journal if journal is not None else []
        self.triggers: dict[str, str] = dict(triggers or {})

    def drive(
        self,
        *,
        card: Card,
        parent: Card,
        subtask: SubtaskRun,
        repo_dir: Path,
        commands: tuple[str, ...],
        allow_no_verification: bool,
        stop: StopSignal,
        resume_from: RunCheckpoint | None,
    ) -> SubtaskDrive:
        self.journal.append(("drive", card.id, parent.id, subtask, repo_dir, commands, allow_no_verification, stop, resume_from))
        if card.id in self.triggers:
            stop.trigger(self.triggers[card.id])
        answer = self.drives.get(card.id, SubtaskDrive("done"))
        if isinstance(answer, BaseException):
            raise answer
        if callable(answer):
            return answer(stop)
        return answer
```

- [ ] **Step 4: Run the tests**

Run: `uv run pytest tests/modules/runs/application/ports/test_subtask_driver.py tests/modules/runs/application/services/test_lane_service.py -q && uv run ruff check && uv run xarch check --strict`
Expected: all pass; ruff clean; xarch `OK: no violations`.

- [ ] **Step 5: Commit**

```bash
git add tests/fakes/fake_subtask_driver.py tests/modules/runs/application/ports/test_subtask_driver.py
git commit -m "test(runs): FakeSubtaskDriver answers a drive through a callable given the stop"
```

---

### Task 3: The port and its fake

**Files:**
- Create: `unlit/modules/runs/application/ports/graph_runner.py`
- Create: `tests/fakes/fake_graph_runner.py`
- Create: `tests/modules/runs/graph_works.py`
- Test: `tests/modules/runs/application/ports/test_graph_runner.py`

**Interfaces:**
- Consumes: nothing.
- Produces:
  - `unlit.modules.runs.application.ports.graph_runner`: `NodeWork = Callable[..., Awaitable[str | None]]`;
    `GraphNode(id: str, blockers: tuple[str, ...], work: NodeWork, forward_as: str | None = None)` (frozen dataclass);
    `GraphRun(succeeded: frozenset[str], errors: tuple[BaseException, ...])` (frozen dataclass);
    `class GraphRunner(Protocol): async def run(self, nodes: Sequence[GraphNode]) -> GraphRun`.
  - `tests.fakes.fake_graph_runner.FakeGraphRunner()` with `graphs: list[tuple[GraphNode, ...]]`,
    `calls: dict[str, dict[str, object]]`, `async run(nodes) -> GraphRun`.
  - `tests.modules.runs.graph_works`: `Killed(BaseException)`, `Step`, `a_node(node_id, work, *blockers) -> GraphNode`
    (`forward_as=f"from_{node_id}"`), `working(timeline, node_id, *steps, answers=True, raises=None) -> NodeWork`,
    `setting(event) -> Step`, `yielding(turns) -> Step`, `blocked(cancelled, node_id) -> Step`,
    `starts(timeline) -> list[str]`, `calls(timeline) -> dict[str, dict[str, object]]`, `events(timeline) -> list[tuple[str, str]]`.

- [ ] **Step 1: Check the placements**

Run:
```bash
uv run xarch where unlit/modules/runs/application/ports/graph_runner.py
uv run xarch where tests/fakes/fake_graph_runner.py
uv run xarch where tests/modules/runs/graph_works.py
uv run xarch where tests/modules/runs/application/ports/test_graph_runner.py
```
Expected: `application/ports/ in module 'runs'` (libraries: none); `kind: fake`; `kind: support`; the integration tier.

- [ ] **Step 2: Write the port**

Create `unlit/modules/runs/application/ports/graph_runner.py`:

```python
from collections.abc import Awaitable, Callable, Sequence
from dataclasses import dataclass
from typing import Protocol

NodeWork = Callable[..., Awaitable[str | None]]
"""A node's work: awaited at most once, with one keyword argument per forwarding blocker, answering a value or `None`."""


@dataclass(frozen=True)
class GraphNode:
    """One node of a graph.

    `blockers` are the ids of the nodes whose work must return before this one starts, in the order their answers are
    forwarded. `forward_as` names the keyword argument this node's answer is handed to each of its dependents under;
    `None` forwards nothing.
    """

    id: str
    blockers: tuple[str, ...]
    work: NodeWork
    forward_as: str | None = None


@dataclass(frozen=True)
class GraphRun:
    """What a graph's run did: `succeeded` holds the ids of the nodes whose work returned a value that is not `None`;
    `errors` holds every `Exception` a node's work raised, each the very object raised, in the order raised."""

    succeeded: frozenset[str]
    errors: tuple[BaseException, ...]


class GraphRunner(Protocol):
    """Runs a graph of nodes, every ready node at once, with no bound on how many run together and no time limit."""

    async def run(self, nodes: Sequence[GraphNode]) -> GraphRun:
        """Await each node's work at most once and say what the run did.

        A node with no blockers is ready at once, a node with blockers once every blocker's work returned; every ready
        node starts at once, roots in `nodes` order. A node is awaited with one keyword argument per blocker whose
        `forward_as` is not `None`, named `forward_as` and valued that blocker's answer; a node with several blockers
        runs once, after all of them.

        A work that raises an `Exception` adds it to `errors`; its dependents never start, nor theirs, and from then on
        no node that has not started starts, even one whose blockers all answered, while nodes already running run to
        their own end. The run returns once no node is running. A work that raises a `BaseException` that is neither an
        `Exception` nor an `asyncio.CancelledError` ends the run at once: every other running node is cancelled, and
        that exception (the first, when several) propagates as the very object raised once each cancelled node has
        unwound, never waiting for a node to finish its work. Cancelling the caller cancels every running node the same
        way and the `CancelledError` propagates. No node is cancelled for running long. An empty `nodes` runs nothing.
        A blocker id that names no node raises `KeyError` before any work is awaited; duplicate ids and cycles are the
        caller's to avoid. Nothing is written to any log.
        """
        ...
```

- [ ] **Step 3: Write the test support module**

Create `tests/modules/runs/graph_works.py`:

```python
import asyncio
from collections.abc import Awaitable, Callable

from unlit.modules.runs.application.ports.graph_runner import GraphNode, NodeWork

Step = Callable[[], Awaitable[object]]


class Killed(BaseException):
    """A `BaseException` that is neither an `Exception`, a `KeyboardInterrupt` nor a cancellation."""


def a_node(node_id: str, work: NodeWork, *blockers: str) -> GraphNode:
    return GraphNode(id=node_id, blockers=blockers, work=work, forward_as=f"from_{node_id}")


def working(
    timeline: list[tuple],
    node_id: str,
    *steps: Step,
    answers: bool = True,
    raises: BaseException | None = None,
) -> NodeWork:
    async def work(**forwarded: object) -> str | None:
        timeline.append(("start", node_id, forwarded))
        for step in steps:
            await step()
        if raises is not None:
            raise raises
        timeline.append(("answer", node_id))
        return f"out-{node_id}" if answers else None

    return work


def setting(event: asyncio.Event) -> Step:
    async def step() -> None:
        event.set()

    return step


def yielding(turns: int) -> Step:
    async def step() -> None:
        for _ in range(turns):
            await asyncio.sleep(0)

    return step


def blocked(cancelled: list[str], node_id: str) -> Step:
    async def step() -> None:
        try:
            await asyncio.Event().wait()
        except asyncio.CancelledError:
            cancelled.append(node_id)
            raise

    return step


def starts(timeline: list[tuple]) -> list[str]:
    return [entry[1] for entry in timeline if entry[0] == "start"]


def calls(timeline: list[tuple]) -> dict[str, dict[str, object]]:
    return {entry[1]: entry[2] for entry in timeline if entry[0] == "start"}


def events(timeline: list[tuple]) -> list[tuple[str, str]]:
    return [(entry[0], entry[1]) for entry in timeline]
```

- [ ] **Step 4: Write the failing tests**

Create `tests/modules/runs/application/ports/test_graph_runner.py`:

```python
import asyncio

import pytest

from tests.fakes.fake_graph_runner import FakeGraphRunner
from tests.modules.runs.graph_works import Killed, a_node, blocked, calls, setting, starts, working
from unlit.modules.runs.application.ports.graph_runner import GraphNode, GraphRun, GraphRunner


def test_the_graph_forwards_answers_and_joins():
    timeline: list[tuple] = []
    nodes = [
        a_node("a", working(timeline, "a")),
        GraphNode(id="b", blockers=(), work=working(timeline, "b"), forward_as=None),
        a_node("c", working(timeline, "c"), "a", "b"),
        a_node("d", working(timeline, "d"), "c"),
    ]
    fake = FakeGraphRunner()
    port: GraphRunner = fake

    run = asyncio.run(port.run(nodes))

    assert fake.calls == {"a": {}, "b": {}, "c": {"from_a": "out-a"}, "d": {"from_c": "out-c"}}
    assert calls(timeline) == fake.calls
    assert starts(timeline) == ["a", "b", "c", "d"]
    assert run == GraphRun(frozenset({"a", "b", "c", "d"}), ())
    assert fake.graphs == [tuple(nodes)]


def test_an_error_stops_new_starts_and_gates_dependents():
    timeline: list[tuple] = []
    b_started, a_raising = asyncio.Event(), asyncio.Event()
    error = RuntimeError("lane bug")
    nodes = [
        a_node("a", working(timeline, "a", b_started.wait, setting(a_raising), raises=error)),
        a_node("b", working(timeline, "b", setting(b_started), a_raising.wait)),
        a_node("c", working(timeline, "c"), "a", "b"),
        a_node("d", working(timeline, "d"), "b"),
        a_node("e", working(timeline, "e"), "c"),
    ]

    run = asyncio.run(FakeGraphRunner().run(nodes))

    assert starts(timeline) == ["a", "b"]
    assert run == GraphRun(frozenset({"b"}), (error,))
    assert run.errors[0] is error


@pytest.mark.parametrize("raised", [
    pytest.param(KeyboardInterrupt(), id="a KeyboardInterrupt"),
    pytest.param(Killed(), id="a plain BaseException"),
])
def test_a_base_exception_ends_the_run_at_once(raised):
    timeline: list[tuple] = []
    cancelled: list[str] = []
    b_running = asyncio.Event()
    nodes = [
        a_node("a", working(timeline, "a", b_running.wait, raises=raised)),
        a_node("b", working(timeline, "b", setting(b_running), blocked(cancelled, "b"))),
        a_node("c", working(timeline, "c"), "b"),
    ]

    with pytest.raises(type(raised)) as caught:
        asyncio.run(FakeGraphRunner().run(nodes))

    assert caught.value is raised
    assert cancelled == ["b"]
    assert starts(timeline) == ["a", "b"]


def test_a_killed_run_has_cancelled_every_other_running_node_when_it_raises():
    timeline: list[tuple] = []
    cancelled: list[str] = []
    b_running = asyncio.Event()
    killed = Killed()
    nodes = [
        a_node("a", working(timeline, "a", b_running.wait, raises=killed)),
        a_node("b", working(timeline, "b", setting(b_running), blocked(cancelled, "b"))),
    ]

    async def main() -> list[str]:
        with pytest.raises(Killed) as caught:
            await FakeGraphRunner().run(nodes)
        assert caught.value is killed
        return list(cancelled)

    assert asyncio.run(main()) == ["b"]


def test_an_empty_graph_and_a_bad_blocker():
    timeline: list[tuple] = []
    fake = FakeGraphRunner()
    bad = [a_node("b", working(timeline, "b"), "x")]

    empty = asyncio.run(fake.run([]))
    with pytest.raises(KeyError):
        asyncio.run(fake.run(bad))

    assert empty == GraphRun(frozenset(), ())
    assert timeline == []
    assert fake.graphs == [(), tuple(bad)]
    assert fake.calls == {}


def test_errors_keep_the_order_they_were_raised_in():
    timeline: list[tuple] = []
    b_raised = asyncio.Event()
    first, second = RuntimeError("b failed first"), RuntimeError("a failed second")
    nodes = [
        a_node("a", working(timeline, "a", b_raised.wait, raises=second)),
        a_node("b", working(timeline, "b", setting(b_raised), raises=first)),
    ]

    run = asyncio.run(FakeGraphRunner().run(nodes))

    assert run == GraphRun(frozenset(), (first, second))
```

- [ ] **Step 5: Run them to verify they fail**

Run: `uv run pytest tests/modules/runs/application/ports/test_graph_runner.py -q`
Expected: FAIL at collection, `ModuleNotFoundError: No module named 'tests.fakes.fake_graph_runner'`.

- [ ] **Step 6: Write the fake**

Create `tests/fakes/fake_graph_runner.py`:

```python
import asyncio
from collections.abc import Sequence

from unlit.modules.runs.application.ports.graph_runner import GraphNode, GraphRun


class FakeGraphRunner:
    """`GraphRunner` in plain `asyncio`, keeping the port's contract.

    Each `run` first appends its nodes, as a tuple, to `graphs`, then refuses a blocker that names no node with
    `KeyError`. Each node's work runs as its own task, created in `nodes` order once its last blocker answered and
    while no node has raised an `Exception`; its keyword arguments are recorded in `calls[node.id]` as it starts.
    A kill or a cancellation of the caller cancels every running node task, and waits for each to unwind, before it
    propagates.
    """

    def __init__(self) -> None:
        self.graphs: list[tuple[GraphNode, ...]] = []
        self.calls: dict[str, dict[str, object]] = {}

    async def run(self, nodes: Sequence[GraphNode]) -> GraphRun:
        given = tuple(nodes)
        self.graphs.append(given)
        by_id = {node.id: node for node in given}
        for node in given:
            for blocker in node.blockers:
                if blocker not in by_id:
                    raise KeyError(blocker)
        answers: dict[str, object] = {}
        errors: list[BaseException] = []
        started: set[str] = set()
        running: set[asyncio.Task[None]] = set()
        ended: asyncio.Queue[tuple[str, object, BaseException | None]] = asyncio.Queue()

        async def attend(node: GraphNode, forwarded: dict[str, object]) -> None:
            try:
                answer = await node.work(**forwarded)
            except asyncio.CancelledError:
                raise
            except BaseException as error:
                ended.put_nowait((node.id, None, error))
            else:
                ended.put_nowait((node.id, answer, None))

        def start_ready() -> None:
            if errors:
                return
            for node in given:
                if node.id in started or not all(blocker in answers for blocker in node.blockers):
                    continue
                forwarded = {
                    by_id[blocker].forward_as: answers[blocker]
                    for blocker in node.blockers
                    if by_id[blocker].forward_as is not None
                }
                self.calls[node.id] = forwarded
                started.add(node.id)
                task = asyncio.ensure_future(attend(node, dict(forwarded)))
                running.add(task)
                task.add_done_callback(running.discard)

        start_ready()
        settled = 0
        try:
            while settled < len(started):
                node_id, answer, error = await ended.get()
                settled += 1
                if error is None:
                    answers[node_id] = answer
                elif isinstance(error, Exception):
                    errors.append(error)
                else:
                    raise error
                start_ready()
        except BaseException:
            cancelled = list(running)
            for task in cancelled:
                task.cancel()
            if cancelled:
                await asyncio.wait(cancelled)
            raise
        return GraphRun(frozenset(node_id for node_id, answer in answers.items() if answer is not None), tuple(errors))
```

- [ ] **Step 7: Run the tests**

Run: `timeout 300 uv run pytest tests/modules/runs/application/ports/test_graph_runner.py -q`
Expected: `7 passed`.

- [ ] **Step 8: Run the gates**

Run: `uv run pytest -q --deselect tests/architecture/test_rules.py::test_the_architecture_holds && uv run ruff check; uv run xarch check --strict`
Expected: pytest (with that one test deselected) and ruff green. xarch reports exactly one violation,
`GraphRunner is a port that nothing else in the app names (dead-code)`: expected until Task 5. Any other violation is
fixed now. `tests/architecture/test_rules.py::test_the_architecture_holds` runs the same check inside `uv run pytest -q`, so it
fails with that same one violation until Task 5 (verified); that test is deselected here and in Task 4 only, never edited.

- [ ] **Step 9: Commit**

```bash
git add unlit/modules/runs/application/ports/graph_runner.py tests/fakes/fake_graph_runner.py tests/modules/runs/graph_works.py tests/modules/runs/application/ports/test_graph_runner.py
git commit -m "feat(runs): GraphRunner port and its plain-asyncio fake"
```

---

### Task 4: The `grafo` adapter

**Files:**
- Create: `unlit/modules/runs/adapters/grafo_graph_runner.py`
- Test: `tests/modules/runs/adapters/test_grafo_graph_runner.py`

**Interfaces:**
- Consumes: `GraphNode`, `GraphRun`, `NodeWork` (Task 3); `tests.modules.runs.graph_works` helpers (Task 3);
  `grafo.Node(coroutine=..., uuid=..., timeout=None)`, `await parent.connect(child, forward=name_or_None)`,
  `grafo.TreeExecutor(roots=[...])`, `await executor.run()`, `executor.errors`, `node.output` (all public in grafo 0.3.6).
- Produces: `GrafoGraphRunner()` with `async run(nodes: Sequence[GraphNode]) -> GraphRun` in
  `unlit.modules.runs.adapters.grafo_graph_runner`. It uses `grafo` as a module (`import grafo`; `grafo.Node`,
  `grafo.TreeExecutor`) so a test can patch both on the module.

- [ ] **Step 1: Check the placement**

Run: `uv run xarch where unlit/modules/runs/adapters/grafo_graph_runner.py`
Expected: `adapters/ in module 'runs'`, `libraries: sqlmodel, pygents, grafo`, `tested by: unit tier: tests/modules/runs/adapters/test_grafo_graph_runner.py`.

- [ ] **Step 2: Write the failing tests**

Create `tests/modules/runs/adapters/test_grafo_graph_runner.py`:

```python
import asyncio
import logging

import grafo
import pytest

from tests.modules.runs.graph_works import Killed, a_node, blocked, calls, events, setting, starts, working, yielding
from unlit.modules.runs.adapters.grafo_graph_runner import GrafoGraphRunner
from unlit.modules.runs.application.ports.graph_runner import GraphNode, GraphRun


class Captured(logging.Handler):
    def __init__(self) -> None:
        super().__init__()
        self.records: list[logging.LogRecord] = []

    def emit(self, record: logging.LogRecord) -> None:
        self.records.append(record)


def test_a_blocker_forwards_its_answer_to_its_dependent():
    timeline: list[tuple] = []
    nodes = [a_node("a", working(timeline, "a")), a_node("b", working(timeline, "b"), "a")]

    run = asyncio.run(GrafoGraphRunner().run(nodes))

    assert calls(timeline) == {"a": {}, "b": {"from_a": "out-a"}}
    assert run == GraphRun(frozenset({"a", "b"}), ())


def test_a_join_runs_once_after_every_blocker_with_each_answer():
    timeline: list[tuple] = []
    nodes = [
        a_node("a", working(timeline, "a")),
        a_node("b", working(timeline, "b")),
        a_node("c", working(timeline, "c"), "a", "b"),
        a_node("d", working(timeline, "d"), "c"),
    ]

    run = asyncio.run(GrafoGraphRunner().run(nodes))

    assert starts(timeline) == ["a", "b", "c", "d"]
    assert calls(timeline) == {"a": {}, "b": {}, "c": {"from_a": "out-a", "from_b": "out-b"}, "d": {"from_c": "out-c"}}
    assert run == GraphRun(frozenset({"a", "b", "c", "d"}), ())


def test_a_blocker_with_no_forward_name_forwards_nothing():
    timeline: list[tuple] = []
    nodes = [
        GraphNode(id="a", blockers=(), work=working(timeline, "a"), forward_as=None),
        a_node("b", working(timeline, "b"), "a"),
        a_node("c", working(timeline, "c")),
        a_node("d", working(timeline, "d"), "c"),
    ]

    run = asyncio.run(GrafoGraphRunner().run(nodes))

    assert calls(timeline) == {"a": {}, "c": {}, "b": {}, "d": {"from_c": "out-c"}}
    assert run == GraphRun(frozenset({"a", "b", "c", "d"}), ())


def test_every_root_starts_at_once_in_nodes_order():
    timeline: list[tuple] = []
    roots = asyncio.Barrier(3)
    nodes = [
        a_node("a", working(timeline, "a", roots.wait)),
        a_node("c", working(timeline, "c"), "a", "b"),
        a_node("b", working(timeline, "b", roots.wait)),
        a_node("e", working(timeline, "e", roots.wait)),
    ]

    run = asyncio.run(GrafoGraphRunner().run(nodes))

    order = events(timeline)
    assert starts(timeline) == ["a", "b", "e", "c"]
    assert order.index(("start", "c")) > max(order.index(("answer", "a")), order.index(("answer", "b")))
    assert calls(timeline)["c"] == {"from_a": "out-a", "from_b": "out-b"}
    assert run.succeeded == {"a", "b", "c", "e"}


def test_a_dependent_starts_when_its_blocker_answers_while_another_root_still_runs():
    timeline: list[tuple] = []
    c_started = asyncio.Event()
    nodes = [
        a_node("a", working(timeline, "a")),
        a_node("b", working(timeline, "b", c_started.wait)),
        a_node("c", working(timeline, "c", setting(c_started)), "a"),
    ]

    run = asyncio.run(GrafoGraphRunner().run(nodes))

    order = events(timeline)
    assert order.index(("start", "c")) < order.index(("answer", "b"))
    assert run == GraphRun(frozenset({"a", "b", "c"}), ())


def test_a_node_whose_blocker_raised_never_runs():
    timeline: list[tuple] = []
    error = RuntimeError("lane bug")
    nodes = [
        a_node("a", working(timeline, "a", yielding(1), raises=error)),
        a_node("b", working(timeline, "b")),
        a_node("c", working(timeline, "c"), "a", "b"),
        a_node("e", working(timeline, "e"), "c"),
    ]

    run = asyncio.run(GrafoGraphRunner().run(nodes))

    assert starts(timeline) == ["a", "b"]
    assert run == GraphRun(frozenset({"b"}), (error,))
    assert run.errors[0] is error


def test_after_an_error_no_node_that_has_not_started_starts():
    timeline: list[tuple] = []
    b_started, a_raising = asyncio.Event(), asyncio.Event()
    error = RuntimeError("lane bug")
    nodes = [
        a_node("a", working(timeline, "a", b_started.wait, setting(a_raising), raises=error)),
        a_node("b", working(timeline, "b", setting(b_started), a_raising.wait)),
        a_node("d", working(timeline, "d"), "b"),
    ]

    run = asyncio.run(GrafoGraphRunner().run(nodes))

    assert starts(timeline) == ["a", "b"]
    assert run == GraphRun(frozenset({"b"}), (error,))


def test_a_node_answering_none_is_not_succeeded():
    timeline: list[tuple] = []
    nodes = [a_node("a", working(timeline, "a", answers=False)), a_node("b", working(timeline, "b"), "a")]

    run = asyncio.run(GrafoGraphRunner().run(nodes))

    assert calls(timeline) == {"a": {}, "b": {"from_a": None}}
    assert run == GraphRun(frozenset({"b"}), ())


def test_the_four_node_shape_completes():
    timeline: list[tuple] = []
    b_answering = asyncio.Event()
    nodes = [
        a_node("a", working(timeline, "a", b_answering.wait, yielding(10))),
        a_node("b", working(timeline, "b", setting(b_answering))),
        a_node("d", working(timeline, "d"), "a"),
        a_node("c", working(timeline, "c"), "b", "d"),
    ]

    run = asyncio.run(GrafoGraphRunner().run(nodes))

    assert run == GraphRun(frozenset({"a", "b", "c", "d"}), ())
    assert calls(timeline)["c"] == {"from_b": "out-b", "from_d": "out-d"}


def test_every_node_is_built_with_no_time_limit_and_its_id(monkeypatch):
    built: list[tuple[object, object]] = []

    class Recording(grafo.Node):
        def __init__(self, *args, **kwargs):
            built.append((kwargs.get("uuid"), kwargs.get("timeout", "not given")))
            super().__init__(*args, **kwargs)

    monkeypatch.setattr(grafo, "Node", Recording)
    timeline: list[tuple] = []
    nodes = [a_node("a", working(timeline, "a")), a_node("b", working(timeline, "b"), "a")]

    run = asyncio.run(GrafoGraphRunner().run(nodes))

    assert built == [("a", None), ("b", None)]
    assert run.succeeded == {"a", "b"}


def test_an_empty_graph_builds_no_executor(monkeypatch):
    built: list[object] = []

    class Recording(grafo.TreeExecutor):
        def __init__(self, *args, **kwargs):
            built.append(kwargs.get("roots"))
            super().__init__(*args, **kwargs)

    monkeypatch.setattr(grafo, "TreeExecutor", Recording)

    empty = asyncio.run(GrafoGraphRunner().run([]))
    built_for_empty = list(built)
    one = asyncio.run(GrafoGraphRunner().run([a_node("a", working([], "a"))]))

    assert (empty, built_for_empty) == (GraphRun(frozenset(), ()), [])
    assert (one.succeeded, len(built)) == ({"a"}, 1)


@pytest.mark.parametrize("raised", [
    pytest.param(KeyboardInterrupt(), id="a KeyboardInterrupt"),
    pytest.param(Killed(), id="a plain BaseException"),
])
def test_a_base_exception_ends_the_run_at_once_and_cancels_the_other_nodes(raised):
    timeline: list[tuple] = []
    cancelled: list[str] = []
    b_running = asyncio.Event()
    nodes = [
        a_node("a", working(timeline, "a", b_running.wait, raises=raised)),
        a_node("b", working(timeline, "b", setting(b_running), blocked(cancelled, "b"))),
        a_node("c", working(timeline, "c"), "b"),
    ]

    with pytest.raises(type(raised)) as caught:
        asyncio.run(GrafoGraphRunner().run(nodes))

    assert caught.value is raised
    assert cancelled == ["b"]
    assert starts(timeline) == ["a", "b"]


def test_a_killed_run_has_cancelled_every_other_running_node_when_it_raises():
    timeline: list[tuple] = []
    cancelled: list[str] = []
    b_running = asyncio.Event()
    killed = Killed()
    nodes = [
        a_node("a", working(timeline, "a", b_running.wait, raises=killed)),
        a_node("b", working(timeline, "b", setting(b_running), blocked(cancelled, "b"))),
    ]

    async def main() -> list[str]:
        with pytest.raises(Killed) as caught:
            await GrafoGraphRunner().run(nodes)
        assert caught.value is killed
        return list(cancelled)

    assert asyncio.run(main()) == ["b"]


def test_cancelling_the_run_cancels_every_running_node():
    timeline: list[tuple] = []
    cancelled: list[str] = []
    a_running = asyncio.Event()
    nodes = [
        a_node("a", working(timeline, "a", setting(a_running), blocked(cancelled, "a"))),
        a_node("b", working(timeline, "b"), "a"),
    ]

    async def main() -> list[str]:
        task = asyncio.ensure_future(GrafoGraphRunner().run(nodes))
        await a_running.wait()
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task
        return list(cancelled)

    assert asyncio.run(main()) == ["a"]
    assert starts(timeline) == ["a"]


def test_a_blocker_that_names_no_node_raises_key_error_before_any_work():
    timeline: list[tuple] = []

    with pytest.raises(KeyError):
        asyncio.run(GrafoGraphRunner().run([a_node("b", working(timeline, "b"), "x")]))

    assert timeline == []


async def a_node_raises(runner: GrafoGraphRunner) -> None:
    run = await runner.run([a_node("a", working([], "a", raises=RuntimeError("lane bug")))])
    assert len(run.errors) == 1


async def a_node_is_killed(runner: GrafoGraphRunner) -> None:
    with pytest.raises(Killed):
        await runner.run([a_node("a", working([], "a", raises=Killed()))])


async def the_run_is_cancelled(runner: GrafoGraphRunner) -> None:
    a_running = asyncio.Event()
    task = asyncio.ensure_future(runner.run([a_node("a", working([], "a", setting(a_running), blocked([], "a")))]))
    await a_running.wait()
    task.cancel()
    with pytest.raises(asyncio.CancelledError):
        await task


async def a_blocker_names_no_node(runner: GrafoGraphRunner) -> None:
    with pytest.raises(KeyError):
        await runner.run([a_node("b", working([], "b"), "x")])


@pytest.mark.parametrize("scenario", [
    pytest.param(a_node_raises, id="a node raises"),
    pytest.param(a_node_is_killed, id="a node is killed"),
    pytest.param(the_run_is_cancelled, id="the run is cancelled"),
    pytest.param(a_blocker_names_no_node, id="a blocker names no node"),
])
def test_the_run_logs_nothing_and_restores_the_grafo_logger_level(scenario):
    logger = logging.getLogger("grafo")
    level, captured = logger.level, Captured()
    logger.setLevel(logging.DEBUG)
    logger.addHandler(captured)
    try:
        asyncio.run(scenario(GrafoGraphRunner()))
        after = logger.level
    finally:
        logger.removeHandler(captured)
        logger.setLevel(level)

    assert (captured.records, after) == ([], logging.DEBUG)
```

- [ ] **Step 3: Run them to verify they fail**

Run: `uv run pytest tests/modules/runs/adapters/test_grafo_graph_runner.py -q`
Expected: FAIL at collection, `ModuleNotFoundError: No module named 'unlit.modules.runs.adapters.grafo_graph_runner'`.

- [ ] **Step 4: Write the adapter**

Create `unlit/modules/runs/adapters/grafo_graph_runner.py`:

```python
import asyncio
import logging
from collections.abc import Awaitable, Sequence

import grafo

from unlit.modules.runs.application.ports.graph_runner import GraphNode, GraphRun, NodeWork

GRAFO_LOGGER = "grafo"
"""The logger `grafo` writes to; silenced for exactly the length of a run."""


class GrafoGraphRunner:
    """`GraphRunner` over `grafo`: one `grafo.Node` per node, with no time limit, one edge per blocker, and the nodes
    with no blockers as the executor's roots. Construction does nothing."""

    async def run(self, nodes: Sequence[GraphNode]) -> GraphRun:
        """Run `nodes` as the `GraphRunner` contract says.

        The `grafo` logger is set to `CRITICAL` before any node is built and its previous level is restored on every
        exit (a return, an exception, a kill, a cancellation). No executor is built when no node is a root. A node's
        `BaseException` that is neither an `Exception` nor a cancellation is re-raised at once, every other running
        node cancelled first; cancelling the caller cancels every running node. Either way the run returns once every
        cancelled node has unwound, never waiting for a node to finish its work.
        """
        logger = logging.getLogger(GRAFO_LOGGER)
        level = logger.level
        logger.setLevel(logging.CRITICAL)
        try:
            fatal: list[BaseException] = []
            killed = asyncio.Event()
            running: set[asyncio.Task[object]] = set()
            built = {
                node.id: grafo.Node(coroutine=_attended(node.work, fatal, killed, running), uuid=node.id, timeout=None)
                for node in nodes
            }
            forwards = {node.id: node.forward_as for node in nodes}
            roots = []
            for node in nodes:
                if not node.blockers:
                    roots.append(built[node.id])
                for blocker in node.blockers:
                    await built[blocker].connect(built[node.id], forward=forwards[blocker])
            if not roots:
                return GraphRun(frozenset(), ())
            executor = grafo.TreeExecutor(roots=roots)
            await _until_killed(executor.run(), killed, fatal, running)
            succeeded = frozenset(node_id for node_id, node in built.items() if node.output is not None)
            return GraphRun(succeeded, tuple(executor.errors))
        finally:
            logger.setLevel(level)


def _attended(
    work: NodeWork, fatal: list[BaseException], killed: asyncio.Event, running: set[asyncio.Task[object]],
) -> NodeWork:
    async def attend(**forwarded: object) -> str | None:
        task = asyncio.current_task()
        if task is not None:
            running.add(task)
        try:
            return await work(**forwarded)
        except BaseException as error:
            if not isinstance(error, (Exception, asyncio.CancelledError)):
                fatal.append(error)
                killed.set()
            raise
        finally:
            running.discard(task)

    return attend


async def _until_killed(
    work: Awaitable[object], killed: asyncio.Event, fatal: list[BaseException], running: set[asyncio.Task[object]],
) -> None:
    executing = asyncio.ensure_future(work)
    watcher = asyncio.ensure_future(killed.wait())
    try:
        await asyncio.wait({executing, watcher}, return_when=asyncio.FIRST_COMPLETED)
    except BaseException:
        await _cancelled(executing, running)
        raise
    finally:
        watcher.cancel()
    if fatal:
        await _cancelled(executing, running)
        raise fatal[0]
    await executing


async def _cancelled(executing: asyncio.Future[object], running: set[asyncio.Task[object]]) -> None:
    cancelled = [executing, *running]
    for task in cancelled:
        task.cancel()
    await asyncio.wait(cancelled)
```

- [ ] **Step 5: Run the tests**

Run: `timeout 300 uv run pytest tests/modules/runs/adapters/test_grafo_graph_runner.py -q`
Expected: `20 passed` (16 tests; GG12 has two rows, GG15 four). A hang means the kill or the
cancellation path is wrong: the `timeout` ends it.

- [ ] **Step 6: Run the gates**

Run: `uv run pytest -q --deselect tests/architecture/test_rules.py::test_the_architecture_holds && uv run ruff check; uv run xarch check --strict`
Expected: pytest (with that one test deselected, as in Task 3) and ruff green; xarch reports only the `GraphRunner` dead-code violation of Task 3. If xarch's
`pass-through` guard flags `GrafoGraphRunner.run`, stop and say so: `run` does more than forward.

- [ ] **Step 7: Commit**

```bash
git add unlit/modules/runs/adapters/grafo_graph_runner.py tests/modules/runs/adapters/test_grafo_graph_runner.py
git commit -m "feat(runs): GrafoGraphRunner, the graph over grafo: silenced, no time limit, a kill ends it at once"
```

---

### Task 5: `SuperviseService`

**Files:**
- Create: `unlit/modules/runs/application/services/supervise_service.py`
- Modify: `unlit/modules/runs/application/services/lane_service.py` (the class docstring, lines 29-35)
- Test: `tests/modules/runs/application/services/test_supervise_service.py`

**Interfaces:**
- Consumes: `takes_a_slot` (Task 1); callable drives of `FakeSubtaskDriver` (Task 2); `GraphNode`, `GraphRunner`,
  `NodeWork`, `FakeGraphRunner` and `Killed` (Task 3); `LaneService.run(story, *, plan, repo_dir, commands,
  allow_no_verification, task_digest, stop, finished) -> str`; `collect_outcomes(plan, succeeded, errors, finished)`;
  `short_id(card_id) -> str`.
- Produces: `SuperviseService(graph: GraphRunner, lane: LaneService)` with
  `async supervise(plan: SupervisorPlan, *, repo_dir: Path, commands: Sequence[str], allow_no_verification: bool,
  task_digest: str, max_concurrent: int, stop: StopSignal, slots: asyncio.Semaphore | None = None) -> list[LaneOutcome]`
  in `unlit.modules.runs.application.services.supervise_service`.

- [ ] **Step 1: Check the placement**

Run: `uv run xarch where unlit/modules/runs/application/services/supervise_service.py`
Expected: `application/services/ in module 'runs'`, `libraries: none`, integration tier
`tests/modules/runs/application/services/test_supervise_service.py`.

- [ ] **Step 2: Write the failing tests**

Create `tests/modules/runs/application/services/test_supervise_service.py`:

```python
import asyncio
import threading
from collections.abc import Callable, Mapping
from pathlib import Path
from typing import Literal

import pytest

from tests.fakes.fake_graph_runner import FakeGraphRunner
from tests.fakes.fake_run_records import FakeRunRecords
from tests.fakes.fake_runs_board import FakeRunsBoard
from tests.fakes.fake_subtask_driver import FakeSubtaskDriver, ScriptedDrive
from tests.fakes.fake_subtask_walker import FakeSubtaskWalker
from tests.fakes.fake_workflow_steps import FakeWorkflowSteps
from tests.modules.runs.builders import a_card_uuid, a_story_plan, a_subtask_plan
from tests.modules.runs.graph_works import Killed
from unlit.kernel.logic.short_id import short_id
from unlit.kernel.stop import StopSignal
from unlit.modules.runs.application.services.base_only_lane_service import BaseOnlyLaneService
from unlit.modules.runs.application.services.bases_service import BasesService
from unlit.modules.runs.application.services.lane_service import LaneService
from unlit.modules.runs.application.services.story_recorder_service import StoryRecorderService
from unlit.modules.runs.application.services.supervise_service import SuperviseService
from unlit.modules.runs.domain.census import StoryPlan
from unlit.modules.runs.domain.lane import LaneOutcome
from unlit.modules.runs.domain.models import StoryRun, SubtaskRun
from unlit.modules.runs.domain.stack import RootPlan
from unlit.modules.runs.domain.steps import SubtaskDrive, TipMerge
from unlit.modules.runs.domain.supervisor_plan import PlannedStory, SupervisorPlan

REPO = Path("/w/repo")
SUITE = ("uv run pytest",)
TASK_DIGEST = "task-digest-1"
BASE = "m7/base"
HANG_GUARD = 30.0
CLEAN = TipMerge(conflict=False, files=(), already_merged=False)
DONE = SubtaskDrive("done")
ESCALATED = SubtaskDrive("escalated", "review", "gave up")
A, B, C, D, E, F = (a_card_uuid(letter * 8) for letter in "abcdef")
J, N, Q, S, X = (a_card_uuid(digit * 8) for digit in "12345")
GHOST = a_card_uuid("99999999")
Gate = Callable[[StopSignal], SubtaskDrive]


class CountingSlots(asyncio.Semaphore):
    def __init__(self, value: int) -> None:
        super().__init__(value)
        self.held = 0
        self.peak = 0
        self.acquired = 0
        self.waiting = 0
        self.someone_waits = threading.Event()

    async def acquire(self) -> Literal[True]:
        if self.locked():
            self.waiting += 1
            self.someone_waits.set()
            try:
                await super().acquire()
            finally:
                self.waiting -= 1
        else:
            await super().acquire()
        self.held += 1
        self.acquired += 1
        self.peak = max(self.peak, self.held)
        return True

    def release(self) -> None:
        self.held -= 1
        super().release()


class InFlight:
    def __init__(self, slots: CountingSlots | None = None) -> None:
        self.lock = threading.Lock()
        self.now = 0
        self.seen: list[tuple[int, int | None]] = []
        self.slots = slots

    def meeting(self, barrier: threading.Barrier) -> Gate:
        def gate(stop: StopSignal) -> SubtaskDrive:
            with self.lock:
                self.now += 1
                self.seen.append((self.now, None if self.slots is None else self.slots.held))
            try:
                barrier.wait(HANG_GUARD)
            finally:
                with self.lock:
                    self.now -= 1
            return DONE

        return gate


class Parking:
    def __init__(self) -> None:
        self.paused = threading.Event()

    def pause(self) -> None:
        self.paused.set()


def meeting(barrier: threading.Barrier) -> Gate:
    def gate(stop: StopSignal) -> SubtaskDrive:
        barrier.wait(HANG_GUARD)
        return DONE

    return gate


def setting(event: threading.Event, answer: SubtaskDrive = DONE) -> Gate:
    def gate(stop: StopSignal) -> SubtaskDrive:
        event.set()
        return answer

    return gate


def waiting(event: threading.Event, answer: SubtaskDrive = DONE) -> Gate:
    def gate(stop: StopSignal) -> SubtaskDrive:
        assert event.wait(HANG_GUARD)
        return answer

    return gate


def a_story(story_id: str, *subtasks: str, blockers: tuple[str, ...] = (), status: str = "todo") -> StoryPlan:
    subtask_status = "done" if status == "done" else "todo"
    return a_story_plan(story_id, list(blockers), status, [a_subtask_plan(each, subtask_status) for each in subtasks])


def tip_of(story: StoryPlan) -> str:
    return f"m7/{story.subtasks[-1].id}" if story.subtasks else f"m7/tip-{short_id(story.id)}"


def root_of(story: StoryPlan, tips: Mapping[str, str]) -> RootPlan:
    blockers = tuple(story.blocked_by)
    if not blockers:
        return RootPlan(kind="base", branch=BASE, blockers=())
    if len(blockers) == 1:
        return RootPlan(kind="tip", branch=tips[blockers[0]], blockers=blockers)
    return RootPlan(kind="merged", branch=f"m7/base-{short_id(story.id)}", blockers=blockers)


def planned_of(story: StoryPlan, level: int, root: RootPlan, tip: str) -> PlannedStory:
    bases: dict[str, str] = {}
    base = root.branch
    for subtask in story.subtasks:
        bases[subtask.id] = base
        base = f"m7/{subtask.id}"
    return PlannedStory(story=story, level=level, bases=bases, tip=tip)


def rows_of(planned: PlannedStory) -> tuple[StoryRun, dict[str, SubtaskRun]]:
    story = planned.story
    subtasks = {
        subtask.id: SubtaskRun(
            card_id=subtask.id, branch=f"m7/{subtask.id}", base_branch=planned.bases[subtask.id], status="pending",
        )
        for subtask in story.subtasks
    }
    return StoryRun(card_id=story.id, title=story.title, level=planned.level, status="pending"), subtasks


def a_plan(*stories: StoryPlan) -> SupervisorPlan:
    tips = {story.id: tip_of(story) for story in stories}
    roots = {story.id: root_of(story, tips) for story in stories}
    depth: dict[str, int] = {}
    for story in stories:
        depth[story.id] = max((depth[blocker] + 1 for blocker in story.blocked_by), default=0)
    planned = [
        planned_of(story, depth[story.id], roots[story.id], tips[story.id])
        for story in stories
        if story.status != "done" and story.subtasks
    ]
    levels = tuple(
        tuple(each for each in planned if each.level == level) for level in sorted({each.level for each in planned})
    )
    rows = {each.story.id: rows_of(each) for each in planned}
    return SupervisorPlan(stories=tuple(stories), levels=levels, roots=roots, tips=tips, rows=rows)


def a_service(
    *plans: SupervisorPlan, drives: Mapping[str, ScriptedDrive] | None = None,
) -> tuple[SuperviseService, FakeGraphRunner, list[tuple]]:
    journal: list[tuple] = []
    records = FakeRunRecords(journal)
    board = FakeRunsBoard(journal=journal)
    tips: set[str] = set()
    for plan in plans:
        tips.update(plan.tips.values())
        for story in plan.stories:
            board.board.add_card(story.title, card_id=story.id)
            for subtask in story.subtasks:
                board.board.add_card(subtask.title, card_id=subtask.id, parent_id=story.id)
    steps = FakeWorkflowSteps(refs=dict.fromkeys(tips, True), merges=dict.fromkeys(tips, CLEAN), journal=journal)
    bases = BasesService(steps, FakeSubtaskWalker((), journal), records)
    driver = FakeSubtaskDriver(drives, journal)
    lane = LaneService(records, board, bases, BaseOnlyLaneService(bases, records), driver, StoryRecorderService)
    graph = FakeGraphRunner()
    return SuperviseService(graph, lane), graph, journal


def supervising(
    service: SuperviseService,
    plan: SupervisorPlan,
    stop: StopSignal,
    *,
    max_concurrent: int = 3,
    slots: asyncio.Semaphore | None = None,
):
    return service.supervise(
        plan, repo_dir=REPO, commands=SUITE, allow_no_verification=False, task_digest=TASK_DIGEST,
        max_concurrent=max_concurrent, stop=stop, slots=slots,
    )


def done(story_id: str, level: int, *completed: str, base: RootPlan | None = None) -> LaneOutcome:
    return LaneOutcome(kind="done", story=story_id, level=level, completed=completed, base=base)


def escalated(story_id: str, subtask: str, *, primary: bool = True) -> LaneOutcome:
    return LaneOutcome(
        kind="escalated", story=story_id, level=0, subtask=subtask, failed_phase="review", detail="gave up",
        primary=primary,
    )


def driven(journal: list[tuple]) -> list[str]:
    return [entry[1] for entry in journal if entry[0] == "drive"]


def steps_of(journal: list[tuple]) -> list[tuple[str, str]]:
    marks: list[tuple[str, str]] = []
    for entry in journal:
        if entry[0] == "drive":
            marks.append(("drive", entry[1]))
        elif entry[0] == "record_subtask" and entry[2].status == "done":
            marks.append(("done", entry[2].card_id))
        elif entry[0] == "ensure_worktree":
            marks.append(("base", entry[1]))
    return marks


def test_every_ready_story_runs_at_once_and_each_keeps_its_subtask_order():
    plan = a_plan(a_story(A, "a1", "a2"), a_story(B, "b1"), a_story(C, "c1"))
    together = meeting(threading.Barrier(3))
    service, _, journal = a_service(plan, drives={"a1": together, "b1": together, "c1": together})
    stop = StopSignal()

    outcomes = asyncio.run(supervising(service, plan, stop, max_concurrent=3))

    assert outcomes == [done(A, 0, "a1", "a2"), done(B, 0, "b1"), done(C, 0, "c1")]
    assert driven(journal).index("a1") < driven(journal).index("a2")
    assert sorted(driven(journal)) == ["a1", "a2", "b1", "c1"]
    assert (stop.triggered, stop.primary) == (False, None)


def test_no_more_than_max_concurrent_lanes_run():
    plan = a_plan(a_story(A, "a1"), a_story(B, "b1"), a_story(C, "c1"), a_story(D, "d1"))
    flight = InFlight()
    pairs = flight.meeting(threading.Barrier(2))
    service, _, _ = a_service(plan, drives=dict.fromkeys(["a1", "b1", "c1", "d1"], pairs))

    outcomes = asyncio.run(supervising(service, plan, StopSignal(), max_concurrent=2))

    assert max(now for now, _ in flight.seen) == 2
    assert len(flight.seen) == 4
    assert outcomes == [done(A, 0, "a1"), done(B, 0, "b1"), done(C, 0, "c1"), done(D, 0, "d1")]


def test_two_calls_sharing_one_semaphore_never_exceed_it_combined():
    first = a_plan(a_story(A, "a1"), a_story(B, "b1"), a_story(C, "c1"))
    second = a_plan(a_story(D, "d1"), a_story(E, "e1"), a_story(F, "f1"))
    slots = CountingSlots(2)
    flight = InFlight(slots)
    pairs = flight.meeting(threading.Barrier(2))
    service, _, _ = a_service(first, second, drives=dict.fromkeys(["a1", "b1", "c1", "d1", "e1", "f1"], pairs))
    stops = (StopSignal(), StopSignal())

    async def both() -> list[list[LaneOutcome]]:
        return await asyncio.gather(
            supervising(service, first, stops[0], max_concurrent=3, slots=slots),
            supervising(service, second, stops[1], max_concurrent=3, slots=slots),
        )

    outcomes = asyncio.run(both())

    assert outcomes == [
        [done(A, 0, "a1"), done(B, 0, "b1"), done(C, 0, "c1")],
        [done(D, 0, "d1"), done(E, 0, "e1"), done(F, 0, "f1")],
    ]
    assert len(flight.seen) == 6
    assert all(now <= held <= 2 for now, held in flight.seen)
    assert (slots.peak, slots.acquired, slots.held) == (2, 6, 0)


def test_an_escalation_in_one_sharing_call_leaves_the_other_its_slots():
    x_plan = a_plan(a_story(X, "x1"))
    y_plan = a_plan(a_story(A, "a1"), a_story(B, "b1"), a_story(C, "c1"))
    y_running = threading.Event()
    slots = CountingSlots(2)
    y_drive = setting(y_running)
    service, _, _ = a_service(
        x_plan, y_plan, drives={"x1": waiting(y_running, ESCALATED), "a1": y_drive, "b1": y_drive, "c1": y_drive},
    )
    x_stop, y_stop = StopSignal(), StopSignal()

    async def both() -> list[list[LaneOutcome]]:
        return await asyncio.gather(
            supervising(service, x_plan, x_stop, max_concurrent=3, slots=slots),
            supervising(service, y_plan, y_stop, max_concurrent=3, slots=slots),
        )

    x_outcomes, y_outcomes = asyncio.run(both())

    assert x_outcomes == [escalated(X, "x1")]
    assert y_outcomes == [done(A, 0, "a1"), done(B, 0, "b1"), done(C, 0, "c1")]
    assert (x_stop.primary, y_stop.triggered, y_stop.primary) == (X, False, None)
    assert (slots.peak, slots.held) == (2, 0)


def test_an_escalation_parks_the_running_lane_and_its_dependent_stays_pending():
    plan = a_plan(a_story(A, "a1"), a_story(B, "b1", "b2"), a_story(C, "c1", blockers=(A,)))
    b_running = threading.Event()
    agent = Parking()

    def b1(stop: StopSignal) -> SubtaskDrive:
        stop.register(agent)
        b_running.set()
        assert agent.paused.wait(HANG_GUARD)
        return SubtaskDrive("stopped", before_phase="verify")

    service, _, journal = a_service(plan, drives={"a1": waiting(b_running, ESCALATED), "b1": b1})
    stop = StopSignal()

    outcomes = asyncio.run(supervising(service, plan, stop, max_concurrent=3))

    assert outcomes == [
        escalated(A, "a1"),
        LaneOutcome(kind="stopped", story=B, level=0, subtask="b1", before_phase="verify"),
        LaneOutcome(kind="pending", story=C, level=1),
    ]
    assert sorted(driven(journal)) == ["a1", "b1"]
    assert (stop.triggered, stop.primary) == (True, A)


def first_escalates(stop: StopSignal) -> SubtaskDrive:
    return ESCALATED


def first_pauses(stop: StopSignal) -> SubtaskDrive:
    stop.request("pause")
    return SubtaskDrive("stopped", before_phase="verify")


@pytest.mark.parametrize("answer, first_outcome, primary, requested", [
    pytest.param(first_escalates, escalated(F, "f1"), F, None, id="an escalation"),
    pytest.param(
        first_pauses, LaneOutcome(kind="stopped", story=F, level=0, subtask="f1", before_phase="verify"), None, "pause",
        id="a pause",
    ),
])
def test_a_lane_waiting_for_a_slot_when_the_stop_fires_ends_stopped(answer, first_outcome, primary, requested):
    plan = a_plan(a_story(F, "f1"), a_story(N, "n1"), a_story(Q, "q1"))
    slots = CountingSlots(2)
    second_running = threading.Event()

    def first(stop: StopSignal) -> SubtaskDrive:
        assert slots.someone_waits.wait(HANG_GUARD)
        assert second_running.wait(HANG_GUARD)
        return answer(stop)

    service, _, journal = a_service(plan, drives={"f1": first, "n1": setting(second_running)})
    stop = StopSignal()

    outcomes = asyncio.run(supervising(service, plan, stop, max_concurrent=3, slots=slots))

    assert outcomes == [first_outcome, done(N, 0, "n1"), LaneOutcome(kind="stopped", story=Q, level=0, subtask="q1")]
    assert outcomes[2].before_phase is None
    assert sorted(driven(journal)) == ["f1", "n1"]
    assert (stop.triggered, stop.primary, stop.requested) == (True, primary, requested)
    assert (slots.acquired, slots.held, slots.waiting) == (3, 0, 0)


@pytest.mark.parametrize("raised", [
    pytest.param(KeyboardInterrupt(), id="a KeyboardInterrupt"),
    pytest.param(Killed(), id="a plain BaseException"),
])
def test_a_base_exception_in_one_lane_ends_supervise_at_once(raised):
    plan = a_plan(a_story(A, "a1"), a_story(B, "b1"))
    b_running, release, b_returned = threading.Event(), threading.Event(), threading.Event()
    returned_at_exit: list[bool] = []

    def a1(stop: StopSignal) -> SubtaskDrive:
        assert b_running.wait(HANG_GUARD)
        raise raised

    def b1(stop: StopSignal) -> SubtaskDrive:
        b_running.set()
        release.wait(HANG_GUARD)
        b_returned.set()
        return DONE

    service, _, journal = a_service(plan, drives={"a1": a1, "b1": b1})
    stop = StopSignal()

    async def releasing() -> list[LaneOutcome]:
        try:
            return await supervising(service, plan, stop, max_concurrent=2)
        finally:
            returned_at_exit.append(b_returned.is_set())
            release.set()

    try:
        with pytest.raises(type(raised)) as caught:
            asyncio.run(releasing())
    finally:
        release.set()

    assert caught.value is raised
    assert returned_at_exit == [False]
    assert not any(entry[0] == "record_story" and entry[1].status == "escalated" for entry in journal)
    assert (stop.triggered, stop.primary) == (False, None)


def test_a_story_starts_when_its_blocker_finishes_not_after_its_wave():
    plan = a_plan(a_story(A, "a1"), a_story(B, "b1"), a_story(C, "c1", blockers=(A,)))
    c_started = threading.Event()
    service, _, _ = a_service(plan, drives={"b1": waiting(c_started), "c1": setting(c_started)})

    outcomes = asyncio.run(supervising(service, plan, StopSignal(), max_concurrent=3))

    assert outcomes == [done(A, 0, "a1"), done(B, 0, "b1"), done(C, 1, "c1")]


def test_a_chain_finishes_with_one_slot():
    plan = a_plan(a_story(A, "a1"), a_story(B, "b1", blockers=(A,)), a_story(C, "c1", blockers=(B,)))
    service, _, journal = a_service(plan)

    outcomes = asyncio.run(supervising(service, plan, StopSignal(), max_concurrent=1))

    assert driven(journal) == ["a1", "b1", "c1"]
    assert outcomes == [done(A, 0, "a1"), done(B, 1, "b1"), done(C, 2, "c1")]


def test_a_story_behind_a_subtask_less_story_waits_for_the_blocker_beneath():
    plan = a_plan(a_story(A, "a1"), a_story(J, blockers=(A,)), a_story(C, "c1", blockers=(J,)))
    service, _, journal = a_service(plan)

    outcomes = asyncio.run(supervising(service, plan, StopSignal(), max_concurrent=1))

    assert steps_of(journal) == [("drive", "a1"), ("done", "a1"), ("drive", "c1"), ("done", "c1")]
    assert outcomes == [done(A, 0, "a1"), done(C, 2, "c1")]


def test_a_story_with_nothing_left_takes_no_slot():
    plan = a_plan(
        a_story(A, "a1", status="done"),
        a_story(B, "b1", status="done"),
        a_story(J, blockers=(A, B)),
        a_story(D, "d1", blockers=(A,), status="done"),
        a_story(S, "s1"),
    )
    slots = CountingSlots(1)
    service, _, journal = a_service(plan)

    outcomes = asyncio.run(supervising(service, plan, StopSignal(), max_concurrent=3, slots=slots))

    assert slots.acquired == 2
    assert [mark for mark in steps_of(journal) if mark[0] == "base"] == [("base", plan.roots[J].branch)]
    assert outcomes == [done(S, 0, "s1"), LaneOutcome(kind="done", story=J, level=None, base=plan.roots[J])]


def test_a_milestone_with_no_stories_has_nothing_to_run():
    plan = a_plan()
    service, graph, journal = a_service(plan)

    outcomes = asyncio.run(supervising(service, plan, StopSignal()))

    assert (outcomes, graph.graphs, journal) == ([], [()], [])


def test_each_story_is_a_node_forwarding_its_tip_to_its_dependents():
    plan = a_plan(a_story(A, "a1", status="done"), a_story(B, "b1", blockers=(A,)), a_story(C, "c1", blockers=(A, B)))
    service, graph, _ = a_service(plan)

    outcomes = asyncio.run(supervising(service, plan, StopSignal()))

    assert [(node.id, node.blockers, node.forward_as) for node in graph.graphs[0]] == [
        (A, (), "tip_aaaaaaaa"), (B, (A,), "tip_bbbbbbbb"), (C, (A, B), "tip_cccccccc"),
    ]
    assert graph.calls[C] == {"tip_aaaaaaaa": plan.tips[A], "tip_bbbbbbbb": plan.planned[B].tip}
    assert outcomes == [done(B, 1, "b1"), done(C, 2, "c1", base=plan.roots[C])]


MERGED_BEHIND_A = (
    a_story(A, "a1"), a_story(B, "b1", status="done"), a_story(C, "c1", blockers=(A, B)), a_story(E, "e1", blockers=(C,)),
)
ALONE_BEHIND_A = (
    a_story(A, "a1"), a_story(B, "b1", status="done"), a_story(J, blockers=(A, B)), a_story(D, "d1", blockers=(J,)),
)


@pytest.mark.parametrize("stories, expected", [
    pytest.param(MERGED_BEHIND_A, [(A, "escalated"), (C, "pending"), (E, "pending")], id="a merged story"),
    pytest.param(ALONE_BEHIND_A, [(A, "escalated"), (D, "pending")], id="a subtask-less merged story"),
])
def test_a_failed_blocker_leaves_the_stories_behind_it_pending_and_builds_no_base(stories, expected):
    plan = a_plan(*stories)
    service, _, journal = a_service(plan, drives={"a1": ESCALATED})
    stop = StopSignal()

    outcomes = asyncio.run(supervising(service, plan, stop))

    assert [(outcome.story, outcome.kind) for outcome in outcomes] == expected
    assert outcomes[0] == escalated(A, "a1")
    assert driven(journal) == ["a1"]
    assert [entry for entry in journal if entry[0] in ("ref_exists", "ensure_worktree", "merge_tip", "verify_suite")] == []
    assert stop.primary == A


def test_a_merged_story_runs_after_every_blocker_and_its_dependent_after_it():
    plan = a_plan(a_story(A, "a1"), a_story(B, "b1"), a_story(D, "d1", blockers=(A,)), a_story(C, "c1", blockers=(B, D)))
    b_driving = threading.Event()
    service, _, journal = a_service(plan, drives={"b1": setting(b_driving), "a1": waiting(b_driving)})

    outcomes = asyncio.run(supervising(service, plan, StopSignal()))

    marks = steps_of(journal)
    base = marks.index(("base", plan.roots[C].branch))
    assert marks.index(("done", "b1")) < base
    assert marks.index(("done", "d1")) < base < marks.index(("drive", "c1"))
    assert outcomes == [done(A, 0, "a1"), done(B, 0, "b1"), done(D, 1, "d1"), done(C, 2, "c1", base=plan.roots[C])]


@pytest.mark.parametrize("b1, marks, outcomes", [
    pytest.param(
        DONE, [("drive", "b1"), ("done", "b1"), ("drive", "e1"), ("done", "e1")],
        [done(B, 0, "b1"), done(E, 2, "e1")], id="B finishes",
    ),
    pytest.param(
        ESCALATED, [("drive", "b1")], [escalated(B, "b1"), LaneOutcome(kind="pending", story=E, level=2)],
        id="B escalates",
    ),
])
def test_a_done_merged_storys_dependent_waits_for_its_blockers(b1, marks, outcomes):
    plan = a_plan(
        a_story(A, "a1", status="done"),
        a_story(B, "b1"),
        a_story(C, "c1", blockers=(A, B), status="done"),
        a_story(E, "e1", blockers=(C,)),
    )
    service, _, journal = a_service(plan, drives={"b1": b1})

    answered = asyncio.run(supervising(service, plan, StopSignal()))

    assert steps_of(journal) == marks
    assert answered == outcomes


def test_a_story_missing_from_the_plans_roots_raises_before_any_lane():
    plan = a_plan(a_story(A, "a1"), a_story(B, "b1", blockers=(A,)))
    plan.roots.pop(B)
    service, graph, journal = a_service(plan)

    with pytest.raises(KeyError):
        asyncio.run(supervising(service, plan, StopSignal()))

    assert (graph.graphs, journal) == ([], [])


def test_a_blocker_that_is_no_story_raises_before_any_lane():
    plan = a_plan(a_story(A, "a1"), a_story(B, "b1", blockers=(A,)))
    plan.roots[B] = RootPlan(kind="tip", branch="m7/elsewhere", blockers=(GHOST,))
    service, graph, journal = a_service(plan)

    with pytest.raises(KeyError):
        asyncio.run(supervising(service, plan, StopSignal()))

    assert (len(graph.graphs), graph.calls, journal) == (1, {}, [])
```

- [ ] **Step 3: Run them to verify they fail**

Run: `uv run pytest tests/modules/runs/application/services/test_supervise_service.py -q`
Expected: FAIL at collection, `ModuleNotFoundError: No module named 'unlit.modules.runs.application.services.supervise_service'`.

- [ ] **Step 4: Write the service**

Create `unlit/modules/runs/application/services/supervise_service.py`:

```python
import asyncio
from collections.abc import Callable, Sequence
from functools import partial
from pathlib import Path

from unlit.kernel.logic.short_id import short_id
from unlit.kernel.stop import StopSignal
from unlit.modules.runs.application.logic.collect_outcomes import collect_outcomes
from unlit.modules.runs.application.logic.lane_slot import takes_a_slot
from unlit.modules.runs.application.ports.graph_runner import GraphNode, GraphRunner, NodeWork
from unlit.modules.runs.application.services.lane_service import LaneService
from unlit.modules.runs.domain.lane import LaneOutcome
from unlit.modules.runs.domain.supervisor_plan import SupervisorPlan


class SuperviseService:
    """Runs a milestone's lanes as a graph through `graph`, each story's lane being `lane`'s, and folds what the lanes
    did into one outcome per lane.

    A lane that drives subtasks or builds a merged base alone holds a concurrency slot for its whole run and runs on a
    worker thread, so every other lane keeps moving; it waits for its slot only once every blocker answered, so a chain
    never holds a slot while it waits. A story with nothing left answers its tip without a slot. A worker thread cannot
    be stopped: when the graph is killed or cancelled, `supervise` ends at once and does not wait for a lane's thread,
    which runs on to its next stop check or its end. Construction does nothing.
    """

    def __init__(self, graph: GraphRunner, lane: LaneService) -> None:
        self._graph = graph
        self._lane = lane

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
        """Run every story of `plan` as one graph node and answer the lanes' outcomes.

        The slots are `slots` when given, used as is, so calls handed the same one share one budget and `max_concurrent`
        sizes nothing; else a new semaphore of `max_concurrent` for this call. Each story of `plan.stories`, in census
        order, is a node: its blockers are `plan.roots[story.id].blockers` in their order, and its answer, the branch
        its lane answers, is forwarded to its dependents as `tip_<short id>`. A story missing from `plan.roots` raises
        `KeyError` before the graph runs and before any lane. A story that takes a slot (`takes_a_slot`) runs its lane
        under a slot on a worker thread; any other runs it on the loop with no slot. A lane's exceptions pass to the
        graph unchanged: an escalation or a stop keeps every story behind it from starting, and a lane's
        `BaseException` that is not an `Exception`, or a cancellation, propagates from here with nothing collected.

        Every lane of one call shares one `finished` mapping, never shared with another call. The answer is
        `collect_outcomes` over the stories whose node answered, the graph's errors in the order raised, and `finished`.
        """
        budget = asyncio.Semaphore(max_concurrent) if slots is None else slots
        finished: dict[str, LaneOutcome] = {}
        nodes: list[GraphNode] = []
        for story in plan.stories:
            blockers = plan.roots[story.id].blockers
            lane = partial(
                self._lane.run, story, plan=plan, repo_dir=repo_dir, commands=commands,
                allow_no_verification=allow_no_verification, task_digest=task_digest, stop=stop, finished=finished,
            )
            work = _slotted(lane, budget) if takes_a_slot(story, plan) else _on_the_loop(lane)
            nodes.append(GraphNode(id=story.id, blockers=blockers, work=work, forward_as=f"tip_{short_id(story.id)}"))
        run = await self._graph.run(nodes)
        return collect_outcomes(plan, run.succeeded, run.errors, finished)


def _on_the_loop(lane: Callable[[], str]) -> NodeWork:
    async def work(**tips: str) -> str:
        return lane()

    return work


def _slotted(lane: Callable[[], str], slots: asyncio.Semaphore) -> NodeWork:
    async def work(**tips: str) -> str:
        async with slots:
            return await asyncio.to_thread(lane)

    return work
```

- [ ] **Step 5: Change one clause of `LaneService`'s docstring**

In `unlit/modules/runs/application/services/lane_service.py`, replace

```
    through one recorder per call, built by `recorders` over `records`. The lane is synchronous and takes no concurrency
    slot: the caller holds one around `run` when it needs one, the paths that run no lane included. Construction does nothing.
```

with

```
    through one recorder per call, built by `recorders` over `records`. The lane is synchronous and takes no concurrency
    slot: the caller holds one around `run` when the lane runs work. Construction does nothing.
```

- [ ] **Step 6: Run the tests**

Run: `timeout 300 uv run pytest tests/modules/runs/application/services/test_supervise_service.py -q`
Expected: `22 passed` (18 tests; SU6, SU7, SU14, SU16 have two rows each). A hang means a slot or a gate is held:
the `timeout` ends it, and each gate's `HANG_GUARD` turns a lost wake-up into an escalated outcome the assertion shows.

- [ ] **Step 7: Run the gates**

Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green; xarch `OK: no violations` (the `GraphRunner` dead-code violation is gone: `SuperviseService` names
it). If `pass-through` or another guard flags `_on_the_loop`/`_slotted`, follow its `fix:` line without loosening
anything; if the fix would change behaviour, stop and say so.

- [ ] **Step 8: Commit**

```bash
git add unlit/modules/runs/application/services/supervise_service.py unlit/modules/runs/application/services/lane_service.py tests/modules/runs/application/services/test_supervise_service.py
git commit -m "feat(runs): SuperviseService runs every lane as a graph node under shared slots, lanes on worker threads"
```

---

### Task 6: The test map

**Files:**
- Modify: `docs/project/engine-test-map/test_orchestrate.md` (abbreviations l. 43-44; rows of `## Tests`; `## Where
  each name went` table; `## Added` table; Findings 5, 33, 34, new 38)
- Modify: `docs/project/engine-test-map/README.md:1274` (the `test_orchestrate.md` count row)

**Interfaces:**
- Consumes: every test name of Tasks 1-5.
- Produces: nothing code uses.

- [ ] **Step 1: The abbreviations**

In `docs/project/engine-test-map/test_orchestrate.md`, replace

```
`tests/modules/runs/application/services/test_lane_service.py`, `SD` is
`tests/modules/runs/application/ports/test_subtask_driver.py`.
```

with

```
`tests/modules/runs/application/services/test_lane_service.py`, `SD` is
`tests/modules/runs/application/ports/test_subtask_driver.py`, `GR` is
`tests/modules/runs/application/ports/test_graph_runner.py`, `GG` is
`tests/modules/runs/adapters/test_grafo_graph_runner.py`, `SU` is
`tests/modules/runs/application/services/test_supervise_service.py`, `TS` is
`tests/modules/runs/application/logic/test_lane_slot.py`.
```

- [ ] **Step 2: The 35 rows**

Replace each row whose note starts `card 03.5.5.4` (run `grep -n "card 03.5.5.4" docs/project/engine-test-map/test_orchestrate.md`:
35 lines) by the row below with the same `am` test name; each row stays where it is.

```
| `test_build_dag_tree_single_blocker_wires_edge:217` | reshaped | `GG::test_a_blocker_forwards_its_answer_to_its_dependent`, `GG::test_every_node_is_built_with_no_time_limit_and_its_id` | the edge and roots by behaviour, not `grafo`'s private fields |
| `test_build_dag_tree_multi_blocker_gets_an_edge_from_every_parent:238` | reshaped | `GG::test_a_join_runs_once_after_every_blocker_with_each_answer` |  |
| `test_build_dag_tree_no_forward_connects_without_kwarg:260` | reshaped | `GG::test_a_blocker_with_no_forward_name_forwards_nothing` | `forward` is each node's `forward_as` |
| `test_build_dag_tree_forward_returning_none_connects_without_kwarg:277` | reshaped | `GG::test_a_blocker_with_no_forward_name_forwards_nothing` |  |
| `test_build_dag_tree_roots_follow_items_order:298` | reshaped | `GG::test_every_root_starts_at_once_in_nodes_order` |  |
| `test_build_dag_tree_merged_item_still_forwards_to_its_dependent:313` | reshaped | `GG::test_a_join_runs_once_after_every_blocker_with_each_answer` |  |
| `test_build_dag_tree_empty_items:331` | reshaped | `GG::test_an_empty_graph_builds_no_executor` |  |
| `test_build_dag_tree_never_runs_an_item_whose_blocker_raised:335` | reshaped | `GG::test_a_node_whose_blocker_raised_never_runs` |  |
| `test_build_dag_tree_four_node_shape_completes:370` | reshaped | `GG::test_the_four_node_shape_completes` | the wall-clock gap is an event and loop turns |
| `test_every_story_of_a_level_runs_at_once_and_each_keeps_its_subtask_order:2394` | reshaped | `SU::test_every_ready_story_runs_at_once_and_each_keeps_its_subtask_order` |  |
| `test_at_most_max_concurrent_lanes_run:2434` | reshaped | `SU::test_no_more_than_max_concurrent_lanes_run` | the window is a barrier |
| `test_two_supervise_calls_sharing_one_semaphore_never_exceed_it_combined:2534` | reshaped | `SU::test_two_calls_sharing_one_semaphore_never_exceed_it_combined` |  |
| `test_an_escalation_in_one_sharing_call_leaves_the_other_its_slots:2598` | reshaped | `SU::test_an_escalation_in_one_sharing_call_leaves_the_other_its_slots` |  |
| `test_an_escalation_parks_the_other_lane_and_its_dependent_stays_pending:2837` | reshaped | `SU::test_an_escalation_parks_the_running_lane_and_its_dependent_stays_pending` |  |
| `test_stop_while_waiting_for_a_slot_ends_stopped:3002` | reshaped | `SU::test_a_lane_waiting_for_a_slot_when_the_stop_fires_ends_stopped` | row `an escalation` |
| `test_a_keyboard_interrupt_in_one_lane_cancels_the_other_and_propagates:3037` | reshaped | `GG::test_a_base_exception_ends_the_run_at_once_and_cancels_the_other_nodes`, `SU::test_a_base_exception_in_one_lane_ends_supervise_at_once` | the other lane's thread is not stopped (Finding 38) |
| `test_a_plain_base_exception_in_one_lane_cancels_the_other_and_propagates:3123` | reshaped | `GG::test_a_base_exception_ends_the_run_at_once_and_cancels_the_other_nodes`, `SU::test_a_base_exception_in_one_lane_ends_supervise_at_once` | Integrate never running is the engine's (card 03.5.6.4) |
| `test_cancelling_run_until_killed_cancels_the_work_it_awaits:3166` | reshaped | `GG::test_cancelling_the_run_cancels_every_running_node` |  |
| `test_a_story_starts_when_its_blocker_finishes_not_its_level:3223` | reshaped | `GG::test_a_dependent_starts_when_its_blocker_answers_while_another_root_still_runs`, `SU::test_a_story_starts_when_its_blocker_finishes_not_after_its_wave` |  |
| `test_a_chain_finishes_with_one_slot:3255` | moved | `SU::test_a_chain_finishes_with_one_slot` |  |
| `test_a_story_behind_a_subtask_less_story_waits_for_the_blocker_beneath:3279` | reshaped | `SU::test_a_story_behind_a_subtask_less_story_waits_for_the_blocker_beneath` |  |
| `test_a_milestone_with_no_stories_finishes_without_a_tree:3301` | reshaped | `SU::test_a_milestone_with_no_stories_has_nothing_to_run`, `GG::test_an_empty_graph_builds_no_executor` | the clean `done` that integrates is the engine's (card 03.5.6.4) |
| `test_every_node_has_no_timeout:3344` | reshaped | `GG::test_every_node_is_built_with_no_time_limit_and_its_id` |  |
| `test_each_blocker_forwards_its_tip_to_its_dependent:3371` | reshaped | `SU::test_each_story_is_a_node_forwarding_its_tip_to_its_dependents` |  |
| `test_a_lane_outlives_the_default_node_timeout:3420` | reshaped | `GG::test_every_node_is_built_with_no_time_limit_and_its_id` | no wall clock: a node built with `timeout=None` is never timed out by `grafo` |
| `test_only_orchestrate_imports_grafo:3460` | left | — | held by `xarch check --strict`: `grafo-only-in-runs` (`architecture/unlit/unlit.yaml:405`) and `adapters/`' libraries (l. 112); the service and the port are `libraries: none` |
| `test_a_lane_bug_keeps_stdout_one_json_line:3479` | reshaped | `GG::test_the_run_logs_nothing_and_restores_the_grafo_logger_level` | stdout through the command line is the replay's |
| `test_an_escalation_parks_running_lanes_and_blocks_new_ones:3559` | reshaped | `SU::test_an_escalation_parks_the_running_lane_and_its_dependent_stays_pending`, `GG::test_after_an_error_no_node_that_has_not_started_starts` | the parked agent is a registered stand-in; real pygents agents are the replay's |
| `test_a_merged_root_story_with_one_escalated_blocker_is_never_driven:4014` | reshaped | `SU::test_a_failed_blocker_leaves_the_stories_behind_it_pending_and_builds_no_base` | row `a merged story` |
| `test_a_merged_root_story_behind_an_edge_child_completes_instead_of_hanging:4047` | reshaped | `SU::test_a_merged_story_runs_after_every_blocker_and_its_dependent_after_it`, `GG::test_the_four_node_shape_completes` |  |
| `test_a_failed_blocker_leaves_the_merged_story_pending_and_builds_no_base:4334` | reshaped | `SU::test_a_failed_blocker_leaves_the_stories_behind_it_pending_and_builds_no_base` | row `a merged story` |
| `test_a_merged_storys_dependent_stays_pending_when_a_blocker_failed:4455` | reshaped | `SU::test_a_failed_blocker_leaves_the_stories_behind_it_pending_and_builds_no_base` | row `a merged story`: `E` |
| `test_a_subtask_less_merged_storys_dependent_stays_pending_when_a_blocker_failed:4480` | reshaped | `SU::test_a_failed_blocker_leaves_the_stories_behind_it_pending_and_builds_no_base` | row `a subtask-less merged story` |
| `test_a_done_merged_storys_dependent_waits_for_its_blockers:4506` | reshaped | `SU::test_a_done_merged_storys_dependent_waits_for_its_blockers` |  |
| `test_a_lane_waiting_for_a_slot_ends_stopped_on_a_pause:5473` | reshaped | `SU::test_a_lane_waiting_for_a_slot_when_the_stop_fires_ends_stopped` | row `a pause` |
```

Then: `grep -c "card 03.5.5.4" docs/project/engine-test-map/test_orchestrate.md` prints `0`.

- [ ] **Step 3: Where each name went**

Append these three rows at the end of the `## Where each name went` table (after the `preflight_board (2941)` row,
before the blank line and `Not built here:`):

```
| `GRAFO_LOGGER` (99) | the logger silenced for a graph's run | inside `runs/adapters/grafo_graph_runner.py`: `GrafoGraphRunner.run` |
| `run_until_killed` (1366), `build_dag_tree` (1398) | the graph's wait and its nodes and edges | inside `runs/adapters/grafo_graph_runner.py`: `GrafoGraphRunner.run`, behind `runs/application/ports/graph_runner.py`: `GraphRunner` |
| `supervise` (1439) | every lane as a graph node under the slots; the outcomes | `runs/application/services/supervise_service.py`: `SuperviseService.supervise`; the slot rule `runs/application/logic/lane_slot.py`: `takes_a_slot` (Findings 5, 33, 38) |
```

- [ ] **Step 4: Added**

Append these rows at the end of the `## Added` table (the last lines of the file):

```
| `TS::test_takes_a_slot` | which story's lane takes a slot: a planned story and a base-only story do, a story with nothing left does not |
| `TS::test_a_story_missing_from_the_roots_raises_key_error` | a story with no pending entry and no root is the caller's bug |
| `GG::test_a_node_answering_none_is_not_succeeded` | a node answering `None` still unblocks its dependent but is not in `succeeded` (Finding 5) |
| `GG::test_a_blocker_that_names_no_node_raises_key_error_before_any_work` | a bad graph raises before any work |
| `GG::test_a_killed_run_has_cancelled_every_other_running_node_when_it_raises` | a kill cancels the other running nodes before `run` raises, not only when the loop closes |
| `GR::test_the_graph_forwards_answers_and_joins` | the fake: forwarding, a join, a blocker forwarding nothing, the graph journalled |
| `GR::test_an_error_stops_new_starts_and_gates_dependents` | the fake: an error gates its dependents and stops new starts |
| `GR::test_a_base_exception_ends_the_run_at_once` | the fake: a kill propagates as the very object, the other node cancelled |
| `GR::test_a_killed_run_has_cancelled_every_other_running_node_when_it_raises` | the fake: the other nodes are cancelled before `run` raises |
| `GR::test_an_empty_graph_and_a_bad_blocker` | the fake: an empty graph answers empty; a bad blocker raises `KeyError` with no work, the graph still journalled |
| `GR::test_errors_keep_the_order_they_were_raised_in` | errors in the order raised, not the order of the nodes |
| `SU::test_a_story_with_nothing_left_takes_no_slot` | only lanes that drive subtasks or build a base alone take a slot (Finding 33) |
| `SU::test_a_story_missing_from_the_plans_roots_raises_before_any_lane` | a story missing from the plan's roots: `KeyError` before the graph runs, nothing journalled |
| `SU::test_a_blocker_that_is_no_story_raises_before_any_lane` | a blocker naming no census story: `KeyError` from the graph before any lane, nothing journalled |
| `SD::test_a_callable_answer_is_called_with_the_stop_after_the_journal_entry` | the fake driver's callable answer: called with the drive's stop after the journal entry and the trigger, a `KeyboardInterrupt` it raises propagated |
```

- [ ] **Step 5: Findings 5, 33, 34 and 38**

Replace Finding 5 (two lines starting `5. \`collect_outcomes\` takes the ids`) with:

```
5. `collect_outcomes` takes the ids of the nodes that produced an output, not the `grafo` nodes; the adapter answers
   exactly those (`GG::test_a_node_answering_none_is_not_succeeded`). Closed by card `2fe248df`.
```

Replace Finding 33 (the three lines starting `33. The base-only lane and the lane are synchronous`) with:

```
33. The lane and the base-only lane are synchronous and take no slot; `SuperviseService` takes one around every lane
    that drives subtasks or builds a base alone, for the whole call, and runs it on a worker thread; a story with
    nothing left answers its tip on the loop with no slot (`SU::test_a_story_with_nothing_left_takes_no_slot`). Every
    stop check made after taking the slot is made on entry. Closed by card `2fe248df`.
```

Replace Finding 34 (the three lines starting `34. What a whole run of merged-root stories shows`) with:

```
34. What a whole run of merged-root stories shows (a base built only after both blockers returned, a dependent started
    only after it, no lane started behind a failed blocker, the run's `bases` and statuses) is proved here only for the
    lane; the order and the gate are the graph's:
    `SU::test_a_failed_blocker_leaves_the_stories_behind_it_pending_and_builds_no_base`,
    `SU::test_a_merged_story_runs_after_every_blocker_and_its_dependent_after_it`,
    `SU::test_a_done_merged_storys_dependent_waits_for_its_blockers`. Closed by card `2fe248df`.
```

After Finding 37 (the entry ending `Milestone 5: the replay.`), add:

```
38. A lane runs on a worker thread, which cannot be stopped. When the graph's run is killed (a lane's
    `KeyboardInterrupt` or other `BaseException`) or cancelled, `supervise` ends at once, but another lane's thread runs
    on to its next stop check or its end, writing its rows, and the process's executor waits for it at exit; before,
    that lane's agent was cancelled where it stood and its rows stayed as they were. Whether the engine kills the walk's
    agents of an abandoned lane (through the stop, or a launch handle reaching the driver) belongs to whoever owns the
    process's exit. Milestone 5, the maintainer's call.
```

- [ ] **Step 6: The README count row**

Count the map:

```bash
python3 - <<'EOF'
text = open("docs/project/engine-test-map/test_orchestrate.md").read()
tests, added = text.split("\n## Tests\n")[1].split("\n## Added\n")
rows = [line for line in tests.splitlines() if line.startswith("| `test_")]
verdicts = [line.split("|")[2].strip() for line in rows]
added_rows = [line for line in added.splitlines() if line.startswith("| `")]
left = verdicts.count("left")
print(len(rows), len(rows) - left, left, verdicts.count("added") + len(added_rows))
EOF
```

Expected: four numbers, `376 <mapped> <left> <added>`, with `left` 34 fewer than before the card (`grep -c "| left |"`
before Step 2 gave the old count). In `docs/project/engine-test-map/README.md`, replace the `test_orchestrate.md` row
(line 1274) with the counted numbers and the card added to its card list:

```
| [test_orchestrate.md](test_orchestrate.md) | `tests/test_orchestrate.py` | `74a873fc`, `8742a042`, `977475a8`, `2fe248df` | 376 | <mapped> | <left> | <added> |
```

(`<mapped>`, `<left>`, `<added>` are the three numbers the script printed after `376`.)

- [ ] **Step 7: Run the gates**

Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green, `tests/architecture/test_map_rows_name_real_tests.py` and
`tests/architecture/test_findings_name_their_closing.py` included.

- [ ] **Step 8: Commit**

```bash
git add docs/project/engine-test-map/test_orchestrate.md docs/project/engine-test-map/README.md
git commit -m "docs(test-map): the graph and supervise rows, Findings 5, 33, 34 rewritten, 38 added"
```

---

## Self-review against the spec

1. **Spec coverage.** §4.1 port → Task 3 Step 2 (docstrings state every clause 1-10). §4.2 fake → Task 3 Step 6
   (`graphs` appended first, before the `KeyError`; `calls` recorded as each node starts). §4.3 adapter → Task 4
   (logger first and restored on every exit; `grafo.Node(coroutine=..., uuid=..., timeout=None)` in `nodes` order;
   `connect` per blocker in order with `forward=forward_as`; wrapper records fatal and sets `killed`; no roots, no
   executor; `run_until_killed` shape; answer from `node.output` and `executor.errors`). §4.4 → Task 1. §4.5 → Task 5
   (slots as given or new; nodes in census order with `KeyError` before the graph; work on the loop or under the slot
   on a worker thread; `collect_outcomes`; the `LaneService` docstring clause). §5.1-5.5 → TS1 Task 1, GG1-GG15 Task 4,
   GR1-GR4 Task 3, SU1-SU17 Task 5, SD4 Task 2. §7 → Task 6 (with Finding 38's closing written as the meta-test's
   regex requires: `Milestone 5, the maintainer's call`). §6: no deviation is added.
2. **Beyond the spec, on purpose.** The adapter and the fake cancel every running node task on a kill or a
   cancellation (contract §4.1.5-6): cancelling `executor.run()` alone leaves `grafo`'s worker tasks running until the
   loop closes. They then wait for those cancelled tasks to unwind (never for a node's work) before raising: a
   cancelled `grafo` worker logs while it unwinds, and without the wait that record lands after the logger level is
   restored (GG15 row `the run is cancelled` fails). Extra tests: GG16, GR5, GR6, SU18, TS's `KeyError` row; each is
   in `## Added`.
3. **Checked by running it.** Every code block of Tasks 1-5 was run in this worktree before the plan was written
   (then removed): the five test files pass (60 tests), and `pytest -q`, `ruff check`, `xarch check --strict` are
   green with them. Removing the node-task cancellation from the adapter fails GG13, GG16 and GG15's cancelled row.
   Tests that kill a run print asyncio's `Task exception was never retrieved` for `grafo`'s worker task on stderr; it is
   not a failure and nothing asserts on it.
4. **Placeholders.** None: Task 6 Step 6's numbers are computed by the script given, because the current README row
   is stale and the count depends on the map as it ends.
5. **Type consistency.** `GraphNode(id, blockers, work, forward_as)`, `GraphRun(succeeded, errors)`, `NodeWork`,
   `FakeGraphRunner.graphs/calls`, `takes_a_slot(story, plan)`, `ScriptedDrive` and `Killed` are spelt the same in
   every task that uses them.
6. **Review Focus.** Each of its five lines has its test in the owning task (Tasks 3, 4, 5).
<!-- task-pipeline: validated -->
