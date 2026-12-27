# 3.1 runs: the isolation probe and the detacher Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Move `HarnessIsolationProbe` and `HarnessRunDetacher` from `unlit/bootstrap/` to `unlit/modules/runs/adapters/`
unchanged, each with a new unit test in `tests/modules/runs/adapters/`.

**Architecture:** Each adapter is moved with `git mv` under the same name; its content does not change (its imports
already point at `unlit.modules.harness.contract` and `unlit.modules.runs.domain`). Only `unlit/bootstrap/app.py`'s
import line for it changes. A unit test written first hands the adapter a private stub of the `harness` controller
that answers one fixed `Result` and records the commands it was sent.

**Tech Stack:** Python 3.13, pytest, ruff (line length 140, isort rule `I`, `PT` rules), `xarch` architecture checker,
`uv`.

**Spec:** `docs/superpowers/specs/3-1-runs-the-isolation-3e091c7c.md` (copied in full at the end of this plan).

## Global Constraints

- `R-MOVED`: the adapters live in `unlit/modules/runs/adapters/`, unchanged but for their imports.
- `R-TESTS`: every moved adapter has a unit test in `tests/modules/runs/adapters/` with a row for every variant of every `Result` it matches.
- Each file moves with `git mv` under the same name; class names do not change; only `bootstrap/app.py`'s import changes.
- Test file name `tests/modules/runs/adapters/test_<file>.py`; one case per variant of every matched `Result`, asserting the answer or the raised error with its fields, and the command sent.
- A small private class in the test file answers a `Result` of the provider's contract and keeps the commands it was sent. A unit test may import neither `bootstrap/` nor another module's controller. Nothing is added to `tests/fakes/`.
- New tests are written first; a moved file changes only its imports; no behaviour change; an existing assertion that turns red is a mistake to find.
- No `#` comments in `unlit/` or `tests/`; docstrings state the contract only.
- `architecture/unlit/unlit.yaml`, `tests/architecture/`, `ruff.toml`, `pyproject.toml`, `tests/recordings/`, `tests/fakes/` are not touched.
- Gates green with each task alone: `uv run pytest -q -n 4`, `uv run ruff check`, `uv run xarch check --strict`.
- At most about 300 changed lines (`git diff -M --numstat`); stop and say so rather than work around it.
- Run `uv run xarch where <path>` before creating or moving a file.
- Tests write no files and start no processes: paths are `Path` literals; `go`, `abort` and `body` are plain local functions that are never called.

## Review Focus

1. The isolation request is sent exactly as given, including `"none"` and a mode name: a reviewer expects no
   normalisation. Pinned in Task 1 by the "resolved with a warning" case, which asks for `"none"` and checks
   `[ResolveIsolation("none")]`.
2. The probe raises `runs`' `IsolationUnavailableError`, not a `harness` class of the same name: a caller in `runs`
   catches only its own class. Pinned in Task 1 by `pytest.raises` on `unlit.modules.runs.domain.errors.IsolationUnavailableError`
   and by checking `type(excinfo.value) is IsolationUnavailableError`.
3. A `DetachRefusedError` keeps harness' `kind` and `message` verbatim, and its text is `f"{kind}: {message}"`: the
   CLI shows it. Pinned in Task 2 by asserting `(.kind, .message, str(excinfo.value))` in every refused case.
4. `detach` hands back the very `go` and `abort` objects harness spawned, not wrappers: calling the wrong one runs or
   kills a real child. Pinned in Task 2 by `child.go is go and child.abort is abort`.
5. A board log that is already taken is told apart from a refusal (`BoardLogExistsError` with the path, not
   `DetachRefusedError`): the CLI tells the person to run again. Pinned in Task 2 by `type(excinfo.value) is BoardLogExistsError`
   and `.log`.

---

## File Structure

| Path | Change | Responsibility |
|---|---|---|
| `unlit/modules/runs/adapters/harness_isolation_probe.py` | moved from `unlit/bootstrap/` with `git mv`, content unchanged | `IsolationProbe` over the `harness` controller |
| `unlit/modules/runs/adapters/harness_run_detacher.py` | moved from `unlit/bootstrap/` with `git mv`, content unchanged | `RunDetacher` over the `harness` controller |
| `unlit/bootstrap/app.py` | lines 12-13 removed, two imports added after line 117 | wires the moved classes |
| `tests/modules/runs/adapters/test_harness_isolation_probe.py` | new | unit test of the probe |
| `tests/modules/runs/adapters/test_harness_run_detacher.py` | new | unit test of the detacher |

