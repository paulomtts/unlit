# 1.3 runstore: its own run tree records, published: design

Card `990a74c7` (story `0b17941c`, plan key `bootstrap-untangle/store-tree`), blocked by `73e66693` (1.2, the run
config records in `unlit/modules/runstore/domain/run_config.py`, on this branch as `059916e6`..`2a801e3e`).

Parent spec: `docs/superpowers/specs/2026-12-27-bootstrap-untangle-design.md`, called **BU** below. Parent plan:
`docs/superpowers/plans/2026-12-27-bootstrap-untangle.md`, called **PLAN**. Neither is in this checkout's tree: read
them with `git show docs/bootstrap-untangle-spec:<path>` (commit `c9aa55b4`). Line numbers below are of that commit.
Where the card and PLAN differ, the card is right.

## 1. Goal

`runstore` states, in its own `domain/`, the run tree it stores: `Status`, `PhaseKind`, `AttemptStatus`, `Dispatch`,
`Attempt`, `PhaseRun`, `SubtaskRun`, `StoryRun` and `Run`. They behave exactly as the aliases and classes of the same names in
`unlit/modules/runs/domain/models.py`: same fields, types, constraints,
defaults, `extra` settings and class names, so a `ValidationError` reads the same and a dump is the same JSON.

`runstore`'s contract then publishes the nine record classes: `Attempt`, `CheckConfig`, `Dispatch`,
`HarnessAssignment`, `PhaseRun`, `Run`, `RunConfig`, `StoryRun`, `SubtaskRun`.

This is the second half of BU 5.1 (lines 265-270). Nothing but its test and the two re-export lists imports the new
file yet; the next card (`store-repoint`) points the adapters at it.

## 2. Inherited constraints

- **R-CYCLE** (BU line 44): no file of `unlit/modules/runstore/` or `tests/modules/runstore/` imports
  `unlit.modules.runs`. None of the four files of this card imports it, directly or through `runs`' contract.
- **R-TWINS** (BU line 45): the two record sets cannot drift unseen. The test that holds them together (BU 5.3, lines
  325-331) belongs to a later card, not this one. This card only makes the names it needs reachable from `runstore`'s
  contract (BU line 269-270).
- **D1** (BU lines 136-177): two record sets, by the owner's decision; the twin is deliberate. `runstore` gets its own
  records "with the same fields, constraints, defaults and class names as `runs/domain/models.py`" (line 141).
- **BU 5.1** (lines 265-270): `run_tree.py` holds the nine names above; `BoardStatus` is not brought, "the store does not
  use it" (line 266). The docstrings say what the store holds (line 268). `published.py` re-exports the nine record
  classes and `contract/__init__.py` lists them; "no name clashes with what the contract lists today" (lines 269-270;
  checked: none of the nine is in `runstore/contract/__init__.py` today).
- **BU 8** (lines 426-443): no observable contract changes. No command, result or adapter of `runstore` changes; the
  contract only gains nine listed names.
- **PLAN `store-tree`** (lines 111-121) and **PLAN "Rules that bind every task"** (lines 66-79) and `CLAUDE.md`: new
  tests written first; no `#` comments in `unlit/` or `tests/` (tool directives stay); docstrings state the contract
  only (what a caller can rely on, never history, implementation or a comparison with `runs` or `am`); tests run real
  code, nothing added to `tests/fakes/`; `architecture/unlit/unlit.yaml`, `tests/architecture/`, `ruff.toml`,
  `pyproject.toml`, `tests/recordings/` are not touched; temporary files only through `tempfile`/`tmp_path` (this card
  needs none); the three gates green on this card alone:
  - `uv run pytest -q -n 4`
  - `uv run ruff check`
  - `uv run xarch check --strict`
- **Size**: at most 300 changed lines (`git diff -M --numstat`, plans and specs not counted). Estimate 245: about 120
  + 9 + 18 + 90.

## 3. Placement (checked with `uv run xarch where`)

