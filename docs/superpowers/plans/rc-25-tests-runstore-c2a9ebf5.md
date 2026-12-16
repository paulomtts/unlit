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

---

# RC.25 tests(runstore): runs, status run the real code Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Move `tests/modules/runstore/application/test_runs.py` and `test_status.py` off the old rig (`helpers.controller` over `FakeRunsReader`, `FakeStatusReader`, `FakeRepoFolders`, `FakeProcesses`, `FakeClock`) onto `wired(...)`, so every row runs the real `RunstoreController` over real SQLite and real folders under `SANDBOX`.

**Architecture:** `wired.py` gains three seed fields (`config`, `phases`, `attempts`) and one raw-SQLite helper (`rewrite_run`). Each test row has a `given` callable that writes the store through the real controller (or by a second wired program that leaves a lease, `running(...)`), a `program` dict that wires the reading program (`now`, `alive`), a `when` command and a literal `then` variant. `as_of_seq` and `store_id` are filled into `then` after the call from a second real read (`_filled`); in `test_runs` each listed entry is cut to the keys the expected entry names (`_cut`), so the first entry of `project-listing` is compared in full and the others on `id`, `repo_dir`, `project`, `lease`.

**Tech Stack:** Python 3.13, pytest, pydantic, SQLite (`sqlite3`), `uv`, `ruff`, `xarch`.

**Spec:** `docs/superpowers/specs/rc-25-tests-runstore-c2a9ebf5.md` (prepended above, verbatim). Parent plan: `git show f649c345:docs/superpowers/plans/2026-12-09-real-code-tests.md` (Story D, Task 25, "The migration recipe"). Parent spec: `git show f649c345:docs/superpowers/specs/2026-12-09-real-code-tests-design.md`.

## Global Constraints

Copied verbatim from the parent plan:

- Base branch `dev`; the run uses `--branch-prefix m09`.
- Each task leaves all three gates green: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`.
- No `#` comments in `unlit/` or `tests/` (tool directives stay). Docstrings state the contract only.
- `tests/scenario/` and `tests/soak/` are not edited. Nothing imports from `tests/scenario/`.
- The pinned `am` checkout (`/home/mtts/Code/agent-manager-pin`) is read, never edited.
- The profile `architecture/unlit/unlit.yaml` is edited in Task 1 and in no other task. No guard, gate or existing test
  is loosened; `tests/architecture/test_rules.py` is not edited.
- A test keeps its path, its function name and its row ids. An id that goes is named in the commit body under
  `Dropped:` as `fake-only` or `moved to <test id>` (spec, section 7).
- A fake is never added for `unlit`'s own code, disk or SQLite. The edges are the ten of the spec's section 4.1.
- A task is one sitting: every step (explore, spec, plan, implement, review) fits well inside 30 minutes. A task that
  turns out larger is split, and the split is reported; it is never finished by dropping cases.
- A row of `docs/project/engine-test-map/` that names a test a task renames or removes is updated in that task.
- An obvious bug the real code shows is fixed in the task, with a test, and written up in
  `docs/project/engine-deviations.md` when it deviates from `am`.

Card-specific (from the spec, section 2):

- `uv run xarch where <path>` before creating or editing a file. These files may import `bootstrap/`, the runstore controller, `contract/`, `domain/`, `tests/fakes/` and `tests/modules/runstore/`. They never import runstore `adapters/`, and never another module's `contract/` (`xarch` refuses `unlit.modules.runs.contract` here).
- No wall clock in a test. Every test runs in under 1 s (`--durations=10`).
- `tests/fakes/edges.py`, `tests/fakes/scripted_agent.py`, `tests/scenario/`, `tests/soak/`, `tests/acceptance/`, `tests/cli/`, the profile and `tests/architecture/test_rules.py` are not edited. Nothing under `unlit/` changes.
- The card is one commit (spec, section 9): Tasks 1-4 each end green but uncommitted; Task 5 commits everything.

## Review Focus

Copied verbatim from the parent plan:

1. A case that was scripted on a fake and has no way through real code: it must be dropped by name (`Dropped:` in the
   commit body), never silently, and never kept alive by a new fake. Owned by every batch task (recipe step 6).
2. A test that passes over real code for the wrong reason: its `given` no longer reaches the path its id names (the
   real preflight refuses earlier than the fake did). Owned by every batch task (recipe step 4: the test is first seen
   failing with the outcome flipped).
3. State leaking between tests through the sandbox folder or a module-level edge fake. Owned by Task 8
   (`test_the_sandbox_is_empty_before_every_test`).
4. `build_app(settings)` behaving differently after the seam: a real edge built twice, or a clock an adapter still
   builds for itself. Owned by Task 4 (`test_an_app_built_without_edges_runs_on_the_real_ones`).
5. The suite growing slow one batch at a time. Owned by every batch task (recipe step 8) and by Task 79.

For this card, each item maps to a step:

- Item 1: exactly four ids go (spec section 3): Task 5 Step 2's `diff` shows them and nothing else; Task 5 Step 4's commit body names them.
- Item 2: Task 5 Step 1 flips one row per `Result` variant and each standalone test. The givens most likely to reach the wrong path, each with a named flip:
  - `live-lease-other-host-unprobed` / `fresh-lease-of-another-host-is-live-without-a-probe`: `alive={}`, so a probe of pid 99 raises `KeyError`.
  - `one-now-for-the-listing`: `run-a`'s heartbeat is `NOW - 1 s`, 31 s before the read; a second clock read would not change it, but the standalone test counts the reads.
  - `machine-wide-without-a-projects-row`: the `runs` row names project 999, which has no `projects` row.
  - `no-id-no-folder-is-the-current-folder`: the test body `chdir`s into `REPO`; a service that did not default to `.` would refuse.
  - The three `CliError` rows: the store is `newer_store()`, so a read would answer `StoreSchemaError`.
- Item 3: `monkeypatch.chdir` is restored per test; the autouse `_empty_sandbox` fixture (`conftest.py`) moves the sandbox aside before each test, so the two programs of a test share `RUNS_DB` within that test only.
- Item 5: Task 5 Step 2 runs `--durations=10`. Drafts of these files were run against the real code: the slowest test took 0.62 s.

## Plan notes (checked against the real code before writing)

The files below were run in this worktree at `aac7c0d5`: 43 passed (`test_runs.py` 21, `test_status.py` 22); `ruff check` clean; `xarch check --strict` "OK: no violations"; the full `uv run pytest -q` passed (16054) with the doc edits of Task 4. Then the worktree was restored. Real-code facts that shape the code (the code wins, spec section 3):

- **A listed entry has more keys than the spec's prose names.** `RunSummary` dumps `id`, `workflow`, `repo_dir`, `base_branch`, `branch_prefix`, `status`, `started_at`, `milestone_id`, `card_id`, `story_id`, `lease`, `progress`, `project`. `FIRST_IN_FULL` names all of them. `progress` is `{"stories": {"done": 0, "total": 0}, "subtasks": {"done": 0, "total": 0}, "current": None}` for a seed without stories.
- **Project ids.** The first project recorded is id 1. In `SEEDS` (`run-a` in `REPO`, then `run-b` in `OTHER`, then `run-c` in `REPO`), `REPO` is 1 and `OTHER` is 2. `project.repo_dir` is the folder as `LocalRepoFolders` located it, equal to `REPO` (the sandbox is under no symlink on this machine; `.resolve()` is used in the refusal texts for safety).
- **`as_of_seq` is the machine-wide events head.** `ShowEvents(None, False, ...)` is refused (`RUN is required unless --escalations is given`); `ShowEvents(None, True, None, None, None, None, None)` answers the head with no run named. That is `HEAD`.
- **`running(...)` is simpler than the spec's sketch.** Two leases in one test (`one-now-for-the-listing`) do not clash: each program's `FakeIdSource` mints the same token, but the first lease is handed off and released before the second hold, and the run ids differ. No ids are spent. `alive` is not needed by the leasing program: `host="elsewhere"` (default) or `HERE` with the default `FakeProcesses` (which knows `os.getpid()`) is enough. In `test_status.py`, `running` records the whole `tree_seed` under its own hold (a seed in `wired(runs=...)` is released, so it cannot keep a lease).
- **A pause request is recorded by a third program** `wired(now=now, alive={pid: True})` while the lease is live; its row reads back `requested_at` `NOW`, `handled_at` `None`.
- **Integrity.** A seeded run with phases and attempts, its lease released or not live, reads `CLEAN` (`compared`, no mismatch), control requests included. A live lease reads `LIVE`.
- **The status tree's shape.** A story dumps `card_id`, `title`, `level`, `status` (`pending`), `tip_branch` (`None`), `subtasks`; a subtask `card_id`, `branch`, `base_branch`, `status` (`pending`), `worktree_path` (`None`), `phases`; a phase `name`, `kind`, `status`, `started_at`, `ended_at`, `detail`, `attempts`; an attempt `n`, `dispatch` (with `cwd`, `prompt_path`, `result_path` as `Path`, and `timeout` `1800.0`), `status`, `exit_code`, `duration`, `prompt_path`, `result_path`, `stdout_path`. `STORIES` is that dump, written from the seed's own values.
- **The `validation` texts.** `runs` refuses with pydantic's text for `RunSummary`; it is computed by validating `FIRST_IN_FULL` with `status` `bogus`. `status` refuses with pydantic's text for `Run` (`1 validation error for Run\nstatus\n  Input should be ...`); `Run` lives in `unlit.modules.runs`, whose `contract/` this tier may not import, so the text is computed with `pydantic.create_model("Run", status=(RunStatus, ...))` over the runstore domain's `RunStatus` (the same seven values, the same `BeforeValidator`). Only `status` is wrong, so the message has one error either way.
- **`runs` has no `CHECK` on `status`, and `project_id`'s foreign key is off in `rewrite_run`'s connection,** so both rewrites land and the reads reach the row.
- **The `scenario-coverage` guard** wants a literal variant in each row's `then` and no `if` in the test body. So the current-folder row `chdir`s for every row (`monkeypatch.chdir(REPO)` after wiring); every other row passes a run id or a folder, so the current folder does not reach them.

