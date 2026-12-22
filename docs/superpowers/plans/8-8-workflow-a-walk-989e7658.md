STEP LIMIT: never run the whole suite or whole folders in implement or review; run only the named tests, ruff and xarch; the verify step runs the gate.

# 8.8 workflow: a walk carries the repository's ceilings: design

Card `989e7658`, Task 8.8 of the M08 re-cut plan. Parent design:
`docs/superpowers/specs/2026-12-16-m08-run-ergonomics-recut-design.md` on the branch `docs/m08-recut-spec`
(read it with `git show docs/m08-recut-spec:<path>`), section 8.2 ("The settings", lines 201-250; the profile's
keys lines 215-222; "read live" lines 241-245; "The project ceiling counts the run's own slots" lines 247-250) and
section 13, questions 7 (line 557) and 8 (line 558). Parent plan:
`docs/superpowers/plans/2026-12-16-m08-run-ergonomics-recut.md` on the same branch, "Global Constraints"
(lines 20-42) and "Task 8.8" (lines 989-1018).

## 0. Step limit (read first)

In EVERY step of this card (spec, plan, implement, review), never run the whole suite (no `uv run pytest -q -n 4`)
and never a whole folder such as `tests/` or `tests/modules/`. A step has a 30-minute limit, and the whole suite with
the run's temp folder on disk does not fit in it; steps of two earlier milestones were killed for this. Run only the
test files this card names (section 6), plus `uv run ruff check` and `uv run xarch check --strict`. The run's own
verify step runs the full gate after review. The reviewer does not run the suite either.

The plan written from this spec MUST open with this exact first line:

```
STEP LIMIT: never run the whole suite or whole folders in implement or review; run only the named tests, ruff and xarch; the verify step runs the gate.
```

Implement and review obey that line even where a methodology text says to run the project's whole suite.

## 1. What it delivers

Task 8.7 made `unlit.toml` accept `[resources]` with `agents_max`, `gates_max` and `gate_nice`
(`Profile.agents_max`, `Profile.gates_max`, `Profile.gate_nice`, each `int | None`). Nothing reads them yet. After
this card:

- a walk of a subtask claims its `agent` slots under the repository's `agents_max` and its `gate` slots under the
  repository's `gates_max`;
- a verification outside a walk (the merged base and the integrated branch, `SuiteVerdictService`) claims its
  `gate` slot under the `gates_max` of the worktree it verifies;
- a profile that cannot be read gives no project ceiling and one warning in the walk's summary.

The ceiling is the run's own (parent 8.2, lines 247-250; question 8): a step starts only while the machine-wide count
is under the machine-wide limit **and** the slots this process holds in the class are fewer than the project's
ceiling. The governor already implements that rule for a `ceiling` given with a claim
(`unlit/modules/resources/application/services/governor_service.py`, `_take` and `_in_process`, reason
`project ceiling`), and the runners already pass `RunnerSettings.agents_max` and `StepSettings.gates_max` as that
ceiling (`agent_runner.py`, `step_runner.py`). This card only fills those two values and the verdict's ceiling from the
profile. No wording changes: `slot_waiting_detail` already renders
`waiting for a gate slot: 1 running, limit 4 (project ceiling)`.

## 2. The port `ProjectCaps`

New file `unlit/modules/workflow/application/ports/project_caps.py`, a `Protocol` modelled on
`ports/step_slots.py`:

```python
class ProjectCaps(Protocol):
    def caps(self, folder: Path) -> tuple[StepCaps, str | None]: ...
```

`StepCaps` is the existing frozen dataclass of `unlit/modules/workflow/domain/slots.py` (Task 8.1). The port's
docstring states the contract of section 3. The port is named by `walk_service.py` and `suite_verdict_service.py` in
this card, which satisfies the `dead-code` guard. No port test file is created: no other port of `workflow`
(for example `step_slots`) has one.

## 3. The adapter `ProfileProjectCaps`: observable behavior

New file `unlit/modules/workflow/adapters/profile_project_caps.py`, class `ProfileProjectCaps(ProjectCaps)`. It wraps
the `profile` module's controller through a private `Protocol` `_Profile` with
`check(cmd: CheckProfile) -> CheckResult`, importing only `unlit.modules.profile.contract` (the pattern of
`unlit/modules/runs/adapters/profile_run_settings.py` and `workflow/adapters/resources_step_slots.py`).

`caps(folder)` asks the controller `check(CheckProfile(folder / "unlit.toml"))` and answers:

| Controller's answer | `caps(folder)` |
|---|---|
| `Checked(profile, found=False)` (no file) | `(StepCaps(), None)` |
| `Checked(profile, found=True)` | `(StepCaps(profile.agents_max, profile.gates_max, profile.gate_nice), None)` |
| `Invalid(problems)` | `(StepCaps(), "resources: <path> could not be read, no project ceiling applies: <reason>")`, `<reason>` the problems in order, each `<key>: <message>`, joined by `"; "` |
| `Unreadable(reason)` | `(StepCaps(), "resources: <path> could not be read, no project ceiling applies: <reason>")`, `<reason>` the answer's reason |

`<path>` is `folder / "unlit.toml"` printed as given. A found profile with no `[resources]` table therefore answers
`(StepCaps(), None)`, since all three fields default to `None`.

**Read once per folder and process.** The adapter keeps every answer (warning included) keyed by the `folder` it was
given; a second `caps` of the same folder returns the same tuple and asks the controller nothing. Two different
folders (for example a repository and one of its worktrees) are two reads. The folder is used as given: no
`resolve`, `absolute` or `cwd` (adapters may not use them). The profile is not recorded in the run (question 7), so a
resume in a new process reads what the file says then.

`caps` never raises for an unreadable or invalid profile; an error the controller itself raises propagates.

## 4. The two consumers

### 4.1 `WalkService`

- `__init__` gains the keyword `project_caps: ProjectCaps`.
- `_deps` calls `caps, warning = project_caps.caps(cmd.repo_dir)` once per walk; a warning is appended to the walk's
  `warnings` list (the list handed to `RunDeps`, so it ends up in the summary's warnings with the engine's own);
  `RunnerSettings(..., agents_max=caps.agents_max)` and
  `StepSettings(cmd.story_id, cmd.subtask, cmd.run, gates_max=caps.gates_max)`.
- Because the adapter caches the tuple, each walk of a repository whose profile cannot be read carries that warning
  once in its own summary.
