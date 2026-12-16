# RC.04 bootstrap: the edges are an argument of `build_app`: spec

Card `483c7cc0` (milestone M09 Real-code tests, story SA Foundations). Plan: Story A, Task 4 of
`docs/superpowers/plans/2026-12-09-real-code-tests.md` (commit `f649c345`, lines 213 onward). Parent spec:
`docs/superpowers/specs/2026-12-09-real-code-tests-design.md` (commit `f649c345`), referred to below as **RCT**.

## 1. Goal

A test can build the real wiring of `unlit` over an edge of its choosing (a fixed clock, later the edge fakes), and
`build_app(settings)` keeps behaving exactly as it does today. The composition root gains one seam and nothing else
(RCT 5.1, lines 311-339; RCT 11 question 3, line 531, settled "yes").

## 2. Inherited constraints

- RCT 5.1 (lines 315-334): the seam is the frozen dataclass `Edges` with exactly twelve fields, in this order and with
  these port types: `clock: Clock`, `ids: IdSource`, `sleeper: Sleeper`, `logs_polls: Polls`, `watch_polls: Polls`,
  `git: GitPort`, `commands: CommandRunner`, `launcher: ProcessLauncher`, `probes: ProbeRunner`,
  `detacher: Detacher`, `processes: Processes`, `reexec: Reexec`; plus `real_edges(settings: Settings) -> Edges` and
  `build_app(settings: Settings, edges: Edges | None = None) -> App`.
- RCT 5.1 (lines 336-337): `edges=None` means `real_edges(settings)`; every place in `app.py` that builds one of the
  twelve today takes it from `edges` instead.
- RCT 10 (lines 515-516): no change of behaviour of `unlit`; `bootstrap/` gains only the seam of 5.1 (and, in later
  cards, the ports of 5.2).
- Plan Task 4, step 4: "No other line changes" in `app.py` beyond taking edges from the argument.
- Repository rules (`CLAUDE.md`, `AGENTS.md`): no `#` comments in `unlit/` or `tests/`; docstrings state the contract
  only; `uv run xarch where <path>` before creating a file; no test reads the wall clock; gates
  `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict` all green.
- The repository is public: no private names or personal paths in code, tests or docs.

## 3. Observable behaviour

### 3.1 `unlit.bootstrap.edges`

New module `unlit/bootstrap/edges.py` (`xarch where`: part `bootstrap/`, may import everything, no test of its own).

- `Edges` is a frozen dataclass with the twelve fields of section 2, each typed by its port `Protocol`:

  | field | Protocol (module) |
  |---|---|
  | `clock` | `Clock` (`unlit/kernel/time.py`) |
  | `ids` | `IdSource` (`unlit/kernel/identifiers.py`) |
  | `sleeper` | `Sleeper` (`unlit/modules/workflow/application/ports/sleeper.py`) |
  | `logs_polls`, `watch_polls` | `Polls` (`unlit/modules/runstore/application/ports/polls.py`) |
  | `git` | `GitPort` (`unlit/modules/workflow/application/ports/git.py`) |
  | `commands` | `CommandRunner` (`unlit/modules/workflow/application/ports/command_runner.py`) |
  | `launcher` | `ProcessLauncher` (`unlit/modules/harness/application/ports/process_launcher.py`) |
  | `probes` | `ProbeRunner` (`unlit/modules/harness/application/ports/probe_runner.py`) |
  | `detacher` | `Detacher` (`unlit/modules/harness/application/ports/detacher.py`) |
  | `processes` | `Processes` (`unlit/modules/runstore/application/ports/processes.py`) |
  | `reexec` | `Reexec` (`unlit/modules/harness/application/ports/reexec.py`) |

  `dataclasses.replace(edges, clock=...)` yields a new `Edges` with one field swapped; assigning to a field raises
  `FrozenInstanceError`.
- `real_edges(settings)` returns, for every field, exactly the adapter that `app.py` builds for it today, with the
  same arguments:
  - `clock`: `SystemClock()`; `ids`: `RandomIds()`; `sleeper`: `SystemSleeper()`;
  - `logs_polls` and `watch_polls`: two separate `SleepingPolls(output=STDOUT)` instances;
  - `git`: `GitCli()`;
  - `commands`: `SubprocessCommandRunner(ChildProcesses(), dict(os.environ), LocalFiles())`, on its own
    `ChildProcesses()`;
  - `launcher`: `LocalProcessLauncher(launchers, child_processes, HeldFolders(settings.data_dir / "tmp",
    FlockFiles()), os.environ)`, where `launchers` is `Launchers(direct, IsolatingLauncher(direct,
    LauncherForm.of("bwrap")), IsolatingLauncher(direct, LauncherForm.of("unshare")))` and `direct` is
    `DirectLauncher(child_processes, time.monotonic)`;
  - `probes`: `SubprocessProbeRunner(child_processes)`, sharing the launcher's `child_processes`;
  - `detacher`: `ForkDetacher()`; `processes`: `LocalProcesses()`; `reexec`: `InterpreterReexec(sys.executable)`.
