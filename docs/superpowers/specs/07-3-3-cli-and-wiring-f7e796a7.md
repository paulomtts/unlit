# 07.3.3 cli and wiring: the walk carries the edits, and `profile check` judges them

Card `f7e796a7`, story S3 of M07. Plan: Task 10 of `m07-spec:docs/superpowers/plans/2026-12-08-phase-07-workflow-in-profile.md`
(lines 707-763). First design: `m07-spec:docs/superpowers/specs/2026-12-08-phase-07-workflow-in-profile-design.md`,
section 9.1 last point (lines 331-334) and section 9.3 (lines 366-373). The revised plan
(`docs/repository-roles-spec:docs/superpowers/plans/2026-12-08-phase-07-revised.md`, lines 534-537) says this card
stands, judging the flow `task` only; card 07.3.6 makes `profile check` judge every flow and key problems by the flow's
name. The revised design (`docs/repository-roles-spec:docs/superpowers/specs/2026-12-08-phase-07-revised-design.md`)
is called **the revised spec** below.

## 1. What this card makes true

1. A run's flow reaches the walks that read it: the `WalkSubtask` that `WorkflowSubtaskWalker` builds for a `task`
   walk, and for a `repair` walk, carries the run's `config.task_edits`; an `integrate` walk carries none (first
   design 9.2 last point, lines 359-360; 9.3, lines 368-371; revised spec section 9, lines 320-321: "the two lines
   07.3.1 and 07.3.3 name there stay the only changes").
2. `unlit profile check` judges the flow `task` with the workflow module before it prints a profile as valid: a flow
   the workflow refuses is printed as the same `ProfileInvalid` envelope a malformed file gets (first design 6.2,
   line 245; 9.1, lines 331-334).
3. With no `[workflow]` table nothing observable changes: no walk carries a flow, `profile check` asks nothing of the
   workflow module and prints byte for byte what it prints today (revised spec section 11, lines 375-378).

## 2. The landed shape (the code wins)

Everything this card consumes is landed on this base; names differ from the first plan in one place, and one rule of
the card's text is changed by the landed contract (2.2).

### 2.1 Used as is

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

### 2.2 `repair` carries the flow (a change to the card's text)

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

## 3. Observable behavior

### 3.1 The walker (`unlit/bootstrap/workflow_subtask_walker.py`)

1. The constructor keeps the run's `config.task_edits` beside `self._agents` (one attribute; no new class, no new
   file, no new import beyond what the line needs).
2. `walk_task` builds its `WalkSubtask` (`:87-92`) with `task_edits=` that value; every other field is unchanged.
3. `walk_repair` builds its `WalkSubtask` (`:114-118`) with `task_edits=` that value; every other field is unchanged.
4. `walk_integrate` (`:67-71`) is untouched: its `WalkSubtask.task_edits` is `None` whatever the run holds.
5. With `config.task_edits` `None`, every `WalkSubtask` the walker builds is equal to today's (the default of the
   field is `None`).
6. The class docstring states the new contract in one sentence: every `task` and `repair` walk carries the run's
   `config.task_edits` as its flow; an `integrate` walk carries none. No other docstring changes.

### 3.2 `cli/dependencies.py`

`workflow_controller(ctx: typer.Context) -> WorkflowController` returns `ctx.obj.workflow`, written like its
neighbours (`profile_controller` and the rest), importing `WorkflowController` from
`unlit.modules.workflow.application.controller`.

### 3.3 `unlit profile check [PATH] [--pretty]`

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

### 3.4 The test client (`tests/cli/conftest.py`)

`_Obj` gains a `workflow` attribute and `build(...)` gains a keyword `workflow: WorkflowController | None = None`,
handed to `_Obj`. Every existing call of `client(...)` keeps working unchanged (the new argument is keyword-only in
use and defaults to `None`).

## 4. Error paths

| Input | Answer |
|---|---|
| A flow `task` whose document the workflow refuses (unknown step, removing a bookkeeping step, a malformed table) | `ProfileInvalid`, exit 1, problems keyed `workflow.task.<key>` |
| A refused problem with the key `""` | keyed `workflow.task` (no trailing dot) |
| A profile with no `[workflow]` table, or a `[workflow.task]` table that wrote no key | no workflow call; today's output |
| A profile that is `Invalid` (its own problems, including a malformed `workflow` table `profile` itself catches) | today's envelope; the workflow is not asked |
| A flow accepted only with a checker (an anchor on a check phase) in a profile with `[check]` | asked with `max_fixes = check.max_fixes`; accepted; today's `Checked` output |
| The same flow in a profile with no checker | asked with `max_fixes = None`; refused as the workflow refuses it |

## 5. Tests

Tests first: each is written before its code and fails for the reason named; then the code makes it pass. No existing
test changes (no pin of this card turns). Nothing is skipped or marked as expected to fail; no test asserts on the
wall clock.

### 5.1 Rendering tier, `tests/cli/commands/test_profile.py`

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

### 5.2 Acceptance tier, `tests/acceptance/test_composition.py`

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

## 6. Review focus (inputs the tests above must not let break)

1. A refused problem keyed `""`: `workflow.task`, never `workflow.task.` (test 1).
2. Exactly one refused problem: the singular wording the `Invalid` case uses (test 2).
3. A profile with a checker whose flow is judged without the cap would refuse a flow anchored on `recheck`: the cap is
   sent (test 5).
4. An `Invalid` or `Unreadable` profile never reaches the workflow (test 6); a profile with no edits never builds the
   workflow controller (test 3, `workflow=None`).
5. An integrate walk of a run with a flow carries none (test 7), so `integrate`'s digest and binding stay the bundled
   ones.

## 7. Out of scope

- `profile check` judging every flow, keys `workflow.<name>`, `unlit run --workflow`: card 07.3.6.
- `unlit workflow show`: card 07.3.7. Printing `warnings` (a flow with `verify = false`) from `profile check` (revised
  spec 7.3, line 295): not this card; with no task naming it here, the output of an accepted flow stays the `Checked`
  output.
- The done comment: card 07.3.8. The end-to-end acceptance file `tests/acceptance/test_workflow_profile.py`: card
  07.3.4. Docs and `docs/project/engine-deviations.md`: card 07.3.5.
- Any change to `bootstrap/app.py`, any new file or class under `unlit/bootstrap/`, any file under
  `unlit/modules/workflow/adapters/bundles/`, anything under `tests/scenario/`.

## 8. Constraints inherited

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