`tests/modules/runs/adapters/__init__.py` already exists. Nothing else changes.

---

### Task 1: The isolation probe

**Files:**
- Move: `unlit/bootstrap/harness_isolation_probe.py` → `unlit/modules/runs/adapters/harness_isolation_probe.py`
- Modify: `unlit/bootstrap/app.py:12` (remove) and after `unlit/bootstrap/app.py:117` (add)
- Test: `tests/modules/runs/adapters/test_harness_isolation_probe.py` (create)

**Interfaces:**
- Consumes (unchanged, already in the repository):
  - `unlit.modules.harness.contract`: `ResolveIsolation(requested: str)`, `IsolationResolved(isolation: Isolation)`,
    `IsolationUnavailable(mode: str, detail: str)`, `ResolveIsolationResult = IsolationResolved | IsolationUnavailable`,
    `Isolation(mode: LauncherMode, warning: str | None)` where `LauncherMode = Literal["direct", "bwrap", "unshare", "container"]`.
  - `unlit.modules.runs.domain.errors.IsolationUnavailableError(mode: str, detail: str)` with `.mode` and `.detail`.
- Produces: `unlit.modules.runs.adapters.harness_isolation_probe.HarnessIsolationProbe(harness)` with
  `resolve(requested: str) -> tuple[Launcher, str | None]`; the harness stub needs only
  `resolve_isolation(command: ResolveIsolation) -> ResolveIsolationResult`.

- [ ] **Step 1: Check where the files go**

Run:
```bash
uv run xarch where unlit/modules/runs/adapters/harness_isolation_probe.py
uv run xarch where tests/modules/runs/adapters/test_harness_isolation_probe.py
```
Expected: the first says `part: adapters/ in module 'runs'` and `may import: ... any module's contract/`; the second
says `kind: test, unit tier`, `fakes: may not import them`.

- [ ] **Step 2: Write the failing test**

Create `tests/modules/runs/adapters/test_harness_isolation_probe.py` with exactly this content:

```python
"""Unit: `HarnessIsolationProbe` sends the request as given to `harness` once, answers a resolved isolation as its mode
and warning, and raises an unavailable mode as `runs`' `IsolationUnavailableError` with the mode and the detail."""
import pytest

from unlit.modules.harness.contract import (
    Isolation,
    IsolationResolved,
    IsolationUnavailable,
    ResolveIsolation,
    ResolveIsolationResult,
)
from unlit.modules.runs.adapters.harness_isolation_probe import HarnessIsolationProbe
from unlit.modules.runs.domain.errors import IsolationUnavailableError


class _Answering:
    def __init__(self, result: ResolveIsolationResult) -> None:
        self.result = result
        self.asked: list[ResolveIsolation] = []

    def resolve_isolation(self, command: ResolveIsolation) -> ResolveIsolationResult:
        self.asked.append(command)
        return self.result


def test_a_resolved_isolation_without_a_warning_is_its_mode_and_no_warning():
    harness = _Answering(IsolationResolved(Isolation("bwrap", None)))

    answer = HarnessIsolationProbe(harness).resolve("auto")

    assert (answer, harness.asked) == (("bwrap", None), [ResolveIsolation("auto")])


def test_a_resolved_isolation_with_a_warning_is_its_mode_and_the_warning():
    harness = _Answering(IsolationResolved(Isolation("direct", "runs without isolation")))

    answer = HarnessIsolationProbe(harness).resolve("none")

    assert (answer, harness.asked) == (("direct", "runs without isolation"), [ResolveIsolation("none")])


def test_an_unavailable_mode_raises_the_runs_error_with_the_mode_and_the_detail():
    harness = _Answering(IsolationUnavailable("bwrap", "bwrap --ro-bind / / true: exit 1"))

    with pytest.raises(IsolationUnavailableError) as excinfo:
        HarnessIsolationProbe(harness).resolve("bwrap")

    assert (type(excinfo.value), excinfo.value.mode, excinfo.value.detail, harness.asked) == (
        IsolationUnavailableError,
        "bwrap",
        "bwrap --ro-bind / / true: exit 1",
        [ResolveIsolation("bwrap")],
    )
```

- [ ] **Step 3: Run the test to verify it fails**

