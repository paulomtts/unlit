# 07.3.6 runs and cli: a run chooses its flow — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** `unlit run --workflow NAME` runs with the flow `NAME` of the repository's `unlit.toml`, refuses a name the profile does not hold before anything is probed, carries the flag on every relaunch it prints, and `unlit profile check` judges every flow that wrote a key.

**Architecture:** The profile publishes its written flows as documents (`Profile.flow_documents`); the `runs` adapter reports them as `ProfileValues.flows`; `new_run_settings` picks the run's `task_edits` from them by `SettingFlags.workflow`, raising `UnknownFlowError` for an unknown name, which `settle` turns into a `RunFlagError("'--workflow'", …)`. A pure `flow_name(task_edits)` gives the recorded flow's name, which every `with_run_flags` caller passes so relaunches carry `--workflow NAME` (never for `task`). The CLI adds a hidden `--workflow` option to `run` and loops `profile check` over every flow.

**Tech Stack:** Python 3.13, pydantic, typer, pytest, `unittest.mock.Mock`, `uv`, `ruff`, `xarch`.

**Spec:** `docs/superpowers/specs/07-3-6-runs-and-cli-a-87f96dc1.md` (prepended below verbatim, headings demoted two levels; read it in full before starting).

## The spec

<details open><summary>docs/superpowers/specs/07-3-6-runs-and-cli-a-87f96dc1.md</summary>

### 07.3.6 runs and cli: a run chooses its flow

Card `87f96dc1`, story S3 of M07. Plan: card 07.3.6 of
`docs/repository-roles-spec:docs/superpowers/plans/2026-12-08-phase-07-revised.md` (lines 539-565), called **the
plan** below. Parent design: `docs/repository-roles-spec:docs/superpowers/specs/2026-12-08-phase-07-revised-design.md`,
called **the revised spec**: section 8 "Choosing a flow" (lines 305-316), section 3 (lines 74-94), section 11
(lines 373-394), sections 14 and 16 (lines 430-440, 462-465). The plan's "Global Constraints" (lines 40-55) and
"Review Focus" (lines 57-72) bind this card. Commit: `runs, cli: a run chooses its flow`.

#### 1. What this card makes true

1. `unlit run --workflow NAME` runs with the flow `NAME` of the repository's `unlit.toml`: the run's recorded
   `task_edits` is that flow's document, which holds its name (revised spec 8, lines 307-310).
2. A `NAME` the profile does not hold is refused before anything is probed, run or written, with the names it does
   hold (revised spec 8, line 308; the plan, line 552).
3. Without the flag a run is what it is today: the flow `task`'s document, or `None` (the plan, line 554).
4. A flow the workflow module refuses is reported with its problems keyed `workflow.<the flow's name>`, by `settle`
   and by `unlit profile check` (the plan, lines 534-537, 555).
5. Every relaunch command a run prints that is built by `with_run_flags` carries `--workflow NAME` when the run's
   flow is not `task` (revised spec 8, line 310; the plan, lines 556-557).
6. `unlit profile check` judges every flow that wrote a key, not only `task` (the plan, lines 558-559).
7. A resume takes no `--workflow` and keeps the recorded flow (revised spec 8, line 309; the plan, line 560).
8. **No declaration, no difference** (revised spec 11, lines 375-378): with no `[workflow]` table, and with no
   `--workflow` flag, the settled settings, the stored run row, every relaunch command, every comment and the output
   of `unlit profile check` are byte for byte what they are today.

#### 2. The landed shape (the code wins)

Read on this base (HEAD `c8bcc3f0`, 07.3.1 to 07.3.3 landed):

- `Profile.flows: tuple[tuple[str, Mapping[str, object]], ...]` (`unlit/modules/profile/domain/published.py:76`):
  every flow table of the file in file order, each mapping holding `"name"` first, then the keys the file wrote.
  `Profile.task_edits` (`:78-84`) is the fresh document of the flow `task` when it wrote a key (private `_wrote`,
  `:33-34`; private `_fresh`, `:37-38`, copies the `steps` and `remove` lists), else `None`. `as_document` shows only
  flows that wrote a key (`:105`).
- `ProfileValues` and `SettingFlags` (`unlit/modules/runs/domain/settings.py:22-56`); `new_run_settings`
  (`application/logic/new_run_settings.py:36-59`) copies `profile.task_edits` into `RecordedSettings.task_edits`.
- `RunSettingsService.resolve(root, flags)` reads the profile exactly once (`run_settings_service.py:14-24`); the only
  profile read of `settle`. `settle` (`run_flags_service.py:52-102`) hard-codes the key prefix `"workflow.task"` (`:93`).
- How `--verify` reaches `settle`: `run.py` option → `SettleRun.verify` → `verify_commands(...)` in `settle` →
  `SettingFlags.verify` → `new_run_settings`. `--workflow` follows the same path: `SettleRun.workflow` →
  `SettingFlags.workflow` → `new_run_settings`.
- `RunsController.settle` (`application/controller.py:266-285`) turns `RunFlagError(option, message)` into
  `RunFlagRefused(option, message)`; `run.py` renders it as `typer.BadParameter(message, param_hint=option)`, a usage
  error, exit 2. Every landed `run` option hint is single-quoted (`"'--max-concurrent'"`, `run_targets.py`), so this
  card's hint is `"'--workflow'"`, not the plan's `"--workflow"` (code wins; say so in the commit message).
- The composers built on `with_run_flags` (`application/logic/relaunch_command.py:15-32`): `relaunch_with_a_suite`,
  `no_suite_advice`, `card_outcome_comment` (`card_outcome_comment.py:47,55`), `compose_run_end` (`comments.py:296`)
  and the canceled-story relaunch of `MilestoneEngineService` (`milestone_engine_service.py:286`). Their callers read
  a run's config at `card_run_service.py:152`, `task_resume_service.py:127,159`, `resume_selection.py:28`,
  `milestone_engine_service.py:286,308`.
- `relaunch_command(run)` (`relaunch_command.py:7-12`) is a bare command with no target id ("`unlit run --card`"),
  used inside refusal texts (`resume_refusals.py`, `resumable_run.py`, `milestone_engine_service.py:129`). It is not
  built on `with_run_flags` and is **not** changed (section 7).
- `profile check` (`unlit/cli/commands/profile.py:28,47-66`) judges `profile.task_edits` alone under `_FLOW_KEY`.

#### 3. Observable behavior

##### 3.1 `Profile.flow_documents` (profile, published domain)

A new read-only property `Profile.flow_documents -> dict[str, dict[str, object]]`: every flow that wrote a key, by
its name, in file order, each the document `task_edits` gives for `task` (`{"name": <name>, …the keys written}`, the
same fresh copies). A new dict on every read. Empty when no flow wrote a key. `Profile.task_edits` equals
`flow_documents.get("task")` for every profile (its own contract and tests unchanged). `as_document` is unchanged.

Why here: `runs`' adapter and the CLI both need "the flows that wrote a key, as documents"; the rule (`_wrote`,
`_fresh`) is the profile's and stays private. Nothing else of `Profile` changes.

##### 3.2 `ProfileValues.flows` and `profile_run_settings`

- `ProfileValues.flows: Mapping[str, Mapping[str, object]] | None = None`, after `task_edits`. Docstring: every flow
  of the profile that wrote a key, by name; `None` when none did.
- `ProfileRunSettings` reports `flows=profile.flow_documents or None`. A profile with no flow that wrote a key reports
  `flows=None`, so `ProfileValues` of today's profiles is unchanged (`FULL`, `SILENT` and the not-found case stay
  equal to their pins). `task_edits` is reported as today.

##### 3.3 Choosing the flow (`SettingFlags.workflow`, `new_run_settings`)

- `SettingFlags.workflow: str | None = None`, after `max_limit_wait_hours`: the name `--workflow` gave.
- `new_run_settings(flags, profile)`, `task_edits` chosen first, before any other value:
  | `flags.workflow` | `profile.flows` | `task_edits` |
  |---|---|---|
  | `None` | any | `profile.task_edits` copied as a `dict`, as today |
  | `n`, a key of `profile.flows` | — | `dict(profile.flows[n])` |
  | `"task"`, not a key of `profile.flows` | — | `None` (the bundled `task`, same as no flag) |
  | any other `n` | — | raises `UnknownFlowError(n, <the keys of profile.flows, sorted>)` |
- `"task"` is always a flow (revised spec 3, line 76: "`task` is the flow a run uses unless told otherwise"), so
  `--workflow task` is never refused; it is the same run as no flag.
- `UnknownFlowError(ValueError)` (new, `unlit/modules/runs/domain/errors.py`): `name: str`, `names: tuple[str, ...]`
  kept as given; `str(error)` is `"<name!r> names no flow of the profile; it has: <names joined by ', ', or none>"`.
  It is caught by `settle` (3.4); if it ever escapes elsewhere it is a `ValueError`, which every caller already turns
  into a refusal.

##### 3.4 `settle` (`RunFlagsService`) and `SettleRun.workflow`

- `SettleRun.workflow: str | None = None`, the last field (after `max_limit_wait_hours`), documented in the class
  docstring: the flow `--workflow` named; `None` is the flow `task`.
- `settle` passes `workflow=cmd.workflow` in the `SettingFlags` it resolves. The profile is still read exactly once.
- An `UnknownFlowError` from `resolve` is raised as `RunFlagError("'--workflow'", "names no workflow of
  <root>/unlit.toml; it has: <names>")`, chained from it, where `<names>` is the error's `names` joined by `", "`, or
  `none` when empty. Nothing after it runs: no flow check, no isolation probe, no git.
- The order of refusals becomes: the suite, the targets, the timeouts (reading nothing); locate; resolve (profile
  refusals, then the unknown `--workflow`, then a settings rule's `ValueError`); the flow check; isolation; base.
- The flow check's key prefix is `"workflow." + (flow_name(resolved.task_edits) or "task")`; the key `""` is the
  prefix alone. For the flow `task` this is today's `workflow.task`; a document without a `name` (only a hand-built
  one; the profile always writes it) is keyed `workflow.task`, so 07.3.1's pin stays green.
- `RunsController.settle`'s docstring says that `RunFlagRefused` also answers a `--workflow` the profile does not
  hold, decided after the profile is read and before anything is probed (docstring only).
- `--workflow` is accepted with every target (`--card`, `--story`, `--milestone`, `--board`) and with `--dry-run`; no
  combination is refused because of it.

##### 3.5 Relaunch commands

- `flow_name(task_edits: Mapping[str, object] | None) -> str | None` (pure, `relaunch_command.py`): the document's
  `name` when it is a `str`, else `None`; `None` for `None`.
- `with_run_flags(command, branch_prefix, base_branch, workflow: str | None = None)`: today's text, then
  ` --workflow <shlex.quote(workflow)>` when `workflow` is given and is not `"task"`. Order: `--branch-prefix`,
  `--base-branch`, `--workflow`.
- `relaunch_with_a_suite(card_id, branch_prefix, base_branch, workflow=None)` and
  `no_suite_advice(card_id, branch_prefix, base_branch, workflow=None)` pass `workflow` to `with_run_flags`;
  `--verify <command>` stays last.
- `card_outcome_comment(..., workflow: str | None = None)` passes it to both its relaunches (escalated suiteless and
  canceled). `compose_run_end(..., workflow: str | None = None)` passes it to its relaunch.
- Every caller passes `flow_name(<the run's config>.task_edits)`: `card_run_service.py` (`pre.run_record.config`),
  `task_resume_service.py` (both calls, `run.config`), `resume_selection.py` (`run.config`),
  `milestone_engine_service.py` (the canceled-story relaunch and `compose_run_end`, `pre.run_record.config`).
- With a run of flow `task` or of no flow, every command and comment is byte for byte today's.

##### 3.6 `unlit run --workflow NAME` (`unlit/cli/commands/run.py`)

- A new hidden option `workflow: str | None = typer.Option(None, "--workflow", metavar="NAME", hidden=True,
  help=…)` (hidden: 3.8), sent as
  `SettleRun(..., workflow=workflow)`. `RunFlagRefused("'--workflow'", m)` prints, like every flag refusal,
  `Invalid value for '--workflow': names no workflow of <root>/unlit.toml; it has: <names>`, exit 2, stdout empty.
- The settled `task_edits` reaches `StartRun.task_edits` through the path the `task-edits` row of
  `test_run.py` already pins; nothing of it changes.
