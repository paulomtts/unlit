# RC.24 tests(runstore): events, request_control run the real code: design

Card `acae62e8` (milestone M09 Real-code tests, story SD Runstore onto real code). Plan: Story D, Task 24 of
`docs/superpowers/plans/2026-12-09-real-code-tests.md`, and its "The migration recipe". Parent spec:
`docs/superpowers/specs/2026-12-09-real-code-tests-design.md`, called **RCT** below. Neither file is in this checkout's
tree. Read them with `git show f649c345:<path>` (the branch `docs/real-code-tests-spec` points at the same commit).
Blocked by RC.23 (`a5db137d`); its commits on this branch (`9fefe4d0` and before) are the precedent to copy:
`test_show_live_lease.py` / `test_find_live_claim.py` for a lease of another process made by a second wired program,
`test_held_run.py::test_apply_controls_answers_the_works_value` for a closed control window, `test_backup.py` for a
`RUNS_DB` that is not a database, `test_show_run_checkpoint.py` for a `refused` row by `newer_store()`.

## 1. Goal

Move `tests/modules/runstore/application/test_events.py` (118 lines, 14 ids) and `test_request_control.py` (151 lines,
18 ids) off the old rig (`helpers.controller` over `FakeEventsReader`, `FakeControlRequests`, `FakeRepoFolders`,
`FakeClock`, `FakeProcesses` passed in by hand) onto `wired(...)` of `tests/modules/runstore/application/wired.py`, so
every row runs the real `RunstoreController` over the real `EventsService` / `DbEventsReader`, `ControlService` /
`DbControlRequests` and `LocalRepoFolders`, with real SQLite and real folders under `SANDBOX`. 31 ids are kept; 1 is
dropped by name (section 3.1). The card fits one sitting; no split.

## 2. Inherited constraints

- RCT 4.2-4.4 (lines 230-298): `FakeEventsReader` and `FakeControlRequests` are fakes of own code over SQLite;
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

1. **A busy read cannot be made fast.** A read's `StoreBusyError` comes only after `BUSY_TIMEOUT_SECONDS = 30`
   (`unlit/modules/runstore/adapters/runs_database.py:27`, `:154`). The id is dropped:
   - `test_events.py::test_events[store-busy]`: moved to
     `tests/modules/runstore/adapters/test_runs_database.py::test_reading_turns_an_operational_error_into_a_store_error[busy]`

   No map row names `store-busy` (checked with `grep`).
2. **`RecordedRunSeed` has no lease and no events field** (the plan names both). Seeds are released after recording
   (`wired.py:_record`), so a seeded run has no lease. A live lease is made in the test file by a second wired program
   (section 4.2, `running(...)`), as RC.23 did with `elsewhere()`; no `lease` field is added to `RecordedRunSeed`.
3. **A bad event row is a raw row in the real database.** No controller command writes an event of an unknown kind or
   a payload that is not JSON. `wired.py` gains one helper beside `newer_store` (section 4.3), which inserts a row into
   `RUNS_DB`'s `events` table with `sqlite3` (the table has no `CHECK` on `kind` and its triggers block only
   `UPDATE` / `DELETE`).
4. **`FakeRepoFolders`' `~/repo` -> `/home/u/repo` becomes the real `~` expansion.** `LocalFiles.expand_user` is
   `Path.expanduser`, so the tests that need a `~` spelling run with `monkeypatch.setenv("HOME", str(SANDBOX))`, and
   `Path("~/repo")` locates to `REPO`. A `..` or relative spelling is not used for "located" proofs here:
   `DbProjects.lookup` resolves the path itself, so such a spelling would pass even if the service sent the typed path.
   Only `~` (which `resolve` does not expand) shows that the service located it. Map rows `test_cli.md:45`, `:742`,
   `:750`, `:1203` stay true.
5. **The unhandled error is real.** `RunstoreController.events` does not catch `sqlite3.DatabaseError`; `RUNS_DB`
   holding bytes that are not a database raises `sqlite3.DatabaseError` (`file is not a database`), not
   `RuntimeError("boom")`. The test keeps its name.