Run: `uv run pytest -q tests/modules/runs/adapters/test_harness_isolation_probe.py`
Expected: FAIL at collection with
`ModuleNotFoundError: No module named 'unlit.modules.runs.adapters.harness_isolation_probe'`.
Until the move, `ruff check` also reports `I001` on this test file because it cannot find the module and sorts it
as a third-party import; do not reorder the imports, the error goes away once Step 4 has moved the file.

- [ ] **Step 4: Move the adapter**

Run:
```bash
git mv unlit/bootstrap/harness_isolation_probe.py unlit/modules/runs/adapters/harness_isolation_probe.py
```
Do not edit the moved file: its imports (`unlit.modules.harness.contract`, `unlit.modules.runs.domain.errors`,
`unlit.modules.runs.domain.models`) are already the ones `adapters/` of `runs` may use.

- [ ] **Step 5: Point `app.py` at the new place**

In `unlit/bootstrap/app.py` delete line 12:

```python
from unlit.bootstrap.harness_isolation_probe import HarnessIsolationProbe
```

and replace this block (lines 117-118 before the deletion):

```python
from unlit.modules.runs.adapters.grafo_graph_runner import GrafoGraphRunner
from unlit.modules.runs.adapters.profile_run_settings import ProfileRunSettings
```

with:

```python
from unlit.modules.runs.adapters.grafo_graph_runner import GrafoGraphRunner
from unlit.modules.runs.adapters.harness_isolation_probe import HarnessIsolationProbe
from unlit.modules.runs.adapters.profile_run_settings import ProfileRunSettings
```

Nothing else in `app.py` changes; `isolation=HarnessIsolationProbe(harness),` near line 779 stays as it is.

- [ ] **Step 6: Run the test to verify it passes**

Run: `uv run pytest -q tests/modules/runs/adapters/test_harness_isolation_probe.py`
Expected: `3 passed`.

- [ ] **Step 7: Check that no old import is left and the lint and architecture gates hold**

Run:
```bash
git grep -n "unlit.bootstrap.harness_isolation_probe" -- unlit tests
git diff -M --stat HEAD
uv run ruff check
uv run xarch check --strict
```
Expected: `git grep` prints nothing (exit 1); the diff stat shows the file as a rename with 0 changes
(`unlit/{bootstrap => modules/runs/adapters}/harness_isolation_probe.py | 0`); `ruff check` prints
`All checks passed!`; `xarch check --strict` reports no violation. Do not run the whole pytest suite here; the verify
step runs it.

- [ ] **Step 8: Commit**

```bash
git add tests/modules/runs/adapters/test_harness_isolation_probe.py unlit/modules/runs/adapters/harness_isolation_probe.py unlit/bootstrap/app.py
git commit -m "refactor(runs): the isolation probe lives in runs' adapters, with a unit test

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 2: The run detacher

**Files:**
- Move: `unlit/bootstrap/harness_run_detacher.py` → `unlit/modules/runs/adapters/harness_run_detacher.py`
- Modify: `unlit/bootstrap/app.py:12` (remove; it is line 12 after Task 1) and the `unlit.modules.runs.adapters.*` block (add)
- Test: `tests/modules/runs/adapters/test_harness_run_detacher.py` (create)

**Interfaces:**
- Consumes (unchanged, already in the repository):
  - `unlit.modules.harness.contract` commands: `OpenRunLog(run_id: str)`, `OpenBoardLog(stem: str)`,
    `WriteReport(report: Path, text: str)`, `Detach(body: Callable[[], None], log: Path)`.
  - `unlit.modules.harness.contract` results: `LogOpened(log: Path, report: Path)`, `BoardLogTaken(log: Path)`,
    `ReportWritten(report: Path)`, `Detached(spawned: Spawned)`, `DetachRefused(kind: str, message: str)`,
    `Spawned(pid: int, go: Callable[[], None], abort: Callable[[], None])`; unions
    `OpenRunLogResult = LogOpened | DetachRefused`, `OpenBoardLogResult = LogOpened | BoardLogTaken | DetachRefused`,
    `WriteReportResult = ReportWritten | DetachRefused`, `DetachResult = Detached | DetachRefused`.
  - `unlit.modules.runs.domain.detach`: `RunFiles(log: Path, report: Path)`, `Child(pid: int, go, abort)`, both
    frozen dataclasses equal by value.
  - `unlit.modules.runs.domain.errors`: `BoardLogExistsError(log: Path)` with `.log`; `DetachRefusedError(kind: str, message: str)`
    with `.kind`, `.message`, `str(error) == f"{kind}: {message}"`.
- Produces: `unlit.modules.runs.adapters.harness_run_detacher.HarnessRunDetacher(harness)` with
  `open_run_log(run_id: str) -> RunFiles`, `open_board_log(stem: str) -> RunFiles`,
  `write_report(report: Path, text: str) -> None`, `detach(body: Callable[[], None], log: Path) -> Child`.

- [ ] **Step 1: Check where the files go**

Run:
```bash
uv run xarch where unlit/modules/runs/adapters/harness_run_detacher.py
uv run xarch where tests/modules/runs/adapters/test_harness_run_detacher.py
```
Expected: the first says `part: adapters/ in module 'runs'`; the second says `kind: test, unit tier`.

- [ ] **Step 2: Write the failing test**

Create `tests/modules/runs/adapters/test_harness_run_detacher.py` with exactly this content:

```python
"""Unit: `HarnessRunDetacher` sends one `harness` command per call: an opened log is the run's files, a written report
is nothing, a detached child is its pid with the very `go` and `abort` harness gave, a taken board log raises
`BoardLogExistsError` with the log, and every refusal raises `DetachRefusedError` with harness' kind and message."""
from pathlib import Path

