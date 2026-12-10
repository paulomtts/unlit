# RC.08 tests: the real app over fake edges, in a sandbox: design

Card `eb7bee0d` (milestone M09 Real-code tests, story SA Foundations). Plan: Story A, Task 8 of
`docs/superpowers/plans/2026-12-09-real-code-tests.md` (commit `f649c345`, lines 352-400). Parent spec:
`docs/superpowers/specs/2026-12-09-real-code-tests-design.md` (commit `f649c345`), referred to below as **RCT**.
Neither file is in this checkout's tree; read them with `git show f649c345:<path>`. The sibling cards RC.04 to RC.07
(`Edges`, `real_edges`, `build_app(settings, edges)`, `App.ports`) have landed on this branch.

## 1. Goal

A test gets the real program, wired by `bootstrap/` exactly as production wires it, over the ten edge fakes of RCT 4.1
plus `Mock(spec=Reexec)`, with its disk and SQLite in one sandbox folder that is empty before every test. This card
builds that rig in `tests/fakes/edges.py` and proves it in the `projects` module only. No existing test moves.

## 2. Inherited constraints

- RCT 5.3 (lines 364-401): the names and signatures of `SANDBOX`, `DATA`, `REPO`, `NOW`, `FakeEdges`, `fake_edges`,
  `wired_app`, `fresh_sandbox`; `wired_app` is `build_app(Settings(data_dir=DATA / "unlit", author=author),
  fakes.edges())`; `real_git=True` takes `real_edges(...).git`, so no test imports an adapter to get it;
  each module's `tests/modules/<module>/application/conftest.py` calls `fresh_sandbox()` in an autouse fixture.
- RCT 4.1 (lines 215-228): the ten kept edge fakes; `FakeIdSource` gains a counting mode (no ids given: `UUID(int=1)`,
  `UUID(int=2)`, and so on).
- RCT 11, question 12 (lines 547-548): the sandbox is one constant folder per process, emptied before each test, not
  `tmp_path`. Settled; not reopened.
- RCT 11, question 11 (lines 545-546): the only spec mock in an integration test is `Mock(spec=Reexec)`.
- RCT 10 (lines 508-517): no change of behaviour of `unlit`; nothing in `unlit/` changes in this card.
- Plan Task 8 Interfaces (plan lines 362-369): `HERE = "this-host"`; the default `FakeProcesses` is
  `FakeProcesses(HERE, {os.getpid(): True})`; `FakeIdSource(a, b)` behaves as today.
- Plan "Global Constraints" (plan lines 20-38) and the card's rules: no `#` comments in `unlit/` or `tests/`;
  docstrings state the contract only; `uv run xarch where <path>` before creating a file; no test reads or asserts on
  the wall clock; the profile `architecture/unlit/unlit.yaml` is not edited; no guard, gate or existing test is
  loosened; `tests/architecture/test_rules.py` is not edited; the repository is public (no personal path or name); gates
  `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict` all green.

## 3. Where the code wins over the plan

1. **The `projects` result variant is `Registered`, not `Initialized`.** `unlit/modules/projects/contract/results.py`
   defines `InitProjectResult = Registered`; the plan's test sketch writes `Initialized`. The test uses `Registered`,
   and the commit message says so.
2. **The project's stamp is a string.** `Project.created_at` is `clock.now().isoformat()`
   (`unlit/modules/projects/application/services/project_service.py`), so "the stamp is `NOW`" is asserted as
   `created_at == NOW.isoformat()`.
3. **The guard of RC.03 rejects a class named `FakeEdges`.** `tests/architecture/test_fakes_are_edges.py`
   (`test_every_fake_is_an_edge_or_is_listed_as_still_to_remove`) asserts that the set of top-level `Fake*` classes in
   `tests/fakes/*.py` equals `EDGES | legacy()`. The name `FakeEdges` is fixed by RCT 5.3 and by the plan's naming
   check (plan line 850) and is used by later tasks, so it is kept. The guard gains an explicit, separate tuple
   `BUNDLES = ("FakeEdges",)` that joins the equality, and a new guard test that makes the bundle stricter than a
   listed name: every field of `FakeEdges` is typed by an edge fake of `EDGES`, by `GitPort`, or by `Mock`. A bundle
   that carried a fake of `unlit`'s own code fails the guard. `BUNDLES` also joins `test_no_fake_is_listed_twice`.
   No existing assertion is weakened; the commit message names this change.

## 4. Observable behaviour

### 4.1 `tests/fakes/fake_id_source.py`: the counting mode

- `FakeIdSource()` with no ids answers `UUID(int=1)`, then `UUID(int=2)`, and so on without end. Two instances count
  independently, each from 1.
- `FakeIdSource(a, b)` answers `a`, then `b`, then raises `StopIteration`, as today. Every current caller passes ids
  and is unchanged.
- The class docstring states both modes.

### 4.2 `tests/fakes/fake_processes.py`: this process is alive by default

- `alive` becomes optional: `FakeProcesses(host)` answers `alive(os.getpid()) is True` and raises `KeyError` for every
  other pid, as today. `FakeProcesses(host, alive)` behaves exactly as today (the given mapping only; this process is
  not added). `host` stays required, because `edges.py` imports this file and `HERE` lives in `edges.py`.
- Every current caller passes both arguments and is unchanged. `os.getpid()` is not the wall clock.

### 4.3 `tests/fakes/edges.py`

Module constants:

- `SANDBOX: Path = Path(tempfile.mkdtemp(prefix="unlit-sandbox-")) / "now"`: one per test process; the folder itself is
  made by `fresh_sandbox()`, not at import.
