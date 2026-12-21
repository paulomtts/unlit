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

---

# RC.29 tests(harness): the first eight harness files run the real code over `wired(...)` Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Eight test files of `tests/modules/harness/application/` drive the `HarnessController` that `build_app` wires over the edge fakes, with real files in the sandbox, instead of a controller built by hand over fakes of `unlit`'s own code.

**Architecture:** A new support file `tests/modules/harness/application/wired.py` gives `wired(...) -> Wired` and `controller(**given) -> HarnessController` over `tests/fakes/edges.py` (`fake_edges`, `wired_app`, `SANDBOX`, `DATA`), plus `on_disk(path)`, one real read of what a test left on disk. Each migrated test makes its starting state as real files and folders under the sandbox, calls the wired controller, and asserts the `Result` together with `on_disk(...)` or an edge fake's record. `helpers.py` loses `detach_controller` and `STEM`; everything else in it stays for card RC.30.

**Tech Stack:** Python 3.13, pytest, `uv`, `ruff`, `xarch`.

**Spec:** `docs/superpowers/specs/rc-29-tests-harness-a90ff635.md` (prepended above). Parent design: `git show f649c345:docs/superpowers/specs/2026-12-09-real-code-tests-design.md`.

## Global Constraints

- No `#` comments in `tests/` (the `xarch` guard `no-comments`); tool directives (`# noqa`) stay.
- Docstrings state the contract only, not history or implementation.
- Only the edges are faked: the fakes `fake_edges` builds plus `Mock(spec=Reexec)`; disk is real, in the sandbox (`SANDBOX`, `DATA` of `tests/fakes/edges.py`).
- Every test keeps its path, its function name and its row ids: `uv run pytest --collect-only -q <8 files>` gives the same 50 ids before and after.
- `wired(logs: Mapping[Path, str] | None = None, now: datetime = NOON_ISH, probes: FakeProbeRunner | None = None, launcher: FakeProcessLauncher | None = None, detacher: FakeDetacher | None = None) -> Wired` and `controller(**given) -> HarnessController`; `Wired` holds `harness`, `app`, `fakes`. No other keyword.
- `NOON_ISH = datetime(2026, 10, 7, 13, 0, tzinfo=ZoneInfo("America/Sao_Paulo"))` in `wired.py` and still in `helpers.py`.
- `STEM = "20261004T090000Z-" + "ab" * 32` moves from `helpers.py` to `wired.py`.
- `wired.py` imports only: `tests/fakes/`, `unlit.bootstrap`, the harness controller, contract, domain, ports, `kernel/`; test code only from `tests/modules/harness/` (`uv run xarch where tests/modules/harness/application/wired.py`).
- `tests/modules/harness/application/conftest.py` is not created or changed (it exists, autouse `fresh_sandbox()`).
- Not changed: `tests/fakes/*`, `tests/scenario/`, `tests/soak/`, `tests/acceptance/`, `tests/cli/`, `tests/modules/harness/adapters/`, the Task 30 files (`test_launch.py`, `test_hold_project_lock.py`, `test_resolve_isolation.py`, `test_reexec_neutral.py`, `services/`), `tests/architecture/test_fakes_are_edges.py`, the profile, `unlit/`.
- Every migrated test runs well under 1 s (`--durations=10`).
- No `if` in a test's body (`xarch` check `scenario-coverage`): a row's starting state is a setup function in its `given` column, called first.
- Every commit body says `Dropped: none`.
- Gates: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`, all green.

## Review Focus

1. **An unsafe run id or stem (`/etc/x`, `../x`) must make nothing anywhere**, not just "no call on a mock": the real runstore would make `runs/..` folders if the name check came late. Pinned in Task 4 and Task 5 by `on_disk(SANDBOX) == {}` after the call.
2. **A failed report write must leave no temp file** and must not make the missing folder: `mkstemp` names a `.report-*.tmp` beside the report. Pinned in Task 3 by `on_disk(REPORT.parent)` equal to exactly `{"report.json": {}}` (the folder the test made) or `None`.
3. **A taken board log keeps its text and its mode, gets no report, and spawns nothing.** Pinned in Task 5 by `on_disk(BOARDS) == {LOG.name: ("earlier\n", 0o640)}` and `w.fakes.detacher.spawns == []`.
4. **A `FileExistsError` raised by the runstore for the boards folder must be `DetachRefused`, not `BoardLogTaken`** (the controller catches `FileExistsError` first). Pinned in Task 5 by the `refused-folder` row's exact `DetachRefused("RunFolderUnavailableError", "FileExistsError: ...")`.
5. **`detach` opens an existing log without refusing or truncating it** (the old test pinned `exclusive=False`). Pinned in Task 6 by the `detached` row: `on_disk(LOG.parent) == {"run.log": ("earlier\n", 0o600)}`.
6. **`detach` with a log that cannot be opened must not attempt the fork.** Pinned in Task 6 by the `refused-open` row: `spawns == []` and `on_disk(LOG.parent) is None`.

---

## File Structure

| File | Action | Responsibility |
|---|---|---|
| `tests/modules/harness/application/wired.py` | Create | `NOON_ISH`, `STEM`, `Wired`, `wired(...)`, `controller(**given)`, `on_disk(path)` |
| `tests/modules/harness/application/test_list_harnesses.py` | Modify | import swap |
| `tests/modules/harness/application/test_build_command.py` | Modify | import swap; sandbox paths |
| `tests/modules/harness/application/test_resolve_replay.py` | Modify | `controller(probes=runner)` |
| `tests/modules/harness/application/test_read_limit.py` | Modify | real log files; clock edge counter |
| `tests/modules/harness/application/test_write_report.py` | Modify | real report folder; disk read instead of mock calls |
| `tests/modules/harness/application/test_open_run_log.py` | Modify | real run folder; disk read instead of mock calls |
| `tests/modules/harness/application/test_open_board_log.py` | Modify | real boards folder; disk read instead of mock calls |
| `tests/modules/harness/application/test_detach.py` | Modify | real log; detacher edge fake |
| `tests/modules/harness/application/helpers.py` | Modify | delete `detach_controller` and `STEM` |

The real behaviour each refusal below pins was checked against the wired app while this plan was written: `build_app` reads the clock 0 times and writes no file while it builds; every message below is the exact text the real code gives, with the sandbox path in it.

---

### Task 1: `wired.py` and the three import-swap files

**Files:**
- Create: `tests/modules/harness/application/wired.py`
- Modify: `tests/modules/harness/application/test_list_harnesses.py` (whole file)
- Modify: `tests/modules/harness/application/test_build_command.py` (whole file)
- Modify: `tests/modules/harness/application/test_resolve_replay.py` (whole file)

**Interfaces:**
- Consumes: `tests.fakes.edges`: `SANDBOX: Path`, `FakeEdges`, `fake_edges(*, now: datetime = NOW, real_git: bool = False, **fakes) -> FakeEdges`, `wired_app(fakes: FakeEdges | None = None, *, author: str | None = "alice") -> App`; `unlit.bootstrap.app.App` (field `harness: HarnessController`).
- Produces (used by Tasks 2-6):
  - `NOON_ISH: datetime`, `STEM: str`
  - `@dataclass(frozen=True) class Wired: harness: HarnessController; app: App; fakes: FakeEdges`
  - `wired(logs: Mapping[Path, str] | None = None, now: datetime = NOON_ISH, probes: FakeProbeRunner | None = None, launcher: FakeProcessLauncher | None = None, detacher: FakeDetacher | None = None) -> Wired`
  - `controller(**given: Any) -> HarnessController`
  - `on_disk(path: Path) -> object`: `None` when nothing is at `path`; `(text, mode)` for a file (`mode` is `stat.S_IMODE`, e.g. `0o600`); for a folder a `dict` from each entry's name to `on_disk(entry)`.

- [ ] **Step 1: Record the id list before any change**

Run:
```bash
uv run pytest --collect-only -q tests/modules/harness/application/test_{list_harnesses,build_command,resolve_replay,read_limit,write_report,open_run_log,open_board_log,detach}.py | grep :: > /tmp/rc29-ids-before.txt
wc -l /tmp/rc29-ids-before.txt
```
Expected: `50 /tmp/rc29-ids-before.txt`.

- [ ] **Step 2: Point the three files at `wired.py` (the failing test)**

Write `tests/modules/harness/application/test_list_harnesses.py`:

```python
"""Use case: list the harnesses that have an adapter, and the default one."""
import pytest

