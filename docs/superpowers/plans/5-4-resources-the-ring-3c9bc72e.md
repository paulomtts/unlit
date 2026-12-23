STEP LIMIT: never run the whole suite or whole folders in implement or review; run only the named tests, ruff and xarch; the verify step runs the gate.

# 5.4 resources: the ring file — design spec

Card `3c9bc72e-da11-4b94-99d0-7ac24076db20`, story 5 of M08 ("Governor: the machine and its history"), Task 5.4 of
the M08 plan. Blocked by card 5.3 (`d09b665d`), which is merged on this branch (HEAD `1cf6b6cd`:
`unlit/modules/resources/application/logic/ring_codec.py` and `unlit/modules/resources/domain/sample.py` exist).

Parent design: `docs/superpowers/specs/2026-12-16-m08-run-ergonomics-recut-design.md` on branch
`docs/m08-recut-spec` (read it with `git show docs/m08-recut-spec:<path>`), called **D** below.
Parent plan: `docs/superpowers/plans/2026-12-16-m08-run-ergonomics-recut.md` on the same branch, called **P** below
(Task 5.4 at P:517-545, Global Constraints at P:20-42, "How every task runs" at P:88-98).
Sibling spec: `docs/superpowers/specs/5-3-resources-the-ring-d09b665d.md` (the record and its codec).

The card names its spec sections as 3 "Locks", 8.3 ("The window") and 8.4. In D these are the paragraph **Locks** of
section 3 (D:73-76), the paragraph **The window** of section 8.3 "The inputs" (D:270-273) and section 8.4 "Who
samples" (D:277-289). The paragraph **Damage** of section 8.5 (D:335-338) says who empties a damaged ring and is
inherited too.

## 0. Step limit (read first)

In every step of this card (spec, plan, implement, review) **never run the whole suite** (no
`uv run pytest -q -n 4`) and never a whole folder such as `tests/` or `tests/modules/`. A step has a 30-minute limit
and the whole suite, with the run's temp folder on disk, does not fit in it. Run only the test file this spec names
(`uv run pytest -q tests/modules/resources/adapters/test_flock_sample_ring.py`), plus `uv run ruff check` and
`uv run xarch check --strict`. The run's own verify step runs the full gate after review. Reviewer: do not run the
suite either; the stage after you does.

The plan written from this spec **must open with this exact first line**:

```
STEP LIMIT: never run the whole suite or whole folders in implement or review; run only the named tests, ruff and xarch; the verify step runs the gate.
```

Implement and review obey that line even where a methodology text says to run the project's whole suite.

## 1. What this card delivers

The ring file `<data dir>/governor/samples.ring` (D:270): a file of a fixed size, changed by one process at a time
under an exclusive `flock` taken without waiting (D:273, D:281-283), read by anyone without a lock. One adapter,
`FlockSampleRing`, implements it on a real file with `FlockFiles` (D:73-74). It handles **bytes only**: the file,
its size, the lock and close-on-exec. In the app the size is `RING_RECORDS * RECORD.size` (15 360: 240 records of
64 bytes); the caller passes it.

The record codec of card 5.3 (`read_ring`, `pack`, `offset_of`), the port `SampleRing` and the rule "a damaged ring
is emptied by the next writer" (D:337) are applied on top of this adapter by card 7.3 (`SamplerService`), not here.
Section 6.1 says why: `architecture/unlit/unlit.yaml` does not let `adapters/` (or its unit tests) import
`application/logic/`, and the dead-code guard fails on a port that no service names.

Nothing samples yet and nothing in the app constructs the ring: that is card 7.3. The path
`<data dir>/governor/samples.ring` is the caller's to pass; this card takes any path.

## 2. Files

| File | What | `xarch where` |
|---|---|---|
| Create `unlit/modules/resources/adapters/flock_sample_ring.py` | `FlockSampleRing` | adapters: may import own `ports/`, `domain/`, `kernel/`, `kernel-logic`, `infra/`, `contract/`; must import `infra/` or `contract/` (it imports `unlit.infra.file_lock`) |
| Create `tests/modules/resources/adapters/test_flock_sample_ring.py` | the tests of section 5 | unit tier of `adapters/` |
| Create `tests/modules/resources/adapters/ring_children.py` | the test ring's size and records, and the bodies a forked child runs | support file, unit tier; test code from `tests/modules/resources/` only |

`tests/modules/resources/adapters/__init__.py` exists. No other file changes: not `ring_codec.py`, not
`sample.py`, not `application/ports/`, not `unlit/bootstrap/app.py`, not `unlit/bootstrap/ports.py`, not
`MachineService` (see 6.2). No row of `docs/project/engine-test-map/` names a test this card renames or removes (it
renames and removes none). No deviation from `am` is written: `am` has no ring.

## 3. Observable behavior

### 3.1 `FlockSampleRing(path: Path, flocks: FlockFiles, size: int)` (`adapters/flock_sample_ring.py`)

It imports only `os`, `Callable` from `collections.abc`, `Path` and `FlockFiles` (`unlit.infra.file_lock`). It does
not name `SampleRing`, `Sample`, `RingRead` or anything in `application/logic/`. Every public method has a docstring
that states the contract below; no comments.