- `DATA: Path = SANDBOX / "data"`, `REPO: Path = SANDBOX / "repo"`.
- `NOW = datetime(2026, 1, 1, tzinfo=UTC)`, `HERE = "this-host"`.

`fresh_sandbox() -> None`:

- When `SANDBOX` exists, it is renamed to a sibling whose name carries a counter that never repeats in the process
  (`now-1`, `now-2`, ...); then an empty `SANDBOX` is made. When it does not exist, only the empty folder is made.
- After the call `SANDBOX` exists and is empty, whatever the previous test left in it, files or folders, at any depth.

`FakeEdges` (a `@dataclass`, not frozen, so a test may read and script its fakes):

- Twelve fields in the order of `Edges` (`unlit/bootstrap/edges.py`): `clock: FakeClock`, `ids: FakeIdSource`,
  `sleeper: FakeSleeper`, `logs_polls: FakePolls`, `watch_polls: FakePolls`, `git: GitPort`,
  `commands: FakeCommandRunner`, `launcher: FakeProcessLauncher`, `probes: FakeProbeRunner`,
  `detacher: FakeDetacher`, `processes: FakeProcesses`, `reexec: Mock`.
- `edges() -> Edges` returns an `Edges` whose every field is the very object held by the same field of the bundle
  (`is`, not a copy).

`fake_edges(*, now: datetime = NOW, real_git: bool = False, **fakes: object) -> FakeEdges`:

- Defaults: `FakeClock(now)`; `FakeIdSource()` (counting); `FakeSleeper(clock)` over that same clock, so a sleep moves
  the bundle's clock; `FakePolls()` twice, two distinct objects; `FakeGitPort()`; `FakeCommandRunner()`;
  `FakeProcessLauncher()`; `FakeProbeRunner()`; `FakeDetacher()`; `FakeProcesses(HERE, {os.getpid(): True})`;
  `Mock(spec=Reexec)`.
- Each call builds new objects: two bundles share no fake.
- A keyword named like a field replaces that field's default. When `clock` is given and `sleeper` is not, the default
  sleeper is built over the given clock. A keyword that names no field raises `TypeError`.
- `real_git=True` puts the real `git` adapter in `git`, taken as `real_edges(Settings(data_dir=DATA / "unlit",
  author=None)).git`; no adapter is imported by `edges.py`. `real_git=True` together with a `git=` keyword raises
  `TypeError` (two answers for one field).

`wired_app(fakes: FakeEdges | None = None, *, author: str | None = "alice") -> App`:

- Returns `build_app(Settings(data_dir=DATA / "unlit", author=author), (fakes or fake_edges()).edges())`.
- Its SQLite files and every other file it writes land under `DATA / "unlit"` in the sandbox.
- With `fakes` given, the app runs on exactly those fakes: a test that scripts `fakes.git` or advances `fakes.clock`
  sees the effect through the app.

Docstrings of every public name state the contract above, nothing else.

### 4.4 `tests/modules/projects/application/conftest.py`

One autouse fixture that calls `fresh_sandbox()` before every test of `tests/modules/projects/application/`. It is the
first such conftest; other modules get theirs in their own stories.

### 4.5 `tests/architecture/test_fakes_are_edges.py`

As section 3, point 3: `BUNDLES = ("FakeEdges",)`; the equality test reads `fake_classes() == set(EDGES) | legacy() |
set(BUNDLES)`; `test_no_fake_is_listed_twice` counts `BUNDLES` too; one new test asserts every field annotation of
`FakeEdges` names a class of `EDGES`, `GitPort` or `Mock`, read from the source with `ast` (the guard tier may not
import fakes).

## 5. Error paths

| Input | Behaviour |
|---|---|
| `fake_edges(gitt=...)` (no such field) | `TypeError` |
| `fake_edges(real_git=True, git=FakeGitPort())` | `TypeError` |
| `FakeIdSource(a).new()` twice | second call raises `StopIteration` (unchanged) |
| `FakeProcesses(HERE).alive(other_pid)` | `KeyError` (unchanged strictness) |
| `fresh_sandbox()` when a test left nested folders | the old tree is moved aside whole; the new `SANDBOX` is empty |
| `SANDBOX` used in a module with no autouse conftest | the folder may be missing; not handled in this card |

## 6. Tests

All in `tests/modules/projects/application/test_wired_edges.py` (**integration tier**: `xarch where` places it there,
mirroring `projects`' `application/controller.py`; it drives the real controller wired by `bootstrap/` over the edge
fakes, which is what the tier proves), except the guard test (**guard tier**: it reads the source tree).

1. `test_the_wired_app_stamps_with_the_fake_clock`: `wired_app(fake_edges(now=NOW)).projects.init(InitProject(REPO,
   "home"))` is `Registered`, its project's `created_at == NOW.isoformat()` and its `id == str(UUID(int=1))`.
2. `test_the_sandbox_is_empty_before_every_test`: `list(SANDBOX.iterdir()) == []`. Placed directly before test 3.
3. `test_a_file_one_test_leaves_is_gone_in_the_next`: writes `SANDBOX / "left-behind"`. With test 2 before it in file
   order, and a third copy of the emptiness check after it (`test_the_sandbox_is_still_empty_after_a_test_wrote_in_it`),
   the pair proves no state leaks between tests (plan Review Focus 3).
4. `test_an_id_source_with_no_ids_counts`: `(ids.new(), ids.new()) == (UUID(int=1), UUID(int=2))` for
   `fake_edges().ids`.
5. `test_an_id_source_given_ids_answers_them_then_stops`: `FakeIdSource(a, b)` answers `a`, `b`, then raises
   `StopIteration`.
