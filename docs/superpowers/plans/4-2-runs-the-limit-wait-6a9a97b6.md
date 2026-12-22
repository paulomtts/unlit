STEP LIMIT: never run the whole suite or whole folders in implement or review; run only the named tests, ruff and xarch; the verify step runs the gate.

# 4.2 runs: the limit wait defaults to five hours — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A new run with no `--max-limit-wait` flag records `max_limit_wait_hours = 5.0` (waits up to five hours for a harness usage limit) instead of `0.0`, and the help of `unlit run --max-limit-wait` says so.

**Architecture:** One constant, `DEFAULT_MAX_LIMIT_WAIT_HOURS` in `unlit/modules/runs/domain/models.py`, goes from `0.0` to `5.0`. `RunConfig.max_limit_wait_hours`, `RecordedSettings.max_limit_wait_hours` (`unlit/modules/runs/domain/settings.py:97`) and `new_run_settings` (`unlit/modules/runs/application/logic/new_run_settings.py:72`) already read it, so they follow with no edit. A stored payload that holds `0.0` still loads `0.0` (pydantic only uses a default for a missing key). The CLI help string in `unlit/cli/commands/run.py:109-113` is rewritten. Tests move first (RED), then the two source edits (GREEN), in one commit.

**Tech Stack:** Python 3, pydantic v2, Typer, pytest (parametrized tables with `id`s), `uv`, `ruff`, `xarch`.

**Spec:** `docs/superpowers/specs/4-2-runs-the-limit-wait-6a9a97b6.md` (prepended below, verbatim).

---

## The spec