---

## File Structure

- Modify `tests/modules/runstore/application/wired.py`: `RecordedRunSeed` gains `config`, `phases`, `attempts`; `_record` records phases and attempts and refuses orphans; `rewrite_run` appended after `bad_event`.
- Rewrite `tests/modules/runstore/application/test_runs.py` (same path, same function names but the dropped one, 21 of its 23 ids).
- Rewrite `tests/modules/runstore/application/test_status.py` (same path, same function names, 22 of its 24 ids).
- Modify `docs/project/engine-test-map/test_cli.md` (Finding 30 at lines 84-90, rows at lines 516, 1026, 1027), `docs/project/engine-test-map/README.md` (Finding 170, lines 800-807), `docs/project/engine-deviations.md` (line 1207).

Nothing under `unlit/` changes. No fake, port test or `LEGACY_RUNSTORE` entry is deleted (spec section 3.8).

---

### Task 1: `wired.py` seeds phases, attempts and a config, and rewrites a run row

**Files:**
- Modify: `tests/modules/runstore/application/wired.py`

**Interfaces:**
- Consumes (already in `wired.py`): `wired(runs=(), now=NOW, alive=None, host=HERE, ...) -> Wired`, `_record(app, seed)`, `_recorded(seed, result)`, `RUNS_DB: Path`, `bad_event(...)`.
- Produces:
  - `RecordedRunSeed(id, repository=REPO, status="started", stories=(), subtasks=(), checkpoints=(), config: Mapping[str, object] | None = None, phases: tuple[tuple[str, str, PhaseEntry], ...] = (), attempts: tuple[tuple[str, str, str, Mapping[str, object]], ...] = ())`; `run_row()` adds `"config": dict(config)` only when `config` is set.
  - `rewrite_run(run_id: str, **columns: object) -> None`.

- [ ] **Step 1: Record the ids and check where the files sit**

```bash
uv run pytest --collect-only -q tests/modules/runstore/application/test_runs.py tests/modules/runstore/application/test_status.py > /tmp/before.txt
tail -1 /tmp/before.txt
uv run xarch where tests/modules/runstore/application/wired.py
uv run xarch where tests/modules/runstore/application/test_runs.py
uv run xarch where tests/modules/runstore/application/test_status.py
```

Expected: `47 tests collected`. Each file is in the integration tier; it may import its own module's controller, services, logic, domain, ports and contract, `kernel/`, `bootstrap/` and `tests/fakes/`.

- [ ] **Step 2: See the new names fail**

```bash
uv run python -c "from tests.modules.runstore.application.wired import rewrite_run"
uv run python -c "from tests.modules.runstore.application.wired import RecordedRunSeed; RecordedRunSeed('r', config={})"
```

Expected: `ImportError: cannot import name 'rewrite_run'`, then `TypeError: RecordedRunSeed.__init__() got an unexpected keyword argument 'config'`.

- [ ] **Step 3: Write the new `wired.py`**

Replace the whole file with:

````python
"""The real program over the edge fakes, with the starting state of a runstore test written through the real runstore
controller."""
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
    PhaseEntry,
    RecordAttempt,
    Recorded,
    RecordPhase,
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


@dataclass(frozen=True)
class RecordedRunSeed:
    """One run `wired` records before the test starts: its row (with `config` when given), its stories, each subtask
    under its story's `card_id`, each phase and each attempt under its story's and card's ids, and each checkpoint
    under its card's id, all in `repository`. A phase is `(story id, card id, phase)`; an attempt is `(story id, card
    id, phase name, attempt)`, the attempt as `Attempt.model_dump(mode="json")` gives it."""

    id: str
    repository: Path = REPO
    status: str = "started"
    stories: tuple[Mapping[str, object], ...] = ()
    subtasks: tuple[tuple[str, Mapping[str, object]], ...] = ()
    checkpoints: tuple[tuple[str, CheckpointEntry], ...] = ()
    config: Mapping[str, object] | None = None
    phases: tuple[tuple[str, str, PhaseEntry], ...] = ()
    attempts: tuple[tuple[str, str, str, Mapping[str, object]], ...] = ()

    def run_row(self) -> dict[str, object]:
        """The run's row as `RecordRun` takes it: `id`, `workflow` `task`, `repo_dir`, `base_branch` `main`,
        `branch_prefix` `t` and `status`, and `config` as a dict when the seed sets one."""
        row: dict[str, object] = {
            "id": self.id,
            "workflow": "task",
            "repo_dir": str(self.repository),
            "base_branch": "main",
            "branch_prefix": "t",
            "status": self.status,
        }
        if self.config is not None:
            row["config"] = dict(self.config)
        return row


@dataclass(frozen=True)
class Wired:
    """The wired program, its runstore controller, and the edge fakes it runs over."""

    runstore: RunstoreController
    app: App
    fakes: FakeEdges


def _recorded(seed: RecordedRunSeed, result: object) -> None:
    if not isinstance(result, Recorded):
        raise AssertionError(f"seed {seed.id!r} was not recorded: {result!r}")


def _record(app: App, seed: RecordedRunSeed) -> None:
    story_ids = {story["card_id"] for story in seed.stories}
    strays = [story_id for story_id, _ in seed.subtasks if story_id not in story_ids]
    if strays:
        raise AssertionError(f"seed {seed.id!r} has subtasks under stories it does not have: {strays!r}")
    cards = {(story_id, subtask["card_id"]) for story_id, subtask in seed.subtasks}
    orphans = [(story_id, card_id) for story_id, card_id, *_ in (*seed.phases, *seed.attempts) if (story_id, card_id) not in cards]
    if orphans:
        raise AssertionError(f"seed {seed.id!r} has phases or attempts under cards it does not have: {orphans!r}")
    seed.repository.mkdir(parents=True, exist_ok=True)
    held = app.runstore.hold_run(HoldRun(seed.repository, seed.id))
    if not isinstance(held, RunHeld):
        raise AssertionError(f"seed {seed.id!r} was not held: {held!r}")
    try:
        _recorded(seed, app.runstore.record_run(RecordRun(seed.run_row())))
        for story in seed.stories:
            _recorded(seed, app.runstore.record_story(RecordStory(story)))
        for story_id, subtask in seed.subtasks:
            _recorded(seed, app.runstore.record_subtask_row(RecordSubtaskRow(story_id, subtask)))
        for story_id, card_id, phase in seed.phases:
            _recorded(seed, app.runstore.record_phase(RecordPhase(story_id, card_id, phase)))
        for story_id, card_id, phase_name, attempt in seed.attempts:
            _recorded(seed, app.runstore.record_attempt(RecordAttempt(story_id, card_id, phase_name, attempt)))
        for card_id, entry in seed.checkpoints:
            _recorded(seed, app.runstore.save_checkpoint(SaveCheckpoint(card_id, entry)))
    finally:
        app.runstore.release_run(ReleaseRun(held.token))