6. `test_this_process_is_alive_by_default`: `fake_edges().processes.alive(os.getpid()) is True` and
   `.host() == HERE`; and `FakeProcesses(HERE).alive(os.getpid()) is True`.
7. `test_the_edges_are_the_bundles_own_fakes`: `isinstance(fake_edges(), FakeEdges)`, and every field of
   `fakes.edges()` `is` the same field of `fakes`. The test imports and names `FakeEdges`: `xarch check --strict`
   reports `FakeEdges is a fake that no test names (dead-code)` for a `Fake*` class no test names, and calling
   `fake_edges()` alone does not name it (checked against the current profile).
8. `test_a_keyword_replaces_one_fake`: `fake_edges(git=g).git is g`; the other fields are the defaults.
9. `test_an_unknown_keyword_is_refused`: `pytest.raises(TypeError)` on `fake_edges(gitt=...)`.
10. `test_a_sleep_moves_the_bundles_clock`: `fakes.sleeper.sleep(5)` makes `fakes.clock.now() == NOW + 5 s`; the same
    holds when only `clock=` is given.
11. `test_real_git_is_the_real_adapter`: `fake_edges(real_git=True).git` is not a `FakeGitPort` and runs `git`
    (asserted through `GitPort` only, for example a call that reads a repository `git init` made under `REPO`); and
    `fake_edges(real_git=True, git=FakeGitPort())` raises `TypeError`.
12. `test_two_wired_apps_share_the_sandbox_database`: a project `init`ed through one `wired_app()` is listed by a second
    `wired_app()` in the same test (the data lives under `DATA`, real SQLite).
13. Guard tier, `tests/architecture/test_fakes_are_edges.py`:
    `test_the_edge_bundle_holds_only_edges`: as section 4.5.

Every test is first run and seen failing (the module does not exist, or the assertion flipped), then passing.

## 7. Out of scope

- `ScriptedAgent` and `FakeProcessLauncher.agent` (plan Tasks 9-10, RCT 5.4).
- Each module's `wired.py` (`wired(**given)`, `controller(**given)`) and the other modules' sandbox conftests (later
  stories).
- Migrating any existing test (Stories B-G); deleting any fake or legacy helper.
- Closing the SQLite clients of apps `wired_app` hands out: the renamed sandbox keeps them harmless; the batch tasks
  and the speed task (plan Task 79) own it if it shows.
- Milestone-wide (RCT 10): `tests/scenario/`, `tests/soak/`, `tests/acceptance/`, `tests/cli/`, adapter unit tests
  that stub another module's controller, `xarch` itself, any change of `unlit/`, `pytest-xdist`.

## 8. Handoff to the planner

One task (plan Task 8) in the writing-plans format: files `tests/fakes/edges.py` (create),
`tests/fakes/fake_id_source.py`, `tests/fakes/fake_processes.py`, `tests/architecture/test_fakes_are_edges.py`
(modify), `tests/modules/projects/application/test_wired_edges.py` and `conftest.py` (create). Run
`uv run xarch where` on each new path first, and `uv run xarch check --strict` right after creating `edges.py`: the
profile's `fakes` section (prefix `Fake`, `only` list) does not flag `FakeEdges`, but the `dead-code` guard does
until a test names it (section 6, test 7); fix the code, never the profile. Commit message `tests: the real app over fake edges, in a sandbox`, naming `Registered` and the `BUNDLES`
guard change. No `Dropped:` ids: no test is removed.

# RC.08 tests: the real app over fake edges, in a sandbox Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A test gets the real program, wired by `bootstrap/` as production wires it, over the ten edge fakes plus `Mock(spec=Reexec)`, with its disk and SQLite in one sandbox folder emptied before every test; proven in `projects` only.

**Architecture:** A new test-support file `tests/fakes/edges.py` holds the sandbox constants, `fresh_sandbox()`, the `FakeEdges` bundle dataclass, `fake_edges(...)` and `wired_app(...)`. `FakeIdSource` gains a counting mode and `FakeProcesses` an optional `alive` defaulting to this process. The RC.03 guard learns a `BUNDLES` tuple and a stricter rule for bundles. Nothing in `unlit/` changes.

**Tech Stack:** Python 3.13, dataclasses, `unittest.mock`, pytest, `uv`, `ruff` (line length 140), `xarch`.

**Spec:** `docs/superpowers/specs/rc-08-tests-the-real-eb7bee0d.md` (prepended above).

## Global Constraints