from tests.modules.harness.application.wired import controller
from unlit.modules.harness.contract import Harnesses, ListHarnesses


@pytest.mark.parametrize("given, when, then", [
    pytest.param({}, ListHarnesses(), Harnesses(("claude",), "claude"),
                 id="the shipped adapters sorted and the default harness"),
])
def test_list_harnesses(given, when, then):
    assert controller(**given).list_harnesses(when) == then
```

Write `tests/modules/harness/application/test_build_command.py`:

```python
"""Use case: build the argv that runs one dispatch's harness."""
from pathlib import Path

import pytest

from tests.fakes.edges import DATA, SANDBOX
from tests.modules.harness.application.wired import controller
from unlit.modules.harness.contract import BuildCommand, CommandBuilt, CommandRefused

PROMPT = DATA / "unlit" / "runs" / "r1" / "bf8e415b" / "explore.1" / "prompt.txt"
RESULT = DATA / "unlit" / "runs" / "r1" / "bf8e415b" / "explore.1" / "result.json"
CWD = SANDBOX / "work" / "tree"
CLAUDE_ARGV = (
    "claude",
    "--model",
    "sonnet",
    "--dangerously-skip-permissions",
    "-p",
    f"Read {PROMPT} and follow the instructions in it exactly. It is your complete brief for this task.",
)
RELATIVE_CWD = (
    "Dispatch.cwd must be absolute, got 'work/tree': the harness starts in the worktree, so a relative path would"
    " resolve inside it -- and a result file written there gets committed (D4 keeps it outside)"
)


@pytest.mark.parametrize("given, when, then", [
    pytest.param({}, BuildCommand("claude", "sonnet", PROMPT, RESULT, CWD), CommandBuilt(CLAUDE_ARGV),
                 id="claude with absolute paths builds the claude argv"),
    pytest.param({}, BuildCommand("codex", "o-whatever", PROMPT, RESULT, CWD),
                 CommandRefused("LookupError", "no adapter for harness 'codex' (adapters: claude)"),
                 id="a harness with no adapter is refused"),
    pytest.param({}, BuildCommand("claude", "sonnet", PROMPT, RESULT, Path("work/tree")),
                 CommandRefused("ValueError", RELATIVE_CWD), id="a relative cwd is refused with the adapter's message"),
])
def test_build_command(given, when, then):
    assert controller(**given).build_command(when) == then
```

Write `tests/modules/harness/application/test_resolve_replay.py`:

```python
"""The `resolve_isolation` cases of the launcher's seam recording, replayed through `HarnessController.resolve_isolation`
over a fake runner: one controller per case, its steps in order, the runner's script and calls set afresh before each
step."""

import re

import pytest

from tests.fakes.fake_probe_runner import FakeProbeRunner
from tests.modules.harness.application.wired import controller
from tests.modules.harness.launcher_recording import Case, cases, mutates, runner_answers
from unlit.modules.harness.contract import Isolation, IsolationResolved, IsolationUnavailable, ResolveIsolation
from unlit.modules.harness.domain.errors import IsolationUnavailableError


