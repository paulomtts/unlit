# M06 checker loop: implementation plan

Spec: `docs/superpowers/specs/2026-12-08-phase-06-checker-loop-design.md` (it decides every case and pins every text;
this plan orders the work). Cards: `docs/superpowers/plans/m06-cards.sh`. Branch prefix: `m06`.

## The cut

```
M06 checker loop
  S1 The loop in the workflow                              (no blocker)
    06.1.1 workflow: the findings document
    06.1.2 workflow: a step loops back to an agent phase   (blocked by 06.1.1)
    06.1.3 workflow: the check service and the protected paths   (blocked by 06.1.2)
    06.1.4 workflow: the fixer role and its inputs         (blocked by 06.1.3)
    06.1.5 workflow: the checked task and the repair workflow    (blocked by 06.1.4)
    06.1.6 workflow: a walk carries its checker            (blocked by 06.1.5)
  S2 The profile and the run's settings                    (no blocker)
    06.2.1 profile: the check table
    06.2.2 runs: the checker settings a run starts with    (blocked by 06.2.1)
    06.2.3 runs: a run records its checker settings        (blocked by 06.2.2)
  S3 Runs drive the checker                                (blocked by S1 and S2)
    06.3.1 runs: a subtask's walk is checked
    06.3.2 runs: the check after Integrate                 (blocked by 06.3.1)
    06.3.3 acceptance: the loop through the real wiring    (blocked by 06.3.2)
    06.3.4 docs: the checker loop                          (blocked by 06.3.3)
```

Each card is one green branch: `uv run pytest -q`, `uv run ruff check` and `uv run xarch check --strict` pass with it
alone. S1 and S2 run as two lanes off the base branch and share no file; S3 starts from the merge of their tips.

Until S3, nothing reaches the new code from a run: a card of S1 or S2 adds what the next one calls, with every new
argument defaulting to "no checker". That is what keeps each card green alone and every existing run unchanged.

Rules that bind every card (the script puts them in every body): read `CLAUDE.md`, `AGENTS.md` and the spec first; run
`uv run xarch where <path>` before making a file; a verdict's or a refusal's test before its code; no `#` comments in
`unlit/` or `tests/`; docstrings state the contract only; nothing under `tests/scenario/` is touched; nothing new in
`unlit/bootstrap/` but what the card names; an existing test that turns red is read before it is touched and its
assertion is never weakened; no run, board or engine command is started by a card.

## 06.1.1 workflow: the findings document

Spec, section 3.

Files:
- `unlit/modules/workflow/application/logic/findings.py`: `read_findings(stdout) -> list[dict]` (the rows of one
  document, without `command`; `ValueError` whose message is the `<reason>` of the table), `finding_rows(command,
  findings)`, `findings_brief(rows, where)` with `FINDINGS_SHOWN = 20`, and `check_report(rows, protected, where)`,
  the mapping of 3.1.
- `unlit/modules/workflow/application/logic/check_gates.py`: `check_is_clean(check)`, `no_findings_gate(result)`.

Tests, written first:
- `tests/modules/workflow/application/logic/test_findings.py`: a document with every key, with only `message`, with
  unknown keys; `null` is absent; each thing that is not a document, one row per reason; the rows' keys and order; the
  brief with a file and a line, a file only, neither, a rule, a fix; exactly 20, then 21 with `... and 1 more.`; the
  last line only with `where`; the report's five keys in order, clean and not.
- `tests/modules/workflow/application/logic/test_check_gates.py`: clean passes and is the predicate's `True`; findings
  are blocked with the report's detail; a result that is not a mapping is blocked and the predicate's `False`.

## 06.1.2 workflow: a step loops back to an agent phase

Spec, section 4.

Files:
- `unlit/modules/workflow/domain/phases.py`: `Step.on_fail`, `Step.loop_back`, the three refusals in `validate`, the
  digest's conditional last part, `fresh_loop_after` over both kinds of phase.
- `unlit/modules/workflow/domain/step_run.py`: `StepOutcome.gate_failed`.
- `unlit/modules/workflow/application/services/step_runner.py`: sets it for a gate's `fail` verdict only.
- `unlit/modules/workflow/adapters/workflow_compiler.py`: `step_phase` loops back or escalates, and resets the loop
  after a passing step in `fresh_loop_after`.

Tests, written first:
- `tests/modules/workflow/domain/test_phases.py`:
  `test_a_step_loops_back_while_its_loop_is_below_the_cap`,
  `test_a_steps_on_fail_is_refused_when_it_cannot_loop` (rows: `max_loops` 0, a later phase, itself, `best_effort`),
  `test_the_digest_of_a_step_without_on_fail_is_what_it_was` (the expected bytes built by hand from the docstring's
  layout), `test_the_digest_changes_with_a_steps_on_fail`, `test_a_looping_step_resets_the_loop_of_what_follows`,
  `test_a_later_looping_step_keeps_an_earlier_phase_out_of_the_fresh_set`.