- No `#` comments in `unlit/` or `tests/` (tool directives like `# noqa` stay). The `xarch` guard `no-comments` enforces it.
- Docstrings state the contract only: no history, implementation or comparison with `am`.
- Nothing in `unlit/` changes (RCT 10: no change of behaviour of `unlit`).
- `uv run xarch where <path>` before creating a file (already run while planning: `tests/fakes/edges.py` is kind `fake`; `tests/modules/projects/application/test_wired_edges.py` is a test, integration tier, mirroring `projects`' `application/controller.py`; `conftest.py` there is support, integration tier). Re-run them; the answers must match.
- No test reads or asserts on the wall clock; `os.getpid()` and `tempfile.mkdtemp` are not the wall clock.
- Never edit `architecture/unlit/unlit.yaml`, `tests/architecture/test_rules.py`, `tests/scenario/`, `tests/soak/`, `docs/project/engine-test-map/`. Never loosen a guard, a gate or an existing assertion. `tests/architecture/test_fakes_are_edges.py` only gains `BUNDLES`, a helper and tests.
- The only spec mock in an integration test is `Mock(spec=Reexec)`.
- The sandbox is one constant folder per process (`SANDBOX`), emptied before each test, not `tmp_path`.
- Names and signatures fixed by RCT 5.3: `SANDBOX`, `DATA`, `REPO`, `NOW`, `HERE`, `FakeEdges`, `fake_edges`, `wired_app`, `fresh_sandbox`.
- The repository is public: no personal names or paths in code, tests or commit messages.
- Gates, all green: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`. Fix the code, never the profile.

## Review Focus

1. A test that leaves files in the sandbox makes the next test see them (state leaks between tests). Expected: every test of `tests/modules/projects/application/` starts in an empty `SANDBOX`. Pinned by tests 2, 3 and the trailing emptiness check (Step 1).
2. Two `fake_edges()` bundles that share a fake (for example a module-level default `FakeClock` or a shared `FakePolls`), so one test's advance moves another's clock. Expected: each call builds new objects; `logs_polls` and `watch_polls` are distinct. Pinned by `test_two_bundles_share_no_fake` (Step 1).
3. A given `clock=` whose default sleeper still advances a different clock. Expected: `fakes.sleeper.sleep(5)` moves the given clock. Pinned by `test_a_sleep_moves_the_bundles_clock` (Step 1).
4. A typo keyword (`gitt=`) silently ignored, or `real_git=True` with `git=` silently picking one. Expected: `TypeError`. Pinned by `test_an_unknown_keyword_is_refused` and `test_real_git_is_the_real_adapter` (Step 1).
5. `FakeProcesses(host, {})` (an explicit empty mapping) quietly gaining this process. Expected: the given mapping only; `alive(os.getpid())` raises `KeyError`. Pinned by `test_given_pids_are_the_only_pids` (Step 1).

---

### Task 1: The edge bundle, the sandbox, and their proof in `projects`

**Files:**
- Create: `tests/fakes/edges.py`
- Modify: `tests/fakes/fake_id_source.py` (whole file, 9 lines)
- Modify: `tests/fakes/fake_processes.py` (whole file, 17 lines)
- Modify: `tests/architecture/test_fakes_are_edges.py` (new `BUNDLES` after `EDGES` at line 24; new helper after `_top_level_fakes` at line 123; two existing tests at lines 166-173; two new tests appended)
- Create: `tests/modules/projects/application/conftest.py`
- Test: `tests/modules/projects/application/test_wired_edges.py` (create)

**Interfaces:**
- Consumes (already on this branch, RC.04-RC.07): `unlit.bootstrap.edges.Edges` (frozen dataclass, fields in order `clock, ids, sleeper, logs_polls, watch_polls, git, commands, launcher, probes, detacher, processes, reexec`); `unlit.bootstrap.edges.real_edges(settings: Settings) -> Edges`; `unlit.bootstrap.app.build_app(settings: Settings, edges: Edges | None = None) -> App`; `unlit.bootstrap.settings.Settings(data_dir: Path, author: str | None, verify_json: str | None = None)`; `App.projects: ProjectsController` with `init(InitProject) -> Registered` and `list_projects(ListProjects) -> Listed`; `unlit.modules.projects.contract` exports `InitProject(root: Path, name: str | None)`, `ListProjects()`, `Registered(project)`, `Listed(projects: tuple[Project, ...])`, `Project(id, name, root_path, created_at)`. The service builds `Project(id=str(ids.new()), name=name or root.name, root_path=str(root), created_at=clock.now().isoformat())`.
- Produces (later cards rely on these exact names):
  - `tests.fakes.edges.SANDBOX: Path`, `DATA: Path = SANDBOX / "data"`, `REPO: Path = SANDBOX / "repo"`, `NOW: datetime = datetime(2026, 1, 1, tzinfo=UTC)`, `HERE: str = "this-host"`.
  - `fresh_sandbox() -> None`.
  - `@dataclass class FakeEdges` with the twelve fields above, typed `FakeClock, FakeIdSource, FakeSleeper, FakePolls, FakePolls, GitPort, FakeCommandRunner, FakeProcessLauncher, FakeProbeRunner, FakeDetacher, FakeProcesses, Mock`, and `edges(self) -> Edges`.
  - `fake_edges(*, now: datetime = NOW, real_git: bool = False, **fakes: object) -> FakeEdges`.
  - `wired_app(fakes: FakeEdges | None = None, *, author: str | None = "alice") -> App`.
  - `FakeIdSource(*ids: UUID)`: no ids counts `UUID(int=1)`, `UUID(int=2)`, ...
  - `FakeProcesses(host: str, alive: Mapping[int, bool] | None = None)`.
  - In the guard: `BUNDLES = ("FakeEdges",)` and `_field_types(tree: ast.Module, name: str) -> set[str]`.

- [ ] **Step 1: Write the failing integration tests**

Create `tests/modules/projects/application/test_wired_edges.py`:

```python
"""The rig: the real app, wired by `bootstrap/`, over the edge fakes, with its files in a sandbox emptied before each test."""
import os
from dataclasses import fields
from datetime import timedelta
from unittest.mock import Mock
from uuid import UUID

import pytest

from tests.fakes.edges import HERE, NOW, REPO, SANDBOX, FakeEdges, fake_edges, wired_app
from tests.fakes.fake_clock import FakeClock
from tests.fakes.fake_command_runner import FakeCommandRunner
from tests.fakes.fake_detacher import FakeDetacher
from tests.fakes.fake_git import FakeGitPort
from tests.fakes.fake_id_source import FakeIdSource
from tests.fakes.fake_polls import FakePolls
from tests.fakes.fake_probe_runner import FakeProbeRunner
from tests.fakes.fake_process_launcher import FakeProcessLauncher
from tests.fakes.fake_processes import FakeProcesses
from tests.fakes.fake_sleeper import FakeSleeper
from unlit.bootstrap.edges import Edges
from unlit.modules.projects.contract import InitProject, Listed, ListProjects, Project, Registered

FIRST = UUID(int=101)
SECOND = UUID(int=102)


def test_the_wired_app_stamps_with_the_fake_clock():
    result = wired_app(fake_edges(now=NOW)).projects.init(InitProject(REPO, "home"))

    assert result == Registered(Project(id=str(UUID(int=1)), name="home", root_path=str(REPO), created_at=NOW.isoformat()))


def test_the_sandbox_is_empty_before_every_test():
    assert list(SANDBOX.iterdir()) == []


def test_a_file_one_test_leaves_is_gone_in_the_next():
    (SANDBOX / "left-behind").write_text("x", encoding="utf-8")
    (SANDBOX / "nested" / "deeper").mkdir(parents=True)

    assert (SANDBOX / "left-behind").exists()


def test_the_sandbox_is_still_empty_after_a_test_wrote_in_it():
    assert list(SANDBOX.iterdir()) == []


def test_an_id_source_with_no_ids_counts():
    ids = fake_edges().ids

    assert (ids.new(), ids.new(), ids.new()) == (UUID(int=1), UUID(int=2), UUID(int=3))


def test_two_id_sources_count_each_from_one():
    first, second = FakeIdSource(), FakeIdSource()
    first.new()

    assert (first.new(), second.new()) == (UUID(int=2), UUID(int=1))


def test_an_id_source_given_ids_answers_them_then_stops():
    ids = FakeIdSource(FIRST, SECOND)

    assert (ids.new(), ids.new()) == (FIRST, SECOND)
    with pytest.raises(StopIteration):
        ids.new()


def test_this_process_is_alive_by_default():
    processes = fake_edges().processes

    assert (processes.alive(os.getpid()), processes.host()) == (True, HERE)
    assert FakeProcesses(HERE).alive(os.getpid()) is True
    with pytest.raises(KeyError):
        FakeProcesses(HERE).alive(os.getpid() + 1)


def test_given_pids_are_the_only_pids():
    processes = FakeProcesses(HERE, {})

    with pytest.raises(KeyError):
        processes.alive(os.getpid())


def test_the_edges_are_the_bundles_own_fakes():
    fakes = fake_edges()
    edges = fakes.edges()

    assert isinstance(fakes, FakeEdges)
    assert isinstance(edges, Edges)
    assert [name for name in (field.name for field in fields(Edges)) if getattr(edges, name) is not getattr(fakes, name)] == []


def test_the_defaults_are_the_edge_fakes():
    fakes = fake_edges()

    assert [type(fakes.clock), type(fakes.ids), type(fakes.sleeper), type(fakes.logs_polls), type(fakes.watch_polls),
            type(fakes.git), type(fakes.commands), type(fakes.launcher), type(fakes.probes), type(fakes.detacher),
            type(fakes.processes)] == [FakeClock, FakeIdSource, FakeSleeper, FakePolls, FakePolls, FakeGitPort,
                                       FakeCommandRunner, FakeProcessLauncher, FakeProbeRunner, FakeDetacher, FakeProcesses]
    assert isinstance(fakes.reexec, Mock)
    assert fakes.logs_polls is not fakes.watch_polls


def test_two_bundles_share_no_fake():
    first, second = fake_edges(), fake_edges()

    assert [field.name for field in fields(FakeEdges) if getattr(first, field.name) is getattr(second, field.name)] == []


def test_a_keyword_replaces_one_fake():
    git = FakeGitPort()
    fakes = fake_edges(git=git)

    assert fakes.git is git
    assert (type(fakes.clock), type(fakes.ids), type(fakes.commands)) == (FakeClock, FakeIdSource, FakeCommandRunner)


def test_an_unknown_keyword_is_refused():
    with pytest.raises(TypeError):
        fake_edges(gitt=FakeGitPort())


def test_a_sleep_moves_the_bundles_clock():
    fakes = fake_edges()
    fakes.sleeper.sleep(5)
    given = FakeClock(NOW)
    over_given = fake_edges(clock=given)
    over_given.sleeper.sleep(7)

    assert fakes.clock.now() == NOW + timedelta(seconds=5)
    assert over_given.clock is given
    assert given.now() == NOW + timedelta(seconds=7)


def test_real_git_is_the_real_adapter():
    git = fake_edges(real_git=True).git
    git.run(["init", "--quiet", str(REPO)])

    assert not isinstance(git, FakeGitPort)
    assert git.run(["-C", str(REPO), "rev-parse", "--is-inside-work-tree"]).strip() == "true"
    with pytest.raises(TypeError):
        fake_edges(real_git=True, git=FakeGitPort())


def test_the_wired_app_runs_on_the_given_fakes():
    fakes = fake_edges()
    fakes.clock.advance(60)

    result = wired_app(fakes).projects.init(InitProject(REPO, None))

    assert result == Registered(Project(id=str(UUID(int=1)), name="repo", root_path=str(REPO),
                                        created_at=(NOW + timedelta(seconds=60)).isoformat()))


def test_two_wired_apps_share_the_sandbox_database():
    registered = wired_app().projects.init(InitProject(REPO, "home"))

    assert wired_app().projects.list_projects(ListProjects()) == Listed((registered.project,))
```

Create `tests/modules/projects/application/conftest.py`:

```python
"""Every test of `projects`' integration tier starts in an empty sandbox."""
import pytest

from tests.fakes.edges import fresh_sandbox


@pytest.fixture(autouse=True)
def _empty_sandbox() -> None:
    fresh_sandbox()
```

Notes for the engineer:
- Test order in the file matters for the three sandbox tests: keep `test_the_sandbox_is_empty_before_every_test`, `test_a_file_one_test_leaves_is_gone_in_the_next`, `test_the_sandbox_is_still_empty_after_a_test_wrote_in_it` adjacent, in that order (pytest runs a file top to bottom).
- `test_the_wired_app_runs_on_the_given_fakes` uses `fakes.clock.advance(60)` to show the app reads the bundle's clock, not a copy.

- [ ] **Step 2: Write the failing guard tests**

In `tests/architecture/test_fakes_are_edges.py`, append these two tests at the end of the file (after `test_a_mock_spec_is_found_by_its_last_name`):

```python
def test_the_edge_bundle_holds_only_edges():
    allowed = set(EDGES) | {"GitPort", "Mock"}
    for name in BUNDLES:
        types = {kind for path in FAKES.glob("*.py") for kind in _field_types(ast.parse(path.read_text(encoding="utf-8")), name)}
        assert types and types <= allowed, (name, types - allowed)


@pytest.mark.parametrize("source, found", [
    pytest.param("class FakeB:\n    a: FakeClock\n    b: Mock\n", {"FakeClock", "Mock"}, id="the field types of the class"),
    pytest.param("class FakeB:\n    a: FakeCardRepo\n", {"FakeCardRepo"}, id="a fake of unlit's own code is found"),
    pytest.param("class FakeB:\n    def edges(self) -> Edges:\n        x: int = 1\n", set(), id="a method's locals are no fields"),
    pytest.param("class Other:\n    a: FakeClock\n", set(), id="another class"),
])
def test_a_bundles_field_types_are_found(source, found):
    assert _field_types(ast.parse(source), "FakeB") == found
```

These reference `BUNDLES` and `_field_types`, which do not exist yet.

- [ ] **Step 3: Run the new tests to verify they fail**

Run:
```bash
timeout 300 uv run pytest -q tests/modules/projects/application/test_wired_edges.py tests/architecture/test_fakes_are_edges.py
```
Expected: errors on collection: `ModuleNotFoundError: No module named 'tests.fakes.edges'` (the conftest and the test file), and `NameError: name 'BUNDLES' is not defined` / `name '_field_types' is not defined` in the guard file.

- [ ] **Step 4: Give `FakeIdSource` its counting mode**

Replace the whole of `tests/fakes/fake_id_source.py` with:

```python
from collections.abc import Iterator
from itertools import count
from uuid import UUID


class FakeIdSource:
    """`IdSource`: given ids, `new` answers them in order and then raises `StopIteration`; given none, it answers
    `UUID(int=1)`, `UUID(int=2)`, and so on without end, each instance counting from 1 on its own."""

    def __init__(self, *ids: UUID) -> None:
        self._ids: Iterator[UUID] = iter(ids) if ids else (UUID(int=n) for n in count(1))

    def new(self) -> UUID:
        return next(self._ids)
```

- [ ] **Step 5: Make this process alive by default in `FakeProcesses`**

Replace the whole of `tests/fakes/fake_processes.py` with:

```python
import os
from collections.abc import Mapping


class FakeProcesses:
    """`Processes` of a machine named `host`: `alive` answers only for the pids in `alive` and raises `KeyError` for any
    other, so a probe nobody expected fails the test. Without `alive`, the only pid it knows is this process's, alive."""

    def __init__(self, host: str, alive: Mapping[int, bool] | None = None) -> None:
        self._host = host
        self._alive = dict(alive) if alive is not None else {os.getpid(): True}

    def host(self) -> str:
        return self._host

    def alive(self, pid: int) -> bool:
        return self._alive[pid]
```

- [ ] **Step 6: Create `tests/fakes/edges.py`**

Re-run `uv run xarch where tests/fakes/edges.py` first; it must say `kind: fake`. Then create the file:

```python
"""The real app over the edge fakes, with its files in one sandbox folder per test process."""
import os
import tempfile
from dataclasses import dataclass, fields
from datetime import UTC, datetime
from itertools import count
from pathlib import Path
from typing import Any
from unittest.mock import Mock

from tests.fakes.fake_clock import FakeClock
from tests.fakes.fake_command_runner import FakeCommandRunner
from tests.fakes.fake_detacher import FakeDetacher
from tests.fakes.fake_git import FakeGitPort
from tests.fakes.fake_id_source import FakeIdSource
from tests.fakes.fake_polls import FakePolls
from tests.fakes.fake_probe_runner import FakeProbeRunner
from tests.fakes.fake_process_launcher import FakeProcessLauncher
from tests.fakes.fake_processes import FakeProcesses
from tests.fakes.fake_sleeper import FakeSleeper
from unlit.bootstrap.app import App, build_app
from unlit.bootstrap.edges import Edges, real_edges
from unlit.bootstrap.settings import Settings
from unlit.modules.harness.application.ports.reexec import Reexec
from unlit.modules.workflow.application.ports.git import GitPort

SANDBOX: Path = Path(tempfile.mkdtemp(prefix="unlit-sandbox-")) / "now"
"""The one sandbox folder of this test process; `fresh_sandbox()` makes it, empty."""

DATA: Path = SANDBOX / "data"
"""The data folder the wired app's `data_dir` lives under."""

REPO: Path = SANDBOX / "repo"
"""A repository path inside the sandbox; nothing makes it."""

NOW = datetime(2026, 1, 1, tzinfo=UTC)
"""The time the default fake clock reads."""

HERE = "this-host"
"""The host name of the default `FakeProcesses`."""

_MOVED = count(1)


def fresh_sandbox() -> None:
    """Leave `SANDBOX` existing and empty: a `SANDBOX` left by an earlier test is moved aside whole, under a name never
    used before in this process."""
    if SANDBOX.exists():
        SANDBOX.rename(SANDBOX.with_name(f"{SANDBOX.name}-{next(_MOVED)}"))
    SANDBOX.mkdir()


@dataclass
class FakeEdges:
    """One object per edge of `Edges`, each an edge fake, the `git` port, or `Mock(spec=Reexec)`; a test may read and
    script them."""

    clock: FakeClock
    ids: FakeIdSource
    sleeper: FakeSleeper
    logs_polls: FakePolls
    watch_polls: FakePolls
    git: GitPort
    commands: FakeCommandRunner
    launcher: FakeProcessLauncher
    probes: FakeProbeRunner
    detacher: FakeDetacher
    processes: FakeProcesses
    reexec: Mock

    def edges(self) -> Edges:
        """The `Edges` whose every field is the very object of the same field of this bundle."""
        return Edges(**{field.name: getattr(self, field.name) for field in fields(Edges)})


def fake_edges(*, now: datetime = NOW, real_git: bool = False, **fakes: Any) -> FakeEdges:
    """A bundle of new edge fakes: `FakeClock(now)`, a counting `FakeIdSource()`, a `FakeSleeper` over the bundle's
    clock, two distinct `FakePolls()`, `FakeGitPort()`, `FakeCommandRunner()`, `FakeProcessLauncher()`,
    `FakeProbeRunner()`, `FakeDetacher()`, `FakeProcesses(HERE, {os.getpid(): True})` and `Mock(spec=Reexec)`.

    A keyword named like a field replaces that field's default; a given `clock` without a given `sleeper` gets a sleeper
    over it. `real_git=True` puts the production `git` adapter in `git`. A keyword that names no field, or `real_git=True`
    with `git=`, raises `TypeError`.
    """
    unknown = sorted(set(fakes) - {field.name for field in fields(FakeEdges)})
    if unknown:
        raise TypeError(f"fake_edges() has no field named {', '.join(unknown)}")
    if real_git and "git" in fakes:
        raise TypeError("fake_edges() got both real_git=True and git=")
    clock = fakes.get("clock") or FakeClock(now)
    defaults: dict[str, Any] = {
        "clock": clock,
        "ids": FakeIdSource(),
        "sleeper": FakeSleeper(clock),
        "logs_polls": FakePolls(),
        "watch_polls": FakePolls(),
        "git": real_edges(Settings(data_dir=DATA / "unlit", author=None)).git if real_git else FakeGitPort(),
        "commands": FakeCommandRunner(),
        "launcher": FakeProcessLauncher(),
        "probes": FakeProbeRunner(),
        "detacher": FakeDetacher(),
        "processes": FakeProcesses(HERE, {os.getpid(): True}),
        "reexec": Mock(spec=Reexec),
    }
    return FakeEdges(**(defaults | fakes))


def wired_app(fakes: FakeEdges | None = None, *, author: str | None = "alice") -> App:
    """The program as `build_app` wires it, over `fakes` (a new `fake_edges()` when none is given), with every file it
    writes, its SQLite included, under `DATA / "unlit"`."""
    return build_app(Settings(data_dir=DATA / "unlit", author=author), (fakes or fake_edges()).edges())
```

Notes:
- `**fakes: Any` (not `object`) keeps `FakeSleeper(clock)` and `FakeEdges(**...)` type-correct; the spec's `**fakes: object` is the same call shape.
- `fakes.get("clock") or FakeClock(now)` is safe: a `FakeClock` instance is always truthy.

- [ ] **Step 7: Teach the guard about the bundle**

In `tests/architecture/test_fakes_are_edges.py`:

(a) Directly after the closing `)` of `EDGES` (line 24), add:

```python

