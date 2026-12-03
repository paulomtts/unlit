# 03.3.3.3 harness: the process locks — design spec

Card `1d7a9b7a` (story S3 `2ba40d86`, milestone 3), blocked by `780ba591` (03.3.3.2, detach, landed on this branch at
`f18da8e`). Source: `am` at `74cc2a0`, `src/agent_manager/locks.py` (198 lines), `src/agent_manager/paths.py:99-106`
(`project_lock_path`), `tests/test_locks.py` (21 test functions) and its helper `tests/lockhelpers.py`, and the six
`project_lock_path` tests of `tests/test_paths.py` (l. 129-209) that card 03.2.1.1 (`182836c9`) left for this module.

## 1. Purpose

Two processes (or two threads) of the engine must never write the board, or run git in one repository, at the same
time. `am` serialises them with a lock per repository and per name (`board`, `git`): a file under the data folder that
an exclusive `flock` holds across processes, layered over a `threading.RLock` that serialises the threads of one
process. The lock is reentrant per thread, a thread holds at most one such lock (so `board` and `git` are never held
together), a wait has one time budget across both layers, and a crashed holder frees the file because the kernel drops
its `flock` with its descriptor.

This card brings that code into `harness` as an adapter, `ProcessLock` (one lock file) and `ProcessLocks` (the
process's registry that hands out one `ProcessLock` per lock file), over a new `infra/` client for the `flock`
syscalls. The timeout, the clock and the sleeper are injected so no test waits in real time or asserts on it.

Nothing in this card calls the lock: its callers are `am`'s `board.write_lock` (milestone 5, the board adapters, design
l. 155-157) and `steps/worktree.git_lock` (milestone 4). So no port, no use case, no controller method, no contract
type and no bootstrap wiring is added (§7, Finding 1).

## 2. Inherited constraints

