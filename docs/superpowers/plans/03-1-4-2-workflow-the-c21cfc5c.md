# 03.1.4.2 workflow: the result models — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Bring `am`'s `results.py` (the pydantic models that validate an agent phase's result file, their table `RESULT_MODELS`, and `resolve_result_model`) and its 55 tests into `unlit`'s `workflow` module, behaviour unchanged.

**Architecture:** The eight models and `RESULT_MODELS` go to a new `unlit/modules/workflow/domain/results.py`, with docstrings rewritten to the contract. `resolve_result_model` goes to a new `unlit/modules/workflow/application/logic/result_model.py`, because the profile's `domain/` part holds classes only (see "Departure from the spec" below). Every test is unit tier. One test-map document records where each of `am`'s 55 tests went.

**Tech Stack:** Python 3.13 (PEP 695 type parameters are allowed), pydantic v2, pytest, ruff (line length 140; `PT` rules want `parametrize` names as one comma-separated string and rows as a list), xarch (`uv run xarch`). The `am` source is the read-only checkout `/home/mtts/Code/agent-manager-pin`: never edit, import or install it. You do not need to open it: every line you need is in this plan.

**Spec:** `docs/superpowers/specs/03-1-4-2-workflow-the-c21cfc5c.md` (prepended in full below, under "The spec").

**How this plan was made:** the code of Tasks 1-3 was written into this worktree at `edd4686`, run, and then removed again. With all of it applied, `uv run pytest -q` gave `3683 passed`, `uv run ruff check` gave `All checks passed!`, and `uv run xarch check --strict` gave `OK: no violations`. `tests/modules/workflow/domain/test_results.py` alone gave `67 passed`, and `tests/modules/workflow/application` alone gave `12 passed`.

## Departure from the spec (one, forced by a gate)

The spec places `resolve_result_model` in `unlit/modules/workflow/domain/results.py`, beside the models. With it
there, `uv run xarch check --strict` fails, and so does the guard test `tests/architecture/test_rules.py`:

```
weak: unlit/modules/workflow/domain/results.py:120: resolve_result_model is a function at the top level, but domain/ of modules/workflow holds classes (parts.domain.holds)
    fix: make resolve_result_model a method of the class whose rule it is, or move it to a part that holds functions: logic/, kernel-logic/
```

The spec itself names the alternative ("rather than being split into `application/logic/`"), and *design* §6 says a
split may move code, never what it does. So this plan follows the `fix:` line:

- `resolve_result_model` goes to `unlit/modules/workflow/application/logic/result_model.py` (a file named for the
  rule, as `application/logic/` asks). `uv run xarch where` on that path: "pure functions over the module's domain
  objects, one file per rule"; may import its own `application/logic/` and `domain/`, `kernel/`, `kernel/logic/`;
  libraries: **none**.
- Because that part may use no library, the function cannot import `pydantic.BaseModel` for its annotation. It is
  typed with a type parameter instead: `def resolve_result_model[M](name: str, table: Mapping[str, M], *, phase: str) -> M`.
  At run time nothing changes: it returns `table[name]` (the same object) or raises the same `EngineError` with the
  same message. A type checker now sees `type[BaseModel]` when given `RESULT_MODELS`, as before.
- Its tests (spec tests 12-14) go to `tests/modules/workflow/application/logic/test_result_model.py`, the path
  `xarch where` gives. That test part may not import `pydantic`, so `Canned` there is a plain `class Canned: pass`.
  The function never looks inside the class, so the proof is the same.
- Two package markers are new: `tests/modules/workflow/application/__init__.py` and
  `tests/modules/workflow/application/logic/__init__.py` (empty, as every other test folder has).
- The test map records this as Finding 3.

Nothing else departs from the spec. Two row ids carry no comma, so a map line that lists several ids stays readable.

## Global Constraints

- Code is brought over largely as it is; a move may reshape layout, never behaviour.
- No `#` comments in source or tests; docstrings state the contract only.
- No text names `am`, `brd` or `AM_`.
- No command, nothing wired into `unlit/cli/` or `unlit/bootstrap/`; `pygents` and `grafo` not used.
- Nothing in `contract/` or `domain/published.py`.
- `tests/scenario/` is frozen. Never loosen the profile, a guard, a gate or an existing test.
- Tests: unit tier; bare `def test_...`; a table is `pytest.mark.parametrize` with every row a `pytest.param(..., id="<the outcome as a sentence>")`; a table's body has no `if`, `for`, `while`, `try` or `match`; no test imports `_Result` or any other private name; none skipped or xfailed.
- Gates: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`.

## Review Focus

The five inputs the spec implies but its own test list does not exercise, most likely first. Each has a test in the
task that owns the code.

1. **A result file read as JSON text.** `dispatch` will read a file, so the payload reaches pydantic as JSON text
   (`model_validate_json`), where strict mode has its own rules. Expected: the same accept and refuse as from a dict.
   Task 1, `test_a_result_file_read_as_json_text_is_held_to_the_same_rules`.
2. **A float where an int is due** (`commit_count: 3.0`, what a model writes when it thinks in numbers). Expected:
   refused at `("commit_count",)`. Task 1, row `a float is not a commit count`.
3. **An unknown key nested inside `verification`.** Expected: refused at `("verification", "extra")`, not dropped.
   Task 1, row `a verification refuses an unknown key at its nested path`.
4. **`null` for a list field** (`lint: null` meaning "none"). Expected: refused at `("verification", "lint")`; the
   field description asks for an empty list. Task 1, row `none is not a lint list`.
5. **A result name in the wrong case** (`exploreresult`). Expected: an `EngineError` listing the seven names, never a
   case-folded match. Task 2, row `a lower-case name is unknown because names match with their case`.

---

## The spec (prepended verbatim)

The whole spec follows, unchanged, between the two rules. Where it places `resolve_result_model` in `domain/`, the
plan departs as stated above; nothing else differs.

---

# 03.1.4.2 workflow: the result models — spec

Card `c21cfc5c`, milestone 1 (inner rings) of phase 03, second subtask of story S4 (`22e2eb92`, "the model, the result
models and the gates"). Built on `edd4686`. Blocked by 03.1.4.1 (`a7d41c09`, done); blocks 03.1.4.3 (`c386b8bf`, "the
gates that judge a result").
Parent design: `docs/superpowers/specs/2026-11-30-phase-03-engine-design.md`, cited as *design* with line numbers.
Source: `am` at `74cc2a0`, the read-only checkout `/home/mtts/Code/agent-manager-pin`, cited as `am:<path>:<line>`,
with source paths under `src/agent_manager/` and test paths under `tests/`. Never edit, import or install it.

## Intent

`am:results.py` (177 lines) comes over, with the 55 test functions of `am:tests/test_results.py` (715 lines). It is the
set of pydantic models that validate the result file an agent phase writes, and the table that names them:

- `Verification`, `ExploreResult`, `CriticResult`, `SpecResult`, `PlanResult`, `ImplementResult`, `ReviewResult`,
  `ResolveResult`, and their shared private base `_Result`;
- `RESULT_MODELS`, the seven declared result models by class name;
- `resolve_result_model(name, table, *, phase)`.

Fields, types, nullability, strictness, the refusal of unknown keys, the serialisation aliases, the two `Verification`
field descriptions, the table's keys and the error message of `resolve_result_model` all stay as they are. Two things
change:

1. **The import of `EngineError`** comes from `unlit.modules.workflow.domain.errors`, where it already lives with the
   same signature (`reason`, keyword `phase`, `function`, `parameter`), not from `agent_manager.runtime.errors`.
2. **Docstrings say the contract only** (card rule). `am`'s docstrings cite design sections, addenda (R1, I3, D6),
   line numbers and names that do not exist in `unlit` (`workflow.task.TASK`, `workflow.integrate.INTEGRATE`,
   `walk._document_paths`, `steps/reducers`, `reducers.is_plan_hash`, `merge_completed_gate`, `models._Model`). A
   pydantic model's class docstring is its JSON Schema `description`, so this is the one observable change: the
   `description` key of each model's `model_json_schema()` changes. The exact new docstrings are given in B2 so the
   schema text is fixed, not left to taste. This is recorded under **Findings** in the test map.

## Inherited constraints

| Constraint | Source |
|---|---|
| Code is brought over largely as it is; a move may reshape layout, never behaviour | card; *design* §6 lines 161-162 |
| `workflow` holds `results` of `am` | *design* §6 line 146 |
| Pure code goes to `domain/` or `application/logic/`; code that touches the outside goes behind a port | *design* §6 lines 138-140; card |
| `pydantic` stays where records are validated on the way in or out; placement follows the profile | *design* §6 lines 152-154; card |
| Milestone 1 brings the pure parts only, the result models among them | *design* §7 line 171 |
| The engine speaks as `unlit` in text a person, agent or repository sees | *design* §5 lines 112-116; card |
| Tests are reshaped to this repository's tiers and shapes; no test reaches a private name; none skipped or xfailed | *design* §7 lines 177-181; card |
| The test map: every `am` test of the code brought over is listed against its `unlit` proof, or `left` with a reason; an unproved behaviour is a finding | *design* §7 lines 186-191; card |
| `tests/scenario/` is frozen | *design* §7 line 192; card |
| No command, nothing wired into `unlit/cli/` or `unlit/bootstrap/`; `pygents` and `grafo` not used | card |
| No `#` comments; docstrings state the contract only | card |
| Never loosen the profile, a guard, a gate or an existing test | card; `AGENTS.md` |
| Gates: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict` | card; *design* §7 lines 201-202 |

## Placement (verified with `uv run xarch where`)

| Path | Part | What `xarch where` says that matters here |
|---|---|---|
| `unlit/modules/workflow/domain/results.py` (new) | `domain/` of `workflow` | values and their validation; may import its own `domain/`, `kernel/`, `kernel/logic/`; library `pydantic` only; no clock, no I/O |
| `tests/modules/workflow/domain/test_results.py` (new) | unit tier | no I/O, no clock, no fakes; imports only the `workflow` domain and `kernel` (plus `pytest`, `pydantic`) |
| `docs/project/engine-test-map/test_results.md` (new) | documentation | named `<am test file name>.md`, as the sibling maps are |

The models are values whose validation is their invariant, so `domain/` is their place. `resolve_result_model` is a
lookup over those values with the module's own error; it stays beside them, as in `am`, rather than being split into
`application/logic/` (a split may move code, never what it does, and nothing calls it yet).

Nothing goes to `contract/` or `domain/published.py`: no other module names these models in this milestone, the card
forbids wiring, and `contract/` may not use `pydantic`. No twin exists: no name of this file is defined anywhere under
`unlit/` today.

### Files

- Create `unlit/modules/workflow/domain/results.py`.
- Create `tests/modules/workflow/domain/test_results.py`.
- Create `docs/project/engine-test-map/test_results.md`.

No other file changes.

## Behaviour

### B1. The shared base `_Result` (private)

`class _Result(BaseModel)` with `model_config = ConfigDict(extra="forbid", strict=True)`. Every model below subclasses
it, so for every one of them:

- an unknown key is refused (`extra_forbidden`), whatever its spelling, including a camelCase alias such as
  `commitCount` given to `ReviewResult` on input;
- no value is coerced: `1` or `"true"` is not a `bool`, `True` or `"3"` is not an `int`, `12345678` or `["a", "b"]` is
  not a `str`, `"uv run pytest"` is not a `list[str]`, `None` is not a `str`;
- a field annotated `X | None` is still required: it has no default, so leaving it out is refused (`missing`), while
  passing `None` is accepted.

No test imports `_Result`. Its docstring, contract only: "Every result model: unknown keys are refused and no value is
coerced."

### B2. The models (`unlit.modules.workflow.domain.results`)

Field order, names, types and aliases exactly as `am:results.py:39-145`. None has a default. The class docstrings, which
become each schema's `description`, are exactly:

| Model | Fields, in order | Docstring |
|---|---|---|
| `Verification` | `full_suite: list[str] = Field(serialization_alias="fullSuite")`; `typecheck: str = Field(description=...)`; `lint: list[str] = Field(description=...)` | `What the explore phase reports about how the repository is verified.` |
| `ExploreResult` | `refused: bool`, `reason: str \| None`, `summary: str`, `verification: Verification` | `The explore phase's result file.` |
| `CriticResult` | `blockers: bool`, `reason: str \| None`, `summary: str` | `The validate_spec and validate_plan phases' result file.` |
| `SpecResult` | `path: str`, `note: str \| None` | `The spec phase's result file: the path the agent says it wrote, and an optional note.` |
| `PlanResult` | `path: str`, `self_reviewed: bool`, `note: str \| None` | `The plan phase's result file.` |
| `ImplementResult` | `blocked: bool`, `blocked_reason: str \| None`, `resumed: bool`, `plan_hash: str`, `report: str` | `The implement phase's result file. plan_hash is any string; whether it is a well-formed plan hash is a gate's judgement, not this model's.` |
| `ReviewResult` | `findings: list[str]`, `unresolved_blockers: list[str]`, `fix_summary: str`, `porcelain: str`, `commit_count: int = Field(serialization_alias="commitCount")`, `tagged_count: int = Field(serialization_alias="taggedCount")`, `plan_hash: str` | `The review phase's result file. Validation reads snake_case only; a dump with by_alias=True writes commit_count and tagged_count as commitCount and taggedCount.` |
| `ResolveResult` | `resolved: bool`, `summary: str` | `The resolve phase's result file. resolved is the agent's claim; whether the merge completed is judged from the repository.` |

