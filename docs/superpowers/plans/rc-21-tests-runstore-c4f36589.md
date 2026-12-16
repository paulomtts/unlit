# RC.21 tests(runstore): six runstore use cases run the real code — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Move `test_list_checkpoint_cards.py`, `test_show_open_checkpoint.py`, `test_read_recorded_run.py`,
`test_record_comment_failure.py`, `test_open_boards_folder.py` and `test_open_run_folder.py` off the old rig
(`helpers.controller` over `FakeRunReads`, `FakeRunHolds`, `Mock(spec=StoreFolders)`) onto `wired(...)`, keeping all 15
ids, so each row runs the real `RunstoreController` over real SQLite and real folders in the sandbox.

**Architecture:** `tests/modules/runstore/application/wired.py` (landed by RC.20) gains three constants, `UNLIT`,
`RUNS_DB`, `NEWER_REFUSAL`, and one function, `newer_store()`, which makes the sandbox's `runs.db` a store written by a
newer `unlit` (`PRAGMA user_version = 1000`); two files use it, so it lives in `wired.py` with its own test in
`test_wired.py`. Each test file then builds its row's state with `controller(runs=...)` and real disk/SQLite writes
and asserts the real `Result`.

**Tech Stack:** Python 3.13, pytest, stdlib `sqlite3` and `json`, `uv`, `ruff`, `xarch`.

**Spec:** `docs/superpowers/specs/rc-21-tests-runstore-c4f36589.md` (prepended in full below, under "The spec").

## Global Constraints

- No `#` comments in `unlit/` or `tests/` (tool directives such as `# noqa` stay). The `xarch` guard `no-comments`
  enforces it.
- Docstrings state the contract only (what a caller can rely on), not history, implementation or a comparison with `am`.
- No test asserts on the wall clock; never `time.sleep` in a test.
- Only the ten edge fakes plus `Mock(spec=Reexec)`; disk and SQLite are real, in the sandbox. No new `Fake*` class, no
  fake of own code.
- A test keeps its path, its function name and its row ids. This card drops no id: no `Dropped:` list.
- Every test over 1 s is fixed or named in the report; the suite budget is 300 s.
- These files (integration tier, checked with `uv run xarch where tests/modules/runstore/application/wired.py`) may
  import runstore `application/controller.py`, `application/services/`, `application/logic/`, `application/ports/`,
  `contract/`, `domain/`, `kernel/`, `bootstrap/`, `tests/fakes/`, and as test code only `tests/modules/runstore/`.
  Never runstore `adapters/` or `unlit.modules.runs`. Stdlib `sqlite3` and `json` are allowed.
- `SCHEMA_VERSION` lives in `unlit/modules/runstore/adapters/runs_database.py`, which may not be imported: the known
  version is written as the literal `1`.
- Never edit the profile, `tests/architecture/test_rules.py`, `tests/scenario/`, `tests/soak/`, `tests/fakes/edges.py`,
  `tests/modules/runstore/application/helpers.py`, `tests/fakes/fake_run_reads.py`, `tests/fakes/fake_run_holds.py`
  (still used by other files; Task 28 deletes them).
- No change to `unlit/` (none is needed: every row below was run against the real code while planning).
- The `xarch` guard `scenario-coverage` refuses an `if`, `if` expression, `for` or `try` in a test function's body:
  arrange from `given`, act with `when`, assert `== then`. Any branching lives in a module-level `_helper` of the test
  file (as in every task below), never in the test function.
- Line length is 140 (`ruff.toml`). `parametrize` names are one comma-separated string, rows a list of `pytest.param`.
- Gates, all green at the end: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`.
- Run long commands with `timeout` (for example `timeout 900 uv run pytest -q`). Never `pkill`/`killall`/`kill` by
  pattern.
- Commits made by hand on this card branch need the `Plan-Hash` trailer (`Plan-Hash: <hash>`, the 8-hex hash the run's
  `docs_commit` step recorded for this plan; read it with
  `git log -1 --format=%B -- docs/superpowers/plans/rc-21-tests-runstore-c4f36589.md`).
- Final commit title (Task 5): `tests(runstore): six runstore use cases run the real code` (the spec's long subject,
  shortened as spec section 9 allows); its body names the five disagreements of spec section 3. No `Dropped:` list.

## Facts checked against the real code while planning

All of these were run on this branch through `wired(...)`; the code of Tasks 1-4 was also applied as written and gave
`23 passed` over the six files and `test_wired.py`, the full `uv run pytest -q` green (16064 passed, 169 s), `ruff check`
and `xarch check --strict` clean, and was then reverted:

- `wired()` does not create `DATA / "unlit"`; `OpenBoardsFolder()` then makes `DATA/unlit/boards` (parents too).
- `newer_store()` made before `wired()` and made after `wired(runs=[...])` both give
  `ReadRefused("StoreSchemaError", str(StoreSchemaError(RUNS_DB, 1000, 1)))` from `list_checkpoint_cards`,
  `show_open_checkpoint` and `show_run_checkpoint`.
- The events table columns are `seq, project_id, run_id, run_seq, ts, kind, story_id, card_id, phase, attempt, schema,
  payload, source`; a seeded `RecordedRunSeed("r1")` has its `run_upsert` row at `run_seq` 2, the highest. Inserting a
  copy without `seq`, with `run_seq` 3 and payload `"status": 42`, gives
  `"ValidationError: 1 validation error for Run\nstatus\n  Input should be 'pending', 'started', 'done', 'failed', 'escalated', 'stopped' or 'canceled' [type=literal_error, input_value=42, input_type=int]\n    For further information visit https://errors.pydantic.dev/2.14/v/literal_error"`.
- Held `r1`: `EnqueueComment("r1", "k1", "c1", NOW, "body")` → `Recorded()`; `RecordCommentFailure("k1")` twice →
  `FailureCounted(1, 3)` then `FailureCounted(2, 3)`; an unknown key → `FailureCounted(0, 3)`; after `ReleaseRun` →
  `RecordRefused("NoRunOpenError", NO_RUN)`.
- The folder refusals are exactly
  `FolderRefused("NotADirectoryError", "[Errno 20] Not a directory: '<UNLIT/boards>'")` and
  `FolderRefused("FileExistsError", "[Errno 17] File exists: '<UNLIT/runs/R>'")`.

## Review Focus

1. **A newer store made after the app already opened its store** — a person writes the refusal after `wired(...)`
   seeded runs and expects the next read to be refused, not served from an open connection. Pinned in Task 1
   (`test_a_newer_store_is_refused_whether_made_before_or_after_wired`), and the `refused` rows of Task 1 make the
   newer store after `controller(...)`.
2. **pydantic's version in the value refusal** — the reason's last line names `https://errors.pydantic.dev/<version>`;
   upgrading pydantic must not break the row. Pinned in Task 2: `_seen` drops that line, and the `unreadable value`
   row compares the rest exactly.
3. **A new `Run` default** (a new field in the replayed dump) must not break `recorded`. Pinned in Task 2: `_seen`
   keeps only the five named fields.