- The help text of every existing option and of the command is unchanged (see 3.8 for the option's own visibility).
- `unlit resume` gains no option (`resume.py` unchanged): an unknown `--workflow` there stays click's usage error.

##### 3.7 `unlit profile check` judges every flow (`unlit/cli/commands/profile.py`)

| Profile answer | Flows that wrote a key | Workflow asked | Output |
|---|---|---|---|
| `Checked` | none | never (the controller is not even built) | today's `Checked` output, exit 0 |
| `Checked` | `f1, …, fn` in file order | once per flow, in that order: `DescribeWorkflows(max_fixes=cap, task_edits=<fi's document>)` | see below |
| `Invalid` / `Unreadable` | — | never | today's envelopes |

- The documents are `profile.flow_documents` (read once); `cap` is today's (`check_max_fixes` when `check_commands`
  is not empty, else `None`).
- Every flow is asked, even after one is refused. The problems of every `TaskEditsRefused`, flows in file order and
  each flow's problems in the workflow's order, are printed together through the one `_invalid` call:
  `ProfileInvalid`, `"<n> problem(s) in <path>"`, each `{"key": "workflow.<name>" + ("." + key if key else ""),
  "message": …}`, exit 1.
- When every flow is accepted: today's `Checked` output, exit 0.
- A profile whose only flow is `task` asks exactly the one `DescribeWorkflows` it asks today and prints exactly
  today's output; `_FLOW_KEY` goes.

##### 3.8 The help of `unlit run` is a recording

`tests/scenario/replay_help.py:108-229` holds the whole `unlit run --help` text that the frozen replay
`tests/scenario/test_replay_runs.py::test_the_replay_matches_its_recording[contract_run]` expects. This was checked on
this base: adding a visible `--workflow` option to `run.py` makes that test fail (`AssertionError` on the `run --help`
stdout, 1 failed in 87 s). `tests/scenario/` cannot be edited, and every existing help text is frozen, so:

- `--workflow` is declared `hidden=True`, as `--verify-from-env` is (`run.py`). It parses and reaches `settle` the
  same way; only `unlit run --help` does not list it, and that output stays byte for byte today's.
- It is still documented: the option carries a `help=` text (for when the recording is re-made), and the user
  documentation of 07.3.5 and `unlit workflow show` (07.3.7) name it. The commit body and the report say why it is
  hidden.
- The implementer runs that one scenario test before committing:
  `timeout 1500 uv run pytest -q "tests/scenario/test_replay_runs.py::test_the_replay_matches_its_recording[contract_run]"`
  (about 90 s); it must pass.

#### 4. Error paths

| Input | Answer |
|---|---|
| `--workflow quick`, the profile has flows `fast`, `task` | `RunFlagRefused("'--workflow'", "names no workflow of <root>/unlit.toml; it has: fast, task")`; nothing probed, no git, no workflow asked |
| `--workflow quick`, no `unlit.toml` or no flow that wrote a key | the same, `it has: none` |
| `--workflow quick`, `[workflow.quick]` written with no key | refused: a flow that wrote nothing is no flow (as `as_document` and `profile check` treat it) |
| `--workflow task`, no flow `task` written | accepted; `task_edits` `None`; the run is today's |
| `--workflow ''` | refused as an unknown name (`''` is no key) |
| `--workflow` with a flag refusal too (`--card` and `--milestone`) | the flag refusal wins; the profile is not read |
| `--workflow fast` and an invalid profile | the profile's `InvalidProfileError` wins (the read comes first) |
| `--workflow fast`, the workflow module refuses `fast` | `InvalidProfileError` at `<root>/unlit.toml`, keys `workflow.fast.<key>`, the key `""` as `workflow.fast` |
| `profile check`, flows `task` and `fast` both refused | one `ProfileInvalid`, the problems of `task` then `fast`, keyed by flow |
| `profile check`, `task` accepted and `fast` refused | `ProfileInvalid` with `fast`'s problems only; both were asked |

#### 5. Tests

Tests first: each refusal's test is written before its code and fails for the reason given; a pin is written first
and passes on the untouched code. Nothing skipped or marked to fail; no wall-clock assertion. Placement per
`uv run xarch where`; every file below exists.

##### Turns

- `tests/modules/runs/contract/test_commands.py::test_the_settle_command_defaults_and_field_order`: `SETTLE_FIELDS`
  gains `"workflow"` last and the defaults tuple a trailing `None`. This is the card's own new field; no assertion is
  removed. No other existing test changes.

##### 5.1 Unit, `tests/modules/profile/domain/test_published.py`

Why: a property of a record, asked directly.
1. `test_flow_documents_are_the_flows_that_wrote_a_key`, parametrized: no flow → `{}`; `task` with no key → `{}`;
   `task` and `fast` written, `quick` not → `{"task": {...}, "fast": {...}}` in file order. Fails today: no property.
2. `test_flow_documents_are_fresh_and_task_edits_is_the_flow_task`: mutating a returned `steps` list changes nothing
   of the next read; `task_edits == flow_documents.get("task")` over the rows of 1.

##### 5.2 Unit, `tests/modules/runs/adapters/test_profile_run_settings.py`

Why: an adapter over a stub client.
3. `test_the_flows_that_wrote_a_key_are_reported_by_name`: `FULL` with flows `task` (written), `fast` (written),
   `quick` (no key) reports `flows == {"task": …, "fast": …}`; `FULL` with no flow and the `quick`-only profile
   report `flows is None`. Fails today: no field.

##### 5.3 Unit, `tests/modules/runs/application/logic/test_new_run_settings.py`

Why: a pure rule.
4. `test_the_named_flow_is_the_task_edits`, parametrized over the table of 3.3: no flag → `profile.task_edits`;
   `fast` → `fast`'s document (a new dict); `task` with no `task` flow → `None`; `task` with one → its document.
5. `test_an_unknown_flow_raises_with_the_names_sorted`: `UnknownFlowError` whose `names` are sorted, `()` with no flows;
   chosen before a settings rule (a flag `max_concurrent=0` with an unknown flow raises `UnknownFlowError`).

##### 5.4 Integration, `tests/modules/runs/application/services/test_run_flags_service.py`

Why: the service over the settle rig (`a_settle_rig`, fakes), as its neighbours.
6. `test_a_named_flow_is_the_runs_task_edits`: profile flows `task`, `fast`; `SettleRun(..., workflow="fast")` settles
   `task_edits == fast's document` and asks `workflow_digests` once with it.
7. `test_an_unknown_workflow_is_refused_with_the_names_there_are`, parametrized (`fast, task` / `none`):
   `RunFlagError` with option `"'--workflow'"` and message `names no workflow of /…/unlit.toml; it has: …`; profile
   read once; `rig.isolation.asked`, `rig.steps.calls` and the `workflow_digests` journal empty.
8. `test_no_flag_is_the_flow_named_task`: same profile, no flag → `task`'s document; and with flows `fast` only, no
   flag → `task_edits is None` and the workflow is not asked. Passes today for the second row (pin).
9. `test_a_refused_named_flow_is_keyed_by_its_name`: `--workflow fast`, `rig.steps.digests` an
   `InvalidWorkflowError([("steps[0]", "x"), ("", "y")])` → keys `workflow.fast.steps[0]`, `workflow.fast`.
10. `test_workflow_task_is_the_run_without_the_flag`: `workflow="task"` and no flag settle equal, with and without a
    `task` flow.

##### 5.5 Unit, the relaunch composers

Why: pure functions.
11. `test_relaunch_command.py::test_with_run_flags` gains rows: `workflow="fast"` →
    `… --branch-prefix m9 --base-branch main --workflow fast`; `"task"` → no flag; `None` → no flag; `"a b"` →
    `--workflow 'a b'`.
12. `test_relaunch_command.py::test_flow_name`: `None` → `None`; `{"name": "fast"}` → `"fast"`; `{}` → `None`.
13. `test_relaunch_command.py`: a row for `relaunch_with_a_suite` and for `no_suite_advice` with `workflow="fast"`
    (`--workflow fast` before `--verify <command>`).
14. `test_card_outcome_comment.py`: one row each for the canceled and the suiteless-escalated comment with
    `workflow="fast"`.
15. `test_comments.py`: one `compose_run_end` row with `workflow="fast"`.
16. `test_resume_selection.py`: a run whose `config.task_edits` names `fast`, its advice carrying `--workflow fast`.

##### 5.6 Integration, services that read a run's flow

17. In the existing service test files of `card_run_service`, `task_resume_service` and `milestone_engine_service`
    (`tests/modules/runs/application/services/`), one test each that a run recorded with `task_edits` named `fast`
    posts its canceled (or run-end) comment with `--workflow fast`, and one row that a run of no flow posts today's
    text (pin). Review Focus 3.

##### 5.7 Rendering, `tests/cli/commands/`

Why: the command's argv-to-command mapping and its output over controller stand-ins.
18. `test_run.py::test_run_passes_the_workflow_flag`: `--workflow fast` sends `SettleRun(..., workflow="fast")`; no flag
    sends `workflow=None`; `RunFlagRefused("'--workflow'", "names no workflow of /r/unlit.toml; it has: none")` exits 2,
    stdout empty, output holding `Invalid value for '--workflow': names no workflow of /r/unlit.toml; it has: none`.
18a. `test_run.py::test_the_workflow_option_is_not_in_the_help`: `unlit run --help` does not contain `--workflow`
    (the rendering-tier guard of 3.8; the scenario replay is the byte-for-byte check). The existing
    `test_the_option_help_texts` stays green unchanged.
19. `test_profile.py::test_check_judges_every_flow`: flows `task` and `fast` written, `quick` not: two calls in file
    order with each document; both refused → one envelope with `workflow.task.*` then `workflow.fast.*` and the plural
    count; `task` accepted and `fast` refused → `fast`'s problems only; both accepted → the `Checked` output.
    The existing `profile check` pins stay green unchanged.

#### 6. Review focus

1. `--workflow task` in a repository with no `[workflow]` table must run, not be refused (test 10).
2. An unknown name is refused before the isolation probe, git and the workflow (test 7): a typo costs nothing.
3. A run of a named flow that is canceled, escalated without a suite, or ends must print a relaunch that reruns the
   same flow (tests 13-17); a run of `task` prints none, so today's comments are unchanged.
4. A refused named flow must not be reported under `workflow.task` (tests 9, 19).
5. `profile check` must report every refused flow, not stop at the first (test 19).
6. `unlit run --help` must stay byte for byte the recorded text (test 18a and the `contract_run` replay, 3.8).

#### 7. Out of scope

- `relaunch_command(run)` and the refusal texts built on it (canceled, finished, unresolved workflow, checkpoint
  mismatch): they print a command with no target id, so a flag there would not run; every existing refusal text is
  frozen.
- `unlit workflow show`: 07.3.7. The done comment's advice and no-verify line: 07.3.8. The acceptance file
  `tests/acceptance/test_workflow_profile.py` (the quick flow by `--workflow` end to end): 07.3.4. Docs and
  `docs/project/engine-deviations.md`: 07.3.5.
- A flow per card inside one run, and everything else of revised spec 14 and 16; `profile check` printing `warnings`.
- `unlit resume --workflow`; anything under `unlit/bootstrap/`, `unlit/modules/workflow/adapters/bundles/`,
  `tests/scenario/`.

#### 8. Constraints inherited

- No declaration, no difference (revised spec 11, lines 375-378); a value that is `None` is left out of `RunConfig`'s
  dump (the plan, Global Constraints).