- Each call of `real_edges` builds fresh instances and has exactly the side effects today's construction of the same
  adapters has (no more, no fewer).
- `STDOUT = 1` (the descriptor a followed stream is printed to) moves to `edges.py`; `app.py` imports it from there if
  it still needs it. No import cycle: `edges.py` does not import `app.py`.

### 3.2 `build_app(settings, edges=None)`

- `build_app(settings)` and `build_app(settings, None)` build `real_edges(settings)` once and use it; the resulting
  `App` behaves identically to today's (same version, same commands, same output, same files written).
- `build_app(settings, edges)` uses the given `Edges` for every one of the twelve edges and builds none of them
  itself. Concretely: the projects, board, runstore, harness, workflow and runs builders receive `edges.clock` and
  `edges.ids` where they received the inline `SystemClock()`/`RandomIds()`; `_runstore` uses `edges.processes`,
  `edges.logs_polls`, `edges.watch_polls`; `_harness` uses `edges.reexec`, `edges.detacher`, `edges.launcher`,
  `edges.probes`; `_workflow` uses `edges.git`, `edges.sleeper`, `edges.commands`.
- The builders' parameter types change from concrete classes (`SystemClock`, `RandomIds`) to the Protocols (`Clock`,
  `IdSource`), so a non-production edge is accepted.
- Every other object `app.py` builds (`LocalFiles()`, `SqliteClient`s, `BusyRetry()`, services, controllers) is built
  exactly as today.
- Imports that `app.py` no longer uses are removed (ruff F401 must stay green).
- `unlit/bootstrap/main.py` keeps calling `build_app(settings)` unchanged.

### 3.3 Error paths

The seam adds no runtime error path. Passing an object that is not an `Edges` is a caller error, not validated
(structural typing, as for every other bootstrap argument). A missing field is a `TypeError` at `Edges(...)`
construction, raised by the dataclass.

## 4. Where the card's test disagrees with the code (the code wins)

The card's test sketch does not match the landed code; the commit message and the report must say so:

1. There is no `app.board.add_card`; the controller method is `BoardController.add(cmd: AddCard)`.
2. `CardDetail` has no `created_at`; the stamp is `detail.card.created_at` (ISO string from `clock.now().isoformat()`),
   and the CLI's `add` output carries it as `data.created_at`.
3. The acceptance tier may import only `parts.bootstrap` (`architecture/unlit/unlit.yaml`, tier `acceptance`,
   `imports: {may: [parts.bootstrap]}`), and its litmus says a test that calls a controller directly is an integration
   test. So the first test drives the CLI (`init`, then `add --title`) through `CliRunner().invoke(app.cli, ...,
   obj=app)` as `tests/acceptance/test_cards.py` does, instead of calling controllers with module contract types.
   The file stays at `tests/acceptance/test_edges.py` as the plan names it.

## 5. Tests

File: `tests/acceptance/test_edges.py` (`xarch where`: acceptance tier; may import only `bootstrap/`; may not import
`tests/fakes`). Tier reason: they build the app with `bootstrap/` (test 1 also runs commands through the real wiring and
asserts parsed output and exit codes); the subject is `build_app` itself, the composition root, which only this tier
reaches without importing module internals. Uses the `settings` fixture of `tests/acceptance/conftest.py`.

1. `test_an_app_built_over_a_given_clock_stamps_with_that_clock` (acceptance)
   - Given `NOW = datetime(2031, 5, 6, 7, 8, 9, tzinfo=UTC)` and a local structural `FixedClock` whose `now()` returns
     `NOW` (defined in the test file, not imported from `tests/fakes`).
   - When `app = build_app(settings, replace(real_edges(settings), clock=FixedClock()))`, the working folder is a fresh
     project folder under `tmp_path` (`monkeypatch.chdir`), and `init` then `add --title "A card"` are invoked.
   - Then both exit `0` with empty stderr, and the `add` output's `data.created_at == NOW.isoformat()` (and
     `data.updated_at` equals it too).
   - Proves: the given clock reaches the board's card service; no builder still builds its own clock.
   - Must first be seen failing (step 2): `real_edges` cannot be imported.

