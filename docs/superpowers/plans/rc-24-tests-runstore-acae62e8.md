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

---

# RC.24 tests(runstore): events, request_control run the real code Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Move `tests/modules/runstore/application/test_events.py` and `test_request_control.py` off the old rig (`helpers.controller` over `FakeEventsReader`, `FakeControlRequests`, `FakeRepoFolders`, `FakeClock`, `FakeProcesses`) onto `wired(...)`, so every row runs the real `RunstoreController` over real SQLite and real folders under `SANDBOX`.

**Architecture:** One task, the migration recipe over two files. `wired.py` gains one helper, `bad_event`, which writes a raw `events` row that the journal never writes. `test_events.py` seeds runs through the real controller. Each row's `given` returns its own unwindowed read, and the answer is compared with that read by line index (`SEEN_HEAD` stands for the head). `test_request_control.py` makes another process's lease with a second wired program (`running(...)`, the RC.23 `elsewhere()` sequence plus the run row). A recorded row's lease token is compared as the placeholder `TOKEN`. Each table's `then` column stays a literal `Result` variant, because the `xarch` guard `scenario-coverage` reads that column and refuses lambdas.

**Tech Stack:** Python 3.13, pytest, SQLite (`sqlite3`), `uv`, `ruff`, `xarch`.

**Spec:** `docs/superpowers/specs/rc-24-tests-runstore-acae62e8.md` (prepended below, verbatim). Parent plan: `git show f649c345:docs/superpowers/plans/2026-12-09-real-code-tests.md` (Story D, Task 24, "The migration recipe").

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

- `uv run xarch where <path>` before creating or editing a file. These files may import `bootstrap/`, the runstore controller, `contract/`, `domain/`, `tests/fakes/` and `tests/modules/runstore/`. They never import runstore `adapters/`.
- No wall clock in a test. Every test runs in under 1 s (`--durations=10`).
- `tests/fakes/edges.py`, `tests/fakes/scripted_agent.py`, `tests/scenario/`, `tests/soak/`, `tests/acceptance/`, `tests/cli/`, the profile and `tests/architecture/test_rules.py` are not edited. Nothing under `unlit/` is expected to change.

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

- Item 1: only `test_events[store-busy]` goes. The commit body names it (Step 9), and Step 8's `diff` shows no other id gone.
- Item 2: Step 6 flips one row per `Result` variant and one assertion per standalone test. These givens are the most likely to reach the wrong path:
  - `escalations-project-resolved`: a store that is asked with the typed `~/repo` looks up no project and reads `[]`.
  - `escalations`: a store that pages by per-run `seq` reads `[]`, because every escalation line has `seq` 2.
  - `fresh-other-host-dead-pid`: a probe of pid 99 would raise `KeyError`.
  - `not-accepting`: the control window must really be closed.
- Item 3: the two programs share `DATA/unlit/runs.db` within one test only. The autouse `_empty_sandbox` fixture clears it, and `HOME` is set only through `monkeypatch`.
- Item 5: Step 7 runs `--durations=10`. Drafts of these files were run against the real code: the slowest test took 0.72 s.

## Plan notes (checked against the real code before writing)

The draft files below were run in this worktree at `9fefe4d0` with `bad_event` added. Then the worktree was restored. Results: 31 passed; `ruff check` clean; `xarch check --strict` "OK: no violations". The full-suite run is reported in the result note. These real-code facts differ from the spec's wording; the code wins (spec, section 3):

- **The first control row has `seq` 0, not 1.** `DbLeases.add_control`: "`seq` is 0 for the run's first request and one past the run's highest after that". So `recorded`, `already-recorded` and the located test expect `seq` 0, and `test_one_now_...` expects 0 then 1.
- **`before_seq` is compared with the global `seq` (`gseq`).** `DbEvents.read_last` filters `seq < ?` on the `events` table's global `seq`. In RUN_A, `seq` and `gseq` are both 1 to 5, so `before_seq=4` is `FULL["events"][3]["gseq"]`. `_full()` asserts that shape.
- **RUN_A's read is exactly** `(1,1,lease_acquired) (2,2,run_upsert) (3,3,story_upsert) (4,4,story_upsert) (5,5,subtask_upsert)`, with head 5. The three escalated seeds read `seq/gseq` `(2,2) (2,4) (2,6)`, so `after_seq=2` is `ESC[0]["gseq"]`. Paging by per-run `seq` would return no line.
- **The `then` column must be a literal variant.** The `xarch` guard `scenario-coverage` refuses a lambda or a helper call in `then` ("row ... names no variant in its then column"). So the expected values are written as `EventsShown({...})` / `ControlRecorded(...)`, and the actual answer is normalised by `_placed` (the RC.23 `_sized` pattern of `test_backup.py`):
  - In `test_events`, each line becomes its index in the given's own unwindowed read, and that read's head becomes `SEEN_HEAD`.
  - In `test_request_control`, the given's token becomes `TOKEN`.

  Because each `when` is a constant, the givens assert the anchors it relies on (`_full`, `_three_escalated`).
