# RC.23 tests(runstore): load_run, show_live_lease, find_live_claim, backup, hold_run, held_run, record_row run the real code: design

Card `a5db137d` (milestone M09 Real-code tests, story SD Runstore onto real code). Plan: Story D, Task 23 of
`docs/superpowers/plans/2026-12-09-real-code-tests.md`, and its "The migration recipe". Parent spec:
`docs/superpowers/specs/2026-12-09-real-code-tests-design.md`, called **RCT** below. Neither file is in this checkout's
tree. Read them with `git show f649c345:<path>` (the branch `docs/real-code-tests-spec` points at the same commit).
Blocked by RC.22 (`59279c16`); its commits `cdf755b1`..`343bdc3b` on this branch are the precedent to copy
(`test_adopt_run.py` for a handed-off lease made through the real controller, `test_show_run_checkpoint.py` for a
`refused` row by `newer_store()`, `test_record_subtask.py` for a held write read back).

## 0. The split (read first)

The card names eight files, 364 ids. Explore refused the card as too large for one 30-minute implement step, and the
card's own rule says: "If the card turns out larger, stop and report the split it needs; never finish it by dropping
cases." This spec therefore covers **RC.23a** only:

- **RC.23a (this spec):** `test_load_run.py`, `test_show_live_lease.py`, `test_find_live_claim.py`, `test_backup.py`,
  `test_hold_run.py`, `test_held_run.py`, `test_record_row.py`: 442 lines, 54 ids (as collected on this branch), the
  size of RC.22.
- **RC.23b (a new card, not done here):** `test_recording_reads.py` alone (107 lines, 310 ids built from
  `recordings.driven_reads()`). Over real code each recorded scenario's events must be loaded into
  `DATA/unlit/runs.db` and the projections rebuilt; the only loader (`_load` in
  `tests/modules/runstore/adapters/test_recording_loads.py:68-115`, `DbEvents.insert` plus
  `DbRunStore.rebuild_from_events`) is adapter code an integration test may not import, and no controller command
  rebuilds. RC.23b needs that loader moved into the support module `tests/modules/runstore/recordings.py` (after
  `xarch where` confirms a support module may import adapters) and a real temp folder under `SANDBOX`. It uses
  `FakeStatusReader`, `FakeRunsReader`, `FakeEventsReader`, `FakeLogsReader`, `FakeAttemptFiles` and
  `FakeRepoFolders`, which Tasks 25-27 remove, so it belongs next to them (before Task 28).

`test_recording_reads.py` is not edited by this card; its 310 ids stay as they are, on `helpers.py`. Nothing is
dropped by the split. The commit body and the report name the split so the owner can cut RC.23b.

## 1. Goal

Move the seven files of RC.23a off the old rig (`helpers.controller` over `FakeRunReads`, `FakeRunHolds`,
`FakeBackups`, `FakeRepoFolders`, `FakeClock`, `FakeProcesses`) onto `wired(...)` of
`tests/modules/runstore/application/wired.py`, so every row runs the real `RunstoreController` over the real
`DbRunReads`, `DbRunHolds`, `SqliteBackups` and `LocalRepoFolders`, with real SQLite and real folders in the sandbox.
52 ids are kept; 2 are dropped by name (section 3.1).

## 2. Inherited constraints

- RCT 4.3 (lines 255-279): `FakeRunHolds`, `FakeRunReads` and `FakeBackups` are fakes of own code (SQLite, disk);
  their real implementations are `DbRunHolds`, `DbRunReads` and `SqliteBackups`.
- RCT 4.4 (lines 280-298): `FakeRepoFolders` is a disk fake; the real `LocalRepoFolders` runs.
- RCT 5.3 (lines 364-401): paths are under `SANDBOX` (`DATA`, `REPO` of `tests/fakes/edges.py`); `wired(**given)`
  writes the starting state through the real controller.
- RCT 7 (lines 457-474): a test keeps its path, its function name and its row ids; an id that goes is named under
  `Dropped:` as `fake-only` or `moved to <test id>`; an assertion on an own-code fake becomes an assertion on the
  `Result` or on a real read.
- RCT 8 (lines 476-493): any test over 1 s is fixed or named in the report; suite budget 300 s.
- RCT 3.1 / 4.1 (lines 53-91, 215-228): only the ten edge fakes plus `Mock(spec=Reexec)`; no new `Fake*` class, no fake
  or spec mock of own code, disk or SQLite.
- Plan, Story D interfaces paragraph; the plan's Global Constraints and Review Focus bind this card.
- Card rules: no `#` comments in `tests/`; docstrings state the contract only; no wall clock; `uv run xarch where
  <path>` before creating a file; the three gates green; the profile, `tests/architecture/test_rules.py`,
  `tests/scenario/`, `tests/soak/` are not edited.
- `xarch where` for these files (integration tier): they may import `bootstrap/`, the runstore `controller`,
  `contract/`, `domain/`, `tests/fakes/` and `tests/modules/runstore/`; never runstore `adapters/`.

## 3. Where the code and the plan disagree (the code wins)

1. **A busy write refusal of a row cannot be made fast.** `record_run`, `record_story`, `record_subtask_row` and
   `record_attempt` (`controller.py:358-392`) map only `StoreBusyError` and `NoRunOpenError`; a `StoreSchemaError` from
   `newer_store()` would propagate, so it does not reach the `refused busy` path. A real `StoreBusyError` needs a held
   write lock past `BusyRetry`'s budget over the real clock and sleep (RC.22, section 3.1): well over 1 s. These ids
   are dropped:
   - `test_record_row.py::test_record_row_result[refused busy]`: moved to
     `tests/modules/runstore/adapters/test_db_run_store.py::test_a_job_busy_past_the_budget_raises_store_busy_error`
   - `test_record_row.py::test_record_row_result[refused busy subtask row]`: moved to
     `tests/modules/runstore/adapters/test_db_run_store.py::test_a_job_busy_past_the_budget_raises_store_busy_error`

   (`DbRunHolds.record_run` / `record_subtask_row` call `DbRunStore.record_run` / `record_subtask`, which `submit`
   through the same retry, so the busy production test is where the case lives now.) If the implementer finds a real
   busy write under 1 s without a new fake, the ids are kept instead.
2. **The read and hold `refused busy` rows are a schema refusal, kept under their id.** `load_run`, `show_live_lease`
   and `hold_run` catch `_REFUSED` (`controller.py:143-154`), which includes `StoreSchemaError`. Their `refused busy`
   rows use `newer_store()` and expect `ReadRefused("StoreSchemaError", NEWER_REFUSAL)` /
   `HoldRefused("StoreSchemaError", NEWER_REFUSAL)` (the RC.21 / RC.22 precedent).
3. **`FakeRepoFolders`' `~/repo` -> `/home/me/repo` has no real equivalent and `/nowhere` is outside the sandbox.**
   "Given" spellings become `REPO / ".." / "repo"` (another spelling that locates to `REPO`, as in
   `test_locate_repo.py`); `NOWHERE = SANDBOX / "nowhere"` and
   `NOT_A_FOLDER = f"--repo-dir '{NOWHERE}' is not a directory (resolved to {NOWHERE})"` (as `test_adopt_run.py`).
4. **A lease of another process is made by a second wired program.** `wired()` has no lease keyword and none is
   added. A lease "elsewhere" is made by program A, `wired(host="elsewhere")` (or `"box"`): `hold_run`, then
   `set_lease_holder(pid)`, `hand_off_run`, `release_run`. The lease row stays, its heartbeat at A's clock (`NOW`), and
   no heartbeat thread is left (the `test_adopt_run.py` sequence). Program B, a later `wired(...)` in the same test,
   shares `DATA/unlit/runs.db` and reads it. `acquired_at` is A's `NOW`.
5. **The run row is the full real `Run` dump.** `RunLoaded.run` is `Run.model_dump(mode="json")`, not `{"id": "r1"}`;
   `loaded` asserts selected keys (`id`, `repo_dir`, `status`), not the whole dict.
6. **Rows must be valid run models.** `{"id": "r1"}`, `{"card_id": "s1"}`, `{"n": 1}` do not validate. Rows become
   `RecordedRunSeed("r1").run_row()`, `STORY = {"card_id": "s1", "title": "Story", "level": 0}`,
   `SUBTASK = {"card_id": "c1", "branch": "t/c1", "base_branch": "main"}` and
   `ATTEMPT = {"n": 1, "dispatch": {"harness": "claude", "model": "m", "role": "explore", "cwd": "/w",
   "prompt_path": "/w/p", "result_path": "/w/r"}}`. If `record_attempt` needs the phase recorded first, the test
   records it through `record_phase` in the same hold.
7. **Real tokens.** A token is what the real `hold_run` answers (`FakeIdSource` counts); `release_run`, `hand_off_run`,
   `show_takeover`, `apply_controls` on a token never held raise (`DbRunHolds._held`), so every `test_held_run.py`
   test holds first.
8. **`release_run(failed=...)` is observable only as `Applied()` and the lease gone.** The flag changes only how a busy
   release is logged (`live_control.py:132-150`).
9. **The backup's unhandled error is real.** `RUNS_DB` holding bytes that are not a database makes
   `copy_database` raise `sqlite3.DatabaseError` (`file is not a database`), not `OperationalError("disk I/O error")`.
   The test keeps its name and asserts the real class and text.
10. **The backup's paths and sizes are real.** Paths are under `SANDBOX`; the default target is
    `DATA / "unlit" / "backups" / "unlit-20260101T000000Z.db"` (`NOW` of `edges.py`, `store_layout.py:48-53`);
    `size_bytes` equals the copy's `stat().st_size`. The relative target `rel/copy.db` resolves against the working
    folder, so the test runs with `monkeypatch.chdir(SANDBOX)`.
11. **`FakeRunReads`, `FakeRunHolds` and `FakeBackups` keep one user: `helpers.py`.** Its `controller()` defaults to
    them, and its remaining callers (`test_events`, `test_logs`, `test_request_control`, `test_runs`, `test_status`,
    `test_watch`, `test_recording_reads`) need a `RunstoreController`, whose constructor requires a holds, a reads and
    a backup service. Replacing the default needs a new mock of own code or an adapter import in the integration
    tier, both forbidden. The three fakes, their `LEGACY_RUNSTORE` entries and `helpers.py` stay until Task 28, which
    deletes them by plan. No caller in this card passes `holds=`, `reads=` or `backups=` any more.

The commit message and the report name each of these.

## 4. Observable behaviour, per file

All seven files import `wired`, `controller`, `RecordedRunSeed`, `newer_store`, `NEWER_REFUSAL`, `RUNS_DB` (as needed)
from `tests.modules.runstore.application.wired` and `NOW`, `REPO`, `SANDBOX`, `DATA`, `HERE` from `tests.fakes.edges`,
never from `helpers`, and no longer import `FakeRunReads`, `FakeRunHolds`, `FakeBackups`, `FakeRepoFolders`,
`FakeClock`, `FakeProcesses`, `LeaseRow`, `BackupCopy`, `StoreBusyError`, `LeaseHeldError`, `ClaimHeldError` or
`NoRunOpenError`. The sandbox is emptied before each test by the autouse fixture in `conftest.py`.

Shared names (each file defines what it uses; no new shared module):

- `LOCATED = REPO / ".." / "repo"`, `NOWHERE`, `NOT_A_FOLDER` (section 3.3).
- `elsewhere(run_id, claims=(), host="elsewhere", pid=77, now=NOW, alive=None)`: program A holds `HoldRun(REPO,
  run_id, claims)` (asserted `RunHeld`), sets the holder `pid`, hands off and releases (each asserted `Applied()`).
