# RC.25 tests(runstore): runs, status run the real code: design

Card `c2a9ebf5` (milestone M09 Real-code tests, story SD Runstore onto real code). Plan: Story D, Task 25 of
`docs/superpowers/plans/2026-12-09-real-code-tests.md`, and its "The migration recipe". Parent spec:
`docs/superpowers/specs/2026-12-09-real-code-tests-design.md`, called **RCT** below. Neither file is in this checkout's
tree. Read them with `git show f649c345:<path>` (the branch `docs/real-code-tests-spec` points at the same commit).
Blocked by RC.24 (`acae62e8`); its commit `aac7c0d5` and RC.23's (`9fefe4d0`) are the precedent to copy:
`test_request_control.py::running(...)` and `test_find_live_claim.py::elsewhere(...)` for a lease made by a second
wired program, `test_events.py` for `bad_event`, `newer_store()` and a `RUNS_DB` that is not a database.

## 1. Goal

Move `tests/modules/runstore/application/test_runs.py` (216 lines, 23 ids) and `test_status.py` (237 lines, 24 ids) off
the old rig (`helpers.controller` over `FakeRunsReader`, `FakeStatusReader`, `FakeRepoFolders`, `FakeProcesses`,
`FakeClock`, paths `/work/repo`, `/d/runs.db`) onto `wired(...)` / `controller(...)` of
`tests/modules/runstore/application/wired.py`, so every row runs the real `RunstoreController` over the real
`RunsService` / `DbRunsReader`, `StatusService` / `DbStatusReader` and `LocalRepoFolders`, with real SQLite and real
folders under `SANDBOX`. 43 ids are kept; 4 are dropped by name (section 3). The card fits one sitting; no split.

## 2. Inherited constraints

- RCT 4.2-4.4 (lines 230-298): `FakeRunsReader` and `FakeStatusReader` are fakes of own code over SQLite;
  `FakeRepoFolders` is a disk fake. Their real implementations run.
- RCT 4.1 / 3.1 (lines 53-91, 215-228): only the ten edge fakes (`FakeClock`, `FakeProcesses` among them) plus
  `Mock(spec=Reexec)`; no new `Fake*` class, no fake or spec mock of own code, disk or SQLite. `FakeClock.reads` and
  `FakeProcesses` are edges and may be asserted on / scripted (through `wired(...).fakes` and `wired(alive=, host=)`).
- RCT 5.3 (lines 364-401): paths under `SANDBOX` (`REPO`, `DATA` of `tests/fakes/edges.py`); `wired(**given)` writes
  the starting state through the real controller; a needed keyword or helper is added to the module's `wired.py`.
- RCT 7 (lines 457-474): a test keeps its path, its function name and its row ids; an id that goes is named in the
  commit body under `Dropped:`; an assertion on an own-code fake becomes one on the `Result`, on a real read, or on an
  edge fake.
- RCT 8 (lines 476-493): any test over 1 s is fixed or named in the report.
- Plan: Story D interfaces paragraph, the recipe, the Global Constraints and Review Focus bind this card.
- Card rules: no `#` comments in `tests/`; docstrings state the contract only; no wall clock; `uv run xarch where
  <path>` before creating or editing; `tests/scenario/`, `tests/soak/`, the profile and
  `tests/architecture/test_rules.py` are not edited; the three gates green.
- `xarch where` (integration tier): these files may import `bootstrap/`, the runstore controller, `contract/`,
  `domain/`, `tests/fakes/` and `tests/modules/runstore/`; never runstore `adapters/`.

## 3. Where the code and the plan disagree (the code wins)

1. **A busy read cannot be made fast.** `StoreBusyError` comes only after `BUSY_TIMEOUT_SECONDS = 30`
   (`unlit/modules/runstore/adapters/runs_database.py`). Dropped, as RC.24 did:
   - `test_runs.py::test_runs[store-busy]`: moved to
     `tests/modules/runstore/adapters/test_runs_database.py::test_reading_turns_an_operational_error_into_a_store_error[busy]`
   - `test_status.py::test_status[store-busy]`: moved to the same adapter test.
2. **No corrupt journal on the status path.** `CorruptJournalError` is raised only by `adapters/journal_file.py`, which
   `DbStatusReader` does not use; it turns a journal/value error into an `unreadable` integrity instead. Dropped:
   - `test_status.py::test_status[corrupt-journal]`: fake-only.