import pytest

from unlit.modules.harness.contract import (
    BoardLogTaken,
    Detach,
    Detached,
    DetachRefused,
    LogOpened,
    OpenBoardLog,
    OpenRunLog,
    ReportWritten,
    Spawned,
    WriteReport,
)
from unlit.modules.runs.adapters.harness_run_detacher import HarnessRunDetacher
from unlit.modules.runs.domain.detach import Child, RunFiles
from unlit.modules.runs.domain.errors import BoardLogExistsError, DetachRefusedError

_Result = LogOpened | BoardLogTaken | ReportWritten | Detached | DetachRefused

LOG = Path("runs/r1/run.log")
REPORT = Path("runs/r1/report.json")
REFUSED = DetachRefused("PermissionError", "runs/r1 is not writable")


class _Answering:
    def __init__(self, result: _Result) -> None:
        self.result = result
        self.asked: list[OpenRunLog | OpenBoardLog | WriteReport | Detach] = []

    def open_run_log(self, cmd: OpenRunLog) -> _Result:
        self.asked.append(cmd)
        return self.result

    def open_board_log(self, cmd: OpenBoardLog) -> _Result:
        self.asked.append(cmd)
        return self.result

    def write_report(self, cmd: WriteReport) -> _Result:
        self.asked.append(cmd)
        return self.result

    def detach(self, cmd: Detach) -> _Result:
        self.asked.append(cmd)
        return self.result


def _body() -> None:
    raise AssertionError("never called")


def _go() -> None:
    raise AssertionError("never called")


def _abort() -> None:
    raise AssertionError("never called")


def _refusal(excinfo: pytest.ExceptionInfo[DetachRefusedError]) -> tuple[type, str, str, str]:
    return type(excinfo.value), excinfo.value.kind, excinfo.value.message, str(excinfo.value)


EXPECTED_REFUSAL = (DetachRefusedError, "PermissionError", "runs/r1 is not writable", "PermissionError: runs/r1 is not writable")


def test_an_opened_run_log_is_the_run_files():
    harness = _Answering(LogOpened(LOG, REPORT))

    files = HarnessRunDetacher(harness).open_run_log("r1")

    assert (files, harness.asked) == (RunFiles(LOG, REPORT), [OpenRunLog("r1")])


def test_a_refused_run_log_raises_the_refusal():
    harness = _Answering(REFUSED)

    with pytest.raises(DetachRefusedError) as excinfo:
        HarnessRunDetacher(harness).open_run_log("r1")

    assert (_refusal(excinfo), harness.asked) == (EXPECTED_REFUSAL, [OpenRunLog("r1")])


def test_an_opened_board_log_is_the_run_files():
    log, report = Path("boards/20261227T1200.log"), Path("boards/20261227T1200.report.json")
    harness = _Answering(LogOpened(log, report))

    files = HarnessRunDetacher(harness).open_board_log("20261227T1200")

    assert (files, harness.asked) == (RunFiles(log, report), [OpenBoardLog("20261227T1200")])


def test_a_taken_board_log_raises_board_log_exists_with_the_log():
    log = Path("boards/20261227T1200.log")
    harness = _Answering(BoardLogTaken(log))

    with pytest.raises(BoardLogExistsError) as excinfo:
        HarnessRunDetacher(harness).open_board_log("20261227T1200")

    assert (type(excinfo.value), excinfo.value.log, harness.asked) == (BoardLogExistsError, log, [OpenBoardLog("20261227T1200")])


