# 07.3.7 cli: `unlit workflow show` — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add `unlit workflow show [NAME] [--path PATH] [--step STEP] [--pretty]`, which prints as one JSON envelope the
flow a run of this repository would get (every phase, what is left out, the warnings, the digest), or one phase with
the text its brief holds.

**Architecture:** A new Typer group `unlit/cli/commands/workflow.py` with one command `show`. It reads the profile
through `ProfileController.check`, chooses the flow from `Profile.flow_documents` exactly as `unlit run --workflow`
does, asks `WorkflowController.explain_task` once, and prints the `TaskExplained` it gets. The file resolution, the
`ProfileInvalid` printer, the fix cap and the keying of a refused flow's problems move from private helpers of
`unlit/cli/commands/profile.py` to public ones that both commands import, so `profile check` prints what it printed.
The group is registered by one import and one `cli.add_typer` line in `unlit/bootstrap/app.py` `_cli()` and in the
`client` fixture of `tests/cli/conftest.py`.

**Tech Stack:** Python 3.13, Typer, pytest (`typer.testing.CliRunner`, `unittest.mock.Mock`), ruff, xarch.

**Spec:** `docs/superpowers/specs/07-3-7-cli-unlit-1c2f30a0.md` (copied in full under "The spec" below).

## Global Constraints

- Gates green at the end: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`.
- No `#` comments in `unlit/` or `tests/` (tool directives such as `# noqa` stay); docstrings state the contract only.
- No existing test changes; none turns red. If one does, stop and say so.
- Nothing under `tests/scenario/` or `unlit/modules/workflow/adapters/bundles/` changes.
- `bootstrap/`: one import and one `cli.add_typer(workflow_commands.app, name="workflow")` line in `_cli()`, right
  after the `profile` line; nothing else. `unlit/cli/root.py` is not changed.
- No contract type is added: `UnknownWorkflow` and `UnknownStep` are only `type` strings of the error envelope.
- Run `uv run xarch where <path>` before creating each file.
- `export TMPDIR=/home/mtts/.cache/ur-tmp` before every test run; never `unlit run` or `unlit resume` against the real
  board.
- Ruff: line length 140; public functions in `unlit/` carry a return annotation (`ANN201`); `pytest.mark.parametrize`
  names as one comma-separated string, rows as a list (`PT`).
- Rendering tests (`tests/cli/`) assert only the parsed output and what a controller was asked, never an exit code;
  acceptance tests (`tests/acceptance/`) assert the exit code and the parsed output and import nothing outside
  `tests/acceptance/` and `unlit.bootstrap`.

## Review Focus

1. **`--path` naming a file that does not exist** (not a folder): read as that file, so the profile is the defaults
   and the flow the built-in `task`, exactly as `profile check <missing file>` reads it. Pinned in Task 1, test
   `test_show_asks_the_profile_for_the_file_it_is_given` (row "a missing file is asked for as it is").
2. **The file's `task` flow is refused but another flow is asked for** (`show quick` with a bad `[workflow.task]`):
   only the shown flow is judged, so `show quick` prints `quick`, while `show` (default `task`) prints
   `ProfileInvalid` keyed `workflow.task.remove[0]`. Pinned in Task 2,
   `test_show_judges_only_the_flow_it_shows`.
3. **`--step` names a step the chosen flow removed** (`show quick --step plan` where `quick` removes `plan`):
   `UnknownStep` listing the steps the flow does run, in order. Pinned in Task 2,
   `test_show_of_a_named_flow_leaves_out_what_it_cannot_run`.
4. **A `[workflow.quick]` table that wrote no key**: `flow_documents` leaves it out, so `show quick` is
   `UnknownWorkflow ... it has: none`, as `unlit run --workflow quick` refuses it. Pinned in Task 1,
   `test_show_refuses_an_unknown_flow_and_an_unknown_step` (row "a flow table with no key is no flow").
5. **The default `task` flow written by the file is refused** (`show` with no NAME): the `ProfileInvalid` problems are
   keyed `workflow.task[.<key>]`, not `workflow.quick`. Pinned in Task 1,
   `test_show_prints_a_refused_flow_as_problems` (row "the default task refused").

---

## The spec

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

---

## File structure

| File | Change | Responsibility |
|---|---|---|
| `unlit/cli/commands/profile.py` | modify | `_file` → `profile_file`, `_invalid` → `invalid_profile`; new `fix_cap`, `flow_problems`; `_refused` and `check` use them. Output unchanged. |
| `unlit/cli/commands/workflow.py` | create | The `workflow` group and its `show` command. |
| `tests/cli/conftest.py` | modify | One import and one `cli.add_typer(workflow_commands.app, name="workflow")` line in `client`. |
| `tests/cli/commands/test_workflow.py` | create | Rendering tests of `workflow show`. |
| `unlit/bootstrap/app.py` | modify | One import and one `cli.add_typer(workflow_commands.app, name="workflow")` line in `_cli()`. |
| `tests/acceptance/test_workflow_show.py` | create | Acceptance tests through the app `bootstrap/` builds. |

