# RC.29 tests(harness): the first eight harness files run the real code over `wired(...)`

Card `a90ff635`, subtask of story SE "Harness onto real code" (`38bccf1f`), milestone M09 "Real-code tests"
(`7d388aed`). Parent design: `docs/superpowers/specs/2026-12-09-real-code-tests-design.md` on branch
`docs/real-code-tests-spec` (commit `f649c345`), called **D** below with its line numbers. Parent plan:
`docs/superpowers/plans/2026-12-09-real-code-tests.md`, Story E, Task 29, and "The migration recipe".

## 1. Goal

Eight test files of `tests/modules/harness/application/` stop building `HarnessController` by hand over fakes of
`unlit`'s own code (`FakeLogTail`, `FakeRunFolders`, `FakeProjectLocks`, `Mock(spec=DetachFiles)`) and instead drive
the controller that `build_app` wires, over the edge fakes only. Every test keeps its path, its function name and its
row ids; each proves at least what it proved before (D section 7, lines 457-474).

The card also creates the module's `wired.py`, the first `wired.py` of any module in this checkout (none exists yet:
`ls tests/modules/*/application/wired.py` finds nothing).

## 2. Inherited constraints

- Only the edges are faked: the ten fakes of D 4.1 (lines 215-228) plus `Mock(spec=Reexec)`. Disk is real, in the
  sandbox (D 4.4, lines 280-298). `FakeLogTail` and `FakeProjectLocks` are own-code/disk fakes (D 4.4);
  `Mock(spec=DetachFiles)` is an own fire-only port mock that goes the same way (D 4.5, lines 300-307).
- `wired(...)`/`controller(...)` live in `tests/modules/<module>/application/wired.py`, call `wired_app`, and write
  starting state through the real code (D 5.3, lines 364-401, esp. 398-401).
- `SANDBOX`, `DATA`, `REPO`, `fresh_sandbox()`, `fake_edges`, `wired_app` come from `tests/fakes/edges.py` (D 5.3,
  lines 366-396); the sandbox is emptied before every test by the module's autouse fixture.
- Not loosening: an assertion on an own-code fake's record becomes an assertion on the `Result`, on a real read (a
  file's text), or on an edge fake's record; every id that goes is named under `Dropped:` (D 7, lines 461-467).
- Speed: every migrated test well under 1 s; `--durations=10` reported (D 8, lines 476-493).
- The plan's interface for Task 29 (verbatim): `wired(logs: Mapping[Path, str] | None = None, now: datetime = NOON_ISH,
  probes: FakeProbeRunner | None = None, launcher: FakeProcessLauncher | None = None, detacher: FakeDetacher | None =
  None) -> Wired` and `controller(**given) -> HarnessController`; `Wired` holds `harness`, `app` and `fakes`; `logs`
  are written as files under `SANDBOX`; the run folders are the real store's (`DATA`).
- Repository rules: no `#` comments in `tests/`; docstrings state the contract only; `uv run xarch where` was run for
  `wired.py` (support, integration tier; may import the harness controller, contract, domain, ports, `kernel/`,
  `bootstrap/`, `tests/fakes/`; test code only from `tests/modules/harness/`).

## 3. What exists (the code wins over the card)

- `tests/modules/harness/application/conftest.py` already exists with the autouse `fresh_sandbox()` fixture. It is
  **not** created or changed.
- Real harness wiring: `unlit/bootstrap/app.py` `_harness` builds `LocalLogTail`, `RunstoreRunFolders(runstore)`,
  `LocalDetachFiles()`, `ProcessProjectLocks(...)` and takes `clock`, `reexec`, `detacher`, `probes`, `launcher` from
  the edges. `App.harness` is the `HarnessController`.
- Real run folder: `DATA / "unlit" / "runs" / <run_id>`; boards folder: `DATA / "unlit" / "boards"`; both made with
  `mkdir(parents=True, exist_ok=True)`. A runstore `OSError` reaches the caller as
  `DetachRefused("RunFolderUnavailableError", "<OSError kind>: <message>")`.
- `LocalDetachFiles.open_log` is `os.open(... O_CREAT|O_APPEND[|O_EXCL], 0o600)` and does not make the folder;
  `replace_whole` writes via `mkstemp(dir=parent)` then `os.replace`.