@pytest.mark.parametrize("case", cases("resolve_isolation"))
def test_each_resolve_step_answers_what_am_recorded(case: Case):
    runner = FakeProbeRunner()
    harness = controller(probes=runner)

    for step, answer, calls in zip(case.given["steps"], case.returned, case.observed["runner_calls"], strict=True):
        runner.answers, runner.mutates, runner.calls = runner_answers(step["runner"]), mutates(step["runner"]), []
        command = ResolveIsolation(step["requested"])
        if "returned" in answer:
            expected = answer["returned"]
            assert harness.resolve_isolation(command) == IsolationResolved(Isolation(expected["mode"], expected["warning"]))
        elif answer["raised"]["type"] == "IsolationUnavailableError":
            result = harness.resolve_isolation(command)
            assert isinstance(result, IsolationUnavailable)
            assert str(IsolationUnavailableError(result.mode, result.detail)) == answer["raised"]["message"]
        else:
            with pytest.raises(ValueError, match=f"^{re.escape(answer['raised']['message'])}$") as raised:
                harness.resolve_isolation(command)
            assert type(raised.value).__name__ == answer["raised"]["type"]
        assert runner.calls == calls
```

- [ ] **Step 3: Run them to see them fail**

Run: `uv run pytest -q tests/modules/harness/application/test_list_harnesses.py tests/modules/harness/application/test_build_command.py tests/modules/harness/application/test_resolve_replay.py`
Expected: collection errors, `ModuleNotFoundError: No module named 'tests.modules.harness.application.wired'`.

- [ ] **Step 4: Write `wired.py`**

Write `tests/modules/harness/application/wired.py`:

```python
"""The harness controller as `build_app` wires it over the edge fakes, with its files in the sandbox."""
import stat
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

from tests.fakes.edges import SANDBOX, FakeEdges, fake_edges, wired_app
from tests.fakes.fake_detacher import FakeDetacher
from tests.fakes.fake_probe_runner import FakeProbeRunner
from tests.fakes.fake_process_launcher import FakeProcessLauncher
from unlit.bootstrap.app import App
from unlit.modules.harness.application.controller import HarnessController

NOON_ISH = datetime(2026, 10, 7, 13, 0, tzinfo=ZoneInfo("America/Sao_Paulo"))
"""The time the wired app's clock reads unless a test gives another."""

STEM = "20261004T090000Z-" + "ab" * 32
"""A board run's stem: one path component."""


@dataclass(frozen=True)
class Wired:
    """The wired harness controller, the app it is part of, and the edge fakes under both."""

    harness: HarnessController
    app: App
    fakes: FakeEdges


def wired(
    logs: Mapping[Path, str] | None = None,
    now: datetime = NOON_ISH,
    probes: FakeProbeRunner | None = None,
    launcher: FakeProcessLauncher | None = None,
    detacher: FakeDetacher | None = None,
) -> Wired:
    """The app `build_app` wires over new edge fakes whose clock reads `now`, with `probes`, `launcher` and `detacher`
    in place of the default fakes when given. Each `(path, text)` of `logs` is written first as a whole file, its
    folders made; a path not under `SANDBOX` raises `ValueError` and nothing of it is written."""
    given: dict[str, Any] = {
        name: fake for name, fake in (("probes", probes), ("launcher", launcher), ("detacher", detacher)) if fake is not None
    }
    fakes = fake_edges(now=now, **given)
    for path, text in (logs or {}).items():
        path.relative_to(SANDBOX)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)
    app = wired_app(fakes)
    return Wired(harness=app.harness, app=app, fakes=fakes)


def controller(**given: Any) -> HarnessController:
    """The harness controller of `wired(**given)`."""
    return wired(**given).harness


def on_disk(path: Path) -> object:
    """What is at `path`: `None` when nothing is; `(text, mode)` for a file, `mode` its permission bits; for a folder,
    each entry's name mapped to what is at that entry."""
    if not path.exists():
        return None
    if path.is_dir():
        return {entry.name: on_disk(entry) for entry in path.iterdir()}
    return path.read_text(), stat.S_IMODE(path.stat().st_mode)
```

- [ ] **Step 5: Run the three files to see them pass**

Run: `uv run pytest -q tests/modules/harness/application/test_list_harnesses.py tests/modules/harness/application/test_build_command.py tests/modules/harness/application/test_resolve_replay.py`
Expected: all pass.

- [ ] **Step 6: Flip one row to prove it reaches the real code, then put it back**

In `test_build_command.py`, change the first row's `then` to `CommandBuilt(CLAUDE_ARGV[:-1])`. Run `uv run pytest -q tests/modules/harness/application/test_build_command.py`. Expected: 1 failed, the diff shows the real argv whose last item is `f"Read {PROMPT} ..."` with the sandbox path. Put the row back and run again: 3 passed.

- [ ] **Step 7: Lint and architecture**

Run: `uv run ruff check tests/modules/harness/application && uv run xarch check --strict`
Expected: both clean. If `xarch` flags an import in `wired.py`, run `uv run xarch where tests/modules/harness/application/wired.py` and keep only what it allows (the list above is within it).

- [ ] **Step 8: Commit**

```bash
git add tests/modules/harness/application/wired.py tests/modules/harness/application/test_list_harnesses.py tests/modules/harness/application/test_build_command.py tests/modules/harness/application/test_resolve_replay.py
git commit -m "tests(harness): list, build and resolve run the wired controller" -m "wired.py gives the harness controller as build_app wires it over the edge fakes, its files in the sandbox, and on_disk, one real read of what a test leaves on disk.

The plan said to create conftest.py where it is missing: it already existed and is unchanged.

Dropped: none"
```

---

### Task 2: `test_read_limit.py` over real log files

**Files:**
- Modify: `tests/modules/harness/application/test_read_limit.py` (whole file)

**Interfaces:**
- Consumes: `wired(logs=...) -> Wired`, `controller(**given) -> HarnessController` (Task 1); `SANDBOX` of `tests/fakes/edges.py`; `Wired.fakes.clock.reads: int` (`FakeClock`).

- [ ] **Step 1: Rewrite the file**

Write `tests/modules/harness/application/test_read_limit.py`:

```python
"""Use case: read the usage-limit hit the end of a `claude` log reports."""
from datetime import UTC, datetime