BUNDLES = ("FakeEdges",)
```

(b) Directly after `_top_level_fakes` (ends line 123), add:

```python


def _field_types(tree: ast.Module, name: str) -> set[str]:
    """The source text of every annotation of a field declared in the body of the top-level class `name`."""
    return {
        ast.unparse(statement.annotation)
        for node in tree.body
        if isinstance(node, ast.ClassDef) and node.name == name
        for statement in node.body
        if isinstance(statement, ast.AnnAssign)
    }
```

(c) Replace the two existing tests

```python
def test_every_fake_is_an_edge_or_is_listed_as_still_to_remove():
    assert fake_classes() == set(EDGES) | legacy()


def test_no_fake_is_listed_twice():
    listed = [name for names in (EDGES, *_LEGACY_TUPLES) for name in names]
    assert [name for name in listed if listed.count(name) > 1] == []
```

with

```python
def test_every_fake_is_an_edge_or_is_listed_as_still_to_remove():
    assert fake_classes() == set(EDGES) | legacy() | set(BUNDLES)


def test_no_fake_is_listed_twice():
    listed = [name for names in (EDGES, BUNDLES, *_LEGACY_TUPLES) for name in names]
    assert [name for name in listed if listed.count(name) > 1] == []
```

Also extend the module docstring's first sentence so it states the contract: replace `"""Guard: every \`Fake*\` class in \`tests/fakes/\` is an edge or is listed as still to remove, and an integration test` with `"""Guard: every \`Fake*\` class in \`tests/fakes/\` is an edge, a bundle of edges only, or is listed as still to remove, and an integration test` (the rest of the docstring unchanged).