- **`DeadRunError`'s text has no token.** It names the pid, the host and the heartbeat's age. So `LEASE` carries the `TOKEN` placeholder, and the message is the real one.

---

## File Structure

- Modify `tests/modules/runstore/application/wired.py`: append `bad_event(...)` after `newer_store()`. It is support code for the integration tier's starting state, and it sits next to the other raw-SQLite helper.
- Rewrite `tests/modules/runstore/application/test_events.py` (same path, same function names, 13 of its 14 ids).
- Rewrite `tests/modules/runstore/application/test_request_control.py` (same path, same function names, all 18 ids).
- Modify `docs/project/engine-test-map/test_cli.md:718`: the note on row `cli-error-before-reading` only.

Nothing under `unlit/` changes. No fake, port test or `LEGACY_RUNSTORE` entry is deleted. `FakeEventsReader`, `FakeControlRequests` and `FakeRepoFolders` keep their other users until Task 28 (spec, section 3.7).

---

### Task 1: `events` and `request_control` run the real code

**Files:**
- Modify: `tests/modules/runstore/application/wired.py` (append after `newer_store`, which ends at line 150)
- Modify (rewrite): `tests/modules/runstore/application/test_events.py`
- Modify (rewrite): `tests/modules/runstore/application/test_request_control.py`
- Modify: `docs/project/engine-test-map/test_cli.md:718`

**Interfaces:**
- Consumes (already in `wired.py`): `wired(runs=(), now=NOW, alive=None, host=HERE, ...) -> Wired` (`.runstore`, `.app`, `.fakes`), `controller(**given) -> RunstoreController`, `RecordedRunSeed(id, repository=REPO, status="started", stories=(), subtasks=(), checkpoints=())` with `.run_row()`, `newer_store() -> None`, `NEWER_REFUSAL: str`, `RUNS_DB: Path`, `UNLIT: Path`. From `tests/fakes/edges.py`: `NOW`, `HERE`, `REPO`, `SANDBOX`.
- Produces: `bad_event(run_id: str, *, kind: str = "run_upsert", payload: str = "{}") -> None` in `tests/modules/runstore/application/wired.py`.

- [ ] **Step 1: Record the ids and check where the files sit**

```bash
uv run pytest --collect-only -q tests/modules/runstore/application/test_events.py tests/modules/runstore/application/test_request_control.py > /tmp/before.txt
grep -c '::' /tmp/before.txt
uv run xarch where tests/modules/runstore/application/test_events.py
uv run xarch where tests/modules/runstore/application/test_request_control.py
uv run xarch where tests/modules/runstore/application/wired.py
```

Expected: `32`. Each file is in the integration tier, which may import `bootstrap/`, the runstore controller, `contract/`, `domain/`, `tests/fakes/` and `tests/modules/runstore/`, and never runstore `adapters/`.

- [ ] **Step 2: Add `bad_event` to `wired.py`**

Append to the end of `tests/modules/runstore/application/wired.py`, after `newer_store` (`sqlite3` and `RUNS_DB` are already there):

```python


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
```

- [ ] **Step 3: Rewrite `test_events.py`**

Replace the whole of `tests/modules/runstore/application/test_events.py` with:

```python
"""Use case: list one run's events, or every run's escalations."""
import json
import shutil
import sqlite3
from dataclasses import replace
from pathlib import Path

import pytest

from tests.fakes.edges import REPO, SANDBOX
from tests.modules.runstore.application.wired import (
    NEWER_REFUSAL,
    RUNS_DB,
    UNLIT,
    RecordedRunSeed,
    bad_event,
    controller,
    newer_store,
    wired,
)
from unlit.modules.runstore.contract import EventsRefused, EventsShown, ShowEvents
from unlit.modules.runstore.domain.event_row import EventRow

STORY_1 = {"card_id": "s-1", "title": "Story", "level": 0}
STORY_2 = {"card_id": "s-2", "title": "Story 2", "level": 0}
SUBTASK = {"card_id": "c-1", "branch": "t/c-1", "base_branch": "main"}
RUN_A = RecordedRunSeed("run-a", stories=(STORY_1, STORY_2), subtasks=(("s-1", SUBTASK),))
MOVED = SANDBOX / "moved"
OTHER = SANDBOX / "other"
GONE = SANDBOX / "gone"
UNKNOWN_TEXT = "run 'run-x' is not in the projection (`unlit runs --all-projects` lists the ones that are)"


def _invalid_line() -> ValueError:
    """The error `EventRow.journal_line` raises for a kind outside `EventKind`."""
    unknown = EventRow(
        seq=1, project_id=1, run_id="run-a", run_seq=1, ts="2026-01-01T00:00:00Z", kind="no_such_kind", story_id=None,
        card_id=None, phase=None, attempt=None, schema=1, payload={}, source="live",
    )
    try:
        unknown.journal_line()
    except ValueError as error:
        return error
    raise AssertionError("journal_line accepted a kind outside EventKind")


INVALID = _invalid_line()
DECODE = json.JSONDecodeError("Expecting value", "not json", 0)


def _show(**given: object) -> ShowEvents:
    """Run `run-a`'s bare form, with `given` replacing any field."""
    fields = {
        "run_id": "run-a", "escalations": False, "project": None, "after_seq": None, "limit": None, "tail": None,
        "before_seq": None, **given,
    }
    return ShowEvents(**fields)


SEEN_HEAD = "the head the given's own read answered"
"""Stands for the head `given` read, wherever an answer's head is that one."""


def _read(when: ShowEvents) -> dict[str, object]:
    shown = controller().events(when)
    assert isinstance(shown, EventsShown), shown
    return shown.data


def _full() -> dict[str, object]:
    """`run-a`'s unwindowed read: the seed's five lines, `seq` and `gseq` 1 to 5, lease, run, two stories, subtask."""
    full = _read(_show())
    assert [(line["run_id"], line["seq"], line["gseq"], line["event"]) for line in full["events"]] == [
        ("run-a", 1, 1, "lease_acquired"),
        ("run-a", 2, 2, "run_upsert"),
        ("run-a", 3, 3, "story_upsert"),
        ("run-a", 4, 4, "story_upsert"),
        ("run-a", 5, 5, "subtask_upsert"),
    ], full
    assert full["head"] == 5, full
    return full


def _escalations(*runs: str) -> dict[str, object]:
    """Every run's escalation lines, one escalated `run_upsert` of each of `runs`, in that order."""
    seen = _read(_show(run_id=None, escalations=True))
    assert [(line["run_id"], line["event"], line["payload"]["status"]) for line in seen["events"]] == [
        (run_id, "run_upsert", "escalated") for run_id in runs
    ], seen
    return seen


def _escalated(run_id: str, repository: Path = REPO) -> RecordedRunSeed:
    return RecordedRunSeed(run_id, repository=repository, status="escalated")


def _run_a() -> dict[str, object]:
    wired(runs=(RUN_A,))
    return _full()


def _run_a_moved_away() -> dict[str, object]:
    wired(runs=(replace(RUN_A, repository=MOVED),))
    full = _full()
    shutil.rmtree(MOVED)
    return full


def _three_escalated() -> dict[str, object]:
    wired(runs=(_escalated("e-1"), _escalated("e-2"), _escalated("e-3"), RUN_A))
    seen = _escalations("e-1", "e-2", "e-3")
    assert [(line["seq"], line["gseq"]) for line in seen["events"]] == [(2, 2), (2, 4), (2, 6)], seen
    return seen


def _two_projects() -> dict[str, object]:
    wired(runs=(_escalated("e-1"), _escalated("e-9", OTHER)))
    return _escalations("e-1", "e-9")


def _one_project_gone() -> dict[str, object]:
    wired(runs=(_escalated("e-1", GONE), _escalated("e-9")))
    seen = _escalations("e-1", "e-9")
    shutil.rmtree(GONE)
    return seen


def _newer() -> None:
    newer_store()


def _invalid_kind() -> None:
    _run_a()
    bad_event("run-a", kind="no_such_kind")


def _payload_not_json() -> None:
    _run_a()
    bad_event("run-a", payload="not json")


def _placed(result: object, seen: dict[str, object] | None) -> object:
    """`result` with each line `seen` has replaced by its index in `seen`'s lines, and `seen`'s head by `SEEN_HEAD`;
    a line or a head `seen` does not have, and any refusal, are left as they are."""
    if not isinstance(result, EventsShown) or seen is None:
        return result
    lines = seen["events"]
    placed = [lines.index(line) if line in lines else line for line in result.data["events"]]
    head = SEEN_HEAD if result.data["head"] == seen["head"] else result.data["head"]
    return EventsShown({"events": placed, "head": head})


@pytest.mark.parametrize("given, when, then", [
    pytest.param(_run_a, _show(), EventsShown({"events": [0, 1, 2, 3, 4], "head": SEEN_HEAD}), id="run-forward"),
    pytest.param(_run_a, _show(tail=2), EventsShown({"events": [3, 4], "head": SEEN_HEAD}), id="run-tail"),
    pytest.param(
        _run_a, _show(before_seq=4, limit=2), EventsShown({"events": [1, 2], "head": SEEN_HEAD}),
        id="run-before-seq-with-limit",
    ),
    pytest.param(
        _run_a_moved_away, _show(after_seq=0, limit=2), EventsShown({"events": [0, 1], "head": SEEN_HEAD}),
        id="run-asks-no-folder",
    ),
    pytest.param(
        _three_escalated, _show(run_id=None, escalations=True, after_seq=2, limit=1),
        EventsShown({"events": [1], "head": SEEN_HEAD}), id="escalations",
    ),
    pytest.param(
        _two_projects, _show(run_id=None, escalations=True, project=Path("~/repo")),
        EventsShown({"events": [0], "head": SEEN_HEAD}), id="escalations-project-resolved",
    ),
    pytest.param(
        _one_project_gone, _show(run_id=None, escalations=True, project=GONE),
        EventsShown({"events": [0], "head": SEEN_HEAD}), id="escalations-project-not-a-folder",
    ),
    pytest.param(
        _newer, _show(tail=5, limit=2), EventsRefused("CliError", "--tail cannot be combined with --limit"),
        id="cli-error-before-reading",
    ),
    pytest.param(_run_a, _show(run_id="run-x"), EventsRefused("UnknownRunError", UNKNOWN_TEXT), id="unknown-run"),
    pytest.param(_newer, _show(), EventsRefused("StoreSchemaError", NEWER_REFUSAL), id="store-schema"),
    pytest.param(_invalid_kind, _show(), EventsRefused("ValidationError", str(INVALID)), id="validation"),
    pytest.param(_payload_not_json, _show(), EventsRefused("JSONDecodeError", str(DECODE)), id="json-decode"),
])
def test_events(given, when, then, monkeypatch):
    """`given` writes the store and answers its own unwindowed read, if any; a line of the answer stands as its index
    in that read, the head as `SEEN_HEAD`. `~` is `SANDBOX`, so `~/repo` is `REPO`."""
    monkeypatch.setenv("HOME", str(SANDBOX))
    seen = given()
    assert _placed(controller().events(when), seen) == then


def test_an_error_the_controller_does_not_handle_propagates():
    runstore = controller()
    UNLIT.mkdir(parents=True, exist_ok=True)
    RUNS_DB.write_bytes(b"not a database" * 100)
    with pytest.raises(sqlite3.DatabaseError, match="not a database"):
        runstore.events(_show())
```