Facts the engineer needs, checked on HEAD `73c79f86`:

- `FlowLine` fields, in order: `name, kind, does, prompt, model, minutes, inputs, blocks, on_fail, notes, text`
  (`unlit/modules/workflow/domain/declaration.py:126-148`). `LeftOut(step, needs)`. `TaskExplained(flow, left_out,
  warnings, digest)`. `TaskEditsRefused(problems)`, each a `DeclarationProblem(key, message)`. `ExplainTask(max_fixes:
  int | None = None, task_edits: Mapping | None = None)`. All exported from `unlit.modules.workflow.contract`.
- `Checked(profile, found)`, `Invalid(problems)` (each a `Problem(key, message)`), `Unreadable(reason)`,
  `CheckProfile(path)`, `Profile` — all from `unlit.modules.profile.contract`.
- `Profile.flow_documents` keeps only the flows that wrote a key other than `name` (`published.py:33-34, 87-91`).
- `unlit.cli.terminal.show(data, pretty=)` prints `{"ok": true, "data": data}` (indent 2 with `pretty`);
  `fail(type, message, pretty=, **more)` prints `{"ok": false, "error": {...}}` and raises `typer.Exit(1)`.
- `Path(".") / "unlit.toml" == Path("unlit.toml")`, so the default `--path` prints `unlit.toml` in messages.
- A sub-`Typer` with a single command added through `add_typer(..., name="workflow")` stays a group:
  `unlit workflow show quick` runs `show` with `NAME=quick` (checked with Typer in this repository).
- Real behavior of the bundled workflow module, checked through `build_app`: the bundled `task` has the phases
  `worktree, explore, mark_in_progress, plan_check, spec, validate_spec, plan, validate_plan, mark_validated,
  docs_commit, implement, review, verify, mark_done` and the digest
  `1c951e88bc6d72dadcb5d3a4b18f58f9c9f75ac47302fdaaadea4d347314de62`; `[workflow.quick] remove = ["plan"]` gives the
  phases `worktree, explore, mark_in_progress, spec, validate_spec, docs_commit, implement, review, verify, mark_done`,
  `left_out` `(LeftOut("validate_plan", "plan"),)` and no warning; `[workflow.task] remove = ["nope"]` is refused with
  `DeclarationProblem("remove[0]", "names no built-in step; they are: explore, spec, validate_spec, plan,
  validate_plan, implement, review")`.
- **Deviation from the spec, the code wins:** spec 5.2 test 6 asks that the bundled `task`'s phase names be "taken
  from the same source `test_explain_task.py` pins, not retyped". `uv run xarch where
  tests/acceptance/test_workflow_show.py` says the acceptance tier takes test code "from tests/acceptance/ only", so
  importing `TASK_NAMES` from `tests/modules/workflow/application/test_explain_task.py` would break `xarch check
  --strict`. The acceptance test holds its own `TASK_NAMES`, the same 14 names in the same order, and pins the digest
  next to them; the digest is what ties it to the bundled flow. Say so in the report.

---

### Task 1: the `workflow show` command, rendered

**Files:**
- Modify: `unlit/cli/commands/profile.py` (whole file shown below; `_file`, `_invalid`, `_refused`, `check`)
- Create: `unlit/cli/commands/workflow.py`
- Modify: `tests/cli/conftest.py:6-28` (imports) and `:64` (the `client` registrations)
- Test: `tests/cli/commands/test_workflow.py` (new)

**Interfaces:**
- Consumes: `ProfileController.check(CheckProfile) -> Checked | Invalid | Unreadable`;
  `WorkflowController.explain_task(ExplainTask) -> TaskExplained | TaskEditsRefused`.
- Produces:
  - `unlit.cli.commands.profile.profile_file(path: Path) -> Path`
  - `unlit.cli.commands.profile.invalid_profile(path: Path, problems: list[tuple[str, str]], pretty: bool) -> NoReturn`
  - `unlit.cli.commands.profile.fix_cap(profile: Profile) -> int | None`
  - `unlit.cli.commands.profile.flow_problems(name: str, problems: Iterable[DeclarationProblem]) -> list[tuple[str, str]]`
  - `unlit.cli.commands.workflow.app: typer.Typer`, with the command `show` (Task 2 registers `app` in `bootstrap`).

- [ ] **Step 1: Check where the new files go**

Run:
```bash
uv run xarch where unlit/cli/commands/workflow.py
uv run xarch where tests/cli/commands/test_workflow.py
```
Expected: `cli/`, rendering tier for the test (may import `cli/` and contracts, not the fakes).

- [ ] **Step 2: Register the group in the rendering fixture**

In `tests/cli/conftest.py`, add the import after the `watch` import (keep ruff's import order: `workflow` sorts after
`watch`):

```python
from unlit.cli.commands import watch as watch_commands
from unlit.cli.commands import workflow as workflow_commands
```

and in `build`, right after `cli.add_typer(profile_commands.app, name="profile")`:

```python
        cli.add_typer(profile_commands.app, name="profile")
        cli.add_typer(workflow_commands.app, name="workflow")
