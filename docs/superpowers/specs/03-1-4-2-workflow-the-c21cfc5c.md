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
