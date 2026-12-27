# 1.2 runstore: its own run config records: design

Card `73e66693` (story `0b17941c`, plan key `bootstrap-untangle/store-config`), blocked by `8119f6fc` (1.1, the
step-order rules in `unlit/kernel/logic/step_order.py`, on this branch as `11cef5a8`).

Parent spec: `docs/superpowers/specs/2026-12-27-bootstrap-untangle-design.md`, called **BU** below. Parent plan:
`docs/superpowers/plans/2026-12-27-bootstrap-untangle.md`, called **PLAN**. Neither is in this checkout's tree: read
them with `git show docs/bootstrap-untangle-spec:<path>` (commit `c9aa55b4`). Line numbers below are of that commit.
Where the card and PLAN differ, the card is right.

## 1. Goal

`runstore` states, in its own `domain/`, the run config records it validates and dumps: `Launcher`, `HarnessSeconds`,
`DEFAULT_HARNESS_TIMEOUT`, `DEFAULT_MAX_LIMIT_WAIT_HOURS`, `DEFAULT_MAX_CONCURRENT`, `HarnessAssignment`, `CheckConfig`
and `RunConfig`. They behave exactly as the classes of the same names in `unlit/modules/runs/domain/models.py` (lines
45-205 there): same fields, types, constraints, defaults, `extra`/`frozen` settings and class names, so a
`ValidationError` reads the same and a dump is the same JSON.

This is the first half of BU 5.1 (`git show …design.md`, lines 263-268). Nothing imports the new file yet but its
test; the next cards build on it.

## 2. Inherited constraints

- **R-CYCLE** (BU line 44): no file of `unlit/modules/runstore/` or `tests/modules/runstore/` imports
  `unlit.modules.runs`. Neither new file imports it, directly or through `runs`' contract.
- **R-TWINS** (BU line 45): the two rules both record sets need exist once. `RunConfig`'s before-validator and wrap
  serializer each call, in one line, `step_order_restored` and `config_dump` of `unlit/kernel/logic/step_order.py`. A
  copy of their bodies is refused by the guard `no-duplicates` (`architecture/unlit/unlit.yaml:376`,
  `min_statements: 4`).
- **D1** (BU lines 136-177): two record sets, by the owner's decision. The twin is deliberate. The test that holds the
  two sets together (BU 5.3, D1 "Consequences", line 170) belongs to a later card, not this one.
- **BU 5.1** (lines 263-268): fields, constraints, defaults and class names are those of `runs/domain/models.py`;
  docstrings say what the store holds.
- **BU 8** (lines 426-443): no observable contract changes. This card adds code nothing calls, so nothing a user sees
  can change.
- **PLAN "Rules that bind every task"** (lines 66-78) and `CLAUDE.md`: new tests written first; no `#` comments in
  `unlit/` or `tests/` (tool directives stay); docstrings state the contract only (what a caller can rely on, never
  history, implementation or a comparison with `runs` or `am`); tests run real code, nothing added to `tests/fakes/`;
  `architecture/unlit/unlit.yaml`, `tests/architecture/`, `ruff.toml`, `pyproject.toml`, `tests/recordings/` are not
  touched; temporary files only through `tempfile`/`tmp_path` (this card needs none); the three gates green on this
  card alone:
  - `uv run pytest -q -n 4`
  - `uv run ruff check`
  - `uv run xarch check --strict`
- **Size**: at most 300 changed lines (`git diff -M --numstat`, plans and specs not counted). Estimate: about 110 + 90.

## 3. Placement (checked with `uv run xarch where`)

| File | Part / tier | May import |
|---|---|---|
| `unlit/modules/runstore/domain/run_config.py` (new) | `domain/` of `runstore`; library `pydantic` allowed; no clock, no I/O | its own `domain/`, `kernel/`, `kernel/logic/` |
| `tests/modules/runstore/domain/test_run_config.py` (new) | unit tier, mirrors `domain/` of `runstore`; may not import fakes | the same, plus test code from `tests/modules/runstore/` only |

No existing file changes. `tests/modules/runstore/domain/__init__.py` already exists.

## 4. Observable behavior of `unlit.modules.runstore.domain.run_config`

### 4.1 Names and values

