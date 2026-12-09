# 07.1.8 workflow: the flow's task, described, explained and walked — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** The flow a run carries (`task_edits`) reaches `DescribeWorkflows`, a new `ExplainTask` query answering one
`FlowLine` per phase, and `WalkSubtask`, whose walk builds `task`/`repair` from the flow, warns once when the flow does
not verify, and protects the flow's prompt files from the fixer.

**Architecture:** A pure record `FlowLine` (domain) and a pure rule `flow_line` (application/logic) build one line from
a phase, its plan table and its role bundle; `standing_text` sits beside `compose_brief` in `logic/brief.py` and shares
its first parts, so a line's text is byte-equal to the start of the brief. `DeclaredWorkflowsService.explain_task`
loads each agent phase's bundle and answers `TaskExplained`; the controller turns a `WorkflowDeclarationError` into
`TaskEditsRefused` (describe, explain) or `WalkRefused` (walk). `WalkService` builds the walk's workflow and plan from
`cmd.task_edits`, adds the plan's prompt paths to `protected`, and appends the no-verification warning.

**Tech Stack:** Python 3, frozen dataclasses, pydantic `RoleBundle`, pytest, `uv`, `ruff`, `xarch`.

**Spec:** `docs/superpowers/specs/07-1-8-workflow-the-7e56f18c.md` (prepended in full below, then the plan).

---

## The spec (verbatim)