4. **A hold left open when a setup step fails** — the next row must not inherit it. Each row builds its own app, and
   Task 3 releases the hold in a `finally`; a setup step that does not answer `RunHeld` / `Recorded()` /
   `FailureCounted(n, 3)` fails there with the result shown.
5. **The folder on disk, not only the `Result`** — `opened` must leave a real folder (parents made, since `wired()` does
   not make `UNLIT`), and `refused` must leave none. Pinned in Task 4 by the `made` column (`is_dir()` after the call).

---

## The spec

The spec `docs/superpowers/specs/rc-21-tests-runstore-c4f36589.md`, copied verbatim.

> # RC.21 tests(runstore): list_checkpoint_cards, record_comment_failure, open_boards_folder, open_run_folder, read_recorded_run, show_open_checkpoint run the real code: design
>
> Card `c4f36589` (milestone M09 Real-code tests, story SD Runstore onto real code). Plan: Story D, Task 21 of
> `docs/superpowers/plans/2026-12-09-real-code-tests.md`, and its "The migration recipe". Parent spec:
> `docs/superpowers/specs/2026-12-09-real-code-tests-design.md`, called **RCT** below. Neither file is in this checkout's
> tree. Read them with `git show f649c345:<path>` (the branch `docs/real-code-tests-spec` points at the same commit).
> Blocked by RC.20 (`afce76b5`), which landed `tests/modules/runstore/application/wired.py` and `conftest.py` (commits
> `54a625f5`, `aaf58b82`, `7a6f3c62` on this branch).
>
> ## 1. Goal
>
> Move six runstore application test files (150 lines, 15 ids) off the old rig (`helpers.controller` over `FakeRunReads`,
> `FakeRunHolds` and `Mock(spec=StoreFolders)`) onto `wired(...)`, so every row runs the real `RunstoreController` over
> the real `DbRunReads`, `DbRunHolds` and `LocalRunTree`, with real SQLite and real folders in the sandbox. Every id is
> kept; each row's `given` becomes real state, and each scripted exception becomes the real condition that raises it.
>
> ## 2. Inherited constraints
>
> - RCT 4.3 (lines 255-279): `FakeRunHolds` and `FakeRunReads` are SQLite fakes of own code; their real implementations
>   are `DbRunHolds(...)` and `DbRunReads(...)` (lines 273-274).
> - RCT 4.5 (lines 300-308): `StoreFolders` is an own fire-only port; its spec mock goes and the real `LocalRunTree` runs.
> - RCT 5.3 (lines 364-401): paths are under `SANDBOX` (`DATA`, `REPO` of `tests/fakes/edges.py`); each module's
>   `wired(**given)` / `controller(**given)` write the starting state through the real controllers and `App.ports`.
> - RCT 7 (lines 457-474): a test keeps its path, its function name and its row ids; an id that goes is named under
>   `Dropped:`; an assertion on an own-code fake becomes an assertion on the `Result` or on a real read.
> - RCT 8 (lines 476-493): any test over 1 s is fixed or named in the report; suite budget 300 s.
> - RCT 3.1 / 4.1 (lines 53-91, 215-228): only the ten edge fakes plus `Mock(spec=Reexec)`; no new `Fake*` class, no fake
>   of own code, disk or SQLite.
> - Plan, Story D interfaces paragraph: `wired(runs, now, alive, host, logs_polls, watch_polls, logs) -> Wired`,
>   `controller(**given) -> RunstoreController`. Plan's Global Constraints and Review Focus bind this card.
> - Card rules: no `#` comments in `tests/`; docstrings state the contract only; no wall clock; `uv run xarch where
>   <path>` before creating a file; the three gates green; the profile, `tests/architecture/test_rules.py`,
>   `tests/scenario/`, `tests/soak/` are not edited.
> - `xarch where` for these files (integration tier): they may import `bootstrap/`, the runstore `controller`,
>   `contract/`, `domain/`, `tests/fakes/` and `tests/modules/runstore/`; never runstore `adapters/` or
>   `unlit.modules.runs`. Stdlib `sqlite3` is allowed (already used by `test_backup.py`).
>
> ## 3. Where the code and the plan disagree (the code wins)
>
> 1. **`RecordedRunSeed` has no `lease`, `phases` or `events`.** It has `id`, `repository`, `status` (default
>    `"started"`), `stories`, `subtasks`, `checkpoints` (`wired.py:28-37`). This card needs only `id` and `checkpoints`.
>    No field is added to `wired.py` by this card.
> 2. **A store busy refusal cannot be made fast.** `StoreBusyError` comes only after the real busy timeout
>    (`BUSY_TIMEOUT_SECONDS = 30.0`, `unlit/modules/runstore/adapters/runs_database.py`). The `refused` rows of `list_checkpoint_cards` and
>    `show_open_checkpoint` use the real refusal the acceptance tests use instead: a `runs.db` written by a newer
>    `unlit` (`PRAGMA user_version = 1000`), which the real store refuses with `StoreSchemaError`. Both ids are kept;
>    the refusal's kind changes from `StoreBusyError` to `StoreSchemaError`.
> 3. **A real checkpoint's `seq` starts at 0**, and its time is `NOW` of `tests/fakes/edges.py` (2026-01-01Z), not the
>    old helper's `NOW`. The `shown` row of `show_open_checkpoint` expects `seq` 0.
> 4. **The real value refusal is pydantic's `ValidationError`**, not a `ValueError` with text `bad line`. The
>    `unreadable value` row expects kind `ValidationError` (section 4.5).
> 5. **The boards folder's `refused` row keeps its kind `NotADirectoryError`** by a file at `DATA / "unlit"` (the
>    boards folder's parent). A file at the boards folder itself would give `FileExistsError`; it is not used.
>
> The commit message and the report name each of these. Expected `Dropped:`: none.
>
> ## 4. Observable behaviour, per file
>
> All six files import `controller` (or `wired`) from `tests.modules.runstore.application.wired`, never from `helpers`,
> and no longer import `FakeRunReads`, `FakeRunHolds`, `Mock`, `call` or `StoreFolders`. The sandbox is emptied before
> each test by the existing autouse fixture in `conftest.py`. Paths below: `UNLIT = DATA / "unlit"` (the data folder
> `build_app` uses; `wired()` does not create it), `RUNS_DB = UNLIT / "runs.db"`.
>
> A helper the files share, written once in each file that needs it or as a function in
> `tests/modules/runstore/application/wired.py` with a test in `test_wired.py` (planner's choice; `wired.py` is
> preferred when two or more files use it): **a newer store** = make `UNLIT`, open `RUNS_DB` with stdlib `sqlite3`, run
> `PRAGMA user_version = 1000`, commit, close. Its refusal text is
> `str(StoreSchemaError(RUNS_DB, 1000, 1))`: `StoreSchemaError` is in `domain/errors.py` (importable), while
> `SCHEMA_VERSION` (1 today) is in `adapters/runs_database.py`, which the integration tier may not import, so the known
> version is written as the literal `1`. Checked against the real code
> during this spec:
>
> ```
> ReadRefused(kind='StoreSchemaError', message='<RUNS_DB> has schema version 1000, but this unlit only knows schema version 1: this unlit is older than the database. Upgrade unlit; nothing has been changed')
> ```
>
> ### 4.1 `test_list_checkpoint_cards.py`, `test_list_checkpoint_cards_result`
>
> | id | given | when | then |
> |---|---|---|---|
> | `shown` | `RecordedRunSeed("r1", checkpoints=(("c1", CheckpointEntry("task", "d1", "parked", {}, NOW, None)),))` | `ListCheckpointCards("r1")` | `CheckpointCardsShown((("c1", "task"),))` |
> | `refused` | a newer store | `ListCheckpointCards("r1")` | `ReadRefused("StoreSchemaError", <text above>)` |
>
> ### 4.2 `test_show_open_checkpoint.py`, `test_show_open_checkpoint_result`
>
> | id | given | when | then |
> |---|---|---|---|
> | `none` | nothing recorded (`wired()`) | `ShowOpenCheckpoint("c1", "task")` | `CheckpointShown(None)` |
> | `shown` | seed `r1` with checkpoint `("c1", CheckpointEntry("task", "d1", "parked", {}, NOW, None))` | same | `CheckpointShown(SavedEntry("r1", "c1", 0, CheckpointEntry("task", "d1", "parked", {}, NOW, None)))` |
> | `refused` | a newer store | same | `ReadRefused("StoreSchemaError", <text above>)` |
>
> `parked` is one of the open reasons (`turn`, `parked`, `escalated`) of `DbCheckpoints.latest_open_checkpoint`; the
> seed's run status `started` is not canceled, so the row is reached. Checked against the real code.
>
> ### 4.3 `test_read_recorded_run.py`, `test_read_recorded_run_result`
>
> | id | given | when | then |
> |---|---|---|---|
> | `recorded` | seed `RecordedRunSeed("r1")` | `ReadRecordedRun("r1")` | `RunRecorded(run)` whose run has `id` `r1`, `status` `started`, `repo_dir` `str(REPO)`, `workflow` `task`, `stories` `[]` |
> | `unreadable` | nothing recorded | same | exactly `RecordedUnreadable("JournalError: run 'r1' has no events")` |
> | `unreadable value` | seed `r1`, then one more `run_upsert` event row for `r1` whose payload the run model refuses (below) | same | `RecordedUnreadable` whose reason starts `"ValidationError: 1 validation error for Run\nstatus\n"` |
>
> - `recorded`: the old `then` (`{"id": "r1"}`) cannot hold over real code: the replay dumps the whole run (`config`,
>   `started_at`, `milestone_id`, ...). The test asserts the type and the five fields named, not the whole dump, so a
>   new `Run` default does not break it. The row keeps `given, when, then` shape: `then` may be the expected subset
>   dict, compared against `{key: result.run[key] for key in then}` after an `isinstance(result, RunRecorded)` check,
>   or the planner may pick another shape that keeps the function name and the three ids.
> - `unreadable value`: the events table is append-only by trigger for `UPDATE` and `DELETE`, so the bad row is an
>   `INSERT` with stdlib `sqlite3` into `RUNS_DB`: the same `project_id`, `ts` and `source` (`live`) as the seed's
>   `run_upsert` row, `run_id` `r1`, `run_seq` one above the run's highest, `kind` `run_upsert`, payload the valid
>   seed run row with `"status": 42`. Simplest: read the seed's `run_upsert` row, drop its `seq` column (the table's
>   own key; reusing it fails `UNIQUE`), keep every other column (`schema` included), set `run_seq` and `payload`, and
>   insert it. The real result, checked:
>   `RecordedUnreadable("ValidationError: 1 validation error for Run\nstatus\n  Input should be 'pending', 'started', 'done', 'failed', 'escalated', 'stopped' or 'canceled' [type=literal_error, input_value=42, input_type=int]\n    For further information visit https://errors.pydantic.dev/<version>/v/literal_error")`.
>   The test asserts the reason up to and including the `Input should be ...` line, not the URL line, which names
>   pydantic's version. A payload that is not JSON is the wrong row: it gives `JournalError` (the `unreadable` path),
>   not a value refusal.
> - The rows' assertion can differ in shape (exact, subset, prefix); the planner may split the function's check into
>   a small `_matches(result, then)` helper in the file, keeping one parametrized test.
>
> ### 4.4 `test_record_comment_failure.py`, `test_record_comment_failure_result`
>
> `record_comment_failure` writes into the run this process holds. Each row seeds `r1` (`wired(runs=[RecordedRunSeed(
> "r1")])`); for the held rows the test holds `r1` with `HoldRun(REPO, "r1")` (asserting a `RunHeld`), does the row's
> setup, calls `record_comment_failure`, and releases the hold with `ReleaseRun(token)` in a `finally`.
>
> | id | given | when | then |
> |---|---|---|---|
> | `counted` | `r1` held; `EnqueueComment("r1", "k1", "c1", NOW, "body")` gives `Recorded()`; one `RecordCommentFailure("k1")` already counted (gives `FailureCounted(1, 3)`) | `RecordCommentFailure("k1")` | `FailureCounted(2, 3)` |
> | `unknown key` | `r1` held, nothing queued | `RecordCommentFailure("k1")` | `FailureCounted(0, 3)` |
> | `refused no run` | nothing held | `RecordCommentFailure("k1")` | `RecordRefused("NoRunOpenError", NO_RUN)`, `NO_RUN` the existing constant |
>
> `given` is plain data the test function reads (for example `(held: bool, queued: bool, prior_failures: int)`), not a
> callable or a fake. All three outcomes were checked against the real code. A `comments` field on `RecordedRunSeed` is
> not added here (section 7).
>
> ### 4.5 `test_open_boards_folder.py`, `test_open_boards_folder_result`
>
> | id | given | when | then |
> |---|---|---|---|
> | `opened` | nothing | `OpenBoardsFolder()` | `FolderOpened(UNLIT / "boards")`, and `(UNLIT / "boards").is_dir()` |
> | `refused` | `DATA` made, a plain file written at `UNLIT` | `OpenBoardsFolder()` | `FolderRefused("NotADirectoryError", f"[Errno 20] Not a directory: '{UNLIT / 'boards'}'")` |
>
> The `calls` parameter and the `make.call_args_list` assertion go: the folder on disk replaces them. The parameter list
> becomes `given, when, then` (plus whatever the planner needs for the `is_dir` check); the function name and ids stay.
>
> ### 4.6 `test_open_run_folder.py`, `test_open_run_folder_result`
>
> | id | given | when | then |
> |---|---|---|---|
> | `opened` | nothing | `OpenRunFolder("R")` | `FolderOpened(UNLIT / "runs" / "R")`, and that path `is_dir()` |
> | `refused` | `UNLIT / "runs"` made, a plain file written at `UNLIT / "runs" / "R"` | `OpenRunFolder("R")` | `FolderRefused("FileExistsError", f"[Errno 17] File exists: '{UNLIT / 'runs' / 'R'}'")` |
>
> The OS message texts above are Linux's, as observed; the gates run on Linux.
>
> ## 5. Tests
>
> | Test | File | Tier and why |
> |---|---|---|
> | `test_list_checkpoint_cards_result[shown]`, `[refused]` | `test_list_checkpoint_cards.py` | integration: the real controller over `DbRunReads` and a real `runs.db` in the sandbox |
> | `test_show_open_checkpoint_result[none]`, `[shown]`, `[refused]` | `test_show_open_checkpoint.py` | integration: same; `shown` proves a seeded `parked` checkpoint is open |
> | `test_read_recorded_run_result[recorded]`, `[unreadable]`, `[unreadable value]` | `test_read_recorded_run.py` | integration: the real replay over real event rows; the bad row is real data in the real table |
> | `test_record_comment_failure_result[counted]`, `[unknown key]`, `[refused no run]` | `test_record_comment_failure.py` | integration: the real hold, outbox and count through `DbRunHolds` |
> | `test_open_boards_folder_result[opened]`, `[refused]` | `test_open_boards_folder.py` | integration: the real `LocalRunTree` making a real folder; the refusal is a real file in the way |
> | `test_open_run_folder_result[opened]`, `[refused]` | `test_open_run_folder.py` | integration: same, for a run's folder |
> | a test for the newer-store helper, only if it lands in `wired.py` | `test_wired.py` | integration: proves the helper makes the real store refuse |
>
> Recipe step 4: in each file flip the `then` of one row per `Result` variant (for example `shown` to an empty pairs
> tuple, `refused` to another kind, `counted` to `FailureCounted(1, 3)`, `opened` to another path), run it, see it fail
> on the real outcome the id names, and put it back. A row that passes flipped does not reach its path: fix its `given`.
>
> Recipe step 8: `uv run pytest -q --durations=10` over the six files (none over 1 s expected; each test builds one
> app, no `git`); `uv run pytest --collect-only -q` over the six files before and after: the diff is empty (15 ids);
> `uv run pytest -q tests/architecture`.
>
> ## 6. Error paths
>
> - A seed the store refuses fails `wired` with `AssertionError` naming the seed (RC.20's contract), never an empty
>   store that lets a row pass for the wrong reason.
> - A hold or enqueue that does not answer `RunHeld` / `Recorded()` in `test_record_comment_failure.py` fails the test
>   at that setup step with the result shown, not later at the `then`.
> - The `refused` rows' `given` must make the real refusal before the call; a row whose setup is skipped answers the
>   success variant and fails its `then` (that is what step 4 proves).
>
> ## 7. Out of scope
>
> - Every other runstore test file (Tasks 22 to 27) and Task 28's deletions: `helpers.py` (still used by other files),
>   `FakeRunReads`, `FakeRunHolds` (still used by `test_load_run`, `test_pending_comments`, `test_find_live_claim`,
>   `test_show_live_lease`, `test_show_run_checkpoint`, `test_adopt_run`, `test_held_run`, `test_record_row`,
>   `test_show_checkpoint`, `test_hold_run`), their port tests, `LEGACY_RUNSTORE`, and `StoreFolders` in
>   `LEGACY_MOCKS` (`helpers.py` still builds `Mock(spec=StoreFolders)`). Recipe step 7 deletes nothing here.
> - New `RecordedRunSeed` fields (`comments`, `lease`, `phases`, `events`): the card that first needs them (RC.22 for
>   pending comments) adds them.
> - `tests/fakes/edges.py`, `tests/fakes/scripted_agent.py`, `tests/fakes/fake_board_port.py`; every other module's
>   tests; `tests/scenario/`, `tests/soak/`, `tests/acceptance/`, `tests/cli/` (RCT 10).
> - Any change to `unlit/`, unless a real-code test here shows an obvious bug (then fixed with a test, and written up
>   in `docs/project/engine-deviations.md` when it deviates from `am`).
>
> ## 8. Test map
>
> The ids of these files are named in `docs/project/engine-test-map/` (`test_detach.md`, `test_paths.md`,
> `test_dispatch.md`, `test_cli.md`, `test_orchestrate.md`, `README.md`). Every id is kept, so no row changes;
> `tests/architecture/test_map_rows_name_real_tests.py` proves it.
>
> ## 9. Commit
>
> `tests(runstore): list_checkpoint_cards, record_comment_failure, open_boards_folder, open_run_folder,
> read_recorded_run, show_open_checkpoint run the real code` (shorten the subject if needed), its body naming the
> disagreements of section 3, with the `Plan-Hash` trailer the run requires. No `Dropped:` list.

---

### Task 1: `newer_store()` in `wired.py`; `list_checkpoint_cards` and `show_open_checkpoint` run the real code

**Files:**
- Modify: `tests/modules/runstore/application/wired.py` (imports at lines 3-24; new constants after the imports; new
  function after `controller`, at the end of the file)
- Modify: `tests/modules/runstore/application/test_wired.py` (imports at lines 1-18, through the closing `)` of the contract import; new test at the end)
- Modify (rewrite whole file): `tests/modules/runstore/application/test_list_checkpoint_cards.py`
- Modify (rewrite whole file): `tests/modules/runstore/application/test_show_open_checkpoint.py`

**Interfaces:**
- Consumes (landed by RC.20, in `tests/modules/runstore/application/wired.py`): `RecordedRunSeed(id, repository=REPO,
  status="started", stories=(), subtasks=(), checkpoints=())`, `wired(runs=(), now=NOW, ...) -> Wired`,
  `controller(**given) -> RunstoreController`.
- Produces (in `tests/modules/runstore/application/wired.py`):
  - `UNLIT: Path = DATA / "unlit"` — the data folder `wired_app` builds the program over.
  - `RUNS_DB: Path = UNLIT / "runs.db"` — the run database.
  - `NEWER_REFUSAL: str = str(StoreSchemaError(RUNS_DB, 1000, 1))` — the message the real store refuses a newer store
    with.
  - `newer_store() -> None` — makes `UNLIT` and sets `RUNS_DB`'s `PRAGMA user_version` to 1000.

- [ ] **Step 1: Write the failing test of the helper**

In `tests/modules/runstore/application/test_wired.py`, replace the import block (lines 1-18, the docstring through the closing `)` of the contract import; `STORY`, `SUBTASK` and `ENTRY` stay) with:

```python
"""`wired` records each seed through the real runstore, so a later test reads it back as the program would."""
from datetime import UTC, datetime

import pytest
from pydantic import ValidationError

from tests.fakes.edges import HERE, NOW, REPO, SANDBOX, fresh_sandbox
from tests.fakes.fake_polls import FakePolls
from tests.modules.runstore.application.wired import NEWER_REFUSAL, RecordedRunSeed, newer_store, wired
from unlit.modules.runstore.contract import (
    CheckpointEntry,
    CheckpointShown,
    ListCheckpointCards,
    LoadRun,
    ReadRecordedRun,
    ReadRefused,
    RunRecorded,
    SavedEntry,
    ShowRunCheckpoint,
)
```

and append at the end of the file:

```python


def test_a_newer_store_is_refused_whether_made_before_or_after_wired():
    newer_store()
    before = wired().runstore.list_checkpoint_cards(ListCheckpointCards("r1"))
    fresh_sandbox()
    runstore = wired(runs=[RecordedRunSeed("r1", checkpoints=(("c1", ENTRY),))]).runstore
    newer_store()
    after = runstore.show_run_checkpoint(ShowRunCheckpoint("r1", "c1"))
    assert (before, after) == (ReadRefused("StoreSchemaError", NEWER_REFUSAL),) * 2
```

- [ ] **Step 2: Run it to see it fail**

Run: `timeout 300 uv run pytest -q tests/modules/runstore/application/test_wired.py`
Expected: collection error, `ImportError: cannot import name 'NEWER_REFUSAL' from 'tests.modules.runstore.application.wired'`.

- [ ] **Step 3: Add the helper to `wired.py`**

In `tests/modules/runstore/application/wired.py`, replace the import block (lines 3-24, through the closing `)` of the contract import; keep the two blank lines before `@dataclass`) with:

```python
import sqlite3
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any

from tests.fakes.edges import DATA, HERE, NOW, REPO, FakeEdges, fake_edges, wired_app
from tests.fakes.fake_polls import FakePolls
from tests.fakes.fake_processes import FakeProcesses
from unlit.bootstrap.app import App
from unlit.modules.runstore.application.controller import RunstoreController
from unlit.modules.runstore.contract import (
    CheckpointEntry,
    HoldRun,
    Recorded,
    RecordRun,
    RecordStory,
    RecordSubtaskRow,
    ReleaseRun,
    RunHeld,
    SaveCheckpoint,
)
from unlit.modules.runstore.domain.errors import StoreSchemaError

UNLIT: Path = DATA / "unlit"
"""The data folder `wired` builds the program over; `wired` does not make it."""

RUNS_DB: Path = UNLIT / "runs.db"
"""The run database of the wired program."""

NEWER_VERSION = 1000
"""The schema version `newer_store` writes, above every version this build knows."""

NEWER_REFUSAL: str = str(StoreSchemaError(RUNS_DB, NEWER_VERSION, 1))
"""The message the real store refuses a `newer_store` with."""
```

and append at the end of the file:

```python


def newer_store() -> None:
    """Make `UNLIT` and mark `RUNS_DB` as written by a newer `unlit` (`PRAGMA user_version` `NEWER_VERSION`), so the
    real store refuses every later read with `StoreSchemaError` and `NEWER_REFUSAL`, whether the program was wired
    before or after."""
    UNLIT.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(RUNS_DB)
    try:
        connection.execute(f"PRAGMA user_version = {NEWER_VERSION}")
        connection.commit()
    finally:
        connection.close()
```

- [ ] **Step 4: Run it to see it pass**

Run: `timeout 300 uv run pytest -q tests/modules/runstore/application/test_wired.py`
Expected: `8 passed`.

- [ ] **Step 5: Rewrite `test_list_checkpoint_cards.py`**

Replace the whole file `tests/modules/runstore/application/test_list_checkpoint_cards.py` with:

```python
"""Use case: list the cards a run saved checkpoints for."""
import pytest

from tests.fakes.edges import NOW
from tests.modules.runstore.application.wired import NEWER_REFUSAL, RecordedRunSeed, controller, newer_store
from unlit.modules.runstore.contract import CheckpointCardsShown, CheckpointEntry, ListCheckpointCards, ReadRefused

SEED = RecordedRunSeed("r1", checkpoints=(("c1", CheckpointEntry("task", "d1", "parked", {}, NOW, None)),))
WHEN = ListCheckpointCards("r1")


def _runstore(runs, newer):
    runstore = controller(runs=runs)
    if newer:
        newer_store()
    return runstore


@pytest.mark.parametrize("given, when, then", [
    pytest.param(((SEED,), False), WHEN, CheckpointCardsShown((("c1", "task"),)), id="shown"),
    pytest.param(((), True), WHEN, ReadRefused("StoreSchemaError", NEWER_REFUSAL), id="refused"),
])
def test_list_checkpoint_cards_result(given, when, then):
    assert _runstore(*given).list_checkpoint_cards(when) == then
```

- [ ] **Step 6: Rewrite `test_show_open_checkpoint.py`**

Replace the whole file `tests/modules/runstore/application/test_show_open_checkpoint.py` with:

```python
"""Use case: show the newest open checkpoint of a card."""
import pytest

from tests.fakes.edges import NOW
from tests.modules.runstore.application.wired import NEWER_REFUSAL, RecordedRunSeed, controller, newer_store
from unlit.modules.runstore.contract import CheckpointEntry, CheckpointShown, ReadRefused, SavedEntry, ShowOpenCheckpoint

PARKED = CheckpointEntry("task", "d1", "parked", {}, NOW, None)
WHEN = ShowOpenCheckpoint("c1", "task")


def _runstore(runs, newer):
    runstore = controller(runs=runs)
    if newer:
        newer_store()
    return runstore


@pytest.mark.parametrize("given, when, then", [
    pytest.param(((), False), WHEN, CheckpointShown(None), id="none"),
    pytest.param(
        ((RecordedRunSeed("r1", checkpoints=(("c1", PARKED),)),), False), WHEN, CheckpointShown(SavedEntry("r1", "c1", 0, PARKED)),
        id="shown",
    ),
    pytest.param(((), True), WHEN, ReadRefused("StoreSchemaError", NEWER_REFUSAL), id="refused"),
])
def test_show_open_checkpoint_result(given, when, then):
    assert _runstore(*given).show_open_checkpoint(when) == then
```

- [ ] **Step 7: Run both files**

Run: `timeout 300 uv run pytest -q tests/modules/runstore/application/test_list_checkpoint_cards.py tests/modules/runstore/application/test_show_open_checkpoint.py`
Expected: `5 passed`.

- [ ] **Step 8: Flip one `then` per `Result` variant and see each fail (recipe step 4)**

One at a time, edit the row, run the command of Step 7, see the named row fail on the real outcome, and put the row
back exactly as in Steps 5 and 6:

- `test_list_checkpoint_cards.py` `shown`: `CheckpointCardsShown(())` → fails, real `(('c1', 'task'),)`.
- `test_list_checkpoint_cards.py` `refused`: `ReadRefused("StoreBusyError", NEWER_REFUSAL)` → fails, real kind
  `StoreSchemaError`.
- `test_show_open_checkpoint.py` `none`: `CheckpointShown(SavedEntry("r1", "c1", 0, PARKED))` → fails, real `None`.
- `test_show_open_checkpoint.py` `shown`: seq `1` instead of `0` → fails, real seq `0`.
- `test_show_open_checkpoint.py` `refused`: `CheckpointShown(None)` → fails, real `ReadRefused`.

After putting them back, Step 7's command again gives `5 passed`.

- [ ] **Step 9: Lint**

Run: `timeout 300 uv run ruff check tests/modules/runstore/application/`
Expected: `All checks passed!`

- [ ] **Step 10: Commit**

```bash
git add tests/modules/runstore/application/wired.py tests/modules/runstore/application/test_wired.py \
  tests/modules/runstore/application/test_list_checkpoint_cards.py tests/modules/runstore/application/test_show_open_checkpoint.py
git commit -m "tests(runstore): list_checkpoint_cards and show_open_checkpoint run the real code" -m "A store busy refusal cannot be made fast (the real busy timeout is 30 s), so the refused rows use a runs.db written by a newer unlit, refused with StoreSchemaError. A real checkpoint's seq starts at 0, at NOW of tests/fakes/edges.py." -m "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
Plan-Hash: $(git log -1 --format=%B -- docs/superpowers/plans/rc-21-tests-runstore-c4f36589.md | sed -n 's/^Plan-Hash: //p')"
```

Check with `git log -1 --format=%B` that the last line reads `Plan-Hash: <8 hex>`, not an empty value.

---

### Task 2: `read_recorded_run` runs the real code

**Files:**
- Modify (rewrite whole file): `tests/modules/runstore/application/test_read_recorded_run.py`

**Interfaces:**
- Consumes: `RecordedRunSeed`, `controller(**given) -> RunstoreController`, `RUNS_DB: Path` from
  `tests/modules/runstore/application/wired.py` (Task 1); `REPO` from `tests/fakes/edges.py`.
- Produces: nothing other tasks use.

- [ ] **Step 1: Rewrite the file**

Replace the whole file `tests/modules/runstore/application/test_read_recorded_run.py` with:

```python
"""Use case: read a run as its events last recorded it."""
import json
import sqlite3

import pytest

from tests.fakes.edges import REPO
from tests.modules.runstore.application.wired import RUNS_DB, RecordedRunSeed, controller
from unlit.modules.runstore.contract import ReadRecordedRun, RecordedUnreadable, RunRecorded

WHEN = ReadRecordedRun("r1")
SHOWN = ("id", "status", "repo_dir", "workflow", "stories")
STATUS_REFUSED = (
    "ValidationError: 1 validation error for Run\nstatus\n"
    "  Input should be 'pending', 'started', 'done', 'failed', 'escalated', 'stopped' or 'canceled'"
    " [type=literal_error, input_value=42, input_type=int]"
)


def _record_status(run_id: str, status: object) -> None:
    connection = sqlite3.connect(RUNS_DB)
    connection.row_factory = sqlite3.Row
    try:
        query = "SELECT * FROM events WHERE run_id = ? AND kind = 'run_upsert' ORDER BY run_seq DESC LIMIT 1"
        row = dict(connection.execute(query, (run_id,)).fetchone())
        top = connection.execute("SELECT MAX(run_seq) FROM events WHERE run_id = ?", (run_id,)).fetchone()[0]
        del row["seq"]
        row["run_seq"] = top + 1
        row["payload"] = json.dumps({**json.loads(row["payload"]), "status": status})
        columns = ", ".join(row)
        marks = ", ".join("?" for _ in row)
        connection.execute(f"INSERT INTO events ({columns}) VALUES ({marks})", tuple(row.values()))
        connection.commit()
    finally:
        connection.close()


def _runstore(runs, bad_status):
    runstore = controller(runs=runs)
    if bad_status is not None:
        _record_status("r1", bad_status)
    return runstore


def _seen(result):
    if isinstance(result, RunRecorded):
        return RunRecorded({key: result.run[key] for key in SHOWN})
    if isinstance(result, RecordedUnreadable):
        return RecordedUnreadable("\n".join(line for line in result.reason.splitlines() if "errors.pydantic.dev" not in line))
    return result


@pytest.mark.parametrize("given, when, then", [
    pytest.param(
        ((RecordedRunSeed("r1"),), None), WHEN,
        RunRecorded({"id": "r1", "status": "started", "repo_dir": str(REPO), "workflow": "task", "stories": []}),
        id="recorded",
    ),
    pytest.param(((), None), WHEN, RecordedUnreadable("JournalError: run 'r1' has no events"), id="unreadable"),
    pytest.param(((RecordedRunSeed("r1"),), 42), WHEN, RecordedUnreadable(STATUS_REFUSED), id="unreadable value"),
])
def test_read_recorded_run_result(given, when, then):
    assert _seen(_runstore(*given).read_recorded_run(when)) == then
```

- [ ] **Step 2: Run it**

Run: `timeout 300 uv run pytest -q tests/modules/runstore/application/test_read_recorded_run.py`
Expected: `3 passed`. If `unreadable value` fails with `sqlite3.IntegrityError: UNIQUE constraint failed`, the `seq`
column was kept; if it shows `JournalError`, the payload is not JSON. Both are bugs in `_record_status`, not in
`unlit/`.

- [ ] **Step 3: Flip one `then` per `Result` variant and see each fail (recipe step 4)**

One at a time, edit, run Step 2's command, see the named row fail, put it back exactly as in Step 1:

- `recorded`: `"status": "done"` → fails, real `started`.
- `unreadable`: `"JournalError: run 'r2' has no events"` → fails, real names `r1`.
- `unreadable value`: `given` `((RecordedRunSeed("r1"),), None)` instead of `((RecordedRunSeed("r1"),), 42)` → fails, real `RunRecorded` (proves the bad row is what
  reaches the value path).

After putting them back, Step 2's command again gives `3 passed`.

- [ ] **Step 4: Lint**

Run: `timeout 300 uv run ruff check tests/modules/runstore/application/test_read_recorded_run.py`
Expected: `All checks passed!`

- [ ] **Step 5: Commit**

```bash
git add tests/modules/runstore/application/test_read_recorded_run.py
git commit -m "tests(runstore): read_recorded_run runs the real code" -m "The real value refusal is pydantic's ValidationError of a run_upsert row whose status is 42, inserted after the seed; the row compares the reason without pydantic's versioned URL line, and the recorded row compares five fields of the replayed run." -m "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
Plan-Hash: $(git log -1 --format=%B -- docs/superpowers/plans/rc-21-tests-runstore-c4f36589.md | sed -n 's/^Plan-Hash: //p')"
```

---

### Task 3: `record_comment_failure` runs the real code

**Files:**
- Modify (rewrite whole file): `tests/modules/runstore/application/test_record_comment_failure.py`

**Interfaces:**
- Consumes: `RecordedRunSeed`, `controller(**given) -> RunstoreController` from
  `tests/modules/runstore/application/wired.py`; `NOW`, `REPO` from `tests/fakes/edges.py`; contract
  `EnqueueComment(run_id, key, card_id, now, body)`, `HoldRun(repo_dir, run_id)`, `RunHeld(token)`,
  `ReleaseRun(token)`, `Recorded()`, `RecordCommentFailure(key)`, `FailureCounted(attempts, limit)`,
  `RecordRefused(kind, message)`.
- Produces: nothing other tasks use.

- [ ] **Step 1: Rewrite the file**

Replace the whole file `tests/modules/runstore/application/test_record_comment_failure.py` with:

```python
"""Use case: count a failed post of a queued board comment."""
import pytest

from tests.fakes.edges import NOW, REPO
from tests.modules.runstore.application.wired import RecordedRunSeed, controller
from unlit.modules.runstore.contract import (
    EnqueueComment,
    FailureCounted,
    HoldRun,
    RecordCommentFailure,
    Recorded,
    RecordRefused,
    ReleaseRun,
    RunHeld,
)

NO_RUN = "this process holds no run to record into: a run's records are written by the process that runs it"
WHEN = RecordCommentFailure("k1")


def _queue(runstore, queued, prior_failures):
    if queued:
        assert runstore.enqueue_comment(EnqueueComment("r1", "k1", "c1", NOW, "body")) == Recorded()
    for attempts in range(1, prior_failures + 1):
        assert runstore.record_comment_failure(RecordCommentFailure("k1")) == FailureCounted(attempts, 3)


def _record(runstore, given, when):
    held, queued, prior_failures = given
    if not held:
        return runstore.record_comment_failure(when)
    hold = runstore.hold_run(HoldRun(REPO, "r1"))
    assert isinstance(hold, RunHeld), hold
    try:
        _queue(runstore, queued, prior_failures)
        return runstore.record_comment_failure(when)
    finally:
        runstore.release_run(ReleaseRun(hold.token))


@pytest.mark.parametrize("given, when, then", [
    pytest.param((True, True, 1), WHEN, FailureCounted(2, 3), id="counted"),
    pytest.param((True, False, 0), WHEN, FailureCounted(0, 3), id="unknown key"),
    pytest.param((False, False, 0), WHEN, RecordRefused("NoRunOpenError", NO_RUN), id="refused no run"),
])
def test_record_comment_failure_result(given, when, then):
    assert _record(controller(runs=[RecordedRunSeed("r1")]), given, when) == then
```

Check the import order with ruff in Step 4; if `I001` reports the contract names out of order, run
`timeout 300 uv run ruff check --fix tests/modules/runstore/application/test_record_comment_failure.py` and keep its
order.

- [ ] **Step 2: Run it**

Run: `timeout 300 uv run pytest -q tests/modules/runstore/application/test_record_comment_failure.py`
Expected: `3 passed`.

- [ ] **Step 3: Flip one `then` per `Result` variant and see each fail (recipe step 4)**

One at a time, edit, run Step 2's command, see the named row fail, put it back exactly as in Step 1:

- `counted`: `FailureCounted(1, 3)` → fails, real `FailureCounted(attempts=2, limit=3)`.
- `refused no run`: `given` `(True, False, 0)` → fails, real `FailureCounted(0, 3)` (proves the refusal comes from no
  hold).

After putting them back, Step 2's command again gives `3 passed`.

- [ ] **Step 4: Lint**

Run: `timeout 300 uv run ruff check tests/modules/runstore/application/test_record_comment_failure.py`
Expected: `All checks passed!`

- [ ] **Step 5: Commit**

```bash
git add tests/modules/runstore/application/test_record_comment_failure.py
git commit -m "tests(runstore): record_comment_failure runs the real code" -m "Each row seeds r1; the held rows hold it, queue and count through the real outbox, and release the hold in a finally." -m "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
Plan-Hash: $(git log -1 --format=%B -- docs/superpowers/plans/rc-21-tests-runstore-c4f36589.md | sed -n 's/^Plan-Hash: //p')"
```

---

### Task 4: `open_boards_folder` and `open_run_folder` run the real code

**Files:**
- Modify (rewrite whole file): `tests/modules/runstore/application/test_open_boards_folder.py`
- Modify (rewrite whole file): `tests/modules/runstore/application/test_open_run_folder.py`

**Interfaces:**
- Consumes: `UNLIT: Path`, `controller(**given) -> RunstoreController` from
  `tests/modules/runstore/application/wired.py` (Task 1).
- Produces: nothing other tasks use.

`given` is the path of a plain file `_in_the_way` writes (its parents made) before the call, or `None`. `made` is whether
the folder is a folder on disk after the call; it replaces the old `calls` column.

- [ ] **Step 1: Rewrite `test_open_boards_folder.py`**

Replace the whole file `tests/modules/runstore/application/test_open_boards_folder.py` with:

```python
"""Use case: make the boards folder in the data folder."""
import pytest

from tests.modules.runstore.application.wired import UNLIT, controller
from unlit.modules.runstore.contract import FolderOpened, FolderRefused, OpenBoardsFolder

BOARDS = UNLIT / "boards"


def _in_the_way(path):
    if path is not None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("")


@pytest.mark.parametrize("given, when, then, made", [
    pytest.param(None, OpenBoardsFolder(), FolderOpened(BOARDS), True, id="opened"),
    pytest.param(
        UNLIT, OpenBoardsFolder(), FolderRefused("NotADirectoryError", f"[Errno 20] Not a directory: '{BOARDS}'"), False,
        id="refused",
    ),
])
def test_open_boards_folder_result(given, when, then, made):
    runstore = controller()
    _in_the_way(given)
    assert (runstore.open_boards_folder(when), BOARDS.is_dir()) == (then, made)
```

- [ ] **Step 2: Rewrite `test_open_run_folder.py`**

Replace the whole file `tests/modules/runstore/application/test_open_run_folder.py` with:

```python
"""Use case: make a run's folder in the run tree."""
import pytest

from tests.modules.runstore.application.wired import UNLIT, controller
from unlit.modules.runstore.contract import FolderOpened, FolderRefused, OpenRunFolder

RUN_FOLDER = UNLIT / "runs" / "R"


def _in_the_way(path):
    if path is not None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("")


@pytest.mark.parametrize("given, when, then, made", [
    pytest.param(None, OpenRunFolder("R"), FolderOpened(RUN_FOLDER), True, id="opened"),
    pytest.param(
        RUN_FOLDER, OpenRunFolder("R"), FolderRefused("FileExistsError", f"[Errno 17] File exists: '{RUN_FOLDER}'"), False,
        id="refused",
    ),
])
def test_open_run_folder_result(given, when, then, made):
    runstore = controller()
    _in_the_way(given)
    assert (runstore.open_run_folder(when), RUN_FOLDER.is_dir()) == (then, made)
```

- [ ] **Step 3: Run both files**

Run: `timeout 300 uv run pytest -q tests/modules/runstore/application/test_open_boards_folder.py tests/modules/runstore/application/test_open_run_folder.py`
Expected: `4 passed`.

- [ ] **Step 4: Flip one `then` per `Result` variant and see each fail (recipe step 4)**

One at a time, edit, run Step 3's command, see the named row fail, put it back exactly as in Steps 1 and 2:

- boards `opened`: `FolderOpened(UNLIT / "board")` → fails, real `.../boards`.
- boards `refused`: `given` `None` → fails, real `FolderOpened` and a made folder.
- run `opened`: `made` `False` → fails, the real folder is on disk.
- run `refused`: kind `"NotADirectoryError"` → fails, real `FileExistsError`.

After putting them back, Step 3's command again gives `4 passed`.

- [ ] **Step 5: Lint**

Run: `timeout 300 uv run ruff check tests/modules/runstore/application/`
Expected: `All checks passed!`

- [ ] **Step 6: Commit**

```bash
git add tests/modules/runstore/application/test_open_boards_folder.py tests/modules/runstore/application/test_open_run_folder.py
git commit -m "tests(runstore): open_boards_folder and open_run_folder run the real code" -m "The real LocalRunTree makes the folder in the sandbox; each refusal is a real file in the way, with Linux's message. The boards refusal keeps NotADirectoryError by a file at the data folder, the boards folder's parent." -m "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
Plan-Hash: $(git log -1 --format=%B -- docs/superpowers/plans/rc-21-tests-runstore-c4f36589.md | sed -n 's/^Plan-Hash: //p')"
```

---

### Task 5: Prove the batch (recipe step 8) and the gates; the card's commit

**Files:** none changed unless a check below fails.

- [ ] **Step 1: The ids are the same 15**

Run:

```bash
timeout 300 uv run pytest --collect-only -q tests/modules/runstore/application/test_{list_checkpoint_cards,show_open_checkpoint,read_recorded_run,record_comment_failure,open_boards_folder,open_run_folder}.py | grep '::' > /tmp/rc21-after.txt
wc -l < /tmp/rc21-after.txt
```

Expected: `15`, and these exact lines in `/tmp/rc21-after.txt`:

```
tests/modules/runstore/application/test_list_checkpoint_cards.py::test_list_checkpoint_cards_result[shown]
tests/modules/runstore/application/test_list_checkpoint_cards.py::test_list_checkpoint_cards_result[refused]
tests/modules/runstore/application/test_show_open_checkpoint.py::test_show_open_checkpoint_result[none]
tests/modules/runstore/application/test_show_open_checkpoint.py::test_show_open_checkpoint_result[shown]
tests/modules/runstore/application/test_show_open_checkpoint.py::test_show_open_checkpoint_result[refused]
tests/modules/runstore/application/test_read_recorded_run.py::test_read_recorded_run_result[recorded]
tests/modules/runstore/application/test_read_recorded_run.py::test_read_recorded_run_result[unreadable]
tests/modules/runstore/application/test_read_recorded_run.py::test_read_recorded_run_result[unreadable value]
tests/modules/runstore/application/test_record_comment_failure.py::test_record_comment_failure_result[counted]
tests/modules/runstore/application/test_record_comment_failure.py::test_record_comment_failure_result[unknown key]
tests/modules/runstore/application/test_record_comment_failure.py::test_record_comment_failure_result[refused no run]
tests/modules/runstore/application/test_open_boards_folder.py::test_open_boards_folder_result[opened]
tests/modules/runstore/application/test_open_boards_folder.py::test_open_boards_folder_result[refused]
tests/modules/runstore/application/test_open_run_folder.py::test_open_run_folder_result[opened]
tests/modules/runstore/application/test_open_run_folder.py::test_open_run_folder_result[refused]
```

These are the 15 ids the files collected before this card (checked while planning).

- [ ] **Step 2: No old rig is left in the six files**

Run:

```bash
grep -nE 'helpers|FakeRunReads|FakeRunHolds|Mock|StoreFolders|\bcall\b|StoreBusyError|RefusedValueError' \
  tests/modules/runstore/application/test_{list_checkpoint_cards,show_open_checkpoint,read_recorded_run,record_comment_failure,open_boards_folder,open_run_folder}.py
```

Expected: no output (exit status 1).

- [ ] **Step 3: Durations**

Run: `timeout 300 uv run pytest -q --durations=10 tests/modules/runstore/application/test_{list_checkpoint_cards,show_open_checkpoint,read_recorded_run,record_comment_failure,open_boards_folder,open_run_folder,wired}.py`
Expected: all pass; no test over 1 s. Any test over 1 s is named in the report with its time.

- [ ] **Step 4: The architecture meta-tests (the test map names these ids)**

Run: `timeout 300 uv run pytest -q tests/architecture`
Expected: all pass (`test_map_rows_name_real_tests.py` included: every id named in `docs/project/engine-test-map/` still
exists).

- [ ] **Step 5: The three gates**

Run each:

```bash
timeout 900 uv run pytest -q
timeout 300 uv run ruff check
timeout 300 uv run xarch check --strict
```

Expected: all green. A failure here is fixed in the task that owns the file, then this step is run again.

- [ ] **Step 6: The card's commit**

The card's commit names the disagreements of spec section 3. Make it an empty commit if nothing changed since Task 4:

```bash
git commit --allow-empty -m "tests(runstore): six runstore use cases run the real code" -m "list_checkpoint_cards, record_comment_failure, open_boards_folder, open_run_folder, read_recorded_run and show_open_checkpoint run the real RunstoreController over DbRunReads, DbRunHolds and LocalRunTree, with real SQLite and folders in the sandbox. Every id is kept.

Where the code and the plan disagree, the code wins:
- RecordedRunSeed has no lease, phases or events; these rows need only id and checkpoints, and no field is added.
- A store busy refusal cannot be made fast (the real busy timeout is 30 s); the refused rows of list_checkpoint_cards and show_open_checkpoint use a runs.db written by a newer unlit, refused with StoreSchemaError instead of StoreBusyError.
- A real checkpoint's seq starts at 0, at NOW of tests/fakes/edges.py.
- The real value refusal is pydantic's ValidationError, not a ValueError 'bad line'.
- The boards refusal keeps NotADirectoryError by a file at the data folder, the boards folder's parent." -m "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
Plan-Hash: $(git log -1 --format=%B -- docs/superpowers/plans/rc-21-tests-runstore-c4f36589.md | sed -n 's/^Plan-Hash: //p')"
```

Check with `git log -1 --format=%B` that the last line reads `Plan-Hash: <8 hex>`.

---

## Self-review (run while planning)

1. **Spec coverage.** 4.1 → Task 1 Step 5; 4.2 → Task 1 Step 6; newer-store helper in `wired.py` with a test in
   `test_wired.py` (two files use it) → Task 1 Steps 1-4; 4.3 → Task 2; 4.4 → Task 3; 4.5 and 4.6 → Task 4; section 5
   recipe step 4 → the flip steps of Tasks 1-4; recipe step 8 → Task 5 Steps 1, 3, 4; section 6 (setup failures fail
   at setup) → Task 3's setup asserts and `wired`'s own seed check; section 8 (test map unchanged) → Task 5 Step 4;
   section 9 → Task 5 Step 6. Section 7 (out of scope): nothing is deleted, `helpers.py` and the fakes stay.
2. **Placeholders.** None; the `Plan-Hash` value is read at commit time by the command given, as the run requires.
3. **Types.** `UNLIT`, `RUNS_DB`, `NEWER_REFUSAL`, `newer_store()` are defined in Task 1 and used with those names in
   Tasks 2 and 4. `controller(runs=...)` and `RecordedRunSeed(id, checkpoints=...)` match `wired.py` as landed.
4. **Review Focus.** Each of the five lines names the task and test that pins it.
<!-- task-pipeline: validated -->
