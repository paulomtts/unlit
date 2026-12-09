# 07.1.8 workflow: the flow's task, described, explained and walked

Card `7e56f18c-0bae-48f3-a5f8-ee3c27669377`, subtask of story S1 (`0a652892`). Plan: card 07.1.8 (plan
`docs/superpowers/plans/2026-12-08-phase-07-revised.md`, lines 416-454, on `docs/repository-roles-spec`, commit
`041e8e1b`). Parent design: `docs/superpowers/specs/2026-12-08-phase-07-revised-design.md` (**the parent spec**, same
commit), sections 5 point 7 (lines 190-191), 7.3 (lines 289-298), 9 (lines 318-356, "The contract" at 345-347) and
10 (lines 358-371); the contracts that hold, section 11 (lines 373-394); review focus 6 of the plan (lines 71-72).

## 1. What it delivers

The flow a run carries (`task_edits`, the one document `profile` hands on, every `prompt` written as
`{"path", "text"}`) reaches the three use cases of `workflow` that need it:

- **described**: `DescribeWorkflows` takes the flow and describes its `task` and `repair`;
- **explained**: a new query, `ExplainTask`, answers one `FlowLine` per phase of the flow's `task`, what it leaves out,
  its warnings and its digest (what `unlit workflow show` of card 07.3.7 prints);
- **walked**: `WalkSubtask` takes the flow; the walk builds `task` and `repair` from it, warns once when the flow does
  not verify, and protects the flow's prompt files from the fixer.

