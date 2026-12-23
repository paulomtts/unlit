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
