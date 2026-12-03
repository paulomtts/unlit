# 03.4.6.1 workflow: the runtime's state and the context codec

Card `efdcbfa8`, story S6 (the runtime) of phase 03 milestone 4. The first of the story's eight cards.

Parent designs, read first:

- `docs/superpowers/specs/2026-12-03-phase-03-milestone-4-workflow-design.md` (the **milestone design**). Sections 3
  to 7 (l. 50-136) bind this card. Its subject: §2, l. 35 (`runtime/state`, `context`, …); §3, l. 69-72 (`pygents`
  only in `workflow/adapters/`; what lives below pygents is `application/`, what is pygents is `adapters/`); §3,
  l. 74-75 (a port lands in the card whose code first uses it); §6, l. 113-124 (the runtime rules: real `pygents`, no
  wall clock, a defect is fixed and recorded); §7, l. 126-136 (how the tests come over); §8, l. 151 (S6's cut: "state
  and context codec" is its first card).
- `docs/superpowers/specs/2026-11-30-phase-03-engine-design.md` (the **phase design**), sections 5 to 7
  (l. 95-205); in particular §5, l. 112-116 (the engine speaks as `unlit`), §7, l. 177-191 (how `am`'s tests come
  over; the test map).
- `CLAUDE.md`, `AGENTS.md`, `docs/project/testing.md`, `docs/project/engine-test-map/README.md`,
  `docs/project/engine-deviations.md` (for the section style).

The `am` source is the pinned checkout `/home/mtts/Code/agent-manager-pin` (commit `74cc2a0`):
`src/agent_manager/runtime/state.py` (70 lines), `src/agent_manager/runtime/context.py` (87), and the tests
`tests/runtime/test_state.py` (5 test functions) and `tests/runtime/test_context.py` (6). Read them; never edit them,
never import them.

## 1. What this card delivers

1. `Adoption`: the turn a resumed run carries from its checkpoint's floor, a frozen value.
2. `RunDeps` and `current_run`: the bag of a running subtask's dependencies that the compiled tools read, with
   `take_adoption`.
3. The context codec: `encode` and `decode` between engine values and the JSON-only pool.
4. The pool's two helpers: `seed_item` and `binding_table`, with the reserved item ids `SUBTASK` and `SKIPPED`.
5. The reshaped `am` tests, the added tests of §6, the two new test maps (§7), and two deviations (§5).

These are the first `pygents` imports of `unlit/` and `tests/` outside `tests/scenario/`.

## 2. Out of scope

- **The rest of the runtime**, the later cards of S6: the thread bridge (`da7f6748`, 03.4.6.2), the walk
  (`c4d3cf88`, 03.4.6.3; `ce03275f`, 03.4.6.4), checkpoint hooks (03.4.6.5), compile (`5334e07d`, 03.4.6.6), the
  engine's entry (`e12a99f9`, 03.4.6.7) and loop (`6215a331`, 03.4.6.8). Nothing here sets `current_run`, builds a
  `RunDeps` outside tests, turns a saved floor into an `Adoption`, or saves a checkpoint.
- **No port, no fake, no service.** Nothing in this card touches git, files, processes, the clock or the
  environment. No Protocol is added to `application/ports/` (the dead-code guard would refuse it, milestone design
  l. 74-75).
- **The controller and `contract/`** stay untouched: the subtask-walk use case is S6's last cards'.
- **Bootstrap wiring** (`unlit/bootstrap/`): untouched.
- **`RESERVED_CONTEXT_KEYS`** already exists (`unlit/modules/workflow/domain/gate_verdict.py:6-18`); it is imported,
  not redeclared. `bind_arguments`/`gate_values` (`application/logic/binding.py`) and
  `application/logic/adoption.py` (`adoptable_attempt`, `reused_warning`) are unrelated and stay as they are.
- **Milestone 4's section of the map README** (story S7, card `b71967cd`): the two new maps are not added to any
  README table and their findings are not copied into the README's findings lists. `README.md`'s "Not yet brought
  over" table is S7's to update too.
- **No step seam replay**: neither file brings a step (`steps.json` has no `state` or `context` call), so there is no
  `steps_seam_*.md`.

## 3. Inherited constraints

- Placement by the profile; `uv run xarch where <path>` before creating any file (milestone design l. 52-53). The
  four places in §4 were checked with it on this card's base.
- `pygents` only in `unlit/modules/workflow/adapters/` (milestone design l. 69; the `pygents-only-in-workflow` check,
  `architecture/unlit/unlit.yaml:393`). `pydantic` only in `domain/` of an engine module (the
  `pydantic-only-in-engine-domains` check, `architecture/unlit/unlit.yaml:417`) and in tests.
- The card says "what does not need `pygents` goes to `application/`". The profile allows no library in
  `application/logic/` (`xarch where` reports `libraries: none`), and the codec needs `pydantic`'s `BaseModel`, so
  the `pygents`-free parts go to `domain/`, which allows `pydantic`; `RunDeps` and `current_run` are the
  `pygents`-side bag the compiled tools read and go to `adapters/` (§4).
- Code is brought over as it is: the layout changes, never what it does, except the two defects of §5, fixed and
  recorded in `docs/project/engine-deviations.md` (milestone design l. 122-124; `CLAUDE.md`).
- Text a person or an agent sees speaks as `unlit` (phase design l. 112-116). The only text this card carries,
  `"fixed subtask context"` and the ids `"subtask"`, `"skipped"`, names neither `am` nor `brd`: unchanged.
- Tests reshaped to `docs/project/testing.md`: each in its folder's tier and shape, no private names, nothing skipped
  or `xfail`, no wall clock (phase design l. 177-181; milestone design l. 116-122, 126-131). `RunDeps` is built by
  keyword in tests, never positionally with `None`s.
- The repository has no `pytest-asyncio` (`pyproject.toml:28-30` sets no asyncio mode): a test that awaits the pool
  or the queue is a plain `def test_...` that drives an `async def` scenario with `asyncio.run(...)`, as
  `tests/modules/runstore/adapters/test_live_control.py` does.
- No `#` comments in `unlit/` or `tests/`; docstrings state the contract only (no `am`, no history, no spec section
  numbers).
- Gates: `timeout 600 uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`, all green.

## 4. Behaviour

### 4.1 `Adoption` (`unlit/modules/workflow/domain/adoption.py`)

A frozen dataclass with exactly these fields, in this order: `phase: str`, `loop: int`, `source_run: str`,
`floor: int` (the field names and order of runstore's `TurnFloor`,
`unlit/modules/runstore/domain/checkpoint_row.py:6-16`, which `workflow` may not import). Two adoptions with the same
four values are equal; assigning a field raises `dataclasses.FrozenInstanceError`. No other behaviour.

### 4.2 `RunDeps` and `current_run` (`unlit/modules/workflow/adapters/run_state.py`)

`RunDeps` is a mutable dataclass with these fields, in this order (as `am` `runtime/state.py:35-58`):

| Field | Type | Default |
|---|---|---|
| `workflow` | `Any` | required |
| `store` | `Any` | required |
| `story_id` | `str` | required |
| `subtask` | `Any` | required |
| `agent_runner` | `Callable[..., Any] \| None` | required |
| `clock` | `Callable[[], Any]` | required |
| `stop` | `StopSignal \| None` (`unlit/kernel/stop.py`) | `None` |
| `warnings` | `list[str]` | a new empty list per instance |
| `skipped` | `list[str]` | a new empty list per instance |
| `running` | `str \| None` | `None` |
| `adopt` | `Adoption \| None` | `None` |
| `compiled` | `Any` | `None` |

`take_adoption(phase: str, loop: int) -> Adoption | None`:

- returns the carried `adopt` when it is not `None` and its `(phase, loop)` equals the arguments;
- otherwise returns `None`;
- in every case, match, mismatch or nothing carried, leaves `adopt` as `None`, so a second call returns `None`.

`current_run: ContextVar[RunDeps]`, named `"current_run"`, with no default: `current_run.get()` raises `LookupError`
until a value is set; a task started (with `asyncio.create_task` or as `asyncio.run`'s task) after `current_run.set(d)`
sees `d`.

The class's and the field docstrings state what each field holds for a caller (the field meanings of `am`
`runtime/state.py:40-56`, rewritten as contract: `stop` is the run's only stop; `running` is the phase whose tool was
entered last; `adopt` is the floor carried from the resume checkpoint until `take_adoption` consumes it; `compiled` is
the run's own compilation, `None` meaning the workflow's shared one). No mention of `am`, pygents internals or history.

### 4.3 The codec (`unlit/modules/workflow/domain/context_codec.py`)

`encode(value: Any) -> Any` returns a value `json.dumps` accepts whenever `value` is built only of the types below:

| Input | Output |
|---|---|
| a `pydantic.BaseModel` instance `m` of class `C` | `{"$model": f"{C.__module__}:{C.__qualname__}", "data": m.model_dump(mode="json")}`: dumped by field name, never by alias |
| a `PurePath` (so a `Path`) | `{"$path": str(value)}` |
| a `datetime` | `{"$dt": value.isoformat()}` |
| any `Mapping` | a `dict` with every key turned into `str(key)` and every value encoded |
| a `list` or a `tuple` | a `list` of the encoded items (a tuple comes back as a list) |
| anything else | itself, unchanged |

The checks are made in that order (a model is never treated as a mapping).

`decode(value: Any) -> Any` is the inverse over JSON values:

| Input | Output |
|---|---|
| a `dict` with the key `"$model"` | the model the tag names, validated from `data` in JSON mode (§5, D1) |
| a `dict` with the key `"$path"` (and no `"$model"`) | `Path(value["$path"])` |
| a `dict` with the key `"$dt"` (and neither of the above) | `datetime.fromisoformat(value["$dt"])` |
| any other `dict` | a `dict` with every value decoded |
| a `list` | a `list` of the decoded items |
| anything else | itself, unchanged |

So `decode(json.loads(json.dumps(encode(v)))) == v` for every `v` made of models, paths, datetimes, dicts with `str`
keys, lists and JSON scalars.

**A `$model` tag that names no model** raises `EngineError` (`unlit/modules/workflow/domain/errors.py`), whose
`reason` contains the tag text as given (§5, D2). That is each of: a tag that is not a string, or not of the form
`<module>:<qualname>` with exactly one `:` and both halves non-empty; a module that cannot be imported; a qualname part
that the module (or the previous part) has no attribute for; an object that is not a class derived from
`pydantic.BaseModel`. A tag that names a model whose `data` does not validate raises pydantic's `ValidationError`,
unchanged.

### 4.4 The pool (`unlit/modules/workflow/adapters/pool_codec.py`)

- `SUBTASK = "subtask"` and `SKIPPED = "skipped"`: the ids of the two items the engine reserves in the pool.
- `seed_item(binding: Mapping[str, Any]) -> pygents.ContextItem`: the item with `id == SUBTASK`,
  `description == "fixed subtask context"` and `content == encode(dict(binding))`.
- `binding_table(pool: ContextPool, memory: ContextQueue, phase: str) -> dict[str, Any]`:
  1. starts from `decode` of the `SUBTASK` item's content (a pool without it raises `KeyError`, as `ContextPool.get`
     does);
  2. adds every other pool item, in the pool's order, under its id, with its content decoded, except the items whose
     id is `SUBTASK`, `SKIPPED` or one of `RESERVED_CONTEXT_KEYS`: those never replace the seed's value (the item
     stays in the pool);
  3. sets `"feedback"` to a list, in queue order, of a new `dict` copy of each queue item's content that is a
     `Mapping` whose `"for"` equals `phase`; a queue item whose content is not a `Mapping` is ignored.