def wired(
    runs: Sequence[RecordedRunSeed] = (),
    now: datetime = NOW,
    alive: Mapping[int, bool] | None = None,
    host: str = HERE,
    logs_polls: FakePolls | None = None,
    watch_polls: FakePolls | None = None,
    logs: Mapping[Path, bytes] | None = None,
) -> Wired:
    """The program as `wired_app` wires it over new edge fakes whose clock reads `now`, with `REPO` made, each `logs`
    entry's bytes written at its path, and each of `runs` recorded through the real runstore controller.

    `FakeProcesses(host, alive)` replaces the default processes when `alive` is given or `host` is not `HERE`;
    `logs_polls` and `watch_polls` replace their defaults when given. A seed the store does not record raises
    `AssertionError` naming the seed, a seed with a subtask under a story it does not have, or a phase or an attempt
    under a card it does not have, included; a row the run models refuse raises their `ValidationError`."""
    given: dict[str, Any] = {}
    if alive is not None or host != HERE:
        given["processes"] = FakeProcesses(host, alive)
    if logs_polls is not None:
        given["logs_polls"] = logs_polls
    if watch_polls is not None:
        given["watch_polls"] = watch_polls
    fakes = fake_edges(now=now, **given)
    app = wired_app(fakes)
    REPO.mkdir(parents=True, exist_ok=True)
    for path, data in (logs or {}).items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
    for seed in runs:
        _record(app, seed)
    return Wired(app.runstore, app, fakes)


def controller(**given: Any) -> RunstoreController:
    """The runstore controller of `wired(**given)`."""
    return wired(**given).runstore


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


def bad_event(run_id: str, *, kind: str = "run_upsert", payload: str = "{}") -> None:
    """Append to `RUNS_DB`'s `events` one row of the recorded run `run_id` that the journal itself never writes, for a
    reader to refuse: the given `kind` and raw `payload` text, under the run's project, one `run_seq` above the run's
    highest, `ts` `2026-01-01T00:00:00Z`, `schema` 1, `source` `live`. A `run_id` with no `runs` row raises
    `LookupError`, nothing written."""
    connection = sqlite3.connect(RUNS_DB)
    try:
        found = connection.execute("SELECT project_id FROM runs WHERE id = ?", (run_id,)).fetchone()
        if found is None:
            raise LookupError(f"run {run_id!r} has no runs row")
        connection.execute(
            "INSERT INTO events (project_id, run_id, run_seq, ts, kind, schema, payload, source)"
            " SELECT ?, ?, COALESCE(MAX(run_seq), 0) + 1, ?, ?, 1, ?, 'live' FROM events WHERE run_id = ?",
            (found[0], run_id, "2026-01-01T00:00:00Z", kind, payload, run_id),
        )
        connection.commit()
    finally:
        connection.close()


def rewrite_run(run_id: str, **columns: object) -> None:
    """Set each of `columns` of `RUNS_DB`'s `runs` row `run_id` to its value, foreign keys off, writing no event, for a
    row the controller never writes. A `run_id` with no `runs` row raises `LookupError`, nothing written."""
    connection = sqlite3.connect(RUNS_DB)
    try:
        connection.execute("PRAGMA foreign_keys = OFF")
        if connection.execute("SELECT 1 FROM runs WHERE id = ?", (run_id,)).fetchone() is None:
            raise LookupError(f"run {run_id!r} has no runs row")
        assignments = ", ".join(f"{column} = ?" for column in columns)
        connection.execute(f"UPDATE runs SET {assignments} WHERE id = ?", (*columns.values(), run_id))
        connection.commit()
    finally:
        connection.close()
````

The diff against the old file: the contract import gains `PhaseEntry`, `RecordAttempt`, `RecordPhase`; `RecordedRunSeed` gains its docstring sentence and the three fields; `run_row` adds `config`; `_record` gains the `orphans` check and the two loops after the subtasks; `wired`'s docstring names the orphan refusal; `rewrite_run` is new at the end. Nothing else changes, so a seed that sets none of the new fields records exactly as before.

- [ ] **Step 4: Run the earlier users of `wired.py` and the gates**

```bash
uv run python -c "from tests.modules.runstore.application.wired import rewrite_run, RecordedRunSeed; print(RecordedRunSeed('r', config={'story_id': 's'}).run_row()['config'])"
uv run pytest -q tests/modules/runstore/application
uv run ruff check && uv run xarch check --strict
```

Expected: `{'story_id': 's'}`; every test under `tests/modules/runstore/application` passes (the old `test_runs.py` / `test_status.py` still run on the old rig); `ruff` clean; `OK: no violations`. No commit: the card is one commit (Task 5).

---

### Task 2: `test_runs.py` runs the real code

**Files:**
- Modify (rewrite): `tests/modules/runstore/application/test_runs.py`

**Interfaces:**
- Consumes: from Task 1, `RecordedRunSeed`, `rewrite_run(run_id, **columns)`; from `wired.py`, `wired`, `controller`, `newer_store`, `NEWER_REFUSAL`, `RUNS_DB`, `UNLIT`; from `tests/fakes/edges.py`, `NOW`, `HERE`, `REPO`, `SANDBOX`.
- Produces: nothing other tasks use (`running`, `_cut`, `_filled` are file-local).

- [ ] **Step 1: Write the new file**

Replace the whole file with:

````python
"""Use case: list a project's runs, or every project's."""
import sqlite3
from collections.abc import Callable
from datetime import datetime, timedelta

import pytest
from pydantic import ValidationError

from tests.fakes.edges import HERE, NOW, REPO, SANDBOX
from tests.modules.runstore.application.wired import (
    NEWER_REFUSAL,
    RUNS_DB,
    UNLIT,
    RecordedRunSeed,
    controller,
    newer_store,
    rewrite_run,
    wired,
)
from unlit.kernel.stop import StopSignal
from unlit.modules.runstore.application.controller import RunstoreController
from unlit.modules.runstore.contract import (
    Applied,
    ApplyControls,
    HandOffRun,
    HoldRun,
    ListRuns,
    Recorded,
    RecordRun,
    ReleaseRun,
    RunHeld,
    RunsRefused,
    RunsShown,
    SetLeaseHolder,
    ShowEvents,
    ShowStatus,
)
from unlit.modules.runstore.domain.run_summary import RunSummary

OTHER = SANDBOX / "other"
MISSING = SANDBOX / "missing"
A_FILE = SANDBOX / "file"
SEEDS = (RecordedRunSeed("run-a"), RecordedRunSeed("run-b", repository=OTHER), RecordedRunSeed("run-c"))
LISTING = ListRuns(REPO, False, None, None)
EVERY_PROJECT = ListRuns(REPO, True, None, None)
HEAD = ShowEvents(None, True, None, None, None, None, None)
SECOND = timedelta(seconds=1)


def running(
    run_id: str,
    *,
    host: str = "elsewhere",
    pid: int = 41,
    now: datetime = NOW,
    accepting: bool = True,
) -> None:
    """Leave the run `run_id` of `REPO` recorded and leased, at `now`, to `pid` on `host` by another program, its
    control window closed unless `accepting`."""
    runstore = wired(host=host, now=now).runstore
    hold = runstore.hold_run(HoldRun(REPO, run_id))
    assert isinstance(hold, RunHeld), hold
    recorded = runstore.record_run(RecordRun(RecordedRunSeed(run_id).run_row()))
    assert isinstance(recorded, Recorded), recorded
    assert runstore.set_lease_holder(SetLeaseHolder(REPO, run_id, hold.token, pid)) == Applied()
    if not accepting:
        runstore.apply_controls(ApplyControls(hold.token, lambda: None, StopSignal()))
    assert runstore.hand_off_run(HandOffRun(hold.token)) == Applied()
    assert runstore.release_run(ReleaseRun(hold.token)) == Applied()


def _seeds() -> None:
    wired(runs=SEEDS)


def _other_only() -> None:
    wired(runs=(RecordedRunSeed("run-b", repository=OTHER),))


def _nothing() -> None:
    return None


def _a_file() -> None:
    A_FILE.write_text("not a folder")


def _run_c_here() -> None:
    running("run-c", host=HERE)


def _run_c_closed() -> None:
    running("run-c", host=HERE, accepting=False)


def _run_c_other_host() -> None:
    running("run-c", host="other-host", pid=99)


def _two_leases() -> None:
    running("run-a", host=HERE, now=NOW - SECOND)
    running("run-c", host=HERE)


def _bogus_status() -> None:
    wired(runs=(RecordedRunSeed("run-a"),))
    rewrite_run("run-a", status="bogus")


def _lease(*, live: bool, host: str = HERE, pid: int = 41, heartbeat_at: datetime = NOW, accepting: bool = True):
    return {"live": live, "pid": pid, "host": host, "heartbeat_at": heartbeat_at.isoformat(), "accepting": accepting}