3. **No `ValueError` that is no refusal leaves a read.** `RunsDatabase.reading()` turns every `ValueError` into
   `RefusedValueError`, so no real read raises a bare `ValueError`. Dropped:
   - `test_runs.py::test_a_value_error_that_is_no_refusal_propagates`: moved to
     `tests/modules/runstore/application/test_record_phase.py::test_a_value_error_from_the_journal_propagates`
     (a real non-refusal `ValueError` that propagates out of the controller).
   Its Findings are re-pointed (section 5).
4. **`RecordedRunSeed` has no lease, phase or events field and no `started_at`** (the plan names lease, phases,
   events). Seeds are released after recording, so a seeded run has no lease and its integrity is `compared` (CLEAN),
   never `no events`. Ordering needs no `started_at`: with every `started_at` NULL, `list_runs` and the status default
   order by `id DESC`, so `run-c` > `run-b` > `run-a`. A lease is made in the test file by a second wired program
   (section 4.3), not by a seed field.
5. **The rows' `validation` kind is `ValidationError`, not `ValueError`**, and its text is pydantic's real message for
   the bad row, computed, not hand-written.
6. **The unhandled error is real.** `RUNS_DB` holding bytes that are not a database raises `sqlite3.DatabaseError`
   (`file is not a database`), not `RuntimeError("boom")`. Both tests keep their names.
7. **`reader.calls` goes** (an own-code fake): `test_one_now_judges_the_whole_listing` keeps the clock read once and
   the live flags.
8. **No fake, port test or `LEGACY_RUNSTORE` entry goes in this card.** After it, `FakeRunsReader` and
   `FakeStatusReader` are still named by `helpers.py` and `test_recording_reads.py`; `FakeRepoFolders`, `FakeProcesses`
   and `FakeClock` by others. Task 28 deletes them.

The commit message and the report name each of these.

## 4. Observable behaviour

Both files import from `tests.modules.runstore.application.wired` and `tests.fakes.edges` (`NOW`, `HERE`, `REPO`,
`SANDBOX`), never from `helpers`, and no longer import `FakeRunsReader`, `ListedRun`, `FakeStatusReader`, `StoredRun`,
`FakeRepoFolders`, `FakeProcesses`, `FakeClock`, `EventCheck`, `StoreBusyError`, `CorruptJournalError` or
`RefusedValueError`. `OTHER = SANDBOX / "other"`, `MISSING = SANDBOX / "missing"`, `A_FILE = SANDBOX / "file"` (written
by the row's setup). Paths in expected messages and payloads are the real ones `LocalRepoFolders` gives (resolved; if
the sandbox sits under a symlink, the expected text uses `.resolve()`).

### 4.1 `wired.py` additions

