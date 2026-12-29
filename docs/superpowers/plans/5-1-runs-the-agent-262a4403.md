# 5.1 runs: the agent phases through `WorkflowSteps`

Card `262a4403-1cf8-4d6a-a2de-f7d6f8320adc`, plan key `bootstrap-untangle/agent-phases`. Kind: refactor.

Parent design: `docs/superpowers/specs/2026-12-27-bootstrap-untangle-design.md`, on the local branch
`docs/bootstrap-untangle-spec` (read with `git show docs/bootstrap-untangle-spec:<path>`). Line numbers below are of
that file at that branch.

## 1. Goal

`runs` gets the agent phase names a run may dispatch by asking its own port `WorkflowSteps.agent_phases()`.
`bootstrap/app.py`'s `_runs` no longer calls `workflow.describe_workflows` and no longer holds the rule "the task's
phases, then the integrate's, each once". That rule lives in `runs/domain/settings.py` as `AgentPhases.of`.

Inherited constraints:

- `R-WIRES` (parent line 50): `_runs` calls no use case and holds no rule.
- `R-TESTS` (parent line 49): an adapter of `runs` has a unit test with a row for every variant of every `Result` it
  matches.
- `R-SAME` (parent line 51): every contract of parent section 8 (lines 426-440) holds, pinned by tests that are not
  edited. Line 438: "`runs`' ports: every port keeps its methods and docstrings; `WorkflowSteps` gains one method".
- D4 (parent lines 228-239): `WorkflowSteps` gains `agent_phases() -> AgentPhases`; `WorkflowControllerSteps` fills it
  over `DescribeWorkflows`; the rule is `AgentPhases.of(task, integrate)` in `runs/domain/settings.py`;
  `ResumeService` and `RunFlagsService` ask the port where they read the value today. No separate port
  (`DeclaredWorkflows` rejected), and `bootstrap/` does not call the port once and pass the value on (rejected).
- Section 3.4 (parent lines 121-126): what `_runs` works out today is exactly this description and this rule.
- D4's consequence (parent line 239): the workflows are described when a command needs the phases, not at every start of
  the program.

Where the card differs from the parent plan, the card is right.

## 2. Observable behaviour

### 2.1 `AgentPhases.of(task, integrate)` (class method, `unlit/modules/runs/domain/settings.py`)

- Takes two tuples of phase names, `task` and `integrate`, and returns an `AgentPhases`.
- `result.task` is `task`, unchanged: same names, same order, duplicates (if any) kept as given.
- `result.milestone` is every name of `task` then every name of `integrate`, each name once, at the position of its
  first appearance. A name that is in both lists appears once, at its place in `task`.
- Empty inputs are allowed: `of((), ())` is `AgentPhases((), ())`; `of((), ("resolve",))` has `milestone == ("resolve",)`.
- Pure: no I/O, raises nothing for tuples of strings.
- The existing constructor `AgentPhases(task=..., milestone=...)` and its frozen, value-equal behaviour do not change
  (pinned by `test_agent_phases_keep_their_tuples_and_are_frozen`, not edited).
- Its docstring states this contract only.

### 2.2 `WorkflowSteps.agent_phases() -> AgentPhases` (port, `unlit/modules/runs/application/ports/workflow_steps.py`)

- New method, no arguments. Returns the agent phases of the bundled workflows: `task` is what a `task` run and a story
  run dispatch, `milestone` is what a milestone or board run dispatches.
- It runs no step. Its only refusal is `InvalidWorkflowError`.
- The class docstring, which today lists the methods that raise neither `ValueError` nor `WorkflowStepError`
  (`run_git`, `workflow_digests`, and the special cases `check` and `set_card_status`), is updated so that
  `agent_phases` is listed with `workflow_digests` in both exemptions and in the sentence "runs no step: its only
  refusal is `InvalidWorkflowError`". No other method's docstring changes (parent line 438).

### 2.3 `WorkflowControllerSteps.agent_phases()` (adapter, `unlit/modules/runs/adapters/workflow_controller_steps.py`)

- Sends exactly one command, `DescribeWorkflows()` (no `max_fixes`, no `task_edits`), to the workflow controller.
- On `WorkflowsDescribed(workflows)`: returns `AgentPhases.of(<agent_phases of the workflow named "task">,
  <agent_phases of the workflow named "integrate">)`. Workflows are found by `name`, not by position; other workflows
  in the answer (for example `repair`) are ignored.
- On `TaskEditsRefused(problems)`: raises `InvalidWorkflowError` with `[(p.key, p.message) for p in problems]`, the
  problems in the order given, exactly as `workflow_digests` does. The bundled workflows never give this answer with no
  edits; the branch exists because the union has the variant.
- An answer that lacks `task` or `integrate` is not a case this card defines (the bundled workflows always name both);
  the adapter need not handle it beyond what indexing by name gives. Out of scope.