| Name | Kind | Value |
|---|---|---|
| `Launcher` | type alias | `Literal["direct", "bwrap", "unshare", "container"]` |
| `HarnessSeconds` | type alias | `Annotated[float, Field(gt=0, allow_inf_nan=False)]` |
| `DEFAULT_HARNESS_TIMEOUT` | constant | `1800.0` |
| `DEFAULT_MAX_LIMIT_WAIT_HOURS` | constant | `5.0` |
| `DEFAULT_MAX_CONCURRENT` | constant | `4` |
| `HarnessAssignment` | pydantic model, `extra="forbid"`, not frozen | `harness: str` (min length 1), `model: str` (min length 1), both required |
| `CheckConfig` | pydantic model, `extra="forbid"`, `frozen=True` | `commands: list[non-empty str]` (at least one, required); `max_fixes: int = 2` (1 to 5); `protected: list[str] = []` |
| `RunConfig` | pydantic model, `extra="forbid"`, not frozen | see 4.2 |

A private base class `_Model` with `ConfigDict(extra="forbid")` may be declared in the file for `HarnessAssignment` and
`RunConfig`, as the source does; it is not part of the module's names. `BoardStatus`, `Status`, `Dispatch` and the run
tree are **not** declared here.

### 4.2 `RunConfig` fields

| Field | Type | Default | Constraint |
|---|---|---|---|
| `max_concurrent_stories` | `int` | `DEFAULT_MAX_CONCURRENT` (4) | `> 0` |
| `dry_run` | `bool` | `False` | |
| `launcher` | `Launcher` | `"direct"` | one of the four |
| `harness_map` | `dict[str, HarnessAssignment]` | `{}` | |
| `story_id` | `str \| None` | `None` | |
| `verify` | `list[str]` | `[]` | kept verbatim, in order |
| `allow_no_verification` | `bool` | `False` | |
| `isolation_warning` | `str \| None` | `None` | |
| `harness_timeout` | `HarnessSeconds \| None` | `None` | finite, `> 0` |
| `harness_timeouts` | `dict[non-empty str, HarnessSeconds]` | `{}` | keys min length 1 |
| `max_limit_wait_hours` | `float` | `DEFAULT_MAX_LIMIT_WAIT_HOURS` (5.0) | finite, `>= 0` |
| `check` | `CheckConfig \| None` | `None` | |
| `task_edits` | `dict[str, Any] \| None` | `None` | any JSON object; a non-object is refused |

### 4.3 Behavior a caller relies on

1. **Unknown key refused.** A payload with a key that is not a field raises `pydantic.ValidationError`, at the top of
   `RunConfig`, inside a `harness_map` entry (`HarnessAssignment`) and inside `check` (`CheckConfig`).
2. **Missing key loads its default.** `RunConfig.model_validate({})` succeeds; every field equals its default in 4.2.
   A payload that holds every key but one loads that one with its default.
3. **Absent `check` and `task_edits` are absent from the dump.** When `check is None`, no dump has a `check` key; when
   `task_edits is None`, no dump has a `task_edits` key. This holds for `model_dump()`, `model_dump(mode="json")` and
   `model_dump_json()`. A payload with `"check": null` or `"task_edits": null` loads as `None`. `RunConfig().model_dump(mode="json")`
   is exactly the eleven other fields with their defaults.
4. **The step order survives a store that sorts keys.** When `task_edits["step"]` is a dict of two tables or more,
   every dump also carries `task_step_order`, the table names in their order. A dump passed through
   `json.dumps(..., sort_keys=True)` and loaded with `RunConfig.model_validate_json` gives a config equal to the
   original, whose `task_edits["step"]` iterates in the original order. With fewer than two step tables, no
   `task_step_order` key is dumped.
5. **A wrong `task_step_order` is refused.** `RunConfig.model_validate` raises `ValidationError` whose message contains
   `task_step_order must name exactly the tables of task_edits.step` when `task_step_order` misses a table name, names
   one too many, comes with no `task_edits`, or is not a list.
6. **Value bounds** match the source: `max_concurrent_stories=0`, an unknown `launcher`, a non-finite or non-positive
   `harness_timeout`, an empty `harness_timeouts` key, a negative `max_limit_wait_hours`, `CheckConfig` with
   `commands=[]` or `max_fixes` outside 1..5 are each refused with `ValidationError`. Assigning a field of a
   `CheckConfig` raises `ValidationError` (frozen).
7. **Round trip.** For a config built with every field set, `RunConfig.model_validate(c.model_dump(mode="json")) == c`
   and `RunConfig.model_validate_json(c.model_dump_json()) == c`.

### 4.4 Docstrings