def _entry(run_id: str, repo=REPO, lease: dict[str, object] | None = None, project_id: int = 1) -> dict[str, object]:
    return {"id": run_id, "repo_dir": repo, "project": {"id": project_id, "repo_dir": repo}, "lease": lease}


FIRST_IN_FULL = {
    "id": "run-c", "workflow": "task", "repo_dir": REPO, "base_branch": "main", "branch_prefix": "t",
    "status": "started", "started_at": None, "milestone_id": None, "card_id": None, "story_id": None, "lease": None,
    "progress": {"stories": {"done": 0, "total": 0}, "subtasks": {"done": 0, "total": 0}, "current": None},
    "project": {"id": 1, "repo_dir": REPO},
}


def _bogus_refusal() -> str:
    """Pydantic's message for `run-a`'s summary row with the status `bogus`."""
    try:
        RunSummary.model_validate({**FIRST_IN_FULL, "id": "run-a", "status": "bogus"})
    except ValidationError as error:
        return str(error)
    raise AssertionError("RunSummary accepted the status bogus")


BOGUS_REFUSAL = _bogus_refusal()


def _data(*entries: dict[str, object]) -> dict[str, object]:
    return {"runs": list(entries), "as_of_seq": None, "store_id": None}


def _cut(shown: object, then: object) -> object:
    """`shown` with each entry cut to the keys of the entry `then` expects at its place; any other answer as it is."""
    if not isinstance(shown, RunsShown) or not isinstance(then, RunsShown):
        return shown
    expected = then.data["runs"]
    entries = [
        {key: entry[key] for key in (expected[at] if at < len(expected) else entry)}
        for at, entry in enumerate(shown.data["runs"])
    ]
    return RunsShown({**shown.data, "runs": entries})


def _filled(program: RunstoreController, then: object) -> object:
    """`then` with `as_of_seq` the store's head and `store_id` the one a second read by `program` answers; any other
    answer as it is."""
    if not isinstance(then, RunsShown):
        return then
    head = program.events(HEAD).data["head"]
    store_id = program.runs(EVERY_PROJECT).data["store_id"]
    return RunsShown({**then.data, "as_of_seq": head, "store_id": store_id})


@pytest.mark.parametrize("given, program, when, then", [
    pytest.param(_seeds, {}, LISTING, RunsShown(_data(FIRST_IN_FULL, _entry("run-a"))), id="project-listing"),
    pytest.param(_other_only, {}, LISTING, RunsShown(_data()), id="empty-project"),
    pytest.param(
        _seeds, {}, ListRuns(MISSING, True, None, None),
        RunsShown(_data(_entry("run-c"), _entry("run-b", OTHER, project_id=2), _entry("run-a"))), id="all-projects-asks-no-folder",
    ),
    pytest.param(
        _run_c_here, {"now": NOW + 5 * SECOND, "alive": {41: True}}, LISTING,
        RunsShown(_data(_entry("run-c", lease=_lease(live=True)))), id="live-lease-fresh-here",
    ),
    pytest.param(
        _run_c_here, {"now": NOW + 30 * SECOND, "alive": {41: True}}, LISTING,
        RunsShown(_data(_entry("run-c", lease=_lease(live=True)))), id="live-lease-boundary-30s",
    ),
    pytest.param(
        _run_c_other_host, {"now": NOW + 5 * SECOND, "alive": {}}, LISTING,
        RunsShown(_data(_entry("run-c", lease=_lease(live=True, host="other-host", pid=99)))),
        id="live-lease-other-host-unprobed",
    ),
    pytest.param(
        _run_c_closed, {"now": NOW + 5 * SECOND, "alive": {41: True}}, LISTING,
        RunsShown(_data(_entry("run-c", lease=_lease(live=True, accepting=False)))), id="live-lease-not-accepting",
    ),
    pytest.param(
        _run_c_here, {"now": NOW + 31 * SECOND, "alive": {41: True}}, LISTING,
        RunsShown(_data(_entry("run-c", lease=_lease(live=False)))), id="dead-lease-stale",
    ),
    pytest.param(
        _run_c_here, {"now": NOW + 5 * SECOND, "alive": {41: False}}, LISTING,
        RunsShown(_data(_entry("run-c", lease=_lease(live=False)))), id="dead-lease-dead-pid-here",
    ),
    pytest.param(
        _two_leases, {"now": NOW + 30 * SECOND, "alive": {41: True}}, LISTING,
        RunsShown(_data(
            _entry("run-c", lease=_lease(live=True)), _entry("run-a", lease=_lease(live=False, heartbeat_at=NOW - SECOND)),
        )),
        id="one-now-for-the-listing",
    ),
    pytest.param(
        newer_store, {}, ListRuns(REPO, False, 0, None), RunsRefused("CliError", "--limit must be at least 1, got 0"),
        id="limit-zero",
    ),
    pytest.param(
        newer_store, {}, ListRuns(REPO, False, -1, None), RunsRefused("CliError", "--limit must be at least 1, got -1"),
        id="limit-negative",
    ),
    pytest.param(
        newer_store, {}, ListRuns(REPO, False, None, "run-a"), RunsRefused("CliError", "--before requires --limit"),
        id="before-without-limit",
    ),
    pytest.param(
        _nothing, {}, ListRuns(MISSING, False, None, None),
        RunsRefused("RepoDirError", f"--repo-dir '{MISSING}' is not a directory (resolved to {MISSING.resolve()})"),
        id="repo-dir-missing",
    ),
    pytest.param(
        _a_file, {}, ListRuns(A_FILE, False, None, None),
        RunsRefused("RepoDirError", f"--repo-dir '{A_FILE}' is not a directory (resolved to {A_FILE.resolve()})"),
        id="repo-dir-is-a-file",
    ),
    pytest.param(
        _seeds, {}, ListRuns(REPO, False, 1, "yesterday"),
        RunsRefused(
            "UnknownRunError",
            "--before 'yesterday' is neither a run id nor an ISO 8601 timestamp (pass the last run id of the previous page)",
        ),
        id="unknown-cursor",
    ),
    pytest.param(newer_store, {}, EVERY_PROJECT, RunsRefused("StoreSchemaError", NEWER_REFUSAL), id="store-schema"),
    pytest.param(_bogus_status, {}, EVERY_PROJECT, RunsRefused("ValidationError", BOGUS_REFUSAL), id="validation"),
])
def test_runs(given: Callable[[], None], program, when, then):
    """`given` writes the store; `program` wires the reading program."""
    given()
    runstore = controller(**program)
    shown = runstore.runs(when)
    assert _cut(shown, then) == _filled(runstore, then)


def test_one_now_judges_the_whole_listing():
    _two_leases()
    w = wired(now=NOW + 30 * SECOND, alive={41: True})
    reads = w.fakes.clock.reads

    shown = w.runstore.runs(LISTING)

    assert (w.fakes.clock.reads - reads, [entry["lease"]["live"] for entry in shown.data["runs"]]) == (1, [True, False])


def test_the_first_run_listed_is_the_one_status_defaults_to():
    runstore = controller(runs=(RecordedRunSeed("run-a"), RecordedRunSeed("run-c")))

    listed, shown = runstore.runs(LISTING), runstore.status(ShowStatus(None, REPO))

    assert (listed.data["runs"][0]["id"], shown.data["run"]["id"]) == ("run-c", "run-c")


def test_an_error_the_controller_does_not_handle_propagates():
    UNLIT.mkdir(parents=True)
    RUNS_DB.write_bytes(b"this is not a database")
    with pytest.raises(sqlite3.DatabaseError, match="not a database"):
        controller().runs(EVERY_PROJECT)
````

What each piece proves:
- `running(run_id, host=, pid=, now=, accepting=)`: another program holds `run_id`, records its row, names `pid` the holder, closes the control window when not `accepting`, hands off and releases. The lease stays with `acquired_at = heartbeat_at = now`.
- `_cut(shown, then)`: cuts each listed entry to the keys of the expected entry at the same index (all keys past the end, so an extra entry still fails the comparison).
- `_filled(program, then)`: fills `as_of_seq` from `HEAD` and `store_id` from a second `runs` read of the same program; any refusal stays as it is.
- The `CliError` rows give `newer_store()`: a read would have answered `StoreSchemaError`, so the `CliError` proves nothing was read.

- [ ] **Step 2: Run it**

```bash
uv run pytest -q tests/modules/runstore/application/test_runs.py
```

Expected: `21 passed`. If a row fails, read the real answer (`-vv`) and fix the `given` or the expectation from the real code, never with a fake.

- [ ] **Step 3: Gates for this task**

```bash
uv run ruff check && uv run xarch check --strict && uv run pytest -q tests/architecture
```

