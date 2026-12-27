# 1.1 kernel: the step-order rules, stated once — design spec

Card: `8119f6fc` (Plan-Key `bootstrap-untangle/step-order`). Kind: refactor. Estimate: 130 changed lines.

Parent design: `docs/superpowers/specs/2026-12-27-bootstrap-untangle-design.md` on the local branch
`docs/bootstrap-untangle-spec` (read it with `git show docs/bootstrap-untangle-spec:<path>`). Parent plan:
`docs/superpowers/plans/2026-12-27-bootstrap-untangle.md` on the same branch, section `### step-order`.

## 1. Goal

The two rules that `RunConfig` applies to `task_step_order` become pure functions in `unlit/kernel/logic/step_order.py`,
so that the second set of run records (`runstore`, a later card) can call them instead of copying them. `RunConfig`
keeps its two methods; each becomes one line that calls its function. Nothing a caller of `RunConfig` can observe
changes, with the one exception named in 4.3.

## 2. Inherited constraints

| Constraint | Source |
|---|---|
| The two rules both record sets need exist once (`R-TWINS`, last sentence). | parent spec, requirements table, line 45 |
| Every contract of section 8 holds, pinned by tests that are not edited (`R-SAME`). | parent spec, line 51 |
| `step_order.py` holds `STEP_ORDER_KEY`, `step_order_restored(data)`, `config_dump(dumped, check, task_edits)`: the bodies of `RunConfig._step_order_restored` and `RunConfig._without_absent_values` as pure functions. `models.py` keeps both methods, one line each; `STEP_ORDER_KEY` leaves `models.py`. | parent spec §5.1, first bullet (lines 259-262) |
| `runs/domain/models.py` loses those two bodies and nothing else. | parent spec §D1, "Decision" paragraph (lines 141-146) |
| The file is a pure function two modules share, not a record; it fits the `kernel/logic/` litmus. | parent spec §D1, "Consequences", third bullet (line 172) |
| `tests/kernel/logic/test_step_order.py`: a table per function; inputs and answers are those `tests/modules/runs/domain/test_models.py` already pins; that file is not edited and stays green. For this task the new file has one user module. | parent plan, `### step-order` |
| No `#` comments; contract-only docstrings; `architecture/unlit/unlit.yaml`, `tests/architecture/`, `ruff.toml`, `pyproject.toml`, `tests/recordings/` untouched; nothing added to `tests/fakes/`; new tests written first; `uv run xarch where <path>` before creating a file. | parent plan, "Rules that bind every task"; `CLAUDE.md` "Rules for every card" |
| Gates green with this card alone: `uv run pytest -q -n 4`, `uv run ruff check`, `uv run xarch check --strict`. | `CLAUDE.md` "Gates"; card |
| At most 300 changed lines (`git diff -M --numstat`); stop and report if a change would pass it. | `CLAUDE.md` "Cutting cards"; card |

Where the card and the parent plan differ, the card is right (card text).

## 3. Files

| File | Change |
|---|---|
| `unlit/kernel/logic/step_order.py` | New. `xarch where` places it in part `kernel/logic/`: may import `kernel/logic/` and `kernel/` only, no third-party libraries (standard library `typing` is allowed). |
| `unlit/modules/runs/domain/models.py` | `STEP_ORDER_KEY` and its docstring removed (they move to the new file). One import line added: `from unlit.kernel.logic.step_order import config_dump, step_order_restored`, in ruff's isort order next to the existing `unlit.kernel.logic.canceled` import. The two method bodies each become one `return` line. The decorators, signatures, method names and the `task_edits` field docstring stay. Nothing else changes. |
| `tests/kernel/logic/test_step_order.py` | New. Unit tier. One parametrised table per function plus the non-mutation tests. |

No other file changes. `grep -rn STEP_ORDER_KEY unlit tests` must, after the change, find it only in the new module and
its test.

## 4. Behaviour

### 4.1 `STEP_ORDER_KEY`

A module constant equal to `"task_step_order"`, with the docstring
"The key of a dumped `RunConfig` that keeps the order of its flow's step tables." (moved verbatim from `models.py`).

### 4.2 `step_order_restored(data: Any) -> Any`

The before-validation rule. Contract:

1. `data` that is not a `dict` is returned as given (the same object).
2. A `dict` without the key `task_step_order` is returned as given (the same object).
3. Otherwise the result is a new `dict`: a shallow copy of `data` without `task_step_order`, whose `task_edits` is a new
   `dict` equal to the input `task_edits` but whose `step` table has its entries in the order `task_step_order` names.
   Other keys of `data` and of `task_edits` are carried over unchanged.
4. The input is never mutated: `data`, its `task_edits` and its `step` table compare equal to, and keep the key order
   of, what they were before the call.
