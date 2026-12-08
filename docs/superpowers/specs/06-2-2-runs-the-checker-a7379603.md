# 06.2.2 runs: the checker settings a run starts with

Card `a7379603-6d35-458a-8671-48aeca3a30b1`, subtask of story S2 (`ed6f3b7a`), blocked by 06.2.1 (present in this
checkout: `Profile.check_commands`, `check_max_fixes`, `check_protected` in
`unlit/modules/profile/domain/published.py`).

Parent spec: `git show m06-spec:docs/superpowers/specs/2026-12-08-phase-06-checker-loop-design.md` (called "M06"
below). Parent plan: `git show m06-spec:docs/superpowers/plans/2026-12-08-phase-06-checker-loop.md`, part "06.2.2"
(lines 192-206).

## 1. What this card delivers

The `runs` module learns the checker settings a run starts with, and nothing more:

- a record `CheckConfig` in `runs/domain`;
- `ProfileValues.check` and `RecordedSettings.check`, each `CheckConfig | None`, default `None`;
- a new run takes the profile's checker; a resumed run keeps the recorded one;
- the profile adapter turns the profile's three `check_*` values into a `CheckConfig`, or `None` when the profile names
  no command.

Nothing reads `RecordedSettings.check` after this card. The run command, `StartRun` and `RunConfig` are untouched.

## 2. Inherited constraints

| Constraint | Source |
|---|---|
| `CheckConfig` (`commands`, at least one; `max_fixes`, 1 to 5, default 2; `protected`), a frozen record that loads from and dumps to JSON | M06 §7.2, first point (line 272-273) |
| `ProfileValues.check` and `RecordedSettings.check`: a `CheckConfig`, or `None` when the profile names no command. A new run takes the profile's; a resume keeps the run's recorded one and reads no profile | M06 §7.2, second point (lines 274-275) |
| There is no flag of `run` or `resume` for the checker | M06 §7.1 (line 268); §12 question 5 |
| `check.max_fixes` and `check.protected` are read only when `check.commands` is not empty | M06 §7.1 (line 265) |
| `check.commands` items are non-empty strings; `max_fixes` 1 to 5, default 2; `protected` defaults to `[]` | M06 §7.1 table (lines 259-263) |
| A run with no checker configured behaves exactly as today | M06 §1 (line 31); §9 first point (line 320) |
| The engine names no checker: no `xarch` under `unlit/` | M06 §1 (line 28) |
| The tests this milestone turns are the exact pins of a table that grows; any other red test means something is wrong | M06 §9 (lines 325-330) |
| `runs` tests: "the settings' resolution" | M06 §10, `tests/modules/runs/` row (line 347) |
| Out of scope: a `--check` flag, patterns in `check.protected`, phases 07-09 | M06 §13 (lines 398-404) |

## 3. Observable behavior

### 3.1 `CheckConfig` (`unlit/modules/runs/domain/models.py`)

A frozen pydantic record with exactly three fields:

| Field | Type | Rule | Default |
|---|---|---|---|
| `commands` | `list[str]` | at least one item; each item non-empty | none (required) |
| `max_fixes` | `int` | `1 <= max_fixes <= 5` | `2` |
| `protected` | `list[str]` | items are strings | `[]` |

- An empty `commands` list, an empty string in `commands`, a missing `commands`, `max_fixes` 0 or 6, or an unknown key
  raises `pydantic.ValidationError`.
- Assigning any field of a built record raises `pydantic.ValidationError` (frozen).
- `CheckConfig.model_validate(c.model_dump(mode="json")) == c` and `CheckConfig.model_validate_json(c.model_dump_json())
  == c` for every valid `c`.
- `protected` is not validated beyond being strings: the profile already refused absolute paths and `..` parts
  (06.2.1); `runs` takes what the profile accepted. (M06 §13: no patterns.)
- `CheckConfig` is exported from `unlit/modules/runs/domain/published.py` and `unlit/modules/runs/contract/__init__.py`,
  each next to `RunConfig`, and is the same object in both (`contract.CheckConfig is models.CheckConfig`).

