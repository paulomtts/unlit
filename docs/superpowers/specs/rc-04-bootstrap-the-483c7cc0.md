# RC.04 bootstrap: the edges are an argument of `build_app`: design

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