```

(This import fails until Step 5 creates the module; that is expected. Do Step 3 next and run it after Step 5's empty
module, as below.)

- [ ] **Step 3: Write the failing rendering tests**

Create `tests/cli/commands/test_workflow.py`:

```python
import json
from dataclasses import replace
from pathlib import Path
from unittest.mock import Mock

import pytest

from unlit.modules.profile.contract import Checked, CheckProfile, Invalid, Problem, Profile, Unreadable
from unlit.modules.workflow.contract import (
    DeclarationProblem,
    ExplainTask,
    FlowLine,
    LeftOut,
    TaskEditsRefused,
    TaskExplained,
)

_DEFAULTS = Profile(
    version=1, base_branch=None, max_concurrent=4, isolation="auto", verify_commands=(), harness_timeout=None,
    harness_timeouts=(), specs_dir="docs/superpowers/specs", plans_dir="docs/superpowers/plans",
)
_BARE_TASK = replace(_DEFAULTS, flows=(("task", {"name": "task"}),))
_BARE_QUICK = replace(_DEFAULTS, flows=(("quick", {"name": "quick"}),))
_QUICK_DOCUMENT = {"name": "quick", "remove": ["plan"]}
_TASK_DOCUMENT = {"name": "task", "remove": ["validate_plan"]}
_TWO = replace(_DEFAULTS, flows=(("task", dict(_TASK_DOCUMENT)), ("quick", dict(_QUICK_DOCUMENT))))

_ENGINE = FlowLine("worktree", "engine", "ensure_worktree", None, None, None, (), True, None, (), None)
_AGENT = FlowLine("spec", "agent", "spec_author", "built-in", "opus", 12.5, ("card", "repo_docs"), True, None,
                  ("no_plan",), "Write the spec.\n")
_COMMAND = FlowLine("lint", "command", "ruff check && xarch check", None, None, None, (), False, "implement", (), None)

_ENGINE_SHOWN = {"name": "worktree", "kind": "engine", "does": "ensure_worktree", "prompt": None, "model": None,
                 "minutes": None, "inputs": [], "blocks": True, "on_fail": None, "notes": []}
_AGENT_SHOWN = {"name": "spec", "kind": "agent", "does": "spec_author", "prompt": "built-in", "model": "opus",
                "minutes": 12.5, "inputs": ["card", "repo_docs"], "blocks": True, "on_fail": None, "notes": ["no_plan"]}
_COMMAND_SHOWN = {"name": "lint", "kind": "command", "does": "ruff check && xarch check", "prompt": None, "model": None,
                  "minutes": None, "inputs": [], "blocks": False, "on_fail": "implement", "notes": []}
_KEYS = ["name", "kind", "does", "prompt", "model", "minutes", "inputs", "blocks", "on_fail", "notes"]

_BUILT_IN = TaskExplained((_ENGINE, _AGENT, _COMMAND), (), (), "d" * 64)
_QUICK = TaskExplained((_ENGINE, _AGENT), (LeftOut("validate_plan", "plan"),), ("a warning",), "q" * 64)


def _profile(profile: Profile) -> Mock:
    return Mock(check=Mock(return_value=Checked(profile, True)))


def _workflow(answer: object) -> Mock:
    return Mock(explain_task=Mock(return_value=answer))


@pytest.mark.parametrize("checked", [
    pytest.param(Checked(_DEFAULTS, False), id="no file"),
    pytest.param(Checked(_DEFAULTS, True), id="a file with no workflow table"),
    pytest.param(Checked(_BARE_TASK, True), id="a task table that wrote no key"),
])
def test_show_prints_the_built_in_flow_of_a_repository_with_no_table(client, checked):
    workflow = _workflow(_BUILT_IN)

    printed = json.loads(client(Mock(check=Mock(return_value=checked)), workflow=workflow)(["workflow", "show"]).output)

    workflow.explain_task.assert_called_once_with(ExplainTask(max_fixes=None, task_edits=None))
    assert printed == {"ok": True, "data": {
        "workflow": "task", "digest": "d" * 64, "flow": [_ENGINE_SHOWN, _AGENT_SHOWN, _COMMAND_SHOWN],
        "left_out": [], "warnings": [],
    }}
    assert (list(printed["data"]), [list(line) for line in printed["data"]["flow"]]) == (
        ["workflow", "digest", "flow", "left_out", "warnings"], [_KEYS] * 3,
    )


