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