Expected: clean, `OK: no violations`, `tests/architecture` passes (Finding 30 still names `test_a_value_error_that_is_no_refusal_propagates` in prose, which no meta-test checks; Task 4 re-points it). No commit.

---

### Task 3: `test_status.py` runs the real code

**Files:**
- Modify (rewrite): `tests/modules/runstore/application/test_status.py`

**Interfaces:**
- Consumes: from Task 1, `RecordedRunSeed(..., config=, phases=, attempts=)`, `rewrite_run`; from `wired.py`, `wired`, `controller`, `newer_store`, `NEWER_REFUSAL`, `RUNS_DB`, `UNLIT`; from `tests/fakes/edges.py`, `NOW`, `HERE`, `REPO`, `SANDBOX`; from the runstore domain, `RunStatus` (`unlit/modules/runstore/domain/run_summary.py`).
- Produces: nothing other tasks use (`tree_seed`, `running`, `_data`, `_filled` are file-local).

- [ ] **Step 1: Write the new file**

Replace the whole file with:

````python
"""Use case: show one run's status."""
import shutil
import sqlite3
from collections.abc import Callable, Mapping
from dataclasses import replace
from datetime import datetime, timedelta
from pathlib import Path

import pytest
from pydantic import ValidationError, create_model

from tests.fakes.edges import HERE, NOW, REPO, SANDBOX
from tests.modules.runstore.application.wired import (
    NEWER_REFUSAL,
    RUNS_DB,
    UNLIT,
    RecordedRunSeed,
    controller,
    newer_store,
    rewrite_run,
    wired,
)
from unlit.modules.runstore.application.controller import RunstoreController
from unlit.modules.runstore.contract import (
    Applied,
    ControlRecorded,
    HandOffRun,
    HoldRun,
    ListRuns,
    PhaseEntry,
    RecordAttempt,
    Recorded,
    RecordPhase,
    RecordRun,
    RecordStory,
    RecordSubtaskRow,
    ReleaseRun,
    RequestControl,
    RunHeld,
    SetLeaseHolder,
    ShowEvents,
    ShowStatus,
    StatusRefused,
    StatusShown,
)
from unlit.modules.runstore.domain.run_summary import RunStatus

OTHER = SANDBOX / "other"
MISSING = SANDBOX / "missing"
A_FILE = SANDBOX / "file"
HEAD = ShowEvents(None, True, None, None, None, None, None)
EVERY_PROJECT = ListRuns(REPO, True, None, None)
SECOND = timedelta(seconds=1)

STORY = {"card_id": "story-1", "title": "Story", "level": 0}
SUBTASK = {"card_id": "card-1", "branch": "t/card-1", "base_branch": "main"}
PHASE = PhaseEntry("implement", "agent", "started", NOW, None, None)
DISPATCH = {
    "harness": "claude", "model": "m", "role": "implement", "cwd": "/w", "prompt_path": "/w/p", "result_path": "/w/r",
}
ATTEMPT = {"n": 1, "status": "ok", "dispatch": DISPATCH}
ROWS = [{"story": "story-1", "subtask": "card-1", "phase": "implement", "attempt": 1, "state": "ok"}]
STORIES = [{
    "card_id": "story-1", "title": "Story", "level": 0, "status": "pending", "tip_branch": None,
    "subtasks": [{
        "card_id": "card-1", "branch": "t/card-1", "base_branch": "main", "status": "pending", "worktree_path": None,
        "phases": [{
            "name": "implement", "kind": "agent", "status": "started", "started_at": NOW, "ended_at": None,
            "detail": None,
            "attempts": [{
                "n": 1, "status": "ok", "exit_code": None, "duration": None, "prompt_path": None, "result_path": None,
                "stdout_path": None,
                "dispatch": {
                    "harness": "claude", "model": "m", "role": "implement", "cwd": Path("/w"),
                    "prompt_path": Path("/w/p"), "result_path": Path("/w/r"), "timeout": 1800.0,
                },
            }],
        }],
    }],
}]

CLEAN = {"checked": True, "reason": None, "mismatches": []}
LIVE = {"checked": False, "reason": "lease is live", "mismatches": []}
NO_CONTROL = {"lease": None, "requests": [], "claims": []}
PAUSE = {"command": "pause", "requested_at": NOW.isoformat(), "handled_at": None}


def tree_seed(run_id: str, **fields: object) -> RecordedRunSeed:
    """The run `run_id` with one story `story-1`, its subtask `card-1`, that subtask's phase `implement` (`started`
    at `NOW`) and the phase's attempt 1 (`ok`); `fields` replace any other field of the seed."""
    seed = RecordedRunSeed(
        run_id,
        stories=(STORY,),
        subtasks=(("story-1", SUBTASK),),
        phases=(("story-1", "card-1", PHASE),),
        attempts=(("story-1", "card-1", "implement", ATTEMPT),),
    )
    return replace(seed, **fields)


def _recorded(answer: object) -> None:
    assert isinstance(answer, Recorded), answer


def running(
    run_id: str = "run-a",
    *,
    host: str = "elsewhere",
    pid: int = 41,
    now: datetime = NOW,
    claims: tuple[str, ...] = (),
    request: str | None = None,
) -> None:
    """Leave the run `run_id` of `REPO`, recorded as `tree_seed(run_id)`, leased at `now` to `pid` on `host` by
    another program holding `claims`; with `request`, that command is recorded for the lease at `now` while it is
    live."""
    seed = tree_seed(run_id)
    runstore = wired(host=host, now=now).runstore
    hold = runstore.hold_run(HoldRun(REPO, run_id, claims))
    assert isinstance(hold, RunHeld), hold
    _recorded(runstore.record_run(RecordRun(seed.run_row())))
    for story in seed.stories:
        _recorded(runstore.record_story(RecordStory(story)))
    for story_id, subtask in seed.subtasks:
        _recorded(runstore.record_subtask_row(RecordSubtaskRow(story_id, subtask)))
    for story_id, card_id, phase in seed.phases:
        _recorded(runstore.record_phase(RecordPhase(story_id, card_id, phase)))
    for story_id, card_id, phase_name, attempt in seed.attempts:
        _recorded(runstore.record_attempt(RecordAttempt(story_id, card_id, phase_name, attempt)))
    assert runstore.set_lease_holder(SetLeaseHolder(REPO, run_id, hold.token, pid)) == Applied()
    if request is not None:
        asked = wired(now=now, alive={pid: True}).runstore.request_control(RequestControl(run_id, request, REPO))
        assert isinstance(asked, ControlRecorded), asked
    assert runstore.hand_off_run(HandOffRun(hold.token)) == Applied()
    assert runstore.release_run(ReleaseRun(hold.token)) == Applied()


def _lease(*, live: bool, host: str = HERE, pid: int = 41) -> dict[str, object]:
    return {
        "pid": pid, "host": host, "heartbeat_at": NOW.isoformat(), "accepting": True, "live": live,
        "acquired_at": NOW.isoformat(),
    }


def _data(
    run_id: str,
    *,
    repo: Path = REPO,
    stories: list[Mapping[str, object]] = STORIES,
    rows: list[dict[str, object]] = ROWS,
    control: dict[str, object] = NO_CONTROL,
    integrity: dict[str, object] = CLEAN,
    warnings: list[str] | None = None,
    story_id: str | None = None,
) -> dict[str, object]:
    return {
        "run": {
            "id": run_id, "workflow": "task", "repo_dir": repo, "base_branch": "main", "branch_prefix": "t",
            "status": "started", "started_at": None, "story_id": story_id,
        },
        "stories": stories,
        "rows": rows,
        "control": control,
        "warnings": [] if warnings is None else warnings,
        "integrity": integrity,
        "as_of_seq": None,
        "store_id": None,
    }


def _filled(program: RunstoreController, then: object) -> object:
    """`then` with `as_of_seq` the store's head and `store_id` the one a second read by `program` answers; any other
    answer as it is."""
    if not isinstance(then, StatusShown):
        return then
    head = program.events(HEAD).data["head"]
    store_id = program.runs(EVERY_PROJECT).data["store_id"]
    return StatusShown({**then.data, "as_of_seq": head, "store_id": store_id})


def _seeded(*seeds: RecordedRunSeed) -> Callable[[], None]:
    def given() -> None:
        wired(runs=seeds)

    return given


def _nothing() -> None:
    return None


def _a_file() -> None:
    A_FILE.write_text("not a folder")


def _other_moved_away() -> None:
    wired(runs=(tree_seed("run-b", repository=OTHER),))
    shutil.rmtree(OTHER)


def _no_projects_row() -> None:
    wired(runs=(tree_seed("run-b", repository=OTHER),))
    rewrite_run("run-b", project_id=999)