The rows, read from the table:
- `given` is a function that writes the store through the real controller (or `newer_store()` / `bad_event(...)`). It returns the store's own unwindowed read, or `None` for a given whose rows expect a refusal.
- `_placed` turns each line of the answer into its index in that read, and the read's head into `SEEN_HEAD`. A line or head the read does not have stays as it is, so a failure shows the real line.
- `run-asks-no-folder`: the run's folder `SANDBOX / "moved"` is removed after its read, so the run is found by id with no folder there.
- `escalations-project-not-a-folder`: `SANDBOX / "gone"` is removed after the read, so the project is read with no folder there.
- `cli-error-before-reading`: the given is `newer_store()`. If the reader were asked, the answer would be `StoreSchemaError`.
- `store-busy` is gone (spec, section 3.1). A read's busy refusal comes only after the 30 s busy timeout.

- [ ] **Step 4: Run `test_events.py`**

```bash
uv run pytest -q tests/modules/runstore/application/test_events.py
```

Expected: `13 passed`.

- [ ] **Step 5: Rewrite `test_request_control.py`**

Replace the whole of `tests/modules/runstore/application/test_request_control.py` with:

```python
"""Use case: record a pause or a cancel for the process that holds a run."""
import os
from dataclasses import replace
from datetime import datetime, timedelta
from pathlib import Path

import pytest

from tests.fakes.edges import HERE, NOW, REPO, SANDBOX
from tests.modules.runstore.application.wired import NEWER_REFUSAL, RecordedRunSeed, controller, newer_store, wired
from unlit.kernel.stop import StopSignal
from unlit.modules.runstore.contract import (
    Applied,
    ApplyControls,
    ControlRecord,
    ControlRecorded,
    ControlRequestRefused,
    HandOffRun,
    HoldRun,
    Recorded,
    RecordRun,
    ReleaseRun,
    RequestControl,
    RunHeld,
    SetLeaseHolder,
    ShowEvents,
)
from unlit.modules.runstore.domain.errors import DeadRunError, NotAcceptingError, NotRunningError, UnknownRunError
from unlit.modules.runstore.domain.lease_row import ControlRow, LeaseRow

RUN = "run-c"
MISSING = SANDBOX / "missing"
LATER = NOW + timedelta(seconds=5)
STALE = NOW + timedelta(seconds=31)
RUN_EVENTS = ShowEvents(RUN, False, None, None, None, None, None)


def running(
    run_id: str = RUN,
    *,
    host: str = "elsewhere",
    pid: int = 41,
    now: datetime = NOW,
    alive: dict[int, bool] | None = None,
    accepting: bool = True,
    status: str = "started",
) -> str:
    """Leave the run `run_id` of `REPO` recorded with `status` and leased, at `now`, to `pid` on `host` by another
    program, its control window closed unless `accepting`; answer the lease's token."""
    runstore = wired(host=host, now=now, alive=alive).runstore
    hold = runstore.hold_run(HoldRun(REPO, run_id))
    assert isinstance(hold, RunHeld), hold
    recorded = runstore.record_run(RecordRun(RecordedRunSeed(run_id, status=status).run_row()))
    assert isinstance(recorded, Recorded), recorded
    assert runstore.set_lease_holder(SetLeaseHolder(REPO, run_id, hold.token, pid)) == Applied()
    if not accepting:
        runstore.apply_controls(ApplyControls(hold.token, lambda: None, StopSignal()))
    assert runstore.hand_off_run(HandOffRun(hold.token)) == Applied()
    assert runstore.release_run(ReleaseRun(hold.token)) == Applied()
    return hold.token


TOKEN = "the token of the lease the given left"
"""Stands for the token `running` answered, wherever a recorded row is addressed to that one."""

LEASE = LeaseRow(RUN, TOKEN, 41, "elsewhere", NOW, NOW, True)
"""The lease `running()` leaves, as the store reads it back, its token aside."""


def _cancelled() -> str:
    token = running()
    first = controller().request_control(RequestControl(RUN, "cancel", REPO))
    assert first == ControlRecorded(ControlRecord(ControlRow(RUN, 0, token, "cancel", NOW, None), False, "cancel")), first
    return token


def _nothing() -> None:
    return None


def _placed(answer: object, token: str | None) -> object:
    """`answer` with its row's lease replaced by `TOKEN` when it is `token`; any other answer as it is."""
    if isinstance(answer, ControlRecorded) and answer.record.row.lease == token:
        return ControlRecorded(replace(answer.record, row=replace(answer.record.row, lease=TOKEN)))
    return answer


@pytest.mark.parametrize("given, program, when, then", [
    pytest.param(
        running, {}, RequestControl(RUN, "pause", REPO),
        ControlRecorded(ControlRecord(ControlRow(RUN, 0, TOKEN, "pause", NOW, None), False, "pause")), id="recorded",
    ),
    pytest.param(
        _cancelled, {}, RequestControl(RUN, "pause", REPO),
        ControlRecorded(ControlRecord(ControlRow(RUN, 0, TOKEN, "cancel", NOW, None), True, "cancel")),
        id="already-recorded",
    ),
    pytest.param(
        _nothing, {}, RequestControl(RUN, "pause", REPO),
        ControlRequestRefused("UnknownRunError", str(UnknownRunError(RUN, None, control=True))), id="unknown-run",
    ),
    pytest.param(
        lambda: running(status="stopped"), {}, RequestControl(RUN, "pause", REPO),
        ControlRequestRefused("NotRunningError", str(NotRunningError(RUN, "stopped", "pause"))), id="not-running",
    ),
    pytest.param(
        running, {"now": STALE}, RequestControl(RUN, "cancel", REPO),
        ControlRequestRefused("DeadRunError", str(DeadRunError(RUN, LEASE, STALE))), id="dead-run",
    ),
    pytest.param(
        lambda: running(accepting=False), {}, RequestControl(RUN, "cancel", REPO),
        ControlRequestRefused("NotAcceptingError", str(NotAcceptingError(RUN))), id="not-accepting",
    ),
    pytest.param(
        newer_store, {}, RequestControl(RUN, "pause", REPO), ControlRequestRefused("StoreSchemaError", NEWER_REFUSAL),
        id="store-schema",
    ),
    pytest.param(
        _nothing, {}, RequestControl(RUN, "pause", MISSING),
        ControlRequestRefused("RepoDirError", f"--repo-dir '{MISSING}' is not a directory (resolved to {MISSING})"),
        id="repo-dir-missing",
    ),
    pytest.param(
        running, {}, RequestControl(RUN, "resume", REPO),
        ControlRequestRefused("ValueError", "unknown control command 'resume'; expected one of pause, cancel"),
        id="unknown-command",
    ),
])
def test_request_control(given, program, when, then):
    """`given` writes the store and answers the lease's token, if any, which a recorded row shows as `TOKEN`;
    `program` wires the requesting program."""
    token = given()
    assert _placed(controller(**program).request_control(when), token) == then


def test_one_now_judges_liveness_and_stamps_the_request():
    token = running()
    w = wired()
    reads = w.fakes.clock.reads

    paused = w.runstore.request_control(RequestControl(RUN, "pause", REPO))
    w.fakes.clock.advance(5)
    cancelled = w.runstore.request_control(RequestControl(RUN, "cancel", REPO))

    assert (paused, cancelled, w.fakes.clock.reads - reads) == (
        ControlRecorded(ControlRecord(ControlRow(RUN, 0, token, "pause", NOW, None), False, "pause")),
        ControlRecorded(ControlRecord(ControlRow(RUN, 1, token, "cancel", LATER, None), False, "cancel")),
        2,
    )


@pytest.mark.parametrize("when, kind", [
    pytest.param(RequestControl(RUN, "resume", MISSING), "ValueError", id="unknown-command"),
    pytest.param(RequestControl(RUN, "pause", MISSING), "RepoDirError", id="repo-dir-missing"),
])
def test_nothing_is_asked_before_the_command_and_the_folder_are_checked(when, kind):
    running()
    w = wired()
    before = w.runstore.events(RUN_EVENTS)
    reads = w.fakes.clock.reads

    answer = w.runstore.request_control(when)
    asked = w.fakes.clock.reads - reads

    assert (type(answer), answer.kind, asked, w.runstore.events(RUN_EVENTS)) == (ControlRequestRefused, kind, 0, before)


HERE_41 = {"host": HERE, "pid": 41, "alive": {41: True, os.getpid(): True}}


@pytest.mark.parametrize("given, program, verdict", [
    pytest.param(HERE_41, {"now": LATER, "alive": {41: True}}, True, id="fresh-here-alive"),
    pytest.param(HERE_41, {"now": LATER, "alive": {41: False}}, False, id="fresh-here-dead-pid"),
    pytest.param({"host": "other-host", "pid": 99}, {"now": LATER, "alive": {}}, True, id="fresh-other-host-dead-pid"),
    pytest.param(HERE_41, {"now": NOW + timedelta(seconds=30), "alive": {41: True}}, True, id="heartbeat-on-the-boundary"),
    pytest.param(HERE_41, {"now": STALE, "alive": {41: True}}, False, id="stale-31s"),
])
def test_liveness_is_judged_on_this_host(given, program, verdict):
    """`verdict` `True`: the request is recorded; `False`: it is refused as a dead run."""
    running(**given)

    answer = controller(**program).request_control(RequestControl(RUN, "pause", REPO))

    judged = (ControlRecorded, None) if verdict else (ControlRequestRefused, "DeadRunError")
    assert (type(answer), getattr(answer, "kind", None)) == judged, answer


def test_the_store_is_asked_as_the_located_repository_not_as_the_path_typed(monkeypatch):
    monkeypatch.setenv("HOME", str(SANDBOX))
    token = running()

    answer = controller().request_control(RequestControl(RUN, "pause", Path("~/repo")))

    assert answer == ControlRecorded(ControlRecord(ControlRow(RUN, 0, token, "pause", NOW, None), False, "pause"))
```