**Construction.**
- Creates `path.parent` and its parents when missing (`FlockFiles.open` does not create folders).
- When the file is missing, or present at 0 bytes, it is made `size` zero bytes. It is created through
  `flocks.open(path)` (so at mode 0644 before the umask, close-on-exec) and extended with `os.ftruncate`, never by
  writing a shorter file first: two processes constructing at once both end with a `size`-byte zero file, and a
  reader between them sees `b""` or zeros, never a short file.
- A file already present at any other size is left exactly as it is: its bytes survive a new `FlockSampleRing` on
  the same path, and a file of the wrong size stays for the next writer (3.1 **append**).
- Construction takes no lock and closes every descriptor it opened.
- A folder that cannot be created or a file that cannot be opened raises its `OSError`.

**`read() -> bytes`.**
- The whole file, read without a lock through a descriptor opened read-only and close-on-exec
  (`os.open(path, os.O_RDONLY | os.O_CLOEXEC)`), closed before it returns.
- A missing file (`FileNotFoundError`) is `b""`. Any other `OSError` raises.
- It writes nothing, whatever the bytes are: judging damage is the codec's (`read_ring`), applied by the caller
  (D:336-337: "the reader ... does not raise").

**`append(edit: Callable[[bytes], tuple[int, bytes] | None]) -> bool`.**
1. `fd = flocks.open(path)` (re-creates a file deleted since construction, at 0 bytes; a deleted folder raises
   `FileNotFoundError`).
2. `flocks.try_lock(fd)`; when `False`, `flocks.close(fd)` and return `False`, with nothing read, called or written.
   An `OSError` of `try_lock` (a file system without `flock`) closes `fd` and raises: deciding what "locks
   unavailable" means is card 7.3's (D:360).
3. Holding the lock, reads the whole file through `fd` (`b""` for an empty or re-created file).
4. Calls `edit(<those bytes>)` exactly once.
5. When the answer is `(offset, data)`, writes `data` at `offset` with one `os.pwrite` on `fd`, and then, when the
   file is not exactly `size` bytes, makes it so with `os.ftruncate(fd, size)` (cutting a long file, zero-filling a
   short one). It does not check what `data` is or where it goes: that is the caller's, with the codec. A `None`
   answer writes nothing, not even the size fix-up.
6. Releases with `flocks.unlock(fd)` (which also closes `fd`) in a `finally`, so the lock is released and the
   descriptor closed whatever happened in steps 3-5. Returns `True`.

So the caller empties a damaged ring (card 7.3, D:337) by answering `(0, <size bytes: zeros with its new record in
place>)`; after any written answer the file is exactly `size` bytes.

Error paths of `append`, all with the lock released and `fd` closed afterwards:
- `edit` raises (in 7.3: a reading of `/proc` fails, or `pack` raises `ValueError`): the exception propagates;
  nothing is written by this call.
- An `OSError` of the read or write propagates.

**Descriptors.** Every descriptor the adapter opens is close-on-exec, and the lock is held only inside `append`:
a process started with `exec` while `append` runs (even with `close_fds=False`) does not inherit the ring's
descriptor and so does not keep its lock alive (D:73-76; D:389-390 states the same for slots). A child made with a
bare `fork` inside `edit` would share the lock; nothing in the app does that, and it is out of scope.

**Concurrency it relies on.** One writer at a time is the `flock`'s; a reader racing a writer may see the record
being written half done. In the app that record is at `offset_of(newest seq + 1)` and `read_ring` skips it (5.3 spec
3.5), so a concurrent read is never damage because of a write in flight. A writer killed while it holds the lock
leaves the lock free: the kernel drops a `flock` with the last descriptor of its open file description (D:284-285).

## 4. Out of scope

- The port `SampleRing`, and applying the codec (`read_ring`, `pack`, `offset_of`) to this adapter's bytes:
  card 7.3, together with `SamplerService`, the service that names the port (6.1).
- "A damaged ring is emptied by the next writer" (D:337) as a decision: card 7.3's caller makes it with `read_ring`;
  this card provides the size guarantee of 3.1 step 5 that it needs.
- Who samples and when, the 15-second rule, the clock: `SamplerService`, card 7.3 (D:277-289, P Task 7.3).
- "Locks unavailable" (an `OSError` from `try_lock`) and its `governor_limit` event: card 7.3 (D:353-362). This
  card lets the `OSError` raise.
- Wiring the ring into `unlit/bootstrap/app.py` or `ResourcesPorts`, and the path under `Settings.data_dir`: card
  7.3. See 6.2.
- The slot files and `os.register_at_fork` (D:406-410): cards of story 7, about slot descriptors held across a step.
- The law, the limits, the costs (D 8.5, section 10): later cards.
- Any change to `ring_codec.py` or `sample.py` (card 5.3).

## 5. Tests

All in `tests/modules/resources/adapters/test_flock_sample_ring.py`, **unit tier**, because `xarch where` places the
test of `adapters/flock_sample_ring.py` there and the tier covers "an adapter's translation"; like
`test_folder_host_reader.py` beside it, the adapter is handed its real `infra/` client (`FlockFiles()`) and a file
under `tmp_path`, which is the edge it translates. No `Fake*` class, no mock, no sleep, no wall clock: every wait is
a blocking pipe read, `os.waitpid` or `Popen.wait` (`wait_until` is not importable from `tests/modules/resources/`
and is not needed).

