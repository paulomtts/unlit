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