@pytest.mark.parametrize("profile, asked", [
    pytest.param(replace(_TWO, check_commands=("chk",), check_max_fixes=3),
                 ExplainTask(max_fixes=3, task_edits=_QUICK_DOCUMENT), id="a profile with a checker asks with its fix cap"),
    pytest.param(_TWO, ExplainTask(max_fixes=None, task_edits=_QUICK_DOCUMENT), id="a profile with no checker asks with none"),
])
def test_show_prints_a_named_flow(client, profile, asked):
    workflow = _workflow(_QUICK)

    printed = json.loads(client(_profile(profile), workflow=workflow)(["workflow", "show", "quick"]).output)

    workflow.explain_task.assert_called_once_with(asked)
    assert printed == {"ok": True, "data": {
        "workflow": "quick", "digest": "q" * 64, "flow": [_ENGINE_SHOWN, _AGENT_SHOWN],
        "left_out": [{"step": "validate_plan", "needs": "plan"}], "warnings": ["a warning"],
    }}


@pytest.mark.parametrize("arguments, asked_for", [
    pytest.param(["workflow", "show"], "unlit.toml", id="no path means unlit.toml here"),
    pytest.param(["workflow", "show", "--path", "{tmp}"], "{tmp}/unlit.toml", id="a folder is read as its unlit.toml"),
    pytest.param(["workflow", "show", "--path", "{tmp}/absent.toml"], "{tmp}/absent.toml",
                 id="a missing file is asked for as it is"),
])
def test_show_asks_the_profile_for_the_file_it_is_given(client, tmp_path: Path, arguments, asked_for):
    profile = Mock(check=Mock(return_value=Unreadable("x")))

    client(profile)([each.replace("{tmp}", str(tmp_path)) for each in arguments])

    profile.check.assert_called_once_with(CheckProfile(Path(asked_for.replace("{tmp}", str(tmp_path)))))


def test_show_with_pretty_prints_the_same_envelope_indented(client):
    run = client(_profile(_DEFAULTS), workflow=_workflow(_BUILT_IN))

    plain = run(["workflow", "show"]).output
    pretty = run(["workflow", "show", "--pretty"]).output

    assert (plain.count("\n"), pretty.count("\n") > 1, json.loads(pretty)) == (1, True, json.loads(plain))
    assert pretty.splitlines()[1].startswith('  "ok"')


@pytest.mark.parametrize("line, shown", [
    pytest.param(_AGENT, {**_AGENT_SHOWN, "text": "Write the spec.\n"}, id="an agent phase prints its text"),
    pytest.param(_ENGINE, {**_ENGINE_SHOWN, "text": None}, id="an engine phase prints a null text"),
])
def test_show_step_prints_the_text_the_step_runs_with(client, line, shown):
    printed = json.loads(client(_profile(_DEFAULTS), workflow=_workflow(_BUILT_IN))(
        ["workflow", "show", "--step", line.name]).output)

    assert (printed, list(printed["data"])) == ({"ok": True, "data": shown}, [*_KEYS, "text"])


@pytest.mark.parametrize("profile, arguments, error", [
    pytest.param(_TWO, ["workflow", "show", "nope"],
                 {"type": "UnknownWorkflow", "message": "'nope' names no workflow of unlit.toml; it has: quick, task"},
                 id="an unknown flow lists the file's flows, sorted"),
    pytest.param(_DEFAULTS, ["workflow", "show", "nope"],
                 {"type": "UnknownWorkflow", "message": "'nope' names no workflow of unlit.toml; it has: none"},
                 id="an unknown flow of a file with none says none"),
    pytest.param(_BARE_QUICK, ["workflow", "show", "quick"],
                 {"type": "UnknownWorkflow", "message": "'quick' names no workflow of unlit.toml; it has: none"},
                 id="a flow table with no key is no flow"),
])
def test_show_refuses_an_unknown_flow(client, profile, arguments, error):
    workflow = Mock()

    printed = json.loads(client(_profile(profile), workflow=workflow)(arguments).output)

    workflow.explain_task.assert_not_called()
    assert printed == {"ok": False, "error": error}


def test_show_refuses_an_unknown_step(client):
    printed = json.loads(client(_profile(_DEFAULTS), workflow=_workflow(_BUILT_IN))(
        ["workflow", "show", "--step", "nope"]).output)

    assert printed == {"ok": False, "error": {
        "type": "UnknownStep", "message": "'nope' names no step of the workflow task; it has: worktree, spec, lint",
    }}


_TWO_REFUSED = TaskEditsRefused((DeclarationProblem("", "bad"), DeclarationProblem("remove[0]", "names no step")))
_ONE_REFUSED = TaskEditsRefused((DeclarationProblem("remove[0]", "names no step"),))


