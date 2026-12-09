# 07.3.3 cli and wiring Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** `unlit profile check` judges the flow `task` with the workflow module before it prints a profile as valid, and the walker hands a run's `config.task_edits` to every `task` and `repair` walk (never to `integrate`).

**Architecture:** Two small, independent changes. (1) In `cli/`, a new `workflow_controller(ctx)` dependency and a branch in `profile check`: a `Checked` profile with a flow `task` is sent once to `WorkflowController.describe_workflows`; a `TaskEditsRefused` answer is printed through the same private `ProfileInvalid` helper the `Invalid` case uses, keys prefixed `workflow.task`. (2) In `bootstrap/workflow_subtask_walker.py`, one attribute and two keyword arguments.

**Tech Stack:** Python 3.13, typer, pytest, `unittest.mock.Mock`, `uv`, `ruff`, `xarch`.

**Spec:** `docs/superpowers/specs/07-3-3-cli-and-wiring-f7e796a7.md` (prepended below verbatim, headings demoted two levels; read it in full before starting).

## The spec

<details open><summary>docs/superpowers/specs/07-3-3-cli-and-wiring-f7e796a7.md</summary>

### 07.3.3 cli and wiring: the walk carries the edits, and `profile check` judges them

Card `f7e796a7`, story S3 of M07. Plan: Task 10 of `m07-spec:docs/superpowers/plans/2026-12-08-phase-07-workflow-in-profile.md`
(lines 707-763). First design: `m07-spec:docs/superpowers/specs/2026-12-08-phase-07-workflow-in-profile-design.md`,
section 9.1 last point (lines 331-334) and section 9.3 (lines 366-373). The revised plan
(`docs/repository-roles-spec:docs/superpowers/plans/2026-12-08-phase-07-revised.md`, lines 534-537) says this card
stands, judging the flow `task` only; card 07.3.6 makes `profile check` judge every flow and key problems by the flow's
name. The revised design (`docs/repository-roles-spec:docs/superpowers/specs/2026-12-08-phase-07-revised-design.md`)
is called **the revised spec** below.

#### 1. What this card makes true

1. A run's flow reaches the walks that read it: the `WalkSubtask` that `WorkflowSubtaskWalker` builds for a `task`
   walk, and for a `repair` walk, carries the run's `config.task_edits`; an `integrate` walk carries none (first
   design 9.2 last point, lines 359-360; 9.3, lines 368-371; revised spec section 9, lines 320-321: "the two lines
   07.3.1 and 07.3.3 name there stay the only changes").
2. `unlit profile check` judges the flow `task` with the workflow module before it prints a profile as valid: a flow
   the workflow refuses is printed as the same `ProfileInvalid` envelope a malformed file gets (first design 6.2,
   line 245; 9.1, lines 331-334).
3. With no `[workflow]` table nothing observable changes: no walk carries a flow, `profile check` asks nothing of the
   workflow module and prints byte for byte what it prints today (revised spec section 11, lines 375-378).

#### 2. The landed shape (the code wins)

Everything this card consumes is landed on this base; names differ from the first plan in one place, and one rule of
the card's text is changed by the landed contract (2.2).

##### 2.1 Used as is

- `WalkSubtask.task_edits: Mapping[str, object] | None = None` (`unlit/modules/workflow/contract/commands.py:55`). Its
  contract (`:35-36`): "with it, `task` and `repair` are those the flow composes into, and the fixer may not change any
  of its prompt files either; `integrate` ignores it."
- `RunConfig.task_edits: dict[str, Any] | None = None` (`unlit/modules/runs/domain/models.py:178`).
- `DescribeWorkflows(max_fixes: int | None = None, task_edits: Mapping[str, object] | None = None)`
  (`commands.py:146-153`); `WorkflowController.describe_workflows(cmd) -> WorkflowsDescribed | TaskEditsRefused`
  (`unlit/modules/workflow/application/controller.py:103-115`); `TaskEditsRefused(problems: tuple[DeclarationProblem, ...])`
  (`unlit/modules/workflow/contract/results.py:245-249`); `DeclarationProblem(key, message)`, exported from
  `unlit.modules.workflow.contract`.
- `Profile.task_edits` (`unlit/modules/profile/domain/published.py:78-84`): the document of the flow `task`
  (`{"name": "task", …the keys the file wrote}`), a new dict on every read, or `None` when the profile has no flow
  `task` or that flow wrote no key. `Profile.check_commands: tuple[str, ...] = ()` and `Profile.check_max_fixes: int = 2`
  (`:73-74`): the profile **names a checker** exactly when `check_commands` is not empty; `check_max_fixes` always holds
  an int (default 2), so "names a checker" is never read from it.
- The application object already exposes the workflow controller as `ctx.obj.workflow`
  (`unlit/bootstrap/app.py`, the `App` it builds). Nothing in `bootstrap/app.py` changes.
- The key prefix rule of 07.3.1 (`unlit/modules/runs/application/services/run_flags_service.py:88-96`):
  `"workflow.task" + ("." + key if key else "")`, and the cap rule beside it: the checker's `max_fixes` when the run
  has a checker, else `None`.

##### 2.2 `repair` carries the flow (a change to the card's text)