Everything below `DeclaredWorkflowsService.task/explain/repair/describe(…, edits)` is built (cards 07.1.5 to 07.1.7,
07.1.9 to 07.1.12); this card adds the contract, the controller's three answers, the `FlowLine` rule and the walk's
use of the flow. With no flow (`task_edits=None`, every new field's default) nothing changes: the parent spec's
section 11 ("No declaration, no difference").

## 2. What the code says that the card's text does not (the code wins; say so in the commit message)

1. `phase_role` is `phase_role(phase, base: RoleBundle, default_harness: str)`, with `base_role(phase, bundles)`
   beside it (`application/logic/phase_role.py`), not the plan's `phase_role(phase, load, bundles, default_harness)`.
   A line's role is `phase_role(phase, roles.load(base_role(phase, roles.names())), "")`: the harness only maps a
   `model` into the policy, which `text` never reads, so `""` is passed and nothing reads a launcher.
2. A phase holds only a prompt's **text** (`AgentPhase.prompt`); the **path** survives only in the plan's tables
   (`FlowPlan.tables[i]["prompt"] == {"path", "text"}`). So `FlowLine.prompt` and the protected prompt paths are read
   from the plan that `DeclaredWorkflowsService.explain` answers, never from the `Workflow`.
3. The walk's warning (`… so no suite ran on <branch>`) is not `compose_flow`'s plan warning (`… so no suite runs on a
   subtask`, `compose_flow.py:27`). Both stay: the plan's is in `TaskExplained.warnings`; the walk's is in the
   subtask summary.
4. `DeclarationProblem` and `LeftOut` are defined in `domain/declaration.py`. They stay defined there (one class
   each) and `domain/published.py` re-exports them, as it re-exports every published record (`from X import Y as Y`).
   `FlowLine` is new: defined in `domain/declaration.py` beside `LeftOut`, re-exported the same way.
5. `WorkflowDeclarationError` subclasses `ValueError`, not `EngineError`: today it would escape `walk_subtask`
   unanswered. The new `except` clause is what answers it.
6. **Deviation from the card's text (parent spec wins, section 5 point 7, line 190):** the prompt paths are appended
   to `protected` for a `repair` walk with edits too, not only for a `task` walk. `repair` is the walk whose only
   agent is the fixer, which `protected` exists to hold; the card's "each only for a `task` walk" would leave the
   fixer free to change a prompt file exactly when it runs alone. The no-verification warning stays `task`-only.

## 3. Observable behavior

### 3.1 The contract (`unlit/modules/workflow/contract/`)

Commands (`commands.py`):

- `DescribeWorkflows(max_fixes: int | None = None, task_edits: Mapping[str, object] | None = None)`.
  `DescribeWorkflows() == DescribeWorkflows(max_fixes=None, task_edits=None)`.
- `WalkSubtask` gains, as its last field, `task_edits: Mapping[str, object] | None = None`. The docstring adds: with
  `task_edits`, `task` and `repair` are those the flow composes into; `integrate` ignores it.
- `ExplainTask(max_fixes: int | None = None, task_edits: Mapping[str, object] | None = None)`, frozen dataclass.

Results (`results.py`):

- `TaskEditsRefused(problems: tuple[DeclarationProblem, ...])`: the flow does not resolve; every problem, in the order
  `WorkflowDeclarationError.problems` holds them.
- `DescribeWorkflowsResult = WorkflowsDescribed | TaskEditsRefused`.
- `TaskExplained(flow: tuple[FlowLine, ...], left_out: tuple[LeftOut, ...], warnings: tuple[str, ...], digest: str)`.
- `ExplainTaskResult = TaskExplained | TaskEditsRefused`.

Published records (`domain/published.py`, re-exported by `contract/__init__.py` and listed in its `__all__`):
`DeclarationProblem`, `LeftOut`, `FlowLine`. Also exported from `contract`: `ExplainTask`, `TaskEditsRefused`,
`TaskExplained`, `DescribeWorkflowsResult`, `ExplainTaskResult`.

`FlowLine` (frozen dataclass), one phase of the composed `task`:

| Field | Type | Agent phase | Own command step (`step` `run_commands`) | Engine step (any other `Step`) |
|---|---|---|---|---|
| `name` | `str` | the phase name | the phase name | the phase name |
| `kind` | `str` | `"agent"` | `"command"` | `"engine"` |
| `does` | `str` | `phase.role` | the table's `args.step_commands` joined by `" && "` | the table's `step` word (`ensure_worktree`, `set_card_status`, `run_suite`, …) |
| `prompt` | `str \| None` | the table's `prompt["path"]` when the table has a `prompt`, else `"built-in"` | `None` | `None` |
| `model` | `str \| None` | `phase.model` | `None` | `None` |
| `minutes` | `float \| None` | `phase.limit` in minutes (`limit.total_seconds() / 60`), `None` with no limit | `None` | `None` |
| `inputs` | `tuple[str, ...]` | `phase.inputs` | `()` | `()` |
| `blocks` | `bool` | `phase.blocks` | `not phase.best_effort` | `not phase.best_effort` |
| `on_fail` | `str \| None` | `phase.on_fail.phase`, `None` with none | the same | the same |
| `notes` | `tuple[str, ...]` | `phase.notes` | `()` | `()` |
| `text` | `str \| None` | the standing text (below) | `None` | `None` |

**The standing text** of an agent phase is what its every brief holds before the rendered inputs, plus its engine
notes, joined as `compose_brief` joins parts: with `role` the bundle of point 2.1, the parts are `role.system` (left
out when it is only newlines), `PROCESS_SAFETY_BLOCK`, one `METHODOLOGY_HEADING_PREFIX + filename + "\n" + body` per
methodology file in the bundle's order, `INSTRUCTIONS_HEADING + "\n" + instructions` when `phase.instructions` is not
blank, and `engine_notes(phase.notes)` when it is not `None`; each part stripped of leading and trailing newlines,
joined by one blank line (`"\n\n"`), ending in one `"\n"`. So a built-in step with its built-in prompt starts with its
bundle's `system.md`; a step with the repository's prompt starts with that prompt's text and has no methodology part.

### 3.2 `WorkflowController.describe_workflows(cmd: DescribeWorkflows) -> DescribeWorkflowsResult`

- `cmd.task_edits is None`: today's `WorkflowsDescribed`, equal for equal `max_fixes` (no existing test changes).
- With `task_edits`: `WorkflowsDescribed(self._workflows.describe(cmd.max_fixes, cmd.task_edits))`: `task` is the
  flow's (its digest and agent phases, an own agent step among them), `integrate` unchanged, `repair` the flow's when
  `max_fixes` is given.
- A `WorkflowDeclarationError` becomes `TaskEditsRefused(tuple(error.problems))`. Any other exception propagates.

### 3.3 `WorkflowController.explain_task(cmd: ExplainTask) -> ExplainTaskResult`

- `TaskExplained` of `DeclaredWorkflowsService.explain(cmd.max_fixes, cmd.task_edits)`: one `FlowLine` per phase of the
  workflow, in its order, each built from the phase and the plan's table of the same name (§3.1); `left_out` and
  `warnings` the plan's; `digest` the workflow's `digest()`.
- With no `task_edits`: the built-in `task` (fourteen lines `worktree, explore, mark_in_progress, plan_check, spec,
  validate_spec, plan, validate_plan, mark_validated, docs_commit, implement, review, verify, mark_done`; seventeen
  with `check, fix, recheck` before `verify` when `max_fixes` is set), `left_out == ()`, `warnings == ()`, the digest
  `1c951e88bc6d72dadcb5d3a4b18f58f9c9f75ac47302fdaaadea4d347314de62` for `max_fixes=None`. Every agent line's
  `prompt` is `"built-in"`, `notes == ()`, `text` starts with `roles.load(role).system`.
- The parent spec's section 1 flow (`steps = ["explore", "implement", "security_review"]`, `[step.security_review]`
  `prompt = {"path": ".unlit/prompts/security.md", "text": …}`, `blocks = true`, `on_fail = "implement"`) answers seven
  lines: `worktree` (engine, `ensure_worktree`), `explore` (agent, `explorer`, `built-in`), `mark_in_progress`
  (engine, `set_card_status`, `blocks` false), `implement` (agent, `coder`, `built-in`), `security_review` (agent,
  `does` `security_review`, `prompt` `.unlit/prompts/security.md`, `blocks` true, `on_fail` `implement`, `notes`
  `("one_shot",)`, `text` starting with the prompt's text and holding the `## Engine notes` section), `verify`
  (engine, `run_suite`), `mark_done` (engine, `set_card_status`, `blocks` false); `warnings == ()`.
- `verify = false` gives the plan's warning `no verification: this flow has no verify step, so no suite runs on a
  subtask`; `remove = ["spec", "plan"]` lists `LeftOut("validate_spec", "spec")` and `LeftOut("validate_plan", "plan")`.
- A `WorkflowDeclarationError` becomes `TaskEditsRefused(tuple(error.problems))`. A `RoleBundleError` loading a role
  for `text` (possible only with no flow, since a flow's roles are checked while it is built) and any other exception
  propagate.
- The line-building rule is pure (`application/logic/`, §5); the controller method does more than forward (it builds
  the answer and catches), so `xarch check --strict` accepts it.

### 3.4 `WorkflowController.walk_subtask(cmd: WalkSubtask)`

Every existing answer stays. One more: a `WorkflowDeclarationError` raised while the walk builds its workflow becomes
`WalkRefused(None, f"the run's recorded flow no longer resolves: {error}")`, `{error}` the error's text (`<key>:
<message>` joined by `"; "`); nothing is recorded, run or asked of git. The docstring names this answer.

### 3.5 `WalkService.walk(cmd)`

- **The workflow.** `task`: `self._workflows.explain(cmd.max_fixes if cmd.check_commands else None, cmd.task_edits)`
  when `cmd.task_edits` is not `None` (the workflow and its plan), else today's `task(...)`. `repair`:
  `self._workflows.repair(cmd.max_fixes, cmd.task_edits)` (after today's no-checker refusal). `integrate`: unchanged,
  `task_edits` not read. A `WorkflowDeclarationError` propagates before anything is recorded, run or asked of git.
- **The digest** a resume is judged by is that workflow's: a checkpoint saved under one flow and resumed under another
  (or under none) raises `CheckpointMismatch`, answered `CheckpointMismatched` with `mismatch_message`'s text.
- **Protected prompt paths.** When `cmd.check_commands` is not empty (the binding holds `protected`) and
  `cmd.task_edits` is not `None`, for a `task` or a `repair` walk (§2 point 6): `binding["protected"]` is
  `protected_entries(cmd.protected)` followed by the `path` of every table of the flow's plan that has a `prompt`
  (own steps and built-in steps alike, `fix` included), in plan order, each normalized as `protected_entries` does and
  each once (a path already in the list is not repeated). The plan for a `repair` walk is
  `explain(cmd.max_fixes, cmd.task_edits)`'s. With no `task_edits`, the binding is today's, byte for byte.
- **No verification.** For a `task` walk with `task_edits` whose workflow has no phase named `verify`, the summary's
  warnings end with exactly one `f"no verification: this flow has no verify step, so no suite ran on
  {cmd.subtask.branch}"`, whatever the walk's end (`done`, `escalated`, `stopped`), after the engine's and the agent
  runner's warnings. Never for `integrate` or `repair`, never with no `task_edits`, never when `verify` is there.
- With `task_edits=None` everything is today's: the workflow, its digest, the binding, the events, every brief.

### 3.6 What walking a flow does (built by earlier cards, pinned here end to end)

- **The quick flow** (`remove = ["spec", "validate_spec", "plan", "validate_plan"]`) walks to `done`: phases `worktree,
  explore, mark_in_progress, implement, review, verify, mark_done`; the launcher ran `explorer, coder, reviewer`.
- **A blocking own step** (`blocks = true`, `on_fail = "implement"`) answering `{"ok": false, "feedback": F}` once:
  `implement` runs twice, its second brief holds `F`, and the walk ends `done`. Answering `ok: false` every time: after
  `max_loops` (default 1) the walk ends `escalated` at that step, its reason holding `F`.
- **An advisory step** (`blocks = false`) never stops the card (plan review focus 6). Each way the walk ends `done`:
  an agent step answering `ok: false` (no warning); a bad answer (not JSON for `StepResult`) and a harness error
  (each: one warning `advisory step '<name>' failed: <detail>`); a command step whose command exits 1 (no warning:
  the step answered `ok: false`); a command step whose command cannot start (one warning `best-effort phase '<name>'
  failed: <detail>`). Should any of these stop the walk, this card fixes it inside `workflow` and adds a section to
  `docs/project/engine-deviations.md`; read today, `workflow_compiler.py:159-182` and `:226-229` already hold it.
- **A command step** runs each command in the worktree (`cwd` the subtask's worktree), split by `shlex`, logged as the
  suite is, and pools `{"ok", "feedback"}`.
- **A spec with no plan** (`steps = ["explore", "spec", "implement", "review"]`): `docs_commit` commits the spec only,
  with the spec's hash as the `Plan-Hash` trailer; `review`'s gate counts the commits tagged with it; the walk ends
  `done`.
- **A suiteless flow without `explore`** (`remove = ["explore"]`, `cmd.commands == ()`): the verification gate sits
  on `worktree`, so the walk ends `escalated` at `worktree` and no agent is launched.
- **Two flows in one process**: two walks through one controller with different flows each run their own phases
  (the second's own step runs; the first's is not in it), neither compiled workflow leaking into the other although
  both are named `task`.

## 4. Error paths

| Input | Answer |
|---|---|
| `DescribeWorkflows(task_edits=<a flow that does not resolve>)` | `TaskEditsRefused(problems)`, the problems of the first failing stage (form, composition, phase, whole workflow), as `task` raises them |
| `ExplainTask(task_edits=<the same>)` | the same `TaskEditsRefused` |
| `WalkSubtask(task_edits=<the same>)`, `task` or `repair` | `WalkRefused(None, "the run's recorded flow no longer resolves: <text>")`; nothing recorded, launched or asked of git |
| `WalkSubtask(workflow="repair", check_commands=(), task_edits=…)` | today's `WalkRefused(None, REPAIR_NEEDS_CHECKER)`, judged before the flow is read |
| a resume saved under another flow's digest | `CheckpointMismatched(mismatch_message(...))`; nothing run or recorded |
| `cmd.protected` holding a bad entry, with a flow | the `ValueError` of `protected_entries`, as today (unchanged) |

## 5. Files

Run `uv run xarch where <path>` before creating each file.

- `unlit/modules/workflow/domain/declaration.py`: `FlowLine` (pure record, fields of §3.1, docstring the contract).
- `unlit/modules/workflow/domain/published.py`: re-export `DeclarationProblem`, `LeftOut`, `FlowLine`.
- `unlit/modules/workflow/contract/commands.py`, `contract/results.py`, `contract/__init__.py`: §3.1.
- `unlit/modules/workflow/application/logic/flow_lines.py` (new, pure): `flow_line(phase, table, role) -> FlowLine`
  (`role` the bundle for an agent phase, `None` otherwise) and `standing_text(role, instructions, notes) -> str`, or
  `standing_text` beside `compose_brief` in `logic/brief.py` if `xarch` prefers; `compose_brief`'s output does not
  change (no existing test of it changes).
- `unlit/modules/workflow/application/services/declared_workflows_service.py`: one method answering the flow's lines
  (it holds `self._roles`): `explain_task(max_fixes, edits) -> TaskExplained`, loading each agent phase's base bundle
  through `base_role`/`phase_role` (§2.1).
- `unlit/modules/workflow/application/controller.py`: `describe_workflows`, `explain_task`, `walk_subtask` (§3.2-3.4).
- `unlit/modules/workflow/application/services/walk_service.py`: §3.5.
- `tests/modules/workflow/walk_rig.py` may gain keyword parameters with defaults (extra runner answers for own command
  steps, a command that cannot start); existing callers stay untouched and green.

## 6. Tests

No test asserts on the wall clock; nothing is skipped; no existing test changes (`test_walk_task.py`,
`test_walk_resume.py`, `test_walk_checked.py`, `test_walk_exactly_once.py`, `test_describe_workflows.py`'s existing
tests stay green untouched). A refusal's test is written before its code and fails for the right reason; a pin of
today's value is written first and passes on untouched code.

**Unit** (`tests/modules/workflow/application/logic/test_flow_lines.py`, mirroring the new pure file; unit because
`flow_line` and `standing_text` read no port):

| Test | Proves |
|---|---|
| `test_an_engine_step_is_its_step_word` | `kind`, `does`, `prompt None`, `text None`, `blocks` from `best_effort` |
| `test_a_command_step_joins_its_commands` | `does == "a && b"`, `kind "command"` |
| `test_a_built_in_agent_step_is_built_in` | `prompt "built-in"`, `text` starts with the role's `system`, holds each methodology heading |
| `test_an_own_prompt_replaces_the_system_text_and_the_notes_follow` | `text` starts with the prompt text, no methodology, ends with the engine notes section and `"\n"` |
| `test_instructions_sit_after_the_methodology` | `INSTRUCTIONS_HEADING` part follows the last methodology part |
| `test_minutes_is_the_limit` | `limit=timedelta(minutes=45)` gives `45.0`; none gives `None` |

**Integration**, through the controller over the fakes (`tests/modules/workflow/application/`, `xarch where`'s tier
for that folder; integration because each test crosses controller, service and role files):

`test_describe_workflows.py` (added tests only):

| Test | Proves |
|---|---|
| `test_a_flow_is_described_with_its_task` | `DescribeWorkflows(task_edits=quick)` answers `WorkflowsDescribed` whose `task` digest is `service.task(None, quick).digest()`, agent phases `("explore", "implement", "review")`; with `max_fixes=2` its `repair` too |
| `test_a_flow_that_does_not_resolve_is_refused` | `TaskEditsRefused` with `read_flow`'s problem for `{"steps": ["worktree"]}` |
| `test_no_flow_is_today_s_answer` | `DescribeWorkflows() == DescribeWorkflows(task_edits=None)` and the answer equals today's (written first, passes on untouched code once the field exists) |

`test_explain_task.py` (new):

| Test | Proves |
|---|---|
| `test_the_owners_flow_line_for_line` | the seven lines of §3.3, each field |
| `test_the_built_in_flow_is_fourteen_lines` | names in order; agent lines' `text` start with `roles.load(role).system`; digest the pinned one; `left_out`/`warnings` empty |
| `test_a_checked_explain_is_seventeen_lines` | `max_fixes=2`: `check, fix, recheck` before `verify`; `recheck.on_fail == "fix"` |
| `test_what_the_flow_leaves_out_and_warns` | `remove = ["spec", "plan"]`, `verify = false` |
| `test_a_flow_that_does_not_resolve_is_refused` | `TaskEditsRefused`, problems as `WorkflowDeclarationError` holds them |

`test_walk_declared.py` (new, over `tests/modules/workflow/walk_rig.py`): the card's twelve tests,
`test_the_quick_flow_walks_to_done`, `test_a_blocking_step_sends_its_feedback_back_and_then_passes`,
`test_a_blocking_step_out_of_loops_escalates_with_its_feedback`,
`test_an_advisory_step_that_fails_every_way_lets_the_walk_go_on` (parametrized, `id`s `ok_false`, `bad_answer`,
`harness_error`, `command_exits_1`, `command_cannot_start`), `test_a_command_step_runs_in_the_worktree_and_logs`,
`test_a_spec_without_a_plan_is_committed_and_the_review_counts_its_tags`,
`test_a_flow_without_verify_warns_once_per_subtask` (exactly one warning with the subtask's branch; none for the same
walk with no flow), `test_a_suiteless_flow_without_explore_stops_at_worktree`, `test_the_prompt_paths_are_protected`
(the bound `protected` is `["unlit.toml", <cmd.protected…>, <each prompt path once>]` for a checked `task` walk and a
`repair` walk; a path given in both `cmd.protected` and the flow appears once),
`test_a_resume_under_another_flow_is_a_checkpoint_mismatch`, `test_a_walk_with_no_flow_has_todays_binding` (binding
and workflow digest equal to a walk built without the field), `test_two_flows_walk_apart_in_one_process`; plus
`test_a_flow_that_no_longer_resolves_is_refused_with_nothing_recorded` (§3.4: `WalkRefused(None, "the run's recorded
flow no longer resolves: …")`, no step recorded, no agent launched, no git call). Each proves the §3.6 / §3.5 item of
its name.

## 7. For the planner

**Global constraints** (card footer; plan lines 40-56):

- Gates green: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`.
- No `#` comments in `unlit/` or `tests/` (tool directives stay); docstrings state the contract only.
- Nothing outside `unlit/modules/workflow/` and `tests/` changes (plus, only if §3.6's advisory paths need a fix,
  `docs/project/engine-deviations.md`); nothing in `unlit/bootstrap/`, `tests/scenario/` or
  `unlit/modules/workflow/adapters/bundles/`.
- Digests `task` `1c951e88bc6d72dadcb5d3a4b18f58f9c9f75ac47302fdaaadea4d347314de62`, `integrate`
  `cb44e780882478f93ccecd837b5ca48ade65f08ddc734202594196267036c4d1` and 06's checked ones never change; every brief
  byte for byte; with no flow, a walk's binding and events are today's.
- Every new field defaults to "no declaration" (`None`).
- `export TMPDIR=/home/mtts/.cache/ur-tmp` before a test run; never `unlit run` or `unlit resume`.
- One commit: `workflow: the flow's task, described, explained and walked`, naming §2's code-wins points and the
  `repair` protection deviation.

**Review focus:**

1. With no flow, every answer is today's: `describe_workflows`, the walk's workflow, binding, warnings and digest.
2. An advisory step never stops the card, each of the five ways (plan review focus 6).
3. A prompt path is protected once, for the fixer of both the checked `task` and `repair`, and only when a checker
   runs.
4. The no-verification warning appears exactly once per walk, only for a `task` walk with a flow lacking `verify`.
5. `FlowLine.text` of a built-in step is byte-equal to the start of the brief it runs with (system, safety block,
   methodology), so `unlit workflow show --step` never lies about the text.

## 8. Out of scope

- Anything outside `workflow`: `profile` reading flows and prompts (07.2.4, 07.2.5); `runs` passing `task_edits` into
  `DescribeWorkflows`/`WalkSubtask` and `--workflow` (07.3.x); `unlit workflow show` itself (07.3.7); the done
  comment's advice and no-verify lines (07.3.8); the acceptance test (07.3.4); the docs (07.3.5).
- Any change to `read_flow`, `compose_flow`, `read_phase`, the registry, `check`, `engine_notes`, `phase_role`,
  `compose_brief`'s output or `Workflow.digest`.
- Everything of the parent spec's sections 14 and 16 (lines 430-465): a flow per card in one run, flows for
  `integrate` or `repair`, own answer shapes or gates, tool lists, steps in parallel.
