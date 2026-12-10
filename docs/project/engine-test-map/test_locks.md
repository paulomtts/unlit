# Test map: `am` `tests/test_locks.py`

Source: `am` at `74cc2a0`, `tests/test_locks.py`. Card `1d7a9b7a`.

## Findings

1. The lock had no port: `am`'s callers are `board.write_lock` (name `board`) and `steps/worktree.git_lock` (name
   `git`), and `LockTimeoutError` is caught in `comments.py` and `cli.py`. The `harness` use case `HoldProjectLock`
   brings the port `ProjectLocks` (its fake `FakeProjectLocks` was removed by milestone M09), the bootstrap wiring of
   one `ProcessLocks(settings.data_dir)` and the mapping of `LockTimeoutError` to `LockTimedOut` and of
   `LockOrderError`, an unsafe name and `OSError` to `LockRefused`; see [engine-deviations.md](../engine-deviations.md).
   Closed by card `5c5fda84`.
2. The lock files live in `<data dir>/locks/` (`~/.local/share/unlit/locks/`), not in `am`'s
   `~/.local/share/agent-manager/projects/`, so `am` and `unlit` driving one repository at once do not exclude each
   other. None, by design (design §5; [test_paths.md](test_paths.md) Finding 3).
3. A positive in-process wait (`local.acquire(timeout=…)`) is a real `threading.RLock` wait, not injectable; it is
   proved without a clock by `test_two_threads_serialise_on_the_in_process_layer` (a blocking acquire that succeeds
   once the other thread releases) and its share of the budget by `test_the_flock_gets_only_what_the_in_process_wait_left`
   with a stand-in. None, by design.
4. The `workflow` board adapter `BoardModuleBoard` takes the lock (name `board`) through `HoldProjectLock`, and the lock
   tests of `tests/acceptance/test_workflow_board.py` exercise the bootstrap wiring of `HoldProjectLock` (card
   `3f7d3404`). The git lock does not take it: no adapter implements `workflow`'s `RepositoryLock` over
   `HoldProjectLock` ([test_worktree.md](test_worktree.md), Finding 3); nor does the outbox flush. Milestone 5.

## Where each name went

| `am` name | `unlit` place |
|---|---|
| `LOCK_TIMEOUT_SECONDS` | `unlit/modules/harness/adapters/process_lock.py` |
| `_BACKOFF_FIRST`, `_BACKOFF_CAP`, `_BACKOFF_MAX_EXPONENT`, `_backoff`, `_HELD`, `_held`, `_LOCKS`, `_LOCKS_GUARD` | private in `unlit/modules/harness/adapters/process_lock.py` |
| `_flock` | `ProcessLock.acquire` over `unlit/infra/file_lock.py`'s `FlockFiles` (`open`, `try_lock`, `close`) |
| `LockTimeoutError`, `LockOrderError` | `unlit/modules/harness/domain/errors.py` |
| `ProcessLock` | `unlit/modules/harness/adapters/process_lock.py`: `ProcessLock`, its `release` over `FlockFiles.unlock` |
| `project_lock` | `ProcessLocks.lock` |
| `paths.project_lock_path` | `ProcessLocks.lock`'s file naming: `LOCKS_FOLDER`, `unlit/kernel/logic/project_digest.py`, `unlit/infra/files.py`'s `LocalFiles.real_path` |
| `tests/lockhelpers.py`'s `_holder`, `_release`, `_probe`, `_reap` | `hold`, `let_go`, `probe`, `reap` of `tests/modules/harness/adapters/lock_children.py` |
| `tests/test_locks.py`'s `_free_to_another_thread` | `free_to_another_thread` of `tests/modules/harness/adapters/lock_children.py` |

## Tests