def _bogus_status() -> None:
    wired(runs=(tree_seed("run-a"),))
    rewrite_run("run-a", status="bogus")


def _bogus_refusal() -> str:
    """Pydantic's message for a run record, `Run`, whose only bad field is the status `bogus`."""
    try:
        create_model("Run", status=(RunStatus, ...)).model_validate({"status": "bogus"})
    except ValidationError as error:
        return str(error)
    raise AssertionError("RunStatus accepted the status bogus")


BOGUS_REFUSAL = _bogus_refusal()


def _requested() -> None:
    running(host=HERE, claims=("card:card-1",), request="pause")


def _claimed_here() -> None:
    running(host=HERE, claims=("card:card-1",))


def _claimed_elsewhere() -> None:
    running(host="other-host", pid=99, claims=("card:card-1",))


def _held_here() -> None:
    running(host=HERE)


@pytest.mark.parametrize("given, program, when, then", [
    pytest.param(
        _seeded(tree_seed("run-a")), {}, ShowStatus("run-a", REPO), StatusShown(_data("run-a")), id="by-id-in-project",
    ),
    pytest.param(
        _seeded(tree_seed("run-a"), tree_seed("run-b", repository=OTHER), tree_seed("run-c")), {},
        ShowStatus(None, REPO), StatusShown(_data("run-c")), id="latest-of-project",
    ),
    pytest.param(
        _other_moved_away, {}, ShowStatus("run-b", None), StatusShown(_data("run-b", repo=OTHER)),
        id="machine-wide-asks-no-folder",
    ),
    pytest.param(
        _no_projects_row, {}, ShowStatus("run-b", None), StatusShown(_data("run-b", repo=OTHER)),
        id="machine-wide-without-a-projects-row",
    ),
    pytest.param(
        _seeded(tree_seed("run-a")), {}, ShowStatus(None, None), StatusShown(_data("run-a")),
        id="no-id-no-folder-is-the-current-folder",
    ),
    pytest.param(
        _seeded(RecordedRunSeed("run-a")), {}, ShowStatus("run-a", REPO), StatusShown(_data("run-a", stories=[], rows=[])),
        id="died-before-first-phase",
    ),
    pytest.param(
        _seeded(tree_seed("run-a", config={"story_id": "story-1"})), {}, ShowStatus("run-a", REPO),
        StatusShown(_data("run-a", story_id="story-1")), id="story-run",
    ),
    pytest.param(
        _seeded(tree_seed("run-a", config={"isolation_warning": "fell back to direct"})), {}, ShowStatus("run-a", REPO),
        StatusShown(_data("run-a", warnings=["fell back to direct"])), id="isolation-warning",
    ),
    pytest.param(
        _requested, {"now": NOW + 5 * SECOND, "alive": {41: True}}, ShowStatus("run-a", REPO),
        StatusShown(_data(
            "run-a", control={"lease": _lease(live=True), "requests": [PAUSE], "claims": ["card:card-1"]}, integrity=LIVE,
        )),
        id="live-local-lease",
    ),
    pytest.param(
        _requested, {"now": NOW + 31 * SECOND, "alive": {41: True}}, ShowStatus("run-a", REPO),
        StatusShown(_data("run-a", control={"lease": _lease(live=False), "requests": [PAUSE], "claims": []})),
        id="stale-lease-claims-hidden",
    ),
    pytest.param(
        _claimed_here, {"now": NOW + 5 * SECOND, "alive": {41: False}}, ShowStatus("run-a", REPO),
        StatusShown(_data("run-a", control={"lease": _lease(live=False), "requests": [], "claims": []})),
        id="dead-pid-local-lease-is-not-live",
    ),
    pytest.param(
        _claimed_elsewhere, {"now": NOW + 5 * SECOND, "alive": {}}, ShowStatus("run-a", REPO),
        StatusShown(_data(
            "run-a",
            control={"lease": _lease(live=True, host="other-host", pid=99), "requests": [], "claims": ["card:card-1"]},
            integrity=LIVE,
        )),
        id="fresh-lease-of-another-host-is-live-without-a-probe",
    ),
    pytest.param(
        _held_here, {"now": NOW + 30 * SECOND, "alive": {41: True}}, ShowStatus("run-a", REPO),
        StatusShown(_data("run-a", control={"lease": _lease(live=True), "requests": [], "claims": []}, integrity=LIVE)),
        id="heartbeat-exactly-30s-is-live",
    ),
    pytest.param(
        _seeded(tree_seed("run-b", repository=OTHER)), {}, ShowStatus("run-b", REPO),
        StatusRefused(
            "UnknownRunError", f"run 'run-b' is not in the projection for {REPO} (`unlit runs` lists the ones that are)",
        ),
        id="unknown-in-project",
    ),
    pytest.param(
        _seeded(tree_seed("run-b", repository=OTHER)), {}, ShowStatus(None, REPO),
        StatusRefused(
            "UnknownRunError",
            f"no run has been recorded for {REPO}, so there is no most recent run to report on;"
            " pass a run id or start one with `run --card`",
        ),
        id="no-run-in-project",
    ),
    pytest.param(
        _nothing, {}, ShowStatus("run-x", None),
        StatusRefused(
            "UnknownRunError", "run 'run-x' is not in the projection (`unlit runs --all-projects` lists the ones that are)",
        ),
        id="unknown-machine-wide",
    ),
    pytest.param(
        _nothing, {}, ShowStatus(None, MISSING),
        StatusRefused("RepoDirError", f"--repo-dir '{MISSING}' is not a directory (resolved to {MISSING.resolve()})"),
        id="repo-dir-missing",
    ),
    pytest.param(
        _a_file, {}, ShowStatus(None, A_FILE),
        StatusRefused("RepoDirError", f"--repo-dir '{A_FILE}' is not a directory (resolved to {A_FILE.resolve()})"),
        id="repo-dir-is-a-file",
    ),
    pytest.param(
        _seeded(tree_seed("run-a")), {}, ShowStatus("run-a", MISSING),
        StatusRefused("RepoDirError", f"--repo-dir '{MISSING}' is not a directory (resolved to {MISSING.resolve()})"),
        id="repo-dir-refused-even-with-a-run-id",
    ),
    pytest.param(
        newer_store, {}, ShowStatus("run-a", None), StatusRefused("StoreSchemaError", NEWER_REFUSAL), id="store-schema",
    ),
    pytest.param(
        _bogus_status, {}, ShowStatus("run-a", None), StatusRefused("ValidationError", BOGUS_REFUSAL), id="validation",
    ),
])
def test_status(given: Callable[[], None], program, when, then, monkeypatch):
    """`given` writes the store; `program` wires the reading program; every read runs with `REPO` the current
    folder."""
    given()
    runstore = controller(**program)
    monkeypatch.chdir(REPO)
    assert runstore.status(when) == _filled(runstore, then)


def test_an_error_the_controller_does_not_handle_propagates():
    UNLIT.mkdir(parents=True)
    RUNS_DB.write_bytes(b"this is not a database")
    with pytest.raises(sqlite3.DatabaseError, match="not a database"):
        controller().status(ShowStatus("run-a", None))
````

What each piece proves:
- `tree_seed(run_id, **fields)`: the spec's `TREE_SEED`; `ROWS` and `STORIES` are its values as `status` shows them.
- `running(run_id, host=, pid=, now=, claims=, request=)`: another program holds `run_id` with `claims`, records the whole `tree_seed`, names `pid` the holder; with `request`, a third program records that command while the lease is live; then hand-off and release. The lease stays with `acquired_at = heartbeat_at = now`.
- `_other_moved_away`: `run-b` is recorded in `OTHER`, then `OTHER` is removed: found by id with no folder asked.
- `_no_projects_row`: `run-b`'s `project_id` is rewritten to 999, which names no `projects` row.
- `test_status` `chdir`s into `REPO` after wiring for every row (the guard forbids an `if`); only `no-id-no-folder-is-the-current-folder` passes neither a run id nor a folder.

- [ ] **Step 2: Run it**

```bash
uv run pytest -q tests/modules/runstore/application/test_status.py
```

Expected: `22 passed`.

- [ ] **Step 3: Gates for this task**

```bash
uv run ruff check && uv run xarch check --strict
```

Expected: clean and `OK: no violations`. If `xarch` reports "may not import contract/ of modules/runs", an import of `Run` slipped in: compute the text with `create_model` as written. If it reports "has an `if` in its body (scenario-coverage)", move the branch into a `given`. No commit.

---

### Task 4: map rows and Findings name the tests that now close them

**Files:**
- Modify: `docs/project/engine-test-map/test_cli.md` (lines 84-90, 516, 1026, 1027)
- Modify: `docs/project/engine-test-map/README.md` (lines 800-807)
- Modify: `docs/project/engine-deviations.md` (line 1207)