A unit test of `adapters/` may not import `application/logic/`, so the tests do not use the codec. The support file
`ring_children.py` (no `test_` prefix) holds the test ring's size `SIZE = 240 * 64` (15 360), records
`record(n) = bytes([n]) * 64` at `at(n) = n * 64`, `ring(path) = FlockSampleRing(path, FlockFiles(), SIZE)`, and the
bodies a forked child runs. The ring path is `tmp_path / "governor" / "samples.ring"` (the folder not created by the
test, so construction proves it creates it).

The seven tests the card names, stated on bytes:

1. `test_a_new_ring_is_zeros_and_an_append_is_read_back` — a new ring reads `SIZE` zero bytes; `append` with an
   `edit` answering `(at(1), record(1))` gets those zero bytes and returns `True`; `read()` holds `record(1)` in
   place and zeros elsewhere.
2. `test_each_writer_sees_what_the_last_one_wrote` — three appends of records 1, 2, 3; each `edit` gets the bytes
   the previous append left (proves the whole current file is passed); `read()` holds all three.
3. `test_a_writer_that_cannot_take_the_lock_writes_nothing` — a second descriptor (`FlockFiles().open(path)` then
   `try_lock`) holds the `flock`; `append` returns `False`, the `edit` given is never called (it records calls in a
   list), and the file bytes are unchanged. After the holder `unlock`s, `append` returns `True` and writes.
4. `test_a_second_process_appends_and_this_one_reads_it` — this process appends record 1; a child forked with
   `unlit.infra.process_fork.fork_session(body, log)` (log a file the test creates under `tmp_path`) runs
   `ring_children.append_second(path)`: it builds its own ring, appends record 2 with an `edit` that raises when
   record 1 is not there, and raises when the lock is not taken. After `go()` and `os.waitpid(pid, 0)`, the child's
   exit status is 0 (on failure the test shows the log) and `read()` here holds records 1 and 2.
5. `test_a_dead_writer_leaves_the_lock_free` — two pipes made before the fork: `ready` and `hold`. The child runs
   `ring_children.hold_the_lock(path, ready_w, hold_r, hold_w)`: closes `hold_w`, and appends with an `edit` that
   writes one byte to `ready_w` and then blocks on `os.read(hold_r, 1)`. The parent closes its `ready_w` and
   `hold_r`, calls `go()`, reads one byte from `ready_r` (an empty read fails the test instead of hanging: the parent
   holds no write end of `ready`); now `append` here returns `False`. The parent `os.kill(pid, SIGKILL)`s the pid it
   recorded, `os.waitpid`s it, and `append` returns `True`. A `finally` closes the parent's pipe ends so a failing
   test never leaves a child blocked.
6. `test_a_file_of_the_wrong_size_is_left_to_the_next_writer` — parametrized over a short (100 bytes) and a long
   (`SIZE + 10` bytes) file. A new ring on it and `read()` leave the bytes exactly as they were (no write). Then
   `append` with an `edit` that records its argument and answers `(0, <SIZE bytes holding record 5>)`: the argument
   is the old bytes; afterwards the file is exactly those `SIZE` bytes. This is the size guarantee card 7.3 empties a
   damaged ring with.
7. `test_a_child_process_does_not_inherit_the_ring` — inside `edit` (so while this process holds the lock), start
   `subprocess.Popen([sys.executable, "-c", "import sys; sys.stdin.read()"], stdin=subprocess.PIPE,
   close_fds=False)`; `close_fds=False` makes the property the adapter's close-on-exec, not `subprocess`'s default.
   After `append` returns, while that child is still alive (blocked on its stdin), a second ring on the same path
   appends successfully (returns `True`). Then the test closes the child's stdin and waits for it (in a `finally`).

Added by this spec for the review focus (section 7):

8. `test_a_none_answer_writes_nothing` — after record 1, `append(lambda data: None)` returns `True` and the file
   bytes are unchanged.
9. `test_a_failing_edit_writes_nothing_and_releases_the_lock` — `append` with an `edit` that raises
   `RuntimeError`: the error propagates (`pytest.raises`), the file bytes are unchanged, and a following `append`
   returns `True` and writes (the lock was released).
10. `test_a_deleted_file_reads_empty_and_the_next_writer_makes_it_again` — construct, delete the file: `read()` is
    `b""`; then `append` gets `b""`, answers record 1, returns `True`, and `read()` is `SIZE` bytes holding it.
11. `test_a_new_ring_on_an_existing_file_keeps_its_bytes` — append records 1 and 2, construct a second ring on the
    same path: its `read()` holds both (construction does not wipe the file).

**Fails with** (the RED step of the plan): `ModuleNotFoundError: No module named
'unlit.modules.resources.adapters.flock_sample_ring'`.

Size: about 75 lines of source and about 260 of tests, about the 300-line limit.

## 6. Decisions

### 6.1 Bytes only; no port and no codec in this card

The first version of this spec gave the adapter a `Sample`-level contract (`read() -> RingRead`,
`append(next_sample)`) through the codec, and a port `SampleRing`. `uv run xarch check --strict` rejects it (checked
twice while planning, reading the whole output):

```
unlit/modules/resources/adapters/flock_sample_ring.py:2: adapters/ of modules/resources may not import logic/ of modules/resources (unlit.modules.resources.application.logic.ring_codec)
unlit/modules/resources/application/ports/sample_ring.py:6: SampleRing is a port that nothing else in the app names (dead-code)
```

