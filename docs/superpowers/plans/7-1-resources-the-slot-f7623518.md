STEP LIMIT: never run the whole suite or whole folders in implement or review; run only the named tests, ruff and xarch; the verify step runs the gate.

> The spec this plan implements, `docs/superpowers/specs/7-1-resources-the-slot-f7623518.md`, is prepended verbatim below; the plan starts at "Implementation Plan".

# 7.1 resources: the slot files — design

Card `f7623518`, story `62644a02` (M08 re-cut). Parent design:
`git show docs/m08-recut-spec:docs/superpowers/specs/2026-12-16-m08-run-ergonomics-recut-design.md` (cited below as
"design"); parent plan: `git show docs/m08-recut-spec:docs/superpowers/plans/2026-12-16-m08-run-ergonomics-recut.md`
(cited as "plan"), Task 7.1 at plan lines 678-710, Global Constraints at plan lines 20-42, Review Focus at plan lines
44-55.

## 0. Step limit (read first)

**In every step of this card (spec, plan, implement, review) never run the whole suite (no `uv run pytest -q -n 4`)
and never a whole folder such as `tests/` or `tests/modules/`.** A step has a 30-minute limit, and the whole suite
with the run's temp folder on disk does not fit in it; steps of two earlier milestones were killed for this. Run only
the test file this spec names (section 7), plus `uv run ruff check` and `uv run xarch check --strict`. The run's own
verify step runs the full gate after review. The reviewer does not run the suite either.

The plan written from this spec must open with this exact first line:

```
STEP LIMIT: never run the whole suite or whole folders in implement or review; run only the named tests, ruff and xarch; the verify step runs the gate.
```

## 1. What this card delivers

The machine-wide count of running steps, made from files. Design section 9.1 (lines 387-410):

> A slot is a file `<data dir>/governor/slots/<class>/<n>.lock`, `n` from 1, held with an exclusive `flock` for as
> long as the step runs, through a descriptor opened close-on-exec (`FlockFiles.open`), so the agent or the suite does
> not inherit it. The number running is the number of files held. The kernel frees a slot when its process dies.

This card builds the port `SlotFiles` and its adapter `FlockSlotFiles`, which claim, release and count those files.
It does **not** decide whether a claim is granted: the caller passes that decision in as `decide` (section 6).

Inherited from design section 3 "Locks" (lines 73-77): `FlockFiles` (`unlit/infra/file_lock.py`) opens a file
close-on-exec and takes an exclusive `flock` without waiting; a `flock` belongs to the open file description, so a
forked child that keeps the descriptor keeps the lock alive (the class of bug PR 70 fixed for SQLite).

## 2. Files

| Action | Path | Role (checked with `uv run xarch where`) |
|---|---|---|
| Create | `unlit/modules/resources/application/ports/slot_files.py` | port `SlotFiles` (a `Protocol`, like `ports/step_costs.py`) |
| Create | `unlit/modules/resources/adapters/flock_slot_files.py` | adapter `FlockSlotFiles` |
| Modify | `unlit/modules/resources/domain/errors.py` | add `SlotLocksUnavailable` |
| Create | `tests/modules/resources/adapters/test_flock_slot_files.py` | unit tests (section 7) |
| Create | `tests/modules/resources/adapters/slot_children.py` | bodies a forked child runs, like `ring_children.py` |

The design table of section 9.5 (lines 462-478) places the port and adapter at these paths. The implementer runs
`uv run xarch where <path>` for each new file before creating it (plan Global Constraints, lines 25-26).

**Dead-code guard.** A port must be named by another file of the app in the same card (plan line 26). The adapter
names it: `class FlockSlotFiles(SlotFiles)`, or with an annotated import of `SlotFiles`. If
`uv run xarch check --strict` still flags the port, wire `FlockSlotFiles` where the resources controller is built
(`unlit/bootstrap/app.py` `_resources()`, `ResourcesPorts` in `unlit/bootstrap/ports.py`), using the folder
`<data dir>/governor/slots`, and nothing more. `GovernorService` is card 7.2.

## 3. The files on disk

- `FlockSlotFiles(folder, flocks)` keeps one folder per class: `<folder>/agent/` and `<folder>/gate/` (`SlotKind` is
  `Literal["agent", "gate"]`, `unlit/modules/resources/domain/limits.py:5`). The caller passes
  `<data dir>/governor/slots` as `folder`.
- A class folder holds `gate.lock` and the slot files `<n>.lock`. A **slot file** is a file whose name is a positive
  decimal number without leading zeros followed by `.lock` (`1.lock`, `12.lock`). Every other name (`gate.lock`,
  `0.lock`, `07.lock`, `x.lock`, `notes.txt`) is not a slot file: it is never counted and never claimed.
- The **highest file** of a class is the largest `n` of its slot files, 0 when there is none.
- The **probe range** for a `span` is `1 .. max(span, highest file)`.
- A slot file is **held** when an exclusive `flock` taken without waiting on a new descriptor of it fails with "held"
  (`FlockFiles.try_lock` answers `False`). Because a `flock` belongs to the open file description, a file held by
  another instance in this same process counts as held too. A missing slot file is free.
- Files are never deleted. Every descriptor opened is close-on-exec (`FlockFiles.open`).

## 4. Behavior

### 4.1 `claim(kind, span, decide) -> tuple[int | None, int | None]`

1. Create `<folder>/<kind>/` when it is missing (parents too).
2. Open `<folder>/<kind>/gate.lock` and take its lock without waiting. If another descriptor holds it, close it and
   answer `(None, None)`: nothing is counted, `decide` is not called, no slot file is opened. (Design 9.1, lines 393-394:
   "not taken means 'try at the next poll'".)
3. Holding the gate lock, probe every number of the probe range. `running` is the number of slot files held.
   Keep the descriptor of the **lowest** free number. A free number whose file is missing is created when it is the
   lowest; otherwise it is left missing. Every other descriptor obtained is closed straight away.
4. Call `decide(running)` once.
   - `True`: keep the lowest free descriptor as a new hold and answer `(hold, running)`. `hold` is a positive int,
     new for this instance, never reused by it. If no number in the probe range was free, the claim takes the file
     `max(span, highest file) + 1`, so a grant always holds a file.
   - `False`: close the kept descriptor and answer `(None, running)`. No slot file stays held after a refusal.
5. Close the gate lock's descriptor whatever happens, `decide` raising included. What `decide` raises propagates,
   and no slot file stays held.

### 4.2 `release(hold) -> bool`

Closes the descriptor of `hold` and forgets it: `True`. A hold this instance does not know (never given, already
released, or forgotten after a fork) answers `False` and changes nothing.