**Interfaces:**
- Consumes: the closing tests `tests/modules/runstore/application/test_record_phase.py::test_a_value_error_from_the_journal_propagates`, `tests/modules/runstore/adapters/test_runs_database.py::test_reading_turns_a_value_error_into_a_refusal_that_keeps_its_name` and `tests/modules/runstore/adapters/test_runs_database.py::test_reading_turns_an_operational_error_into_a_store_error` row `busy` (all exist at `aac7c0d5`). `D` is declared at `test_cli.md:439` as `tests/modules/runstore/adapters/test_runs_database.py`.
- Produces: nothing code uses.

- [ ] **Step 1: See the stale names**

```bash
grep -rn "store-busy\|corrupt-journal\|test_a_value_error_that_is_no_refusal_propagates" docs/project
```

Expected: hits at `engine-deviations.md:1207`, `engine-test-map/README.md:806`, `engine-test-map/test_cli.md:90`, `:516`, `:1026`, `:1027` (plus `:308` and `:921`, which name `CN` row `records-refused-store-busy` and stay).

- [ ] **Step 2: Edit `test_cli.md`**

Finding 30 (line 90), replace

```
    propagates (`tests/modules/runstore/application/test_runs.py::test_a_value_error_that_is_no_refusal_propagates`).
```

with

```
    propagates (`tests/modules/runstore/application/test_record_phase.py::test_a_value_error_from_the_journal_propagates`;
    the refusal side is
    `tests/modules/runstore/adapters/test_runs_database.py::test_reading_turns_a_value_error_into_a_refusal_that_keeps_its_name`).
```

(The next line, `Closed by the deviation in [engine-deviations.md](...)`, stays.)

Row at line 516, replace the note

```
the class name is `StatusRefused.kind` (rows `store-schema`, `store-busy`, `corrupt-journal`, `validation`) |
```

with

```
the class name is `StatusRefused.kind` (rows `store-schema`, `validation`); a busy store's kind is `D::test_reading_turns_an_operational_error_into_a_store_error` row `busy` |
```

Row at line 1026 (verdict `left`), replace the note

```
`unlit` has no journal file; the members of `status`'s refusals are `I::test_status` rows `corrupt-journal` and `store-busy`, and `HANDLED` is the `run` command's table |
```

with

```
`unlit` has no journal file, so `status` has no corrupt-journal refusal; a busy read is `D::test_reading_turns_an_operational_error_into_a_store_error` row `busy`, and `HANDLED` is the `run` command's table |
```

Row at line 1027, replace

```
| `CN::test_a_refusal_is_its_envelope_at_exit_3_with_no_argv_warning`, `I::test_status` | row `records-refused-store-busy` of `CN`; row `store-busy` of `I` |
```

with

```
| `CN::test_a_refusal_is_its_envelope_at_exit_3_with_no_argv_warning`, `D::test_reading_turns_an_operational_error_into_a_store_error` | row `records-refused-store-busy` of `CN`; row `busy` of `D` |
```

- [ ] **Step 3: Edit `README.md` Finding 170**

Replace

```
     `ValueError` propagates
     (`tests/modules/runstore/application/test_runs.py::test_a_value_error_that_is_no_refusal_propagates`). Closed by
     the deviation in [engine-deviations.md](../engine-deviations.md#only-a-refused-value-is-a-refusal). [test_cli.md,
     Finding 30](test_cli.md#findings)
```

with

```
     `ValueError` propagates
     (`tests/modules/runstore/application/test_record_phase.py::test_a_value_error_from_the_journal_propagates`; the
     refusal side is
     `tests/modules/runstore/adapters/test_runs_database.py::test_reading_turns_a_value_error_into_a_refusal_that_keeps_its_name`).
     Closed by the deviation in [engine-deviations.md](../engine-deviations.md#only-a-refused-value-is-a-refusal).
     [test_cli.md, Finding 30](test_cli.md#findings)
```

- [ ] **Step 4: Edit `engine-deviations.md` ("Only a refused value is a refusal")**

Replace

```
- **Differs from.** No recording: no scenario raises one outside a read. The pin is
  `tests/modules/runstore/application/test_runs.py::test_a_value_error_that_is_no_refusal_propagates`.
```

with

```
- **Differs from.** No recording: no scenario raises one outside a read. The pin is
  `tests/modules/runstore/application/test_record_phase.py::test_a_value_error_from_the_journal_propagates`, and
  `tests/modules/runstore/adapters/test_runs_database.py::test_reading_turns_a_value_error_into_a_refusal_that_keeps_its_name`
  for the refusal side.
```

- [ ] **Step 5: Check no dropped id is named and the meta-tests pass**

```bash
grep -rn "store-busy\|corrupt-journal\|test_a_value_error_that_is_no_refusal_propagates" docs/project
uv run pytest -q tests/architecture
```

Expected: the `grep` prints only `test_cli.md:310`, `:923` and `:1029` (`CN` row `records-refused-store-busy`) and `:1028` (the words "no corrupt-journal refusal"); no `I::`/`IR::` row id and no `test_a_value_error_that_is_no_refusal_propagates`. `tests/architecture` passes (`test_findings_name_their_closing.py`: every Finding still ends with its `Closed by ...` sentence). Unchanged and still true, nothing to edit: Finding 12 (`test_cli.md:33-35`, `IR::test_one_now_judges_the_whole_listing`), the row that names `IR::test_one_now_judges_the_whole_listing` near line 705, `test_cli_read_only.md:60` (`machine-wide-without-a-projects-row`, kept). No commit.

---

### Task 5: flips, ids, durations, gates and the one commit

**Files:**
- No new edits (flips are temporary and put back).

**Interfaces:**
- Consumes: everything from Tasks 1-4.
- Produces: the card's commit.

- [ ] **Step 1: See each test fail for the right reason (recipe step 4)**

Flip one expected outcome, run that one test with `-vv`, read that the failure shows the real outcome the id names, and put the expectation back. A flip that passes means the row does not reach its path: fix its `given`.

| Flip (temporary edit) | Run `-k` | The failure must show |
|---|---|---|
| `test_runs.py` row `project-listing`: `"status": "started"` in `FIRST_IN_FULL` → `"done"` | `"test_runs and project-listing"` | the real entry, `status` `started` |
| row `empty-project`: `_data()` → `_data(_entry("run-b", OTHER, project_id=2))` | `empty-project` | `'runs': []` |
| row `all-projects-asks-no-folder`: drop `_entry("run-b", OTHER, project_id=2)` | `all-projects-asks-no-folder` | three entries, `run-b` in the middle |
| row `live-lease-other-host-unprobed`: `live=True` → `live=False` | `live-lease-other-host-unprobed` | `'live': True` (and no `KeyError`) |
| row `live-lease-not-accepting`: `accepting=False` → `True` | `live-lease-not-accepting` | `'accepting': False` |
| row `dead-lease-stale`: `live=False` → `True` | `dead-lease-stale` | `'live': False` |
| row `dead-lease-dead-pid-here`: `live=False` → `True` | `dead-lease-dead-pid-here` | `'live': False` |
| row `one-now-for-the-listing`: `run-a`'s `live=False` → `True` | `"test_runs and one-now-for-the-listing"` | `run-a` `'live': False` |
| row `limit-zero`: kind `"CliError"` → `"StoreSchemaError"` | `limit-zero` | `kind='CliError'` |
| row `repo-dir-is-a-file`: kind `"RepoDirError"` → `"CliError"` | `"test_runs and repo-dir-is-a-file"` | `kind='RepoDirError'` |
| row `unknown-cursor`: kind → `"CliError"` | `unknown-cursor` | `kind='UnknownRunError'` |
| row `validation`: `BOGUS_REFUSAL` → `"x"` | `"test_runs and validation"` | `1 validation error for RunSummary` ... `input_value='bogus'` |
| `test_one_now_judges_the_whole_listing`: `1` → `2` | `test_one_now_judges_the_whole_listing` | `(1, [True, False])` |
| `test_the_first_run_listed_...`: `"run-c"` (both) → `"run-a"` | `test_the_first_run_listed` | `('run-c', 'run-c')` |
| `test_runs.py::test_an_error_...`: `sqlite3.DatabaseError` → `RuntimeError` | `"test_runs and does_not_handle"` | `sqlite3.DatabaseError: file is not a database` |
| `test_status.py` row `by-id-in-project`: `rows=ROWS` default → pass `rows=[]` | `by-id-in-project` | the real `rows` with `attempt` 1, `state` `ok` |
| row `latest-of-project`: `_data("run-c")` → `_data("run-a")` | `latest-of-project` | `'id': 'run-c'` |
| row `machine-wide-without-a-projects-row`: `StatusShown(...)` → `StatusRefused("UnknownRunError", "x")` | `machine-wide-without-a-projects-row` | `StatusShown` of `run-b` |
| row `no-id-no-folder-is-the-current-folder`: `_data("run-a")` → `_data("run-c")` | `no-id-no-folder` | `'id': 'run-a'` |
| row `isolation-warning`: `["fell back to direct"]` → `[]` | `isolation-warning` | `'warnings': ['fell back to direct']` |
| row `live-local-lease`: `integrity=LIVE` → `CLEAN` | `live-local-lease` | `'reason': 'lease is live'`, `claims` `['card:card-1']`, the pause request |
| row `stale-lease-claims-hidden`: `"claims": []` → `["card:card-1"]` | `stale-lease-claims-hidden` | `'claims': []`, `'live': False` |
| row `fresh-lease-of-another-host-...`: `live=True` → `False` | `fresh-lease-of-another-host` | `'live': True` (and no `KeyError`) |
| row `unknown-in-project`: kind → `"RepoDirError"` | `unknown-in-project` | `kind='UnknownRunError'` |
| row `repo-dir-refused-even-with-a-run-id`: kind → `"UnknownRunError"` | `repo-dir-refused-even-with-a-run-id` | `kind='RepoDirError'` |
| row `store-schema`: kind → `"ValidationError"` | `"test_status and store-schema"` | `kind='StoreSchemaError'` |
| row `validation`: `BOGUS_REFUSAL` → `"x"` | `"test_status and validation"` | `1 validation error for Run` ... `input_value='bogus'` |
| `test_status.py::test_an_error_...`: `sqlite3.DatabaseError` → `RuntimeError` | `"test_status and does_not_handle"` | `sqlite3.DatabaseError: file is not a database` |