A unit test of `adapters/` may not import `logic/` either. Moving the codec to `adapters/` or `domain/` fails "holds
classes" for its public functions, and a field `ring: SampleRing | None` on `ResourcesPorts` still leaves the port
unnamed by a service. The profile is not loosened (CLAUDE.md). Its own split is the one `FolderHostReader` and
`MachineService` already follow: the adapter does the I/O and returns raw data, and the service applies `logic/`
(`host_text.py` there, `ring_codec.py` here). So the adapter handles bytes and a size, and card 7.3 adds the port
`SampleRing` with `SamplerService`, which names it and applies `read_ring`, `pack`, `offset_of` and the emptying rule.

### 6.2 No wiring

With no port, nothing needs naming: `uv run xarch check --strict` passes with the adapter and its unit test alone
(checked while planning: no violation). Nothing in `unlit/bootstrap/` or `MachineService` changes. Constructing
`FlockSampleRing` in `app.py` would create `<data dir>/governor/` on every wired app before anything uses it.

### 6.3 Creation by `ftruncate`, the size fix-up by `ftruncate`

Extending with `ftruncate` writes no data, so no reader or concurrent constructor can see a short file. The size
fix-up after a written answer is one `ftruncate(size)` under the lock.

### 6.4 No fsync

The ring is a window of recent load, not a record of truth; a lost sample after a power cut costs one 15-second
point and the codec reads a torn record as a write in flight or damage, both handled (D:335-338).

## 7. Review focus (inputs the card's tests do not exercise)

1. **`edit` raises** (a reading of `/proc` fails in 7.3): the lock must be released, or every later sampler on the
   machine skips forever; nothing may be written. Test 9.
2. **The file was deleted while the app runs** (a user cleans the data folder): `read` must answer `b""`, not raise,
   and the next `append` must re-create it at `size` bytes. Test 10.
3. **A second process constructs the ring on an existing file** (every `unlit` process builds one): the bytes must
   survive. Test 11, and test 6 for a short or long file.
4. **`edit` answers `None`** (7.3: the newest is fresh, nothing to write): nothing written, `True` returned. Test 8.
5. **A ring file of the wrong size** (a crash, a hand edit): the reader returns it unchanged and the next written
   answer leaves exactly `size` bytes, short or long. Test 6.

## 8. Constraints inherited

From P Global Constraints (P:20-42) and the card:
- Gates `uv run pytest -q -n 4`, `uv run ruff check`, `uv run xarch check --strict` green before the commit — in this
  card's steps only the named test file, ruff and xarch are run (section 0); the verify step runs the full gate.
- At most about 300 changed lines of code and tests; the card is green on its own.
- `uv run xarch where <path>` before creating a file.
- No `#` comments in `unlit/` or `tests/` (tool directives stay). Docstrings state the contract only.
- Tests run real code and fake only the edges. No `Fake*` class. `architecture/unlit/unlit.yaml`, the guards and
  `tests/architecture/` are not edited.
- Nothing under `tests/scenario/` is edited. No workflow digest changes. `SCHEMA_VERSION` stays 1.
- Temporary files only through `tmp_path` or `tempfile`; never `/tmp` or `/dev/shm` by name.
- No test asserts on the wall clock; only `wait_until` waits on a deadline (this card uses none).
- Constants verbatim from P:36-42: `RING_RECORDS = 240`, record of 64 bytes. The adapter takes the size as an argument;
  the tests use their own `SIZE = 240 * 64` because they may not import `ring_codec`.
- Commit message: `feat(resources): the sample ring, a flock-protected file one writer at a time`, with the trailers
  the card's branch needs (`Plan-Hash`).

# 5.4 resources: the ring file Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** The ring file `samples.ring`: a fixed-size file changed by one process at a time under an exclusive `flock`
taken without waiting, read by anyone without a lock, through the adapter `FlockSampleRing`.

**Architecture:** One adapter class in `unlit/modules/resources/adapters/flock_sample_ring.py` on the real
`FlockFiles` client. It handles **bytes only**: the file, its size, the lock and close-on-exec. The record codec of
card 5.3 (`read_ring`, `pack`, `offset_of`) stays in `application/logic/ring_codec.py` and is applied by the service
that samples (card 7.3), which also adds the port (spec 6.1).

**Tech Stack:** Python 3, `os` (`pread`, `pwrite`, `ftruncate`, `fstat`), `fcntl.flock` through
`unlit.infra.file_lock.FlockFiles`, pytest, `unlit.infra.process_fork.fork_session`, `subprocess`.

**Spec:** `docs/superpowers/specs/5-4-resources-the-ring-3c9bc72e.md` (prepended above).

## The spec and the plan agree

The first version of the spec gave the adapter a `Sample`-level contract through the codec and a port `SampleRing`;
`uv run xarch check --strict` rejected both (spec 6.1). The spec above is the corrected one: the adapter handles
bytes and a size, and the port, the codec and the "damaged ring is emptied" decision are card 7.3's. This plan
implements that spec as written; it has no deviation from it.

## Global Constraints

- STEP LIMIT: run only `uv run pytest -q tests/modules/resources/adapters/test_flock_sample_ring.py`,
  `uv run ruff check` and `uv run xarch check --strict`; never `uv run pytest -q -n 4`, `tests/` or any whole folder.