The card's text says "`walk_integrate` and 06's `walk_repair` pass none". The landed `WalkSubtask` contract (above)
and `WalkService._workflow` / `_binding` (`unlit/modules/workflow/application/services/walk_service.py:131-160`) read
`task_edits` on a `repair` walk: with it, `repair` is the `fix` and `recheck` of the flow's checked `task`, and the
flow's prompt paths join `protected`. The run's recorded `repair` digest is already that composed `repair`
(`DeclaredWorkflowsService.describe`, `declared_workflows_service.py:58-70`, used by 07.3.1's `workflow_digests`), and
the revised spec's test table asks for "`repair` with the run's fixer" (line 421). A `repair` walk that carries no
flow would let the fixer edit the flow's prompt files, which the contract forbids. So:

- `walk_task` **and `walk_repair`** carry `config.task_edits`; `walk_integrate` carries none.

The commit message and the report say so ("code wins": the landed contract reads the flow on `repair`). With no flow
(`task_edits` `None`) both are exactly what they are today.

#### 3. Observable behavior

##### 3.1 The walker (`unlit/bootstrap/workflow_subtask_walker.py`)

1. The constructor keeps the run's `config.task_edits` beside `self._agents` (one attribute; no new class, no new
   file, no new import beyond what the line needs).
2. `walk_task` builds its `WalkSubtask` (`:87-92`) with `task_edits=` that value; every other field is unchanged.
3. `walk_repair` builds its `WalkSubtask` (`:114-118`) with `task_edits=` that value; every other field is unchanged.
4. `walk_integrate` (`:67-71`) is untouched: its `WalkSubtask.task_edits` is `None` whatever the run holds.
5. With `config.task_edits` `None`, every `WalkSubtask` the walker builds is equal to today's (the default of the
   field is `None`).
6. The class docstring states the new contract in one sentence: every `task` and `repair` walk carries the run's
   `config.task_edits` as its flow; an `integrate` walk carries none. No other docstring changes.

##### 3.2 `cli/dependencies.py`

`workflow_controller(ctx: typer.Context) -> WorkflowController` returns `ctx.obj.workflow`, written like its
neighbours (`profile_controller` and the rest), importing `WorkflowController` from
`unlit.modules.workflow.application.controller`.

##### 3.3 `unlit profile check [PATH] [--pretty]`

The profile controller is asked first, exactly as today. Then, by its answer:

| Profile answer | `profile.task_edits` | Workflow asked | Output, exit code |
|---|---|---|---|
| `Checked(profile, found)` | `None` | **never** (`workflow_controller(ctx)` is not even called) | today's `Checked` output, exit 0 |
| `Checked(profile, found)` | a document `d` | once: `describe_workflows(DescribeWorkflows(max_fixes=cap, task_edits=d))` | see below |
| `Invalid(problems)` | — | never | today's `ProfileInvalid` envelope, exit 1 |
| `Unreadable(reason)` | — | never | today's `ProfileUnreadable` envelope, exit 1 |

- `cap` is `profile.check_max_fixes` when `profile.check_commands` is not empty, else `None`.
- `profile.task_edits` is read once; the same document is sent.
- **`WorkflowsDescribed(_)`**: the output is exactly the `Checked` case's,
  `{"ok": true, "data": {"path": "<path>", "found": <found>, "profile": <profile.as_document()>}}`, exit 0. Nothing of
  the described workflows is printed (revised spec question 11, line 458: `profile check` validates, `workflow show`
  prints).
- **`TaskEditsRefused(problems)`**: the envelope the `Invalid` case prints, through the same `fail` call:
  `{"ok": false, "error": {"type": "ProfileInvalid", "message": "<n> problem(s) in <path>", "problems": [...]}}`,
  exit 1, where the message is worded exactly as the `Invalid` case words it (`"1 problem in <path>"`,
  `"2 problems in <path>"`) and each problem, in the order the workflow gave them, is
  `{"key": "workflow.task" + ("." + p.key if p.key else ""), "message": p.message}`.
  The `Invalid` case's wording is shared, not copied with drift: one private helper in `profile.py` prints a
  `ProfileInvalid` for a path and a list of `(key, message)` pairs, and both cases call it.
- `<path>` is the file path the command already resolves (`_file(path)`), as today.
- Any exception the workflow controller raises other than these answers propagates, as for every controller call.
- `profile check`'s help text, its options and every other command are unchanged.

##### 3.4 The test client (`tests/cli/conftest.py`)

`_Obj` gains a `workflow` attribute and `build(...)` gains a keyword `workflow: WorkflowController | None = None`,
handed to `_Obj`. Every existing call of `client(...)` keeps working unchanged (the new argument is keyword-only in
use and defaults to `None`).

#### 4. Error paths

| Input | Answer |
|---|---|
| A flow `task` whose document the workflow refuses (unknown step, removing a bookkeeping step, a malformed table) | `ProfileInvalid`, exit 1, problems keyed `workflow.task.<key>` |
| A refused problem with the key `""` | keyed `workflow.task` (no trailing dot) |
| A profile with no `[workflow]` table, or a `[workflow.task]` table that wrote no key | no workflow call; today's output |
| A profile that is `Invalid` (its own problems, including a malformed `workflow` table `profile` itself catches) | today's envelope; the workflow is not asked |
| A flow accepted only with a checker (an anchor on a check phase) in a profile with `[check]` | asked with `max_fixes = check.max_fixes`; accepted; today's `Checked` output |
| The same flow in a profile with no checker | asked with `max_fixes = None`; refused as the workflow refuses it |

#### 5. Tests

Tests first: each is written before its code and fails for the reason named; then the code makes it pass. No existing
test changes (no pin of this card turns). Nothing is skipped or marked as expected to fail; no test asserts on the
wall clock.

##### 5.1 Rendering tier, `tests/cli/commands/test_profile.py`

