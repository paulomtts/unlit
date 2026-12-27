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