@pytest.mark.parametrize("arguments, answer, error", [
    pytest.param(["workflow", "show", "quick"], _TWO_REFUSED, {
        "type": "ProfileInvalid", "message": "2 problems in unlit.toml", "problems": [
            {"key": "workflow.quick", "message": "bad"},
            {"key": "workflow.quick.remove[0]", "message": "names no step"},
        ]}, id="a refused flow keys each problem under its name"),
    pytest.param(["workflow", "show", "quick"], _ONE_REFUSED, {
        "type": "ProfileInvalid", "message": "1 problem in unlit.toml", "problems": [
            {"key": "workflow.quick.remove[0]", "message": "names no step"},
        ]}, id="one problem is singular"),
    pytest.param(["workflow", "show"], _ONE_REFUSED, {
        "type": "ProfileInvalid", "message": "1 problem in unlit.toml", "problems": [
            {"key": "workflow.task.remove[0]", "message": "names no step"},
        ]}, id="the default task refused"),
    pytest.param(["workflow", "show", "quick", "--step", "spec"], _ONE_REFUSED, {
        "type": "ProfileInvalid", "message": "1 problem in unlit.toml", "problems": [
            {"key": "workflow.quick.remove[0]", "message": "names no step"},
        ]}, id="a refused flow wins over the step"),
])
def test_show_prints_a_refused_flow_as_problems(client, arguments, answer, error):
    printed = json.loads(client(_profile(_TWO), workflow=_workflow(answer))(arguments).output)

    assert printed == {"ok": False, "error": error}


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

    shown = client(Mock(check=lambda cmd: result), workflow=workflow)(["workflow", "show", "quick", "--step", "spec"])

    workflow.explain_task.assert_not_called()
    assert json.loads(shown.output) == printed
```

Notes for the engineer: `_TWO`'s `quick` document is `{"name": "quick", "remove": ["plan"]}`; the controller is a
`Mock`, so the answer does not depend on it. `printed["data"]` keys are compared as a list to pin their order, which a
dict comparison does not.

- [ ] **Step 4: Create an empty group so the fixture imports, and run the tests to see them fail**

Create `unlit/cli/commands/workflow.py` holding only:

```python
import typer

app = typer.Typer(help="The flows of the repository profile, phase by phase.")
```

Run: `export TMPDIR=/home/mtts/.cache/ur-tmp && uv run pytest -q tests/cli/commands/test_workflow.py`
Expected: every test FAILS — the output is Typer's usage error (`No such command 'show'`), so `json.loads` raises
`JSONDecodeError`. The other files of `tests/cli/` still pass:
`uv run pytest -q tests/cli --deselect tests/cli/commands/test_workflow.py` is green.

- [ ] **Step 5: Expose the shared helpers in `profile.py`**

Replace the whole of `unlit/cli/commands/profile.py` with:

```python
from collections.abc import Iterable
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
from unlit.modules.workflow.contract import DeclarationProblem, DescribeWorkflows, TaskEditsRefused

app = typer.Typer(help="The repository profile, unlit.toml.")

_FILE = "unlit.toml"
_Path = typer.Argument(Path(_FILE), readable=False, help="The profile file, or the folder holding it.")
_Folder = typer.Argument(Path("."), readable=False, help="The folder to write unlit.toml in.")
_Pretty = typer.Option(False, "--pretty", help="Print indented JSON.")


def profile_file(path: Path) -> Path:
    """The profile file `path` names: `path/unlit.toml` when `path` is a folder, else `path` itself."""
    return path / _FILE if path.is_dir() else path


def invalid_profile(path: Path, problems: list[tuple[str, str]], pretty: bool) -> NoReturn:
    """Print the `ProfileInvalid` envelope, message `<n> problem(s) in <path>` and `problems` as `{key, message}` in the
    order given; then exit with 1."""
    fail(
        "ProfileInvalid",
        f"{len(problems)} problem{'s' if len(problems) != 1 else ''} in {path}",
        pretty=pretty,
        problems=[{"key": key, "message": message} for key, message in problems],
    )


def fix_cap(profile: Profile) -> int | None:
    """The fix cap a flow of `profile` is judged with: `check_max_fixes` when the profile names a checker, else `None`."""
    return profile.check_max_fixes if profile.check_commands else None


def flow_problems(name: str, problems: Iterable[DeclarationProblem]) -> list[tuple[str, str]]:
    """The problems of the refused flow `name` as `(key, message)`, in order, each keyed `workflow.<name>.<key>`, or
    `workflow.<name>` for the key `""`."""
    prefix = f"workflow.{name}"
    return [(f"{prefix}.{problem.key}" if problem.key else prefix, problem.message) for problem in problems]


def _refused(ctx: typer.Context, profile: Profile) -> list[tuple[str, str]]:
    documents = profile.flow_documents
    if not documents:
        return []
    cap = fix_cap(profile)
    workflows = workflow_controller(ctx)
    problems: list[tuple[str, str]] = []
    for name, document in documents.items():
        judged = workflows.describe_workflows(DescribeWorkflows(max_fixes=cap, task_edits=document))
        if isinstance(judged, TaskEditsRefused):
            problems.extend(flow_problems(name, judged.problems))
    return problems


@app.command()
def check(ctx: typer.Context, path: Path = _Path, pretty: bool = _Pretty) -> None:
    """Validate the profile and show the values in force."""
    path = profile_file(path)
    match profile_controller(ctx).check(CheckProfile(path)):
        case Checked(profile, found):
            refused = _refused(ctx, profile)
            if refused:
                invalid_profile(path, refused, pretty)
            show({"path": str(path), "found": found, "profile": profile.as_document()}, pretty=pretty)
        case Invalid(problems):
            invalid_profile(path, [(p.key, p.message) for p in problems], pretty)
        case Unreadable(reason):
            fail("ProfileUnreadable", reason, pretty=pretty)