- At most about 300 changed lines of code and tests; this card is about 330 (73 source, 259 tests), the same order.
- No `#` comments in `unlit/` or `tests/` (tool directives stay). Docstrings state the contract only.
- Tests run real code and fake only the edges. No `Fake*` class, no mock, no sleep, no wall clock; every wait is a
  blocking pipe read, `os.waitpid` or `Popen.wait`.
- `architecture/unlit/unlit.yaml`, the guards and `tests/architecture/` are not edited. Nothing under
  `tests/scenario/` or `tests/recordings/` is edited.
- `ring_codec.py`, `sample.py`, `unlit/bootstrap/app.py`, `unlit/bootstrap/ports.py` and `MachineService` are not
  changed.
- Temporary files only through `tmp_path`; never `/tmp` or `/dev/shm` by name.
- Ring constants as in P:36-42: 240 records of 64 bytes (`SIZE = 240 * 64 = 15360` in the tests).
- Process safety: signal only a PID the test recorded itself (`os.kill(pid, SIGKILL)` on the `fork_session` pid).
- Commit message: `feat(resources): the sample ring, a flock-protected file one writer at a time`, ending with
  `Plan-Hash: <the hash of this plan>` (the card branch needs it) and the `Co-Authored-By` line.

## Review Focus

1. **The callback raises** (a read of `/proc` fails in 7.3): the lock must be released, or every later sampler on
   the machine skips forever; nothing may be written. Test `test_a_failing_edit_writes_nothing_and_releases_the_lock`.
2. **The file is deleted while the app runs** (a user cleans the data folder): `read` answers `b""`, not an error,
   and the next `append` re-creates the file at `size` bytes. Test
   `test_a_deleted_file_reads_empty_and_the_next_writer_makes_it_again`.
3. **Every process constructs the ring on an existing file**: the bytes must survive construction. Test
   `test_a_new_ring_on_an_existing_file_keeps_its_bytes`, and the wrong-size test checks construction leaves a short or
   long file exactly as it was.
4. **The callback answers `None`** (7.3: the newest sample is fresh): nothing written, `True` returned. Test
   `test_a_none_answer_writes_nothing`.
5. **A ring file of the wrong size** (a crash mid-heal, a hand edit): the reader returns it unchanged and the next
   written answer leaves exactly `size` bytes, whether the file was short or long. Test
   `test_a_file_of_the_wrong_size_is_left_to_the_next_writer` (parametrized `short`, `long`).

---

### Task 1: the ring file, one writer at a time

**Files:**
- Create: `unlit/modules/resources/adapters/flock_sample_ring.py` (`uv run xarch where` → `adapters/` of module
  `resources`, tested by the unit tier at the test path below)
- Create: `tests/modules/resources/adapters/ring_children.py` (support file, unit tier; may import `adapters/`,
  `infra/`; test code from `tests/modules/resources/` only)
- Test: `tests/modules/resources/adapters/test_flock_sample_ring.py`

`tests/modules/resources/adapters/__init__.py` already exists. No other file changes.

**Interfaces:**
- Consumes:
  - `unlit.infra.file_lock.FlockFiles`: `open(path: Path) -> int` (read-write, created 0644, not inheritable; a
    missing folder raises `FileNotFoundError`), `try_lock(fd: int) -> bool` (`False` when another descriptor holds
    the `flock`), `unlock(fd: int) -> None` (releases and closes), `close(fd: int) -> None`.
  - `unlit.infra.process_fork.fork_session(body: Callable[[], None], log: Path) -> tuple[int, Callable[[], None], Callable[[], None]]`
    (`(pid, go, abort)`; `log` must exist; the child exits 0 when `body` returned, 1 otherwise, traceback in `log`).
- Produces (card 7.3 builds `SampleRing` and `SamplerService` on these):
  - `FlockSampleRing(path: Path, flocks: FlockFiles, size: int)`.
  - `FlockSampleRing.read() -> bytes`: the whole file without a lock; `b""` when missing.
  - `FlockSampleRing.append(edit: Callable[[bytes], tuple[int, bytes] | None]) -> bool`: `False` when the lock is
    busy (nothing called or written); otherwise calls `edit(<whole file>)` once, writes `data` at `offset` for an
    answer `(offset, data)` and then makes the file exactly `size` bytes, writes nothing for `None`, returns `True`.

- [ ] **Step 1: Write the test support file**

Create `tests/modules/resources/adapters/ring_children.py`:

```python
"""Test support: the ring's size and records in the tests, and the bodies a child forked by `fork_session` runs
against the ring."""
import os
from pathlib import Path

from unlit.infra.file_lock import FlockFiles
from unlit.modules.resources.adapters.flock_sample_ring import FlockSampleRing

RECORD_SIZE = 64
"""The bytes of one record in the tests."""

SIZE = 240 * RECORD_SIZE
"""The bytes of the ring in the tests: 240 records of 64 bytes."""


def record(n: int) -> bytes:
    """The record `n` of the tests: `RECORD_SIZE` bytes of value `n`."""
    return bytes([n]) * RECORD_SIZE


def at(n: int) -> int:
    """The offset of record `n`."""
    return n * RECORD_SIZE


def ring(path: Path) -> FlockSampleRing:
    """A new `FlockSampleRing` of `SIZE` bytes on `path`, with its own `FlockFiles`."""
    return FlockSampleRing(path, FlockFiles(), SIZE)


def append_second(path: Path) -> None:
    """Append `record(2)` after `record(1)` to the ring at `path` from a new ring; raise when the file does not hold
    `record(1)` or the lock is not taken."""

    def after_the_first(data: bytes) -> tuple[int, bytes]:
        if data[at(1) : at(2)] != record(1):
            raise AssertionError("the ring does not hold record 1")
        return at(2), record(2)

    if not ring(path).append(after_the_first):
        raise AssertionError("the ring's lock was not taken")


def hold_the_lock(path: Path, ready_w: int, hold_r: int, hold_w: int) -> None:
    """Close `hold_w`, then append to the ring at `path` with an `edit` that writes one byte to `ready_w` and blocks on
    reading one byte of `hold_r`, so the lock stays held until the process is killed or `hold` closes."""
    os.close(hold_w)

    def block(data: bytes) -> tuple[int, bytes]:
        os.write(ready_w, b"r")
        os.read(hold_r, 1)
        return at(1), record(1)

    ring(path).append(block)
```

