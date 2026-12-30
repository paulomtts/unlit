# 1.4 resources: a dead waiter, a fork, a started program — design spec

Card `6df12194` (plan card 4 of the slot line, Plan-Key `slot-line/processes`), blocked by card 1.3 (`f8487948`,
merged on this branch as `568febb5` and `34104289`).

Parent design: `docs/superpowers/specs/2026-12-29-slot-line-design.md` on the local branch `docs/slot-line-spec`
(read with `git show docs/slot-line-spec:docs/superpowers/specs/2026-12-29-slot-line-design.md`). Line numbers below
are lines of that file. Parent plan: `docs/superpowers/plans/2026-12-29-slot-line.md`, section `## Card 4:` on the
same branch. Where this spec, the card, the plan and the design differ, the card is right.

## 1. Goal

The tickets of `FlockSlotLine` behave across real processes:

- a waiter that was killed is not counted by the next `ahead` (L5);
- a child forked from a process that holds a ticket holds no ticket of its parent, and cannot drop it (L12);
- a program started from such a process inherits no ticket (L12).

The code change is one method and one at-fork hook in the adapter. The rest is tests with real child processes and
their test-support bodies. Nothing calls the line yet: no running behaviour of `unlit` changes.

## 2. Inherited constraints

| Source | Constraint |
|---|---|
| design L5, L31 | A dead waiter costs nothing: its place is not counted from the next ask on. |
| design L12, L38 | A forked child holds no place of its parent; a started program inherits none. |
| design 4.1, L131-132 | A ticket is held through a descriptor opened by `FlockFiles.open`, not inherited on `exec`. Alive while a descriptor holds its lock, dead otherwise. |
| design 4.1, L133-136 | A new number is one above the highest of the folder's files and this process's own tickets of the class. |
| design 4.3, L203-206 | `ahead` probes another's ticket without waiting: not obtained means alive; obtained means dead and not counted. |
| design 4.3, L209-210 | `drop` answers `False`, changing nothing, for a ticket this instance does not hold. Never raises. |
| design 4.3, L213-215 | `FlockSlotLine` registers the same at-fork hook as `FlockSlotFiles`: in a forked child every ticket descriptor is closed without unlocking and forgotten. |
| design L11, L37 | Nothing stored changes: no `runs.db` change, no new event kind, command, option or exit code. |
| `CLAUDE.md`, card rules | No `#` comments in `unlit/` or `tests/`; docstrings state the contract only; no existing test edited; nothing added to `tests/fakes/`; no fake or stand-in for the line; no sleeps, no wall clock; `tmp_path` only; never set `TMPDIR`; nothing written in `/tmp` or `/dev/shm` by name. |
| card, safety | A child process belongs to the test that started it, is driven through pipes, and is always ended and reaped by that test, also when an assertion fails. |
| `tests/architecture/test_one_fork_site.py` | No name `fork`, `forkpty` or `setsid` in `unlit/` outside `unlit/infra/process_fork.py`. `os.register_at_fork` is not such a name (`flock_slot_files.py` already uses it). |

## 3. Observable behaviour

### 3.1 `FlockSlotLine.leave_inherited_tickets` (`unlit/modules/resources/adapters/flock_slot_line.py`)

```python
def leave_inherited_tickets(self) -> None: ...
```

Called in a child just forked from the process that built the instance. After the call:

- the instance has a new `threading.Lock` (a lock held by another thread of the parent at the fork does not block
  the child);
- every descriptor of a ticket the instance held is closed with `os.close`, every `OSError` ignored. It is **never
  unlocked**: `flock` locks belong to the open file description the parent shares, so an unlock would release the
  parent's ticket;
- the instance holds no ticket: `drop(kind, n)` answers `False` for every ticket the parent took, and `ahead` probes
  those files like any other process's ticket (and sees them alive while the parent holds them);
- the parent's tickets stay held, by the parent alone; the parent's `drop` of one makes it dead.