@app.command()
def explain(ctx: typer.Context, key: str | None = typer.Argument(None, help="A key, or all keys."),
            pretty: bool = _Pretty) -> None:
    """Explain one key of the profile, or all of them."""
    match profile_controller(ctx).explain(ExplainProfile(key)):
        case Explained(keys):
            show({"keys": [asdict(k) for k in keys]}, pretty=pretty)
        case Unknown(name, known):
            fail("UnknownKey", f"{name} is not a key of the profile; known keys: {', '.join(known)}", pretty=pretty)


@app.command()
def new(ctx: typer.Context, folder: Path = _Folder, pretty: bool = _Pretty) -> None:
    """Write unlit.toml, holding the defaults, in FOLDER, never replacing one."""
    match profile_controller(ctx).new(NewProfile(folder / _FILE)):
        case Written(written):
            show({"path": str(written)}, pretty=pretty)
        case Exists(existing):
            fail("ProfileExists", f"{existing} already exists and was kept", pretty=pretty)
        case Refused(reason):
            fail("ProfileUnwritable", reason, pretty=pretty)
```

The `check`, `explain` and `new` docstrings and every printed value are unchanged.

Run: `export TMPDIR=/home/mtts/.cache/ur-tmp && uv run pytest -q tests/cli/commands/test_profile.py tests/acceptance/test_profile.py`
Expected: PASS, unchanged — the proof `profile check` prints what it printed.

- [ ] **Step 6: Write the `show` command**

Replace `unlit/cli/commands/workflow.py` with:

```python
from pathlib import Path

import typer

from unlit.cli.commands.profile import fix_cap, flow_problems, invalid_profile, profile_file
from unlit.cli.dependencies import profile_controller, workflow_controller
from unlit.cli.terminal import fail, show
from unlit.modules.profile.contract import CheckProfile, Invalid, Unreadable
from unlit.modules.workflow.contract import ExplainTask, FlowLine, TaskEditsRefused, TaskExplained

app = typer.Typer(help="The flows of the repository profile, phase by phase.")

_BUILT_IN = "task"
_Name = typer.Argument(_BUILT_IN, help="The flow to show.")
_Path = typer.Option(Path("."), "--path", readable=False, help="The profile file, or the folder holding it.")
_Step = typer.Option(None, "--step", help="Show only this phase, with the text its brief holds.")
_Pretty = typer.Option(False, "--pretty", help="Print indented JSON.")


def _line(line: FlowLine) -> dict[str, object]:
    return {
        "name": line.name,
        "kind": line.kind,
        "does": line.does,
        "prompt": line.prompt,
        "model": line.model,
        "minutes": line.minutes,
        "inputs": list(line.inputs),
        "blocks": line.blocks,
        "on_fail": line.on_fail,
        "notes": list(line.notes),
    }


def _flow(name: str, explained: TaskExplained) -> dict[str, object]:
    return {
        "workflow": name,
        "digest": explained.digest,
        "flow": [_line(line) for line in explained.flow],
        "left_out": [{"step": each.step, "needs": each.needs} for each in explained.left_out],
        "warnings": list(explained.warnings),
    }


def _explained(ctx: typer.Context, name: str, path: Path, pretty: bool) -> TaskExplained:
    checked = profile_controller(ctx).check(CheckProfile(path))
    if isinstance(checked, Invalid):
        invalid_profile(path, [(p.key, p.message) for p in checked.problems], pretty)
    if isinstance(checked, Unreadable):
        fail("ProfileUnreadable", checked.reason, pretty=pretty)
    documents = checked.profile.flow_documents
    if name not in documents and name != _BUILT_IN:
        known = ", ".join(sorted(documents)) or "none"
        fail("UnknownWorkflow", f"'{name}' names no workflow of {path}; it has: {known}", pretty=pretty)
    explained = workflow_controller(ctx).explain_task(
        ExplainTask(max_fixes=fix_cap(checked.profile), task_edits=documents.get(name)),
    )
    if isinstance(explained, TaskEditsRefused):
        invalid_profile(path, flow_problems(name, explained.problems), pretty)
    return explained


@app.command("show")
def show_flow(ctx: typer.Context, name: str = _Name, path: Path = _Path, step: str | None = _Step,
              pretty: bool = _Pretty) -> None:
    """Show the phases a run of the flow NAME goes through, or one phase's text with --step."""
    explained = _explained(ctx, name, profile_file(path), pretty)
    if step is None:
        show(_flow(name, explained), pretty=pretty)
        return
    line = next((each for each in explained.flow if each.name == step), None)
    if line is None:
        names = ", ".join(each.name for each in explained.flow)
        fail("UnknownStep", f"'{step}' names no step of the workflow {name}; it has: {names}", pretty=pretty)
    show({**_line(line), "text": line.text}, pretty=pretty)