2. `test_an_app_built_without_edges_runs_on_the_real_ones` (acceptance)
   - `build_app(settings).version == build_app(settings, real_edges(settings)).version`.
   - Proves: the default path and the explicit `real_edges` path both build a working `App` (Review Focus 4 of the
     plan). It runs no command; it is kept because the plan names it and its subject is `build_app` itself. If two
     apps on one `data_dir` hold open SQLite handles, close `app.store` and `app.run_store` as `main.py` does.

No test of the frozen contract of `Edges` is added: it runs no command, so it would fail the acceptance tier's
litmus, and the plan does not ask for it (`replace` in test 1 already exercises the dataclass).

Regression net: the whole existing acceptance tier (`uv run pytest -q tests/acceptance`) passes unchanged; it is the
proof that `build_app(settings)` behaves as before. No existing test is edited, renamed or removed, so no
`Dropped:` line and no engine-test-map row changes.

No test reads the wall clock: `NOW` is a literal (`tests/architecture/test_no_wall_clock.py`).

## 6. Out of scope

- `App.ports` (RCT 5.2; plan Tasks 5-7, sibling cards).
- Any edge fake or `tests/fakes/edges.py` (RCT 5.3; later card).
- Filling `BusyRetry()`'s pause (`time.monotonic`/`time.sleep` callables) from `edges.clock`/`edges.sleeper` (RCT 5.1
  lines 337-339). `BusyRetry` takes callables, not the Protocols, and plan Task 4 says no other line changes; it stays
  as today. `DirectLauncher`'s `time.monotonic` lives inside the `launcher` edge and is replaced with it.
- Any behaviour change of `unlit`; the profile `architecture/unlit/unlit.yaml`; `xarch`; `tests/scenario/`,
  `tests/soak/`, `tests/cli/`; the xarch example `architecture/unlit/examples/cli/bootstrap/app.py`.
- Starting a run, pushing, or `unlit run`/`unlit resume`.

## 7. Done when

- `unlit/bootstrap/edges.py` exists with `Edges` and `real_edges` as in 3.1, with contract-only docstrings.
- `build_app(settings, edges=None)` as in 3.2; `app.py` builds none of the twelve edges.
- The two tests of section 5 pass; `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict` are green.
- Commit `bootstrap: the edges are an argument of build_app`, whose body names the deviations of section 4.

---

# RC.04 bootstrap: the edges are an argument of `build_app` — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** `build_app(settings, edges=None)` builds the real wiring of `unlit` over the twelve edges it is given (or
over `real_edges(settings)` when given none), and `build_app(settings)` behaves exactly as today.

**Architecture:** A new composition-root module `unlit/bootstrap/edges.py` holds the frozen dataclass `Edges` (twelve
fields, each typed by its port `Protocol`) and `real_edges(settings)`, which builds exactly the adapters that
`unlit/bootstrap/app.py` builds inline today. `build_app` gains an `edges` parameter and passes the edges to the
`_<module>` builders, which take them from there in place of constructing them. Nothing else in `app.py` changes.

**Tech Stack:** Python 3.13, `dataclasses`, `typer.testing.CliRunner`, `pytest`, `uv`; gates `uv run pytest -q`,
`uv run ruff check`, `uv run xarch check --strict`.

**Spec:** `docs/superpowers/specs/rc-04-bootstrap-the-483c7cc0.md` (prepended above). Parent design and plan:
`git show f649c345:docs/superpowers/specs/2026-12-09-real-code-tests-design.md` (§5.1) and
`git show f649c345:docs/superpowers/plans/2026-12-09-real-code-tests.md` (Task 4).

## Global Constraints

- Files touched: create `unlit/bootstrap/edges.py` and `tests/acceptance/test_edges.py`; modify `unlit/bootstrap/app.py`
  only. `unlit/bootstrap/main.py`, the profile `architecture/unlit/unlit.yaml`, `tests/scenario/`, `tests/soak/`,
  `tests/cli/`, `tests/fakes/` and every existing test stay untouched.
- `Edges` has exactly twelve fields, in this order: `clock: Clock`, `ids: IdSource`, `sleeper: Sleeper`,
  `logs_polls: Polls`, `watch_polls: Polls`, `git: GitPort`, `commands: CommandRunner`, `launcher: ProcessLauncher`,
  `probes: ProbeRunner`, `detacher: Detacher`, `processes: Processes`, `reexec: Reexec`.
- Signatures: `real_edges(settings: Settings) -> Edges`; `build_app(settings: Settings, edges: Edges | None = None) -> App`.
- `BusyRetry()` stays exactly as it is (out of scope, spec §6). `LocalFiles()`, `SqliteClient`s, services and
  controllers are built exactly as today.
- No `#` comments in `unlit/` or `tests/` (the `xarch` guard `no-comments`); docstrings state the contract only.
- `ruff.toml`: line length 140; rule `I` sorts imports (run `uv run ruff check --fix` if it reports `I001`); `F401`
  forbids unused imports; `DTZ` forbids naive datetimes (`NOW` carries `tzinfo=UTC`).
