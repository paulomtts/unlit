# 1.10 tests: real processes in line — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or
> superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** prove with real operating-system processes, each building the real app with `build_app` over the real edges,
that the `gate` slot line keeps its order across processes, that a killed waiter costs nothing, and that a stopped
waiter is passed after its patience and is first again when it wakes.

**Architecture:** a small child program, `line_asker.py`, builds the app once over three folders it is given and
answers one command a line (`claim`, `release`, `leave`) on standard output. The parent test file starts several
children over the same three folders under `tmp_path` (one machine, one `fixed(2, 1)` machine file), asks them in a
fixed order through one helper `ask`, and kills and reaps every child in a fixture's `finally`. No file of `unlit/`
changes.

**Tech Stack:** Python 3.13, pytest, `subprocess`, `signal`, `os.waitpid`, `uv`, `ruff`, `xarch`.

**Spec:** `docs/superpowers/specs/1-10-tests-real-0e4d7b1d.md`, copied in full in the section "The spec" below. Executors
read both; where they differ, the spec is right.

## Global Constraints

- Two new files, nothing else: `tests/modules/resources/application/line_asker.py` and
  `tests/modules/resources/application/test_claim_slot_processes.py`.
- No file of `unlit/`, `architecture/`, `tests/architecture/`, `tests/fakes/`, `tests/recordings/`, `ruff.toml`,
  `pyproject.toml` or `uv.lock` touched; no existing test or helper edited.
- No `#` comments in `tests/` (tool directives aside; this plan adds none). Docstrings state the contract only.
- No sleep, no wall clock, no read that waits on a deadline (`tests/architecture/test_no_wall_clock.py` runs in the gate).
- Temporary files only under `tmp_path`; `TMPDIR` never set; nothing written in `/tmp` or `/dev/shm` by name.
- `print` is refused by `ruff` rule T20: the child writes with `sys.stdout.write(...)` then `sys.stdout.flush()`; no
  `noqa` is added.
- The child imports only the standard library, `unlit.bootstrap.app`, `unlit.bootstrap.settings` and
  `unlit.modules.resources.contract`: nothing of `tests.fakes`, directly or through another helper.
- The child gives every folder of `Settings`: `data_dir`, `config_dir`, `host_root`, and `temp_dir=data_dir`
  (`Settings` defaults `host_root` to `/` and `temp_dir` to `/tmp`).
- The machine file is `fixed(2, 1)`: `version = 1`, `[resources]`, `mode = "fixed"`, `agents_max = 2`, `gates_max = 1`.
- No at sign before a name in test text.
- Size: about 195 lines, limit 300 (`git diff -M --numstat`, specs and plans not counted); past 350 lines, stop and split
  (spec §7).
- In a step run only `uv run pytest -q tests/modules/resources/application/test_claim_slot_processes.py`,
  `uv run ruff check`, `uv run xarch check --strict`; the verify step runs the full gates.

## Review Focus

1. A child that dies at start (an import error, a wrong working directory): `ask` must fail the test with the child's
   error output, never hang. Pinned by Task 1's RED run (the child module does not exist yet, so the test must fail
   naming `No module named`) and by `test_a_child_that_ends_without_a_reply_fails_the_ask_with_its_error_output`
   (Task 1).
2. An assertion that fails while a child is stopped: the fixture's `finally` must still end it (`SIGKILL` ends a
   stopped process) and reap it, leaving no zombie or frozen process. `end` calls `kill()` then `wait()` on every
   started child; `Popen.poll`/`wait` never report a stopped child as ended, so nothing skips it.
3. A child whose standard error fills its pipe while the parent waits on standard output: the child writes nothing to
   standard error in normal use; on a crash its output closes, `ask` reads `""`, kills, reaps and only then reads
   standard error to its end.
4. `os.waitpid(pid, os.WUNTRACED)` reports the stop but does not reap: the later `wait()` in `end` reaps the child;
   nothing calls `waitpid` without `WUNTRACED` before it.
5. Several tests in parallel under `pytest-xdist`: each test's three folders are under its own `tmp_path`, so no two
   tests share a governor folder or a line.

---

## The spec

### 1.10 tests: real processes in line — spec

