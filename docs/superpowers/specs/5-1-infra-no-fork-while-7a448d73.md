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