5. A `ValueError` whose message is exactly `task_step_order must name exactly the tables of task_edits.step` is raised
   when any of these holds:
   - `task_edits` is absent, is not a `dict`, or has no `step` key whose value is a `dict`;
   - `task_step_order` is not a `list`;
   - `task_step_order` misses a name of the `step` table, names one it does not have, or names one twice;
   - `task_step_order` holds an item that is not a `str` (see 4.3).

The function's docstring states items 1-5 (contract only).

### 4.3 The one deliberate fix: a non-string name

Today `sorted(map(str, order)) == sorted(tables)` lets an order such as `[1]` past the check against a step table keyed
`"1"`, and the next line, `tables[name]`, raises `KeyError` (or `TypeError` for an unhashable item such as `[["a"]]`).
Pydantic turns only `ValueError` and `AssertionError` from a validator into a `ValidationError`, so
`RunConfig.model_validate({"task_step_order": [1], "task_edits": {"step": {"1": {}}}})` crashes with a bare `KeyError`
instead of being refused. `CLAUDE.md` ("An obvious, fixable issue is fixed") applies: an order holding an item that is
not a `str` is refused with the same `ValueError` message as every other bad order. No test in `test_models.py` pins the
crash; every case it pins keeps its answer.

### 4.4 `config_dump(dumped: dict[str, object], check: object | None, task_edits: dict[str, Any] | None) -> dict[str, object]`

The serialisation rule, applied to what pydantic's default serialiser produced (`dumped`). Contract:

1. When `check` is `None`, the key `check` is absent from the result; otherwise the `check` entry of `dumped` is kept
   as given.
2. When `task_edits` is `None`, the key `task_edits` is absent from the result; otherwise it is kept as given.
3. When `task_edits` is not `None` and its `step` value is a `dict` with two entries or more, the result carries
   `task_step_order`: the list of the `step` table's names in their order in `task_edits` (not in `dumped`, whose order
   a mode may not keep).
4. When the `step` table has one entry or none, or `step` is absent or not a `dict`, the result has no
   `task_step_order`.
5. All other keys of `dumped` are kept as given. A missing `check` or `task_edits` key in `dumped` while the matching
   argument is `None` is not an error.
6. The function may update and return `dumped` itself (pydantic hands the wrap serialiser a fresh dict each call); a
   caller may rely only on the returned value.

`RunConfig._without_absent_values` becomes `return config_dump(handler(self), self.check, self.task_edits)`.
`RunConfig._step_order_restored` becomes `return step_order_restored(data)`.

### 4.5 What must not change

How a `RunConfig` (and a `Run` holding one) loads and dumps, in every mode (`model_dump()`, `model_dump(mode="json")`,
`model_dump_json()`, nested in `Run`), including the error text
`task_step_order must name exactly the tables of task_edits.step` inside the `ValidationError`.
`tests/modules/runs/domain/test_models.py` pins this and is not edited; it must stay green unchanged, in particular:

- `test_the_step_order_survives_a_store_that_sorts_keys`
- `test_a_flow_with_fewer_than_two_step_tables_dumps_no_order` (ids `no-step-table`, `one-step-table`)
- `test_a_step_order_that_does_not_name_the_step_tables_is_refused` (ids `missing-a-name`, `extra-name`, `no-edits`,
  `not-a-list`)
- `test_the_checker_and_the_edits_are_left_out_apart`, `test_a_config_without_a_checker_dumps_without_the_key`,
  `test_a_run_without_edits_dumps_its_config_without_the_key`, `test_a_config_with_no_edits_dumps_as_it_did`.

## 5. Tests

All new tests live in `tests/kernel/logic/test_step_order.py`, **unit tier**: the functions are pure (no I/O, clock,
process or pydantic), so a direct call with literal inputs is the whole proof; no fake is needed. The integration of
the functions with `RunConfig` is already proven by the existing `test_models.py` tests listed in 4.5 (domain unit tier,
unchanged), which is why no new `RunConfig` test is added.

Inputs are taken from `test_models.py` and repeated as literals in the new file (tests do not import from other test
modules): the four-step flow `OWN_STEPS_OUT_OF_NAME_ORDER` (steps `zed`, `alpha`, `lint`, `build`; order
`["zed", "alpha", "lint", "build"]`), `AN_EDITS = {"name": "task", "remove": ["validate_plan"]}` (no step table),
`A_LOADED_PROMPT_EDITS` (one step table `changelog`), and the checker dump `{"commands": ["c1", "c2"], "max_fixes": 3,
"protected": ["a/"]}`.

### 5.1 `step_order_restored`