- "Held" means: `hold_run(HoldRun(REPO, "r1"))` answers `RunHeld` (asserted at setup), the step runs, and
  `release_run(ReleaseRun(token))` runs in `finally`.
- `NO_RUN` is the unchanged text `this process holds no run to record into: a run's records are written by the process
  that runs it`.

### 4.1 `test_load_run.py` (5 ids, all kept)

| Id | Given | When | Then |
|---|---|---|---|
| `loaded` | `RecordedRunSeed("r1")` | `LoadRun(LOCATED, "r1")` | `RunLoaded` whose run has `id` `r1`, `repo_dir` `str(REPO)`, `status` `started` |
| `none` | nothing recorded | `LoadRun(LOCATED, "r1")` | `RunLoaded(None)` |
| `refused busy` | `newer_store()` after wiring | `LoadRun(LOCATED, "r1")` | `ReadRefused("StoreSchemaError", NEWER_REFUSAL)` |
| `refused no folder` | nothing | `LoadRun(NOWHERE, "r1")` | `ReadRefused("RepoDirError", NOT_A_FOLDER)` |
| `test_the_run_is_loaded_from_the_located_repository` | `r1` in `REPO`, `r2` in `OTHER = SANDBOX / "other"` | `LoadRun(LOCATED, "r1")`, `LoadRun(LOCATED, "r2")` | `r1`'s run; `RunLoaded(None)` for `r2` (another project's run is not read) |

### 4.2 `test_show_live_lease.py` (5 ids, all kept)

`WHEN = ShowLiveLease(LOCATED, "r9")`.

| Id | Given | Then |
|---|---|---|
| `live` | `elsewhere("r9")`; B `wired()` | `LeaseShown(HolderEntry("r9", 77, "elsewhere", NOW))` |
| `none` | nothing held | `LeaseShown(None)` |
| `refused busy` | `newer_store()` after wiring | `ReadRefused("StoreSchemaError", NEWER_REFUSAL)` |
| `refused` | `ShowLiveLease(NOWHERE, "r9")` | `ReadRefused("RepoDirError", NOT_A_FOLDER)` |
| `test_liveness_is_judged_at_the_clocks_now_on_this_host` | see below | see below |

The liveness test: with `elsewhere("r9")`, B at `NOW + 30 s` shows the lease and B at `NOW + 5 min` answers
`LeaseShown(None)` (`LEASE_STALE_SECONDS` 30, exactly 30 is live, `lease_row.py:24-33`). With a lease of this host
(`elsewhere("r9", host=HERE, pid=4242, alive={4242: True, os.getpid(): True})`), B `wired(alive={4242: True,
os.getpid(): True})` shows it and B `wired(alive={4242: False, os.getpid(): True})` answers `LeaseShown(None)`.

### 4.3 `test_find_live_claim.py` (4 ids, all kept)

| Id | Given | When | Then |
|---|---|---|---|
| `found` | `elsewhere("r9", ("card:c1",))`; B `wired()` | `FindLiveClaim(LOCATED, ("card:c1",), None)` | `ClaimFound(ClaimEntry("card:c1", HolderEntry("r9", 77, "elsewhere", NOW)))` |
| `none` | nothing held | `FindLiveClaim(LOCATED, ("card:c1",), "r1")` | `ClaimFound(None)` |
| `refused` | nothing | `FindLiveClaim(NOWHERE, ("card:c1",), None)` | `ReadRefused("RepoDirError", NOT_A_FOLDER)` |
| `test_liveness_is_judged_at_the_clocks_now_on_this_host` | `elsewhere("r9", ("card:c1",))` | B fresh with `excluding="r9"`; B at `NOW + 5 min`; B fresh with key `card:c2` | `ClaimFound(None)` each, while B fresh with `excluding="r1"` and `card:c1` answers the `found` entry |

### 4.4 `test_backup.py` (6 ids, all kept)

Every row runs with `monkeypatch.chdir(SANDBOX)`. `w.fakes.clock.reads` is read before and after `backup`: the
difference is 1 for every row (the clock is read once, whether or not a target is given). The `calls` column
(`FakeBackups.calls`) goes; the target given is proven by where the copy lands.

| Id | Given | When | Then |
|---|---|---|---|
| `taken-explicit` | `RecordedRunSeed("r1")`, `SANDBOX / "rel"` made | `TakeBackup(Path("rel/copy.db"))` | `BackupTaken({"path": str(SANDBOX / "rel" / "copy.db"), "size_bytes": <its st_size>})`, the file a SQLite database holding run `r1` (read with `sqlite3`, or its size > 0 at least) |
| `taken-default` | `RecordedRunSeed("r1")` | `TakeBackup(None)` | `BackupTaken` at `DATA / "unlit" / "backups" / "unlit-20260101T000000Z.db"` with its `st_size` |
| `refused-no-database` | nothing recorded (no `runs.db`) | `TakeBackup(None)` | `BackupRefused("BackupRefusedError", str(BackupRefusedError("no_database", RUNS_DB)))` |
| `refused-target-exists` | `r1`; `SANDBOX / "copy.db"` touched | `TakeBackup(SANDBOX / "copy.db")` | `BackupRefused` of `target_exists` at that path; the file is still empty |
| `refused-no-target-dir` | `r1` | `TakeBackup(SANDBOX / "missing" / "copy.db")` | `BackupRefused` of `no_target_dir` at that path; `SANDBOX / "missing"` still does not exist |
| `test_an_error_the_controller_does_not_handle_propagates` | `UNLIT` made, `RUNS_DB` written with `b"not a database" * 100` | `TakeBackup(SANDBOX / "copy.db")` | raises `sqlite3.DatabaseError` matching `not a database`; no `copy.db` is left |

If `wired()` itself makes `runs.db` before any write, `refused-no-database` deletes it after wiring; the implementer
checks which and says so.

### 4.5 `test_hold_run.py` (7 ids, all kept)

| Id | Given | When | Then |
|---|---|---|---|
| `held` | `RecordedRunSeed("r1")` | `HoldRun(LOCATED, "r1", ("card:c1",))` | `RunHeld` with a non-empty token (released in `finally`) |
| `lease held` | `elsewhere("r1", host="box", pid=41)`; B `wired()` | `HoldRun(LOCATED, "r1")` | `LeaseHeld(HolderEntry("r1", 41, "box", NOW))` |
| `claim held` | `elsewhere("r1", ("card:c1",), host="box", pid=41)`; B | `HoldRun(LOCATED, "r2", ("card:c1",))` | `ClaimHeld(ClaimEntry("card:c1", HolderEntry("r1", 41, "box", NOW)))` |
| `refused busy` | `newer_store()` after wiring | `HoldRun(LOCATED, "r1")` | `HoldRefused("StoreSchemaError", NEWER_REFUSAL)` |
| `refused no folder` | nothing | `HoldRun(NOWHERE, "r1")` | `HoldRefused("RepoDirError", NOT_A_FOLDER)` |
| `test_a_hold_is_taken_in_the_located_repository_with_its_claims_in_order` | B holds `HoldRun(LOCATED, "r1", ("card:c1", "branch:b"))`, hands off | another program C `find_live_claim(FindLiveClaim(REPO, (k,), None))` for each key, and `show_live_lease(ShowLiveLease(REPO, "r1"))` | each key is claimed by `r1`; the lease is shown in `REPO` (located) |
| `test_a_repository_that_is_no_folder_takes_nothing` | `hold_run(HoldRun(NOWHERE, "r1", ("card:c1",)))` refused | then `hold_run(HoldRun(REPO, "r1", ("card:c1",)))` | the second hold answers `RunHeld` (nothing was taken), and `find_live_claim` / `show_live_lease` before it answer `None` |

"In order": the order a hold takes its claims in is not observable through a real read (`DbLeases.claim_conflicts`
walks the keys in the order they are *asked*, and `held_claims` reads in key order), so a `find_live_claim` over
several keys proves only the asked order. The order given to `hold_run` is proven by its refusal instead: the port
(`ports/run_holds.py`, `hold`) answers `ClaimHeldError` "for the first key, in the order given, another run's live
lease holds". The test therefore also has program A (`elsewhere("r9", ("card:c2", "branch:c"))`, keys distinct from
the first part's so the handed-off `r1` lease does not interfere) and asserts that B's
`hold_run(HoldRun(LOCATED, "r2", ("card:c2", "branch:c")))` answers `ClaimHeld` naming `card:c2` and
`hold_run(HoldRun(LOCATED, "r2", ("branch:c", "card:c2")))` answers `ClaimHeld` naming `branch:c`, each with
`HolderEntry("r9", 77, "elsewhere", NOW)` (nothing is taken by a refused hold, so the second ask meets the same state).
No new id is added: both parts stay in `test_a_hold_is_taken_in_the_located_repository_with_its_claims_in_order`.

### 4.6 `test_held_run.py` (8 ids, all kept)

| Id | Given / When | Then |
|---|---|---|
| `test_release_run_releases_the_hold_as_asked` | held with `("card:c1",)`; `release_run(ReleaseRun(token, failed=True))` | `Applied()`; `show_live_lease` and `find_live_claim` answer `None`; a new hold of `r1` answers `RunHeld` |
| `test_hand_off_run_hands_the_hold_off` | held; `hand_off_run(HandOffRun(token))`, then `release_run` | `Applied()`; the lease is still shown live after the release |
| `test_show_takeover_result[free]` | `hold_run` on a free `r1` | `show_takeover(ShowTakeover(token)) == TakeoverShown(None)` |
| `test_show_takeover_result[displaced]` | `elsewhere("r1", host="box", pid=41)`; B `wired(now=NOW + 31 s)` holds `r1` (the stale lease is taken over) | `TakeoverShown(HolderEntry("r1", 41, "box", NOW))` |
| `test_set_lease_holder_names_the_pid_in_the_located_repository` | `wired(alive={4242: True, os.getpid(): True})`; held, handed off; `set_lease_holder(SetLeaseHolder(LOCATED, "r1", token, 4242))` | `Applied()`; `show_live_lease(ShowLiveLease(REPO, "r1"))` gives `HolderEntry("r1", 4242, HERE, NOW)` |
| `test_release_handed_off_releases_in_the_located_repository` | held with `("card:c1",)`, handed off, released; `release_handed_off(ReleaseHandedOff(LOCATED, "r1", token))` | `Applied()`; lease and claim gone (`None` for both reads) |
| `test_apply_controls_answers_the_works_value` | held; `apply_controls(ApplyControls(token, work, StopSignal()))`, `work` answers 7 | `ControlsApplied(7)` |
| `test_apply_controls_async_answers_the_works_value` | held; `asyncio.run(apply_controls_async(ApplyControlsAsync(token, work(), StopSignal())))`, `work` answers 8 | `ControlsApplied(8)` |

The two `apply_controls` tests run real `LiveControl`; recipe step 8 names them if either is over 1 s.

### 4.7 `test_record_row.py` (19 ids, 17 kept, 2 dropped)

Given `RecordedRunSeed("r1")`. Rows per section 3.6. `QUEUE = EnqueueComment("r1", "k1", "c1", NOW, "hello")`,
`POSTED = MarkCommentPosted("k1", "cm-1", NOW)`.

`test_record_row_result`:

| Id | Held | Then |
|---|---|---|
| `recorded run` / `recorded story` / `recorded subtask row` / `recorded attempt` / `recorded comment` / `recorded posted` | yes (for `posted`, `QUEUE` enqueued first in the same hold; for `subtask row` and `attempt`, the story `s1` first, and the subtask `c1` for `attempt`) | `Recorded()` |
| `refused no run`, `refused no run story`, `refused no run attempt`, `refused no run comment`, `refused no run posted` | no | `RecordRefused("NoRunOpenError", NO_RUN)` |
| `refused busy`, `refused busy subtask row` | | dropped (section 3.1) |

`test_each_row_is_written_as_given` (6 ids, all kept), held, the write then a real read back:

| Id | Read back | Then |
|---|---|---|
| `run` | `load_run(LoadRun(REPO, "r1"))` | the run's `id`, `repo_dir`, `status` are the row's (record `run_row()` with status `escalated` to differ from the seed) |
| `story` | `read_recorded_run(ReadRecordedRun("r1"))` | a story `s1` with title `Story`, level 0 |
| `subtask row` | same | story `s1` has subtask `c1` with branch `t/c1`, base branch `main` |
| `attempt` | same | subtask `c1`'s phase `explore` has attempt `n` 1 with the dispatch's role `explore`; the phase `explore` is recorded through `record_phase` before the attempt whenever the write or the replay needs it (the implementer checks which and says so) |
| `comment` | `pending_comments(PendingComments("r1", ("c1",)))` | `CommentsPending((QueuedEntry("r1", "c1", "k1", "hello", 0),))` |
| `posted` | same, after `QUEUE` then `POSTED` | `CommentsPending(())` |

## 5. Tests

All rows above are integration tier: the real `RunstoreController` from `wired_app` over real `DbRunReads` /
`DbRunHolds` / `SqliteBackups` / `LocalRepoFolders` and a real `runs.db` in the sandbox; the only fakes are the edges
`wired` builds (`FakeClock`, `FakeIdSource`, `FakeProcesses` among them). No unit or acceptance test is added.

Recipe step 4: in each file flip the `then` of one row per `Result` variant (`RunLoaded` id to another, `LeaseShown`
to `None`, `ClaimFound` to `None`, `BackupTaken` size to `0`, `RunHeld` to `LeaseHeld`, `ClaimHeld` to `LeaseHeld`,
`Recorded()` to `RecordRefused`, a `QueuedEntry` attempts 0 to 1, a `match` to other text, a liveness `None` to the
shown entry), run it, see it fail on the real outcome the id names, and put it back.

Recipe step 8: `uv run pytest -q --durations=10` over the seven files (a held row is about 0.3 s; any row over 1 s is
named in the report); `uv run pytest --collect-only -q` before and after over the seven files: the diff is exactly the
two ids of section 3.1; `uv run pytest -q tests/architecture`.

## 6. Error paths

- A seed the store refuses fails `wired` with `AssertionError` naming the seed.
- A setup step (`elsewhere`'s hold, holder, hand-off, release; an enqueue; a story or subtask write before the row
  under test) that does not answer its success variant fails the test at that step with the result shown, never later
  at the `then`.
- A `refused` / `no run` / `None` row must reach its path for real: a row whose setup accidentally holds, or skips
  `newer_store()`, or leaves the lease fresh, answers the success variant, which step 4 catches.
- A held row releases its hold in `finally`, so a failing row leaves no open hold or heartbeat thread for the next test
  (the sandbox fixture also empties the store).
- A second `wired(...)` in one test shares `runs.db` with the first; neither resets it. A test never relies on a
  second `wired` starting from an empty store.

## 7. Out of scope

- `test_recording_reads.py` (RC.23b, section 0) and the other batches of Story D (Tasks 24-28): they stay on
  `helpers.py`.
- Deleting `FakeRunReads`, `FakeRunHolds`, `FakeBackups`, `FakeRepoFolders`, `helpers.py`, or their
  `LEGACY_RUNSTORE` entries (section 3.11; Task 28). Step 7's `grep -rlw` must show `helpers.py`, the fake's own file
  and `tests/architecture/test_fakes_are_edges.py` as the only names left; the report says so.
- Making `BusyRetry` run on the edge clock and sleeper (reported in RC.22, not done here).
- `wired.py` gains no keyword; `tests/fakes/` is not edited.
- Any change of `unlit/` behaviour, unless a real-code row shows an obvious bug (then fixed with a test and written up
  in `docs/project/engine-deviations.md`).

## 8. Test map

`docs/project/engine-test-map/test_cli_backup.md:29-32` names `I::test_backup` rows `taken-explicit`, `taken-default`,
`refused-target-exists`, `refused-no-database`: all kept, so no row changes. Any other row naming these seven files
names a function that is kept. `tests/architecture/test_map_rows_name_real_tests.py` proves it; a row that names a
dropped id (`refused busy`, `refused busy subtask row` of `test_record_row.py`) is updated in this card, if one exists
(`grep -rn "record_row" docs/project/engine-test-map/`).

## 9. Commit

One commit, as the precedent: `tests(runstore): seven runstore use cases run the real code`, a body naming the seven
use cases, the split of section 0 (RC.23b: `test_recording_reads.py` needs its own card next to Tasks 25-27), the
code-wins list of section 3, and

```
Dropped: test_record_row.py::test_record_row_result[refused busy]: moved to tests/modules/runstore/adapters/test_db_run_store.py::test_a_job_busy_past_the_budget_raises_store_busy_error
Dropped: test_record_row.py::test_record_row_result[refused busy subtask row]: moved to tests/modules/runstore/adapters/test_db_run_store.py::test_a_job_busy_past_the_budget_raises_store_busy_error
```

then the `Co-Authored-By` and `Plan-Hash` trailers of the earlier card commits.


---

# RC.23a runstore: seven use cases run the real code — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Move `test_load_run.py`, `test_show_live_lease.py`, `test_find_live_claim.py`, `test_backup.py`, `test_hold_run.py`, `test_held_run.py` and `test_record_row.py` off `helpers.controller` and its fakes onto `wired` / `wired.controller`, so every row runs the real `RunstoreController` over real SQLite and real folders in the sandbox; 52 ids kept, the 2 `refused busy` ids of `test_record_row.py` dropped by name.

**Architecture:** Each test file is rewritten whole. Starting runs are `RecordedRunSeed`s passed to `controller(runs=...)`; a lease of another process is made by a first wired program (`elsewhere(...)`: hold, set holder, hand off, release) and read or contested by a second wired program over the same `runs.db`. Holds are released in `finally`; write rows also read back what was written through the real controller. Store refusals use `newer_store()` (`StoreSchemaError`). `test_recording_reads.py` is not touched (RC.23b, spec section 0).

**Tech Stack:** Python 3, pytest, SQLite through `unlit`'s real runstore, `uv run` for every tool.

**Spec:** `docs/superpowers/specs/rc-23-tests-runstore-a5db137d.md` (prepended above, verbatim). Parent docs, not in this tree: `git show f649c345:docs/superpowers/plans/2026-12-09-real-code-tests.md` and `git show f649c345:docs/superpowers/specs/2026-12-09-real-code-tests-design.md`.

## Global Constraints

- No `#` comments in `tests/` (tool directives `# noqa`, `# type: ignore`, `# pragma:` stay). The new files carry none.
- Docstrings state the contract only; the module docstrings of the seven files are kept word for word.
- Each test keeps its path, its function name and its row ids; the only ids that go are the two of spec 3.1.
- Only the ten edge fakes plus `Mock(spec=Reexec)` (all built by `wired`); no new `Fake*` class, no fake or spec mock of own code, disk or SQLite; `wired.py` gains no keyword; `tests/fakes/` is not edited.
- The seven files import from `tests.modules.runstore.application.wired` and `tests.fakes.edges`, never from `helpers`, and never import runstore `adapters/`.
- No wall clock in a test; no row over 1 s; suite budget 300 s.
- The profile, `tests/architecture/test_rules.py`, `tests/scenario/`, `tests/soak/`, `helpers.py`, `FakeRunReads`, `FakeRunHolds`, `FakeBackups`, `FakeRepoFolders` and `LEGACY_RUNSTORE` of `tests/architecture/test_fakes_are_edges.py` are not edited (spec 3.11, 7).
- `xarch` scenario-coverage rule: a parametrized `*_result` test (and `test_backup`) has a `then` column whose value is written as a call of a `Result` variant (a module constant such as `FOUND` is refused), and no `if` in the test body; branching goes in a helper, extra checks in another column.
- Gates, all green at the end: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`.
- One commit for the whole card (spec 9), with the `Dropped:` lines, `Co-Authored-By` and `Plan-Hash` trailers.
- Never `pkill`/`killall`; stop a stuck test with `timeout`.

## Review Focus

1. **Two programs hand out the same token.** Every wired program's `FakeIdSource` counts from 1, so a lease program A hands off carries the very token program B's first hold gets, and B then takes the lease as its own (`take_lease` only refuses a live lease under *another* token): `lease held` answered `RunHeld` while planning. A person expects another process's live lease to refuse the hold. Pinned: `elsewhere` spends `SPENT_IDS = 1000` ids of program A before it holds, and `test_hold_run_result[lease held]` / `[claim held]` (Task 2) prove the refusal; the flip of Task 2 Step 7 proves the `held` row would see it.
2. **A hold probes the pid of every lease it meets, another host's included.** `Lease.__enter__` (`live_control.py:99`) computes `pid_alive=self._processes.alive(row.pid)` before `is_live` looks at the host, while the reads (`repo_read_service.py:39`) ask only for a row of this host. `FakeProcesses` raises `KeyError` for an unknown pid, so every program B that *holds* against a lease of `box`/`elsewhere` is wired with `alive={41: True, os.getpid(): True}` against `box`, or the same with pid 77 against `elsewhere` (Task 2). The answer is ignored for another host, so this is not a behaviour bug; the report names it.
3. **An attempt written before its phase poisons the run.** `record_attempt` answers `Recorded()` with no phase `explore` recorded, and `read_recorded_run` then answers `RecordedUnreadable("JournalError: journal line 6 names phase 'explore', which no earlier line created")`. The spec's "implementer checks which" is answered: the write does not need the phase, the replay does. `test_record_row.py` records `PHASE` before every attempt (Task 3); the report names the gap (no write-side guard) as a candidate deviation for the owner, not fixed here (spec 7: not an obvious one-line fix, it changes what a write accepts).
4. **A held row that fails mid-way leaves a live lease.** Every held path goes through a helper whose `release_run` is in `finally`, and `elsewhere` releases after handing off; the autouse `conftest.py` sandbox reset empties the store. Pinned by every held row of Tasks 1-3 running one after another in one process: a leaked lease makes the next row's setup assert fail.
5. **A refused row that writes anyway.** `test_a_repository_that_is_no_folder_takes_nothing` reads the claim and the lease after the refusal (`None`, `None`) and then holds the same run and claim (`RunHeld`); `test_backup`'s `left` column proves `refused-target-exists` leaves the file empty, `refused-no-target-dir` makes no folder and `refused-no-database` makes no `runs.db`; the unhandled error leaves no `copy.db`.

## Facts the engineer needs (all checked against the real code while planning)

- `wired.controller(runs=[RecordedRunSeed(...)])` records each seed under a hold it releases; after it returns nobody holds the run. A second `wired(...)` / `controller(...)` in one test opens the same `DATA/unlit/runs.db`; neither resets it.
- `wired()` writes no `runs.db` until something writes: `refused-no-database` needs no delete.
- A lease handed off and released keeps its row and claims, heartbeat at the holding program's clock, with no heartbeat thread left (`hand_off` stops it).
- `set_lease_holder` writes the *calling program's* host with the given pid: `elsewhere(host="box", pid=41)` makes a lease `("r1", 41, "box", NOW)`.
- Liveness: a heartbeat more than 30 s old is dead (exactly 30 s is live); a row of another host is live while fresh; a row of this host is live while `alive[pid]`.
- `LoadRun`'s answer is `Run.model_dump(mode="json")`: `repo_dir` is `str(REPO)` for `LOCATED = REPO / ".." / "repo"`; a run of another project (`SANDBOX / "other"`) answers `RunLoaded(None)`.
- The backup default target at `NOW` is `DATA / "unlit" / "backups" / "unlit-20260101T000000Z.db"`; the copy's `runs` table holds the seeded `r1`; `RUNS_DB` holding `b"not a database" * 100` makes `backup` raise `sqlite3.DatabaseError: file is not a database` and leaves no copy; the clock is read exactly once per `backup` call, refused or not.
- `RecordedRunSeed("r1", status="escalated").run_row()` is a valid `RecordRun` row; `{"card_id": "s1", "title": "Story", "level": 0}`, `{"card_id": "c1", "branch": "t/c1", "base_branch": "main"}` and the `ATTEMPT` dict with a full `dispatch` validate.
- `NO_RUN` text is `this process holds no run to record into: a run's records are written by the process that runs it`.
- Collected before this card: 16061 tests. After: 16059, the diff being exactly the two `refused busy` ids of `test_record_row.py`.
- Planning ran all seven files against the real code: 52 passed in about 12 s, slowest row 0.55 s (`test_each_row_is_written_as_given[attempt]`), ruff clean, no `xarch` violation.