`uv run xarch where tests/modules/runstore/application/wired.py` first. `run_row()` is unchanged for a seed that sets
none of the new fields (so earlier cards' tests are untouched).

- `RecordedRunSeed.config: Mapping[str, object] | None = None`: when set, `run_row()` adds `"config": dict(config)`
  (`RunConfig` keys, e.g. `story_id`, `isolation_warning`).
- `RecordedRunSeed.phases: tuple[tuple[str, str, PhaseEntry], ...] = ()` (story id, card id, phase) and
  `attempts: tuple[tuple[str, str, str, Mapping[str, object]], ...] = ()` (story id, card id, phase name, attempt as
  `Attempt.model_dump(mode="json")`): `_record` records them after the subtasks through `RecordPhase` and
  `RecordAttempt`, each asserted `Recorded`. A phase or attempt under a card the seed has no subtask for raises
  `AssertionError` naming the seed (as `strays` does).
- `rewrite_run(run_id: str, **columns: object) -> None`: set the given columns of `RUNS_DB`'s `runs` row `run_id` with
  plain `sqlite3` (foreign keys off), for a row the controller never writes; a `run_id` with no row raises
  `LookupError`, nothing written; the connection is closed. Used for `project_id` naming no `projects` row and for a
  `status` outside the seven. Docstrings state the contract only.

### 4.2 Shared given

- `SEEDS`: `run-a` and `run-c` in `REPO`, `run-b` in `OTHER`, all `started`, task workflow.
- `TREE_SEED(run_id, **)`: one story `story-1`, one subtask `card-1`, one phase `implement` (`started`, `started_at`
  `NOW`), one attempt `n=1` status `ok`; `ROWS = [{"story": "story-1", "subtask": "card-1", "phase": "implement",
  "attempt": 1, "state": "ok"}]`. Exact `PhaseEntry`/attempt shapes as `test_record_phase.py` / `test_record_row.py`
  build them.
- `as_of_seq` and `store_id` in an expected payload are read from the same store, not hand-written: `as_of_seq` is the
  `head` of `ShowEvents` on the wired program, `store_id` the one a second real read answers. The row's `then` stays a
  literal `RunsShown(...)` / `StatusShown(...)` / `...Refused(...)` (the `xarch` scenario-coverage guard needs it); the
  test fills those two keys after the call. The status `stories` are the seed's own values in the status tree's shape.
- A lease: a test-local `running(run_id, *, host="elsewhere", pid=41, now=NOW, alive=None, accepting=True,
  claims=(), request=None)` copying `test_request_control.py::running`: program A `wired(host=, now=, alive=)`;
  `HoldRun(REPO, run_id, claims)`; record the run row (and the tree seed when asked); `SetLeaseHolder(pid)`; when
  `request` is given, `RequestControl(run_id, request, REPO)` from a program at `now` while live; when not
  `accepting`, `ApplyControls(... StopSignal())`; `HandOffRun`, `ReleaseRun`. The lease stays with `acquired_at =
  heartbeat_at = now`. A lease's age is the reading program's `now` minus the holder's. When a test makes two leases,
  the second program's `FakeIdSource` repeats the first's tokens: spend ids as `test_find_live_claim.py` does if the
  hold refuses.

### 4.3 `test_runs.py` (23 ids before, 21 kept)

Lease views are `lease_fields` of the real lease: `{"live", "pid", "host", "heartbeat_at", "accepting"}`. A row's
entry is compared on `id`, `repo_dir`, `project` and `lease`, and the first entry of `project-listing` in full
(`workflow` `task`, `base_branch` `main`, `branch_prefix` `t`, `status` `started`, `started_at` `None`,
`milestone_id` `None`, `progress` 0 of 0 stories and subtasks, `project` the real projects row).

| Id | Given | When | Then |
|---|---|---|---|
| `project-listing` | `SEEDS` | `ListRuns(REPO, False, None, None)` | `RunsShown`: `run-c`, `run-a` |
| `empty-project` | `run-b` in `OTHER` only | `ListRuns(REPO, False, None, None)` | `RunsShown`: no runs |
| `all-projects-asks-no-folder` | `SEEDS` | `ListRuns(MISSING, True, None, None)` | `RunsShown`: `run-c`, `run-b`, `run-a` |
| `live-lease-fresh-here` | `running("run-c", host=HERE)` | read at `NOW + 5 s`, `alive={41: True}` | `run-c` lease live |
| `live-lease-boundary-30s` | as above | read at `NOW + 30 s`, `alive={41: True}` | lease live |
| `live-lease-other-host-unprobed` | `running("run-c", host="other-host", pid=99)` | read at `NOW + 5 s`, `alive={}` | lease live (an unscripted pid would raise `KeyError`) |
| `live-lease-not-accepting` | `running("run-c", host=HERE, accepting=False)` | `NOW + 5 s`, `alive={41: True}` | lease live, `accepting` False |
| `dead-lease-stale` | `running("run-c", host=HERE)` | `NOW + 31 s`, `alive={41: True}` | lease not live, fields filled |
| `dead-lease-dead-pid-here` | as above | `NOW + 5 s`, `alive={41: False}` | lease not live |
| `one-now-for-the-listing` | `run-c` leased at `NOW`, `run-a` leased at `NOW - 1 s`, both `HERE` | `NOW + 30 s`, `alive={41: True}` | `run-c` live, `run-a` not live |
| `limit-zero` | `newer_store()` | `ListRuns(REPO, False, 0, None)` | `RunsRefused("CliError", "--limit must be at least 1, got 0")` |
| `limit-negative` | `newer_store()` | limit `-1` | `RunsRefused("CliError", "--limit must be at least 1, got -1")` |
| `before-without-limit` | `newer_store()` | `ListRuns(REPO, False, None, "run-a")` | `RunsRefused("CliError", "--before requires --limit")` |
| `repo-dir-missing` | nothing | `ListRuns(MISSING, False, None, None)` | `RunsRefused("RepoDirError", f"--repo-dir '{MISSING}' is not a directory (resolved to {MISSING})")` |
| `repo-dir-is-a-file` | `A_FILE` written | `ListRuns(A_FILE, ...)` | `RunsRefused("RepoDirError", ...)` with `A_FILE` |
| `unknown-cursor` | `SEEDS` | `ListRuns(REPO, False, 1, "yesterday")` | `RunsRefused("UnknownRunError", "--before 'yesterday' is neither a run id nor an ISO 8601 timestamp (pass the last run id of the previous page)")` |
| `store-schema` | `newer_store()` | `ListRuns(REPO, True, None, None)` | `RunsRefused("StoreSchemaError", NEWER_REFUSAL)` |
| `validation` | `run-a`, then `rewrite_run("run-a", status="bogus")` | `ListRuns(REPO, True, None, None)` | `RunsRefused("ValidationError", <pydantic's text for that row>)` |

The three `CliError` rows give `newer_store()`: had anything been read, the answer would be `StoreSchemaError`.
`repo-dir-missing` / `repo-dir-is-a-file` give nothing to read, and the refusal kind is `RepoDirError`, not a read's.

- `test_one_now_judges_the_whole_listing`: the `one-now-for-the-listing` given; `w = wired(now=NOW + 30 s,
  alive={41: True})`; `reads0 = w.fakes.clock.reads`; list `REPO`. Then `w.fakes.clock.reads - reads0 == 1` and the
  live flags in order are `[True, False]`.
- `test_the_first_run_listed_is_the_one_status_defaults_to`: `run-a`, `run-c` in `REPO`; one program; the first
  listed id and `status(ShowStatus(None, REPO))`'s run id are both `run-c`.
- `test_an_error_the_controller_does_not_handle_propagates`: `UNLIT` made, `RUNS_DB` written with bytes that are not a
  database; `runs(ListRuns(REPO, True, None, None))` raises `sqlite3.DatabaseError` matching `not a database`.

### 4.4 `test_status.py` (24 ids before, 22 kept)

`_data(run_id, *, rows=ROWS, control=NO_CONTROL, integrity=CLEAN, warnings=(), story_id=None, stories=...)` gives the
expected payload; the header is the real run row (`workflow` `task`, `repo_dir` as recorded, `base_branch` `main`,
`branch_prefix` `t`, `status` `started`, `started_at` `None`, `story_id`). `CLEAN = {"checked": True, "reason": None,
"mismatches": []}`, `LIVE = {"checked": False, "reason": "lease is live", "mismatches": []}`. Control lease views are
`lease_fields` plus `acquired_at`.

| Id | Given | When | Then |
|---|---|---|---|
| `by-id-in-project` | `TREE_SEED("run-a")` in `REPO` | `ShowStatus("run-a", REPO)` | `StatusShown`, rows `ROWS`, integrity CLEAN |
| `latest-of-project` | tree seeds `run-a`, `run-c` in `REPO`, `run-b` in `OTHER` | `ShowStatus(None, REPO)` | `StatusShown` of `run-c` |
| `machine-wide-asks-no-folder` | tree seed `run-b` in `OTHER`, `OTHER` then removed | `ShowStatus("run-b", None)` | `StatusShown` of `run-b` |
| `machine-wide-without-a-projects-row` | tree seed `run-b`, then `rewrite_run("run-b", project_id=<no row>)` | `ShowStatus("run-b", None)` | `StatusShown` of `run-b` |
| `no-id-no-folder-is-the-current-folder` | tree seed `run-a`; `monkeypatch.chdir(REPO)` | `ShowStatus(None, None)` | `StatusShown` of `run-a` |
| `died-before-first-phase` | `RecordedRunSeed("run-a")` (no stories) | `ShowStatus("run-a", REPO)` | `StatusShown`, stories `[]`, rows `[]` |
| `story-run` | tree seed with `config={"story_id": "story-1"}` | by id | header `story_id` `story-1` |
| `isolation-warning` | tree seed with `config={"isolation_warning": "fell back to direct"}` | by id | warnings `["fell back to direct"]` |
| `live-local-lease` | `running("run-a", host=HERE, claims=("card:card-1",), request="pause")` with the tree | read at `NOW + 5 s`, `alive={41: True}` | control lease live, requests `[pause at NOW]`, claims `["card:card-1"]`; integrity LIVE |
| `stale-lease-claims-hidden` | as above | `NOW + 31 s` | lease not live, the request kept, claims `[]`; integrity CLEAN |
| `dead-pid-local-lease-is-not-live` | `running(..., claims=("card:card-1",))`, no request | `NOW + 5 s`, `alive={41: False}` | lease not live, requests `[]`, claims `[]`; CLEAN |
| `fresh-lease-of-another-host-is-live-without-a-probe` | `running(host="other-host", pid=99, claims=("card:card-1",))` | `NOW + 5 s`, `alive={}` | lease live, claims shown; LIVE |
| `heartbeat-exactly-30s-is-live` | `running(host=HERE)` | `NOW + 30 s`, `alive={41: True}` | lease live; LIVE |
| `unknown-in-project` | tree seed `run-b` in `OTHER` | `ShowStatus("run-b", REPO)` | `StatusRefused("UnknownRunError", f"run 'run-b' is not in the projection for {REPO} (`unlit runs` lists the ones that are)")` |
| `no-run-in-project` | as above | `ShowStatus(None, REPO)` | `StatusRefused("UnknownRunError", f"no run has been recorded for {REPO}, ...")` (text unchanged but the path) |
| `unknown-machine-wide` | nothing | `ShowStatus("run-x", None)` | `StatusRefused("UnknownRunError", "run 'run-x' is not in the projection (`unlit runs --all-projects` lists the ones that are)")` |
| `repo-dir-missing` | nothing | `ShowStatus(None, MISSING)` | `StatusRefused("RepoDirError", ...)` with `MISSING` |
| `repo-dir-is-a-file` | `A_FILE` written | `ShowStatus(None, A_FILE)` | `StatusRefused("RepoDirError", ...)` with `A_FILE` |
| `repo-dir-refused-even-with-a-run-id` | tree seed `run-a` | `ShowStatus("run-a", MISSING)` | `StatusRefused("RepoDirError", ...)` (the run exists: only the folder refuses) |
| `store-schema` | `newer_store()` | `ShowStatus("run-a", None)` | `StatusRefused("StoreSchemaError", NEWER_REFUSAL)` |
| `validation` | tree seed `run-a`, then `rewrite_run("run-a", status="bogus")` | `ShowStatus("run-a", None)` | `StatusRefused("ValidationError", <pydantic's text>)` |

`test_an_error_the_controller_does_not_handle_propagates`: `RUNS_DB` not a database; `status(ShowStatus("run-a",
None))` raises `sqlite3.DatabaseError` matching `not a database`.

If `rewrite_run(..., project_id=...)` or `status="bogus"` is refused by a trigger or does not reach the path its id
names (recipe step 4), the row is not kept alive by a fake: report it and drop it by name.

## 5. Map rows and Findings

- `docs/project/engine-test-map/test_cli.md:516`: the rows listed become `store-schema`, `validation`; add that a busy
  store's kind is `D::test_reading_turns_an_operational_error_into_a_store_error` row `busy` (`D` is declared at line
  439).