def test_a_refused_board_log_raises_the_refusal():
    harness = _Answering(REFUSED)

    with pytest.raises(DetachRefusedError) as excinfo:
        HarnessRunDetacher(harness).open_board_log("20261227T1200")

    assert (_refusal(excinfo), harness.asked) == (EXPECTED_REFUSAL, [OpenBoardLog("20261227T1200")])


def test_a_written_report_is_nothing():
    harness = _Answering(ReportWritten(REPORT))

    answer = HarnessRunDetacher(harness).write_report(REPORT, '{"status": "done"}')

    assert (answer, harness.asked) == (None, [WriteReport(REPORT, '{"status": "done"}')])


def test_a_refused_report_raises_the_refusal():
    harness = _Answering(REFUSED)

    with pytest.raises(DetachRefusedError) as excinfo:
        HarnessRunDetacher(harness).write_report(REPORT, '{"status": "done"}')

    assert (_refusal(excinfo), harness.asked) == (EXPECTED_REFUSAL, [WriteReport(REPORT, '{"status": "done"}')])


def test_a_detached_child_is_its_pid_with_the_same_go_and_abort():
    harness = _Answering(Detached(Spawned(4242, _go, _abort)))

    child = HarnessRunDetacher(harness).detach(_body, LOG)

    assert (child, child.go is _go, child.abort is _abort, harness.asked) == (
        Child(4242, _go, _abort),
        True,
        True,
        [Detach(_body, LOG)],
    )


def test_a_refused_detach_raises_the_refusal():
    harness = _Answering(REFUSED)

    with pytest.raises(DetachRefusedError) as excinfo:
        HarnessRunDetacher(harness).detach(_body, LOG)

    assert (_refusal(excinfo), harness.asked) == (EXPECTED_REFUSAL, [Detach(_body, LOG)])
```

Notes for the engineer: `_body`, `_go` and `_abort` raise if called, so a test passes only if the adapter never calls
them. `Detach(_body, LOG) == Detach(_body, LOG)` holds because a frozen dataclass compares fields and a function is
equal to itself.

- [ ] **Step 3: Run the test to verify it fails**

Run: `uv run pytest -q tests/modules/runs/adapters/test_harness_run_detacher.py`
Expected: FAIL at collection with
`ModuleNotFoundError: No module named 'unlit.modules.runs.adapters.harness_run_detacher'`.
Until the move, `ruff check` also reports `I001` on this test file because it cannot find the module and sorts it
as a third-party import; do not reorder the imports, the error goes away once Step 4 has moved the file.

- [ ] **Step 4: Move the adapter**

Run:
```bash
git mv unlit/bootstrap/harness_run_detacher.py unlit/modules/runs/adapters/harness_run_detacher.py
```
Do not edit the moved file: it imports only `unlit.modules.harness.contract`, `unlit.modules.runs.domain.detach` and
`unlit.modules.runs.domain.errors`.

- [ ] **Step 5: Point `app.py` at the new place**

In `unlit/bootstrap/app.py` delete this line (line 12 after Task 1):

```python
from unlit.bootstrap.harness_run_detacher import HarnessRunDetacher
```

and replace this block:

```python
from unlit.modules.runs.adapters.harness_isolation_probe import HarnessIsolationProbe
from unlit.modules.runs.adapters.profile_run_settings import ProfileRunSettings
```

with:

```python
from unlit.modules.runs.adapters.harness_isolation_probe import HarnessIsolationProbe
from unlit.modules.runs.adapters.harness_run_detacher import HarnessRunDetacher
from unlit.modules.runs.adapters.profile_run_settings import ProfileRunSettings
```

Nothing else in `app.py` changes; `detacher=HarnessRunDetacher(harness),` near line 778 stays as it is.

- [ ] **Step 6: Run the tests to verify they pass**

Run: `uv run pytest -q tests/modules/runs/adapters/test_harness_run_detacher.py tests/modules/runs/adapters/test_harness_isolation_probe.py`
Expected: `12 passed`.

- [ ] **Step 7: Check that no old import is left, the size, and the lint and architecture gates**

Run:
```bash
git grep -n "unlit.bootstrap.harness_run_detacher\|unlit.bootstrap.harness_isolation_probe" -- unlit tests
git diff -M --numstat dev...HEAD; git diff -M --numstat HEAD
uv run ruff check
uv run xarch check --strict
```
Expected: `git grep` prints nothing; both moved files show `0 0` (renames); the two test files and `app.py` together
stay well under 300 changed lines (about 170); `ruff check` prints `All checks passed!`; `xarch check --strict`
reports no violation. If `ruff check` reports an `I001` import-order issue in a file of this card, run
`uv run ruff check --fix <that file>` and look at the diff: only the order of import lines may change. Do not run the
whole pytest suite here; the verify step runs it.

- [ ] **Step 8: Commit**

```bash
git add tests/modules/runs/adapters/test_harness_run_detacher.py unlit/modules/runs/adapters/harness_run_detacher.py unlit/bootstrap/app.py
git commit -m "refactor(runs): the run detacher lives in runs' adapters, with a unit test

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