```

Why each piece: the flow is chosen from `flow_documents` exactly as `runs` resolves `--workflow` (a name in it is that
document; `task` otherwise is the bundled flow, `documents.get("task")` being `None`); `explain_task` is asked once,
only for the chosen flow; the refusals happen in the spec's order (profile, flow name, refused flow, step).

- [ ] **Step 7: Run the rendering tests**

Run: `export TMPDIR=/home/mtts/.cache/ur-tmp && uv run pytest -q tests/cli`
Expected: PASS (all of `tests/cli/`, `test_workflow.py` included).

- [ ] **Step 8: Lint and architecture**

Run: `uv run ruff check && uv run xarch check --strict`
Expected: both clean. If ruff reports import order in `tests/cli/conftest.py`, run `uv run ruff check --fix
tests/cli/conftest.py` and look at the diff (only the two lines of Step 2 may change).

- [ ] **Step 9: Commit**

```bash
git add unlit/cli/commands/profile.py unlit/cli/commands/workflow.py tests/cli/conftest.py tests/cli/commands/test_workflow.py
git commit -m "cli: unlit workflow show, rendered

profile.py exposes profile_file, invalid_profile, fix_cap and flow_problems; profile check prints what it printed.

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 2: `workflow show` in the app, through `bootstrap/`

**Files:**
- Modify: `unlit/bootstrap/app.py` (the imports at lines 21-42; `_cli()` after line 738)
- Test: `tests/acceptance/test_workflow_show.py` (new)

**Interfaces:**
- Consumes: `unlit.cli.commands.workflow.app` (Task 1); the acceptance `client` fixture of `tests/acceptance/conftest.py`
  (`client(args) -> click.testing.Result`, the app built by `build_app` with data under `tmp_path / "data"`).
- Produces: `unlit workflow show` in the installed command line.

- [ ] **Step 1: Check where the test goes**

Run: `uv run xarch where tests/acceptance/test_workflow_show.py`
Expected: acceptance tier; test code from `tests/acceptance/` only.

- [ ] **Step 2: Write the failing acceptance tests**

Create `tests/acceptance/test_workflow_show.py`:

```python
import json
from pathlib import Path

TASK_DIGEST = "1c951e88bc6d72dadcb5d3a4b18f58f9c9f75ac47302fdaaadea4d347314de62"
TASK_NAMES = ["worktree", "explore", "mark_in_progress", "plan_check", "spec", "validate_spec", "plan", "validate_plan",
              "mark_validated", "docs_commit", "implement", "review", "verify", "mark_done"]
QUICK_NAMES = "worktree, explore, mark_in_progress, spec, validate_spec, docs_commit, implement, review, verify, mark_done"
QUICK = 'version = 1\n\n[workflow.quick]\nremove = ["plan"]\n'
BAD_TASK = 'version = 1\n\n[workflow.quick]\nremove = ["plan"]\n\n[workflow.task]\nremove = ["nope"]\n'


def _repo(tmp_path: Path, text: str | None) -> Path:
    repo = tmp_path / "repo"
    repo.mkdir()
    if text is not None:
        (repo / "unlit.toml").write_text(text, encoding="utf-8")
    return repo


def test_show_of_a_folder_with_no_profile_is_the_built_in_task(client, tmp_path: Path):
    repo = _repo(tmp_path, None)

    result = client(["workflow", "show", "--path", str(repo)])
    data = json.loads(result.stdout)["data"]

    assert (result.exit_code, data["workflow"], data["digest"], [line["name"] for line in data["flow"]],
            data["left_out"], data["warnings"]) == (0, "task", TASK_DIGEST, TASK_NAMES, [], [])


def test_show_of_a_named_flow_leaves_out_what_it_cannot_run(client, tmp_path: Path):
    repo = _repo(tmp_path, QUICK)

    shown = client(["workflow", "show", "quick", "--path", str(repo)])
    step = client(["workflow", "show", "quick", "--step", "implement", "--path", str(repo)])
    removed = client(["workflow", "show", "quick", "--step", "plan", "--path", str(repo)])
    data = json.loads(shown.stdout)["data"]
    text = json.loads(step.stdout)["data"]["text"]

    assert (shown.exit_code, data["workflow"], {"plan", "validate_plan"} & {line["name"] for line in data["flow"]},
            data["left_out"]) == (0, "quick", set(), [{"step": "validate_plan", "needs": "plan"}])
    assert (step.exit_code, isinstance(text, str) and text != "") == (0, True)
    assert (removed.exit_code, json.loads(removed.stdout)) == (1, {"ok": False, "error": {
        "type": "UnknownStep", "message": f"'plan' names no step of the workflow quick; it has: {QUICK_NAMES}",
    }})


def test_show_of_an_unknown_flow_is_refused(client, tmp_path: Path):
    repo = _repo(tmp_path, QUICK)

    result = client(["workflow", "show", "nope", "--path", str(repo)])

    assert (result.exit_code, json.loads(result.stdout)) == (1, {"ok": False, "error": {
        "type": "UnknownWorkflow", "message": f"'nope' names no workflow of {repo / 'unlit.toml'}; it has: quick",
    }})


def test_show_judges_only_the_flow_it_shows(client, tmp_path: Path):
    repo = _repo(tmp_path, BAD_TASK)

    quick = client(["workflow", "show", "quick", "--path", str(repo)])
    task = client(["workflow", "show", "--path", str(repo)])

    assert (quick.exit_code, json.loads(quick.stdout)["data"]["workflow"]) == (0, "quick")
    assert (task.exit_code, json.loads(task.stdout)) == (1, {"ok": False, "error": {
        "type": "ProfileInvalid", "message": f"1 problem in {repo / 'unlit.toml'}", "problems": [{
            "key": "workflow.task.remove[0]",
            "message": "names no built-in step; they are: explore, spec, validate_spec, plan, validate_plan, implement, review",
        }],
    }})
```