| File | Part / tier | May import |
|---|---|---|
| `unlit/modules/runstore/domain/run_tree.py` (new) | `domain/` of `runstore`; library `pydantic` allowed; no clock, no I/O | its own `domain/`, `kernel/`, `kernel/logic/` |
| `unlit/modules/runstore/domain/published.py` (+9) | `domain/published` of `runstore`; never `typing.Any` or the `pure` list by use | its own `domain/` |
| `unlit/modules/runstore/contract/__init__.py` (+18) | `contract/`; package only | `module.domain/published`, `kernel/`, `kernel/logic/` |
| `tests/modules/runstore/domain/test_run_tree.py` (new) | unit tier, mirrors `domain/` of `runstore`; may not import fakes | the same as `run_tree.py`, plus `pytest`, `pydantic`; **not** `contract/` (checked: `xarch check --strict` refuses it) |
| `tests/modules/runstore/contract/test_run_records.py` (new, about 15 lines) | contract tier, mirrors `contract/`; the only test of this card that imports `unlit.modules.runstore.contract` | as `tests/modules/runstore/contract/test_lease_lost.py` does |

`contract/__init__.py` may import only from `domain/published`, so the nine classes reach the contract through
`published.py`, never by a direct import of `run_tree` or `run_config`.

## 4. Observable behavior

### 4.1 `unlit.modules.runstore.domain.run_tree`: names

| Name | Kind | Value |
|---|---|---|
| `Status` | type alias | `Annotated[Literal["pending", "started", "done", "failed", "escalated", "stopped", "canceled"], BeforeValidator(canonical_status)]`, `canonical_status` from `unlit/kernel/logic/canceled.py` |
| `PhaseKind` | type alias | `Literal["agent", "deterministic"]` |
| `AttemptStatus` | type alias | `Literal["started", "ok", "schema_invalid", "gate_failed", "harness_error"]` |
| `Dispatch`, `Attempt`, `PhaseRun`, `SubtaskRun`, `StoryRun`, `Run` | pydantic models, `extra="forbid"`, not frozen | see 4.2 |

A private base class `_Model` with `ConfigDict(extra="forbid")` is declared in `run_tree.py` itself; it is not imported
from `run_config.py` and is not part of the module's names. `HarnessSeconds`, `DEFAULT_HARNESS_TIMEOUT` and `RunConfig`
are imported from `unlit.modules.runstore.domain.run_config`, never restated. `Launcher`, `BoardStatus`,
`HarnessAssignment`, `CheckConfig` and `RunConfig` are **not** declared in `run_tree.py`.

### 4.2 Fields

`Dispatch`:

| Field | Type | Default | Constraint |
|---|---|---|---|
| `harness`, `model`, `role` | `str` | required | min length 1 |
| `cwd`, `prompt_path`, `result_path` | `Path` | required | |
| `timeout` | `HarnessSeconds` | `DEFAULT_HARNESS_TIMEOUT` (1800.0) | finite, `> 0` |

`Attempt`:

| Field | Type | Default | Constraint |
|---|---|---|---|
| `n` | `int` | required | `> 0`, `strict=True` |
| `dispatch` | `Dispatch` | required | |
| `status` | `AttemptStatus` | `"started"` | |
| `exit_code` | `int \| None` | `None` | |
| `duration` | `float \| None` | `None` | `>= 0`, finite |
| `prompt_path`, `result_path`, `stdout_path` | `Path \| None` | `None` | |

`PhaseRun`: `name: str` (min length 1, required); `kind: PhaseKind` (required); `status: Status = "pending"`;
`started_at`, `ended_at: datetime | None = None`; `detail: str | None = None`; `attempts: list[Attempt] = []`.

`SubtaskRun`: `card_id`, `branch`, `base_branch: str` (each min length 1, required); `status: Status = "pending"`;
`worktree_path: Path | None = None`; `phases: list[PhaseRun] = []`.

`StoryRun`: `card_id: str` (min length 1, required); `title: str` (required); `level: int` (`>= 0`, required);
`status: Status = "pending"`; `tip_branch: str | None = None`; `subtasks: list[SubtaskRun] = []`.