- `test_cli.md:1026` (verdict `left`): reword so it no longer names `I::test_status` rows `corrupt-journal` and
  `store-busy`: `unlit` has no journal file, so `status` has no corrupt-journal refusal; the busy read is `D`'s row.
- `test_cli.md:1027`: "row `store-busy` of `I`" becomes `D::test_reading_turns_an_operational_error_into_a_store_error`
  row `busy`; replace `I::test_status` in its test column by that `D` test.
- Finding 30 (`test_cli.md:84-90`), README Finding 170 (`README.md:800-807`) and `docs/project/engine-deviations.md:1207`:
  the closing test becomes
  `tests/modules/runstore/application/test_record_phase.py::test_a_value_error_from_the_journal_propagates` (with
  `tests/modules/runstore/adapters/test_runs_database.py::test_reading_turns_a_value_error_into_a_refusal_that_keeps_its_name`
  for the refusal side). `tests/architecture/test_findings_name_their_closing.py` stays green.
- Unchanged and still true: Finding 12 (`test_cli.md:33-35`), row 705 (each run its own lease, the clock read once),
  `test_cli_read_only.md:60` (`machine-wide-without-a-projects-row`, kept).
- `grep -rn "store-busy\|corrupt-journal\|test_a_value_error_that_is_no_refusal_propagates" docs/project` afterwards
  names no dropped `I::`/`IR::` id.

