# 06.2.4 runs: the run command hands its checker to the preflights

Card `fe8db0cf-223c-48e3-a155-ffb294b28fb7`, subtask of story S2 (`ed6f3b7a`), blocked by 06.2.3 (present in this
checkout: `RunConfig.check` in `unlit/modules/runs/domain/models.py`; the card, story and milestone preflights take
`checks: CheckConfig | None = None` and write it into the recorded `RunConfig`; `RecordedSettings.check` in
`unlit/modules/runs/domain/settings.py`).

Parent spec: `git show m06-spec:docs/superpowers/specs/2026-12-08-phase-06-checker-loop-design.md` (called "M06"
below). Parent plan: `git show m06-spec:docs/superpowers/plans/2026-12-08-phase-06-checker-loop.md`, part "06.2.3"
(lines 208-226); card 06.2.3 took its `RunConfig` and preflight lines, this card takes the rest: the `StartRun`,
controller, service and command lines.

## 1. What this card delivers

The checker a new run settles on (`RunSettled.settings.check`) travels from `unlit run` down to the preflight that
records the run, so the recorded run row's `config.check` is that checker; every place that carries
`max_limit_wait_hours` from the command to a preflight carries `checks` beside it.

- `StartRun` gains `checks: CheckConfig | None = None`.
- The controller hands `cmd.checks` as `checks` to whichever run service or detach service starts the run.
- The card, story, milestone and board run services and the detach run and detach board services each take
  `checks: CheckConfig | None = None` and hand it on, until it reaches a preflight's `checks` argument.
- `unlit run` builds its `StartRun` with `checks=settled.settings.check`.

Nothing reads `RunConfig.check` after this card, and with no checker configured nothing observable changes.

## 2. Inherited constraints

| Constraint | Source |
|---|---|
| "`StartRun.checks: CheckConfig \| None = None`, passed by `unlit run` from the settled settings, carried by `_arguments` to every run service and written by the three preflights into `RunConfig.check`" | M06 §7.2, third point (lines 276-277) |
| A new run takes the profile's checker; a resume keeps the run's recorded one and reads no profile | M06 §7.2, second point (lines 274-275) |
| A `RunConfig` whose `check` is `None` dumps with no `check` key; this keeps the `run_upsert` event and the stored row of a run with no checker identical to today's | M06 §7.2, fourth point (lines 278-280) |
| There is no flag of `run` or `resume` for the checker | M06 §7.1 (line 268); §12 question 5; §13 (line 403) |
| A run with no checker configured behaves exactly as today: same phases, digests, events, stored run row, binding table | M06 §1 (lines 30-31) |
| No checker, no difference: "a `RunConfig` dump has no new key; no event is added" | M06 §9, first point (lines 320-322) |
| The envelope, exit codes, event line and its ten kinds are untouched | M06 §9, second point (line 323) |
| The recordings stay as they are; nothing under `tests/scenario/` is edited; no replay expectation is added | M06 §9, third point (line 325) |
| The tests this milestone turns are exact pins of a table that grows; any other red test means something is wrong | M06 §9, fourth point (lines 326-331) |
| `runs` tests: "each run service hands `checks` to its preflight" | M06 §10, `tests/modules/runs/` row (line 347) |
| The engine names no checker: no `xarch` under `unlit/` | M06 §1 (lines 27-28) |

## 3. Observable behavior

### 3.1 `StartRun.checks` (`unlit/modules/runs/contract/commands.py`)

- `StartRun` gains one field, last (after `max_limit_wait_hours`): `checks: CheckConfig | None = None`. `CheckConfig`
  is imported from `unlit.modules.runs.domain.published`, as `IsolationRequest` and `Launcher` are.
- `StartRun(target, root, base_branch).checks is None`.
- The docstring names it: `checks` is the checker the run records, or `None` for none; and `checks` joins the list of
  run-only values a dry run does not read.
- `SettleRun` and `ResumeRun` are unchanged.

### 3.2 The controller (`unlit/modules/runs/application/controller.py`)

- `_arguments(cmd)` holds `"checks": cmd.checks`, so both `_started` (foreground) and `_detach` hand it to the service
  of the target's kind: card, story, milestone, board; detached card, story, milestone, board.
- `_previewed` (dry run) does not read it: a dry run's preview with a `checks` given equals one without, and records
  nothing.
- `resume` is unchanged: a resume keeps the run row's own `check` (06.2.3 made the milestone preflight and
  `resumed_run` keep it).

### 3.3 The run services (`unlit/modules/runs/application/services/`)

Each method below gains a keyword-only parameter `checks: CheckConfig | None = None`, placed right after
`max_limit_wait_hours`, and hands it on unchanged. Omitted, it is `None`, which is what each preflight records today.