## File Structure

All in `tests/modules/runstore/application/`, each rewritten whole, no file created or deleted:

| File | Responsibility | Task |
|---|---|---|
| `test_load_run.py` | load a run of the located repository (read) | 1 |
| `test_show_live_lease.py` | show a run's live lease (read) | 1 |
| `test_find_live_claim.py` | find another run's live claim (read) | 1 |
| `test_hold_run.py` | take a hold: held, lease held, claim held, refused | 2 |
| `test_held_run.py` | release, hand off, takeover, holder, release handed off, controls | 2 |
| `test_backup.py` | copy `runs.db` | 3 |
| `test_record_row.py` | write run, story, subtask row, attempt, comment, posted under a hold | 3 |

Each file that needs a lease of another process defines its own `elsewhere(...)` (spec 4: no new shared module).

---

### Task 1: The three readers run the real code

**Files:**
- Modify (replace whole): `tests/modules/runstore/application/test_load_run.py`, `tests/modules/runstore/application/test_show_live_lease.py`, `tests/modules/runstore/application/test_find_live_claim.py`

**Interfaces:**
- Consumes: `tests.modules.runstore.application.wired`: `wired(runs=(), now=NOW, alive=None, host=HERE, ...) -> Wired` (fields `runstore`, `app`, `fakes`; `fakes.ids.new()` and `fakes.clock.reads`), `controller(**given) -> RunstoreController`, `RecordedRunSeed(id, repository=REPO, status="started", ...)`, `newer_store() -> None`, `NEWER_REFUSAL: str`; `tests.fakes.edges`: `HERE`, `NOW`, `REPO`, `SANDBOX`.
- Produces: nothing other tasks use. Each file defines its own private helpers and, where needed, `elsewhere(run_id, claims=(), host="elsewhere", pid=77, now=NOW, alive=None) -> None` and `SPENT_IDS = 1000`.

- [ ] **Step 0: Baseline**

Run: `timeout 300 uv run pytest --collect-only -q 2>/dev/null > /tmp/rc23-before.txt; tail -1 /tmp/rc23-before.txt`
Expected: `16061 tests collected ...`


- [ ] **Step 1: Replace `tests/modules/runstore/application/test_load_run.py` whole with this content**

```python
"""Use case: load a run of a repository's project."""
import pytest

from tests.fakes.edges import REPO, SANDBOX
from tests.modules.runstore.application.wired import NEWER_REFUSAL, RecordedRunSeed, controller, newer_store
from unlit.modules.runstore.contract import LoadRun, ReadRefused, RunLoaded

LOCATED = REPO / ".." / "repo"
OTHER = SANDBOX / "other"
NOWHERE = SANDBOX / "nowhere"
NOT_A_FOLDER = f"--repo-dir '{NOWHERE}' is not a directory (resolved to {NOWHERE})"
KEYS = ("id", "repo_dir", "status")


def _loaded(result):
    assert isinstance(result, RunLoaded) and result.run is not None, result
    return {key: result.run[key] for key in KEYS}


def _runstore(runs, newer):
    runstore = controller(runs=runs)
    if newer:
        newer_store()
    return runstore


def _load(given, when):
    result = _runstore(*given).load_run(when)
    if isinstance(result, RunLoaded) and result.run is not None:
        return RunLoaded(_loaded(result))
    return result


@pytest.mark.parametrize("given, when, then", [
    pytest.param(
        ((RecordedRunSeed("r1"),), False),
        LoadRun(LOCATED, "r1"),
        RunLoaded({"id": "r1", "repo_dir": str(REPO), "status": "started"}),
        id="loaded",
    ),
    pytest.param(((), False), LoadRun(LOCATED, "r1"), RunLoaded(None), id="none"),
    pytest.param(((), True), LoadRun(LOCATED, "r1"), ReadRefused("StoreSchemaError", NEWER_REFUSAL), id="refused busy"),
    pytest.param(
        ((), False), LoadRun(NOWHERE, "r1"), ReadRefused("RepoDirError", NOT_A_FOLDER), id="refused no folder",
    ),
])
def test_load_run_result(given, when, then):
    assert _load(given, when) == then


def test_the_run_is_loaded_from_the_located_repository() -> None:
    runstore = controller(runs=[RecordedRunSeed("r1"), RecordedRunSeed("r2", repository=OTHER)])
    loaded = _loaded(runstore.load_run(LoadRun(LOCATED, "r1")))
    assert (loaded, runstore.load_run(LoadRun(LOCATED, "r2"))) == (
        {"id": "r1", "repo_dir": str(REPO), "status": "started"},
        RunLoaded(None),
    )
```

- [ ] **Step 2: Run the file and see every row pass on the real code**

Run: `timeout 300 uv run pytest -q tests/modules/runstore/application/test_load_run.py --durations=5`
Expected: all pass (5 passed), no row over 1 s.

- [ ] **Step 3: RED by a flip (recipe step 4): the `loaded` row's run id `r1` -> `r2`**

In `tests/modules/runstore/application/test_load_run.py` change

```python
RunLoaded({"id": "r1", "repo_dir": str(REPO), "status": "started"}),
```

to

```python
RunLoaded({"id": "r2", "repo_dir": str(REPO), "status": "started"}),
```

Run: `timeout 300 uv run pytest -q tests/modules/runstore/application/test_load_run.py`
Expected: FAIL; `test_load_run_result[loaded]` fails showing the real run's `'id': 'r1'`.

- [ ] **Step 4: Put the flip back and see the file green again**

Restore the exact text of Step 3's first block. Run: `timeout 300 uv run pytest -q tests/modules/runstore/application/test_load_run.py`
Expected: all pass; `git diff tests/modules/runstore/application/test_load_run.py` shows nothing of the flip.

- [ ] **Step 5: Replace `tests/modules/runstore/application/test_show_live_lease.py` whole with this content**

```python
"""Use case: show a run's lease while it is live."""
import os
from datetime import timedelta

import pytest

from tests.fakes.edges import HERE, NOW, REPO, SANDBOX
from tests.modules.runstore.application.wired import NEWER_REFUSAL, controller, newer_store, wired
from unlit.modules.runstore.contract import (
    Applied,
    HandOffRun,
    HolderEntry,
    HoldRun,
    LeaseShown,
    ReadRefused,
    ReleaseRun,
    RunHeld,
    SetLeaseHolder,
    ShowLiveLease,
)

LOCATED = REPO / ".." / "repo"
NOWHERE = SANDBOX / "nowhere"
NOT_A_FOLDER = f"--repo-dir '{NOWHERE}' is not a directory (resolved to {NOWHERE})"
WHEN = ShowLiveLease(LOCATED, "r9")
LIVE = LeaseShown(HolderEntry("r9", 77, "elsewhere", NOW))

SPENT_IDS = 1000


def elsewhere(run_id, claims=(), host="elsewhere", pid=77, now=NOW, alive=None):
    program = wired(host=host, now=now, alive=alive)
    for _ in range(SPENT_IDS):
        program.fakes.ids.new()
    runstore = program.runstore
    hold = runstore.hold_run(HoldRun(REPO, run_id, claims))
    assert isinstance(hold, RunHeld), hold
    assert runstore.set_lease_holder(SetLeaseHolder(REPO, run_id, hold.token, pid)) == Applied()
    assert runstore.hand_off_run(HandOffRun(hold.token)) == Applied()
    assert runstore.release_run(ReleaseRun(hold.token)) == Applied()


def _runstore(held, newer):
    if held:
        elsewhere("r9")
    runstore = controller()
    if newer:
        newer_store()
    return runstore


@pytest.mark.parametrize("given, when, then", [
    pytest.param((True, False), WHEN, LeaseShown(HolderEntry("r9", 77, "elsewhere", NOW)), id="live"),
    pytest.param((False, False), WHEN, LeaseShown(None), id="none"),
    pytest.param((False, True), WHEN, ReadRefused("StoreSchemaError", NEWER_REFUSAL), id="refused busy"),
    pytest.param(
        (False, False), ShowLiveLease(NOWHERE, "r9"), ReadRefused("RepoDirError", NOT_A_FOLDER), id="refused",
    ),
])
def test_show_live_lease_result(given, when, then):
    assert _runstore(*given).show_live_lease(when) == then


def test_liveness_is_judged_at_the_clocks_now_on_this_host() -> None:
    elsewhere("r9")
    fresh = controller(now=NOW + timedelta(seconds=30)).show_live_lease(WHEN)
    stale = controller(now=NOW + timedelta(minutes=5)).show_live_lease(WHEN)
    alive = {4242: True, os.getpid(): True}
    elsewhere("r8", host=HERE, pid=4242, alive=alive)
    here = ShowLiveLease(LOCATED, "r8")
    running = controller(alive=alive).show_live_lease(here)
    gone = controller(alive={4242: False, os.getpid(): True}).show_live_lease(here)
    assert (fresh, stale, running, gone) == (
        LIVE,
        LeaseShown(None),
        LeaseShown(HolderEntry("r8", 4242, HERE, NOW)),
        LeaseShown(None),
    )
```

- [ ] **Step 6: Run the file and see every row pass on the real code**

Run: `timeout 300 uv run pytest -q tests/modules/runstore/application/test_show_live_lease.py --durations=5`
Expected: all pass (5 passed), no row over 1 s.

- [ ] **Step 7: RED by a flip (recipe step 4): the `live` row's `LeaseShown` -> `None`**

In `tests/modules/runstore/application/test_show_live_lease.py` change

```python
pytest.param((True, False), WHEN, LeaseShown(HolderEntry("r9", 77, "elsewhere", NOW)), id="live"),
```

to

```python
pytest.param((True, False), WHEN, LeaseShown(None), id="live"),
```

Run: `timeout 300 uv run pytest -q tests/modules/runstore/application/test_show_live_lease.py`
Expected: FAIL; `test_show_live_lease_result[live]` fails showing the real `HolderEntry(run_id='r9', pid=77, host='elsewhere', ...)`.

- [ ] **Step 8: Put the flip back and see the file green again**