import pytest

from tests.fakes.edges import SANDBOX
from tests.modules.harness.application.wired import controller, wired
from unlit.kernel.limits import LimitHit
from unlit.modules.harness.contract import LimitReached, NoLimitReached, ReadLimit

LOG = SANDBOX / "d" / "unlit" / "runs" / "r1" / "card" / "plan.1" / "stdout.log"
SESSION = "You've hit your session limit · resets 10pm (America/Sao_Paulo)"
WEEKLY = "You've hit your weekly limit · resets Oct 9, 8pm (America/Sao_Paulo)"


@pytest.mark.parametrize("given, when, then", [
    pytest.param(
        {"logs": {LOG: "working\n" + SESSION + "\n"}}, ReadLimit(LOG),
        LimitReached(LimitHit("session", datetime(2026, 10, 8, 1, 0, tzinfo=UTC), SESSION)), id="session-limit-in-log",
    ),
    pytest.param(
        {"logs": {LOG: "Permission allow rule: Write(.claude/**) is not matched\n" + SESSION + "\n" + WEEKLY + "\n"}},
        ReadLimit(LOG),
        LimitReached(LimitHit("weekly", datetime(2026, 10, 9, 23, 0, tzinfo=UTC), WEEKLY)), id="weekly-after-other-output",
    ),
    pytest.param({"logs": {LOG: "all fine\n"}}, ReadLimit(LOG), NoLimitReached(), id="clean-log"),
    pytest.param({}, ReadLimit(LOG), NoLimitReached(), id="unreadable-log"),
])
def test_read_limit(given, when, then):
    assert controller(**given).read_limit(when) == then


@pytest.mark.parametrize("given, reads", [
    pytest.param({"logs": {LOG: "all fine\n"}}, 1, id="readable-log-reads-the-clock-once"),
    pytest.param({}, 0, id="unreadable-log-never-reads-the-clock"),
])
def test_the_clock_is_read_once_and_only_for_a_readable_log(given, reads):
    w = wired(**given)
    before = w.fakes.clock.reads

    w.harness.read_limit(ReadLimit(LOG))

    assert w.fakes.clock.reads - before == reads
```

- [ ] **Step 2: Run it**

Run: `uv run pytest -q tests/modules/harness/application/test_read_limit.py`
Expected: 6 passed.

- [ ] **Step 3: Flip to prove each path is reached, then put back**

(a) Change the `session-limit-in-log` row's `then` to `NoLimitReached()`. Run the file. Expected: `test_read_limit[session-limit-in-log]` fails, the diff shows the real `LimitReached(LimitHit('session', ...))` read from the real file. Put it back.
(b) Change the `unreadable-log-never-reads-the-clock` row's `reads` to `1`. Run. Expected: that id fails with `assert 0 == 1`. Put it back.
Run the file again: 6 passed.

- [ ] **Step 4: Commit**

```bash
git add tests/modules/harness/application/test_read_limit.py
git commit -m "tests(harness): read_limit reads real log files through the wired controller" -m "The log is a real file in the sandbox; a missing file is the unreadable-log row. The clock test counts reads of the clock edge. The half that asserted FakeLogTail.calls went: it read a fake of unlit's own code; no id goes.

Dropped: none"
```

---

### Task 3: `test_write_report.py` over a real report folder

**Files:**
- Modify: `tests/modules/harness/application/test_write_report.py` (whole file)

**Interfaces:**
- Consumes: `controller()`, `on_disk(path) -> object` (Task 1); `DATA` of `tests/fakes/edges.py`.

The real messages (checked against the wired app) hold the random `mkstemp` name `.report-<random>.tmp`, random chars from `[a-z0-9_]`:
- report is a folder: `"[Errno 21] Is a directory: '<REPORT.parent>/.report-<random>.tmp' -> '<REPORT>'"`
- folder missing: `"[Errno 2] No such file or directory: '<REPORT.parent>/.report-<random>.tmp'"`

The test replaces exactly that name with `.report-*.tmp` (`steady`) and compares the whole `DetachRefused` for equality; nothing else of the message is loosened.

- [ ] **Step 1: Rewrite the file**

Write `tests/modules/harness/application/test_write_report.py`:

```python
"""Use case: replace a detached run's report with the envelope and one newline."""
import re
from dataclasses import replace

import pytest

from tests.fakes.edges import DATA
from tests.modules.harness.application.wired import controller, on_disk
from unlit.modules.harness.contract import DetachRefused, ReportWritten, WriteReport

REPORT = DATA / "unlit" / "runs" / "R" / "report.json"
ENVELOPE = '{"ok":true}'
TEMP = re.compile(r"\.report-[a-z0-9_]+\.tmp")
TEMP_SEEN = ".report-*.tmp"


def steady(result: object) -> object:
    """`result` with the random temp file name in a refusal's message written as `TEMP_SEEN`."""
    if isinstance(result, DetachRefused):
        return replace(result, message=TEMP.sub(TEMP_SEEN, result.message))
    return result


def folder_made() -> None:
    REPORT.parent.mkdir(parents=True)


def report_is_a_folder() -> None:
    REPORT.mkdir(parents=True)


def nothing_made() -> None:
    return None


