# 5.1 infra: no fork while another thread holds a connection (plan card 4.2)

Card `7a448d73`. Parent design: `docs/superpowers/specs/2026-12-30-small-faults-design.md`, section 6.3, items
**F4.8** (line 430) and **F4.9** (line 441); the reasoning behind them is section 6.1 (lines 315-327). Plan:
`docs/superpowers/plans/2026-12-30-small-faults.md`, card 4.2 and "Rules for every card" (line 16). Where the card
and these documents differ, the card is right.

## 1. Goal

`fork_session` refuses to fork while another **live** thread holds a connection of any `SqliteClient` of the
process. The refusal happens before the pipe is made, before a child exists, and before any connection is closed.
When nothing refuses, the fork goes on as today, except that connections held by live other threads are never
closed (today `close_every_connection()` closes them under the thread's feet).

Why (design 6.1, line 317; 6.3, line 443): no path of `unlit` forks beside a live thread today, so the refusal is
a tripwire for a defect of a future caller. A child forked while another thread is inside SQLite can inherit a lock
held mid-write and hang, or lose a write the parent committed. A warning was rejected (the harm is a lost write), and
so was refusing whenever any other thread is alive (the `pytest-xdist` workers always have other threads, and they
hold no connection).

## 2. Observable behavior

### 2.1 `ForkWithLiveConnectionsError` (new, `unlit/infra/sql/client.py`)

- A subclass of `RuntimeError`, public in `unlit.infra.sql.client`.
- `str(error)` is exactly one line (design F4.8, line 430; the card puts it on one line):

```
cannot fork: thread <thread name> holds an open connection to <path>; a child forked now could lose a committed write or hang inside SQLite
```

  `<thread name>` is `threading.Thread.name` of the holding thread; `<path>` is `str()` of the client's path as the
  client was built with it. When several threads or clients hold connections, the first one found is named; which
  one is first is not part of the contract.

### 2.2 `close_for_fork() -> None` (new, module-level, `unlit/infra/sql/client.py`)

1. **Look at every client first.** For every client in `_CLIENTS`, and for every entry of its `_opened`
   (thread ident → connection), the ident is "held by a live other thread" when it is not the caller's ident and
   `threading.enumerate()` has a thread with that ident. The live set is read the way `_register` reads it
   (`client.py:190-193`), with the client's lock held only while `_opened` is read.
2. **Refuse.** When any client has such an entry, `close_for_fork` raises `ForkWithLiveConnectionsError` naming
   that thread and that client's path. Nothing has been closed, in any client: every connection of every thread,
   the caller's included, still answers a query afterwards, and each thread's next `connect()` reuses its own
   connection.
3. **Else close, for every client:** the caller's connection and the connections of ended threads (idents no
   live thread has) are taken out of the client's bookkeeping (`_opened`, and the caller's `_local.connection`) and
   closed. The client's lock is held only to read and change which connection belongs to which thread, never while a
   connection closes (the class docstring's rule, `client.py:43-45`). A close that raises `sqlite3.Error` is logged
   and the rest still close, as `_close_each` does today.
4. After it returns, the next `connect()` of each client on the caller's thread opens a fresh connection.
5. A thread that is alive but has no entry in `_opened` (it never connected, or it called `close()`) does not
   refuse.

### 2.3 `fork_session` (`unlit/infra/process_fork.py`)

- It calls `close_for_fork()` where it calls `close_every_connection()` today (`process_fork.py:30`): after the two
  flushes, before `os.pipe()` and so before `os.fork()`.
- When `close_for_fork()` raises, `fork_session` raises the same `ForkWithLiveConnectionsError` unchanged: no pipe end
  was opened, no child exists, `_open_write_ends` is unchanged. Nothing in `unlit/` catches it (design F4.9,
  line 441: a defect of the caller, not a state a person can reach). Its only caller,
  `unlit/modules/harness/adapters/fork_detacher.py:28`, stays as it is.
- Its docstring's last sentences (`process_fork.py:24-26`) change to say: before it forks, the calling process
  closes its own connection and those of ended threads of every `SqliteClient`, so the child inherits no open
  database and the caller's next use of each client opens a new connection; when another live thread holds a
  connection of any client, it raises `ForkWithLiveConnectionsError` before the pipe is made and before the fork.

### 2.4 `SqliteClient` class docstring

The sentence "A process that is about to fork calls `close_every_connection()` first" (`client.py:31-32`) names
`close_for_fork()` instead. The rest of that paragraph (why: SQLite takes no lock for a child's connection opened
beside an inherited one) stays. The docstring of `close_for_fork` states sections 2.2.1-2.2.5 as its contract.

### 2.5 What does not change

- `close_every_connection()` keeps its body and docstring, and its test
  (`test_sql_client_side_files.py:111-137`), which pins that it closes a live thread's connection.
- `SqliteClient.close()`, `close_all()`, `peek()`, `leave_inherited_connections()`, `_register`, `_after_fork_in_child`.
- `tests/architecture/test_one_fork_site.py`; every existing test that forks; no command, option, event kind,
  exit code or stored shape (plan "Rules for every card", line 35).

## 3. The test helpers move

`test_sql_client_fork.py` needs `Worker`, `answered` and `in_a_child`, and `HANG_GUARD`, which they use, from
`tests/modules/board/adapters/test_sql_client_threads.py` (lines 18-19, 48-66, 69-73, 276-290). `xarch check`
refuses a test file that imports another test file, so:

- New file `tests/modules/board/adapters/client_threads.py`. `uv run xarch where` gives: kind support, unit tier,
  test code importable from `tests/modules/board/` only; may import `infra/`. It has a module docstring (contract
  only, for example "Threads and forked children that the tests of `SqliteClient` hold and let go.") and the four
  definitions moved **word for word**, docstrings included (the `HANG_GUARD` attribute docstring too), with the
  imports they need (`os`, `signal`, `threading`, `Callable`).
- `test_sql_client_threads.py` imports the four from `tests.modules.board.adapters.client_threads` (the import form
  the repository's other shared test helpers use) and drops the imports only those definitions used (`os`, `signal`,
  when ruff reports them unused). No test, fixture or other helper of that file changes by one line. `MIGRATIONS`,
  `Watched`, the `client` fixture and `marks` stay where they are.

This move is the guard step of the card: after it, the existing tests of `test_sql_client_threads.py` pass exactly
as before, and the move is committed on its own before any code changes.

## 4. Tests

All in the new `tests/modules/board/adapters/test_sql_client_fork.py`, **unit tier** (`xarch where`: a test of the
board's `adapters/` mirror that may import `infra/`; the client is real code and SQLite under `tmp_path` is its
own file, as in the neighbouring client tests). Module docstring starts with `Unit:`. The file builds its own
`SqliteClient(tmp_path / "<name>.db", (Migration(1, ("CREATE TABLE marks (n INTEGER)",)),))`; it does not import
anything from a test file. Every held thread is a `Worker` waiting on a `threading.Event`; the test sets the event
and calls `ended()` in a `finally`, so a failed assertion never leaves a thread behind. No sleep, no wall clock.

Each test names the new function or its error, so none can pass before the card's code (card: "No test of this
card can pass today"). Tests 3 and 6 are the ones against a guard that refuses too much.

| # | Test | Given | When | Then | Why this tier |
|---|---|---|---|---|---|
| 1 | `test_closing_for_a_fork_closes_the_caller_s_connection_and_those_of_ended_threads` | a client; the caller's connection; a connection opened by a `Worker` that has ended (via `answered`) | `close_for_fork()` | both old connections raise `sqlite3.ProgrammingError` matching "closed" on `execute("SELECT 1")`; the caller's next `connect()` yields a different connection that answers | unit: one real object asked directly |
| 2 | `test_a_live_thread_that_holds_a_connection_refuses_the_fork_and_nothing_is_closed` | a client at `tmp_path / "unlit.db"`; the caller's connection; a `Worker(name="holder")` that connected and waits on an event | `close_for_fork()` | raises `ForkWithLiveConnectionsError` whose `str` equals the exact line of 2.1 with `holder` and `str(tmp_path / "unlit.db")`; the caller's connection still answers `SELECT 1`, and the caller's next `connect()` yields that same connection; after release the holder's connection answers on its own thread | unit |
| 3 | `test_a_live_thread_that_closed_its_connection_does_not_refuse` | a client; a live `Worker` that connected, called `client.close()`, and waits | `close_for_fork()` | returns without raising; the caller's earlier connection is closed | unit; guard against refusing too much |
| 4 | `test_the_second_client_s_live_thread_refuses_before_the_first_client_is_closed` | two clients, `first.db` and `second.db`; the caller holds a connection of each; a live `Worker(name="holder")` holds a connection of `second` only | `close_for_fork()` | raises naming `holder` and `second.db`'s path (only it has a live holder, so this is deterministic); the caller's connections of **both** clients still answer, and the holder's answers after release. `_CLIENTS` is a set with no order, so the test asserts that no connection of either client was closed, not which client was looked at first | unit |
| 5 | `test_fork_session_refuses_before_a_child_exists` | a client with a live holder thread; `os.pipe` replaced by `monkeypatch` with a recorder that records the call and raises (one value of the real `os` module, for this test) | `fork_session(body, log)` | raises `ForkWithLiveConnectionsError`; the recorder was never called, so neither the pipe nor the fork (which follows it) happened; `body` never ran (the log is empty) | unit: `fork_session` is infra code called directly; the replaced `os.pipe` is the one edge |
| 6 | `test_a_fork_beside_threads_that_hold_no_connection_goes_on` | a client; the caller holds a connection; a live `Worker` that holds no connection waits on an event; an existing empty log under `tmp_path` | `fork_session(body, log)`, where `body` prints a marker; then `go()` | the child exits 0 (`os.waitstatus_to_exitcode`) and the log holds the marker; the test calls `go` and reaps with `os.waitpid(pid, 0)` in a `try/finally`, also when an assertion fails | unit with a real child, as `test_sql_client_side_files.py:49-82` forks; guard against refusing too much |

Run in a step only: `uv run pytest -q tests/modules/board/adapters/test_sql_client_fork.py
tests/modules/board/adapters/test_sql_client_threads.py tests/modules/board/adapters/test_sql_client_side_files.py
tests/modules/harness/adapters/test_fork_detacher.py tests/modules/resources/adapters/test_flock_slot_files.py
tests/modules/resources/adapters/test_flock_sample_ring.py`, `uv run ruff check`, `uv run xarch check --strict`.
These cover every existing caller of `fork_session` and of `os.fork` in tests.

## 5. Error paths and limits

- **Refusal** (2.2.2, 2.3): the only new error; it propagates unchanged and nothing catches it.
- **A close that fails** in the close pass is logged, as `_close_each` does, and does not stop the others.
- **Ident reuse.** `_opened` is keyed by ident (card contract). A connection left by an ended thread whose ident a
  new live thread now has looks held by that live thread and refuses. `_register` already treats such an entry as
  the new thread's to replace. This is accepted by the card's contract; if it shows up as an existing forking test
  meeting the refusal, that is a stop condition (section 7), not something to work around.
- **Between the look and the close** a thread could open a new connection. `close_for_fork` does not hold every
  client's lock across both passes; the callers fork with no other threads (design 6.1), and the refusal is a
  tripwire, not a lock.

## 6. Out of scope

- Reopening replaced side files (design F4.1 to F4.7, section 6.2): other cards of this milestone.
- The read-only connection of `DbRunStore`, which `SqliteClient` does not know.
- A warning in place of the error (rejected, design line 443).
- A caller that forks from inside an open `connect()` block: unchanged from today.
- Removing `close_every_connection`; any change to `fork_detacher.py`, `test_one_fork_site.py`, `tests/fakes/`,
  `architecture/`, `ruff.toml`, `pyproject.toml`, `uv.lock`.

## 7. Stop conditions (report, do not work around)

- An existing test that calls `fork_session` (or forks beside clients) now meets the refusal, also when the
  connection was left by another test of the same worker process: report it; do not change the test.
- `uv run xarch check --strict` reports `close_every_connection` as named by nothing, or by tests only (after this
  card its only user is `test_sql_client_side_files.py:14,129`): report its message.
- The change passes 300 lines by `git diff -M --numstat` (plans and specs not counted): stop there. Expected about
  220-260: the move counts about 45 lines twice, code about 35, the new tests about 130.
- A guard refuses, or its `fix:` line asks for a change outside the five files.

## 8. Rules inherited (plan "Rules for every card", lines 16-37; `CLAUDE.md`)

- No `#` comments in `unlit/` or `tests/`; docstrings state the contract only.
- No existing test is edited; `test_sql_client_threads.py` changes only its imports and the moved definitions.
- Temporary files only via `tmp_path`; nothing in `/tmp` or `/dev/shm` by name; `TMPDIR` never set.
- No test sleeps or reads the wall clock; threads and children are held by events and pipes and always ended by the
  test that started them.
- Never run `unlit` against the real store, never touch the board or a run.
- Gates (the verify step runs them): `uv run pytest -q -n 4`, `uv run ruff check`, `uv run xarch check --strict`.

## 9. Order for the planner

1. Move the helpers (section 3); the six step test files pass unchanged; commit.
2. Write the six tests of section 4; see them fail (import error of the new names).
3. Add `ForkWithLiveConnectionsError`, `close_for_fork`, the class docstring change; switch `fork_session` and its
   docstring; the six step test files, ruff and `xarch check --strict` green; commit.

---

# 5.1 infra: no fork while another thread holds a connection — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** `fork_session` raises `ForkWithLiveConnectionsError` before it makes a pipe or forks when another live thread holds a connection of any `SqliteClient`; otherwise it closes only the caller's connections and those of ended threads.

**Architecture:** A new module-level `close_for_fork()` in `unlit/infra/sql/client.py` looks at every client of `_CLIENTS` first (a private method `_held_by` per client, lock held only while `_opened` is read), raises when one has an entry of a live other thread, and only then closes, per client, the caller's connection and those of ended threads (a private method `_close_unless_held`, lock held only while the bookkeeping changes, closes outside it through `_close_each`). `fork_session` calls it where it calls `close_every_connection()` today. The test helpers `Worker`, `answered`, `in_a_child` and `HANG_GUARD` move word for word into a support file so the new test file can use them.

**Tech Stack:** Python 3.13, `sqlite3`, `threading`, `os.fork`, pytest (+ `pytest-xdist`), ruff, xarch.

**Spec:** `docs/superpowers/specs/5-1-infra-no-fork-while-7a448d73.md` (prepended above this plan).

## Global Constraints

- No `#` comments in `unlit/` or `tests/`; tool directives (`# noqa`, `# type: ignore`, `# pragma:`) stay.
- Docstrings state the contract only (what a caller can rely on), not history, implementation or a comparison with `am`.
- No existing test is edited; `test_sql_client_threads.py` changes only its imports and the moved definitions.
- Temporary files only via `tmp_path`; nothing in `/tmp` or `/dev/shm` by name; `TMPDIR` never set.
- No test sleeps or reads the wall clock; threads and children are held by events and pipes and always ended by the test that started them.
- No `print` anywhere (ruff `T20`): a child body writes with `os.write(1, ...)` (pytest replaces `sys.stdout`, so a write through it never reaches the child's `log`).
- Line length 140 (ruff).
- The error's `str` is exactly: `cannot fork: thread <thread name> holds an open connection to <path>; a child forked now could lose a committed write or hang inside SQLite`
- `close_every_connection()` keeps its body, its docstring and its test; `fork_detacher.py`, `test_one_fork_site.py`, `tests/fakes/`, `architecture/`, `ruff.toml`, `pyproject.toml`, `uv.lock` are not touched.
- The change stays under 300 lines by `git diff -M --numstat` (plans and specs not counted).
- STEP LIMIT: never run the whole suite or whole folders in a step; run only the six named test files. The verify step runs the gates.

## Review Focus

1. **A connection left in another client by an earlier test of the same xdist worker, under an ident a live thread of this test now has.** Thread idents are reused as soon as a thread ends, and `_CLIENTS` holds every client still referenced in the process. Expected: the new tests see only their own clients' holders. Pinned in Task 2 by the autouse fixture `no_connection_left_by_another_test`, which calls `close_every_connection()` before each test of `test_sql_client_fork.py`, while no thread of that test is alive yet.
2. **A live thread that holds no connection.** This covers the `pytest-xdist` execnet threads and any idle worker. Expected: the fork goes on. Pinned in Task 2 by tests 3 and 6.
3. **The refusal leaves nothing half-closed across clients.** Expected: when the second client refuses, the first client's connections are still open, because the look pass runs before any close. Pinned in Task 2 by test 4.
4. **The caller's own connection is never counted as a holder, even when the caller is inside a `connect()` block.** Expected: the caller's ident is left out of the live set, so the caller's own entry is closed, never refused. Pinned in Task 2 by tests 1 and 6: the caller holds a connection and the fork goes on.
5. **A refusal leaves no trace in `fork_session`.** Expected: no pipe, no child, nothing run. Pinned in Task 2 by test 5, where `os.pipe` records any call.

---

### Task 1: Move the thread and fork helpers into a support file (guard step)

**Files:**
- Create: `tests/modules/board/adapters/client_threads.py`
- Modify: `tests/modules/board/adapters/test_sql_client_threads.py:5-6` (imports `os`, `signal`), `:15` (new import before it), `:18-19` (`HANG_GUARD`), `:48-75` (`Worker`, `answered` and the two blank lines after), `:276-293` (`in_a_child` and the two blank lines after)

**Interfaces:**
- Consumes: nothing.
- Produces: `tests.modules.board.adapters.client_threads` with
  - `HANG_GUARD: int` (20, seconds)
  - `class Worker(threading.Thread)`: `__init__(self, work: Callable[[], object], name: str | None = None)`, attribute `answer: object`, `ended(self) -> object`
  - `answered(work: Callable[[], object]) -> object`
  - `in_a_child(work: Callable[[], bytes]) -> bytes`

This task changes no behavior. It is the guard step: after it, the existing tests of `test_sql_client_threads.py` pass exactly as before.

- [ ] **Step 1: Run the current tests of the file to record the baseline**

Run: `timeout 600 uv run pytest -q tests/modules/board/adapters/test_sql_client_threads.py`
Expected: all pass. Write down the count (for example `N passed`).

- [ ] **Step 2: Create the support file with the four definitions, word for word**

Create `tests/modules/board/adapters/client_threads.py` with exactly this content:

```python
"""Threads and forked children that the tests of `SqliteClient` hold and let go."""

import os
import signal
import threading
from collections.abc import Callable

HANG_GUARD = 20
"""Seconds after which a wait gives up, so a deadlock fails the test instead of stopping the suite."""


class Worker(threading.Thread):
    """A thread that runs `work` and keeps what it answered or raised."""

    def __init__(self, work: Callable[[], object], name: str | None = None) -> None:
        super().__init__(daemon=True, name=name)
        self._work = work
        self.answer: object = None

    def run(self) -> None:
        try:
            self.answer = self._work()
        except Exception as error:
            self.answer = error

    def ended(self) -> object:
        """What the thread answered or raised, once it has ended."""
        self.join(HANG_GUARD)
        assert not self.is_alive(), "the thread hangs"
        return self.answer


def answered(work: Callable[[], object]) -> object:
    """What `work` answers or raises on a thread of its own."""
    thread = Worker(work)
    thread.start()
    return thread.ended()


def in_a_child(work: Callable[[], bytes]) -> bytes:
    """What `work` answers in a forked child, or `b"hangs"` when it has not ended after `HANG_GUARD` seconds."""
    read, write = os.pipe()
    pid = os.fork()
    if pid == 0:
        signal.signal(signal.SIGALRM, signal.SIG_DFL)
        signal.alarm(HANG_GUARD)
        try:
            os.write(write, work())
        finally:
            os._exit(0)
    os.close(write)
    with os.fdopen(read, "rb") as answer:
        said = answer.read()
    os.waitpid(pid, 0)
    return said or b"hangs"
```

- [ ] **Step 3: Remove the moved definitions from the test file and import them**

Run this one command. `sed` reads every address against the original line numbers, so the four deletions and the insertion apply together:

```bash
sed -i \
  -e '5,6d' \
  -e '18,19d' \
  -e '48,75d' \
  -e '276,293d' \
  -e '15i from tests.modules.board.adapters.client_threads import HANG_GUARD, Worker, answered, in_a_child' \
  tests/modules/board/adapters/test_sql_client_threads.py
```

Then check that the head of the file is exactly:

```python
"""Unit: the connections a `SqliteClient` keeps for its threads, when threads end, start, close and fork at one moment.

Each race is held open at the point that matters, never repeated until it shows."""

import sqlite3
import threading
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from pathlib import Path

import pytest

from tests.modules.board.adapters.client_threads import HANG_GUARD, Worker, answered, in_a_child
from unlit.infra.sql.client import Migration, SqliteClient

MIGRATIONS = (Migration(1, ("CREATE TABLE marks (n INTEGER)",)),)

Close = Callable[["Watched"], None]
```

Also check these points:
- `def marks(client: SqliteClient) -> int:` is followed by two blank lines and then `def closing_all_as_it_opens(`.
- `def in_a_child` is gone from the file. The test that was right after it, `def test_a_child_forked_while_a_thread_registers_a_connection_opens_its_own(`, follows two blank lines after the end of `test_every_connection_of_an_ended_thread_is_closed_the_one_under_the_new_threads_ident_too`.
- `git diff --stat` shows the test file with 50 deletions and 1 insertion: `-50 +1`. Inspect it with `git diff tests/modules/board/adapters/test_sql_client_threads.py`. Every removed line is a line of `client_threads.py` (or a blank line or `import os` / `import signal`), and no test, fixture or other helper changed.

- [ ] **Step 4: Run the file's tests, ruff and xarch**

Run: `timeout 600 uv run pytest -q tests/modules/board/adapters/test_sql_client_threads.py`
Expected: the same `N passed` as in Step 1.

Run: `uv run ruff check`
Expected: `All checks passed!`. If ruff reports `I001` on the import block of `test_sql_client_threads.py`, run `uv run ruff check --fix tests/modules/board/adapters/test_sql_client_threads.py` and check the block again. The only expected layout is the one in Step 3, with `tests` in the first-party group. ruff treats it as first-party only once `client_threads.py` exists.

Run: `uv run xarch check --strict`
Expected: no violation. If a violation names `client_threads.py`, follow its `fix:` line. If the `fix:` line asks for a change outside the five files of this card, stop and report (spec section 7).

- [ ] **Step 5: Commit**

```bash
git add tests/modules/board/adapters/client_threads.py tests/modules/board/adapters/test_sql_client_threads.py
git commit -m "test(infra): move the thread and fork helpers of the SqliteClient tests into client_threads"
```

---

### Task 2: Refuse the fork while another live thread holds a connection

**Files:**
- Create: `tests/modules/board/adapters/test_sql_client_fork.py`
- Modify: `unlit/infra/sql/client.py:27-46` (class docstring), after `:184` (two private methods of `SqliteClient`, placed after `_open` and before `_register`), after `:250` (new error class and `close_for_fork`)
- Modify: `unlit/infra/process_fork.py:9` (import), `:24-26` (docstring), `:30` (call)

**Interfaces:**
- Consumes (Task 1): `from tests.modules.board.adapters.client_threads import HANG_GUARD, Worker`.
- Produces:
  - `unlit.infra.sql.client.ForkWithLiveConnectionsError(RuntimeError)`, built as `ForkWithLiveConnectionsError(thread: str, path: Path)`
  - `unlit.infra.sql.client.close_for_fork() -> None`
  - private `SqliteClient._held_by(self, live: Mapping[int, str]) -> str | None`
  - private `SqliteClient._close_unless_held(self, live: Collection[int]) -> None`

- [ ] **Step 1: Write the six failing tests**

Create `tests/modules/board/adapters/test_sql_client_fork.py` with exactly this content:

```python
"""Unit: a process forks beside its `SqliteClient` connections only when no other live thread holds one.

Every other thread is held by an event and has ended when its test ends."""

import os
import sqlite3
import threading
from collections.abc import Callable, Iterator
from contextlib import contextmanager

import pytest

from tests.modules.board.adapters.client_threads import HANG_GUARD, Worker
from unlit.infra.process_fork import fork_session
from unlit.infra.sql.client import (
    ForkWithLiveConnectionsError,
    Migration,
    SqliteClient,
    close_every_connection,
    close_for_fork,
)

MIGRATIONS = (Migration(1, ("CREATE TABLE marks (n INTEGER)",)),)


@pytest.fixture(autouse=True)
def no_connection_left_by_another_test() -> None:
    """Close what the clients of earlier tests of this process still hold, so a thread of this test whose ident an
    ended thread of theirs had is not taken for a holder."""
    close_every_connection()


def opened(client: SqliteClient) -> sqlite3.Connection:
    """The calling thread's connection of `client`, once it has answered a query."""
    with client.connect() as connection:
        connection.execute("SELECT 1").fetchone()
        return connection


def closed_again(client: SqliteClient) -> None:
    """Open the calling thread's connection of `client`, then close it."""
    opened(client)
    client.close()


@contextmanager
def alive(first: Callable[[], object], then: Callable[[], object] = lambda: None, name: str = "holder") -> Iterator[list[object]]:
    """A live thread named `name` that runs `first`, then waits until the block exits, then runs `then`.

    The list holds what `first` answered while the block runs, and also what `then` answered or raised once the
    thread has ended after the block."""
    ready, release = threading.Event(), threading.Event()
    said: list[object] = []

    def work() -> object:
        try:
            said.append(first())
        finally:
            ready.set()
        assert release.wait(HANG_GUARD)
        return then()

    worker = Worker(work, name=name)
    worker.start()
    try:
        assert ready.wait(HANG_GUARD) and said, "the thread did not start holding"
        yield said
    finally:
        release.set()
        said.append(worker.ended())


def test_closing_for_a_fork_closes_the_caller_s_connection_and_those_of_ended_threads(tmp_path):
    client = SqliteClient(tmp_path / "unlit.db", MIGRATIONS)
    mine = opened(client)
    theirs = Worker(lambda: opened(client))
    theirs.start()
    ended = theirs.ended()

    close_for_fork()

    for old in (ended, mine):
        with pytest.raises(sqlite3.ProgrammingError, match="closed"):
            old.execute("SELECT 1")
    assert opened(client) is not mine


def test_a_live_thread_that_holds_a_connection_refuses_the_fork_and_nothing_is_closed(tmp_path):
    client = SqliteClient(tmp_path / "unlit.db", MIGRATIONS)
    mine = opened(client)

    with alive(lambda: opened(client), then=lambda: opened(client)) as holder:
        with pytest.raises(ForkWithLiveConnectionsError) as refused:
            close_for_fork()
        after = opened(client)

    assert (str(refused.value), after is mine, holder[1] is holder[0]) == (
        f"cannot fork: thread holder holds an open connection to {tmp_path / 'unlit.db'}; "
        "a child forked now could lose a committed write or hang inside SQLite",
        True,
        True,
    )


def test_a_live_thread_that_closed_its_connection_does_not_refuse(tmp_path):
    client = SqliteClient(tmp_path / "unlit.db", MIGRATIONS)
    mine = opened(client)

    with alive(lambda: closed_again(client)):
        close_for_fork()

    with pytest.raises(sqlite3.ProgrammingError, match="closed"):
        mine.execute("SELECT 1")


def test_the_second_client_s_live_thread_refuses_before_the_first_client_is_closed(tmp_path):
    first = SqliteClient(tmp_path / "first.db", MIGRATIONS)
    second = SqliteClient(tmp_path / "second.db", MIGRATIONS)
    mine = (opened(first), opened(second))

    with alive(lambda: opened(second), then=lambda: opened(second)) as holder:
        with pytest.raises(ForkWithLiveConnectionsError) as refused:
            close_for_fork()
        after = (opened(first), opened(second))

    assert (str(refused.value), after[0] is mine[0], after[1] is mine[1], holder[1] is holder[0]) == (
        f"cannot fork: thread holder holds an open connection to {tmp_path / 'second.db'}; "
        "a child forked now could lose a committed write or hang inside SQLite",
        True,
        True,
        True,
    )


def test_fork_session_refuses_before_a_child_exists(tmp_path, monkeypatch):
    client = SqliteClient(tmp_path / "unlit.db", MIGRATIONS)
    log = tmp_path / "child.log"
    log.touch()
    piped: list[bool] = []

    def recording() -> tuple[int, int]:
        piped.append(True)
        raise AssertionError("a pipe was made")

    def body() -> None:
        os.write(1, b"ran\n")

    with alive(lambda: opened(client)):
        monkeypatch.setattr(os, "pipe", recording)
        with pytest.raises(ForkWithLiveConnectionsError):
            fork_session(body, log)
        monkeypatch.undo()

    assert (piped, log.read_text()) == ([], "")


def test_a_fork_beside_threads_that_hold_no_connection_goes_on(tmp_path):
    client = SqliteClient(tmp_path / "unlit.db", MIGRATIONS)
    opened(client)
    log = tmp_path / "child.log"
    log.touch()

    def body() -> None:
        os.write(1, b"forked\n")

    with alive(lambda: None, name="idle"):
        pid, go, _ = fork_session(body, log)
    try:
        go()
    finally:
        _, status = os.waitpid(pid, 0)

    assert (os.waitstatus_to_exitcode(status), log.read_text()) == (0, "forked\n")
```

Notes for the engineer:
- `alive` always sets its release event and calls `Worker.ended()` in a `finally`, so a failed assertion never leaves a thread behind.
- Test 1 opens the caller's connection first and the worker's after, and the worker has ended before `close_for_fork()` runs. The other order would let the caller's `connect()` close the ended thread's connection by itself (`_register`), and the test would pass without `close_for_fork` closing it. It uses `Worker` directly, not `answered`, because it needs the connection object.
- A child body writes with `os.write(1, ...)`, not `sys.stdout.write`: under pytest `sys.stdout` is a capture object, not file descriptor 1, which the child redirects to `log`.
- `monkeypatch.undo()` in test 5 puts the real `os.pipe` back before `alive` exits. The pytest teardown would undo it too.
- `fork_session` reaps nothing. Test 6 calls `go` and reaps with `os.waitpid(pid, 0)` in a `try/finally`, so the child is reaped also when `go` raises.

- [ ] **Step 2: Run the new tests to see them fail**

Run: `timeout 300 uv run pytest -q tests/modules/board/adapters/test_sql_client_fork.py`
Expected: collection error, `ImportError: cannot import name 'ForkWithLiveConnectionsError' from 'unlit.infra.sql.client'` (or `close_for_fork`).

- [ ] **Step 3: Add the two private methods to `SqliteClient`**

In `unlit/infra/sql/client.py`, change the import line 7 from:

```python
from collections.abc import Iterator, Sequence
```

to:

```python
from collections.abc import Collection, Iterator, Mapping, Sequence
```

Then insert these two methods right after the end of `_open` (after its line `        return connection, local`) and before `    def _register(`, with one blank line between methods:

```python
    def _held_by(self, live: Mapping[int, str]) -> str | None:
        """The name of a thread of `live` (ident to name) that holds a connection of this client, or `None`."""
        with self._lock:
            held = [ident for ident in self._opened if ident in live]
        return live[held[0]] if held else None

    def _close_unless_held(self, live: Collection[int]) -> None:
        """Close the calling thread's connection and those of every thread whose ident is not in `live`, so the
        calling thread's next `connect()` opens a fresh one."""
        with self._lock:
            connection = getattr(self._local, "connection", None)
            self._local.connection = None
            gone = [self._opened.pop(ident) for ident in list(self._opened) if ident not in live]
        if connection is not None and connection not in gone:
            gone.append(connection)
        self._close_each(gone)
```

- [ ] **Step 4: Add the error and `close_for_fork`**

In `unlit/infra/sql/client.py`, right after `close_every_connection` (after its line `        client.close_all()`) and before `def _after_fork_in_child`, insert, with two blank lines around each top-level definition:

```python
class ForkWithLiveConnectionsError(RuntimeError):
    """Raised before a fork when a live thread other than the caller holds a connection of a `SqliteClient`."""

    def __init__(self, thread: str, path: Path) -> None:
        super().__init__(
            f"cannot fork: thread {thread} holds an open connection to {path}; "
            "a child forked now could lose a committed write or hang inside SQLite"
        )


def close_for_fork() -> None:
    """Make this process ready to fork: refuse when another live thread holds a connection of any `SqliteClient`,
    else close the connections of the calling thread and of ended threads.

    When a thread other than the caller is alive and holds a connection of any client, it raises
    `ForkWithLiveConnectionsError` naming that thread and that client's path, and has closed nothing in any client:
    every connection of every thread, the caller's included, still answers, and each thread's next `connect()` reuses
    its own. Which holder is named when there are several is not part of the contract. A live thread that has no
    connection of a client, because it never connected or called `close()`, does not refuse. Otherwise the calling
    thread's connection and those ended threads left are closed in every client; a close that fails is logged and the
    others still close. The calling thread's next `connect()` of each client then opens a fresh one.
    """
    mine = threading.get_ident()
    live = {thread.ident: thread.name for thread in threading.enumerate() if thread.ident is not None and thread.ident != mine}
    clients = list(_CLIENTS)
    for client in clients:
        holder = client._held_by(live)
        if holder is not None:
            raise ForkWithLiveConnectionsError(holder, client._path)
    for client in clients:
        client._close_unless_held(live)
```

The `live = ...` line is 127 characters, within the 140 limit.

- [ ] **Step 5: Change the `SqliteClient` class docstring**

In `unlit/infra/sql/client.py`, replace these lines (31-35):

```python
    A process forked from one that used the client never uses or closes the connections it inherited: its first
    `connect()` on each thread opens a fresh one. A process that is about to fork calls `close_every_connection()`
    first: SQLite takes no lock for a connection a forked child opens beside an inherited one, so the child's
    connections would hold no lock another process could see, and the last other process to close the database
    would delete the `-wal` and `-shm` files under them.
```

with:

```python
    A process forked from one that used the client never uses or closes the connections it inherited: its first
    `connect()` on each thread opens a fresh one. A process that is about to fork calls `close_for_fork()` first:
    SQLite takes no lock for a connection a forked child opens beside an inherited one, so the child's connections
    would hold no lock another process could see, and the last other process to close the database would delete the
    `-wal` and `-shm` files under them.
```

- [ ] **Step 6: Switch `fork_session` to `close_for_fork`**

In `unlit/infra/process_fork.py`, change line 9 from:

```python
from unlit.infra.sql.client import close_every_connection
```

to:

```python
from unlit.infra.sql.client import close_for_fork
```

Change line 30 from:

```python
    close_every_connection()
```

to:

```python
    close_for_fork()
```

Replace the end of the docstring (lines 24-26):

```python
    gone. When the fork fails, no pipe end stays open and the `OSError` raises. The calling process closes the
    connections of every `SqliteClient`, on every thread, before it forks: the child inherits no open database, and
    the caller's next use of each client opens a new connection.
    """
```

with:

```python
    gone. When the fork fails, no pipe end stays open and the `OSError` raises. Before it forks, the calling process
    closes its own connection and those of ended threads of every `SqliteClient`: the child inherits no open database,
    and the caller's next use of each client opens a new connection. When another live thread holds a connection of
    any client, it raises `ForkWithLiveConnectionsError` before the pipe is made and before the fork.
    """
```

- [ ] **Step 7: Run the new tests to see them pass**

Run: `timeout 300 uv run pytest -q tests/modules/board/adapters/test_sql_client_fork.py`
Expected: `6 passed`.

- [ ] **Step 8: Run the six step test files, ruff and xarch**

Run:

```bash
timeout 600 uv run pytest -q tests/modules/board/adapters/test_sql_client_fork.py \
  tests/modules/board/adapters/test_sql_client_threads.py \
  tests/modules/board/adapters/test_sql_client_side_files.py \
  tests/modules/harness/adapters/test_fork_detacher.py \
  tests/modules/resources/adapters/test_flock_slot_files.py \
  tests/modules/resources/adapters/test_flock_sample_ring.py
```

Expected: all pass. If an existing test fails with `ForkWithLiveConnectionsError`, stop and report the test and the message. Do not change the test (spec section 7).

Run: `uv run ruff check`
Expected: `All checks passed!`

Run: `uv run xarch check --strict`
Expected: no violation. Stop and report in these cases (spec section 7): a violation names `close_every_connection` as named by nothing or by tests only, or a `fix:` line asks for a change outside the five files.

Run: `git diff -M --numstat HEAD~1 -- unlit tests` plus `git diff -M --numstat -- unlit tests` (the commit of Task 1 and the working tree)
Expected: added + deleted lines together under 300 (about 51 for Task 1, about 220 for Task 2). If over 300, stop and report.

- [ ] **Step 9: Commit**

```bash
git add unlit/infra/sql/client.py unlit/infra/process_fork.py tests/modules/board/adapters/test_sql_client_fork.py
git commit -m "fix(infra): refuse a fork while another live thread holds a SqliteClient connection"
```

---

## Self-review against the spec

- 2.1 error type, public, one-line message with thread name and `str(path)`: Task 2 Step 4. Exact text pinned by tests 2 and 4.
- 2.2.1 look at every client first, live set from `threading.enumerate()` minus the caller, lock only while `_opened` is read: `_held_by` plus the first loop of `close_for_fork`.
- 2.2.2 refuse, nothing closed in any client: the second loop runs only when the first loop has not raised. Pinned by tests 2 and 4.
- 2.2.3 close the caller's connection and those of ended threads, bookkeeping under the lock, closes outside it through `_close_each` (which logs a `sqlite3.Error`): `_close_unless_held`. Pinned by test 1.
- 2.2.4 the next `connect()` opens a fresh connection: `_local.connection = None`. Pinned by test 1 (`is not mine`).
- 2.2.5 a live thread with no entry does not refuse: tests 3 and 6.
- 2.3 `fork_session` calls it after the flushes and before `os.pipe()`, error not caught, docstring changed: Task 2 Step 6. Pinned by tests 5 and 6.
- 2.4 class docstring names `close_for_fork()`; the `close_for_fork` docstring states 2.2.1-2.2.5: Task 2 Steps 4-5.
- 2.5 `close_every_connection`, `close`, `close_all`, `peek`, `leave_inherited_connections`, `_register`, `_after_fork_in_child` untouched: no step edits them.
- 3 helper move word for word, own commit first: Task 1.
- 4 six tests, unit tier, own client, events, `finally`: Task 2 Step 1. The autouse fixture is the one addition, and it is explained in Review Focus 1.
- 7 stop conditions: Task 1 Step 4 and Task 2 Step 8.
<!-- task-pipeline: validated -->
<!-- task-pipeline: card-text 7adfc43b -->