- `tests/modules/workflow/domain/test_step_run.py`: the new field's default.
- `tests/modules/workflow/application/services/test_step_runner.py`: `gate_failed` is `True` for a failing gate and
  `False` for a raising step, a broken gate, a binding error and a pass.
- `tests/modules/workflow/adapters/test_workflow_compiler.py`: a step whose gate fails queues the feedback item and the
  earlier phase's turn at `loop + 1`; at the cap it escalates with the gate's message; a step that raises escalates
  though it has an `on_fail`; the next phase after a passing looping step starts at loop 0; a workflow of today's shape
  walks as before.

## 06.1.3 workflow: the check service and the protected paths

Spec, sections 5.1 and 6.

Files:
- `unlit/modules/workflow/domain/errors.py`: `CheckError`.
- `unlit/modules/workflow/application/logic/protected_paths.py`: `PROFILE_FILE = "unlit.toml"`,
  `protected_entries(protected) -> list[str]` (normalised, the profile file always first, each once),
  `changed_paths(before, after) -> list[str]`.
- `unlit/modules/workflow/application/services/check_service.py`: `CheckService` with `run`,
  `protected_untouched_gate`, `fix_committed_gate`.
- `tests/fakes/`: only what a fake lacks (a fake's new behaviour gets its own test where the fakes are tested).

Tests, written first:
- `tests/modules/workflow/application/logic/test_protected_paths.py`.
- `tests/modules/workflow/application/services/test_check_service.py`:
  `test_a_clean_check_reports_clean_and_the_fingerprint`, `test_findings_of_every_command_are_reported_in_order`,
  `test_a_broken_checker_raises` (one row per broken row of section 3, with its text),
  `test_a_malformed_command_or_worktree_is_refused_before_anything_runs`,
  `test_a_check_with_an_attempt_folder_writes_its_logs_and_findings`,
  `test_each_command_gets_the_run_and_card_ids`,
  `test_the_fingerprint_covers_files_and_folders_and_stays_inside_the_worktree`,
  `test_a_changed_added_or_removed_protected_path_fails_the_fix`,
  `test_untouched_protected_paths_pass`, `test_a_check_without_a_fingerprint_fails_the_fix`,
  `test_a_dirty_tree_fails_the_fix_and_a_clean_one_passes`.

## 06.1.4 workflow: the fixer role and its inputs

Spec, section 5.2.

Files:
- `unlit/modules/workflow/adapters/bundles/fixer/`: `system.md`, `policy.toml`, `VENDORED.lock`.
- `unlit/modules/workflow/domain/results.py`: `FixResult`.
- `unlit/modules/workflow/application/logic/prompt.py`: the inputs `findings`, `checks`, `protected`.

Tests, written first:
- `tests/modules/workflow/adapters/test_packaged_role_files.py`: `fixer` is shipped and loads; its policy; its text
  names the protected paths rule and the commit rule. `SHIPPED` there and `ROLES` in
  `tests/modules/workflow/application/services/declared_workflows.py` gain `fixer`.
- `tests/modules/workflow/domain/test_results.py`: `FixResult`.
- `tests/modules/workflow/application/logic/test_prompt.py`: the three inputs render; `findings` without a `check`, or
  with one that has no list, is an `EngineError`; `THIRTEEN_INPUTS` grows by the three names (rename it).

## 06.1.5 workflow: the checked task and the repair workflow

Spec, sections 5.3, 5.4 and the `DescribeWorkflows` line of 5.5.

Files:
- `unlit/modules/workflow/application/services/declared_workflows_service.py`: the constructor takes `checks:
  CheckService`; `task(max_fixes=None)`, `repair(max_fixes)`, `describe(max_fixes=None)`.
- `unlit/modules/workflow/contract/commands.py`: `DescribeWorkflows.max_fixes`.
- `unlit/modules/workflow/application/controller.py`: `describe_workflows` passes it.
- `unlit/bootstrap/app.py` (`_workflow`) and `tests/modules/workflow/application/helpers.py`,
  `tests/modules/workflow/application/services/declared_workflows.py`: `CheckService` built and given.

Tests, written first:
- `tests/modules/workflow/application/services/test_checked_declared.py`:
  `test_the_checked_task_has_the_three_phases_between_review_and_verify`, the three phases field by field,
  `test_a_cap_of_one_gives_recheck_no_loop`, `test_repair_is_fix_then_recheck`,
  `test_the_checked_workflows_pass_the_check` (through `DeclaredWorkflowsService.check`),
  `test_each_cap_has_its_own_digest`.
- `tests/modules/workflow/application/services/test_task_declared.py`:
  `test_task_without_a_cap_is_the_fourteen_phases_with_the_digest_it_had` (the digest computed from the phases as
  they are declared before this card's change, kept as a literal).
- `tests/modules/workflow/application/test_describe_workflows.py`: with a cap, the checked `task`, `integrate`, then
  `repair`; without, today's test stays as it is.

## 06.1.6 workflow: a walk carries its checker

Spec, section 5.5.

Files:
- `unlit/modules/workflow/contract/`: `CheckSettings`, `WalkSubtask.checks`, the workflow name `repair`,
  `CheckWorktree`, `WorktreeChecked`, `CheckUnrunnable`, `CheckWorktreeResult`.
- `unlit/modules/workflow/application/services/walk_service.py`: the workflow by cap, the two binding keys.
- `unlit/modules/workflow/application/controller.py`: `check_worktree`; its service argument.
- `unlit/bootstrap/app.py` (`_workflow`) and `tests/modules/workflow/application/helpers.py`: the controller's new
  argument.

Tests, written first:
- `tests/modules/workflow/application/test_walk_checked.py`, over `tests/modules/workflow/walk_rig.py` (extended only
  as far as the fake command runner and launcher need):
  `test_a_clean_check_skips_the_fixer`, `test_one_fix_then_the_subtask_is_done`,
  `test_the_fixer_reads_the_findings_and_then_the_feedback`,
  `test_the_cap_escalates_at_recheck_with_the_findings`,
  `test_a_changed_protected_path_escalates_at_fix`, `test_a_fix_left_uncommitted_escalates_at_fix`,
  `test_a_broken_checker_escalates_at_check`, `test_a_resume_keeps_the_loop_count`,
  `test_repair_walks_from_a_seeded_report`, `test_repair_without_a_checker_is_refused`.
- `tests/modules/workflow/application/test_walk_task.py` or `services/test_walk_service.py`:
  `test_a_walk_without_a_checker_binds_what_it_bound` (the binding's keys, exactly).
- `tests/modules/workflow/application/test_check_worktree.py`: one table, a row per result variant.

## 06.2.1 profile: the check table

Spec, section 7.1.

Files:
- `unlit/modules/profile/domain/settings.py`: the rule for a list of relative paths; the three settings.
- `unlit/modules/profile/domain/published.py`: `Profile`'s three fields and the `check` table of `as_document`.
- `unlit/modules/profile/application/logic/read_profile.py`: the table read after `docs`, its problems last.

Tests, written first, under `tests/modules/profile/` (mirror each file) and in `tests/acceptance/test_profile.py`: the
defaults; each key accepted; each refusal with its text (not a list, an empty string, an absolute path, a `..` part,
`max_fixes` 0 and 6, an unknown key of the table, a table that is not one); the problems of `check` after every
existing one; `explain` lists the three keys; the document's `check` table. The starter text does not change.

## 06.2.2 runs: the checker settings a run starts with

Spec, section 7.2, first two points.

Files:
- `unlit/modules/runs/domain/models.py`: `CheckConfig`.
- `unlit/modules/runs/domain/settings.py`: `ProfileValues.check`, `RecordedSettings.check`.
- `unlit/modules/runs/application/logic/new_run_settings.py`, `resumed_run_settings.py`.
- `unlit/modules/runs/adapters/profile_run_settings.py`: `None` for an empty `check.commands`.
- `unlit/modules/runs/domain/published.py` and `unlit/modules/runs/contract/__init__.py`: `CheckConfig` exported.

Tests, written first: `tests/modules/runs/domain/` (the record's bounds, its JSON round trip),
`tests/modules/runs/application/logic/test_new_run_settings.py` and `test_resumed_run_settings.py` (the profile's
checker is taken; none stays `None`; a resume keeps the recorded one),
`tests/modules/runs/adapters/test_profile_run_settings.py` (an empty list is `None`; the three values are carried).

## 06.2.3 runs: a run records its checker settings

Spec, section 7.2, last two points.

Files:
- `unlit/modules/runs/domain/models.py`: `RunConfig.check`, left out of a dump when `None`.
- `unlit/modules/runs/contract/commands.py`: `StartRun.checks`.
- `unlit/modules/runs/application/controller.py`: `_arguments`.
- every service that carries `max_limit_wait_hours` today carries `checks` beside it, to the three preflights, which
  write it into `RunConfig` (`grep -rn max_limit_wait_hours unlit/modules/runs/application/services` lists them).
- `unlit/cli/commands/run.py`: `checks=settled.settings.check`.

Tests, written first:
- `tests/modules/runs/domain/test_models.py`: `test_a_config_without_a_checker_dumps_without_the_key` (the dump equal,
  key for key, to a literal of today's eleven keys), `test_a_config_with_a_checker_round_trips`,
  `test_a_stored_config_without_the_key_loads`.
- the three preflight services' tests: the recorded config holds the checker given, and none by default.
- `tests/modules/runs/application/test_run.py`: a row per target kind that `checks` reaches the recorded run.
- `tests/cli/commands/test_run.py`: the command sends the settled checker.

## 06.3.1 runs: a subtask's walk is checked

Spec, sections 8 (its last paragraph) and 8.1.

Files:
- `unlit/bootstrap/workflow_subtask_walker.py`: the run's `check` as `CheckSettings` on every `walk_task`.
- `unlit/modules/runs/application/logic/check_cap.py`: `check_cap(config) -> int | None`.
- `unlit/modules/runs/application/services/milestone_engine_service.py`, `task_resume_service.py`: the digests asked
  by cap.
- `unlit/bootstrap/app.py` (`_runs`): the two callables.

Tests, written first: `tests/modules/runs/application/logic/test_check_cap.py`;
`test_milestone_engine_service.py` (a resume of a checked run reads its checkpoints against the checked digest; a
checkpoint of the unchecked digest is `CheckpointMismatchError`; construction still refuses a missing workflow);
`test_task_resume_service.py` (the same two); `tests/acceptance/test_composition.py` or the nearest wiring test (a
run row with a checker gives a walk its `checks`; one without gives `None`).

## 06.3.2 runs: the check after Integrate

Spec, section 8.

Files:
- `unlit/modules/runs/domain/steps.py`: `CheckVerdict` (`kind`, `report`, `detail`).
- `unlit/modules/runs/application/ports/workflow_steps.py`: `check`; `ports/subtask_walker.py`: `walk_repair`.
- `unlit/bootstrap/workflow_controller_steps.py`, `workflow_subtask_walker.py`: the two methods.
- `unlit/modules/runs/application/logic/milestone_integration.py`: `check_subtask`, the two details.
- `unlit/modules/runs/application/services/integration_service.py`: the step between the merges and the final
  verification.
- `unlit/modules/runs/application/services/milestone_engine_service.py`: passes `config.check`.
- `tests/fakes/fake_workflow_steps.py`, `fake_subtask_walker.py`: the two methods.

Tests, written first, in `tests/modules/runs/application/services/test_integration_service.py`:
`test_without_a_checker_integrate_makes_the_calls_it_made` (the fakes' call lists, exactly),
`test_a_clean_check_records_nothing_and_verifies`, `test_findings_walk_the_repair_then_verify`,
`test_a_repair_that_does_not_finish_escalates_naming_no_story`, `test_a_broken_checker_escalates`,
`test_the_check_runs_after_the_last_merge_and_before_the_verification`,
`test_a_repair_after_a_conflict_records_the_integrate_story_once`; the logic's unit tests beside
`test_milestone_integration.py`.

## 06.3.3 acceptance: the loop through the real wiring

Spec, section 10, the acceptance row.

Files: `tests/acceptance/test_checker_loop.py` and the stand-ins it needs under `tests/acceptance/`. No file under
`unlit/` unless a test finds a defect, which is then fixed with its own test in the tier that owns it.

The stand-ins:
- the checker: a script committed in the test repository that prints one finding and exits 1 until a marker file
  exists in its working folder, then prints `{"findings": []}` and exits 0;
- the fixer: an executable named `claude` that handles the phase `fix` itself (it reads the brief as
  `tests/scenario/fake_claude.py` does, writes a `FixResult`, and by a switch outside the brief either creates the
  marker and commits, does nothing, or edits `unlit.toml` and commits) and hands every other phase to a copy of
  `tests/scenario/fake_claude.py`, which is read and never edited.

Tests: `test_a_finding_is_fixed_in_one_loop_and_the_card_is_done`,
`test_a_finding_that_stays_escalates_with_the_finding_in_the_envelope`,
`test_a_fixer_that_edits_the_profile_escalates_at_fix`,
`test_a_repository_with_no_checker_runs_the_fourteen_phases`,
`test_a_finding_of_the_integrated_branch_is_fixed_before_the_final_verification`.

## 06.3.4 docs: the checker loop

Files:
- `README.md`: in `## Repository profile`, the `[check]` table and its three keys; in `## Runs`, a section
  `### The checker loop`: the findings document, what a run does with it at a subtask and after Integrate, the cap,
  the protected paths and what happens when the fixer touches one, where the findings are when a run escalates.
- `docs/project/engine-deviations.md`: the new last section, "A configured checker adds a check and fix loop", with
  its five bullets.

Written from the code and its tests, not from the spec. No code changes.

## After the milestone

Not cards; the session that shepherds the run does them, and the owner decides the first two:

- `xarch` prints a `findings` list (spec, open question 1), in its own repository.
- This repository's `unlit.toml` gets its `[check]` table (open question 2).
- `docs/roadmap.html`: items 6.1 to 6.3, decision Q1.
- `/audit` on the integrate branch, as `CLAUDE.md` says.