| `am` test | verdict | `unlit` test | note |
|---|---|---|---|
| `test_a_lock_held_by_another_process_times_out_then_is_acquired:44` | moved | `tests/modules/harness/adapters/test_process_lock.py::test_a_lock_held_by_another_process_times_out_then_is_acquired` | |
| `test_a_killed_holder_releases_the_lock:58` | moved | `tests/modules/harness/adapters/test_process_lock.py::test_a_killed_holder_releases_the_lock` | |
| `test_nesting_on_one_thread_takes_one_flock:70` | moved | `tests/modules/harness/adapters/test_process_lock.py::test_nesting_on_one_thread_takes_one_flock` | |
| `test_two_threads_serialise_on_the_in_process_layer:79` | moved | `tests/modules/harness/adapters/test_process_lock.py::test_two_threads_serialise_on_the_in_process_layer` | hang guards asserted true, never compared |
| `test_holding_one_project_lock_and_asking_for_another_is_refused:117` | moved | `tests/modules/harness/adapters/test_process_lock.py::test_holding_one_project_lock_and_asking_for_another_is_refused` | |
| `test_the_lock_file_is_under_the_data_directory_not_the_repository:132` | moved | `tests/modules/harness/adapters/test_process_lock.py::test_the_lock_file_is_under_the_data_folder_not_the_repository` | |
| `test_a_timeout_releases_the_in_process_layer:144` | moved | `tests/modules/harness/adapters/test_process_lock.py::test_a_timeout_releases_the_in_process_layer` | |
| `test_a_positive_timeout_polls_until_it_runs_out:162` | reshaped | `tests/modules/harness/adapters/test_process_lock.py::test_a_positive_timeout_polls_until_it_runs_out` | the clock and the sleeper injected; the pauses counted |
| `test_a_positive_timeout_retries_and_gets_the_lock_once_it_is_freed:176` | reshaped | `tests/modules/harness/adapters/test_process_lock.py::test_a_positive_timeout_retries_and_gets_the_lock_once_it_is_freed` | the sleeper frees the holder instead of a patch of the private `_backoff` |
| `test_the_timeout_bounds_the_wait_across_both_layers:215` | reshaped | `tests/modules/harness/adapters/test_process_lock.py::test_the_flock_gets_only_what_the_in_process_wait_left` | soak in `am`; one pass proves it, with the clock injected and no wall-clock budget |
| `test_the_instance_timeout_applies_when_acquire_gets_none:247` | moved | `tests/modules/harness/adapters/test_process_lock.py::test_the_instance_timeout_applies_when_acquire_gets_none` | |
| `test_timeout_default_is_ten_minutes:257` | reshaped | `tests/modules/harness/adapters/test_process_lock.py::test_the_default_timeout_is_ten_minutes` | the default proved by behaviour, not by `inspect.signature` |
| `test_backoff_doubles_then_caps_and_never_overflows:265` | reshaped | `tests/modules/harness/adapters/test_process_lock.py::test_the_backoff_doubles_then_caps_and_never_overflows` | through the sleeper; `_backoff` is private |
| `test_the_errors_are_runtime_errors:273` | reshaped | `tests/modules/harness/domain/test_errors.py::test_lock_timeout_names_the_path_and_the_wait`, `tests/modules/harness/domain/test_errors.py::test_lock_order_is_a_runtime_error` | |
| `test_release_by_a_thread_that_does_not_hold_it_is_refused:284` | moved | `tests/modules/harness/adapters/test_process_lock.py::test_release_by_a_thread_that_does_not_hold_it_is_refused` | |
| `test_an_exception_in_the_body_releases_both_layers:307` | moved | `tests/modules/harness/adapters/test_process_lock.py::test_an_exception_in_the_body_releases_both_layers` | |
| `test_a_flock_failure_releases_the_in_process_layer:320` | moved | `tests/modules/harness/adapters/test_process_lock.py::test_a_flock_failure_releases_the_in_process_layer` | |
| `test_the_lock_descriptor_is_not_inheritable:328` | reshaped | `tests/modules/harness/adapters/test_process_lock.py::test_a_child_of_the_holder_does_not_keep_the_lock` | what non-inheritable means, seen from outside: a child does not keep the lock; `_fd` is private |
| `test_project_lock_is_one_object_per_resolved_path:337` | reshaped | `tests/modules/harness/adapters/test_process_lock.py::test_one_object_per_real_path`, `tests/modules/harness/adapters/test_process_lock.py::test_a_relative_spelling_names_the_same_file` | the relative spelling in a child with `cwd`, since a test may not `chdir` |
| `test_project_lock_refuses_a_different_local_for_a_registered_path:357` | moved | `tests/modules/harness/adapters/test_process_lock.py::test_lock_refuses_a_different_local_for_a_registered_file` | |
| `test_project_lock_refuses_an_explicit_local_after_a_default_one:366` | moved | `tests/modules/harness/adapters/test_process_lock.py::test_lock_refuses_an_explicit_local_after_a_default_one` | |
| — | added | `tests/modules/harness/adapters/test_process_lock.py::test_a_zero_or_negative_budget_tries_the_flock_once` | a negative wait tries once, as a zero one |
| — | added | `tests/modules/harness/adapters/test_process_lock.py::test_an_interrupted_wait_closes_the_file_and_frees_both_layers` | a `sleep` that raises leaves neither layer taken |
| — | added | `tests/modules/harness/adapters/test_process_lock.py::test_two_registries_share_one_object_per_file` | the registry is the process's, not the `ProcessLocks` object's |
| — | added | `tests/modules/harness/adapters/test_process_lock.py::test_a_file_where_the_locks_folder_must_be_raises` | |