- The `walk` docstring is updated to the new contract: the walk's agent launches claim under the repository profile's
  `agents_max` and its heavy steps under its `gates_max` (each `None`, no project ceiling, when not set); a profile
  that cannot be read caps nothing and adds one warning.

### 4.2 `SuiteVerdictService`

The card and plan name the method `verdict`; in the code it is `judge`. This card changes `judge`.

- `__init__` gains `project_caps: ProjectCaps` (third argument, after `slots`).
- `judge` passes `ceiling=project_caps.caps(worktree)[0].gates_max` to `holding("gate", ...)` instead of
  `ceiling=None`. The warning is dropped (the verdict has nowhere to carry it).
- The lookup happens only on the path that claims a slot: after the empty-suite early returns, so an empty suite
  still reads no profile and claims nothing. A `worktree` that is not an existing absolute folder still raises
  `ValueError` before any command runs.
- The `judge` docstring states that the `gate` slot is held at most `gates_max` of the worktree profile per process
  (no project ceiling when unset or unreadable).

### 4.3 Wiring

- `unlit/bootstrap/app.py`: `_workflow(...)` gains the profile controller (already built by `_profile` where
  `_workflow` is called), builds one `ProfileProjectCaps(profile)` and gives the same instance to `WalkService` and
  `SuiteVerdictService`. One instance per `App` gives "once per folder and process".
- `tests/modules/workflow/application/wired.py` builds `WalkService` (around line 282) and `SuiteVerdictService`
  (around line 297) by hand; both get `ProfileProjectCaps(w.app.profile)` (or the app's own instance if it is exposed),
  so they stay "as bootstrap/ builds it". Adding the adapter to `WorkflowPorts` is optional.

## 5. Error paths and edges

- No `unlit.toml`: no ceiling, no warning. Every existing walk and verify test writes no `unlit.toml`, so they are
  unchanged.
- An invalid or unreadable `unlit.toml`: no ceiling, one warning per walk, the walk continues. (A run normally
  refuses an invalid profile in its preflight; this path covers a file broken after the run started, read by a
  resume in a new process.)
- A project ceiling above the machine's limit: the machine's limit binds (the governor's rule; nothing to add).
- A slot held by another process (another `App`) counts against the machine-wide limit only, not against the project
  ceiling.

## 6. Tests

All three files are run on their own (section 0). Each test runs real code and fakes only the edges; the profile is
read by the real `profile` module from files the test writes into its sandbox, except in the adapter's unit table.

### 6.1 `tests/modules/workflow/adapters/test_profile_project_caps.py` (new, unit tier)

Unit tier because `xarch where` places the adapter's tests in `tests/modules/workflow/adapters/` and the adapter's
only collaborator is another module's controller, which is stubbed like `test_resources_step_slots.py` does (a
dataclass stub recording the `CheckProfile` commands it received and answering a canned `CheckResult`; not a
`Fake*` class). One parametrized table, `pytest.param(..., id=...)`:

| id | stub answers | expected |
|---|---|---|
| `no file` | `Checked(Profile(), False)` | `(StepCaps(), None)`; the stub received `[CheckProfile(folder / "unlit.toml")]` |
| `two gates` | `Checked(Profile(gates_max=2), True)` | `(StepCaps(gates_max=2), None)` |
| `an invalid file warns and caps nothing` | `Invalid((Problem("resources.gates_max", "<message>"),))` | `(StepCaps(), "resources: <folder>/unlit.toml could not be read, no project ceiling applies: resources.gates_max: <message>")` |
| `the file is read once` | `Checked(Profile(gates_max=2), True)`, `caps` called twice on one folder | both answers equal; the stub received exactly one command |

An `Unreadable` row (`an unreadable file warns and caps nothing`) is added too, since it is a separate branch.

**Fails first with:** `ModuleNotFoundError: No module named 'unlit.modules.workflow.adapters.profile_project_caps'`.

### 6.2 `tests/modules/workflow/application/test_walk_task.py` (application tier)

Application tier because the behavior is the walk's, through the real governor and the real profile module.

New test: `a repository with gates_max = 1 withholds a second suite of this process, naming the project ceiling`,
modelled on `test_a_pause_while_verify_waits_for_a_slot_parks_before_verify_and_the_resume_runs_it`:

- `stop = StopSignal()`; `w = tasking(governed=fixed(4, 4), sleeper=StoppingSleeper(stop),
  files={REPO / "unlit.toml": "[resources]\ngates_max = 1\n"})` (machine ceilings 4 agents and 4 gates; check that
  `wired` accepts `files` and writes them under the sandbox).
- One gate slot is held **by the walk's own process** before the walk: through `w.app` (its resources controller or
  `w.app.ports.workflow.slots.claim("gate", None)`), not through a second `wired_app`, whose holds would count as
  another process's.
- The stop is asked by the first sleep of the wait (the existing `StoppingSleeper`), so the walk parks before
  `verify` after one wait.
- Asserts: the summary is `("stopped", "verify", "stopped before verify")`; no command ran; the sleeps are `[5.0]`; the
  `verify` phase's recorded details (its `phase_upsert` events after the start, as the file's existing helpers read
  them) include `waiting for a gate slot: 1 running, limit 4 (project ceiling)`.

Without this card the claim is granted (1 running, limit 4, no ceiling) and the walk runs `verify`, so the test fails
on the summary.

### 6.3 `tests/modules/workflow/application/test_verify_suite.py` (application tier)

New test: `the worktree's gates_max is the ceiling of its verification`:

- `wired(commands=[(["pytest"], GREEN)], folders=[WT], governed=fixed(2, 4), files={WT / "unlit.toml":
  "[resources]\ngates_max = 1\n"}, sleeper=<a sleeper that releases the held slot on its first sleep>)`. The
  releasing sleeper is a small subclass of `FakeSleeper` like the file's `CountingSleeper`; it is not named `Fake*`.
- One gate slot is held by the same process (`w.app.ports.workflow.slots.claim("gate", None)`) before the suite.
- Asserts: the result is `SuiteVerified()`, the command ran once, and the sleeps are `[5.0]` (one wait for the
  project ceiling, then granted). Without this card the claim is granted at once and the sleeps are `[]`.

## 7. Out of scope

- `gate_nice` reaching the commands: Task 9.2a (sibling card). The adapter returns it in `StepCaps`; nothing uses it.
- Recording the caps in the run (question 7: read live).
- Any change to the governor, `slot_waiting_detail`, the profile module or its settings (Task 8.7, done).
- Validating the machine file or the profile when a command starts (parent 13, question 6).
- Slots for the checker's commands (question 12).
- `unlit status` showing the ceilings (Story 10).