- Frozen: the envelope, the exit codes, the event line, every existing refusal and help text; `tests/scenario/`.
- No `#` comments in `unlit/` or `tests/`; docstrings state the contract only; never loosen a guard, gate or test.
- Gates, green at the end: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`; tests run with
  `export TMPDIR=/home/mtts/.cache/ur-tmp`.
- One commit, `runs, cli: a run chooses its flow`; its body names the departures from the plan's text: the option
  hint `'--workflow'` (quoted, as every landed hint), the option hidden from `run --help` (3.8), `--workflow task`
  always accepted, `Profile.flow_documents`
  added, and the files beyond the plan's list (`profile/domain/published.py`, `runs/domain/errors.py`,
  `comments.py`, `card_outcome_comment.py`, `resume_selection.py`, the three services, the controller docstring).

</details>

## Global Constraints

- No `#` comments in `unlit/` or `tests/`; tool directives (`# noqa`, `# type: ignore`, `# pragma:`) stay.
- Docstrings state the contract only (what a caller can rely on), not history, implementation or a comparison with `am`.
- `tests/scenario/` is frozen: never edit anything under it. Nothing under `unlit/bootstrap/` or `unlit/modules/workflow/adapters/bundles/` changes.
- Never loosen the profile, a guard, a gate or an existing test; the only existing test that changes is `test_the_settle_command_defaults_and_field_order` (Task 4), which gains the new field.
- No declaration, no difference: with no `[workflow]` table and no `--workflow` flag, the settled settings, the stored run row, every relaunch command, every comment and the output of `unlit profile check` are byte for byte today's.
- Frozen: the envelope, the exit codes, the event line, every existing refusal and help text (`unlit run --help` included).
- The option hint is `"'--workflow'"` (single-quoted, as every landed hint), the refusal text `names no workflow of <root>/unlit.toml; it has: <names>` (`none` when there are none).
- Tests run with `export TMPDIR=/home/mtts/.cache/ur-tmp`. Stop a stuck run with `timeout`, never with `pkill`/`killall`.
- No wall-clock assertion; nothing skipped or marked to fail.
- **One commit for the whole card**, made in Task 5: `runs, cli: a run chooses its flow`. Tasks 1-4 end with their tests green and their files staged (`git add`), not committed.
- Gates, green at the end: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`.

## Review Focus

1. `--workflow task` in a repository with no `[workflow]` table runs exactly the run with no flag; it is never refused (Task 2 test 4, Task 4 test 10).
2. An unknown name — a typo, `''`, or a flow written with no key — is refused before the isolation probe, git and the workflow, also with `--dry-run`, and after a profile refusal (Task 2 test 5, Task 4 tests 7 and `test_a_profile_refusal_wins_over_an_unknown_workflow`).
3. A run of a named flow that is canceled, escalated without a suite, refused for no suite on resume, or ends, prints a relaunch that reruns the same flow; a run of `task` or of no flow prints today's text (Task 3 tests 11-17).
4. A flow name the shell would split is quoted in the relaunch (`--workflow 'a b'`) (Task 3 test 11).
5. A refused named flow is keyed by its own name, in `settle` and in `profile check`, and `profile check` reports every refused flow, not the first (Task 4 test 9, Task 5 test 19).

---

## File structure

| File | Change |
|---|---|
| `unlit/modules/profile/domain/published.py` | `Profile.flow_documents` property |
| `unlit/modules/runs/domain/settings.py` | `ProfileValues.flows`, `SettingFlags.workflow`, docstrings |
| `unlit/modules/runs/domain/errors.py` | `UnknownFlowError`; `RunFlagError` docstring |
| `unlit/modules/runs/adapters/profile_run_settings.py` | reports `flows` |
| `unlit/modules/runs/application/logic/new_run_settings.py` | chooses the flow |
| `unlit/modules/runs/application/services/run_settings_service.py` | docstring |
| `unlit/modules/runs/application/logic/relaunch_command.py` | `flow_name`, `workflow` on the composers |
| `unlit/modules/runs/application/logic/card_outcome_comment.py` | `workflow` |
| `unlit/modules/runs/application/logic/comments.py` | `compose_run_end(..., workflow)` |
| `unlit/modules/runs/application/logic/resume_selection.py` | passes the run's flow |
| `unlit/modules/runs/application/services/card_run_service.py` | passes the run's flow |
| `unlit/modules/runs/application/services/task_resume_service.py` | passes the run's flow (twice) |
| `unlit/modules/runs/application/services/milestone_engine_service.py` | passes the run's flow (twice) |
| `unlit/modules/runs/contract/commands.py` | `SettleRun.workflow` |
| `unlit/modules/runs/application/services/run_flags_service.py` | `settle` passes and refuses `--workflow`; key prefix by flow name |
| `unlit/modules/runs/application/controller.py` | `settle` docstring only |
| `unlit/cli/commands/run.py` | hidden `--workflow` option |
| `unlit/cli/commands/profile.py` | `profile check` judges every flow |

Tests: `tests/modules/profile/domain/test_published.py`, `tests/modules/runs/adapters/test_profile_run_settings.py`, `tests/modules/runs/application/logic/test_new_run_settings.py`, `tests/modules/runs/application/logic/test_relaunch_command.py`, `tests/modules/runs/application/logic/test_card_outcome_comment.py`, `tests/modules/runs/application/logic/test_comments.py`, `tests/modules/runs/application/logic/test_resume_selection.py`, `tests/modules/runs/application/services/test_card_run_service.py`, `tests/modules/runs/application/services/test_task_resume_service.py`, `tests/modules/runs/application/services/test_milestone_engine_service.py`, `tests/modules/runs/contract/test_commands.py`, `tests/modules/runs/application/services/test_run_flags_service.py`, `tests/cli/commands/test_run.py`, `tests/cli/commands/test_profile.py`.

---

### Task 1: `Profile.flow_documents`

**Files:**
- Modify: `unlit/modules/profile/domain/published.py:78-84` (add a property after `task_edits`)
- Test: `tests/modules/profile/domain/test_published.py`

**Interfaces:**
- Consumes: private `_wrote(flow)` and `_fresh(flow)` of `published.py` (lines 33-38).
- Produces: `Profile.flow_documents -> dict[str, dict[str, object]]`, every flow that wrote a key, by name, in file order, each `{"name": <name>, …keys written}` with new `steps`/`remove` lists; a new dict on every read; `{}` when none wrote a key.

- [ ] **Step 1: Write the failing tests**

Append to `tests/modules/profile/domain/test_published.py`:

```python
TASK_FLOW = {"name": "task", "steps": ["plan"]}
FAST_FLOW = {"name": "fast", "remove": ["spec"], "verify": False}


@pytest.mark.parametrize("flows, documents", [
    pytest.param((), {}, id="no flow"),
    pytest.param((("task", {"name": "task"}),), {}, id="task wrote no key"),
    pytest.param((("task", TASK_FLOW), ("quick", {"name": "quick"}), ("fast", FAST_FLOW)),
                 {"task": TASK_FLOW, "fast": FAST_FLOW}, id="task and fast wrote keys, quick did not"),
])
def test_flow_documents_are_the_flows_that_wrote_a_key(flows, documents):
    shown = _profile(flows=flows).flow_documents

    assert (shown, list(shown)) == (documents, list(documents))


def test_flow_documents_are_fresh_and_task_edits_is_the_flow_task():
    steps = ["plan"]
    remove = ["spec"]
    profile = _profile(flows=(("task", {"name": "task", "steps": steps}), ("fast", {"name": "fast", "remove": remove})))
    first = profile.flow_documents
    first["task"]["steps"].append("x")
    first["fast"]["remove"].append("y")
    first["fast"]["verify"] = False
    first.pop("task")

    assert (profile.flow_documents, steps, remove) == (
        {"task": {"name": "task", "steps": ["plan"]}, "fast": {"name": "fast", "remove": ["spec"]}}, ["plan"], ["spec"],
    )
    assert profile.flow_documents is not profile.flow_documents


@pytest.mark.parametrize("flows", [
    pytest.param((), id="no flow"),
    pytest.param((("task", {"name": "task"}),), id="task wrote no key"),
    pytest.param((("fast", FAST_FLOW),), id="only fast"),
    pytest.param((("task", TASK_FLOW), ("quick", {"name": "quick"}), ("fast", FAST_FLOW)), id="task and fast"),
])
def test_task_edits_is_the_flow_task_of_flow_documents(flows):
    profile = _profile(flows=flows)

    assert profile.task_edits == profile.flow_documents.get("task")
```

- [ ] **Step 2: Run the tests to verify they fail**

Run: `export TMPDIR=/home/mtts/.cache/ur-tmp; timeout 300 uv run pytest -q tests/modules/profile/domain/test_published.py -k "flow_documents"`
Expected: FAIL with `AttributeError: 'Profile' object has no attribute 'flow_documents'`.

- [ ] **Step 3: Implement the property**

In `unlit/modules/profile/domain/published.py`, after the `task_edits` property (after line 84) and before `as_document`, add:

```python
    @property
    def flow_documents(self) -> dict[str, dict[str, object]]:
        """Every flow that wrote a key, by its name, in the order of `flows`, each the document `task_edits` gives for
        the flow `task`: `{"name": <name>}` followed by the keys the file wrote, with new `steps` and `remove` lists.
        A new dict on every read; empty when no flow wrote a key."""
        return {name: _fresh(flow) for name, flow in self.flows if _wrote(flow)}
```

`task_edits` and `as_document` are not changed.

- [ ] **Step 4: Run the tests to verify they pass**

Run: `export TMPDIR=/home/mtts/.cache/ur-tmp; timeout 300 uv run pytest -q tests/modules/profile/domain/test_published.py`
Expected: PASS (all, the existing ones included).

- [ ] **Step 5: Stage (the card is one commit, made in Task 5)**

```bash
git add unlit/modules/profile/domain/published.py tests/modules/profile/domain/test_published.py
```

---

### Task 2: The run's settings choose the flow

**Files:**
- Modify: `unlit/modules/runs/domain/settings.py:22-56`
- Modify: `unlit/modules/runs/domain/errors.py` (add `UnknownFlowError` after `InvalidWorkflowError`, line 166)
- Modify: `unlit/modules/runs/adapters/profile_run_settings.py:25-49`
- Modify: `unlit/modules/runs/application/logic/new_run_settings.py:1-59`
- Modify: `unlit/modules/runs/application/services/run_settings_service.py:16-26` (docstring)
- Test: `tests/modules/runs/adapters/test_profile_run_settings.py`
- Test: `tests/modules/runs/application/logic/test_new_run_settings.py`

**Interfaces:**
- Consumes: `Profile.flow_documents` (Task 1).
- Produces:
  - `ProfileValues.flows: Mapping[str, Mapping[str, object]] | None = None` (after `task_edits`).
  - `SettingFlags.workflow: str | None = None` (after `max_limit_wait_hours`).
  - `UnknownFlowError(ValueError)` in `unlit.modules.runs.domain.errors`: `UnknownFlowError(name: str, names: Sequence[str])`, attributes `name: str`, `names: tuple[str, ...]`; `str(error) == f"{name!r} names no flow of the profile; it has: {', '.join(names) or 'none'}"`.
  - `new_run_settings(flags, profile)` chooses `task_edits` first: no `flags.workflow` → `profile.task_edits` as a `dict`; a key of `profile.flows` → `dict(profile.flows[name])`; `"task"` otherwise → `None`; any other → `UnknownFlowError(name, tuple(sorted(profile.flows or {})))`.

- [ ] **Step 1: Write the failing adapter test**

Append to `tests/modules/runs/adapters/test_profile_run_settings.py`:

```python
FAST_EDITS = {"name": "fast", "remove": ["spec"]}


@pytest.mark.parametrize("flows, reported", [
    pytest.param((("task", TASK_EDITS), ("fast", FAST_EDITS), ("quick", {"name": "quick"})),
                 {"task": TASK_EDITS, "fast": FAST_EDITS}, id="the-flows-that-wrote-a-key"),
    pytest.param((("fast", FAST_EDITS), ("task", TASK_EDITS)), {"fast": FAST_EDITS, "task": TASK_EDITS},
                 id="in-file-order"),
    pytest.param((), None, id="no-flow"),
    pytest.param((("quick", {"name": "quick"}),), None, id="only-a-flow-that-wrote-no-key"),
])
def test_the_flows_that_wrote_a_key_are_reported_by_name(flows, reported):
    values = ProfileRunSettings(StubProfile(Checked(replace(FULL, flows=flows), found=True))).profile_values(REPO)

    assert (values.flows, list(values.flows or ())) == (reported, list(reported or ()))
```

- [ ] **Step 2: Write the failing rule tests**

In `tests/modules/runs/application/logic/test_new_run_settings.py`, change the import line

```python
from unlit.modules.runs.domain.settings import ProfileValues, RecordedSettings, SettingFlags
```

to

```python
from unlit.modules.runs.domain.errors import UnknownFlowError
from unlit.modules.runs.domain.settings import ProfileValues, RecordedSettings, SettingFlags
```

and append:

```python
TASK_FLOW = {"name": "task", "remove": ["validate_plan"]}
FAST_FLOW = {"name": "fast", "remove": ["spec"], "verify": False}
FLOWED = ProfileValues(task_edits=TASK_FLOW, flows={"task": TASK_FLOW, "fast": FAST_FLOW})
"""A profile whose flows `task` and `fast` both wrote a key."""