- [ ] **Step 8: Run the new tests to verify they pass**

Run:
```bash
timeout 300 uv run pytest -q tests/modules/projects/application/ tests/architecture/test_fakes_are_edges.py
```
Expected: all pass, including every existing test of `tests/modules/projects/application/` (the autouse fixture is harmless to them). If `test_the_wired_app_stamps_with_the_fake_clock` sees an id other than `UUID(int=1)`, `build_app` drew an id while wiring: stop and report it, do not change `unlit/`.

Then prove the guard bites: temporarily change the `git: GitPort` line of `FakeEdges` to `git: FakeCardRepo`, run `timeout 120 uv run pytest -q tests/architecture/test_fakes_are_edges.py::test_the_edge_bundle_holds_only_edges`, expect FAIL naming `FakeCardRepo`, then restore `git: GitPort` and re-run: PASS.

- [ ] **Step 9: Run the gates**

Run:
```bash
timeout 900 uv run pytest -q
uv run ruff check
uv run xarch check --strict
```
Expected: all three green. `xarch` `dead-code` would report `FakeEdges is a fake that no test names`; `test_wired_edges.py` imports and names it, so it must not. If `ruff` reports import order or line length, run `uv run ruff check --fix` on the touched files and wrap any line over 140 characters by hand. If `xarch` reports anything else, fix the code, never `architecture/unlit/unlit.yaml`.