Card `0e4d7b1d` (plan card 12). Parent design: `docs/superpowers/specs/2026-12-29-slot-line-design.md` on the branch
`docs/slot-line-spec` (cited below as "design", by section and line). Plan: `docs/superpowers/plans/2026-12-29-slot-line.md`
on the same branch, "Card 12" (lines 457-486) and "Rules for every card" (lines 17-40). Requirements carried: L1, L4,
L5, L7 (design §2, lines 27, 30, 31, 33). Where this card differs from the plan or the design, the card is right.

#### 1. Goal

Prove, with real operating-system processes and the real controller built by `build_app` over the real edges, three
things the in-process tests of `test_claim_slot_line.py` cannot prove: the order of the line across processes, that a
killed waiter costs nothing, and that a stopped (frozen) waiter is passed after its patience and keeps its place for
when it wakes. Tests only; no file of `unlit/` changes. This is the last proof before a run uses the line.

Two new files, nothing else:

- `tests/modules/resources/application/line_asker.py`: a program (the child).
- `tests/modules/resources/application/test_claim_slot_processes.py`: the three tests (the parent).

`uv run xarch where` places both in the integration tier of module `resources` (the explore step ran it).

#### 2. Inherited constraints

- L1, order (design §2, line 27): while a step waits in line, no step refused after it starts before it, unless L4
  applies.
- L4, bounded in asks (line 30): a place is refused `line` at most `min(2 x places ahead, 12)` asks in a row without
  the line moving; the count starts again from 0 when the number ahead falls (`LINE_PATIENCE = 2`,
  `LINE_PATIENCE_MAX = 12`, `unlit/modules/resources/application/logic/slot_grant.py:1-5`; the reset is
  `LineService.standing`).
- L5, a dead waiter costs nothing (line 31); design §5 scenario 9 (line 386) and §6 row "A dead waiter" (line 413):
  the kernel frees the ticket's lock; the next ask that counts it does not count it.
- L7, one place per wait, given up on a grant (line 33); design §4.5 (lines 259-301): the place is given up after the
  slot is held.
- Scenario 3 (line 380): one slot frees, the later refused ask first and read `line`, the first is granted.
- Scenario 10 (line 387) and §6 row "A frozen waiter" (line 414): B is refused `line` twice, then granted; A keeps its
  place for when it wakes.
- Contract (design §4.6, lines 303-336): `ClaimSlot(kind, ceiling, place)`, `NEW_PLACE = 0`,
  `SlotWithheld.place` is the place to name at the next ask, `LeaveLine(place)` answers `LineLeft()`;
  `ReleaseSlot(hold)` answers `SlotReleased()` (exports of `unlit.modules.resources.contract`).
- `fixed` mode reads no clock and no sample: `GovernorService.claim` goes straight to `_take` with `short=False`
  (`unlit/modules/resources/application/services/governor_service.py:83-84`).
- Repository rules (`CLAUDE.md`, card rules): no `#` comments in `tests/` (tool directives aside); docstrings state the
  contract only; nothing added to `tests/fakes/`, no fake or stand-in for the line; no existing test or helper edited;
  no sleep, no wall clock; temporary files only under `tmp_path`; `TMPDIR` never set; nothing written in `/tmp` or
  `/dev/shm` by name; no at sign before a name in test text; no file of `unlit/`, `architecture/`,
  `tests/architecture/`, `ruff.toml`, `pyproject.toml` or `uv.lock` touched.

#### 3. The child: `line_asker.py`

Invocation: `python -m tests.modules.resources.application.line_asker <data_dir> <config_dir> <host_root>`, run with
the repository root as working directory (`tests/` has no `__init__.py`; the module path resolves only from there).

Must:

1. Build the app once at start: `build_app(Settings(data_dir=Path(argv[1]), author=None, resources=True,
   config_dir=Path(argv[2]), host_root=Path(argv[3]), temp_dir=Path(argv[1])))`, `edges` left out so the real edges
   are used (`unlit/bootstrap/app.py:272`, `unlit/bootstrap/settings.py`). Every folder is given; no default of
   `Settings` that points outside the test's `tmp_path` is used (`host_root` defaults to `/`, `temp_dir` to `/tmp`).
   It talks only to `app.resources` (`ResourcesController`).