Restore the exact text of Step 7's first block. Run: `timeout 300 uv run pytest -q tests/modules/runstore/application/test_show_live_lease.py`
Expected: all pass; `git diff tests/modules/runstore/application/test_show_live_lease.py` shows nothing of the flip.

- [ ] **Step 9: RED by a flip (recipe step 4): the stale liveness answer `None` -> the shown entry**

In `tests/modules/runstore/application/test_show_live_lease.py` change

```python
        LIVE,
        LeaseShown(None),

```

to

```python
        LIVE,
        LIVE,

```

Run: `timeout 300 uv run pytest -q tests/modules/runstore/application/test_show_live_lease.py`
Expected: FAIL; `test_liveness_is_judged_at_the_clocks_now_on_this_host` fails: the real answer at `NOW + 5 min` is `LeaseShown(holder=None)`.

- [ ] **Step 10: Put the flip back and see the file green again**

Restore the exact text of Step 9's first block. Run: `timeout 300 uv run pytest -q tests/modules/runstore/application/test_show_live_lease.py`
Expected: all pass; `git diff tests/modules/runstore/application/test_show_live_lease.py` shows nothing of the flip.

- [ ] **Step 11: Replace `tests/modules/runstore/application/test_find_live_claim.py` whole with this content**

```python
"""Use case: find the first key another run's live lease holds."""
from datetime import timedelta

import pytest

from tests.fakes.edges import NOW, REPO, SANDBOX
from tests.modules.runstore.application.wired import controller, wired
from unlit.modules.runstore.contract import (
    Applied,
    ClaimEntry,
    ClaimFound,
    FindLiveClaim,
    HandOffRun,
    HolderEntry,
    HoldRun,
    ReadRefused,
    ReleaseRun,
    RunHeld,
    SetLeaseHolder,
)

LOCATED = REPO / ".." / "repo"
NOWHERE = SANDBOX / "nowhere"
NOT_A_FOLDER = f"--repo-dir '{NOWHERE}' is not a directory (resolved to {NOWHERE})"
FOUND = ClaimFound(ClaimEntry("card:c1", HolderEntry("r9", 77, "elsewhere", NOW)))

SPENT_IDS = 1000


def elsewhere(run_id, claims=(), host="elsewhere", pid=77, now=NOW, alive=None):
    program = wired(host=host, now=now, alive=alive)
    for _ in range(SPENT_IDS):
        program.fakes.ids.new()
    runstore = program.runstore
    hold = runstore.hold_run(HoldRun(REPO, run_id, claims))
    assert isinstance(hold, RunHeld), hold
    assert runstore.set_lease_holder(SetLeaseHolder(REPO, run_id, hold.token, pid)) == Applied()
    assert runstore.hand_off_run(HandOffRun(hold.token)) == Applied()
    assert runstore.release_run(ReleaseRun(hold.token)) == Applied()


def _runstore(held):
    if held:
        elsewhere("r9", ("card:c1",))
    return controller()


@pytest.mark.parametrize("given, when, then", [
    pytest.param(
        True,
        FindLiveClaim(LOCATED, ("card:c1",), None),
        ClaimFound(ClaimEntry("card:c1", HolderEntry("r9", 77, "elsewhere", NOW))),
        id="found",
    ),
    pytest.param(False, FindLiveClaim(LOCATED, ("card:c1",), "r1"), ClaimFound(None), id="none"),
    pytest.param(
        False, FindLiveClaim(NOWHERE, ("card:c1",), None), ReadRefused("RepoDirError", NOT_A_FOLDER), id="refused",
    ),
])
def test_find_live_claim_result(given, when, then):
    assert _runstore(given).find_live_claim(when) == then


def test_liveness_is_judged_at_the_clocks_now_on_this_host() -> None:
    elsewhere("r9", ("card:c1",))
    fresh = controller()
    found = (
        fresh.find_live_claim(FindLiveClaim(LOCATED, ("card:c1",), "r1")),
        fresh.find_live_claim(FindLiveClaim(LOCATED, ("card:c1",), "r9")),
        controller(now=NOW + timedelta(minutes=5)).find_live_claim(FindLiveClaim(LOCATED, ("card:c1",), "r1")),
        fresh.find_live_claim(FindLiveClaim(LOCATED, ("card:c2",), "r1")),
    )
    assert found == (FOUND, ClaimFound(None), ClaimFound(None), ClaimFound(None))
```

- [ ] **Step 12: Run the file and see every row pass on the real code**

Run: `timeout 300 uv run pytest -q tests/modules/runstore/application/test_find_live_claim.py --durations=5`
Expected: all pass (4 passed), no row over 1 s.

- [ ] **Step 13: RED by a flip (recipe step 4): the `found` row's `ClaimFound` -> `None`**

In `tests/modules/runstore/application/test_find_live_claim.py` change

```python
        ClaimFound(ClaimEntry("card:c1", HolderEntry("r9", 77, "elsewhere", NOW))),
        id="found",
```

to

```python
        ClaimFound(None),
        id="found",
```

Run: `timeout 300 uv run pytest -q tests/modules/runstore/application/test_find_live_claim.py`
Expected: FAIL; `test_find_live_claim_result[found]` fails showing the real `ClaimEntry(key='card:c1', ...)`.

- [ ] **Step 14: Put the flip back and see the file green again**

Restore the exact text of Step 13's first block. Run: `timeout 300 uv run pytest -q tests/modules/runstore/application/test_find_live_claim.py`
Expected: all pass; `git diff tests/modules/runstore/application/test_find_live_claim.py` shows nothing of the flip.

- [ ] **Step 15: Lint and architecture on the task's files**

Run: `uv run ruff check tests/modules/runstore/application/test_load_run.py tests/modules/runstore/application/test_show_live_lease.py tests/modules/runstore/application/test_find_live_claim.py && uv run xarch check --strict`
Expected: `All checks passed!` and no `xarch` violation naming these files. On a ruff `I001`, run `uv run ruff check --fix` on the file and re-run.

