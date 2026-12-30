# 1.4 resources: a dead waiter, a fork, a started program — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** The tickets of `FlockSlotLine` behave across real processes: a killed waiter is not counted, a forked child
neither keeps nor drops its parent's ticket, a started program inherits none.

**Architecture:** One method, `FlockSlotLine.leave_inherited_tickets`, and one module-level at-fork hook in
`unlit/modules/resources/adapters/flock_slot_line.py`, shaped exactly like the hook of `flock_slot_files.py`. A new
test-support file `tests/modules/resources/adapters/line_children.py` holds the bodies a forked child runs and the
context manager `forked` that forks, drives and always reaps one. Five new tests at the end of
`tests/modules/resources/adapters/test_flock_slot_line.py`.

**Tech Stack:** Python 3.13, `fcntl.flock`, `os.register_at_fork`, `unlit.infra.process_fork.fork_session`, pytest.

**Spec:** `docs/superpowers/specs/1-4-resources-a-dead-6df12194.md` (copied in full below).

## Global Constraints

- No `#` comments in `unlit/` or `tests/` (tool directives `# noqa`, `# type: ignore`, `# pragma:` stay).
- Docstrings state the contract only (what a caller can rely on), not history, implementation or a comparison with `am`.
- No existing test edited; nothing added to `tests/fakes/`; no fake or stand-in for the line.
- No sleeps, no wall clock, no deadline wait; `tmp_path` only; never set `TMPDIR`; nothing written in `/tmp` or `/dev/shm` by name.
- A child process belongs to the test that started it, is driven through pipes, and is always ended and reaped by that test, also when an assertion fails.
- No name `fork`, `forkpty` or `setsid` in `unlit/` outside `unlit/infra/process_fork.py` (`os.register_at_fork` is allowed).
- Nothing stored changes: no `runs.db` change, no new event kind, command, option or exit code.
- `take`, `ahead`, `drop`, `_next`, `_alive`, `_close` and their docstrings do not change. The port `SlotLine` does not change.
- `slot_children.py`, `test_flock_slot_files.py`, `flock_slot_files.py` do not change (except the duplicate stop of spec §6).
- Never run the whole suite or whole folders in a step; run only the commands named in the steps.
- Line length 140 (`ruff.toml`); imports sorted (`ruff` rule `I`): stdlib, then `pytest`, then `tests.*`, then `unlit.*`.

## Review Focus

1. A child that raises before writing its byte: the parent's `os.read(ready, 1)` must return `b""` (EOF), not hang,
   because `forked` closed the parent's `ready_w` before `go()`; the assertion message shows `child.log`. Pinned by
   construction in `forked` (Step 1) and checked by hand in Step 9.
2. An assertion that fails inside `with forked(...)`: `forked`'s `finally` still closes every parent pipe end and kills
   and reaps the child — no zombie, no open pipe end left for the next test on the same xdist worker. Checked by hand
   in Step 9.
3. A child killed and waited with `os.waitid(..., WEXITED | WNOWAIT)`, then `forked`'s exit: `os.kill` of the zombie
   succeeds, `os.waitpid(pid, 0)` reaps it once; no `ChildProcessError`. Pinned by
   `test_a_killed_waiter_s_ticket_is_not_counted_at_the_next_count` (Steps 6-7).
4. Instances of `FlockSlotLine` built by earlier tests are still in `_INSTANCES` at a fork: the hook runs on each in
   the child and must not raise (an already closed descriptor is an ignored `OSError`). Pinned by running the five
   fork tests after the file's 28 earlier tests in one process (Steps 5 and 7): a raising hook makes the child die
   before its byte and the read gets `b""`.
5. Another thread of the parent holding the instance's `threading.Lock` at the fork: the child's new lock means `drop`
   in `report_the_parents_ticket` does not deadlock. No test pins it: a regression would hang the suite (there is no
   timeout plugin and deadline waits are forbidden). The implementation in Step 3 builds a new lock first; the
   reviewer checks that line.

---

## The spec

(Copied verbatim from `docs/superpowers/specs/1-4-resources-a-dead-6df12194.md`.)