6. **Expected payloads are read, not hand-written.** Event lines carry the real `seq`, `gseq`, `ts` (`NOW` of
   `edges.py`) and payloads the real journal writes. The run windows and the escalation pages are checked against the
   unwindowed read of the same store (section 4.1), and the unwindowed read itself is checked for its kinds and runs.
7. **No fake, port test or `LEGACY_RUNSTORE` entry goes in this card.** After it, `FakeEventsReader` is still used by
   `helpers.py` and `test_recording_reads.py`, `FakeControlRequests` by `helpers.py`, and `FakeRepoFolders` by
   `test_runs`, `test_status`, `test_watch`, `test_logs`, `test_recording_reads`. Task 28 deletes them (as RC.23 kept
   `FakeRunReads`).

The commit message and the report name each of these.

## 4. Observable behaviour, per file

Both files import from `tests.modules.runstore.application.wired` (`wired`, `controller`, `RecordedRunSeed`,
`newer_store`, `NEWER_REFUSAL`, `RUNS_DB`, and the new `bad_event`) and from `tests.fakes.edges` (`NOW`, `HERE`, `REPO`,
`SANDBOX`), never from `helpers`, and no longer import `FakeEventsReader`, `FakeControlRequests`, `FakeRepoFolders`,
`FakeClock`, `FakeProcesses`, `EventRow`, `EventsRead`, `StoreBusyError` or `StoreSchemaError`. The sandbox is emptied
before each test by the autouse fixture in `conftest.py`.

### 4.1 `test_events.py` (14 ids before, 13 kept)

Given state (a per-row setup the test runs before wiring the controller; the table may hold a setup name or callable):

- **RUN_A**: `RecordedRunSeed("run-a", stories=(STORY_1, STORY_2), subtasks=(("s-1", SUBTASK),))` with valid story /
  subtask rows (the RC.23 shapes: `STORY_1 = {"card_id": "s-1", "title": "Story", "level": 0}`,
  `STORY_2 = {"card_id": "s-2", "title": "Story 2", "level": 0}`, `SUBTASK = {"card_id": "c-1", "branch": "t/c-1",
  "base_branch": "main"}`). Its unwindowed read (`_show()`) is `FULL`; the test asserts `len(FULL["events"]) >= 5`,
  every line's `run_id` is `run-a`, and the line `event`s include `run_upsert`, `story_upsert` and `subtask_upsert`.
  (Checked against the real code: a seed records `lease_acquired`, `run_upsert`, one `story_upsert` per story, one
  `subtask_upsert` per subtask, and its release writes no event, so RUN_A has exactly 5 lines with `seq` 1 to 5.)
- **ESCALATED**: three seeds `e-1`, `e-2`, `e-3` with `status="escalated"` in `REPO`, plus RUN_A (status `started`).
  The unfiltered escalation read `ESC = events(_show(run_id=None, escalations=True))` has exactly three lines, all
  `event` `run_upsert` with `payload.status` `escalated`, runs `e-1`, `e-2`, `e-3` in that order (checked: one
  escalated seed writes exactly one escalated `run_upsert`). `escalations` pages by the global `seq`: `after_seq` is
  compared with a line's `gseq`, not its per-run `seq`.