`Run`, in this field order: `id`, `workflow: str` (min length 1, required); `repo_dir: Path` (required); `base_branch`,
`branch_prefix: str` (min length 1, required); `status: Status = "pending"`; `started_at: datetime | None = None`; `config: RunConfig = RunConfig()`
(default factory); `milestone_id: str | None = None`; `stories: list[StoryRun] = []`.

Field order in each class is the source's order, so `model_dump` keys come in the same order.

### 4.3 Behavior a caller relies on

1. **Unknown key refused at every level.** A payload with a key that is not a field raises `pydantic.ValidationError`
   at the top of `Run`, inside a story (`StoryRun`), a subtask (`SubtaskRun`), a phase (`PhaseRun`), an attempt
   (`Attempt`) and its dispatch (`Dispatch`), and inside `config` (`RunConfig`, already held by 1.2).
2. **The legacy status reads canonical.** `"cancelled"` loads as `"canceled"` wherever a `Status` is read: `Run`,
   `StoryRun`, `SubtaskRun`, `PhaseRun`. The dump then carries `"canceled"`.
3. **Only the seven statuses.** A status outside the seven (for example `"bogus"`, `"Canceled"`, `"cancel"`) raises
   `ValidationError` at each of the four levels. An `AttemptStatus` outside its five, and a `PhaseKind` outside its two,
   are refused too.
4. **An attempt in flight.** `Attempt` built with only `n` and `dispatch` has `status == "started"`,
   `exit_code is None`, `duration is None` and all three paths `None`.
5. **Optional keys load their default.** A `Run` payload without `milestone_id` loads with `milestone_id is None`; a
   `Run` payload without `config` loads with `config == RunConfig()`; a `Dispatch` payload without `timeout` loads
   with `1800.0`.
6. **Value bounds** match the source: `Attempt.n` of `0`, or of `"1"` (strict), a negative or non-finite `duration`, a
   non-positive `Dispatch.timeout`, an empty `Run.id`, a negative `StoryRun.level` are each refused with
   `ValidationError`.
7. **Round trip.** A `Run` with a story, a subtask, a phase and an attempt, every optional field set, gives back an equal
   `Run` through `Run.model_validate(r.model_dump(mode="json"))` and `Run.model_validate_json(r.model_dump_json())`.

### 4.4 The published names

- `from unlit.modules.runstore.domain.published import X` works for each of the nine names, and the object is the
  same (`is`) as the one in `run_tree.py` or `run_config.py`.
- `from unlit.modules.runstore.contract import X` works for each of the nine, and each is in
  `unlit.modules.runstore.contract.__all__`. They join the contract's existing `published` import (alphabetical, as
  today) and are appended to `__all__` as one group.
- `published.py` re-exports them in the form it already uses for `LeaseLostError` (`from … import X as X`), so ruff
  does not flag the imports as unused. Its module docstring names the run tree and its config among the values the
  module hands out as they are.
- Nothing else in the contract changes: no command, no result, no existing name.

### 4.5 Docstrings

Each public name carries a docstring that says what the store holds and what a caller can rely on, for example:
`Status`: "Where a stored run, story, subtask or phase is in its life: one of the seven; the legacy spelling `cancelled`
is read as `canceled`." `Run`: "The root of a stored run tree: one invocation of one workflow." `Attempt`: "One dispatch
of one phase as stored, numbered from 1 within its phase; an attempt in flight is `started`, with no exit code and no
duration." The field docstrings of `Dispatch.timeout`, `PhaseRun.detail` and `Run.milestone_id` state the same contract
as the source, worded for the store. No docstring mentions `runs`, `am`, a copy, a twin or history, and none speaks of
what resume does with the field beyond what the store promises.

## 5. Tests

All in `tests/modules/runstore/domain/test_run_tree.py`, **unit tier**: each builds a record or calls its
`model_validate`/`model_dump` and asks it, with no port, no I/O, no clock and no fake (BU 10, line 471; `xarch where`
tier litmus). Shape follows `tests/modules/runstore/domain/test_run_config.py`: plain pytest,
`pytest.mark.parametrize` with `pytest.param(..., id=...)`, module-level payload constants, imports only from
`unlit.modules.runstore.domain.run_tree`, `unlit.modules.runstore.domain.run_config`,
`unlit.modules.runstore.domain.published`, `pydantic`, `pytest`. Written first; they
fail with `ModuleNotFoundError` until the module exists.