- `tests/acceptance/test_edges.py` may import only `unlit.bootstrap.*` (acceptance tier) and never `tests/fakes`. No test
  reads the wall clock (`tests/architecture/test_no_wall_clock.py`).
- The repository is public: no personal path or private name in code, tests or the commit.
- Commit subject `bootstrap: the edges are an argument of build_app`, body naming the three deviations of spec §4; the
  workflow adds the `Plan-Hash` trailer to the docs commit, the engineer's commit needs none beyond what the run asks.
- Never loosen the profile, a guard, a gate or an existing test.

## Review Focus

1. **A builder still builds its own edge.** A `SystemClock()` left in one builder (for example `_runs` or `_workflow`)
   makes that module stamp with the wall clock while the others use the given clock. Pinned by test 1 (the board's
   card stamp must be `NOW`) and by the Step 6 `grep`, which must find none of the twelve adapter classes in `app.py`.
2. **The two polls collapsed into one instance.** `logs_polls` and `watch_polls` must be two separate
   `SleepingPolls(output=STDOUT)` objects, as today. Pinned by `real_edges` building each with its own call, checked in
   Step 6 by `grep -c "SleepingPolls(output=STDOUT)" unlit/bootstrap/edges.py` printing `2`.
3. **The probe runner not sharing the launcher's `ChildProcesses`.** Today `SubprocessProbeRunner(child_processes)` and
   `LocalProcessLauncher(..., child_processes, ...)` share one `ChildProcesses`, while the command runner has its own.
   `real_edges` keeps that sharing (Step 3 code); the existing acceptance tier (`test_agent_temp.py`, `test_check.py`)
   is the regression net.
4. **Default path diverging from the explicit path.** `build_app(settings)` and `build_app(settings, real_edges(settings))`
   must both build a working `App`. Pinned by test 2.
5. **An import cycle or a stale import.** `edges.py` must not import `app.py`; `app.py` must drop `os`, `sys`, `time`
   and the twelve adapter imports it no longer uses. Pinned by `uv run ruff check` (F401) and by the import in test 1
   failing at collection if a cycle exists.

---

### Task 1: `Edges`, `real_edges`, and `build_app(settings, edges=None)`

**Files:**
- Create: `unlit/bootstrap/edges.py`
- Modify: `unlit/bootstrap/app.py` (imports lines 1-193, `STDOUT` lines 220-221, `build_app` lines 247-281, the
  signatures of `_projects` line 292, `_board` lines 308-310, `_runstore` lines 411-413, `_harness` lines 549-564/569,
  `_workflow` lines 583-596, `_runs` lines 652-661)
- Test: `tests/acceptance/test_edges.py`

**Interfaces:**
- Consumes: `Settings` (`unlit/bootstrap/settings.py`, field `data_dir: Path`); `build_app`, `App` (`unlit/bootstrap/app.py`);
  the `settings` fixture of `tests/acceptance/conftest.py`.
- Produces: `unlit.bootstrap.edges.Edges` (frozen dataclass, the twelve fields above);
  `unlit.bootstrap.edges.real_edges(settings: Settings) -> Edges`; `unlit.bootstrap.edges.STDOUT: int = 1`;
  `unlit.bootstrap.app.build_app(settings: Settings, edges: Edges | None = None) -> App`. Later cards (RC.05-RC.07,
  the edge fakes) build on these names.

- [ ] **Step 1: Write the failing tests.** Run `uv run xarch where tests/acceptance/test_edges.py` first (expected:
  acceptance tier, may not import fakes). Then create `tests/acceptance/test_edges.py` with exactly:

```python
import json
from dataclasses import replace
from datetime import UTC, datetime
from pathlib import Path

from typer.testing import CliRunner

from unlit.bootstrap.app import App, build_app
from unlit.bootstrap.edges import real_edges
from unlit.bootstrap.settings import Settings

NOW = datetime(2031, 5, 6, 7, 8, 9, tzinfo=UTC)


class FixedClock:
    def now(self) -> datetime:
        return NOW


def _data(app: App, args: list[str]) -> dict:
    result = CliRunner().invoke(app.cli, args, obj=app)
    assert (result.exit_code, result.stderr) == (0, "")
    document = json.loads(result.stdout)
    assert document["ok"] is True
    return document["data"]


def _closed(app: App) -> None:
    try:
        app.store.close()
    finally:
        app.run_store.close()


def test_an_app_built_over_a_given_clock_stamps_with_that_clock(settings: Settings, tmp_path: Path, monkeypatch):
    folder = tmp_path / "home"
    folder.mkdir()
    monkeypatch.chdir(folder)
    app = build_app(settings, replace(real_edges(settings), clock=FixedClock()))
    try:
        _data(app, ["init"])
        card = _data(app, ["add", "--title", "A card"])
    finally:
        _closed(app)
    assert (card["created_at"], card["updated_at"]) == (NOW.isoformat(), NOW.isoformat())


def test_an_app_built_without_edges_runs_on_the_real_ones(settings: Settings):
    default, explicit = build_app(settings), build_app(settings, real_edges(settings))
    try:
        assert default.version == explicit.version
    finally:
        _closed(default)
        _closed(explicit)
```

  Notes for the engineer: the card's sketch (`app.board.add_card`, `added.detail.created_at`) does not exist in the
  code; the controller method is `BoardController.add(cmd: AddCard)` and the stamp is `detail.card.created_at`. The
  acceptance tier may import only `bootstrap/` and must drive commands, so the test runs `init` and `add --title`
  through the CLI exactly as `tests/acceptance/test_cards.py` does, and reads `data.created_at` from the JSON output.
  `FixedClock` is local to the test file (structural match of `Clock`), not imported from `tests/fakes`.

- [ ] **Step 2: Run the tests to see them fail.**

  Run: `timeout 300 uv run pytest -q tests/acceptance/test_edges.py`
  Expected: collection error, `ModuleNotFoundError: No module named 'unlit.bootstrap.edges'`.

- [ ] **Step 3: Write `unlit/bootstrap/edges.py`.** Run `uv run xarch where unlit/bootstrap/edges.py` first (expected:
  part `bootstrap/`, may import everything, tested by nothing of its own). Create the file with exactly:

```python
import os
import sys
import time
from dataclasses import dataclass

from unlit.bootstrap.settings import Settings
from unlit.infra.child_processes import ChildProcesses
from unlit.infra.clock import SystemClock
from unlit.infra.file_lock import FlockFiles
from unlit.infra.files import LocalFiles
from unlit.infra.held_folders import HeldFolders
from unlit.infra.ids import RandomIds
from unlit.infra.processes import LocalProcesses
from unlit.kernel.identifiers import IdSource
from unlit.kernel.time import Clock
from unlit.modules.harness.adapters.direct_launcher import DirectLauncher
from unlit.modules.harness.adapters.fork_detacher import ForkDetacher
from unlit.modules.harness.adapters.interpreter_reexec import InterpreterReexec
from unlit.modules.harness.adapters.isolating_launcher import IsolatingLauncher
from unlit.modules.harness.adapters.launchers import Launchers
from unlit.modules.harness.adapters.local_process_launcher import LocalProcessLauncher
from unlit.modules.harness.adapters.subprocess_probe_runner import SubprocessProbeRunner
from unlit.modules.harness.application.ports.detacher import Detacher
from unlit.modules.harness.application.ports.probe_runner import ProbeRunner
from unlit.modules.harness.application.ports.process_launcher import ProcessLauncher
from unlit.modules.harness.application.ports.reexec import Reexec
from unlit.modules.harness.domain.launcher_form import LauncherForm
from unlit.modules.runstore.adapters.sleeping_polls import SleepingPolls
from unlit.modules.runstore.application.ports.polls import Polls
from unlit.modules.runstore.application.ports.processes import Processes
from unlit.modules.workflow.adapters.git_cli import GitCli
from unlit.modules.workflow.adapters.subprocess_command_runner import SubprocessCommandRunner
from unlit.modules.workflow.adapters.system_sleeper import SystemSleeper
from unlit.modules.workflow.application.ports.command_runner import CommandRunner
from unlit.modules.workflow.application.ports.git import GitPort
from unlit.modules.workflow.application.ports.sleeper import Sleeper

STDOUT = 1
"""The descriptor a followed stream is printed to."""


@dataclass(frozen=True)
class Edges:
    """The twelve ports through which `unlit` meets the world outside the process, one object each.

    `build_app` builds every module over these and builds none of them itself. `dataclasses.replace` swaps one.
    """

    clock: Clock
    ids: IdSource
    sleeper: Sleeper
    logs_polls: Polls
    watch_polls: Polls
    git: GitPort
    commands: CommandRunner
    launcher: ProcessLauncher
    probes: ProbeRunner
    detacher: Detacher
    processes: Processes
    reexec: Reexec


def real_edges(settings: Settings) -> Edges:
    """The production adapter of every edge, each a new instance; agent temp folders are held under `data_dir/tmp`."""
    child_processes = ChildProcesses()
    direct = DirectLauncher(child_processes, time.monotonic)
    launchers = Launchers(
        direct,
        IsolatingLauncher(direct, LauncherForm.of("bwrap")),
        IsolatingLauncher(direct, LauncherForm.of("unshare")),
    )
    temps = HeldFolders(settings.data_dir / "tmp", FlockFiles())
    return Edges(
        clock=SystemClock(),
        ids=RandomIds(),
        sleeper=SystemSleeper(),
        logs_polls=SleepingPolls(output=STDOUT),
        watch_polls=SleepingPolls(output=STDOUT),
        git=GitCli(),
        commands=SubprocessCommandRunner(ChildProcesses(), dict(os.environ), LocalFiles()),
        launcher=LocalProcessLauncher(launchers, child_processes, temps, os.environ),
        probes=SubprocessProbeRunner(child_processes),
        detacher=ForkDetacher(),
        processes=LocalProcesses(),
        reexec=InterpreterReexec(sys.executable),
    )
```

  Then run `uv run ruff check unlit/bootstrap/edges.py` (expected: `All checks passed!`; if it reports `I001`, run
  `uv run ruff check --fix unlit/bootstrap/edges.py`).