### 2.4 `RunFlagsService` (`unlit/modules/runs/application/services/run_flags_service.py`)

- Constructor loses the positional `phases: AgentPhases` parameter. New signature:
  `RunFlagsService(records, settings, *, isolation, base, workflows)`. `workflows: WorkflowSteps` already exists.
- `resume_flags(...)`: parses `--harness-timeout` values against `self._workflows.agent_phases().milestone`, at the
  point where it read `self._phases.milestone`.
- `settle(cmd)` (the method that reads `self._phases` at today's line 95): asks `self._workflows.agent_phases()` once,
  at the point where it read `self._phases`, after `verify_commands` and `check_run_targets`, and scopes to `.task` for a
  card or story target, `.milestone` otherwise. The order of refusals does not change.
- The `AgentPhases` import goes if nothing else in the file uses it.

### 2.5 `ResumeService` (`unlit/modules/runs/application/services/resume_service.py`)

- Constructor: the keyword-only `phases: AgentPhases` is replaced by a keyword-only `steps: WorkflowSteps`. New
  signature: `ResumeService(records, clock, isolation, tasks, milestones, *, steps)`.
- `resume(...)`: only when a harness override is given, and at the same point as today (after the canceled, live-lease,
  unresumable-workflow and unbounded-run refusals), it calls
  `refuse_undispatchable_harness_phases(run, harness_override[1], self._steps.agent_phases())`. With no override it does
  not ask the port.
- `application/logic/run_agent_phases.py` is not touched; it keeps taking the `AgentPhases` value.

### 2.6 `bootstrap/app.py`

- `described = ...` and `phases = AgentPhases(...)` (today lines 784-788) are deleted.
- The imports of `AgentPhases` (line 161) and `DescribeWorkflows` (line 238) are deleted if nothing else in the file
  uses them (check with `grep`).
- `ResumeService(..., task_resumes, milestones, steps=ports.steps)` and
  `RunFlagsService(ports.records, RunSettingsService(ports.settings), isolation=ports.isolation, base=..., workflows=ports.steps)`.
- After the card, `_runs` contains no call to `describe_workflows` (R-WIRES).

### 2.7 Behaviour that must not change (R-SAME)

- Which phase names `--harness-timeout` accepts for each target: card and story targets accept the `task` workflow's
  agent phases (`explore, spec, validate_spec, plan, validate_plan, implement, review`); milestone and board targets and
  every resume accept those plus `resolve`.
- Every refusal text and option name: `'<value>': unknown phase '<name>'; the agent phases are: <list>` from
  `parse_harness_timeouts`, and `run <id> cannot dispatch phase '<name>'; its agent phases are: <list>` from
  `refuse_undispatchable_harness_phases`.
- The order in which a settle or a resume refuses.
- Pinned by `tests/modules/runs/application/services/test_run_flags_service.py` and
  `tests/modules/runs/application/services/test_resume_service.py`; their rows are not edited. They build the services
  through `wired.py` over the real `WorkflowControllerSteps` and the real bundled workflows, so they now exercise the
  port end to end.
- The only observable change: the workflows are described when a command needs the phases (each settle, each
  `resume_flags`, each resume with an override), not at program start (parent line 239). Describing the bundled
  workflows has no side effect.

## 3. Tests (written first)

| # | Test | File | Tier and why |
|---|---|---|---|
| T1 | `AgentPhases.of` keeps `task` as given and puts the task's names before the integrate's in `milestone`, each in order, e.g. `of(("plan", "implement"), ("resolve",)) == AgentPhases(("plan", "implement"), ("plan", "implement", "resolve"))` | `tests/modules/runs/domain/test_settings.py` | unit (domain): pure value rule, no edge to fake |
| T2 | A name in both lists is in `milestone` once, at its place in `task`: `of(("plan", "review"), ("review", "resolve")).milestone == ("plan", "review", "resolve")`, and `.task == ("plan", "review")` | same | unit (domain): the "each once" half of the rule |
| T3 | Empty inputs: `of((), ())` is `AgentPhases((), ())`; `of((), ("resolve",))` has `milestone == ("resolve",)` | same | unit (domain): boundary of the rule |
| T4 | `agent_phases()` over `WorkflowsDescribed` with `task` (`("plan", "implement")`), `integrate` (`("resolve",)`) answers `AgentPhases(("plan", "implement"), ("plan", "implement", "resolve"))`, and the controller was asked exactly `[DescribeWorkflows()]` | `tests/modules/runs/adapters/test_workflow_controller_steps.py` | unit (adapter): D5 shape (parent line 241), the private `_Answering` stub already in the file; one row per `Result` variant (R-TESTS) |
| T5 | `agent_phases()` finds workflows by name, not position: answer listing `integrate` first, `task` second and a third `repair` workflow, with an overlapping phase name between task and integrate; answer is the same `AgentPhases.of` result and `repair` is ignored | same | unit (adapter): the "both shapes" of the card, pins indexing by name |
| T6 | `agent_phases()` over `TaskEditsRefused((DeclarationProblem("gates[1]", "is empty"), DeclarationProblem("", "the flow has no task")))` raises `InvalidWorkflowError` with message `gates[1]: is empty; the flow has no task` and `problems == (("gates[1]", "is empty"), ("", "the flow has no task"))`, asked `[DescribeWorkflows()]` (use `_raised(excinfo)`) | same | unit (adapter): the second variant of `DescribeWorkflowsResult` (R-TESTS) |
| T7 | Existing rows of `test_run_flags_service.py` (e.g. `test_the_timeouts_are_checked_against_the_target_s_agent_phases`, `test_resume_flags_parse_the_timeouts_against_the_milestone_phases_and_read_nothing`) and `test_resume_service.py` (the undispatchable-phase refusal rows) stay green unedited | existing files | integration (application, over real adapters via `wired.py`): these are the R-SAME pins; no edit |

`tests/modules/runs/application/wired.py` changes, not as a test but as the fixture that builds the services as
`bootstrap/` does: `resumes()` passes `steps=ports.steps` in place of `phases=PHASES`; `flags()` drops the positional
`PHASES` and its docstring stops naming `PHASES`; the constant `PHASES` and the `AgentPhases` import go if nothing else
uses them (on 2026-12-27 nothing else does: `grep -rn '\bPHASES\b' tests` finds only `wired.py`; `TASK_PHASES` stays,
other tests import it).

Nothing is added to `tests/fakes/`. No existing assertion is edited.

## 4. Out of scope

- `unlit/modules/runs/application/logic/run_agent_phases.py`: keeps taking the `AgentPhases` value.
- A port of its own for the phases (`DeclaredWorkflows`), rejected by D4.
- Caching the description across calls, and phases of a run's own flow (`task_edits`): `agent_phases()` always
  describes the bundled workflows, as `_runs` does today.
- A defined behaviour for a description that lacks `task` or `integrate`.
- Sibling cards of the bootstrap-untangle milestone (records, board, statuses, the other `_runs` cleanups, the docs
  story S6).
- `architecture/unlit/unlit.yaml`, `tests/architecture/`, `ruff.toml`, `pyproject.toml`, `tests/recordings/`.

## 5. Stop conditions

- A test builds `ResumeService` or `RunFlagsService` over a stand-in of `WorkflowSteps` that cannot answer
  `agent_phases`. Exploration on 2026-12-27 found none: only `wired.py` builds them, over the real port.
- The change passes 300 changed lines (`git diff -M --numstat`). Estimate: about 135.
- An existing assertion turns red: find the mistake, do not change the test.

## 6. Notes for the planner

- Files (none created; run `uv run xarch where <path>` only if a file must be created or moved):
  `unlit/modules/runs/domain/settings.py`, `unlit/modules/runs/application/ports/workflow_steps.py`,
  `unlit/modules/runs/adapters/workflow_controller_steps.py`,
  `unlit/modules/runs/application/services/resume_service.py`,
  `unlit/modules/runs/application/services/run_flags_service.py`, `unlit/bootstrap/app.py`,
  `tests/modules/runs/domain/test_settings.py`, `tests/modules/runs/adapters/test_workflow_controller_steps.py`,
  `tests/modules/runs/application/wired.py`.
- The adapter test file's `DESCRIBE` constant is `DescribeWorkflows(2, {"steps": {}})`, the `workflow_digests` command;
  the `agent_phases` rows assert `[DescribeWorkflows()]` instead.
- Suggested task split: (1) `AgentPhases.of` with T1-T3; (2) port method, adapter and T4-T6; (3) the two services,
  `wired.py` and `app.py` together, since changing a constructor breaks its callers; T7 is the check. Each task leaves
  the three gates green.
- Gates: `uv run pytest -q -n 4`, `uv run ruff check`, `uv run xarch check --strict`. No `#` comments; docstrings state
  the contract only.

---

# 5.1 runs: the agent phases through `WorkflowSteps` Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** `runs` asks its own port `WorkflowSteps.agent_phases()` for the agent phase names, the rule "the task's phases, then the integrate's, each once" moves to `AgentPhases.of`, and `bootstrap/app.py`'s `_runs` stops calling `describe_workflows`.

**Architecture:** A pure class method `AgentPhases.of(task, integrate)` in `runs/domain/settings.py` holds the rule. The port `WorkflowSteps` gains `agent_phases() -> AgentPhases`; the adapter `WorkflowControllerSteps` fills it by sending `DescribeWorkflows()` and picking the `task` and `integrate` workflows by name. `RunFlagsService` and `ResumeService` ask the port where they read a constructor value today; `bootstrap/` only wires.

**Tech Stack:** Python 3, dataclasses, `typing.Protocol`, pytest (`uv run pytest`), ruff, `xarch`.

**Spec:** `docs/superpowers/specs/5-1-runs-the-agent-262a4403.md` (prepended above this plan, verbatim).

## Global Constraints

- Gates: `uv run pytest -q -n 4`, `uv run ruff check`, `uv run xarch check --strict`. Every task leaves all three green.
- No `#` comments in `unlit/` or `tests/` (tool directives such as `# noqa` stay).
- Docstrings state the contract only (what a caller can rely on), not history, implementation or a comparison with `am`.
- No existing assertion is edited; `test_run_flags_service.py` and `test_resume_service.py` rows are not edited.
- `unlit/modules/runs/application/logic/run_agent_phases.py` is not touched.
- Nothing is added to `tests/fakes/`.
- No file is created in `unlit/`; no change to `architecture/unlit/unlit.yaml`, `tests/architecture/`, `ruff.toml`, `pyproject.toml`, `tests/recordings/`.
- The card stays under 300 changed lines (`git diff -M --numstat`); estimate about 140.
- Port docstrings: "every port keeps its methods and docstrings; `WorkflowSteps` gains one method" — only the class docstring of `WorkflowSteps` changes, to add `agent_phases` beside `workflow_digests`.
- Temporary files only through `tempfile` or `tmp_path`.

## Review Focus

1. A phase name in both `task` and `integrate` (e.g. `review`): a person expects `--harness-timeout review=…` accepted once and listed once in the refusal text for a milestone target. Pinned by T2 (Task 1) and T5 (Task 2).
2. A `task` workflow that lists a phase twice: `.task` must keep it as given (spec 2.1), `.milestone` must hold it once. Pinned by the duplicate row added to T2 in Task 1.
3. The description answers workflows in a different order or with an extra `repair` workflow: phases must still come from the workflows named `task` and `integrate`. Pinned by T5 (Task 2).
4. A resume with no `--harness-timeout`: it must not depend on describing the workflows (spec 2.5). The code in Task 3 calls `self._steps.agent_phases()` only inside `if harness_override is not None:`; the reviewer checks that placement, and the existing resume rows (no override) stay green.
5. A settle that is refused by `verify_commands` or `check_run_targets`: the refusal must come first, as today (spec 2.4, 2.7). The code in Task 3 calls `agent_phases()` after both; pinned by the existing unedited rows of `test_run_flags_service.py` (`test_resume_flags_refuse_a_bad_flag`, the settle refusal-order rows).

---

## File Structure

- `unlit/modules/runs/domain/settings.py` — gains `AgentPhases.of` (the rule).
- `unlit/modules/runs/application/ports/workflow_steps.py` — the port gains `agent_phases()`; class docstring updated.
- `unlit/modules/runs/adapters/workflow_controller_steps.py` — the adapter fills `agent_phases()` over `DescribeWorkflows`.
- `unlit/modules/runs/application/services/run_flags_service.py` — drops the `phases` parameter, asks `self._workflows`.
- `unlit/modules/runs/application/services/resume_service.py` — `phases=` becomes `steps=`, asks the port on an override.
- `unlit/bootstrap/app.py` — `_runs` stops describing workflows and passes the port.
- `tests/modules/runs/domain/test_settings.py` — T1–T3.
- `tests/modules/runs/adapters/test_workflow_controller_steps.py` — T4–T6.
- `tests/modules/runs/application/wired.py` — the rig builds the two services as `bootstrap/` does.

---

### Task 1: `AgentPhases.of`

**Files:**
- Modify: `unlit/modules/runs/domain/settings.py:107-114` (the `AgentPhases` class at the end of the file)
- Test: `tests/modules/runs/domain/test_settings.py` (append after `test_agent_phases_keep_their_tuples_and_are_frozen`)

**Interfaces:**
- Consumes: nothing new.
- Produces: `AgentPhases.of(task: tuple[str, ...], integrate: tuple[str, ...]) -> AgentPhases` (a `@classmethod`). Task 2 calls it.

- [ ] **Step 1: Write the failing tests**

Add these three tests to `tests/modules/runs/domain/test_settings.py`, directly after `test_agent_phases_keep_their_tuples_and_are_frozen` (the file already imports `pytest` and `AgentPhases`):

```python
def test_agent_phases_of_keep_the_task_and_put_the_integrate_s_names_after_it():
    assert AgentPhases.of(("plan", "implement"), ("resolve",)) == AgentPhases(
        ("plan", "implement"), ("plan", "implement", "resolve"),
    )


@pytest.mark.parametrize("task, integrate, expected", [
    pytest.param(
        ("plan", "review"), ("review", "resolve"), AgentPhases(("plan", "review"), ("plan", "review", "resolve")),
        id="in-both-lists",
    ),
    pytest.param(
        ("plan", "plan"), ("plan",), AgentPhases(("plan", "plan"), ("plan",)),
        id="twice-in-the-task",
    ),
])
def test_agent_phases_of_list_a_repeated_name_once_in_the_milestone_at_its_first_place(task, integrate, expected):
    phases = AgentPhases.of(task, integrate)

    assert (phases, phases.task, phases.milestone) == (expected, expected.task, expected.milestone)


@pytest.mark.parametrize("task, integrate, expected", [
    pytest.param((), (), AgentPhases((), ()), id="both-empty"),
    pytest.param((), ("resolve",), AgentPhases((), ("resolve",)), id="no-task-phase"),
])
def test_agent_phases_of_empty_lists(task, integrate, expected):
    assert AgentPhases.of(task, integrate) == expected
```

- [ ] **Step 2: Run the tests to verify they fail**

Run: `uv run pytest tests/modules/runs/domain/test_settings.py -q -k agent_phases_of`
Expected: 5 FAIL with `AttributeError: type object 'AgentPhases' has no attribute 'of'`.

- [ ] **Step 3: Write the implementation**

Replace the `AgentPhases` class at the end of `unlit/modules/runs/domain/settings.py` with:

```python
@dataclass(frozen=True)
class AgentPhases:
    """The agent phase names a run of each shape can dispatch, each in declared order and kept as given: `task` is what
    a `task` run and a story run dispatch; `milestone` is what a milestone or board run dispatches, which ends in
    Integrate."""

    task: tuple[str, ...]
    milestone: tuple[str, ...]

    @classmethod
    def of(cls, task: tuple[str, ...], integrate: tuple[str, ...]) -> Self:
        """The agent phases of a `task` workflow whose agent phases are `task` and an `integrate` workflow whose agent
        phases are `integrate`: `task` as given, and `milestone` every name of `task` then every name of `integrate`,
        each name once at the place it first appears. Empty tuples are allowed; reads and raises nothing."""
        return cls(task=task, milestone=tuple(dict.fromkeys((*task, *integrate))))
```

Also change the import at the top of the file from `from typing import Annotated, Any, Literal` to:

```python
from typing import Annotated, Any, Literal, Self
```

(The project targets Python 3.13, so `typing.Self` is available; ruff's `ANN206` wants the class method's return annotated.)

- [ ] **Step 4: Run the tests to verify they pass**

Run: `uv run pytest tests/modules/runs/domain/test_settings.py -q`
Expected: all PASS, including the unedited `test_agent_phases_keep_their_tuples_and_are_frozen`.

Run: `uv run ruff check unlit/modules/runs/domain/settings.py tests/modules/runs/domain/test_settings.py`
Expected: `All checks passed!`

- [ ] **Step 5: Commit**

```bash
git add unlit/modules/runs/domain/settings.py tests/modules/runs/domain/test_settings.py
git commit -m "feat(runs): add AgentPhases.of, the rule for the agent phases of each run shape"
```

---

### Task 2: `WorkflowSteps.agent_phases()` and its adapter

**Files:**
- Modify: `unlit/modules/runs/application/ports/workflow_steps.py` (imports, class docstring lines 11-18, new method after `workflow_digests`)
- Modify: `unlit/modules/runs/adapters/workflow_controller_steps.py` (imports, new method after `workflow_digests`)
- Test: `tests/modules/runs/adapters/test_workflow_controller_steps.py` (module docstring, imports, append three tests)

**Interfaces:**
- Consumes: `AgentPhases.of(task: tuple[str, ...], integrate: tuple[str, ...]) -> AgentPhases` from Task 1.
- Produces: `WorkflowSteps.agent_phases(self) -> AgentPhases` on the port, implemented by `WorkflowControllerSteps.agent_phases(self) -> AgentPhases`. Raises `InvalidWorkflowError` on `TaskEditsRefused`. Task 3's services call `self._workflows.agent_phases()` / `self._steps.agent_phases()`.

- [ ] **Step 1: Write the failing tests**

In `tests/modules/runs/adapters/test_workflow_controller_steps.py`:

1. Add the import (after `from unlit.modules.runs.domain.errors import (...)`):

```python
from unlit.modules.runs.domain.settings import AgentPhases
```

2. In the module docstring, replace `` `workflow_digests` each workflow's digest by its name. `` with
`` `workflow_digests` each workflow's digest by its name; `agent_phases` the agent phases of the workflows named `task` and `integrate`, by `AgentPhases.of`. `` (keep the rest of the docstring unchanged).

3. Append at the end of the file:

```python
def test_agent_phases_answers_the_task_and_integrate_phases_and_asks_one_bare_description():
    workflow = _Answering(WorkflowsDescribed((
        WorkflowDescription("task", "digest-task", ("plan", "implement")),
        WorkflowDescription("integrate", "digest-integrate", ("resolve",)),
    )))

    answer = WorkflowControllerSteps(workflow).agent_phases()

    assert (answer, workflow.asked) == (
        AgentPhases(("plan", "implement"), ("plan", "implement", "resolve")), [DescribeWorkflows()],
    )


def test_agent_phases_finds_the_workflows_by_name_and_ignores_any_other():
    workflow = _Answering(WorkflowsDescribed((
        WorkflowDescription("integrate", "digest-integrate", ("review", "resolve")),
        WorkflowDescription("task", "digest-task", ("plan", "review")),
        WorkflowDescription("repair", "digest-repair", ("fix",)),
    )))

    answer = WorkflowControllerSteps(workflow).agent_phases()

    assert (answer, workflow.asked) == (
        AgentPhases(("plan", "review"), ("plan", "review", "resolve")), [DescribeWorkflows()],
    )


def test_a_refused_description_of_the_agent_phases_raises_invalid_workflow_error_with_the_problems_in_order():
    workflow = _Answering(TaskEditsRefused((
        DeclarationProblem("gates[1]", "is empty"),
        DeclarationProblem("", "the flow has no task"),
    )))

    with pytest.raises(InvalidWorkflowError) as excinfo:
        WorkflowControllerSteps(workflow).agent_phases()

    problems = (("gates[1]", "is empty"), ("", "the flow has no task"))
    expected = (InvalidWorkflowError, "gates[1]: is empty; the flow has no task", {"problems": problems})
    assert (_raised(excinfo), workflow.asked) == (expected, [DescribeWorkflows()])
```

- [ ] **Step 2: Run the tests to verify they fail**

Run: `uv run pytest tests/modules/runs/adapters/test_workflow_controller_steps.py -q -k agent_phases`
Expected: 3 FAIL with `AttributeError: 'WorkflowControllerSteps' object has no attribute 'agent_phases'`.

- [ ] **Step 3: Add the port method**

In `unlit/modules/runs/application/ports/workflow_steps.py`:

1. Add the import after `from unlit.modules.runs.domain.models import CheckConfig`:

```python
from unlit.modules.runs.domain.settings import AgentPhases
```

2. Replace the class docstring with:

```python
    """What `runs` needs done in a repository by the workflow.

    Every method but `run_git`, `workflow_digests` and `agent_phases` raises `ValueError`, its message the workflow's
    refusal, for an input the workflow refuses before anything runs. Every method but `run_git`, `check`,
    `set_card_status`, `workflow_digests` and `agent_phases` raises `WorkflowStepError`, its message the workflow's,
    when a step failed; `check` answers a checker that could not run with the verdict `broken` instead, and
    `set_card_status` raises `CardStatusError`, its message the board's, when a board call failed. `workflow_digests`
    and `agent_phases` run no step: their only refusal is `InvalidWorkflowError`.
    """
```

3. Append after `workflow_digests` (end of the class):

```python
    def agent_phases(self) -> AgentPhases:
        """The agent phases of the bundled workflows: `task` what a `task` run and a story run dispatch, `milestone`
        what a milestone or board run dispatches. Raises `InvalidWorkflowError`, carrying the `(key, message)`
        problems in order, when the workflow refuses to describe them."""
        ...
```

- [ ] **Step 4: Add the adapter method**

In `unlit/modules/runs/adapters/workflow_controller_steps.py`:

1. Add the import after `from unlit.modules.runs.domain.errors import (...)`:

```python
from unlit.modules.runs.domain.settings import AgentPhases
```

2. Append after `workflow_digests` (end of the class):

```python
    def agent_phases(self) -> AgentPhases:
        match self._workflow.describe_workflows(DescribeWorkflows()):
            case WorkflowsDescribed(workflows):
                described = {each.name: each.agent_phases for each in workflows}
                return AgentPhases.of(described["task"], described["integrate"])
            case TaskEditsRefused(problems):
                raise InvalidWorkflowError([(each.key, each.message) for each in problems])
```

- [ ] **Step 5: Run the tests to verify they pass**

Run: `uv run pytest tests/modules/runs/adapters/test_workflow_controller_steps.py tests/modules/runs/domain/test_settings.py -q`
Expected: all PASS.

Run: `uv run ruff check unlit/modules/runs tests/modules/runs/adapters/test_workflow_controller_steps.py`
Expected: `All checks passed!`

Run: `uv run xarch check --strict`
Expected: no violation (a port and an adapter of `runs` importing `runs.domain.settings` is an inward dependency).

- [ ] **Step 6: Commit**

```bash
git add unlit/modules/runs/application/ports/workflow_steps.py unlit/modules/runs/adapters/workflow_controller_steps.py tests/modules/runs/adapters/test_workflow_controller_steps.py
git commit -m "feat(runs): WorkflowSteps answers the agent phases over DescribeWorkflows"
```

---

### Task 3: the services ask the port; `bootstrap/` and the rig only wire

This task is a refactor guarded by existing tests (T7). Its RED is the rig: changing `wired.py` to build the services the new way breaks every row of `test_run_flags_service.py` and `test_resume_service.py` until the services change. No existing assertion is edited.

**Files:**
- Modify: `tests/modules/runs/application/wired.py:74` (import), `:89-90` (`PHASES`), `:337-352` (`resumes`, `flags`)
- Modify: `unlit/modules/runs/application/services/run_flags_service.py:17,25-52,95`
- Modify: `unlit/modules/runs/application/services/resume_service.py:1-45,93`
- Modify: `unlit/bootstrap/app.py:161,238,784-788,840-843`
- Test (unedited, the check): `tests/modules/runs/application/services/test_run_flags_service.py`, `tests/modules/runs/application/services/test_resume_service.py`

**Interfaces:**
- Consumes: `WorkflowSteps.agent_phases(self) -> AgentPhases` from Task 2.
- Produces: `RunFlagsService(records: RunRecords, settings: RunSettingsService, *, isolation: IsolationProbe, base: BaseBranchService, workflows: WorkflowSteps)` and `ResumeService(records: RunRecords, clock: Clock, isolation: IsolationProbe, tasks: TaskResumeService, milestones: MilestoneRunService, *, steps: WorkflowSteps)`.

- [ ] **Step 1: Change the rig (the failing side)**

In `tests/modules/runs/application/wired.py`:

1. Delete the line `from unlit.modules.runs.domain.settings import AgentPhases` (line 74).
2. Delete these two lines (89-90); keep `TASK_PHASES` and its docstring:

```python
PHASES = AgentPhases(task=TASK_PHASES, milestone=(*TASK_PHASES, "resolve"))
"""The agent phases `bootstrap/` reads from the built-in `task` and `integrate` workflows."""
```

3. Replace `resumes` and `flags` with:

```python
    def resumes(self) -> ResumeService:
        """A resume over `task_resumes()` and `milestone_runs()`, as `bootstrap/` builds it."""
        ports = self.app.ports.runs
        return ResumeService(
            ports.records, self.fakes.clock, ports.isolation, self.task_resumes(), self.milestone_runs(),
            steps=ports.steps,
        )

    def flags(self) -> RunFlagsService:
        """A flags service over `app.ports.runs`, as `bootstrap/` builds it."""
        ports = self.app.ports.runs
        return RunFlagsService(
            ports.records, RunSettingsService(ports.settings), isolation=ports.isolation,
            base=BaseBranchService(ports.steps), workflows=ports.steps,
        )
```

Then confirm nothing else uses the deleted names:

Run: `grep -rn '\bPHASES\b' tests/modules/runs/application/ ; grep -n 'AgentPhases' tests/modules/runs/application/wired.py`
Expected: no line from `wired.py` (the only `PHASES` hits are in `tests/modules/runs/application/logic/test_run_agent_phases.py`, which defines its own).

- [ ] **Step 2: Run the guarding tests to verify they fail**

Run: `timeout 600 uv run pytest tests/modules/runs/application/services/test_run_flags_service.py tests/modules/runs/application/services/test_resume_service.py -q -n 4`
Expected: FAIL with `TypeError` — `RunFlagsService.__init__() missing 1 required positional argument: 'phases'` and `ResumeService.__init__() got an unexpected keyword argument 'steps'`.

- [ ] **Step 3: Change `RunFlagsService`**

In `unlit/modules/runs/application/services/run_flags_service.py`:

1. Line 17: `from unlit.modules.runs.domain.settings import AgentPhases, SettingFlags` becomes

```python
from unlit.modules.runs.domain.settings import SettingFlags
```

2. Replace `__init__` with:

```python
    def __init__(
        self,
        records: RunRecords,
        settings: RunSettingsService,
        *,
        isolation: IsolationProbe,
        base: BaseBranchService,
        workflows: WorkflowSteps,
    ) -> None:
        self._records = records
        self._settings = settings
        self._isolation = isolation
        self._base = base
        self._workflows = workflows
```

3. In `resume_flags`, replace the parse line:

```python
        default, per_phase = parse_harness_timeouts(harness_timeouts, phases=self._workflows.agent_phases().milestone)
```

and in its docstring replace `parsed against the milestone phases;` with `parsed against the milestone phases \`WorkflowSteps.agent_phases\` answers;` — the full docstring becomes:

```python
        """A resume's suite and harness override from its raw flags: the suite `verify_commands` gives, then the
        `--harness-timeout` values parsed against the milestone phases `WorkflowSteps.agent_phases` answers; the
        override is `None` when no value is given, else `(run default, per-phase map)`. Reads no record and no
        profile; `RunFlagError` and `InvalidWorkflowError` propagate."""
```

4. In `settle`, replace line 95:

```python
        phases = self._workflows.agent_phases()
        scoped = phases.task if cmd.card is not None or cmd.story is not None else phases.milestone
```

and in its docstring replace `the timeouts (against the task phases for a card or story target, the milestone phases otherwise), all three reading nothing and refusing with \`RunFlagError\`;` with `the timeouts (against the task phases \`WorkflowSteps.agent_phases\` answers for a card or story target, its milestone phases otherwise), all three reading no record and no profile and refusing with \`RunFlagError\`;`. Leave the rest of the docstring as it is.

- [ ] **Step 4: Change `ResumeService`**

In `unlit/modules/runs/application/services/resume_service.py`:

1. Replace the import line `from unlit.modules.runs.domain.settings import AgentPhases` with (keep import order: `application.ports.*` lines together):

```python
from unlit.modules.runs.application.ports.workflow_steps import WorkflowSteps
```

placed directly after `from unlit.modules.runs.application.ports.run_records import RunRecords`, and delete the `AgentPhases` import line.

2. Replace `__init__` with:

```python
    def __init__(
        self,
        records: RunRecords,
        clock: Clock,
        isolation: IsolationProbe,
        tasks: TaskResumeService,
        milestones: MilestoneRunService,
        *,
        steps: WorkflowSteps,
    ) -> None:
        self._records = records
        self._clock = clock
        self._isolation = isolation
        self._tasks = tasks
        self._milestones = milestones
        self._steps = steps
```

3. Replace line 93:

```python
            refuse_undispatchable_harness_phases(run, harness_override[1], self._steps.agent_phases())
```

(it stays inside `if harness_override is not None:`, so a resume with no override never asks the port).

4. In the `resume` docstring, replace `a phase of its map the run cannot dispatch (\`RunFlagError\`; a \`task\` run and a story run dispatch only the task phases).` with `a phase of its map the run cannot dispatch, against the phases \`WorkflowSteps.agent_phases\` answers (\`RunFlagError\`; a \`task\` run and a story run dispatch only the task phases).`

- [ ] **Step 5: Change `bootstrap/app.py`**

In `unlit/bootstrap/app.py`:

1. Delete lines 784-788:

```python
    described = {each.name: each for each in workflow.describe_workflows(DescribeWorkflows()).workflows}
    phases = AgentPhases(
        task=described["task"].agent_phases,
        milestone=tuple(dict.fromkeys((*described["task"].agent_phases, *described["integrate"].agent_phases))),
    )
```

2. Replace the two constructor calls in the `RunsController(...)` call:

```python
        resume=ResumeService(ports.records, clock, ports.isolation, task_resumes, milestones, steps=ports.steps),
        flags=RunFlagsService(
            ports.records, RunSettingsService(ports.settings), isolation=ports.isolation,
            base=BaseBranchService(ports.steps), workflows=ports.steps,
        ),
```

3. Check the two imports and delete each that no longer has a use:

Run: `grep -n 'AgentPhases\|DescribeWorkflows\|describe_workflows' unlit/bootstrap/app.py`
Expected after the deletions above: only line 161 `from unlit.modules.runs.domain.settings import AgentPhases` and line 238 `from unlit.modules.workflow.contract import DescribeWorkflows` remain. Delete both lines. Run the grep again; expected: no output.

- [ ] **Step 6: Run the guarding tests to verify they pass**

Run: `timeout 600 uv run pytest tests/modules/runs/application/services/test_run_flags_service.py tests/modules/runs/application/services/test_resume_service.py tests/modules/runs/application/logic/test_run_agent_phases.py tests/modules/runs/adapters/test_workflow_controller_steps.py tests/modules/runs/domain/test_settings.py -q -n 4`
Expected: all PASS, no test file edited in this task besides `wired.py`.

Run: `git diff --stat tests/modules/runs/application/services/`
Expected: empty (the R-SAME pins are untouched).

- [ ] **Step 7: Run the gates**

Run: `uv run ruff check`
Expected: `All checks passed!`

Run: `uv run xarch check --strict`
Expected: no violation.

Run: `timeout 1800 uv run pytest -q -n 4`
Expected: all PASS.

Run: `git diff -M --numstat 9b32289f -- unlit tests` (`9b32289f` is the commit this card starts from; the diff covers the commits of Tasks 1 and 2 and this task's uncommitted changes)
Expected: the sum of the added and deleted columns is under 300 (estimate about 140).

- [ ] **Step 8: Commit**

```bash
git add tests/modules/runs/application/wired.py unlit/modules/runs/application/services/run_flags_service.py unlit/modules/runs/application/services/resume_service.py unlit/bootstrap/app.py
git commit -m "refactor(runs): ResumeService and RunFlagsService ask WorkflowSteps for the agent phases"
```
<!-- task-pipeline: validated -->
<!-- task-pipeline: card-text 125cf73d -->