The release **closes** the descriptor; it never calls `flock(LOCK_UN)`. Closing frees the lock only when no other
reference to the same open file description is left. That is the right rule: if a descriptor ever leaked to another
process, the slot would stay counted, which the tests in section 7 then catch, instead of being freed under a living
holder. The same applies to every other descriptor this adapter closes: gate lock, probes, refusals.

### 4.3 `running(kind, span) -> int`

The number of held slot files in the probe range, counted **without the gate lock**. It opens only slot files that
already exist, closes each probe descriptor straight away, and holds nothing afterwards. It creates no folder and no
file: a missing class folder answers 0. A probe that runs while a claim is in progress can make that claim count one
too many for an instant; the count it answers is never lower than the number of files held for its whole duration
(design 9.1, lines 402-404; plan Review Focus 5).

### 4.4 `held(kind) -> int`

The number of holds of class `kind` this instance has given and not released or forgotten. It touches no file.

### 4.5 Errors

Any `OSError` other than "held" from creating the class folder, opening a lock file or taking a lock raises
`SlotLocksUnavailable(text)`, where `text` is `str(error)`. Before it raises, every descriptor the call opened is
closed and no new hold is recorded. This is the error card 7.3 turns into `locks unavailable: <error>` (design 8.7,
lines 353-360). `running` raises it the same way.

`SlotLocksUnavailable(Exception)` lives in `unlit/modules/resources/domain/errors.py`. Its constructor takes
`text: str`, keeps it as `self.text`, and `str(error)` is `text`.

### 4.6 Threads

`claim`, `release`, `running` and `held` may be called from several threads of one process at once (a lane runs on a
worker thread, design section 3, line 64). The hold table is guarded by a `threading.Lock`. Two threads that claim the
same class at once: each opens its own descriptor of `gate.lock`, so the second sees the lock held and gets
`(None, None)`, exactly as a second process would.

### 4.7 A fork

Design 9.1, lines 407-411: the adapter registers `os.register_at_fork(after_in_child=...)` **once per process**,
however many instances are built (a module-level flag and a `weakref.WeakSet` of instances, as
`unlit/infra/sql/client.py` and `unlit/modules/runstore/adapters/db_run_store.py` do). In the child, the hook closes
every descriptor that every live instance holds, ignoring an `OSError` from `os.close`, never calling
`flock(LOCK_UN)`, and forgets all holds. So a child:

- does not keep its parent's slot alive (it holds no reference to the open file description);
- does not free its parent's slot (it never unlocks);
- reports `held(kind) == 0` and answers `False` to `release` of a hold its parent got.

### 4.8 A started program

Every descriptor is close-on-exec, so a program started by `subprocess` (even with `close_fds=False`) inherits no slot:
when this process releases, the slot is free although the program still runs.

## 5. The port

`SlotFiles` (`Protocol`) carries the four methods of section 4 with these exact signatures and contract docstrings:

```python
class SlotFiles(Protocol):
    def claim(self, kind: SlotKind, span: int, decide: Callable[[int], bool]) -> tuple[int | None, int | None]: ...
    def release(self, hold: int) -> bool: ...
    def running(self, kind: SlotKind, span: int) -> int: ...
    def held(self, kind: SlotKind) -> int: ...
```

`FlockSlotFiles.__init__(self, folder: Path, flocks: FlockFiles) -> None` takes no lock, opens nothing and creates no
folder; it registers the fork hook if this process has not yet done so and adds the instance to the set.

Docstrings follow `flock_sample_ring.py`: a class docstring plus one per method, each stating what a caller can rely
on, including the answers on refusal and what raises. No `#` comments.

## 6. Out of scope