## 5. Deviations (fixed defects)

Each gets a section in `docs/project/engine-deviations.md` in that file's style: **`am`**, **`unlit`**, **Differs
from**, **Commit** (the implementer's commit), **Milestone 5**.

- **D1. A model is decoded in JSON mode.** `am` `decode` calls `cls.model_validate(data)` on the `mode="json"` dump,
  so a model with `strict=True` and a field of a type JSON carries as a string or a list (`Path`, `datetime`, a
  tuple) cannot be read back: `ValidationError` (checked on this card's base with pydantic, a strict model with a
  `Path`, a `datetime` and a `tuple[int, int]` field). `unlit` validates the data in JSON mode
  (`cls.model_validate_json(json.dumps(data))`), so it round-trips; a lax model and every result model of
  `domain/results.py` (strict, with string, number, boolean and list fields only) decode exactly as before. Differs
  from `am` `runtime/context.py:52-57` (no `am` test covers it); the `unlit` pin is §6's
  `test_a_strict_model_with_path_datetime_and_tuple_fields_round_trips`. Milestone 5: the replay need expect nothing.
- **D2. A tag that names no model is an `EngineError`.** `am` lets whatever Python raises escape (`ValueError` for a
  tag without one `:`, `ModuleNotFoundError`, `AttributeError`), and calls `model_validate` on any attribute the tag
  reaches, model or not. `unlit` raises `EngineError` naming the tag, and calls nothing on an object that is not a
  `BaseModel` subclass. Differs from `am` `runtime/context.py:52-57` (no `am` test covers it); the `unlit` pin is
  §6's `test_decode_refuses_a_tag_that_names_no_model`. Milestone 5: the replay need expect nothing (no recording
  holds a broken checkpoint).