FAST_ONLY = ProfileValues(flows={"fast": FAST_FLOW})
"""A profile whose only flow that wrote a key is `fast`."""


@pytest.mark.parametrize("workflow, profile, edits", [
    pytest.param(None, FLOWED, TASK_FLOW, id="no-flag-is-the-profile-task-edits"),
    pytest.param(None, FAST_ONLY, None, id="no-flag-and-no-task-flow"),
    pytest.param("fast", FLOWED, FAST_FLOW, id="named"),
    pytest.param("fast", FAST_ONLY, FAST_FLOW, id="named-without-a-task-flow"),
    pytest.param("task", FLOWED, TASK_FLOW, id="task-written"),
    pytest.param("task", FAST_ONLY, None, id="task-not-written-is-the-bundled-task"),
    pytest.param("task", ProfileValues(), None, id="task-with-a-silent-profile"),
])
def test_the_named_flow_is_the_task_edits(workflow, profile, edits):
    assert new_run_settings(SettingFlags(workflow=workflow), profile).task_edits == edits


def test_the_named_flow_is_recorded_as_a_new_dict():
    flow = MappingProxyType({"name": "fast", "remove": ["spec"]})

    edits = new_run_settings(SettingFlags(workflow="fast"), ProfileValues(flows={"fast": flow})).task_edits

    assert (edits, type(edits)) == ({"name": "fast", "remove": ["spec"]}, dict)


@pytest.mark.parametrize("name, profile, names, message", [
    pytest.param("quick", FLOWED, ("fast", "task"), "'quick' names no flow of the profile; it has: fast, task",
                 id="sorted-names"),
    pytest.param("quick", ProfileValues(), (), "'quick' names no flow of the profile; it has: none", id="no-flows"),
    pytest.param("", FLOWED, ("fast", "task"), "'' names no flow of the profile; it has: fast, task", id="empty-name"),
])
def test_an_unknown_flow_raises_with_the_names_sorted(name, profile, names, message):
    with pytest.raises(UnknownFlowError) as caught:
        new_run_settings(SettingFlags(workflow=name), profile)

    assert (caught.value.name, caught.value.names, str(caught.value), isinstance(caught.value, ValueError)) == (
        name, names, message, True,
    )


def test_the_flow_is_chosen_before_a_settings_rule():
    with pytest.raises(UnknownFlowError):
        new_run_settings(SettingFlags(max_concurrent=0, workflow="quick"), FLOWED)
```

- [ ] **Step 3: Run the tests to verify they fail**

Run: `export TMPDIR=/home/mtts/.cache/ur-tmp; timeout 300 uv run pytest -q tests/modules/runs/adapters/test_profile_run_settings.py tests/modules/runs/application/logic/test_new_run_settings.py`
Expected: collection ERROR in `test_new_run_settings.py` (`ImportError: cannot import name 'UnknownFlowError'`) and FAIL in the adapter test (`AttributeError: 'ProfileValues' object has no attribute 'flows'`).

- [ ] **Step 4: Add `UnknownFlowError`**

In `unlit/modules/runs/domain/errors.py`, after the `InvalidWorkflowError` class (after line 165), add:

```python
class UnknownFlowError(ValueError):
    """A run asked for a flow its profile does not hold; nothing was written.

    `name` is the flow asked for and `names` the flows the profile holds, kept as given (`names` as a tuple). The
    message is `<name!r> names no flow of the profile; it has: ` followed by `names` joined by `, `, or `none` when
    there are none.
    """

    def __init__(self, name: str, names: Sequence[str]) -> None:
        self.name = name
        self.names = tuple(names)
        super().__init__(f"{name!r} names no flow of the profile; it has: {', '.join(self.names) or 'none'}")
```

(`Sequence` is already imported at the top of `errors.py`.)

- [ ] **Step 5: Add the two fields**

In `unlit/modules/runs/domain/settings.py`, replace the `ProfileValues` class (lines 22-40) with:

```python
@dataclass(frozen=True)
class ProfileValues:
    """What a repository's profile sets for a run; a field is `None` when the profile is silent about it.

    `harness_timeout` and `harness_timeouts` are in seconds; `harness_timeouts` is keyed by phase name. `check` is the
    profile's checker, `None` when the profile names no checker command. `task_edits` is the document of the
    profile's flow `task`, `None` when the profile declares none. `flows` is every flow of the profile that wrote a
    key, its document by its name; `None` when none did.
    """

    base_branch: str | None = None
    max_concurrent: int | None = None
    isolation: IsolationRequest | None = None
    verify: tuple[str, ...] | None = None
    harness_timeout: float | None = None
    harness_timeouts: Mapping[str, float] | None = None
    specs_dir: str | None = None
    plans_dir: str | None = None
    check: CheckConfig | None = None
    task_edits: Mapping[str, object] | None = None
    flows: Mapping[str, Mapping[str, object]] | None = None
```

and replace the `SettingFlags` class (lines 43-56) with:

```python
@dataclass(frozen=True)
class SettingFlags:
    """What the caller's flags set for a run; a field is `None` when its flag was not given.

    `harness_timeout` and `harness_timeouts` are in seconds; `harness_timeouts` is keyed by phase name. `workflow` is
    the name `--workflow` gave.
    """

    base_branch: str | None = None
    max_concurrent: int | None = None
    isolation: IsolationRequest | None = None
    verify: tuple[str, ...] | None = None
    harness_timeout: float | None = None
    harness_timeouts: Mapping[str, float] | None = None
    max_limit_wait_hours: float | None = None
    workflow: str | None = None
```

- [ ] **Step 6: Report the flows from the adapter**

In `unlit/modules/runs/adapters/profile_run_settings.py`, in `_values` (lines 25-37), after `task_edits=profile.task_edits,` add the line:

```python
        flows=profile.flow_documents or None,
```

and replace the class docstring (lines 41-49) with:

```python
    """A repository's profile, read by the `profile` module from `unlit.toml` at the repository's root.

    A found profile reports every value the `profile` module answers for it, its own defaults included; an empty
    `verify.commands` and an empty `harness.timeouts` are reported as silent (`None`), and an empty `check.commands`
    as no checker (`None`), whatever `check.max_fixes` and `check.protected` say. Timeouts are reported as float
    seconds. The task edits are the document of the profile's flow `task` as the `profile` module answers it, `None`
    when the profile has no flow `task` or it wrote no key; the flows are every flow that wrote a key, its document by
    its name in the file's order, `None` when none did. A repository with no `unlit.toml` reports nothing
    (`ProfileValues()`).
    """
```

- [ ] **Step 7: Choose the flow in `new_run_settings`**

Replace the whole of `unlit/modules/runs/application/logic/new_run_settings.py` from line 1 through the end of `new_run_settings` with:

```python
from collections.abc import Mapping

from unlit.modules.runs.application.logic.harness_override import HarnessOverride
from unlit.modules.runs.domain.errors import UnknownFlowError
from unlit.modules.runs.domain.settings import (
    DEFAULT_ISOLATION,
    DEFAULT_MAX_CONCURRENT,
    DEFAULT_MAX_LIMIT_WAIT_HOURS,
    DEFAULT_PLANS_DIR,
    DEFAULT_SPECS_DIR,
    ProfileValues,
    RecordedSettings,
    SettingFlags,
)


def first_given[T](*values: T | None) -> T | None:
    """The first of `values` that is not `None`, or `None` when every one is."""
    return next((value for value in values if value is not None), None)


def given_suite(verify: tuple[str, ...] | None) -> tuple[str, ...] | None:
    """`verify` when it names at least one command; `None` when it is `None` or empty, which both mean not given."""
    return verify or None


def given_timeouts(seconds: float | None, per_phase: Mapping[str, float] | None) -> HarnessOverride | None:
    """The harness timeouts as one pair, `(seconds, a copy of per_phase)`, when `seconds` is not `None` or `per_phase`
    is non-empty; `None` when neither is given. A missing `per_phase` is an empty map in the pair."""
    if seconds is None and not per_phase:
        return None
    return seconds, dict(per_phase or {})


def _chosen_flow(name: str | None, profile: ProfileValues) -> dict[str, object] | None:
    if name is None:
        return None if profile.task_edits is None else dict(profile.task_edits)
    flows = profile.flows or {}
    if name in flows:
        return dict(flows[name])
    if name == "task":
        return None
    raise UnknownFlowError(name, tuple(sorted(flows)))


def new_run_settings(flags: SettingFlags, profile: ProfileValues) -> RecordedSettings:
    """The settings a new run starts with: for each value the flag when given, else the profile's when it sets it,
    else the built-in default.

    `None` is not given, an empty `verify` is not given, and the two harness timeouts are one pair, given when either
    half is and taken whole from one source, never merged. The docs folders and the checker have no flag; the limit
    wait has no profile key. The task edits are chosen first, before any other value: with no `flags.workflow` the
    profile's `task_edits`; with a name `profile.flows` holds, that flow's document; with `"task"` otherwise, `None`
    (the bundled `task`); any other name raises `UnknownFlowError` with the names `profile.flows` holds, sorted. The
    per-phase map and the task edits are copied, the edits as a `dict`. Raises `ValueError` when a chosen value breaks
    a `RecordedSettings` rule.
    """
    task_edits = _chosen_flow(flags.workflow, profile)
    seconds, per_phase = first_given(
        given_timeouts(flags.harness_timeout, flags.harness_timeouts),
        given_timeouts(profile.harness_timeout, profile.harness_timeouts),
    ) or (None, {})
    return RecordedSettings(
        base_branch=first_given(flags.base_branch, profile.base_branch),
        max_concurrent=first_given(flags.max_concurrent, profile.max_concurrent, DEFAULT_MAX_CONCURRENT),
        isolation=first_given(flags.isolation, profile.isolation, DEFAULT_ISOLATION),
        verify=first_given(given_suite(flags.verify), given_suite(profile.verify), ()),
        harness_timeout=seconds,
        harness_timeouts=dict(per_phase),
        specs_dir=first_given(profile.specs_dir, DEFAULT_SPECS_DIR),
        plans_dir=first_given(profile.plans_dir, DEFAULT_PLANS_DIR),
        max_limit_wait_hours=first_given(flags.max_limit_wait_hours, DEFAULT_MAX_LIMIT_WAIT_HOURS),
        check=profile.check,
        task_edits=task_edits,
    )
```

- [ ] **Step 8: Update the `resolve` docstring**

In `unlit/modules/runs/application/services/run_settings_service.py`, replace the `resolve` docstring with:

```python
        """The settings of a new run in the repository at `repo_dir`, an absolute path: each value the flag's when
        given, else the profile's when it sets it, else the built-in default.

        The profile is read exactly once, even when every flag is given. `InvalidProfileError` and
        `UnreadableProfileError` from the read propagate unchanged; after the read, a `flags.workflow` the profile does
        not hold raises `UnknownFlowError`, and then a flag that breaks a `RecordedSettings` rule raises `ValueError`.
        A relative `repo_dir` raises `ValueError` and reads nothing.
        """
```

- [ ] **Step 9: Run the tests to verify they pass**

Run: `export TMPDIR=/home/mtts/.cache/ur-tmp; timeout 600 uv run pytest -q tests/modules/runs/adapters/test_profile_run_settings.py tests/modules/runs/application/logic/test_new_run_settings.py tests/modules/runs/application/services/test_run_settings_service.py tests/modules/runs/application/services/test_run_flags_service.py`
Expected: PASS, every existing test included (the `FULL`, `SILENT` and not-found pins still equal: those profiles have no flow, so `flows` stays `None`).

- [ ] **Step 10: Stage**

```bash
git add unlit/modules/runs/domain/settings.py unlit/modules/runs/domain/errors.py \
        unlit/modules/runs/adapters/profile_run_settings.py unlit/modules/runs/application/logic/new_run_settings.py \
        unlit/modules/runs/application/services/run_settings_service.py \
        tests/modules/runs/adapters/test_profile_run_settings.py tests/modules/runs/application/logic/test_new_run_settings.py