@pytest.mark.parametrize("given, when, then, left", [
    pytest.param(
        folder_made, WriteReport(REPORT, ENVELOPE), ReportWritten(REPORT),
        {"report.json": ('{"ok":true}\n', 0o600)}, id="written",
    ),
    pytest.param(
        report_is_a_folder, WriteReport(REPORT, ENVELOPE),
        DetachRefused("IsADirectoryError", f"[Errno 21] Is a directory: '{REPORT.parent / TEMP_SEEN}' -> '{REPORT}'"),
        {"report.json": {}}, id="refused",
    ),
    pytest.param(
        nothing_made, WriteReport(REPORT, ENVELOPE),
        DetachRefused("FileNotFoundError", f"[Errno 2] No such file or directory: '{REPORT.parent / TEMP_SEEN}'"),
        None, id="refused-missing-folder",
    ),
])
def test_write_report_result(given, when, then, left):
    given()
    result = controller().write_report(when)
    assert (steady(result), on_disk(REPORT.parent)) == (then, left)
```

`left` is everything in the report's folder afterwards: for `written` the report alone at mode 0600 with one newline (no temp file); for `refused` the folder the test made alone, still a folder (no temp file); for `refused-missing-folder` no folder at all.

- [ ] **Step 2: Run it**

Run: `uv run pytest -q tests/modules/harness/application/test_write_report.py`
Expected: 3 passed.

- [ ] **Step 3: Flip one row per variant, then put back**

(a) `written`: change `left` to `{"report.json": ('{"ok":true}', 0o600)}` (no newline). Run. Expected: `[written]` fails, the diff shows the real text `'{"ok":true}\n'`. Put back.
(b) `refused`: change the kind to `"PermissionError"`. Run. Expected: `[refused]` fails, the diff shows `IsADirectoryError` and the steadied message. Put back.
(c) `refused-missing-folder`: change `left` to `{}`. Run. Expected: fails with `None != {}`. Put back.
Run the file: 3 passed.

- [ ] **Step 4: Commit**

```bash
git add tests/modules/harness/application/test_write_report.py
git commit -m "tests(harness): write_report writes a real report through the wired controller" -m "The mock's call list is replaced by a real read of the report's folder: the report at 0600 with one newline, and no temp file left by either refusal. The refusals are real (a report that is a folder, a missing folder); their messages are matched whole, the random mkstemp name excepted.

Dropped: none"
```

---

### Task 4: `test_open_run_log.py` over the real run folder

**Files:**
- Modify: `tests/modules/harness/application/test_open_run_log.py` (whole file)

**Interfaces:**
- Consumes: `controller()`, `on_disk(path) -> object` (Task 1); `DATA`, `SANDBOX` of `tests/fakes/edges.py`.

Real outcomes (checked against the wired app): a regular file at `DATA/unlit/runs` gives `DetachRefused("RunFolderUnavailableError", "NotADirectoryError: [Errno 20] Not a directory: '<DATA>/unlit/runs/R'")`; `run.log` as a folder gives `DetachRefused("IsADirectoryError", "[Errno 21] Is a directory: '<LOG>'")` (the kind changes from the old fake's `PermissionError`; the id stays). Building the app writes no file, so an unsafe name leaves the sandbox empty.

- [ ] **Step 1: Rewrite the file**

Write `tests/modules/harness/application/test_open_run_log.py`:

```python
"""Use case: open a detached run's log in its folder and name its report."""
import pytest

from tests.fakes.edges import DATA, SANDBOX
from tests.modules.harness.application.wired import controller, on_disk
from unlit.modules.harness.contract import DetachRefused, LogOpened, OpenRunLog

RUNS = DATA / "unlit" / "runs"
LOG = RUNS / "R" / "run.log"
REPORT = LOG.with_name("report.json")


def nothing_made() -> None:
    return None


def a_file_where_runs_goes() -> None:
    RUNS.parent.mkdir(parents=True)
    RUNS.write_text("x")
    RUNS.chmod(0o600)


def the_log_is_a_folder() -> None:
    LOG.mkdir(parents=True)


@pytest.mark.parametrize("given, when, then, left", [
    pytest.param(nothing_made, OpenRunLog("R"), LogOpened(LOG, REPORT), {"R": {"run.log": ("", 0o600)}}, id="opened"),
    pytest.param(
        a_file_where_runs_goes, OpenRunLog("R"),
        DetachRefused("RunFolderUnavailableError", f"NotADirectoryError: [Errno 20] Not a directory: '{LOG.parent}'"),
        ("x", 0o600), id="refused-folder",
    ),
    pytest.param(
        the_log_is_a_folder, OpenRunLog("R"), DetachRefused("IsADirectoryError", f"[Errno 21] Is a directory: '{LOG}'"),
        {"R": {"run.log": {}}}, id="refused-open",
    ),
])
def test_open_run_log_result(given, when, then, left):
    given()
    result = controller().open_run_log(when)
    assert (result, on_disk(RUNS)) == (then, left)


UNSAFE = ["../x", "a/b", "/etc/x", "", ".", ".."]


@pytest.mark.parametrize("name", UNSAFE)
def test_a_run_id_that_is_not_one_path_component_is_refused_before_anything_opens(name):
    result = controller().open_run_log(OpenRunLog(name))
    assert (result, on_disk(SANDBOX)) == (DetachRefused("UnsafeNameError", f"{name!r} is not a single path component"), {})
```

`left` is all that is under `runs/` afterwards: for `opened` the empty log at 0600 and no report; for `refused-folder` the test's file, untouched; for `refused-open` the folder the test made, nothing else. For an unsafe name the whole sandbox stays empty: no `runs/` folder, no log, nothing outside `runs/` either.

- [ ] **Step 2: Run it**

Run: `uv run pytest -q tests/modules/harness/application/test_open_run_log.py`
Expected: 9 passed.

- [ ] **Step 3: Flip one row per variant, then put back**

(a) `opened`: change `left` to `{"R": {"run.log": ("", 0o600), "report.json": ("", 0o600)}}`. Run. Expected: `[opened]` fails; the diff shows the real folder holds only `run.log`. Put back.
(b) `refused-folder`: change the message's path to `{RUNS}`. Run. Expected: fails; the diff shows the real message names `.../runs/R`. Put back.
(c) `refused-open`: change the kind to `"PermissionError"`. Run. Expected: fails showing `IsADirectoryError`. Put back.
(d) In the unsafe test, temporarily add `"ok"` to `UNSAFE`. Run. Expected: `[ok]` fails; the diff shows `LogOpened(...)` and a sandbox holding `data/unlit/runs/ok/run.log`. Remove it.
Run the file: 9 passed.

- [ ] **Step 4: Commit**

```bash
git add tests/modules/harness/application/test_open_run_log.py
git commit -m "tests(harness): open_run_log opens a real log through the wired controller" -m "The mock's call list is replaced by a real read of the runs folder. refused-folder is a file where runs/ goes; refused-open is a run.log that is a folder, so its kind changes from the fake's PermissionError to the real IsADirectoryError (the id is kept). An unsafe run id leaves the whole sandbox empty.