It imports `unlit.modules.resources.adapters.flock_sample_ring`, which does not exist yet; that is the RED of step 3.

- [ ] **Step 2: Write the failing tests**

Create `tests/modules/resources/adapters/test_flock_sample_ring.py`:

```python
import os
import signal
import subprocess
import sys
from pathlib import Path

import pytest

from tests.modules.resources.adapters.ring_children import SIZE, append_second, at, hold_the_lock, record, ring
from unlit.infra.file_lock import FlockFiles
from unlit.infra.process_fork import fork_session


def _path(tmp_path: Path) -> Path:
    return tmp_path / "governor" / "samples.ring"


def _with(*records: int) -> bytes:
    data = bytearray(SIZE)
    for n in records:
        data[at(n) : at(n + 1)] = record(n)
    return bytes(data)


def _put(n: int):
    return lambda data: (at(n), record(n))


def test_a_new_ring_is_zeros_and_an_append_is_read_back(tmp_path: Path):
    path = _path(tmp_path)
    samples = ring(path)
    assert samples.read() == bytes(SIZE)
    seen: list[bytes] = []

    def recording(data: bytes) -> tuple[int, bytes]:
        seen.append(data)
        return at(1), record(1)

    assert (samples.append(recording), seen) == (True, [bytes(SIZE)])
    assert samples.read() == _with(1)


def test_each_writer_sees_what_the_last_one_wrote(tmp_path: Path):
    samples = ring(_path(tmp_path))
    seen: list[bytes] = []

    def recording(n: int):
        def edit(data: bytes) -> tuple[int, bytes]:
            seen.append(data)
            return at(n), record(n)

        return edit

    assert [samples.append(recording(n)) for n in (1, 2, 3)] == [True, True, True]
    assert (seen, samples.read()) == ([bytes(SIZE), _with(1), _with(1, 2)], _with(1, 2, 3))


def test_a_writer_that_cannot_take_the_lock_writes_nothing(tmp_path: Path):
    path = _path(tmp_path)
    samples = ring(path)
    holder = FlockFiles()
    fd = holder.open(path)
    assert holder.try_lock(fd)
    calls: list[bytes] = []

    def recording(data: bytes) -> tuple[int, bytes]:
        calls.append(data)
        return at(1), record(1)

    try:
        assert (samples.append(recording), calls, path.read_bytes()) == (False, [], bytes(SIZE))
    finally:
        holder.unlock(fd)

    assert (samples.append(_put(1)), samples.read()) == (True, _with(1))


def test_a_second_process_appends_and_this_one_reads_it(tmp_path: Path):
    path = _path(tmp_path)
    samples = ring(path)
    samples.append(_put(1))
    log = tmp_path / "child.log"
    log.touch()

    pid, go, _ = fork_session(lambda: append_second(path), log)
    go()
    _, status = os.waitpid(pid, 0)

    assert os.waitstatus_to_exitcode(status) == 0, log.read_text()
    assert samples.read() == _with(1, 2)


def test_a_dead_writer_leaves_the_lock_free(tmp_path: Path):
    path = _path(tmp_path)
    samples = ring(path)
    log = tmp_path / "child.log"
    log.touch()
    ready_r, ready_w = os.pipe()
    hold_r, hold_w = os.pipe()
    open_ends = {ready_r, ready_w, hold_r, hold_w}

    def close(fd: int) -> None:
        open_ends.discard(fd)
        os.close(fd)

    try:
        pid, go, _ = fork_session(lambda: hold_the_lock(path, ready_w, hold_r, hold_w), log)
        close(ready_w)
        close(hold_r)
        go()
        assert os.read(ready_r, 1) == b"r", log.read_text()
        assert samples.append(_put(2)) is False
        os.kill(pid, signal.SIGKILL)
        os.waitpid(pid, 0)

        assert (samples.append(_put(2)), samples.read()) == (True, _with(2))
    finally:
        for fd in tuple(open_ends):
            close(fd)


@pytest.mark.parametrize("length", [100, SIZE + 10], ids=["short", "long"])
def test_a_file_of_the_wrong_size_is_left_to_the_next_writer(tmp_path: Path, length: int):
    path = _path(tmp_path)
    ring(path)
    os.truncate(path, length)
    before = path.read_bytes()
    assert (ring(path).read(), path.read_bytes()) == (before, before)
    seen: list[bytes] = []

    def recording(data: bytes) -> tuple[int, bytes]:
        seen.append(data)
        return 0, _with(5)

    assert (ring(path).append(recording), seen) == (True, [before])
    assert path.read_bytes() == _with(5)


def test_a_child_process_does_not_inherit_the_ring(tmp_path: Path):
    path = _path(tmp_path)
    samples = ring(path)
    children: list[subprocess.Popen[bytes]] = []

    def start_a_child(data: bytes) -> tuple[int, bytes]:
        children.append(
            subprocess.Popen([sys.executable, "-c", "import sys; sys.stdin.read()"], stdin=subprocess.PIPE, close_fds=False)
        )
        return at(1), record(1)

    try:
        assert samples.append(start_a_child) is True
        assert children[0].poll() is None
        assert ring(path).append(_put(2)) is True
    finally:
        for child in children:
            assert child.stdin is not None
            child.stdin.close()
            child.wait()


def test_a_none_answer_writes_nothing(tmp_path: Path):
    path = _path(tmp_path)
    samples = ring(path)
    samples.append(_put(1))

    assert (samples.append(lambda data: None), path.read_bytes()) == (True, _with(1))


def test_a_failing_edit_writes_nothing_and_releases_the_lock(tmp_path: Path):
    path = _path(tmp_path)
    samples = ring(path)
    samples.append(_put(1))

    def failing(data: bytes) -> tuple[int, bytes]:
        raise RuntimeError("the load could not be read")

    with pytest.raises(RuntimeError, match="the load could not be read"):
        samples.append(failing)

    assert path.read_bytes() == _with(1)
    assert (samples.append(_put(2)), samples.read()) == (True, _with(1, 2))


def test_a_deleted_file_reads_empty_and_the_next_writer_makes_it_again(tmp_path: Path):
    path = _path(tmp_path)
    samples = ring(path)
    path.unlink()
    seen: list[bytes] = []

    def recording(data: bytes) -> tuple[int, bytes]:
        seen.append(data)
        return at(1), record(1)

    assert samples.read() == b""
    assert (samples.append(recording), seen) == (True, [b""])
    assert samples.read() == _with(1)


def test_a_new_ring_on_an_existing_file_keeps_its_bytes(tmp_path: Path):
    path = _path(tmp_path)
    samples = ring(path)
    samples.append(_put(1))
    samples.append(_put(2))

    assert ring(path).read() == _with(1, 2)
```