Why this tier: the behaviour is the command's branching and the envelope it prints over controller answers; the
controllers are stand-ins (`unittest.mock.Mock`, as the file already uses), injected through the `client` fixture.
A module-level `Profile` with a flow `task` (`flows=(("task", {"name": "task", "remove": ["validate_plan"]}),)`, the
rest as `_DEFAULTS`) is the profile with edits; `_DEFAULTS` is the one without.

1. `test_check_prints_a_refused_declaration_as_an_invalid_profile`: workflow answers
   `TaskEditsRefused((DeclarationProblem("remove[0]", "names no step"), DeclarationProblem("", "bad")))`. The output
   parses to `ok` false, `error.type == "ProfileInvalid"`, `error.message == "2 problems in unlit.toml"`,
   `error.problems == [{"key": "workflow.task.remove[0]", "message": "names no step"}, {"key": "workflow.task", "message": "bad"}]`,
   and the exit code is 1. Fails today: the command prints the `Checked` output.
2. `test_check_prints_one_refused_problem_in_the_singular` (Review Focus): one problem gives
   `"1 problem in unlit.toml"`. Fails today for the same reason.
3. `test_check_of_a_profile_with_no_edits_does_not_ask_the_workflow`: with `_DEFAULTS`, a workflow `Mock` whose
   `describe_workflows` is never called (`assert_not_called()`), and the output equal to the `Checked` output. Also run
   with `workflow=None` (the default) and still exit 0 with that output. Passes on today's code (a pin of today's
   value, written first).
4. `test_check_prints_an_accepted_declaration_with_the_profile`: workflow answers `WorkflowsDescribed(())`; the output,
   parsed, equals `{"ok": True, "data": {"path": "unlit.toml", "found": True, "profile": <the profile>.as_document()}}`
   and the exit code is 0; `describe_workflows` was called exactly once. Fails today on the call count.
5. `test_check_asks_with_the_profiles_fix_cap_when_it_names_a_checker` **[06]**, parametrized:
   - `check_commands=("chk",)`, `check_max_fixes=3` → asked `DescribeWorkflows(max_fixes=3, task_edits=<profile>.task_edits)`;
   - `check_commands=()`, `check_max_fixes=3` → asked `DescribeWorkflows(max_fixes=None, task_edits=<profile>.task_edits)`.
   Fails today: nothing is asked.
6. `test_an_invalid_or_unreadable_profile_does_not_ask_the_workflow` (Review Focus), parametrized over `Invalid(...)`
   and `Unreadable(...)`: `describe_workflows` is not called and the output is today's. Passes on today's code (pin).

##### 5.2 Acceptance tier, `tests/acceptance/test_composition.py`

Why this tier: the walker lives in `bootstrap/` and is only tested through the composition, in a child process, as
the existing `_CHECKED_WALKS` test does (`:273-338`, `:614-621`). A recording workflow (the `Recording` stand-in of
that script) catches the `WalkSubtask` each walk sends; this pins the wiring line itself. That a removed phase is not
walked is the workflow module's, already pinned in `tests/modules/workflow/application/test_walk_declared.py`; a
whole card run through a flow is 07.3.4's.

7. `test_the_walker_hands_the_runs_edits_to_the_walk`: a new script (beside `_CHECKED_WALKS`, same imports and
   helpers) builds a `Run` whose `RunConfig(check=CheckConfig(commands=["chk --all"], max_fixes=3, protected=[]), task_edits={"name": "task", "remove": ["validate_plan"]})`
   and walks `task`, `integrate` and `repair` through `WorkflowSubtaskWalker`, printing each recorded command's
   `workflow` and `task_edits`. Asserted:
   `{"task": ["task", {"name": "task", "remove": ["validate_plan"]}], "integrate": ["integrate", None], "repair": ["repair", {"name": "task", "remove": ["validate_plan"]}]}`.
   A second run with `task_edits` `None` prints `None` for all three. Fails today: `task` and `repair` carry `None`.

The existing tests that pin today's walker (`test_a_task_walk_carries_the_run_s_checker_and_an_integrate_walk_carries_none`,
`test_a_repair_walk_carries_the_run_s_checker_and_the_seeded_report_and_is_never_resumed`) stay green untouched.

#### 6. Review focus (inputs the tests above must not let break)

1. A refused problem keyed `""`: `workflow.task`, never `workflow.task.` (test 1).
2. Exactly one refused problem: the singular wording the `Invalid` case uses (test 2).
3. A profile with a checker whose flow is judged without the cap would refuse a flow anchored on `recheck`: the cap is
   sent (test 5).
4. An `Invalid` or `Unreadable` profile never reaches the workflow (test 6); a profile with no edits never builds the
   workflow controller (test 3, `workflow=None`).
5. An integrate walk of a run with a flow carries none (test 7), so `integrate`'s digest and binding stay the bundled
   ones.

#### 7. Out of scope

- `profile check` judging every flow, keys `workflow.<name>`, `unlit run --workflow`: card 07.3.6.
- `unlit workflow show`: card 07.3.7. Printing `warnings` (a flow with `verify = false`) from `profile check` (revised
  spec 7.3, line 295): not this card; with no task naming it here, the output of an accepted flow stays the `Checked`
  output.
- The done comment: card 07.3.8. The end-to-end acceptance file `tests/acceptance/test_workflow_profile.py`: card
  07.3.4. Docs and `docs/project/engine-deviations.md`: card 07.3.5.
- Any change to `bootstrap/app.py`, any new file or class under `unlit/bootstrap/`, any file under
  `unlit/modules/workflow/adapters/bundles/`, anything under `tests/scenario/`.