| # | Test | Proves |
|---|---|---|
| T1 | `test_an_unknown_key_is_refused`, parametrized over six levels: `Run`, a story, a subtask, a phase, an attempt, a dispatch (each an otherwise valid full `Run` payload with one extra key at that level) | 4.3.1 |
| T2 | `test_the_legacy_cancel_status_reads_canonical`, parametrized over `Run`, story, subtask, phase: the loaded status is `"canceled"` and so is the JSON dump's | 4.3.2 |
| T3 | `test_a_status_outside_the_seven_is_refused`, parametrized over the four levels with `"bogus"`, plus `"Canceled"` at one level | 4.3.3 |
| T4 | `test_an_attempt_in_flight_has_no_exit_code`: `Attempt(n=1, dispatch=...)` has `status "started"`, `exit_code`, `duration` and the three paths `None` | 4.3.4 |
| T5 | `test_a_run_without_a_milestone_loads_none`: a minimal `Run` payload has `milestone_id is None`, `config == RunConfig()`, `stories == []`, `status == "pending"` | 4.3.5 |
| T6 | `test_a_value_out_of_bounds_is_refused`, parametrized over the cases of 4.3.6, plus an unknown `AttemptStatus` and `PhaseKind` | 4.3.3, 4.3.6 |
| T7 | `test_a_full_run_round_trips`, through `mode="json"` and through `model_dump_json` | 4.3.7 |
| T8a | in `test_run_tree.py`: `test_the_domain_publishes_the_nine_records`, parametrized over the nine names: `published.X is` the class in `run_tree` or `run_config` | 4.4 |
| T8b | in the new `tests/modules/runstore/contract/test_run_records.py` (shape of `test_lease_lost.py`): `test_the_contract_publishes_the_nine_records`, parametrized over the nine names: `contract.X is published.X` and the name is in `contract.__all__` | 4.4 |

T1-T5 are the five the card names; T6-T8 pin the rest in a few lines each. If the file nears the size limit, T6 and T7
are trimmed first, never T1-T5 or T8a/T8b (T8b is the only test that reaches the contract's re-exports, and `dead-code` may need it). The size estimate grows by about 15 lines (about 260 of 300).

The payloads must not repeat four or more statements of `tests/modules/runs/domain/test_models.py` verbatim (guard
`no-duplicates` may read tests): use this file's own ids, branch names and paths (for example `"r-7"`, `"s-7"`,
`"ub/7"`), built in its own shape.

## 6. Error paths

- Every refusal is a `pydantic.ValidationError`. No new error class. Nothing is caught or translated.
- `canonical_status` returns a non-string input unchanged, so `status: 3` is refused by the `Literal`, not by the
  validator.

## 7. Stop conditions

Stop and report, do not work around, when:

- `uv run xarch check --strict` reports `no-twins` or `no-duplicates` for `run_tree.py` against
  `runs/domain/models.py` (BU 5.1 says it was tried and accepted; a finding means the premise is wrong);
- `dead-code` reports a new name as unreached;
- the contract's `uses.never: published` check, or `imports.may`, refuses the new import in `contract/__init__.py`;
- an existing test turns red;
- the change passes 300 changed lines;
- a gate needs a file outside the five named here (the four of the card and `tests/modules/runstore/contract/test_run_records.py`).

## 8. Out of scope

- Pointing any `runstore` adapter at the new records, moving `run_replay.py`, editing any existing test: card
  `store-repoint` (PLAN lines 123-140). `runstore`'s adapters keep importing `runs`' records after this card.
- Typing the contract's commands or results with the new records.
- The schema test and round-trip test that hold the two sets together (BU 5.3, lines 325-331): a later card.
- `BoardStatus`, `Launcher` in `run_tree.py`: the store does not use the first, and the second lives in
  `run_config.py`.
- Any change to `unlit/modules/runs/`, `unlit/kernel/logic/`, or `run_config.py`.