Docstring, contract only, in the words of `FlockSlotFiles.leave_inherited_holds`: "In a child just forked from this
process: close the descriptor of every ticket, ignoring an `OSError` and never unlocking, and forget every ticket, so
the parent's tickets stay held by the parent alone."

### 3.2 The at-fork hook (same file, module level)

Shaped exactly as at the end of `unlit/modules/resources/adapters/flock_slot_files.py` (l. 155-167), with names of
its own in this module:

- `_INSTANCES: "weakref.WeakSet[FlockSlotLine]" = weakref.WeakSet()`;
- `__init__` adds the instance to it as its last statement (through a module function `_watch(line)`, as
  `FlockSlotFiles` does), so an instance that is no longer referenced is not kept alive by the hook;
- `_after_fork_in_child()` calls `leave_inherited_tickets()` on each of `list(_INSTANCES)`;
- `os.register_at_fork(after_in_child=_after_fork_in_child)` runs once, at import of the module.

The hook runs on `os.fork` (used by `fork_session` in `unlit/infra/process_fork.py`). It does not run for
`subprocess.Popen`, whose child execs at once; there the descriptors' close-on-`exec` flag, set by `FlockFiles.open`,
is what keeps the ticket from the program (design L132).

Docstrings that change:

- the class docstring of `FlockSlotLine` gains one sentence: "A child forked from this process holds none of its
  tickets and knows none of them."
- the docstring of `__init__` becomes: "Takes no lock, opens nothing and creates no folder; the instance is watched
  by the process's one at-fork hook."

`take`, `ahead`, `drop`, `_next`, `_alive`, `_close` and their docstrings do not change.

### 3.3 Test support: `tests/modules/resources/adapters/line_children.py` (new)

`uv run xarch where tests/modules/resources/adapters/line_children.py` answers: support, unit tier, mirrors
`adapters/` of module `resources`; may import the module's `adapters/`, `infra/`; test code from
`tests/modules/resources/` only. Its shape follows `slot_children.py` beside it. Module docstring: "Test support: the
bodies a child forked by `fork_session` runs against the slot line, and the context manager that forks one."

```python
def hold_a_ticket(folder: Path, ready_w: int, hold_r: int, hold_w: int) -> None: ...
def report_the_parents_ticket(line: FlockSlotLine, ticket: int, ready_w: int, hold_r: int, hold_w: int) -> None: ...
@contextmanager
def forked(tmp_path: Path, body: Callable[[int, int, int], None]) -> Iterator[tuple[int, int]]: ...
```

- `hold_a_ticket`: close `hold_w`; build `FlockSlotLine(folder, FlockFiles())`; `ticket = line.take("gate")`;
  `os.write(ready_w, bytes([ticket]))`; block on `os.read(hold_r, 1)`. The ticket stays held until the child is
  killed or the parent's `hold_w` closes. A number of 256 or more raises in `bytes([...])`; the tests never come near.
- `report_the_parents_ticket`: close `hold_w`; `os.write(ready_w, bytes([int(line.drop("gate", ticket))]))`, so one
  byte, 0 or 1; block on `os.read(hold_r, 1)`.
- `forked(tmp_path, body)`:
  1. touch `tmp_path / "child.log"` (`fork_session` needs it to exist);
  2. open two pipes: `ready_r, ready_w` and `hold_r, hold_w`;
  3. `pid, go, _ = fork_session(lambda: body(ready_w, hold_r, hold_w), log)`;
  4. in the parent: close `ready_w` and `hold_r`, call `go()`;
  5. `yield pid, ready_r`;
  6. at exit, whatever happened (an assertion failed, `go` raised, the child is already dead): close every pipe end
     still open in the parent (at least `hold_w` and `ready_r`); if a child was forked, `os.kill(pid, SIGKILL)` with
     `ProcessLookupError` ignored, then `os.waitpid(pid, 0)`. Closing `hold_w` first lets a blocked child see EOF and
     exit on its own; the kill covers a child that does not.
  - No dataclass; `forked` alone reaps the child. A test that kills the child earlier waits for its death with
    `os.waitid(os.P_PID, pid, os.WEXITED | os.WNOWAIT)`, which leaves the zombie for `forked` to reap; `os.kill` on
    that zombie succeeds and changes nothing.
  - A test checks that a child lives with `os.waitid(os.P_PID, pid, os.WEXITED | os.WNOHANG | os.WNOWAIT) is None`,
    never with `os.waitpid`, which would reap it.
  - When the fork itself fails, every pipe end is closed and the `OSError` raises; nothing is reaped.
  - A test that wants the child's traceback for an assertion message reads `tmp_path / "child.log"`.