Nothing else changes: tuples still come back as lists; a non-`str` key still becomes `str(key)`.

## 6. Tests

All four files are in the **unit** tier: each builds the value or calls the function and asks it, with real
in-memory `pygents` containers and no port, no fake, no I/O, no clock (the tier litmus `xarch where` prints for each
path). Names are suggestions; the meaning is fixed. Each line says what it proves.

### 6.1 `tests/modules/workflow/domain/test_adoption.py` (unit: a value's rule)

- `test_an_adoption_holds_a_turn_and_is_frozen` (reshaped from `am`'s first test): `Adoption("explore", 1,
  "run-earlier", 2)` equals an adoption built by keyword with the same values; its `dataclasses.fields` names are
  `("phase", "loop", "source_run", "floor")`; assigning `floor` raises `FrozenInstanceError`.

### 6.2 `tests/modules/workflow/adapters/test_run_state.py` (unit: the adapter's own values)

A helper builds `RunDeps(workflow=None, store=None, story_id="story", subtask=None, agent_runner=None,
clock=lambda: None, adopt=...)`.

- `test_run_deps_start_with_no_adoption` (moved): `adopt is None`; also (added assertions) `stop`, `running`,
  `compiled` are `None`, and `warnings`, `skipped` are empty lists not shared between two instances (appending to
  one leaves the other empty).
- `test_take_adoption_returns_a_match_once` (moved).
- `test_take_adoption_clears_on_a_mismatch`, parametrized `("explore", 1)` and `("commit", 0)` (moved).
- `test_take_adoption_with_nothing_carried_returns_none` (moved).
- `test_a_task_sees_the_run_set_before_it_starts` (added): before any `set` in a fresh `contextvars.Context`,
  `current_run.get()` raises `LookupError`; after `current_run.set(deps)`, a coroutine run as a task reads `deps`.
  Run the whole scenario inside `contextvars.copy_context().run(...)` so no value leaks into other tests.

### 6.3 `tests/modules/workflow/domain/test_context_codec.py` (unit: a pure translation)

- `test_round_trip_through_json` (moved): the `am` value (a `Path`, a UTC `datetime`, an `ExploreResult` with a
  `Verification`, from `unlit/modules/workflow/domain/results.py`) survives `encode` → `json.dumps` → `json.loads` →
  `decode` equal.
- `test_encode_tags_each_non_json_type` (added): the exact shapes of §4.3: the `$model` tag of `ExploreResult` is
  `"unlit.modules.workflow.domain.results:ExploreResult"` and its `data` holds `full_suite`, not `fullSuite`; `$path`;
  `$dt` equal to `isoformat()`; a tuple encodes to a list; a mapping key `1` becomes `"1"`.
- `test_decode_leaves_plain_json_alone` (added): scalars, `None`, and nested dicts and lists with no tag decode to
  themselves.
- `test_a_strict_model_with_path_datetime_and_tuple_fields_round_trips` (added, D1): a model declared at the test
  module's top level with `ConfigDict(strict=True)` and fields `Path`, `datetime`, `tuple[int, int]` round-trips
  through JSON equal.
- `test_decode_refuses_a_tag_that_names_no_model` (added, D2), parametrized: `"no-colon"`, `"a:b:c"`,
  `"unlit.no_such_module:X"`, `"unlit.modules.workflow.domain.results:NoSuchModel"`, `"pathlib:Path"` (a class, not a
  model): each raises `EngineError` whose `reason` contains the tag.
- `test_decode_lets_invalid_model_data_fail_validation` (added): a valid `ExploreResult` tag with `data` missing a
  required field raises `pydantic.ValidationError`.

### 6.4 `tests/modules/workflow/adapters/test_pool_codec.py` (unit: the adapter's translation over real in-memory pygents)

Each test is a plain `def` that runs its `async` body with `asyncio.run`.

- `test_binding_table_rebuilds_seed_results_and_feedback` (moved): as `am`, including that the feedback entry is a
  copy (`is not` the queue item's content).
- `test_binding_table_excludes_the_skipped_item` (moved): the table is exactly `{"branch": "b", "feedback": []}`.
- `test_binding_table_ignores_non_mapping_queue_items` (moved).
- `test_seed_item_is_the_reserved_subtask_item` (moved).
- `test_a_pooled_result_under_a_reserved_key_never_replaces_the_seed` (added; the `am` docstring's rule, which no `am`
  test proves): a pool item with id `"worktree"` and content `encode(Path("/other"))` leaves the table's `worktree` the
  seed's `Path("/w")`, and the item is still in `pool.items`.
- `test_binding_table_without_a_seed_raises_key_error` (added): an empty pool raises `KeyError`.

`am`'s `test_only_runtime_imports_pygents` is not reshaped: `xarch check --strict`'s `pygents-only-in-workflow` check
holds the same rule on every gate (§7).

## 7. Test maps and findings

Two new files in `docs/project/engine-test-map/`, in the style of `test_declared.md` (a `Source:` line naming the `am`
path at `74cc2a0`, the source file it tests, and card `efdcbfa8`; `## Findings`; `## Where each class went`;
`## Tests` with columns `am test | verdict | unlit test | note`, the `am` test written as `name:line`, aliases
declared as `` `X` is `tests/...py` ``). Every non-`left` row names a test that exists
(`tests/architecture/test_map_rows_name_real_tests.py`); every finding ends with its closing
(`tests/architecture/test_findings_name_their_closing.py`). The added tests of §6 are listed under an `## Added`
heading of the map of their file, one bullet each.