Its docstring states the contract: the checker commands of a run, how many times the fixer may run for one subtask,
and the paths the fixer may not change; the bounds; frozen; JSON round trip.

### 3.2 `ProfileValues.check` and `RecordedSettings.check` (`unlit/modules/runs/domain/settings.py`)

- `ProfileValues` gains `check: CheckConfig | None = None`, the last field. The class docstring says `check` is the
  profile's checker, `None` when the profile names no checker command.
- `RecordedSettings` gains `check: CheckConfig | None = None`, the last field, with a field docstring: the checker the
  run runs with; `None` means the run has no checker.
- `RecordedSettings.model_validate({})` gives `check is None`; a stored payload without the `check` key loads as
  `None`; a payload with a `check` object loads it as a `CheckConfig`; a `check` that breaks a `CheckConfig` rule
  raises `ValidationError`.
- `SettingFlags` is unchanged: it has no `check` field.

### 3.3 `new_run_settings` (`application/logic/new_run_settings.py`)

- The result's `check` is `profile.check`, whatever the flags say (there is no flag).
- `ProfileValues()` gives `check is None`.
- Every other value of the result is what it is today.
- The docstring's sentence on what has no flag covers the checker ("The docs folders and the checker have no flag").

### 3.4 `resumed_run_settings` (`application/logic/resumed_run_settings.py`)

- The result's `check` is `recorded.check`, whatever the flags say; `None` stays `None`.
- No profile is read (as today). `recorded` is not changed.

### 3.5 The profile adapter (`adapters/profile_run_settings.py`)

- A found profile whose `check_commands` is empty gives `ProfileValues.check is None`, whatever its `check_max_fixes`
  and `check_protected` are (M06 §7.1: they are read only when `commands` is not empty).
- A found profile whose `check_commands` is not empty gives
  `CheckConfig(commands=list(check_commands), max_fixes=check_max_fixes, protected=list(check_protected))`, order kept.
- A missing `unlit.toml` gives `ProfileValues()` (as today), so `check is None`.
- The `ProfileRunSettings` docstring says an empty `check.commands` is reported as no checker (`None`).

### 3.6 No checker, no difference

With no checker, every value this card touches is what it is today, plus the new `None` fields: no event, envelope,
stored run row, digest or binding changes, because nothing outside the four functions above reads `check` yet, and no
code dumps `RecordedSettings` into the run row or the envelope (checked: `unlit/cli/commands/run.py` passes the settled
settings to `StartRun` field by field).

## 4. Where the card and the code differ

- **Spec §9 is incomplete for this card.** Three existing tests are exact pins of a table that grows, turn red with the
  card's required fields, and are not in M06 §9's list. Each is extended by the new entry, nothing removed:
  - `tests/modules/runs/domain/test_settings.py::test_an_empty_payload_loads_as_the_built_in_defaults`: the dict gains
    `"check": None`.
  - `tests/modules/runs/domain/test_settings.py::test_no_flag_and_a_silent_profile_are_all_none`: the `ProfileValues`
    key tuple gains `"check"` (the `SettingFlags` tuple does not).
  - `tests/modules/runs/domain/test_published.py`: `PUBLISHED_NAMES` gains `"CheckConfig"`, and
    `test_published_hands_out_the_run_records_themselves` gains a row `published.CheckConfig is models.CheckConfig`.
  Any other red test is unexpected and stops the work.
- **`resumed_run_settings` has no production caller** today (`unlit resume` goes through `resumed_run.py` on
  `RunConfig`). "A resume keeps the recorded one" is therefore proved on the pure rule only; carrying it to a real
  resume is 06.2.3's `RunConfig.check`.
- **The card says 06.2.4 passes `RecordedSettings.check` from the run command; the plan puts it in 06.2.3.** Neither
  is this card; it does not matter here.