`slot_children.py` and `test_flock_slot_files.py` do not change (but see §6, the duplicate stop).

## 4. Tests

All five are added at the end of `tests/modules/resources/adapters/test_flock_slot_line.py`, beside the adapter's
existing tests. **Tier: the adapter tests of the module `resources`** (`tests/modules/resources/adapters/`, the unit
tier by `xarch where`, as every test already in this file). Why there: each test proves a rule of the one adapter
`FlockSlotLine` with its real `infra/` client `FlockFiles`, which is the only way to prove a `flock` rule; no port and
no service is in sight. Real processes are needed because L5 and L12 are about other processes: a thread shares the
process's descriptors and cannot die alone. They are plain functions, not parametrized: each has its own setup of
children. They use the existing helpers `_line(tmp_path)` and `_is_held(path)` of the file. New imports: `signal`,
`subprocess`, `sys`, `functools.partial`, and `forked`, `hold_a_ticket`, `report_the_parents_ticket` from
`tests.modules.resources.adapters.line_children`.

`gate` below is the class; `<t>/line/gate/<n>.lock` the ticket file under `tmp_path`.

| Test | Given | When | Then |
|---|---|---|---|
| `test_a_forked_child_neither_keeps_nor_drops_its_parents_ticket` | `line = _line(tmp_path)`, `ticket = line.take("gate")` (1) | a child forked with `partial(report_the_parents_ticket, line, ticket)` reports | its byte is `b"\x00"` (the child holds no ticket to drop); the ticket file is still held (`_is_held` true: the child did not unlock it); then `line.drop("gate", ticket)` is `True` and, while the child still lives (`os.waitid(os.P_PID, pid, os.WEXITED \| os.WNOHANG \| os.WNOWAIT) is None`), `_line(tmp_path).ahead("gate", None) == 0` (the child kept no descriptor of it) |
| `test_a_second_process_s_ticket_is_ahead_and_the_next_number_is_higher` | a child forked with `partial(hold_a_ticket, tmp_path / "line")` | it reports its ticket | the byte is `bytes([1])`; a new line in the parent counts `ahead("gate", None) == 1`, takes `take("gate") == 2`, and counts `ahead("gate", 2) == 1` |
| `test_a_killed_waiter_s_ticket_is_not_counted_at_the_next_count` | a child that holds ticket 1 (as above, its byte read) | the test sends `SIGKILL` and waits with `os.waitid(os.P_PID, pid, os.WEXITED \| os.WNOWAIT)` | a new line counts `ahead("gate", None) == 0` and `1.lock` no longer exists (the count removed the dead file) |
| `test_a_waiter_that_lives_and_never_asks_stays_counted` | a child that holds ticket 1 and never calls the line again | a new line in the parent counts twice, `ahead("gate", None)` | both counts are 1; `1.lock` exists and is held; the child still lives (the same `waitid` with `WNOHANG \| WNOWAIT` answers `None`) |
| `test_a_started_program_does_not_inherit_a_ticket` | `line = _line(tmp_path)`, `ticket = line.take("gate")` | `subprocess.Popen([sys.executable, "-c", "import sys; sys.stdin.read()"], stdin=subprocess.PIPE, close_fds=False)` is started, then `line.drop("gate", ticket)` | `drop` is `True`; `program.poll() is None` (it still runs); a new line counts `ahead("gate", None) == 0`. In `finally`: close the program's stdin and `program.wait()`, as `test_a_started_program_does_not_inherit_a_slot` of `test_flock_slot_files.py` does |