2. Keep two values: the place to name (starts at `NEW_PLACE`) and the hold of the last grant.
3. Read standard input one line at a time; strip each line; end the program, exit status 0, at end of input.
4. Answer each command with exactly one line on standard output, written with `sys.stdout.write(...)` and then
   `sys.stdout.flush()` (`ruff` rule T20 refuses `print`; no `noqa` is added):
   - `claim`: `resources.claim(ClaimSlot("gate", None, place))`.
     - `SlotGranted`: answer `granted`; remember its `hold`; the place to name becomes `NEW_PLACE` again.
     - `SlotWithheld`: answer its `reason` as given (for example `limit`, `line`, `busy`); the place to name becomes
       its `place`.
     - Any other answer (`SlotRefused`): answer a line that is neither `granted` nor a reason above (for example
       `refused <reason>`), so the parent's assertion fails and names it.
   - `release`: `resources.release(ReleaseSlot(hold))`; answer `done`.
   - `leave`: `resources.leave(LeaveLine(place))`; answer `done`.
   - Any other line: answer `unknown <line>`, so a mistyped command in the parent fails instead of hanging.
5. Import nothing of `tests.fakes`, directly or through another helper: not `host_files.py`, not `wired.py`, not
   `conftest.py` of this folder. A killed child must leave no sandbox behind. Its imports are the standard library,
   `unlit.bootstrap.app`, `unlit.bootstrap.settings` and `unlit.modules.resources.contract`.
6. Module docstring: the contract above (arguments, commands, answers, end of input), nothing else.

#### 4. The parent: `test_claim_slot_processes.py`

Shared set-up (module-level helpers with contract docstrings, or one fixture):

- Folders, all under `tmp_path`: `data/`, `config/`, `host/` (`host/` stays empty; in `fixed` mode the host facts are
  read but nothing depends on them, and `FolderHostReader` answers `None`/`()` for missing files).
- The machine file `config/config.toml` holds the text of `fixed(2, 1)` of `host_files.py`:
  `version = 1`, `[resources]`, `mode = "fixed"`, `agents_max = 2`, `gates_max = 1` (one gate slot machine-wide).
  The parent may import `fixed` from `host_files.py` (only the child must avoid `tests.fakes`) or write the text
  inline.
- `start()`: `subprocess.Popen([sys.executable, "-m", "tests.modules.resources.application.line_asker", data,
  config, host], stdin=PIPE, stdout=PIPE, stderr=PIPE, text=True, cwd=<repository root>)`; the repository root is
  `Path(__file__).parents[4]`. The environment is inherited unchanged.
- `ask(child, command) -> str`: write `command + "\n"`, flush, read one line from the child's output and answer it
  stripped. When the read gives end of file (the child died or closed its output), the child is killed and reaped and
  the test fails with `pytest.fail` carrying the child's error output. No read waits on a deadline; a test never
  hangs on a dead child.
- Every child a test starts is killed (`SIGKILL`) and reaped (`wait()`) in a `finally`, also when an assertion fails,
  and its pipes are closed; a stopped child too, since `SIGKILL` ends a stopped process. A child already reaped by the
  test is not reaped twice in a way that raises.
- Each test runs its asks one after another; the order of the writes is the order of the asks. No sleep, no clock.

Notation below: `X`, `A`, `B`, `C` are children; `A: claim -> limit` means `ask(A, "claim") == "limit"`.

##### 4.1 `test_three_processes_get_the_slot_in_the_order_they_were_refused` (L1, L4, L7; scenario 3)

| Step | Ask | Answer |
|---|---|---|
| Given | `X: claim` | `granted` |
| | `A: claim`, then `B: claim`, then `C: claim` | `limit` each |
| When | `X: release` | `done` |
| Then | `C: claim` | `line` |
| | `B: claim` | `line` |
| | `A: claim` | `granted` |
| When | `A: release` | `done` |
| Then | `C: claim` | `line` |
| | `B: claim` | `granted` |
| When | `B: release` | `done` |
| Then | `C: claim` | `granted` |

After each release the last refused asks first and reads `line`; the slot goes A, B, C. C's second `line` is due to
the reset of L4: after A left, one place is ahead of C, fewer than the two at its last count, so its count starts from
0 again.

##### 4.2 `test_a_killed_first_in_line_is_passed_at_the_next_ask` (L5; scenario 9)

| Step | Ask | Answer |
|---|---|---|
| Given | `X: claim` | `granted` |
| | `A: claim`, then `B: claim` | `limit` each |
| When | `A` is sent `SIGKILL` and reaped (`wait()` returns `-SIGKILL`) | |
| | `X: release` | `done` |
| Then | `B: claim` | `granted` |

B is granted at its very next ask: A's ticket is not counted, so nobody stands ahead of B.