- [ ] **Step 10: Commit**

The workflow adds the `Plan-Hash` trailer on card branches; if you commit by hand, end the message with the `Plan-Hash: <hash>` trailer the docs commit of this plan carries (`git log -1 --format=%B -- docs/superpowers/plans/rc-08-tests-the-real-eb7bee0d.md`).

```bash
git add tests/fakes/edges.py tests/fakes/fake_id_source.py tests/fakes/fake_processes.py \
  tests/architecture/test_fakes_are_edges.py tests/modules/projects/application/conftest.py \
  tests/modules/projects/application/test_wired_edges.py
git commit -m "tests: the real app over fake edges, in a sandbox" -m "tests/fakes/edges.py gives a test the program as build_app wires it, over the ten edge fakes plus Mock(spec=Reexec) (fake_edges, FakeEdges, wired_app), with its files and SQLite in one sandbox folder per process that fresh_sandbox() empties before each test of projects' integration tier. FakeIdSource() with no ids counts from UUID(int=1); FakeProcesses(host) knows this process, alive.

The plan's sketch disagrees with the code, and the code wins:
- the projects result is Registered, not Initialized;
- created_at is a string, asserted as NOW.isoformat().

Guard change: tests/architecture/test_fakes_are_edges.py gains BUNDLES = (\"FakeEdges\",), which joins the equality of fake classes and the listed-twice check, and test_the_edge_bundle_holds_only_edges, which requires every field of a bundle to be typed by an edge fake, GitPort or Mock. No existing assertion is weakened."
```