> Card `6df12194` (plan card 4 of the slot line, Plan-Key `slot-line/processes`), blocked by card 1.3.
>
> **Goal.** The tickets of `FlockSlotLine` behave across real processes: a waiter that was killed is not counted by
> the next `ahead` (L5); a child forked from a process that holds a ticket holds no ticket of its parent, and cannot
> drop it (L12); a program started from such a process inherits no ticket (L12). The code change is one method and one
> at-fork hook in the adapter. The rest is tests with real child processes and their test-support bodies. Nothing
> calls the line yet: no running behaviour of `unlit` changes.
>
> **3.1 `FlockSlotLine.leave_inherited_tickets`.** Called in a child just forked from the process that built the
> instance. After the call: the instance has a new `threading.Lock`; every descriptor of a ticket the instance held is
> closed with `os.close`, every `OSError` ignored, never unlocked; the instance holds no ticket (`drop` answers
> `False` for every ticket the parent took, `ahead` probes those files like any other process's ticket); the parent's
> tickets stay held by the parent alone; the parent's `drop` of one makes it dead. Docstring: "In a child just forked
> from this process: close the descriptor of every ticket, ignoring an `OSError` and never unlocking, and forget every
> ticket, so the parent's tickets stay held by the parent alone."
>
> **3.2 The at-fork hook.** Shaped exactly as at the end of `flock_slot_files.py`: `_INSTANCES:
> "weakref.WeakSet[FlockSlotLine]" = weakref.WeakSet()`; `__init__` adds the instance through `_watch(line)` as its
> last statement; `_after_fork_in_child()` calls `leave_inherited_tickets()` on each of `list(_INSTANCES)`;
> `os.register_at_fork(after_in_child=_after_fork_in_child)` at import. Class docstring gains: "A child forked from
> this process holds none of its tickets and knows none of them." `__init__` docstring becomes: "Takes no lock, opens
> nothing and creates no folder; the instance is watched by the process's one at-fork hook."
>
> **3.3 `tests/modules/resources/adapters/line_children.py`.** Module docstring: "Test support: the bodies a child
> forked by `fork_session` runs against the slot line, and the context manager that forks one." Functions
> `hold_a_ticket(folder, ready_w, hold_r, hold_w)`, `report_the_parents_ticket(line, ticket, ready_w, hold_r, hold_w)`,
> `forked(tmp_path, body)` (context manager yielding `(pid, ready_r)`; at exit closes every parent pipe end still
> open, then if a child was forked `os.kill(pid, SIGKILL)` ignoring `ProcessLookupError`, then `os.waitpid(pid, 0)`;
> when the fork fails every pipe end is closed and the `OSError` raises). A test checks a child lives with
> `os.waitid(os.P_PID, pid, os.WEXITED | os.WNOHANG | os.WNOWAIT) is None`, and waits for a killed child with
> `os.waitid(os.P_PID, pid, os.WEXITED | os.WNOWAIT)`.
>
> **4. Tests** (end of `test_flock_slot_line.py`): `test_a_forked_child_neither_keeps_nor_drops_its_parents_ticket`,
> `test_a_second_process_s_ticket_is_ahead_and_the_next_number_is_higher`,
> `test_a_killed_waiter_s_ticket_is_not_counted_at_the_next_count`,
> `test_a_waiter_that_lives_and_never_asks_stays_counted`, `test_a_started_program_does_not_inherit_a_ticket`. Every
> read of a child's byte passes `(tmp_path / "child.log").read_text()` as the assertion message.
>
> **6. Stops.** Stop and say so if `tests/architecture/test_one_fork_site.py` fails; if a guard reports `forked` as a
> duplicate of `_child` of `test_flock_slot_files.py` (then, and only then, move the shared part into
> `slot_children.py`, import it in both files, change no test); if any existing test fails; if `xarch check --strict`
> asks for a change outside the three files; if the change passes 350 lines by `git diff -M --numstat`.
>
> **7. For the planner.** One task. Write `line_children.py` and the first test, see it fail on `b"\x01"`, add the
> hook, see it pass; then add the other four tests, which pass on the code as it is.

---

## File Structure

- Modify: `unlit/modules/resources/adapters/flock_slot_line.py` — add `import weakref`, the class-docstring sentence,
  the `__init__` docstring and `_watch(self)`, the method `leave_inherited_tickets`, and the module-level hook at the
  end of the file.
- Create: `tests/modules/resources/adapters/line_children.py` — the two child bodies and `forked`.
- Modify: `tests/modules/resources/adapters/test_flock_slot_line.py` — new imports, a helper `_lives(pid)`, five tests
  at the end.

---

### Task 1: Tickets across a fork, a kill and an exec

**Files:**
- Modify: `unlit/modules/resources/adapters/flock_slot_line.py` (imports l. 1-6, class docstring l. 17-21, `__init__`
  l. 23-28, a new method after `drop` (ends l. 86), hook after `_close` at the end)
- Create: `tests/modules/resources/adapters/line_children.py`
- Test: `tests/modules/resources/adapters/test_flock_slot_line.py` (imports l. 1-10, helpers after `_open_descriptors`
  l. 25-26, tests appended at the end)

**Interfaces:**
- Consumes: `FlockSlotLine(folder: Path, flocks: FlockFiles)`, `take(kind) -> int`, `ahead(kind, ticket: int | None) -> int`,
  `drop(kind, ticket: int) -> bool` (cards 1.2, 1.3); `fork_session(body: Callable[[], None], log: Path) -> tuple[int,
  Callable[[], None], Callable[[], None]]` from `unlit.infra.process_fork`; the test file's `_line(tmp_path)` and
  `_is_held(path)`.
- Produces: `FlockSlotLine.leave_inherited_tickets(self) -> None`; in `line_children.py`:
  `hold_a_ticket(folder: Path, ready_w: int, hold_r: int, hold_w: int) -> None`,
  `report_the_parents_ticket(line: FlockSlotLine, ticket: int, ready_w: int, hold_r: int, hold_w: int) -> None`,
  `forked(tmp_path: Path, body: Callable[[int, int, int], None]) -> Iterator[tuple[int, int]]` (a context manager).

- [ ] **Step 1: Write the test support file**

Create `tests/modules/resources/adapters/line_children.py` with exactly:

```python
"""Test support: the bodies a child forked by `fork_session` runs against the slot line, and the context manager that
forks one."""
import os
import signal
from collections.abc import Callable, Iterator
from contextlib import contextmanager, suppress
from pathlib import Path

from unlit.infra.file_lock import FlockFiles
from unlit.infra.process_fork import fork_session
from unlit.modules.resources.adapters.flock_slot_line import FlockSlotLine


def hold_a_ticket(folder: Path, ready_w: int, hold_r: int, hold_w: int) -> None:
    """Close `hold_w`, take a `gate` ticket in `folder` through a new line, write its number as one byte to `ready_w`
    and block on reading one byte of `hold_r`, so the ticket stays held until the process is killed or `hold` closes."""
    os.close(hold_w)
    ticket = FlockSlotLine(folder, FlockFiles()).take("gate")
    os.write(ready_w, bytes([ticket]))
    os.read(hold_r, 1)


def report_the_parents_ticket(line: FlockSlotLine, ticket: int, ready_w: int, hold_r: int, hold_w: int) -> None:
    """Close `hold_w`, write `line.drop("gate", ticket)` as one byte, 0 or 1, to `ready_w` and block on reading one byte
    of `hold_r`."""
    os.close(hold_w)
    os.write(ready_w, bytes([int(line.drop("gate", ticket))]))
    os.read(hold_r, 1)


@contextmanager
def forked(tmp_path: Path, body: Callable[[int, int, int], None]) -> Iterator[tuple[int, int]]:
    """Fork a child through `fork_session`, logging to `tmp_path / "child.log"`, that runs `body(ready_w, hold_r,
    hold_w)`, and yield `(pid, ready_r)`: the parent holds only `ready_r` and `hold_w`, so a read of `ready_r` sees EOF
    once the child is gone. At exit, whatever happened, every pipe end still open in the parent is closed and a forked
    child is killed and reaped; a child already dead, reaped or not by `os.waitid` with `WNOWAIT`, is reaped once. When
    the fork fails, every pipe end is closed and the `OSError` raises."""
    log = tmp_path / "child.log"
    log.touch()
    open_ends: set[int] = set()
    pid: int | None = None
    try:
        ready_r, ready_w = os.pipe()
        open_ends |= {ready_r, ready_w}
        hold_r, hold_w = os.pipe()
        open_ends |= {hold_r, hold_w}
        pid, go, _ = fork_session(lambda: body(ready_w, hold_r, hold_w), log)
        for fd in (ready_w, hold_r):
            open_ends.discard(fd)
            os.close(fd)
        go()
        yield pid, ready_r
    finally:
        for fd in open_ends:
            os.close(fd)
        if pid is not None:
            with suppress(ProcessLookupError):
                os.kill(pid, signal.SIGKILL)
            os.waitpid(pid, 0)
```

- [ ] **Step 2: Write the first, failing test**

In `tests/modules/resources/adapters/test_flock_slot_line.py`, replace the import block (l. 1-10):

```python
import os
import shutil
import threading
from pathlib import Path

import pytest

from unlit.infra.file_lock import FlockFiles
from unlit.modules.resources.adapters.flock_slot_line import FlockSlotLine
from unlit.modules.resources.domain.errors import SlotLineUnavailable
```

with:

```python
import os
import shutil
import signal
import subprocess
import sys
import threading
from functools import partial
from pathlib import Path

import pytest

from tests.modules.resources.adapters.line_children import forked, hold_a_ticket, report_the_parents_ticket
from unlit.infra.file_lock import FlockFiles
from unlit.modules.resources.adapters.flock_slot_line import FlockSlotLine
from unlit.modules.resources.domain.errors import SlotLineUnavailable
```

(`signal`, `subprocess`, `sys`, `hold_a_ticket` are used by Step 6; if `ruff check` is run between Step 2 and Step 6
it reports them unused — that is expected and Step 6 clears it.)

After the helper `_open_descriptors` (currently l. 25-26), add:

```python


def _lives(pid: int) -> bool:
    return os.waitid(os.P_PID, pid, os.WEXITED | os.WNOHANG | os.WNOWAIT) is None
```

Append at the end of the file:

```python


def test_a_forked_child_neither_keeps_nor_drops_its_parents_ticket(tmp_path):
    line = _line(tmp_path)
    ticket = line.take("gate")
    path = tmp_path / "line" / "gate" / f"{ticket}.lock"

    with forked(tmp_path, partial(report_the_parents_ticket, line, ticket)) as (pid, ready):
        assert os.read(ready, 1) == b"\x00", (tmp_path / "child.log").read_text()
        assert _is_held(path)

        assert line.drop("gate", ticket) is True
        assert (_line(tmp_path).ahead("gate", None), _lives(pid)) == (0, True)
```

- [ ] **Step 3: Run it to see it fail**

Run: `timeout 300 uv run pytest -q tests/modules/resources/adapters/test_flock_slot_line.py::test_a_forked_child_neither_keeps_nor_drops_its_parents_ticket`
Expected: FAIL with `AssertionError` showing `b'\x01' == b'\x00'` (without a hook the child still holds the parent's
ticket in its copy of the dict and drops it). The test ends — `forked` kills and reaps the child — it does not hang.

- [ ] **Step 4: Add the method and the at-fork hook**

In `unlit/modules/resources/adapters/flock_slot_line.py`:

Replace the imports (l. 1-6):

```python
import contextlib
import itertools
import os
import re
import threading
from pathlib import Path
```

with:

```python
import contextlib
import itertools
import os
import re
import threading
import weakref
from pathlib import Path
```

Replace the class docstring and `__init__` (l. 17-28):

```python
    """The line of each class as ticket files `<folder>/<kind>/<n>.lock`, `n` a positive decimal number without leading
    zeros, each held with an exclusive `flock` through a descriptor closed on `exec`; the kernel drops a ticket's lock
    when its holder dies. Every other name in a class folder is not a ticket and is never removed; a ticket file is
    removed only by `ahead`, below the asker's number, once its lock was obtained (dead). Its methods may be called
    from several threads at once."""

    def __init__(self, folder: Path, flocks: FlockFiles) -> None:
        """Takes no lock, opens nothing and creates no folder."""
        self._folder = folder
        self._flocks = flocks
        self._lock = threading.Lock()
        self._tickets: dict[tuple[SlotKind, int], int] = {}
```

with:

```python
    """The line of each class as ticket files `<folder>/<kind>/<n>.lock`, `n` a positive decimal number without leading
    zeros, each held with an exclusive `flock` through a descriptor closed on `exec`; the kernel drops a ticket's lock
    when its holder dies. Every other name in a class folder is not a ticket and is never removed; a ticket file is
    removed only by `ahead`, below the asker's number, once its lock was obtained (dead). Its methods may be called
    from several threads at once. A child forked from this process holds none of its tickets and knows none of them."""

    def __init__(self, folder: Path, flocks: FlockFiles) -> None:
        """Takes no lock, opens nothing and creates no folder; the instance is watched by the process's one at-fork
        hook."""
        self._folder = folder
        self._flocks = flocks
        self._lock = threading.Lock()
        self._tickets: dict[tuple[SlotKind, int], int] = {}
        _watch(self)
```

After the method `drop` (which ends with `return True`), before `def _next`, add:

```python
    def leave_inherited_tickets(self) -> None:
        """In a child just forked from this process: close the descriptor of every ticket, ignoring an `OSError` and
        never unlocking, and forget every ticket, so the parent's tickets stay held by the parent alone."""
        self._lock = threading.Lock()
        for fd in list(self._tickets.values()):
            with contextlib.suppress(OSError):
                os.close(fd)
        self._tickets.clear()
```

At the end of the file, after `_close`, add:

```python


_INSTANCES: "weakref.WeakSet[FlockSlotLine]" = weakref.WeakSet()


def _watch(line: FlockSlotLine) -> None:
    _INSTANCES.add(line)


def _after_fork_in_child() -> None:
    for line in list(_INSTANCES):
        line.leave_inherited_tickets()


os.register_at_fork(after_in_child=_after_fork_in_child)
```

The new lock is built first, before any descriptor is touched: a lock another parent thread held at the fork is never
acquired in the child (Review Focus 5). The descriptors are closed with `os.close`, never `FlockFiles.unlock`: the
`flock` belongs to the open file description the parent shares, so an unlock would release the parent's ticket.

- [ ] **Step 5: Run the test file to see it pass**

Run: `timeout 300 uv run pytest -q tests/modules/resources/adapters/test_flock_slot_line.py`
Expected: all pass (28 earlier tests and the new one). The new test runs after the earlier ones in the same process,
so the hook runs on every instance they left in `_INSTANCES` without raising (Review Focus 4).

- [ ] **Step 6: Add the other four tests**

Append at the end of `tests/modules/resources/adapters/test_flock_slot_line.py`:

```python


def test_a_second_process_s_ticket_is_ahead_and_the_next_number_is_higher(tmp_path):
    with forked(tmp_path, partial(hold_a_ticket, tmp_path / "line")) as (_, ready):
        assert os.read(ready, 1) == bytes([1]), (tmp_path / "child.log").read_text()
        line = _line(tmp_path)

        assert (line.ahead("gate", None), line.take("gate"), line.ahead("gate", 2)) == (1, 2, 1)


def test_a_killed_waiter_s_ticket_is_not_counted_at_the_next_count(tmp_path):
    with forked(tmp_path, partial(hold_a_ticket, tmp_path / "line")) as (pid, ready):
        assert os.read(ready, 1) == bytes([1]), (tmp_path / "child.log").read_text()

        os.kill(pid, signal.SIGKILL)
        os.waitid(os.P_PID, pid, os.WEXITED | os.WNOWAIT)

        assert _line(tmp_path).ahead("gate", None) == 0
        assert not (tmp_path / "line" / "gate" / "1.lock").exists()


def test_a_waiter_that_lives_and_never_asks_stays_counted(tmp_path):
    with forked(tmp_path, partial(hold_a_ticket, tmp_path / "line")) as (pid, ready):
        assert os.read(ready, 1) == bytes([1]), (tmp_path / "child.log").read_text()
        line = _line(tmp_path)

        assert (line.ahead("gate", None), line.ahead("gate", None)) == (1, 1)
        path = tmp_path / "line" / "gate" / "1.lock"
        assert (path.exists(), _is_held(path), _lives(pid)) == (True, True, True)


def test_a_started_program_does_not_inherit_a_ticket(tmp_path):
    line = _line(tmp_path)
    ticket = line.take("gate")
    program = subprocess.Popen([sys.executable, "-c", "import sys; sys.stdin.read()"], stdin=subprocess.PIPE, close_fds=False)
    try:
        assert line.drop("gate", ticket) is True
        assert program.poll() is None
        assert _line(tmp_path).ahead("gate", None) == 0
    finally:
        assert program.stdin is not None
        program.stdin.close()
        program.wait()
```

These pin rules cards 1.2 and 1.3 already implement (a dead ticket is probed and not counted; a ticket descriptor is
closed on `exec`), so they pass on the code as it is after Step 4. In the killed-waiter test, `forked`'s exit then
kills the zombie (succeeds, changes nothing) and reaps it once with `os.waitpid` (Review Focus 3).

- [ ] **Step 7: Run the card's tests**

Run: `timeout 300 uv run pytest -q tests/modules/resources/adapters/test_flock_slot_line.py tests/modules/resources/adapters/test_flock_slot_files.py tests/architecture/test_one_fork_site.py`
Expected: all pass. If `test_one_fork_site.py` or any existing test fails: STOP and report it (spec §6), do not adapt
a test.

- [ ] **Step 8: Run lint and the architecture check**

Run: `uv run ruff check`
Expected: `All checks passed!`

Run: `uv run xarch check --strict`
Expected: no finding. If a guard reports `forked` (in `line_children.py`) as a duplicate of `_child` of
`test_flock_slot_files.py`: then, and only then, move the shared part into
`tests/modules/resources/adapters/slot_children.py`, import it in both test files, change no test, and say so in the
result; if that is not enough, STOP. If the check asks for a change in any file other than the three of this card,
STOP and report it.

- [ ] **Step 9: Check the review focus by hand, then revert the check**

Temporarily (do not commit) change the first line of `report_the_parents_ticket`'s body in `line_children.py` from
`os.close(hold_w)` to `raise RuntimeError("check")`, then run:

`timeout 300 uv run pytest -q tests/modules/resources/adapters/test_flock_slot_line.py::test_a_forked_child_neither_keeps_nor_drops_its_parents_ticket`

Expected: FAIL quickly (no hang) with `b'' == b'\x00'` and the message showing a traceback with `RuntimeError: check`
(Review Focus 1: the parent read EOF; Review Focus 2: the assertion failed inside `with forked(...)` and the test
still ended, the child killed and reaped). Restore `os.close(hold_w)` as the first line of
`report_the_parents_ticket`'s body and rerun the same command: PASS.

- [ ] **Step 10: Check the size**

Run: `git add -N tests/modules/resources/adapters/line_children.py && git diff -M --numstat -- unlit tests`
Expected: the added plus removed lines sum to under 350 (estimate about 150). If over 350: STOP and report (spec §6
gives the split).

- [ ] **Step 11: Commit**

```bash
git add unlit/modules/resources/adapters/flock_slot_line.py tests/modules/resources/adapters/line_children.py tests/modules/resources/adapters/test_flock_slot_line.py
git commit -m "feat(resources): a forked child leaves its parent's tickets, pinned with a killed waiter and a started program

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```
<!-- task-pipeline: validated -->
<!-- task-pipeline: card-text 7b2c85d2 -->