## Self-review against the spec

- §3.1 the move: Task 1 steps 4-5 and Task 2 steps 4-5 (`git mv`, unchanged content, `app.py` imports in isort order
  after `grafo_graph_runner`, before `profile_run_settings`); the `git grep` checks in step 7 of each task.
- §3.2 / §4.1 the probe's three rows: Task 1 step 2, one test per row, with `asked` checked in each.
- §3.2 / §4.2 the detacher's nine rows: Task 2 step 2, one test per row; `asked` typed as the union of the four
  commands; stub methods `open_run_log`, `open_board_log`, `write_report`, `detach`; same `go`/`abort` objects checked
  with `is`.
- §4 shape: `"""Unit: ..."""` docstring, private `_Answering`, `(answer, harness.asked) == (...)` or `pytest.raises`
  with fields; no comments; imports only the adapter, `runs.domain` and `harness.contract`; no filesystem or process.
- §4.3: no existing test is edited.
- §6 out of scope: nothing outside the five files listed in File Structure changes.
- §7 size: two test files of about 50 and 150 lines plus 4 changed import lines in `app.py`.

---

## Spec

# 3.1 runs: the isolation probe and the detacher — design spec

Card `3e091c7c`, plan key `bootstrap-untangle/harness-adapters`. Kind: refactor.

Parent design spec: `docs/superpowers/specs/2026-12-27-bootstrap-untangle-design.md` on the local branch
`docs/bootstrap-untangle-spec` (read it with `git show docs/bootstrap-untangle-spec:<path>`). Parent plan:
`docs/superpowers/plans/2026-12-27-bootstrap-untangle.md` on the same branch, section `harness-adapters` (lines
197-204) and "Rules that bind every task" (lines 66-79). Where this spec and the plan differ, the card is right.

### 1. Goal

`HarnessIsolationProbe` and `HarnessRunDetacher`, the two adapters of `runs` over the `harness` controller, live in
`unlit/modules/runs/adapters/`, unchanged, and each has a unit test in `tests/modules/runs/adapters/`.

### 2. Inherited constraints

| Constraint | Source |
|---|---|
| `R-MOVED`: the adapters live in `unlit/modules/runs/adapters/`, unchanged but for their imports. | parent spec, line 46 |
| `R-TESTS`: every moved adapter has a unit test in `tests/modules/runs/adapters/` with a row for every variant of every `Result` it matches. | parent spec, line 49 |
| Each file moves with `git mv` under the same name; class names do not change; only `bootstrap/app.py`'s import changes. | parent spec §5.3, lines 318-320 |
| Test file name `tests/modules/runs/adapters/test_<file>.py`; one case per variant of every matched `Result`, asserting the answer or the raised error with its fields, and the command sent. | parent spec §5.3, lines 322-323 |
| D5: a small private class in the test file answers a `Result` of the provider's contract and keeps the commands it was sent. A unit test may import neither `bootstrap/` nor another module's controller. Nothing is added to `tests/fakes/`. | parent spec D5, lines 241-250 |
| New tests are written first; a moved file changes only its imports; no behaviour change; an existing assertion that turns red is a mistake to find. | parent plan, lines 69-74 |
| No `#` comments in `unlit/` or `tests/`; docstrings state the contract only. | `CLAUDE.md` "Rules for every card"; parent plan line 75 |
| `architecture/unlit/unlit.yaml`, `tests/architecture/`, `ruff.toml`, `pyproject.toml`, `tests/recordings/` are not touched. | parent plan lines 76-77; card |
| Gates green with this card alone: `uv run pytest -q -n 4`, `uv run ruff check`, `uv run xarch check --strict`. | `CLAUDE.md` "Gates"; parent plan line 78 |
| At most about 300 changed lines (`git diff -M --numstat`); stop and say so rather than work around it. | `CLAUDE.md` "Cutting cards"; card |
| Run `uv run xarch where <path>` before creating or moving a file. | `AGENTS.md`; parent plan line 68 |