---

## Self-review against the spec

0. **Dry run.** Every code block of this plan was applied to this branch while planning and then reverted: the new and existing tests of `tests/modules/projects/application/` and the guard file passed (112), the full `uv run pytest -q` passed (16016), `uv run ruff check` and `uv run xarch check --strict` were clean, and the guard failed on `git: FakeCardRepo` as Step 8 expects.

1. **Spec coverage.** §4.1 counting `FakeIdSource` → Step 4, tests `test_an_id_source_with_no_ids_counts`, `test_two_id_sources_count_each_from_one`, `test_an_id_source_given_ids_answers_them_then_stops`. §4.2 `FakeProcesses` default → Step 5, tests `test_this_process_is_alive_by_default`, `test_given_pids_are_the_only_pids`. §4.3 constants, `fresh_sandbox`, `FakeEdges` (twelve fields in `Edges` order, not frozen, `edges()` by identity), `fake_edges` (defaults, new objects per call, keyword replacement, sleeper over a given clock, unknown keyword `TypeError`, `real_git` via `real_edges(...).git`, `real_git`+`git` `TypeError`), `wired_app` → Step 6, tests 1, 7, 8, 9, 10, 11, 12 and `test_the_defaults_are_the_edge_fakes`, `test_two_bundles_share_no_fake`, `test_the_wired_app_runs_on_the_given_fakes`. §4.4 conftest → Step 1. §4.5 and §3.3 guard → Steps 2 and 7. §3.1, §3.2 → Step 1 asserts `Registered` and `created_at == NOW.isoformat()`; commit message in Step 10 names both. §5 error table → tests 9, 11, `test_an_id_source_given_ids_answers_them_then_stops`, `test_this_process_is_alive_by_default` (`KeyError`), the nested folder in `test_a_file_one_test_leaves_is_gone_in_the_next`; the last row is out of scope. §6 tests 1-13 → Steps 1-2. §7 out of scope → nothing in `unlit/` changes, no existing test moves. §8 handoff → file list, `xarch where` (Global Constraints, Step 6), `xarch check --strict` (Step 9), commit message (Step 10).
2. **Placeholder scan.** Every code step shows its full code; no TBD or "similar to".
3. **Type consistency.** `FakeEdges` field names match `Edges` (`unlit/bootstrap/edges.py`) and are used so in tests; `fake_edges`, `wired_app`, `fresh_sandbox`, `SANDBOX`, `DATA`, `REPO`, `NOW`, `HERE` are spelled identically in Steps 1, 6 and the conftest; `_field_types(tree, name)` and `BUNDLES` match between Steps 2 and 7.
4. **Review Focus.** Item 1 → the three sandbox tests; item 2 → `test_two_bundles_share_no_fake`, `test_the_defaults_are_the_edge_fakes`; item 3 → `test_a_sleep_moves_the_bundles_clock`; item 4 → `test_an_unknown_keyword_is_refused`, `test_real_git_is_the_real_adapter`; item 5 → `test_given_pids_are_the_only_pids`.
<!-- task-pipeline: validated -->