What each test fails on if the code were wrong:

- no hook at all: the first test reads `b"\x01"` (the child drops its copy);
- a hook that forgets but does not close: the first test counts 1 ahead (the child's descriptor keeps the lock);
- a hook that unlocks instead of closing: the first test finds the file not held before the parent's drop;
- a ticket descriptor without close-on-`exec`: the fifth test counts 1 ahead (the program keeps the lock);
- a count that trusts the file's presence instead of probing: the third test counts 1.

Every read of a child's byte passes `(tmp_path / "child.log").read_text()` as the assertion message, so a child that
raised shows its traceback. No test sleeps, reads a clock or waits on a deadline: every wait is a blocking read of a
pipe, `os.waitid` on a killed child, or `program.wait()` after its stdin closed.

Run in a step, and only these:

```
uv run pytest -q tests/modules/resources/adapters/test_flock_slot_line.py tests/modules/resources/adapters/test_flock_slot_files.py tests/architecture/test_one_fork_site.py
uv run ruff check
uv run xarch check --strict
```

## 5. Out of scope

- Any caller of the line: `LineService`, the places, the governor's use of it, the wiring in `unlit/bootstrap/`
  (card 1.5 and later).
- `take`, `drop`, `ahead` and their contracts (cards 1.2, 1.3).
- `FlockSlotFiles`, `flock_slot_files.py`, `slot_children.py`, `test_flock_slot_files.py` (except the stop in §6).
- The port `SlotLine`: `leave_inherited_tickets` is an adapter method, not part of the port.
- `architecture/`, `tests/architecture/`, `ruff.toml`, `tests/fakes/`, `pyproject.toml`, `uv.lock`,
  `tests/recordings/`.

## 6. Stops

Stop, and say so in the result, if:

- `tests/architecture/test_one_fork_site.py` fails.
- a guard reports `forked` as a duplicate of `_child` of `test_flock_slot_files.py`. Then, and only then, move the
  shared part into `slot_children.py`, import it in both test files, change no test, and say so. If that is not
  enough, stop.
- any existing test fails: that is a finding, not something to adapt.
- `uv run xarch check --strict` asks for a change outside the three files of the card.
- the change passes 350 lines by `git diff -M --numstat` (plans and specs not counted). The split: (a) the hook,
  `forked`, `report_the_parents_ticket` and the first test; (b) `hold_a_ticket` and the other four tests.

Estimate: 15 lines of code, about 110 of tests and helpers, times 1.6: about 190.

## 7. For the planner

One task is enough: the hook has no observable effect without the first test, and the other four tests share
`forked`. If split, split as in §6. Order inside the task: write `line_children.py` and the first test, see it fail
on `b"\x01"` (no hook yet), add the hook, see it pass; then add the other four tests, which pass on the code as it
is (they pin L5 and the close-on-`exec` rule of cards 1.2 and 1.3 across real processes).

Review focus to carry into the plan:

1. A child that raises before writing its byte: the parent's `os.read` gets EOF (`b""`), not a hang, because the
   parent closed its `ready_w`; the assertion shows the log.
2. An assertion that fails inside `with forked(...)`: the child is still killed and reaped; no zombie and no open pipe
   end is left for the next test on the same `pytest-xdist` worker.
3. A child killed and waited with `WNOWAIT`, then `forked`'s exit: `kill` of the zombie succeeds, `waitpid` reaps it
   once; no `ChildProcessError`.
4. Instances of `FlockSlotLine` built by earlier tests of the worker are still in `_INSTANCES` at a fork: the hook
   runs on each in the child and must not raise (an already closed descriptor is an ignored `OSError`).
5. Another thread of the parent holding the instance's `threading.Lock` at the fork: the child's new lock means
   `drop` in `report_the_parents_ticket` does not deadlock.
