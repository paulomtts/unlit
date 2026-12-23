STEP LIMIT: never run the whole suite or whole folders in implement or review; run only the named tests, ruff and xarch; the verify step runs the gate.

## The spec

Copied verbatim from `docs/superpowers/specs/3-1-runs-the-graph-48b536b0.md` (headings one level down).

## 3.1 runs: the graph withholds only the dependents of a failed node: design

Card `48b536b0` (milestone M08 run ergonomics, story 3 "A stuck story stops alone"). Parent spec:
`docs/superpowers/specs/2026-12-16-m08-run-ergonomics-recut-design.md`, called **RCD** below; parent plan:
`docs/superpowers/plans/2026-12-16-m08-run-ergonomics-recut.md`, called **RCP** below. Neither file is in this
checkout's tree: read them with `git show docs/m08-recut-spec:<path>`.

### 0. Step limit (read first)

In EVERY step of this card (spec, plan, implement, review) never run the whole suite (no `uv run pytest -q -n 4`)
and never a whole folder such as `tests/` or `tests/modules`: a step has a 30-minute limit and the whole suite with
the run's temp folder on disk does not fit in it. Run only:

- `uv run pytest -q tests/modules/runs/adapters/test_grafo_graph_runner.py`
- `uv run pytest -q tests/architecture/test_map_rows_name_real_tests.py`
- `uv run ruff check`
- `uv run xarch check --strict`

The run's own verify step runs the full gate after review. The plan must open with this exact first line:

`STEP LIMIT: never run the whole suite or whole folders in implement or review; run only the named tests, ruff and xarch; the verify step runs the gate.`

Implement and review obey that line even where a methodology text says to run the project's whole suite.

### 1. Goal

`GraphRunner.run`, after a node's work raises an `Exception`, still starts every node that does not depend on the
failed node. Only the failed node's dependents, direct or not, never start.

Today (`unlit/modules/runs/adapters/grafo_graph_runner.py:53-104`) `_Gates` keeps one `_failed` flag. The first
`Exception` sets it and wakes every held node, and each of them answers `None` without running. So an unrelated node
whose blockers answer after the error never starts. This card fixes that.

### 2. Inherited constraints

- RCD 6.1 (lines 135-136): the stories that do not depend on the stuck one, directly or through other stories, keep
  running and keep starting; its dependents, and theirs, never start in this run.
- RCD 6.2 (lines 146-147): `GraphRunner.run`: after a node raises an `Exception`, its dependents never start, nor
  theirs; every other node starts when its blockers answered. `GrafoGraphRunner` follows (`_Gates` keeps the failed
  nodes, not one flag).
- RCP Task 3.1 (lines 283-285): a node starts when every blocker answered, and never when one of its blockers, direct
  or not, raised or never started. `_Gates` keeps the set of failed and withheld node ids in place of `_failed`.
- RCP Task 3.1 (lines 287-292): the tests and the "Fails with" of section 5 below.
- RCP Global Constraints (lines 22-35):
  - one card, at most about 300 changed lines of code and tests;
  - the three gates green on the card alone (run by the verify step, see section 0);
  - `uv run xarch where <path>` before creating or moving a file (this card creates no file);
  - no `#` comments in `unlit/` or `tests/` (tool directives stay); docstrings state the contract only;
  - tests run real code and fake only the edges; no new `Fake*` class; `architecture/unlit/unlit.yaml`, the guards and
    `tests/architecture/` are not edited;
  - nothing under `tests/scenario/` is edited; no workflow digest change; `SCHEMA_VERSION` stays 1;
  - temporary files only through `tempfile`, `tmp_path` or the sandbox of `tests/fakes/edges.py`;
  - a renamed test: update every row of `docs/project/engine-test-map/` that names it, in this card;
  - no test asserts on the wall clock; only `wait_until` waits on a deadline.
- Commit message: `feat(runs): a failed node withholds only its dependents` (RCP line 294), with the `Plan-Hash`
  trailer the card branch needs.

### 3. Observable behavior

The contract of `GraphRunner.run` (`unlit/modules/runs/application/ports/graph_runner.py:36-56`) changes in one
paragraph only. Everything else in it stays word for word in meaning: readiness, roots in `nodes` order, forwarding,
the `BaseException` path, cancellation, no time limit, empty `nodes`, `KeyError` for an unknown blocker, cycles,
nothing logged.

#### 3.1 The rule

Call a node **withheld** when one of its blockers raised an `Exception` or is itself withheld. Then:

1. A node that raises an `Exception` adds it to `errors` (in the order raised, as today). It is not in `succeeded`.
2. A withheld node is never awaited: its work is not called, it adds nothing to `errors`, and it is not in
   `succeeded`. That holds however far behind the failed node it is, and when it has other blockers that answered
   (before or after the failure).
3. A node that is not withheld starts as soon as every blocker answered, exactly as when no node fails. This holds
   for a node whose blockers answer after the error, and for a root (a root always starts at once).
4. Nodes already running when a node fails run to their own end; none is cancelled because of the `Exception`.
5. The run returns once no node is running and no node can start. A withheld node does not hold the run open.
6. Several failures in unrelated branches each withhold only their own dependents; every error is in `errors`.
7. A node that answers `None` (not an error) does not withhold anyone: its dependents start and get `None`
   forwarded, as today.

#### 3.2 The new docstrings

- `GraphRunner.run`, the paragraph starting "A work that raises an `Exception`": replace its first sentence's tail
  ("its dependents never start, nor theirs, and from then on no node that has not started starts, even one whose
  blockers all answered, while nodes already running run to their own end") with the rule of 3.1: the error is added
  to `errors`; a node never starts when one of its blockers, direct or not, raised or never started, even when its
  other blockers answered; every other node starts when its blockers answered; nodes already running run to their
  own end. Contract only: no history, no comparison with `am`.
- `_Gates` class docstring (`grafo_graph_runner.py:54-55`): replace "Once a work raises an `Exception`, every node
  still held answers `None` without running" with: a node that raised and every node behind it, directly or not, is
  kept as failed or withheld; a withheld node answers `None` without running; other nodes keep waiting for their
  blockers.
- `GrafoGraphRunner.run` docstring: unchanged unless the implementation makes a sentence untrue.

#### 3.3 What the implementation must keep

Not a design of the code, only the edges a correct change must respect (from the explore findings):

- `_Gates` holds a set of failed and withheld node ids in place of `_failed: bool`. On an `Exception` the failing
  node and all its transitive dependents (through `_dependents`) join the set at once, before the exception is
  re-raised, and each withheld node's turn is set so its held work wakes and answers `None`. No other node's turn is
  set by a failure.
- The walk through `_dependents` visits each node once, so a diamond or a cycle behind the failed node ends and the
  gate raises nothing.
- A woken node checks the set before running; a node in the set answers `None`.
- The `Exception` is still re-raised so `grafo` records it in `executor.errors`.
- `reachable()`, cycles, the `KeyError` raised while building `_dependents`, `_attended`, `_until_killed` and
  `_cancelled` are untouched.
- `GraphRunner`'s signature does not change, so no caller changes.

### 4. Error paths

| Condition | Result |
|---|---|
| A node raises an `Exception`; another node does not depend on it | The other node starts when its blockers answered and is in `succeeded` if it answers non-`None`. |
| A node raises; a node depends on it directly | Never started; not in `succeeded`; no extra error. |
| A node raises; a node is two or more steps behind it | Same as direct. |
| A node has one blocker that raised and one that answered, in either order | Never started. |
| A node is behind the failed node by two paths (diamond) | Never started, once; no exception from the gate. |
| Two nodes raise in unrelated branches | Both errors in `errors`, in the order raised; each withholds only its own dependents; an unrelated node still runs. |
| A node raises a `BaseException` that is not an `Exception` nor a cancellation | Unchanged: the run ends at once as today. |
| A blocker names no node | Unchanged: `KeyError` before any work. |

### 5. Tests

All in `tests/modules/runs/adapters/test_grafo_graph_runner.py`, **adapters tier**: they drive the real
`GrafoGraphRunner` over real `grafo` and real `asyncio`, faking nothing (`uv run xarch where` puts this file in the
adapters tier; the change is inside an adapter and its port's contract). Helpers come from
`tests/modules/runs/graph_works.py` (`a_node`, `working`, `setting`, `yielding`, `starts`). Ordering is driven with
`asyncio.Event`s and `yielding`, never sleeps or clocks.

1. **Rename** `test_after_an_error_no_node_that_has_not_started_starts` →
   `test_after_an_error_a_node_that_does_not_depend_on_it_still_starts`. Same graph: `a` waits for `b_started`, sets
   `a_raising`, raises `error`; `b` sets `b_started`, waits for `a_raising`, answers; `d` is blocked by `b`. New
   assertions: `starts(timeline) == ["a", "b", "d"]`; `run == GraphRun(frozenset({"b", "d"}), (error,))`.
   **Fails with** (before the change): `d` is not in `succeeded` (and `starts` lacks `d`). This is the card's failing
   test.
2. **Extend** `test_a_node_whose_blocker_raised_never_runs`: add `f` blocked by `e` (two steps behind `c`, three
   behind the failed `a`). Graph: `a` yields once then raises; `b` answers; `c` blocked by `a` and `b`; `e` by `c`;
   `f` by `e`. Assert `starts(timeline) == ["a", "b"]`, `run == GraphRun(frozenset({"b"}), (error,))`,
   `run.errors[0] is error`. It may pass before the change (the old flag withholds everything); it pins the
   transitive rule after it.
3. **New** `test_a_node_with_one_failed_and_one_answered_blocker_never_runs`, parametrized over the two orders, with
   ids `answered_first` and `raised_first`:
   - `answered_first`: `b` sets `b_answering` and answers; `a` waits for `b_answering`, then raises. Because setting
     an event does not yield, `b`'s answer is recorded before `a` resumes.
   - `raised_first`: `a` sets `a_raising` and raises; `b` waits for `a_raising`, then answers.
   - `c` is blocked by `a` and `b`. Assert `starts(timeline) == ["a", "b"]` and
     `run == GraphRun(frozenset({"b"}), (error,))`.
4. **New** (Review Focus) `test_a_node_behind_a_failed_node_by_two_paths_never_runs`: `a` raises after
   `yielding(1)`; `b` and `c` are blocked by `a`; `d` is blocked by `b` and `c`; `r` is a root that answers. Assert
   `starts(timeline) == ["a", "r"]` and `run == GraphRun(frozenset({"r"}), (error,))`.
5. **New** (Review Focus) `test_two_failures_each_withhold_only_their_own_dependents`: `a` raises at once with
   `first`; `b` waits for an event `a` sets before raising, then raises `second`; `x` is blocked by `a`, `y` by `b`;
   `c` waits for an event `b` sets before raising, then answers; `d` is blocked by `c`. Assert
   `starts(timeline) == ["a", "b", "c", "d"]` and `run == GraphRun(frozenset({"c", "d"}), (first, second))`.
   **Fails with** (before the change): `d` is not started.

Unchanged and still green: `test_errors_keep_the_order_they_were_raised_in`,
`test_a_node_answering_none_is_not_succeeded` (rule 3.1.7), the `BaseException`, cancellation, `KeyError`, cycle and
logger tests.

**Test map:** `docs/project/engine-test-map/test_orchestrate.md` line 500 (row
`test_an_escalation_parks_running_lanes_and_blocks_new_ones:3559`) names
`GG::test_after_an_error_no_node_that_has_not_started_starts`; change only that name to
`GG::test_after_an_error_a_node_that_does_not_depend_on_it_still_starts`. Leave the row's verdict and note (card 3.2
owns the escalation side). Line 410 names `test_a_node_whose_blocker_raised_never_runs`, which keeps its name. The
historical plan `docs/superpowers/plans/03-5-5-4-runs-the-graph-2fe248df.md` is not edited.
`tests/architecture/test_map_rows_name_real_tests.py` proves the row.

### 6. Review Focus (for the planner)

1. A diamond behind the failed node: the withheld node must answer `None` once and the gate must not raise. Test 4.
2. Two failures in unrelated branches: both errors kept in order, only their own dependents withheld. Test 5.
3. A node with one failed and one answered blocker, in both orders. Test 3.
4. A root after an error always starts; a node whose blocker answers after the error starts. Test 1.
5. A node answering `None` withholds nobody. Existing `test_a_node_answering_none_is_not_succeeded`.

### 7. Out of scope

- The lanes' `stop.trigger` on an escalation (`LaneService`, `BaseOnlyLaneService`): card 3.2.
- The end-to-end proof through the real controller and `resume` (RCD 6.3): card 3.3.
- Any engine deviation section in `docs/project/engine-deviations.md`, the recordings in `tests/recordings/`, and
  `tests/scenario/`.
- Any change to `GraphRunner`'s signature or to callers of `GraphRunner.run`.

### 8. Files

- Modify: `unlit/modules/runs/application/ports/graph_runner.py` (docstring of `GraphRunner.run`).
- Modify: `unlit/modules/runs/adapters/grafo_graph_runner.py` (`_Gates`).
- Modify: `tests/modules/runs/adapters/test_grafo_graph_runner.py`.
- Modify: `docs/project/engine-test-map/test_orchestrate.md` (one test name in line 500).

---

# 3.1 runs: the graph withholds only the dependents of a failed node — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** After a node's work raises an `Exception`, `GrafoGraphRunner.run` still starts every node that does not
depend on the failed node; only the failed node's dependents, direct or not, never start.

**Architecture:** `_Gates` in `unlit/modules/runs/adapters/grafo_graph_runner.py` replaces its one `_failed` flag with
a set `_withheld` of failed and withheld node ids, filled by a walk through `_dependents` that visits each node once.
The gate also catches the work's `Exception`, appends it to its own `errors` list and answers `None`, in place of
re-raising it to `grafo`; `GrafoGraphRunner.run` returns `gates.errors`. The port docstring of `GraphRunner.run`
states the new rule.

**Tech Stack:** Python 3.13, `asyncio`, `grafo` (pinned in `uv.lock`), pytest without an asyncio plugin (tests call
`asyncio.run`), `uv`, `ruff`, `xarch`.

**Spec:** `docs/superpowers/specs/3-1-runs-the-graph-48b536b0.md` (copied above under "The spec").

## Deviation from spec section 3.3 (read before Task 1)

Spec 3.3 says "The `Exception` is still re-raised so `grafo` records it in `executor.errors`". This plan does **not**
re-raise. The gate records the error itself, in the order raised, and answers `None`. Why:

- `grafo`'s worker (`.venv/lib/python3.13/site-packages/grafo/executor.py:158-164`) sets `self._stop` on any
  `Exception` a node raises, and a worker that takes a node off the queue after that (`executor.py:130-133`,
  `if node is None or self._stop.is_set(): ... break`) drops the node without running it.
- Every reachable node is a root of the executor, and each worker takes its first node on its first loop turn. A node
  that raises before it yields therefore runs before the later workers have taken their nodes, and `grafo` drops
  those nodes. They are roots or nodes that do not depend on the failed one, so this breaks spec rules 3.1.3 ("a
  root always starts at once") and 3.1.6.
- This was checked against the real code. With the change kept as "re-raise", tests 3 (`raised_first`) and 5 of
  spec section 5 still fail: `starts(timeline) == ["a"]`. With the gate catching the error, all of them pass.

`run.errors` keeps the same meaning: every `Exception`, the very object raised, in the order raised. `grafo` appends
in its `except` block and the gate appends in its own `except` block, so the order is the same. `GraphRunner`'s
signature and every caller stay unchanged. A `BaseException` that is not an `Exception` is not caught by
`except Exception`, so the kill path through `_attended` stays unchanged.

## Global Constraints

- One card, at most about 300 changed lines of code and tests (this plan is about 140).
- Run only: `uv run pytest -q tests/modules/runs/adapters/test_grafo_graph_runner.py`,
  `uv run pytest -q tests/architecture/test_map_rows_name_real_tests.py`, `uv run ruff check`,
  `uv run xarch check --strict`. Never `uv run pytest -q -n 4`, never a whole folder.
- `uv run xarch where <path>` before creating or moving a file. This card creates no file.
- No `#` comments in `unlit/` or `tests/` (tool directives `# noqa`, `# type: ignore`, `# pragma:` stay); docstrings
  state the contract only: no history, no comparison with `am`, no card ids.
- Tests run real code and fake only the edges; no new `Fake*` class; `architecture/unlit/unlit.yaml`, the guards and
  `tests/architecture/` are not edited.
- Nothing under `tests/scenario/` is edited; no workflow digest change; `SCHEMA_VERSION` stays 1.
- Temporary files only through `tempfile`, `tmp_path` or the sandbox of `tests/fakes/edges.py` (this card writes
  none).
- A renamed test: update every row of `docs/project/engine-test-map/` that names it, in this card.
- No test asserts on the wall clock; ordering is driven by `asyncio.Event`s and `yielding`, never sleeps.
- `GraphRunner`'s signature does not change; no caller of `GraphRunner.run` changes.
- Commit message: `feat(runs): a failed node withholds only its dependents`, with the `Plan-Hash` trailer of this
  card branch.
- Never use `pkill`, `killall` or `kill` with a pattern; stop a stuck test with `timeout 300 uv run pytest ...`.

## Review Focus

1. **A node that raises before it yields must not stop `grafo` from starting the other roots.** Expected: every
   root starts, and so does every node that does not depend on the failed one. Pinned by
   `test_two_failures_each_withhold_only_their_own_dependents` (`a` raises in its first step and `b`, `c` still
   start) and `test_a_node_with_one_failed_and_one_answered_blocker_never_runs[raised_first]`, both in Task 1.
2. **A diamond behind the failed node**: the withheld node answers `None` once and the gate raises nothing. Pinned by
   `test_a_node_behind_a_failed_node_by_two_paths_never_runs` (Task 1).
3. **Two failures in unrelated branches**: both errors kept in the order raised, and each withholds only its own
   dependents. Pinned by `test_two_failures_each_withhold_only_their_own_dependents` (Task 1).
4. **A node with one failed and one answered blocker, in either order**, never starts. Pinned by
   `test_a_node_with_one_failed_and_one_answered_blocker_never_runs` with ids `answered_first` and `raised_first`
   (Task 1).
5. **A node that answers `None` withholds nobody**, and a node whose blocker answers after the error still starts.
   Pinned by the existing `test_a_node_answering_none_is_not_succeeded` (kept as is) and the renamed
   `test_after_an_error_a_node_that_does_not_depend_on_it_still_starts` (Task 1).

---

## File Structure

- `unlit/modules/runs/application/ports/graph_runner.py`: the `GraphRunner` port. Only the docstring of
  `GraphRunner.run` changes (one paragraph).
- `unlit/modules/runs/adapters/grafo_graph_runner.py`: the `grafo` adapter. `_Gates` keeps the withheld set and
  the errors; `GrafoGraphRunner.run` reads `gates.errors`.
- `tests/modules/runs/adapters/test_grafo_graph_runner.py`: adapters-tier tests over the real `grafo` and real
  `asyncio`. One test is renamed and rewritten, one is extended, three are new.
- `docs/project/engine-test-map/test_orchestrate.md`: one test name in the row
  `test_an_escalation_parks_running_lanes_and_blocks_new_ones:3559`.

One task: the code change, its tests and the test-map row are one reviewable unit. A reviewer cannot approve the
tests without the code, and the renamed test needs the map row in the same commit.

---

### Task 1: A failed node withholds only its dependents

**Files:**
- Modify: `tests/modules/runs/adapters/test_grafo_graph_runner.py:126-156` (two existing tests) and add three tests
  after `test_after_an_error_a_node_that_does_not_depend_on_it_still_starts`
- Modify: `unlit/modules/runs/application/ports/graph_runner.py:44-46` (docstring paragraph)
- Modify: `unlit/modules/runs/adapters/grafo_graph_runner.py:48` (`GraphRun(..., tuple(gates.errors))`) and `:53-104`
  (`_Gates`)
- Modify: `docs/project/engine-test-map/test_orchestrate.md`, the row that starts with
  `` | `test_an_escalation_parks_running_lanes_and_blocks_new_ones:3559` `` (line 500 today)

**Interfaces:**
- Consumes: from `tests/modules/runs/graph_works.py`, unchanged:
  `a_node(node_id: str, work: NodeWork, *blockers: str) -> GraphNode` (forward name `from_<id>`),
  `working(timeline, node_id, *steps, answers=True, raises=None) -> NodeWork` (appends `("start", id, forwarded)`
  first, then runs each step, then raises `raises` or appends `("answer", id)` and returns `f"out-{id}"`),
  `setting(event) -> Step` (sets the event, does not yield), `yielding(turns) -> Step`,
  `starts(timeline) -> list[str]`. From the port: `GraphNode`, `GraphRun(succeeded: frozenset[str],
  errors: tuple[BaseException, ...])`.
- Produces: `GraphRunner.run`'s rule. After a node raises an `Exception`, a node starts when every blocker
  answered, and never when one of its blockers, direct or not, raised or never started. `_Gates` (private) gains
  `errors: list[Exception]` and `_withhold(failed: str) -> None`, and `_failed` is gone. Card 3.2 and card 3.3
  rely only on the port's contract, not on `_Gates`.

- [ ] **Step 1: Rewrite the renamed test and extend the transitive test**

In `tests/modules/runs/adapters/test_grafo_graph_runner.py`, replace lines 126-156 (the two functions
`test_a_node_whose_blocker_raised_never_runs` and `test_after_an_error_no_node_that_has_not_started_starts`) with
exactly:

```python
def test_a_node_whose_blocker_raised_never_runs():
    timeline: list[tuple] = []
    error = RuntimeError("lane bug")
    nodes = [
        a_node("a", working(timeline, "a", yielding(1), raises=error)),
        a_node("b", working(timeline, "b")),
        a_node("c", working(timeline, "c"), "a", "b"),
        a_node("e", working(timeline, "e"), "c"),
        a_node("f", working(timeline, "f"), "e"),
    ]

    run = asyncio.run(GrafoGraphRunner().run(nodes))

    assert starts(timeline) == ["a", "b"]
    assert run == GraphRun(frozenset({"b"}), (error,))
    assert run.errors[0] is error


def test_after_an_error_a_node_that_does_not_depend_on_it_still_starts():
    timeline: list[tuple] = []
    b_started, a_raising = asyncio.Event(), asyncio.Event()
    error = RuntimeError("lane bug")
    nodes = [
        a_node("a", working(timeline, "a", b_started.wait, setting(a_raising), raises=error)),
        a_node("b", working(timeline, "b", setting(b_started), a_raising.wait)),
        a_node("d", working(timeline, "d"), "b"),
    ]

    run = asyncio.run(GrafoGraphRunner().run(nodes))

    assert starts(timeline) == ["a", "b", "d"]
    assert run == GraphRun(frozenset({"b", "d"}), (error,))
```

- [ ] **Step 2: Add the three new tests**

Directly after `test_after_an_error_a_node_that_does_not_depend_on_it_still_starts` (before
`test_errors_keep_the_order_they_were_raised_in`), insert exactly the following. `answered_first` and `raised_first`
are module-level helpers that build the works of `a` and `b`. The test file already imports `pytest`,
`asyncio`, `a_node`, `setting`, `starts`, `working` and `yielding`.

```python
def answered_first(timeline: list[tuple], error: Exception) -> tuple:
    b_answering = asyncio.Event()
    return (
        working(timeline, "a", b_answering.wait, raises=error),
        working(timeline, "b", setting(b_answering)),
    )


def raised_first(timeline: list[tuple], error: Exception) -> tuple:
    a_raising = asyncio.Event()
    return (
        working(timeline, "a", setting(a_raising), raises=error),
        working(timeline, "b", a_raising.wait),
    )


@pytest.mark.parametrize("works", [
    pytest.param(answered_first, id="answered_first"),
    pytest.param(raised_first, id="raised_first"),
])
def test_a_node_with_one_failed_and_one_answered_blocker_never_runs(works):
    timeline: list[tuple] = []
    error = RuntimeError("lane bug")
    a_work, b_work = works(timeline, error)
    nodes = [a_node("a", a_work), a_node("b", b_work), a_node("c", working(timeline, "c"), "a", "b")]

    run = asyncio.run(GrafoGraphRunner().run(nodes))

    assert starts(timeline) == ["a", "b"]
    assert run == GraphRun(frozenset({"b"}), (error,))


def test_a_node_behind_a_failed_node_by_two_paths_never_runs():
    timeline: list[tuple] = []
    error = RuntimeError("lane bug")
    nodes = [
        a_node("a", working(timeline, "a", yielding(1), raises=error)),
        a_node("b", working(timeline, "b"), "a"),
        a_node("c", working(timeline, "c"), "a"),
        a_node("d", working(timeline, "d"), "b", "c"),
        a_node("r", working(timeline, "r")),
    ]

    run = asyncio.run(GrafoGraphRunner().run(nodes))

    assert starts(timeline) == ["a", "r"]
    assert run == GraphRun(frozenset({"r"}), (error,))


def test_two_failures_each_withhold_only_their_own_dependents():
    timeline: list[tuple] = []
    a_raising, b_raising = asyncio.Event(), asyncio.Event()
    first, second = RuntimeError("a failed first"), RuntimeError("b failed second")
    nodes = [
        a_node("a", working(timeline, "a", setting(a_raising), raises=first)),
        a_node("b", working(timeline, "b", a_raising.wait, setting(b_raising), raises=second)),
        a_node("c", working(timeline, "c", b_raising.wait)),
        a_node("x", working(timeline, "x"), "a"),
        a_node("y", working(timeline, "y"), "b"),
        a_node("d", working(timeline, "d"), "c"),
    ]

    run = asyncio.run(GrafoGraphRunner().run(nodes))

    assert starts(timeline) == ["a", "b", "c", "d"]
    assert run == GraphRun(frozenset({"c", "d"}), (first, second))
```

Why the orders hold: `setting` does not yield, and `Event.wait` on an event that is already set returns without
yielding. In `answered_first`, `b` sets `b_answering` and answers before `a` resumes. In `raised_first` and in the
two-failures test, `a` raises in its first loop turn, before any other node runs.

- [ ] **Step 3: Run the tests to verify they fail**

Run: `timeout 300 uv run pytest -q tests/modules/runs/adapters/test_grafo_graph_runner.py 2>&1 | grep -E "passed|failed|^FAILED"`

Expected: `3 failed, 24 passed`, with exactly these three failing:
- `test_after_an_error_a_node_that_does_not_depend_on_it_still_starts`: `starts` is `['a', 'b']`, `d` is missing.
  This is the card's failing test.
- `test_a_node_with_one_failed_and_one_answered_blocker_never_runs[raised_first]`: `starts` is `['a']`.
- `test_two_failures_each_withhold_only_their_own_dependents`: `starts` is `['a']`.

The `KeyboardInterrupt` traceback printed by the existing `test_a_base_exception_ends_the_run_at_once...` is
expected noise. That is why the command filters the output.

- [ ] **Step 4: Change the port docstring**

In `unlit/modules/runs/application/ports/graph_runner.py`, replace these three lines (44-46):

```python
        A work that raises an `Exception` adds it to `errors`; its dependents never start, nor theirs, and from then on
        no node that has not started starts, even one whose blockers all answered, while nodes already running run to
        their own end. The run returns once no node is running. A work that raises a `BaseException` that is neither an
```

with exactly:

```python
        A work that raises an `Exception` adds it to `errors`. A node never starts when one of its blockers, direct or
        not, raised or never started, even when its other blockers answered; every other node starts when its blockers
        answered, and nodes already running run to their own end. The run returns once no node is running and no node
        can start. A work that raises a `BaseException` that is neither an
```

The rest of the docstring stays word for word.

- [ ] **Step 5: Change `_Gates` and the run's errors**

In `unlit/modules/runs/adapters/grafo_graph_runner.py`:

(a) Line 48, replace

```python
            return GraphRun(succeeded, tuple(executor.errors))
```

with

```python
            return GraphRun(succeeded, tuple(gates.errors))
```

(b) Replace the whole `_Gates` class docstring and `__init__` (lines 53-65) with:

```python
class _Gates:
    """Holds each node's work back until every blocker returned. A work's `Exception` is caught and appended to
    `errors`, in the order raised, and that node answers `None`; the node and every node behind it, directly or not,
    are kept as failed or withheld. A withheld node answers `None` without running; other nodes keep waiting for their
    blockers. A blocker that names no node raises `KeyError`."""

    def __init__(self, nodes: Sequence[GraphNode]) -> None:
        self._nodes = {node.id: node for node in nodes}
        self._dependents: dict[str, list[str]] = {node.id: [] for node in nodes}
        for node in nodes:
            for blocker in node.blockers:
                self._dependents[blocker].append(node.id)
        self._turns = {node.id: asyncio.Event() for node in nodes}
        self._answers: dict[str, str | None] = {}
        self._withheld: set[str] = set()
        self.errors: list[Exception] = []
```

(c) Replace the whole `gated` method (lines 80-104) with `gated` plus a new `_withhold`:

```python
    def gated(self, node: GraphNode) -> NodeWork:
        async def work(**_: object) -> str | None:
            if node.blockers:
                await self._turns[node.id].wait()
                if node.id in self._withheld:
                    return None
            forwarded = {
                name: self._answers[blocker]
                for blocker in node.blockers
                if (name := self._nodes[blocker].forward_as) is not None
            }
            try:
                answer = await node.work(**forwarded)
            except Exception as error:
                self.errors.append(error)
                self._withhold(node.id)
                return None
            self._answers[node.id] = answer
            for dependent in self._dependents[node.id]:
                if all(blocker in self._answers for blocker in self._nodes[dependent].blockers):
                    self._turns[dependent].set()
            return answer

        return work

    def _withhold(self, failed: str) -> None:
        pending = [failed]
        while pending:
            node_id = pending.pop()
            if node_id in self._withheld:
                continue
            self._withheld.add(node_id)
            self._turns[node_id].set()
            pending.extend(self._dependents[node_id])
```

`reachable()`, `_attended`, `_until_killed`, `_cancelled` and the `KeyError` raised while `_dependents` is built stay
untouched. The `GrafoGraphRunner` class and `run` docstrings stay as they are: neither mentions how errors are
recorded, so neither sentence becomes untrue.

Notes for the implementer:
- `_withhold` skips a node it has already seen, so a diamond or a cycle behind the failed node ends.
- Setting a withheld node's turn wakes its held work. That work sees its id in `_withheld` and answers `None` without
  calling `node.work`. A node of a cycle is never built into the executor (`reachable()` leaves it out), so setting
  its turn does nothing.
- A failure sets no other node's turn. A node that answers `None` is still recorded in `_answers`, so its dependents
  start and get `None` forwarded, as before.

- [ ] **Step 6: Run the tests to verify they pass**

Run: `timeout 300 uv run pytest -q tests/modules/runs/adapters/test_grafo_graph_runner.py 2>&1 | grep -E "passed|failed|^FAILED"`

Expected: `27 passed`, no `FAILED` line.

- [ ] **Step 7: Rename the test in the test map**

In `docs/project/engine-test-map/test_orchestrate.md`, on the row that starts with
`` | `test_an_escalation_parks_running_lanes_and_blocks_new_ones:3559` `` (line 500 today), change only the text
`GG::test_after_an_error_no_node_that_has_not_started_starts` to
`GG::test_after_an_error_a_node_that_does_not_depend_on_it_still_starts`. Leave the verdict (`reshaped`), the other
test name and the note as they are. Do not edit the row that names `GG::test_a_node_whose_blocker_raised_never_runs`
(line 410): that test keeps its name. Do not edit `docs/superpowers/plans/03-5-5-4-runs-the-graph-2fe248df.md`.

Check that no other place still names the old test:

Run: `grep -rn "test_after_an_error_no_node_that_has_not_started_starts" --include=*.md --include=*.py . | grep -v "^./docs/superpowers/" | grep -v "^./.venv/"`

Expected: no output.

- [ ] **Step 8: Run the map test, ruff and xarch**

Run: `timeout 300 uv run pytest -q tests/architecture/test_map_rows_name_real_tests.py`
Expected: all passed.

Run: `uv run ruff check`
Expected: `All checks passed!`

Run: `timeout 300 uv run xarch check --strict`
Expected: exit code 0 and no violation or `strict:` finding.

Do not run the whole suite (see the STEP LIMIT line): the verify step runs it.

- [ ] **Step 9: Commit**

Copy the `Plan-Hash` trailer from the spec-and-plan commit on this branch:

Run: `git log --format='%h %(trailers:key=Plan-Hash)' -5`

Then commit with that hash in place of `<hash>`:

```bash
git add unlit/modules/runs/application/ports/graph_runner.py \
        unlit/modules/runs/adapters/grafo_graph_runner.py \
        tests/modules/runs/adapters/test_grafo_graph_runner.py \
        docs/project/engine-test-map/test_orchestrate.md
git commit -m "feat(runs): a failed node withholds only its dependents" -m "Plan-Hash: <hash>"
```

---

## Self-review against the spec

- Spec 0 (step limit): the first line of this plan; Steps 3, 6 and 8 run only the named commands.
- Spec 1, 3.1 rules 1-7: rule 1 by every error test (`errors`, not in `succeeded`); rule 2 by the transitive,
  two-blocker and diamond tests; rule 3 by the renamed test (a node whose blocker answers after the error) and the
  two-failures test (roots `b` and `c` start after `a` raised); rule 4 by the renamed test (`b` runs to its end); rule
  5 by every test returning (`asyncio.run` ends); rule 6 by the two-failures test; rule 7 by the existing
  `test_a_node_answering_none_is_not_succeeded`.
- Spec 3.2: port docstring (Step 4), `_Gates` docstring (Step 5b), `GrafoGraphRunner.run` unchanged (Step 5 note).
- Spec 3.3: the set in place of `_failed`, a walk that visits each node once, and each withheld node's turn set
  before control returns. A woken node checks the set. `reachable()`, `KeyError`, `_attended`, `_until_killed` and
  `_cancelled` stay untouched, and so does the signature. One point deviates, re-raising to `grafo`, with the
  reason given under "Deviation from spec section 3.3".
- Spec 4 (error paths): every row is pinned. The `BaseException` and `KeyError` rows are pinned by the existing tests,
  which are kept.
- Spec 5 (tests 1-5, with names, graphs and assertions as specified) and the test-map row: Steps 1, 2 and 7.
- Spec 6 (Review Focus): the Review Focus above, with one more line on top for the `grafo` stop.
- Spec 7 (out of scope): no lane service, controller, deviations page, recording or scenario file is touched.
- Spec 8 (files): the same four files.
<!-- task-pipeline: validated -->