- **The decision** of a claim (`running < limit`, the admission check, the project's ceiling): cards 7.2 and 7.3. Here
  `decide` is any callable.
- `GovernorService`, `ClaimSlot`, `ReleaseSlot` and the bootstrap wiring of the governor: card 7.2 onwards. The only
  bootstrap change allowed is the dead-code fallback of section 2.
- The in-process count when locks are unavailable and the `governor_limit` event: card 7.3.
- `unlit status` reading the slots: card 7.4.
- Waiting and polling for a slot (`SLOT_POLL`): story 8.
- No change to `FlockFiles`, `architecture/unlit/unlit.yaml`, the guards, `tests/architecture/` or
  `docs/project/engine-test-map/` (no existing test is renamed or removed).

## 7. Tests

All in `tests/modules/resources/adapters/test_flock_slot_files.py`, **unit tier**: the subject is one adapter over
real files in `tmp_path` and real `flock`s. Other processes are the only edge, and they are real processes made by
`fork_session` (`unlit/infra/process_fork.py:15`) or `subprocess.Popen`, not fakes. No `Fake*` class. Child bodies
live in `slot_children.py`. They signal through pipes as `test_flock_sample_ring.py` does (lines 93-118): a `ready`
pipe the child writes one byte to once it holds what it should, and a `hold` pipe it blocks on. Every pipe end is
closed and every child is killed and reaped in a `finally`. No test asserts on the wall clock; if a test must wait for
a state, it uses `wait_until` (`tests/modules/runstore/wait.py`). Each test builds its own `FlockSlotFiles` with a new
`FlockFiles()` on `tmp_path / "slots"`.

The first run, before the adapter exists, fails with `ModuleNotFoundError: No module named
'unlit.modules.resources.adapters.flock_slot_files'`.

| # | Test | What it proves |
|---|---|---|
| 1 | `test_a_claim_takes_the_lowest_free_file` | On an empty folder, `claim("agent", 4, yes)` answers `(h1, 0)` and holds `agent/1.lock`. A second claim through another instance answers `(h2, 1)` and holds `2.lock` (a probe from a third descriptor finds 1 and 2 held). After `release(h1)`, the next claim takes `1.lock` again. Only `1.lock` and `2.lock` exist after the first two claims: free numbers above the lowest are not created. |
| 2 | `test_the_count_is_the_files_others_hold` | With `1.lock` and `3.lock` held by raw `FlockFiles` descriptors, a claim calls `decide` with 2 and takes `2.lock`. A file above the span that is held (`9.lock`, span 4) is counted; `gate.lock`, `0.lock`, `07.lock` and `notes.txt` held the same way are not. `decide` is called exactly once per claim. |
| 3 | `test_a_refused_claim_keeps_no_file` | `decide = lambda running: False` answers `(None, 0)`; afterwards `held("agent") == 0`, and a raw descriptor can lock every slot file in the folder and `gate.lock`. A `decide` that raises propagates and also leaves every file free. |
| 4 | `test_a_release_frees_the_file_for_the_next_claim` | `release(hold)` is `True` and a new claim through another instance takes the same file. A second `release(hold)` is `False`, as is `release(999)`. |
| 5 | `test_a_second_process_holds_a_slot_this_one_counts` | A child forked by `fork_session` claims a slot and signals ready. This process's claim with `decide = lambda running: running < 1` answers `(None, 1)`, and `running("agent", 4) == 1`. |
| 6 | `test_a_dead_holder_frees_its_slot` | A child holds a slot. It is killed with `SIGKILL` and reaped with `os.waitpid`. The next claim with `decide = running < 1` is granted with `running == 0`. |
| 7 | `test_a_forked_child_neither_keeps_nor_frees_its_parents_slot` | This process claims, then forks a child with `fork_session`. The child reports through a pipe that its `held("agent") == 0` and its `release(<parent's hold>)` is `False`. While the child lives, `running("agent", 4) == 1` (the parent's slot counts once and is not freed by the child). After the parent's `release`, a claim with `decide = running < 1` is granted while the child still lives. Since release only closes (section 4.2), this last step fails if the child kept the descriptor. |
| 8 | `test_a_started_program_does_not_inherit_a_slot` | Holding a slot, this process starts `subprocess.Popen([sys.executable, "-c", "import sys; sys.stdin.read()"], stdin=subprocess.PIPE, close_fds=False)` (as `test_flock_sample_ring.py` line 146 does). It releases. While the program still runs, the next claim with `decide = running < 1` is granted. The program is ended in `finally`. |
| 9 | `test_a_gate_lock_held_elsewhere_means_try_again` | With `agent/gate.lock` held by a raw `FlockFiles` descriptor of this process, `claim` answers `(None, None)`, does not call `decide` (a `decide` that records its calls is never called), and creates no slot file. Once that descriptor is closed, the claim is granted. |
| 10 | `test_a_counting_reader_takes_no_slot` | On a missing folder, `running("agent", 4) == 0` and creates nothing (`tmp_path / "slots"` does not exist afterwards). With one slot held by another process (a forked child), `running` answers 1, not 0. After `running`, the reader instance's `held("agent") == 0`, and a claim with `decide = running < 2` through another instance is granted with `running == 1`, taking `2.lock`. |
| 11 | `test_the_two_classes_do_not_share_files` | A slot held in `agent` is not counted by `running("gate", 4)` or a `gate` claim. The gate claim takes `gate/1.lock`, and `held` counts each class apart. A gate lock held on `agent/gate.lock` does not stop a `gate` claim. |
| 12 | `test_a_folder_that_cannot_hold_locks_raises_slot_locks_unavailable` | `folder` is a regular file, so the class folder cannot be made. `claim` raises `SlotLocksUnavailable` whose `text` is the `OSError` text, `decide` is not called, and `held("agent") == 0`. `running` raises it too. (Review Focus 2 below.) |

## 8. Review focus

Inputs the design implies that are most likely to bite. Each is pinned by the named test.

1. **A reader writes nothing.** `unlit status` and the sampler count slots (design 9.1, line 402; plan Review Focus
   5). A reader that created files or folders would change the data folder from a read-only command. Pinned by test
   10.
2. **A folder where locks cannot be taken** (a file in the way, a file system without `flock`). This must raise
   `SlotLocksUnavailable`, leak no descriptor and record no hold, so that card 7.3 can fall back (design 8.7). Pinned
   by test 12.
3. **Stray names in a class folder** (`gate.lock`, `0.lock`, `07.lock`, notes). These must not count or be claimed;
   a held file above the span must count. Pinned by test 2.
4. **A release given twice, or a hold from another instance or a parent process.** It must answer `False` and change
   nothing. Pinned by tests 4 and 7.
5. **A `decide` that raises.** It must leave no slot and no gate lock held. Pinned by test 3.

## 9. Gates for this card

- `uv run pytest -q tests/modules/resources/adapters/test_flock_slot_files.py`
- `uv run pytest -q tests/modules/resources/domain/test_errors.py` (only if that file is touched)
- `uv run ruff check`
- `uv run xarch check --strict`

Size: about 300 changed lines of code and tests at most (plan line 22). Commit message:
`feat(resources): slot files, counted by flock and freed by the kernel`.

---

# 7.1 resources: the slot files Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or
> superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** The machine-wide count of running steps, made from `flock`ed files: a port `SlotFiles` and its adapter
`FlockSlotFiles` that claim, release and count `<folder>/<kind>/<n>.lock`.

**Architecture:** `FlockSlotFiles` keeps one folder per class (`agent`, `gate`). A claim takes the class's
`gate.lock` without waiting, probes the slot files with exclusive non-blocking `flock`s on new descriptors, calls the
caller's `decide(running)` once, and keeps the lowest free descriptor as a hold. A release only closes. Every
descriptor is close-on-exec, and an at-fork hook closes (never unlocks) the holds in a forked child. Errors from the
file system become `SlotLocksUnavailable(text)`.

**Tech Stack:** Python 3.13, `fcntl.flock` through `unlit/infra/file_lock.py` (`FlockFiles`), `os.register_at_fork`,
`weakref.WeakSet`, `threading.Lock`, `pytest`, `fork_session` (`unlit/infra/process_fork.py`), `subprocess`, `xarch`.

**Spec:** `docs/superpowers/specs/7-1-resources-the-slot-f7623518.md` (prepended above; section numbers below are
the spec's).

## Global Constraints

- STEP LIMIT: never run `uv run pytest -q -n 4`, `tests/` or any whole folder; run only
  `uv run pytest -q tests/modules/resources/adapters/test_flock_slot_files.py`, `uv run ruff check` and
  `uv run xarch check --strict`. The run's verify step runs the gate.
- Size: about 300 changed lines of code and tests at most (spec section 9); this card lands near 520 (see Self-review).
- Before creating a file: `uv run xarch where <path>` (already checked by the planner for the four new files: port
  under `application/ports/`, adapter under `adapters/`, test and support in the unit tier).
- A port must be named by another file of the app in the same card: `class FlockSlotFiles(SlotFiles)` does that (the
  planner checked that `xarch check --strict` accepts the port this way; it then asks only for the adapter's unit test).
- No `#` comments in `unlit/` or `tests/` (tool directives stay). Docstrings state the contract only.
- Tests run real code: real files in `tmp_path`, real `flock`s, real processes by `fork_session` or
  `subprocess.Popen`. No `Fake*` class.
- No test asserts on the wall clock and none sleeps; only `wait_until` (`tests/modules/runstore/wait.py`) waits on a
  deadline (this plan needs none: children signal through pipes).
- Temporary files only through `tmp_path`.
- Never `pkill`/`killall`/kill by pattern; signal only the PIDs `fork_session` returned to the test.
- No change to `FlockFiles`, `unlit/bootstrap/`, `architecture/unlit/unlit.yaml`, the guards, `tests/architecture/` or
  `docs/project/engine-test-map/`.
- Commit message of the card: `feat(resources): slot files, counted by flock and freed by the kernel`.

## Review Focus

1. **A reader writes nothing**: `running` on a missing folder answers 0 and creates neither folder nor file; with a
   slot held elsewhere it answers 1 and holds nothing after. Test: `test_a_counting_reader_takes_no_slot` (Task 2).
2. **A folder where locks cannot be taken** (a regular file where the folder should be): `claim` and `running` raise
   `SlotLocksUnavailable` with the `OSError` text, `decide` is not called, no hold is recorded. Test:
   `test_a_folder_that_cannot_hold_locks_raises_slot_locks_unavailable` (Task 1).
3. **Stray names in a class folder** (`gate.lock`, `0.lock`, `07.lock`, `x.lock`, `notes.txt`) are neither counted
   nor claimed, and a held file above the span (`9.lock`) is counted. Test: `test_the_count_is_the_files_others_hold`
   (Task 1).
4. **A release given twice, a hold of another instance, or a parent's hold in a child** answers `False` and changes
   nothing. Tests: `test_a_release_frees_the_file_for_the_next_claim` (Task 1),
   `test_a_forked_child_neither_keeps_nor_frees_its_parents_slot` (Task 2).
5. **A `decide` that raises** propagates and leaves no slot file and no gate lock held. Test:
   `test_a_refused_claim_keeps_no_file` (Task 1).

---

## File map

| Action | Path | Responsibility |
|---|---|---|
| Modify | `unlit/modules/resources/domain/errors.py` | add `SlotLocksUnavailable` |
| Create | `unlit/modules/resources/application/ports/slot_files.py` | port `SlotFiles` (`Protocol`) |
| Create | `unlit/modules/resources/adapters/flock_slot_files.py` | adapter `FlockSlotFiles` |
| Create | `tests/modules/resources/adapters/test_flock_slot_files.py` | the twelve unit tests of spec section 7 |
| Create | `tests/modules/resources/adapters/slot_children.py` | bodies a child forked by `fork_session` runs |

Facts the implementer needs (read, do not change):

- `FlockFiles` (`unlit/infra/file_lock.py`): `open(path) -> int` opens read-write, creates a missing file (not a
  missing folder: `FileNotFoundError`), close-on-exec; `try_lock(fd) -> bool` is `False` when another descriptor holds
  the lock and raises any other `OSError`; `close(fd)` closes (dropping the lock if no other reference to the open file
  description is left). A `flock` belongs to the open file description, so a second descriptor opened by this same
  process sees a lock held by the first as held.
- `SlotKind = Literal["agent", "gate"]` in `unlit/modules/resources/domain/limits.py`.
- `fork_session(body, log) -> (pid, go, abort)` (`unlit/infra/process_fork.py`): forks a child that runs `body()` after
  `go()`; the child's stdout/stderr go to `log`, which must exist. `os.fork` runs every `os.register_at_fork`
  `after_in_child` hook in the child before the body.
- On this machine both `Path("f/agent").mkdir(parents=True, exist_ok=True)` and `os.listdir("f/agent")` with `f` a
  regular file raise `NotADirectoryError("[Errno 20] Not a directory: 'f/agent'")`: the same text.

---

### Task 1: The error, the port and the adapter in one process

**Files:**
- Modify: `unlit/modules/resources/domain/errors.py` (append at the end)
- Create: `unlit/modules/resources/application/ports/slot_files.py`
- Create: `unlit/modules/resources/adapters/flock_slot_files.py`
- Test: `tests/modules/resources/adapters/test_flock_slot_files.py`

**Interfaces:**
- Consumes: `FlockFiles` (`unlit.infra.file_lock`), `SlotKind` (`unlit.modules.resources.domain.limits`).
- Produces:
  - `SlotLocksUnavailable(text: str)` in `unlit.modules.resources.domain.errors`; `.text`, `str(error) == text`.
  - `SlotFiles(Protocol)` in `unlit.modules.resources.application.ports.slot_files` with
    `claim(kind: SlotKind, span: int, decide: Callable[[int], bool]) -> tuple[int | None, int | None]`,
    `release(hold: int) -> bool`, `running(kind: SlotKind, span: int) -> int`, `held(kind: SlotKind) -> int`.
  - `FlockSlotFiles(folder: Path, flocks: FlockFiles)` in `unlit.modules.resources.adapters.flock_slot_files`,
    a subclass of `SlotFiles`. Task 2 adds its fork hook.

- [ ] **Step 1: Write the failing tests**

Create `tests/modules/resources/adapters/test_flock_slot_files.py`:

```python
import os
from pathlib import Path

import pytest

from unlit.infra.file_lock import FlockFiles
from unlit.modules.resources.adapters.flock_slot_files import FlockSlotFiles
from unlit.modules.resources.domain.errors import SlotLocksUnavailable


def _files(tmp_path: Path) -> FlockSlotFiles:
    return FlockSlotFiles(tmp_path / "slots", FlockFiles())


def _yes(running: int) -> bool:
    return True


def _below(limit: int):
    return lambda running: running < limit


def _hold(path: Path) -> int:
    path.parent.mkdir(parents=True, exist_ok=True)
    flocks = FlockFiles()
    fd = flocks.open(path)
    assert flocks.try_lock(fd)
    return fd


def _is_held(path: Path) -> bool:
    fd = os.open(path, os.O_RDONLY | os.O_CLOEXEC)
    try:
        return not FlockFiles().try_lock(fd)
    finally:
        os.close(fd)


def _names(folder: Path) -> set[str]:
    return {path.name for path in folder.iterdir()}


def _locks(folder: Path) -> dict[str, bool]:
    return {name: _is_held(folder / name) for name in _names(folder)}


def test_a_claim_takes_the_lowest_free_file(tmp_path: Path):
    agent = tmp_path / "slots" / "agent"
    first, second = _files(tmp_path), _files(tmp_path)

    h1, running1 = first.claim("agent", 4, _yes)
    h2, running2 = second.claim("agent", 4, _yes)

    assert (h1 is not None, running1, h2 is not None, running2) == (True, 0, True, 1)
    assert _locks(agent) == {"gate.lock": False, "1.lock": True, "2.lock": True}

    assert first.release(h1) is True
    h3, running3 = second.claim("agent", 4, _yes)
    assert (h3 is not None, running3) == (True, 1)
    assert _locks(agent) == {"gate.lock": False, "1.lock": True, "2.lock": True}


def test_the_count_is_the_files_others_hold(tmp_path: Path):
    agent = tmp_path / "slots" / "agent"
    files = _files(tmp_path)
    calls: list[int] = []

    def recording(running: int) -> bool:
        calls.append(running)
        return True

    raw = [_hold(agent / name) for name in ("1.lock", "3.lock")]
    try:
        hold, _ = files.claim("agent", 4, recording)
        assert (calls, _is_held(agent / "2.lock")) == ([2], True)
        assert files.release(hold) is True

        raw += [_hold(agent / name) for name in ("9.lock", "0.lock", "07.lock", "x.lock", "notes.txt")]
        hold, _ = files.claim("agent", 4, recording)
        assert (calls, _is_held(agent / "2.lock")) == ([2, 3], True)
        assert files.release(hold) is True
        assert not (agent / "4.lock").exists()

        raw.append(_hold(agent / "gate.lock"))
        assert files.running("agent", 4) == 3
    finally:
        for fd in raw:
            os.close(fd)


def test_a_refused_claim_keeps_no_file(tmp_path: Path):
    agent = tmp_path / "slots" / "agent"
    files = _files(tmp_path)

    def failing(running: int) -> bool:
        raise RuntimeError("the limit could not be read")

    assert files.claim("agent", 4, lambda running: False) == (None, 0)
    assert (files.held("agent"), _locks(agent)) == (0, {"gate.lock": False, "1.lock": False})

    with pytest.raises(RuntimeError, match="the limit could not be read"):
        files.claim("agent", 4, failing)
    assert (files.held("agent"), _locks(agent)) == (0, {"gate.lock": False, "1.lock": False})


def test_a_release_frees_the_file_for_the_next_claim(tmp_path: Path):
    agent = tmp_path / "slots" / "agent"
    first, second = _files(tmp_path), _files(tmp_path)
    hold, _ = first.claim("agent", 4, _yes)

    assert first.release(hold) is True
    again, running = second.claim("agent", 4, _yes)
    assert (again is not None, running) == (True, 0)
    assert _locks(agent) == {"gate.lock": False, "1.lock": True}

    assert (first.release(hold), first.release(999), first.held("agent")) == (False, False, 0)
    assert (_is_held(agent / "1.lock"), second.held("agent")) == (True, 1)


def test_a_gate_lock_held_elsewhere_means_try_again(tmp_path: Path):
    agent = tmp_path / "slots" / "agent"
    files = _files(tmp_path)
    calls: list[int] = []

    def recording(running: int) -> bool:
        calls.append(running)
        return True

    gate = _hold(agent / "gate.lock")
    try:
        assert files.claim("agent", 4, recording) == (None, None)
        assert (calls, _names(agent), files.held("agent")) == ([], {"gate.lock"}, 0)
    finally:
        os.close(gate)

    hold, running = files.claim("agent", 4, recording)
    assert (hold is not None, running, calls) == (True, 0, [0])


def test_the_two_classes_do_not_share_files(tmp_path: Path):
    slots = tmp_path / "slots"
    files = _files(tmp_path)
    files.claim("agent", 4, _yes)

    gate = _hold(slots / "agent" / "gate.lock")
    try:
        assert files.running("gate", 4) == 0
        hold, running = files.claim("gate", 4, _below(1))
        assert (hold is not None, running, _is_held(slots / "gate" / "1.lock")) == (True, 0, True)
        assert (files.held("agent"), files.held("gate")) == (1, 1)
    finally:
        os.close(gate)


def test_a_folder_that_cannot_hold_locks_raises_slot_locks_unavailable(tmp_path: Path):
    folder = tmp_path / "slots"
    folder.write_text("")
    with pytest.raises(NotADirectoryError) as expected:
        (folder / "agent").mkdir(parents=True, exist_ok=True)
    files = _files(tmp_path)
    calls: list[int] = []

    def recording(running: int) -> bool:
        calls.append(running)
        return True

    with pytest.raises(SlotLocksUnavailable) as claimed:
        files.claim("agent", 4, recording)
    assert (claimed.value.text, str(claimed.value), calls, files.held("agent")) == (
        str(expected.value), str(expected.value), [], 0
    )

    with pytest.raises(SlotLocksUnavailable) as counted:
        files.running("agent", 4)
    assert counted.value.text == str(expected.value)
```

- [ ] **Step 2: Run the tests to verify they fail**

Run: `uv run pytest -q tests/modules/resources/adapters/test_flock_slot_files.py`
Expected: collection error, `ModuleNotFoundError: No module named 'unlit.modules.resources.adapters.flock_slot_files'`.

- [ ] **Step 3: Add the error**

Append to `unlit/modules/resources/domain/errors.py` (after `MachineConfigError`, two blank lines before):

```python
class SlotLocksUnavailable(Exception):
    """The slot files cannot be locked: `text` is the text of the `OSError` that said so, and `str(error)` is `text`."""

    def __init__(self, text: str) -> None:
        super().__init__(text)
        self.text = text
```

- [ ] **Step 4: Write the port**

Create `unlit/modules/resources/application/ports/slot_files.py`:

```python
from collections.abc import Callable
from typing import Protocol

from unlit.modules.resources.domain.limits import SlotKind


class SlotFiles(Protocol):
    """The machine-wide count of running steps of each class: one slot held per running step, for as long as its
    holder keeps it and lives. The probe range of a class for a `span` is `1 .. max(span, highest slot)`."""

    def claim(self, kind: SlotKind, span: int, decide: Callable[[int], bool]) -> tuple[int | None, int | None]:
        """Under the class's gate lock, taken without waiting: count the slots others hold in the probe range, call
        `decide(running)` once, and answer `(hold, running)` with a new positive `hold` keeping the lowest free slot
        when it says yes, else `(None, running)` with no slot kept. `(None, None)`, with `decide` not called and
        nothing counted, when the gate lock is held elsewhere. What `decide` raises propagates and no slot is kept.
        Raises `SlotLocksUnavailable` when the slots cannot be locked, with no slot kept."""
        ...

    def release(self, hold: int) -> bool:
        """Give up the slot of `hold`: `True`; `False`, changing nothing, for a hold this instance did not give or has
        already released."""
        ...

    def running(self, kind: SlotKind, span: int) -> int:
        """The number of slots held in the probe range, counted without the gate lock: never lower than the slots held
        for the whole count, possibly one higher while a claim runs. Creates nothing and holds nothing afterwards.
        Raises `SlotLocksUnavailable` when the slots cannot be locked."""
        ...

    def held(self, kind: SlotKind) -> int:
        """The holds of the class `kind` this instance has given and not released."""
        ...
```

- [ ] **Step 5: Write the adapter**

Create `unlit/modules/resources/adapters/flock_slot_files.py`:

```python
import os
import re
import threading
from collections.abc import Callable
from pathlib import Path

from unlit.infra.file_lock import FlockFiles
from unlit.modules.resources.application.ports.slot_files import SlotFiles
from unlit.modules.resources.domain.errors import SlotLocksUnavailable
from unlit.modules.resources.domain.limits import SlotKind

_SLOT_FILE = re.compile(r"[1-9][0-9]*\.lock")
_GATE_FILE = "gate.lock"


class FlockSlotFiles(SlotFiles):
    """The slots of each class as files `<folder>/<kind>/<n>.lock`, `n` a positive decimal number without leading
    zeros, each held with an exclusive `flock` through a descriptor closed on `exec`; the kernel frees a slot when its
    holder dies. `<folder>/<kind>/gate.lock` lets one claim of a class count and take at a time. Every other name in a
    class folder is neither counted nor claimed, and no file is ever deleted. Its methods may be called from several
    threads at once."""

    def __init__(self, folder: Path, flocks: FlockFiles) -> None:
        """Takes no lock, opens nothing and creates no folder."""
        self._folder = folder
        self._flocks = flocks
        self._lock = threading.Lock()
        self._holds: dict[int, tuple[SlotKind, int]] = {}
        self._last = 0

    def claim(self, kind: SlotKind, span: int, decide: Callable[[int], bool]) -> tuple[int | None, int | None]:
        """Create `<folder>/<kind>/` when missing, take its `gate.lock` without waiting (`(None, None)`, nothing
        counted and `decide` not called, when another descriptor holds it), count the held slot files of the probe
        range, call `decide(running)` once, and on `True` keep the lowest free file (`max(span, highest file) + 1`
        when none is free; a missing file is created only when it is the one kept) as a new hold: `(hold, running)`.
        On `False`: `(None, running)` and no file kept. The gate lock is dropped whatever happens; what `decide` raises
        propagates with no file kept. Any `OSError` other than "held" raises `SlotLocksUnavailable(str(error))` with
        every descriptor of the call closed and no hold recorded."""
        folder = self._folder / kind
        try:
            folder.mkdir(parents=True, exist_ok=True)
            gate = self._flocks.open(folder / _GATE_FILE)
        except OSError as error:
            raise SlotLocksUnavailable(str(error)) from error
        try:
            if not self._try_lock(gate):
                return None, None
            running, free = self._probe(folder, span, keep=True)
            granted = False
            try:
                granted = bool(decide(running))
            finally:
                if not granted and free is not None:
                    self._flocks.close(free)
            if not granted or free is None:
                return None, running
            with self._lock:
                self._last += 1
                self._holds[self._last] = (kind, free)
                return self._last, running
        finally:
            self._flocks.close(gate)

    def release(self, hold: int) -> bool:
        """Close the descriptor of `hold`, never unlocking it, and forget the hold: `True`. `False`, changing nothing,
        for a hold this instance does not know."""
        with self._lock:
            entry = self._holds.pop(hold, None)
        if entry is None:
            return False
        self._flocks.close(entry[1])
        return True

    def running(self, kind: SlotKind, span: int) -> int:
        """The held slot files of `<folder>/<kind>/` in the probe range, without the gate lock; 0 for a missing folder.
        Opens only files that exist, closes each probe at once, creates nothing. Any `OSError` other than "held" or a
        missing file raises `SlotLocksUnavailable(str(error))`."""
        running, _ = self._probe(self._folder / kind, span, keep=False)
        return running

    def held(self, kind: SlotKind) -> int:
        """The holds of the class `kind` given and not released or forgotten; touches no file."""
        with self._lock:
            return sum(1 for held_kind, _ in self._holds.values() if held_kind == kind)

    def _probe(self, folder: Path, span: int, keep: bool) -> tuple[int, int | None]:
        running = 0
        free: int | None = None
        try:
            top = max(span, _highest(folder))
            n = 0
            while n < top or (keep and free is None):
                n += 1
                fd = self._open(folder / f"{n}.lock", create=keep and free is None)
                if fd is None:
                    continue
                try:
                    taken = self._try_lock(fd)
                except BaseException:
                    self._flocks.close(fd)
                    raise
                if not taken:
                    running += 1
                    self._flocks.close(fd)
                elif keep and free is None:
                    free = fd
                else:
                    self._flocks.close(fd)
        except BaseException:
            if free is not None:
                self._flocks.close(free)
            raise
        return running, free

    def _open(self, path: Path, create: bool) -> int | None:
        try:
            return self._flocks.open(path) if create else os.open(path, os.O_RDONLY | os.O_CLOEXEC)
        except FileNotFoundError as error:
            if create:
                raise SlotLocksUnavailable(str(error)) from error
            return None
        except OSError as error:
            raise SlotLocksUnavailable(str(error)) from error

    def _try_lock(self, fd: int) -> bool:
        try:
            return self._flocks.try_lock(fd)
        except OSError as error:
            raise SlotLocksUnavailable(str(error)) from error


def _highest(folder: Path) -> int:
    try:
        names = os.listdir(folder)
    except FileNotFoundError:
        return 0
    except OSError as error:
        raise SlotLocksUnavailable(str(error)) from error
    return max((int(name.removesuffix(".lock")) for name in names if _SLOT_FILE.fullmatch(name)), default=0)
```

Notes for the implementer (do not put these in the code):
- `release` and every other path close; nothing calls `FlockFiles.unlock` (spec 4.2).
- In counting mode (`keep=False`) a missing file is skipped (`_open` answers `None`), so a reader creates nothing.
- In claim mode only the lowest free number is opened with `FlockFiles.open` (which creates); higher missing numbers
  are skipped. The loop runs past `top` until a free file is kept, so a grant always holds a file.

- [ ] **Step 6: Run the tests to verify they pass**

Run: `uv run pytest -q tests/modules/resources/adapters/test_flock_slot_files.py`
Expected: `7 passed`.

- [ ] **Step 7: Run ruff and xarch**

Run: `uv run ruff check && uv run xarch check --strict`
Expected: `All checks passed!` from ruff; xarch ends with no `strict:` finding line (no `dead-code` finding: the port is
named by the adapter and the adapter by its unit test).

- [ ] **Step 8: Commit**

```bash
git add unlit/modules/resources/domain/errors.py unlit/modules/resources/application/ports/slot_files.py \
  unlit/modules/resources/adapters/flock_slot_files.py tests/modules/resources/adapters/test_flock_slot_files.py
git commit -m "feat(resources): slot files, counted by flock and freed by the kernel"
```

---

### Task 2: Other processes: a holder elsewhere, a dead holder, a forked child, a started program

**Files:**
- Modify: `unlit/modules/resources/adapters/flock_slot_files.py` (imports, class docstring, `__init__`, a new public
  method `leave_inherited_holds`, the module-level fork hook)
- Create: `tests/modules/resources/adapters/slot_children.py`
- Modify: `tests/modules/resources/adapters/test_flock_slot_files.py` (imports, a `_child` helper, five tests)

**Interfaces:**
- Consumes: `FlockSlotFiles(folder, flocks)`, `claim`, `release`, `running`, `held` from Task 1;
  `fork_session(body: Callable[[], None], log: Path) -> tuple[int, Callable[[], None], Callable[[], None]]`.
- Produces:
  - `FlockSlotFiles.leave_inherited_holds() -> None`: called by the at-fork hook in a child; closes every hold's
    descriptor (ignoring `OSError`), never unlocks, forgets every hold.
  - `slot_children.hold_a_slot(folder: Path, ready_w: int, hold_r: int, hold_w: int) -> None`
  - `slot_children.report_the_parents_hold(files: FlockSlotFiles, hold: int, ready_w: int, hold_r: int, hold_w: int) -> None`

- [ ] **Step 1: Write the child bodies**

Create `tests/modules/resources/adapters/slot_children.py`:

```python
"""Test support: the bodies a child forked by `fork_session` runs against the slot files."""
import os
from pathlib import Path

from unlit.infra.file_lock import FlockFiles
from unlit.modules.resources.adapters.flock_slot_files import FlockSlotFiles


def hold_a_slot(folder: Path, ready_w: int, hold_r: int, hold_w: int) -> None:
    """Close `hold_w`, claim an `agent` slot in `folder` through new slot files, write one byte to `ready_w` and block
    on reading one byte of `hold_r`, so the slot stays held until the process is killed or `hold` closes. Raise when
    the claim is not granted."""
    os.close(hold_w)
    files = FlockSlotFiles(folder, FlockFiles())
    hold, _ = files.claim("agent", 4, lambda running: True)
    if hold is None:
        raise AssertionError("the child's claim was not granted")
    os.write(ready_w, b"r")
    os.read(hold_r, 1)


def report_the_parents_hold(files: FlockSlotFiles, hold: int, ready_w: int, hold_r: int, hold_w: int) -> None:
    """Close `hold_w`, write two bytes to `ready_w`, `files.held("agent")` and `files.release(hold)` as 0 or 1, and
    block on reading one byte of `hold_r`."""
    os.close(hold_w)
    os.write(ready_w, bytes([files.held("agent"), int(files.release(hold))]))
    os.read(hold_r, 1)
```

- [ ] **Step 2: Write the failing tests**

In `tests/modules/resources/adapters/test_flock_slot_files.py`, replace the import block at the top with:

```python
import os
import signal
import subprocess
import sys
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from functools import partial
from pathlib import Path

import pytest

from tests.modules.resources.adapters.slot_children import hold_a_slot, report_the_parents_hold
from unlit.infra.file_lock import FlockFiles
from unlit.infra.process_fork import fork_session
from unlit.modules.resources.adapters.flock_slot_files import FlockSlotFiles
from unlit.modules.resources.domain.errors import SlotLocksUnavailable
```

Add after the `_locks` helper:

```python
@dataclass
class _Child:
    pid: int
    ready: int
    log: Path
    reaped: bool = False

    def kill(self) -> None:
        if not self.reaped:
            os.kill(self.pid, signal.SIGKILL)
            os.waitpid(self.pid, 0)
            self.reaped = True

    def lives(self) -> bool:
        pid, _ = os.waitpid(self.pid, os.WNOHANG)
        self.reaped = pid != 0
        return pid == 0


@contextmanager
def _child(tmp_path: Path, body: Callable[[int, int, int], None]) -> Iterator[_Child]:
    log = tmp_path / "child.log"
    log.touch()
    ready_r, ready_w = os.pipe()
    hold_r, hold_w = os.pipe()
    open_ends = {ready_r, ready_w, hold_r, hold_w}
    child: _Child | None = None
    try:
        pid, go, _ = fork_session(lambda: body(ready_w, hold_r, hold_w), log)
        child = _Child(pid, ready_r, log)
        for fd in (ready_w, hold_r):
            open_ends.discard(fd)
            os.close(fd)
        go()
        yield child
    finally:
        for fd in open_ends:
            os.close(fd)
        if child is not None:
            child.kill()
```

The child is reaped only by `kill` or by a `lives` that saw it end, so its PID cannot be reused before `kill` signals
it: an ended but unreaped child is a zombie and keeps its PID.

Append at the end of the file:

```python
def test_a_second_process_holds_a_slot_this_one_counts(tmp_path: Path):
    with _child(tmp_path, partial(hold_a_slot, tmp_path / "slots")) as child:
        assert os.read(child.ready, 1) == b"r", child.log.read_text()
        files = _files(tmp_path)
        assert (files.claim("agent", 4, _below(1)), files.running("agent", 4)) == ((None, 1), 1)


def test_a_dead_holder_frees_its_slot(tmp_path: Path):
    with _child(tmp_path, partial(hold_a_slot, tmp_path / "slots")) as child:
        assert os.read(child.ready, 1) == b"r", child.log.read_text()
        child.kill()
        hold, running = _files(tmp_path).claim("agent", 4, _below(1))
        assert (hold is not None, running) == (True, 0)


def test_a_forked_child_neither_keeps_nor_frees_its_parents_slot(tmp_path: Path):
    files = _files(tmp_path)
    hold, _ = files.claim("agent", 4, _yes)
    assert hold is not None
    with _child(tmp_path, partial(report_the_parents_hold, files, hold)) as child:
        assert os.read(child.ready, 2) == bytes([0, 0]), child.log.read_text()
        assert _files(tmp_path).running("agent", 4) == 1

        assert files.release(hold) is True
        again, running = _files(tmp_path).claim("agent", 4, _below(1))
        assert (again is not None, running, child.lives()) == (True, 0, True)


def test_a_started_program_does_not_inherit_a_slot(tmp_path: Path):
    files = _files(tmp_path)
    hold, _ = files.claim("agent", 4, _yes)
    program = subprocess.Popen([sys.executable, "-c", "import sys; sys.stdin.read()"], stdin=subprocess.PIPE, close_fds=False)
    try:
        assert files.release(hold) is True
        assert program.poll() is None
        again, running = _files(tmp_path).claim("agent", 4, _below(1))
        assert (again is not None, running) == (True, 0)
    finally:
        assert program.stdin is not None
        program.stdin.close()
        program.wait()


def test_a_counting_reader_takes_no_slot(tmp_path: Path):
    reader = _files(tmp_path)
    assert (reader.running("agent", 4), (tmp_path / "slots").exists()) == (0, False)

    with _child(tmp_path, partial(hold_a_slot, tmp_path / "slots")) as child:
        assert os.read(child.ready, 1) == b"r", child.log.read_text()
        assert (reader.running("agent", 4), reader.held("agent")) == (1, 0)
        hold, running = _files(tmp_path).claim("agent", 4, _below(2))
        assert (hold is not None, running, _is_held(tmp_path / "slots" / "agent" / "2.lock")) == (True, 1, True)
```

- [ ] **Step 3: Run the tests to verify the forked-child test fails**

Run: `uv run pytest -q tests/modules/resources/adapters/test_flock_slot_files.py`
Expected: `1 failed, 11 passed`. The failure is `test_a_forked_child_neither_keeps_nor_frees_its_parents_slot`, with
`AssertionError` on `b'\x01\x01' == b'\x00\x00'`: without the fork hook the child still knows the parent's hold and
releases it. The other four new tests pass already: the descriptors are close-on-exec and the kernel frees a dead
holder's lock, which Task 1 built.

- [ ] **Step 4: Add the fork hook to the adapter**

In `unlit/modules/resources/adapters/flock_slot_files.py`:

Replace the import block's first lines

```python
import os
import re
import threading
from collections.abc import Callable
```

with

```python
import contextlib
import os
import re
import threading
import weakref
from collections.abc import Callable
```

In the class docstring, replace its last two lines

```python
    class folder is neither counted nor claimed, and no file is ever deleted. Its methods may be called from several
    threads at once."""
```

with

```python
    class folder is neither counted nor claimed, and no file is ever deleted. Its methods may be called from several
    threads at once. A child forked from this process holds none of its slots and knows none of its holds."""
```

Replace `__init__` with:

```python
    def __init__(self, folder: Path, flocks: FlockFiles) -> None:
        """Takes no lock, opens nothing and creates no folder; registers the process's at-fork hook once, however many
        instances are built."""
        self._folder = folder
        self._flocks = flocks
        self._lock = threading.Lock()
        self._holds: dict[int, tuple[SlotKind, int]] = {}
        self._last = 0
        _watch(self)
```

Add this method after `held`:

```python
    def leave_inherited_holds(self) -> None:
        """In a child just forked from this process: close the descriptor of every hold, ignoring an `OSError` and
        never unlocking, and forget every hold, so the parent's slots stay held by the parent alone."""
        self._lock = threading.Lock()
        for _, fd in list(self._holds.values()):
            with contextlib.suppress(OSError):
                os.close(fd)
        self._holds.clear()
```

(The lock is replaced, not taken: another thread of the parent may have held it at the fork, and that thread does not
exist in the child.)

Add at the end of the module, after `_highest`:

```python
_INSTANCES: "weakref.WeakSet[FlockSlotFiles]" = weakref.WeakSet()
"""Every `FlockSlotFiles` built in this process, held weakly for the at-fork hook."""

_WATCHING = threading.Lock()
_hooked = False


def _watch(files: FlockSlotFiles) -> None:
    global _hooked
    with _WATCHING:
        if not _hooked:
            os.register_at_fork(after_in_child=_after_fork_in_child)
            _hooked = True
        _INSTANCES.add(files)


def _after_fork_in_child() -> None:
    for files in list(_INSTANCES):
        files.leave_inherited_holds()
```

- [ ] **Step 5: Run the tests to verify they pass**

Run: `uv run pytest -q tests/modules/resources/adapters/test_flock_slot_files.py`
Expected: `12 passed`.

- [ ] **Step 6: Run ruff and xarch**

Run: `uv run ruff check && uv run xarch check --strict`
Expected: ruff `All checks passed!`; xarch ends with no `strict:` finding line. If ruff reports import order in the
test file (`I001`), run `uv run ruff check --fix tests/modules/resources/adapters/` and re-run.

- [ ] **Step 7: Commit**

```bash
git add unlit/modules/resources/adapters/flock_slot_files.py tests/modules/resources/adapters/slot_children.py \
  tests/modules/resources/adapters/test_flock_slot_files.py
git commit -m "feat(resources): a forked child neither keeps nor frees its parent's slot"
```

---

## Self-review

- **Spec coverage.** Section 2 files: Tasks 1-2 (bootstrap fallback not needed: the planner ran `xarch check
  --strict` with a stub port named by an adapter subclass and got only the "no unit test" finding the tests close).
  3 files on disk: `_SLOT_FILE`, `_highest`, `_probe` (Task 1). 4.1 claim, 4.2 release, 4.3 running, 4.4 held, 4.5
  errors: Task 1. 4.6 threads: `threading.Lock` around the hold table (Task 1); a second thread's own `gate.lock`
  descriptor sees the lock held, as test 9 shows for a second descriptor. 4.7 fork: Task 2. 4.8 started program:
  test 8 (Task 2). 5 port signatures: Task 1 Step 4. 7 tests 1-12: tests 1, 2, 3, 4, 9, 11, 12 in Task 1; 5, 6, 7, 8,
  10 in Task 2. 8 review focus: the Review Focus section above.
- **Placeholders.** None: every code step carries its code.
- **Type consistency.** `claim -> tuple[int | None, int | None]`, `release -> bool`, `running -> int`,
  `held -> int`, `SlotLocksUnavailable.text`, `leave_inherited_holds() -> None`, `hold_a_slot(folder, ready_w,
  hold_r, hold_w)`, `report_the_parents_hold(files, hold, ready_w, hold_r, hold_w)` match between tasks.
- **Size.** Measured by a dry run of this plan's code (reverted): 213 lines of `unlit/` code and docstrings (adapter
  173, port 32, error 8) and 307 lines of tests (test file 280, `slot_children.py` 27), blank lines included. That
  is over the 300-line guide and at the 500-line edge; the spec fixes twelve tests and four methods, so nothing can be
  dropped without leaving a spec requirement unpinned. The same dry run gave the RED and GREEN results written in
  each step, five repeated passes, and a clean `ruff check` and `xarch check --strict`.
<!-- task-pipeline: validated -->