| Id | Given | When | Then |
|---|---|---|---|
| `run-forward` | RUN_A | `_show()` | `EventsShown(FULL)` with `FULL["head"]` the store's head (equal to the last line's `gseq`) |
| `run-tail` | RUN_A | `_show(tail=2)` | events `FULL["events"][-2:]`, same head |
| `run-before-seq-with-limit` | RUN_A | `_show(before_seq=FULL[3].seq, limit=2)` | events `FULL["events"][1:3]`, same head |
| `run-asks-no-folder` | RUN_A seeded in `SANDBOX / "moved"`, that folder then removed (`shutil.rmtree`) | `_show(after_seq=0, limit=2)` | events `FULL["events"][:2]` (`FULL` read the same way before removing): a run is found by id, no folder asked |
| `escalations` | ESCALATED | `_show(run_id=None, escalations=True, after_seq=ESC[0].gseq, limit=1)` | events `[ESC[1]]`, head of `ESC` |
| `escalations-project-resolved` | `HOME=SANDBOX`; escalated `e-1` in `REPO`, escalated `e-9` in `SANDBOX / "other"` | `project=Path("~/repo")` | only `e-1`'s escalation line (non-empty: a typed `~/repo` would look up no project and read empty) |
| `escalations-project-not-a-folder` | escalated `e-1` in `GONE = SANDBOX / "gone"`, folder then removed; escalated `e-9` in `REPO` | `project=GONE` | only `e-1`'s escalation line: read whether or not a folder is there |
| `cli-error-before-reading` | `newer_store()` | `_show(tail=5, limit=2)` | `EventsRefused("CliError", "--tail cannot be combined with --limit")` (the `CliError` wins over the store's refusal: nothing was read) |
| `unknown-run` | RUN_A | `_show(run_id="run-x")` | `EventsRefused("UnknownRunError", UNKNOWN_TEXT)` (text unchanged) |
| `store-schema` | `newer_store()` | `_show()` | `EventsRefused("StoreSchemaError", NEWER_REFUSAL)` |
| `validation` | RUN_A, then `bad_event("run-a", kind="no_such_kind")` | `_show()` | `EventsRefused("ValidationError", text)`, `text` the message `EventRow.journal_line` raises for that row's kind (built as `_invalid_line` does today; if the real message carries values of the real row, build the row from those values) |
| `json-decode` | RUN_A, then `bad_event("run-a", payload="not json")` | `_show()` | `EventsRefused("JSONDecodeError", str(json.JSONDecodeError("Expecting value", "not json", 0)))` |

`test_an_error_the_controller_does_not_handle_propagates`: `UNLIT` made and `RUNS_DB` written with bytes that are not a
database (as `test_backup.py`); `controller().events(_show())` raises `sqlite3.DatabaseError` matching
`not a database`.

The row `asked` column goes: the old assertion on `FakeEventsReader.calls` becomes the window the lines show. The
`cli-error-before-reading` proof is the refusal kind under a store that would refuse (`newer_store()`): had the reader
been asked, the answer would be `StoreSchemaError`.

### 4.2 `test_request_control.py` (18 ids, all kept)

`RUN = "run-c"`. A test-local helper, the `elsewhere()` sequence of RC.23 plus the run row:

`running(run_id=RUN, *, host="elsewhere", pid=41, now=NOW, alive=None, accepting=True, status="started") -> str`:
program A = `wired(host=host, now=now, alive=alive)`; `hold_run(HoldRun(REPO, run_id))` (asserted `RunHeld`);
`record_run(RecordRun(RecordedRunSeed(run_id, status=status).run_row()))` (asserted `Recorded`);
`set_lease_holder(SetLeaseHolder(REPO, run_id, token, pid))` (asserted `Applied()`); when not `accepting`,
`apply_controls(ApplyControls(token, work, StopSignal()))` (closes the window on exit); `hand_off_run`, `release_run`
(each asserted `Applied()`). The lease row stays with `heartbeat_at = acquired_at = now`, `host`, `pid`, `accepting`.
Returns the token. For `host=HERE`, `alive` scripts `pid` and `os.getpid()` (as in `test_held_run.py`). This sequence
was run against the real code: the lease stays, `apply_controls` closes the window (`NotAcceptingError` follows), and
the control rows' `lease` is the token.

`LEASE(token, *, host="elsewhere", pid=41) = LeaseRow(RUN, token, pid, host, NOW, NOW, True)` is the lease the real
store reads back.

`test_request_control` rows (the controller is `controller()` unless said; `REPO` exists):

| Id | Given | When | Then |
|---|---|---|---|
| `recorded` | `t = running()` | `RequestControl(RUN, "pause", REPO)` | `ControlRecorded(ControlRecord(ControlRow(RUN, seq, t, "pause", NOW, None), False, "pause"))`, `seq` the row's real seq (the first one) |
| `already-recorded` | `running()`, then a `cancel` recorded | `pause` | `ControlRecorded` with `already=True`, `effective="cancel"`, `row` the cancel's row (as the first request answered it) |
| `unknown-run` | nothing recorded | `pause` | `ControlRequestRefused("UnknownRunError", str(UnknownRunError(RUN, None, control=True)))` |
| `not-running` | `running(status="stopped")` | `pause` | `ControlRequestRefused("NotRunningError", str(NotRunningError(RUN, "stopped", "pause")))` |
| `dead-run` | `t = running()`; `controller(now=NOW + 31 s)` | `cancel` | `ControlRequestRefused("DeadRunError", str(DeadRunError(RUN, LEASE(t), NOW + 31 s)))` |
| `not-accepting` | `running(accepting=False)` | `cancel` | `ControlRequestRefused("NotAcceptingError", str(NotAcceptingError(RUN)))` |
| `store-schema` | `newer_store()` | `pause` | `ControlRequestRefused("StoreSchemaError", NEWER_REFUSAL)` |
| `repo-dir-missing` | nothing | `RequestControl(RUN, "pause", MISSING)`, `MISSING = SANDBOX / "missing"` | `ControlRequestRefused("RepoDirError", f"--repo-dir '{MISSING}' is not a directory (resolved to {MISSING})")` |
| `unknown-command` | `running()` | `RequestControl(RUN, "resume", REPO)` | `ControlRequestRefused("ValueError", "unknown control command 'resume'; expected one of pause, cancel")` |

`test_one_now_judges_liveness_and_stamps_the_request`: `t = running()`; program `w = wired()`; `reads0 =
w.fakes.clock.reads`; `pause`; `w.fakes.clock.advance(5)`; `cancel`. Then: the two answers' `row.requested_at` are
`NOW` and `NOW + 5 s`, both `ControlRecorded` with `already=False`; `w.fakes.clock.reads - reads0 == 2` (one read per
request judges and stamps). The second request, at `NOW + 5 s`, is judged live (heartbeat 5 s old): it is recorded.

`test_nothing_is_asked_before_the_command_and_the_folder_are_checked` (ids `unknown-command`, `repo-dir-missing`):
`running()` first, then `w = wired()`, `before = w.runstore.events(<run RUN>)`, `reads0 = w.fakes.clock.reads`.

- `unknown-command`: `RequestControl(RUN, "resume", MISSING)`: the refusal kind is `ValueError`, not `RepoDirError`
  (the command is checked before the folder is located).
- `repo-dir-missing`: `RequestControl(RUN, "pause", MISSING)`: the refusal kind is `RepoDirError`.

Both: `w.fakes.clock.reads - reads0 == 0`, and `w.runstore.events(<run RUN>) == before` (no `control_requested`
event, so no `run_controls` row, was written).

`test_liveness_is_judged_on_this_host` (5 ids kept; the `verdict` column stays, its meaning is the real answer):
`verdict True` means `ControlRecorded`, `False` means `ControlRequestRefused` of kind `DeadRunError`.

| Id | Given (`running(...)`) | Requesting program | Verdict |
|---|---|---|---|
| `fresh-here-alive` | `host=HERE, pid=41, alive={41: True, ...}` | `controller(now=NOW + 5 s, alive={41: True})` | True |
| `fresh-here-dead-pid` | as above | `controller(now=NOW + 5 s, alive={41: False})` | False |
| `fresh-other-host-dead-pid` | `host="other-host", pid=99` | `controller(now=NOW + 5 s, alive={})` (an unscripted pid raises `KeyError`: no probe for another host) | True |
| `heartbeat-on-the-boundary` | `host=HERE, pid=41` | `controller(now=NOW + 30 s, alive={41: True})` | True |
| `stale-31s` | `host=HERE, pid=41` | `controller(now=NOW + 31 s, alive={41: True})` | False |

`test_the_store_is_asked_as_the_located_repository_not_as_the_path_typed`: `HOME=SANDBOX` (monkeypatch), `running()`;
`RequestControl(RUN, "pause", Path("~/repo"))` answers `ControlRecorded` with `already=False` (the typed `~/repo` has
no project row, so a store asked with it would refuse `UnknownRunError`).

### 4.3 `wired.py`: `bad_event`

`bad_event(run_id: str, *, kind: str = "run_upsert", payload: str = "{}") -> None`: insert into `RUNS_DB`'s `events`
one row of the recorded run `run_id`: its `project_id` read from the `runs` row, `run_seq` one above the run's highest,
`ts` `"2026-01-01T00:00:00Z"`, `schema` 1, `source` `live`, the given `kind` and raw `payload` text. Docstring states
the contract: a row the journal itself never writes, for a reader to refuse; raises when `run_id` has no `runs` row.
Uses `sqlite3` as `newer_store` does; the connection is closed.

## 5. Map rows

`docs/project/engine-test-map/test_cli.md` names `IE::` (this `test_events.py`) and `QI::` (this
`test_request_control.py`). Every id is kept except `store-busy`, which no row names. Line 718's note "(the fake reader
records no call: `am`'s `_refuse_to_open_the_db`)" is reworded to the real proof: "(the refusal wins over a store that
would refuse: `am`'s `_refuse_to_open_the_db`)". No other row changes; the meta-tests in `tests/architecture/` stay
green.

## 6. Tests that prove it (tier and why)

All are integration tier (`tests/modules/runstore/application/`): they drive the real controller through the real
program wired by `bootstrap/` over the edge fakes, which is the tier the plan assigns to application use cases.

- `test_events.py::test_events[...]` 13 rows and `test_an_error_the_controller_does_not_handle_propagates` (section
  4.1).
- `test_request_control.py::test_request_control[...]` 9 rows, `test_one_now_judges_liveness_and_stamps_the_request`,
  `test_nothing_is_asked_before_the_command_and_the_folder_are_checked[...]` 2 rows,
  `test_liveness_is_judged_on_this_host[...]` 5 rows,
  `test_the_store_is_asked_as_the_located_repository_not_as_the_path_typed` (section 4.2).
- No new test for `bad_event`: it is support code whose only users are the `validation` and `json-decode` rows, and
  each is seen failing with its outcome flipped (recipe step 4).

Recipe step 4 applies to every row: flip one expected outcome per `Result` variant and per standalone test, read that
the failure shows the real outcome, put it back. A row that passes flipped does not reach its path: fix its given.

Collected ids: 32 before, 31 after; `diff /tmp/before.txt /tmp/after.txt` shows only `test_events[store-busy]`.
Every test under 1 s (`--durations=10`).

## 7. Error paths and risks

- `running(...)` for `host=HERE` probes pids through `FakeProcesses`; an unscripted pid raises `KeyError`. Script
  `os.getpid()` too if the real hold or holder check probes it (as `test_held_run.py` does).
- Program A and program B share `DATA/unlit/runs.db` and the same `FakeIdSource` sequence. Program B never holds in
  these tests, so RC.23's 1000-ids spend is not needed; if a token clash shows, spend as RC.23 does.
- A seeded run whose folder is removed must still be found by id (`run-asks-no-folder`); if recording needs the
  folder, remove it after wiring.
- `HOME` is changed only by `monkeypatch.setenv`, so it is restored after the test.

## 8. Out of scope

- The other Story D batches (`test_runs`, `test_status`, `test_watch`, `test_logs`, `test_recording_reads`): RC.25-28
  and RC.23b.
- Deleting `FakeEventsReader`, `FakeControlRequests`, `FakeRepoFolders`, their port tests, `helpers.py`, or any
  `LEGACY_RUNSTORE` entry: Task 28 (section 3.7).
- A `lease` or `events` field on `RecordedRunSeed`; a fast read-busy path; any change under `unlit/` (none is expected;
  a bug the real code shows is fixed with a test and, if it deviates from `am`, written up in
  `docs/project/engine-deviations.md`).
- `tests/fakes/edges.py`, `tests/fakes/scripted_agent.py`, `tests/scenario/`, `tests/soak/`, `tests/acceptance/`,
  `tests/cli/`, the profile, `tests/architecture/test_rules.py`.

## 9. For the planner

One task (the card is one recipe run over two files, about 270 lines): add `bad_event` to `wired.py`, migrate
`test_events.py`, migrate `test_request_control.py`, update map row 718, run the recipe's steps 1-9, one commit:

```bash
git add -A tests docs/project/engine-test-map
git commit -m "tests(runstore): events, request_control run the real code" \
  -m "Dropped: tests/modules/runstore/application/test_events.py::test_events[store-busy]: moved to tests/modules/runstore/adapters/test_runs_database.py::test_reading_turns_an_operational_error_into_a_store_error[busy]"
```

The commit body also names the disagreements of section 3. The plan carries the Global Constraints and Review Focus of
the parent plan verbatim.