`TASK_NAMES` repeats the 14 names `tests/modules/workflow/application/test_explain_task.py` pins: the acceptance tier
may not import test code from outside `tests/acceptance/` (see "Deviation from the spec" above). The digest ties the
list to the bundled flow.

- [ ] **Step 3: Run them to see them fail**

Run: `export TMPDIR=/home/mtts/.cache/ur-tmp && uv run pytest -q tests/acceptance/test_workflow_show.py`
Expected: every test FAILS: the app does not know `workflow` (`No such command 'workflow'`, exit code 2, stdout
empty, so `json.loads` raises `JSONDecodeError`).

- [ ] **Step 4: Register the group in `bootstrap/app.py`**

Add the import after `from unlit.cli.commands import watch as watch_commands`:

```python
from unlit.cli.commands import watch as watch_commands
from unlit.cli.commands import workflow as workflow_commands
```

and in `_cli()`, right after `cli.add_typer(profile_commands.app, name="profile")`:

```python
    cli.add_typer(profile_commands.app, name="profile")
    cli.add_typer(workflow_commands.app, name="workflow")
```

Nothing else in `bootstrap/` changes.

- [ ] **Step 5: Run the acceptance tests**

Run: `export TMPDIR=/home/mtts/.cache/ur-tmp && uv run pytest -q tests/acceptance/test_workflow_show.py tests/acceptance/test_profile.py tests/acceptance/test_app.py tests/acceptance/test_composition.py`
Expected: PASS.

- [ ] **Step 6: Check the help texts by hand**

Run:
```bash
uv run unlit workflow --help
uv run unlit workflow show --help
```
Expected: the group's help reads `The flows of the repository profile, phase by phase.`, lists `show`, and the
command's help reads `Show the phases a run of the flow NAME goes through, or one phase's text with --step.` with
`NAME` (default `task`), `--path`, `--step` and `--pretty`. These commands only print help; they touch no board.

- [ ] **Step 7: All three gates**

Run:
```bash
export TMPDIR=/home/mtts/.cache/ur-tmp
uv run pytest -q
uv run ruff check
uv run xarch check --strict
```
Expected: all green; no existing test changed or turned red (`git diff --stat` lists only the six files of the File
structure table).

- [ ] **Step 8: Commit**

```bash
git add unlit/bootstrap/app.py tests/acceptance/test_workflow_show.py
git commit -m "cli: unlit workflow show

The command is registered by one import and one add_typer line in bootstrap/app.py _cli(), not in
cli/root.py, which holds only the root callback and its frozen guide.

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

## Self-review against the spec

- 1.1 (the flow, left out, warnings, digest) → Task 1 `test_show_prints_the_built_in_flow...`, `..._a_named_flow`;
  Task 2 tests 6-7.
- 1.2 / 3.3 `--step` with `text` → Task 1 `test_show_step_prints_the_text_the_step_runs_with`; Task 2 `--step
  implement`.
- 1.3 `NAME` defaults to `task`; no table / empty `task` table / no file → Task 1 test 1 (three rows); Task 2 test 6.
- 1.4 judges only the shown flow → Task 1 `assert_called_once_with` of quick's document on a two-flow profile; Task 2
  `test_show_judges_only_the_flow_it_shows`.
- 1.5 / 3.4 nothing existing changes → Task 1 Step 5 runs the unchanged `test_profile.py` files; Task 2 Step 7.
- 3.1 arguments and help → Task 1 `--path` and `--pretty` tests; Task 2 Step 6.
- 3.2 order of work and every row of section 4 → Task 1 refusal tests (invalid/unreadable before the flow name, flow
  name before the controller, refused flow before `--step`), `UnknownStep`.
- 5.1 tests 1-5 and 5.2 tests 6-8 → present under the spec's names (test 4 split into `..._unknown_flow` and
  `..._unknown_step`, same rows). Deviation: test 6 retypes the phase names (acceptance tier import rule).
- 6 constraints → Global Constraints; `bootstrap/` change is two lines; `root.py` untouched.
- Types: `profile_file`, `invalid_profile`, `fix_cap`, `flow_problems`, `app`, `show_flow` are named the same in every
  task.
<!-- task-pipeline: validated -->
