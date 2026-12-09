# 07.2.3 runs: every run service hands the task edits to its preflight

Card `932f6457-ec4e-4dbf-97f9-ccc2c06b0394`, a subtask of story S2 (`faa91e53`) of milestone M07. Blocked by 07.2.2
(`5fc544de`, landed as `d9033235`).

## Sources

- **First design** (`git show m07-spec:docs/superpowers/specs/2026-12-08-phase-07-workflow-in-profile-design.md`):
  section 8, point 1 (line 292: `RunConfig.task_edits` holds the document or `None`, and a `None` is not dumped);
  section 9.2, second bullet (line 340: *"`StartRun.task_edits`, carried by `_arguments` to every run service and
  written by the three preflights into `RunConfig.task_edits`, as 06 carries `checks`"*); section 11, the `runs` row
  (line 408: *"each run service hands the edits to its preflight"*); section 12, row f (line 424: *"`task_edits`
  travels the way `check` landed"*).
- **First plan** (`git show m07-spec:docs/superpowers/plans/2026-12-08-phase-07-workflow-in-profile.md`): Task 8
  (line 569), the threading part: line 592-594 (`_arguments` carries `"task_edits": cmd.task_edits`; every run
  service passes it to its preflight, which writes it into the run's `RunConfig`) and line 610-612 (*"for each of the
  card, story, milestone and board run services, the run row its preflight writes holds the edits given, and holds
  none when none is given (one row added to each service's existing table)"*).
- **Revised design** (`git show 2820681f:docs/superpowers/specs/2026-12-08-phase-07-revised-design.md`): line 172 and
  section 9 line 352 (cards 07.2.2 and 07.2.3 stand and carry a flow as an **opaque mapping**); section 8 line 307 (a
  run has one flow, recorded with the run; a resume keeps it); section 11 line 374 (no declaration, no difference: the
  stored run row is unchanged when there is no `[workflow]` table).
- **Revised plan** (`git show 2820681f:docs/superpowers/plans/2026-12-08-phase-07-revised.md`): card 07.2.3 (line
  519) *stands*; "Global Constraints" (line 40), in particular line 52 (a `None` value is left out of `RunConfig`'s
  dump).
- **The path to mirror** (first design section 12 row f): phase 06's commits that threaded `checks`: `bbde19f3`
  (`StartRun.checks`), `54939cff`, `92b1b996`, `48736117`, `93b04947`, `39843171` (`_arguments`, the run services, the
  detached services, the three preflights, the CLI).

## What exists (read in the code, base `d9033235`)

- `RunConfig.task_edits: dict[str, Any] | None = None` (`unlit/modules/runs/domain/models.py:178`), dropped from every
  dump when `None` (the serializer at line 187 pops `check` and `task_edits`).
- `RecordedSettings.task_edits: dict[str, Any] | None = None` (`unlit/modules/runs/domain/settings.py:99`), filled by
  `new_run_settings` from the profile and by `resumed_run_settings` from the recorded run. So `RunSettled.settings`
  already holds the edits a new run should start with.
- Nothing below the settings carries them: `StartRun` (`unlit/modules/runs/contract/commands.py:46-73`) ends with
  `checks`; `_arguments` (`unlit/modules/runs/application/controller.py:362-374`) ends with `"checks"`; every run
  service, both detached services and the three preflights take `checks: CheckConfig | None = None` and nothing for
  the edits; `unlit/cli/commands/run.py:218` builds `StartRun(..., checks=settled.settings.check)`.
- `BoardPreflightService` takes no `checks`; the board's run rows are written by the milestone preflight it hands each
  milestone to.
- `MilestonePreflightService`'s resume branch (`milestone_preflight_service.py:140-150`) `model_copy`s the loaded
  config, so a resume already keeps the recorded `task_edits`.

## Behavior

The edits are an opaque mapping here: no service reads a key of it, checks it or changes it. Every step below is the
one 06 took for `checks`, put beside it.

### 1. `StartRun.task_edits` (first design 9.2, line 340)

- A new last field, `task_edits: Mapping[str, object] | None = None`, after `checks`.
- The docstring says what it is (the task edits the run records, or `None` for none) and adds `task_edits` to the list
  of run-only values a dry run does not read.
- A dry run reads it no more than it reads `checks`: a preview with edits equals the preview without.

### 2. `_arguments` (first plan line 593)

- `_arguments(cmd)` carries `"task_edits": cmd.task_edits`, after `"checks"`. It therefore reaches the card, story,
  milestone and board run services and the three detached starts and the detached board, as `checks` does.

### 3. The run services and the detached services

Each of these gains a keyword `task_edits: Mapping[str, object] | None = None` beside `checks`, and passes it on
exactly where it passes `checks`:

| Service | Method(s) | Passes it to |
|---|---|---|
| `CardRunService` | `run` | `CardPreflightService.preflight` |
| `StoryRunService` | `run` | `StoryPreflightService.preflight` |
| `MilestoneRunService` | `run`, `run_async` | `MilestonePreflightService.preflight` (fresh branch) |
| `BoardRunService` | `run`, `engine` | each milestone's `run_async`, through the `given` dict |
| `DetachRunService` | `card`, `story`, `milestone` | the matching preflight, as the foreground service does |
| `DetachBoardService` | `run` | `BoardRunService.engine` in the child's body |

A docstring that lists the inputs a service hands on names `task_edits` beside the checker.

### 4. The three preflights write it into the run row (first design 9.2, line 340)

- `CardPreflightService.preflight`, `StoryPreflightService.preflight` and `MilestonePreflightService.preflight` gain
  `task_edits: Mapping[str, object] | None = None`.
- A fresh run's `RunConfig` is built with `task_edits=None if task_edits is None else dict(task_edits)`: the row holds
  a plain dict equal to the mapping given, not the caller's object.
- With none given, the row's `config.task_edits` is `None` and its JSON dump has no `task_edits` key (already true of
  `RunConfig`; this card proves it end to end through each service).
- `MilestonePreflightService`'s resume does not read `task_edits` and keeps the recorded value, whatever is given, as
  it does for `checks` (first design 8, point 2, line 296; revised design line 307). The docstring says so beside the
  checker.

### 5. The command line (first plan line 580)

- `unlit/cli/commands/run.py` builds `StartRun(..., task_edits=settled.settings.task_edits)` beside
  `checks=settled.settings.check`, so a new run records the profile's edits. No flag is added; no help text changes.

### Error paths

None new. The edits are not validated here (validation is `settle`'s, card 07.3.1). Every existing refusal of every
service is unchanged and is raised before anything that touches the edits.

## Contracts that hold (revised design section 11, line 374)

- **No declaration, no difference.** With no `[workflow]` table `settled.settings.task_edits` is `None`, every service
  passes `None`, and the stored run row is byte for byte today's (no `task_edits` key). Nothing under
  `unlit/modules/workflow/adapters/bundles/` changes; no digest, brief, event or help text changes.
- Nothing under `unlit/bootstrap/` changes. Nothing under `tests/scenario/` is touched.
- No new file. No `#` comments; docstrings state the contract only.

## Tests

Written first. Each new row fails on the untouched code (an unexpected keyword `task_edits`, or a row without it) and
passes after. `EDITS = {"name": "task", "remove": ["validate_plan"]}`.

**Integration tier** (`tests/modules/runs/application/services/`, through the fakes in `tests/fakes/`): each is a
service wired to fakes, which is where this repository tests a service (`AGENTS.md`, `docs/project/testing.md`).

| File | Test | Adds |
|---|---|---|
| `test_card_preflight_service.py` | new `test_a_card_run_records_its_task_edits` beside `test_a_card_run_records_its_checker` (line 229) | given `EDITS` → `config.task_edits == EDITS`; none given → `None` and no `task_edits` key in the JSON dump |
| `test_story_preflight_service.py` | new `test_a_story_run_records_its_task_edits` beside line 233 | the same two |
| `test_milestone_preflight_service.py` | new `test_a_fresh_run_records_its_task_edits`, `test_a_resume_keeps_the_recorded_task_edits`, `test_a_resume_of_a_run_without_task_edits_stays_without_them`, beside lines 210-237 | fresh records; a resume given other edits, or none, keeps the recorded ones; a resume of a run without edits given `EDITS` stays `None` with no key in the dump |
| `test_card_run_service.py` | one row `{"task_edits": EDITS} → RunConfig(task_edits=EDITS)` in `test_the_driver_is_built_once_from_the_recorded_started_run` (line 259-271) | the `no-timeout` row (`{} → RunConfig()`) is the "none given" row |
| `test_story_run_service.py` | one row in `test_the_supervisor_is_built_once_from_the_recorded_started_run_row` (line 141-154) | its `defaults` row is the "none given" row |
| `test_milestone_run_service.py` | one row `({"task_edits": EDITS}, {"task_edits": EDITS}, ((), False))` in `test_every_run_input_reaches_the_recorded_run` (line 155-175) | a separate assertion for none given, since `model_dump(include=...)` of a dropped key is `{}`: a new `test_a_run_without_task_edits_records_no_task_edits_key` |
| `test_board_run_service.py` | `test_every_run_argument_reaches_each_milestone` (line 125-150) passes `task_edits=EDITS`; `common` gains `"task_edits": EDITS`; a line `[run.config.task_edits for run in rig.runs()] == [EDITS] * 4` | the forwarding of the board |
| `test_detach_run_service.py` | `EVERY_ARGUMENT` (line 49) gains `"task_edits": EDITS`; `test_every_run_argument_reaches_the_card_preflight` also compares `recorded.config.task_edits`; new `test_a_detached_run_records_its_task_edits_in_the_parent` (card, story, milestone) beside line 224 | the detached starts |
| `test_detach_board_service.py` | `EVERY_ARGUMENT` (line 34) gains `"task_edits": EDITS` | the board child forwards it |

**Integration tier, through the controller** (`tests/modules/runs/application/test_run.py`): the path from `StartRun`
through `_arguments` to the row; the controller is a service, tested the same way.

- `test_the_task_edits_reach_the_recorded_run` (card, story, milestone, board), beside
  `test_the_checker_reaches_the_recorded_run` (line 650).
- `test_the_task_edits_reach_a_detached_run_s_record` (card, story, milestone), beside line 662.
- `test_a_run_without_task_edits_records_no_task_edits_key` (card, story, milestone, board), beside line 674.
- `RUN_ONLY` (line 685) gains `"task_edits": EDITS`, so `test_a_dry_run_reads_no_run_only_value` proves a dry run
  ignores it.

**Unit tier** (`tests/modules/runs/contract/test_commands.py`): the contract's shape is a pure record.

- `FIELDS` gains `"task_edits"` last; the defaults assertion gains `first.task_edits` → `None`.

**Rendering tier** (`tests/cli/commands/test_run.py`): the CLI builds the command from the settled values.

- A new row in `test_the_settled_values_reach_run`: `CARD_ARGS` with
  `RunSettled(ROOT, RecordedSettings(task_edits=EDITS), "main")` sends
  `StartRun(RunCard("c1", "m9"), ROOT, "main", task_edits=EDITS)`, id `task-edits`. The existing rows stay as they
  are: their `RecordedSettings` has no edits and `StartRun`'s default is `None`.

### Pins that turn

These existing assertions list every field or every argument, so adding one turns them. Each is extended (a key or a
field added), never loosened. Neither card nor plan names them; the commit message names them, as `d9033235` did:

- `tests/modules/runs/contract/test_commands.py::test_start_run_defaults_and_field_order` (`FIELDS`, the defaults).
- `tests/modules/runs/application/services/test_board_run_service.py::test_every_run_argument_reaches_each_milestone`
  (the board's `given` now has a `task_edits` key; `common` gains it).

- `tests/modules/runs/application/services/test_detach_board_service.py::test_the_board_child_forwards_every_run_argument_to_each_milestone`
  (it compares each milestone's whole call with `EVERY_ARGUMENT`, so `EVERY_ARGUMENT` gains `"task_edits": EDITS`).

`EVERY_ARGUMENT` in `test_detach_run_service.py` and `RUN_ONLY` do not turn on their own (the extra key is defaulted);
they are extended so the tests cover the new argument. Any other red test means something is wrong: stop and say so.

## Plan handoff

The planner writes one plan in the writing-plans format, with these constraints copied into its Global Constraints:

- Gates: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`; all three green at the end.
- `export TMPDIR=/home/mtts/.cache/ur-tmp` before a test run; never `unlit run` or `unlit resume` against the real
  board.
- No `#` comments in `unlit/` or `tests/`; docstrings state the contract only.
- `tests/scenario/` is frozen; `/home/mtts/Code/agent-manager-pin` is read, never edited.
- No new file; nothing in `unlit/bootstrap/` changes; no file under `unlit/modules/workflow/adapters/bundles/` changes.
- Only the three pins above turn; never weaken or delete an assertion.

Suggested tasks (a reviewer could reject one and approve the next):

The order is bottom up: `_arguments` splats its keys into every run service, so it cannot carry `task_edits` before
the services accept it. Each task leaves the suite green.

1. The three preflights record the edits (preflight tests first).
2. Every run service, detached service and the board pass them on (service-table rows, board forwarding, detach tests;
   the two board pins turn here).
3. `StartRun.task_edits`, `_arguments` and the CLI, with the contract test (its pin turns here), the CLI row and the
   controller tests in `test_run.py`.

Commit message (one commit, or one per task with the same prefix):
`runs: every run service hands the task edits to its preflight`.

### Review Focus seeds

1. **A resume never takes new edits.** A milestone resume given other edits, or none, keeps the recorded ones (the
   milestone preflight tests above).
2. **No declaration, no key.** A run with no edits stores no `task_edits` key, through every target, foreground and
   detached.
3. **The board's child forwards them.** The detached board child hands the edits to each milestone it runs.
4. **A dry run ignores them.** `RUN_ONLY` with the edits previews as without.
5. **The row holds its own copy.** A preflight given a non-`dict` mapping (for example `types.MappingProxyType(EDITS)`)
   stores a `dict` equal to it; a test in `test_card_preflight_service.py` pins it.

## Out of scope

- The digests (`WorkflowSteps.workflow_digests`, first design 9.2 line 345) and `RunFlagsService.settle`'s refusal of
  malformed edits (line 352): card 07.3.1.
- The walker handing the edits to the walk (line 360): card 07.3.2.
- `--workflow NAME` and choosing a flow (revised design section 8): card 07.3.6.
- The settings and `RunConfig.task_edits` themselves: card 07.2.2, landed.
- `IntegrationService` and `MilestoneEngineService`: Integrate is not a flow (revised design section 15); they read no
  edits.
- Resume commands and relaunch lines: no resume caller passes `checks` and none passes `task_edits`.
- Anything in `unlit/bootstrap/`, `tests/scenario/`, `docs/roadmap.html`, or a `[workflow]` table in this
  repository's `unlit.toml`.
