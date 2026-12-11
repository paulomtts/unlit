# RC.21 tests(runstore): list_checkpoint_cards, record_comment_failure, open_boards_folder, open_run_folder, read_recorded_run, show_open_checkpoint run the real code: design

Card `c4f36589` (milestone M09 Real-code tests, story SD Runstore onto real code). Plan: Story D, Task 21 of
`docs/superpowers/plans/2026-12-09-real-code-tests.md`, and its "The migration recipe". Parent spec:
`docs/superpowers/specs/2026-12-09-real-code-tests-design.md`, called **RCT** below. Neither file is in this checkout's
tree. Read them with `git show f649c345:<path>` (the branch `docs/real-code-tests-spec` points at the same commit).
Blocked by RC.20 (`afce76b5`), which landed `tests/modules/runstore/application/wired.py` and `conftest.py` (commits
`54a625f5`, `aaf58b82`, `7a6f3c62` on this branch).

## 1. Goal

Move six runstore application test files (150 lines, 15 ids) off the old rig (`helpers.controller` over `FakeRunReads`,
`FakeRunHolds` and `Mock(spec=StoreFolders)`) onto `wired(...)`, so every row runs the real `RunstoreController` over
the real `DbRunReads`, `DbRunHolds` and `LocalRunTree`, with real SQLite and real folders in the sandbox. Every id is
kept; each row's `given` becomes real state, and each scripted exception becomes the real condition that raises it.

## 2. Inherited constraints

- RCT 4.3 (lines 255-279): `FakeRunHolds` and `FakeRunReads` are SQLite fakes of own code; their real implementations
  are `DbRunHolds(...)` and `DbRunReads(...)` (lines 273-274).
- RCT 4.5 (lines 300-308): `StoreFolders` is an own fire-only port; its spec mock goes and the real `LocalRunTree` runs.
- RCT 5.3 (lines 364-401): paths are under `SANDBOX` (`DATA`, `REPO` of `tests/fakes/edges.py`); each module's
  `wired(**given)` / `controller(**given)` write the starting state through the real controllers and `App.ports`.
- RCT 7 (lines 457-474): a test keeps its path, its function name and its row ids; an id that goes is named under
  `Dropped:`; an assertion on an own-code fake becomes an assertion on the `Result` or on a real read.
- RCT 8 (lines 476-493): any test over 1 s is fixed or named in the report; suite budget 300 s.
- RCT 3.1 / 4.1 (lines 53-91, 215-228): only the ten edge fakes plus `Mock(spec=Reexec)`; no new `Fake*` class, no fake
  of own code, disk or SQLite.
- Plan, Story D interfaces paragraph: `wired(runs, now, alive, host, logs_polls, watch_polls, logs) -> Wired`,
  `controller(**given) -> RunstoreController`. Plan's Global Constraints and Review Focus bind this card.
- Card rules: no `#` comments in `tests/`; docstrings state the contract only; no wall clock; `uv run xarch where
  <path>` before creating a file; the three gates green; the profile, `tests/architecture/test_rules.py`,
  `tests/scenario/`, `tests/soak/` are not edited.
- `xarch where` for these files (integration tier): they may import `bootstrap/`, the runstore `controller`,
  `contract/`, `domain/`, `tests/fakes/` and `tests/modules/runstore/`; never runstore `adapters/` or
  `unlit.modules.runs`. Stdlib `sqlite3` is allowed (already used by `test_backup.py`).

## 3. Where the code and the plan disagree (the code wins)

1. **`RecordedRunSeed` has no `lease`, `phases` or `events`.** It has `id`, `repository`, `status` (default
   `"started"`), `stories`, `subtasks`, `checkpoints` (`wired.py:28-37`). This card needs only `id` and `checkpoints`.
   No field is added to `wired.py` by this card.
2. **A store busy refusal cannot be made fast.** `StoreBusyError` comes only after the real busy timeout
   (`BUSY_TIMEOUT_SECONDS = 30.0`, `unlit/modules/runstore/adapters/runs_database.py`). The `refused` rows of `list_checkpoint_cards` and
   `show_open_checkpoint` use the real refusal the acceptance tests use instead: a `runs.db` written by a newer
   `unlit` (`PRAGMA user_version = 1000`), which the real store refuses with `StoreSchemaError`. Both ids are kept;
   the refusal's kind changes from `StoreBusyError` to `StoreSchemaError`.
