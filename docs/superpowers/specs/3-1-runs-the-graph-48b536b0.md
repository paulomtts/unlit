# 3.1 runs: the graph withholds only the dependents of a failed node: design

Card `48b536b0` (milestone M08 run ergonomics, story 3 "A stuck story stops alone"). Parent spec:
`docs/superpowers/specs/2026-12-16-m08-run-ergonomics-recut-design.md`, called **RCD** below; parent plan:
`docs/superpowers/plans/2026-12-16-m08-run-ergonomics-recut.md`, called **RCP** below. Neither file is in this
checkout's tree: read them with `git show docs/m08-recut-spec:<path>`.

## 0. Step limit (read first)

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

## 1. Goal

`GraphRunner.run`, after a node's work raises an `Exception`, still starts every node that does not depend on the
failed node. Only the failed node's dependents, direct or not, never start.

Today (`unlit/modules/runs/adapters/grafo_graph_runner.py:53-104`) `_Gates` keeps one `_failed` flag. The first
`Exception` sets it and wakes every held node, and each of them answers `None` without running. So an unrelated node
whose blockers answer after the error never starts. This card fixes that.

## 2. Inherited constraints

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

## 3. Observable behavior

The contract of `GraphRunner.run` (`unlit/modules/runs/application/ports/graph_runner.py:36-56`) changes in one
paragraph only. Everything else in it stays word for word in meaning: readiness, roots in `nodes` order, forwarding,
the `BaseException` path, cancellation, no time limit, empty `nodes`, `KeyError` for an unknown blocker, cycles,
nothing logged.

### 3.1 The rule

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

### 3.2 The new docstrings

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

### 3.3 What the implementation must keep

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

## 4. Error paths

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

## 5. Tests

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

## 6. Review Focus (for the planner)

1. A diamond behind the failed node: the withheld node must answer `None` once and the gate must not raise. Test 4.
2. Two failures in unrelated branches: both errors kept in order, only their own dependents withheld. Test 5.
3. A node with one failed and one answered blocker, in both orders. Test 3.
4. A root after an error always starts; a node whose blocker answers after the error starts. Test 1.
5. A node answering `None` withholds nobody. Existing `test_a_node_answering_none_is_not_succeeded`.

## 7. Out of scope

- The lanes' `stop.trigger` on an escalation (`LaneService`, `BaseOnlyLaneService`): card 3.2.
- The end-to-end proof through the real controller and `resume` (RCD 6.3): card 3.3.
- Any engine deviation section in `docs/project/engine-deviations.md`, the recordings in `tests/recordings/`, and
  `tests/scenario/`.
- Any change to `GraphRunner`'s signature or to callers of `GraphRunner.run`.

## 8. Files

- Modify: `unlit/modules/runs/application/ports/graph_runner.py` (docstring of `GraphRunner.run`).
- Modify: `unlit/modules/runs/adapters/grafo_graph_runner.py` (`_Gates`).
- Modify: `tests/modules/runs/adapters/test_grafo_graph_runner.py`.
- Modify: `docs/project/engine-test-map/test_orchestrate.md` (one test name in line 500).
