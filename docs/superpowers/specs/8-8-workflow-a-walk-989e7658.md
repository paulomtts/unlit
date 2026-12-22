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