##### 4.3 `test_a_stopped_first_in_line_is_passed_after_two_asks_and_is_first_again_when_it_wakes` (L4, L1; scenario 10)

| Step | Ask | Answer |
|---|---|---|
| Given | `X: claim` | `granted` |
| | `A: claim`, then `B: claim` | `limit` each |
| When | `A` is sent `SIGSTOP` while it waits for its next command; `os.waitpid(A.pid, os.WUNTRACED)` reports it stopped (`os.WIFSTOPPED`) | |
| | `X: release` | `done` |
| Then | `B: claim` three times | `line`, `line`, `granted` |
| When | `A` is sent `SIGCONT` | |
| | `B: release` | `done` |
| Then | `B: claim` (a new wait, `NEW_PLACE`) | `line` |
| | `A: claim` | `granted` |

A stopped process still holds its ticket's lock, so it stays live and ahead: B yields `2 x 1` asks, then is granted
(L4). A keeps its place while stopped; when it wakes it is ahead of B's new place and is granted at once.

#### 5. Tests and their tier

| Test | Tier | Why this tier |
|---|---|---|
| 4.1 | integration, module `resources` | Real controller wired by `bootstrap`, real flock edges, several real processes on one machine; only processes prove order across separate lock holders. |
| 4.2 | integration, module `resources` | A kernel-freed lock on `SIGKILL` cannot be made in one process. |
| 4.3 | integration, module `resources` | A frozen holder that keeps its lock needs a real `SIGSTOP`ped process. |

The three tests are three functions, as the card names them; each is one fixed sequence of asks, so the Given / When /
Then rows are the steps above rather than `pytest.param` rows (the sequences share no shape a table would hold). The
existing autouse fixture `_empty_sandbox` of this folder's `conftest.py` runs for the parent and is harmless; no
test uses the sandbox's paths.

#### 6. Out of scope

- `agent` slots, `adaptive` mode, the memory check, the in-process fallback (card 1.9 covers adaptive mode).
- The step's wait, `SlotWaitService` naming a place (card 2.2, plan card 11); `ResourcesStepSlots` (card 2.1, plan
  card 10); the README (card 3.1, plan card 13).
- `leave` is offered by the child for completeness but no test here needs it; scenarios 7, 8, 22 are proved in-process
  by `test_leave_line.py`.
- Any change of `unlit/`, of `tests/fakes/`, of existing tests or helpers, of `tests/recordings/`.

#### 7. Stop conditions (stop and report, change nothing to get past them)

- `uv run xarch check --strict` or `uv run xarch where` refuses the child's imports or `subprocess`/`signal` in this
  folder: report what they say; do not move the tests to another tier.
- Building the app over the real edges reads or writes anything outside the three folders given (check the wiring of
  `build_app`, `_resources` and `real_edges`; any path from `HOME`, `/tmp` or the real `unlit` data folder is a stop).
- A test shows a defect of the line: report it with the failing test; change no code of `unlit/`.
- An existing test fails: report it; do not adapt it.
- The change passes 350 lines by `git diff -M --numstat` (specs and plans not counted). Split: the child and test 4.1;
  then 4.2 and 4.3.

#### 8. Size and verification

About 195 lines (120 x 1.6), limit 300. In a step run only:
`uv run pytest -q tests/modules/resources/application/test_claim_slot_processes.py`, `uv run ruff check`,
`uv run xarch check --strict`. The verify step runs the gates: `uv run pytest -q -n 4`, `uv run ruff check`,
`uv run xarch check --strict`.

#### 9. Review focus (inputs no listed test pins)

1. A child that dies at start (an import error, a wrong working directory): `ask` must fail the test with the child's
   error output, never hang. Pin: the parent's EOF path is the only way a dead child is read; a reviewer checks it
   kills, reaps and reads standard error after the read gives `""`.
2. An assertion that fails while a child is stopped: the `finally` must still end it (`SIGKILL` works on a stopped
   process) and reap it, leaving no zombie or frozen process on the machine.
3. A child whose standard error fills its pipe while the parent waits on standard output: the child writes nothing to
   standard error in normal use; only on a crash, after which its output closes and the parent reads standard error.
4. `os.waitpid(pid, os.WUNTRACED)` reports the stop but does not reap: the later `wait()` in the `finally` must still
   reap the child; nothing calls `waitpid` without `WUNTRACED` before it.