The rows, read from the table:
- `running(...)` is RC.23's `elsewhere()` sequence plus the run row: hold, record the run, set the holder, optionally close the control window with `apply_controls`, hand off, release. The lease stays, with `heartbeat_at = acquired_at = now`, and the call returns its token.
- The requesting program never holds a run, so RC.23's 1000-id spend is not needed. If a token clash shows (an unexpected `LeaseHeld` or a lease that is suddenly this program's), spend ids as `test_show_live_lease.py::elsewhere` does.
- `HERE_41` scripts pid 41 and this process's pid as alive for the holding program, because a hold on `HERE` probes them (as in `test_held_run.py`).
- `fresh-other-host-dead-pid` wires the requesting program with `alive={}`. Any probe would raise `KeyError`, which proves that no pid is probed for another host.
- `test_the_store_is_asked_as_the_located_repository_not_as_the_path_typed` sets `HOME` to `SANDBOX`, so `~/repo` locates to `REPO`. A store asked with the typed `~/repo` would find no project and refuse `UnknownRunError`.

- [ ] **Step 6: See each test fail for the right reason (recipe step 4)**

Flip one expected outcome, run that one test, read the failure, and put the expectation back. Each flip must fail, and the failure must show the real outcome that the id names. If a flip passes, that row does not reach its path: fix its `given`.