Each public name carries a docstring that says what the store holds and what a caller can rely on (for example: "The
knobs a run was started with, as the store keeps them; a payload without any one key loads with that key's default").
The field docstrings of `story_id`, `verify`, `allow_no_verification`, `isolation_warning`, `harness_timeout`,
`harness_timeouts`, `max_limit_wait_hours`, `check` and `task_edits` state the same contract as the source, worded for
the store. No docstring mentions `runs`, `am`, a copy, a twin or history.

## 5. Tests

All in `tests/modules/runstore/domain/test_run_config.py`, **unit tier**: each builds a record or calls its
`model_validate`/`model_dump` and asks it, with no port, no I/O, no clock and no fake (BU 10, line 471; `xarch where`
tier litmus). Shape follows `tests/modules/runstore/domain/test_run_summary.py`: plain pytest, `pytest.mark.parametrize`
with `pytest.param(..., id=...)`, module-level payload constants, imports only from
`unlit.modules.runstore.domain.run_config`, `pydantic`, `json`, `pytest`. Written first; they fail with
`ModuleNotFoundError` until the module exists.

| # | Test | Proves (4.3) |
|---|---|---|
| T1 | `test_an_unknown_key_is_refused`, parametrized: top-level `RunConfig`, inside a `harness_map` entry, inside `check` | 1 |
| T2 | `test_an_empty_payload_loads_every_default`: `RunConfig.model_validate({})` equals a constant of every default, and the three `DEFAULT_*` constants have their values | 2 |
| T3 | `test_a_payload_without_a_key_loads_its_default`, parametrized over each `RunConfig` field: a full payload minus that key loads the default | 2 |
| T4 | `test_a_config_without_a_checker_or_a_flow_dumps_without_those_keys`: neither key in `model_dump()`, `model_dump(mode="json")`, `json.loads(model_dump_json())`; `{"check": None, "task_edits": None}` loads both as `None` | 3 |
| T5 | `test_the_step_order_survives_a_dump_whose_keys_were_sorted`: a flow with four step tables out of name order; dump, `json.dumps(sort_keys=True)`, `model_validate_json`; equal config, step order kept, `task_step_order` in the dump | 4 |
| T6 | `test_a_flow_with_fewer_than_two_step_tables_dumps_no_order`, parametrized: no `step`, one step table | 4 |
| T7 | `test_a_wrong_step_order_is_refused`, parametrized: missing name, extra name, no `task_edits`, not a list; `match=` the refusal message | 5 |
| T8 | `test_a_value_out_of_bounds_is_refused`, parametrized over the cases of 4.3.6 | 6 |
| T9 | `test_a_check_config_is_frozen` | 6 |
| T10 | `test_a_full_config_round_trips`, through `mode="json"` and through `model_dump_json` | 7 |

T1, T2/T3, T4, T5 and T7 are the five the card names; T6, T8-T10 pin the remaining behavior of 4.3 in a few lines each.
If the file nears the size limit, T8-T10 are trimmed first, never T1-T7.

The fixture data of T5-T7 must not repeat four or more statements of `tests/modules/runs/domain/test_models.py`
verbatim (guard `no-duplicates` may read tests): use other table names (for example `"omega"`, `"beta"`, `"fmt"`,
`"pack"`) and build the payloads in this file's own shape.

## 6. Error paths

- Every refusal is a `pydantic.ValidationError`; `step_order_restored` raises `ValueError`, which pydantic wraps.
- No new error class. No error is caught or translated in this module.

## 7. Stop conditions

Stop and report, do not work around, when:

- `uv run xarch check --strict` reports `no-twins` or `no-duplicates` for the new file against
  `runs/domain/models.py` (the card says it was tried and accepted; a finding means the card's premise is wrong);
- `dead-code` reports the new file as unreached (it is reached by its unit test);
- the change passes 300 changed lines;
- a gate needs a file outside the two named here.

## 8. Out of scope

- The run tree (`Status`, `PhaseKind`, `AttemptStatus`, `Dispatch`, `Attempt`, `PhaseRun`, `SubtaskRun`, `StoryRun`,
  `Run`): card `store-tree` (PLAN lines 113-122).
- Re-exporting the records from `runstore/domain/published.py` and `runstore/contract/__init__.py`: `store-tree`.
- Repointing any `runstore` adapter, moving `run_replay.py`, editing any existing test: `store-repoint` (PLAN lines
  124-140).
- The schema test and round-trip test holding the two sets together (BU 5.3): a later card.
- `BoardStatus`: the store does not use it.
- Any change to `unlit/modules/runs/` or `unlit/kernel/logic/step_order.py`.
