# 07.3.6 runs and cli: a run chooses its flow

Card `87f96dc1`, story S3 of M07. Plan: card 07.3.6 of
`docs/repository-roles-spec:docs/superpowers/plans/2026-12-08-phase-07-revised.md` (lines 539-565), called **the
plan** below. Parent design: `docs/repository-roles-spec:docs/superpowers/specs/2026-12-08-phase-07-revised-design.md`,
called **the revised spec**: section 8 "Choosing a flow" (lines 305-316), section 3 (lines 74-94), section 11
(lines 373-394), sections 14 and 16 (lines 430-440, 462-465). The plan's "Global Constraints" (lines 40-55) and
"Review Focus" (lines 57-72) bind this card. Commit: `runs, cli: a run chooses its flow`.

## 1. What this card makes true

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

## 2. The landed shape (the code wins)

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

## 3. Observable behavior

### 3.1 `Profile.flow_documents` (profile, published domain)

A new read-only property `Profile.flow_documents -> dict[str, dict[str, object]]`: every flow that wrote a key, by
its name, in file order, each the document `task_edits` gives for `task` (`{"name": <name>, …the keys written}`, the
same fresh copies). A new dict on every read. Empty when no flow wrote a key. `Profile.task_edits` equals
`flow_documents.get("task")` for every profile (its own contract and tests unchanged). `as_document` is unchanged.

Why here: `runs`' adapter and the CLI both need "the flows that wrote a key, as documents"; the rule (`_wrote`,
`_fresh`) is the profile's and stays private. Nothing else of `Profile` changes.

### 3.2 `ProfileValues.flows` and `profile_run_settings`

- `ProfileValues.flows: Mapping[str, Mapping[str, object]] | None = None`, after `task_edits`. Docstring: every flow
  of the profile that wrote a key, by name; `None` when none did.
- `ProfileRunSettings` reports `flows=profile.flow_documents or None`. A profile with no flow that wrote a key reports
  `flows=None`, so `ProfileValues` of today's profiles is unchanged (`FULL`, `SILENT` and the not-found case stay
  equal to their pins). `task_edits` is reported as today.

### 3.3 Choosing the flow (`SettingFlags.workflow`, `new_run_settings`)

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

### 3.4 `settle` (`RunFlagsService`) and `SettleRun.workflow`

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

### 3.5 Relaunch commands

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

### 3.6 `unlit run --workflow NAME` (`unlit/cli/commands/run.py`)

- A new hidden option `workflow: str | None = typer.Option(None, "--workflow", metavar="NAME", hidden=True,
  help=…)` (hidden: 3.8), sent as
  `SettleRun(..., workflow=workflow)`. `RunFlagRefused("'--workflow'", m)` prints, like every flag refusal,
  `Invalid value for '--workflow': names no workflow of <root>/unlit.toml; it has: <names>`, exit 2, stdout empty.
- The settled `task_edits` reaches `StartRun.task_edits` through the path the `task-edits` row of
  `test_run.py` already pins; nothing of it changes.
- The help text of every existing option and of the command is unchanged (see 3.8 for the option's own visibility).
- `unlit resume` gains no option (`resume.py` unchanged): an unknown `--workflow` there stays click's usage error.

### 3.7 `unlit profile check` judges every flow (`unlit/cli/commands/profile.py`)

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

### 3.8 The help of `unlit run` is a recording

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

## 4. Error paths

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

## 5. Tests

Tests first: each refusal's test is written before its code and fails for the reason given; a pin is written first
and passes on the untouched code. Nothing skipped or marked to fail; no wall-clock assertion. Placement per
`uv run xarch where`; every file below exists.

### Turns

- `tests/modules/runs/contract/test_commands.py::test_the_settle_command_defaults_and_field_order`: `SETTLE_FIELDS`
  gains `"workflow"` last and the defaults tuple a trailing `None`. This is the card's own new field; no assertion is
  removed. No other existing test changes.

### 5.1 Unit, `tests/modules/profile/domain/test_published.py`

Why: a property of a record, asked directly.
1. `test_flow_documents_are_the_flows_that_wrote_a_key`, parametrized: no flow → `{}`; `task` with no key → `{}`;
   `task` and `fast` written, `quick` not → `{"task": {...}, "fast": {...}}` in file order. Fails today: no property.
2. `test_flow_documents_are_fresh_and_task_edits_is_the_flow_task`: mutating a returned `steps` list changes nothing
   of the next read; `task_edits == flow_documents.get("task")` over the rows of 1.

### 5.2 Unit, `tests/modules/runs/adapters/test_profile_run_settings.py`

Why: an adapter over a stub client.
3. `test_the_flows_that_wrote_a_key_are_reported_by_name`: `FULL` with flows `task` (written), `fast` (written),
   `quick` (no key) reports `flows == {"task": …, "fast": …}`; `FULL` with no flow and the `quick`-only profile
   report `flows is None`. Fails today: no field.

### 5.3 Unit, `tests/modules/runs/application/logic/test_new_run_settings.py`

Why: a pure rule.
4. `test_the_named_flow_is_the_task_edits`, parametrized over the table of 3.3: no flag → `profile.task_edits`;
   `fast` → `fast`'s document (a new dict); `task` with no `task` flow → `None`; `task` with one → its document.
5. `test_an_unknown_flow_raises_with_the_names_sorted`: `UnknownFlowError` whose `names` are sorted, `()` with no flows;
   chosen before a settings rule (a flag `max_concurrent=0` with an unknown flow raises `UnknownFlowError`).

### 5.4 Integration, `tests/modules/runs/application/services/test_run_flags_service.py`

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

### 5.5 Unit, the relaunch composers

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

### 5.6 Integration, services that read a run's flow

17. In the existing service test files of `card_run_service`, `task_resume_service` and `milestone_engine_service`
    (`tests/modules/runs/application/services/`), one test each that a run recorded with `task_edits` named `fast`
    posts its canceled (or run-end) comment with `--workflow fast`, and one row that a run of no flow posts today's
    text (pin). Review Focus 3.

### 5.7 Rendering, `tests/cli/commands/`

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

## 6. Review focus

1. `--workflow task` in a repository with no `[workflow]` table must run, not be refused (test 10).
2. An unknown name is refused before the isolation probe, git and the workflow (test 7): a typo costs nothing.
3. A run of a named flow that is canceled, escalated without a suite, or ends must print a relaunch that reruns the
   same flow (tests 13-17); a run of `task` prints none, so today's comments are unchanged.
4. A refused named flow must not be reported under `workflow.task` (tests 9, 19).
5. `profile check` must report every refused flow, not stop at the first (test 19).
6. `unlit run --help` must stay byte for byte the recorded text (test 18a and the `contract_run` replay, 3.8).

## 7. Out of scope

- `relaunch_command(run)` and the refusal texts built on it (canceled, finished, unresolved workflow, checkpoint
  mismatch): they print a command with no target id, so a flag there would not run; every existing refusal text is
  frozen.
- `unlit workflow show`: 07.3.7. The done comment's advice and no-verify line: 07.3.8. The acceptance file
  `tests/acceptance/test_workflow_profile.py` (the quick flow by `--workflow` end to end): 07.3.4. Docs and
  `docs/project/engine-deviations.md`: 07.3.5.
- A flow per card inside one run, and everything else of revised spec 14 and 16; `profile check` printing `warnings`.
- `unlit resume --workflow`; anything under `unlit/bootstrap/`, `unlit/modules/workflow/adapters/bundles/`,
  `tests/scenario/`.

## 8. Constraints inherited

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