## 8. Constraints inherited (plan "Global Constraints", lines 20-42)

- At most about 300 changed lines of code and tests; the card is green on its own.
- `uv run xarch where <path>` before creating each new file; the port is named by another app file in this card.
- No `#` comments in `unlit/` or `tests/` (tool directives stay). Docstrings state the contract only; every touched
  docstring is updated (`WalkService.walk`, `SuiteVerdictService.judge`, the new port and adapter).
- No new `Fake*` class; `architecture/unlit/unlit.yaml`, the guards and `tests/architecture/` are not edited.
- Nothing under `tests/scenario/`; no workflow digest change; `SCHEMA_VERSION` stays 1.
- Temporary files only through `tempfile`, `tmp_path` or the sandbox of `tests/fakes/edges.py`.
- No test renamed or removed, so no row of `docs/project/engine-test-map/` changes.
- No test asserts on the wall clock.
- Commit message: `feat(workflow): a walk claims under its repository's ceilings`.

---

# 8.8 workflow: a walk carries the repository's ceilings Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A walk's agent and gate claims, and a verification's gate claim, carry the project ceilings that the
repository's (or worktree's) `unlit.toml` `[resources]` table sets.

**Architecture:** A new workflow port `ProjectCaps` answers `(StepCaps, warning | None)` for a folder. Its adapter
`ProfileProjectCaps` asks the `profile` controller once per folder and keeps the answer. `WalkService._deps` puts
`agents_max` into `RunnerSettings` and `gates_max` into `StepSettings`; `SuiteVerdictService.judge` passes `gates_max`
as the `ceiling` of its `gate` claim. The governor already enforces a `ceiling` against this process's own holds.

**Tech Stack:** Python 3, pytest (+ xdist), ruff, xarch; the `profile`, `resources` and `workflow` modules of `unlit`.

**Spec:** `docs/superpowers/specs/8-8-workflow-a-walk-989e7658.md` (prepended above).

## Global Constraints

- STEP LIMIT: never run the whole suite (`uv run pytest -q -n 4`) or a whole folder (`tests/`, `tests/modules/`, ...).
  Run only the test files each task names, plus `uv run ruff check` and `uv run xarch check --strict`.
- At most about 300 changed lines of code and tests; the card is green on its own.
- `uv run xarch where <path>` before creating each new file (already checked: the port goes in
  `unlit/modules/workflow/application/ports/`, the adapter in `unlit/modules/workflow/adapters/`, its test in
  `tests/modules/workflow/adapters/`, unit tier).
- The adapter imports only `unlit.modules.profile.contract` from another module and never uses `resolve`,
  `absolute`, `cwd`, `expanduser`, `os.environ`.
- No `#` comments in `unlit/` or `tests/` (tool directives stay). Docstrings state the contract only; every touched
  docstring is updated (`WalkService.walk`, `SuiteVerdictService.judge`, `WorkflowPorts`, `walk_service` in
  `wired.py`, the new port and adapter).
- No new `Fake*` class; `architecture/unlit/unlit.yaml`, the guards and `tests/architecture/` are not edited.
- Nothing under `tests/scenario/`; no workflow digest change; `SCHEMA_VERSION` stays 1.
- Temporary files only through `tempfile`, `tmp_path` or the sandbox of `tests/fakes/edges.py` (the `files=` keyword
  of `wired`).
- No test renamed or removed, so no row of `docs/project/engine-test-map/` changes.
- No test asserts on the wall clock.
- Commit message of the walk task: `feat(workflow): a walk claims under its repository's ceilings`.
- Ruff line length is 140.

## Review Focus

1. A repository whose `unlit.toml` is invalid (for example `gates_max = "two"`): the walk must still run to `done`,
   with no ceiling, and its summary must carry exactly one `resources: ... could not be read ...` warning. Test:
   Task 2, `test_a_repository_whose_profile_cannot_be_read_walks_with_no_ceiling_and_one_warning`.
