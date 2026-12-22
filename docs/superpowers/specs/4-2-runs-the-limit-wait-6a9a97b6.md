# 4.2 runs: the limit wait defaults to five hours — design

## 0. Step limit rule (read first)

In every step of this card (spec, plan, implement, review) never run the whole suite (no `uv run pytest -q -n 4`) and
never a whole folder such as `tests/` or `tests/modules`. A step has a 30-minute limit, and the whole suite with the
run's temp folder on disk does not fit in it. Run only the five test files this spec names (section 5), plus
`uv run ruff check` and `uv run xarch check --strict`. The run's own verify step runs the full gate after review. The
reviewer does not run the suite either.

The plan must open with this exact first line:

`STEP LIMIT: never run the whole suite or whole folders in implement or review; run only the named tests, ruff and xarch; the verify step runs the gate.`

## 1. What it delivers

With no `--max-limit-wait` flag, a new run records `max_limit_wait_hours = 5.0` instead of `0.0`, so a harness usage
limit is waited out for up to five hours instead of escalating at once. The help of `unlit run --max-limit-wait` says
so. `--max-limit-wait 0` still records `0.0` and never waits. A run already recorded with `0.0` keeps `0.0`.

Inherited from the parent design `docs/superpowers/specs/2026-12-16-m08-run-ergonomics-recut-design.md` (branch
`docs/m08-recut-spec`):

- Section 7, line 173: `DEFAULT_MAX_LIMIT_WAIT_HOURS` (`runs/domain/models.py`) goes from `0.0` to `5.0`.
- Section 7, lines 180-181: `--max-limit-wait 0` (or a recorded 0) never waits, as today; the help says
  `The default 5 waits up to five hours`.
- Section 7, lines 185-186: a service's own parameter default `max_limit_wait_hours: float = 0.0` is not touched; the
  settled value always comes from `new_run_settings` or the run record.
- Section 13, question 14, line 564: a run recorded with 0 keeps 0 on resume unless the option is given; no recorded
  run is rewritten.
- Section 2, line 37: the owner (12-09) set the default to 5 hours.
- Plan `docs/superpowers/plans/2026-12-16-m08-run-ergonomics-recut.md`, Task 4.2 (lines 363-386) and Global
  Constraints (lines 20-41), including `DEFAULT_MAX_LIMIT_WAIT_HOURS = 5.0` verbatim.

## 2. Observable behavior

1. `DEFAULT_MAX_LIMIT_WAIT_HOURS == 5.0` (`unlit/modules/runs/domain/models.py`). Its docstring states the new
   contract: the longest wait for a usage-limit reset when no flag sets it, five hours.
2. `RunConfig().max_limit_wait_hours == 5.0`, and `RunConfig.model_validate({}).max_limit_wait_hours == 5.0`: a stored
   run payload that lacks the key loads 5.0.
3. A stored `RunConfig` payload that holds `"max_limit_wait_hours": 0.0` loads as `0.0` (recorded runs are not
   rewritten; section 13 q.14). The same holds for `RecordedSettings`.
4. `RecordedSettings().max_limit_wait_hours == 5.0`, and `RecordedSettings.model_validate({})` dumps
   `"max_limit_wait_hours": 5.0`.
5. `new_run_settings(SettingFlags(), ProfileValues()).max_limit_wait_hours == 5.0`; with
   `SettingFlags(max_limit_wait_hours=0.0)` it is `0.0` (a given 0 wins, `first_given` treats only `None` as absent).
6. Settling a run (`SettleRun` with no `max_limit_wait_hours`) answers `RunSettled` whose settings hold `5.0`; with
   `max_limit_wait_hours=0.0` they hold `0.0`.
7. `unlit run --help` shows the help of `--max-limit-wait`, verbatim:
   `Hours a phase may wait for a harness usage limit to reset before it escalates; a wait does not use up an attempt. The default 5 waits up to five hours: to the stated reset, else an hour at a time. 0 never waits. Recorded in the run and kept on resume.`
8. Bounds are unchanged: a negative, `nan` or `inf` limit wait is still a validation error; `--max-limit-wait` keeps
   `min=0`.

Error paths: none new. The only refusals are the existing bounds of item 8.

## 3. What does not change

- Every service's own `max_limit_wait_hours: float = 0.0` parameter default (board/card run services,
  `contract/commands.py`, workflow `dispatch.py`). `tests/modules/runs/application/services/test_board_run_service.py`
  keeps expecting `[0.0, 0.0]` from those defaults.