> # 4.2 runs: the limit wait defaults to five hours — design
>
> ## 0. Step limit rule (read first)
>
> In every step of this card (spec, plan, implement, review) never run the whole suite (no `uv run pytest -q -n 4`) and
> never a whole folder such as `tests/` or `tests/modules`. A step has a 30-minute limit, and the whole suite with the
> run's temp folder on disk does not fit in it. Run only the five test files this spec names (section 5), plus
> `uv run ruff check` and `uv run xarch check --strict`. The run's own verify step runs the full gate after review. The
> reviewer does not run the suite either.
>
> The plan must open with this exact first line:
>
> `STEP LIMIT: never run the whole suite or whole folders in implement or review; run only the named tests, ruff and xarch; the verify step runs the gate.`
>
> ## 1. What it delivers
>
> With no `--max-limit-wait` flag, a new run records `max_limit_wait_hours = 5.0` instead of `0.0`, so a harness usage
> limit is waited out for up to five hours instead of escalating at once. The help of `unlit run --max-limit-wait` says
> so. `--max-limit-wait 0` still records `0.0` and never waits. A run already recorded with `0.0` keeps `0.0`.
>
> Inherited from the parent design `docs/superpowers/specs/2026-12-16-m08-run-ergonomics-recut-design.md` (branch
> `docs/m08-recut-spec`):
>
> - Section 7, line 173: `DEFAULT_MAX_LIMIT_WAIT_HOURS` (`runs/domain/models.py`) goes from `0.0` to `5.0`.
> - Section 7, lines 180-181: `--max-limit-wait 0` (or a recorded 0) never waits, as today; the help says
>   `The default 5 waits up to five hours`.
> - Section 7, lines 185-186: a service's own parameter default `max_limit_wait_hours: float = 0.0` is not touched; the
>   settled value always comes from `new_run_settings` or the run record.
> - Section 13, question 14, line 564: a run recorded with 0 keeps 0 on resume unless the option is given; no recorded
>   run is rewritten.
> - Section 2, line 37: the owner (12-09) set the default to 5 hours.
> - Plan `docs/superpowers/plans/2026-12-16-m08-run-ergonomics-recut.md`, Task 4.2 (lines 363-386) and Global
>   Constraints (lines 20-41), including `DEFAULT_MAX_LIMIT_WAIT_HOURS = 5.0` verbatim.
>
> ## 2. Observable behavior
>
> 1. `DEFAULT_MAX_LIMIT_WAIT_HOURS == 5.0` (`unlit/modules/runs/domain/models.py`). Its docstring states the new
>    contract: the longest wait for a usage-limit reset when no flag sets it, five hours.
> 2. `RunConfig().max_limit_wait_hours == 5.0`, and `RunConfig.model_validate({}).max_limit_wait_hours == 5.0`: a stored
>    run payload that lacks the key loads 5.0.
> 3. A stored `RunConfig` payload that holds `"max_limit_wait_hours": 0.0` loads as `0.0` (recorded runs are not
>    rewritten; section 13 q.14). The same holds for `RecordedSettings`.
> 4. `RecordedSettings().max_limit_wait_hours == 5.0`, and `RecordedSettings.model_validate({})` dumps
>    `"max_limit_wait_hours": 5.0`.
> 5. `new_run_settings(SettingFlags(), ProfileValues()).max_limit_wait_hours == 5.0`; with
>    `SettingFlags(max_limit_wait_hours=0.0)` it is `0.0` (a given 0 wins, `first_given` treats only `None` as absent).
> 6. Settling a run (`SettleRun` with no `max_limit_wait_hours`) answers `RunSettled` whose settings hold `5.0`; with
>    `max_limit_wait_hours=0.0` they hold `0.0`.
> 7. `unlit run --help` shows the help of `--max-limit-wait`, verbatim:
>    `Hours a phase may wait for a harness usage limit to reset before it escalates; a wait does not use up an attempt. The default 5 waits up to five hours: to the stated reset, else an hour at a time. 0 never waits. Recorded in the run and kept on resume.`
> 8. Bounds are unchanged: a negative, `nan` or `inf` limit wait is still a validation error; `--max-limit-wait` keeps
>    `min=0`.
>
> Error paths: none new. The only refusals are the existing bounds of item 8.
>
> ## 3. What does not change
>
> - Every service's own `max_limit_wait_hours: float = 0.0` parameter default (board/card run services,
>   `contract/commands.py`, workflow `dispatch.py`). `tests/modules/runs/application/services/test_board_run_service.py`
>   keeps expecting `[0.0, 0.0]` from those defaults.
> - `RecordedSettings.max_limit_wait_hours` field docstring (`settings.py:98`) already states the contract ("0 never
>   waits") and stays; `RunConfig.max_limit_wait_hours` docstring (`models.py:184`) likewise.
> - `new_run_settings` code: it already reads the constant.
> - `SCHEMA_VERSION` stays 1; no workflow digest changes; nothing under `tests/scenario/` or `tests/recordings/`.
>
> ## 4. Out of scope
>
> - Rewriting recorded runs (a run recorded with 0.0 keeps it).
> - The README (task 12.2).
> - `MAX_LIMIT_WAITS`, `UNKNOWN_RESET_RETRIES`, `UNKNOWN_RESET_BACKOFF` (task 4.1, already merged at `5a20afa0`).
> - `unlit resume --max-limit-wait` (story 2 / section 5 of the parent design).
> - The section in `docs/project/engine-deviations.md` "A usage limit is waited out by default" (parent section 15,
>   item 4: written by story 12).
> - The near-limit flag (task 4.3).
>
> ## 5. Tests
>
> All are unit tier: each drives pure domain models, a pure logic function, the settle use case over the repository's
> wired fakes of the edges, or the Typer app's `--help`; none needs a process or a real harness. Run only these files.
>
> `tests/modules/runs/domain/test_models.py` (unit: pydantic model defaults and loading)
>
> - Rename `test_run_config_max_limit_wait_defaults_to_never_waiting_and_is_bounded_below` to
>   `test_run_config_max_limit_wait_defaults_to_five_hours_and_is_bounded_below`; assert
>   `RunConfig().max_limit_wait_hours == 5.0`. Update the row naming it in
>   `docs/project/engine-test-map/test_models.md:116` (its third column takes the new name; the `am` column stays).
> - `test_a_recorded_run_config_keeps_its_own_max_limit_wait`: `RunConfig.model_validate({}).max_limit_wait_hours == 5.0`,
>   and add `RunConfig.model_validate({"max_limit_wait_hours": 0.0}).max_limit_wait_hours == 0.0` (a stored 0.0 loads
>   0.0).
> - `test_a_run_config_payload_without_a_key_loads_its_default`: the `max_limit_wait_hours` row expects `5.0`, id
>   `a payload without max_limit_wait_hours loads five hours`.
> - `TODAYS_CONFIG_DUMP["max_limit_wait_hours"]` becomes `5.0` (it is the dump of a default `RunConfig`).
>
> `tests/modules/runs/domain/test_settings.py` (unit: settings model)
>
> - `test_the_built_in_defaults`: the tuple starts with `5.0`.
> - `test_an_empty_payload_loads_as_the_built_in_defaults`: `"max_limit_wait_hours": 5.0`.
> - Add `test_recorded_settings_wait_five_hours_by_default_and_keep_a_stored_zero`:
>   `RecordedSettings().max_limit_wait_hours == 5.0` and
>   `RecordedSettings.model_validate({"max_limit_wait_hours": 0.0}).max_limit_wait_hours == 0.0`.
>
> `tests/modules/runs/application/logic/test_new_run_settings.py` (unit: pure logic)
>
> - Add `test_no_limit_wait_flag_waits_five_hours`:
>   `new_run_settings(SettingFlags(), ProfileValues()).max_limit_wait_hours == 5.0`. The existing
>   `limit-wait-zero-given` row already pins flag 0 → 0.0 and stays.
>
> `tests/modules/runs/application/test_settle.py` (unit: use case through `wired`)
>
> - Add `test_a_settle_without_the_flag_waits_five_hours_and_a_zero_flag_never_waits`, over `wired_over({})`:
>   settle `SettleRun(REPO, card="c1", branch_prefix="m3")` → settings `max_limit_wait_hours == 5.0`; settle with
>   `max_limit_wait_hours=0.0` → `0.0`. Use the same call the file's table test uses to settle.
>
> `tests/cli/commands/test_run.py` (unit: CLI help rendering)
>
> - Add a `LIMIT_WAIT_HELP` constant holding the verbatim text of section 2 item 7, and include it in the `texts` of
>   `test_the_option_help_texts` (compared after `_plain()`, as the other constants).
>
> Failure before the change: `assert 0.0 == 5.0` (and the help pin absent from the output).
>
> ## 6. Files
>
> - Modify: `unlit/modules/runs/domain/models.py` (constant and its docstring), `unlit/cli/commands/run.py` (the help of
>   `--max-limit-wait`).
> - Modify tests: the five files of section 5.
> - Modify: `docs/project/engine-test-map/test_models.md` (the renamed test's row).
>
> Well under 300 changed lines.
>
> ## 7. Constraints (every card of M08)
>
> - Gates: `uv run pytest -q -n 4`, `uv run ruff check`, `uv run xarch check --strict` (the full pytest gate is the
>   verify step's, per section 0).
> - No `#` comments in `unlit/` or `tests/`; docstrings state the contract only.
> - No new `Fake*` class; tests fake only the edges; no wall-clock assertions.
> - A renamed test updates every row of `docs/project/engine-test-map/` that names it, in this card.
> - Commit message: `feat(runs): the usage-limit wait defaults to five hours`.

---

## Global Constraints

- STEP LIMIT: never run `uv run pytest -q -n 4`, `tests/`, `tests/modules` or any whole folder. Run only the five named test files, plus `uv run ruff check` and `uv run xarch check --strict`. The run's verify step runs the full gate.
- The five test files, run together with:
  `uv run pytest -q tests/modules/runs/domain/test_models.py tests/modules/runs/domain/test_settings.py tests/modules/runs/application/logic/test_new_run_settings.py tests/modules/runs/application/test_settle.py tests/cli/commands/test_run.py`
  After the test-map edit you may also run the single file `uv run pytest -q tests/architecture/test_map_rows_name_real_tests.py`.
- `DEFAULT_MAX_LIMIT_WAIT_HOURS = 5.0` verbatim.
- The `--max-limit-wait` help, verbatim: `Hours a phase may wait for a harness usage limit to reset before it escalates; a wait does not use up an attempt. The default 5 waits up to five hours: to the stated reset, else an hour at a time. 0 never waits. Recorded in the run and kept on resume.`
- Do not touch any service's own `max_limit_wait_hours: float = 0.0` parameter default (board/card run services, `unlit/modules/runs/contract/commands.py:73`, workflow `dispatch.py`), the field docstrings at `models.py:184` and `settings.py:98`, the code of `new_run_settings`, `SCHEMA_VERSION`, `tests/scenario/` or `tests/recordings/`.
- `--max-limit-wait` keeps `min=0`; negative, `nan`, `inf` stay validation errors.
- No `#` comments in `unlit/` or `tests/`; docstrings state the contract only. No new `Fake*` class; no wall-clock assertions.
- A renamed test updates every row of `docs/project/engine-test-map/` that names it, in this card.
- Lines stay within the ruff line length (keep every new line at or under 120 characters, as the code below is).
- Commit message: `feat(runs): the usage-limit wait defaults to five hours`.

## Review Focus

1. `--max-limit-wait 0` typed on the command line must reach `SettleRun` as `0.0`, not be dropped as falsy to `None` (which would now settle to 5 hours): pinned by the new `max-limit-wait-zero` row of `test_the_flags_reach_settle_as_typed` in Task 1, step 1e.
2. A run recorded before this change with `"max_limit_wait_hours": 0.0` must load `0.0`, not the new default, in both `RunConfig` and `RecordedSettings`: pinned by the added assertion in `test_a_recorded_run_config_keeps_its_own_max_limit_wait` and by `test_recorded_settings_wait_five_hours_by_default_and_keep_a_stored_zero` (Task 1, steps 1a and 1b).
3. A stored run payload that lacks the key (written by an old engine that omitted it) loads five hours: pinned by `RunConfig.model_validate({})` in `test_a_recorded_run_config_keeps_its_own_max_limit_wait` and the `max_limit_wait_hours` row of `test_a_run_config_payload_without_a_key_loads_its_default` (Task 1, step 1a).
4. Service-level callers that pass no value keep their own parameter default `0.0` (spec section 3): already pinned by `tests/modules/runs/application/services/test_board_run_service.py:335` and the preflight tests (`(6.0, 0.0)`); this card does not edit them and does not run them (the verify step does).
5. The help text renders whole in `unlit run --help` despite Rich wrapping and the `min=0` range suffix: pinned by `LIMIT_WAIT_HELP` in `test_the_option_help_texts`, compared after `_plain()` (Task 1, step 1e).

---

### Task 1: The usage-limit wait defaults to five hours

**Files:**
- Modify: `unlit/modules/runs/domain/models.py:53-54`
- Modify: `unlit/cli/commands/run.py:109-113`
- Test: `tests/modules/runs/domain/test_models.py:919-949, 1011-1023`
- Test: `tests/modules/runs/domain/test_settings.py:35-54`
- Test: `tests/modules/runs/application/logic/test_new_run_settings.py` (append after line 69)
- Test: `tests/modules/runs/application/test_settle.py` (append at end)
- Test: `tests/cli/commands/test_run.py:100-104, 156-157, 380-389`
- Modify: `docs/project/engine-test-map/test_models.md:116`

**Interfaces:**
- Consumes: `RunConfig`, `DEFAULT_MAX_LIMIT_WAIT_HOURS` (`unlit.modules.runs.domain.models`); `RecordedSettings`, `SettingFlags`, `ProfileValues` (`unlit.modules.runs.domain.settings`); `new_run_settings(flags: SettingFlags, profile: ProfileValues) -> RecordedSettings`; `SettleRun`, `RunSettled`, `RecordedSettings` (`unlit.modules.runs.contract`); `wired_over(given: dict) -> Wired` and `REPO` in `tests/modules/runs/application/test_settle.py`; `_plain(output: str) -> str` and the `client` fixture in `tests/cli/commands/test_run.py`.
- Produces: `DEFAULT_MAX_LIMIT_WAIT_HOURS == 5.0`; the new `--max-limit-wait` help text. No new names in `unlit/`.

- [ ] **Step 1a: Move `tests/modules/runs/domain/test_models.py`**

Replace lines 924-934 (the bounds test and the recorded test) with:

```python
def test_run_config_max_limit_wait_defaults_to_five_hours_and_is_bounded_below(bad):
    assert RunConfig().max_limit_wait_hours == 5.0
    assert RunConfig(max_limit_wait_hours=0).max_limit_wait_hours == 0
    with pytest.raises(ValidationError):
        RunConfig(max_limit_wait_hours=bad)


def test_a_recorded_run_config_keeps_its_own_max_limit_wait():
    assert RunConfig(max_limit_wait_hours=1).max_limit_wait_hours == 1
    assert RunConfig.model_validate({"max_limit_wait_hours": 6}).max_limit_wait_hours == 6
    assert RunConfig.model_validate({}).max_limit_wait_hours == 5.0
    assert RunConfig.model_validate({"max_limit_wait_hours": 0.0}).max_limit_wait_hours == 0.0
```

(The `@pytest.mark.parametrize("bad", [...])` decorator above it, lines 919-923, stays as it is.)

In the table of `test_a_run_config_payload_without_a_key_loads_its_default`, replace the line

```python
    pytest.param("max_limit_wait_hours", 0.0, id="a payload without max_limit_wait_hours loads zero"),
```

with

```python
    pytest.param("max_limit_wait_hours", 5.0, id="a payload without max_limit_wait_hours loads five hours"),
```

In `TODAYS_CONFIG_DUMP` (around line 1022), replace

```python
    "max_limit_wait_hours": 0.0,
```

with

```python
    "max_limit_wait_hours": 5.0,
```

- [ ] **Step 1b: Move `tests/modules/runs/domain/test_settings.py`**

Replace `test_the_built_in_defaults` (lines 35-38) with:

```python
def test_the_built_in_defaults():
    assert (
        DEFAULT_MAX_LIMIT_WAIT_HOURS, DEFAULT_MAX_CONCURRENT, DEFAULT_ISOLATION, DEFAULT_SPECS_DIR, DEFAULT_PLANS_DIR,
    ) == (5.0, 4, "auto", "docs/superpowers/specs", "docs/superpowers/plans")
```

In `test_an_empty_payload_loads_as_the_built_in_defaults`, replace

```python
        "max_limit_wait_hours": 0.0,
```

with

```python
        "max_limit_wait_hours": 5.0,
```

Directly after `test_an_empty_payload_loads_as_the_built_in_defaults` (after line 54), add:

```python


def test_recorded_settings_wait_five_hours_by_default_and_keep_a_stored_zero():
    assert RecordedSettings().max_limit_wait_hours == 5.0
    assert RecordedSettings.model_validate({"max_limit_wait_hours": 0.0}).max_limit_wait_hours == 0.0
```

- [ ] **Step 1c: Add to `tests/modules/runs/application/logic/test_new_run_settings.py`**

Directly after `test_each_value_falls_to_the_built_in_default_when_neither_sets_it` (line 68-69), add:

```python


def test_no_limit_wait_flag_waits_five_hours():
    assert new_run_settings(SettingFlags(), ProfileValues()).max_limit_wait_hours == 5.0
```

The `limit-wait-zero-given` row of `test_a_given_flag_wins_even_when_it_equals_the_default` stays as it is.

- [ ] **Step 1d: Add to `tests/modules/runs/application/test_settle.py`**

Append at the end of the file:

```python


def test_a_settle_without_the_flag_waits_five_hours_and_a_zero_flag_never_waits():
    runs = wired_over({}).runs

    assert (
        runs.settle(SettleRun(REPO, card="c1", branch_prefix="m3")),
        runs.settle(SettleRun(REPO, card="c1", branch_prefix="m3", max_limit_wait_hours=0.0)),
    ) == (
        RunSettled(REPO, RecordedSettings(max_limit_wait_hours=5.0), "main", "bwrap"),
        RunSettled(REPO, RecordedSettings(max_limit_wait_hours=0.0), "main", "bwrap"),
    )
```

(`RecordedSettings`, `RunSettled`, `SettleRun`, `REPO` and `wired_over` are already imported or defined in the file.)

- [ ] **Step 1e: Move `tests/cli/commands/test_run.py`**

After the `VERIFY_HELP` constant (ends line 103), add:

```python
LIMIT_WAIT_HELP = (
    "Hours a phase may wait for a harness usage limit to reset before it escalates; a wait does not use up an"
    " attempt. The default 5 waits up to five hours: to the stated reset, else an hour at a time. 0 never waits."
    " Recorded in the run and kept on resume."
)
```

In the table of `test_the_flags_reach_settle_as_typed`, directly after the `id="max-limit-wait"` row (lines 156-157), add:

```python
    pytest.param([*MILESTONE_ARGS, "--max-limit-wait", "0"], None,
                 SettleRun(Path("."), milestone="M9", branch_prefix="m9", max_limit_wait_hours=0.0),
                 id="max-limit-wait-zero"),
```

In `test_the_option_help_texts`, replace

```python
        DETACH_HELP, HARNESS_HELP, MAX_CONCURRENT_HELP, BASE_HELP, ISOLATION_HELP, VERIFY_HELP,
```

with

```python
        DETACH_HELP, HARNESS_HELP, MAX_CONCURRENT_HELP, BASE_HELP, ISOLATION_HELP, VERIFY_HELP, LIMIT_WAIT_HELP,
```

- [ ] **Step 1f: Update the test map row**

In `docs/project/engine-test-map/test_models.md`, line 116, replace only the third column's test name (the first, `am`, column stays `test_run_config_max_limit_wait_defaults_to_never_waiting_and_is_bounded_below:1253`). The line becomes:

```
| `test_run_config_max_limit_wait_defaults_to_never_waiting_and_is_bounded_below:1253` | moved | `tests/modules/runs/domain/test_models.py::test_run_config_max_limit_wait_defaults_to_five_hours_and_is_bounded_below` | a table: the `-1` row, plus added rows `nan` and `inf` |
```

Check nothing else names the old test outside old plans and specs:

Run: `grep -rn "never_waiting" docs/project tests unlit`
Expected: only the `am` column of `docs/project/engine-test-map/test_models.md:116`.

- [ ] **Step 2: Run the tests to verify they fail**

Run: `uv run pytest -q tests/modules/runs/domain/test_models.py tests/modules/runs/domain/test_settings.py tests/modules/runs/application/logic/test_new_run_settings.py tests/modules/runs/application/test_settle.py tests/cli/commands/test_run.py`
Expected: FAIL. The default-pinning tests fail with `assert 0.0 == 5.0` (or a dict/tuple diff showing `'max_limit_wait_hours': 0.0` against `5.0`), among them `test_run_config_max_limit_wait_defaults_to_five_hours_and_is_bounded_below`, `test_a_recorded_run_config_keeps_its_own_max_limit_wait`, the `five hours` row of `test_a_run_config_payload_without_a_key_loads_its_default`, `test_a_config_without_a_checker_dumps_without_the_key`, `test_the_built_in_defaults`, `test_an_empty_payload_loads_as_the_built_in_defaults`, `test_recorded_settings_wait_five_hours_by_default_and_keep_a_stored_zero`, `test_no_limit_wait_flag_waits_five_hours`, `test_a_settle_without_the_flag_waits_five_hours_and_a_zero_flag_never_waits`; and `test_the_option_help_texts` fails (`[..., False]`). The `max-limit-wait-zero` row already passes (it pins existing behaviour).

- [ ] **Step 3: Change the constant**

In `unlit/modules/runs/domain/models.py`, replace lines 53-54:

```python
DEFAULT_MAX_LIMIT_WAIT_HOURS = 0.0
"""The longest wait for a usage-limit reset when no flag sets it: 0, never wait."""
```

with

```python
DEFAULT_MAX_LIMIT_WAIT_HOURS = 5.0
"""The longest wait for a usage-limit reset, in hours, when no flag sets it: five hours."""
```

- [ ] **Step 4: Change the help**

In `unlit/cli/commands/run.py`, replace the `help=(...)` of the `--max-limit-wait` option (lines 109-113):

```python
        help=(
            "Hours a phase may wait for a harness usage limit to reset before it escalates; a wait does not use up an"
            " attempt. The default 0 never waits: a limit hit escalates at once, naming the reset time. Recorded in the"
            " run and kept on resume."
        ),
```

with

```python
        help=(
            "Hours a phase may wait for a harness usage limit to reset before it escalates; a wait does not use up an"
            " attempt. The default 5 waits up to five hours: to the stated reset, else an hour at a time."
            " 0 never waits. Recorded in the run and kept on resume."
        ),
```

`min=0` and the `None` default above it stay.

- [ ] **Step 5: Run the tests to verify they pass**

Run: `uv run pytest -q tests/modules/runs/domain/test_models.py tests/modules/runs/domain/test_settings.py tests/modules/runs/application/logic/test_new_run_settings.py tests/modules/runs/application/test_settle.py tests/cli/commands/test_run.py`
Expected: PASS, no failures.

Run: `uv run pytest -q tests/architecture/test_map_rows_name_real_tests.py`
Expected: PASS.

- [ ] **Step 6: Run ruff and xarch**

Run: `uv run ruff check`
Expected: `All checks passed!`

Run: `uv run xarch check --strict`
Expected: exit 0, no violations.

Do not run the whole suite (STEP LIMIT); the verify step runs it.

- [ ] **Step 7: Commit**

```bash
git add unlit/modules/runs/domain/models.py unlit/cli/commands/run.py \
  tests/modules/runs/domain/test_models.py tests/modules/runs/domain/test_settings.py \
  tests/modules/runs/application/logic/test_new_run_settings.py tests/modules/runs/application/test_settle.py \
  tests/cli/commands/test_run.py docs/project/engine-test-map/test_models.md
git commit -m "feat(runs): the usage-limit wait defaults to five hours"
```

---

## Self-review against the spec

- §2.1 constant and docstring: Task 1 step 3; pinned by `test_the_built_in_defaults`.
- §2.2 `RunConfig()` / `model_validate({})` 5.0: step 1a (bounds test, recorded test, payload-without-key row, `TODAYS_CONFIG_DUMP`).
- §2.3 stored 0.0 loads 0.0, `RunConfig` and `RecordedSettings`: steps 1a and 1b.
- §2.4 `RecordedSettings()` and empty payload 5.0: step 1b.
- §2.5 `new_run_settings` 5.0, flag 0 → 0.0: step 1c plus the existing `limit-wait-zero-given` row.
- §2.6 settle 5.0 / 0.0: step 1d.
- §2.7 help verbatim: steps 1e and 4.
- §2.8 bounds unchanged: the bounds test keeps its `-1`, `nan`, `inf` rows; `min=0` kept; existing `max-limit-wait-negative` usage-error row untouched.
- §3 what does not change: no edit to service defaults, field docstrings, `new_run_settings`, `SCHEMA_VERSION`, scenario or recordings.
- §5 every named test edit is present; §6 files match; §7 commit message matches.
<!-- task-pipeline: validated -->