- **"Frozen like its neighbours"**: the neighbours in `models.py` subclass `_Model`, which is not frozen. `CheckConfig`
  is frozen on its own (`ConfigDict(extra="forbid", frozen=True)`), as M06 §7.2 asks.

## 5. Tests (written first; each fails for the right reason, then passes)

All placements were checked with `uv run xarch where`.

| # | File | Tier | Why that tier | Test |
|---|---|---|---|---|
| 1 | `tests/modules/runs/domain/test_models.py` | unit | mirrors `domain/models.py`; pure record | `test_a_check_config_takes_the_defaults`: `CheckConfig(commands=["c"])` has `max_fixes == 2`, `protected == []` |
| 2 | same | unit | same | `test_a_check_config_out_of_bounds_is_refused`, rows: `commands=[]`, `commands=[""]`, no `commands`, `max_fixes=0`, `max_fixes=6`, an unknown key → `ValidationError` |
| 3 | same | unit | same | `test_a_check_config_takes_its_bounds`: `max_fixes` 1 and 5 accepted |
| 4 | same | unit | same | `test_a_check_config_is_frozen`: assigning `max_fixes` raises `ValidationError` |
| 5 | same | unit | same | `test_a_check_config_round_trips_through_json`: `model_dump(mode="json")` and `model_dump_json()` load back equal |
| 6 | `tests/modules/runs/domain/test_settings.py` | unit | mirrors `domain/settings.py` | `EVERY_FIELD` gains a `check`, so the existing round-trip test covers it; `test_a_recorded_check_out_of_bounds_is_refused` (`{"check": {"commands": []}}` → `ValidationError`); pins of §4 extended |
| 7 | `tests/modules/runs/domain/test_published.py` | unit | mirrors `domain/published.py` | `PUBLISHED_NAMES` and the identity row (§4) |
| 8 | `tests/modules/runs/contract/test_check_config.py` (new) | integration | `xarch where` gives the contract folder the integration tier | `test_the_contract_hands_out_the_check_config`: `contract.CheckConfig is published.CheckConfig` and `"CheckConfig" in contract.__all__` |
| 9 | `tests/modules/runs/application/logic/test_new_run_settings.py` | unit | pure rule in `application/logic/` | `test_a_new_run_takes_the_profile_checker` (any flags, incl. every flag set); `test_a_silent_profile_gives_no_checker` |
| 10 | `tests/modules/runs/application/logic/test_resumed_run_settings.py` | unit | pure rule | `RECORDED` gains a `check`, so `test_no_flag_keeps_every_recorded_value` and the per-flag rows cover it; `test_a_resume_keeps_the_recorded_checker_whatever_the_flags`; `test_a_run_recorded_without_a_checker_resumes_without_one` |
| 11 | `tests/modules/runs/adapters/test_profile_run_settings.py` | unit | `xarch where` gives the adapters folder the unit tier: an adapter's translation, handed a stub (the file's `StubProfile`), no fakes | `test_empty_check_commands_read_as_no_checker` (non-default `max_fixes` and `protected` still give `None`); `test_check_commands_become_a_check_config` (three values carried, as lists, order kept) |

Tests reach no private name (`_values`, `_Model` are not imported), assert nothing on the wall clock, and skip
nothing.

## 6. Out of scope

- `RunConfig.check`, `StartRun.checks`, `_arguments`, the preflights, `unlit/cli/commands/run.py` (06.2.3; the card
  says 06.2.4 for the command).
- Any read of `RecordedSettings.check` outside the two settings rules.
- The profile's `check` table and its refusals (06.2.1, done).
- A `--check` flag; patterns in `check.protected`; any `[check]` table in this repository's `unlit.toml`.
- Anything under `unlit/bootstrap/`, `tests/scenario/`, the workflow module, digests, events.
- `docs/project/engine-deviations.md`: this card adds no deviation (M06 §9 names the single one, owned by another card).

## 7. Gates

`uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`, all green. No `#` comments; docstrings state
the contract only; `xarch` written nowhere under `unlit/`.