| Flip (temporary edit) | Run | The failure must show |
|---|---|---|
| `test_events.py` row `run-tail`: `[3, 4]` → `[2, 4]` | `-k "test_events and run-tail"` | the real answer `[3, 4]` |
| row `escalations`: `[1]` → `[]` | `-k "test_events and escalations]"` | `[1]` (paging by `gseq` reached e-2) |
| row `escalations-project-resolved`: `[0]` → `[]` | `-k escalations-project-resolved` | `[0]` (the `~` was located) |
| row `validation`: `"ValidationError"` → `"JSONDecodeError"` | `-k "test_events and validation"` | `EventsRefused(kind='ValidationError', ...)` |
| row `cli-error-before-reading`: kind → `"StoreSchemaError"` | `-k cli-error-before-reading` | `kind='CliError'` |
| `test_an_error_the_controller_does_not_handle_propagates`: `sqlite3.DatabaseError` → `RuntimeError` | `-k does_not_handle` | `sqlite3.DatabaseError: file is not a database` |
| `test_request_control.py` row `recorded`: `False` → `True` | `-k "test_request_control and recorded and not already"` | `already=False` and `lease='the token of the lease the given left'` |
| row `not-accepting`: `"NotAcceptingError"` → `"DeadRunError"` | `-k not-accepting` | `kind='NotAcceptingError'` |
| row `dead-run`: `STALE` in `DeadRunError(RUN, LEASE, STALE)` → `LATER` | `-k dead-run` | the real text `last heartbeat 31s ago` |
| `test_one_now_...`: `2` → `1` | `-k test_one_now` | `2` clock reads |
| `test_nothing_is_asked_...`: `0` → `1` | `-k test_nothing_is_asked` | `0` for both ids |
| `test_liveness_is_judged_on_this_host` row `fresh-other-host-dead-pid`: `True` → `False` | `-k fresh-other-host-dead-pid` | `ControlRecorded` (no `KeyError`: no probe) |
| `test_the_store_is_asked_...`: `False` → `True` | `-k test_the_store_is_asked` | `already=False` (recorded, not `UnknownRunError`) |