## 6. Tests that prove it (tier and why)

All are integration tier (`tests/modules/runstore/application/`): they drive the real controller through the program
wired by `bootstrap/` over the edge fakes, the tier the plan assigns to application use cases.

- `test_runs.py::test_runs[...]` 18 rows, `test_one_now_judges_the_whole_listing`,
  `test_the_first_run_listed_is_the_one_status_defaults_to`, `test_an_error_the_controller_does_not_handle_propagates`
  (section 4.3): 21 ids.
- `test_status.py::test_status[...]` 21 rows, `test_an_error_the_controller_does_not_handle_propagates` (section 4.4):
  22 ids.
- The new `wired.py` fields and `rewrite_run` get no test of their own: support code whose users are the rows above,
  each seen failing with its outcome flipped (recipe step 4). Earlier cards' tests over `wired.py` stay green.

Recipe step 4 applies to every row: flip one expected outcome per `Result` variant and per standalone test, read that
the failure shows the real outcome the id names, put it back. A row that passes flipped does not reach its path: fix its
given. Collected ids: 47 before, 43 after; `diff /tmp/before.txt /tmp/after.txt` shows exactly the four ids of section
3. Every test under 1 s (`--durations=10`).

## 7. Error paths and risks

- `running(...)` for `host=HERE` probes pids through `FakeProcesses`; script `os.getpid()` too if the hold probes it.
- Two leases in one test (`one-now-for-the-listing`): token clash across programs; spend ids as RC.23 did.
- `monkeypatch.chdir` and the sandbox reset are restored per test; nothing leaks through the sandbox
  (Review Focus 3).
