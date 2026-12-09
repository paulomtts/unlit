# 07.3.7 cli: `unlit workflow show`

Card `1c2f30a0`, story S3 of M07, after 07.3.6. Plan: card 07.3.7 of
`docs/repository-roles-spec:docs/superpowers/plans/2026-12-08-phase-07-revised.md` (lines 569-587), called **the
plan** below. Parent design: `docs/repository-roles-spec:docs/superpowers/specs/2026-12-08-phase-07-revised-design.md`,
called **the revised spec**: section 10 "`unlit workflow show`" (lines 358-371), section 9 "The command line"
(line 356), section 1 (line 46), section 7.1 (lines 251-252), section 7.3 (lines 293-294), section 11 (lines
373-394), section 13 (line 425), section 15 question 11 (line 458), sections 14 and 16 (lines 430-440, 462-465). The
plan's "Global Constraints" (lines 40-55) and "Review Focus" (lines 57-72) bind this card.
Commit: `cli: unlit workflow show`.

## 1. What this card makes true

1. `unlit workflow show [NAME] [--path PATH] [--step STEP] [--pretty]` prints, as one JSON envelope, the flow a run
   of this repository would get: every phase in order with what it does and the prompt it runs, the built-in steps
   the flow leaves out, the flow's warnings and the workflow's digest (revised spec 10, lines 360-366; 1, line 46).
2. With `--step STEP` it prints that one phase and `text`, the text the step's brief holds before its inputs:
   the standing text (the built-in role's text and methodology, or the repository's prompt file), its instructions
   and its engine notes (revised spec 10, lines 367-368).
3. `NAME` defaults to `task`. With no `[workflow]` table, with a `[workflow.task]` table that wrote no key, and with
   no file at all, `task` is the built-in flow (revised spec 10, lines 360-361; the plan, line 581).
4. It is a reader, not a judge of the whole file: it validates the profile as `unlit profile check` reads it and
   judges only the flow it shows (revised spec 15, question 11, line 458: `profile check` validates, `workflow
   show` prints).
5. **No declaration, no difference** (revised spec 11, lines 375-378): nothing that exists changes. `unlit profile
   check`'s output, every existing command, every help text, envelope and exit code stay byte for byte what they are.

## 2. The landed shape (the code wins)

Read on this base (HEAD `73c79f86`, 07.3.6 landed):

- `WorkflowController.explain_task(ExplainTask(max_fixes, task_edits))`
  (`unlit/modules/workflow/application/controller.py:117-127`) answers `TaskExplained(flow, left_out, warnings,
  digest)` or `TaskEditsRefused(problems)` (`unlit/modules/workflow/contract/results.py:246-267`). `ExplainTask`,
  `TaskExplained`, `TaskEditsRefused`, `FlowLine`, `LeftOut` and `DeclarationProblem` are all exported from
  `unlit.modules.workflow.contract`.
