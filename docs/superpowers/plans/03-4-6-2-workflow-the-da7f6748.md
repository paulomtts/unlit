# 03.4.6.2 workflow: the thread bridge and the stop signal — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Bring `am`'s `runtime/bridge.py` over as `ThreadBridge` (`call_agent`, `call_step`, `current_handle`), make
`HarnessLauncher` hand each `Launch` the running bridge call's `LaunchHandle`, pin `RunDeps.stop` as the seventh
positional field, and write the reshaped tests, one new and one amended deviation section and three test maps.

**Architecture:** One new file, `unlit/modules/workflow/adapters/thread_bridge.py`, holding the class `ThreadBridge`
with three static methods over `asyncio.to_thread` and a class-level `threading.local` that binds a call's
`LaunchHandle` (from `harness`'s `contract/`) for its runner. `HarnessLauncher.launch` reads
`ThreadBridge.current_handle()` and falls back to a new `LaunchHandle()`. All tests are unit tier and start no real
process: a stub `Process` with `kill()` stands for what a launch attaches.

**Tech Stack:** Python 3.13, `asyncio`, `threading`, pytest (no `pytest-asyncio`), ruff, xarch (all through
`uv run ...`).

**Spec:** `docs/superpowers/specs/03-4-6-2-workflow-the-da7f6748.md` (card `da7f6748`). Read it first; this plan
argues from it. It names its parent designs (`docs/superpowers/specs/2026-12-03-phase-03-milestone-4-workflow-design.md`
§3-§7, `docs/superpowers/specs/2026-11-30-phase-03-engine-design.md` §5-§7) and `CLAUDE.md`, `AGENTS.md`,
`docs/project/testing.md`, `docs/project/engine-test-map/README.md`, `docs/project/engine-deviations.md`. The `am`
source is the pinned checkout `/home/mtts/Code/agent-manager-pin` (commit `74cc2a0`):
`src/agent_manager/runtime/bridge.py`, `tests/runtime/test_bridge.py`, `tests/runtime/test_stop_bridge.py`,
`tests/runtime/test_cancellation.py`. Read them; never edit or import them.

## Where this plan departs from the spec, and why

The code below was written on this card's base and run against all three gates (green), then removed. Two of the
spec's choices fail a check that may not be loosened, so the plan keeps the behaviour and changes only the form:

1. **`call_agent`, `call_step` and `current_handle` are static methods of a class `ThreadBridge`, not top-level
   functions.** `uv run xarch check --strict` reports a top-level function in `workflow/adapters/` as "a function at
   the top level, but adapters/ of modules/workflow holds classes (parts.adapters.holds)", a `strict:` failure (the
   same rule made `PoolCodec.seed_item` a static method on card `efdcbfa8`). The thread-local is the class attribute
   `ThreadBridge._bound`. Callers write `ThreadBridge.call_agent(...)`, `ThreadBridge.call_step(...)`,
   `ThreadBridge.current_handle()`. The map `test_bridge.md` names them so.
2. **A finding closed by a later card is written ``Closed by card `6215a331` (03.4.6.8).``, not "Closed by card
   03.4.6.8".** `tests/architecture/test_findings_name_their_closing.py` accepts only a card id of eight hex digits in
   backticks (its own test rejects ``Closed by card 03.2.1.3.``). A `left` row's note is not a finding, so it keeps the
   spec's form (`card 03.4.6.7`, `card 03.4.6.8`).

Everything else is the spec's: every rule of §4, the deviations of §5, every test of §6 in its named file, the three
maps of §7.

## Global Constraints

- Gates, all green at the end of every task: `timeout 600 uv run pytest -q`, `uv run ruff check`,
  `uv run xarch check --strict`.
- No `#` comments in `unlit/` or `tests/` (tool directives `# noqa`, `# type: ignore`, `# pragma:` stay).
- Docstrings state the contract only: no `am`, no history, no card ids, no spec section numbers.
- Placement by the profile: run `uv run xarch where <path>` before creating any file.
- `thread_bridge.py` imports no `pygents`; it imports `LaunchHandle` from `unlit.modules.harness.contract`.
- Unit tier: no real process, no I/O, no fakes; threads allowed. No private names imported in tests, nothing skipped
  or `xfail`.
- No wall clock: no `time.sleep`, no `asyncio.sleep` to order events, no assertion on a duration. Orderings are made by
  `threading.Event`s; a wait a bug could leave unset is `assert event.wait(HANG_GUARD)` or
  `assert await asyncio.to_thread(event.wait, HANG_GUARD)`, with `HANG_GUARD = 30.0` declared in the test file.