Each run: `uv run pytest -q -vv tests/modules/runstore/application/test_runs.py tests/modules/runstore/application/test_status.py -k "<filter>"`. Then `git diff --stat` must show only the edits of Tasks 1-4.

- [ ] **Step 2: Durations and ids (recipe step 8)**

```bash
uv run pytest -q --durations=10 tests/modules/runstore/application/test_runs.py tests/modules/runstore/application/test_status.py
uv run pytest --collect-only -q tests/modules/runstore/application/test_runs.py tests/modules/runstore/application/test_status.py > /tmp/after.txt
diff /tmp/before.txt /tmp/after.txt
```

Expected:
- `43 passed`; every duration under 1 s (the drafts' slowest was 0.62 s). Name any test over 1 s in the report.
- The `diff` shows the summary line (`47 tests` → `43 tests`) and exactly these four gone lines (order as collected):

```
< tests/modules/runstore/application/test_runs.py::test_runs[store-busy]
< tests/modules/runstore/application/test_runs.py::test_a_value_error_that_is_no_refusal_propagates
< tests/modules/runstore/application/test_status.py::test_status[store-busy]
< tests/modules/runstore/application/test_status.py::test_status[corrupt-journal]
```

Then check the old fakes still have users, so nothing is deleted (spec section 3.8):

```bash
grep -rlw "FakeRunsReader\|FakeStatusReader" tests
grep -rlw "FakeRepoFolders" tests
```

Expected: `helpers.py`, `test_recording_reads.py` and the fakes' own files and port tests still name them; neither `test_runs.py` nor `test_status.py` appears.

- [ ] **Step 3: The three gates**

```bash
uv run pytest -q && uv run ruff check && uv run xarch check --strict
```

Expected: all green; `xarch` prints `OK: no violations`.

- [ ] **Step 4: Commit (recipe step 9)**

```bash
git add -A tests docs/project
git commit -m "tests(runstore): runs, status run the real code" \
  -m "test_runs and test_status run the real RunstoreController over RunsService/DbRunsReader, StatusService/DbStatusReader and LocalRepoFolders, with real SQLite and folders in the sandbox. Runs are seeded through the real journal; a lease of another process is made by a second wired program (hold, record, set the holder, optionally close the window or record a request, hand off, release). wired.py: RecordedRunSeed gains config, phases and attempts; rewrite_run sets columns of a runs row the controller never writes." \
  -m "Where the code and the plan disagree, the code wins:
- A busy read cannot be made fast: StoreBusyError comes only after BUSY_TIMEOUT_SECONDS = 30. Both store-busy rows are dropped (below).
- No corrupt journal on the status path: CorruptJournalError is raised only by adapters/journal_file.py, which DbStatusReader does not use. corrupt-journal is dropped as fake-only.
- No ValueError that is no refusal leaves a read: RunsDatabase.reading() turns every ValueError into RefusedValueError. The test moves to test_record_phase.py::test_a_value_error_from_the_journal_propagates; Finding 30, README Finding 170 and engine-deviations.md are re-pointed.
- RecordedRunSeed has no lease, phase-less events or started_at field: seeds are released (integrity compared, CLEAN), order is id DESC with started_at NULL, a lease is made in the test file by running(...).
- The validation kind is ValidationError, with pydantic's real text, computed (RunSummary for runs; a Run model over the runstore domain's RunStatus for status, since runs' contract may not be imported here).
- The unhandled error is the real sqlite3.DatabaseError (file is not a database).
- reader.calls goes (an own-code fake): test_one_now_judges_the_whole_listing keeps the clock read once and the live flags.
- No fake, port test or LEGACY_RUNSTORE entry goes: FakeRunsReader and FakeStatusReader are still named by helpers.py and test_recording_reads.py; FakeRepoFolders, FakeProcesses and FakeClock by others. Task 28 deletes them." \
  -m "Dropped: tests/modules/runstore/application/test_runs.py::test_runs[store-busy]: moved to tests/modules/runstore/adapters/test_runs_database.py::test_reading_turns_an_operational_error_into_a_store_error[busy]
Dropped: tests/modules/runstore/application/test_status.py::test_status[store-busy]: moved to tests/modules/runstore/adapters/test_runs_database.py::test_reading_turns_an_operational_error_into_a_store_error[busy]
Dropped: tests/modules/runstore/application/test_status.py::test_status[corrupt-journal]: fake-only
Dropped: tests/modules/runstore/application/test_runs.py::test_a_value_error_that_is_no_refusal_propagates: moved to tests/modules/runstore/application/test_record_phase.py::test_a_value_error_from_the_journal_propagates"
```

The run's workflow adds the `Plan-Hash` trailer to card commits. If you commit by hand on this card branch, end the message with the `Plan-Hash` trailer that the plan commit carries: `git log -1 --format=%B -- docs/superpowers/plans/rc-25-tests-runstore-c2a9ebf5.md | grep Plan-Hash`.

---

## Self-review (run against the spec)

1. **Spec coverage.**
   - §4.1 `wired.py` additions (`config`, `phases`, `attempts`, orphan refusal, `rewrite_run` with `LookupError`, foreign keys off, no event): Task 1.
   - §4.2 shared given: `SEEDS` and `running` in Task 2; `tree_seed`, `ROWS`, `STORIES`, `running` with `claims`/`request` in Task 3; `as_of_seq`/`store_id` read from the same store by `_filled` in both.
   - §4.3 (18 rows + 3 standalone = 21 ids): Task 2. §4.4 (21 rows + 1 standalone = 22 ids): Task 3.
   - §5 map rows and Findings: Task 4. §6 flips, ids, durations: Task 5 Steps 1-2. §3 disagreements and `Dropped:`: Task 5 Step 4. §2 `xarch where` and gates: Task 1 Step 1, each task's gate step, Task 5 Step 3. §8 out of scope: File Structure and Task 5 Step 2 (nothing deleted).
   - Departures from the spec's literal wording, the code wins (Plan notes): `running` spends no ids and the leasing program takes no `alive`; the `status` refusal text is computed with `create_model` over `RunStatus`, since `Run` may not be imported; `test_status` `chdir`s for every row, since the guard forbids an `if`; `test_runs` compares extra keys (`card_id`, `story_id`) that the spec's full-entry list omits.
2. **Placeholder scan:** every code step is complete file content; no "TBD"/"similar to".
3. **Type consistency:** `RecordedRunSeed` field names and tuple shapes match between Task 1 and `tree_seed` in Task 3; `rewrite_run(run_id, **columns)` matches `_bogus_status` (both files) and `_no_projects_row`; `HEAD`, `EVERY_PROJECT`, `_filled(program, then)` are defined in each file that uses them.
4. **Review Focus:** each of the five lines is mapped to a step; the wrong-path risks have a named flip in Task 5 Step 1.
<!-- task-pipeline: validated -->