- `rewrite_run` must leave the store readable for every other column; it writes no event.

## 8. Out of scope

- The other Story D files: `test_watch.py`, `test_logs.py` (RC.26, RC.27) and `test_recording_reads.py` (Task 23's
  file; it still names `FakeRunsReader` / `FakeStatusReader` and is not touched here; Task 28 deletes what is left).
- Deleting `FakeRunsReader`, `FakeStatusReader`, `FakeRepoFolders`, their port tests, `helpers.py`, or any
  `LEGACY_RUNSTORE` entry: Task 28 (section 3.8).
- A `lease`, `events` or `started_at` field on `RecordedRunSeed`; a fast read-busy path; any change under `unlit/` (a
  bug the real code shows is fixed with a test and, if it deviates from `am`, written up in
  `docs/project/engine-deviations.md`).
- `tests/fakes/edges.py`, `tests/fakes/scripted_agent.py`, `tests/scenario/`, `tests/soak/`, `tests/acceptance/`,
  `tests/cli/`, the profile, `tests/architecture/test_rules.py`.

## 9. For the planner

Small tasks, each green on its own: (1) `wired.py` additions (section 4.1); (2) migrate `test_runs.py`; (3) migrate
`test_status.py`; (4) map rows and Findings (section 5); then the recipe's steps 8-9 and one commit:

```bash
git add -A tests docs/project
git commit -m "tests(runstore): runs, status run the real code" -m "<section 3 bullets>" \
  -m "Dropped: tests/modules/runstore/application/test_runs.py::test_runs[store-busy]: moved to tests/modules/runstore/adapters/test_runs_database.py::test_reading_turns_an_operational_error_into_a_store_error[busy]
Dropped: tests/modules/runstore/application/test_status.py::test_status[store-busy]: moved to tests/modules/runstore/adapters/test_runs_database.py::test_reading_turns_an_operational_error_into_a_store_error[busy]
Dropped: tests/modules/runstore/application/test_status.py::test_status[corrupt-journal]: fake-only
Dropped: tests/modules/runstore/application/test_runs.py::test_a_value_error_that_is_no_refusal_propagates: moved to tests/modules/runstore/application/test_record_phase.py::test_a_value_error_from_the_journal_propagates"
```

`docs/project/engine-deviations.md` is in the `git add` because section 5 edits it. The plan carries the Global
Constraints and Review Focus of the parent plan verbatim.