- No `pytest-asyncio`: every async test is a plain `def test_...` running an `async def scenario()` with
  `asyncio.run(...)`. Every scenario leaves no worker thread blocked when it returns (each blocking runner ends on its
  stub's `killed` event or a `release` event), or `asyncio.run` hangs at executor shutdown.
- Untouched: `unlit/kernel/stop.py`, `unlit/modules/harness/` (all of it), `unlit/modules/workflow/application/`,
  `unlit/modules/workflow/contract/`, `unlit/bootstrap/`, `docs/project/engine-test-map/README.md`, the existing tests
  of `test_harness_launcher.py` and `test_run_state.py` (only additions).
- `tests/scenario/` is frozen; the `am` checkout is read, never edited.
- Process safety: never `pkill`/`killall`/`kill` by pattern; stop a stuck run with `timeout`.

## Review Focus

1. **A reused pool thread keeps a stale handle** after a runner returns or raises: a later `call_step`, or any other
   code on that worker, must read `None`. Pinned in Task 1 by `test_a_call_returns_the_runners_result_and_binds_a_handle_only_inside_it`
   (`None` in a following `asyncio.to_thread(ThreadBridge.current_handle)`), `test_a_runner_exception_propagates_unchanged`
   (the same after a raise) and `test_call_step_runs_the_function_off_the_event_loop` (`None` inside a step).
2. **A cancel that lands before the runner attached anything** must still kill what it attaches later: the handle is
   made before the worker starts. Pinned in Task 1 by `test_a_process_attached_after_the_call_was_cancelled_is_killed_at_once`.
3. **Two concurrent calls share a handle**: cancelling one must leave the other's process unkilled and the other call
   able to return. Pinned in Task 1 by `test_cancelling_one_call_leaves_another_calls_process_alone`.
4. **A runner's own exception kills the handle**: only `CancelledError` kills it. Pinned in Task 1 by
   `test_a_runner_exception_propagates_unchanged` (`seen[0].killed` is `False`).
5. **A launch outside any bridge call** must keep getting a fresh unkilled handle per launch. Pinned in Task 2 by the
   existing, unchanged `test_every_launch_gets_a_fresh_unkilled_handle`, run in Task 2 Step 4.

---

### Task 1: `ThreadBridge`, its tests, and the `RunDeps` seventh-field pin

**Files:**
- Create: `unlit/modules/workflow/adapters/thread_bridge.py`
- Test (create): `tests/modules/workflow/adapters/test_thread_bridge.py`
- Test (modify, add only): `tests/modules/workflow/domain/test_run_state.py`

**Interfaces:**
- Consumes: `LaunchHandle` from `unlit.modules.harness.contract` (`LaunchHandle()`, `.attach(process)`, `.kill()`,
  `.killed`); `AgentPhaseFailed(phase, *, outcome, detail)` from `unlit.modules.workflow.domain.errors`; `RunDeps`
  from `unlit.modules.workflow.domain.run_state`; `StopSignal` from `unlit.kernel.stop`.
- Produces (Task 2 relies on these exact names):
  - `class ThreadBridge` in `unlit/modules/workflow/adapters/thread_bridge.py`
  - `ThreadBridge.current_handle() -> LaunchHandle | None` (static)
  - `async ThreadBridge.call_agent(runner: Callable[[Any, Any, Any], Any], phase: Any, context: Any, rendered: Any) -> Any` (static)
  - `async ThreadBridge.call_step(fn: Callable[..., Any], kwargs: Mapping[str, Any]) -> Any` (static)

- [ ] **Step 1: Check the placement**

Run: `uv run xarch where unlit/modules/workflow/adapters/thread_bridge.py && uv run xarch where tests/modules/workflow/adapters/test_thread_bridge.py`
Expected: the first says `part: adapters/ in module 'workflow'` and lists `any module's contract/` under `may import`;
the second says `kind: test, unit tier`.

- [ ] **Step 2: Write the failing bridge tests**

Create `tests/modules/workflow/adapters/test_thread_bridge.py`:

```python
import asyncio
import threading

import pytest

from unlit.modules.harness.contract import LaunchHandle
from unlit.modules.workflow.adapters.thread_bridge import ThreadBridge
from unlit.modules.workflow.domain.errors import AgentPhaseFailed

HANG_GUARD = 30.0


class Process:
    def __init__(self) -> None:
        self.kills = 0
        self.killed = threading.Event()

    def kill(self) -> None:
        self.kills += 1
        self.killed.set()


def test_cancelling_a_call_kills_its_process():
    process, started, finished = Process(), threading.Event(), threading.Event()

    def runner(phase, context, rendered):
        ThreadBridge.current_handle().attach(process)
        started.set()
        process.killed.wait(HANG_GUARD)
        finished.set()

    async def scenario():
        task = asyncio.create_task(ThreadBridge.call_agent(runner, None, {}, None))
        assert await asyncio.to_thread(started.wait, HANG_GUARD)
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task
        assert await asyncio.to_thread(finished.wait, HANG_GUARD)

    asyncio.run(scenario())

    assert process.kills == 1


def test_cancelling_one_call_leaves_another_calls_process_alone():
    processes = {"a": Process(), "b": Process()}
    started = {"a": threading.Event(), "b": threading.Event()}
    release = threading.Event()

    def make_runner(key):
        def runner(phase, context, rendered):
            ThreadBridge.current_handle().attach(processes[key])
            started[key].set()
            if key == "a":
                processes[key].killed.wait(HANG_GUARD)
                return "a-done"
            release.wait(HANG_GUARD)
            return "b-done"

        return runner

    async def scenario():
        a = asyncio.create_task(ThreadBridge.call_agent(make_runner("a"), None, {}, None))
        b = asyncio.create_task(ThreadBridge.call_agent(make_runner("b"), None, {}, None))
        assert await asyncio.to_thread(started["a"].wait, HANG_GUARD)
        assert await asyncio.to_thread(started["b"].wait, HANG_GUARD)
        a.cancel()
        with pytest.raises(asyncio.CancelledError):
            await a
        midway = (processes["a"].kills, processes["b"].kills, b.done())
        release.set()
        return midway, await b

    midway, b_result = asyncio.run(scenario())

    assert (midway, b_result, processes["b"].kills) == ((1, 0, False), "b-done", 0)


def test_a_process_attached_after_the_call_was_cancelled_is_killed_at_once():
    process, entered, go, finished = Process(), threading.Event(), threading.Event(), threading.Event()
    seen: list[int] = []

    def runner(phase, context, rendered):
        entered.set()
        go.wait(HANG_GUARD)
        ThreadBridge.current_handle().attach(process)
        seen.append(process.kills)
        finished.set()

    async def scenario():
        task = asyncio.create_task(ThreadBridge.call_agent(runner, None, {}, None))
        assert await asyncio.to_thread(entered.wait, HANG_GUARD)
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task
        go.set()
        assert await asyncio.to_thread(finished.wait, HANG_GUARD)

    asyncio.run(scenario())

    assert seen == [1]


def test_a_call_returns_the_runners_result_and_binds_a_handle_only_inside_it():
    seen: list[LaunchHandle | None] = []

    def runner(phase, context, rendered):
        handle = ThreadBridge.current_handle()
        seen.append(handle)
        return {"phase": phase, "context": context, "rendered": rendered, "killed": handle.killed}

    async def scenario():
        first = await ThreadBridge.call_agent(runner, "explore", {"k": 1}, "brief")
        await ThreadBridge.call_agent(runner, "explore", {"k": 1}, "brief")
        return first, ThreadBridge.current_handle(), await asyncio.to_thread(ThreadBridge.current_handle)

    result, on_loop, on_worker = asyncio.run(scenario())
    first, second = seen

    assert result == {"phase": "explore", "context": {"k": 1}, "rendered": "brief", "killed": False}
    assert (isinstance(first, LaunchHandle), isinstance(second, LaunchHandle), first is second) == (True, True, False)
    assert (first.killed, second.killed, on_loop, on_worker) == (False, False, None, None)


def test_a_runner_exception_propagates_unchanged():
    failure = AgentPhaseFailed("review", outcome="gate_failed", detail="blocked")
    seen: list[LaunchHandle | None] = []

    def runner(phase, context, rendered):
        seen.append(ThreadBridge.current_handle())
        raise failure

    async def scenario():
        with pytest.raises(AgentPhaseFailed) as caught:
            await ThreadBridge.call_agent(runner, None, {}, None)
        return caught.value, await asyncio.to_thread(ThreadBridge.current_handle)

    raised, after = asyncio.run(scenario())

    assert (raised is failure, seen[0].killed, after) == (True, False, None)


def test_call_step_runs_the_function_off_the_event_loop():
    def fn(x):
        return x, threading.get_ident(), ThreadBridge.current_handle()

    async def scenario():
        return threading.get_ident(), await ThreadBridge.call_step(fn, {"x": 1})

    loop_thread, (value, thread, handle) = asyncio.run(scenario())

    assert (value, thread != loop_thread, handle) == (1, True, None)


def test_a_call_step_exception_propagates_unchanged():
    failure = ValueError("no such branch")

    def fn():
        raise failure

    async def scenario():
        with pytest.raises(ValueError, match="no such branch") as caught:
            await ThreadBridge.call_step(fn, {})
        return caught.value

    assert asyncio.run(scenario()) is failure
```

Notes for the implementer: `asyncio.to_thread(ThreadBridge.current_handle)` runs on a pool worker that may be the very
thread a runner just ran on; that is the stale-handle check (Review Focus 1). `processes["a"].kills` is read right
after `await a` raises, which is right after `handle.kill()` returned, so it is already `1`.

- [ ] **Step 3: Run the bridge tests to verify they fail**

Run: `timeout 120 uv run pytest -q tests/modules/workflow/adapters/test_thread_bridge.py`
Expected: collection error, `ModuleNotFoundError: No module named 'unlit.modules.workflow.adapters.thread_bridge'`.

- [ ] **Step 4: Write the bridge**

Create `unlit/modules/workflow/adapters/thread_bridge.py`:

```python
"""The one door between the event loop and blocking engine code.

A worker thread cannot be stopped: cancelling the task that awaits it abandons the thread. So a cancelled `call_agent`
kills, through the call's `LaunchHandle`, every process its runner's launches attached, and any it attaches later.
"""

import asyncio
import threading
from collections.abc import Callable, Mapping
from typing import Any

from unlit.modules.harness.contract import LaunchHandle


class ThreadBridge:
    """Runs blocking engine code on a worker thread and binds each agent call's `LaunchHandle` for its runner."""

    _bound = threading.local()

    @staticmethod
    def current_handle() -> LaunchHandle | None:
        """The `LaunchHandle` of the `call_agent` whose runner is running on this thread, else `None`."""
        return getattr(ThreadBridge._bound, "handle", None)

    @staticmethod
    async def call_agent(runner: Callable[[Any, Any, Any], Any], phase: Any, context: Any, rendered: Any) -> Any:
        """`runner(phase, context, rendered)` on a worker thread, with a new `LaunchHandle` bound for its whole run.

        Returns the runner's value as it is; an exception the runner raises propagates unchanged and kills nothing.
        When the awaiting task is cancelled, the handle is killed (every process attached so far is asked to die, and
        one attached later is asked at once) and the `CancelledError` propagates; the worker is not waited for.
        """
        handle = LaunchHandle()

        def work() -> Any:
            ThreadBridge._bound.handle = handle
            try:
                return runner(phase, context, rendered)
            finally:
                ThreadBridge._bound.handle = None

        try:
            return await asyncio.to_thread(work)
        except asyncio.CancelledError:
            handle.kill()
            raise

    @staticmethod
    async def call_step(fn: Callable[..., Any], kwargs: Mapping[str, Any]) -> Any:
        """`fn(**kwargs)` on a worker thread, with no handle bound; its value is returned, its exception propagates."""
        return await asyncio.to_thread(lambda: fn(**kwargs))
```

The handle is made before `asyncio.to_thread` starts the worker (Review Focus 2), and the binding is undone in a
`finally` (Review Focus 1). Only `CancelledError` kills it (Review Focus 4).

- [ ] **Step 5: Run the bridge tests to verify they pass**

Run: `timeout 120 uv run pytest -q tests/modules/workflow/adapters/test_thread_bridge.py`
Expected: `7 passed`.

- [ ] **Step 6: Write the failing-or-pinning `RunDeps` test**

In `tests/modules/workflow/domain/test_run_state.py`, change the import block at the top from:

```python
import asyncio
import contextvars

import pytest

from unlit.modules.workflow.domain.adoption import Adoption
```

to:

```python
import asyncio
import contextvars

import pytest

from unlit.kernel.stop import StopSignal
from unlit.modules.workflow.domain.adoption import Adoption
```

and append at the end of the file (leave every existing test as it is):

```python


def test_run_deps_binds_the_stop_signal_seventh():
    stop = StopSignal()

    deps = RunDeps("workflow", "store", "story", "subtask", None, lambda: None, stop)

    assert deps.stop is stop
```

This test pins a field order that already exists (`RunDeps.stop` is the seventh field of
`unlit/modules/workflow/domain/run_state.py`), so it passes at once; it is a regression pin, not a RED step. To see it
can fail, temporarily move the `stop` field below `warnings` in `run_state.py`, run Step 7 (it fails with
`AssertionError`), and move it back.

- [ ] **Step 7: Run the `RunDeps` tests**

Run: `timeout 120 uv run pytest -q tests/modules/workflow/domain/test_run_state.py`
Expected: `7 passed` (the 6 existing, counting the 2 parametrized rows, plus the new one), and
`git diff unlit/modules/workflow/domain/run_state.py` prints nothing.

- [ ] **Step 8: Run the gates**

Run: `timeout 600 uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all pass; `xarch` reports no `strict:` line.

- [ ] **Step 9: Commit**

```bash
git add unlit/modules/workflow/adapters/thread_bridge.py tests/modules/workflow/adapters/test_thread_bridge.py tests/modules/workflow/domain/test_run_state.py
git commit -m "feat(workflow): ThreadBridge runs blocking engine code off the loop and kills a cancelled call's processes"
```

---

### Task 2: `HarnessLauncher` hands a launch the bridge call's handle; deviations and the three maps

**Files:**
- Modify: `unlit/modules/workflow/adapters/harness_launcher.py` (imports l. 18; class docstring l. 32; `launch`,
  l. 42-68)
- Test (modify, add only): `tests/modules/workflow/adapters/test_harness_launcher.py`
- Modify: `docs/project/engine-deviations.md` (the section "A launch carries a handle, not an `on_spawn` hook",
  l. 393-403; one new section appended)
- Create: `docs/project/engine-test-map/test_bridge.md`
- Create: `docs/project/engine-test-map/test_stop_bridge.md`
- Create: `docs/project/engine-test-map/test_cancellation.md`

**Interfaces:**
- Consumes: `ThreadBridge.current_handle()`, `ThreadBridge.call_agent(runner, phase, context, rendered)` (Task 1);
  `HarnessLauncher(harness).launch(dispatch, *, mode, stdout_path) -> ProcessEnd`; the test file's existing `Answering`
  stub, `DISPATCH`, `LOG`, `EXITED`.
- Produces: `HarnessLauncher.launch` sends `Launch(handle=ThreadBridge.current_handle())` inside a bridge call, else
  `Launch(handle=LaunchHandle())`. Nothing else changes.

- [ ] **Step 1: Write the failing launcher tests**

In `tests/modules/workflow/adapters/test_harness_launcher.py`:

Change the first line `from pathlib import Path` to:

```python
import asyncio
import threading
from pathlib import Path
```

In the `from unlit.modules.harness.contract import (...)` block, add `LaunchHandle,` right after `LauncherUnsupported,`
so the block reads:

```python
from unlit.modules.harness.contract import (
    BuildCommand,
    BuildCommandResult,
    CommandBuilt,
    CommandRefused,
    Harnesses,
    IsolationUnavailable,
    Launch,
    Launched,
    LauncherUnsupported,
    LaunchHandle,
    LaunchRefused,
    LaunchResult,
    ListHarnesses,
    Outcome,
)
```

After `from unlit.modules.workflow.adapters.harness_launcher import HarnessLauncher` add:

```python
from unlit.modules.workflow.adapters.thread_bridge import ThreadBridge
```

Right before the line `TIMED_OUT = Launched(...)` add:

```python
HANG_GUARD = 30.0
```

Append at the end of the file (every existing test stays as it is):

```python


class Process:
    def __init__(self) -> None:
        self.kills = 0
        self.killed = threading.Event()

    def kill(self) -> None:
        self.kills += 1
        self.killed.set()


class Running(Answering):
    def __init__(self) -> None:
        super().__init__()
        self.process = Process()
        self.started = threading.Event()

    def launch(self, cmd: Launch) -> LaunchResult:
        self.sent.append(cmd)
        cmd.handle.attach(self.process)
        self.started.set()
        self.process.killed.wait(HANG_GUARD)
        return EXITED


def test_a_launch_inside_a_bridge_call_carries_the_calls_handle():
    harness = Answering()
    seen: list[LaunchHandle | None] = []

    def runner(phase, context, rendered):
        seen.append(ThreadBridge.current_handle())
        launcher = HarnessLauncher(harness)
        launcher.launch(DISPATCH, mode="direct", stdout_path=LOG)
        launcher.launch(DISPATCH, mode="direct", stdout_path=LOG)

    asyncio.run(ThreadBridge.call_agent(runner, "explore", {}, "brief"))
    handle, first, second = seen[0], harness.sent[1].handle, harness.sent[3].handle

    assert (isinstance(handle, LaunchHandle), first is handle, second is handle, handle.killed) == (
        True, True, True, False)


def test_cancelling_a_bridge_call_kills_the_process_its_launch_started():
    harness = Running()
    finished = threading.Event()

    def runner(phase, context, rendered):
        try:
            return HarnessLauncher(harness).launch(DISPATCH, mode="direct", stdout_path=LOG)
        finally:
            finished.set()

    async def scenario():
        task = asyncio.create_task(ThreadBridge.call_agent(runner, "explore", {}, "brief"))
        assert await asyncio.to_thread(harness.started.wait, HANG_GUARD)
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task
        assert await asyncio.to_thread(finished.wait, HANG_GUARD)

    asyncio.run(scenario())

    assert harness.process.kills == 1
```

`harness.sent` holds `[BuildCommand, Launch, BuildCommand, Launch]` for two launches, so indexes 1 and 3 are the two
`Launch`es, as in `test_every_launch_gets_a_fresh_unkilled_handle`.

- [ ] **Step 2: Run them to verify they fail**

Run: `timeout 120 uv run pytest -q tests/modules/workflow/adapters/test_harness_launcher.py`
Expected: `test_a_launch_inside_a_bridge_call_carries_the_calls_handle` FAILS (the `first is handle` and
`second is handle` entries are `False`) and `test_cancelling_a_bridge_call_kills_the_process_its_launch_started` FAILS
(the launch got a new handle the cancel never killed: `harness.started` is set, the task is cancelled, then the
worker's `killed.wait(HANG_GUARD)` runs out after 30 s, `finished` is set, and `assert harness.process.kills == 1`
fails with `0 == 1`). The other tests pass.

- [ ] **Step 3: Make `HarnessLauncher` read the bridge call's handle**

In `unlit/modules/workflow/adapters/harness_launcher.py`:

Add, right before `from unlit.modules.workflow.application.ports.agent_launcher import AgentLauncher`:

```python
from unlit.modules.workflow.adapters.thread_bridge import ThreadBridge
```

Replace the class docstring line

```python
    """An attempt's harness process, started and ended by the `harness` module; every launch gets a new handle."""
```

with:

```python
    """An attempt's harness process, started and ended by the `harness` module.

    A launch inside a bridge call carries that call's `LaunchHandle`; any other launch carries a new one.
    """
```

Replace the first line of `launch`'s docstring

```python
        """Build `dispatch`'s argv and launch it with a new `LaunchHandle`, never killed here; answer how it ended.
```

with:

```python
        """Build `dispatch`'s argv and launch it with the bridge call's handle or a new one; answer how it ended.

        The `Launch` carries the running bridge call's `LaunchHandle` (`ThreadBridge.current_handle()`), so every
        launch of one call shares it, or a new `LaunchHandle` outside a bridge call; the handle is never killed here.
```

(the docstring's `LaunchFailed(...)` paragraph after it stays as it is).

Replace

```python
        launched = self._harness.launch(
            Launch(
                mode=mode,
                argv=built.argv,
                cwd=dispatch.cwd,
                timeout=dispatch.timeout,
                stdout_path=stdout_path,
                handle=LaunchHandle(),
            )
        )
```

with:

```python
        handle = ThreadBridge.current_handle()
        if handle is None:
            handle = LaunchHandle()
        launched = self._harness.launch(
            Launch(
                mode=mode,
                argv=built.argv,
                cwd=dispatch.cwd,
                timeout=dispatch.timeout,
                stdout_path=stdout_path,
                handle=handle,
            )
        )
```

The build, the refusals and the `match` are unchanged.

- [ ] **Step 4: Run the launcher tests to verify they pass**

Run: `timeout 120 uv run pytest -q tests/modules/workflow/adapters/test_harness_launcher.py tests/modules/workflow/adapters/test_thread_bridge.py`
Expected: all pass, `test_every_launch_gets_a_fresh_unkilled_handle` among them (Review Focus 5), with
`git diff tests/modules/workflow/adapters/test_harness_launcher.py` showing only additions.

- [ ] **Step 5: Run the gates and commit the code**

Run: `timeout 600 uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all pass.

```bash
git add unlit/modules/workflow/adapters/harness_launcher.py tests/modules/workflow/adapters/test_harness_launcher.py
git commit -m "feat(workflow): HarnessLauncher hands every launch of a bridge call that call's handle"
```

- [ ] **Step 6: Amend the deviation "A launch carries a handle, not an `on_spawn` hook" (D2)**

In `docs/project/engine-deviations.md`, the section `## A launch carries a handle, not an `on_spawn` hook` currently
reads:

```markdown
- **`unlit`.** `HarnessLauncher` (`unlit/modules/workflow/adapters/harness_launcher.py`) hands every `Launch` a new
  `LaunchHandle`, never reused and never killed by the adapter; nothing inspects a signature. Reaching the handle to
  cancel a running attempt is the bridge's (card `da7f6748`).
- **Differs from.** `am`'s `test_dispatch.py:2350`, `:2366` and `:2378`; the `unlit` pin is
  `tests/modules/workflow/adapters/test_harness_launcher.py::test_every_launch_gets_a_fresh_unkilled_handle`. No
  recording sees the hook.
- **Commit.** `57db376`.
```

Replace those lines with (put this card's launcher commit in place of `LAUNCHER`, see below):

```markdown
- **`unlit`.** `HarnessLauncher` (`unlit/modules/workflow/adapters/harness_launcher.py`) hands each `Launch` the
  running bridge call's `LaunchHandle` (`ThreadBridge.current_handle()`), so every launch of one call shares it, or a
  new `LaunchHandle` outside a bridge call; the adapter never kills it, and nothing inspects a signature.
- **Differs from.** `am`'s `test_dispatch.py:2350`, `:2366` and `:2378`; the `unlit` pins are
  `tests/modules/workflow/adapters/test_harness_launcher.py::test_every_launch_gets_a_fresh_unkilled_handle` and
  `tests/modules/workflow/adapters/test_harness_launcher.py::test_a_launch_inside_a_bridge_call_carries_the_calls_handle`.
  No recording sees the hook.
- **Commit.** `57db376`, `LAUNCHER`.
```

Get the hash and substitute it:

```bash
LAUNCHER=$(git log --format=%h -1 --grep="HarnessLauncher hands every launch of a bridge call")
test -n "$LAUNCHER" && sed -i "s/\`57db376\`, \`LAUNCHER\`/\`57db376\`, \`$LAUNCHER\`/" docs/project/engine-deviations.md
grep -n "57db376" docs/project/engine-deviations.md
```

Expected: the line printed is `- **Commit.** `57db376`, `<7 hex>`.` and nothing reads `LAUNCHER` any more.

- [ ] **Step 7: Append the new deviation "The bridge kills through the call's `LaunchHandle`" (D1)**

Append to the end of `docs/project/engine-deviations.md` (one blank line before the heading), with `BRIDGE` replaced
as below:

```markdown

## The bridge kills through the call's `LaunchHandle`

- **`am`.** Each `call_agent` keeps its own `_Call` list of `Popen`s, filled through a per-thread `on_spawn` hook
  (`current_spawn_hook()`) that the launcher calls, and kills each with `launcher.kill_tree`; a module global,
  `last_spawned_for_tests()`, exposes the last process any call spawned, for tests.
- **`unlit`.** Each `ThreadBridge.call_agent` (`unlit/modules/workflow/adapters/thread_bridge.py`) makes one
  `LaunchHandle` (`harness` contract) and binds it for its runner; `ThreadBridge.current_handle()` reads it; the
  cancel is `handle.kill()`; the launcher attaches what it starts to the handle. The observable behaviour is the same
  (killed on cancel, killed at once when started after the cancel, another call untouched). No test-only global exists:
  tests record the processes they attach.
- **Differs from.** `am`'s `runtime/bridge.py:28-91`; `am`'s tests `tests/runtime/test_bridge.py:21`, `:46` and `:81`,
  which read `last_spawned_for_tests` and spawn real sleepers. The `unlit` pins are
  `tests/modules/workflow/adapters/test_thread_bridge.py::test_cancelling_a_call_kills_its_process`,
  `tests/modules/workflow/adapters/test_thread_bridge.py::test_cancelling_one_call_leaves_another_calls_process_alone`
  and
  `tests/modules/workflow/adapters/test_thread_bridge.py::test_a_process_attached_after_the_call_was_cancelled_is_killed_at_once`.
- **Commit.** `BRIDGE`.
- **Milestone 5.** The replay need expect nothing: no recording sees the hook or the handle.
```

Then:

```bash
BRIDGE=$(git log --format=%h -1 --grep="ThreadBridge runs blocking engine code off the loop")
test -n "$BRIDGE" && sed -i "s/^- \*\*Commit.\*\* \`BRIDGE\`\.$/- **Commit.** \`$BRIDGE\`./" docs/project/engine-deviations.md
tail -3 docs/project/engine-deviations.md
grep -c '`BRIDGE`' docs/project/engine-deviations.md
```

Expected: the tail ends with the `Milestone 5` line and the `Commit` line shows a 7-hex hash; the `grep -c` prints `0`.

- [ ] **Step 8: Write `docs/project/engine-test-map/test_bridge.md`**

```markdown
# Test map: `am` `tests/runtime/test_bridge.py`

Source: `am` at `74cc2a0`, `tests/runtime/test_bridge.py`, which tests `src/agent_manager/runtime/bridge.py`:
`call_agent`, `call_step`, `current_spawn_hook`. Card `da7f6748`.

No seam case exists for this card: the launcher's `steps.json` has no bridge call, so there is no `steps_seam_*.md`
for it.

## Findings

None.

## Where each class went

| `am` name | `unlit` place |
|---|---|
| `runtime/bridge.py`: `call_agent`, `call_step` | `ThreadBridge.call_agent`, `ThreadBridge.call_step` in `unlit/modules/workflow/adapters/thread_bridge.py` |
| `runtime/bridge.py`: `current_spawn_hook` | `ThreadBridge.current_handle` (same file) |
| `runtime/bridge.py`: `_Call` | `LaunchHandle` of `harness`'s contract (`unlit/modules/harness/domain/published.py`) |
| `runtime/bridge.py`: `SpawnHook`, `last_spawned_for_tests` | not carried ([engine-deviations.md](../engine-deviations.md), "The bridge kills through the call's `LaunchHandle`") |

## Tests

`B` is `tests/modules/workflow/adapters/test_thread_bridge.py`; `H` is
`tests/modules/workflow/adapters/test_harness_launcher.py`.

| `am` test | verdict | `unlit` test | note |
|---|---|---|---|
| `test_cancelling_a_call_kills_its_process:21` | reshaped | `B::test_cancelling_a_call_kills_its_process` | a stub process the runner attaches, no real child; the deviation "The bridge kills through the call's `LaunchHandle`" |
| `test_cancelling_one_call_leaves_another_calls_process_alone:46` | reshaped | `B::test_cancelling_one_call_leaves_another_calls_process_alone` | stub processes; the other call is released and returns |
| `test_a_process_spawned_after_the_call_was_cancelled_is_killed_at_once:81` | reshaped | `B::test_a_process_attached_after_the_call_was_cancelled_is_killed_at_once` | an event replaces the 0.1 s sleep |
| `test_a_call_returns_the_runners_result_and_binds_a_hook_only_inside_it:108` | reshaped | `B::test_a_call_returns_the_runners_result_and_binds_a_handle_only_inside_it` | a handle, not a hook; two calls see two handles, neither killed |
| `test_a_runner_exception_propagates_unchanged:123` | moved | `B::test_a_runner_exception_propagates_unchanged` | also: the handle is not killed and is unbound afterwards |
| `test_call_step_runs_the_function_off_the_event_loop:134` | moved | `B::test_call_step_runs_the_function_off_the_event_loop` | also: no handle is bound inside a step |

That a killed handle ends a real process group is `harness`'s, proved by
`tests/modules/harness/adapters/test_direct_launcher.py` and the `LaunchHandle` tests of
`tests/modules/harness/domain/test_published.py`.

## Added

- `B::test_a_call_step_exception_propagates_unchanged`: a step's exception is the same object; untested in `am`.
- `H::test_a_launch_inside_a_bridge_call_carries_the_calls_handle`: every launch of one bridge call carries that
  call's handle, unkilled after a normal return.
- `H::test_cancelling_a_bridge_call_kills_the_process_its_launch_started`: a cancelled bridge call reaches the process
  its `HarnessLauncher` launch attached.
```

Check both test files exist at those paths before going on:
`ls tests/modules/harness/adapters/test_direct_launcher.py tests/modules/harness/domain/test_published.py`
(both listed; if either name differs, write the real name of the file that holds the direct launcher's kill test and
`LaunchHandle`'s tests, found with `grep -rln "LaunchHandle" tests/modules/harness`).

- [ ] **Step 9: Write `docs/project/engine-test-map/test_stop_bridge.md`**

```markdown
# Test map: `am` `tests/runtime/test_stop_bridge.py`

Source: `am` at `74cc2a0`, `tests/runtime/test_stop_bridge.py`, which tests the engine's use of `StopSignal`
(`src/agent_manager/runtime/engine.py`, `src/agent_manager/runtime/state.py`). Card `da7f6748` maps the whole file.
The rows still `left` say which card brings the code they drive.

## Findings

1. A stop triggered from another subtask parks a running one, and every exit of a run unregisters its agent: no
   `unlit` test proves it, because the engine that registers the agent is not built. Closed by card `6215a331`
   (03.4.6.8).

## Where each class went

| `am` name | `unlit` place |
|---|---|
| `StopSignal` | `unlit/kernel/stop.py` (already in `unlit`; see [test_stop.md](test_stop.md)) |
| `runtime/state.py`: `RunDeps` | `unlit/modules/workflow/domain/run_state.py` |
| `runtime/engine.py`: `run_subtask`, `run_subtask_async`, `_run` | not built yet (cards 03.4.6.7 and 03.4.6.8) |

## Tests

`R` is `tests/modules/workflow/domain/test_run_state.py`.

| `am` test | verdict | `unlit` test | note |
|---|---|---|---|
| `test_the_walk_takes_a_stop_signal_and_no_other_stop:103` | left | — | card 03.4.6.7 (`run_subtask`, `run_subtask_async`) |
| `test_run_deps_binds_the_stop_signal_seventh:108` | moved | `R::test_run_deps_binds_the_stop_signal_seventh` | |
| `test_a_trigger_from_one_subtask_parks_another_mid_phase:137` | left | — | card 03.4.6.8 (the engine's `_run` registers the agent and parks it) |
| `test_a_stop_triggered_before_the_run_parks_before_the_first_phase:194` | left | — | card 03.4.6.8 (the engine's `_run` parks the agent) |
| `test_a_stop_triggered_in_the_last_phase_still_ends_done:224` | left | — | card 03.4.6.8 (the engine's `_run` parks the agent) |
| `test_a_done_run_unregisters_its_agent:301` | left | — | card 03.4.6.8 (the engine's `_run` unregisters the agent) |
| `test_an_escalated_run_unregisters_its_agent:308` | left | — | card 03.4.6.8 (the engine's `_run` unregisters the agent) |
| `test_an_engine_error_unregisters_its_agent:315` | left | — | card 03.4.6.8 (the engine's `_run` unregisters the agent) |
| `test_a_crash_unregisters_its_agent:323` | left | — | card 03.4.6.8 (the engine's `_run` unregisters the agent) |
| `test_a_refused_resume_never_registers:330` | left | — | card 03.4.6.8 (the engine's `_run` registers the agent) |
```

Check `docs/project/engine-test-map/test_stop.md` exists (`ls docs/project/engine-test-map/test_stop.md`); if it does
not, drop the parenthesis `(already in ...; see [test_stop.md](test_stop.md))` to `(already in `unlit`)`.

- [ ] **Step 10: Write `docs/project/engine-test-map/test_cancellation.md`**

```markdown
# Test map: `am` `tests/runtime/test_cancellation.py`

Source: `am` at `74cc2a0`, `tests/runtime/test_cancellation.py`, which tests the engine's cancel path
(`src/agent_manager/runtime/engine.py`, through `run_subtask_async`, the store and real `pygents` agents). Card
`da7f6748` maps the whole file; every row is `left` to the card that brings the engine's loop.

## Findings

1. A cancelled subtask leaves a resumable turn, and a resumed run cancelled again resumes from its own turn: no
   `unlit` test proves it yet. Closed by card `6215a331` (03.4.6.8).
2. An agent built or rebuilt by the engine carries no instance hooks (the checkpoint hooks are class-level). Closed by
   card `6215a331` (03.4.6.8).

## Where each class went

| `am` name | `unlit` place |
|---|---|
| `runtime/bridge.py` (the bridge part of the cancel path) | `ThreadBridge` in `unlit/modules/workflow/adapters/thread_bridge.py` ([test_bridge.md](test_bridge.md)) |
| `runtime/engine.py`: `run_subtask_async`, `_run` (the rest of the cancel path) | not built yet (card 03.4.6.8) |

## Tests

`H` is `tests/modules/workflow/adapters/test_harness_launcher.py`.

| `am` test | verdict | `unlit` test | note |
|---|---|---|---|
| `test_cancelling_mid_agent_phase_kills_the_process_and_leaves_a_resumable_turn:215` | left | — | card 03.4.6.8; the kill half is proved at the bridge level by `H::test_cancelling_a_bridge_call_kills_the_process_its_launch_started`, the resumable turn is the engine's |
| `test_cancelling_mid_step_phase_leaves_a_resumable_turn:303` | left | — | card 03.4.6.8 |
| `test_a_resumed_run_cancelled_again_resumes_from_its_own_turn:330` | left | — | card 03.4.6.8 |
| `test_a_cancel_unregisters_the_agent_from_the_stop_signal:377` | left | — | card 03.4.6.8 |
| `test_cancelling_one_subtask_leaves_a_concurrent_one_running:399` | left | — | card 03.4.6.8 |
| `test_a_fresh_engine_built_agent_has_no_instance_hooks:469` | left | — | card 03.4.6.8 |
| `test_an_agent_rebuilt_on_resume_has_no_instance_hooks:482` | left | — | card 03.4.6.8 |
```

- [ ] **Step 11: Check the maps against the meta-tests**

Run: `timeout 120 uv run pytest -q tests/architecture/test_map_rows_name_real_tests.py tests/architecture/test_findings_name_their_closing.py`
Expected: all pass. A failure naming `test_bridge.md`, `test_stop_bridge.md` or `test_cancellation.md` means a row
names a test that does not exist (fix the row's name to the real test) or a finding does not end with
``Closed by card `6215a331` (03.4.6.8).`` (fix the wording).

Also check the `am` line numbers the rows cite:

```bash
grep -n "^def test_\|^async def test_" /home/mtts/Code/agent-manager-pin/tests/runtime/test_bridge.py /home/mtts/Code/agent-manager-pin/tests/runtime/test_stop_bridge.py /home/mtts/Code/agent-manager-pin/tests/runtime/test_cancellation.py
```

Expected: every row's `name:line` matches a printed `line:...name`. Fix any row whose line differs to the printed
line.

- [ ] **Step 12: Run the gates**

Run: `timeout 600 uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all pass.

- [ ] **Step 13: Commit**

```bash
git add docs/project/engine-deviations.md docs/project/engine-test-map/test_bridge.md docs/project/engine-test-map/test_stop_bridge.md docs/project/engine-test-map/test_cancellation.md
git commit -m "docs: the bridge kills through the call's LaunchHandle; map am's bridge, stop-bridge and cancellation tests"
```

---

## Spec coverage

- §4.1 `thread_bridge.py` (`current_handle`, `call_agent` 1-6, `call_step`) → Task 1 Step 4, as `ThreadBridge` static
  methods (departure 1).
- §4.2 `HarnessLauncher.launch` → Task 2 Step 3.
- §5 D1 → Task 2 Step 7; D2 → Task 2 Step 6.
- §6.1 (7 tests) → Task 1 Step 2; §6.2 (2 tests, existing 4 unchanged) → Task 2 Step 1; §6.3 → Task 1 Step 6.
- §7 three maps → Task 2 Steps 8-10, finding closings per departure 2.
- §8 review focus → this plan's Review Focus 1-5, each pinned.
- §10 done-when → the gates of Task 1 Step 8 and Task 2 Step 12.
<!-- task-pipeline: validated -->