- `FlowLine` (`unlit/modules/workflow/domain/declaration.py:126-148`): `name`, `kind` (`agent`, `command`,
  `engine`), `does`, `prompt` (`built-in` or the repository's path for an agent phase, else `None`), `model`,
  `minutes` (a `float` or `None`), `inputs` and `notes` (tuples), `blocks`, `on_fail`, and `text` (`None` for a
  non-agent phase). `LeftOut(step, needs)` (`:118-123`). The line, its text and the left-out entries are built by
  the workflow module; this card only prints them.
- `Profile.flow_documents` (`unlit/modules/profile/domain/published.py:87-92`): every flow that wrote a key, by its
  name, each a fresh document `{"name": <name>, ...}`. `Profile.check_commands` and `check_max_fixes` (`:73-74`).
  `runs` resolves `unlit run --workflow NAME` against exactly this map
  (`unlit/modules/runs/adapters/profile_run_settings.py:37`, `application/logic/new_run_settings.py:36-43`): a name
  in it is that document, `task` otherwise is the bundled flow (`None`), any other name is refused with the map's
  names, sorted, or `none`. `workflow show` chooses the flow the same way, so it shows what `run --workflow` runs.
- `unlit profile check` (`unlit/cli/commands/profile.py`): `_file` (a folder is read as its `unlit.toml`),
  `_invalid` (the `ProfileInvalid` envelope: message `<n> problem(s) in <path>`, `problems: [{key, message}]`),
  `Unreadable` printed as `ProfileUnreadable` with its reason, and `_refused`, which keys a refused flow's problems
  `workflow.<name>.<key>` (`workflow.<name>` alone for the key `""`) and asks with the fix cap
  `check_max_fixes if check_commands else None`.
- `unlit/cli/terminal.py`: `show(data, pretty=)` prints `{"ok": true, "data": data}`; `fail(type, message, pretty=,
  **more)` prints `{"ok": false, "error": {"type", "message", ...more}}` and exits 1. The `profile` commands use
  these two, and so does this card.
- **Registration.** The plan names `unlit/cli/root.py`, but `root.py` holds only the root callback and the usage
  guide (`root.register`); every command is registered in `unlit/bootstrap/app.py` `_cli()` (imports at lines 21-42,
  `cli.add_typer(profile_commands.app, name="profile")` at line 738) and, for the rendering tests, in the `client`
  fixture of `tests/cli/conftest.py` (lines 60-87), which already takes a `workflow=` controller. **Code wins:**
  `root.py` is not changed (its `GUIDE` is frozen help text); the command is registered by one import and one
  `cli.add_typer(workflow_commands.app, name="workflow")` line in `bootstrap/app.py` `_cli()`, right after the
  `profile` line, and the same two lines in `tests/cli/conftest.py`. No file and no class is created in
  `bootstrap/`; this is the only change there. The commit message and the report say so.
- `UnknownWorkflow` and `UnknownStep` are error `type` strings of the envelope, not contract types; no contract
  type is added.

## 3. Observable behavior

### 3.1 Arguments

| Argument | Meaning | Default |
|---|---|---|
| `NAME` (positional, optional) | the flow to show | `task` |
| `--path PATH` | the profile file, or the folder holding it (a folder is read as `PATH/unlit.toml`, as `profile check` does) | `.`, i.e. `unlit.toml` |
| `--step STEP` | show only the phase named `STEP`, with its `text` | none |
| `--pretty` | indent the JSON by 2 | off |

`unlit workflow --help` and `unlit workflow show --help` print Typer's help; the group's help is
`The flows of the repository profile, phase by phase.` and the command's docstring is
`Show the phases a run of the flow NAME goes through, or one phase's text with --step.`

### 3.2 Order of work, an earlier refusal winning

1. **Read the profile**: `profile_controller(ctx).check(CheckProfile(<the file>))`.
   - `Invalid(problems)` → the `ProfileInvalid` envelope exactly as `profile check` prints it for the same file
     (same `type`, `message`, `problems`, exit 1). The workflow controller is not asked.
   - `Unreadable(reason)` → `{"ok": false, "error": {"type": "ProfileUnreadable", "message": reason}}`, exit 1. The
     workflow controller is not asked.
   - `Checked(profile, found)` → go on. `found` is `False` for a missing file; the profile is then the defaults and
     the flow is the built-in one.
2. **Choose the flow** from `profile.flow_documents`:
   - `NAME` in it → that document;
   - `NAME == "task"` not in it → `None` (the built-in flow);
   - any other `NAME` → `UnknownWorkflow`, exit 1, message
     `'<NAME>' names no workflow of <the file>; it has: <the names of flow_documents, sorted, joined by ", ", or none>`.
     The workflow controller is not asked. (The wording follows `unlit run --workflow`'s refusal,
     `run_flags_service.py:97`, with the same name list.)
3. **Explain it**: `workflow_controller(ctx).explain_task(ExplainTask(max_fixes=cap, task_edits=<the document or
   None>))`, `cap` being `profile.check_max_fixes` when `profile.check_commands` is not empty, else `None` (as
   `profile check` asks). Asked exactly once; no other flow of the file is judged.
   - `TaskEditsRefused(problems)` → the `ProfileInvalid` envelope, the problems keyed as `profile check` keys them
     for this flow: `workflow.<NAME>.<key>`, or `workflow.<NAME>` for the key `""`, in order; message
     `<n> problem(s) in <the file>` (singular for one). Exit 1.
4. **With `--step STEP`**: find the line of `TaskExplained.flow` whose `name` is `STEP`. None → `UnknownStep`,
   exit 1, message `'<STEP>' names no step of the workflow <NAME>; it has: <every line's name, in flow order, joined
   by ", ">`.
5. **Print** with `show(...)`, exit 0.

### 3.3 What is printed

Without `--step`, `data` is, keys in this order:

```json
{
  "workflow": "<NAME>",
  "digest": "<TaskExplained.digest>",
  "flow": [{"name": "...", "kind": "agent|command|engine", "does": "...", "prompt": "built-in|<path>|null",
            "model": "...|null", "minutes": 12.5, "inputs": ["..."], "blocks": true, "on_fail": "...|null",
            "notes": ["..."]}],
  "left_out": [{"step": "validate_plan", "needs": "plan"}],
  "warnings": ["..."]
}
```

- One `flow` entry per `FlowLine`, in order, with the ten keys above and **no** `text`; `inputs` and `notes` are
  lists; `None` is `null`.
- `left_out`: one `{step, needs}` per `LeftOut`, in order; `warnings`: the strings in order. Both are `[]` when
  empty (always for the built-in flow).
- `workflow` is `NAME` as asked (`task` by default), also when the built-in flow is shown.

With `--step STEP`, `data` is that one line: the same ten keys in the same order, then `"text"` (`FlowLine.text`;
`null` for a `command` or `engine` phase).

With `--pretty` the same envelope is indented by 2 (`terminal.show`).

### 3.4 Shared with `profile check`, its output unchanged

The file resolution (`_file`), the `ProfileInvalid` printer (`_invalid`) and the keying of a refused flow's problems
(`workflow.<name>[.<key>]`) are shared by the two commands, not copied: `profile.py` exposes them under public names
(for instance `profile_file`, `invalid_profile`, `flow_problems`) and `workflow.py` imports them, both under
`unlit/cli/commands/`. The existing tests of `tests/cli/commands/test_profile.py` and
`tests/acceptance/test_profile.py` stay green unchanged; that is the proof `profile check` prints what it printed.

## 4. Error paths, summed up

| Condition | `type` | Message | Exit | Workflow asked |
|---|---|---|---|---|
| unreadable file | `ProfileUnreadable` | the reader's reason | 1 | no |
| invalid profile | `ProfileInvalid` | `<n> problem(s) in <file>`, with `problems` | 1 | no |
| `NAME` not a flow of the file (and not `task`) | `UnknownWorkflow` | `'<NAME>' names no workflow of <file>; it has: <sorted names or none>` | 1 | no |
| the chosen flow refused | `ProfileInvalid` | `<n> problem(s) in <file>`, problems keyed `workflow.<NAME>[.<key>]` | 1 | once |
| `--step` names no phase of the flow | `UnknownStep` | `'<STEP>' names no step of the workflow <NAME>; it has: <names in order>` | 1 | once |

A role bundle that fails to load propagates out of the controller, as the controller's contract says
(`controller.py:122-124`); this card adds no handling for it.

## 5. Tests

Every test is written before its code and fails first for the right reason (the command does not exist: Typer's
"No such command"). Rendering tests inject `Mock` controllers through the `client` fixture of `tests/cli/conftest.py`
and assert only what is printed (the parsed JSON) and what the controller was asked; following `xarch where`'s
rendering-tier litmus, they assert no exit code. The acceptance test asserts the exit code and the parsed output.

### 5.1 Rendering tier, `tests/cli/commands/test_workflow.py` (new)

Why rendering: each proves what the terminal shows for one controller `Result`, with fake controllers; no business
outcome is decided in `cli/`. (`uv run xarch where tests/cli/commands/test_workflow.py`: rendering tier, may import
`cli/` and the contracts, not the fakes.)

1. `test_show_prints_the_built_in_flow_of_a_repository_with_no_table` — parametrized over `Checked(defaults, False)`
   (no file) and `Checked(defaults, True)` (a file with no `[workflow]` table) and a profile whose `task` flow wrote
   no key (`flows=(("task", {"name": "task"}),)`): `explain_task` is asked once with `ExplainTask(max_fixes=None,
   task_edits=None)`, and the output is exactly `{"ok": true, "data": {"workflow": "task", "digest": ..., "flow":
   [...], "left_out": [], "warnings": []}}` for a `TaskExplained` of an agent line, a command line and an engine
   line, each line printed with its ten keys and no `text`.
2. `test_show_prints_a_named_flow` — a profile with flows `task` and `quick` (both wrote a key) and a checker
   (`check_commands=("chk",)`, `check_max_fixes=3`): `show quick` asks `ExplainTask(max_fixes=3,
   task_edits=<quick's document>)` and prints `"workflow": "quick"`, the lines, a `left_out` entry
   `{"step": "validate_plan", "needs": "plan"}` and a warning; a second row without a checker asks with
   `max_fixes=None`; a third row with `--path <folder>` reads `<folder>/unlit.toml` (the `CheckProfile` asked), and
   a fourth with `--pretty` prints indented JSON.
3. `test_show_step_prints_the_text_the_step_runs_with` — `--step spec` on a `TaskExplained` whose `spec` line has a
   `text`: `data` is that line's ten keys in order, then `"text"`; a second row on an `engine` line prints
   `"text": null`.
4. `test_show_refuses_an_unknown_flow_and_an_unknown_step` — parametrized:
   - `show nope` on a profile with flows `task` and `quick`: `UnknownWorkflow`,
     `'nope' names no workflow of unlit.toml; it has: quick, task`; `explain_task` not called;
   - `show nope` on the defaults: `... it has: none`;
   - `show --step nope`: `UnknownStep`, `'nope' names no step of the workflow task; it has: <the line names in
     order>`.
5. `test_show_prints_a_refused_flow_as_problems` — parametrized:
   - `explain_task` answers `TaskEditsRefused((DeclarationProblem("", "bad"), DeclarationProblem("remove[0]",
     "names no step")))` for `quick`: `ProfileInvalid`, `2 problems in unlit.toml`, problems `workflow.quick` and
     `workflow.quick.remove[0]`; one problem prints `1 problem in unlit.toml`;
   - `Invalid((Problem("run.colour", "is not a key of the profile"),))` and `Unreadable("line 3: expected a value")`
     print exactly the envelopes `test_profile.py::test_an_invalid_or_unreadable_profile_does_not_ask_the_workflow`
     pins for `profile check`, and `explain_task` is not called;
   - a refused flow with `--step` still prints `ProfileInvalid`, not `UnknownStep`.

### 5.2 Acceptance tier, `tests/acceptance/test_workflow_show.py` (new)

Why acceptance: only a test through `bootstrap/` proves the command is registered and that the real workflow module
behind it answers the pinned built-in flow. (`uv run xarch where tests/acceptance/test_workflow_show.py`: acceptance
tier, the app built by `bootstrap/`, a temporary folder.)

6. `test_show_of_a_folder_with_no_profile_is_the_built_in_task` — `workflow show --path <empty tmp folder>`: exit 0,
   `digest` is the pinned `task` digest `1c951e88bc6d72dadcb5d3a4b18f58f9c9f75ac47302fdaaadea4d347314de62` (revised
   spec 11, line 376), `left_out` and `warnings` are `[]`, and the phase names are those of the bundled `task`, in
   order (taken from the same source `tests/modules/workflow/application/test_explain_task.py` pins, not retyped).
7. `test_show_of_a_named_flow_leaves_out_what_it_cannot_run` — a `unlit.toml` with
   `[workflow.quick]\nremove = ["plan"]` and `show quick --path <folder>`: exit 0, `"workflow": "quick"`, no line named
   `plan` or `validate_plan`, and `left_out` is `[{"step": "validate_plan", "needs": "plan"}]` (revised spec 7.1,
   lines 251-252); `show quick --step implement` prints a `text` that is a non-empty string.
8. `test_show_of_an_unknown_flow_is_refused` — the same file, `show nope`: exit 1, `UnknownWorkflow`, message ending
   `it has: quick`.

No unit test: this card adds no pure rule (the flow choice is three lines of command parsing in `cli/`, as
`profile check`'s flow loop is). No integration test: `ExplainTask` is the workflow module's and is already tested
in `tests/modules/workflow/application/test_explain_task.py`. No scenario test and no recording (revised spec 13,
line 427).

## 6. Constraints inherited

- Gates green at the end: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict` (the plan, line 42).
- No `#` comments in `unlit/` or `tests/`; docstrings state the contract only (the plan, line 44).
- No existing test changes; none turns (revised spec 11, lines 384-386). If one turns red, stop and say so.
- Nothing under `tests/scenario/` or `unlit/modules/workflow/adapters/bundles/` changes (revised spec 11, line 378).
- `bootstrap/`: one import and one registration line in `_cli()`, nothing else (card rule; section 2 above).
- Run `uv run xarch where <path>` before creating each file; `export TMPDIR=/home/mtts/.cache/ur-tmp` before a test
  run; never `unlit run` or `unlit resume` against the real board.

## 7. Out of scope

- `unlit profile check` printing the flow (revised spec 15, question 11, line 458): it keeps validating only.
- Judging the other flows of the file in `workflow show`: `profile check` does that.
- Showing `integrate`, `repair` or the milestone's phases; a `NAME` of `integrate` is an unknown flow unless the file
  holds one (and the profile refuses such a name already) (revised spec 14, lines 430-440).
- A human-readable (non-JSON) rendering beyond `--pretty`'s indentation.
- `--workflow` on `run` and judging every flow in `profile check` (07.3.6, landed); the done comment's advice and
  no-verify line (07.3.8); the acceptance file `tests/acceptance/test_workflow_profile.py` and the docs (07.3.4,
  07.3.5); anything of phases 08 and 09; `docs/roadmap.html`; a `[workflow]` table in this repository's own
  `unlit.toml` (revised spec 16, lines 462-465).
- A deviation section in `docs/project/engine-deviations.md`: `workflow show` is a new command with no `am`
  counterpart and changes no recorded value.