What each test pins (spec section 5 number in brackets):
- `test_a_new_ring_is_zeros_and_an_append_is_read_back` [1]: the folder `governor/` is created; a new file is
  `SIZE` zero bytes; the callback gets the whole file; the record is read back in place.
- `test_each_writer_sees_what_the_last_one_wrote` [2]: every call hands the callback the bytes the previous one
  left.
- `test_a_writer_that_cannot_take_the_lock_writes_nothing` [3]: a second descriptor holds the `flock`; `append`
  returns `False`, the callback is never called, the bytes are unchanged; after `unlock` it works.
- `test_a_second_process_appends_and_this_one_reads_it` [4]: a child forked with `fork_session` appends record 2
  after checking record 1; it exits 0 (the log is shown otherwise).
- `test_a_dead_writer_leaves_the_lock_free` [5]: the child blocks inside the callback holding the lock; `append`
  here is `False`; after `SIGKILL` to the recorded pid and `waitpid`, `append` is `True`. The parent holds no
  write end of `ready` after `close(ready_w)`, so a child that dies early gives an empty read and a failed assert,
  not a hang; the `finally` closes `hold_w`, which unblocks a child still alive.
- `test_a_file_of_the_wrong_size_is_left_to_the_next_writer` [6]: construction and `read` leave a 100-byte or a
  `SIZE + 10`-byte file exactly as it is; the next writer gets those bytes and, answering `(0, <SIZE bytes>)`,
  leaves a file of exactly `SIZE` bytes.
- `test_a_child_process_does_not_inherit_the_ring` [7]: a child started with `close_fds=False` inside the
  callback, still alive after `append` returns, does not keep the lock: a second ring's `append` is `True`.
- `test_a_none_answer_writes_nothing` [8], `test_a_failing_edit_writes_nothing_and_releases_the_lock` [9],
  `test_a_deleted_file_reads_empty_and_the_next_writer_makes_it_again` [10],
  `test_a_new_ring_on_an_existing_file_keeps_its_bytes` [11].

- [ ] **Step 3: Run the tests to verify they fail**

Run: `timeout 300 uv run pytest -q tests/modules/resources/adapters/test_flock_sample_ring.py`
Expected: collection error `ModuleNotFoundError: No module named 'unlit.modules.resources.adapters.flock_sample_ring'`.

- [ ] **Step 4: Write the adapter**

Create `unlit/modules/resources/adapters/flock_sample_ring.py`:

```python
import os
from collections.abc import Callable
from pathlib import Path

from unlit.infra.file_lock import FlockFiles


class FlockSampleRing:
    """The bytes of the sample ring in the file at `path`, `size` bytes long: changed by one process at a time under
    an exclusive `flock` taken without waiting, read by anyone without a lock. Every descriptor it opens is closed on
    `exec`, and the lock is held only inside `append`."""

    def __init__(self, path: Path, flocks: FlockFiles, size: int) -> None:
        """Create the folder of `path` when missing, and make a missing or empty file `size` zero bytes; a file of any
        other size is left as it is. Takes no lock and keeps no descriptor open. Raises the `OSError` of a folder that
        cannot be created or a file that cannot be opened."""
        self._path = path
        self._flocks = flocks
        self._size = size
        path.parent.mkdir(parents=True, exist_ok=True)
        fd = flocks.open(path)
        try:
            if os.fstat(fd).st_size == 0:
                os.ftruncate(fd, size)
        finally:
            flocks.close(fd)

    def read(self) -> bytes:
        """The whole file, read without a lock; `b""` when it is missing. Writes nothing. Raises any other `OSError`."""
        try:
            fd = os.open(self._path, os.O_RDONLY | os.O_CLOEXEC)
        except FileNotFoundError:
            return b""
        try:
            return _whole(fd)
        finally:
            os.close(fd)

    def append(self, edit: Callable[[bytes], tuple[int, bytes] | None]) -> bool:
        """Take the lock without waiting; `False`, with nothing read, called or written, when another descriptor holds
        it. Holding it: call `edit` once with the whole file (`b""` for a missing or empty one, the file re-created);
        an answer `(offset, data)` writes `data` at `offset` and then makes the file `size` bytes, cutting or
        zero-filling its end; a `None` answer writes nothing. Returns `True`. The lock is released and the descriptor
        closed whatever happens; the `OSError` of a file system without `flock`, and whatever `edit` or the file
        raise, propagate, and nothing is written when `edit` raises."""
        fd = self._flocks.open(self._path)
        try:
            taken = self._flocks.try_lock(fd)
        except OSError:
            self._flocks.close(fd)
            raise
        if not taken:
            self._flocks.close(fd)
            return False
        try:
            answer = edit(_whole(fd))
            if answer is not None:
                offset, data = answer
                os.pwrite(fd, data, offset)
                if os.fstat(fd).st_size != self._size:
                    os.ftruncate(fd, self._size)
            return True
        finally:
            self._flocks.unlock(fd)


def _whole(fd: int) -> bytes:
    chunks: list[bytes] = []
    offset = 0
    while chunk := os.pread(fd, 1 << 16, offset):
        chunks.append(chunk)
        offset += len(chunk)
    return b"".join(chunks)
```

Notes for the implementer:
- Every descriptor is close-on-exec: `FlockFiles.open` sets it, and `read` passes `os.O_CLOEXEC`.
- Construction extends with `os.ftruncate`, never by writing a short file, so a concurrent reader sees `b""` or
  zeros, never a short file. Two constructors at once both end with `size` zero bytes.
- In `append`, the size fix-up runs only after a written answer: a `None` answer or a raising `edit` writes
  nothing at all, not even the fix-up.
- `_whole` is private and at the top level; the profile's "adapters/ holds classes" rule flags only public names
  (checked: `uv run xarch check --strict` passes with it).
- Do not import anything from `unlit.modules.resources.application.logic` here or in the tests: adapters and their
  unit tests may not (`parts.adapters.imports.may`). Do not create `application/ports/sample_ring.py`: nothing
  names it until card 7.3, and the dead-code guard fails on an unnamed port.

- [ ] **Step 5: Run the tests to verify they pass**

Run: `timeout 300 uv run pytest -q tests/modules/resources/adapters/test_flock_sample_ring.py`
Expected: `12 passed` (eleven tests, the wrong-size one twice).

- [ ] **Step 6: Run ruff and the architecture check**

Run: `uv run ruff check`
Expected: `All checks passed!`

Run: `uv run xarch check --strict; echo exit=$?`
Expected: `exit=0`, and no line starting with `unlit/`, `tests/`, `weak:` or `strict:` in the output. Read the
whole output (`uv run xarch check --strict 2>&1 | grep -E "^unlit|^tests|weak:|strict:"` must print nothing), not
only its tail.

Do **not** run `uv run pytest -q -n 4` or any folder (STEP LIMIT); the verify step runs the gate.

- [ ] **Step 7: Commit**

```bash
git add unlit/modules/resources/adapters/flock_sample_ring.py tests/modules/resources/adapters/ring_children.py tests/modules/resources/adapters/test_flock_sample_ring.py
git commit -m "$(cat <<'MSG'
feat(resources): the sample ring, a flock-protected file one writer at a time

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
Plan-Hash: <the Plan-Hash of this card's docs commit>
MSG
)"
```

Take the `Plan-Hash` value from the trailer of the docs commit that added this plan (`git log -1 --format=%B -- docs/superpowers/plans/5-4-resources-the-ring-3c9bc72e.md`).

---

## Self-review

- **Spec coverage.** 3.1 construction → tests 1, 6, 11 and the adapter's `__init__`; 3.1 `read` → tests 1, 6, 10;
  3.1 `append` steps 1-6 → tests 1-5, 8-10, the size fix-up of step 5 → test 6; descriptors → test 7; concurrency →
  tests 4, 5; review focus 1-5 → tests 9, 10, 11, 8, 6. Section 4 (the port, the codec, emptying, wiring) → card 7.3,
  nothing here.
- **Placeholders.** None; the only angle-bracket value is the `Plan-Hash`, which the docs commit creates.
- **Types.** `FlockSampleRing(path, flocks, size)`, `read() -> bytes`, `append(edit) -> bool` are the same in the
  spec, the Interfaces block, `ring_children.ring`, the tests and the adapter.
- **Verified.** This exact code was run during planning: `12 passed`, `ruff` clean, `xarch check --strict` "OK: no
  violations"; then removed from the worktree.
<!-- task-pipeline: validated -->