```

---

### Task 3: Relaunch commands carry the run's flow

**Files:**
- Modify: `unlit/modules/runs/application/logic/relaunch_command.py:15-32`
- Modify: `unlit/modules/runs/application/logic/card_outcome_comment.py:8-57`
- Modify: `unlit/modules/runs/application/logic/comments.py:249-301` (`compose_run_end`)
- Modify: `unlit/modules/runs/application/logic/resume_selection.py:1,28`
- Modify: `unlit/modules/runs/application/services/card_run_service.py:152-156`
- Modify: `unlit/modules/runs/application/services/task_resume_service.py:16,127,159-162`
- Modify: `unlit/modules/runs/application/services/milestone_engine_service.py:21,286-289,308-312`
- Test: `tests/modules/runs/application/logic/test_relaunch_command.py`, `test_card_outcome_comment.py`, `test_comments.py`, `test_resume_selection.py` (all in `tests/modules/runs/application/logic/`)
- Test: `tests/modules/runs/application/services/test_card_run_service.py`, `test_task_resume_service.py`, `test_milestone_engine_service.py`

**Interfaces:**
- Consumes: `RunConfig.task_edits: dict[str, Any] | None` (landed).
- Produces (all in `unlit.modules.runs.application.logic.relaunch_command` unless named):
  - `flow_name(task_edits: Mapping[str, object] | None) -> str | None` — the document's `name` when a `str`, else `None`.
  - `with_run_flags(command: str, branch_prefix: str | None, base_branch: str | None, workflow: str | None = None) -> str`
  - `relaunch_with_a_suite(card_id, branch_prefix, base_branch, workflow: str | None = None) -> str`
  - `no_suite_advice(card_id, branch_prefix, base_branch, workflow: str | None = None) -> str`
  - `card_outcome_comment(..., workflow: str | None = None)` (`card_outcome_comment.py`)
  - `compose_run_end(..., workflow: str | None = None)` (`comments.py`)
  - Task 4 imports `flow_name` into `run_flags_service.py`.

- [ ] **Step 1: Write the failing composer tests**

In `tests/modules/runs/application/logic/test_relaunch_command.py`, replace the import line

```python
from unlit.modules.runs.application.logic.relaunch_command import relaunch_command, with_run_flags
```

with

```python
from unlit.modules.runs.application.logic.relaunch_command import (
    flow_name,
    no_suite_advice,
    relaunch_command,
    relaunch_with_a_suite,
    with_run_flags,
)
```

and append (the existing `test_with_run_flags` rows stay as they are, calling with three arguments; test 11's rows live in their own function):

```python
@pytest.mark.parametrize("workflow, command", [
    pytest.param("fast", "unlit run --card c1 --branch-prefix m9 --base-branch main --workflow fast", id="a-named-flow"),
    pytest.param("task", "unlit run --card c1 --branch-prefix m9 --base-branch main", id="task-is-no-flag"),
    pytest.param(None, "unlit run --card c1 --branch-prefix m9 --base-branch main", id="no-flow-is-no-flag"),
    pytest.param("a b", "unlit run --card c1 --branch-prefix m9 --base-branch main --workflow 'a b'",
                 id="a-name-the-shell-would-split"),
])
def test_with_run_flags_names_the_workflow(workflow, command):
    assert with_run_flags("unlit run --card c1", "m9", "main", workflow) == command


@pytest.mark.parametrize("task_edits, name", [
    pytest.param(None, None, id="no-document"),
    pytest.param({"name": "fast"}, "fast", id="named"),
    pytest.param({}, None, id="no-name"),
    pytest.param({"name": 3}, None, id="a-name-that-is-not-text"),
])
def test_flow_name(task_edits, name):
    assert flow_name(task_edits) == name


def test_the_suite_relaunch_names_the_workflow_before_the_verify():
    assert (relaunch_with_a_suite("c1", "m9", "main", "fast"), no_suite_advice("c1", "m9", "main", "fast")) == (
        "unlit run --card c1 --branch-prefix m9 --base-branch main --workflow fast --verify <command>",
        "it has no verification suite, and a resume cannot add one to the walk it continues: start it again with"
        " `unlit run --card c1 --branch-prefix m9 --base-branch main --workflow fast --verify <command>`",
    )
```

Append to `tests/modules/runs/application/logic/test_card_outcome_comment.py`:

```python
@pytest.mark.parametrize("drive, stop, gated, line", [
    pytest.param(STOPPED, requested("cancel"), True,
                 "relaunch: `unlit run --card c1 --branch-prefix m9 --base-branch main --workflow fast`", id="canceled"),
    pytest.param(SubtaskDrive("escalated", "explore", "no suite"), StopSignal(), False,
                 "next: `unlit run --card c1 --branch-prefix m9 --base-branch main --workflow fast --verify <command>`",
                 id="escalated-with-no-suite"),
])
def test_a_card_of_a_named_flow_relaunches_the_same_flow(drive, stop, gated, line):
    comment = card_outcome_comment(
        run_id=RUN, card=CARD, drive=drive, stop=stop, branch=BRANCH, token=TOKEN, branch_prefix="m9",
        base_branch="main", gated=gated, workflow="fast",
    )

    assert line in comment.body.splitlines()
```

Append to `tests/modules/runs/application/logic/test_comments.py`:

```python
def test_a_run_of_a_named_flow_ends_naming_the_same_flow():
    comment = compose_run_end(
        run_id=RUN, milestone_id=MILESTONE, token=TOKEN, payload={"canceled": True}, story_id="story-1",
        branch_prefix="m9", workflow="fast",
    )

    assert "next: `unlit run --story story-1 --branch-prefix m9 --workflow fast`" in comment.body.split("\n")
```

Append to `tests/modules/runs/application/logic/test_resume_selection.py`:

```python
FAST_ADVICE = (
    "; it has no verification suite, and a resume cannot add one to the walk it continues: start it again with"
    " `unlit run --card card-1 --branch-prefix m1 --base-branch main --workflow fast --verify <command>`"
)


def test_the_advice_for_a_run_of_a_named_flow_relaunches_the_same_flow():
    run = a_run(
        [a_story_run("story-1", [a_subtask_run("card-1", "escalated")])],
        config=RunConfig(task_edits={"name": "fast", "remove": ["spec"]}),
    )

    with pytest.raises(NotResumableError) as caught:
        select_resumable(run)

    assert str(caught.value) == NOTHING.format(found="card-1=escalated") + FAST_ADVICE
```

- [ ] **Step 2: Write the failing service tests**

In `tests/modules/runs/application/services/test_card_run_service.py`, after the `EDITS = …` line (line 57), add:

```python
FAST = {"name": "fast", "remove": ["validate_plan"]}
```

and append at the end of the file:

```python
@pytest.mark.parametrize("task_edits, relaunch", [
    pytest.param(FAST, f"unlit run --card {SUBTASK} --branch-prefix {PREFIX} --base-branch main --workflow fast",
                 id="a-named-flow"),
    pytest.param(EDITS, f"unlit run --card {SUBTASK} --branch-prefix {PREFIX} --base-branch main", id="the-flow-task"),
    pytest.param(None, f"unlit run --card {SUBTASK} --branch-prefix {PREFIX} --base-branch main", id="no-flow"),
])
def test_a_canceled_card_run_relaunches_its_own_flow(task_edits, relaunch):
    rig = a_rig(stopped_when_requested, controls=("cancel",))

    rig.run(task_edits=task_edits)

    assert rig.posts() == [post(compose_canceled(
        run_id=RUN_ID, card_id=SUBTASK, before_phase="review", branch=rig.branch(), relaunch=relaunch,
    ))]
```

In `tests/modules/runs/application/services/test_task_resume_service.py`, after the `ORDER = frozenset({…})` block (after line 85), add:

```python
FAST = {"name": "fast", "remove": ["validate_plan"]}
```

and append at the end of the file:

```python
@pytest.mark.parametrize("task_edits, digest, relaunch", [
    pytest.param(FAST, edited_task_digest(None, FAST),
                 f"unlit run --card {A1} --branch-prefix {PREFIX} --base-branch main --workflow fast", id="a-named-flow"),
    pytest.param(None, TASK_DIGEST, f"unlit run --card {A1} --branch-prefix {PREFIX} --base-branch main", id="no-flow"),
])
def test_a_canceled_resume_relaunches_its_own_flow(task_edits, digest, relaunch):
    rig = a_resume_rig([a_task_checkpoint(digest=digest)], drive=canceled_mid_walk)

    resume(rig, a_recorded_task_run(config=RunConfig(task_edits=task_edits)))

    assert rig.posts() == [post(compose_canceled(
        run_id=TASK_RUN_ID, card_id=A1, before_phase="implement", branch=A1_BRANCH, relaunch=relaunch,
    ))]


def test_an_escalated_card_of_a_named_flow_with_no_suite_is_refused_with_its_own_flow():
    turn = replace(keeping([], False), digest=edited_task_digest(None, FAST))
    ended = replace(ENDED, digest=edited_task_digest(None, FAST))
    rig = a_resume_rig((turn, ended))
    run = a_recorded_task_run(
        [an_in_flight_subtask("escalated")], status="escalated",
        config=RunConfig(verify=["uv run pytest"], task_edits=FAST),
    )

    with pytest.raises(NotResumableError) as caught:
        resume(rig, run, commands=("uv run pytest",))

    assert (
        f"`unlit run --card {A1} --branch-prefix {PREFIX} --base-branch main --workflow fast --verify <command>`"
        in str(caught.value), rig.driven(),
    ) == (True, [])
```

Before writing that second test, open `tests/modules/runs/builders.py` and confirm `RunCheckpoint` (`a_checkpoint`'s return) is a dataclass with a `digest` field (`replace` is already used on `TURN` in this file at `keeping`, so it is). If the field is named differently, use that name in both `replace` calls.

In `tests/modules/runs/application/services/test_milestone_engine_service.py`, change the line

```python
from unlit.modules.runs.application.logic.comments import compose_canceled, compose_done, compose_escalated
```

to

```python
from unlit.modules.runs.application.logic.comments import (
    compose_canceled,
    compose_done,
    compose_escalated,
    compose_run_end,
)
```

and append at the end of the file:

```python
FAST = {"name": "fast", "remove": ["validate_plan"]}


@pytest.mark.parametrize("task_edits, workflow, flag", [
    pytest.param(FAST, "fast", " --workflow fast", id="a-named-flow"),
    pytest.param({"name": "task", "remove": ["validate_plan"]}, None, "", id="the-flow-task"),
    pytest.param(None, None, "", id="no-flow"),
])
def test_a_canceled_story_run_relaunches_its_own_flow(task_edits, workflow, flag):
    rig = a_rig()
    rig.driver.drives[A1] = requesting("cancel", STOPPED_AT_IMPLEMENT)

    rig.run_engine(rig.preflight(task_edits=task_edits))

    assert rig.posts() == [
        post(compose_canceled(
            run_id=RUN_ID, card_id=A1, before_phase="implement", branch=A1_BRANCH, relaunch=f"{RELAUNCH}{flag}",
        )),
        post(compose_run_end(
            run_id=RUN_ID, milestone_id=MILESTONE, token=TOKEN, payload={**CANCELED, "total": 2}, story_id=A,
            branch_prefix=PREFIX, base_branch="main", workflow=workflow,
        )),
    ]
```

- [ ] **Step 3: Run the tests to verify they fail**

Run:
```bash
export TMPDIR=/home/mtts/.cache/ur-tmp
timeout 900 uv run pytest -q tests/modules/runs/application/logic/test_relaunch_command.py \
  tests/modules/runs/application/logic/test_card_outcome_comment.py tests/modules/runs/application/logic/test_comments.py \
  tests/modules/runs/application/logic/test_resume_selection.py \
  tests/modules/runs/application/services/test_card_run_service.py \
  tests/modules/runs/application/services/test_task_resume_service.py \
  tests/modules/runs/application/services/test_milestone_engine_service.py
```
Expected: collection ERROR in `test_relaunch_command.py` (`ImportError: cannot import name 'flow_name'`); in the other files the new tests FAIL (`TypeError: … unexpected keyword argument 'workflow'`, or a posted relaunch without `--workflow fast`); the `the-flow-task` and `no-flow` rows of the service tests PASS (pins).

- [ ] **Step 4: Implement `flow_name` and the composers**

In `unlit/modules/runs/application/logic/relaunch_command.py`, replace the imports and lines 15-32 so the file reads:

```python
import shlex
from collections.abc import Mapping