Dropped: none"
```

---

### Task 5: `test_open_board_log.py` over the real boards folder

**Files:**
- Modify: `tests/modules/harness/application/test_open_board_log.py` (whole file)

**Interfaces:**
- Consumes: `wired()`, `controller()`, `on_disk(path) -> object`, `STEM` (Task 1); `DATA`, `SANDBOX` of `tests/fakes/edges.py`; `Wired.fakes.detacher.spawns: list[tuple[Callable[[], None], Path]]`.

Real outcomes (checked against the wired app): a regular file at `DATA/unlit/boards` gives `DetachRefused("RunFolderUnavailableError", "FileExistsError: [Errno 17] File exists: '<BOARDS>'")`, not `BoardLogTaken`; the stem `"a" * 252` passes the name check and gives `DetachRefused("OSError", "[Errno 36] File name too long: '<BOARDS>/aaa…a.log'")`, the boards folder made and empty. (A log that is a folder does not reach `refused-open`: the exclusive open gives `FileExistsError`, i.e. `BoardLogTaken`.)

- [ ] **Step 1: Rewrite the file**

Write `tests/modules/harness/application/test_open_board_log.py`:

```python
"""Use case: create a detached board run's log in the boards folder and name its report."""
import pytest

from tests.fakes.edges import DATA, SANDBOX
from tests.modules.harness.application.wired import STEM, controller, on_disk, wired
from unlit.modules.harness.contract import BoardLogTaken, DetachRefused, LogOpened, OpenBoardLog

BOARDS = DATA / "unlit" / "boards"
LOG = BOARDS / f"{STEM}.log"
REPORT = BOARDS / f"{STEM}.report.json"
TOO_LONG = "a" * 252
EARLIER = "earlier\n"


def nothing_made() -> None:
    return None


def the_log_is_taken() -> None:
    BOARDS.mkdir(parents=True)
    LOG.write_text(EARLIER)
    LOG.chmod(0o640)


def a_file_where_boards_goes() -> None:
    BOARDS.parent.mkdir(parents=True)
    BOARDS.write_text("x")
    BOARDS.chmod(0o600)


@pytest.mark.parametrize("given, when, then, left", [
    pytest.param(nothing_made, OpenBoardLog(STEM), LogOpened(LOG, REPORT), {LOG.name: ("", 0o600)}, id="opened"),
    pytest.param(the_log_is_taken, OpenBoardLog(STEM), BoardLogTaken(LOG), {LOG.name: (EARLIER, 0o640)}, id="taken"),
    pytest.param(
        a_file_where_boards_goes, OpenBoardLog(STEM),
        DetachRefused("RunFolderUnavailableError", f"FileExistsError: [Errno 17] File exists: '{BOARDS}'"),
        ("x", 0o600), id="refused-folder",
    ),
    pytest.param(
        nothing_made, OpenBoardLog(TOO_LONG),
        DetachRefused("OSError", f"[Errno 36] File name too long: '{BOARDS / (TOO_LONG + '.log')}'"),
        {}, id="refused-open",
    ),
])
def test_open_board_log_result(given, when, then, left):
    given()
    result = controller().open_board_log(when)
    assert (result, on_disk(BOARDS)) == (then, left)


def test_a_taken_board_log_spawns_nothing_and_writes_nothing():
    the_log_is_taken()
    w = wired()
    result = w.harness.open_board_log(OpenBoardLog(STEM))
    assert (result, on_disk(BOARDS), w.fakes.detacher.spawns) == (BoardLogTaken(LOG), {LOG.name: (EARLIER, 0o640)}, [])


@pytest.mark.parametrize("name", ["../x", "a/b", "/etc/x", "", ".", ".."])
def test_a_stem_that_is_not_one_path_component_is_refused_before_anything_opens(name):
    result = controller().open_board_log(OpenBoardLog(name))
    assert (result, on_disk(SANDBOX)) == (DetachRefused("UnsafeNameError", f"{name!r} is not a single path component"), {})
```

`left` is all that is under `boards/` afterwards: `opened` the empty log at 0600 and no report; `taken` the earlier log, its text and mode kept, and no report; `refused-folder` the test's file, untouched; `refused-open` the boards folder empty.

- [ ] **Step 2: Run it**

Run: `uv run pytest -q tests/modules/harness/application/test_open_board_log.py`
Expected: 11 passed.

- [ ] **Step 3: Flip one row per variant, then put back**

(a) `taken`: change `then` to `LogOpened(LOG, REPORT)`. Run. Expected: `[taken]` fails showing the real `BoardLogTaken(log=...)`. Put back.
(b) `refused-folder`: change `then` to `BoardLogTaken(BOARDS)`. Run. Expected: fails showing the real `DetachRefused('RunFolderUnavailableError', 'FileExistsError: ...')`. Put back.
(c) `refused-open`: change the kind to `"FileExistsError"`. Run. Expected: fails showing `OSError` and errno 36. Put back.
(d) `opened`: change `left` to `{}`. Run. Expected: fails showing the real `{'<STEM>.log': ('', 384)}` (384 is 0o600). Put back.
Run the file: 11 passed.

- [ ] **Step 4: Commit**

```bash
git add tests/modules/harness/application/test_open_board_log.py
git commit -m "tests(harness): open_board_log creates a real log through the wired controller" -m "The mock's call list is replaced by a real read of the boards folder. taken is a real earlier log, kept with its text and mode; refused-folder is a file where boards/ goes, a wrapped FileExistsError that stays a refusal and not a taken log; refused-open was a scripted OSError(\"disk full\") and is now a stem whose log name is too long, the real OSError errno 36 (the id is kept). An unsafe stem leaves the whole sandbox empty.