5. Several tests run in parallel under `pytest-xdist`: each test's folders are its own `tmp_path`, so no two tests
   share a governor folder or a line.

---

## File structure

| File | Responsibility |
|---|---|
| `tests/modules/resources/application/line_asker.py` (create) | The child: builds the app over three folders, answers `claim`, `release`, `leave`, one line each. |
| `tests/modules/resources/application/test_claim_slot_processes.py` (create) | The parent: the folders and the machine file, `Children` (start, end), `ask`, `end`, and the tests. |

`tests/modules/resources/application/` already has `__init__.py` and `tests/modules/__init__.py`,
`tests/modules/resources/__init__.py` exist; `tests/` has none, so `python -m tests.modules.resources.application.line_asker`
resolves only with the repository root as working directory. `Path(__file__).parents[4]` of the test file is the
repository root (`application` → `resources` → `modules` → `tests` → root).

Facts the code relies on, read from the tree:

- `build_app(settings: Settings, edges: Edges | None = None) -> App` (`unlit/bootstrap/app.py:272`); `App.resources` is a
  `ResourcesController` with `claim(ClaimSlot)`, `release(ReleaseSlot)`, `leave(LeaveLine)`
  (`unlit/modules/resources/application/controller.py:36-47`).
- `Settings(data_dir, author, verify_json=None, resources=True, config_dir=None, host_root=Path("/"),
  temp_dir=Path("/tmp"))` (`unlit/bootstrap/settings.py`).
- `_resources` builds every resources port from `settings.host_root`, `settings.config_dir` and
  `settings.data_dir / "governor"` (`unlit/bootstrap/app.py:357-378`); `SqliteClient` opens `data_dir/unlit.db` only at
  a thread's first `connect()`, which a `fixed` gate claim does not make.
- `ClaimSlot(kind, ceiling=None, place=None)`, `NEW_PLACE = 0`, `ReleaseSlot(hold)`, `LeaveLine(place: int)`
  (`unlit/modules/resources/contract/commands.py`); `SlotGranted(hold, changes=())`,
  `SlotWithheld(limit, running, reason, changes=(), place=None)`, `SlotRefused(kind, message)`
  (`unlit/modules/resources/contract/results.py`). All exported by `unlit.modules.resources.contract`.
- `LineService.leave(None | NEW_PLACE)` changes nothing (`line_service.py:101-115`).
- `fixed(agents, gates) -> str` of `tests/modules/resources/application/host_files.py` gives the machine file text; the
  parent may import it (it imports `tests.fakes.edges`, which only the child must avoid).
- The autouse fixture `_empty_sandbox` of this folder's `conftest.py` runs for the parent; no test uses the sandbox.

---

### Task 1: the child, the parent's helpers, and the order of three processes (§3, §4, §4.1)

**Files:**
- Create: `tests/modules/resources/application/test_claim_slot_processes.py`
- Create: `tests/modules/resources/application/line_asker.py`

**Interfaces:**
- Consumes: `build_app`, `Settings`, `NEW_PLACE`, `ClaimSlot`, `LeaveLine`, `ReleaseSlot`, `SlotGranted`, `SlotWithheld`
  (all exist); `fixed(agents: int, gates: int) -> str` from `host_files.py`.
- Produces (used by Task 2, same file): `ROOT: Path`, `ASKER: str`, `end(child: subprocess.Popen[str]) -> None`,
  `ask(child: subprocess.Popen[str], command: str) -> str`, class `Children` with `start() -> subprocess.Popen[str]`,
  `run(argv: list[str]) -> subprocess.Popen[str]`, `end_all() -> None`, and the fixture `children(tmp_path) -> Children`.
  The child program answers `granted`, a `SlotWithheld.reason` (`limit`, `line`, `busy`, ...), `refused <result>`,
  `done`, or `unknown <line>`.