from unlit.modules.runs.domain.models import Run
from unlit.modules.runs.domain.resume import CARD_WORKFLOW


def relaunch_command(run: Run) -> str:
    """The command that starts new work in place of `run`: `unlit run --card` for a `task` run, `unlit run --story`
    for a run whose settings name a story, `unlit run --milestone` for any other."""
    if run.workflow == CARD_WORKFLOW:
        return "unlit run --card"
    return "unlit run --milestone" if run.config.story_id is None else "unlit run --story"


def flow_name(task_edits: Mapping[str, object] | None) -> str | None:
    """The name of the flow whose document is `task_edits`: its `name` when that is a `str`, else `None`; `None` for
    no document."""
    if task_edits is None:
        return None
    name = task_edits.get("name")
    return name if isinstance(name, str) else None


def with_run_flags(
    command: str, branch_prefix: str | None, base_branch: str | None, workflow: str | None = None,
) -> str:
    """`command` followed by `--branch-prefix`, `--base-branch` and `--workflow` with the values given, in that order,
    shell-quoted; a flag with no value is left out, and so is `--workflow` for the flow `task`."""
    flags = (
        ("--branch-prefix", branch_prefix),
        ("--base-branch", base_branch),
        ("--workflow", None if workflow == "task" else workflow),
    )
    return " ".join([command, *(f"{flag} {shlex.quote(value)}" for flag, value in flags if value)])


def relaunch_with_a_suite(
    card_id: str, branch_prefix: str | None, base_branch: str | None, workflow: str | None = None,
) -> str:
    """The `unlit run --card` of `card_id` with its run flags and a `--verify <command>` for the reader to fill in."""
    return f"{with_run_flags(f'unlit run --card {card_id}', branch_prefix, base_branch, workflow)} --verify <command>"


def no_suite_advice(card_id: str, branch_prefix: str | None, base_branch: str | None, workflow: str | None = None) -> str:
    """What to do about an escalated card whose walk has no verification suite."""
    return (
        "it has no verification suite, and a resume cannot add one to the walk it continues: start it again with"
        f" `{relaunch_with_a_suite(card_id, branch_prefix, base_branch, workflow)}`"
    )
```

- [ ] **Step 5: `card_outcome_comment` takes the flow**

In `unlit/modules/runs/application/logic/card_outcome_comment.py`, add the parameter `workflow: str | None = None,` after `gated: bool = True,` (line 24), replace the docstring with:

```python
    """The one comment a card run leaves on `card`, chosen by `drive.status` first.

    `done`: the done comment from `drive.results` on `branch`, naming `drive.resumed_at` when set. `escalated`: the
    escalation comment keyed by the lease `token`, its phase `drive.failed_phase` (`""` when `None`), its detail and
    the agent's reason; at `explore` when not `gated` (the walk has neither suite nor opt-out), its next command is the
    card's `relaunch_with_a_suite` instead of a resume. `stopped` under a cancel request on `stop`: the cancel comment
    naming the phase it stopped before, `branch` and the relaunch `unlit run --card <card id>` followed by
    `--branch-prefix`, `--base-branch` and `--workflow` as given (`with_run_flags`). `stopped` otherwise: `None`.
    """
```

and change line 47 to

```python
            following=relaunch_with_a_suite(card.id, branch_prefix, base_branch, workflow) if suiteless else None,
```

and line 55 to

```python
            relaunch=with_run_flags(f"unlit run --card {card.id}", branch_prefix, base_branch, workflow),
```

- [ ] **Step 6: `compose_run_end` takes the flow**

In `unlit/modules/runs/application/logic/comments.py`, in `compose_run_end`, add `workflow: str | None = None,` after `base_branch: str | None = None,` (line 257); in its docstring replace

```
    of a story run: its relaunch is `unlit run --story`, any other run's `unlit run --milestone`, each followed by
    `--branch-prefix` and `--base-branch` as given.
```

with

```
    of a story run: its relaunch is `unlit run --story`, any other run's `unlit run --milestone`, each followed by
    `--branch-prefix`, `--base-branch` and `--workflow` as given (`with_run_flags`).
```

and replace

```python
        relaunch=with_run_flags(
            f"unlit run --milestone {milestone_id}" if story_id is None else f"unlit run --story {story_id}",
            branch_prefix, base_branch,
        ),
```

with

```python
        relaunch=with_run_flags(
            f"unlit run --milestone {milestone_id}" if story_id is None else f"unlit run --story {story_id}",
            branch_prefix, base_branch, workflow,
        ),
```

- [ ] **Step 7: Every caller passes the run's flow**

`unlit/modules/runs/application/logic/resume_selection.py`: change line 1 to

```python
from unlit.modules.runs.application.logic.relaunch_command import flow_name, no_suite_advice
```

and line 28 to

```python
            f"; {no_suite_advice(subtask.card_id, run.branch_prefix, subtask.base_branch, flow_name(run.config.task_edits))}"
```

If that line exceeds the ruff line length, write the generator as:

```python
        advice = next((
            f"; {no_suite_advice(subtask.card_id, run.branch_prefix, subtask.base_branch, workflow)}"
            for story in run.stories for subtask in story.subtasks if subtask.status == "escalated"
        ), "")
```

with `workflow = flow_name(run.config.task_edits)` assigned on the line before `advice = …`.

`unlit/modules/runs/application/services/card_run_service.py`: add `flow_name` to the import of `relaunch_command` if the module imports from it; otherwise add

```python
from unlit.modules.runs.application.logic.relaunch_command import flow_name
```

in the sorted import block, and replace lines 152-156 with

```python
        comment = card_outcome_comment(
            run_id=pre.run_id, card=pre.card, drive=drive, stop=stop, branch=pre.branch, token=token,
            branch_prefix=pre.run_record.branch_prefix, base_branch=pre.base_branch,
            gated=bool(commands) or allow_no_verification, workflow=flow_name(pre.run_record.config.task_edits),
        )
```

`unlit/modules/runs/application/services/task_resume_service.py`: change line 16 to

```python
from unlit.modules.runs.application.logic.relaunch_command import flow_name, no_suite_advice
```

line 127 to

```python
                advice = no_suite_advice(
                    subtask.card_id, run.branch_prefix, subtask.base_branch, flow_name(run.config.task_edits),
                )
```

and the `card_outcome_comment(` call (lines 159-162) to

```python
            comment = card_outcome_comment(
                run_id=run.id, card=card, drive=drive, stop=stop, branch=subtask.branch, token=token,
                branch_prefix=run.branch_prefix, base_branch=subtask.base_branch, gated=not ungated,
                workflow=flow_name(run.config.task_edits),
            )
```

`unlit/modules/runs/application/services/milestone_engine_service.py`: change line 21 to

```python
from unlit.modules.runs.application.logic.relaunch_command import flow_name, relaunch_command, with_run_flags
```

in `_comment_cancels` replace

```python
            relaunch=with_run_flags(
                f"{relaunch_command(pre.run_record)} {pre.run_record.config.story_id or pre.milestone_card.id}",
                pre.branch_prefix, pre.base_branch,
            ),
```

with

```python
            relaunch=with_run_flags(
                f"{relaunch_command(pre.run_record)} {pre.run_record.config.story_id or pre.milestone_card.id}",
                pre.branch_prefix, pre.base_branch, flow_name(pre.run_record.config.task_edits),
            ),
```

and in `_run_end` replace

```python
        branch_prefix=pre.branch_prefix, base_branch=pre.base_branch,
    )
```

with

```python
        branch_prefix=pre.branch_prefix, base_branch=pre.base_branch,
        workflow=flow_name(pre.run_record.config.task_edits),
    )
```

`relaunch_command(run)` and every refusal text built on it are not changed (spec section 7).

- [ ] **Step 8: Run the tests to verify they pass**

Run the command of Step 3 again.
Expected: PASS, every existing test included (a run of `task` or of no flow prints today's text).

- [ ] **Step 9: Stage**

```bash
git add unlit/modules/runs/application/logic/relaunch_command.py unlit/modules/runs/application/logic/card_outcome_comment.py \
        unlit/modules/runs/application/logic/comments.py unlit/modules/runs/application/logic/resume_selection.py \
        unlit/modules/runs/application/services/card_run_service.py \
        unlit/modules/runs/application/services/task_resume_service.py \
        unlit/modules/runs/application/services/milestone_engine_service.py \
        tests/modules/runs/application/logic/test_relaunch_command.py \
        tests/modules/runs/application/logic/test_card_outcome_comment.py \
        tests/modules/runs/application/logic/test_comments.py tests/modules/runs/application/logic/test_resume_selection.py \
        tests/modules/runs/application/services/test_card_run_service.py \
        tests/modules/runs/application/services/test_task_resume_service.py \
        tests/modules/runs/application/services/test_milestone_engine_service.py
```

---

### Task 4: `settle` takes `--workflow`

**Files:**
- Modify: `unlit/modules/runs/contract/commands.py:79-103` (`SettleRun`)
- Modify: `unlit/modules/runs/application/services/run_flags_service.py` (imports; `settle`, lines 52-102)
- Modify: `unlit/modules/runs/domain/errors.py:362-372` (`RunFlagError` docstring)
- Modify: `unlit/modules/runs/application/controller.py:266-275` (`settle` docstring only)
- Test: `tests/modules/runs/contract/test_commands.py:137-152`
- Test: `tests/modules/runs/application/services/test_run_flags_service.py`

**Interfaces:**
- Consumes: `SettingFlags.workflow`, `ProfileValues.flows`, `UnknownFlowError` (Task 2); `flow_name` (Task 3).
- Produces: `SettleRun.workflow: str | None = None` (last field). `settle` raises `RunFlagError("'--workflow'", f"names no workflow of {root / 'unlit.toml'}; it has: {names}")` from `UnknownFlowError`; a refused flow's keys are prefixed `workflow.<flow name>`.

- [ ] **Step 1: The field-order turn**

In `tests/modules/runs/contract/test_commands.py`, replace lines 137-152 with:

```python
SETTLE_FIELDS = [
    "repo_dir", "card", "milestone", "story", "board", "branch_prefix", "dry_run", "detach", "max_concurrent",
    "base_branch", "isolation", "verify", "verify_from_env", "verify_json", "harness_timeouts", "max_limit_wait_hours",
    "workflow",
]


def test_the_settle_command_defaults_and_field_order():
    settle = SettleRun(Path("rel/repo"))

    with pytest.raises(dataclasses.FrozenInstanceError):
        settle.card = "c1"

    assert ([each.name for each in dataclasses.fields(SettleRun)], dataclasses.astuple(settle)) == (
        SETTLE_FIELDS,
        (Path("rel/repo"), None, None, None, False, None, False, False, None, None, None, (), False, None, (), None, None),
    )
```

- [ ] **Step 2: Write the failing settle tests**

In `tests/modules/runs/application/services/test_run_flags_service.py`, add `UnknownFlowError` to the `unlit.modules.runs.domain.errors` import (alphabetical, after `RunFlagError`), and append at the end of the file:

```python
TASK_FLOW = {"name": "task", "remove": ["validate_plan"]}
FAST_FLOW = {"name": "fast", "remove": ["spec"]}
FLOWED = ProfileValues(task_edits=TASK_FLOW, flows={"task": TASK_FLOW, "fast": FAST_FLOW})
FAST_ONLY = ProfileValues(flows={"fast": FAST_FLOW})
DIGESTS = {"task": "t", "integrate": "i"}


def digests_asked(rig) -> list[tuple]:
    return [entry for entry in rig.journal if entry[0] == "workflow_digests"]


def test_a_named_flow_is_the_runs_task_edits():
    rig = a_settle_rig(FLOWED)
    rig.steps.digests = DIGESTS

    settled = rig.flags().settle(SettleRun(FOLDER, board=True, workflow="fast"))

    assert (settled.settings.task_edits, digests_asked(rig)) == (FAST_FLOW, [("workflow_digests", None, FAST_FLOW)])