3. **A real checkpoint's `seq` starts at 0**, and its time is `NOW` of `tests/fakes/edges.py` (2026-01-01Z), not the
   old helper's `NOW`. The `shown` row of `show_open_checkpoint` expects `seq` 0.
4. **The real value refusal is pydantic's `ValidationError`**, not a `ValueError` with text `bad line`. The
   `unreadable value` row expects kind `ValidationError` (section 4.5).
5. **The boards folder's `refused` row keeps its kind `NotADirectoryError`** by a file at `DATA / "unlit"` (the
   boards folder's parent). A file at the boards folder itself would give `FileExistsError`; it is not used.

The commit message and the report name each of these. Expected `Dropped:`: none.

## 4. Observable behaviour, per file

All six files import `controller` (or `wired`) from `tests.modules.runstore.application.wired`, never from `helpers`,
and no longer import `FakeRunReads`, `FakeRunHolds`, `Mock`, `call` or `StoreFolders`. The sandbox is emptied before
each test by the existing autouse fixture in `conftest.py`. Paths below: `UNLIT = DATA / "unlit"` (the data folder
`build_app` uses; `wired()` does not create it), `RUNS_DB = UNLIT / "runs.db"`.

A helper the files share, written once in each file that needs it or as a function in
`tests/modules/runstore/application/wired.py` with a test in `test_wired.py` (planner's choice; `wired.py` is
preferred when two or more files use it): **a newer store** = make `UNLIT`, open `RUNS_DB` with stdlib `sqlite3`, run
`PRAGMA user_version = 1000`, commit, close. Its refusal text is
`str(StoreSchemaError(RUNS_DB, 1000, 1))`: `StoreSchemaError` is in `domain/errors.py` (importable), while
`SCHEMA_VERSION` (1 today) is in `adapters/runs_database.py`, which the integration tier may not import, so the known
version is written as the literal `1`. Checked against the real code
during this spec:

```
ReadRefused(kind='StoreSchemaError', message='<RUNS_DB> has schema version 1000, but this unlit only knows schema version 1: this unlit is older than the database. Upgrade unlit; nothing has been changed')
```

### 4.1 `test_list_checkpoint_cards.py`, `test_list_checkpoint_cards_result`

| id | given | when | then |
|---|---|---|---|
| `shown` | `RecordedRunSeed("r1", checkpoints=(("c1", CheckpointEntry("task", "d1", "parked", {}, NOW, None)),))` | `ListCheckpointCards("r1")` | `CheckpointCardsShown((("c1", "task"),))` |
| `refused` | a newer store | `ListCheckpointCards("r1")` | `ReadRefused("StoreSchemaError", <text above>)` |

### 4.2 `test_show_open_checkpoint.py`, `test_show_open_checkpoint_result`

| id | given | when | then |
|---|---|---|---|
| `none` | nothing recorded (`wired()`) | `ShowOpenCheckpoint("c1", "task")` | `CheckpointShown(None)` |
| `shown` | seed `r1` with checkpoint `("c1", CheckpointEntry("task", "d1", "parked", {}, NOW, None))` | same | `CheckpointShown(SavedEntry("r1", "c1", 0, CheckpointEntry("task", "d1", "parked", {}, NOW, None)))` |
| `refused` | a newer store | same | `ReadRefused("StoreSchemaError", <text above>)` |

`parked` is one of the open reasons (`turn`, `parked`, `escalated`) of `DbCheckpoints.latest_open_checkpoint`; the
seed's run status `started` is not canceled, so the row is reached. Checked against the real code.

### 4.3 `test_read_recorded_run.py`, `test_read_recorded_run_result`

| id | given | when | then |
|---|---|---|---|
| `recorded` | seed `RecordedRunSeed("r1")` | `ReadRecordedRun("r1")` | `RunRecorded(run)` whose run has `id` `r1`, `status` `started`, `repo_dir` `str(REPO)`, `workflow` `task`, `stories` `[]` |
| `unreadable` | nothing recorded | same | exactly `RecordedUnreadable("JournalError: run 'r1' has no events")` |
| `unreadable value` | seed `r1`, then one more `run_upsert` event row for `r1` whose payload the run model refuses (below) | same | `RecordedUnreadable` whose reason starts `"ValidationError: 1 validation error for Run\nstatus\n"` |