Dropped: none"
```

---

### Task 6: `test_detach.py` over a real log, and `helpers.py` clean-up

**Files:**
- Modify: `tests/modules/harness/application/test_detach.py` (whole file)
- Modify: `tests/modules/harness/application/helpers.py` (delete `STEM` at line 29 and `detach_controller` at lines 57-80)

**Interfaces:**
- Consumes: `wired(detacher=...) -> Wired`, `on_disk(path) -> object` (Task 1); `DATA` of `tests/fakes/edges.py`; `FakeDetacher(pid: int = 4242, refusal: Exception | None = None)` with `spawns` and `signals`.

Real outcomes (checked against the wired app): with `LOG.parent` missing, `DetachRefused("FileNotFoundError", "[Errno 2] No such file or directory: '<LOG>'")` and no spawn (the kind changes from the fake's `PermissionError`; row 73 of `docs/project/engine-test-map/test_detach.md`, "the log is opened before the fork", still holds). A fork refused by the detacher edge with `OSError(11, ...)` gives `BlockingIOError` with the log already made.

- [ ] **Step 1: Rewrite the file**

Write `tests/modules/harness/application/test_detach.py`:

```python
"""Use case: hand a body to a child in its own session, its log opened first."""
from unittest.mock import ANY

import pytest

from tests.fakes.edges import DATA
from tests.fakes.fake_detacher import FakeDetacher
from tests.modules.harness.application.wired import on_disk, wired
from unlit.modules.harness.contract import Detach, Detached, DetachRefused, Spawned

LOG = DATA / "unlit" / "runs" / "R" / "run.log"
OPENED = {"run.log": ("", 0o600)}
EARLIER = "earlier\n"


def engine() -> None:
    """Stands in for the engine the child runs; the fake never runs it."""


def folder_made() -> None:
    LOG.parent.mkdir(parents=True)


def a_log_was_written() -> None:
    LOG.parent.mkdir(parents=True)
    LOG.write_text(EARLIER)
    LOG.chmod(0o600)


def nothing_made() -> None:
    return None


@pytest.mark.parametrize("given, edges, when, then, spawns, left", [
    pytest.param(
        a_log_was_written, {}, Detach(engine, LOG), Detached(Spawned(4242, ANY, ANY)), [(engine, LOG)],
        {"run.log": (EARLIER, 0o600)}, id="detached",
    ),
    pytest.param(
        nothing_made, {}, Detach(engine, LOG),
        DetachRefused("FileNotFoundError", f"[Errno 2] No such file or directory: '{LOG}'"), [], None, id="refused-open",
    ),
    pytest.param(
        folder_made, {"detacher": FakeDetacher(refusal=OSError(11, "Resource temporarily unavailable"))}, Detach(engine, LOG),
        DetachRefused("BlockingIOError", "[Errno 11] Resource temporarily unavailable"), [(engine, LOG)], OPENED,
        id="refused-fork",
    ),
])
def test_detach_result(given, edges, when, then, spawns, left):
    given()
    w = wired(**edges)
    result = w.harness.detach(when)
    assert (result, w.fakes.detacher.spawns, on_disk(LOG.parent)) == (then, spawns, left)


def test_the_spawned_child_is_handed_out_untouched():
    folder_made()
    w = wired()
    result = w.harness.detach(Detach(engine, LOG))
    assert isinstance(result, Detached)
    before = list(w.fakes.detacher.signals)
    result.spawned.go()
    assert (before, w.fakes.detacher.signals, result.spawned.pid) == ([], ["go"], 4242)


def test_an_error_the_controller_does_not_handle_propagates():
    folder_made()
    w = wired(detacher=FakeDetacher(refusal=RuntimeError("boom")))
    with pytest.raises(RuntimeError, match="boom"):
        w.harness.detach(Detach(engine, LOG))
    assert w.fakes.detacher.spawns == [(engine, LOG)]