@pytest.mark.parametrize("profile, when, names", [
    pytest.param(FLOWED, SettleRun(FOLDER, board=True, workflow="quick"), "fast, task", id="names-there-are"),
    pytest.param(None, SettleRun(FOLDER, board=True, workflow="quick"), "none", id="silent-profile"),
    pytest.param(FLOWED, SettleRun(FOLDER, board=True, workflow=""), "fast, task", id="empty-name"),
    pytest.param(FLOWED, SettleRun(FOLDER, milestone="m", branch_prefix="p", dry_run=True, workflow="quick"),
                 "fast, task", id="dry-run"),
    pytest.param(FLOWED, SettleRun(FOLDER, card="c1", branch_prefix="p", workflow="quick"), "fast, task", id="card"),
])
def test_an_unknown_workflow_is_refused_with_the_names_there_are(profile, when, names):
    rig = a_settle_rig(profile)
    rig.steps.digests = DIGESTS

    with pytest.raises(RunFlagError) as caught:
        rig.flags().settle(when)

    assert (
        caught.value.option, caught.value.message, type(caught.value.__cause__), rig.profiles.calls,
        rig.isolation.asked, rig.steps.calls, digests_asked(rig),
    ) == (
        "'--workflow'", f"names no workflow of /w/repo/unlit.toml; it has: {names}", UnknownFlowError, [ROOT],
        [], [], [],
    )


def test_a_profile_refusal_wins_over_an_unknown_workflow():
    refusal = InvalidProfileError(ROOT / "unlit.toml", [("run.max_concurrent", "must be at least 1")])

    with pytest.raises(InvalidProfileError) as caught:
        a_settle_rig(refusal).flags().settle(SettleRun(FOLDER, board=True, workflow="quick"))

    assert caught.value is refusal


def test_a_flag_refusal_wins_over_an_unknown_workflow():
    rig = a_settle_rig(FLOWED)

    with pytest.raises(RunFlagError) as caught:
        rig.flags().settle(SettleRun(FOLDER, card="c1", milestone="m", branch_prefix="p", workflow="quick"))

    assert (caught.value.option, rig.profiles.calls) == ("'--card' / '--milestone'", [])


@pytest.mark.parametrize("profile, edits, asked", [
    pytest.param(FLOWED, TASK_FLOW, [("workflow_digests", None, TASK_FLOW)], id="the-flow-task"),
    pytest.param(FAST_ONLY, None, [], id="no-task-flow-asks-nothing"),
])
def test_no_flag_is_the_flow_named_task(profile, edits, asked):
    rig = a_settle_rig(profile)
    rig.steps.digests = DIGESTS

    settled = rig.flags().settle(SettleRun(FOLDER, board=True))

    assert (settled.settings.task_edits, digests_asked(rig)) == (edits, asked)


def test_a_refused_named_flow_is_keyed_by_its_name():
    rig = a_settle_rig(FLOWED)
    rig.steps.digests = InvalidWorkflowError([("steps[0]", "x"), ("", "y")])

    with pytest.raises(InvalidProfileError) as caught:
        rig.flags().settle(SettleRun(FOLDER, board=True, workflow="fast"))

    assert (caught.value.path, caught.value.problems) == (
        ROOT / "unlit.toml", (("workflow.fast.steps[0]", "x"), ("workflow.fast", "y")),
    )


@pytest.mark.parametrize("profile", [
    pytest.param(FLOWED, id="with-a-task-flow"),
    pytest.param(FAST_ONLY, id="without-a-task-flow"),
    pytest.param(None, id="silent-profile"),
])
def test_workflow_task_is_the_run_without_the_flag(profile):
    named = a_settle_rig(profile)
    named.steps.digests = DIGESTS
    plain = a_settle_rig(profile)
    plain.steps.digests = DIGESTS

    with_flag = named.flags().settle(SettleRun(FOLDER, board=True, workflow="task"))
    without = plain.flags().settle(SettleRun(FOLDER, board=True))

    assert (with_flag, digests_asked(named)) == (without, digests_asked(plain))
```

- [ ] **Step 3: Run the tests to verify they fail**

Run: `export TMPDIR=/home/mtts/.cache/ur-tmp; timeout 600 uv run pytest -q tests/modules/runs/contract/test_commands.py tests/modules/runs/application/services/test_run_flags_service.py`
Expected: FAIL — `test_the_settle_command_defaults_and_field_order` (no field `workflow`) and every new test that builds `SettleRun(..., workflow=...)` (`TypeError: SettleRun.__init__() got an unexpected keyword argument 'workflow'`); `test_no_flag_is_the_flow_named_task` PASSES (pin).

- [ ] **Step 4: Add `SettleRun.workflow`**

In `unlit/modules/runs/contract/commands.py`, replace the `SettleRun` docstring and add the field after `max_limit_wait_hours` (line 103):

```python
    """Check `run`'s flags and settle the settings a new run of that target in the repository `repo_dir` (as typed)
    starts with. `None` and empty mean "not given": a setting not given is the profile's, else the built-in default.

    `harness_timeouts` are the `--harness-timeout` values as typed (each `SECONDS` or `PHASE=SECONDS`); with
    `verify_from_env` the suite is the JSON list `verify_json` holds and `verify` must be empty. `verify_json` is not in
    the command's `repr`. `workflow` is the flow `--workflow` named; `None` is the flow `task`.
    """
```

```python
    max_limit_wait_hours: float | None = None
    workflow: str | None = None
```

- [ ] **Step 5: `settle` passes and refuses the name**

In `unlit/modules/runs/application/services/run_flags_service.py`:

Add the import (sorted with the other `application.logic` imports):

```python
from unlit.modules.runs.application.logic.relaunch_command import flow_name
```

Change the errors import to:

```python
from unlit.modules.runs.domain.errors import InvalidProfileError, InvalidWorkflowError, RunFlagError, UnknownFlowError
```

Replace the `settle` docstring with:

```python
        """The located repository, the settings a new run of `cmd`'s target starts with, the branch it starts from and
        the launcher its isolation gives.

        In this order, an earlier refusal winning and nothing after it running: the suite (`verify_commands`), the
        target combination (`check_run_targets`), the timeouts (against the task phases for a card or story target,
        the milestone phases otherwise), all three reading nothing and refusing with `RunFlagError`; then
        `cmd.repo_dir` located (`RecordsRefusedError` propagates, no profile read); then the settings resolved at the
        located root with one profile read, each the flag's when given, else the profile's, else the default, an empty
        suite not given, the flow the one `cmd.workflow` names (`InvalidProfileError` and `UnreadableProfileError`
        propagate; a `cmd.workflow` the profile does not hold raises `RunFlagError` with the option `'--workflow'` and
        the text `names no workflow of <root>/unlit.toml; it has: <the profile's flows, sorted, joined by ", ", or
        none>`; then a settings rule's `ValueError` propagates); then, only when the settings carry a flow
        (`task_edits`), the flow checked once through `WorkflowSteps.workflow_digests` with the checker's `max_fixes`
        (`None` with no checker), a refused flow raising `InvalidProfileError` at `<root>/unlit.toml` with each
        problem's key under `workflow.<the flow's name>` (`workflow.task` for a document with no name; the key `""` as
        that prefix alone), in the workflow's order, and any other failure propagating; then, unless `cmd.dry_run`, the
        settled isolation resolved through `IsolationProbe` (`IsolationUnavailableError` propagates and no git runs), a
        dry run probing nothing and answering no launcher and no warning; last, the settled base branch resolved at the
        located root through `BaseBranchService`, reading git only (`BaseBranchError` propagates).
        `RunSettled.settings.base_branch` stays what was asked; `RunSettled.base_branch` is the branch that exists.
        """
```

Replace the body from `root = self._records.locate(cmd.repo_dir)` through the `raise InvalidProfileError(...) from refused` block (about lines 72-91 of the 102-line file; anchor on the code, not the numbers: the block ends just before `launcher: Launcher | None = None`) with:

```python
        root = self._records.locate(cmd.repo_dir)
        try:
            resolved = self._settings.resolve(root, SettingFlags(
                base_branch=cmd.base_branch,
                max_concurrent=cmd.max_concurrent,
                isolation=cmd.isolation,
                verify=commands,
                harness_timeout=default,
                harness_timeouts=per_phase or None,
                max_limit_wait_hours=cmd.max_limit_wait_hours,
                workflow=cmd.workflow,
            ))
        except UnknownFlowError as unknown:
            names = ", ".join(unknown.names) or "none"
            raise RunFlagError(
                "'--workflow'", f"names no workflow of {root / 'unlit.toml'}; it has: {names}",
            ) from unknown
        if resolved.task_edits is not None:
            cap = resolved.check.max_fixes if resolved.check is not None else None
            try:
                self._workflows.workflow_digests(cap, resolved.task_edits)
            except InvalidWorkflowError as refused:
                prefix = f"workflow.{flow_name(resolved.task_edits) or 'task'}"
                raise InvalidProfileError(root / "unlit.toml", [
                    (f"{prefix}.{key}" if key else prefix, message) for key, message in refused.problems
                ]) from refused
```

The rest of `settle` (isolation, base branch, return) is unchanged.

- [ ] **Step 6: Docstrings of `RunFlagError` and `RunsController.settle`**

In `unlit/modules/runs/domain/errors.py`, replace the `RunFlagError` docstring with:

```python
    """A flag of `run` or `resume` is malformed or does not fit the run; nothing was written, and nothing was read but,
    for a `--workflow` the profile does not hold, the profile.

    `option` is the option hint a usage error names (`'--harness-timeout'`, `--verify-from-env`, `'--card' /
    '--milestone'`, `'--workflow'`, ...) and `message` the text; both are kept as given, and `str(error)` is exactly
    `message`.
    """
```

In `unlit/modules/runs/application/controller.py`, replace the `settle` docstring with:

```python
        """Check `run`'s flags and settle what a new run of `cmd`'s target starts with: `RunSettled` with the located
        repository, the settings (each the flag's when given, else the profile's, else the default), the existing
        branch it starts from, and the launcher and warning its isolation gives (both `None` for a dry run);
        `RunFlagRefused` with the option and text of a flag that is malformed or does not fit, decided before anything
        is located or read, or of a `--workflow` the profile does not hold, decided after the profile is read and
        before anything is probed; or `SettleRefused` with the store's kind and message for a repository it cannot
        locate (no profile read), or with the error's class name and text for an invalid or unreadable profile, a value
        that breaks a settings rule, an isolation this host cannot start (`IsolationUnavailableError`, no git run) or a
        base branch that does not exist (`BaseBranchError`). Writes nothing and starts no event loop; any other
        exception propagates."""
```

No code of the controller changes: `RunFlagError` is already caught first and answered as `RunFlagRefused(error.option, error.message)`.

- [ ] **Step 7: Run the tests to verify they pass**

Run: `export TMPDIR=/home/mtts/.cache/ur-tmp; timeout 900 uv run pytest -q tests/modules/runs/contract/test_commands.py tests/modules/runs/application/services/test_run_flags_service.py tests/modules/runs/application/test_settle.py`
Expected: PASS, the 07.3.1 pin `test_a_refused_declaration_is_an_invalid_profile_before_the_probe_and_git` included (its `EDITS` has no `name`, so its keys stay under `workflow.task`).

- [ ] **Step 8: Stage**

```bash
git add unlit/modules/runs/contract/commands.py unlit/modules/runs/application/services/run_flags_service.py \
        unlit/modules/runs/domain/errors.py unlit/modules/runs/application/controller.py \
        tests/modules/runs/contract/test_commands.py tests/modules/runs/application/services/test_run_flags_service.py
```

---

### Task 5: The CLI — `unlit run --workflow` and `profile check` over every flow; gates; the commit

**Files:**
- Modify: `unlit/cli/commands/run.py:155,182-199`
- Modify: `unlit/cli/commands/profile.py:23,28,47-70`
- Test: `tests/cli/commands/test_run.py`
- Test: `tests/cli/commands/test_profile.py`

**Interfaces:**
- Consumes: `SettleRun.workflow` (Task 4); `Profile.flow_documents` (Task 1); `RunFlagRefused(option, message)`; `WorkflowController.describe_workflows(DescribeWorkflows) -> WorkflowsDescribed | TaskEditsRefused`.
- Produces: nothing later tasks use.

- [ ] **Step 1: Write the failing `run` tests**

Append to `tests/cli/commands/test_run.py`:

```python
@pytest.mark.parametrize("args, sent", [
    pytest.param([*CARD_ARGS, "--workflow", "fast"], SettleRun(Path("."), card="c1", branch_prefix="m9", workflow="fast"),
                 id="named"),
    pytest.param(CARD_ARGS, SettleRun(Path("."), card="c1", branch_prefix="m9", workflow=None), id="not-given"),
    pytest.param([*MILESTONE_ARGS, "--dry-run", "--workflow", "fast"],
                 SettleRun(Path("."), milestone="M9", branch_prefix="m9", dry_run=True, workflow="fast"),
                 id="with-dry-run"),
    pytest.param([*BOARD_ARGS, "--workflow", "task"], SettleRun(Path("."), board=True, workflow="task"), id="board-task"),
])
def test_run_passes_the_workflow_flag(client, args, sent):
    runs = a_controller()

    result = client(runs=runs)(args)

    assert (result.exit_code, runs.settle.call_args.args) == (0, (sent,))