- `recorded`: the old `then` (`{"id": "r1"}`) cannot hold over real code: the replay dumps the whole run (`config`,
  `started_at`, `milestone_id`, ...). The test asserts the type and the five fields named, not the whole dump, so a
  new `Run` default does not break it. The row keeps `given, when, then` shape: `then` may be the expected subset
  dict, compared against `{key: result.run[key] for key in then}` after an `isinstance(result, RunRecorded)` check,
  or the planner may pick another shape that keeps the function name and the three ids.
- `unreadable value`: the events table is append-only by trigger for `UPDATE` and `DELETE`, so the bad row is an
  `INSERT` with stdlib `sqlite3` into `RUNS_DB`: the same `project_id`, `ts` and `source` (`live`) as the seed's
  `run_upsert` row, `run_id` `r1`, `run_seq` one above the run's highest, `kind` `run_upsert`, payload the valid
  seed run row with `"status": 42`. Simplest: read the seed's `run_upsert` row, drop its `seq` column (the table's
  own key; reusing it fails `UNIQUE`), keep every other column (`schema` included), set `run_seq` and `payload`, and
  insert it. The real result, checked:
  `RecordedUnreadable("ValidationError: 1 validation error for Run\nstatus\n  Input should be 'pending', 'started', 'done', 'failed', 'escalated', 'stopped' or 'canceled' [type=literal_error, input_value=42, input_type=int]\n    For further information visit https://errors.pydantic.dev/<version>/v/literal_error")`.
  The test asserts the reason up to and including the `Input should be ...` line, not the URL line, which names
  pydantic's version. A payload that is not JSON is the wrong row: it gives `JournalError` (the `unreadable` path),
  not a value refusal.
- The rows' assertion can differ in shape (exact, subset, prefix); the planner may split the function's check into
  a small `_matches(result, then)` helper in the file, keeping one parametrized test.

### 4.4 `test_record_comment_failure.py`, `test_record_comment_failure_result`

`record_comment_failure` writes into the run this process holds. Each row seeds `r1` (`wired(runs=[RecordedRunSeed(
"r1")])`); for the held rows the test holds `r1` with `HoldRun(REPO, "r1")` (asserting a `RunHeld`), does the row's
setup, calls `record_comment_failure`, and releases the hold with `ReleaseRun(token)` in a `finally`.

| id | given | when | then |
|---|---|---|---|
| `counted` | `r1` held; `EnqueueComment("r1", "k1", "c1", NOW, "body")` gives `Recorded()`; one `RecordCommentFailure("k1")` already counted (gives `FailureCounted(1, 3)`) | `RecordCommentFailure("k1")` | `FailureCounted(2, 3)` |
| `unknown key` | `r1` held, nothing queued | `RecordCommentFailure("k1")` | `FailureCounted(0, 3)` |
| `refused no run` | nothing held | `RecordCommentFailure("k1")` | `RecordRefused("NoRunOpenError", NO_RUN)`, `NO_RUN` the existing constant |

`given` is plain data the test function reads (for example `(held: bool, queued: bool, prior_failures: int)`), not a
callable or a fake. All three outcomes were checked against the real code. A `comments` field on `RecordedRunSeed` is
not added here (section 7).

### 4.5 `test_open_boards_folder.py`, `test_open_boards_folder_result`

| id | given | when | then |
|---|---|---|---|
| `opened` | nothing | `OpenBoardsFolder()` | `FolderOpened(UNLIT / "boards")`, and `(UNLIT / "boards").is_dir()` |
| `refused` | `DATA` made, a plain file written at `UNLIT` | `OpenBoardsFolder()` | `FolderRefused("NotADirectoryError", f"[Errno 20] Not a directory: '{UNLIT / 'boards'}'")` |

The `calls` parameter and the `make.call_args_list` assertion go: the folder on disk replaces them. The parameter list
becomes `given, when, then` (plus whatever the planner needs for the `is_dir` check); the function name and ids stay.

### 4.6 `test_open_run_folder.py`, `test_open_run_folder_result`

| id | given | when | then |
|---|---|---|---|
| `opened` | nothing | `OpenRunFolder("R")` | `FolderOpened(UNLIT / "runs" / "R")`, and that path `is_dir()` |
| `refused` | `UNLIT / "runs"` made, a plain file written at `UNLIT / "runs" / "R"` | `OpenRunFolder("R")` | `FolderRefused("FileExistsError", f"[Errno 17] File exists: '{UNLIT / 'runs' / 'R'}'")` |