- `HarnessController` (`unlit/modules/harness/application/controller.py:100-140`) maps `OSError`,
  `RunFolderUnavailableError`, `UnsafeNameError` to `DetachRefused(kind, message)`, and in `open_board_log` a
  `FileExistsError` to `BoardLogTaken(Path(error.filename))`.

## 4. Behaviour of the new support file `tests/modules/harness/application/wired.py`

Module docstring: the harness controller as `build_app` wires it over the edge fakes, with its files in the sandbox.

- `NOON_ISH = datetime(2026, 10, 7, 13, 0, tzinfo=ZoneInfo("America/Sao_Paulo"))`. The same value stays in
  `helpers.py` because Task 30's files still import it from there.
- `STEM = "20261004T090000Z-" + "ab" * 32` (a board run's stem), moved here from `helpers.py`.
- `@dataclass(frozen=True) class Wired` with fields `harness: HarnessController`, `app: App`, `fakes: FakeEdges`.
- `wired(logs=None, now=NOON_ISH, probes=None, launcher=None, detacher=None) -> Wired`, exactly the plan's signature:
  1. builds `fake_edges(now=now, **{each of probes/launcher/detacher that is not None})`;
  2. for each `(path, text)` in `logs`: the path must lie under `SANDBOX` (`path.relative_to(SANDBOX)`, which raises
     `ValueError` otherwise); its parent folders are made and `text` is written as the whole file;
  3. builds `app = wired_app(fakes)` and returns `Wired(app.harness, app, fakes)`.
- `controller(**given) -> HarnessController` is `wired(**given).harness`.
- No other keyword is added: the refusals of these eight files are set up by the tests as real files and folders under
  `DATA` after `wired(...)` returns.

## 5. Behaviour per migrated file

All files import `wired`/`controller` (and `NOON_ISH`, `STEM` where used) from
`tests.modules.harness.application.wired` and no longer import `helpers`. Every path literal becomes a sandbox path
(`SANDBOX`/`DATA` of `tests/fakes/edges.py`). Messages of real `OSError`s hold sandbox paths: expected values are
built from `DATA` with f-strings, and each expected text is the exact one a flipped run shows (recipe step 4).

### 5.1 `test_list_harnesses.py`
Import swap only. Row id kept; `then` unchanged.

### 5.2 `test_build_command.py`
Import swap. `PROMPT`, `RESULT`, `CWD` become paths under `DATA`/`SANDBOX` (nothing is read; the argv must still embed
the given `PROMPT`). The relative-cwd row keeps `Path("work/tree")` and its message unchanged. Three ids kept.

### 5.3 `test_resolve_replay.py`
`runner = FakeProbeRunner(); harness = controller(probes=runner)`. Body unchanged (the runner is an edge, so
`runner.calls` stays asserted). Ids (one per recording case) kept.

### 5.4 `test_read_limit.py`
- `LOG = SANDBOX / "d" / "unlit" / "runs" / "r1" / "card" / "plan.1" / "stdout.log"` (any sandbox path).
- `test_read_limit`: `given` becomes `{"logs": {LOG: text}}`; the `unreadable-log` row is `{}` (the file does not
  exist). Called as `controller(**given).read_limit(when)`. Four ids and `then` values kept.
- `test_the_clock_is_read_once_and_only_for_a_readable_log`: builds `w = wired(**given)`, records
  `before = w.fakes.clock.reads`, calls `read_limit(ReadLimit(LOG))`, asserts
  `w.fakes.clock.reads - before == reads` (1 for a readable log, 0 for a missing one). The `log.calls == [LOG]` half
  of the old assertion goes: it read `FakeLogTail`, own code (named in the commit body, not under `Dropped:`; no id
  goes). If `build_app` reads no clock while building, asserting `w.fakes.clock.reads == reads` directly is also fine.
  `FakeClock.reads` is an int counter in either form. Two ids kept.

### 5.5 `test_write_report.py`
`REPORT = DATA / "unlit" / "runs" / "R" / "report.json"`. The `calls` column (the mock's `call_args_list`) is
replaced by real reads of the disk. Ids `written`, `refused`, `refused-missing-folder` kept.
- `written`: the test makes `REPORT.parent`; `then` is `ReportWritten(REPORT)`; afterwards
  `REPORT.read_text() == '{"ok":true}\n'`, its mode is `0o600`, and the folder holds no other file (no temp file left).
- `refused`: `REPORT` is made as a directory. `then` is a `DetachRefused` whose `kind == "IsADirectoryError"`; its
  message holds the random `mkstemp` name, so the message is matched by pattern (e.g. starts with
  `"[Errno 21] Is a directory: "` and ends with `f" -> '{REPORT}'"`; the real text is
  `"[Errno 21] Is a directory: '<REPORT.parent>/.report-<random>.tmp' -> '<REPORT>'"`), never by a loose `in` on a fragment that any error
  would hold. Afterwards `REPORT` is still a directory and the folder holds no other entry (no temp file stays,
  the controller's contract).
- `refused-missing-folder`: `REPORT.parent` does not exist. `kind == "FileNotFoundError"`; message matched by pattern
  (`"[Errno 2] No such file or directory: "` prefix, and the named path is `REPORT.parent / ".report-<random>.tmp"`);
  `REPORT.parent` still does not exist.
- The table shape may change (e.g. a `setup` column naming the real state, or one test per row) as long as the three
  ids stay as `test_write_report_result[<id>]`.

### 5.6 `test_open_run_log.py`
`LOG = DATA / "unlit" / "runs" / "R" / "run.log"`, `REPORT = LOG.with_name("report.json")`. Ids kept.
- `opened`: `LogOpened(LOG, REPORT)`; `LOG` exists, is empty, mode `0o600`; `REPORT` does not exist.
- `refused-folder`: a regular file is written at `DATA / "unlit" / "runs"` before the call. Expected
  `DetachRefused("RunFolderUnavailableError", f"NotADirectoryError: [Errno 20] Not a directory: '{LOG.parent}'")`:
  the real run names the run folder `.../runs/R`, not `.../runs` (verified against the wired app); `LOG` does not
  exist. (If a file at `.../runs/R` is used instead, the kind inside the message is `FileExistsError`; either is
  accepted, the exact text is pinned.)
- `refused-open`: `LOG` is made as a directory. Expected `DetachRefused("IsADirectoryError",
  f"[Errno 21] Is a directory: '{LOG}'")`. The kind changes from the fake's `PermissionError`; the id is kept and
  the commit body says so.
- `test_a_run_id_that_is_not_one_path_component_is_refused_before_anything_opens` (6 ids kept): the `Result` as
  before, and `DATA / "unlit" / "runs"` does not exist afterwards (no folder made, no log opened), replacing
  `open_log.call_args_list == []`. For `"/etc/x"` and `"../x"` nothing outside `DATA` is created either (asserting
  that no `run.log` exists anywhere under `SANDBOX` covers it).

### 5.7 `test_open_board_log.py`
`BOARDS = DATA / "unlit" / "boards"`, `LOG = BOARDS / f"{STEM}.log"`, `REPORT = BOARDS / f"{STEM}.report.json"`.
Ids kept.
- `opened`: `LogOpened(LOG, REPORT)`; `LOG` exists, empty, mode `0o600`; `REPORT` does not exist.
- `taken`: `BOARDS` is made and `LOG` is written first with some text; `then` is `BoardLogTaken(LOG)`; `LOG`'s text is unchanged.
- `refused-folder`: a regular file at `BOARDS` (`DATA / "unlit"` made first). Expected (verified against the wired
  app) `DetachRefused("RunFolderUnavailableError", f"FileExistsError: [Errno 17] File exists: '{BOARDS}'")`. Note the `FileExistsError` here comes from the runstore and is wrapped, so it must come out as
  `DetachRefused`, not `BoardLogTaken`: the test asserts that.
- `refused-open` (was a scripted `OSError("disk full")`): a stem whose `<stem>.log` exceeds the file-name limit, e.g.
  `"a" * 252`, passes `single_component` and, with `BOARDS` made by the runstore, makes `os.open` raise `OSError(36, "File name too long")`. Expected
  `DetachRefused("OSError", f"[Errno 36] File name too long: '{BOARDS / ('a' * 252 + '.log')}'")`. A log that is a
  directory does **not** reach this path (`O_EXCL` gives `FileExistsError`, i.e. `BoardLogTaken`). The row's `when`
  changes to that stem; the id is kept.
- `test_a_taken_board_log_spawns_nothing_and_writes_nothing`: `BOARDS` made and `LOG` written first; asserts `BoardLogTaken(LOG)`,
  `w.fakes.detacher.spawns == []`, `LOG`'s text unchanged, `REPORT` does not exist.
- `test_a_stem_that_is_not_one_path_component_is_refused_before_anything_opens` (6 ids kept): the `Result` as before;
  `BOARDS` does not exist and no `.log` exists anywhere under `SANDBOX`.

### 5.8 `test_detach.py`
`LOG = DATA / "unlit" / "runs" / "R" / "run.log"`; the test makes `LOG.parent` unless the row says otherwise. The
`OPENED` call list is replaced by real reads. Ids kept.
- `detached`: `Detached(Spawned(4242, ANY, ANY))`, `w.fakes.detacher.spawns == [(engine, LOG)]`, `LOG` exists at
  mode `0o600`.
- `refused-open`: `LOG.parent` is not made. Expected `DetachRefused("FileNotFoundError",
  f"[Errno 2] No such file or directory: '{LOG}'")`; `spawns == []`; `LOG` does not exist. (The kind changes from
  `PermissionError`; the deviation the test map's line 73 names, "the log is opened before the fork", still holds
  because no spawn happened.)
- `refused-fork`: `wired(detacher=FakeDetacher(refusal=OSError(11, "Resource temporarily unavailable")))`; result,
  `spawns == [(engine, LOG)]` unchanged; `LOG` exists (it was opened before the fork).
- `test_the_spawned_child_is_handed_out_untouched`: reads `w.fakes.detacher.signals`; otherwise unchanged.
- `test_an_error_the_controller_does_not_handle_propagates`: the real `open_private` raises only `OSError`, so the
  `RuntimeError` is injected at the edge: `wired(detacher=FakeDetacher(refusal=RuntimeError("boom")))`. Asserts
  `pytest.raises(RuntimeError, match="boom")`, then `w.fakes.detacher.spawns == [(engine, LOG)]` (the spawn was
  attempted after the log was opened). The old `spawns == []` cannot hold over real code; the commit body says so. The
  id is kept, not `Dropped:`.

## 6. Error paths (summary of what the migrated tests pin over real code)

| Use case | Real condition in the sandbox | Result |
|---|---|---|
| `read_limit` | log file missing | `NoLimitReached()`, clock not read |
| `write_report` | report path is a directory | `DetachRefused("IsADirectoryError", …)`, no temp file left |
| `write_report` | report's folder missing | `DetachRefused("FileNotFoundError", …)`, folder not made |
| `open_run_log` | a file where `runs/` must be | `DetachRefused("RunFolderUnavailableError", "NotADirectoryError: …")` |
| `open_run_log` | `run.log` is a directory | `DetachRefused("IsADirectoryError", …)` |
| `open_run_log`, `open_board_log` | name not one path component | `DetachRefused("UnsafeNameError", …)`, nothing made |
| `open_board_log` | log exists | `BoardLogTaken(log)`, log kept, nothing spawned |
| `open_board_log` | a file where `boards/` must be | `DetachRefused("RunFolderUnavailableError", "FileExistsError: …")` |
| `open_board_log` | file name too long | `DetachRefused("OSError", "[Errno 36] File name too long: …")` |
| `detach` | log's folder missing | `DetachRefused("FileNotFoundError", …)`, nothing spawned |
| `detach` | fork refused (edge) | `DetachRefused("BlockingIOError", …)`, log opened |
| `detach` | edge raises a non-`OSError` | exception propagates |

## 7. Tests that prove it

All are in the **integration tier** (`tests/modules/harness/application/`): each drives one use case through the real
`HarnessController` as `build_app` wires it, from real state in the sandbox, and asserts the `Result` plus a real read
or an edge fake's record (xarch tier litmus for this folder).

| Test (ids kept) | What it proves |
|---|---|
| `test_list_harnesses.py::test_list_harnesses` (1) | shipped adapters and default through the wired controller |
| `test_build_command.py::test_build_command` (3) | argv built, unknown harness and relative cwd refused |
| `test_resolve_replay.py::test_each_resolve_step_answers_what_am_recorded` (all cases) | isolation resolution over the probe edge |
| `test_read_limit.py::test_read_limit` (4) | a hit, the later hit, a clean log, a missing log, over real files |
| `test_read_limit.py::test_the_clock_is_read_once_and_only_for_a_readable_log` (2) | the clock edge is read once, only for a readable log |
| `test_write_report.py::test_write_report_result` (3) | report written at 0600 with one newline; two real refusals leave no temp file |
| `test_open_run_log.py::test_open_run_log_result` (3) | log made at 0600, report not made; folder and open refusals |
| `test_open_run_log.py::test_a_run_id_that_is_not_one_path_component_is_refused_before_anything_opens` (6) | unsafe names make nothing on disk |
| `test_open_board_log.py::test_open_board_log_result` (4) | created empty at 0600; taken; folder and open refusals |
| `test_open_board_log.py::test_a_taken_board_log_spawns_nothing_and_writes_nothing` | taken log: no spawn, log kept, no report |
| `test_open_board_log.py::test_a_stem_that_is_not_one_path_component_is_refused_before_anything_opens` (6) | unsafe stems make nothing on disk |
| `test_detach.py::test_detach_result` (3) | detached with log opened first; open refusal spawns nothing; fork refusal |
| `test_detach.py::test_the_spawned_child_is_handed_out_untouched` | `go` reaches the edge only when the caller signals |
| `test_detach.py::test_an_error_the_controller_does_not_handle_propagates` | a non-`OSError` propagates |

Proof each passes for the right reason (recipe step 4): for every file, one row per `Result` variant (or one assertion
per standalone test) is flipped, run, and the failure shows the real outcome the id names; then put back. A row that
still passes when flipped does not reach its path and its `given` is fixed.

`wired.py` gets no test file of its own: it is test support, exercised by every test above. No new test is added in
`tests/acceptance/test_edges.py`: no edge knob is needed.

## 8. Clean-up (recipe step 7)

- `helpers.py`: delete `detach_controller` (no user left after this card) and `STEM` (moved to `wired.py`; grep
  confirms no other user). Keep `NOON_ISH`, `LOG`, `ROOT`, `limits`, `controller`: Task 30's files still use them
  (`test_launch.py`, `test_hold_project_lock.py`, `test_resolve_isolation.py`, `test_reexec_neutral.py`,
  `services/`). Re-grep each name before deleting; drop any import `helpers.py` no longer uses.
- No fake is deleted: `FakeLogTail`, `FakeRunFolders`, `FakeProjectLocks` and the `DetachFiles` mock all keep users
  (`helpers.py`, `test_launch.py`, `test_reexec_neutral.py`, `test_hold_project_lock.py`,
  `services/test_launch_service.py`). `LEGACY_HARNESS` and `LEGACY_MOCKS` in
  `tests/architecture/test_fakes_are_edges.py` are unchanged.

## 9. Test map and commit

- Every id is kept, so the rows of `docs/project/engine-test-map/test_detach.md` (41-78),
  `test_claude_limits.md` (9, 23, 34, 36), `test_dispatch.md` (16, 262-263) and `launcher_seam.md` (26) stay valid.
  Row 73's note ("`refused-open` pins a deviation (the log is opened before the fork)") still holds. No row changes
  unless its prose names a refusal kind that changed; none does today.
- Commit body: `Dropped: none`; plus the notes that (a) `refused-open` kinds change to the real ones
  (`IsADirectoryError`, `FileNotFoundError`, `OSError` errno 36), (b) the `log.calls` half of the clock test went
  (own-code fake), (c) the propagate test now injects at the detacher edge and asserts the attempted spawn, (d) the
  plan said "create `conftest.py` where missing": it existed.
- `uv run pytest --collect-only -q <8 files>` before and after: identical id lists.

## 10. Out of scope

- Story E's Task 30 files (`test_reexec_neutral.py`, `test_hold_project_lock.py`, `test_launch.py`,
  `test_resolve_isolation.py`, `services/test_probe_replay.py`, `services/test_launch_service.py`), deleting
  `helpers.py`, `FakeLogTail`, `FakeRunFolders`, `FakeProjectLocks`, emptying `LEGACY_HARNESS`, removing
  `DetachFiles` from `LEGACY_MOCKS`: card RC.30.
- Any other module's tests and `wired.py`; `tests/fakes/edges.py`, `tests/fakes/scripted_agent.py`,
  `tests/fakes/fake_board_port.py`; `tests/scenario/`, `tests/soak/`, `tests/acceptance/`, `tests/cli/`; adapter unit
  tests (`tests/modules/harness/adapters/`); the profile; `xarch`; any change to `unlit/` except a bug a real-code
  test finds (none expected; if found: fix, test, and a section in `docs/project/engine-deviations.md`).
- Starting a run, pushing, `pytest-xdist`.

## 11. Gates

`uv run pytest -q --durations=10 <8 files>` (all pass, none over 1 s), `uv run pytest -q tests/architecture`, then
`uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`, all green.