def test_an_unknown_workflow_is_a_usage_error_and_run_is_not_called(client):
    refusal = RunFlagRefused("'--workflow'", "names no workflow of /r/unlit.toml; it has: none")
    runs = a_controller(settled=refusal)

    result = client(runs=runs)([*CARD_ARGS, "--workflow", "quick"])

    assert (
        result.exit_code, result.stdout,
        "Invalid value for '--workflow': names no workflow of /r/unlit.toml; it has: none" in _plain(result.output),
        runs.run.called,
    ) == (2, "", True, False)


def test_the_workflow_option_is_not_in_the_help(client):
    assert "--workflow" not in _plain(client()(["run", "--help"]).output)
```

- [ ] **Step 2: Write the failing `profile check` test**

Append to `tests/cli/commands/test_profile.py`:

```python
_FLOWED = replace(_DEFAULTS, flows=(
    ("task", {"name": "task", "remove": ["validate_plan"]}),
    ("quick", {"name": "quick"}),
    ("fast", {"name": "fast", "remove": ["spec"]}),
))
_TASK_REFUSED = TaskEditsRefused((DeclarationProblem("remove[0]", "names no step"),))
_FAST_REFUSED = TaskEditsRefused((DeclarationProblem("", "bad"), DeclarationProblem("remove[0]", "names no step")))
_ACCEPTED = WorkflowsDescribed(())


@pytest.mark.parametrize("answers, printed, code", [
    pytest.param({"task": _TASK_REFUSED, "fast": _FAST_REFUSED}, {"ok": False, "error": {
        "type": "ProfileInvalid",
        "message": "3 problems in unlit.toml",
        "problems": [
            {"key": "workflow.task.remove[0]", "message": "names no step"},
            {"key": "workflow.fast", "message": "bad"},
            {"key": "workflow.fast.remove[0]", "message": "names no step"},
        ],
    }}, 1, id="both refused, task's problems first"),
    pytest.param({"task": _ACCEPTED, "fast": _FAST_REFUSED}, {"ok": False, "error": {
        "type": "ProfileInvalid",
        "message": "2 problems in unlit.toml",
        "problems": [
            {"key": "workflow.fast", "message": "bad"},
            {"key": "workflow.fast.remove[0]", "message": "names no step"},
        ],
    }}, 1, id="task accepted, fast refused"),
    pytest.param({"task": _ACCEPTED, "fast": _ACCEPTED}, _printed(_FLOWED), 0, id="both accepted"),
])
def test_check_judges_every_flow(client, answers, printed, code):
    workflow = Mock(describe_workflows=Mock(side_effect=lambda cmd: answers[cmd.task_edits["name"]]))

    result = client(_checked(_FLOWED), workflow=workflow)(["profile", "check"])

    assert [each.args for each in workflow.describe_workflows.call_args_list] == [
        (DescribeWorkflows(task_edits={"name": "task", "remove": ["validate_plan"]}),),
        (DescribeWorkflows(task_edits={"name": "fast", "remove": ["spec"]}),),
    ]
    assert (json.loads(result.output), result.exit_code) == (printed, code)
```

- [ ] **Step 3: Run the tests to verify they fail**

Run: `export TMPDIR=/home/mtts/.cache/ur-tmp; timeout 600 uv run pytest -q tests/cli/commands/test_run.py tests/cli/commands/test_profile.py`
Expected: FAIL — `test_run_passes_the_workflow_flag` `named`, `with-dry-run`, `board-task` and `test_an_unknown_workflow_is_a_usage_error_and_run_is_not_called` exit 2 with `No such option: --workflow`; `test_check_judges_every_flow` sees one call only (the flow `task`). `not-given` and `test_the_workflow_option_is_not_in_the_help` PASS (pins).

- [ ] **Step 4: The hidden `--workflow` option**

In `unlit/cli/commands/run.py`, after the `verify_from_env` option (line 155), add:

```python
    workflow: str | None = typer.Option(
        None,
        "--workflow",
        metavar="NAME",
        hidden=True,
        help=(
            "Run with the flow NAME of the profile's [workflow] table instead of the flow task. A name the profile does"
            " not hold is refused before anything is probed or written. Recorded with the run and kept on resume."
        ),
    ),
```

and in the `SettleRun(` call, after `max_limit_wait_hours=max_limit_wait,`, add:

```python
        workflow=workflow,
```

Nothing else of `run.py` changes; `resume.py` is not touched.

- [ ] **Step 5: `profile check` judges every flow**

In `unlit/cli/commands/profile.py`:

Change line 23 to

```python
from unlit.modules.workflow.contract import DescribeWorkflows, TaskEditsRefused
```

Delete line 28 (`_FLOW_KEY = "workflow.task"`).

Replace `_judged` (lines 47-52) with:

```python
def _refused(ctx: typer.Context, profile: Profile) -> list[tuple[str, str]]:
    documents = profile.flow_documents
    if not documents:
        return []
    cap = profile.check_max_fixes if profile.check_commands else None
    workflows = workflow_controller(ctx)
    problems: list[tuple[str, str]] = []
    for name, document in documents.items():
        judged = workflows.describe_workflows(DescribeWorkflows(max_fixes=cap, task_edits=document))
        if isinstance(judged, TaskEditsRefused):
            prefix = f"workflow.{name}"
            problems.extend((f"{prefix}.{p.key}" if p.key else prefix, p.message) for p in judged.problems)
    return problems
```

Replace the `Checked` case of `check` (lines 60-66) with:

```python
        case Checked(profile, found):
            refused = _refused(ctx, profile)
            if refused:
                _invalid(path, refused, pretty)
            show({"path": str(path), "found": found, "profile": profile.as_document()}, pretty=pretty)
```

The `Invalid` and `Unreadable` cases and the help text of `check` are unchanged.

- [ ] **Step 6: Run the CLI tests to verify they pass**

Run: `export TMPDIR=/home/mtts/.cache/ur-tmp; timeout 600 uv run pytest -q tests/cli/commands/test_run.py tests/cli/commands/test_profile.py`
Expected: PASS, every existing test included (`test_the_option_help_texts`, `test_the_help_shows_the_targets_and_the_examples_and_hides_verify_from_env`, and the 07.3.3 `profile check` pins).

- [ ] **Step 7: The recorded `unlit run --help` replay**

Run: `export TMPDIR=/home/mtts/.cache/ur-tmp; timeout 1500 uv run pytest -q "tests/scenario/test_replay_runs.py::test_the_replay_matches_its_recording[contract_run]"`
Expected: `1 passed` (about 90 s). If it fails on the `run --help` stdout, the option is not hidden: fix `run.py`, never the scenario.

- [ ] **Step 8: All three gates**

Run:
```bash
export TMPDIR=/home/mtts/.cache/ur-tmp
timeout 1800 uv run pytest -q
uv run ruff check
uv run xarch check --strict
```
Expected: all three green. Fix any failure in the code this card touched; never edit an existing test (beyond Task 4's field-order turn), the profile, a guard or anything under `tests/scenario/`. If `xarch check --strict` flags a placement or docstring rule, run `uv run xarch where <path>` and follow it.

- [ ] **Step 9: Commit the card**

```bash
git add unlit/cli/commands/run.py unlit/cli/commands/profile.py tests/cli/commands/test_run.py tests/cli/commands/test_profile.py
git status --short
git commit -m "$(cat <<'EOF'
runs, cli: a run chooses its flow

unlit run --workflow NAME runs with the flow NAME of unlit.toml: the run's
recorded task_edits is that flow's document. A name the profile does not hold
is refused after the profile read and before the flow check, the isolation
probe and git, naming the flows it does hold. Without the flag a run is what it
was. Every relaunch built by with_run_flags carries --workflow NAME when the
run's flow is not task, and unlit profile check judges every flow that wrote a
key, keying each problem by its flow's name.

Departures from the plan's text:
- the option hint is '--workflow', single-quoted, as every landed run hint;
- --workflow is hidden from unlit run --help: that output is a frozen
  recording (tests/scenario, contract_run), and a visible option fails the
  replay; it is documented by its help= text, 07.3.5 and unlit workflow show;
- --workflow task is always accepted, as the run with no flag, since task is
  the flow a run uses unless told otherwise;
- Profile.flow_documents is added, so runs and the CLI read the written flows
  without the profile's private rule;
- files beyond the plan's list: profile/domain/published.py,
  runs/domain/errors.py (UnknownFlowError, RunFlagError docstring),
  comments.py, card_outcome_comment.py, resume_selection.py, the card run,
  task resume and milestone engine services, and the controller's docstring.

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
EOF
)"
```

`git status --short` before the commit must show only the files of Tasks 1-5 staged and the spec and plan files untracked or already committed by the workflow; do not add anything else.

---

## Self-review (done)

- Spec 1.1, 3.3, 3.4, 3.6 → Tasks 2, 4, 5 (flag → `SettleRun.workflow` → `SettingFlags.workflow` → `new_run_settings` → `task_edits`; `StartRun.task_edits` path unchanged, pinned by the landed `task-edits` row of `test_run.py`).
- Spec 1.2, 4 (unknown, empty, no-key flow, flag refusal wins, invalid profile wins) → Task 2 test 5, Task 4 tests 7, `test_a_profile_refusal_wins_over_an_unknown_workflow`, `test_a_flag_refusal_wins_over_an_unknown_workflow`; a flow written with no key is dropped by the adapter (Task 2 test 3) so it is no key of `flows`.
- Spec 1.3, 1.8 → Task 2 (`FULL`/`SILENT` pins unchanged), Task 3 `the-flow-task`/`no-flow` rows, Task 4 test 8, Task 5 `not-given` and the help pins and the `contract_run` replay.
- Spec 1.4, 4 (refused named flow) → Task 4 test 9; Task 5 test 19.
- Spec 1.5, 3.5 → Task 3 (all composers and the five call sites; `relaunch_command(run)` untouched per section 7).
- Spec 1.6, 3.7 → Task 5 test 19 (every flow asked in file order, problems gathered, `_FLOW_KEY` gone, `quick` with no key not asked).
- Spec 1.7 → `resume.py` untouched (Task 5 Step 4 says so).
- Spec 3.1 → Task 1; 3.2 → Task 2; 3.8 → Task 5 Steps 4, 7 and `test_the_workflow_option_is_not_in_the_help`.
- Spec 5 tests 1-19 and 18a → all present with the spec's names, except: test 11's rows live in their own function `test_with_run_flags_names_the_workflow` so the existing `test_with_run_flags` rows keep calling with three arguments; test 18's refusal half is its own function `test_an_unknown_workflow_is_a_usage_error_and_run_is_not_called`; test 2's `task_edits == flow_documents.get("task")` half is `test_task_edits_is_the_flow_task_of_flow_documents`.
- Spec 8 → Global Constraints; the commit body names every departure.
- Names checked against code: `Profile` (`unlit.modules.profile.contract`), `DescribeWorkflows`, `TaskEditsRefused`, `WorkflowsDescribed`, `DeclarationProblem` (`unlit.modules.workflow.contract`), `RunFlagRefused`, `SettleRun` (`unlit.modules.runs.contract`), `a_settle_rig`, `ROOT == Path("/w/repo")`, `rig.steps.digests`, `rig.isolation.asked`, `rig.steps.calls`, `rig.profiles.calls` (`story_rig.py`), `edited_task_digest`, `a_task_checkpoint(digest=…)`, `a_recorded_task_run(config=…)`, `canceled_mid_walk`, `requesting`, `STOPPED_AT_IMPLEMENT`, `RELAUNCH`, `CANCELED`, `stopped_when_requested`, `rig.preflight(task_edits=…)`, `CardRunService.run(task_edits=…)`.
<!-- task-pipeline: validated -->