```

`given` makes the starting state on disk, `edges` replaces edge fakes of `wired`. `left` is all that is in the log's folder afterwards: for `detached` the log that was already there, its text kept (the old test pinned `open_log(LOG, exclusive=False)`; an existing log that is opened and kept is the real read of that, and an exclusive open would refuse it); the empty log at 0600 when it was made before a refused fork; and no folder when the open was refused, so nothing was spawned.

- [ ] **Step 2: Run it**

Run: `uv run pytest -q tests/modules/harness/application/test_detach.py`
Expected: 5 passed.

- [ ] **Step 3: Flip one row per variant, then put back**

(a) `refused-open`: change `spawns` to `[(engine, LOG)]`. Run. Expected: `[refused-open]` fails; the diff shows the real `[]`. Put back.
(b) `refused-fork`: change `left` to `None`. Run. Expected: fails showing the log was made before the fork, `{'run.log': ('', 384)}`. Put back.
(c) `detached`: change `then` to `DetachRefused("X", "y")`. Run. Expected: fails showing `Detached(spawned=Spawned(pid=4242, ...))`. Put back.
(d) `detached`: change `left` to `OPENED`. Run. Expected: fails showing the real `{'run.log': ('earlier\n', 384)}`: the existing log was opened without truncation or refusal. Put back.
Run the file: 5 passed.

- [ ] **Step 4: Confirm `detach_controller` and `STEM` of `helpers.py` have no user left**

Run: `grep -rn "detach_controller\|helpers import.*STEM\|helpers\.STEM" tests`
Expected: only `tests/modules/harness/application/helpers.py` itself (the definition of `detach_controller`). `tests/modules/harness/application/logic/test_detach_files.py` defines its own `STEM` and does not import it.

- [ ] **Step 5: Delete them from `helpers.py`**

In `tests/modules/harness/application/helpers.py` delete the line

```python
STEM = "20261004T090000Z-" + "ab" * 32
```

and the blank lines after it that would leave three in a row, and delete the whole function from `def detach_controller(` to its last line `    return controller, files, detacher`, with the two blank lines before it. Every import stays: `controller(...)` in the same file still uses `FakeDetacher`, `FakeRunFolders`, `Mock`, `DetachFiles`, `Reexec` and every service. The file ends:

```python
def controller(
    log: FakeLogTail | None = None,
    clock: FakeClock | None = None,
    runner: FakeProbeRunner | None = None,
    locks: FakeProjectLocks | None = None,
    launcher: FakeProcessLauncher | None = None,
) -> HarnessController:
    limit_service = LimitService(log or FakeLogTail(), clock or FakeClock(NOON_ISH))
    isolation_service = IsolationService(FakeProbeRunner() if runner is None else runner)
    return HarnessController(
        limits=limit_service,
        reexec_neutral=ReexecNeutralService(Mock(spec=Reexec)),
        detach=DetachService(folders=FakeRunFolders(ROOT), files=Mock(spec=DetachFiles), detacher=FakeDetacher()),
        isolation=isolation_service,
        locks=LockService(FakeProjectLocks() if locks is None else locks),
        launch=LaunchService(
            FakeProcessLauncher() if launcher is None else launcher, isolation_service, limit_service
        ),
    )
```

`NOON_ISH`, `LOG`, `ROOT`, `limits` and `controller` stay: the Task 30 files use them.

- [ ] **Step 6: Run ruff on `helpers.py`**

Run: `uv run ruff check tests/modules/harness/application`
Expected: `All checks passed!` (if ruff reports an unused import, remove exactly that import and run again).

- [ ] **Step 7: The id list is unchanged and every test is fast**

Run:
```bash
uv run pytest --collect-only -q tests/modules/harness/application/test_{list_harnesses,build_command,resolve_replay,read_limit,write_report,open_run_log,open_board_log,detach}.py | grep :: > /tmp/rc29-ids-after.txt
diff /tmp/rc29-ids-before.txt /tmp/rc29-ids-after.txt && echo SAME
uv run pytest -q --durations=10 tests/modules/harness/application/test_{list_harnesses,build_command,resolve_replay,read_limit,write_report,open_run_log,open_board_log,detach}.py
```
Expected: `SAME`; 50 passed; no duration in the top 10 at or over 1 s.

- [ ] **Step 8: The gates**

Run:
```bash
uv run pytest -q tests/architecture
uv run pytest -q
uv run ruff check
uv run xarch check --strict
```
Expected: all green. `tests/architecture/test_map_rows_name_real_tests.py` passes because every id the test map names still exists; `tests/architecture/test_fakes_are_edges.py` passes with `LEGACY_HARNESS` and `LEGACY_MOCKS` unchanged.

- [ ] **Step 9: Commit**

```bash
git add tests/modules/harness/application/test_detach.py tests/modules/harness/application/helpers.py
git commit -m "tests(harness): detach opens a real log through the wired controller" -m "The mock's call list is replaced by a real read of the log's folder; detached starts from an existing log and keeps its text, which pins the non-exclusive open the mock's call pinned; spawns and signals are read from the detacher edge. refused-open is a missing folder, so its kind changes from the fake's PermissionError to the real FileNotFoundError (the id is kept); nothing is spawned, so the log is still opened before the fork. The propagate test injects RuntimeError at the detacher edge, since the real open raises only OSError, and so asserts the spawn that was attempted after the log was opened, where it asserted no spawn before.

helpers.py loses detach_controller and STEM (moved to wired.py); no user is left.

Dropped: none"
```

---

## Self-review against the spec

1. **Spec coverage.** §4 `wired.py` (`NOON_ISH`, `STEM`, `Wired`, `wired`, `controller`): Task 1. §5.1-5.3: Task 1. §5.4: Task 2. §5.5: Task 3. §5.6: Task 4. §5.7: Task 5. §5.8: Task 6. §6 error table: every row is a row of Tasks 2-6. §7 flip proof: Step "Flip" of each task. §8 clean-up: Task 6 Steps 4-6; no fake deleted; `NOON_ISH` stays in `helpers.py`. §9 id lists identical: Task 1 Step 1 and Task 6 Step 7; commit notes (a)-(d) are in the commit bodies of Tasks 1, 2, 4, 5, 6; `Dropped: none` in each. §11 gates: Task 6 Steps 7-8. Test-map rows: no change, as §9 says.
2. **One addition beyond §4:** `on_disk(path)` in `wired.py`, a real read used by five files instead of five copies of the same helper. It is not a keyword of `wired`, which keeps exactly the plan's signature.
3. **Placeholder scan:** none; every step has its full code or exact command.
4. **Type consistency:** `wired(...) -> Wired` with `.harness`, `.app`, `.fakes`; `controller(**given)`; `on_disk(path) -> object`; `STEM`, `NOON_ISH` — the same names in every task. `w.fakes.clock.reads`, `w.fakes.detacher.spawns`, `w.fakes.detacher.signals` are attributes of `FakeClock` and `FakeDetacher`.
5. **Review Focus:** six lines, each with its assertion in Tasks 3-6.
6. **§5.6 note:** the spec allows a file at `runs/R` too; the plan uses a file at `runs/`, whose exact message is pinned. **§5.4:** the plan asserts the difference in clock reads, which holds whether or not `build_app` reads the clock (it reads it 0 times today).
<!-- task-pipeline: validated -->
