# 3.1 runs: the isolation probe and the detacher — design spec

Card `3e091c7c`, plan key `bootstrap-untangle/harness-adapters`. Kind: refactor.

Parent design spec: `docs/superpowers/specs/2026-12-27-bootstrap-untangle-design.md` on the local branch
`docs/bootstrap-untangle-spec` (read it with `git show docs/bootstrap-untangle-spec:<path>`). Parent plan:
`docs/superpowers/plans/2026-12-27-bootstrap-untangle.md` on the same branch, section `harness-adapters` (lines
197-204) and "Rules that bind every task" (lines 66-79). Where this spec and the plan differ, the card is right.

## 1. Goal

`HarnessIsolationProbe` and `HarnessRunDetacher`, the two adapters of `runs` over the `harness` controller, live in
`unlit/modules/runs/adapters/`, unchanged, and each has a unit test in `tests/modules/runs/adapters/`.

## 2. Inherited constraints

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

## 3. Observable behaviour

### 3.1 The move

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

### 3.2 What the adapters do (pinned by the new tests, not changed)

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

## 4. Tests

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

### 4.1 `tests/modules/runs/adapters/test_harness_isolation_probe.py` (written first)

| Case | Result given | Asserted |
|---|---|---|
| resolved without a warning | `IsolationResolved(Isolation("bwrap", None))` | answer `("bwrap", None)`; asked `[ResolveIsolation("auto")]` |
| resolved with a warning | `IsolationResolved(Isolation("direct", "<text>"))` | answer `("direct", "<text>")`; asked `[ResolveIsolation(<requested>)]` |
| unavailable | `IsolationUnavailable("bwrap", "<detail>")` | raises runs' `IsolationUnavailableError`, `.mode == "bwrap"`, `.detail == "<detail>"`; asked `[ResolveIsolation(<requested>)]` |

### 4.2 `tests/modules/runs/adapters/test_harness_run_detacher.py` (written first)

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

### 4.3 Existing tests

No existing test is edited. The integration tests of `runs` and `tests/acceptance/` run both adapters through
`bootstrap/app.py` over the real `harness` controller and keep doing so; they are what proves the `app.py` import
change wires the same classes.

## 5. Error paths

The only error paths are the adapters' own, listed in 3.2 and each pinned by a row in section 4. The move adds none:
an import left pointing at `unlit.bootstrap.*` fails collection of the whole suite (`ModuleNotFoundError`), which the
gate catches.

## 6. Out of scope

- The two workflow adapters (`WorkflowControllerSteps`, `WorkflowSubtaskWalker`): sibling cards of story S3.
- `RunstoreRunRecords` and `RunstoreOutboxRecords` and the record-schema tests of parent §5.3: earlier cards.
- Parent §5.4 (the tests that reach the adapters through `bootstrap/`) and every other section of the parent spec.
- Any change to the two adapters' code, docstrings or names, to `harness`, or to `runs`' domain.
- `architecture/`, `tests/architecture/`, `ruff.toml`, `pyproject.toml`, `tests/recordings/`, `tests/fakes/`.

## 7. Size

About 160 new test lines plus 2 changed import lines; 97 moved lines are not counted (`git diff -M` shows them as
renames with 0 changes). Well under the 300-line limit and the 10-file limit (non-test files: the two moves and
`app.py`).

## 8. Notes for the planner

- Two tasks: (1) the isolation probe — its test, the move, the first `app.py` import; (2) the detacher — its test,
  the move, the second `app.py` import. Each leaves the three gates green on its own. Write the test first; it fails on
  `ModuleNotFoundError` for `unlit.modules.runs.adapters.<file>` until the `git mv`.
- Run `uv run xarch where unlit/modules/runs/adapters/<file>.py` and
  `uv run xarch where tests/modules/runs/adapters/test_<file>.py` before creating or moving each file.
- Verify per task with `uv run pytest -q tests/modules/runs/adapters/test_<file>.py`, `uv run ruff check` and
  `uv run xarch check --strict`; the full suite runs at the verify step.