- [ ] **Step 16: Stage (the card's single commit is Task 3, spec 9)**

```bash
git add tests/modules/runstore/application/test_load_run.py tests/modules/runstore/application/test_show_live_lease.py tests/modules/runstore/application/test_find_live_claim.py
```


---

### Task 2: Holding and the held run run the real code

**Files:**
- Modify (replace whole): `tests/modules/runstore/application/test_hold_run.py`, `tests/modules/runstore/application/test_held_run.py`

**Interfaces:**
- Consumes: as Task 1 (`wired`, `controller`, `RecordedRunSeed`, `newer_store`, `NEWER_REFUSAL`; `HERE`, `NOW`, `REPO`, `SANDBOX`); `unlit.kernel.stop.StopSignal`.
- Produces: nothing other tasks use.

Program B, the one that holds against a lease of `box` (pid 41) or `elsewhere` (pid 77), is wired with `alive={<that pid>: True, os.getpid(): True}` (Review Focus 2). `_hold` in `test_hold_run.py` answers `RunHeld("a token")` for any real non-empty token, so the `held` row's `then` is a `RunHeld` call (`xarch`) without naming the counter's value.


- [ ] **Step 1: Replace `tests/modules/runstore/application/test_hold_run.py` whole with this content**

```python
"""Use case: hold a run."""
import os

import pytest

from tests.fakes.edges import HERE, NOW, REPO, SANDBOX
from tests.modules.runstore.application.wired import NEWER_REFUSAL, RecordedRunSeed, controller, newer_store, wired
from unlit.modules.runstore.contract import (
    Applied,
    ClaimEntry,
    ClaimFound,
    ClaimHeld,
    FindLiveClaim,
    HandOffRun,
    HolderEntry,
    HoldRefused,
    HoldRun,
    LeaseHeld,
    LeaseShown,
    ReleaseRun,
    RunHeld,
    SetLeaseHolder,
    ShowLiveLease,
)

LOCATED = REPO / ".." / "repo"
NOWHERE = SANDBOX / "nowhere"
NOT_A_FOLDER = f"--repo-dir '{NOWHERE}' is not a directory (resolved to {NOWHERE})"
HELD = "a token"

SPENT_IDS = 1000


def elsewhere(run_id, claims=(), host="elsewhere", pid=77, now=NOW, alive=None):
    program = wired(host=host, now=now, alive=alive)
    for _ in range(SPENT_IDS):
        program.fakes.ids.new()
    runstore = program.runstore
    hold = runstore.hold_run(HoldRun(REPO, run_id, claims))
    assert isinstance(hold, RunHeld), hold
    assert runstore.set_lease_holder(SetLeaseHolder(REPO, run_id, hold.token, pid)) == Applied()
    assert runstore.hand_off_run(HandOffRun(hold.token)) == Applied()
    assert runstore.release_run(ReleaseRun(hold.token)) == Applied()


def _runstore(seeded, held_by_box, newer):
    if held_by_box is not None:
        elsewhere("r1", held_by_box, host="box", pid=41)
    runstore = controller(runs=[RecordedRunSeed("r1")] if seeded else [], alive={41: True, os.getpid(): True})
    if newer:
        newer_store()
    return runstore


def _hold(given, when):
    runstore = _runstore(*given)
    result = runstore.hold_run(when)
    if isinstance(result, RunHeld):
        runstore.release_run(ReleaseRun(result.token))
        return RunHeld(HELD) if result.token else result
    return result


@pytest.mark.parametrize("given, when, then", [
    pytest.param((True, None, False), HoldRun(LOCATED, "r1", ("card:c1",)), RunHeld(HELD), id="held"),
    pytest.param(
        (False, (), False), HoldRun(LOCATED, "r1"), LeaseHeld(HolderEntry("r1", 41, "box", NOW)), id="lease held",
    ),
    pytest.param(
        (False, ("card:c1",), False),
        HoldRun(LOCATED, "r2", ("card:c1",)),
        ClaimHeld(ClaimEntry("card:c1", HolderEntry("r1", 41, "box", NOW))),
        id="claim held",
    ),
    pytest.param(
        (False, None, True), HoldRun(LOCATED, "r1"), HoldRefused("StoreSchemaError", NEWER_REFUSAL), id="refused busy",
    ),
    pytest.param(
        (False, None, False), HoldRun(NOWHERE, "r1"), HoldRefused("RepoDirError", NOT_A_FOLDER), id="refused no folder",
    ),
])
def test_hold_run_result(given, when, then):
    assert _hold(given, when) == then


def test_a_hold_is_taken_in_the_located_repository_with_its_claims_in_order() -> None:
    elsewhere("r9", ("card:c2", "branch:c"))
    runstore = controller(alive={77: True, os.getpid(): True})
    hold = runstore.hold_run(HoldRun(LOCATED, "r1", ("card:c1", "branch:b")))
    assert isinstance(hold, RunHeld), hold
    assert runstore.hand_off_run(HandOffRun(hold.token)) == Applied()
    assert runstore.release_run(ReleaseRun(hold.token)) == Applied()
    reader = controller()
    holder = HolderEntry("r1", os.getpid(), HERE, NOW)
    found = tuple(reader.find_live_claim(FindLiveClaim(REPO, (key,), None)) for key in ("card:c1", "branch:b"))
    nine = HolderEntry("r9", 77, "elsewhere", NOW)
    asked = (
        runstore.hold_run(HoldRun(LOCATED, "r2", ("card:c2", "branch:c"))),
        runstore.hold_run(HoldRun(LOCATED, "r2", ("branch:c", "card:c2"))),
    )
    assert (found, reader.show_live_lease(ShowLiveLease(REPO, "r1")), asked) == (
        (ClaimFound(ClaimEntry("card:c1", holder)), ClaimFound(ClaimEntry("branch:b", holder))),
        LeaseShown(holder),
        (ClaimHeld(ClaimEntry("card:c2", nine)), ClaimHeld(ClaimEntry("branch:c", nine))),
    )


def test_a_repository_that_is_no_folder_takes_nothing() -> None:
    runstore = controller()
    refused = runstore.hold_run(HoldRun(NOWHERE, "r1", ("card:c1",)))
    before = (
        runstore.find_live_claim(FindLiveClaim(REPO, ("card:c1",), None)),
        runstore.show_live_lease(ShowLiveLease(REPO, "r1")),
    )
    hold = runstore.hold_run(HoldRun(REPO, "r1", ("card:c1",)))
    try:
        assert (refused, before, type(hold)) == (
            HoldRefused("RepoDirError", NOT_A_FOLDER),
            (ClaimFound(None), LeaseShown(None)),
            RunHeld,
        )
    finally:
        if isinstance(hold, RunHeld):
            runstore.release_run(ReleaseRun(hold.token))
```

- [ ] **Step 2: Run the file and see every row pass on the real code**

Run: `timeout 300 uv run pytest -q tests/modules/runstore/application/test_hold_run.py --durations=5`
Expected: all pass (7 passed), no row over 1 s.

- [ ] **Step 3: RED by a flip (recipe step 4): the `held` row's `RunHeld` -> `LeaseHeld`**

In `tests/modules/runstore/application/test_hold_run.py` change

```python
HoldRun(LOCATED, "r1", ("card:c1",)), RunHeld(HELD), id="held"),
```

to

```python
HoldRun(LOCATED, "r1", ("card:c1",)), LeaseHeld(HolderEntry("r1", 41, "box", NOW)), id="held"),
```

Run: `timeout 300 uv run pytest -q tests/modules/runstore/application/test_hold_run.py`
Expected: FAIL; `test_hold_run_result[held]` fails showing `RunHeld(token='a token')`.

- [ ] **Step 4: Put the flip back and see the file green again**

Restore the exact text of Step 3's first block. Run: `timeout 300 uv run pytest -q tests/modules/runstore/application/test_hold_run.py`
Expected: all pass; `git diff tests/modules/runstore/application/test_hold_run.py` shows nothing of the flip.

- [ ] **Step 5: RED by a flip (recipe step 4): the `claim held` row's `ClaimHeld` -> `LeaseHeld`**

In `tests/modules/runstore/application/test_hold_run.py` change

```python
        ClaimHeld(ClaimEntry("card:c1", HolderEntry("r1", 41, "box", NOW))),
        id="claim held",
```

to

```python
        LeaseHeld(HolderEntry("r1", 41, "box", NOW)),
        id="claim held",
```

Run: `timeout 300 uv run pytest -q tests/modules/runstore/application/test_hold_run.py`
Expected: FAIL; `test_hold_run_result[claim held]` fails showing the real `ClaimHeld(claim=ClaimEntry(key='card:c1', ...))`.

- [ ] **Step 6: Put the flip back and see the file green again**

Restore the exact text of Step 5's first block. Run: `timeout 300 uv run pytest -q tests/modules/runstore/application/test_hold_run.py`
Expected: all pass; `git diff tests/modules/runstore/application/test_hold_run.py` shows nothing of the flip.

- [ ] **Step 7: Replace `tests/modules/runstore/application/test_held_run.py` whole with this content**

```python
"""Use cases on an open hold: release, hand off, takeover, holder, controls."""
import asyncio
import os
from datetime import timedelta

import pytest

from tests.fakes.edges import HERE, NOW, REPO
from tests.modules.runstore.application.wired import controller, wired
from unlit.kernel.stop import StopSignal
from unlit.modules.runstore.contract import (
    Applied,
    ApplyControls,
    ApplyControlsAsync,
    ClaimFound,
    ControlsApplied,
    FindLiveClaim,
    HandOffRun,
    HolderEntry,
    HoldRun,
    LeaseShown,
    ReleaseHandedOff,
    ReleaseRun,
    RunHeld,
    SetLeaseHolder,
    ShowLiveLease,
    ShowTakeover,
    TakeoverShown,
)

LOCATED = REPO / ".." / "repo"
SPENT_IDS = 1000
CLAIM = FindLiveClaim(REPO, ("card:c1",), None)
LEASE = ShowLiveLease(REPO, "r1")


def elsewhere(run_id, claims=(), host="elsewhere", pid=77, now=NOW, alive=None):
    program = wired(host=host, now=now, alive=alive)
    for _ in range(SPENT_IDS):
        program.fakes.ids.new()
    runstore = program.runstore
    hold = runstore.hold_run(HoldRun(REPO, run_id, claims))
    assert isinstance(hold, RunHeld), hold
    assert runstore.set_lease_holder(SetLeaseHolder(REPO, run_id, hold.token, pid)) == Applied()
    assert runstore.hand_off_run(HandOffRun(hold.token)) == Applied()
    assert runstore.release_run(ReleaseRun(hold.token)) == Applied()


def _hold(runstore, claims=()):
    hold = runstore.hold_run(HoldRun(REPO, "r1", claims))
    assert isinstance(hold, RunHeld), hold
    return hold.token


def _held(runstore, step):
    token = _hold(runstore)
    try:
        return step(token)
    finally:
        runstore.release_run(ReleaseRun(token))


def _handed_off(runstore, claims=()):
    token = _hold(runstore, claims)
    assert runstore.hand_off_run(HandOffRun(token)) == Applied()
    assert runstore.release_run(ReleaseRun(token)) == Applied()
    return token


def test_release_run_releases_the_hold_as_asked() -> None:
    runstore = controller()
    token = _hold(runstore, ("card:c1",))
    result = runstore.release_run(ReleaseRun(token, failed=True))
    after = (runstore.show_live_lease(LEASE), runstore.find_live_claim(CLAIM))
    again = runstore.hold_run(HoldRun(REPO, "r1"))
    assert isinstance(again, RunHeld), again
    runstore.release_run(ReleaseRun(again.token))
    assert (result, after) == (Applied(), (LeaseShown(None), ClaimFound(None)))


def test_hand_off_run_hands_the_hold_off() -> None:
    runstore = controller()
    token = _hold(runstore)
    result = runstore.hand_off_run(HandOffRun(token))
    runstore.release_run(ReleaseRun(token))
    assert (result, runstore.show_live_lease(LEASE)) == (
        Applied(), LeaseShown(HolderEntry("r1", os.getpid(), HERE, NOW)),
    )


def _takeover(displaced):
    if displaced:
        elsewhere("r1", host="box", pid=41)
        runstore = controller(now=NOW + timedelta(seconds=31), alive={41: True, os.getpid(): True})
    else:
        runstore = controller()
    return _held(runstore, lambda token: runstore.show_takeover(ShowTakeover(token)))


@pytest.mark.parametrize("given, then", [
    pytest.param(False, TakeoverShown(None), id="free"),
    pytest.param(True, TakeoverShown(HolderEntry("r1", 41, "box", NOW)), id="displaced"),
])
def test_show_takeover_result(given, then) -> None:
    assert _takeover(given) == then


def test_set_lease_holder_names_the_pid_in_the_located_repository() -> None:
    runstore = controller(alive={4242: True, os.getpid(): True})
    token = _handed_off(runstore)
    result = runstore.set_lease_holder(SetLeaseHolder(LOCATED, "r1", token, 4242))
    assert (result, runstore.show_live_lease(LEASE)) == (Applied(), LeaseShown(HolderEntry("r1", 4242, HERE, NOW)))


def test_release_handed_off_releases_in_the_located_repository() -> None:
    runstore = controller()
    token = _handed_off(runstore, ("card:c1",))
    result = runstore.release_handed_off(ReleaseHandedOff(LOCATED, "r1", token))
    assert (result, runstore.show_live_lease(LEASE), runstore.find_live_claim(CLAIM)) == (
        Applied(), LeaseShown(None), ClaimFound(None),
    )


def test_apply_controls_answers_the_works_value() -> None:
    runstore = controller()

    def work() -> int:
        return 7

    result = _held(runstore, lambda token: runstore.apply_controls(ApplyControls(token, work, StopSignal())))
    assert result == ControlsApplied(7)


def test_apply_controls_async_answers_the_works_value() -> None:
    async def work() -> int:
        return 8

    runstore = controller()
    result = _held(
        runstore,
        lambda token: asyncio.run(runstore.apply_controls_async(ApplyControlsAsync(token, work(), StopSignal()))),
    )
    assert result == ControlsApplied(8)
```

- [ ] **Step 8: Run the file and see every row pass on the real code**

Run: `timeout 300 uv run pytest -q tests/modules/runstore/application/test_held_run.py --durations=5`
Expected: all pass (8 passed), no row over 1 s.

- [ ] **Step 9: RED by a flip (recipe step 4): the `displaced` row's holder -> `None`**

In `tests/modules/runstore/application/test_held_run.py` change

```python
pytest.param(True, TakeoverShown(HolderEntry("r1", 41, "box", NOW)), id="displaced"),
```

to

```python
pytest.param(True, TakeoverShown(None), id="displaced"),
```

Run: `timeout 300 uv run pytest -q tests/modules/runstore/application/test_held_run.py`
Expected: FAIL; `test_show_takeover_result[displaced]` fails showing the real `HolderEntry(run_id='r1', pid=41, host='box', ...)`.

- [ ] **Step 10: Put the flip back and see the file green again**

Restore the exact text of Step 9's first block. Run: `timeout 300 uv run pytest -q tests/modules/runstore/application/test_held_run.py`
Expected: all pass; `git diff tests/modules/runstore/application/test_held_run.py` shows nothing of the flip.

- [ ] **Step 11: Lint and architecture on the task's files**

Run: `uv run ruff check tests/modules/runstore/application/test_hold_run.py tests/modules/runstore/application/test_held_run.py && uv run xarch check --strict`
Expected: `All checks passed!` and no `xarch` violation naming these files. On a ruff `I001`, run `uv run ruff check --fix` on the file and re-run.

- [ ] **Step 12: Stage (the card's single commit is Task 3, spec 9)**

```bash
git add tests/modules/runstore/application/test_hold_run.py tests/modules/runstore/application/test_held_run.py
```


---

### Task 3: Backup and the row writes run the real code; verify the card; commit

**Files:**
- Modify (replace whole): `tests/modules/runstore/application/test_backup.py`, `tests/modules/runstore/application/test_record_row.py`

**Interfaces:**
- Consumes: as Task 1, plus `wired.RUNS_DB`, `wired.UNLIT`, `tests.fakes.edges.DATA`; the real `load_run`, `read_recorded_run` and `pending_comments` for read-back.
- Produces: nothing.

`test_backup.py`: `_sized` replaces a taken copy's `size_bytes` by `COPY_SIZE` only when it equals the copy's `stat().st_size`, so the `then` column can name it before the copy exists; each row runs with `monkeypatch.chdir(SANDBOX)` and asserts `(result, clock reads during backup)` plus its `left` check. `test_record_row.py`: the `BEFORE` table names what a hold writes before the row under test (story; story and subtask; story, subtask and phase `explore`; the queued comment), each asserted `Recorded()`.


- [ ] **Step 1: Replace `tests/modules/runstore/application/test_backup.py` whole with this content**

```python
"""Use case: copy the run database to a new file."""
import sqlite3
from pathlib import Path

import pytest

from tests.fakes.edges import DATA, SANDBOX
from tests.modules.runstore.application.wired import RUNS_DB, UNLIT, RecordedRunSeed, wired
from unlit.modules.runstore.contract import BackupRefused, BackupTaken, TakeBackup
from unlit.modules.runstore.domain.errors import BackupRefusedError

EXPLICIT = SANDBOX / "rel" / "copy.db"
DEFAULT = DATA / "unlit" / "backups" / "unlit-20260101T000000Z.db"
TARGET_EXISTS = SANDBOX / "copy.db"
NO_TARGET_DIR = SANDBOX / "missing" / "copy.db"
COPY_SIZE = "the copy's size on disk"
SEEDED = (RecordedRunSeed("r1"),)


def _runs(path):
    connection = sqlite3.connect(path)
    try:
        return [row[0] for row in connection.execute("SELECT id FROM runs")]
    finally:
        connection.close()


def _sized(result):
    if isinstance(result, BackupTaken) and result.data["size_bytes"] == Path(result.data["path"]).stat().st_size:
        return BackupTaken(result.data | {"size_bytes": COPY_SIZE})
    return result


def _backup(given, when):
    runs, made, touched = given
    w = wired(runs=runs)
    for folder in made:
        folder.mkdir(parents=True)
    for path in touched:
        path.touch()
    reads = w.fakes.clock.reads
    result = w.runstore.backup(when)
    return _sized(result), w.fakes.clock.reads - reads


@pytest.mark.parametrize("given, when, then, left", [
    pytest.param(
        (SEEDED, (EXPLICIT.parent,), ()), TakeBackup(Path("rel/copy.db")),
        BackupTaken({"path": str(EXPLICIT), "size_bytes": COPY_SIZE}), lambda: _runs(EXPLICIT) == ["r1"],
        id="taken-explicit",
    ),
    pytest.param(
        (SEEDED, (), ()), TakeBackup(None),
        BackupTaken({"path": str(DEFAULT), "size_bytes": COPY_SIZE}), lambda: _runs(DEFAULT) == ["r1"],
        id="taken-default",
    ),
    pytest.param(
        ((), (), ()), TakeBackup(None),
        BackupRefused("BackupRefusedError", str(BackupRefusedError("no_database", RUNS_DB))),
        lambda: not RUNS_DB.exists(), id="refused-no-database",
    ),
    pytest.param(
        (SEEDED, (), (TARGET_EXISTS,)), TakeBackup(TARGET_EXISTS),
        BackupRefused("BackupRefusedError", str(BackupRefusedError("target_exists", TARGET_EXISTS))),
        lambda: TARGET_EXISTS.stat().st_size == 0, id="refused-target-exists",
    ),
    pytest.param(
        (SEEDED, (), ()), TakeBackup(NO_TARGET_DIR),
        BackupRefused("BackupRefusedError", str(BackupRefusedError("no_target_dir", NO_TARGET_DIR))),
        lambda: not NO_TARGET_DIR.parent.exists(), id="refused-no-target-dir",
    ),
])
def test_backup(given, when, then, left, monkeypatch):
    monkeypatch.chdir(SANDBOX)
    assert (_backup(given, when), left()) == ((then, 1), True)


def test_an_error_the_controller_does_not_handle_propagates():
    w = wired()
    UNLIT.mkdir(parents=True, exist_ok=True)
    RUNS_DB.write_bytes(b"not a database" * 100)
    with pytest.raises(sqlite3.DatabaseError, match="not a database"):
        w.runstore.backup(TakeBackup(SANDBOX / "copy.db"))
    assert not (SANDBOX / "copy.db").exists()
```

- [ ] **Step 2: Run the file and see every row pass on the real code**

Run: `timeout 300 uv run pytest -q tests/modules/runstore/application/test_backup.py --durations=5`
Expected: all pass (6 passed), no row over 1 s.

- [ ] **Step 3: RED by a flip (recipe step 4): the `taken-explicit` size -> `0`**

In `tests/modules/runstore/application/test_backup.py` change

```python
BackupTaken({"path": str(EXPLICIT), "size_bytes": COPY_SIZE}),
```

to

```python
BackupTaken({"path": str(EXPLICIT), "size_bytes": 0}),
```

Run: `timeout 300 uv run pytest -q tests/modules/runstore/application/test_backup.py`
Expected: FAIL; `test_backup[taken-explicit]` fails: the real result carries the copy's size (shown as `COPY_SIZE`), not `0`.

- [ ] **Step 4: Put the flip back and see the file green again**

Restore the exact text of Step 3's first block. Run: `timeout 300 uv run pytest -q tests/modules/runstore/application/test_backup.py`
Expected: all pass; `git diff tests/modules/runstore/application/test_backup.py` shows nothing of the flip.

- [ ] **Step 5: RED by a flip (recipe step 4): the unhandled error's `match` -> other text**

In `tests/modules/runstore/application/test_backup.py` change

```python
with pytest.raises(sqlite3.DatabaseError, match="not a database"):
```

to

```python
with pytest.raises(sqlite3.DatabaseError, match="disk I/O error"):
```

Run: `timeout 300 uv run pytest -q tests/modules/runstore/application/test_backup.py`
Expected: FAIL; `test_an_error_the_controller_does_not_handle_propagates` fails: the real text is `file is not a database`.

- [ ] **Step 6: Put the flip back and see the file green again**

Restore the exact text of Step 5's first block. Run: `timeout 300 uv run pytest -q tests/modules/runstore/application/test_backup.py`
Expected: all pass; `git diff tests/modules/runstore/application/test_backup.py` shows nothing of the flip.

- [ ] **Step 7: Replace `tests/modules/runstore/application/test_record_row.py` whole with this content**

```python
"""Use cases: record the run, a story, a subtask row and an attempt of the run this process holds."""
import pytest

from tests.fakes.edges import NOW, REPO
from tests.modules.runstore.application.wired import RecordedRunSeed, controller
from unlit.modules.runstore.contract import (
    CommentsPending,
    EnqueueComment,
    HoldRun,
    LoadRun,
    MarkCommentPosted,
    PendingComments,
    PhaseEntry,
    QueuedEntry,
    ReadRecordedRun,
    RecordAttempt,
    Recorded,
    RecordPhase,
    RecordRefused,
    RecordRun,
    RecordStory,
    RecordSubtaskRow,
    ReleaseRun,
    RunHeld,
    RunLoaded,
    RunRecorded,
)

NO_RUN = "this process holds no run to record into: a run's records are written by the process that runs it"
RUN = RecordedRunSeed("r1", status="escalated").run_row()
STORY = {"card_id": "s1", "title": "Story", "level": 0}
SUBTASK = {"card_id": "c1", "branch": "t/c1", "base_branch": "main"}
ATTEMPT = {
    "n": 1,
    "dispatch": {
        "harness": "claude", "model": "m", "role": "explore", "cwd": "/w", "prompt_path": "/w/p", "result_path": "/w/r",
    },
}
PHASE = RecordPhase("s1", "c1", PhaseEntry("explore", "agent", "started", NOW, None, None))
QUEUE = EnqueueComment("r1", "k1", "c1", NOW, "hello")
POSTED = MarkCommentPosted("k1", "cm-1", NOW)
CONTROLLER_METHOD = {
    RecordRun: "record_run",
    RecordStory: "record_story",
    RecordSubtaskRow: "record_subtask_row",
    RecordAttempt: "record_attempt",
    EnqueueComment: "enqueue_comment",
    MarkCommentPosted: "mark_comment_posted",
    RecordPhase: "record_phase",
}
BEFORE = {
    RecordRun: (),
    RecordStory: (),
    RecordSubtaskRow: (RecordStory(STORY),),
    RecordAttempt: (RecordStory(STORY), RecordSubtaskRow("s1", SUBTASK), PHASE),
    EnqueueComment: (),
    MarkCommentPosted: (QUEUE,),
}


def _send(runstore, when):
    return getattr(runstore, CONTROLLER_METHOD[type(when)])(when)


def _held(runstore, step):
    hold = runstore.hold_run(HoldRun(REPO, "r1"))
    assert isinstance(hold, RunHeld), hold
    try:
        for before in BEFORE[type(step)]:
            assert _send(runstore, before) == Recorded(), before
        return _send(runstore, step)
    finally:
        runstore.release_run(ReleaseRun(hold.token))


def _record(held, when):
    runstore = controller(runs=[RecordedRunSeed("r1")])
    if not held:
        return _send(runstore, when)
    return _held(runstore, when)


@pytest.mark.parametrize("given, when, then", [
    pytest.param(True, RecordRun(RUN), Recorded(), id="recorded run"),
    pytest.param(True, RecordStory(STORY), Recorded(), id="recorded story"),
    pytest.param(True, RecordSubtaskRow("s1", SUBTASK), Recorded(), id="recorded subtask row"),
    pytest.param(True, RecordAttempt("s1", "c1", "explore", ATTEMPT), Recorded(), id="recorded attempt"),
    pytest.param(True, QUEUE, Recorded(), id="recorded comment"),
    pytest.param(True, POSTED, Recorded(), id="recorded posted"),
    pytest.param(False, QUEUE, RecordRefused("NoRunOpenError", NO_RUN), id="refused no run comment"),
    pytest.param(False, POSTED, RecordRefused("NoRunOpenError", NO_RUN), id="refused no run posted"),
    pytest.param(False, RecordRun(RUN), RecordRefused("NoRunOpenError", NO_RUN), id="refused no run"),
    pytest.param(False, RecordStory(STORY), RecordRefused("NoRunOpenError", NO_RUN), id="refused no run story"),
    pytest.param(
        False, RecordAttempt("s1", "c1", "explore", ATTEMPT), RecordRefused("NoRunOpenError", NO_RUN),
        id="refused no run attempt",
    ),
])
def test_record_row_result(given, when, then):
    assert _record(given, when) == then


def _run(runstore):
    loaded = runstore.load_run(LoadRun(REPO, "r1"))
    assert isinstance(loaded, RunLoaded) and loaded.run is not None, loaded
    return {key: loaded.run[key] for key in ("id", "repo_dir", "status")}


def _stories(runstore):
    recorded = runstore.read_recorded_run(ReadRecordedRun("r1"))
    assert isinstance(recorded, RunRecorded), recorded
    return recorded.run["stories"]


def _story(runstore):
    (story,) = _stories(runstore)
    return {key: story[key] for key in ("card_id", "title", "level")}


def _subtask(runstore):
    ((subtask,),) = [story["subtasks"] for story in _stories(runstore)]
    return {key: subtask[key] for key in ("card_id", "branch", "base_branch")}


def _attempt(runstore):
    ((subtask,),) = [story["subtasks"] for story in _stories(runstore)]
    ((attempt,),) = [phase["attempts"] for phase in subtask["phases"] if phase["name"] == "explore"]
    return attempt["n"], attempt["dispatch"]["role"]


def _pending(runstore):
    return runstore.pending_comments(PendingComments("r1", ("c1",)))


@pytest.mark.parametrize("when, read, written", [
    pytest.param(RecordRun(RUN), _run, {"id": "r1", "repo_dir": str(REPO), "status": "escalated"}, id="run"),
    pytest.param(RecordStory(STORY), _story, STORY, id="story"),
    pytest.param(RecordSubtaskRow("s1", SUBTASK), _subtask, SUBTASK, id="subtask row"),
    pytest.param(RecordAttempt("s1", "c1", "explore", ATTEMPT), _attempt, (1, "explore"), id="attempt"),
    pytest.param(QUEUE, _pending, CommentsPending((QueuedEntry("r1", "c1", "k1", "hello", 0),)), id="comment"),
    pytest.param(POSTED, _pending, CommentsPending(()), id="posted"),
])
def test_each_row_is_written_as_given(when, read, written) -> None:
    runstore = controller(runs=[RecordedRunSeed("r1")])
    assert _held(runstore, when) == Recorded()
    assert read(runstore) == written
```

- [ ] **Step 8: Run the file and see every row pass on the real code**

Run: `timeout 300 uv run pytest -q tests/modules/runstore/application/test_record_row.py --durations=5`
Expected: all pass (17 passed), no row over 1 s.

- [ ] **Step 9: RED by a flip (recipe step 4): the `recorded run` row's `Recorded()` -> `RecordRefused`**

In `tests/modules/runstore/application/test_record_row.py` change

```python
pytest.param(True, RecordRun(RUN), Recorded(), id="recorded run"),
```

to

```python
pytest.param(True, RecordRun(RUN), RecordRefused("NoRunOpenError", NO_RUN), id="recorded run"),
```

Run: `timeout 300 uv run pytest -q tests/modules/runstore/application/test_record_row.py`
Expected: FAIL; `test_record_row_result[recorded run]` fails showing `Recorded()`.

- [ ] **Step 10: Put the flip back and see the file green again**

Restore the exact text of Step 9's first block. Run: `timeout 300 uv run pytest -q tests/modules/runstore/application/test_record_row.py`
Expected: all pass; `git diff tests/modules/runstore/application/test_record_row.py` shows nothing of the flip.

- [ ] **Step 11: RED by a flip (recipe step 4): the `comment` read-back's attempts `0` -> `1`**

In `tests/modules/runstore/application/test_record_row.py` change

```python
CommentsPending((QueuedEntry("r1", "c1", "k1", "hello", 0),)), id="comment"),
```

to

```python
CommentsPending((QueuedEntry("r1", "c1", "k1", "hello", 1),)), id="comment"),
```

Run: `timeout 300 uv run pytest -q tests/modules/runstore/application/test_record_row.py`
Expected: FAIL; `test_each_row_is_written_as_given[comment]` fails showing the real entry with `0` attempts.

- [ ] **Step 12: Put the flip back and see the file green again**

Restore the exact text of Step 11's first block. Run: `timeout 300 uv run pytest -q tests/modules/runstore/application/test_record_row.py`
Expected: all pass; `git diff tests/modules/runstore/application/test_record_row.py` shows nothing of the flip.

- [ ] **Step 13: Lint and architecture on the task's files**

Run: `uv run ruff check tests/modules/runstore/application/test_backup.py tests/modules/runstore/application/test_record_row.py && uv run xarch check --strict`
Expected: `All checks passed!` and no `xarch` violation naming these files. On a ruff `I001`, run `uv run ruff check --fix` on the file and re-run.

- [ ] **Step 14: Durations over the seven files (recipe step 8)**

Run: `timeout 300 uv run pytest -q tests/modules/runstore/application/test_load_run.py tests/modules/runstore/application/test_show_live_lease.py tests/modules/runstore/application/test_find_live_claim.py tests/modules/runstore/application/test_backup.py tests/modules/runstore/application/test_hold_run.py tests/modules/runstore/application/test_held_run.py tests/modules/runstore/application/test_record_row.py --durations=10`
Expected: `52 passed`; no row over 1 s (planning: slowest 0.55 s). Note the slowest rows for the report.

- [ ] **Step 15: Collection diff is exactly the two dropped ids**

Run: `timeout 300 uv run pytest --collect-only -q 2>/dev/null > /tmp/rc23-after.txt; diff <(grep :: /tmp/rc23-before.txt | sort) <(grep :: /tmp/rc23-after.txt | sort); tail -1 /tmp/rc23-after.txt`
Expected: exactly

```
< tests/modules/runstore/application/test_record_row.py::test_record_row_result[refused busy]
< tests/modules/runstore/application/test_record_row.py::test_record_row_result[refused busy subtask row]
```

and `16059 tests collected`.

- [ ] **Step 16: The seven files no longer use the old rig; the fakes keep their other users**

Run: `grep -nE "helpers|Fake[A-Z]|LeaseRow|BackupCopy|StoreBusyError|LeaseHeldError|ClaimHeldError|import .*NoRunOpenError|adapters" tests/modules/runstore/application/test_load_run.py tests/modules/runstore/application/test_show_live_lease.py tests/modules/runstore/application/test_find_live_claim.py tests/modules/runstore/application/test_backup.py tests/modules/runstore/application/test_hold_run.py tests/modules/runstore/application/test_held_run.py tests/modules/runstore/application/test_record_row.py`
Expected: no output.

Run: `grep -rlw -e FakeRunReads -e FakeRunHolds -e FakeBackups -e FakeRepoFolders tests/`
Expected: exactly `tests/architecture/test_fakes_are_edges.py`, the four fakes' own files under `tests/fakes/`, `tests/modules/runstore/application/helpers.py`, and the later batches still on `helpers.py`: `test_recording_reads.py`, `test_events.py`, `test_runs.py`, `test_logs.py`, `test_status.py`, `test_request_control.py`, `test_watch.py` (none of the seven). Nothing is deleted (spec 3.11).

Run: `grep -rn "record_row" docs/project/engine-test-map/; grep -rn "refused busy" docs/project/engine-test-map/`
Expected: the first grep shows exactly two file-level mentions of `test_record_row.py` (`README.md` near line 1485 and `test_cli.md` near line 198), neither naming a row id; the second grep shows no output. No map row names a dropped id, so no map row changes (spec 8).

- [ ] **Step 17: The three gates**

Run: `timeout 600 uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green (`tests/architecture` included: `test_map_rows_name_real_tests.py` passes because `I::test_backup` and its rows are kept; `test_no_wall_clock.py` passes).

- [ ] **Step 18: Commit (the card's single commit, spec 9)**

Find the plan's trailer: `git log -1 --format=%B -- docs/superpowers/plans/rc-23-tests-runstore-a5db137d.md | grep Plan-Hash` (the docs commit that added this plan carries it). Use that value below in place of `<plan-hash>`. The `Co-Authored-By` line below is an example: use the attribution line your session gives for commits.

```bash
git add tests/modules/runstore/application/test_load_run.py tests/modules/runstore/application/test_show_live_lease.py tests/modules/runstore/application/test_find_live_claim.py tests/modules/runstore/application/test_backup.py tests/modules/runstore/application/test_hold_run.py tests/modules/runstore/application/test_held_run.py tests/modules/runstore/application/test_record_row.py
git status --short
git commit -F - <<'MSG'
tests(runstore): seven runstore use cases run the real code

load_run, show_live_lease, find_live_claim, backup, hold_run, the held-run use cases (release, hand off, takeover, holder, release handed off, controls) and the row writes (run, story, subtask row, attempt, comment, posted) run the real RunstoreController over DbRunReads, DbRunHolds, SqliteBackups and LocalRepoFolders, with real SQLite and folders in the sandbox. Another process's lease is made by a second wired program (hold, set holder, hand off, release); write rows also read back what was written.

Split: test_recording_reads.py (310 ids from recordings.driven_reads()) is not moved here. It needs the recording loader moved into tests/modules/runstore/recordings.py and stays on helpers.py; it needs its own card (RC.23b) next to Tasks 25-27.

Where the code and the plan disagree, the code wins:
- A busy write refusal cannot be made fast, and the row writes catch no StoreSchemaError; the two refused busy ids are dropped (below).
- The read and hold refused busy rows are a schema refusal (newer_store, StoreSchemaError), kept under their ids.
- FakeRepoFolders' ~/repo mapping has no real equivalent; rows locate REPO/../repo, and the refused rows use SANDBOX/nowhere.
- A lease of another process is made by a second wired program, which spends 1000 ids first: every wired program counts ids from 1, so otherwise its handed-off token is the next program's first token and that program takes the lease as its own.
- A hold probes the pid of every lease it meets, another host's included, so a program that holds against such a lease is wired with that pid alive.
- The loaded run is the real Run dump; rows assert id, repo_dir and status.
- Rows are valid run models; an attempt is written after its phase, because the replay refuses an attempt of a phase no earlier line created (the write itself accepts it).
- Tokens are the real hold's; every held-run test holds first. release_run(failed=True) is seen only as Applied() and the lease gone.
- The backup's unhandled error is the real sqlite3.DatabaseError (file is not a database); its paths and sizes are the real copy's.
- FakeRunReads, FakeRunHolds and FakeBackups keep one user, helpers.py, until Task 28.

Dropped: test_record_row.py::test_record_row_result[refused busy]: moved to tests/modules/runstore/adapters/test_db_run_store.py::test_a_job_busy_past_the_budget_raises_store_busy_error
Dropped: test_record_row.py::test_record_row_result[refused busy subtask row]: moved to tests/modules/runstore/adapters/test_db_run_store.py::test_a_job_busy_past_the_budget_raises_store_busy_error

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
Plan-Hash: <plan-hash>
MSG
git show --stat HEAD
```

Expected: one commit, seven files changed under `tests/modules/runstore/application/`, nothing else.

- [ ] **Step 19: Report**

The report names: the seven use cases; the split (RC.23b: `test_recording_reads.py`, 310 ids, needs its own card next to Tasks 25-27); the code-wins list (as in the commit body); the two `Dropped:` ids; Review Focus 1-3 (the shared id counter of two wired programs, the hold's eager pid probe, the attempt written before its phase making the run unreadable, offered to the owner as a candidate deviation); the slowest durations of Step 14; and that `helpers.py`, `FakeRunReads`, `FakeRunHolds`, `FakeBackups` and `FakeRepoFolders` stay until Task 28.

---

## Self-review (done while planning)

- Spec coverage: 4.1, 4.2, 4.3 -> Task 1; 4.5, 4.6 -> Task 2; 4.4, 4.7 -> Task 3; section 0 split -> commit body and report; section 3 -> the code (3.1 rows removed, 3.2 `newer_store` rows, 3.3 `LOCATED`/`NOWHERE`, 3.4 `elsewhere`, 3.5 selected keys, 3.6 rows, 3.7 tokens held first, 3.8 `Applied()` plus lease gone, 3.9 `sqlite3.DatabaseError`, 3.10 real paths and sizes with `chdir`, 3.11 nothing deleted); section 5 recipe step 4 -> one or two flip steps per file; recipe step 8 -> Task 3 durations, collection diff, gates; section 6 -> setup asserts (`assert isinstance(hold, RunHeld), hold`, `== Applied()`, `== Recorded(), before`) and `finally` releases; section 7 -> Task 3 grep step; section 8 -> the `record_row` grep and `test_map_rows_name_real_tests.py`; section 9 -> the commit step.
- Deviations from the spec's tables, forced by the code or the gates: `elsewhere` spends `SPENT_IDS` ids (Review Focus 1); program B that holds is wired with the met pid alive (Review Focus 2); the second part of `test_liveness_is_judged_at_the_clocks_now_on_this_host` in `test_show_live_lease.py` uses run `r8` for the lease of this host, because `r9`'s lease of `elsewhere` is still live at `NOW` and would refuse a second hold of `r9`; `test_backup` keeps the `then` column a `Result` call with the `COPY_SIZE` stand-in and moves the "left behind" checks to a `left` column; `then` values are written inline as variant calls (xarch refuses a constant); the attempt rows record phase `explore` first (Review Focus 3).
- Every file's content was run against the real code during planning: 52 passed, ruff clean, no `xarch` violation, collection diff exactly the two ids.
- Placeholders: only `<plan-hash>`, with the command that gives its value.
<!-- task-pipeline: validated -->