2. `agents_max` reaching the agent runner (the spec's tests only exercise `gates_max`): a repository with
   `agents_max = 1` and one agent slot held by this process must make the walk wait before `explore`, naming the
   project ceiling. Test: Task 2, `test_a_repository_with_agents_max_1_withholds_a_second_agent_of_this_process`.
3. A worktree whose `unlit.toml` is not valid TOML: its verification must still run, with no ceiling, and raise
   nothing. Test: Task 3, `test_a_worktree_whose_profile_cannot_be_read_is_verified_with_no_ceiling`.
4. Two problems in one invalid file: the warning lists both, in order, joined by `"; "`. Test: Task 1, row
   `two problems are joined in order`.
5. Two folders (a repository and its worktree) in one process are two reads, never one shared answer. Test: Task 1,
   `test_two_folders_are_two_reads`.

---

### Task 1: The port `ProjectCaps` and the adapter `ProfileProjectCaps`

**Files:**
- Create: `unlit/modules/workflow/application/ports/project_caps.py`
- Create: `unlit/modules/workflow/adapters/profile_project_caps.py`
- Test: `tests/modules/workflow/adapters/test_profile_project_caps.py` (new)

**Interfaces:**
- Consumes: `StepCaps` from `unlit/modules/workflow/domain/slots.py` (frozen dataclass, positional fields
  `agents_max`, `gates_max`, `gate_nice`, each `int | None = None`); `Checked`, `CheckProfile`, `CheckResult`,
  `Invalid`, `Unreadable`, `Problem`, `Profile` from `unlit.modules.profile.contract`.
- Produces: `ProjectCaps.caps(self, folder: Path) -> tuple[StepCaps, str | None]` (Protocol) and
  `ProfileProjectCaps(profile)` where `profile` has `check(cmd: CheckProfile) -> CheckResult`.

Note: the port has no test file of its own (like `step_slots.py`); it is named by `walk_service.py` and
`suite_verdict_service.py` in Tasks 2 and 3, which satisfies the `dead-code` guard. Until Task 2 the port is named
only by the adapter; if `uv run xarch check --strict` reports the port as dead code at the end of this task, that
report clears in Task 2 — note it and go on (do not edit a guard).

- [ ] **Step 1: Write the failing test**

Create `tests/modules/workflow/adapters/test_profile_project_caps.py`:

```python
from dataclasses import dataclass, field, replace
from pathlib import Path

import pytest

from unlit.modules.profile.contract import Checked, CheckProfile, CheckResult, Invalid, Problem, Profile, Unreadable
from unlit.modules.workflow.adapters.profile_project_caps import ProfileProjectCaps
from unlit.modules.workflow.domain.slots import StepCaps

FOLDER = Path("/w/repo")
PROFILE_FILE = FOLDER / "unlit.toml"
WARNING = f"resources: {PROFILE_FILE} could not be read, no project ceiling applies: "
OUT_OF_RANGE = Problem("resources.gates_max", "must be an integer from 1 to 64")
NOT_AN_INTEGER = Problem("resources.gate_nice", "must be an integer")
SILENT = Profile(
    version=1,
    base_branch=None,
    max_concurrent=4,
    isolation="auto",
    verify_commands=(),
    harness_timeout=None,
    harness_timeouts=(),
    specs_dir="docs/superpowers/specs",
    plans_dir="docs/superpowers/plans",
)
"""A profile as `profile` answers for a file that sets nothing: its own defaults."""


@dataclass
class StubProfile:
    """The profile controller's `check`: records each command it is given and answers `answer`."""

    answer: CheckResult
    received: list[CheckProfile] = field(default_factory=list)

    def check(self, cmd: CheckProfile) -> CheckResult:
        self.received.append(cmd)
        return self.answer


@pytest.mark.parametrize("answer, calls, expected", [
    pytest.param(Checked(SILENT, False), 1, (StepCaps(), None), id="no file"),
    pytest.param(Checked(replace(SILENT, gates_max=2), True), 1, (StepCaps(gates_max=2), None), id="two gates"),
    pytest.param(Checked(replace(SILENT, agents_max=3, gates_max=2, gate_nice=5), True), 1, (StepCaps(3, 2, 5), None),
                 id="all three keys"),
    pytest.param(Checked(SILENT, True), 1, (StepCaps(), None), id="a file with no resources table caps nothing"),
    pytest.param(Invalid((OUT_OF_RANGE,)), 1,
                 (StepCaps(), WARNING + "resources.gates_max: must be an integer from 1 to 64"),
                 id="an invalid file warns and caps nothing"),
    pytest.param(Invalid((OUT_OF_RANGE, NOT_AN_INTEGER)), 1,
                 (StepCaps(), WARNING + "resources.gates_max: must be an integer from 1 to 64; resources.gate_nice: must be an integer"),
                 id="two problems are joined in order"),
    pytest.param(Unreadable("Expected ']' at the end of a table declaration (at line 1, column 11)"), 1,
                 (StepCaps(), WARNING + "Expected ']' at the end of a table declaration (at line 1, column 11)"),
                 id="an unreadable file warns and caps nothing"),
    pytest.param(Checked(replace(SILENT, gates_max=2), True), 2, (StepCaps(gates_max=2), None),
                 id="the file is read once"),
    pytest.param(Invalid((OUT_OF_RANGE,)), 2,
                 (StepCaps(), WARNING + "resources.gates_max: must be an integer from 1 to 64"),
                 id="a warning is kept with its answer"),
])
def test_caps(answer, calls, expected):
    stub = StubProfile(answer)
    caps = ProfileProjectCaps(stub)

    answers = [caps.caps(FOLDER) for _ in range(calls)]

    assert (answers, stub.received) == ([expected] * calls, [CheckProfile(PROFILE_FILE)])


def test_two_folders_are_two_reads():
    stub = StubProfile(Checked(replace(SILENT, gates_max=2), True))
    caps = ProfileProjectCaps(stub)

    caps.caps(FOLDER)
    caps.caps(FOLDER / "wt")

    assert stub.received == [CheckProfile(PROFILE_FILE), CheckProfile(FOLDER / "wt" / "unlit.toml")]


def test_an_error_the_controller_raises_propagates():
    class Raising:
        def check(self, cmd: CheckProfile) -> CheckResult:
            raise RuntimeError("the profile module broke")

    with pytest.raises(RuntimeError, match="the profile module broke"):
        ProfileProjectCaps(Raising()).caps(FOLDER)
```

- [ ] **Step 2: Run test to verify it fails**

Run: `timeout 300 uv run pytest -q tests/modules/workflow/adapters/test_profile_project_caps.py`
Expected: collection error `ModuleNotFoundError: No module named 'unlit.modules.workflow.adapters.profile_project_caps'`.

- [ ] **Step 3: Write the port**

Create `unlit/modules/workflow/application/ports/project_caps.py`:

```python
from pathlib import Path
from typing import Protocol

from unlit.modules.workflow.domain.slots import StepCaps


class ProjectCaps(Protocol):
    """Where a folder's project ceilings come from: the `[resources]` table of the `unlit.toml` at its root."""

    def caps(self, folder: Path) -> tuple[StepCaps, str | None]:
        """The ceilings and nice that `<folder>/unlit.toml` sets, and a warning, `None` when there is none.

        No file, or a file with no `[resources]` table, answers `StepCaps()` and no warning. A file that cannot be read
        or is invalid answers `StepCaps()` (no project ceiling) and one warning naming the file and the reason; it
        never raises for that. The answer for a folder, warning included, is read once per folder and process: a
        second call with the same `folder` answers the same tuple without reading the file again, and two different
        folders are two reads. `folder` is used as given."""
        ...
```

- [ ] **Step 4: Write the adapter**

Create `unlit/modules/workflow/adapters/profile_project_caps.py`:

```python
from pathlib import Path
from typing import Protocol

from unlit.modules.profile.contract import Checked, CheckProfile, CheckResult, Invalid
from unlit.modules.workflow.application.ports.project_caps import ProjectCaps
from unlit.modules.workflow.domain.slots import StepCaps


class _Profile(Protocol):
    def check(self, cmd: CheckProfile) -> CheckResult: ...


class ProfileProjectCaps(ProjectCaps):
    """A folder's project ceilings, asked of the `profile` module's controller and kept per folder for this instance."""

    def __init__(self, profile: _Profile) -> None:
        self._profile = profile
        self._answers: dict[Path, tuple[StepCaps, str | None]] = {}

    def caps(self, folder: Path) -> tuple[StepCaps, str | None]:
        """Ask `check(CheckProfile(folder / "unlit.toml"))` the first time `folder` is given, and answer the same tuple
        for it every later time without asking. A found profile answers its `agents_max`, `gates_max` and
        `gate_nice` and no warning; a missing file `StepCaps()` and no warning; an `Invalid` or `Unreadable` answer
        `StepCaps()` and the warning `resources: <path> could not be read, no project ceiling applies: <reason>`, the
        reason being the `Unreadable` reason, or each problem as `<key>: <message>` in order joined by `"; "`. An error
        the controller raises propagates and nothing is kept."""
        if folder not in self._answers:
            self._answers[folder] = self._read(folder / "unlit.toml")
        return self._answers[folder]

    def _read(self, path: Path) -> tuple[StepCaps, str | None]:
        answer = self._profile.check(CheckProfile(path))
        if isinstance(answer, Checked):
            if not answer.found:
                return StepCaps(), None
            profile = answer.profile
            return StepCaps(profile.agents_max, profile.gates_max, profile.gate_nice), None
        if isinstance(answer, Invalid):
            reason = "; ".join(f"{problem.key}: {problem.message}" for problem in answer.problems)
        else:
            reason = answer.reason
        return StepCaps(), f"resources: {path} could not be read, no project ceiling applies: {reason}"
```

- [ ] **Step 5: Run the test to verify it passes**

Run: `timeout 300 uv run pytest -q tests/modules/workflow/adapters/test_profile_project_caps.py`
Expected: 11 passed.

- [ ] **Step 6: Lint and architecture**

Run: `uv run ruff check && uv run xarch check --strict`
Expected: both clean (a `dead-code` report naming only `project_caps.py` clears in Task 2; see the note above).

- [ ] **Step 7: Commit**

```bash
git add unlit/modules/workflow/application/ports/project_caps.py unlit/modules/workflow/adapters/profile_project_caps.py tests/modules/workflow/adapters/test_profile_project_caps.py
git commit -m "feat(workflow): a repository's profile answers its project ceilings"
```

---

### Task 2: A walk claims under its repository's ceilings

**Files:**
- Modify: `unlit/modules/workflow/application/services/walk_service.py` (imports; `__init__` lines 49-70; the `walk`
  docstring lines 73-98; `_deps` lines 196-224)
- Modify: `unlit/bootstrap/ports.py` (`WorkflowPorts`, lines 141-158; imports near line 61)
- Modify: `unlit/bootstrap/app.py` (imports near line 198; the `_workflow(...)` call lines 271-273; `_workflow`
  lines 639-713)
- Modify: `tests/modules/workflow/application/wired.py` (`walk_service`, lines 251-285)
- Test: `tests/modules/workflow/application/test_walk_task.py`

**Interfaces:**
- Consumes: `ProjectCaps.caps(folder: Path) -> tuple[StepCaps, str | None]` and `ProfileProjectCaps(profile)` from
  Task 1; `RunnerSettings(..., agents_max: int | None = None)` (`unlit/modules/workflow/domain/dispatch.py:83`);
  `StepSettings(story_id, subtask, run, gates_max: int | None = None)` (`unlit/modules/workflow/domain/step_run.py:29`).
- Produces: `WalkService(..., project_caps: ProjectCaps)` (keyword); `WorkflowPorts.caps: ProjectCaps`, the one
  `ProfileProjectCaps` instance of an `App` (Task 3 hands the same instance to `SuiteVerdictService`).

Background: `RunDeps.warnings` is the list `walk` creates; `PygentsEngine` copies it into the summary
(`unlit/modules/workflow/adapters/pygents_engine.py:133`), so a warning appended in `_deps` reaches
`summary.warnings` after any resume warning `_worktree_kept` added. `slot_waiting_detail` renders
`waiting for a gate slot: 1 running, limit 4 (project ceiling)` when the governor withholds for the ceiling
(`unlit/modules/resources/application/services/governor_service.py:120-130`: `running` is the machine-wide count,
`limit` the machine's limit). A stop during an agent's slot wait raises `SlotWaitInterrupted`, a
`LimitWaitInterrupted`, which the engine turns into a park before that phase, as for a usage-limit wait.

- [ ] **Step 1: Write the failing tests**

In `tests/modules/workflow/application/test_walk_task.py`, after
`test_a_pause_while_verify_waits_for_a_slot_parks_before_verify_and_the_resume_runs_it` (ends near line 241), add:

```python
def details(w: Wired, phase: str) -> list[str | None]:
    """The `detail` of every `phase_upsert` event of the phase `phase` in the run, in order."""
    return [row.payload.get("detail") for row in events_after(w, 0) if row.kind == "phase_upsert" and row.payload["name"] == phase]


def test_a_repository_with_gates_max_1_withholds_a_second_suite_of_this_process_naming_the_project_ceiling():
    stop = StopSignal()
    w = tasking(governed=fixed(4, 4), sleeper=StoppingSleeper(stop), files={REPO / "unlit.toml": "[resources]\ngates_max = 1\n"})
    slots = w.app.ports.workflow.slots
    hold = slots.claim("gate", None).hold
    assert hold is not None

    result, _ = walk(w, stop=stop)

    slots.release(hold)
    found = summary(result)
    assert (found.status, found.before_phase, found.detail) == ("stopped", "verify", "stopped before verify")
    assert (w.fakes.commands.calls, w.fakes.sleeper.sleeps) == ([], [5.0])
    assert "waiting for a gate slot: 1 running, limit 4 (project ceiling)" in details(w, "verify")


def test_a_repository_with_agents_max_1_withholds_a_second_agent_of_this_process():
    stop = StopSignal()
    w = tasking(governed=fixed(4, 4), sleeper=StoppingSleeper(stop), files={REPO / "unlit.toml": "[resources]\nagents_max = 1\n"})
    slots = w.app.ports.workflow.slots
    hold = slots.claim("agent", None).hold
    assert hold is not None

    result, _ = walk(w, stop=stop)

    slots.release(hold)
    found = summary(result)
    assert (found.status, found.before_phase, found.detail) == ("stopped", "explore", "stopped before explore")
    assert (roles(w), w.fakes.sleeper.sleeps) == ([], [5.0])
    assert "waiting for a agent slot: 1 running, limit 4 (project ceiling)" in details(w, "explore")


def test_a_repository_whose_profile_cannot_be_read_walks_with_no_ceiling_and_one_warning():
    w = tasking(files={REPO / "unlit.toml": '[resources]\ngates_max = "two"\n'})

    result, _ = walk(w)

    found = summary(result)
    assert found.status == "done"
    assert [warning for warning in found.warnings if warning.startswith("resources: ")] == [
        f"resources: {REPO / 'unlit.toml'} could not be read, no project ceiling applies: "
        "resources.gates_max: must be an integer from 1 to 64"
    ]
```

`REPO`, `Wired`, `StopSignal`, `fixed`, `StoppingSleeper`, `tasking`, `walk`, `summary`, `roles` and `events_after`
are already imported or defined in this file; add nothing to the imports.

- [ ] **Step 2: Run the tests to verify they fail**

Run: `timeout 600 uv run pytest -q tests/modules/workflow/application/test_walk_task.py -k "gates_max_1 or agents_max_1 or cannot_be_read"`
Expected: 3 failed. The gate test fails on the summary (the walk ran `verify` and ended `done`, since without a
ceiling the claim is granted: 1 running, limit 4); the agent test likewise ends past `explore`; the warning test finds
`[]` warnings.

- [ ] **Step 3: Give `WalkService` the port**

In `unlit/modules/workflow/application/services/walk_service.py`:

Add the import, in the sorted block after `from unlit.modules.workflow.application.ports.files import Files`:

```python
from unlit.modules.workflow.application.ports.project_caps import ProjectCaps
```

Replace `__init__` with:

```python
    def __init__(
        self,
        *,
        engine: SubtaskEngine,
        workflows: DeclaredWorkflowsService,
        worktree: WorktreeService,
        files: Files,
        repo_docs: RepoDocReader,
        agent_runner: Callable[[RunnerSettings, StopSignal], AgentRunnerService],
        checkpoints: Callable[[RunPlace], CheckpointService],
        steps: Callable[[StepSettings, StopSignal | None], StepRunnerService],
        clock: Clock,
        project_caps: ProjectCaps,
    ) -> None:
        self._engine = engine
        self._workflows = workflows
        self._worktree = worktree
        self._files = files
        self._repo_docs = repo_docs
        self._agent_runner = agent_runner
        self._checkpoints = checkpoints
        self._steps = steps
        self._clock = clock
        self._project_caps = project_caps
```

Replace `_deps` with:

```python
    def _deps(self, cmd: WalkSubtask, workflow: Workflow, warnings: list[str], adopt: Adoption | None) -> RunDeps:
        agents = cmd.agents
        caps, warning = self._project_caps.caps(cmd.repo_dir)
        if warning is not None:
            warnings.append(warning)
        settings = RunnerSettings(
            story_id=cmd.story_id,
            card_id=cmd.subtask.card_id,
            run_folder=cmd.run.folder,
            launcher_mode=agents.launcher_mode,
            harness_map=agents.harness_map,
            harness_timeout=agents.harness_timeout,
            harness_timeouts=agents.harness_timeouts,
            max_limit_wait_hours=agents.max_limit_wait_hours,
            agents_max=caps.agents_max,
        )
        runner = self._agent_runner(settings, cmd.stop if cmd.stop is not None else StopSignal())
        return RunDeps(
            workflow,
            None,
            cmd.story_id,
            cmd.subtask,
            runner,
            self._clock.now,
            stop=cmd.stop,
            warnings=warnings,
            adopt=adopt,
            checkpoints=self._checkpoints(cmd.run),
            steps=self._steps(StepSettings(cmd.story_id, cmd.subtask, cmd.run, gates_max=caps.gates_max), cmd.stop),
            render=render_prompt,
            turn_allowance=turn_allowance(settings),
            cut_ref=partial(self._worktree.cut_ref, str(cmd.repo_dir)),
        )
```

In the `walk` docstring, replace the sentence

```
`harness_timeout`, else the default. The walk's step runner is given `cmd.stop`, so a stop ends a heavy step's
        wait for a `gate` slot and the walk parks before that step; with no stop that wait is never ended by one. The
        saved agent's name is freed before the walk. The summary's
```

with

```
`harness_timeout`, else the default. The walk's step runner is given `cmd.stop`, so a stop ends a heavy step's
        wait for a `gate` slot and the walk parks before that step; with no stop that wait is never ended by one. The
        walk's agent launches claim their `agent` slots with at most the `agents_max` of the profile of `cmd.repo_dir`
        held by this process, and its heavy steps their `gate` slots with at most its `gates_max`; one not set is no
        project ceiling. The profile is read once per repository and process; one that cannot be read caps nothing
        and adds one warning, after any resume warning. The saved agent's name is freed before the walk. The summary's
```

(Keep the surrounding text exactly as it is; only this passage changes.)

- [ ] **Step 4: Expose the adapter on `WorkflowPorts`**

In `unlit/bootstrap/ports.py`, add this import right after
`from unlit.modules.workflow.application.ports.files import Files` (alphabetical order):

```python
from unlit.modules.workflow.application.ports.project_caps import ProjectCaps
```

Replace the `WorkflowPorts` docstring and add the field `caps` last:

```python
class WorkflowPorts:
    """The adapters the workflow module's services run on, one object each: the very objects they hold. `journal` is
    the one object that serves as the phase, step and checkpoint journal and as `Notices`; `slots` claims and releases
    a step's governor slot through the app's resources controller; `caps` answers a folder's project ceilings from its
    profile, through the app's profile controller, each folder read once for the app."""

    files: Files
    lock: RepositoryLock
    journal: RunstoreJournal
    recorded: RecordedRuns
    roles: RoleFiles
    dispatch_files: DispatchFiles
    launcher: AgentLauncher
    logs: SuiteLogs
    board: BoardPort
    repo_docs: RepoDocReader
    scratch: Scratch
    engine: SubtaskEngine
    slots: StepSlots
    caps: ProjectCaps
```

- [ ] **Step 5: Wire it in `bootstrap/app.py`**

Add this import in the block of `unlit.modules.workflow.adapters.*` imports, between the
`packaged_role_files` import and the `pygents_engine` import (alphabetical order):

```python
from unlit.modules.workflow.adapters.profile_project_caps import ProfileProjectCaps
```

(`uv run ruff check --fix` sorts it if the place is off.)

Change the call in `build_app`:

```python
    workflow_ports, workflow = _workflow(
        files=files, edges=edges, harness=harness, runstore=runstore, board=workflow_board, resources=resources,
        profile=profile,
    )
```

Change `_workflow`'s signature and `WorkflowPorts(...)`:

```python
def _workflow(
    *,
    files: LocalFiles,
    edges: Edges,
    harness: HarnessController,
    runstore: RunstoreController,
    board: BoardModuleBoard,
    resources: ResourcesController,
    profile: ProfileController,
) -> tuple[WorkflowPorts, WorkflowController]:
    clock = edges.clock
    git = edges.git
    ports = WorkflowPorts(
        files=DiskFiles(files),
        lock=HarnessRepositoryLock(harness),
        journal=RunstoreJournal(runstore),
        recorded=RunstoreRecordedRuns(runstore),
        roles=PackagedRoleFiles(files),
        dispatch_files=LocalDispatchFiles(files),
        launcher=HarnessLauncher(harness),
        logs=LocalSuiteLogs(files),
        board=board,
        repo_docs=LocalRepoDocReader(files),
        scratch=TempScratch(),
        engine=PygentsEngine(),
        slots=ResourcesStepSlots(resources),
        caps=ProfileProjectCaps(profile),
    )
```

And the `WalkService(...)` construction:

```python
    walk = WalkService(
        engine=ports.engine,
        workflows=declared,
        worktree=worktree,
        files=ports.files,
        repo_docs=ports.repo_docs,
        agent_runner=agent_runner,
        checkpoints=checkpoints,
        steps=steps,
        clock=clock,
        project_caps=ports.caps,
    )
```

- [ ] **Step 6: Wire it in the test's `walk_service`**

In `tests/modules/workflow/application/wired.py`, `walk_service(w)`: replace the docstring's last sentence and the
returned construction:

```python
def walk_service(w: Wired) -> WalkService:
    """The walk service as `bootstrap/` builds it, over `w`'s workflow ports, its edge fakes and `declared_parts(w)`:
    it walks a subtask in a run held by `running(w)` as `w.workflow` does, but raises what the controller turns into
    results. Its agent and step runners are given no cancellation check, so a walk it runs is never cancelled;
    its agent runners and its step runners hold their slots through one `SlotWaitService` over `w`'s slots port,
    journal and sleeper, and its step runners are given the walk's stop. It reads the project ceilings through `w`'s
    own caps port, the instance `w.workflow` reads them through."""
```

and

```python
    return WalkService(
        engine=ports.engine, workflows=parts.service, worktree=parts.worktree, files=ports.files,
        repo_docs=ports.repo_docs, agent_runner=agent_runner, checkpoints=checkpoints, steps=steps, clock=fakes.clock,
        project_caps=ports.caps,
    )
```

- [ ] **Step 7: Run the tests to verify they pass**

Run: `timeout 900 uv run pytest -q tests/modules/workflow/application/test_walk_task.py`
Expected: all passed, the three new tests included.

Run: `timeout 900 uv run pytest -q tests/modules/workflow/application/services/test_walk_service.py tests/modules/workflow/application/test_wired.py tests/modules/workflow/adapters/test_profile_project_caps.py`
Expected: all passed (these build `WalkService` through `walk_service(w)` or the app).

- [ ] **Step 8: Lint and architecture**

Run: `uv run ruff check && uv run xarch check --strict`
Expected: both clean.

- [ ] **Step 9: Commit**

```bash
git add unlit/modules/workflow/application/services/walk_service.py unlit/bootstrap/ports.py unlit/bootstrap/app.py tests/modules/workflow/application/wired.py tests/modules/workflow/application/test_walk_task.py
git commit -m "feat(workflow): a walk claims under its repository's ceilings"
```

---

### Task 3: A verification claims under its worktree's `gates_max`

**Files:**
- Modify: `unlit/modules/workflow/application/services/suite_verdict_service.py` (whole file shown below)
- Modify: `unlit/bootstrap/app.py` (the `suite=SuiteVerdictService(verify, slot_wait)` line, near line 721)
- Modify: `tests/modules/workflow/application/wired.py` (`no_wait_controller`, near line 297)
- Test: `tests/modules/workflow/application/test_verify_suite.py`

**Interfaces:**
- Consumes: `ProjectCaps` from Task 1; `WorkflowPorts.caps` from Task 2; `SlotWaitService.holding(kind, seat, *,
  ceiling, stop, waiting)` (unchanged).
- Produces: `SuiteVerdictService(verify: VerifyService, slots: SlotWaitService, project_caps: ProjectCaps)`.

- [ ] **Step 1: Write the failing tests**

In `tests/modules/workflow/application/test_verify_suite.py`, add this import as the first standard-library import,
before `from pathlib import Path`:

```python
from collections.abc import Callable
```

After `test_a_broken_machine_file_refuses_the_suite` (end of file), add:

```python
class ReleasingSleeper(FakeSleeper):
    """A sleeper that calls `release` on its first sleep only; the test sets `release` once `wired` has built the app."""

    def __init__(self) -> None:
        super().__init__()
        self.release: Callable[[], None] = lambda: None

    def sleep(self, seconds: float) -> None:
        super().sleep(seconds)
        release, self.release = self.release, lambda: None
        release()


def test_the_worktree_s_gates_max_is_the_ceiling_of_its_verification():
    sleeper = ReleasingSleeper()
    w = wired(commands=[(["pytest"], GREEN)], folders=[WT], governed=fixed(2, 4), sleeper=sleeper,
              files={WT / "unlit.toml": "[resources]\ngates_max = 1\n"})
    slots = w.app.ports.workflow.slots
    hold = slots.claim("gate", None).hold
    assert hold is not None
    sleeper.release = lambda: slots.release(hold)

    result = w.workflow.verify_suite(VerifySuite(WT, ("pytest",), False))

    assert (result, ran(w), sleeper.sleeps) == (SuiteVerified(), [(["pytest"], CWD)], [5.0])


def test_a_worktree_whose_profile_cannot_be_read_is_verified_with_no_ceiling():
    w = wired(commands=[(["pytest"], GREEN)], folders=[WT], governed=fixed(2, 4), files={WT / "unlit.toml": "[resources\n"})
    slots = w.app.ports.workflow.slots
    hold = slots.claim("gate", None).hold
    assert hold is not None

    result = w.workflow.verify_suite(VerifySuite(WT, ("pytest",), False))

    slots.release(hold)
    assert (result, ran(w), w.fakes.sleeper.sleeps) == (SuiteVerified(), [(["pytest"], CWD)], [])
```

`FakeSleeper`, `wired`, `WT`, `GREEN`, `CWD`, `fixed`, `ran`, `SuiteVerified` and `VerifySuite` are already imported
or defined in this file.

- [ ] **Step 2: Run the tests to verify they fail**

Run: `timeout 600 uv run pytest -q tests/modules/workflow/application/test_verify_suite.py -k "gates_max_is_the_ceiling or cannot_be_read"`
Expected: `test_the_worktree_s_gates_max_is_the_ceiling_of_its_verification` FAILS — the sleeps are `[]` (the claim is
granted at once, no ceiling) instead of `[5.0]`. `test_a_worktree_whose_profile_cannot_be_read_is_verified_with_no_ceiling`
passes already (it pins that the profile read added next keeps an unreadable file harmless).

- [ ] **Step 3: Give `SuiteVerdictService` the port**

Replace the content of `unlit/modules/workflow/application/services/suite_verdict_service.py` with:

```python
from pathlib import Path

from unlit.modules.workflow.application.logic.gates import verification_gate, verification_passed_gate
from unlit.modules.workflow.application.ports.project_caps import ProjectCaps
from unlit.modules.workflow.application.services.slot_wait import SlotWaitService
from unlit.modules.workflow.application.services.verify import VerifyService
from unlit.modules.workflow.contract import SuiteFailed, SuiteMissing, SuiteVerified
from unlit.modules.workflow.domain.slots import Seat


class SuiteVerdictService:
    """Judges a verification suite in a worktree, running it only while it holds one governor slot of class `gate`."""

    def __init__(self, verify: VerifyService, slots: SlotWaitService, project_caps: ProjectCaps) -> None:
        self._verify = verify
        self._slots = slots
        self._project_caps = project_caps

    def judge(
        self, worktree: Path, commands: tuple[str, ...], allow_no_verification: bool
    ) -> SuiteVerified | SuiteMissing | SuiteFailed:
        """The suite's verdict.

        An empty suite is judged by the verification gate, with the caller-provided wording, before anything runs and
        with no slot claimed and no profile read: `SuiteMissing` with the gate's detail unless `allow_no_verification`,
        else `SuiteVerified`. Otherwise the suite runs only while one `gate` slot is held, this process holding at most
        the `gates_max` of the profile of `worktree` (no project ceiling when it sets none or cannot be read; the
        profile is read once per worktree and process): while the slots are full it claims again every `SLOT_POLL`
        seconds, never asking a stop and recording nothing for the wait; the slot is given back when the suite ends,
        by an error too, before the verdict is computed. The commands run in `worktree` in order, stopping at the
        first that fails: `SuiteVerified` when all pass, else `SuiteFailed` with the suite's detail. A `worktree` that
        is not an existing absolute folder, or malformed commands, raise `ValueError` before any command runs; a
        command that cannot start raises `VerifyError`. A claim the governor cannot decide raises `SlotsRefused`, with
        nothing run and no slot held.
        """
        missing = verification_gate(list(commands), bool(allow_no_verification), True)
        if missing is not None:
            return SuiteMissing(missing["detail"])
        if not commands:
            return SuiteVerified()
        caps, _ = self._project_caps.caps(worktree)
        with self._slots.holding(
            "gate",
            Seat(phase=None, card_id=None, story_id=None),
            ceiling=caps.gates_max,
            stop=None,
            waiting=lambda detail: None,
        ):
            suite = self._verify.run_suite(list(commands), worktree)
        verdict = verification_passed_gate(suite)
        if verdict is None:
            return SuiteVerified()
        return SuiteFailed(verdict["detail"])
```

- [ ] **Step 4: Wire it in `bootstrap/app.py`**

In `_workflow`, change

```python
        suite=SuiteVerdictService(verify, slot_wait),
```

to

```python
        suite=SuiteVerdictService(verify, slot_wait, ports.caps),
```

- [ ] **Step 5: Wire it in the test's `no_wait_controller`**

In `tests/modules/workflow/application/wired.py`, `no_wait_controller`, change

```python
        suite=SuiteVerdictService(
            parts.verify, SlotWaitService(w.app.ports.workflow.slots, w.app.ports.workflow.journal, w.fakes.sleeper)
        ),
```

to

```python
        suite=SuiteVerdictService(
            parts.verify, SlotWaitService(w.app.ports.workflow.slots, w.app.ports.workflow.journal, w.fakes.sleeper),
            w.app.ports.workflow.caps,
        ),
```

- [ ] **Step 6: Run the tests to verify they pass**

Run: `timeout 900 uv run pytest -q tests/modules/workflow/application/test_verify_suite.py tests/modules/workflow/application/test_wired.py`
Expected: all passed, both new tests included; the existing rows (an empty suite takes no slot, a missing or relative
worktree is refused, the governed rows) are unchanged.

- [ ] **Step 7: Lint and architecture**

Run: `uv run ruff check && uv run xarch check --strict`
Expected: both clean.

- [ ] **Step 8: Commit**

```bash
git add unlit/modules/workflow/application/services/suite_verdict_service.py unlit/bootstrap/app.py tests/modules/workflow/application/wired.py tests/modules/workflow/application/test_verify_suite.py
git commit -m "feat(workflow): a verification claims under its worktree's gates_max"
```

---

## Self-review

- **Spec coverage.** §2 port → Task 1 Step 3. §3 adapter table (no file, found, `Invalid`, `Unreadable`, no
  `[resources]`), read once per folder, two folders two reads, folder as given, controller errors propagate → Task 1
  Steps 1 and 4. §4.1 `WalkService` (`project_caps` keyword, `_deps` once per walk, warning appended to the walk's
  list, `agents_max`/`gates_max`, docstring) → Task 2 Step 3. §4.2 `SuiteVerdictService` (third argument, `ceiling`
  from `gates_max`, warning dropped, lookup after the empty-suite returns, docstring) → Task 3 Step 3. §4.3 wiring
  (one instance per `App`, same instance to both services, `wired.py` both constructions) → Task 2 Steps 4-6 and
  Task 3 Steps 4-5; the adapter is added to `WorkflowPorts` as `caps` (the spec's optional choice), so the tests use
  the app's own instance. §5 edges: no file (existing tests unchanged, adapter row `no file`); invalid file (walk and
  verify tests, adapter rows); ceiling above the machine limit and slots of another `App` are the governor's rule,
  untouched. §6.1/6.2/6.3 tests → Tasks 1, 2, 3 with the spec's names (the walk test's name made a Python identifier).
  §7 out of scope: `gate_nice` is returned but unused; nothing recorded in the run; governor and profile unchanged.
  §8 constraints → Global Constraints.
- **Placeholder scan.** No TBD/TODO; every code step shows its code.
- **Type consistency.** `ProjectCaps.caps(folder: Path) -> tuple[StepCaps, str | None]`, `ProfileProjectCaps(profile)`,
  `WalkService(..., project_caps=...)`, `SuiteVerdictService(verify, slots, project_caps)`, `WorkflowPorts.caps` are
  used with the same names in every task.
- **Review Focus.** Five lines, each with its test in the owning task.
<!-- task-pipeline: validated -->