| Constraint | Source |
|---|---|
| `harness` takes `locks`. | design §6, l. 145 (table row `harness`) |
| Pure code to `domain/` or `application/logic/`; code that touches the outside to `adapters/` behind a port; failures become results in the controller. | design §6, l. 138-140 |
| A split may move code, never change what it does; an obvious defect is fixed and gets a section in `docs/project/engine-deviations.md`. | design §6, l. 161-162; `CLAUDE.md` "Rules for every card" |
| The engine speaks as `unlit`: no `am` / `brd` in text a person, an agent or a repository sees. | design §5, l. 112-116 |
| Milestone 3 lands "locks" with reshaped tests and the test map. | design §7, l. 173 |
| Tests reshaped to this repository's tiers and shapes; no test reaches a private name; nothing exempt; a map row for every `am` test; a behaviour no `unlit` test proves is a finding. | design §7, l. 177-191 |
| Soak tests are opt-in, out of the gate; a soak test repeats work to look for a race or a leak, and "if one pass proves what it asserts" it is not a soak test. | design §7, l. 203; `docs/project/testing.md` l. 100 |
| No `#` comments; contract-only docstrings; never loosen the profile, a guard, a gate or an existing test; `tests/scenario/` is frozen. | `CLAUDE.md` "Rules for every card" |
| No test asserts on the wall clock or compares a duration with a literal budget; no deadline loop outside `wait_until` of `tests/modules/runstore/wait.py` (which a harness test may not import). | `CLAUDE.md` "The audit" 1; `tests/architecture/test_no_wall_clock.py` |
| A port lands with the card whose own code first uses it; `dead-code` refuses a port no other application file names. | card rules; profile `architecture/unlit/unlit.yaml` l. 387; `docs/project/testing.md` l. 398 |
| `adapters/` must import from `infra/` or a `contract/` (`parts.adapters.imports.must`), may import its module's `ports/` and `domain/`, `kernel/`, `kernel/logic/`, `infra/`, any `contract/`, never `application/logic/`; it holds classes only (a top-level function there is a `weak` finding that fails `--strict`); it never uses `Path.resolve`, `cwd`, `chdir`, `os.environ` (`never: ambient`). | profile l. 100-117 (checked with `uv run xarch where` and a scratch `xarch check --strict`) |
| `infra/` wraps an outside technology, knows no module's types, is "tested by nothing: adapters are tested against a stub of it". | profile l. 134-148 |
| A unit test of `adapters/` may not use `chdir`, `Path.resolve`, `os.environ`; test code imports from `tests/modules/harness/` only. | `uv run xarch where tests/modules/harness/adapters/test_process_lock.py` |
| Gates: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`, all green. | `CLAUDE.md` "Gates" |

## 3. Observable behaviour

### 3.1 Names a caller may rely on

| Name | Where | Value / contract |
|---|---|---|
| `LOCK_TIMEOUT_SECONDS` | `unlit/modules/harness/adapters/process_lock.py` | `600.0`: the default wait of a `ProcessLock`, in seconds |
| `LOCKS_FOLDER` | same file | `"locks"`: the lock files live in `<data dir>/locks/` |
| `LockTimeoutError(path: Path, timeout: float)` | `unlit/modules/harness/domain/errors.py` | a `RuntimeError`; attributes `path` (a `Path`) and `timeout` (the caller's wait); `str` is `f"timed out after {timeout}s waiting for the lock {path}"` |
| `LockOrderError` | same file | a `RuntimeError`: a thread holding one `ProcessLock` asked for a different one; its message names the requested lock's path and the sorted paths the thread holds |

The backoff is private to the adapter and is observable only through the pauses handed to the sleeper (§3.3):
before flock try `n + 1` (counting from 0) the pause is `min(0.05 * 2 ** min(n, 4), 0.5)`, clamped to the time left:
`0.05, 0.1, 0.2, 0.4, 0.5, 0.5, …`, never overflowing however many tries.

### 3.2 The lock file

`ProcessLocks(data_dir).lock(root, name)` names the file `<data_dir>/locks/<project_digest(real root)>.<name>.lock`,
where the real root is `root` made absolute with its symlinks followed and its `..` collapsed (`LocalFiles.real_path`,
`unlit/infra/files.py:78`) and `project_digest` is `unlit/kernel/logic/project_digest.py` (sha256 of the path's text,
64 lowercase hex). So:

- every spelling of one repository (relative, through a symlink, with `sub/..`) names one file;
- the root `/nonexistent/repo` and the name `git` give the file name
  `5b6e8e2d129e523b4fabf8a73dcdc18cb7f253565385fd9e6e5c0888ba865785.git.lock` (the vector carried from `am`);
- a different name or a different root names a different file; the same pair names the same file;
- `lock(...)` creates `<data_dir>/locks/` (and missing parents) on every call, never the lock file; the file is
  created by the first `acquire` (`O_RDWR|O_CREAT`, mode `0o644` before the umask), and kept after release, never
  deleted;
- nothing is ever created inside the repository; a root that does not exist is accepted;
- `name` is joined as given (as in `am`; no check is added).

### 3.3 `ProcessLock(path, *, local=None, timeout=LOCK_TIMEOUT_SECONDS, monotonic=time.monotonic, sleep=<infra sleeper>, flocks=FlockFiles())`

A reentrant lock shared by the threads of this process (the in-process layer, `local`, a fresh `threading.RLock` when
`None`) and by other processes (an exclusive `flock` on `path`).

- **`acquire(timeout: float | None = None) -> None`.** `wait` is `timeout`, or the instance's `timeout` when `None`.
  1. If the calling thread already holds a different `ProcessLock` (any instance in the process, whichever
     registry made it), raise `LockOrderError` and take neither layer.
  2. Take `local`: with `wait > 0`, `local.acquire(timeout=wait)`; with `wait <= 0`, `local.acquire(blocking=False)`
     (try once). Not got → `LockTimeoutError(path, wait)`.
  3. If this thread's depth on this lock is 0 (the outermost acquire): open `path` (`flocks.open`, non-inheritable, the
     folder never created) and try the `flock` with the time `wait` minus what step 2 used (`monotonic` read before
     step 2 and after it), at least 0. A busy try, when time is left, pauses `sleep(min(backoff(n), left))` and tries
     again; when no time is left, the descriptor is closed, `local` is released and `LockTimeoutError(path, wait)` is
     raised (the caller's `wait`, not the left-over). A zero budget tries once. Any other exception (an `OSError` from
     the open, a `BaseException` from `sleep`) closes the descriptor if one was opened, releases `local`, and
     propagates as the same object.
  4. Depth + 1. A nested acquire on the same thread takes no second `flock` and does not touch the file.
- **`release() -> None`.** A thread that does not hold the lock (never acquired, or another thread) →
  `RuntimeError`, and the holder's state is untouched. Otherwise depth − 1; at depth 0 the `flock` is released and the
  descriptor closed (closed even when the unlock raises) and the thread no longer holds the lock; `local` is released
  once in every case.
- **`with lock:`** acquires with the instance timeout and releases on exit, also when the body raises.
- **`path`** is the lock file's path as given; `repr` is `ProcessLock('<path>')`.
- The descriptor is close-on-exec: a child the holder starts with `subprocess` (even with `close_fds=False`) does not
  keep the `flock`, so the lock is free once the holder releases it.
- A holder killed by `SIGKILL` frees the lock: the kernel drops the `flock` with the descriptor. There is no pid file,
  heartbeat or staleness rule.

### 3.4 `ProcessLocks(data_dir, *, timeout=LOCK_TIMEOUT_SECONDS, monotonic=time.monotonic, sleep=<infra sleeper>, flocks=FlockFiles(), real_path=LocalFiles().real_path)`

- **`lock(root: Path, name: str, *, local=None) -> ProcessLock`**: the process's one `ProcessLock` for the file of
  §3.2. The registry is shared by every `ProcessLocks` of the process (as `am`'s module-level `_LOCKS`, guarded by one
  `threading.Lock`), so one lock file never gets two objects, and a nested `lock(link).acquire()` inside
  `lock(repo).acquire()` re-enters instead of taking a second `flock` (which would block its own process). The first
  `lock(...)` for a file builds its `ProcessLock` with this registry's `timeout`, `monotonic`, `sleep`, `flocks` and the
  given `local`; later calls return that object whatever registry they go through.
- `local=None` accepts whichever in-process lock the file was registered with. An explicit `local` that is not the
  registered one (also after a first call with `None`, which registered a fresh `RLock`) → `ValueError` naming the
  path. The same explicit `local` again returns the same object.
- An `OSError` creating `<data_dir>/locks/` (a file in the way, no permission) propagates from `lock(...)`.

### 3.5 `FlockFiles` (`unlit/infra/file_lock.py`)

The only code that names `fcntl` for locking. Methods: `open(path: Path) -> int` (`os.open(path, O_RDWR|O_CREAT,
0o644)`, `os.set_inheritable(fd, False)`; raises `OSError`, e.g. `FileNotFoundError` when the folder is missing),
`try_lock(fd: int) -> bool` (`flock(LOCK_EX|LOCK_NB)`: `True` when taken, `False` on `BlockingIOError`, any other
`OSError` raised), `unlock(fd: int) -> None` (`flock(LOCK_UN)`, then `os.close` in a `finally`), `close(fd: int) ->
None`. Untested by the profile's rule (infra); proved through the adapter's tests with the real client.

### 3.6 Error paths

| Condition | Observable result |
|---|---|
| Another process holds the file, `acquire(timeout=0)` | `LockTimeoutError(path, 0)`; `local` free to another thread; the next try after the holder lets go succeeds |
| Another process holds it for the whole positive budget | the sleeper got the backoff pauses, clamped so they sum to the budget; `LockTimeoutError(path, <wait>)`; `local` free |
| The in-process wait used part of the budget | the `flock` gets only what is left; the error reports the caller's `wait` |
| The thread holds `git`, asks for `board` | `LockOrderError` naming `git`'s path; `board`'s file not flocked, its `local` free |
| `release` by a non-holder | `RuntimeError`; the holder still holds (the file is busy to a probe) |
| The body of `with` raises (nested twice) | the exception propagates; the file is free, `local` free |
| The lock file's folder is missing | `FileNotFoundError` from `acquire`; `local` free |
| `sleep` raises (e.g. `KeyboardInterrupt`) while polling | propagates as the same object; descriptor closed (the file is free to a probe), `local` free |
| A file where `<data_dir>/locks` must be | `FileExistsError`/`NotADirectoryError` from `ProcessLocks.lock` |
| A different explicit `local` for a registered file | `ValueError` |

## 4. File structure (each new path checked with `uv run xarch where` before creating it)

| Path | Part | Responsibility |
|---|---|---|
| `unlit/infra/file_lock.py` | infra | `FlockFiles` (§3.5) |
| `unlit/modules/harness/domain/errors.py` | domain | add `LockTimeoutError`, `LockOrderError` (§3.1) |
| `unlit/modules/harness/adapters/process_lock.py` | adapters | `LOCK_TIMEOUT_SECONDS`, `LOCKS_FOLDER`, the private backoff, the module-level thread-local "held" set and registry, `ProcessLock` (§3.3), `ProcessLocks` (§3.4); a private `Protocol` `_Local` (`acquire(blocking: bool = True, timeout: float = -1) -> bool`, `release() -> None`) types `local` so a test may hand in a stand-in |
| `tests/modules/harness/adapters/lock_children.py` | test support (unit tier) | the cross-process helpers of §5.1 |
| `tests/modules/harness/adapters/test_process_lock.py` | unit test | §5.2 |
| `tests/modules/harness/domain/test_errors.py` | unit test | §5.3 (two tests added) |

The backoff and the file naming cannot go to `application/logic/`: `adapters/` may not import it, and nothing else
in the card uses them. They stay private in the adapter, proved through the sleeper and `lock(...).path`.

Not touched: `controller.py`, `contract/*`, `application/ports/*`, `application/services/*`, `bootstrap/app.py`,
`tests/fakes/*`. If `xarch check --strict` reports a finding this layout cannot clear without loosening a rule (an
untested file, `dead-code`, `pass-through`, a top-level function in `adapters/`), stop and report it; do not work
around it. (A scratch run of this layout, an adapter importing an `infra/` client and tested only by its unit test,
gave `OK: no violations` and no strict finding; a top-level `project_lock` function in `adapters/` gave a strict
`weak` finding, hence the `ProcessLocks` class.)

## 5. Tests

No test sleeps, reads the clock, or asserts on a duration. Time is a test-local `FakeTime` (in `lock_children.py`):
`monotonic()` returns `now`; `sleep(seconds)` appends `seconds` to `pauses` and adds it to `now`; an optional
`on_sleep` callback runs on each pause. Order across processes comes from pipes (the child prints `held` /
`released`), across threads from `threading.Event`; a hang guard (`Event.wait(HANG_GUARD)`, `join(HANG_GUARD)`,
`HANG_GUARD = 30.0` as `test_live_control.py`'s `TIMEOUT`) only stops a broken test from hanging, and its result is
asserted true, never compared with a number. Nothing is skipped or marked; no test imports a `_` name. Every test that
starts a holder reaps it in a `finally`. No `chdir`: a relative spelling is proved in a child started with
`cwd=tmp_path`. Each test uses its own `tmp_path`, so the process-wide registry never shares an entry between tests
(`data = tmp_path / "data"`, `repo = tmp_path / "repo"`).

### 5.1 Support: `tests/modules/harness/adapters/lock_children.py`

Children run `[sys.executable, "-c", <code>, ...]` and import `unlit.modules.harness.adapters.process_lock`; they get
paths as arguments, never from the environment.

| Name | Contract |
|---|---|
| `hold(data: Path, root: Path, name: str) -> subprocess.Popen[str]` | a child that holds `ProcessLocks(data).lock(root, name)`; returns after it printed `held` (`pytest.fail` with what it printed otherwise) |
| `let_go(child)` | writes a line, reads `released`, asserts exit code 0 |
| `reap(child)` | kills a live child, waits, closes its pipes |
| `probe(path: Path) -> str` | a child that tries `flock(LOCK_EX|LOCK_NB)` on `path` and prints `busy` or `free` |
| `lock_path_from(cwd: Path, data: Path, root: str, name: str) -> Path` | a child started with `cwd=cwd` prints `ProcessLocks(data).lock(Path(root), name).path` |
| `idle_child() -> subprocess.Popen[str]` | a child started with `close_fds=False` that waits for a line on stdin |
| `free_to_another_thread(local) -> bool` | whether another thread can take `local` now (non-blocking), joined with the hang guard |
| `FakeTime` | above |

### 5.2 Unit, adapter: `tests/modules/harness/adapters/test_process_lock.py`

Real `FlockFiles` unless the row says "stub flocks": a test-local `BusyFlocks` whose `try_lock` answers `False`
(always, or a scripted number of times) and records `open`/`close` calls, with `open` returning a fixed fd.

| # | Test | Proves |
|---|---|---|
| P1 | `test_a_lock_held_by_another_process_times_out_then_is_acquired` | holder on `(repo, "git")`; `acquire(timeout=0)` → `LockTimeoutError` with `path == lock.path`; after `let_go`, `acquire(timeout=0)` succeeds |
| P2 | `test_a_killed_holder_releases_the_lock` | holder killed and waited; `acquire(timeout=0)` succeeds |
| P3 | `test_nesting_on_one_thread_takes_one_flock` | `with lock: with lock:` probe `busy`, after the inner exit `busy`, after the outer `free` |
| P4 | `test_two_threads_serialise_on_the_in_process_layer` | as `am`: the second thread is refused at `timeout=0`, then its blocking `acquire()` gets the lock only after the first releases; events `["second refused", "first releasing", "second acquired"]`; the second sees probe `busy`; no failure in the thread; probe `free` at the end |
| P5 | `test_holding_one_project_lock_and_asking_for_another_is_refused` | holding `git`, `board.acquire()` → `LockOrderError` whose text holds `git`'s path; `board`'s file probe `free`, its `local` free to another thread; after `git` is released `board.acquire(timeout=0)` succeeds |
| P6 | `test_the_lock_file_is_under_the_data_folder_not_the_repository` | after `with lock:` the file exists, is under `data / "locks"`, not under `repo`; `repo` is empty |
| P7 | `test_a_timeout_releases_the_in_process_layer` | holder; `acquire(timeout=0)` raises; `local` free; after `let_go` the lock is taken |
| P8 | `test_a_positive_timeout_polls_until_it_runs_out` | holder; `ProcessLock(path, local=local, monotonic=t.monotonic, sleep=t.sleep)`; `acquire(timeout=0.2)` → `LockTimeoutError` with `path` and `timeout == 0.2`; `t.pauses == approx([0.05, 0.1, 0.05])`; `local` free |
| P9 | `test_a_positive_timeout_retries_and_gets_the_lock_once_it_is_freed` | holder; `FakeTime(on_sleep=<let_go the holder>)`; `acquire(timeout=30)` returns; `t.pauses == [0.05]` (the lock was got by a retry) |
| P10 | `test_the_flock_gets_only_what_the_in_process_wait_left` | stub flocks (always busy); `local` a test stand-in whose `acquire` records its arguments, advances `t.now` by `0.7` and returns `True`; `acquire(timeout=1.0)` → `LockTimeoutError` with `timeout == 1.0`; the stand-in got `timeout=1.0`; `sum(t.pauses) == approx(0.3)`; the stand-in was released once; the stub's fd was closed |
| P11 | `test_the_instance_timeout_applies_when_acquire_gets_none` | holder; `ProcessLock(lock_path, timeout=0).acquire()` → `LockTimeoutError` with `timeout == 0` |
| P12 | `test_the_default_timeout_is_ten_minutes` | `LOCK_TIMEOUT_SECONDS == 600.0`; stub flocks (always busy) and `FakeTime`; `ProcessLock(Path("/nonexistent/x.lock"), …)` keeps `path`; `acquire()` → `timeout == 600.0` and `sum(t.pauses) == approx(600.0)` |
| P13 | `test_the_backoff_doubles_then_caps_and_never_overflows` | stub flocks (always busy), `timeout=6000.0`; first five pauses `approx([0.05, 0.1, 0.2, 0.4, 0.5])`; more than 10 000 pauses; every pause after the fifth but the last `== 0.5`; the last `<= 0.5` and the sum `approx(6000.0)` |
| P14 | `test_a_zero_or_negative_budget_tries_the_flock_once` (params `0`, `-1`) | stub flocks (always busy); `LockTimeoutError`; one `try_lock`, no pause |
| P15 | `test_release_by_a_thread_that_does_not_hold_it_is_refused` | `release()` before any acquire → `RuntimeError`; while held, another thread's `release()` → `RuntimeError` and probe still `busy`; after exit `free` |
| P16 | `test_an_exception_in_the_body_releases_both_layers` | nested `with` raising `KeyError`; probe `free`; `local` free; `acquire(timeout=0)` succeeds |
| P17 | `test_a_flock_failure_releases_the_in_process_layer` | `ProcessLock(tmp_path / "missing" / "x.lock", local=local).acquire(timeout=0)` → `FileNotFoundError`; `local` free |
| P18 | `test_an_interrupted_wait_closes_the_file_and_frees_both_layers` | holder; `FakeTime(on_sleep=<raise KeyboardInterrupt>)`; `acquire(timeout=5)` raises it; `local` free; after `let_go`, probe `free` (our descriptor was closed) |
| P19 | `test_a_child_of_the_holder_does_not_keep_the_lock` | `with lock:` start `idle_child()`; leave the `with`; probe `free` while the child still runs; reap it |
| P20 | `test_one_object_per_real_path` | `lock(repo, "board") is` the same for `repo`, `link` (symlink to `repo`), `repo / "sub" / ".."` (with `repo / "sub"` made); `lock(repo, "git")` is another; `lock(repo, "board").path == data / "locks" / f"{sha256(str(LocalFiles().real_path(repo)).encode()).hexdigest()}.board.lock"` (`real_path`, since a unit test may not call `.resolve()`); `with lock(repo): with lock(link):` probe `busy`, after both `free` |
| P21 | `test_two_registries_share_one_object_per_file` | `ProcessLocks(data).lock(repo, "git") is ProcessLocks(data).lock(repo, "git")` |
| P22 | `test_a_relative_spelling_names_the_same_file` | `lock_path_from(tmp_path, data, "repo", "git") == ProcessLocks(data).lock(repo, "git").path` |
| P23 | `test_the_file_name_matches_a_fixed_vector` | `ProcessLocks(data).lock(Path("/nonexistent/repo"), "git").path.name == "5b6e8e2d129e523b4fabf8a73dcdc18cb7f253565385fd9e6e5c0888ba865785.git.lock"` |
| P24 | `test_lock_makes_the_folder_but_not_the_file` | before: `data / "locks"` missing; after `lock(repo, "git")`: the folder is a folder, `lock.path` does not exist |
| P25 | `test_the_file_differs_per_name_and_per_root` | `board` ≠ `git` for one root; `git` differs for `repo1` and `repo2`; the same pair gives the same path |
| P26 | `test_lock_refuses_a_different_local_for_a_registered_file` | as `am` l. 357: same `local` → same object; `None` → same object; another `RLock` → `ValueError` |
| P27 | `test_lock_refuses_an_explicit_local_after_a_default_one` | as `am` l. 366 |
| P28 | `test_a_file_where_the_locks_folder_must_be_raises` | `data / "locks"` written as a file; `lock(repo, "git")` raises `OSError` |

### 5.3 Unit, domain: `tests/modules/harness/domain/test_errors.py`

| # | Test | Proves |
|---|---|---|
| E1 | `test_lock_timeout_names_the_path_and_the_wait` | `LockTimeoutError(Path("/x.lock"), 1.5)`: a `RuntimeError`; `path == Path("/x.lock")`, `timeout == 1.5`; `str == "timed out after 1.5s waiting for the lock /x.lock"` |
| E2 | `test_lock_order_is_a_runtime_error` | `issubclass(LockOrderError, RuntimeError)`; its message is what it was given |

### 5.4 Not written

- No soak test: `am`'s soak test (l. 215) proves one shared budget in one pass, so by the soak litmus it is a unit test,
  P10, with the clock injected.
- No integration, acceptance or wiring test: no use case, controller method or command uses the lock in this card.

## 6. The test map

### 6.1 `docs/project/engine-test-map/test_locks.md` (new)

Layout as `test_detach.md`: `Source: am at 74cc2a0, tests/test_locks.py. Card 1d7a9b7a.`, `## Findings`,
`## Where each name went`, `## Tests` (`am test | verdict | unlit test | note`, the `am` test with its `def` line). No
other card names `tests/test_locks.py`, so every row is this card's. The `unlit test` cell holds full
`tests/...::<function>` references (the P/E labels are shorthand here only).

Where each name went: `LOCK_TIMEOUT_SECONDS` → `adapters/process_lock.py`; `_BACKOFF_*`, `_backoff`, `_HELD`, `_held`,
`_LOCKS`, `_LOCKS_GUARD` → private in `adapters/process_lock.py`; `_flock` → `ProcessLock.acquire` over `infra/`'s
`FlockFiles` (`open`, `try_lock`, `close`); `LockTimeoutError`, `LockOrderError` → `domain/errors.py`; `ProcessLock` →
`adapters/process_lock.py`; `project_lock` → `ProcessLocks.lock`; `paths.project_lock_path` → `ProcessLocks.lock`'s
file naming (`LOCKS_FOLDER`, `kernel/logic/project_digest`, `infra/`'s `LocalFiles.real_path`); `tests/lockhelpers.py`'s
`_holder`, `_release`, `_probe`, `_reap` → `hold`, `let_go`, `probe`, `reap` of `lock_children.py`; `test_locks.py`'s
`_free_to_another_thread` → `free_to_another_thread`.

| `am` test (line) | verdict | `unlit` test | note |
|---|---|---|---|
| `test_a_lock_held_by_another_process_times_out_then_is_acquired:44` | moved | P1 | |
| `test_a_killed_holder_releases_the_lock:58` | moved | P2 | |
| `test_nesting_on_one_thread_takes_one_flock:70` | moved | P3 | |
| `test_two_threads_serialise_on_the_in_process_layer:79` | moved | P4 | hang guards asserted true, never compared |
| `test_holding_one_project_lock_and_asking_for_another_is_refused:117` | moved | P5 | |
| `test_the_lock_file_is_under_the_data_directory_not_the_repository:132` | moved | P6 | |
| `test_a_timeout_releases_the_in_process_layer:144` | moved | P7 | |
| `test_a_positive_timeout_polls_until_it_runs_out:162` | reshaped | P8 | the clock and the sleeper injected; the pauses counted |
| `test_a_positive_timeout_retries_and_gets_the_lock_once_it_is_freed:176` | reshaped | P9 | the sleeper frees the holder instead of a patch of the private `_backoff` |
| `test_the_timeout_bounds_the_wait_across_both_layers:215` | reshaped | P10 | soak in `am`; one pass proves it, with the clock injected and no wall-clock budget |
| `test_the_instance_timeout_applies_when_acquire_gets_none:247` | moved | P11 | |
| `test_timeout_default_is_ten_minutes:257` | reshaped | P12 | the default proved by behaviour, not by `inspect.signature` |
| `test_backoff_doubles_then_caps_and_never_overflows:265` | reshaped | P13 | through the sleeper; `_backoff` is private |
| `test_the_errors_are_runtime_errors:273` | reshaped | E1, E2 | |
| `test_release_by_a_thread_that_does_not_hold_it_is_refused:284` | moved | P15 | |
| `test_an_exception_in_the_body_releases_both_layers:307` | moved | P16 | |
| `test_a_flock_failure_releases_the_in_process_layer:320` | moved | P17 | |
| `test_the_lock_descriptor_is_not_inheritable:328` | reshaped | P19 | what non-inheritable means, seen from outside: a child does not keep the lock; `_fd` is private |
| `test_project_lock_is_one_object_per_resolved_path:337` | reshaped | P20, P22 | the relative spelling in a child with `cwd`, since a test may not `chdir` |
| `test_project_lock_refuses_a_different_local_for_a_registered_path:357` | moved | P26 | |
| `test_project_lock_refuses_an_explicit_local_after_a_default_one:366` | moved | P27 | |

Plus one `added` row each for P14, P18, P21 and P28. P23, P24 and P25 are credited in `test_paths.md` (§6.2), not
here.

Findings (each ends with what closes it):

1. Nothing calls the lock yet, so it has no port: `am`'s callers are `board.write_lock` (name `board`) and
   `steps/worktree.git_lock` (name `git`), and `LockTimeoutError` is caught in `comments.py` and `cli.py`. The port, its
   fake, the wiring of one `ProcessLocks(settings.data_dir)` in bootstrap, and the mapping of `LockTimeoutError` to a
   result land with the first user. Milestone 4 (the git lock) and Milestone 5 (the board's write lock).
2. The lock files live in `<data dir>/locks/` (`~/.local/share/unlit/locks/`), not `am`'s
   `~/.local/share/agent-manager/projects/`, so `am` and `unlit` driving one repository at once do not exclude each
   other. None, by design (design §5; [test_paths.md](test_paths.md) Finding 3).
3. A positive in-process wait (`local.acquire(timeout=…)`) is a real `threading.RLock` wait, not injectable; it is
   proved without a clock by P4 (a blocking acquire that succeeds once the other thread releases) and its budget
   accounting by P10 with a stand-in. None, by design.

### 6.2 `docs/project/engine-test-map/test_paths.md` (edit)

- Name row `paths.project_lock_path` (l. 42): → `harness`'s `ProcessLocks.lock` (`adapters/process_lock.py`), the
  folder `<data dir>/locks/`, card `1d7a9b7a`.
- Test rows (l. 62-67):

| `am` test | verdict | `unlit` test | note |
|---|---|---|---|
| `test_project_lock_path_sits_beside_the_project_db:129` | reshaped | P20 (the name `<digest>.board.lock`), P6 | the folder is `<data dir>/locks/`, there is no project database beside it (Finding 2 of `test_locks.md`) |
| `test_project_lock_path_creates_the_projects_dir_but_not_the_file:141` | reshaped | P24 | |
| `test_project_lock_path_differs_per_name_and_per_root:155` | moved | P25 | |
| `test_project_lock_path_resolves_relative_and_symlinked_spelling:173` | reshaped | P20, P22 | |
| `test_project_lock_path_digest_matches_a_fixed_vector:189` | moved | P23 | the vector carried |
| `test_project_lock_path_never_lands_inside_the_repository:199` | reshaped | P6 | no `chdir` |

- Finding 1: its lock half is closed (the registry resolves the root through `LocalFiles.real_path` before
  `project_digest`, pinned by P20 and P22, card `1d7a9b7a`); the entry keeps ending with what closes the rest:
  "Milestone 5." (the board-run logs).
- `docs/project/engine-test-map/README.md`: recount `test_paths.md` (l. 226: `Mapped` +6, `Left` −6, and the table's
  total row) and its Finding 1 summary (l. 270-274); add a row
  `[test_locks.md](test_locks.md) | tests/test_locks.py | 1d7a9b7a | 21 | 21 | 0 | <added count>` to
  `## Milestone 3: the files mapped`; remove `locks.py` and `paths.py`'s `project_lock_path` from the milestone 3 row
  of the source-files table (l. 788) and `tests/test_locks.py`, `tests/lockhelpers.py (helper)` from the test-files
  row (l. 843); add a "Milestone 3 brought over" bullet in the style of the `detach.py` one: `locks.py` in full, with
  its tests `tests/test_locks.py` ([test_locks.md](test_locks.md)): `ProcessLock` and `project_lock` as `harness`'s
  adapter `ProcessLock` / `ProcessLocks` over `infra/`'s `FlockFiles`, the errors in `domain/errors.py`; and
  `paths.py`'s `project_lock_path` as `ProcessLocks.lock`'s file naming ([test_paths.md](test_paths.md)). Add the
  findings of `test_locks.md` to the README's findings list if milestone 3's maps are summarised there.

Write the maps after the tests exist: `tests/architecture/test_map_rows_name_real_tests.py` checks every non-`left`
row's tests.

## 7. Out of scope

- A port for the lock, its fake, a use case, a controller method, a contract type, bootstrap wiring, the mapping of
  `LockTimeoutError` to an envelope (milestones 4 and 5, Finding 1).
- `am`'s callers: `board.write_lock` (milestone 5, the board adapters), `steps/worktree.git_lock` (milestone 4), the
  `LockTimeoutError` handling in `comments.py` and `cli.py` (milestone 5).
- `am`'s Wiring tests that use `lockhelpers` (`tests/steps/test_rollup.py`, `tests/steps/test_worktree.py`,
  `tests/test_orchestrate.py`): milestones 4 and 5 bring them, with `lock_children.py`.
- The launcher, isolation, timeouts, limits (stories S1, S2); detach and the argv guard (done).
- Any `tests/scenario/` file (frozen) and any soak test.

## 8. Deviations

None. The code is carried as it is; the changes are placement, not behaviour:

- the root is resolved by the registry through `infra/`'s `LocalFiles.real_path` instead of inside `project_digest`
  (the same result, `test_paths.md` Finding 1);
- the clock, the sleeper and the `flock` client are injected; the default sleeper (`infra/sleeper.py`, `time.sleep`)
  replaces `threading.Event().wait`, which waits the same time;
- the folder is `<data dir>/locks/` (design §5, Finding 2), not a deviation from a defect.

`docs/project/engine-deviations.md` is not edited. If the engineer finds an obvious defect while carrying the code, it
is fixed with its own pinning test and a section in that file (the `am` behaviour, the `unlit` behaviour, the
recording or `am` test it differs from, the commit, the line for milestone 5's replay). Checked and not defects:
`release` after a raising unlock still closes the descriptor, drops the thread's hold and releases `local` (kept);
`acquire` with a negative timeout tries once (kept, P14).

## 9. Review focus for the planner

1. `sleep` raising mid-wait (`KeyboardInterrupt`, a `SystemExit` from a signal handler): the descriptor must close and
   `local` must be released, or the process deadlocks itself on the next acquire. P18.
2. A nested `lock(link)` inside `lock(repo)`: if the registry keyed on the spelling, the second acquire would `flock`
   a new descriptor and block its own process forever. P20 (`with lock(repo): with lock(link):`).
3. Two `ProcessLocks` built in one process (a later milestone wiring two by mistake) must still share objects. P21.
4. A long wait must not overflow `2 ** n`, and the last pause must be clamped so the total never exceeds the budget.
   P13.
5. A harness child (the agent) started while a lock is held must not keep the lock past the holder's release. P19.