A docstring may wrap over several lines in the source; pydantic's description is the cleaned docstring. Use backticks
around names in the source docstrings or not, as long as the words are the ones above; the test checks only
`Verification`'s field descriptions byte for byte, not the class descriptions (see Findings 2).

The two `Verification` field descriptions are kept byte for byte (`am:results.py:44-55`); they are text an agent reads:

- `typecheck`: `"The repo's typecheck command, exactly as you would type it, or an empty string when it has none. Never prose such as 'none' or 'n/a'."`
- `lint`: `"The repo's lint commands, each exactly as you would type it, or an empty list when it has none."`

Consequences that the tests pin:

- **No length or format constraint anywhere.** An empty `summary` validates (`am:tests/test_results.py:645-656`
  relies on it: plausibility is the gate's job). `plan_hash="nope"` validates (`am:tests/test_results.py:392-404`).
- **Aliases are serialisation only.** `model_dump()` gives snake_case keys everywhere. `model_dump(by_alias=True)`
  gives `commitCount` and `taggedCount` for `ReviewResult` (and no `commit_count`/`tagged_count`), and
  `verification.fullSuite` nested inside an `ExploreResult`; every other key keeps its one spelling (`porcelain`,
  `plan_hash`, `typecheck`, `lint`, …). Validation accepts the snake_case names only.
- **The JSON Schema names snake_case only.** For every model, `model_json_schema()` has `required` equal to the set of
  its field names (all are required), `properties` equal to the same set, and `additionalProperties` `False`.
  `ExploreResult`'s schema holds `Verification` under `$defs`, with `required` `{"full_suite", "typecheck", "lint"}`.
- **A `SpecResult` round-trips:** `SpecResult(**spec.model_dump(mode="json")) == spec`.

### B3. `RESULT_MODELS: dict[str, type[BaseModel]]`

- Exactly seven keys, `ExploreResult`, `CriticResult`, `SpecResult`, `PlanResult`, `ImplementResult`, `ReviewResult`,
  `ResolveResult`, each mapped to the class of that `__name__` (the same object). Equality, not superset.
- `Verification` is not a key.
- Its attribute docstring, contract only: "Every result model a declared phase may name, keyed by class name.
  Verification is absent: it is reached only as ExploreResult.verification."

### B4. `resolve_result_model(name: str, table: Mapping[str, type[BaseModel]], *, phase: str) -> type[BaseModel]`

- Returns `table[name]`, the same object, when present. `table` is any mapping; it is not required to be
  `RESULT_MODELS`.
- Otherwise raises `EngineError` (from `unlit.modules.workflow.domain.errors`) with `phase=phase`, `function=None`,
  `parameter=None`, and `reason` exactly:

  ```
  f"declares result {name!r}, which no result model is registered for "
  f"(registered: {', '.join(sorted(table)) or 'nothing'}); a result file "
  "cannot be validated against a model that does not exist"
  ```

  so `str(error)` is `f"phase {phase!r}: " + reason`. With `RESULT_MODELS` the list reads
  `CriticResult, ExploreResult, ImplementResult, PlanResult, ResolveResult, ReviewResult, SpecResult`; with an empty
  table it reads `nothing`.
- Docstring, contract only: "The model class `name` names in `table`, or an `EngineError` naming the phase."

### B5. Module text

- Module docstring, one line, contract only: "The models that validate an agent phase's result file, and the table of
  them by name."
- No `#` comments in source or tests.
- No text names `am`, `brd` or `AM_` (none does in `am:results.py` outside its import), so nothing is renamed
  (*design* §5 lines 112-116).
- Importing the module reads no file and does nothing but define the classes and the table.

### Error paths

- A bad payload raises `pydantic.ValidationError`, nothing else. Each error's `loc` names the field at fault, nested
  where it is nested: `("verification", "full_suite")`, `("verification", "full_suite", 1)`, `("findings", 1)`; an
  unknown key's `loc` is the key itself.
- An unknown result name raises `EngineError`, a `RuntimeError`, with `.phase` set. No other refusal exists.

## Tests

Every test is **unit tier**: each proves a value rule by building a model (or calling the pure lookup) and asking it,
with no I/O, no clock, no fakes and no port. That is the tier `xarch where` gives
`tests/modules/workflow/domain/test_results.py`. The shape follows `docs/project/testing.md` §5.2-5.3 and the sibling
`tests/modules/workflow/domain/test_phases.py`: bare `def test_...` functions; a table is
`pytest.mark.parametrize` with every row a `pytest.param(..., id="<the outcome as a sentence>")`; a table's body has no
`if`, `for`, `while`, `try` or `match`; imports are names from `unlit.modules.workflow.domain.results` and
`unlit.modules.workflow.domain.errors`, never `_Result`.

Module-level helpers in the test file:

- `class Canned(BaseModel): summary: str`, the stand-in model for a table that is not `RESULT_MODELS`.
- `VERIFICATION = {"full_suite": ["uv run pytest"], "typecheck": "", "lint": []}`.
- `EXPLORE`, `CRITIC`, `SPEC`, `PLAN`, `IMPLEMENT`, `REVIEW`, `RESOLVE`: one valid payload dict per model, all fields
  present (for example `REVIEW = {"findings": [], "unresolved_blockers": [], "fix_summary": "nothing to fix",
  "porcelain": "", "commit_count": 3, "tagged_count": 3, "plan_hash": "a1b2c3d4"}`).
- `with_(payload, **changes)` returns a new dict with `changes` applied, and `without(payload, key)` a new dict with
  `key` removed, so each row states only what differs from the valid payload.

The tests (each line is one test; a table's rows are listed with it):

1. `test_a_valid_payload_is_accepted_as_given` — table `model, payload`; body
   `assert model.model_validate(payload).model_dump() == payload`. Rows: a full payload for each of the eight models;
   an `ExploreResult` with an empty `summary`; an `ExploreResult` with `refused=True` and a `reason`; an
   `ImplementResult` with `plan_hash="nope"`; a `CriticResult` with `blockers=True` and a `reason`; a `PlanResult`
   with `self_reviewed=True`; a `ReviewResult` with non-empty `findings`. Proves accept, no hidden default, no
   transformation, no length or format rule.
2. `test_a_bad_payload_is_refused_at_the_field` — table `model, payload, loc`; body: `pytest.raises(ValidationError)`,
   then `assert [error["loc"] for error in caught.value.errors()] == [loc]` (exactly one error, at that field). Rows,
   one per `am` refusal and the ones its tests imply:
   - missing: `ExploreResult` `summary`; `CriticResult` `reason` (nullable but required); `SpecResult` `note`
     (nullable but required) and `path`; `PlanResult` `path`; `ImplementResult` `plan_hash`; `ReviewResult`
     `tagged_count`; `ResolveResult` `resolved` and `summary`; `ExploreResult` `verification.full_suite` (`loc`
     `("verification", "full_suite")`);
   - not coerced: `ExploreResult` `refused=1`; `ExploreResult` `summary=None`; `CriticResult` `blockers="true"`;
     `SpecResult` `path=["a", "b"]`; `PlanResult` `path=["a", "b"]`; `ImplementResult` `plan_hash=12345678`;
     `ReviewResult` `commit_count="3"`; `ReviewResult` `commit_count=True`; `ResolveResult` `resolved` as `"yes"`,
     `"true"`, `1` and `None` (four rows); `verification.full_suite="uv run pytest"`; `verification.full_suite=
     ["uv run pytest", 3]` (`loc` `("verification", "full_suite", 1)`); `ReviewResult` `findings=["ok", None]`
     (`loc` `("findings", 1)`);
   - unknown key: `ExploreResult` `skill_invoked`; `CriticResult` `verdict`; `SpecResult` `self_reviewed`;
     `PlanResult` `skill_invoked`; `ImplementResult` `commits`; `ReviewResult` `commitCount` (the alias is not an
     input name); `ResolveResult` `conflict_files`.
3. `test_a_model_has_no_field_for_a_retired_key` — table `model, key`; `assert key not in model.model_fields`. Rows:
   `SpecResult`/`self_reviewed`, `PlanResult`/`skill_invoked`.
4. `test_a_plain_dump_names_every_field_in_snake_case` — a `ReviewResult` and an `ExploreResult` dumped without
   `by_alias`: `commit_count`, `tagged_count` and `verification["full_suite"]` present; `commitCount`, `taggedCount`,
   `fullSuite` absent.
5. `test_a_review_dumped_by_alias_names_the_two_counts_in_camel_case` — `model_dump(by_alias=True)` equals the full
   expected dict: `commitCount` and `taggedCount` with their values, every other key in snake_case
   (`porcelain`, `plan_hash`, …), no `commit_count`/`tagged_count`.
6. `test_an_explore_result_dumped_by_alias_names_full_suite_in_camel_case` — `dumped["verification"] ==
   {"fullSuite": ["uv run pytest"], "typecheck": "", "lint": []}`.
7. `test_a_spec_result_dumps_snake_case_and_round_trips` — `model_dump(mode="json")` equals `{"path": ...,
   "note": ...}` and validating it gives an equal model.
8. `test_the_schema_requires_every_field_and_forbids_extras` — table `model, fields`, eight rows; body asserts
   `set(schema["required"]) == fields`, `set(schema["properties"]) == fields`, `schema["additionalProperties"] is
   False`. The `ReviewResult` row's `fields` holds `commit_count` and `tagged_count`, so no camelCase name can be in
   the schema.
9. `test_the_explore_schema_holds_verification_under_its_defs` — `$defs["Verification"]["required"]` is
   `{"full_suite", "typecheck", "lint"}`.
10. `test_the_verification_schema_keeps_its_two_descriptions` — the `typecheck` and `lint` descriptions equal the two
    strings of B2 byte for byte (stronger than `am`'s substring check; `am:tests/test_results.py:710-715`).
11. `test_the_table_holds_exactly_the_seven_declared_names` — `set(RESULT_MODELS) ==` the seven names; `"Verification"
    not in RESULT_MODELS`.
12. `test_each_registered_name_resolves_to_its_own_class` — table over the seven names; body:
    `model = RESULT_MODELS[name]`, `assert model.__name__ == name`, `assert resolve_result_model(name, RESULT_MODELS,
    phase="explore") is model`.
13. `test_a_name_in_any_table_resolves_to_that_class` — `resolve_result_model("Canned", {"Canned": Canned},
    phase="explore") is Canned`.
14. `test_an_unknown_name_is_an_engine_error_naming_the_phase_and_the_registered_names` — table `name, table, phase,
    message`; body asserts `caught.value.phase == phase` and `str(caught.value) == message`, the full text of B4.
    Rows: `"ExploreResult"` against `{"Canned": Canned}` (lists `Canned`); `"VerifyResult"` against `RESULT_MODELS`
    (lists the seven, sorted); `"ExploreResult"` against `{}` (`registered: nothing`).

### The five tests that need the gates

`am:tests/test_results.py:599-656` call `reducers.review_gate`, `reducers.exploration_output_gate` and
`reducers.MIN_SUMMARY_LENGTH` (`am:steps/reducers.py`). Those land with card 03.1.4.3 (`c386b8bf`), which this card
blocks. They are mapped `left` with that reason. Their model half is proved here: tests 1 (an empty summary
validates), 4, 5 and 6 (the dumped keys). What the gate does with those dumps is not, and is Finding 1.

## The test map (`docs/project/engine-test-map/test_results.md`)

Same format as `docs/project/engine-test-map/test_phases.md`: a title, a source line (`am` at `74cc2a0`,
`tests/test_results.py`, testing `src/agent_manager/results.py`, card `c21cfc5c`), then `## Findings`, then
`## Where each class went` (every name of `am:results.py` → `unlit/modules/workflow/domain/results.py`), then
`## Tests`, a table `am test | verdict | unlit test | note` with exactly 55 rows, one per `def test_` of
`am:tests/test_results.py`, each named `name:line`. Verdicts are `moved`, `reshaped` (a table row, cited as
`test_x[row id]`) or `left`. The five gate tests (lines 599, 605, 615, 632, 645) are `left`: "needs the gates of
`steps/reducers`, brought by 03.1.4.3 (`c386b8bf`)", each with the `unlit` test that proves its model half in the note.

Findings:

1. Until 03.1.4.3 lands, no `unlit` test proves that a `ReviewResult` dump (by alias or plain) passes or blocks the
   real `review_gate`, or that an `ExploreResult` dump passes `exploration_output_gate` and an empty summary is stopped
   by it. The dumped keys themselves are proved (tests 4-6). 03.1.4.3 should carry those five tests against these
   models.
2. The class docstrings are rewritten to the contract (B2), so each model's JSON Schema `description` differs from
   `am`'s. The schema is embedded in an agent's prompt by the prompt code that story S5 (`849b7224`) brings; the field
   names, types, `required` and the two `Verification` field descriptions are unchanged and tested, the class
   descriptions are not pinned by a test.

## Out of scope

- The gates (`steps/reducers.py`) and their tests: card 03.1.4.3 (`c386b8bf`).
- The workflow model (`phases.py`) and `WorkflowError`: card 03.1.4.1 (`a7d41c09`), done.
- The declared workflows `TASK` and `INTEGRATE` that name these models, the prompt that embeds their schema, and
  `dispatch`, which reads a result file and validates it: stories S5 (`849b7224`) and milestone 4.
- Any `contract/` or `published.py` entry, any command, any wiring into `unlit/cli/` or `unlit/bootstrap/`.
- Any edit under `tests/scenario/`, to the profile, to a guard or to an existing test.

## Done when

- `unlit/modules/workflow/domain/results.py` defines B1-B5 and nothing else.
- `tests/modules/workflow/domain/test_results.py` holds tests 1-14, all passing, none skipped or xfailed, none
  importing a private name.
- `docs/project/engine-test-map/test_results.md` lists all 55 `am` tests, with the two findings.
- `uv run pytest -q`, `uv run ruff check` and `uv run xarch check --strict` are all green.

---

## File structure

| File | Task | Responsibility |
|---|---|---|
| `unlit/modules/workflow/domain/results.py` (new) | 1 | `_Result`, the seven result models and `Verification`, `RESULT_MODELS` |
| `tests/modules/workflow/domain/test_results.py` (new) | 1 | spec tests 1-11, plus Review Focus 1-4 |
| `unlit/modules/workflow/application/logic/result_model.py` (new) | 2 | `resolve_result_model` |
| `tests/modules/workflow/application/__init__.py` (new, empty) | 2 | package marker |
| `tests/modules/workflow/application/logic/__init__.py` (new, empty) | 2 | package marker |
| `tests/modules/workflow/application/logic/test_result_model.py` (new) | 2 | spec tests 12-14, plus Review Focus 5 |
| `docs/project/engine-test-map/test_results.md` (new) | 3 | the 55-row test map and its three findings |

Already there, used, not changed: `unlit/modules/workflow/domain/errors.py` defines
`EngineError(reason: str, *, phase: str | None = None, function: str | None = None, parameter: str | None = None)`,
a `RuntimeError` whose `str()` is `f"phase {phase!r}: {reason}"` when only `phase` is set.
`unlit/modules/workflow/application/logic/__init__.py` exists and is empty.

---

### Task 1: the result models and their table

**Files:**
- Create: `unlit/modules/workflow/domain/results.py`
- Test: `tests/modules/workflow/domain/test_results.py`

**Interfaces:**
- Consumes: nothing from this plan; `pydantic` (`BaseModel`, `ConfigDict`, `Field`).
- Produces: from `unlit.modules.workflow.domain.results`: the classes `Verification`, `ExploreResult`,
  `CriticResult`, `SpecResult`, `PlanResult`, `ImplementResult`, `ReviewResult`, `ResolveResult` (all
  `pydantic.BaseModel` subclasses through the private `_Result`), and
  `RESULT_MODELS: dict[str, type[BaseModel]]` with exactly the seven keys `ExploreResult`, `CriticResult`,
  `SpecResult`, `PlanResult`, `ImplementResult`, `ReviewResult`, `ResolveResult`. Task 2 imports `RESULT_MODELS`.

- [ ] **Step 1: Write the failing tests**

Create `tests/modules/workflow/domain/test_results.py` with exactly this content. It holds spec tests 1-11 in that
order, with `test_a_result_file_read_as_json_text_is_held_to_the_same_rules` (Review Focus 1) after test 2, and the
Review Focus rows 2-4 in the table of test 2. `with_` and `without` build each row from a valid payload, so a row
states only what differs. A refusal asserts the list of error locations, so each row proves exactly one error, at
that field.

```python
import json

import pytest
from pydantic import ValidationError

from unlit.modules.workflow.domain.results import (
    RESULT_MODELS,
    CriticResult,
    ExploreResult,
    ImplementResult,
    PlanResult,
    ResolveResult,
    ReviewResult,
    SpecResult,
    Verification,
)


def with_(payload, **changes):
    return {**payload, **changes}


def without(payload, key):
    return {name: value for name, value in payload.items() if name != key}


VERIFICATION = {"full_suite": ["uv run pytest"], "typecheck": "", "lint": []}
EXPLORE = {"refused": False, "reason": None, "summary": "read the result models and the gates", "verification": VERIFICATION}
CRITIC = {"blockers": False, "reason": None, "summary": "nothing blocking"}
SPEC = {"path": "docs/superpowers/specs/s.md", "note": None}
PLAN = {"path": "docs/superpowers/plans/p.md", "self_reviewed": False, "note": None}
IMPLEMENT = {"blocked": False, "blocked_reason": None, "resumed": False, "plan_hash": "a1b2c3d4", "report": "tasks 1-3 done"}
REVIEW = {
    "findings": [],
    "unresolved_blockers": [],
    "fix_summary": "nothing to fix",
    "porcelain": "",
    "commit_count": 3,
    "tagged_count": 3,
    "plan_hash": "a1b2c3d4",
}
RESOLVE = {"resolved": True, "summary": "kept both sides' edits"}


@pytest.mark.parametrize("model, payload", [
    pytest.param(Verification, VERIFICATION, id="a verification is accepted"),
    pytest.param(ExploreResult, EXPLORE, id="an explore result is accepted"),
    pytest.param(CriticResult, CRITIC, id="a critic result is accepted"),
    pytest.param(SpecResult, SPEC, id="a spec result is accepted"),
    pytest.param(PlanResult, PLAN, id="a plan result is accepted"),
    pytest.param(ImplementResult, IMPLEMENT, id="an implement result is accepted"),
    pytest.param(ReviewResult, REVIEW, id="a review result is accepted"),
    pytest.param(ResolveResult, RESOLVE, id="a resolve result is accepted"),
    pytest.param(ExploreResult, with_(EXPLORE, summary=""), id="an empty summary is left for the gate to judge"),
    pytest.param(ExploreResult, with_(EXPLORE, refused=True, reason="refused to explore"), id="a refusal with its reason is accepted"),
    pytest.param(ImplementResult, with_(IMPLEMENT, plan_hash="nope"), id="a malformed plan hash is left for the gate to judge"),
    pytest.param(CriticResult, with_(CRITIC, blockers=True, reason="the spec contradicts the gates"),
                 id="a critic result with blockers and its reason is accepted"),
    pytest.param(PlanResult, with_(PLAN, self_reviewed=True), id="a self-reviewed plan is accepted"),
    pytest.param(ReviewResult, with_(REVIEW, findings=["the alias only applies on dump"]), id="a review with findings is accepted"),
])
def test_a_valid_payload_is_accepted_as_given(model, payload):
    assert model.model_validate(payload).model_dump() == payload


@pytest.mark.parametrize("model, payload, loc", [
    pytest.param(ExploreResult, without(EXPLORE, "summary"), ("summary",), id="an explore result without a summary is refused"),
    pytest.param(CriticResult, without(CRITIC, "reason"), ("reason",), id="a critic result without its nullable reason is refused"),
    pytest.param(SpecResult, without(SPEC, "note"), ("note",), id="a spec result without its nullable note is refused"),
    pytest.param(SpecResult, without(SPEC, "path"), ("path",), id="a spec result without a path is refused"),
    pytest.param(PlanResult, without(PLAN, "path"), ("path",), id="a plan result without a path is refused"),
    pytest.param(ImplementResult, without(IMPLEMENT, "plan_hash"), ("plan_hash",), id="an implement result without a plan hash is refused"),
    pytest.param(ReviewResult, without(REVIEW, "tagged_count"), ("tagged_count",), id="a review result without a tagged count is refused"),
    pytest.param(ResolveResult, without(RESOLVE, "resolved"), ("resolved",), id="a resolve result without resolved is refused"),
    pytest.param(ResolveResult, without(RESOLVE, "summary"), ("summary",), id="a resolve result without a summary is refused"),
    pytest.param(ExploreResult, with_(EXPLORE, verification=without(VERIFICATION, "full_suite")), ("verification", "full_suite"),
                 id="a verification without a full suite is refused at its nested path"),
    pytest.param(ExploreResult, with_(EXPLORE, refused=1), ("refused",), id="one is not read as refused"),
    pytest.param(ExploreResult, with_(EXPLORE, summary=None), ("summary",), id="none is not a summary"),
    pytest.param(CriticResult, with_(CRITIC, blockers="true"), ("blockers",), id="the string true is not read as blockers"),
    pytest.param(SpecResult, with_(SPEC, path=["a", "b"]), ("path",), id="a list is not a spec path"),
    pytest.param(PlanResult, with_(PLAN, path=["a", "b"]), ("path",), id="a list is not a plan path"),
    pytest.param(ImplementResult, with_(IMPLEMENT, plan_hash=12345678), ("plan_hash",), id="a number is not a plan hash"),
    pytest.param(ReviewResult, with_(REVIEW, commit_count="3"), ("commit_count",), id="a numeric string is not a commit count"),
    pytest.param(ReviewResult, with_(REVIEW, commit_count=True), ("commit_count",), id="true is not the commit count one"),
    pytest.param(ReviewResult, with_(REVIEW, commit_count=3.0), ("commit_count",), id="a float is not a commit count"),
    pytest.param(ResolveResult, with_(RESOLVE, resolved="yes"), ("resolved",), id="the string yes is not read as resolved"),
    pytest.param(ResolveResult, with_(RESOLVE, resolved="true"), ("resolved",), id="the string true is not read as resolved"),
    pytest.param(ResolveResult, with_(RESOLVE, resolved=1), ("resolved",), id="one is not read as resolved"),
    pytest.param(ResolveResult, with_(RESOLVE, resolved=None), ("resolved",), id="none is not read as resolved"),
    pytest.param(ExploreResult, with_(EXPLORE, verification=with_(VERIFICATION, full_suite="uv run pytest")),
                 ("verification", "full_suite"), id="a string is not a full suite"),
    pytest.param(ExploreResult, with_(EXPLORE, verification=with_(VERIFICATION, full_suite=["uv run pytest", 3])),
                 ("verification", "full_suite", 1), id="a number inside the full suite is refused at its index"),
    pytest.param(ExploreResult, with_(EXPLORE, verification=with_(VERIFICATION, lint=None)), ("verification", "lint"),
                 id="none is not a lint list"),
    pytest.param(ReviewResult, with_(REVIEW, findings=["ok", None]), ("findings", 1),
                 id="none inside the findings is refused at its index"),
    pytest.param(ExploreResult, with_(EXPLORE, skill_invoked=True), ("skill_invoked",), id="an explore result refuses an unknown key"),
    pytest.param(ExploreResult, with_(EXPLORE, verification=with_(VERIFICATION, extra=1)), ("verification", "extra"),
                 id="a verification refuses an unknown key at its nested path"),
    pytest.param(CriticResult, with_(CRITIC, verdict="ok"), ("verdict",), id="a critic result refuses an unknown key"),
    pytest.param(SpecResult, with_(SPEC, self_reviewed=True), ("self_reviewed",), id="a spec result refuses self_reviewed"),
    pytest.param(PlanResult, with_(PLAN, skill_invoked=True), ("skill_invoked",), id="a plan result refuses skill_invoked"),
    pytest.param(ImplementResult, with_(IMPLEMENT, commits=3), ("commits",), id="an implement result refuses an unknown key"),
    pytest.param(ReviewResult, with_(REVIEW, commitCount=3), ("commitCount",), id="the camel case alias is not an input name"),
    pytest.param(ResolveResult, with_(RESOLVE, conflict_files=[]), ("conflict_files",), id="a resolve result refuses an unknown key"),
])
def test_a_bad_payload_is_refused_at_the_field(model, payload, loc):
    with pytest.raises(ValidationError) as caught:
        model.model_validate(payload)
    assert [error["loc"] for error in caught.value.errors()] == [loc]


def test_a_result_file_read_as_json_text_is_held_to_the_same_rules():
    assert ReviewResult.model_validate_json(json.dumps(REVIEW)).model_dump() == REVIEW
    with pytest.raises(ValidationError) as caught:
        ReviewResult.model_validate_json(json.dumps(with_(REVIEW, commit_count="3")))
    assert [error["loc"] for error in caught.value.errors()] == [("commit_count",)]


@pytest.mark.parametrize("model, key", [
    pytest.param(SpecResult, "self_reviewed", id="a spec result has no self_reviewed field"),
    pytest.param(PlanResult, "skill_invoked", id="a plan result has no skill_invoked field"),
])
def test_a_model_has_no_field_for_a_retired_key(model, key):
    assert key not in model.model_fields


def test_a_plain_dump_names_every_field_in_snake_case():
    review = ReviewResult.model_validate(REVIEW).model_dump()
    explore = ExploreResult.model_validate(EXPLORE).model_dump()
    assert (review["commit_count"], review["tagged_count"]) == (3, 3)
    assert "commitCount" not in review and "taggedCount" not in review
    assert explore["verification"]["full_suite"] == ["uv run pytest"]
    assert "fullSuite" not in explore["verification"]


def test_a_review_dumped_by_alias_names_the_two_counts_in_camel_case():
    assert ReviewResult.model_validate(REVIEW).model_dump(by_alias=True) == {
        "findings": [],
        "unresolved_blockers": [],
        "fix_summary": "nothing to fix",
        "porcelain": "",
        "commitCount": 3,
        "taggedCount": 3,
        "plan_hash": "a1b2c3d4",
    }


def test_an_explore_result_dumped_by_alias_names_full_suite_in_camel_case():
    dumped = ExploreResult.model_validate(EXPLORE).model_dump(by_alias=True)
    assert dumped["verification"] == {"fullSuite": ["uv run pytest"], "typecheck": "", "lint": []}


def test_a_spec_result_dumps_snake_case_and_round_trips():
    spec = SpecResult(path="docs/superpowers/specs/s.md", note="narrowed the card to three edits")
    dumped = spec.model_dump(mode="json")
    assert dumped == {"path": "docs/superpowers/specs/s.md", "note": "narrowed the card to three edits"}
    assert SpecResult(**dumped) == spec


@pytest.mark.parametrize("model, fields", [
    pytest.param(Verification, {"full_suite", "typecheck", "lint"}, id="verification"),
    pytest.param(ExploreResult, {"refused", "reason", "summary", "verification"}, id="explore"),
    pytest.param(CriticResult, {"blockers", "reason", "summary"}, id="critic"),
    pytest.param(SpecResult, {"path", "note"}, id="spec"),
    pytest.param(PlanResult, {"path", "self_reviewed", "note"}, id="plan"),
    pytest.param(ImplementResult, {"blocked", "blocked_reason", "resumed", "plan_hash", "report"}, id="implement"),
    pytest.param(ReviewResult, {"findings", "unresolved_blockers", "fix_summary", "porcelain", "commit_count", "tagged_count", "plan_hash"},
                 id="review with its counts in snake case"),
    pytest.param(ResolveResult, {"resolved", "summary"}, id="resolve"),
])
def test_the_schema_requires_every_field_and_forbids_extras(model, fields):
    schema = model.model_json_schema()
    assert set(schema["required"]) == fields
    assert set(schema["properties"]) == fields
    assert schema["additionalProperties"] is False


def test_the_explore_schema_holds_verification_under_its_defs():
    schema = ExploreResult.model_json_schema()
    assert set(schema["$defs"]["Verification"]["required"]) == {"full_suite", "typecheck", "lint"}


def test_the_verification_schema_keeps_its_two_descriptions():
    properties = Verification.model_json_schema()["properties"]
    assert properties["typecheck"]["description"] == (
        "The repo's typecheck command, exactly as you would type it, or an empty string when it has none. "
        "Never prose such as 'none' or 'n/a'."
    )
    assert properties["lint"]["description"] == (
        "The repo's lint commands, each exactly as you would type it, or an empty list when it has none."
    )


def test_the_table_holds_exactly_the_seven_declared_names():
    assert set(RESULT_MODELS) == {
        "ExploreResult",
        "CriticResult",
        "SpecResult",
        "PlanResult",
        "ImplementResult",
        "ReviewResult",
        "ResolveResult",
    }
    assert "Verification" not in RESULT_MODELS
```

- [ ] **Step 2: Run the tests to verify they fail**

Run: `timeout 300 uv run pytest -q tests/modules/workflow/domain/test_results.py`
Expected: FAIL, a collection error: `ModuleNotFoundError: No module named 'unlit.modules.workflow.domain.results'`.

- [ ] **Step 3: Write the implementation**

Create `unlit/modules/workflow/domain/results.py` with exactly this content. Field order, types and aliases are
`am`'s; the two `Verification` field descriptions are `am`'s byte for byte (they are text an agent reads); the class
docstrings are the spec's B2 text (pydantic turns each into the schema's `description`). There is no
`resolve_result_model` here: it is Task 2's, in `application/logic/`.

```python
"""The models that validate an agent phase's result file, and the table of them by name."""

from pydantic import BaseModel, ConfigDict, Field


class _Result(BaseModel):
    """Every result model: unknown keys are refused and no value is coerced."""

    model_config = ConfigDict(extra="forbid", strict=True)


class Verification(_Result):
    """What the explore phase reports about how the repository is verified."""

    full_suite: list[str] = Field(serialization_alias="fullSuite")
    typecheck: str = Field(
        description=(
            "The repo's typecheck command, exactly as you would type it, or an empty "
            "string when it has none. Never prose such as 'none' or 'n/a'."
        )
    )
    lint: list[str] = Field(
        description=(
            "The repo's lint commands, each exactly as you would type it, or an empty "
            "list when it has none."
        )
    )


class ExploreResult(_Result):
    """The explore phase's result file."""

    refused: bool
    reason: str | None
    summary: str
    verification: Verification


class CriticResult(_Result):
    """The validate_spec and validate_plan phases' result file."""

    blockers: bool
    reason: str | None
    summary: str


class SpecResult(_Result):
    """The spec phase's result file: the path the agent says it wrote, and an optional note."""

    path: str
    note: str | None


class PlanResult(_Result):
    """The plan phase's result file."""

    path: str
    self_reviewed: bool
    note: str | None


class ImplementResult(_Result):
    """The implement phase's result file.

    plan_hash is any string; whether it is a well-formed plan hash is a gate's judgement, not this model's.
    """

    blocked: bool
    blocked_reason: str | None
    resumed: bool
    plan_hash: str
    report: str


class ReviewResult(_Result):
    """The review phase's result file.

    Validation reads snake_case only; a dump with by_alias=True writes commit_count and tagged_count as commitCount and
    taggedCount.
    """

    findings: list[str]
    unresolved_blockers: list[str]
    fix_summary: str
    porcelain: str
    commit_count: int = Field(serialization_alias="commitCount")
    tagged_count: int = Field(serialization_alias="taggedCount")
    plan_hash: str


class ResolveResult(_Result):
    """The resolve phase's result file.

    resolved is the agent's claim; whether the merge completed is judged from the repository.
    """

    resolved: bool
    summary: str


RESULT_MODELS: dict[str, type[BaseModel]] = {
    "ExploreResult": ExploreResult,
    "CriticResult": CriticResult,
    "SpecResult": SpecResult,
    "PlanResult": PlanResult,
    "ImplementResult": ImplementResult,
    "ReviewResult": ReviewResult,
    "ResolveResult": ResolveResult,
}
"""Every result model a declared phase may name, keyed by class name.

Verification is absent: it is reached only as ExploreResult.verification.
"""

```

- [ ] **Step 4: Run the tests to verify they pass**

Run: `timeout 300 uv run pytest -q tests/modules/workflow/domain/test_results.py`
Expected: `67 passed`.

- [ ] **Step 5: Run the lint and architecture gates**

Run: `uv run ruff check && uv run xarch check --strict | grep "^OK"`
Expected: `All checks passed!` then `OK: no violations`. If `xarch` reports a `weak` finding naming a function at the
top level of `domain/`, you put `resolve_result_model` in this file: take it out (Task 2 places it).

- [ ] **Step 6: Commit**

```bash
git add unlit/modules/workflow/domain/results.py tests/modules/workflow/domain/test_results.py
git commit -m "workflow: the result models and RESULT_MODELS, from am's results.py"
```

---

### Task 2: `resolve_result_model`

**Files:**
- Create: `unlit/modules/workflow/application/logic/result_model.py`
- Create: `tests/modules/workflow/application/__init__.py` (empty)
- Create: `tests/modules/workflow/application/logic/__init__.py` (empty)
- Test: `tests/modules/workflow/application/logic/test_result_model.py`

**Interfaces:**
- Consumes: `RESULT_MODELS` from `unlit.modules.workflow.domain.results` (Task 1); `EngineError` from
  `unlit.modules.workflow.domain.errors` (exists).
- Produces: `unlit.modules.workflow.application.logic.result_model.resolve_result_model[M](name: str, table: Mapping[str, M], *, phase: str) -> M`.
  Returns `table[name]` (the same object), or raises `EngineError(reason, phase=phase)` with `function` and
  `parameter` left `None`. Nothing in this card calls it outside its tests; the dispatch of milestone 4 will.

- [ ] **Step 1: Create the two empty package markers**

```bash
mkdir -p tests/modules/workflow/application/logic
touch tests/modules/workflow/application/__init__.py tests/modules/workflow/application/logic/__init__.py
```

- [ ] **Step 2: Write the failing tests**

Create `tests/modules/workflow/application/logic/test_result_model.py` with exactly this content. `Canned` is a
plain class because a test of `application/logic/` may not import `pydantic`; the function never looks inside what
it returns. The last row of the error table is Review Focus 5.

```python
import pytest

from unlit.modules.workflow.application.logic.result_model import resolve_result_model
from unlit.modules.workflow.domain.errors import EngineError
from unlit.modules.workflow.domain.results import RESULT_MODELS


class Canned:
    pass


@pytest.mark.parametrize("name", [
    pytest.param("ExploreResult", id="explore resolves to its class"),
    pytest.param("CriticResult", id="critic resolves to its class"),
    pytest.param("SpecResult", id="spec resolves to its class"),
    pytest.param("PlanResult", id="plan resolves to its class"),
    pytest.param("ImplementResult", id="implement resolves to its class"),
    pytest.param("ReviewResult", id="review resolves to its class"),
    pytest.param("ResolveResult", id="resolve resolves to its class"),
])
def test_each_registered_name_resolves_to_its_own_class(name):
    model = RESULT_MODELS[name]
    assert model.__name__ == name
    assert resolve_result_model(name, RESULT_MODELS, phase="explore") is model


def test_a_name_in_any_table_resolves_to_that_class():
    assert resolve_result_model("Canned", {"Canned": Canned}, phase="explore") is Canned


@pytest.mark.parametrize("name, table, phase, message", [
    pytest.param("ExploreResult", {"Canned": Canned}, "explore",
                 "phase 'explore': declares result 'ExploreResult', which no result model is registered for "
                 "(registered: Canned); a result file cannot be validated against a model that does not exist",
                 id="a name outside a canned table lists the canned name"),
    pytest.param("VerifyResult", RESULT_MODELS, "verify",
                 "phase 'verify': declares result 'VerifyResult', which no result model is registered for "
                 "(registered: CriticResult, ExploreResult, ImplementResult, PlanResult, ResolveResult, ReviewResult, SpecResult); "
                 "a result file cannot be validated against a model that does not exist",
                 id="a name outside the shipped table lists the seven names sorted"),
    pytest.param("ExploreResult", {}, "explore",
                 "phase 'explore': declares result 'ExploreResult', which no result model is registered for "
                 "(registered: nothing); a result file cannot be validated against a model that does not exist",
                 id="a name against an empty table says nothing is registered"),
    pytest.param("exploreresult", RESULT_MODELS, "explore",
                 "phase 'explore': declares result 'exploreresult', which no result model is registered for "
                 "(registered: CriticResult, ExploreResult, ImplementResult, PlanResult, ResolveResult, ReviewResult, SpecResult); "
                 "a result file cannot be validated against a model that does not exist",
                 id="a lower-case name is unknown because names match with their case"),
])
def test_an_unknown_name_is_an_engine_error_naming_the_phase_and_the_registered_names(name, table, phase, message):
    with pytest.raises(EngineError) as caught:
        resolve_result_model(name, table, phase=phase)
    assert caught.value.phase == phase
    assert str(caught.value) == message
```

- [ ] **Step 3: Run the tests to verify they fail**

Run: `timeout 300 uv run pytest -q tests/modules/workflow/application`
Expected: FAIL, a collection error: `ModuleNotFoundError: No module named 'unlit.modules.workflow.application.logic.result_model'`.

- [ ] **Step 4: Write the implementation**

Create `unlit/modules/workflow/application/logic/result_model.py` with exactly this content. The message is `am`'s,
word for word; `EngineError` prefixes it with `phase '<phase>': `.

```python
"""Resolving a phase's declared result name to the model that validates its result file."""

from collections.abc import Mapping

from unlit.modules.workflow.domain.errors import EngineError


def resolve_result_model[M](name: str, table: Mapping[str, M], *, phase: str) -> M:
    """The model class `name` names in `table`, or an `EngineError` naming the phase."""
    model = table.get(name)
    if model is None:
        raise EngineError(
            f"declares result {name!r}, which no result model is registered for "
            f"(registered: {', '.join(sorted(table)) or 'nothing'}); a result file "
            "cannot be validated against a model that does not exist",
            phase=phase,
        )
    return model
```

- [ ] **Step 5: Run the tests to verify they pass**

Run: `timeout 300 uv run pytest -q tests/modules/workflow/application`
Expected: `12 passed`.

- [ ] **Step 6: Run the lint and architecture gates**

Run: `uv run ruff check && uv run xarch check --strict | grep "^OK"`
Expected: `All checks passed!` then `OK: no violations`. Do not import `pydantic` in this file or its test: the part
may use no library.

- [ ] **Step 7: Commit**

```bash
git add unlit/modules/workflow/application/logic/result_model.py tests/modules/workflow/application
git commit -m "workflow: resolve_result_model, from am's results.py, as a rule of application/logic"
```

---

### Task 3: the test map

**Files:**
- Create: `docs/project/engine-test-map/test_results.md`

**Interfaces:**
- Consumes: the test names and row ids of Tasks 1 and 2, exactly as written there.
- Produces: the map the card asks for: 55 `am` rows, plus the `added` rows.

- [ ] **Step 1: Write the map**

Create `docs/project/engine-test-map/test_results.md` with exactly this content. Its format follows the sibling
`docs/project/engine-test-map/test_phases.md`.

```markdown
# Test map: `am` `tests/test_results.py`

Source: `am` at `74cc2a0`, `tests/test_results.py`, which tests `src/agent_manager/results.py`. Card `c21cfc5c`.

## Findings

1. Until 03.1.4.3 (`c386b8bf`) lands, no `unlit` test proves that a `ReviewResult` dump (by alias or plain) passes or
   blocks the real `review_gate`, or that an `ExploreResult` dump passes `exploration_output_gate` and an empty summary
   is stopped by it. The dumped keys themselves are proved
   (`tests/modules/workflow/domain/test_results.py::test_a_plain_dump_names_every_field_in_snake_case`,
   `::test_a_review_dumped_by_alias_names_the_two_counts_in_camel_case`,
   `::test_an_explore_result_dumped_by_alias_names_full_suite_in_camel_case`). 03.1.4.3 should carry the five tests
   left below against these models.
2. The class docstrings are rewritten to the contract, so each model's JSON Schema `description` differs from `am`'s.
   The schema is embedded in an agent's prompt by the prompt code that story S5 (`849b7224`) brings. The field names,
   types, `required` and the two `Verification` field descriptions are unchanged and tested; the class descriptions are
   not pinned by a test.
3. `resolve_result_model` lives in `unlit/modules/workflow/application/logic/result_model.py`, not beside the models.
   The profile's `domain/` part holds classes only, and `uv run xarch check --strict` fails on a top-level function
   there (`parts.domain.holds`). `application/logic/` may use no library, so the function is typed with a type
   parameter, `resolve_result_model[M](name: str, table: Mapping[str, M], *, phase: str) -> M`, instead of
   `type[BaseModel]`. What it returns and raises, and its message, are unchanged.

## Where each class went

| `am` name | `unlit` place |
|---|---|
| `_Result`, `Verification`, `ExploreResult`, `CriticResult`, `SpecResult`, `PlanResult`, `ImplementResult`, `ReviewResult`, `ResolveResult`, `RESULT_MODELS` | `unlit/modules/workflow/domain/results.py` |
| `resolve_result_model` | `unlit/modules/workflow/application/logic/result_model.py` (Finding 3) |

## Tests

`R` is `tests/modules/workflow/domain/test_results.py`; `L` is
`tests/modules/workflow/application/logic/test_result_model.py`.

| `am` test | verdict | `unlit` test | note |
|---|---|---|---|
| `test_a_named_model_resolves_to_the_class:20` | moved | `L::test_a_name_in_any_table_resolves_to_that_class` | `Canned` is a plain class: `application/logic/` tests may not import `pydantic` |
| `test_an_unknown_result_name_is_a_named_engine_error:26` | reshaped | `L::test_an_unknown_name_is_an_engine_error_naming_the_phase_and_the_registered_names[a name outside a canned table lists the canned name]` | asserts the whole message, not substrings |
| `test_the_shipped_table_holds_exactly_the_seven_declared_names:36` | moved | `R::test_the_table_holds_exactly_the_seven_declared_names` | |
| `test_every_entry_is_the_class_its_key_names:50` | reshaped | `L::test_each_registered_name_resolves_to_its_own_class[explore resolves to its class, critic resolves to its class, spec resolves to its class, plan resolves to its class, implement resolves to its class, review resolves to its class, resolve resolves to its class]` | the loop is a table |
| `test_verification_is_not_registered:60` | reshaped | `R::test_the_table_holds_exactly_the_seven_declared_names` | folded into the table test |
| `test_an_unknown_name_now_lists_the_seven_registered_names:66` | reshaped | `L::test_an_unknown_name_is_an_engine_error_naming_the_phase_and_the_registered_names[a name outside the shipped table lists the seven names sorted]` | asserts the whole message; the `registered: nothing` case is its own row |
| `test_explore_result_accepts_a_full_payload:87` | reshaped | `R::test_a_valid_payload_is_accepted_as_given[an explore result is accepted]` | |
| `test_explore_result_rejects_a_missing_summary:103` | reshaped | `R::test_a_bad_payload_is_refused_at_the_field[an explore result without a summary is refused]` | asserts the error's `loc`, not a substring |
| `test_explore_result_does_not_coerce_one_into_refused:114` | reshaped | `R::test_a_bad_payload_is_refused_at_the_field[one is not read as refused]` | |
| `test_explore_result_rejects_none_for_the_non_nullable_summary:128` | reshaped | `R::test_a_bad_payload_is_refused_at_the_field[none is not a summary]` | |
| `test_explore_result_rejects_an_unknown_key:141` | reshaped | `R::test_a_bad_payload_is_refused_at_the_field[an explore result refuses an unknown key]` | |
| `test_verification_rejects_a_missing_full_suite_by_its_nested_path:154` | reshaped | `R::test_a_bad_payload_is_refused_at_the_field[a verification without a full suite is refused at its nested path]` | |
| `test_verification_rejects_a_non_list_full_suite:168` | reshaped | `R::test_a_bad_payload_is_refused_at_the_field[a string is not a full suite]` | |
| `test_verification_rejects_a_non_string_inside_full_suite:182` | reshaped | `R::test_a_bad_payload_is_refused_at_the_field[a number inside the full suite is refused at its index]` | |
| `test_critic_result_accepts_a_full_payload:194` | reshaped | `R::test_a_valid_payload_is_accepted_as_given[a critic result with blockers and its reason is accepted]` | |
| `test_critic_result_rejects_a_missing_reason:206` | reshaped | `R::test_a_bad_payload_is_refused_at_the_field[a critic result without its nullable reason is refused]` | |
| `test_critic_result_does_not_coerce_a_string_into_blockers:214` | reshaped | `R::test_a_bad_payload_is_refused_at_the_field[the string true is not read as blockers]` | |
| `test_critic_result_rejects_an_unknown_key:221` | reshaped | `R::test_a_bad_payload_is_refused_at_the_field[a critic result refuses an unknown key]` | |
| `test_spec_result_accepts_a_full_payload:230` | reshaped | `R::test_a_valid_payload_is_accepted_as_given[a spec result is accepted]` | |
| `test_spec_result_dumps_snake_case_keys_and_round_trips:240` | moved | `R::test_a_spec_result_dumps_snake_case_and_round_trips` | |
| `test_spec_result_rejects_a_missing_note:256` | reshaped | `R::test_a_bad_payload_is_refused_at_the_field[a spec result without its nullable note is refused]` | |
| `test_spec_result_rejects_a_missing_path:265` | reshaped | `R::test_a_bad_payload_is_refused_at_the_field[a spec result without a path is refused]` | |
| `test_spec_result_does_not_coerce_a_non_string_path:272` | reshaped | `R::test_a_bad_payload_is_refused_at_the_field[a list is not a spec path]` | |
| `test_spec_result_rejects_an_unknown_key:279` | reshaped | `R::test_a_bad_payload_is_refused_at_the_field[a spec result refuses self_reviewed]` and `R::test_a_model_has_no_field_for_a_retired_key[a spec result has no self_reviewed field]` | its two assertions are two tests |
| `test_the_spec_phases_result_name_resolves_to_the_spec_result_class:291` | reshaped | `L::test_each_registered_name_resolves_to_its_own_class[spec resolves to its class]` | |
| `test_plan_result_accepts_a_full_payload:299` | reshaped | `R::test_a_valid_payload_is_accepted_as_given[a self-reviewed plan is accepted]` | |
| `test_plan_result_rejects_a_missing_path:311` | reshaped | `R::test_a_bad_payload_is_refused_at_the_field[a plan result without a path is refused]` | |
| `test_plan_result_does_not_coerce_a_path_object_into_str:318` | reshaped | `R::test_a_bad_payload_is_refused_at_the_field[a list is not a plan path]` | |
| `test_plan_result_has_no_skill_invoked_field:325` | reshaped | `R::test_a_bad_payload_is_refused_at_the_field[a plan result refuses skill_invoked]` and `R::test_a_model_has_no_field_for_a_retired_key[a plan result has no skill_invoked field]` | its two assertions are two tests |
| `test_implement_result_accepts_a_full_payload:340` | reshaped | `R::test_a_valid_payload_is_accepted_as_given[an implement result is accepted]` | |
| `test_implement_result_rejects_a_missing_plan_hash:356` | reshaped | `R::test_a_bad_payload_is_refused_at_the_field[an implement result without a plan hash is refused]` | |
| `test_implement_result_does_not_coerce_a_number_into_plan_hash:365` | reshaped | `R::test_a_bad_payload_is_refused_at_the_field[a number is not a plan hash]` | |
| `test_implement_result_rejects_an_unknown_key:378` | reshaped | `R::test_a_bad_payload_is_refused_at_the_field[an implement result refuses an unknown key]` | |
| `test_implement_result_keeps_plan_hash_an_unconstrained_string:392` | reshaped | `R::test_a_valid_payload_is_accepted_as_given[a malformed plan hash is left for the gate to judge]` | |
| `test_review_result_accepts_a_full_payload:407` | reshaped | `R::test_a_valid_payload_is_accepted_as_given[a review with findings is accepted]` | |
| `test_review_result_rejects_a_missing_tagged_count:427` | reshaped | `R::test_a_bad_payload_is_refused_at_the_field[a review result without a tagged count is refused]` | |
| `test_review_result_does_not_coerce_a_numeric_string_into_commit_count:441` | reshaped | `R::test_a_bad_payload_is_refused_at_the_field[a numeric string is not a commit count]` | |
| `test_review_result_does_not_read_true_as_the_commit_count_one:456` | reshaped | `R::test_a_bad_payload_is_refused_at_the_field[true is not the commit count one]` | |
| `test_review_result_rejects_a_non_string_inside_findings:472` | reshaped | `R::test_a_bad_payload_is_refused_at_the_field[none inside the findings is refused at its index]` | |
| `test_review_result_rejects_an_unknown_key:487` | reshaped | `R::test_a_bad_payload_is_refused_at_the_field[the camel case alias is not an input name]` | |
| `test_review_result_dumps_the_two_counts_in_camel_case_only_under_by_alias:503` | reshaped | `R::test_a_review_dumped_by_alias_names_the_two_counts_in_camel_case` and `R::test_a_plain_dump_names_every_field_in_snake_case` | the by-alias dump is compared whole |
| `test_resolve_result_accepts_a_full_payload:525` | reshaped | `R::test_a_valid_payload_is_accepted_as_given[a resolve result is accepted]` | |
| `test_resolve_result_rejects_a_missing_resolved:534` | reshaped | `R::test_a_bad_payload_is_refused_at_the_field[a resolve result without resolved is refused]` | |
| `test_resolve_result_rejects_a_missing_summary:541` | reshaped | `R::test_a_bad_payload_is_refused_at_the_field[a resolve result without a summary is refused]` | |
| `test_resolve_result_does_not_coerce_a_non_bool_into_resolved:549` | reshaped | `R::test_a_bad_payload_is_refused_at_the_field[the string yes is not read as resolved, the string true is not read as resolved, one is not read as resolved, none is not read as resolved]` | its four values are four rows |
| `test_resolve_result_rejects_an_unknown_key:558` | reshaped | `R::test_a_bad_payload_is_refused_at_the_field[a resolve result refuses an unknown key]` | |
| `test_resolve_result_schema_requires_both_fields_and_forbids_extras:567` | reshaped | `R::test_the_schema_requires_every_field_and_forbids_extras[resolve]` | |
| `test_the_resolve_result_name_resolves_to_its_class:575` | reshaped | `L::test_each_registered_name_resolves_to_its_own_class[resolve resolves to its class]` | |
| `test_a_dumped_clean_review_passes_the_real_review_gate:599` | left | — | needs the gates of `steps/reducers`, brought by 03.1.4.3 (`c386b8bf`); its model half is `R::test_a_review_dumped_by_alias_names_the_two_counts_in_camel_case` (Finding 1) |
| `test_a_dump_without_by_alias_is_judged_by_the_real_review_gate_too:605` | left | — | needs the gates of `steps/reducers`, brought by 03.1.4.3 (`c386b8bf`); its model half is `R::test_a_plain_dump_names_every_field_in_snake_case` (Finding 1) |
| `test_a_dumped_review_with_no_commits_blocks_on_implement:615` | left | — | needs the gates of `steps/reducers`, brought by 03.1.4.3 (`c386b8bf`); its model half is `R::test_a_review_dumped_by_alias_names_the_two_counts_in_camel_case` (Finding 1) |
| `test_a_dumped_explore_result_passes_the_real_exploration_output_gate:632` | left | — | needs the gates of `steps/reducers`, brought by 03.1.4.3 (`c386b8bf`); its model half is `R::test_an_explore_result_dumped_by_alias_names_full_suite_in_camel_case` (Finding 1) |
| `test_the_models_leave_an_empty_summary_for_the_gate_to_judge:645` | left | — | needs the gates of `steps/reducers`, brought by 03.1.4.3 (`c386b8bf`); its model half is `R::test_a_valid_payload_is_accepted_as_given[an empty summary is left for the gate to judge]` (Finding 1) |
| `test_the_embedded_json_schema_names_snake_case_only:659` | reshaped | `R::test_the_schema_requires_every_field_and_forbids_extras[verification, explore, critic, spec, plan, implement, review with its counts in snake case, resolve]` and `R::test_the_explore_schema_holds_verification_under_its_defs` | every model now also has `properties` and `additionalProperties` checked |
| `test_the_verification_schema_tells_explore_to_use_an_empty_string_when_there_is_none:710` | reshaped | `R::test_the_verification_schema_keeps_its_two_descriptions` | byte for byte instead of substrings |
| — | added | `R::test_a_valid_payload_is_accepted_as_given[a verification is accepted, an empty summary is left for the gate to judge, a refusal with its reason is accepted, a plan result is accepted, a critic result is accepted, a review result is accepted]` | the dump equals the payload: no hidden default, no transformation |
| — | added | `R::test_a_bad_payload_is_refused_at_the_field[a float is not a commit count, none is not a lint list, a verification refuses an unknown key at its nested path]` | Review Focus of the plan |
| — | added | `R::test_a_result_file_read_as_json_text_is_held_to_the_same_rules` | a result file arrives as JSON text; strict mode holds there too |
| — | added | `L::test_an_unknown_name_is_an_engine_error_naming_the_phase_and_the_registered_names[a name against an empty table says nothing is registered, a lower-case name is unknown because names match with their case]` | |
```

- [ ] **Step 2: Check the map covers all 55 `am` tests**

Run: ``grep -c '^| `test_' docs/project/engine-test-map/test_results.md``
Expected: `55`.

Run: ``grep -c '^| `test_.*| left |' docs/project/engine-test-map/test_results.md``
Expected: `5`.

- [ ] **Step 3: Check every test the map names exists**

Run: `timeout 300 uv run pytest -q --collect-only tests/modules/workflow/domain/test_results.py tests/modules/workflow/application | tail -1`
Expected: a line starting `79 tests collected`. Then, for each `unlit` test name in the map, `grep -c "def <name>"` in the file the
`R` or `L` prefix names gives `1`; for each row id inside `[...]`, `grep -c 'id="<id>"'` in that file gives `1`.

- [ ] **Step 4: Run all three gates**

Run: `timeout 600 uv run pytest -q`
Expected: every test passes (`3683 passed` at `edd4686` plus this card).

Run: `uv run ruff check`
Expected: `All checks passed!`

Run: `uv run xarch check --strict | grep "^OK"`
Expected: `OK: no violations`

- [ ] **Step 5: Commit**

```bash
git add docs/project/engine-test-map/test_results.md
git commit -m "docs: the test map for am's tests/test_results.py"
```

---

## Self-review against the spec

- **B1** `_Result` with `extra="forbid", strict=True` and its docstring: Task 1. Unknown keys, no coercion,
  nullable-but-required: Task 1, test 2's rows.
- **B2** field order, types, aliases, the two descriptions byte for byte, the docstrings as given: Task 1 source;
  tests 1, 4-10. No length or format rule: rows `an empty summary is left for the gate to judge`,
  `a malformed plan hash is left for the gate to judge`.
- **B3** `RESULT_MODELS`, seven keys, equality, no `Verification`, its docstring: Task 1; test 11; identity per key:
  Task 2, test 12.
- **B4** `resolve_result_model`, same object, any mapping, `EngineError` with `phase` and the exact message
  (`registered: nothing` when empty): Task 2, tests 12-14. Placed in `application/logic/` (the departure above).
- **B5** module docstrings, no `#` comments, no `am`/`brd`/`AM_`, importing reads no file: Tasks 1-2 sources.
- **Error paths**: `ValidationError` with `loc` at the field, nested and indexed: test 2; `EngineError` with
  `.phase`: test 14.
- **Tests 1-14**: all present, named as the spec names them; 1-11 in Task 1, 12-14 in Task 2.
- **Test map**: 55 rows, five `left` for the gates with their model half, Findings 1 and 2 as the spec words them,
  Finding 3 for the departure: Task 3.
- **Done when**: Task 3 Step 4 runs the three gates.
- Placeholder scan: none. Every step has its full code or command.
- Names across tasks: `RESULT_MODELS`, `resolve_result_model`, `EngineError`, the test names and row ids in the map
  match the two test files character for character (checked by script when the plan was made).
<!-- task-pipeline: validated -->