- [ ] **Step 4: Thread the edges through `unlit/bootstrap/app.py`.** Make exactly these edits and no others.

  4a. Imports. Delete these lines from the top of `app.py`:

```python
import os
import sys
import time
```

```python
from unlit.infra.child_processes import ChildProcesses
from unlit.infra.clock import SystemClock
from unlit.infra.file_lock import FlockFiles
```

```python
from unlit.infra.held_folders import HeldFolders
from unlit.infra.ids import RandomIds
from unlit.infra.processes import LocalProcesses
```

```python
from unlit.modules.harness.adapters.direct_launcher import DirectLauncher
from unlit.modules.harness.adapters.fork_detacher import ForkDetacher
from unlit.modules.harness.adapters.interpreter_reexec import InterpreterReexec
from unlit.modules.harness.adapters.isolating_launcher import IsolatingLauncher
from unlit.modules.harness.adapters.launchers import Launchers
```

```python
from unlit.modules.harness.adapters.local_process_launcher import LocalProcessLauncher
```

```python
from unlit.modules.harness.adapters.subprocess_probe_runner import SubprocessProbeRunner
```

```python
from unlit.modules.harness.domain.launcher_form import LauncherForm
```

```python
from unlit.modules.runstore.adapters.sleeping_polls import SleepingPolls
```

```python
from unlit.modules.workflow.adapters.git_cli import GitCli
```

```python
from unlit.modules.workflow.adapters.subprocess_command_runner import SubprocessCommandRunner
from unlit.modules.workflow.adapters.system_sleeper import SystemSleeper
```

  Add, next to the other `unlit.bootstrap` imports (after `from unlit.bootstrap.board_module_runs_board import ...`):

```python
from unlit.bootstrap.edges import Edges, real_edges
```

  and, next to the other `unlit.kernel` import (`from unlit.kernel.stop import StopSignal`):

```python
from unlit.kernel.identifiers import IdSource
```