Each run: `uv run pytest -q -vv tests/modules/runstore/application/test_events.py tests/modules/runstore/application/test_request_control.py -k "<filter>"`. (`-vv` is needed: without it pytest truncates the compared `Result`s and the real outcome is not shown.) Then `git diff --stat` must show only the intended edits of Steps 2-5.

- [ ] **Step 7: Check durations and ids (recipe step 8)**

```bash
uv run pytest -q --durations=10 tests/modules/runstore/application/test_events.py tests/modules/runstore/application/test_request_control.py
uv run pytest --collect-only -q tests/modules/runstore/application/test_events.py tests/modules/runstore/application/test_request_control.py > /tmp/after.txt
diff /tmp/before.txt /tmp/after.txt
```

Expected:
- `31 passed`, and every duration is under 1 s (the drafts' slowest was 0.72 s).
- The `diff` shows the summary line (`32 tests` → `31 tests`) and one gone line:

```
< tests/modules/runstore/application/test_events.py::test_events[store-busy]
```

Then check what the old fakes are still used by. They all keep users, so nothing is deleted (recipe step 7, spec section 3.7):

```bash
grep -rlw FakeEventsReader tests
grep -rlw FakeControlRequests tests
grep -rlw FakeRepoFolders tests
```

Expected:
- `FakeEventsReader` is still named by `helpers.py` and `test_recording_reads.py`.
- `FakeControlRequests` is still named by `helpers.py`.
- `FakeRepoFolders` is still named by `test_runs`, `test_status`, `test_watch`, `test_logs` and `test_recording_reads`.
- Each fake's own file and port test also show up. Neither migrated file appears in any list.

- [ ] **Step 8: Reword the map row**

In `docs/project/engine-test-map/test_cli.md` line 718, replace

```
row `cli-error-before-reading` (the fake reader records no call: `am`'s `_refuse_to_open_the_db`)
```

with

```
row `cli-error-before-reading` (the refusal wins over a store that would refuse: `am`'s `_refuse_to_open_the_db`)
```

Then check that no map row names `store-busy` and that the meta-tests stay green:

```bash
grep -rn "store-busy" docs/project/engine-test-map/ ; echo "exit $?"
uv run pytest -q tests/architecture
```

Expected:
- The `grep` prints nothing and `exit 1`.
- `tests/architecture` passes.

- [ ] **Step 9: Gates and commit (recipe step 9)**

```bash
uv run pytest -q && uv run ruff check && uv run xarch check --strict
```

Expected: all three are green, and `xarch` prints `OK: no violations`.

```bash
git add -A tests docs/project/engine-test-map
git commit -m "tests(runstore): events, request_control run the real code" \
  -m "test_events and test_request_control run the real RunstoreController over EventsService/DbEventsReader, ControlService/DbControlRequests and LocalRepoFolders, with real SQLite and folders in the sandbox. Runs are seeded through the real journal. Another process's lease is made by a second wired program (hold, record the run, set the holder, optionally close the control window, hand off, release). wired.py gains bad_event, a raw events row the journal never writes, for a reader to refuse." \
  -m "Where the code and the plan disagree, the code wins:
- A busy read cannot be made fast: StoreBusyError comes only after BUSY_TIMEOUT_SECONDS = 30. store-busy is dropped (below). No map row names it.
- RecordedRunSeed has no lease and no events field. A live lease is made in the test file by running(...), and a bad event row by wired.bad_event.
- A bad event row is a raw row in the real database: no controller command writes an unknown kind or a payload that is not JSON.
- FakeRepoFolders' ~/repo mapping becomes the real ~ expansion, with HOME=SANDBOX through monkeypatch. Only ~ shows that the service located the path, because DbProjects.lookup resolves .. itself.
- The unhandled error is the real sqlite3.DatabaseError (file is not a database).
- Expected lines are read, not hand-written: each row is compared with its given's own unwindowed read by line index, and the head as SEEN_HEAD. A recorded control row's token is compared as TOKEN. The xarch guard scenario-coverage requires a literal variant in the then column.
- The first run_controls row has seq 0 (DbLeases.add_control). before_seq and the escalation after_seq page by the global seq (gseq).
- No fake, port test or LEGACY_RUNSTORE entry goes. FakeEventsReader, FakeControlRequests and FakeRepoFolders keep other users until Task 28." \
  -m "Dropped: tests/modules/runstore/application/test_events.py::test_events[store-busy]: moved to tests/modules/runstore/adapters/test_runs_database.py::test_reading_turns_an_operational_error_into_a_store_error[busy]"
```

The run's workflow adds the `Plan-Hash` trailer to card commits. If you commit by hand on this card branch, end the message with the `Plan-Hash` trailer that the plan commit carries: `git log -1 --format=%B -- docs/superpowers/plans/rc-24-tests-runstore-acae62e8.md | grep Plan-Hash`.

---

## Self-review (run against the spec)

1. **Spec coverage.**
   - §1/§4.1 (13 ids): Step 3. §4.1's standalone test: Step 3 (`test_an_error_the_controller_does_not_handle_propagates`).
   - §4.2 (18 ids, all kept): Step 5.
   - §4.3 `bad_event`: Step 2. It raises `LookupError` when the run has no `runs` row, as the spec's "raises when `run_id` has no `runs` row" asks.
   - §5 (map row 718, no `store-busy` row): Step 8. §6 (flips, durations, id diff): Steps 6-7.
   - §3 (disagreements in the commit body): Step 9. §2 (`xarch where`, gates): Steps 1 and 9.
   - §8 (out of scope): File Structure and Step 7 (nothing is deleted).
   - Where the plan departs from the spec's literal wording, the code wins, as listed under Plan notes:
     - Control `seq` 0. The spec said "the row's real seq (the first one)", which is 0.
     - `before_seq=FULL[3].gseq`. The spec said `FULL[3].seq`; the two are equal in RUN_A.
     - `then` is written as a literal variant plus `_placed`, because the spec's computed `then` is refused by `scenario-coverage`.
     - `run-forward`'s head check is in `_full()` (`head == 5 == last gseq`).
2. **Placeholder scan:** every code step is complete file content, and no "TBD"/"similar to" remains.
3. **Type consistency:**
   - `bad_event(run_id, *, kind, payload)` matches between Step 2 and the `_invalid_kind` / `_payload_not_json` givens.
   - `running(...) -> str` matches its callers. `LEASE`, `TOKEN` and `SEEN_HEAD` are defined before use, and `_placed` is defined in each file.
4. **Review Focus:** each of the five lines is mapped to a step above. The wrong-path risks have a named flip in Step 6.
<!-- task-pipeline: validated -->