#### 8. Constraints inherited

- No declaration, no difference: with no `[workflow]` table the walk's binding, the events, the run row,
  `Profile.as_document` and the output of `unlit profile check` are unchanged (revised spec 11, lines 375-378).
- Nothing new in `bootstrap/`; only the walker's lines this card names change (revised spec 9, lines 320-321).
- Frozen: the envelope, the exit codes, every existing refusal and help text (card footer; first design 10,
  lines 383-384).
- No `#` comments in `unlit/` or `tests/`; docstrings state the contract only; never loosen a guard, gate or test.
- Gates, all green at the end: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`; run tests with
  `export TMPDIR=/home/mtts/.cache/ur-tmp`.
- One commit for the card: `cli: profile check judges the workflow table; the walk carries a run's edits`, whose body
  says that `walk_repair` also carries the flow because the landed `WalkSubtask` contract reads it on `repair` (2.2).

</details>

## Global Constraints

- With no `[workflow]` table nothing observable changes: no walk carries a flow, `profile check` asks nothing of the workflow module (`workflow_controller(ctx)` is not even called) and prints byte for byte what it prints today.
- Nothing new in `bootstrap/`: no new file, no new class; only the walker lines this card names change. No change to `bootstrap/app.py`, `unlit/modules/workflow/adapters/bundles/`, or `tests/scenario/`.
- Frozen: the envelope, the exit codes, every existing refusal and help text. No existing test changes.
- No `#` comments in `unlit/` or `tests/` (tool directives such as `# noqa` stay). Docstrings state the contract only.
- Never loosen the profile, a guard, a gate or an existing test. Nothing skipped or marked xfail; no test asserts on the wall clock.
- Gates, all green at the end: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`. Run tests with `export TMPDIR=/home/mtts/.cache/ur-tmp`.
- One commit for the card: `cli: profile check judges the workflow table; the walk carries a run's edits`, whose body says that `walk_repair` also carries the flow because the landed `WalkSubtask` contract reads it on `repair` (spec 2.2).
- Refused-problem key rule (the same as 07.3.1's in `run_flags_service.py:88-96`): `"workflow.task" + ("." + key if key else "")`.
- Cap rule: `profile.check_max_fixes` when `profile.check_commands` is not empty, else `None`.

## Review Focus

1. A refused problem keyed `""` is keyed `workflow.task`, never `workflow.task.` — pinned by Task 1 test `test_check_prints_a_refused_declaration_as_an_invalid_profile`.
2. Exactly one refused problem uses the singular wording the `Invalid` case uses (`"1 problem in unlit.toml"`) — Task 1 test `test_check_prints_one_refused_problem_in_the_singular`.
3. A profile with a checker must be judged with its cap, or a flow anchored on `recheck` would be refused — Task 1 test `test_check_asks_with_the_profiles_fix_cap_when_it_names_a_checker`.
4. An `Invalid` or `Unreadable` profile never reaches the workflow, and a profile with no edits never even builds the workflow controller (`workflow=None` still exits 0) — Task 1 tests `test_an_invalid_or_unreadable_profile_does_not_ask_the_workflow` and `test_check_of_a_profile_with_no_edits_does_not_ask_the_workflow`.
5. An `integrate` walk of a run with a flow carries none, so `integrate`'s digest and binding stay the bundled ones — Task 2 test `test_the_walker_hands_the_runs_edits_to_the_walk`.

## File map

- Modify `tests/cli/conftest.py` — `_Obj` gains `workflow`; `build(...)` gains keyword `workflow`.
- Modify `unlit/cli/dependencies.py` — add `workflow_controller(ctx)`.
- Modify `unlit/cli/commands/profile.py` — the `check` branch, a private `_invalid` printer, a private `_judged` asker.
- Modify `tests/cli/commands/test_profile.py` — six new tests (rendering tier).
- Modify `unlit/bootstrap/workflow_subtask_walker.py` — `self._task_edits`; `task_edits=` on `walk_task` and `walk_repair`; one docstring sentence.
- Modify `tests/acceptance/test_composition.py` — script `_EDITED_WALKS` and one test (acceptance tier).

---

### Task 1: `profile check` judges the flow `task`

**Files:**
- Modify: `tests/cli/conftest.py:30-84`
- Modify: `unlit/cli/dependencies.py` (whole file, 35 lines)
- Modify: `unlit/cli/commands/profile.py:1-49`
- Test: `tests/cli/commands/test_profile.py`

**Interfaces:**
- Consumes (landed): `Profile.task_edits -> dict[str, object] | None`, `Profile.check_commands: tuple[str, ...]`, `Profile.check_max_fixes: int` (`unlit.modules.profile.contract`); `DescribeWorkflows(max_fixes: int | None = None, task_edits: Mapping[str, object] | None = None)`, `WorkflowsDescribed(workflows: tuple[...])`, `TaskEditsRefused(problems: tuple[DeclarationProblem, ...])`, `DeclarationProblem(key: str, message: str)`, `DescribeWorkflowsResult` (all from `unlit.modules.workflow.contract`); `WorkflowController.describe_workflows(cmd) -> WorkflowsDescribed | TaskEditsRefused` (`unlit.modules.workflow.application.controller`); `ctx.obj.workflow` set by `bootstrap/app.py`.
- Produces: `unlit.cli.dependencies.workflow_controller(ctx: typer.Context) -> WorkflowController`; test fixture `client(profile=None, ..., workflow: WorkflowController | None = None)`.

- [ ] **Step 1: Give the test client a workflow controller**

In `tests/cli/conftest.py`, add the import after the `RunstoreController` import (line 34):

```python
from unlit.modules.workflow.application.controller import WorkflowController
```

Replace `_Obj` and the `client` fixture (lines 37-85) with:

```python
class _Obj:
    def __init__(self, version: str, profile: ProfileController | None, projects: ProjectsController | None,
                 board: BoardController | None, runstore: RunstoreController | None, runs: RunsController | None,
                 verify_json: str | None = None, argv_warnings: tuple[str, ...] = (),
                 workflow: WorkflowController | None = None) -> None:
        self.version = version
        self.profile = profile
        self.projects = projects
        self.board = board
        self.runstore = runstore
        self.runs = runs
        self.verify_json = verify_json
        self.argv_warnings = argv_warnings
        self.workflow = workflow


@pytest.fixture
def client():
    def build(profile: ProfileController | None = None, version: str = "0.0.0", projects: ProjectsController | None = None,
              board: BoardController | None = None, runstore: RunstoreController | None = None,
              runs: RunsController | None = None, verify_json: str | None = None,
              argv_warnings: tuple[str, ...] = (), workflow: WorkflowController | None = None):
        cli = Typer()
        root.register(cli)
        cli.add_typer(profile_commands.app, name="profile")
        prompt_commands.register(cli)
        projects_commands.register(cli)
        board_commands.register(cli)
        snapshot_commands.register(cli)
        cli.add_typer(issues_commands.app, name="issue")
        cli.add_typer(comments_commands.app, name="comment")
        cli.add_typer(documents_commands.app, name="doc")
        cli.add_typer(tags_commands.app, name="tag")
        cli.add_typer(refs_commands.app, name="ref")
        status_commands.register(cli)
        runs_commands.register(cli)
        events_commands.register(cli)
        logs_commands.register(cli)
        watch_commands.register(cli)
        backup_commands.register(cli)
        pause_commands.register(cli)
        cancel_commands.register(cli)
        reset_commands.register(cli)
        check_commands.register(cli)
        resume_commands.register(cli)
        run_commands.register(cli)
        return partial(
            CliRunner().invoke, cli,
            obj=_Obj(version, profile, projects, board, runstore, runs, verify_json, argv_warnings, workflow),
        )
    return build
```

Run: `export TMPDIR=/home/mtts/.cache/ur-tmp; timeout 600 uv run pytest -q tests/cli`
Expected: all pass (nothing calls the new argument yet).

- [ ] **Step 2: Write the six failing/pinning tests**

In `tests/cli/commands/test_profile.py`, replace the import block (lines 1-18) with:

```python
import json
from dataclasses import replace
from pathlib import Path
from unittest.mock import Mock

import pytest

from unlit.modules.profile.contract import (
    Checked,
    Exists,
    Explained,
    Invalid,
    Key,
    Problem,
    Profile,
    Refused,
    Unknown,
    Unreadable,
    Written,
)
from unlit.modules.workflow.contract import (
    DeclarationProblem,
    DescribeWorkflows,
    TaskEditsRefused,
    WorkflowsDescribed,
)
```

After the `_DEFAULTS = Profile(...)` definition (ends line 25), add:

```python

_EDITED = replace(_DEFAULTS, flows=(("task", {"name": "task", "remove": ["validate_plan"]}),))
```

Append at the end of the file:

```python


def _checked(profile: Profile) -> Mock:
    return Mock(check=lambda cmd: Checked(profile, True))


def _printed(profile: Profile) -> dict[str, object]:
    return {"ok": True, "data": {"path": "unlit.toml", "found": True, "profile": profile.as_document()}}


def test_check_prints_a_refused_declaration_as_an_invalid_profile(client):
    refused = TaskEditsRefused((DeclarationProblem("remove[0]", "names no step"), DeclarationProblem("", "bad")))
    result = client(_checked(_EDITED), workflow=Mock(describe_workflows=lambda cmd: refused))(["profile", "check"])

    assert (json.loads(result.output), result.exit_code) == ({"ok": False, "error": {
        "type": "ProfileInvalid",
        "message": "2 problems in unlit.toml",
        "problems": [
            {"key": "workflow.task.remove[0]", "message": "names no step"},
            {"key": "workflow.task", "message": "bad"},
        ],
    }}, 1)


def test_check_prints_one_refused_problem_in_the_singular(client):
    refused = TaskEditsRefused((DeclarationProblem("remove[0]", "names no step"),))
    result = client(_checked(_EDITED), workflow=Mock(describe_workflows=lambda cmd: refused))(["profile", "check"])

    assert (json.loads(result.output)["error"]["message"], result.exit_code) == ("1 problem in unlit.toml", 1)


def test_check_of_a_profile_with_no_edits_does_not_ask_the_workflow(client):
    workflow = Mock()
    asked = client(_checked(_DEFAULTS), workflow=workflow)(["profile", "check"])
    unbuilt = client(_checked(_DEFAULTS))(["profile", "check"])

    workflow.describe_workflows.assert_not_called()
    assert [(json.loads(each.output), each.exit_code) for each in (asked, unbuilt)] == [(_printed(_DEFAULTS), 0)] * 2


def test_check_prints_an_accepted_declaration_with_the_profile(client):
    workflow = Mock(describe_workflows=Mock(return_value=WorkflowsDescribed(())))
    result = client(_checked(_EDITED), workflow=workflow)(["profile", "check"])

    assert (json.loads(result.output), result.exit_code) == (_printed(_EDITED), 0)
    assert workflow.describe_workflows.call_count == 1


@pytest.mark.parametrize("commands, cap", [
    pytest.param(("chk",), 3, id="a profile that names a checker is judged with its fix cap"),
    pytest.param((), None, id="a profile with no checker is judged with no cap"),
])
def test_check_asks_with_the_profiles_fix_cap_when_it_names_a_checker(client, commands, cap):
    profile = replace(_EDITED, check_commands=commands, check_max_fixes=3)
    workflow = Mock(describe_workflows=Mock(return_value=WorkflowsDescribed(())))
    client(_checked(profile), workflow=workflow)(["profile", "check"])

    workflow.describe_workflows.assert_called_once_with(DescribeWorkflows(max_fixes=cap, task_edits=profile.task_edits))


@pytest.mark.parametrize("result, printed", [
    pytest.param(
        Invalid((Problem("run.colour", "is not a key of the profile"),)),
        {"ok": False, "error": {"type": "ProfileInvalid", "message": "1 problem in unlit.toml",
                                "problems": [{"key": "run.colour", "message": "is not a key of the profile"}]}},
        id="an invalid profile",
    ),
    pytest.param(
        Unreadable("line 3: expected a value"),
        {"ok": False, "error": {"type": "ProfileUnreadable", "message": "line 3: expected a value"}},
        id="an unreadable profile",
    ),
])
def test_an_invalid_or_unreadable_profile_does_not_ask_the_workflow(client, result, printed):
    workflow = Mock()
    shown = client(Mock(check=lambda cmd: result), workflow=workflow)(["profile", "check"])

    workflow.describe_workflows.assert_not_called()
    assert (json.loads(shown.output), shown.exit_code) == (printed, 1)
```

- [ ] **Step 3: Run the new tests to see the RED ones fail for the right reason**

Run: `export TMPDIR=/home/mtts/.cache/ur-tmp; timeout 600 uv run pytest -q tests/cli/commands/test_profile.py`
Expected:
- FAIL `test_check_prints_a_refused_declaration_as_an_invalid_profile` and `test_check_prints_one_refused_problem_in_the_singular`: the output is the `Checked` output (`ok` true, exit 0).
- FAIL `test_check_prints_an_accepted_declaration_with_the_profile`: `call_count` is 0.
- FAIL both cases of `test_check_asks_with_the_profiles_fix_cap_when_it_names_a_checker`: "Expected 'mock' to be called once. Called 0 times."
- PASS `test_check_of_a_profile_with_no_edits_does_not_ask_the_workflow` and both cases of `test_an_invalid_or_unreadable_profile_does_not_ask_the_workflow` (pins of today's value), and every pre-existing test.

- [ ] **Step 4: Add the `workflow_controller` dependency**

In `unlit/cli/dependencies.py`, add the import after the `RunstoreController` import (line 7):

```python
from unlit.modules.workflow.application.controller import WorkflowController
```

and add, after `runs_controller` (after line 27):

```python


def workflow_controller(ctx: typer.Context) -> WorkflowController:
    return ctx.obj.workflow
```

- [ ] **Step 5: Make `profile check` judge the flow**

In `unlit/cli/commands/profile.py`, replace lines 1-49 (imports through the end of `check`) with:

```python
from dataclasses import asdict
from pathlib import Path
from typing import NoReturn

import typer

from unlit.cli.dependencies import profile_controller, workflow_controller
from unlit.cli.terminal import fail, show
from unlit.modules.profile.contract import (
    Checked,
    CheckProfile,
    Exists,
    Explained,
    ExplainProfile,
    Invalid,
    NewProfile,
    Profile,
    Refused,
    Unknown,
    Unreadable,
    Written,
)
from unlit.modules.workflow.contract import DescribeWorkflows, DescribeWorkflowsResult, TaskEditsRefused

app = typer.Typer(help="The repository profile, unlit.toml.")

_FILE = "unlit.toml"
_FLOW_KEY = "workflow.task"
_Path = typer.Argument(Path(_FILE), readable=False, help="The profile file, or the folder holding it.")
_Folder = typer.Argument(Path("."), readable=False, help="The folder to write unlit.toml in.")
_Pretty = typer.Option(False, "--pretty", help="Print indented JSON.")


def _file(path: Path) -> Path:
    return path / _FILE if path.is_dir() else path


def _invalid(path: Path, problems: list[tuple[str, str]], pretty: bool) -> NoReturn:
    fail(
        "ProfileInvalid",
        f"{len(problems)} problem{'s' if len(problems) != 1 else ''} in {path}",
        pretty=pretty,
        problems=[{"key": key, "message": message} for key, message in problems],
    )


def _judged(ctx: typer.Context, profile: Profile) -> DescribeWorkflowsResult | None:
    edits = profile.task_edits
    if edits is None:
        return None
    cap = profile.check_max_fixes if profile.check_commands else None
    return workflow_controller(ctx).describe_workflows(DescribeWorkflows(max_fixes=cap, task_edits=edits))


@app.command()
def check(ctx: typer.Context, path: Path = _Path, pretty: bool = _Pretty) -> None:
    """Validate the profile and show the values in force."""
    path = _file(path)
    match profile_controller(ctx).check(CheckProfile(path)):
        case Checked(profile, found):
            judged = _judged(ctx, profile)
            if isinstance(judged, TaskEditsRefused):
                _invalid(path, [
                    (f"{_FLOW_KEY}.{p.key}" if p.key else _FLOW_KEY, p.message) for p in judged.problems
                ], pretty)
            show({"path": str(path), "found": found, "profile": profile.as_document()}, pretty=pretty)
        case Invalid(problems):
            _invalid(path, [(p.key, p.message) for p in problems], pretty)
        case Unreadable(reason):
            fail("ProfileUnreadable", reason, pretty=pretty)
```

Leave `explain` and `new` (old lines 52-72) unchanged. The docstring of `check` (its help text) is unchanged.

- [ ] **Step 6: Run the profile tests and the whole CLI tier**

Run: `export TMPDIR=/home/mtts/.cache/ur-tmp; timeout 600 uv run pytest -q tests/cli`
Expected: all PASS, including every pre-existing `test_check` case.

- [ ] **Step 7: Lint and architecture check**

Run: `uv run ruff check && uv run xarch check --strict`
Expected: both clean. If `xarch` reports a violation, fix it by its `fix:` line (never loosen the profile).

- [ ] **Step 8: Stage (no commit yet)**

The card is one commit, made at the end of Task 2.

```bash
git add tests/cli/conftest.py unlit/cli/dependencies.py unlit/cli/commands/profile.py tests/cli/commands/test_profile.py
```

---

### Task 2: the walker hands the run's flow to `task` and `repair`

**Files:**
- Modify: `unlit/bootstrap/workflow_subtask_walker.py:33-118`
- Test: `tests/acceptance/test_composition.py` (new script after `_CHECKED_WALKS`, which ends at line 338; new test after `test_a_task_walk_carries_the_run_s_checker_and_an_integrate_walk_carries_none`, lines 614-621)

**Interfaces:**
- Consumes (landed): `RunConfig.task_edits: dict[str, Any] | None`, `RunConfig(check=CheckConfig(...), task_edits=...)` (`unlit.modules.runs.contract`); `WalkSubtask.task_edits: Mapping[str, object] | None = None` (`unlit.modules.workflow.contract`); `SubtaskWalkError` (`unlit.modules.runs.domain.errors`), raised by the walker on `WalkRefused`.
- Produces: `WorkflowSubtaskWalker` whose `walk_task` and `walk_repair` send `WalkSubtask(..., task_edits=run.config.task_edits)` and whose `walk_integrate` sends `task_edits=None`.

- [ ] **Step 1: Write the failing acceptance test**

In `tests/acceptance/test_composition.py`, insert after the closing `)` of `_CHECKED_WALKS` (line 338) and before `_CHECKER`:

```python


_EDITED_WALKS = textwrap.dedent(
    """
    import json
    import sys
    from pathlib import Path
    from unlit.bootstrap.workflow_subtask_walker import WorkflowSubtaskWalker
    from unlit.kernel.stop import StopSignal
    from unlit.modules.runs.contract import Card, CheckConfig, Run, RunConfig, SubtaskRun
    from unlit.modules.runs.domain.errors import SubtaskWalkError
    from unlit.modules.workflow.contract import WalkRefused
    STORY, CARD = "0b1f5c7e-3a52-4d6a-9c41-7e2d8f9a1b30", "6215a331-2bbe-4093-b12c-242769c5049a"
    repo = Path(sys.argv[1])
    subtask = SubtaskRun(card_id=CARD, branch="m6/" + CARD[:8], base_branch="main", worktree_path=repo.parent / "wt")


    class Recording:
        def __init__(self):
            self.commands = []

        def walk_subtask(self, cmd):
            self.commands.append(cmd)
            return WalkRefused(None, "recorded")


    def walked(task_edits):
        run = Run(
            id="20261208T090000Z-c3c3c3c3", workflow="task", repo_dir=repo, base_branch="main", branch_prefix="m6",
            status="started", started_at="2026-12-08T09:00:00Z",
            config=RunConfig(check=CheckConfig(commands=["chk --all"], max_fixes=3, protected=[]), task_edits=task_edits),
        )
        workflow = Recording()
        walker = WorkflowSubtaskWalker(workflow, run, repo.parent / "run")
        walks = {
            "task": lambda: walker.walk_task(
                story_id=STORY, subtask=subtask, repo_dir=repo, commands=(),
                card=Card(id=CARD, title="Do it", status="todo", parent_id=STORY),
                parent_story=Card(id=STORY, title="Story", status="in_progress"),
                extra_context={}, stop=StopSignal(), resume_from=None,
            ),
            "integrate": lambda: walker.walk_integrate(
                story_id=STORY, subtask=subtask, repo_dir=repo, commands=(), extra_context={}, stop=None,
                resume_from=None,
            ),
            "repair": lambda: walker.walk_repair(
                story_id=STORY, subtask=subtask, repo_dir=repo, commands=(), extra_context={}, stop=None,
            ),
        }
        sent = {}
        for name, walk in walks.items():
            try:
                walk()
            except SubtaskWalkError:
                pass
            cmd = workflow.commands[-1]
            sent[name] = [cmd.workflow, cmd.task_edits]
        return sent


    print(json.dumps({
        "edited": walked({"name": "task", "remove": ["validate_plan"]}),
        "plain": walked(None),
    }), flush=True)
    """
)
```

Insert after `test_a_task_walk_carries_the_run_s_checker_and_an_integrate_walk_carries_none` (which ends at line 621):

```python


def test_the_walker_hands_the_runs_edits_to_the_walk(tmp_path: Path) -> None:
    walks = json.loads(finished(child(_EDITED_WALKS, str(tmp_path / "repo"))))

    flow = {"name": "task", "remove": ["validate_plan"]}
    assert walks == {
        "edited": {"task": ["task", flow], "integrate": ["integrate", None], "repair": ["repair", flow]},
        "plain": {"task": ["task", None], "integrate": ["integrate", None], "repair": ["repair", None]},
    }
```

- [ ] **Step 2: Run it to see it fail**

Run: `export TMPDIR=/home/mtts/.cache/ur-tmp; timeout 600 uv run pytest -q tests/acceptance/test_composition.py -k "edits_to_the_walk"`
Expected: FAIL on the assertion: `"edited"` shows `["task", null]` and `["repair", null]` where the flow is expected (the child exits 0; only the comparison fails).

- [ ] **Step 3: Carry the flow in the walker**

In `unlit/bootstrap/workflow_subtask_walker.py`:

Replace the class docstring (lines 34-38) with:

```python
    """`SubtaskWalker` over the `workflow` module's controller, bound to the run `run` whose folder is `folder`: every
    walk records into that run and runs its agents with `run.config`'s launcher, harness map, timeouts and limit wait.
    Every `task` and `repair` walk carries `run.config.check` as its checker: its commands, its `max_fixes` and its
    protected paths; with no checker, and on every `integrate` walk, the walk carries none, and the workflow refuses a
    `repair` walk that carries none. A `repair` walk always starts at its first phase. Every `task` and `repair` walk
    carries `run.config.task_edits` as its flow; an `integrate` walk carries none."""
```

After line 50 (the closing `)` of `self._agents = AgentSettings(...)`), add:

```python
        self._task_edits = config.task_edits
```

In `walk_task`, replace lines 87-92 with:

```python
        summary = self._walked(WalkSubtask(
            workflow="task", story_id=story_id, subtask=subtask, repo_dir=repo_dir, run=self._place,
            agents=self._agents, commands=commands, card=_card(card), parent_story=_card(parent_story),
            extra_context=extra_context, stop=stop, resume_from=None if resume_from is None else _saved(resume_from),
            check_commands=self._check_commands, max_fixes=self._max_fixes, protected=self._protected,
            task_edits=self._task_edits,
        ))
```

In `walk_repair`, replace lines 114-118 with:

```python
        summary = self._walked(WalkSubtask(
            workflow="repair", story_id=story_id, subtask=subtask, repo_dir=repo_dir, run=self._place,
            agents=self._agents, commands=commands, extra_context=extra_context, stop=stop, resume_from=None,
            check_commands=self._check_commands, max_fixes=self._max_fixes, protected=self._protected,
            task_edits=self._task_edits,
        ))
```

`walk_integrate` is not touched.

- [ ] **Step 4: Run the walker tests**

Run: `export TMPDIR=/home/mtts/.cache/ur-tmp; timeout 600 uv run pytest -q tests/acceptance/test_composition.py -k "walk"`
Expected: PASS, including the untouched `test_a_task_walk_carries_the_run_s_checker_and_an_integrate_walk_carries_none` and `test_a_repair_walk_carries_the_run_s_checker_and_the_seeded_report_and_is_never_resumed`.

- [ ] **Step 5: Run all three gates**

Run:
```bash
export TMPDIR=/home/mtts/.cache/ur-tmp
timeout 1800 uv run pytest -q
uv run ruff check
uv run xarch check --strict
```
Expected: all three green. Fix any failure in the code this card touched; never edit an existing test, the profile or a guard.

- [ ] **Step 6: Commit the card**

```bash
git add tests/cli/conftest.py unlit/cli/dependencies.py unlit/cli/commands/profile.py tests/cli/commands/test_profile.py \
        unlit/bootstrap/workflow_subtask_walker.py tests/acceptance/test_composition.py
git commit -m "$(cat <<'EOF'
cli: profile check judges the workflow table; the walk carries a run's edits

unlit profile check sends a profile's flow task to the workflow module, with
the checker's max_fixes when the profile names a checker, and prints a refused
flow as ProfileInvalid with keys under workflow.task. A profile with no flow
never asks the workflow and prints what it printed before.

WorkflowSubtaskWalker hands run.config.task_edits to every task walk and, unlike
the card's text, to every repair walk too: the landed WalkSubtask contract reads
task_edits on repair (the flow's fix and recheck, and its prompt files join the
protected paths), and the run's recorded repair digest is already the composed
one. An integrate walk carries none.

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
EOF
)"
```

---

## Self-review (done)

- Spec 1.1 / 3.1 → Task 2 (attribute, `task` and `repair` carry, `integrate` untouched, docstring sentence, `None` default unchanged pinned by the `"plain"` row).
- Spec 1.2 / 3.2 / 3.3 / 3.4 → Task 1 (dependency, branching table, cap rule, one read of `task_edits`, shared `_invalid` helper, key rule, `Invalid`/`Unreadable` untouched, help text untouched, test client).
- Spec 1.3 / 8 → Task 1 test 3 (`workflow=None` still exit 0) and Task 2 `"plain"` row.
- Spec 4 error table → tests 1, 2, 3, 5, 6; "flow accepted only with a checker" / "same flow with no checker" are the two cases of test 5 (the judgment itself is the workflow module's, already pinned there).
- Spec 5 tests 1-7 → all present, with the names the spec gives; no existing test changes.
- Names checked against code: `DescribeWorkflowsResult`, `TaskEditsRefused`, `WorkflowsDescribed`, `DeclarationProblem`, `DescribeWorkflows` exported from `unlit.modules.workflow.contract`; `Profile` exported from `unlit.modules.profile.contract`; `SubtaskWalkError` in `unlit.modules.runs.domain.errors`.
<!-- task-pipeline: validated -->