The OS message texts above are Linux's, as observed; the gates run on Linux.

## 5. Tests

| Test | File | Tier and why |
|---|---|---|
| `test_list_checkpoint_cards_result[shown]`, `[refused]` | `test_list_checkpoint_cards.py` | integration: the real controller over `DbRunReads` and a real `runs.db` in the sandbox |
| `test_show_open_checkpoint_result[none]`, `[shown]`, `[refused]` | `test_show_open_checkpoint.py` | integration: same; `shown` proves a seeded `parked` checkpoint is open |
| `test_read_recorded_run_result[recorded]`, `[unreadable]`, `[unreadable value]` | `test_read_recorded_run.py` | integration: the real replay over real event rows; the bad row is real data in the real table |
| `test_record_comment_failure_result[counted]`, `[unknown key]`, `[refused no run]` | `test_record_comment_failure.py` | integration: the real hold, outbox and count through `DbRunHolds` |
| `test_open_boards_folder_result[opened]`, `[refused]` | `test_open_boards_folder.py` | integration: the real `LocalRunTree` making a real folder; the refusal is a real file in the way |
| `test_open_run_folder_result[opened]`, `[refused]` | `test_open_run_folder.py` | integration: same, for a run's folder |
| a test for the newer-store helper, only if it lands in `wired.py` | `test_wired.py` | integration: proves the helper makes the real store refuse |

Recipe step 4: in each file flip the `then` of one row per `Result` variant (for example `shown` to an empty pairs
tuple, `refused` to another kind, `counted` to `FailureCounted(1, 3)`, `opened` to another path), run it, see it fail
on the real outcome the id names, and put it back. A row that passes flipped does not reach its path: fix its `given`.

Recipe step 8: `uv run pytest -q --durations=10` over the six files (none over 1 s expected; each test builds one
app, no `git`); `uv run pytest --collect-only -q` over the six files before and after: the diff is empty (15 ids);
`uv run pytest -q tests/architecture`.

## 6. Error paths

- A seed the store refuses fails `wired` with `AssertionError` naming the seed (RC.20's contract), never an empty
  store that lets a row pass for the wrong reason.
- A hold or enqueue that does not answer `RunHeld` / `Recorded()` in `test_record_comment_failure.py` fails the test
  at that setup step with the result shown, not later at the `then`.
- The `refused` rows' `given` must make the real refusal before the call; a row whose setup is skipped answers the
  success variant and fails its `then` (that is what step 4 proves).

## 7. Out of scope

- Every other runstore test file (Tasks 22 to 27) and Task 28's deletions: `helpers.py` (still used by other files),
  `FakeRunReads`, `FakeRunHolds` (still used by `test_load_run`, `test_pending_comments`, `test_find_live_claim`,
  `test_show_live_lease`, `test_show_run_checkpoint`, `test_adopt_run`, `test_held_run`, `test_record_row`,
  `test_show_checkpoint`, `test_hold_run`), their port tests, `LEGACY_RUNSTORE`, and `StoreFolders` in
  `LEGACY_MOCKS` (`helpers.py` still builds `Mock(spec=StoreFolders)`). Recipe step 7 deletes nothing here.
- New `RecordedRunSeed` fields (`comments`, `lease`, `phases`, `events`): the card that first needs them (RC.22 for
  pending comments) adds them.
- `tests/fakes/edges.py`, `tests/fakes/scripted_agent.py`, `tests/fakes/fake_board_port.py`; every other module's
  tests; `tests/scenario/`, `tests/soak/`, `tests/acceptance/`, `tests/cli/` (RCT 10).
- Any change to `unlit/`, unless a real-code test here shows an obvious bug (then fixed with a test, and written up
  in `docs/project/engine-deviations.md` when it deviates from `am`).

## 8. Test map

The ids of these files are named in `docs/project/engine-test-map/` (`test_detach.md`, `test_paths.md`,
`test_dispatch.md`, `test_cli.md`, `test_orchestrate.md`, `README.md`). Every id is kept, so no row changes;
`tests/architecture/test_map_rows_name_real_tests.py` proves it.

## 9. Commit

`tests(runstore): list_checkpoint_cards, record_comment_failure, open_boards_folder, open_run_folder,
read_recorded_run, show_open_checkpoint run the real code` (shorten the subject if needed), its body naming the
disagreements of section 3, with the `Plan-Hash` trailer the run requires. No `Dropped:` list.