```python
from unlit.kernel.time import Clock
```

  so that the kernel block reads `identifiers`, `stop`, `time` in that order. Keep every other import, including
  `from pathlib import Path` (still used by `_harness`'s `data_dir`) and `from unlit.infra.files import LocalFiles`.

  4b. Delete the `STDOUT` constant (it now lives in `edges.py` and `app.py` no longer uses it):

```python
STDOUT = 1
"""The descriptor a followed stream is printed to."""
```

  4c. Replace the head of `build_app` and its builder calls. Old:

```python
def build_app(settings: Settings) -> App:
    version = importlib.metadata.version("unlit")
    files = LocalFiles()
    clock = SystemClock()
    ids = RandomIds()
    store = SqliteClient(settings.data_dir / "unlit.db", MIGRATIONS)

    profile = _profile(files=files)
    projects = _projects(settings=settings, files=files, clock=clock, ids=ids, store=store)
    board = _board(settings=settings, files=files, clock=clock, ids=ids, store=store, projects=projects)
    runstore, run_store = _runstore(settings=settings, files=files, clock=clock, ids=ids, version=version)
    harness = _harness(files=files, clock=clock, runstore=runstore, data_dir=settings.data_dir)
    workflow_board = BoardModuleBoard(board, harness, files)
    workflow = _workflow(files=files, clock=clock, harness=harness, runstore=runstore, board=workflow_board)
    runs = _runs(
        settings=settings, clock=clock, runstore=runstore, harness=harness, workflow=workflow, board=workflow_board,
        profile=profile,
    )
```

  New:

```python
def build_app(settings: Settings, edges: Edges | None = None) -> App:
    """The app over `edges`, or over `real_edges(settings)` when none is given; it builds none of the edges itself."""
    if edges is None:
        edges = real_edges(settings)
    version = importlib.metadata.version("unlit")
    files = LocalFiles()
    clock = edges.clock
    ids = edges.ids
    store = SqliteClient(settings.data_dir / "unlit.db", MIGRATIONS)

    profile = _profile(files=files)
    projects = _projects(settings=settings, files=files, clock=clock, ids=ids, store=store)
    board = _board(settings=settings, files=files, clock=clock, ids=ids, store=store, projects=projects)
    runstore, run_store = _runstore(settings=settings, files=files, edges=edges, version=version)
    harness = _harness(files=files, edges=edges, runstore=runstore, data_dir=settings.data_dir)
    workflow_board = BoardModuleBoard(board, harness, files)
    workflow = _workflow(files=files, edges=edges, harness=harness, runstore=runstore, board=workflow_board)
    runs = _runs(
        settings=settings, clock=clock, runstore=runstore, harness=harness, workflow=workflow, board=workflow_board,
        profile=profile,
    )
```

  4d. `_projects` signature. Old:

```python
def _projects(*, settings: Settings, files: LocalFiles, clock: SystemClock, ids: RandomIds, store: SqliteClient) -> ProjectsController:
```

  New:

```python
def _projects(*, settings: Settings, files: LocalFiles, clock: Clock, ids: IdSource, store: SqliteClient) -> ProjectsController:
```

  4e. `_board` signature. Old:

```python
    *, settings: Settings, files: LocalFiles, clock: SystemClock, ids: RandomIds, store: SqliteClient, projects: ProjectsController
```

  New:

```python
    *, settings: Settings, files: LocalFiles, clock: Clock, ids: IdSource, store: SqliteClient, projects: ProjectsController
```

  4f. `_runstore`. Old signature:

```python
def _runstore(
    *, settings: Settings, files: LocalFiles, clock: SystemClock, ids: RandomIds, version: str
) -> tuple[RunstoreController, SqliteClient]:
    layout = StoreLayout(settings.data_dir)
```

  New:

```python
def _runstore(
    *, settings: Settings, files: LocalFiles, edges: Edges, version: str
) -> tuple[RunstoreController, SqliteClient]:
    clock = edges.clock
    ids = edges.ids
    layout = StoreLayout(settings.data_dir)
```

  In its body, old `    processes = LocalProcesses()` becomes `    processes = edges.processes`; in `LogsService(...)`
  old `        polls=SleepingPolls(output=STDOUT),` becomes `        polls=edges.logs_polls,`; in `WatchService(...)` old
  `        polls=SleepingPolls(output=STDOUT),` becomes `        polls=edges.watch_polls,`. (The two `polls=` lines are
  identical today; edit the one inside `LogsService(` first, then the one inside `WatchService(`.)

  4g. `_harness`. Old head:

```python
def _harness(*, files: LocalFiles, clock: SystemClock, runstore: RunstoreController, data_dir: Path) -> HarnessController:
    log_tail = LocalLogTail(files)
    reexec = InterpreterReexec(sys.executable)
    run_folders = RunstoreRunFolders(runstore)
    detach_files = LocalDetachFiles()
    detacher = ForkDetacher()
    project_locks = ProcessProjectLocks(ProcessLocks(data_dir))
    child_processes = ChildProcesses()
    direct_launcher = DirectLauncher(child_processes, time.monotonic)
    launchers = Launchers(
        direct_launcher,
        IsolatingLauncher(direct_launcher, LauncherForm.of("bwrap")),
        IsolatingLauncher(direct_launcher, LauncherForm.of("unshare")),
    )
    temps = HeldFolders(data_dir / "tmp", FlockFiles())
    process_launcher = LocalProcessLauncher(launchers, child_processes, temps, os.environ)
```

  New:

```python
def _harness(*, files: LocalFiles, edges: Edges, runstore: RunstoreController, data_dir: Path) -> HarnessController:
    clock = edges.clock
    log_tail = LocalLogTail(files)
    reexec = edges.reexec
    run_folders = RunstoreRunFolders(runstore)
    detach_files = LocalDetachFiles()
    detacher = edges.detacher
    project_locks = ProcessProjectLocks(ProcessLocks(data_dir))
    process_launcher = edges.launcher
```

  and, further down, old `    isolation_service = IsolationService(SubprocessProbeRunner(child_processes))` becomes
  `    isolation_service = IsolationService(edges.probes)`.

  4h. `_workflow`. Old head:

```python
def _workflow(
    *, files: LocalFiles, clock: SystemClock, harness: HarnessController, runstore: RunstoreController, board: BoardModuleBoard
) -> WorkflowController:
    git = GitCli()
```

  New:

```python
def _workflow(
    *, files: LocalFiles, edges: Edges, harness: HarnessController, runstore: RunstoreController, board: BoardModuleBoard
) -> WorkflowController:
    clock = edges.clock
    git = edges.git
```

  and in its body old

```python
    sleeper = SystemSleeper()
    runner = SubprocessCommandRunner(ChildProcesses(), dict(os.environ), files)
```

  becomes

```python
    sleeper = edges.sleeper
    runner = edges.commands
```

  4i. `_runs` parameter. Old `    clock: SystemClock,` (inside `def _runs(`) becomes `    clock: Clock,`.

  Then run `uv run ruff check unlit/bootstrap/` (expected: `All checks passed!`; on `I001` run it with `--fix`; on
  `F401` delete the named import; on `F821` an import from 4a was removed that is still used: restore it).

- [ ] **Step 5: Run the new tests and the whole acceptance tier.**

  Run: `timeout 300 uv run pytest -q tests/acceptance/test_edges.py`
  Expected: `2 passed`.

  Run: `timeout 600 uv run pytest -q tests/acceptance`
  Expected: all pass, no existing test edited (this is the proof that `build_app(settings)` behaves as before).

- [ ] **Step 6: Check that `app.py` builds none of the twelve edges.**

  Run:
  `grep -nE "SystemClock|RandomIds|SystemSleeper|SleepingPolls|GitCli|SubprocessCommandRunner|ChildProcesses|LocalProcessLauncher|DirectLauncher|HeldFolders|SubprocessProbeRunner|ForkDetacher|LocalProcesses|InterpreterReexec|STDOUT|time\.monotonic|os\.environ|sys\.executable" unlit/bootstrap/app.py`
  Expected: no output (exit code 1).

  Run: `grep -c "SleepingPolls(output=STDOUT)" unlit/bootstrap/edges.py`
  Expected: `2`.

  Run: `grep -n "bootstrap.app" unlit/bootstrap/edges.py`
  Expected: no output (no import cycle).

  Run: `git diff --stat`
  Expected: only `unlit/bootstrap/app.py` modified; `unlit/bootstrap/edges.py` and `tests/acceptance/test_edges.py`
  untracked (plus the spec and plan, which the workflow commits).

- [ ] **Step 7: Run the gates.**

  Run: `timeout 900 uv run pytest -q`
  Expected: all pass (including `tests/architecture/test_no_wall_clock.py`; `NOW` is a literal).

  Run: `uv run ruff check`
  Expected: `All checks passed!`

  Run: `timeout 600 uv run xarch check --strict`
  Expected: no violations. If `no-comments` fires, a `#` comment slipped in: remove it. If `dead-code` names a field of
  `Edges`, a builder still builds that edge itself: make it read `edges.<field>` as in Step 4. Never edit the profile.

- [ ] **Step 8: Commit.**

```bash
git add unlit/bootstrap/edges.py unlit/bootstrap/app.py tests/acceptance/test_edges.py
git commit -m "bootstrap: the edges are an argument of build_app" -m "build_app(settings, edges=None) builds every module over the twelve edges of Edges; real_edges(settings) builds the production adapters exactly as app.py did, and is the default.

The card's test sketch disagrees with the code, and the code wins:
- there is no app.board.add_card; the controller method is BoardController.add(AddCard);
- CardDetail has no created_at; the stamp is detail.card.created_at, carried by the CLI's add output as data.created_at;
- the acceptance tier may import only bootstrap/ and must drive commands, so the test runs init and add --title through the CLI instead of calling controllers."
```

  If the run requires a `Plan-Hash` trailer on hand commits, add it as the last `-m` paragraph exactly as the run
  supplies it.

## Self-review against the spec

- §3.1 `Edges` with twelve fields, Protocol types and order: Step 3. `real_edges` builds each adapter with today's
  arguments, two separate polls, shared `child_processes` for launcher and probes, own `ChildProcesses()` for the
  command runner: Step 3; Review Focus 2 and 3. `STDOUT` moved, no cycle: Step 3, 4b, Step 6.
- §3.2 default path, given edges used for all twelve, builders take Protocols, nothing else changes, unused imports
  removed, `main.py` unchanged: Step 4a-4i, Step 5, Step 6, Step 7.
- §3.3 no new error path: nothing added.
- §4 deviations: Step 1 notes and the Step 8 commit body.
- §5 tests 1 and 2 with their names, `NOW`, local `FixedClock`, CLI-driven, stores closed: Step 1; seen failing in
  Step 2.
- §6 `BusyRetry()` untouched: Global Constraints; Step 4 does not touch it.
- §7 done-when: Steps 5, 7, 8.
<!-- task-pipeline: validated -->