### 3. Observable behaviour

#### 3.1 The move

- `unlit/bootstrap/harness_isolation_probe.py` → `unlit/modules/runs/adapters/harness_isolation_probe.py` with
  `git mv`. Content byte-for-byte unchanged (it imports only `unlit.modules.harness.contract` and
  `unlit.modules.runs.domain`, which `xarch where` allows for `adapters/` of `runs`).
- `unlit/bootstrap/harness_run_detacher.py` → `unlit/modules/runs/adapters/harness_run_detacher.py` with `git mv`.
  Content byte-for-byte unchanged.
- `unlit/bootstrap/app.py`: lines 12-13 import from `unlit.modules.runs.adapters.harness_isolation_probe` and
  `unlit.modules.runs.adapters.harness_run_detacher`, placed in isort order among the existing
  `unlit.modules.runs.adapters.*` imports (lines 117-120: after `grafo_graph_runner`, before `profile_run_settings`).
  Nothing else in `app.py` changes; the uses at lines ~778-779 stay as they are.
- After the move, nothing in the repository imports `unlit.bootstrap.harness_isolation_probe` or
  `unlit.bootstrap.harness_run_detacher` (`git grep` finds no such import).

Every answer, error and command of both adapters stays as it is. The integration tests of `runs` and
`tests/acceptance/` are not edited and stay green.

#### 3.2 What the adapters do (pinned by the new tests, not changed)

`HarnessIsolationProbe(harness).resolve(requested)` sends exactly one `ResolveIsolation(requested)` and:

- on `IsolationResolved(Isolation(mode, warning))` returns `(mode, warning)`; `warning` is `None` or the given text;
- on `IsolationUnavailable(mode, detail)` raises `unlit.modules.runs.domain.errors.IsolationUnavailableError` with
  `.mode == mode` and `.detail == detail` (the `runs` error, not `harness`' own class of the same name).

`HarnessRunDetacher(harness)` sends exactly one command per call:

| Call | Command sent | Result → answer |
|---|---|---|
| `open_run_log(run_id)` | `OpenRunLog(run_id)` | `LogOpened(log, report)` → `RunFiles(log, report)`; `DetachRefused(kind, message)` → `DetachRefusedError` |
| `open_board_log(stem)` | `OpenBoardLog(stem)` | `LogOpened(log, report)` → `RunFiles(log, report)`; `BoardLogTaken(log)` → `BoardLogExistsError` with `.log == log`; `DetachRefused` → `DetachRefusedError` |
| `write_report(report, text)` | `WriteReport(report, text)` | `ReportWritten(report)` → `None`; `DetachRefused` → `DetachRefusedError` |
| `detach(body, log)` | `Detach(body, log)` | `Detached(Spawned(pid, go, abort))` → `Child(pid, go, abort)` with the same `go` and `abort` objects; `DetachRefused` → `DetachRefusedError` |

A `DetachRefusedError` carries `harness`' `kind` and `message` unchanged as `.kind` and `.message`.

### 4. Tests

All new tests are **unit tier**: they hand an adapter a stub of the `harness` controller and check what it
translates, which is the unit tier's litmus for an adapter (parent spec D5). They import only the adapter under test,
`unlit.modules.runs.domain.*` and `unlit.modules.harness.contract`; no `bootstrap/`, no controller, no
`tests/fakes/`. No test starts a process or touches the filesystem: paths are `Path` literals, `go`/`abort`/`body`
are plain local functions that are never called.

Shape (copy `tests/modules/resources/adapters/test_runstore_step_costs.py`): module docstring `"""Unit: ..."""`; a
private class `_Answering` built with the `Result` to give back, with an `asked` list and one method per controller
command it must answer, each appending the command and returning the result; each case asserts
`(answer, harness.asked) == (expected, [Command(...)])`, or uses `pytest.raises(...) as excinfo` and asserts the
error's fields and `harness.asked`. No comments.

#### 4.1 `tests/modules/runs/adapters/test_harness_isolation_probe.py` (written first)

| Case | Result given | Asserted |
|---|---|---|
| resolved without a warning | `IsolationResolved(Isolation("bwrap", None))` | answer `("bwrap", None)`; asked `[ResolveIsolation("auto")]` |
| resolved with a warning | `IsolationResolved(Isolation("direct", "<text>"))` | answer `("direct", "<text>")`; asked `[ResolveIsolation(<requested>)]` |
| unavailable | `IsolationUnavailable("bwrap", "<detail>")` | raises runs' `IsolationUnavailableError`, `.mode == "bwrap"`, `.detail == "<detail>"`; asked `[ResolveIsolation(<requested>)]` |

#### 4.2 `tests/modules/runs/adapters/test_harness_run_detacher.py` (written first)

| Case | Result given | Asserted |
|---|---|---|
| `open_run_log` opened | `LogOpened(log, report)` | `RunFiles(log, report)`; asked `[OpenRunLog(run_id)]` |
| `open_run_log` refused | `DetachRefused(kind, message)` | `DetachRefusedError` with `.kind`, `.message`; asked `[OpenRunLog(run_id)]` |
| `open_board_log` opened | `LogOpened(log, report)` | `RunFiles(log, report)`; asked `[OpenBoardLog(stem)]` |
| `open_board_log` taken | `BoardLogTaken(log)` | `BoardLogExistsError` with `.log == log`; asked `[OpenBoardLog(stem)]` |
| `open_board_log` refused | `DetachRefused(kind, message)` | `DetachRefusedError` with `.kind`, `.message`; asked `[OpenBoardLog(stem)]` |
| `write_report` written | `ReportWritten(report)` | `None`; asked `[WriteReport(report, text)]` |
| `write_report` refused | `DetachRefused(kind, message)` | `DetachRefusedError` with `.kind`, `.message`; asked `[WriteReport(report, text)]` |
| `detach` started | `Detached(Spawned(pid, go, abort))` | `Child(pid, go, abort)` (same callables); asked `[Detach(body, log)]` |
| `detach` refused | `DetachRefused(kind, message)` | `DetachRefusedError` with `.kind`, `.message`; asked `[Detach(body, log)]` |

The stub answers one fixed `Result` for whichever command it is sent; the four methods of the detacher stub are
`open_run_log`, `open_board_log`, `write_report` and `detach`, and `asked` is typed as a union of the four commands.

#### 4.3 Existing tests

No existing test is edited. The integration tests of `runs` and `tests/acceptance/` run both adapters through
`bootstrap/app.py` over the real `harness` controller and keep doing so; they are what proves the `app.py` import
change wires the same classes.

### 5. Error paths

The only error paths are the adapters' own, listed in 3.2 and each pinned by a row in section 4. The move adds none:
an import left pointing at `unlit.bootstrap.*` fails collection of the whole suite (`ModuleNotFoundError`), which the
gate catches.

### 6. Out of scope

- The two workflow adapters (`WorkflowControllerSteps`, `WorkflowSubtaskWalker`): sibling cards of story S3.
- `RunstoreRunRecords` and `RunstoreOutboxRecords` and the record-schema tests of parent §5.3: earlier cards.
- Parent §5.4 (the tests that reach the adapters through `bootstrap/`) and every other section of the parent spec.
- Any change to the two adapters' code, docstrings or names, to `harness`, or to `runs`' domain.
- `architecture/`, `tests/architecture/`, `ruff.toml`, `pyproject.toml`, `tests/recordings/`, `tests/fakes/`.

### 7. Size

About 160 new test lines plus 2 changed import lines; 97 moved lines are not counted (`git diff -M` shows them as
renames with 0 changes). Well under the 300-line limit and the 10-file limit (non-test files: the two moves and
`app.py`).

### 8. Notes for the planner

- Two tasks: (1) the isolation probe — its test, the move, the first `app.py` import; (2) the detacher — its test,
  the move, the second `app.py` import. Each leaves the three gates green on its own. Write the test first; it fails on
  `ModuleNotFoundError` for `unlit.modules.runs.adapters.<file>` until the `git mv`.
- Run `uv run xarch where unlit/modules/runs/adapters/<file>.py` and
  `uv run xarch where tests/modules/runs/adapters/test_<file>.py` before creating or moving each file.
- Verify per task with `uv run pytest -q tests/modules/runs/adapters/test_<file>.py`, `uv run ruff check` and
  `uv run xarch check --strict`; the full suite runs at the verify step.
<!-- task-pipeline: validated -->
<!-- task-pipeline: card-text fe8bf4ad -->