| Service, method | Hands `checks` to |
|---|---|
| `CardRunService.run` (`card_run_service.py`) | `CardPreflightService.preflight(checks=...)` |
| `StoryRunService.run` (`story_run_service.py`) | `StoryPreflightService.preflight(checks=...)` |
| `MilestoneRunService.run` and `MilestoneRunService.run_async` (`milestone_run_service.py`) | `MilestonePreflightService.preflight(checks=...)` (in `run_async` through the same `partial` that carries `max_limit_wait_hours`) |
| `BoardRunService.run` (`board_run_service.py`) | `BoardRunService.engine(checks=...)` |
| `BoardRunService.engine` | every milestone, through the `given` mapping, so each `run_async` call gets `checks` |
| `DetachRunService.card`, `.story`, `.milestone` (`detach_run_service.py`) | the matching preflight, in the parent, before the child is detached |
| `DetachBoardService.run` (`detach_board_service.py`) | `BoardRunService.engine(checks=...)` in the child's body |

- **Fresh run.** The recorded run's `config.check` equals the `checks` the start was given, for each target kind,
  foreground or detached; a board run records it in every milestone's run.
- **No checker.** With `checks` omitted or `None`, the recorded config's `check` is `None` and its dump
  (`model_dump()`, `model_dump(mode="json")`) has no `check` key.
- **Refusals.** Every refusal, its order and its text are unchanged; `checks` is never validated beyond its type and
  never read before a preflight.