> # 07.1.8 workflow: the flow's task, described, explained and walked
>
> Card `7e56f18c-0bae-48f3-a5f8-ee3c27669377`, subtask of story S1 (`0a652892`). Plan: card 07.1.8 (plan
> `docs/superpowers/plans/2026-12-08-phase-07-revised.md`, lines 416-454, on `docs/repository-roles-spec`, commit
> `041e8e1b`). Parent design: `docs/superpowers/specs/2026-12-08-phase-07-revised-design.md` (**the parent spec**, same
> commit), sections 5 point 7 (lines 190-191), 7.3 (lines 289-298), 9 (lines 318-356, "The contract" at 345-347) and
> 10 (lines 358-371); the contracts that hold, section 11 (lines 373-394); review focus 6 of the plan (lines 71-72).
>
> ## 1. What it delivers
>
> The flow a run carries (`task_edits`, the one document `profile` hands on, every `prompt` written as
> `{"path", "text"}`) reaches the three use cases of `workflow` that need it:
>
> - **described**: `DescribeWorkflows` takes the flow and describes its `task` and `repair`;
> - **explained**: a new query, `ExplainTask`, answers one `FlowLine` per phase of the flow's `task`, what it leaves out,
>   its warnings and its digest (what `unlit workflow show` of card 07.3.7 prints);
> - **walked**: `WalkSubtask` takes the flow; the walk builds `task` and `repair` from it, warns once when the flow does
>   not verify, and protects the flow's prompt files from the fixer.
>
> Everything below `DeclaredWorkflowsService.task/explain/repair/describe(…, edits)` is built (cards 07.1.5 to 07.1.7,
> 07.1.9 to 07.1.12); this card adds the contract, the controller's three answers, the `FlowLine` rule and the walk's
> use of the flow. With no flow (`task_edits=None`, every new field's default) nothing changes: the parent spec's
> section 11 ("No declaration, no difference").
>
> ## 2. What the code says that the card's text does not (the code wins; say so in the commit message)
>
> 1. `phase_role` is `phase_role(phase, base: RoleBundle, default_harness: str)`, with `base_role(phase, bundles)`
>    beside it (`application/logic/phase_role.py`), not the plan's `phase_role(phase, load, bundles, default_harness)`.
>    A line's role is `phase_role(phase, roles.load(base_role(phase, roles.names())), "")`: the harness only maps a
>    `model` into the policy, which `text` never reads, so `""` is passed and nothing reads a launcher.
> 2. A phase holds only a prompt's **text** (`AgentPhase.prompt`); the **path** survives only in the plan's tables
>    (`FlowPlan.tables[i]["prompt"] == {"path", "text"}`). So `FlowLine.prompt` and the protected prompt paths are read
>    from the plan that `DeclaredWorkflowsService.explain` answers, never from the `Workflow`.
> 3. The walk's warning (`… so no suite ran on <branch>`) is not `compose_flow`'s plan warning (`… so no suite runs on a
>    subtask`, `compose_flow.py:27`). Both stay: the plan's is in `TaskExplained.warnings`; the walk's is in the
>    subtask summary.
> 4. `DeclarationProblem` and `LeftOut` are defined in `domain/declaration.py`. They stay defined there (one class
>    each) and `domain/published.py` re-exports them, as it re-exports every published record (`from X import Y as Y`).
>    `FlowLine` is new: defined in `domain/declaration.py` beside `LeftOut`, re-exported the same way.
> 5. `WorkflowDeclarationError` subclasses `ValueError`, not `EngineError`: today it would escape `walk_subtask`
>    unanswered. The new `except` clause is what answers it.
> 6. **Deviation from the card's text (parent spec wins, section 5 point 7, line 190):** the prompt paths are appended
>    to `protected` for a `repair` walk with edits too, not only for a `task` walk. `repair` is the walk whose only
>    agent is the fixer, which `protected` exists to hold; the card's "each only for a `task` walk" would leave the
>    fixer free to change a prompt file exactly when it runs alone. The no-verification warning stays `task`-only.
>
> ## 3. Observable behavior
>
> ### 3.1 The contract (`unlit/modules/workflow/contract/`)
>
> Commands (`commands.py`):
>
> - `DescribeWorkflows(max_fixes: int | None = None, task_edits: Mapping[str, object] | None = None)`.
>   `DescribeWorkflows() == DescribeWorkflows(max_fixes=None, task_edits=None)`.
> - `WalkSubtask` gains, as its last field, `task_edits: Mapping[str, object] | None = None`. The docstring adds: with
>   `task_edits`, `task` and `repair` are those the flow composes into; `integrate` ignores it.
> - `ExplainTask(max_fixes: int | None = None, task_edits: Mapping[str, object] | None = None)`, frozen dataclass.
>
> Results (`results.py`):
>
> - `TaskEditsRefused(problems: tuple[DeclarationProblem, ...])`: the flow does not resolve; every problem, in the order
>   `WorkflowDeclarationError.problems` holds them.
> - `DescribeWorkflowsResult = WorkflowsDescribed | TaskEditsRefused`.
> - `TaskExplained(flow: tuple[FlowLine, ...], left_out: tuple[LeftOut, ...], warnings: tuple[str, ...], digest: str)`.
> - `ExplainTaskResult = TaskExplained | TaskEditsRefused`.
>
> Published records (`domain/published.py`, re-exported by `contract/__init__.py` and listed in its `__all__`):
> `DeclarationProblem`, `LeftOut`, `FlowLine`. Also exported from `contract`: `ExplainTask`, `TaskEditsRefused`,
> `TaskExplained`, `DescribeWorkflowsResult`, `ExplainTaskResult`.
>
> `FlowLine` (frozen dataclass), one phase of the composed `task`:
>
> | Field | Type | Agent phase | Own command step (`step` `run_commands`) | Engine step (any other `Step`) |
> |---|---|---|---|---|
> | `name` | `str` | the phase name | the phase name | the phase name |
> | `kind` | `str` | `"agent"` | `"command"` | `"engine"` |
> | `does` | `str` | `phase.role` | the table's `args.step_commands` joined by `" && "` | the table's `step` word (`ensure_worktree`, `set_card_status`, `run_suite`, …) |
> | `prompt` | `str \| None` | the table's `prompt["path"]` when the table has a `prompt`, else `"built-in"` | `None` | `None` |
> | `model` | `str \| None` | `phase.model` | `None` | `None` |
> | `minutes` | `float \| None` | `phase.limit` in minutes (`limit.total_seconds() / 60`), `None` with no limit | `None` | `None` |
> | `inputs` | `tuple[str, ...]` | `phase.inputs` | `()` | `()` |
> | `blocks` | `bool` | `phase.blocks` | `not phase.best_effort` | `not phase.best_effort` |
> | `on_fail` | `str \| None` | `phase.on_fail.phase`, `None` with none | the same | the same |
> | `notes` | `tuple[str, ...]` | `phase.notes` | `()` | `()` |
> | `text` | `str \| None` | the standing text (below) | `None` | `None` |
>
> **The standing text** of an agent phase is what its every brief holds before the rendered inputs, plus its engine
> notes, joined as `compose_brief` joins parts: with `role` the bundle of point 2.1, the parts are `role.system` (left
> out when it is only newlines), `PROCESS_SAFETY_BLOCK`, one `METHODOLOGY_HEADING_PREFIX + filename + "\n" + body` per
> methodology file in the bundle's order, `INSTRUCTIONS_HEADING + "\n" + instructions` when `phase.instructions` is not
> blank, and `engine_notes(phase.notes)` when it is not `None`; each part stripped of leading and trailing newlines,
> joined by one blank line (`"\n\n"`), ending in one `"\n"`. So a built-in step with its built-in prompt starts with its
> bundle's `system.md`; a step with the repository's prompt starts with that prompt's text and has no methodology part.
>
> ### 3.2 `WorkflowController.describe_workflows(cmd: DescribeWorkflows) -> DescribeWorkflowsResult`
>
> - `cmd.task_edits is None`: today's `WorkflowsDescribed`, equal for equal `max_fixes` (no existing test changes).
> - With `task_edits`: `WorkflowsDescribed(self._workflows.describe(cmd.max_fixes, cmd.task_edits))`: `task` is the
>   flow's (its digest and agent phases, an own agent step among them), `integrate` unchanged, `repair` the flow's when
>   `max_fixes` is given.
> - A `WorkflowDeclarationError` becomes `TaskEditsRefused(tuple(error.problems))`. Any other exception propagates.
>
> ### 3.3 `WorkflowController.explain_task(cmd: ExplainTask) -> ExplainTaskResult`
>
> - `TaskExplained` of `DeclaredWorkflowsService.explain(cmd.max_fixes, cmd.task_edits)`: one `FlowLine` per phase of the
>   workflow, in its order, each built from the phase and the plan's table of the same name (§3.1); `left_out` and
>   `warnings` the plan's; `digest` the workflow's `digest()`.
> - With no `task_edits`: the built-in `task` (fourteen lines `worktree, explore, mark_in_progress, plan_check, spec,
>   validate_spec, plan, validate_plan, mark_validated, docs_commit, implement, review, verify, mark_done`; seventeen
>   with `check, fix, recheck` before `verify` when `max_fixes` is set), `left_out == ()`, `warnings == ()`, the digest
>   `1c951e88bc6d72dadcb5d3a4b18f58f9c9f75ac47302fdaaadea4d347314de62` for `max_fixes=None`. Every agent line's
>   `prompt` is `"built-in"`, `notes == ()`, `text` starts with `roles.load(role).system`.
> - The parent spec's section 1 flow (`steps = ["explore", "implement", "security_review"]`, `[step.security_review]`
>   `prompt = {"path": ".unlit/prompts/security.md", "text": …}`, `blocks = true`, `on_fail = "implement"`) answers seven
>   lines: `worktree` (engine, `ensure_worktree`), `explore` (agent, `explorer`, `built-in`), `mark_in_progress`
>   (engine, `set_card_status`, `blocks` false), `implement` (agent, `coder`, `built-in`), `security_review` (agent,
>   `does` `security_review`, `prompt` `.unlit/prompts/security.md`, `blocks` true, `on_fail` `implement`, `notes`
>   `("one_shot",)`, `text` starting with the prompt's text and holding the `## Engine notes` section), `verify`
>   (engine, `run_suite`), `mark_done` (engine, `set_card_status`, `blocks` false); `warnings == ()`.
> - `verify = false` gives the plan's warning `no verification: this flow has no verify step, so no suite runs on a
>   subtask`; `remove = ["spec", "plan"]` lists `LeftOut("validate_spec", "spec")` and `LeftOut("validate_plan", "plan")`.
> - A `WorkflowDeclarationError` becomes `TaskEditsRefused(tuple(error.problems))`. A `RoleBundleError` loading a role
>   for `text` (possible only with no flow, since a flow's roles are checked while it is built) and any other exception
>   propagate.
> - The line-building rule is pure (`application/logic/`, §5); the controller method does more than forward (it builds
>   the answer and catches), so `xarch check --strict` accepts it.
>
> ### 3.4 `WorkflowController.walk_subtask(cmd: WalkSubtask)`
>
> Every existing answer stays. One more: a `WorkflowDeclarationError` raised while the walk builds its workflow becomes
> `WalkRefused(None, f"the run's recorded flow no longer resolves: {error}")`, `{error}` the error's text (`<key>:
> <message>` joined by `"; "`); nothing is recorded, run or asked of git. The docstring names this answer.
>
> ### 3.5 `WalkService.walk(cmd)`
>
> - **The workflow.** `task`: `self._workflows.explain(cmd.max_fixes if cmd.check_commands else None, cmd.task_edits)`
>   when `cmd.task_edits` is not `None` (the workflow and its plan), else today's `task(...)`. `repair`:
>   `self._workflows.repair(cmd.max_fixes, cmd.task_edits)` (after today's no-checker refusal). `integrate`: unchanged,
>   `task_edits` not read. A `WorkflowDeclarationError` propagates before anything is recorded, run or asked of git.
> - **The digest** a resume is judged by is that workflow's: a checkpoint saved under one flow and resumed under another
>   (or under none) raises `CheckpointMismatch`, answered `CheckpointMismatched` with `mismatch_message`'s text.
> - **Protected prompt paths.** When `cmd.check_commands` is not empty (the binding holds `protected`) and
>   `cmd.task_edits` is not `None`, for a `task` or a `repair` walk (§2 point 6): `binding["protected"]` is
>   `protected_entries(cmd.protected)` followed by the `path` of every table of the flow's plan that has a `prompt`
>   (own steps and built-in steps alike, `fix` included), in plan order, each normalized as `protected_entries` does and
>   each once (a path already in the list is not repeated). The plan for a `repair` walk is
>   `explain(cmd.max_fixes, cmd.task_edits)`'s. With no `task_edits`, the binding is today's, byte for byte.
> - **No verification.** For a `task` walk with `task_edits` whose workflow has no phase named `verify`, the summary's
>   warnings end with exactly one `f"no verification: this flow has no verify step, so no suite ran on
>   {cmd.subtask.branch}"`, whatever the walk's end (`done`, `escalated`, `stopped`), after the engine's and the agent
>   runner's warnings. Never for `integrate` or `repair`, never with no `task_edits`, never when `verify` is there.
> - With `task_edits=None` everything is today's: the workflow, its digest, the binding, the events, every brief.
>
> ### 3.6 What walking a flow does (built by earlier cards, pinned here end to end)
>
> - **The quick flow** (`remove = ["spec", "validate_spec", "plan", "validate_plan"]`) walks to `done`: phases `worktree,
>   explore, mark_in_progress, implement, review, verify, mark_done`; the launcher ran `explorer, coder, reviewer`.
> - **A blocking own step** (`blocks = true`, `on_fail = "implement"`) answering `{"ok": false, "feedback": F}` once:
>   `implement` runs twice, its second brief holds `F`, and the walk ends `done`. Answering `ok: false` every time: after
>   `max_loops` (default 1) the walk ends `escalated` at that step, its reason holding `F`.
> - **An advisory step** (`blocks = false`) never stops the card (plan review focus 6). Each way the walk ends `done`:
>   an agent step answering `ok: false` (no warning); a bad answer (not JSON for `StepResult`) and a harness error
>   (each: one warning `advisory step '<name>' failed: <detail>`); a command step whose command exits 1 (no warning:
>   the step answered `ok: false`); a command step whose command cannot start (one warning `best-effort phase '<name>'
>   failed: <detail>`). Should any of these stop the walk, this card fixes it inside `workflow` and adds a section to
>   `docs/project/engine-deviations.md`; read today, `workflow_compiler.py:159-182` and `:226-229` already hold it.
> - **A command step** runs each command in the worktree (`cwd` the subtask's worktree), split by `shlex`, logged as the
>   suite is, and pools `{"ok", "feedback"}`.
> - **A spec with no plan** (`steps = ["explore", "spec", "implement", "review"]`): `docs_commit` commits the spec only,
>   with the spec's hash as the `Plan-Hash` trailer; `review`'s gate counts the commits tagged with it; the walk ends
>   `done`.
> - **A suiteless flow without `explore`** (`remove = ["explore"]`, `cmd.commands == ()`): the verification gate sits
>   on `worktree`, so the walk ends `escalated` at `worktree` and no agent is launched.
> - **Two flows in one process**: two walks through one controller with different flows each run their own phases
>   (the second's own step runs; the first's is not in it), neither compiled workflow leaking into the other although
>   both are named `task`.
>
> ## 4. Error paths
>
> | Input | Answer |
> |---|---|
> | `DescribeWorkflows(task_edits=<a flow that does not resolve>)` | `TaskEditsRefused(problems)`, the problems of the first failing stage (form, composition, phase, whole workflow), as `task` raises them |
> | `ExplainTask(task_edits=<the same>)` | the same `TaskEditsRefused` |
> | `WalkSubtask(task_edits=<the same>)`, `task` or `repair` | `WalkRefused(None, "the run's recorded flow no longer resolves: <text>")`; nothing recorded, launched or asked of git |
> | `WalkSubtask(workflow="repair", check_commands=(), task_edits=…)` | today's `WalkRefused(None, REPAIR_NEEDS_CHECKER)`, judged before the flow is read |
> | a resume saved under another flow's digest | `CheckpointMismatched(mismatch_message(...))`; nothing run or recorded |
> | `cmd.protected` holding a bad entry, with a flow | the `ValueError` of `protected_entries`, as today (unchanged) |
>
> ## 5. Files
>
> Run `uv run xarch where <path>` before creating each file.
>
> - `unlit/modules/workflow/domain/declaration.py`: `FlowLine` (pure record, fields of §3.1, docstring the contract).
> - `unlit/modules/workflow/domain/published.py`: re-export `DeclarationProblem`, `LeftOut`, `FlowLine`.
> - `unlit/modules/workflow/contract/commands.py`, `contract/results.py`, `contract/__init__.py`: §3.1.
> - `unlit/modules/workflow/application/logic/flow_lines.py` (new, pure): `flow_line(phase, table, role) -> FlowLine`
>   (`role` the bundle for an agent phase, `None` otherwise) and `standing_text(role, instructions, notes) -> str`, or
>   `standing_text` beside `compose_brief` in `logic/brief.py` if `xarch` prefers; `compose_brief`'s output does not
>   change (no existing test of it changes).
> - `unlit/modules/workflow/application/services/declared_workflows_service.py`: one method answering the flow's lines
>   (it holds `self._roles`): `explain_task(max_fixes, edits) -> TaskExplained`, loading each agent phase's base bundle
>   through `base_role`/`phase_role` (§2.1).
> - `unlit/modules/workflow/application/controller.py`: `describe_workflows`, `explain_task`, `walk_subtask` (§3.2-3.4).
> - `unlit/modules/workflow/application/services/walk_service.py`: §3.5.
> - `tests/modules/workflow/walk_rig.py` may gain keyword parameters with defaults (extra runner answers for own command
>   steps, a command that cannot start); existing callers stay untouched and green.
>
> ## 6. Tests
>
> No test asserts on the wall clock; nothing is skipped; no existing test changes (`test_walk_task.py`,
> `test_walk_resume.py`, `test_walk_checked.py`, `test_walk_exactly_once.py`, `test_describe_workflows.py`'s existing
> tests stay green untouched). A refusal's test is written before its code and fails for the right reason; a pin of
> today's value is written first and passes on untouched code.
>
> **Unit** (`tests/modules/workflow/application/logic/test_flow_lines.py`, mirroring the new pure file; unit because
> `flow_line` and `standing_text` read no port):
>
> | Test | Proves |
> |---|---|
> | `test_an_engine_step_is_its_step_word` | `kind`, `does`, `prompt None`, `text None`, `blocks` from `best_effort` |
> | `test_a_command_step_joins_its_commands` | `does == "a && b"`, `kind "command"` |
> | `test_a_built_in_agent_step_is_built_in` | `prompt "built-in"`, `text` starts with the role's `system`, holds each methodology heading |
> | `test_an_own_prompt_replaces_the_system_text_and_the_notes_follow` | `text` starts with the prompt text, no methodology, ends with the engine notes section and `"\n"` |
> | `test_instructions_sit_after_the_methodology` | `INSTRUCTIONS_HEADING` part follows the last methodology part |
> | `test_minutes_is_the_limit` | `limit=timedelta(minutes=45)` gives `45.0`; none gives `None` |
>
> **Integration**, through the controller over the fakes (`tests/modules/workflow/application/`, `xarch where`'s tier
> for that folder; integration because each test crosses controller, service and role files):
>
> `test_describe_workflows.py` (added tests only):
>
> | Test | Proves |
> |---|---|
> | `test_a_flow_is_described_with_its_task` | `DescribeWorkflows(task_edits=quick)` answers `WorkflowsDescribed` whose `task` digest is `service.task(None, quick).digest()`, agent phases `("explore", "implement", "review")`; with `max_fixes=2` its `repair` too |
> | `test_a_flow_that_does_not_resolve_is_refused` | `TaskEditsRefused` with `read_flow`'s problem for `{"steps": ["worktree"]}` |
> | `test_no_flow_is_today_s_answer` | `DescribeWorkflows() == DescribeWorkflows(task_edits=None)` and the answer equals today's (written first, passes on untouched code once the field exists) |
>
> `test_explain_task.py` (new):
>
> | Test | Proves |
> |---|---|
> | `test_the_owners_flow_line_for_line` | the seven lines of §3.3, each field |
> | `test_the_built_in_flow_is_fourteen_lines` | names in order; agent lines' `text` start with `roles.load(role).system`; digest the pinned one; `left_out`/`warnings` empty |
> | `test_a_checked_explain_is_seventeen_lines` | `max_fixes=2`: `check, fix, recheck` before `verify`; `recheck.on_fail == "fix"` |
> | `test_what_the_flow_leaves_out_and_warns` | `remove = ["spec", "plan"]`, `verify = false` |
> | `test_a_flow_that_does_not_resolve_is_refused` | `TaskEditsRefused`, problems as `WorkflowDeclarationError` holds them |
>
> `test_walk_declared.py` (new, over `tests/modules/workflow/walk_rig.py`): the card's twelve tests,
> `test_the_quick_flow_walks_to_done`, `test_a_blocking_step_sends_its_feedback_back_and_then_passes`,
> `test_a_blocking_step_out_of_loops_escalates_with_its_feedback`,
> `test_an_advisory_step_that_fails_every_way_lets_the_walk_go_on` (parametrized, `id`s `ok_false`, `bad_answer`,
> `harness_error`, `command_exits_1`, `command_cannot_start`), `test_a_command_step_runs_in_the_worktree_and_logs`,
> `test_a_spec_without_a_plan_is_committed_and_the_review_counts_its_tags`,
> `test_a_flow_without_verify_warns_once_per_subtask` (exactly one warning with the subtask's branch; none for the same
> walk with no flow), `test_a_suiteless_flow_without_explore_stops_at_worktree`, `test_the_prompt_paths_are_protected`
> (the bound `protected` is `["unlit.toml", <cmd.protected…>, <each prompt path once>]` for a checked `task` walk and a
> `repair` walk; a path given in both `cmd.protected` and the flow appears once),
> `test_a_resume_under_another_flow_is_a_checkpoint_mismatch`, `test_a_walk_with_no_flow_has_todays_binding` (binding
> and workflow digest equal to a walk built without the field), `test_two_flows_walk_apart_in_one_process`; plus
> `test_a_flow_that_no_longer_resolves_is_refused_with_nothing_recorded` (§3.4: `WalkRefused(None, "the run's recorded
> flow no longer resolves: …")`, no step recorded, no agent launched, no git call). Each proves the §3.6 / §3.5 item of
> its name.
>
> ## 7. For the planner
>
> **Global constraints** (card footer; plan lines 40-56):
>
> - Gates green: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`.
> - No `#` comments in `unlit/` or `tests/` (tool directives stay); docstrings state the contract only.
> - Nothing outside `unlit/modules/workflow/` and `tests/` changes (plus, only if §3.6's advisory paths need a fix,
>   `docs/project/engine-deviations.md`); nothing in `unlit/bootstrap/`, `tests/scenario/` or
>   `unlit/modules/workflow/adapters/bundles/`.
> - Digests `task` `1c951e88bc6d72dadcb5d3a4b18f58f9c9f75ac47302fdaaadea4d347314de62`, `integrate`
>   `cb44e780882478f93ccecd837b5ca48ade65f08ddc734202594196267036c4d1` and 06's checked ones never change; every brief
>   byte for byte; with no flow, a walk's binding and events are today's.
> - Every new field defaults to "no declaration" (`None`).
> - `export TMPDIR=/home/mtts/.cache/ur-tmp` before a test run; never `unlit run` or `unlit resume`.
> - One commit: `workflow: the flow's task, described, explained and walked`, naming §2's code-wins points and the
>   `repair` protection deviation.
>
> **Review focus:**
>
> 1. With no flow, every answer is today's: `describe_workflows`, the walk's workflow, binding, warnings and digest.
> 2. An advisory step never stops the card, each of the five ways (plan review focus 6).
> 3. A prompt path is protected once, for the fixer of both the checked `task` and `repair`, and only when a checker
>    runs.
> 4. The no-verification warning appears exactly once per walk, only for a `task` walk with a flow lacking `verify`.
> 5. `FlowLine.text` of a built-in step is byte-equal to the start of the brief it runs with (system, safety block,
>    methodology), so `unlit workflow show --step` never lies about the text.
>
> ## 8. Out of scope
>
> - Anything outside `workflow`: `profile` reading flows and prompts (07.2.4, 07.2.5); `runs` passing `task_edits` into
>   `DescribeWorkflows`/`WalkSubtask` and `--workflow` (07.3.x); `unlit workflow show` itself (07.3.7); the done
>   comment's advice and no-verify lines (07.3.8); the acceptance test (07.3.4); the docs (07.3.5).
> - Any change to `read_flow`, `compose_flow`, `read_phase`, the registry, `check`, `engine_notes`, `phase_role`,
>   `compose_brief`'s output or `Workflow.digest`.
> - Everything of the parent spec's sections 14 and 16 (lines 430-465): a flow per card in one run, flows for
>   `integrate` or `repair`, own answer shapes or gates, tool lists, steps in parallel.

---

## Global Constraints

- Gates green: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`.
- No `#` comments in `unlit/` or `tests/` (tool directives stay); docstrings state the contract only.
- Nothing outside `unlit/modules/workflow/` and `tests/` changes (plus `docs/project/engine-deviations.md` only if a
  §3.6 advisory path needed a fix — a probe run while planning showed none does); nothing in `unlit/bootstrap/`,
  `tests/scenario/` or `unlit/modules/workflow/adapters/bundles/`.
- Digests never change: `task` `1c951e88bc6d72dadcb5d3a4b18f58f9c9f75ac47302fdaaadea4d347314de62`, `integrate`
  `cb44e780882478f93ccecd837b5ca48ade65f08ddc734202594196267036c4d1`, and 06's checked ones; every brief byte for byte;
  with no flow, a walk's binding and events are today's.
- Every new field defaults to "no declaration" (`None`).
- `export TMPDIR=/home/mtts/.cache/ur-tmp` before every test run; never `unlit run` or `unlit resume`.
- No test asserts on the wall clock; nothing is skipped.
- Existing tests stay untouched, with one exception the spec forces: `tests/modules/workflow/contract/test_commands.py`
  pins `WalkSubtask`'s field list in `FIELDS`; adding the field `task_edits` (§3.1) means appending `"task_edits"` to
  that list (it tightens the pin; nothing else in that file changes).
- Every commit message ends with the `Plan-Hash: <hash>` trailer of your brief's `## plan_hash` section, on its own
  last line. The final commit's subject is `workflow: the flow's task, described, explained and walked` and its body
  names §2's code-wins points 1–5 and the `repair` protection deviation (§2.6).
- Before creating a file run `uv run xarch where <path>` (already run while planning for `flow_lines.py`,
  `test_flow_lines.py`, `test_explain_task.py`, `test_walk_declared.py`: unit, unit, integration, integration).

## Review Focus

1. **No flow, no difference.** `describe_workflows`, the walk's workflow, binding, digest and warnings with
   `task_edits=None` are exactly today's — pinned by `test_no_flow_is_today_s_answer` (Task 2) and
   `test_a_walk_with_no_flow_has_todays_binding` (Task 3).
2. **An advisory step never stops the card**, each of the five ways — pinned by the parametrized
   `test_an_advisory_step_that_fails_every_way_lets_the_walk_go_on` (Task 4).
3. **A prompt path is protected once**, for the fixer of both the checked `task` and `repair`, and only when a checker
   runs; a path in both `cmd.protected` and the flow appears once; a walk with a flow and no checker binds no
   `protected` at all — pinned by `test_the_prompt_paths_are_protected` and
   `test_a_flow_with_no_checker_binds_no_protected_paths` (Task 3).
4. **The no-verification warning appears exactly once per walk**, only for a `task` walk with a flow lacking `verify`,
   also when the walk escalates — pinned by `test_a_flow_without_verify_warns_once_per_subtask` (Task 4, parametrized
   over `done` and `escalated`) and `test_the_no_verification_warning_is_never_for_repair_or_with_verify` (Task 3).
5. **`FlowLine.text` of a built-in step is byte-equal to the start of the brief it runs with** — pinned by
   `test_the_standing_text_is_the_start_of_every_brief` (Task 1) and `test_the_built_in_flow_is_fourteen_lines`
   (Task 2).

---

## File Structure

| File | Change | Responsibility |
|---|---|---|
| `unlit/modules/workflow/domain/declaration.py` | modify | add `FlowLine` record beside `LeftOut` |
| `unlit/modules/workflow/domain/published.py` | modify | re-export `DeclarationProblem`, `LeftOut`, `FlowLine` |
| `unlit/modules/workflow/application/logic/brief.py` | modify | `standing_text`; `compose_brief` shares its head parts (output unchanged) |
| `unlit/modules/workflow/application/logic/flow_lines.py` | create | `flow_line(phase, table, role) -> FlowLine` |
| `unlit/modules/workflow/application/logic/protected_paths.py` | modify | `prompt_paths(plan) -> tuple[str, ...]` |
| `unlit/modules/workflow/contract/commands.py` | modify | `DescribeWorkflows.task_edits`, `ExplainTask`, `WalkSubtask.task_edits` |
| `unlit/modules/workflow/contract/results.py` | modify | `TaskEditsRefused`, `TaskExplained`, two result unions |
| `unlit/modules/workflow/contract/__init__.py` | modify | export the new names |
| `unlit/modules/workflow/application/services/declared_workflows_service.py` | modify | `explain_task` |
| `unlit/modules/workflow/application/controller.py` | modify | `describe_workflows`, `explain_task`, `walk_subtask` |
| `unlit/modules/workflow/application/services/walk_service.py` | modify | flow-built workflow, protected prompt paths, no-verify warning |
| `tests/modules/workflow/walk_rig.py` | modify | two keyword parameters with defaults: `answers`, `step_phases` |
| `tests/modules/workflow/application/logic/test_flow_lines.py` | create | unit |
| `tests/modules/workflow/application/logic/test_brief.py` | modify (add) | unit: standing text is the brief's start |
| `tests/modules/workflow/application/logic/test_protected_paths.py` | modify (add) | unit: `prompt_paths` |
| `tests/modules/workflow/domain/test_published.py` | modify (add) | the three re-exports are the domain classes |
| `tests/modules/workflow/application/test_describe_workflows.py` | modify (add) | integration |
| `tests/modules/workflow/application/test_explain_task.py` | create | integration |
| `tests/modules/workflow/application/test_walk_declared.py` | create | integration |
| `tests/modules/workflow/contract/test_commands.py` | modify (one line) | `FIELDS` gains `"task_edits"` |

Callers outside `workflow` (`unlit/bootstrap/app.py:669,676` reads `describe_workflows(...).workflows`) never pass
`task_edits`, so they always get `WorkflowsDescribed`; they are not changed (out of scope, §8).

---

### Task 1: `FlowLine`, the standing text and the line rule

**Files:**
- Modify: `unlit/modules/workflow/domain/declaration.py` (after `class LeftOut`, ~line 118)
- Modify: `unlit/modules/workflow/application/logic/brief.py:37-71`
- Create: `unlit/modules/workflow/application/logic/flow_lines.py`
- Test: `tests/modules/workflow/application/logic/test_flow_lines.py` (create)
- Test: `tests/modules/workflow/application/logic/test_brief.py` (add one test at the end)

**Interfaces:**
- Consumes: `AgentPhase`, `Step`, `Goto` (`domain/phases.py`); `RoleBundle`, `Policy` (`domain/roles.py`);
  `engine_notes(notes: Sequence[str]) -> str | None` (`logic/engine_notes.py`).
- Produces:
  - `FlowLine(name: str, kind: str, does: str, prompt: str | None, model: str | None, minutes: float | None,
    inputs: tuple[str, ...], blocks: bool, on_fail: str | None, notes: tuple[str, ...], text: str | None)`, frozen,
    in `unlit/modules/workflow/domain/declaration.py`.
  - `standing_text(role: RoleBundle, instructions: str | None, notes: str | None) -> str` in `logic/brief.py`
    (`notes` is an engine notes section or `None`).
  - `flow_line(phase: Step | AgentPhase, table: Mapping[str, Any], role: RoleBundle | None) -> FlowLine` and the
    constant `BUILT_IN_PROMPT = "built-in"` in `logic/flow_lines.py`.

- [ ] **Step 1: Write the failing unit tests**

Create `tests/modules/workflow/application/logic/test_flow_lines.py`:

```python
"""Unit: one line of a composed `task`, built from its phase, its plan table and its role bundle."""

from datetime import timedelta

import pytest

from unlit.modules.workflow.application.logic.brief import (
    INSTRUCTIONS_HEADING,
    METHODOLOGY_HEADING_PREFIX,
    PROCESS_SAFETY_BLOCK,
)
from unlit.modules.workflow.application.logic.engine_notes import engine_notes
from unlit.modules.workflow.application.logic.flow_lines import BUILT_IN_PROMPT, flow_line
from unlit.modules.workflow.domain.declaration import FlowLine
from unlit.modules.workflow.domain.phases import AgentPhase, Goto, Step
from unlit.modules.workflow.domain.roles import Policy, RoleBundle

POLICY = Policy(allowed_tools=["Read"], default_model={"claude": "sonnet"}, max_attempts=1)
CODER = RoleBundle(
    name="coder",
    system="You write the code.\n",
    policy=POLICY,
    methodology={"tdd.md": "\nRed, then green.\n", "commits.md": "Commit often.\n"},
)
OWN = RoleBundle(name="security_review", system="Look for secrets in the diff.", policy=POLICY)


def run(**_: object) -> dict[str, object]:
    return {}


def agent(**changes: object) -> AgentPhase:
    fields: dict[str, object] = {"name": "implement", "role": "coder", "inputs": ("card", "branch"), "result": None}
    return AgentPhase(**(fields | changes))


def test_an_engine_step_is_its_step_word():
    blocking = flow_line(Step("worktree", run), {"name": "worktree", "step": "ensure_worktree"}, None)
    advisory = flow_line(
        Step("mark_done", run, best_effort=True), {"name": "mark_done", "step": "set_card_status"}, None
    )
    looping = flow_line(Step("recheck", run, on_fail=Goto("fix", 1)), {"name": "recheck", "step": "run_check"}, None)

    assert blocking == FlowLine("worktree", "engine", "ensure_worktree", None, None, None, (), True, None, (), None)
    assert (advisory.kind, advisory.does, advisory.blocks) == ("engine", "set_card_status", False)
    assert (looping.does, looping.on_fail) == ("run_check", "fix")


def test_a_command_step_joins_its_commands():
    table = {"name": "lint", "step": "run_commands", "args": {"step_commands": ["a", "b"]}, "best_effort": True}

    line = flow_line(Step("lint", run, args={"step_commands": ("a", "b")}, best_effort=True), table, None)

    assert line == FlowLine("lint", "command", "a && b", None, None, None, (), False, None, (), None)


def test_a_built_in_agent_step_is_built_in():
    line = flow_line(agent(), {"name": "implement", "role": "coder"}, CODER)

    assert (line.kind, line.does, line.prompt, line.model, line.inputs, line.blocks, line.on_fail, line.notes) == (
        "agent", "coder", BUILT_IN_PROMPT, None, ("card", "branch"), True, None, ())
    assert line.text == (
        "You write the code.\n\n"
        + PROCESS_SAFETY_BLOCK + "\n\n"
        + METHODOLOGY_HEADING_PREFIX + "tdd.md\nRed, then green.\n\n"
        + METHODOLOGY_HEADING_PREFIX + "commits.md\nCommit often.\n"
    )


def test_an_own_prompt_replaces_the_system_text_and_the_notes_follow():
    phase = agent(name="security_review", role="security_review", prompt="Look for secrets in the diff.",
                  notes=("one_shot",), on_fail=Goto("implement", 1), model="opus")
    table = {"name": "security_review", "role": "security_review",
             "prompt": {"path": ".unlit/prompts/security.md", "text": "Look for secrets in the diff."}}

    line = flow_line(phase, table, OWN)

    assert (line.prompt, line.model, line.on_fail, line.notes) == (
        ".unlit/prompts/security.md", "opus", "implement", ("one_shot",))
    assert line.text == (
        "Look for secrets in the diff.\n\n" + PROCESS_SAFETY_BLOCK + "\n\n" + engine_notes(("one_shot",)) + "\n"
    )
    assert METHODOLOGY_HEADING_PREFIX not in line.text


def test_instructions_sit_after_the_methodology():
    line = flow_line(agent(instructions="\nRun the linter first.\n"), {"name": "implement", "role": "coder"}, CODER)

    assert line.text.endswith(
        METHODOLOGY_HEADING_PREFIX + "commits.md\nCommit often.\n\n" + INSTRUCTIONS_HEADING + "\nRun the linter first.\n"
    )


def test_blank_instructions_and_a_newline_only_system_are_left_out():
    blank = RoleBundle(name="coder", system="\n\n", policy=POLICY)

    line = flow_line(agent(instructions="  \n"), {"name": "implement", "role": "coder"}, blank)

    assert line.text == PROCESS_SAFETY_BLOCK + "\n"


@pytest.mark.parametrize("limit, minutes", [
    pytest.param(timedelta(minutes=45), 45.0, id="45 minutes"),
    pytest.param(timedelta(seconds=90), 1.5, id="a minute and a half"),
    pytest.param(None, None, id="no limit"),
])
def test_minutes_is_the_limit(limit, minutes):
    assert flow_line(agent(limit=limit), {"name": "implement", "role": "coder"}, CODER).minutes == minutes


def test_an_advisory_agent_step_does_not_block():
    assert flow_line(agent(blocks=False), {"name": "implement", "role": "coder"}, CODER).blocks is False


def test_an_agent_step_needs_its_role():
    with pytest.raises(ValueError, match="the agent phase 'implement' needs its role bundle"):
        flow_line(agent(), {"name": "implement", "role": "coder"}, None)
```

Append to `tests/modules/workflow/application/logic/test_brief.py` (add `standing_text` to the existing
`from unlit.modules.workflow.application.logic.brief import (...)` list, keeping it sorted; `RoleBundle`, `Policy`,
`RenderedPrompt` are already imported there; `Path` is too):

```python
@pytest.mark.parametrize("methodology, instructions", [
    pytest.param({}, None, id="no methodology"),
    pytest.param({"tdd.md": "Red, then green.\n"}, None, id="one methodology file"),
    pytest.param({"tdd.md": "Red.\n", "commits.md": "Commit.\n"}, "Run the linter.", id="instructions"),
])
def test_the_standing_text_is_the_start_of_every_brief(methodology, instructions):
    role = RoleBundle(
        name="coder",
        system="You write the code.\n",
        policy=Policy(allowed_tools=["Read"], default_model={"claude": "sonnet"}, max_attempts=1),
        methodology=methodology,
    )

    brief = compose_brief(
        role,
        RenderedPrompt(phase="implement", text="# phase: implement\n"),
        instructions=instructions,
        feedback="fix the test",
    )

    assert brief.startswith(standing_text(role, instructions, None))
    assert brief[len(standing_text(role, instructions, None)):].startswith("\n# phase: implement")
```

- [ ] **Step 2: Run the tests to verify they fail**

Run: `export TMPDIR=/home/mtts/.cache/ur-tmp; uv run pytest -q tests/modules/workflow/application/logic/test_flow_lines.py tests/modules/workflow/application/logic/test_brief.py`
Expected: collection errors — `ImportError: cannot import name 'standing_text'` and
`ModuleNotFoundError: No module named '...flow_lines'`.

- [ ] **Step 3: Add `FlowLine` to `domain/declaration.py`**

Insert directly after `class LeftOut` (before `class FlowPlan`):

```python
@dataclass(frozen=True)
class FlowLine:
    """One phase of a composed `task`, as it is shown to a person.

    `name` is the phase's name and `kind` is `agent`, `command` (an own command step) or `engine` (any other step).
    `does` is the role an agent phase runs, the commands of a command step joined by `" && "`, or the step word of an
    engine step. `prompt` is the path of the repository's prompt or `built-in` for an agent phase, else `None`; `model`,
    `minutes` (its time limit) and `text` (what each of its briefs holds before the rendered inputs, then its engine
    notes) are an agent phase's, else `None`; `inputs` and `notes` are an agent phase's, else empty. `blocks` is whether
    a failure stops the card, and `on_fail` the phase a failure goes back to, or `None`."""

    name: str
    kind: str
    does: str
    prompt: str | None
    model: str | None
    minutes: float | None
    inputs: tuple[str, ...]
    blocks: bool
    on_fail: str | None
    notes: tuple[str, ...]
    text: str | None
```

Also extend the module docstring's list: after "a flow as read, and a flow's plan" add ", and one line of a composed
`task`" so it reads `… a flow as read, a flow's plan, and one line of a composed task.` (keep it one sentence).

- [ ] **Step 4: Add `standing_text` to `logic/brief.py`, sharing `compose_brief`'s first parts**

Replace the first five statements of `compose_brief`'s body (from `parts: list[str] = [role.system] ...` through the
`if instructions is not None and instructions.strip():` block) with one call, and add the helper and the new function.
The full new section of `brief.py` (after `PROCESS_SAFETY_BLOCK`'s docstring, before `def _result_contract`):

```python
def standing_text(role: RoleBundle, instructions: str | None, notes: str | None) -> str:
    """What every brief of a phase holds before its rendered prompt, then `notes`, as `compose_brief` joins them.

    The parts are those `compose_brief` starts with (the role's system text, left out when it is only newlines;
    `PROCESS_SAFETY_BLOCK`; one part per methodology file; `INSTRUCTIONS_HEADING` and `instructions` when
    `instructions` is not blank), then `notes` when it is not blank; each stripped of leading and trailing newlines,
    joined by one blank line, ending in one newline. With `notes` `None` or blank, every brief `compose_brief` gives for
    `role` and `instructions` starts with it, directly followed by a newline."""
    parts = _standing_parts(role, instructions)
    if notes is not None and notes.strip():
        parts.append(notes)
    return "\n\n".join(part.strip("\n") for part in parts) + "\n"


def compose_brief(
    role: RoleBundle,
    rendered: RenderedPrompt,
    *,
    result_path: Path | str | None = None,
    result_model: type[ResultSchema] | None = None,
    feedback: str | None = None,
    instructions: str | None = None,
    notes: str | None = None,
) -> str:
    """<keep the existing docstring exactly as it is>"""
    parts = _standing_parts(role, instructions)
    parts.append(rendered.text)
    if notes is not None and notes.strip():
        parts.append(notes)
    contract = _result_contract(rendered.phase, result_path, result_model)
    if contract is not None:
        parts.append(contract)
    if feedback is not None and feedback.strip():
        parts.append(FEEDBACK_HEADING + "\n" + feedback.strip("\n"))
    return "\n\n".join(part.strip("\n") for part in parts) + "\n"


def _standing_parts(role: RoleBundle, instructions: str | None) -> list[str]:
    parts: list[str] = [role.system] if role.system.strip("\n") else []
    parts.append(PROCESS_SAFETY_BLOCK)
    for filename, body in role.methodology.items():
        parts.append(METHODOLOGY_HEADING_PREFIX + filename + "\n" + body.strip("\n"))
    if instructions is not None and instructions.strip():
        parts.append(INSTRUCTIONS_HEADING + "\n" + instructions.strip("\n"))
    return parts
```

(`compose_brief`'s output is unchanged: the parts and their order are the same as before.) Update the module
docstring's first line to: `Composing one dispatch's brief, and the standing text every brief of a phase starts
with: …` keeping the rest of the sentence.

- [ ] **Step 5: Create `logic/flow_lines.py`**

```python
"""One line of a composed `task`: what a phase does, read from the phase, its table in the flow's plan and the role
bundle it runs on."""

from collections.abc import Mapping
from typing import Any

from unlit.modules.workflow.application.logic.brief import standing_text
from unlit.modules.workflow.application.logic.engine_notes import engine_notes
from unlit.modules.workflow.domain.declaration import FlowLine
from unlit.modules.workflow.domain.phases import AgentPhase, Step
from unlit.modules.workflow.domain.roles import RoleBundle

BUILT_IN_PROMPT = "built-in"
"""The `prompt` of an agent phase whose table holds no repository prompt."""

COMMAND_STEP = "run_commands"
"""The step word of an own command step."""


def flow_line(phase: Step | AgentPhase, table: Mapping[str, Any], role: RoleBundle | None) -> FlowLine:
    """The line of `phase`, `table` being its table in the flow's plan and `role` the bundle it runs on (`None` for a
    step).

    An agent phase is `agent`, does its role, has the table's `prompt["path"]` or `BUILT_IN_PROMPT`, its model, its
    limit in minutes, its inputs, `blocks`, `on_fail`, notes, and the `standing_text` of `role`, its instructions and
    its engine notes. A step whose table's `step` is `COMMAND_STEP` is `command` and does the table's
    `args.step_commands` joined by `" && "`; any other step is `engine` and does the table's `step`. A step blocks
    unless it is best effort. An agent phase with no `role` raises `ValueError`."""
    on_fail = None if phase.on_fail is None else phase.on_fail.phase
    if isinstance(phase, AgentPhase):
        if role is None:
            raise ValueError(f"the agent phase {phase.name!r} needs its role bundle")
        prompt = table.get("prompt")
        return FlowLine(
            name=phase.name,
            kind="agent",
            does=phase.role,
            prompt=str(prompt["path"]) if isinstance(prompt, Mapping) else BUILT_IN_PROMPT,
            model=phase.model,
            minutes=None if phase.limit is None else phase.limit.total_seconds() / 60,
            inputs=tuple(phase.inputs),
            blocks=phase.blocks,
            on_fail=on_fail,
            notes=tuple(phase.notes),
            text=standing_text(role, phase.instructions, engine_notes(phase.notes)),
        )
    word = str(table["step"])
    if word == COMMAND_STEP:
        kind, does = "command", " && ".join(str(command) for command in table["args"]["step_commands"])
    else:
        kind, does = "engine", word
    return FlowLine(phase.name, kind, does, None, None, None, (), not phase.best_effort, on_fail, (), None)
```

- [ ] **Step 6: Run the tests to verify they pass**

Run: `export TMPDIR=/home/mtts/.cache/ur-tmp; uv run pytest -q tests/modules/workflow/application/logic/test_flow_lines.py tests/modules/workflow/application/logic/test_brief.py`
Expected: all PASS (the existing `test_brief.py` tests included — `compose_brief`'s output did not change).

- [ ] **Step 7: Run the gates on the touched area**

Run: `export TMPDIR=/home/mtts/.cache/ur-tmp; uv run pytest -q tests/modules/workflow && uv run ruff check && uv run xarch check --strict`
Expected: all green.

- [ ] **Step 8: Commit**

```bash
git add unlit/modules/workflow/domain/declaration.py unlit/modules/workflow/application/logic/brief.py \
  unlit/modules/workflow/application/logic/flow_lines.py \
  tests/modules/workflow/application/logic/test_flow_lines.py tests/modules/workflow/application/logic/test_brief.py
git commit -m "workflow: one line per phase of a flow, its text the start of every brief" -m "Plan-Hash: <the value of your brief's ## plan_hash section>"
```

---

### Task 2: The contract, `explain_task` and the controller's describe and explain answers

**Files:**
- Modify: `unlit/modules/workflow/domain/published.py`
- Modify: `unlit/modules/workflow/contract/commands.py` (the `DescribeWorkflows` class at the end; add `ExplainTask`)
- Modify: `unlit/modules/workflow/contract/results.py` (append at the end)
- Modify: `unlit/modules/workflow/contract/__init__.py`
- Modify: `unlit/modules/workflow/application/services/declared_workflows_service.py` (add `explain_task` after `explain`)
- Modify: `unlit/modules/workflow/application/controller.py:96-100` (`describe_workflows`) and add `explain_task`
- Test: `tests/modules/workflow/domain/test_published.py` (add params)
- Test: `tests/modules/workflow/application/test_describe_workflows.py` (add tests)
- Test: `tests/modules/workflow/application/test_explain_task.py` (create)

**Interfaces:**
- Consumes: `FlowLine`, `flow_line`, `BUILT_IN_PROMPT`, `standing_text` (Task 1); `base_role(phase, bundles) -> str`,
  `phase_role(phase, base, default_harness) -> RoleBundle` (`logic/phase_role.py`);
  `DeclaredWorkflowsService.explain(max_fixes, edits) -> tuple[Workflow, FlowPlan]`,
  `.describe(max_fixes, task_edits) -> tuple[WorkflowDescription, ...]`.
- Produces:
  - `DescribeWorkflows(max_fixes: int | None = None, task_edits: Mapping[str, object] | None = None)`.
  - `ExplainTask(max_fixes: int | None = None, task_edits: Mapping[str, object] | None = None)`.
  - `TaskEditsRefused(problems: tuple[DeclarationProblem, ...])`;
    `TaskExplained(flow: tuple[FlowLine, ...], left_out: tuple[LeftOut, ...], warnings: tuple[str, ...], digest: str)`;
    `DescribeWorkflowsResult = WorkflowsDescribed | TaskEditsRefused`; `ExplainTaskResult = TaskExplained | TaskEditsRefused`.
  - `DeclaredWorkflowsService.explain_task(max_fixes: int | None, edits: Mapping[str, object] | None) -> TaskExplained`.
  - `WorkflowController.describe_workflows(cmd) -> DescribeWorkflowsResult`, `.explain_task(cmd: ExplainTask) -> ExplainTaskResult`.

- [ ] **Step 1: Write the pin of today's describe answer (passes once the field exists) and the failing tests**

Append to `tests/modules/workflow/application/test_describe_workflows.py` (extend the imports: add
`DeclarationProblem`, `TaskEditsRefused` to the `unlit.modules.workflow.contract` import, keeping it sorted):

```python
QUICK = {"remove": ["spec", "validate_spec", "plan", "validate_plan"]}


def test_no_flow_is_today_s_answer() -> None:
    service = declared().service
    controller = walk_parts().controller

    assert DescribeWorkflows() == DescribeWorkflows(max_fixes=None, task_edits=None)
    assert controller.describe_workflows(DescribeWorkflows(task_edits=None)) == WorkflowsDescribed((
        WorkflowDescription("task", service.task().digest(), TASK_AGENTS),
        WorkflowDescription("integrate", service.integrate().digest(), ("resolve",)),
    ))
    assert controller.describe_workflows(DescribeWorkflows(2, None)) == controller.describe_workflows(
        DescribeWorkflows(max_fixes=2))


def test_a_flow_is_described_with_its_task() -> None:
    service = declared().service
    controller = walk_parts().controller

    plain = controller.describe_workflows(DescribeWorkflows(task_edits=QUICK))
    checked = controller.describe_workflows(DescribeWorkflows(max_fixes=2, task_edits=QUICK))

    assert plain == WorkflowsDescribed((
        WorkflowDescription("task", service.task(None, QUICK).digest(), ("explore", "implement", "review")),
        WorkflowDescription("integrate", service.integrate().digest(), ("resolve",)),
    ))
    assert checked == WorkflowsDescribed((
        WorkflowDescription("task", service.task(2, QUICK).digest(), ("explore", "implement", "review", "fix")),
        WorkflowDescription("integrate", service.integrate().digest(), ("resolve",)),
        WorkflowDescription("repair", service.repair(2, QUICK).digest(), ("fix",)),
    ))


def test_a_flow_with_an_own_agent_step_describes_it() -> None:
    edits = {"step": {"audit": {"prompt": {"path": ".unlit/prompts/audit.md", "text": "Audit."}, "after": "review"}}}

    described = walk_parts().controller.describe_workflows(DescribeWorkflows(task_edits=edits))

    assert described.workflows[0].agent_phases == TASK_AGENTS + ("audit",)


def test_a_flow_that_does_not_resolve_is_refused() -> None:
    described = walk_parts().controller.describe_workflows(DescribeWorkflows(task_edits={"steps": ["worktree"]}))

    assert described == TaskEditsRefused(
        (DeclarationProblem("steps[0]", "'worktree' is placed by the engine and is not written"),))
```

Add three params to `tests/modules/workflow/domain/test_published.py` (also import `declaration` from
`unlit.modules.workflow.domain`):

```python
    pytest.param(published.DeclarationProblem, declaration.DeclarationProblem, id="DeclarationProblem"),
    pytest.param(published.LeftOut, declaration.LeftOut, id="LeftOut"),
    pytest.param(published.FlowLine, declaration.FlowLine, id="FlowLine"),
```

Create `tests/modules/workflow/application/test_explain_task.py`:

```python
"""Integration: the run's `task` explained line by line, through the controller over the fakes."""

from pathlib import Path

import pytest

from tests.modules.workflow.application.helpers import walk_parts
from tests.modules.workflow.application.services.declared_workflows import bundle, declared, role_files
from unlit.modules.workflow.application.logic.brief import PROCESS_SAFETY_BLOCK
from unlit.modules.workflow.application.logic.engine_notes import engine_notes
from unlit.modules.workflow.contract import (
    DeclarationProblem,
    ExplainTask,
    FlowLine,
    LeftOut,
    TaskEditsRefused,
    TaskExplained,
)
from unlit.modules.workflow.domain.errors import RoleBundleError

TASK_DIGEST = "1c951e88bc6d72dadcb5d3a4b18f58f9c9f75ac47302fdaaadea4d347314de62"
TASK_NAMES = ("worktree", "explore", "mark_in_progress", "plan_check", "spec", "validate_spec", "plan", "validate_plan",
              "mark_validated", "docs_commit", "implement", "review", "verify", "mark_done")
SECURITY_TEXT = "Look for secrets in the diff."
OWNERS = {
    "steps": ["explore", "implement", "security_review"],
    "step": {"security_review": {"prompt": {"path": ".unlit/prompts/security.md", "text": SECURITY_TEXT},
                                 "blocks": True, "on_fail": "implement"}},
}
OWN_INPUTS = ("card", "parent_story", "branch", "base_branch", "feedback")


def standing(*parts: str) -> str:
    """`parts` as a brief joins them: each stripped of newlines at both ends, one blank line between, one newline at
    the end."""
    return "\n\n".join(part.strip("\n") for part in parts) + "\n"


def engine(name: str, does: str, blocks: bool = True) -> FlowLine:
    return FlowLine(name, "engine", does, None, None, None, (), blocks, None, (), None)


def explained(**fields: object) -> TaskExplained:
    return walk_parts().controller.explain_task(ExplainTask(**fields))


def test_the_owners_flow_line_for_line():
    answer = explained(task_edits=OWNERS)

    assert answer == TaskExplained(
        flow=(
            engine("worktree", "ensure_worktree"),
            FlowLine("explore", "agent", "explorer", "built-in", None, None,
                     ("card", "parent_story", "repo_docs", "verification"), True, None, (),
                     standing(bundle("explorer").system, PROCESS_SAFETY_BLOCK)),
            engine("mark_in_progress", "set_card_status", blocks=False),
            FlowLine("implement", "agent", "coder", "built-in", None, None, OWN_INPUTS, True, None,
                     ("no_plan", "no_spec", "no_plan_hash"),
                     standing(bundle("coder").system, PROCESS_SAFETY_BLOCK,
                              engine_notes(("no_plan", "no_spec", "no_plan_hash")))),
            FlowLine("security_review", "agent", "security_review", ".unlit/prompts/security.md", None, None,
                     OWN_INPUTS, True, "implement", ("one_shot",),
                     standing(SECURITY_TEXT, PROCESS_SAFETY_BLOCK, engine_notes(("one_shot",)))),
            engine("verify", "run_suite"),
            engine("mark_done", "set_card_status", blocks=False),
        ),
        left_out=(),
        warnings=(),
        digest=declared().service.task(None, OWNERS).digest(),
    )
    assert "## Engine notes" in answer.flow[4].text


def test_the_built_in_flow_is_fourteen_lines():
    answer = explained()

    agents = [line for line in answer.flow if line.kind == "agent"]
    assert tuple(line.name for line in answer.flow) == TASK_NAMES
    assert (answer.left_out, answer.warnings, answer.digest) == ((), (), TASK_DIGEST)
    assert [(line.prompt, line.notes) for line in agents] == [("built-in", ())] * 7
    assert all(line.text == standing(bundle(line.does).system, PROCESS_SAFETY_BLOCK) for line in agents)
    assert all(line.text.startswith(role_files().load(line.does).system) for line in agents)
    assert [line.does for line in answer.flow if line.kind == "engine"] == [
        "ensure_worktree", "set_card_status", "find_validated_plan", "mark_validated", "commit_documents", "run_suite",
        "set_card_status"]


def test_a_checked_explain_is_seventeen_lines():
    answer = explained(max_fixes=2)

    names = tuple(line.name for line in answer.flow)
    lines = {line.name: line for line in answer.flow}
    assert names == TASK_NAMES[:12] + ("check", "fix", "recheck") + TASK_NAMES[12:]
    assert (lines["check"].kind, lines["check"].does) == ("engine", "run_check")
    assert (lines["fix"].kind, lines["fix"].does, lines["fix"].prompt) == ("agent", "fixer", "built-in")
    assert (lines["recheck"].does, lines["recheck"].on_fail) == ("run_check", "fix")
    assert answer.digest == declared().service.task(2).digest()


def test_what_the_flow_leaves_out_and_warns():
    answer = explained(task_edits={"remove": ["spec", "plan"], "verify": False})

    assert tuple(line.name for line in answer.flow) == (
        "worktree", "explore", "mark_in_progress", "implement", "review", "mark_done")
    assert answer.left_out == (LeftOut("validate_spec", "spec"), LeftOut("validate_plan", "plan"))
    assert answer.warnings == ("no verification: this flow has no verify step, so no suite runs on a subtask",)


def test_an_own_command_step_is_its_commands():
    edits = {"step": {"lint": {"run": ["ruff check", "ty check"], "after": "implement", "blocks": False}}}

    lines = {line.name: line for line in explained(task_edits=edits).flow}

    assert lines["lint"] == FlowLine("lint", "command", "ruff check && ty check", None, None, None, (), False, None, (),
                                     None)


def test_a_built_in_step_with_a_model_and_a_limit_shows_them():
    edits = {"step": {"implement": {"model": "opus", "timeout_minutes": 45}}}

    line = {line.name: line for line in explained(task_edits=edits).flow}["implement"]

    assert (line.does, line.model, line.minutes, line.prompt) == ("coder", "opus", 45.0, "built-in")
    assert line.text == standing(bundle("coder").system, PROCESS_SAFETY_BLOCK)


def test_a_flow_that_does_not_resolve_is_refused():
    assert explained(task_edits={"steps": ["validate_plan"]}) == TaskEditsRefused(
        (DeclarationProblem("steps[0]", "'validate_plan' needs the step 'plan' before it"),))


def test_a_role_that_does_not_load_with_no_flow_propagates():
    broken = RoleBundleError("system.md is empty", role="coder", path=Path("coder/system.md"))
    walk = walk_parts(workflows=declared(role_files(coder=broken)).service)

    with pytest.raises(RoleBundleError):
        walk.controller.explain_task(ExplainTask())
```

The owner's lines (inputs, notes, roles) were read from `DeclaredWorkflowsService.explain(None, OWNERS)` while
planning; `RoleBundleError` is built as `test_declared_workflows_service.py:31` builds it.

- [ ] **Step 2: Run the tests to verify they fail**

Run: `export TMPDIR=/home/mtts/.cache/ur-tmp; uv run pytest -q tests/modules/workflow/application/test_describe_workflows.py tests/modules/workflow/application/test_explain_task.py tests/modules/workflow/domain/test_published.py`
Expected: FAIL — `ImportError: cannot import name 'TaskEditsRefused'` (and `ExplainTask`, `FlowLine`, …), and
`AttributeError: module ... published has no attribute 'DeclarationProblem'`.

- [ ] **Step 3: Re-export the records in `domain/published.py`**

Add these three lines, keeping the file sorted by module then name:

```python
from unlit.modules.workflow.domain.declaration import DeclarationProblem as DeclarationProblem
from unlit.modules.workflow.domain.declaration import FlowLine as FlowLine
from unlit.modules.workflow.domain.declaration import LeftOut as LeftOut
```

- [ ] **Step 4: The commands**

In `contract/commands.py`, replace the `DescribeWorkflows` class and add `ExplainTask` after it:

```python
@dataclass(frozen=True)
class DescribeWorkflows:
    """Describe each declared workflow: its name, its current digest and the agent phases it dispatches. With no
    `max_fixes`, `task` then `integrate`; with a `max_fixes` of at least 1, the checked `task` for that cap, `integrate`,
    then `repair` for that cap. With `task_edits`, the run's flow, `task` and `repair` are those the flow composes into;
    `integrate` is the same either way."""

    max_fixes: int | None = None
    task_edits: Mapping[str, object] | None = None


@dataclass(frozen=True)
class ExplainTask:
    """Explain the run's `task` phase by phase: the checked `task` for `max_fixes` when it is given, composed from the
    flow `task_edits` when it is given, else the bundled one."""

    max_fixes: int | None = None
    task_edits: Mapping[str, object] | None = None
```

(`Mapping` is already imported in `commands.py`.)

- [ ] **Step 5: The results**

Append to `contract/results.py` (and change its import to
`from unlit.modules.workflow.domain.published import DeclarationProblem, FlowLine, LeftOut, SubtaskSummary`):

```python
@dataclass(frozen=True)
class TaskEditsRefused:
    """The run's flow does not resolve: `problems` holds every problem of the first stage that found any, in order."""

    problems: tuple[DeclarationProblem, ...]


DescribeWorkflowsResult = WorkflowsDescribed | TaskEditsRefused
"""What describing the declared workflows answers."""


@dataclass(frozen=True)
class TaskExplained:
    """The run's `task`: one line per phase, in order; the built-in steps the flow leaves out; the flow's warnings; the
    workflow's digest."""

    flow: tuple[FlowLine, ...]
    left_out: tuple[LeftOut, ...]
    warnings: tuple[str, ...]
    digest: str


ExplainTaskResult = TaskExplained | TaskEditsRefused
"""What explaining the run's `task` answers."""
```

Also change `WorkflowsDescribed`'s docstring to: `"""Every declared workflow, in the order the command describes."""`
(it lists `repair` too since 06).

- [ ] **Step 6: Export them from `contract/__init__.py`**

Add `ExplainTask` to the commands import; `DescribeWorkflowsResult`, `ExplainTaskResult`, `TaskEditsRefused`,
`TaskExplained` to the results import; `DeclarationProblem`, `FlowLine`, `LeftOut` to the `domain.published` import
(each list kept sorted as ruff's isort wants). Add to `__all__`, right after `"WorkflowsDescribed",`:

```python
    "DescribeWorkflowsResult",
    "ExplainTask",
    "TaskExplained",
    "TaskEditsRefused",
    "ExplainTaskResult",
```

and after `"Adoption",` … at the end of the published names, add `"DeclarationProblem"`, `"FlowLine"`, `"LeftOut"`
(after `"CheckpointRecord"`, `"HarnessAssignment"` respectively, keeping that block alphabetical).

- [ ] **Step 7: `DeclaredWorkflowsService.explain_task`**

In `declared_workflows_service.py`, add imports:

```python
from unlit.modules.workflow.application.logic.flow_lines import flow_line
from unlit.modules.workflow.application.logic.phase_role import base_role, phase_role
from unlit.modules.workflow.contract import TaskExplained, WorkflowDescription
from unlit.modules.workflow.domain.roles import RoleBundle
```

(replace the existing `from unlit.modules.workflow.contract import WorkflowDescription`). Add after `explain`:

```python
    def explain_task(self, max_fixes: int | None, edits: Mapping[str, object] | None) -> TaskExplained:
        """`explain(max_fixes, edits)` line by line: one `flow_line` per phase of the workflow, in order, each built
        from the phase, the plan's table of the same name and, for an agent phase, the bundle it runs on, `phase_role`
        of the bundle `base_role` names, with no harness; then the plan's `left_out` and `warnings`, and the workflow's
        digest. Each bundle is loaded once and `names()` asked at most once. It raises what `explain` raises; a role
        whose load fails raises that error."""
        workflow, plan = self.explain(max_fixes, edits)
        tables = {str(table["name"]): table for table in plan.tables}
        bundles: list[str] | None = None
        loaded: dict[str, RoleBundle] = {}
        lines = []
        for phase in workflow.phases:
            role: RoleBundle | None = None
            if isinstance(phase, AgentPhase):
                if bundles is None:
                    bundles = self._roles.names()
                name = base_role(phase, bundles)
                if name not in loaded:
                    loaded[name] = self._roles.load(name)
                role = phase_role(phase, loaded[name], "")
            lines.append(flow_line(phase, tables[phase.name], role))
        return TaskExplained(tuple(lines), plan.left_out, plan.warnings, workflow.digest())
```

- [ ] **Step 8: The controller's two answers**

In `controller.py`: add `DescribeWorkflowsResult`, `ExplainTask`, `ExplainTaskResult`, `TaskEditsRefused` to the
contract import (sorted), and `WorkflowDeclarationError` to the `domain.errors` import (sorted). Replace
`describe_workflows` and add `explain_task` after it:

```python
    def describe_workflows(self, cmd: DescribeWorkflows) -> DescribeWorkflowsResult:
        """Every declared workflow with its name, current digest and agent phase names: with no `cmd.max_fixes`, `task`
        then `integrate`; with a `cmd.max_fixes` of at least 1, the checked `task` for that cap, `integrate`, then
        `repair` for that cap. With `cmd.task_edits`, `task` and `repair` are those the flow composes into. Compiles
        nothing.

        `WorkflowsDescribed` with the workflows; with no `cmd.task_edits`, the same for equal `max_fixes`.
        `TaskEditsRefused` with every problem of the flow's first failing stage when it does not resolve. Any other
        exception propagates."""
        try:
            return WorkflowsDescribed(self._workflows.describe(cmd.max_fixes, cmd.task_edits))
        except WorkflowDeclarationError as error:
            return TaskEditsRefused(error.problems)

    def explain_task(self, cmd: ExplainTask) -> ExplainTaskResult:
        """The run's `task` phase by phase: the checked `task` for `cmd.max_fixes` when given, composed from
        `cmd.task_edits` when given.

        `TaskExplained` with one line per phase, what the flow leaves out, its warnings and the workflow's digest; with
        no `cmd.task_edits`, the bundled `task`, nothing left out and no warning. `TaskEditsRefused` with every problem
        of the flow's first failing stage when it does not resolve. A role bundle that does not load, and any other
        exception, propagates."""
        try:
            return self._workflows.explain_task(cmd.max_fixes, cmd.task_edits)
        except WorkflowDeclarationError as error:
            return TaskEditsRefused(error.problems)
```

- [ ] **Step 9: Run the tests to verify they pass**

Run: `export TMPDIR=/home/mtts/.cache/ur-tmp; uv run pytest -q tests/modules/workflow/application/test_describe_workflows.py tests/modules/workflow/application/test_explain_task.py tests/modules/workflow/domain/test_published.py`
Expected: all PASS, the four existing describe tests included.

- [ ] **Step 10: Run the gates**

Run: `export TMPDIR=/home/mtts/.cache/ur-tmp; uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green. If `xarch check --strict` flags `explain_task` in the controller as a forwarder, it is not one: it
catches and answers; read the message and keep the `try`/`except` shape it asks for (do not loosen a rule).

- [ ] **Step 11: Commit**

```bash
git add unlit/modules/workflow/domain/published.py unlit/modules/workflow/contract/ \
  unlit/modules/workflow/application/services/declared_workflows_service.py unlit/modules/workflow/application/controller.py \
  tests/modules/workflow/domain/test_published.py tests/modules/workflow/application/test_describe_workflows.py \
  tests/modules/workflow/application/test_explain_task.py
git commit -m "workflow: the controller describes and explains the run's flow" -m "Plan-Hash: <the value of your brief's ## plan_hash section>"
```

---

### Task 3: The walk takes the flow: its workflow, its protected prompt paths, its warning and its refusal

**Files:**
- Modify: `unlit/modules/workflow/application/logic/protected_paths.py` (add `prompt_paths`)
- Modify: `unlit/modules/workflow/contract/commands.py` (`WalkSubtask`: field and docstring)
- Modify: `unlit/modules/workflow/application/services/walk_service.py` (`walk`, `_workflow`, `_binding`, new `_unverified`)
- Modify: `unlit/modules/workflow/application/controller.py` (`walk_subtask`)
- Modify: `tests/modules/workflow/contract/test_commands.py:25-27` (`FIELDS` gains `"task_edits"`)
- Test: `tests/modules/workflow/application/logic/test_protected_paths.py` (add tests)
- Test: `tests/modules/workflow/application/test_walk_declared.py` (create; the controller-over-fakes half)

**Interfaces:**
- Consumes: `DeclaredWorkflowsService.explain(max_fixes, edits) -> tuple[Workflow, FlowPlan]`,
  `.repair(max_fixes, edits) -> Workflow`, `.task(max_fixes) -> Workflow`; `protected_entries(protected) -> list[str]`;
  `FlowPlan.tables` (each a mapping; an own or overridden agent step's has `"prompt": {"path", "text"}`).
- Produces:
  - `prompt_paths(plan: FlowPlan) -> tuple[str, ...]` in `logic/protected_paths.py`.
  - `WalkSubtask.task_edits: Mapping[str, object] | None = None` (last field).
  - `NO_VERIFICATION = "no verification: this flow has no verify step, so no suite ran on {branch}"` and
    `FLOW_REFUSED = "the run's recorded flow no longer resolves: {error}"` constants; `NO_VERIFICATION` in
    `walk_service.py`, `FLOW_REFUSED` in `controller.py`.

- [ ] **Step 1: Write the failing tests**

Append to `tests/modules/workflow/application/logic/test_protected_paths.py` (add `prompt_paths` to its import and
`from unlit.modules.workflow.domain.declaration import FlowPlan`):

```python
def test_the_prompt_paths_are_each_table_s_prompt_path_in_order():
    plan = FlowPlan(
        tables=(
            {"name": "worktree", "step": "ensure_worktree"},
            {"name": "audit", "role": "audit", "prompt": {"path": ".unlit/prompts/audit.md", "text": "Audit."}},
            {"name": "implement", "role": "coder"},
            {"name": "fix", "role": "fixer", "prompt": {"path": ".unlit/prompts/fix.md", "text": "Fix."}},
        ),
        left_out=(),
        warnings=(),
    )

    assert prompt_paths(plan) == (".unlit/prompts/audit.md", ".unlit/prompts/fix.md")


def test_a_plan_with_no_prompt_has_no_prompt_path():
    assert prompt_paths(FlowPlan(({"name": "worktree", "step": "ensure_worktree"},), (), ())) == ()
```

Change `tests/modules/workflow/contract/test_commands.py`'s `FIELDS` so its last line reads
`"check_commands", "max_fixes", "protected", "task_edits"]` (nothing else in that file changes), and append there:

```python
def test_a_walk_carries_no_flow_by_default():
    assert a_command().task_edits is None
    assert a_command(task_edits={"verify": False}) != a_command()
```

Create `tests/modules/workflow/application/test_walk_declared.py` with the controller-over-fakes tests (Task 4 appends
the end-to-end ones to the same file):

```python
"""Integration: walking one subtask through the run's flow, through the controller; over the fakes for what the walk
binds and refuses, and over the real engine for how a flow's walk ends."""

import pytest

from tests.modules.workflow.application.helpers import SAVED_NAME, a_command, a_saved, walk_parts
from tests.modules.workflow.application.services.declared_workflows import declared
from unlit.modules.workflow.application.logic.resume import mismatch_message
from unlit.modules.workflow.contract import CheckpointMismatched, SubtaskWalked, WalkRefused
from unlit.modules.workflow.domain.subtask_summary import SubtaskSummary

QUICK = {"remove": ["spec", "validate_spec", "plan", "validate_plan"]}
AUDIT_PROMPT = {"path": ".unlit/prompts/audit.md", "text": "Audit the diff."}
FIX_PROMPT = {"path": "prompts/fix.md/", "text": "Fix what the check found."}
OWN_PROMPTS = {
    "audit": {"prompt": AUDIT_PROMPT, "after": "review"},
    "implement": {"prompt": {"path": ".unlit/prompts/audit.md", "text": "Write the code."}},
}
PROMPTED = {"step": {**OWN_PROMPTS, "fix": {"prompt": FIX_PROMPT}}}
"""A flow for a checked walk: its `fix` table is refused when the walk has no checker."""
UNVERIFIED = {**QUICK, "verify": False}
NOT_A_FLOW = {"steps": ["validate_plan"]}
REFUSED = "the run's recorded flow no longer resolves: steps[0]: 'validate_plan' needs the step 'plan' before it"


def first_plan(**changes):
    walk = walk_parts()
    walk.controller.walk_subtask(a_command(**changes))
    return walk.engine.plans[0]


@pytest.mark.parametrize("workflow", ["task", "repair"])
def test_the_prompt_paths_are_protected(workflow):
    plan = first_plan(workflow=workflow, check_commands=("chk a",), protected=("architecture/", "prompts/fix.md"),
                      task_edits=PROMPTED)

    assert plan.binding["protected"] == ["unlit.toml", "architecture", "prompts/fix.md", ".unlit/prompts/audit.md"]


def test_a_flow_with_no_checker_binds_no_protected_paths():
    plan = first_plan(task_edits={"step": OWN_PROMPTS})

    assert ("checks" in plan.binding, "protected" in plan.binding) == (False, False)


@pytest.mark.parametrize("changes", [
    pytest.param({}, id="unchecked task"),
    pytest.param({"check_commands": ("chk a",), "protected": ("architecture/",)}, id="checked task"),
    pytest.param({"workflow": "repair", "check_commands": ("chk a",)}, id="repair"),
    pytest.param({"workflow": "integrate"}, id="integrate"),
])
def test_a_walk_with_no_flow_has_todays_binding(changes):
    """The two calls differ only in naming the field; the exact values are pinned beside it, in the two tests below."""
    today = first_plan(**changes)
    unflowed = first_plan(task_edits=None, **changes)

    assert dict(unflowed.binding) == dict(today.binding)
    assert unflowed.deps.workflow == today.deps.workflow
    assert unflowed.deps.workflow.digest() == today.deps.workflow.digest()


def test_a_checked_walk_with_no_flow_binds_only_the_commands_protected_paths():
    plan = first_plan(check_commands=("chk a",), protected=("architecture/",))

    assert (plan.binding["checks"], plan.binding["protected"]) == (["chk a"], ["unlit.toml", "architecture"])
    assert plan.deps.workflow == declared().service.task(2)


def test_a_walk_with_no_flow_walks_the_bundled_task():
    assert first_plan(task_edits=None).deps.workflow.digest() == (
        "1c951e88bc6d72dadcb5d3a4b18f58f9c9f75ac47302fdaaadea4d347314de62")


@pytest.mark.parametrize("changes, expected", [
    pytest.param({"task_edits": QUICK}, lambda s: s.task(None, QUICK), id="task"),
    pytest.param({"task_edits": QUICK, "check_commands": ("chk a",)}, lambda s: s.task(2, QUICK), id="checked task"),
    pytest.param({"workflow": "repair", "check_commands": ("chk a",), "max_fixes": 1,
                  "task_edits": {"step": {"fix": {"model": "opus"}}}},
                 lambda s: s.repair(1, {"step": {"fix": {"model": "opus"}}}), id="repair"),
    pytest.param({"workflow": "integrate", "task_edits": NOT_A_FLOW}, lambda s: s.integrate(),
                 id="integrate ignores the flow"),
])
def test_the_walk_runs_the_workflow_the_flow_composes(changes, expected):
    assert first_plan(**changes).deps.workflow == expected(declared().service)


def test_a_flow_that_no_longer_resolves_is_refused_with_nothing_recorded():
    walk = walk_parts()

    task = walk.controller.walk_subtask(a_command(task_edits=NOT_A_FLOW))
    repair = walk.controller.walk_subtask(a_command(workflow="repair", check_commands=("chk",), task_edits=NOT_A_FLOW))

    assert (task, repair) == (WalkRefused(None, REFUSED), WalkRefused(None, REFUSED))
    assert (walk.engine.plans, walk.git.calls, walk.built) == ([], [], [])


def test_repair_with_no_checker_is_refused_before_the_flow_is_read():
    walk = walk_parts()

    answer = walk.controller.walk_subtask(a_command(workflow="repair", task_edits=NOT_A_FLOW))

    assert answer == WalkRefused(None, "the repair workflow needs a checker, and the walk was given none")


@pytest.mark.parametrize("saved_under, resumed_with", [
    pytest.param(QUICK, UNVERIFIED, id="another flow"),
    pytest.param(QUICK, None, id="no flow"),
    pytest.param(None, QUICK, id="a flow over no flow"),
])
def test_a_resume_under_another_flow_is_a_checkpoint_mismatch(saved_under, resumed_with):
    service = declared().service
    saved = a_saved(digest=service.task(None, saved_under).digest())
    walk = walk_parts()

    answer = walk.controller.walk_subtask(a_command(resume_from=saved, task_edits=resumed_with))

    expected = service.task(None, resumed_with).digest()
    assert answer == CheckpointMismatched(mismatch_message(saved, "task", expected))
    assert (walk.engine.plans, walk.git.calls) == ([], [])


def test_a_resume_under_the_same_flow_is_kept():
    agent = {"name": SAVED_NAME, "current_turn": None, "queue": [{"kwargs": {"phase": "implement", "loop": 0}}]}
    saved = a_saved(agent=agent, digest=declared().service.task(None, QUICK).digest())
    walk = walk_parts()

    answer = walk.controller.walk_subtask(a_command(resume_from=saved, task_edits=QUICK))

    assert isinstance(answer, SubtaskWalked)
    assert answer.summary.resumed_at == "implement"


@pytest.mark.parametrize("changes", [
    pytest.param({"task_edits": QUICK}, id="a flow with verify"),
    pytest.param({"task_edits": None}, id="no flow"),
    pytest.param({"workflow": "repair", "check_commands": ("chk",), "task_edits": UNVERIFIED}, id="repair"),
    pytest.param({"workflow": "integrate", "task_edits": UNVERIFIED}, id="integrate"),
])
def test_the_no_verification_warning_is_never_for_repair_or_with_verify(changes):
    answer = walk_parts().controller.walk_subtask(a_command(**changes))

    assert answer == SubtaskWalked(SubtaskSummary(warnings=[]))
```

Notes for the engineer on these tests:
- `walk_parts()` answers every walk with `echo_warnings` (a summary carrying the warnings handed to the engine), so
  `SubtaskWalked(SubtaskSummary(warnings=[]))` is a clean walk; `walk.built` stays `[]` when the refusal comes before
  the agent runner, checkpoints and steps are built. If `SubtaskSummary()` with `resumed_at=None` does not compare
  equal to what the walk answers, compare `answer.summary.warnings == []` and `isinstance(answer, SubtaskWalked)`
  instead — keep the assertion on warnings exact.
- In `test_the_prompt_paths_are_protected`: `prompts/fix.md/` (the flow's `fix` prompt, trailing slash) normalizes to
  `prompts/fix.md`, already given in `cmd.protected`, so it appears once; `.unlit/prompts/audit.md` is the prompt of
  both `audit` and `implement` and appears once. For `repair`, the plan read is `explain(cmd.max_fixes, cmd.task_edits)`'s,
  so the `audit`/`implement` paths are protected for `repair` too (§3.5). While planning, `explain(2, PROMPTED)`
  gave the prompt paths `.unlit/prompts/audit.md` (implement), `.unlit/prompts/audit.md` (audit), `prompts/fix.md/`
  (fix), in that order; `explain(None, PROMPTED)` refuses `step.fix: is not a step of this flow`, which is why the
  no-checker test uses `{"step": OWN_PROMPTS}`.

- [ ] **Step 2: Run the tests to verify they fail**

Run: `export TMPDIR=/home/mtts/.cache/ur-tmp; uv run pytest -q tests/modules/workflow/application/logic/test_protected_paths.py tests/modules/workflow/contract/test_commands.py tests/modules/workflow/application/test_walk_declared.py`
Expected: FAIL — `ImportError: cannot import name 'prompt_paths'`, `TypeError: WalkSubtask.__init__() got an unexpected
keyword argument 'task_edits'`, and `test_walk_subtask_takes_a_stop_signal_and_no_other_stop` failing on `FIELDS`.

- [ ] **Step 3: `prompt_paths`**

Append to `logic/protected_paths.py` (add `from unlit.modules.workflow.domain.declaration import FlowPlan` to its
imports; extend the module docstring to `Which paths a check protects from its fixer, the prompt files of a flow's
plan, and which of them differ between two fingerprints.`):

```python
def prompt_paths(plan: FlowPlan) -> tuple[str, ...]:
    """The `path` of the `prompt` of every table of `plan` that holds one, in the plan's order, as written."""
    return tuple(
        str(table["prompt"]["path"]) for table in plan.tables if isinstance(table.get("prompt"), Mapping)
    )
```

(`Mapping` is already imported there from `collections.abc`.)

- [ ] **Step 4: `WalkSubtask.task_edits`**

In `contract/commands.py`, add as the last field of `WalkSubtask`:

```python
    task_edits: Mapping[str, object] | None = None
```

and extend its docstring: after the sentence `None of the three is validated here.` insert
`` `task_edits` is the run's flow, or `None`: with it, `task` and `repair` are those the flow composes into, and the
fixer may not change any of its prompt files either; `integrate` ignores it. `` (keep `Each command has its own
`extra_context`.` last).

- [ ] **Step 5: The walk service**

In `walk_service.py` add imports:

```python
from unlit.modules.workflow.application.logic.protected_paths import prompt_paths, protected_entries
from unlit.modules.workflow.domain.declaration import FlowPlan
```

(replace the existing `protected_paths` import line). Add below `REPAIR_NEEDS_CHECKER`:

```python
NO_VERIFICATION = "no verification: this flow has no verify step, so no suite ran on {branch}"
"""The warning a `task` walk with a flow that has no `verify` step ends with."""
```

In `walk`, change the first two lines and the summary's warnings line, and rename nothing else:

```python
        workflow, flow_plan = self._workflow(cmd)
        binding = self._binding(cmd, workflow, flow_plan)
```

```python
        summary.warnings = [*summary.warnings, *plan.deps.agent_runner.warnings, *self._unverified(cmd, workflow)]
```

Replace `_workflow` and `_binding`'s checker block, and add `_unverified`:

```python
    def _workflow(self, cmd: WalkSubtask) -> tuple[Workflow, FlowPlan | None]:
        if cmd.workflow == "repair":
            if not cmd.check_commands:
                raise EngineError(REPAIR_NEEDS_CHECKER)
            repair = self._workflows.repair(cmd.max_fixes, cmd.task_edits)
            if cmd.task_edits is None:
                return repair, None
            return repair, self._workflows.explain(cmd.max_fixes, cmd.task_edits)[1]
        if cmd.workflow == "integrate":
            return self._workflows.integrate(), None
        max_fixes = cmd.max_fixes if cmd.check_commands else None
        if cmd.task_edits is None:
            return self._workflows.task(max_fixes), None
        return self._workflows.explain(max_fixes, cmd.task_edits)

    def _binding(self, cmd: WalkSubtask, workflow: Workflow, flow_plan: FlowPlan | None) -> dict[str, Any]:
        binding = subtask_context(cmd.subtask, cmd.repo_dir, cmd.commands, card=cmd.card, parent_story=cmd.parent_story)
        refused = reserved_keys_error(cmd.extra_context)
        if refused is not None:
            raise refused
        binding.update(cmd.extra_context)
        binding.update(document_paths(workflow, cmd.card))
        binding["repo_documents"] = self._repo_docs.read(cmd.subtask.worktree_path, cmd.repo_dir)
        if cmd.check_commands:
            protected = protected_entries(cmd.protected)
            if flow_plan is not None:
                protected = protected_entries([*protected, *prompt_paths(flow_plan)])
            binding.pop("checks", None)
            binding.pop("protected", None)
            binding["checks"] = list(cmd.check_commands)
            binding["protected"] = protected
        return binding

    @staticmethod
    def _unverified(cmd: WalkSubtask, workflow: Workflow) -> list[str]:
        if cmd.workflow != "task" or cmd.task_edits is None or "verify" in workflow.phase_names:
            return []
        return [NO_VERIFICATION.format(branch=cmd.subtask.branch)]
```

(`protected_entries` of its own answer gives that answer again, so the bad-entry `ValueError` of `cmd.protected` is
raised exactly as today, and each prompt path is normalized and kept once.)

Update `walk`'s docstring, keeping every sentence that holds and changing these:
- First paragraph's workflow sentence becomes: `The workflow is `repair` for `cmd.max_fixes`; `integrate`; or `task`,
  the checked `task` for `cmd.max_fixes` when `cmd.check_commands` is not empty. With `cmd.task_edits`, `task` and
  `repair` are those the flow composes into (`integrate` does not read it), and a flow that does not resolve raises
  `WorkflowDeclarationError` before anything is recorded, run or asked of git; a `repair` walk with no
  `cmd.check_commands` raises `EngineError` (no phase) before the flow is read.`
- After `` `protected` (`protected_entries` of `cmd.protected`) `` add `` followed, with `cmd.task_edits` and for a
  `task` or `repair` walk, by the prompt path of every table of the flow's plan, each normalized and once ``.
- The last-but-one sentence becomes: `The summary's warnings are the engine's, then every warning the walk's agent
  runner collected, then, for a `task` walk with `cmd.task_edits` whose workflow has no `verify` phase, one
  `NO_VERIFICATION` warning naming the subtask's branch.`

- [ ] **Step 6: The controller answers the flow's refusal**

In `controller.py` add below the imports:

```python
FLOW_REFUSED = "the run's recorded flow no longer resolves: {error}"
"""The message of a walk refused because the run's flow no longer resolves."""
```

In `walk_subtask`, add as the **first** `except` clause:

```python
        except WorkflowDeclarationError as error:
            return WalkRefused(None, FLOW_REFUSED.format(error=error))
```

and in its docstring, after `` a `repair` walk with no checker): nothing more recorded. `` add the sentence
`` `WalkRefused` with no phase and `the run's recorded flow no longer resolves: <problems>` when `cmd.task_edits` does
not resolve: nothing recorded, run or asked of git. ``

- [ ] **Step 7: Run the tests to verify they pass**

Run: `export TMPDIR=/home/mtts/.cache/ur-tmp; uv run pytest -q tests/modules/workflow/application/logic/test_protected_paths.py tests/modules/workflow/contract/test_commands.py tests/modules/workflow/application/test_walk_declared.py tests/modules/workflow/application/test_walk_subtask.py tests/modules/workflow/application/test_walk_task.py tests/modules/workflow/application/test_walk_resume.py tests/modules/workflow/application/test_walk_checked.py tests/modules/workflow/application/test_walk_exactly_once.py`
Expected: all PASS — the existing walk tests untouched and green.

- [ ] **Step 8: Run the gates**

Run: `export TMPDIR=/home/mtts/.cache/ur-tmp; uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green.

- [ ] **Step 9: Commit**

```bash
git add unlit/modules/workflow/application/logic/protected_paths.py unlit/modules/workflow/contract/commands.py \
  unlit/modules/workflow/application/services/walk_service.py unlit/modules/workflow/application/controller.py \
  tests/modules/workflow/application/logic/test_protected_paths.py tests/modules/workflow/contract/test_commands.py \
  tests/modules/workflow/application/test_walk_declared.py
git commit -m "workflow: the walk builds its task and repair from the run's flow" -m "Plan-Hash: <the value of your brief's ## plan_hash section>"
```

---

### Task 4: A flow walked end to end on the real engine

**Files:**
- Modify: `tests/modules/workflow/walk_rig.py` (`Rig.__init__`: two keyword parameters with defaults; its docstring)
- Test: `tests/modules/workflow/application/test_walk_declared.py` (append)

**Interfaces:**
- Consumes: `Rig`, `Walked`, `Journals`, `Faults`, `GATE_CONTEXT`, `CARD`, `CARD_ID`, `RUN`, `OTHER_RUN`, `WT`,
  `SPEC_PATH`, `SPEC_BODY`, `GREEN`, `Crash`, `implemented` from `tests/modules/workflow/walk_rig.py`;
  `docs_commit_answers.add_one/staged_one/commit_one`; `SPEC_SUBJECT_TEMPLATE`, `plan_hash` (`logic/docs_commit.py`);
  `log_section` (`logic/suite_report.py`); `StepResult`, `ReviewResult` (`domain/results.py`); `CommandResult`;
  `NO_VERIFICATION` (Task 3, `walk_service.py`); `WalkSubtask.task_edits` (Task 3).
- Produces: `Rig(..., answers=(), step_phases=())`:
  `answers: Sequence[tuple[Sequence[str], CommandResult | BaseException]]` answered before the suite's answer;
  `step_phases: Sequence[str]` more phase names whose attempt folders `<phase>.1` … `<phase>.9` exist for the logs.

All twelve end-to-end walks below were probed while planning (the flow injected through a patched `_workflow`, the
rig extended as below): each ended exactly as asserted. They pin behavior earlier cards built; they are expected to
pass as soon as Task 3 and Step 3 below are in. Should one of the advisory walks not end `done` in your run, that is
a defect of `workflow`: fix it inside `unlit/modules/workflow/` and add a section to
`docs/project/engine-deviations.md` saying what stopped the card and why it must not.

- [ ] **Step 1: Write the end-to-end tests**

Append to `tests/modules/workflow/application/test_walk_declared.py` (merge these imports into the file's import
block, sorted):

```python
from tests.modules.workflow.application.services import docs_commit_answers
from tests.modules.workflow.application.services.worktree_answers import BRANCH
from tests.modules.workflow.walk_rig import (
    CARD,
    CARD_ID,
    GATE_CONTEXT,
    OTHER_RUN,
    RUN,
    SPEC_BODY,
    SPEC_PATH,
    WT,
    Faults,
    Journals,
    Rig,
    Walked,
    implemented,
)
from unlit.modules.workflow.application.logic.docs_commit import SPEC_SUBJECT_TEMPLATE, plan_hash
from unlit.modules.workflow.application.logic.suite_report import log_section
from unlit.modules.workflow.application.services.walk_service import NO_VERIFICATION
from unlit.modules.workflow.domain.command_result import CommandResult
from unlit.modules.workflow.domain.results import ReviewResult, StepResult
```

```python
FEEDBACK = "the diff logs the API token; remove it"
SPEC_HASH = plan_hash(SPEC_BODY.encode("utf-8"))
GUARDED = {**QUICK, "step": {"audit": {"prompt": AUDIT_PROMPT, "blocks": True, "on_fail": "implement",
                                       "after": "implement"}}}
ADVISORY = {**QUICK, "step": {"audit": {"prompt": AUDIT_PROMPT, "blocks": False, "after": "implement"}}}
LINTED = {**QUICK, "step": {"lint": {"run": ["lint-x --all"], "after": "implement"}}}
ADVISORY_LINT = {**QUICK, "step": {"lint": {"run": ["lint-x --all"], "blocks": False, "after": "implement"}}}
QUICK_STEPS = ["worktree", "mark_in_progress", "verify", "mark_done"]


def answered(ok: bool, feedback: str = "") -> str:
    """An own agent step's answer."""
    return StepResult(ok=ok, feedback=feedback).model_dump_json()


def briefs(rig: Rig, phase: str) -> list[str]:
    """Every brief the phase `phase` dispatched, in order."""
    return [text for _, text in rig.dispatch_files.writes if f"# phase: {phase}\n" in text]


def test_the_quick_flow_walks_to_done():
    rig = Rig()

    walked = rig.walk(task_edits=QUICK)

    assert (walked.summary.status, walked.summary.warnings) == ("done", [])
    assert walked.step_names() == QUICK_STEPS
    assert rig.launcher.launched() == ["explorer", "coder", "reviewer"]
    assert [name for name, status in walked.agent_phases if status == "done"] == ["explore", "implement", "review"]


def test_a_blocking_step_sends_its_feedback_back_and_then_passes():
    rig = Rig(results={"audit": [answered(False, FEEDBACK), answered(True)]})

    walked = rig.walk(task_edits=GUARDED)

    implement = briefs(rig, "implement")
    assert walked.summary.status == "done"
    assert rig.launcher.launched() == ["explorer", "coder", "audit", "coder", "audit", "reviewer"]
    assert (len(implement), FEEDBACK in implement[0], FEEDBACK in implement[1]) == (2, False, True)


def test_a_blocking_step_out_of_loops_escalates_with_its_feedback():
    rig = Rig(results={"audit": [answered(False, FEEDBACK)]})

    walked = rig.walk(task_edits=GUARDED)

    assert (walked.summary.status, walked.summary.failed_phase) == ("escalated", "audit")
    assert FEEDBACK in walked.summary.detail
    assert rig.launcher.launched() == ["explorer", "coder", "audit", "coder", "audit"]


@pytest.mark.parametrize("edits, rig_changes, warned", [
    pytest.param(ADVISORY, {"results": {"audit": [answered(False, "advice only")]}}, None, id="ok_false"),
    pytest.param(ADVISORY, {"results": {"audit": ["not json"]}}, "advisory step 'audit' failed: ", id="bad_answer"),
    pytest.param(ADVISORY, {"ends": {"audit": [RuntimeError("the harness broke")]}},
                 "advisory step 'audit' failed: RuntimeError: the harness broke", id="harness_error"),
    pytest.param(ADVISORY_LINT, {"answers": [(["lint-x"], CommandResult(1, "", "lint says no\n"))],
                                 "step_phases": ["lint"]}, None, id="command_exits_1"),
    pytest.param(ADVISORY_LINT, {"answers": [(["lint-x"], FileNotFoundError(2, "No such file or directory", "lint-x"))],
                                 "step_phases": ["lint"]}, "best-effort phase 'lint' failed: VerifyError: could not run",
                 id="command_cannot_start"),
])
def test_an_advisory_step_that_fails_every_way_lets_the_walk_go_on(edits, rig_changes, warned):
    rig = Rig(**rig_changes)

    walked = rig.walk(task_edits=edits)

    assert (walked.summary.status, walked.summary.failed_phase) == ("done", None)
    assert rig.launcher.count("reviewer") == 1
    if warned is None:
        assert walked.summary.warnings == []
    else:
        assert len(walked.summary.warnings) == 1
        assert walked.summary.warnings[0].startswith(warned)


def test_a_command_step_runs_in_the_worktree_and_logs():
    rig = Rig(answers=[(["lint-x"], CommandResult(0, "All good\n", ""))], step_phases=["lint"])

    walked = rig.walk(task_edits=LINTED)

    log = RUN.folder / CARD_ID / "lint.1" / "stdout.log"
    assert walked.summary.status == "done"
    assert walked.step_names() == ["worktree", "mark_in_progress", "lint", "verify", "mark_done"]
    assert [(argv, cwd) for argv, cwd, _ in rig.runner.calls] == [
        (["lint-x", "--all"], WT), (["uv", "run", "pytest", "-q"], WT)]
    assert rig.logs.files[log] == log_section("lint-x --all", 0, "All good\n")


def test_a_spec_without_a_plan_is_committed_and_the_review_counts_its_tags():
    committed = docs_commit_answers.commit_one(SPEC_PATH, SPEC_HASH, SPEC_SUBJECT_TEMPLATE.format(title=CARD.title), WT)
    git = {
        docs_commit_answers.add_one(SPEC_PATH, WT): "",
        docs_commit_answers.staged_one(SPEC_PATH, WT): f"{SPEC_PATH}\n",
        committed: "",
    }
    review = ReviewResult(findings=[], unresolved_blockers=[], fix_summary="nothing needed fixing", porcelain="",
                          commit_count=1, tagged_count=1, plan_hash=SPEC_HASH).model_dump_json()
    rig = Rig(git=git, results={"reviewer": [review]})

    walked = rig.walk(task_edits={"steps": ["explore", "spec", "implement", "review"]})

    assert (walked.summary.status, walked.summary.warnings) == ("done", [])
    assert walked.step_names() == ["worktree", "mark_in_progress", "docs_commit", "verify", "mark_done"]
    assert rig.launcher.launched() == ["explorer", "spec_author", "coder", "reviewer"]
    assert list(committed) in rig.git.calls


@pytest.mark.parametrize("rig_changes, status", [
    pytest.param({}, "done", id="done"),
    pytest.param({"results": {"coder": [implemented(blocked=True)]}}, "escalated", id="escalated"),
])
def test_a_flow_without_verify_warns_once_per_subtask(rig_changes, status):
    flowed = Rig(**rig_changes)
    unflowed = Rig(**rig_changes)

    walked = flowed.walk(task_edits=UNVERIFIED)
    plain = unflowed.walk()

    warning = NO_VERIFICATION.format(branch=BRANCH)
    assert walked.summary.status == status
    assert walked.summary.warnings.count(warning) == 1
    assert walked.summary.warnings[-1] == warning
    assert not any(each.startswith("no verification") for each in plain.summary.warnings)


def test_a_suiteless_flow_without_explore_stops_at_worktree():
    rig = Rig()

    walked = rig.walk(task_edits={"remove": ["explore"]}, commands=(),
                      extra_context={**GATE_CONTEXT, "suite_cmds": []})

    assert (walked.summary.status, walked.summary.failed_phase) == ("escalated", "worktree")
    assert walked.step_names() == ["worktree"]
    assert rig.launcher.launched() == []


def test_two_flows_walk_apart_in_one_process():
    first_flow = {**QUICK, "step": {"lint_a": {"run": ["lint-a"], "after": "implement"}}}
    second_flow = {**QUICK, "step": {"lint_b": {"run": ["lint-b"], "after": "implement"}}}
    rig = Rig(answers=[(["lint-a"], CommandResult(0, "", "")), (["lint-b"], CommandResult(0, "", ""))],
              step_phases=["lint_a", "lint_b"])
    walked = Walked(RUN)
    controller = rig.controller(Journals(walked, Faults()))

    first = controller.walk_subtask(rig.command(RUN, task_edits=first_flow))
    second = controller.walk_subtask(rig.command(OTHER_RUN, task_edits=second_flow))

    assert (first.summary.status, second.summary.status) == ("done", "done")
    assert walked.step_names() == [
        "worktree", "mark_in_progress", "lint_a", "verify", "mark_done",
        "worktree", "mark_in_progress", "lint_b", "verify", "mark_done",
    ]
    assert [argv for argv, _, _ in rig.runner.calls if argv[0].startswith("lint")] == [["lint-a"], ["lint-b"]]
```

`BRANCH` (`m1/task-9`) is the rig's subtask branch, from `tests/modules/workflow/application/services/worktree_answers.py`.

- [ ] **Step 2: Run them to see the rig's two parameters missing**

Run: `export TMPDIR=/home/mtts/.cache/ur-tmp; uv run pytest -q tests/modules/workflow/application/test_walk_declared.py`
Expected: the tests that pass `answers=` or `step_phases=` FAIL with
`TypeError: Rig.__init__() got an unexpected keyword argument 'answers'` (or `'step_phases'`); the others PASS
(they pin behavior earlier cards built, now reachable through `task_edits`).

- [ ] **Step 3: Give the rig its two keyword parameters**

In `tests/modules/workflow/walk_rig.py`, `Rig.__init__`: add two keyword parameters after `checker`:

```python
        answers: Sequence[tuple[Sequence[str], CommandResult | BaseException]] = (),
        step_phases: Sequence[str] = (),
```

change the attempt folders line to

```python
        attempt_folders = [run.folder / CARD_ID / f"{phase}.{n}" for run in (RUN, OTHER_RUN)
                           for phase in (*ATTEMPT_PHASES, *step_phases) for n in range(1, 10)]
```

and the runner line to

```python
        self.runner = CheckingRunner(checker, [*answers, (["uv"], suite)], directories=[WT])
```

Extend the class docstring: after `` every command answers `suite`, `` insert
`` but a command matched by `answers` (each `(when, answer)` as `FakeCommandRunner` takes it, tried first), `` and
after `` The attempt folders of `ATTEMPT_PHASES` `` insert `` and of `step_phases` ``. Existing callers pass neither
parameter and behave as before.

- [ ] **Step 4: Run the tests to verify they pass**

Run: `export TMPDIR=/home/mtts/.cache/ur-tmp; uv run pytest -q tests/modules/workflow/application/test_walk_declared.py tests/modules/workflow/application/test_walk_task.py tests/modules/workflow/application/test_walk_resume.py tests/modules/workflow/application/test_walk_checked.py tests/modules/workflow/application/test_walk_exactly_once.py tests/modules/workflow/application/test_walk_integrate.py`
Expected: all PASS.

- [ ] **Step 5: Run every gate**

Run: `export TMPDIR=/home/mtts/.cache/ur-tmp; uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green. Also confirm nothing outside the allowed paths changed:
`git diff --stat dev... -- . ':!unlit/modules/workflow' ':!tests' ':!docs/superpowers'` prints nothing (use the
branch's base instead of `dev` if `git merge-base HEAD dev` fails).

- [ ] **Step 6: Commit (the card's commit)**

```bash
git add tests/modules/workflow/walk_rig.py tests/modules/workflow/application/test_walk_declared.py
git commit -m "workflow: the flow's task, described, explained and walked" -m "$(cat <<'EOF'
The code wins over the card's text where they differ:
1. phase_role is phase_role(phase, base, default_harness) beside base_role; a line's role is
   phase_role(phase, roles.load(base_role(phase, roles.names())), "").
2. A phase holds only its prompt's text; FlowLine.prompt and the protected prompt paths are read from the plan's
   tables, never from the Workflow.
3. The walk's warning (no suite ran on <branch>) is not compose_flow's plan warning (no suite runs on a subtask);
   both stay.
4. DeclarationProblem and LeftOut stay defined in domain/declaration.py, FlowLine beside them; domain/published.py
   re-exports all three.
5. WorkflowDeclarationError subclasses ValueError, not EngineError; walk_subtask's new except clause answers it.

Deviation from the card's text (the parent spec wins, section 5 point 7): the flow's prompt paths are protected for a
repair walk with a flow too, not only for a task walk; the no-verification warning stays task-only.
EOF
)" -m "Plan-Hash: <the value of your brief's ## plan_hash section>"
```

---

## Self-review against the spec

- §3.1 contract: `DescribeWorkflows.task_edits`, `WalkSubtask.task_edits`, `ExplainTask` (Tasks 2, 3);
  `TaskEditsRefused`, `TaskExplained`, both unions, exports, re-exports (Task 2); `FlowLine` and the standing text
  (Task 1).
- §3.2 describe: Task 2 (`test_no_flow_is_today_s_answer`, `test_a_flow_is_described_with_its_task`,
  `test_a_flow_that_does_not_resolve_is_refused`).
- §3.3 explain: Task 2 (`test_explain_task.py`: the seven owner lines, fourteen, seventeen, left-out/warnings,
  refusal, `RoleBundleError` propagating).
- §3.4 walk refusal: Task 3 (`test_a_flow_that_no_longer_resolves_is_refused_with_nothing_recorded`).
- §3.5 workflow, digest, protected, warning, no-flow sameness: Task 3 and Task 4.
- §3.6 end-to-end walks: Task 4 (quick, blocking twice, advisory five ways, command step, spec without plan,
  suiteless without explore, two flows); the resume mismatch is in Task 3.
- §4 error paths: every row has a test (describe, explain, walk refusal, repair without checker before the flow,
  resume mismatch; the bad `cmd.protected` entry is today's `test_a_refused_protected_entry_raises_before_the_engine`,
  unchanged since `protected_entries(cmd.protected)` still runs first).
- §6 test names: all listed names are present; extra tests are additions only.
- Placeholders: none; the `<the value of your brief's ## plan_hash section>` in commit commands is filled from the
  implementer's own brief at run time, by design.
- Types: `flow_line(phase, table, role)`, `standing_text(role, instructions, notes)`, `prompt_paths(plan)`,
  `explain_task(max_fixes, edits)`, `NO_VERIFICATION`, `FLOW_REFUSED` are named the same in every task.
<!-- task-pipeline: validated -->