**`test_state.md`** (5 rows, none `left`): the first row `reshaped` (built by its own values, not from a `TurnFloor`),
the other four `moved`. Where each class went: `Adoption` → `unlit/modules/workflow/domain/adoption.py`; `RunDeps`,
`take_adoption`, `current_run` → `unlit/modules/workflow/adapters/run_state.py`. Findings:

1. No test proves that `Adoption`'s fields are runstore's `TurnFloor`'s: `workflow` may not import runstore's
   `domain/`, and `TurnFloor` is not in runstore's `contract/`; the field names are pinned on the `Adoption` side only.
   Milestone 4, card 03.4.6.5 (checkpoint hooks), whose code builds an `Adoption` from a saved floor.

**`test_context.md`** (6 rows): five `moved`, `test_only_runtime_imports_pygents` `left` with the note "held by `xarch
check --strict`'s `pygents-only-in-workflow` check (`architecture/unlit/unlit.yaml:393`)". Where each class went:
`encode`, `decode` → `unlit/modules/workflow/domain/context_codec.py`; `SUBTASK`, `SKIPPED`, `seed_item`,
`binding_table` → `unlit/modules/workflow/adapters/pool_codec.py`. Findings:

1. A `$model` tag names `unlit`'s module path (`unlit.modules.workflow.domain.results:ExploreResult`), not `am`'s, so
   a checkpoint `unlit` writes differs in text from one `am` wrote, and `unlit` cannot decode a model `am` tagged.
   Milestone 5: a replay that compares stored checkpoint state expects `unlit` module paths.
2. `decode` imports the module a `$model` tag names, with no allow-list: the checkpoint is the engine's own store, and
   whoever can write it can already change the code. None, by design.

D1 and D2 (§5) are not findings: each is a section of `engine-deviations.md`, and the map's `## Added` bullets of
their tests link that section.

## 8. For the planner

Three tasks, each with its own test cycle; the order matters only for imports:

1. `Adoption` (§4.1) with `test_adoption.py`; then `RunDeps`/`current_run` (§4.2) with `test_run_state.py`.
2. The codec (§4.3) with `test_context_codec.py`, both deviations included, and the two sections of
   `engine-deviations.md`.
3. The pool helpers (§4.4) with `test_pool_codec.py`; then the two maps (§7).

Each task runs `uv run xarch where <path>` before it creates a file and ends with the three gates green.

## 9. Done when

- The four source files behave as §4 and §5; the tests of §6 exist and pass.
- `test_state.md` and `test_context.md` exist as §7 says, and the two deviation sections are in
  `docs/project/engine-deviations.md`.
- `timeout 600 uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict` are green.