| Test | Case | Expected |
|---|---|---|
| `test_data_without_an_order_comes_back_as_given` (param) | `None`, `"text"`, `["task_step_order"]`, `{}`, `{"task_edits": AN_EDITS}` | the result `is` the input |
| `test_the_step_table_is_put_in_the_named_order` | the four-step flow with its `step` table keyed in sorted order (`alpha`, `build`, `lint`, `zed`, as a store that sorts keys gives it), plus `task_step_order: ["zed", "alpha", "lint", "build"]` and another top-level key (`dry_run: True`) | `list(result["task_edits"]["step"]) == ["zed", "alpha", "lint", "build"]`; `"task_step_order" not in result`; `result["dry_run"] is True`; `result["task_edits"]["name"] == "task"`; each step table equal to its input |
| `test_the_input_is_not_mutated` | same payload, deep-copied beforehand | after the call, `data == copy`, `"task_step_order" in data`, and `list(data["task_edits"]["step"])` is still the sorted order |
| `test_an_order_that_does_not_name_the_step_tables_is_refused` (param, `pytest.raises(ValueError, match=...)` with the exact message) | ids: `missing-a-name` (`["zed"]`), `extra-name` (the four plus `"x"`), `a-name-twice` (`["zed", "zed", "alpha", "lint"]`), `not-a-list` (`"zed"`), `no-edits` (`{"task_step_order": ["zed"]}`), `edits-not-a-mapping` (`task_edits: "x"`), `no-step-table` (`task_edits: AN_EDITS`, order `[]`), `step-not-a-mapping` (`task_edits: {"step": ["zed"]}`), `a-name-not-a-string` (order `[1]`, step `{"1": {}}`), `an-unhashable-name` (order `[["zed"]]`, step `{"['zed']": {}}`) | `ValueError` with message `task_step_order must name exactly the tables of task_edits.step` |

The last two ids prove 4.3; they fail (with `KeyError`/`TypeError`) against a verbatim copy of today's body, which is the
red step for that fix.

### 5.2 `config_dump`

| Test | Case | Expected |
|---|---|---|
| `test_absent_check_and_edits_leave_the_dump` (param) | ids `neither`, `checker-only`, `edits-only`, `both`, on a base dump `{"dry_run": False, "check": None, "task_edits": None}` with the present values filled in (checker dump; `AN_EDITS`) | exactly the base without the keys whose argument is `None`; present values kept as given |
| `test_a_flow_with_two_step_tables_or_more_adds_the_order` (param) | ids `four-tables` (the four-step flow, order in `task_edits` is `zed, alpha, lint, build` while `dumped["task_edits"]["step"]` is keyed sorted), `two-tables` | `result["task_step_order"]` equals the names in `task_edits`' order (`["zed", "alpha", "lint", "build"]` for the first) |
| `test_a_flow_with_fewer_than_two_step_tables_adds_no_order` (param) | ids `no-edits` (`None`), `no-step-table` (`AN_EDITS`), `one-step-table` (`A_LOADED_PROMPT_EDITS`), `empty-step-table` (`{"step": {}}`), `step-not-a-mapping` (`{"step": ["zed", "alpha"]}`) | `"task_step_order" not in result` |
| `test_a_dump_missing_an_absent_key_is_accepted` | `dumped = {"dry_run": False}`, `check=None`, `task_edits=None` | result `== {"dry_run": False}` |

## 6. Out of scope

- Any record of `runstore`, `runstore/domain/run_config.py`, `run_tree.py`, the published re-exports and the adapters'
  repointing: sibling card `store-config` and the parent's 5.1 bullets after the first (they add the second user module
  of `step_order.py`).
- Any other rule of `models.py`: other validators, fields, defaults, `Status`, `canonical_status`, docstrings other
  than the removed `STEP_ORDER_KEY` one.
- The twin-drift gate tests of the parent's 5.3.
- Editing `tests/modules/runs/domain/test_models.py`, `tests/architecture/`, the profile or any gate.

## 7. Stop conditions

- `xarch where unlit/kernel/logic/step_order.py` or `uv run xarch check --strict` refuses the file with one user
  module: stop and report (the card says it was tried and accepted).
- Any test in `tests/modules/runs/domain/test_models.py` turns red: the move is wrong; find the mistake, never edit the
  test.
- The change passes 300 changed lines in `git diff -M --numstat`: stop and report.

## 8. Review focus (inputs no existing test exercised)

1. An order whose items are not strings (`[1]`, `[["a"]]`): refused with the `ValueError`, not a `KeyError` crash (4.3;
   pinned in 5.1).
2. An order naming a step twice while missing another: refused (pinned, `a-name-twice`).
3. A caller holding on to the payload after validation: the payload is not reordered or stripped (pinned,
   `test_the_input_is_not_mutated`).
4. A dump whose `step` keys came back in another order than `task_edits` (e.g. a mode that sorts): the order is taken
   from `task_edits`, the source of truth (pinned, `four-tables`).
5. `task_edits` present but `step` not a mapping (a hand-written profile): no order is dumped, and loading with an order
   is refused (pinned in 5.1 and 5.2, `step-not-a-mapping`).