- **Docstrings.** Each touched docstring that lists what is recorded or handed on names the checker (e.g. the story
  service's "...harness timeouts and limit wait" gains "and checker"); "run arguments" in the board services covers
  `checks` with no change of wording needed beyond that.
- `BoardPreflightService`, `run_flags_service.py`, `application/logic/new_run_settings.py`,
  `application/logic/resumed_run_settings.py`, the resume services and the detached child engines (which take only
  `commands` and `allow_no_verification`) are unchanged.

### 3.4 `unlit run` (`unlit/cli/commands/run.py`)

- The `StartRun` built for a settled run carries `checks=settled.settings.check`, beside
  `max_limit_wait_hours=settled.settings.max_limit_wait_hours`, for every target, with or without `--detach` or
  `--dry-run`.
- No option is added, no help text changes, no output changes.

### 3.5 No checker, no difference

This repository's `unlit.toml` has no `[check]` table (M06 §12 question 2), so `settled.settings.check` is `None`
for every run here: the stored row, the `run_upsert` event, `unlit status`, `unlit logs`, every envelope and every
replay are byte for byte what they are today.

## 4. Where the card, the plan and the code differ

- **The plan's part "06.2.3" names both cards' work**; M06 does not split it. This spec follows the card: 06.2.3 took
  `RunConfig` and the preflights, this card the rest.
- **The card asks for a test row of "a detached run".** The existing pin `test_the_limit_wait_reaches_a_detached_run_s_record`
  in `tests/modules/runs/application/test_run.py` covers a detached card, story and milestone; this card follows it.
  A detached board is covered through `DetachBoardService` (§5, test 8), as its limit wait is today.
- **Two existing tests turn red that M06 §9 does not list**, both exact pins of a table that grows by this card's one
  field or key, the category §9 describes:
  - `tests/modules/runs/contract/test_commands.py::test_start_run_defaults_and_field_order`: `FIELDS` is the exact
    ordered field list of `StartRun`. It gains `"checks"` last, and the defaults tuple gains `first.checks` / `None`.
  - `tests/modules/runs/application/services/test_board_run_service.py::test_every_run_argument_reaches_each_milestone`
    compares the exact keyword arguments each milestone receives. The `run_board(...)` call and `common` both gain
    `checks=CHECK` / `"checks": CHECK`.
  Each is extended, never weakened; the report names both. Any other red test stops the work.
- Helpers that build a service with every argument (`EVERY_ARGUMENT` in `test_detach_run_service.py` and
  `test_detach_board_service.py`) grow by `"checks": CHECK`, as the card says; the tests that use them then also prove
  the checker reaches the record.

## 5. Tests (written first; each fails for the right reason, then passes)

`CHECK` is a `CheckConfig(commands=["uv run pytest -q"], max_fixes=3, protected=["tests/x.py"])` built in each test
file (the convention of `test_card_preflight_service.py`); no `xarch` in any value. `tests/cli/commands/test_run.py` and
`tests/modules/runs/contract/test_commands.py` import `CheckConfig` from `unlit.modules.runs.contract` (the CLI tier may
not import `domain/`). Tests reach no private name,
assert nothing on the wall clock, skip nothing. Tiers are as `uv run xarch where` gives them.

| # | File | Tier | Why that tier | Test |
|---|---|---|---|---|
| 1 | `tests/modules/runs/application/test_run.py` | integration | driven through the real controller over fakes; it proves the whole path from `StartRun` to the record | `test_the_checker_reaches_the_recorded_run`, one row per target (card, story, milestone, board, as `test_the_limit_wait_reaches_the_recorded_run`): `controller(rig).run(start(target, checks=CHECK))`, then `rig.runs()[0].config.check == CHECK`. Fails before the code (`StartRun` has no `checks`). |
| 2 | same | integration | same | `test_the_checker_reaches_a_detached_run_s_record`: card, story, milestone with `detach=True`, the same assertion. |
| 3 | same | integration | same | `test_a_run_without_a_checker_records_no_check_key`: the same four targets started with no `checks`; `"check" not in rig.runs()[0].config.model_dump(mode="json")` and `rig.runs()[0].config.check is None`. Passes before and after: the pin of M06 §9. |
| 4 | same | integration | same | `RUN_ONLY` of `test_a_dry_run_reads_no_run_only_value` gains `"checks": CHECK`: a dry run with a checker previews what one without previews. |
| 5 | `tests/cli/commands/test_run.py` | rendering | the command is driven against a fake controller; what it proves is the `StartRun` it sends | `FULL`'s `RecordedSettings` gains `check=CHECK` and the `every-settled-value` row's expected `StartRun` gains `checks=CHECK` in `test_the_settled_values_reach_run`; plus a row `checker-with-detach` (`[*CARD_ARGS, "--detach"]`, settled with `check=CHECK`, sent `StartRun(..., detach=True, checks=CHECK)`). The rows with `SETTLED` keep `checks` `None`. Fails before the code (the command sends no checker). |
| 6 | `tests/modules/runs/contract/test_commands.py` | integration | the folder's tier | `test_start_run_defaults_and_field_order` extended as §4 says. |
| 7 | `tests/modules/runs/application/services/test_card_run_service.py`, `test_story_run_service.py`, `test_milestone_run_service.py` | integration | a service over fakes, the folder's tier; M06 §10 "each run service hands `checks` to its preflight" | a `checker` row in each existing parametrized table beside its `max-limit-wait` row: card `({"checks": CHECK}, RunConfig(check=CHECK))`; story `({"checks": CHECK}, RunConfig(max_concurrent_stories=1, story_id=A, check=CHECK))`; milestone `({"checks": CHECK}, {"check": CHECK.model_dump()}, ((), False))`. |
| 8 | `tests/modules/runs/application/services/test_detach_run_service.py`, `test_detach_board_service.py` | integration | same | `EVERY_ARGUMENT` gains `"checks": CHECK` in both. In the run file, `test_every_run_argument_reaches_the_card_preflight` also asserts `recorded.config.check == CHECK`, and `test_a_detached_run_records_its_checker_in_the_parent` (card, story, milestone) mirrors the limit-wait test. In the board file the existing exact-kwargs test then proves each milestone receives `checks`. |
| 9 | `tests/modules/runs/application/services/test_board_run_service.py` | integration | same | `test_every_run_argument_reaches_each_milestone` extended as §4 says. |

After the gates, run `uv run pytest tests/scenario/test_replay_runs.py -q -k "one_card_run or wiring_card_run"` and
report what it printed; it must stay green with no edit under `tests/scenario/`. A replay that differs because of this
card stops the work: M06 §9 expects none.

## 6. Error paths

- A `CheckConfig` that breaks its own rules cannot be built, so it never reaches `StartRun`.
- No service, controller path or command gains a refusal; every existing refusal keeps its order and text.
- A run whose preflight refuses records nothing, with or without `checks`, as today.

## 7. Out of scope

- Anything that reads `RunConfig.check`: the walker, the digests by cap, the check after Integrate (story S3).
- `resume` and `ResumeRun`: a resume keeps the run row's own value (06.2.3).
- A `--check` flag, a help text change, a `[check]` table in this repository's `unlit.toml`.
- `RunConfig`, the preflights (06.2.3); the profile and `RecordedSettings` (06.2.1, 06.2.2).
- Any change under `unlit/bootstrap/`, `unlit/modules/runstore/`, `unlit/modules/workflow/`, `tests/scenario/`.
- `docs/project/engine-deviations.md`: no deviation (with `checks=None` nothing differs).

## 8. Gates

`uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`, all green. No `#` comments; docstrings state
the contract only; `xarch` written nowhere under `unlit/`. No new file, so no placement question.