- [ ] **Step 1: Write the failing test file (helpers, the helper's own test, and test 4.1)**

Create `tests/modules/resources/application/test_claim_slot_processes.py`:

```python
"""Use case: claim a slot of a class before a step starts, the slot line held by real processes on one machine."""
import contextlib
import subprocess
import sys
from collections.abc import Iterator
from pathlib import Path

import pytest

from tests.modules.resources.application.host_files import fixed

ROOT = Path(__file__).parents[4]
"""The repository root: the working directory of every child, from which the child's module path resolves."""

ASKER = "tests.modules.resources.application.line_asker"
"""The module path of the child program."""


def end(child: subprocess.Popen[str]) -> None:
    """Kill `child` with `SIGKILL`, stopped or not, reap it and close its pipes; a child already ended or reaped is only
    closed, and nothing raises."""
    child.kill()
    child.wait()
    for pipe in (child.stdin, child.stdout, child.stderr):
        if pipe is not None:
            with contextlib.suppress(OSError):
                pipe.close()


def ask(child: subprocess.Popen[str], command: str) -> str:
    """Send `command` to `child` as one line and answer its one-line reply, stripped. When the child gives no reply
    because it ended or closed its output, it is killed and reaped and the test fails with the child's error output."""
    assert child.stdin is not None and child.stdout is not None and child.stderr is not None
    with contextlib.suppress(BrokenPipeError):
        child.stdin.write(command + "\n")
        child.stdin.flush()
    reply = child.stdout.readline()
    if not reply:
        child.kill()
        child.wait()
        error = child.stderr.read()
        end(child)
        pytest.fail(f"the child gave no reply to {command!r}; its error output: {error}")
    return reply.strip()


class Children:
    """The children of one test, all over the data, config and host folders of one machine under the test's folder,
    whose machine file is `fixed(2, 1)`: one `gate` slot machine-wide."""

    def __init__(self, root: Path) -> None:
        self._folders = [root / "data", root / "config", root / "host"]
        for folder in self._folders:
            folder.mkdir()
        (root / "config" / "config.toml").write_text(fixed(2, 1), encoding="utf-8")
        self._started: list[subprocess.Popen[str]] = []

    def start(self) -> subprocess.Popen[str]:
        """Start one child program over the machine's folders, with the environment inherited unchanged."""
        return self.run([sys.executable, "-m", ASKER, *(str(folder) for folder in self._folders)])

    def run(self, argv: list[str]) -> subprocess.Popen[str]:
        """Start `argv` from the repository root with its three standard streams piped as text, ended by `end_all`."""
        child = subprocess.Popen(
            argv, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, cwd=ROOT
        )
        self._started.append(child)
        return child

    def end_all(self) -> None:
        """End every child started, in the order they were started."""
        for child in self._started:
            end(child)


@pytest.fixture
def children(tmp_path: Path) -> Iterator[Children]:
    """The test's children; every one is killed, reaped and closed when the test ends, also when it fails."""
    started = Children(tmp_path)
    try:
        yield started
    finally:
        started.end_all()


def test_a_child_that_ends_without_a_reply_fails_the_ask_with_its_error_output(children):
    child = children.run([sys.executable, "-c", "import sys; sys.stderr.write('no app here'); sys.exit(3)"])

    with pytest.raises(pytest.fail.Exception, match="no app here"):
        ask(child, "claim")

    assert child.poll() is not None


def test_three_processes_get_the_slot_in_the_order_they_were_refused(children):
    x, a, b, c = (children.start() for _ in range(4))
    assert ask(x, "claim") == "granted"
    assert [ask(a, "claim"), ask(b, "claim"), ask(c, "claim")] == ["limit", "limit", "limit"]

    assert ask(x, "release") == "done"
    assert [ask(c, "claim"), ask(b, "claim"), ask(a, "claim")] == ["line", "line", "granted"]

    assert ask(a, "release") == "done"
    assert [ask(c, "claim"), ask(b, "claim")] == ["line", "granted"]

    assert ask(b, "release") == "done"
    assert ask(c, "claim") == "granted"
```

`os` and `signal` are not imported yet: Task 2's tests use them and Task 2 Step 1 adds them, so `ruff` finds no
unused import in this task.

- [ ] **Step 2: Run the tests to see the order test fail**

Run: `timeout 300 uv run pytest -q tests/modules/resources/application/test_claim_slot_processes.py`
Expected: `test_a_child_that_ends_without_a_reply_fails_the_ask_with_its_error_output` PASSES;
`test_three_processes_get_the_slot_in_the_order_they_were_refused` FAILS, quickly and without hanging, with
`Failed: the child gave no reply to 'claim'; its error output: ... No module named tests.modules.resources.application.line_asker`.
This is Review Focus 1 proved on the real start path: a child that dies at start fails the ask with its error output.

- [ ] **Step 3: Write the child program**

Create `tests/modules/resources/application/line_asker.py`:

```python
"""A program that asks the `gate` slot line of one machine, one command a line.

Run as `python -m tests.modules.resources.application.line_asker <data_dir> <config_dir> <host_root>` from the
repository root. It builds the app once at start over the real edges, with `data_dir` also its temp folder, and keeps
the place to name, `NEW_PLACE` at start, and the hold of the last grant. Each line of standard input, stripped, is a
command answered by exactly one line of standard output:

- `claim`: claim a `gate` slot under no project ceiling, naming the place to name. `granted` when it is granted, and
  the place to name is `NEW_PLACE` again; the reason as given when it is withheld, and the place to name is the place
  it answered; `refused <result>` for any other result.
- `release`: give back the slot of the last grant; `done`.
- `leave`: give up the place to name, when there is one; `done`.
- any other line: `unknown <line>`.

At the end of its input the program ends with exit status 0.
"""
import sys
from pathlib import Path

from unlit.bootstrap.app import App, build_app
from unlit.bootstrap.settings import Settings
from unlit.modules.resources.contract import NEW_PLACE, ClaimSlot, LeaveLine, ReleaseSlot, SlotGranted, SlotWithheld


class _Asker:
    def __init__(self, app: App) -> None:
        self._resources = app.resources
        self._place: int | None = NEW_PLACE
        self._hold = 0

    def answer(self, command: str) -> str:
        if command == "claim":
            return self._claim()
        if command == "release":
            self._resources.release(ReleaseSlot(self._hold))
            return "done"
        if command == "leave":
            if self._place is not None:
                self._resources.leave(LeaveLine(self._place))
            return "done"
        return f"unknown {command}"

    def _claim(self) -> str:
        match self._resources.claim(ClaimSlot("gate", None, self._place)):
            case SlotGranted(hold=hold):
                self._hold, self._place = hold, NEW_PLACE
                return "granted"
            case SlotWithheld(reason=reason, place=place):
                self._place = place
                return reason
            case other:
                return f"refused {other}"


def main(argv: list[str]) -> int:
    """Answer the commands of standard input over the folders `argv[1]`, `argv[2]` and `argv[3]`; `0` at its end."""
    data, config, host = (Path(arg) for arg in argv[1:4])
    app = build_app(
        Settings(data_dir=data, author=None, resources=True, config_dir=config, host_root=host, temp_dir=data)
    )
    asker = _Asker(app)
    while line := sys.stdin.readline():
        sys.stdout.write(asker.answer(line.strip()) + "\n")
        sys.stdout.flush()
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
```

The child's imports are exactly the four the spec names: the standard library (`sys`, `pathlib`),
`unlit.bootstrap.app`, `unlit.bootstrap.settings` and `unlit.modules.resources.contract`. `_Asker` takes the `App` and
talks only to `app.resources`.

- [ ] **Step 4: Run the tests to see them pass**

Run: `timeout 300 uv run pytest -q tests/modules/resources/application/test_claim_slot_processes.py`
Expected: 2 passed.
If the order test fails on an answer (not on a missing reply), that is a defect of the line: stop and report it with
the failing output (spec §7); change no code of `unlit/`.

- [ ] **Step 5: Lint and check the architecture**

Run: `uv run ruff check`
Expected: `All checks passed!`

Run: `uv run xarch check --strict`
Expected: no violation. If it refuses the child's imports or `subprocess` in this folder, stop and report what it says
(spec §7); do not move the files to another tier.

- [ ] **Step 6: Commit**

```bash
git add tests/modules/resources/application/line_asker.py tests/modules/resources/application/test_claim_slot_processes.py
git commit -m "test(resources): three real processes get the gate slot in the order they were refused"
```

---

### Task 2: a killed and a stopped first in line (§4.2, §4.3)

**Files:**
- Modify: `tests/modules/resources/application/test_claim_slot_processes.py` (the import block; two tests appended at
  the end)

**Interfaces:**
- Consumes (Task 1, same file): the fixture `children(tmp_path) -> Children`, `Children.start() ->
  subprocess.Popen[str]`, `ask(child: subprocess.Popen[str], command: str) -> str`; the child's answers `granted`,
  `limit`, `line`, `done`.
- Produces: nothing later tasks use.

These two tests prove behaviour the line already has (cards 1.1-1.9 built it), so they are expected to pass at once.
Their RED is a wrong expectation: a test that fails here on an answer is a defect of the line, reported with the
failing output (spec §7), not adapted.

- [ ] **Step 1: Add `os` and `signal` to the import block**

The import block at the top of `test_claim_slot_processes.py` becomes:

```python
import contextlib
import os
import signal
import subprocess
import sys
from collections.abc import Iterator
from pathlib import Path

import pytest

from tests.modules.resources.application.host_files import fixed
```

- [ ] **Step 2: Append the two tests at the end of the file**

```python
def test_a_killed_first_in_line_is_passed_at_the_next_ask(children):
    x, a, b = (children.start() for _ in range(3))
    assert ask(x, "claim") == "granted"
    assert [ask(a, "claim"), ask(b, "claim")] == ["limit", "limit"]

    a.kill()
    assert a.wait() == -signal.SIGKILL
    assert ask(x, "release") == "done"

    assert ask(b, "claim") == "granted"


def test_a_stopped_first_in_line_is_passed_after_two_asks_and_is_first_again_when_it_wakes(children):
    x, a, b = (children.start() for _ in range(3))
    assert ask(x, "claim") == "granted"
    assert [ask(a, "claim"), ask(b, "claim")] == ["limit", "limit"]

    os.kill(a.pid, signal.SIGSTOP)
    _, status = os.waitpid(a.pid, os.WUNTRACED)
    assert os.WIFSTOPPED(status)
    assert ask(x, "release") == "done"

    assert [ask(b, "claim"), ask(b, "claim"), ask(b, "claim")] == ["line", "line", "granted"]

    os.kill(a.pid, signal.SIGCONT)
    assert ask(b, "release") == "done"

    assert [ask(b, "claim"), ask(a, "claim")] == ["line", "granted"]
```

`os.waitpid(a.pid, os.WUNTRACED)` returns when A has stopped and does not reap it; the fixture's `end` reaps it later
with `wait()` (Review Focus 4). If an assertion fails while A is stopped, `end` sends `SIGKILL`, which ends a stopped
process, and reaps it (Review Focus 2).

- [ ] **Step 3: Run the tests**

Run: `timeout 300 uv run pytest -q tests/modules/resources/application/test_claim_slot_processes.py`
Expected: 4 passed.
A failure on an answer is a defect of the line: stop and report it with the failing output; change no code of `unlit/`.

- [ ] **Step 4: Lint, check the architecture, count the lines**

Run: `uv run ruff check`
Expected: `All checks passed!`

Run: `uv run xarch check --strict`
Expected: no violation.

Run: `git diff -M --numstat 569824c1 -- tests/` (the commit this card starts from; the diff covers both tasks, committed
or not)
Expected: the two files together under 300 added lines (about 195 expected); past 350, stop and split as spec §7 says.

- [ ] **Step 5: Commit**

```bash
git add tests/modules/resources/application/test_claim_slot_processes.py
git commit -m "test(resources): a killed waiter costs nothing; a stopped one is passed and first again when it wakes"
```

---

## Self-review

1. **Spec coverage.** §3 child: invocation, `Settings` with every folder, the two kept values, line-by-line input with
   exit 0 at end, one answer per command written with `write` + `flush`, `claim`/`release`/`leave`/unknown, imports
   limited to the four the spec names, contract docstring: Task 1 Step 3. §4 shared set-up: folders, `fixed(2, 1)`,
   `start()` with `cwd=ROOT`, `ask` with the end-of-file path, kill and reap in a `finally`, no sleep: Task 1 Step 1.
   §4.1: Task 1. §4.2 and §4.3: Task 2. §7 stop conditions: Task 1 Steps 4-5, Task 2 Steps 3-4. §8 commands: every run
   step. §9 review focus: the Review Focus section above.
2. **Placeholders.** None: every code step holds the code.
3. **Type consistency.** `ask(child, command) -> str`, `end(child) -> None`, `Children.start/run/end_all`, the fixture
   `children` are named the same in both tasks; the child's answers (`granted`, `limit`, `line`, `done`) match the
   tests' expectations.
4. **Review Focus.** Item 1 has a test of its own (`test_a_child_that_ends_without_a_reply_...`) and Task 1's RED run.
   Items 2 and 4 are held by `end` (kill then wait on every child) and the single `waitpid` with `WUNTRACED`. Item 3 is
   held by `ask` reading standard error only after the child is reaped. Item 5 is held by `tmp_path` per test.
   The card names three tests; the fourth test pins the helper `ask` only (Review Focus 1) and adds no new file.
<!-- task-pipeline: validated -->
<!-- task-pipeline: card-text ea3833d2 -->