- `RecordedSettings.max_limit_wait_hours` field docstring (`settings.py:98`) already states the contract ("0 never
  waits") and stays; `RunConfig.max_limit_wait_hours` docstring (`models.py:184`) likewise.
- `new_run_settings` code: it already reads the constant.
- `SCHEMA_VERSION` stays 1; no workflow digest changes; nothing under `tests/scenario/` or `tests/recordings/`.

## 4. Out of scope

- Rewriting recorded runs (a run recorded with 0.0 keeps it).
- The README (task 12.2).
- `MAX_LIMIT_WAITS`, `UNKNOWN_RESET_RETRIES`, `UNKNOWN_RESET_BACKOFF` (task 4.1, already merged at `5a20afa0`).
- `unlit resume --max-limit-wait` (story 2 / section 5 of the parent design).
- The section in `docs/project/engine-deviations.md` "A usage limit is waited out by default" (parent section 15,
  item 4: written by story 12).
- The near-limit flag (task 4.3).

## 5. Tests

All are unit tier: each drives pure domain models, a pure logic function, the settle use case over the repository's
wired fakes of the edges, or the Typer app's `--help`; none needs a process or a real harness. Run only these files.

`tests/modules/runs/domain/test_models.py` (unit: pydantic model defaults and loading)

- Rename `test_run_config_max_limit_wait_defaults_to_never_waiting_and_is_bounded_below` to
  `test_run_config_max_limit_wait_defaults_to_five_hours_and_is_bounded_below`; assert
  `RunConfig().max_limit_wait_hours == 5.0`. Update the row naming it in
  `docs/project/engine-test-map/test_models.md:116` (its third column takes the new name; the `am` column stays).
- `test_a_recorded_run_config_keeps_its_own_max_limit_wait`: `RunConfig.model_validate({}).max_limit_wait_hours == 5.0`,
  and add `RunConfig.model_validate({"max_limit_wait_hours": 0.0}).max_limit_wait_hours == 0.0` (a stored 0.0 loads
  0.0).
- `test_a_run_config_payload_without_a_key_loads_its_default`: the `max_limit_wait_hours` row expects `5.0`, id
  `a payload without max_limit_wait_hours loads five hours`.
- `TODAYS_CONFIG_DUMP["max_limit_wait_hours"]` becomes `5.0` (it is the dump of a default `RunConfig`).

`tests/modules/runs/domain/test_settings.py` (unit: settings model)

- `test_the_built_in_defaults`: the tuple starts with `5.0`.
- `test_an_empty_payload_loads_as_the_built_in_defaults`: `"max_limit_wait_hours": 5.0`.
- Add `test_recorded_settings_wait_five_hours_by_default_and_keep_a_stored_zero`:
  `RecordedSettings().max_limit_wait_hours == 5.0` and
  `RecordedSettings.model_validate({"max_limit_wait_hours": 0.0}).max_limit_wait_hours == 0.0`.

`tests/modules/runs/application/logic/test_new_run_settings.py` (unit: pure logic)

- Add `test_no_limit_wait_flag_waits_five_hours`:
  `new_run_settings(SettingFlags(), ProfileValues()).max_limit_wait_hours == 5.0`. The existing
  `limit-wait-zero-given` row already pins flag 0 → 0.0 and stays.

`tests/modules/runs/application/test_settle.py` (unit: use case through `wired`)

- Add `test_a_settle_without_the_flag_waits_five_hours_and_a_zero_flag_never_waits`, over `wired_over({})`:
  settle `SettleRun(REPO, card="c1", branch_prefix="m3")` → settings `max_limit_wait_hours == 5.0`; settle with
  `max_limit_wait_hours=0.0` → `0.0`. Use the same call the file's table test uses to settle.

`tests/cli/commands/test_run.py` (unit: CLI help rendering)

- Add a `LIMIT_WAIT_HELP` constant holding the verbatim text of section 2 item 7, and include it in the `texts` of
  `test_the_option_help_texts` (compared after `_plain()`, as the other constants).

Failure before the change: `assert 0.0 == 5.0` (and the help pin absent from the output).

## 6. Files

- Modify: `unlit/modules/runs/domain/models.py` (constant and its docstring), `unlit/cli/commands/run.py` (the help of
  `--max-limit-wait`).
- Modify tests: the five files of section 5.
- Modify: `docs/project/engine-test-map/test_models.md` (the renamed test's row).

Well under 300 changed lines.

## 7. Constraints (every card of M08)

- Gates: `uv run pytest -q -n 4`, `uv run ruff check`, `uv run xarch check --strict` (the full pytest gate is the
  verify step's, per section 0).
- No `#` comments in `unlit/` or `tests/`; docstrings state the contract only.
- No new `Fake*` class; tests fake only the edges; no wall-clock assertions.
- A renamed test updates every row of `docs/project/engine-test-map/` that names it, in this card.
- Commit message: `feat(runs): the usage-limit wait defaults to five hours`.
