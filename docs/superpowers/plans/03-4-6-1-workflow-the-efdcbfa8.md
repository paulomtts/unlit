# 03.4.6.1 workflow: the runtime's state and the context codec — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Bring `am`'s `runtime/state.py` and `runtime/context.py` over as `Adoption`, `RunDeps`/`current_run`,
`ContextCodec` (`encode`/`decode`, with the two fixed defects D1 and D2) and `PoolCodec` (`seed_item`/`binding_table`,
`SUBTASK`, `SKIPPED`), with `am`'s 11 tests reshaped, the added tests, two deviation sections and two new test maps.

**Architecture:** Four new files in `unlit/modules/workflow/`: `domain/adoption.py` (`Adoption`, a frozen dataclass),
`domain/run_state.py` (`RunDeps`, `current_run`), `domain/context_codec.py` (`ContextCodec`, static methods over
`pydantic`) and `adapters/pool_codec.py` (`PoolCodec`, static methods over real in-memory `pygents` containers). All
tests are unit tier. Nothing sets `current_run` or builds a `RunDeps` outside tests; no port, fake, service or bootstrap
change.

**Tech Stack:** Python 3.13, pydantic v2, pygents (`ContextItem`, `ContextPool`, `ContextQueue`), pytest, ruff, xarch
(all through `uv run ...`).

**Spec:** `docs/superpowers/specs/03-4-6-1-workflow-the-efdcbfa8.md` (card `efdcbfa8`). Read it first; this plan argues
from it. Parent designs it names: `docs/superpowers/specs/2026-12-03-phase-03-milestone-4-workflow-design.md` §3-§7 and
`docs/superpowers/specs/2026-11-30-phase-03-engine-design.md` §5-§7; also `CLAUDE.md`, `AGENTS.md`,
`docs/project/testing.md`, `docs/project/engine-test-map/README.md`, `docs/project/engine-deviations.md`. The `am` source
is the pinned checkout `/home/mtts/Code/agent-manager-pin` (commit `74cc2a0`): `src/agent_manager/runtime/state.py`,
`src/agent_manager/runtime/context.py`, `tests/runtime/test_state.py`, `tests/runtime/test_context.py`. Read them; never
edit or import them.

## Where this plan departs from the spec, and why

The spec's shape was checked against `uv run xarch check --strict` on this card's base (the code below was run, all
three gates green, then removed). Three of its choices fail the profile, which may not be loosened (`AGENTS.md`), so the
plan keeps the spec's behaviour and changes only where it lives and how it is called:

1. **Top-level functions are refused in `domain/` and `adapters/`.** `parts.domain.holds` and `parts.adapters.holds`
   report `encode`, `decode`, `seed_item` and `binding_table` as "a function at the top level, but ... holds classes"
   (a `strict:` failure). So they are static methods: `ContextCodec.encode`, `ContextCodec.decode` (plus
   `ContextCodec.model`, the tag lookup) and `PoolCodec.seed_item`, `PoolCodec.binding_table`. `SUBTASK` and `SKIPPED`
   stay module constants of `pool_codec.py`. Recorded as Finding 3 of `test_context.md`.
2. **`RunDeps` and `current_run` go to `domain/run_state.py`, not `adapters/run_state.py`.** A file of
   `workflow/adapters/` must import `infra/`, a `contract/` or an outside package (`parts.adapters.imports.must`), and
   `run_state.py` imports none. `domain/` may import `kernel/` (`StopSignal`) and its own `domain/` (`Adoption`), and
   `take_adoption` is a state transition of the value, `domain/`'s litmus. Its test moves with it to
   `tests/modules/workflow/domain/test_run_state.py`. Recorded as Finding 2 of `test_state.md`.
3. **`decode` imports nothing.** `importlib.import_module` is reported as a `dynamic` import, a `strict:` failure. So
   `ContextCodec.model` looks the tag's module up in `sys.modules` (the modules already loaded). Every result model is in
   `unlit/modules/workflow/domain/results.py`, which `declared_workflows_service.py` and `domain/dispatch.py` import, so
   the engine has it loaded before any checkpoint is decoded. The D2 row "a module that cannot be imported" becomes "a
   module that is not loaded"; the deviation section D2 says so, and `test_context.md` Finding 2 is rewritten (no
   allow-list is needed: nothing is imported).

Everything else is the spec's: the field lists, every rule of §4, the two deviations of §5, every test of §6 (in its
spec-named file, except `test_run_state.py`'s folder), the two maps of §7.

## Global Constraints

- Gates, all green at the end of every task: `timeout 600 uv run pytest -q`, `uv run ruff check`,
  `uv run xarch check --strict`.
- No `#` comments in `unlit/` or `tests/` (tool directives `# noqa`, `# type: ignore`, `# pragma:` stay).
- Docstrings state the contract only (what a caller can rely on): no `am`, no history, no spec section numbers.
- Placement by the profile: run `uv run xarch where <path>` before creating any file.
- `pygents` only in `unlit/modules/workflow/adapters/`; `pydantic` only in `domain/` of an engine module, and in tests.
- Code is brought over as it is, except D1 and D2, each a section of `docs/project/engine-deviations.md`
  (`**`am`.**`, `**`unlit`.**`, `**Differs from.**`, `**Commit.**`, `**Milestone 5.**`).
- Text a person or an agent sees speaks as `unlit`; `"fixed subtask context"`, `"subtask"` and `"skipped"` are unchanged.
- Tests: unit tier, no private names imported, nothing skipped or `xfail`, no wall clock; every parametrized row is a
  `pytest.param(..., id="<outcome sentence>")`; `RunDeps` is built by keyword, never positionally.
- No `pytest-asyncio`: a test that awaits the pool or the queue is a plain `def test_...` that runs an `async def` body
  with `asyncio.run(...)`.
- `tests/scenario/` is frozen; the `am` checkout is read, never edited.
- Untouched: `unlit/modules/workflow/application/` (no port, no service), `unlit/modules/workflow/contract/`,
  `unlit/bootstrap/`, `RESERVED_CONTEXT_KEYS` (imported from `unlit/modules/workflow/domain/gate_verdict.py`, never
  redeclared), `docs/project/engine-test-map/README.md` (the new maps go in no README table).
- Process safety: never `pkill`/`killall`/`kill` by pattern; stop a stuck run with `timeout`.

## Review Focus

1. **A `$model` tag that is malformed** (no `:`, two `:`, an empty half, not a string at all) — a caller expects an
   `EngineError` naming the tag, never a bare `ValueError`/`AttributeError`. Pinned in Task 2 by the first five rows of
   `test_decode_refuses_a_tag_that_names_no_model`.
2. **A tag that reaches something callable that is not a model** (`pathlib:Path`, `json:dumps`) — nothing may be called
   on it; an `EngineError` is raised. Pinned in Task 2 by the rows "a class that is not a model" and "a function that is
   not a model".
3. **A phase whose name is a reserved context key** (the `task` workflow's `worktree` phase) — its pooled result must
   never replace the engine's own `worktree` in the table, and must stay in the pool. Pinned in Task 3 by
   `test_a_pooled_result_under_a_reserved_key_never_replaces_the_seed`.
4. **Two `RunDeps` built without `warnings`/`skipped`** — a caller expects each its own lists, not one shared default.
   Pinned in Task 1 by `test_run_deps_start_with_no_adoption`.
5. **A strict model with fields JSON carries as strings or lists** (`Path`, `datetime`, `tuple`) — a checkpoint must
   read back what it wrote. Pinned in Task 2 by `test_a_strict_model_with_path_datetime_and_tuple_fields_round_trips`.

---

## File structure

| File | Part (`xarch where`) | Task | Responsibility |
|---|---|---|---|
| `unlit/modules/workflow/domain/adoption.py` (new) | domain | 1 | `Adoption` |
| `unlit/modules/workflow/domain/run_state.py` (new) | domain | 1 | `RunDeps`, `RunDeps.take_adoption`, `current_run` |
| `tests/modules/workflow/domain/test_adoption.py` (new) | unit | 1 | `Adoption`'s value rule |
| `tests/modules/workflow/domain/test_run_state.py` (new) | unit | 1 | `RunDeps` defaults, `take_adoption`, `current_run` |
| `unlit/modules/workflow/domain/context_codec.py` (new) | domain | 2 | `ContextCodec.encode`, `.decode`, `.model` |
| `tests/modules/workflow/domain/test_context_codec.py` (new) | unit | 2 | the codec, D1, D2 |
| `docs/project/engine-deviations.md` (append) | — | 2 | sections D1, D2 |
| `unlit/modules/workflow/adapters/pool_codec.py` (new) | adapters | 3 | `SUBTASK`, `SKIPPED`, `PoolCodec.seed_item`, `.binding_table` |
| `tests/modules/workflow/adapters/test_pool_codec.py` (new) | unit | 3 | the pool helpers over real in-memory `pygents` |
| `docs/project/engine-test-map/test_state.md` (new) | — | 3 | map of `am` `tests/runtime/test_state.py` |
| `docs/project/engine-test-map/test_context.md` (new) | — | 3 | map of `am` `tests/runtime/test_context.py` |

---

### Task 1: `Adoption`, `RunDeps` and `current_run`

**Files:**
- Create: `unlit/modules/workflow/domain/adoption.py`
- Create: `unlit/modules/workflow/domain/run_state.py`
- Test: `tests/modules/workflow/domain/test_adoption.py`
- Test: `tests/modules/workflow/domain/test_run_state.py`

**Interfaces:**
- Consumes: `StopSignal` from `unlit/kernel/stop.py` (as a type only).
- Produces: `Adoption(phase: str, loop: int, source_run: str, floor: int)`, frozen;
  `RunDeps(workflow, store, story_id: str, subtask, agent_runner: Callable[..., Any] | None, clock: Callable[[], Any],
  stop: StopSignal | None = None, warnings: list[str] = [], skipped: list[str] = [], running: str | None = None,
  adopt: Adoption | None = None, compiled: Any = None)` with `take_adoption(phase: str, loop: int) -> Adoption | None`;
  `current_run: ContextVar[RunDeps]` named `"current_run"`.

- [ ] **Step 1: Check the placements**

Run: `uv run xarch where unlit/modules/workflow/domain/adoption.py && uv run xarch where unlit/modules/workflow/domain/run_state.py && uv run xarch where tests/modules/workflow/domain/test_run_state.py`
Expected: `part: domain/ in module 'workflow'` for both sources (`libraries: pydantic`, `may import: its own module's
`domain/`, `kernel/`, `kernel/logic/``), and `kind: test, unit tier` for the test.

- [ ] **Step 2: Write the failing tests**

Create `tests/modules/workflow/domain/test_adoption.py`:

```python
import dataclasses

import pytest

from unlit.modules.workflow.domain.adoption import Adoption


def test_an_adoption_holds_a_turn_and_is_frozen():
    adoption = Adoption("explore", 1, "run-earlier", 2)

    assert adoption == Adoption(phase="explore", loop=1, source_run="run-earlier", floor=2)
    assert tuple(field.name for field in dataclasses.fields(Adoption)) == ("phase", "loop", "source_run", "floor")
    with pytest.raises(dataclasses.FrozenInstanceError):
        adoption.floor = 3  # type: ignore[misc]
```

Create `tests/modules/workflow/domain/test_run_state.py`:

```python
import asyncio
import contextvars

import pytest

from unlit.modules.workflow.domain.adoption import Adoption
from unlit.modules.workflow.domain.run_state import RunDeps, current_run


def deps(adopt: Adoption | None = None) -> RunDeps:
    return RunDeps(
        workflow=None, store=None, story_id="story", subtask=None, agent_runner=None, clock=lambda: None, adopt=adopt
    )


def test_run_deps_start_with_no_adoption():
    first, second = deps(), deps()

    assert first.adopt is None
    assert (first.stop, first.running, first.compiled) == (None, None, None)
    assert (first.warnings, first.skipped) == ([], [])
    first.warnings.append("w")
    first.skipped.append("critic")
    assert (second.warnings, second.skipped) == ([], [])


def test_take_adoption_returns_a_match_once():
    adoption = Adoption("explore", 0, "run-earlier", 3)
    carried = deps(adopt=adoption)

    assert carried.take_adoption("explore", 0) == adoption
    assert carried.adopt is None
    assert carried.take_adoption("explore", 0) is None


@pytest.mark.parametrize("phase, loop", [
    pytest.param("explore", 1, id="the same phase on another loop is a mismatch"),
    pytest.param("commit", 0, id="another phase on the same loop is a mismatch"),
])
def test_take_adoption_clears_on_a_mismatch(phase, loop):
    carried = deps(adopt=Adoption("explore", 0, "run-earlier", 3))

    assert carried.take_adoption(phase, loop) is None
    assert carried.adopt is None


def test_take_adoption_with_nothing_carried_returns_none():
    empty = deps()

    assert empty.take_adoption("explore", 0) is None
    assert empty.adopt is None


def test_a_task_sees_the_run_set_before_it_starts():
    running = deps()

    async def read() -> RunDeps:
        return current_run.get()

    async def scenario() -> RunDeps:
        current_run.set(running)
        return await asyncio.create_task(read())

    def isolated() -> tuple[bool, RunDeps]:
        with pytest.raises(LookupError):
            current_run.get()
        return True, asyncio.run(scenario())

    assert contextvars.Context().run(isolated) == (True, running)
```

`contextvars.Context().run(isolated)` runs the scenario in a new, empty context: `current_run.get()` raises there
whatever another test set, and the `set` inside never leaks out.

- [ ] **Step 3: Run the tests to verify they fail**

Run: `timeout 300 uv run pytest -q tests/modules/workflow/domain/test_adoption.py tests/modules/workflow/domain/test_run_state.py`
Expected: 2 errors during collection, `ModuleNotFoundError: No module named 'unlit.modules.workflow.domain.adoption'`.

- [ ] **Step 4: Write `Adoption`**

Create `unlit/modules/workflow/domain/adoption.py`:

```python
"""The turn a resumed run carries from its checkpoint's floor."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Adoption:
    """A turn a resumed run carries from its checkpoint's floor: the `phase` and `loop` of the turn, the run
    `source_run` that recorded it, and the `floor` of that turn's count. Equal when all four values are equal.
    """

    phase: str
    loop: int
    source_run: str
    floor: int
```

- [ ] **Step 5: Write `RunDeps` and `current_run`**

Create `unlit/modules/workflow/domain/run_state.py`:

```python
"""The dependencies of a running subtask, reachable by the compiled tools through `current_run`."""

from collections.abc import Callable
from contextvars import ContextVar
from dataclasses import dataclass, field
from typing import Any

from unlit.kernel.stop import StopSignal
from unlit.modules.workflow.domain.adoption import Adoption


@dataclass
class RunDeps:
    """What the compiled tools of a running subtask read: its workflow, store, story, subtask, agent runner and clock.

    `warnings` and `skipped` start as new empty lists of this instance's own.
    """

    workflow: Any
    store: Any
    story_id: str
    subtask: Any
    agent_runner: Callable[..., Any] | None
    clock: Callable[[], Any]
    stop: StopSignal | None = None
    """The run's only stop, or `None` when the run has none."""
    warnings: list[str] = field(default_factory=list)
    skipped: list[str] = field(default_factory=list)
    running: str | None = None
    """The phase whose tool was entered last, or `None` before any was."""
    adopt: Adoption | None = None
    """The floor carried from the resume checkpoint, until `take_adoption` consumes it."""
    compiled: Any = None
    """The run's own compilation, whose turns the tools build; `None` means the workflow's shared one."""

    def take_adoption(self, phase: str, loop: int) -> Adoption | None:
        """The carried adoption when it is for `(phase, loop)`, else `None`; `adopt` is `None` afterwards in every case."""
        carried, self.adopt = self.adopt, None
        if carried is not None and (carried.phase, carried.loop) == (phase, loop):
            return carried
        return None


current_run: ContextVar[RunDeps] = ContextVar("current_run")
"""The running subtask's `RunDeps`: unset until a caller sets it, and seen by every task started after the set."""
```

- [ ] **Step 6: Run the tests to verify they pass**

Run: `timeout 300 uv run pytest -q tests/modules/workflow/domain/test_adoption.py tests/modules/workflow/domain/test_run_state.py`
Expected: `7 passed`.

- [ ] **Step 7: Run the gates**

Run: `timeout 600 uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all pass; `All checks passed!`; `OK: no violations` with no `strict:` line.

- [ ] **Step 8: Commit**

```bash
git add unlit/modules/workflow/domain/adoption.py unlit/modules/workflow/domain/run_state.py tests/modules/workflow/domain/test_adoption.py tests/modules/workflow/domain/test_run_state.py
git commit -m "feat(workflow): Adoption, RunDeps and current_run, the state a running subtask's tools read"
```

---

### Task 2: `ContextCodec`, with D1 and D2

**Files:**
- Create: `unlit/modules/workflow/domain/context_codec.py`
- Test: `tests/modules/workflow/domain/test_context_codec.py`
- Modify: `docs/project/engine-deviations.md` (append two sections at the end)

**Interfaces:**
- Consumes: `EngineError(reason: str, *, phase=None, function=None, parameter=None)` from
  `unlit/modules/workflow/domain/errors.py` (its `.reason` is the text given); `ExploreResult`, `Verification` from
  `unlit/modules/workflow/domain/results.py` (tests only).
- Produces: `ContextCodec.encode(value: Any) -> Any`, `ContextCodec.decode(value: Any) -> Any`,
  `ContextCodec.model(tag: Any) -> type[BaseModel]`, all `@staticmethod`. Task 3 calls `ContextCodec.encode` and
  `ContextCodec.decode`.

- [ ] **Step 1: Check the placement**

Run: `uv run xarch where unlit/modules/workflow/domain/context_codec.py && uv run xarch where tests/modules/workflow/domain/test_context_codec.py`
Expected: `part: domain/ in module 'workflow'`, `libraries: pydantic`; the test `kind: test, unit tier`.

- [ ] **Step 2: Write the failing tests**

Create `tests/modules/workflow/domain/test_context_codec.py`:

```python
import json
from datetime import UTC, datetime
from pathlib import Path

import pytest
from pydantic import BaseModel, ConfigDict, ValidationError

from unlit.modules.workflow.domain.context_codec import ContextCodec
from unlit.modules.workflow.domain.errors import EngineError
from unlit.modules.workflow.domain.results import ExploreResult, Verification


class StrictRecord(BaseModel):
    model_config = ConfigDict(strict=True)

    where: Path
    at: datetime
    span: tuple[int, int]


def through_json(value):
    return ContextCodec.decode(json.loads(json.dumps(ContextCodec.encode(value))))


def explore_result() -> ExploreResult:
    return ExploreResult(
        refused=False,
        reason=None,
        summary="s" * 80,
        verification=Verification(full_suite=["uv run pytest"], typecheck="", lint=[]),
    )


def test_round_trip_through_json():
    value = {
        "worktree": Path("/r/.claude/worktrees/m6/x"),
        "at": datetime(2026, 9, 25, tzinfo=UTC),
        "explore": explore_result(),
    }

    assert through_json(value) == value


def test_encode_tags_each_non_json_type():
    at = datetime(2026, 9, 25, 7, 30, tzinfo=UTC)

    encoded = ContextCodec.encode({"result": explore_result(), "path": Path("/w"), "at": at, "pair": (1, 2), 1: "one"})

    assert encoded["result"]["$model"] == "unlit.modules.workflow.domain.results:ExploreResult"
    assert encoded["result"]["data"]["verification"] == {"full_suite": ["uv run pytest"], "typecheck": "", "lint": []}
    assert encoded["path"] == {"$path": "/w"}
    assert encoded["at"] == {"$dt": at.isoformat()}
    assert encoded["pair"] == [1, 2]
    assert encoded["1"] == "one"


@pytest.mark.parametrize("value", [
    pytest.param("text", id="a string is itself"),
    pytest.param(7, id="an integer is itself"),
    pytest.param(1.5, id="a float is itself"),
    pytest.param(True, id="a boolean is itself"),
    pytest.param(None, id="None is itself"),
    pytest.param({"a": [1, {"b": None}], "c": {"d": "e"}}, id="nested dicts and lists with no tag are themselves"),
])
def test_decode_leaves_plain_json_alone(value):
    assert ContextCodec.decode(value) == value


def test_a_strict_model_with_path_datetime_and_tuple_fields_round_trips():
    record = StrictRecord(where=Path("/w/x"), at=datetime(2026, 9, 25, tzinfo=UTC), span=(1, 2))

    assert through_json({"record": record}) == {"record": record}


@pytest.mark.parametrize("tag", [
    pytest.param("no-colon", id="a tag without a colon"),
    pytest.param("a:b:c", id="a tag with two colons"),
    pytest.param(":ExploreResult", id="a tag with an empty module"),
    pytest.param("unlit.modules.workflow.domain.results:", id="a tag with an empty qualname"),
    pytest.param(7, id="a tag that is not a string"),
    pytest.param("unlit.no_such_module:X", id="a module that is not loaded"),
    pytest.param("unlit.modules.workflow.domain.results:NoSuchModel", id="a name the module does not hold"),
    pytest.param("pathlib:Path", id="a class that is not a model"),
    pytest.param("json:dumps", id="a function that is not a model"),
])
def test_decode_refuses_a_tag_that_names_no_model(tag):
    with pytest.raises(EngineError) as raised:
        ContextCodec.decode({"$model": tag, "data": {}})

    assert repr(tag) in raised.value.reason


def test_decode_lets_invalid_model_data_fail_validation():
    data = ContextCodec.encode(explore_result())["data"]
    del data["summary"]

    with pytest.raises(ValidationError):
        ContextCodec.decode({"$model": "unlit.modules.workflow.domain.results:ExploreResult", "data": data})
```

`StrictRecord` sits at the module's top level so its `$model` tag (`tests.modules.workflow.domain.test_context_codec:StrictRecord`)
names a module pytest has loaded. Each refusal row checks `repr(tag)` is in `reason`: the message quotes the tag as
given, so the non-string row `7` is found as `7`.

- [ ] **Step 3: Run the tests to verify they fail**

Run: `timeout 300 uv run pytest -q tests/modules/workflow/domain/test_context_codec.py`
Expected: 1 error during collection, `ModuleNotFoundError: No module named 'unlit.modules.workflow.domain.context_codec'`.

- [ ] **Step 4: Write `ContextCodec`**

Create `unlit/modules/workflow/domain/context_codec.py`:

```python
"""The codec between engine values and the JSON-only context pool."""

import json
import sys
from collections.abc import Mapping
from datetime import datetime
from pathlib import Path, PurePath
from typing import Any

from pydantic import BaseModel

from unlit.modules.workflow.domain.errors import EngineError


class ContextCodec:
    """Turns engine values into JSON values and back."""

    @staticmethod
    def encode(value: Any) -> Any:
        """`value` as JSON values.

        A pydantic model becomes `{"$model": "<module>:<qualname>", "data": <its JSON dump by field name>}`, a path
        `{"$path": <str>}`, a datetime `{"$dt": <isoformat>}`, a mapping a dict with every key `str(key)`, a list or a
        tuple a list, each item encoded; anything else is returned unchanged.
        """
        if isinstance(value, BaseModel):
            cls = type(value)
            return {"$model": f"{cls.__module__}:{cls.__qualname__}", "data": value.model_dump(mode="json")}
        if isinstance(value, PurePath):
            return {"$path": str(value)}
        if isinstance(value, datetime):
            return {"$dt": value.isoformat()}
        if isinstance(value, Mapping):
            return {str(key): ContextCodec.encode(item) for key, item in value.items()}
        if isinstance(value, list | tuple):
            return [ContextCodec.encode(item) for item in value]
        return value

    @staticmethod
    def decode(value: Any) -> Any:
        """The inverse of `encode` over JSON values: each tag back to its model, `Path` or `datetime`, recursively.

        A model's `data` is validated in JSON mode, and data that does not validate raises pydantic's
        `ValidationError`. A `$model` tag that names no pydantic model of a loaded module raises `EngineError`, whose
        `reason` holds the tag.
        """
        if isinstance(value, dict):
            if "$model" in value:
                return ContextCodec.model(value["$model"]).model_validate_json(json.dumps(value["data"]))
            if "$path" in value:
                return Path(value["$path"])
            if "$dt" in value:
                return datetime.fromisoformat(value["$dt"])
            return {key: ContextCodec.decode(item) for key, item in value.items()}
        if isinstance(value, list):
            return [ContextCodec.decode(item) for item in value]
        return value

    @staticmethod
    def model(tag: Any) -> type[BaseModel]:
        """The pydantic model class `tag` names as `<module>:<qualname>`, looked up in the modules already loaded.

        Raises `EngineError`, whose `reason` holds the tag, when the tag is not such a string, its module is not loaded,
        a part of its qualname is missing, or what it names is not a `BaseModel` subclass.
        """
        halves = tag.split(":") if isinstance(tag, str) else []
        if len(halves) != 2 or not all(halves):
            raise EngineError(f"the model tag {tag!r} is not of the form <module>:<qualname>")
        module, qualname = halves
        found: Any = sys.modules.get(module)
        if found is None:
            raise EngineError(f"the model tag {tag!r} names a module that is not loaded")
        for part in qualname.split("."):
            if not hasattr(found, part):
                raise EngineError(f"the model tag {tag!r} names nothing its module holds")
            found = getattr(found, part)
        if not (isinstance(found, type) and issubclass(found, BaseModel)):
            raise EngineError(f"the model tag {tag!r} names no pydantic model")
        return found
```

The order of `encode`'s checks is the spec's: a model is never read as a mapping. `decode` checks `$model`, then
`$path`, then `$dt`. `json.dumps(value["data"])` then `model_validate_json` is D1: a strict model reads its `Path`,
`datetime` and `tuple` fields back from JSON strings and lists. `sys.modules.get` instead of an import is D2 (a dynamic
import fails `xarch check --strict`).

- [ ] **Step 5: Run the tests to verify they pass**

Run: `timeout 300 uv run pytest -q tests/modules/workflow/domain/test_context_codec.py`
Expected: `19 passed`.

- [ ] **Step 6: Check D1 is a real fix**

Run:
```bash
uv run python -c "
import json
from datetime import UTC, datetime
from pathlib import Path
from tests.modules.workflow.domain.test_context_codec import StrictRecord
from unlit.modules.workflow.domain.context_codec import ContextCodec
record = StrictRecord(where=Path('/w'), at=datetime(2026, 1, 1, tzinfo=UTC), span=(1, 2))
data = json.loads(json.dumps(ContextCodec.encode(record)))['data']
try:
    StrictRecord.model_validate(data)
    print('model_validate reads it')
except Exception as error:
    print(type(error).__name__)
"
```
Expected: `ValidationError` (the old `model_validate` cannot read it back; the new path can). Nothing to commit from this
step.

- [ ] **Step 7: Run the gates and commit the code**

Run: `timeout 600 uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all pass; `OK: no violations` with no `strict:` line.

```bash
git add unlit/modules/workflow/domain/context_codec.py tests/modules/workflow/domain/test_context_codec.py
git commit -m "feat(workflow): ContextCodec, the codec between engine values and the JSON-only pool

A model is decoded in JSON mode, and a tag that names no loaded model is an EngineError."
```

- [ ] **Step 8: Append the two deviation sections**

Write this text to `/tmp/context_codec_deviations.md` (it begins with an empty line, so the first heading is separated
from the file's last line):

````markdown

## A model is decoded in JSON mode

- **`am`.** `decode` calls `cls.model_validate(data)` on the `mode="json"` dump, so a model with `strict=True` and a
  field JSON carries as a string or a list (a `Path`, a `datetime`, a tuple) cannot be read back: `ValidationError`.
- **`unlit`.** `ContextCodec.decode` (`unlit/modules/workflow/domain/context_codec.py`) validates the data in JSON mode
  (`model_validate_json(json.dumps(data))`), so such a model round-trips; a lax model and every result model of
  `unlit/modules/workflow/domain/results.py` decode as before.
- **Differs from.** `am`'s `runtime/context.py:52-57`; no `am` test covers it. The `unlit` pin is
  `tests/modules/workflow/domain/test_context_codec.py::test_a_strict_model_with_path_datetime_and_tuple_fields_round_trips`.
- **Commit.** `COMMIT`.
- **Milestone 5.** The replay need expect nothing.

## A model tag that names no loaded model is an `EngineError`

- **`am`.** `decode` imports the module a `$model` tag names and lets whatever Python raises escape (`ValueError` for a
  tag without one `:`, `ModuleNotFoundError`, `AttributeError`), and calls `model_validate` on any attribute the tag
  reaches, model or not.
- **`unlit`.** `ContextCodec.model` looks the module up among the modules already loaded and imports nothing (the
  profile refuses a dynamic import); a tag that is not `<module>:<qualname>`, whose module is not loaded, whose qualname
  the module does not hold, or that names anything but a `BaseModel` subclass raises `EngineError` whose `reason` holds
  the tag, and nothing is called on it. Every result model is in `unlit/modules/workflow/domain/results.py`, which the
  declared workflows load.
- **Differs from.** `am`'s `runtime/context.py:52-57`; no `am` test covers it. The `unlit` pin is
  `tests/modules/workflow/domain/test_context_codec.py::test_decode_refuses_a_tag_that_names_no_model`.
- **Commit.** `COMMIT`.
- **Milestone 5.** The replay need expect nothing: no recording holds a broken checkpoint.
````

Then, from the repository root:

```bash
COMMIT=$(git log --format=%h -1 --grep='ContextCodec, the codec between engine values')
test -n "$COMMIT" && sed "s/\`COMMIT\`/\`$COMMIT\`/" /tmp/context_codec_deviations.md >> docs/project/engine-deviations.md
tail -3 docs/project/engine-deviations.md
grep -cF 'Commit.** `COMMIT`' docs/project/engine-deviations.md
```

Expected: the last line of the tail is `- **Milestone 5.** The replay need expect nothing: no recording holds a broken
checkpoint.`, and the `grep -c` prints `0`.

- [ ] **Step 9: Run the gates**

Run: `timeout 600 uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all pass.

- [ ] **Step 10: Commit**

```bash
git add docs/project/engine-deviations.md
git commit -m "docs(deviations): a model is decoded in JSON mode; a model tag that names no loaded model is an EngineError"
```

---

### Task 3: `PoolCodec` and the two test maps

**Files:**
- Create: `unlit/modules/workflow/adapters/pool_codec.py`
- Test: `tests/modules/workflow/adapters/test_pool_codec.py`
- Create: `docs/project/engine-test-map/test_state.md`
- Create: `docs/project/engine-test-map/test_context.md`

**Interfaces:**
- Consumes: `ContextCodec.encode`, `ContextCodec.decode` (Task 2); `RESERVED_CONTEXT_KEYS` from
  `unlit/modules/workflow/domain/gate_verdict.py`; `pygents.ContextItem(content, description=None, id=None)`,
  `ContextPool()` (`await add(item)`, `get(id)` raising `KeyError`, `.items` in insertion order),
  `ContextQueue(limit=...)` (`await append(item)`, `.items` in order).
- Produces: `SUBTASK = "subtask"`, `SKIPPED = "skipped"`, `PoolCodec.seed_item(binding: Mapping[str, Any]) -> ContextItem`,
  `PoolCodec.binding_table(pool: ContextPool, memory: ContextQueue, phase: str) -> dict[str, Any]`, both
  `@staticmethod`. Later cards (the walk, compile) call them.

- [ ] **Step 1: Check the placement**

Run: `uv run xarch where unlit/modules/workflow/adapters/pool_codec.py && uv run xarch where tests/modules/workflow/adapters/test_pool_codec.py`
Expected: `part: adapters/ in module 'workflow'`, `libraries: sqlmodel, pygents, grafo`; the test `kind: test, unit tier`.

- [ ] **Step 2: Write the failing tests**

Create `tests/modules/workflow/adapters/test_pool_codec.py`:

```python
import asyncio
from pathlib import Path

import pytest
from pygents import ContextItem, ContextPool, ContextQueue

from unlit.modules.workflow.adapters.pool_codec import SKIPPED, SUBTASK, PoolCodec
from unlit.modules.workflow.domain.context_codec import ContextCodec


def test_binding_table_rebuilds_seed_results_and_feedback():
    async def scenario():
        pool, memory = ContextPool(), ContextQueue(limit=10)
        await pool.add(PoolCodec.seed_item({"branch": "m6/task-x-1234abcd", "worktree": Path("/w")}))
        await pool.add(
            ContextItem(
                id="spec",
                description="spec result",
                content=ContextCodec.encode({"path": Path("docs/s.md"), "note": None}),
            )
        )
        await memory.append(ContextItem(content={"for": "spec", "from": "validate_spec", "detail": "no error path"}))
        await memory.append(ContextItem(content={"for": "plan", "from": "validate_plan", "detail": "other"}))
        return PoolCodec.binding_table(pool, memory, "spec"), memory

    table, memory = asyncio.run(scenario())

    assert table["branch"] == "m6/task-x-1234abcd"
    assert table["worktree"] == Path("/w")
    assert table["spec"] == {"path": Path("docs/s.md"), "note": None}
    assert table["feedback"] == [{"for": "spec", "from": "validate_spec", "detail": "no error path"}]
    assert table["feedback"][0] is not memory.items[0].content


def test_binding_table_excludes_the_skipped_item():
    async def scenario():
        pool, memory = ContextPool(), ContextQueue(limit=10)
        await pool.add(PoolCodec.seed_item({"branch": "b"}))
        await pool.add(ContextItem(id=SKIPPED, description="skipped phases", content=["critic"]))
        return PoolCodec.binding_table(pool, memory, "plan")

    assert asyncio.run(scenario()) == {"branch": "b", "feedback": []}


def test_binding_table_ignores_non_mapping_queue_items():
    async def scenario():
        pool, memory = ContextPool(), ContextQueue(limit=10)
        await pool.add(PoolCodec.seed_item({"branch": "b"}))
        await memory.append(ContextItem(content="a free-text note"))
        await memory.append(ContextItem(content={"for": "plan", "from": "review", "detail": "d"}))
        return PoolCodec.binding_table(pool, memory, "plan")

    assert asyncio.run(scenario())["feedback"] == [{"for": "plan", "from": "review", "detail": "d"}]


def test_seed_item_is_the_reserved_subtask_item():
    item = PoolCodec.seed_item({"worktree": Path("/w")})

    assert item.id == SUBTASK == "subtask"
    assert SKIPPED == "skipped"
    assert item.description == "fixed subtask context"
    assert item.content == {"worktree": {"$path": "/w"}}


def test_a_pooled_result_under_a_reserved_key_never_replaces_the_seed():
    async def scenario():
        pool, memory = ContextPool(), ContextQueue(limit=10)
        await pool.add(PoolCodec.seed_item({"worktree": Path("/w")}))
        await pool.add(ContextItem(id="worktree", description="worktree result", content=ContextCodec.encode(Path("/other"))))
        return PoolCodec.binding_table(pool, memory, "plan"), [item.id for item in pool.items]

    table, ids = asyncio.run(scenario())

    assert table["worktree"] == Path("/w")
    assert "worktree" in ids


def test_binding_table_without_a_seed_raises_key_error():
    with pytest.raises(KeyError):
        PoolCodec.binding_table(ContextPool(), ContextQueue(limit=10), "plan")
```

- [ ] **Step 3: Run the tests to verify they fail**

Run: `timeout 300 uv run pytest -q tests/modules/workflow/adapters/test_pool_codec.py`
Expected: 1 error during collection, `ModuleNotFoundError: No module named 'unlit.modules.workflow.adapters.pool_codec'`.

- [ ] **Step 4: Write `PoolCodec`**

Create `unlit/modules/workflow/adapters/pool_codec.py`:

```python
"""The two reserved items of the context pool, and the binding table read from the pool and the feedback queue."""

from collections.abc import Mapping
from typing import Any

from pygents import ContextItem, ContextPool, ContextQueue

from unlit.modules.workflow.domain.context_codec import ContextCodec
from unlit.modules.workflow.domain.gate_verdict import RESERVED_CONTEXT_KEYS

SUBTASK = "subtask"
"""The id of the pool item that holds the subtask's fixed context."""
SKIPPED = "skipped"
"""The id of the pool item that holds the phases skipped so far."""


class PoolCodec:
    """Reads and writes the engine's values in a `pygents` context pool and feedback queue."""

    @staticmethod
    def seed_item(binding: Mapping[str, Any]) -> ContextItem:
        """The `SUBTASK` item, described as `"fixed subtask context"`, holding `binding` encoded."""
        return ContextItem(id=SUBTASK, description="fixed subtask context", content=ContextCodec.encode(dict(binding)))

    @staticmethod
    def binding_table(pool: ContextPool, memory: ContextQueue, phase: str) -> dict[str, Any]:
        """The seed, every phase result and this phase's feedback, as one table.

        The table starts from the decoded `SUBTASK` item (`KeyError` when the pool has none), then holds every other
        item under its id, in the pool's order, decoded; an item whose id is `SUBTASK`, `SKIPPED` or a reserved context
        key stays in the pool but never replaces the seed's value. `"feedback"` is a new `dict` copy of each queue
        item, in queue order, whose content is a mapping whose `"for"` is `phase`.
        """
        table: dict[str, Any] = dict(ContextCodec.decode(pool.get(SUBTASK).content))
        for item in pool.items:
            if item.id in (SUBTASK, SKIPPED) or item.id in RESERVED_CONTEXT_KEYS:
                continue
            table[item.id] = ContextCodec.decode(item.content)
        table["feedback"] = [
            dict(entry.content)
            for entry in memory.items
            if isinstance(entry.content, Mapping) and entry.content.get("for") == phase
        ]
        return table
```

- [ ] **Step 5: Run the tests to verify they pass**

Run: `timeout 300 uv run pytest -q tests/modules/workflow/adapters/test_pool_codec.py`
Expected: `6 passed`.

- [ ] **Step 6: Write the map of `test_state.py`**

Create `docs/project/engine-test-map/test_state.md`:

````markdown
# Test map: `am` `tests/runtime/test_state.py`

Source: `am` at `74cc2a0`, `tests/runtime/test_state.py`, which tests `src/agent_manager/runtime/state.py`. Card
`efdcbfa8`.

## Findings

1. **No test proves that `Adoption`'s fields are runstore's `TurnFloor`'s.** `workflow` may not import runstore's
   `domain/`, and `TurnFloor` is not in runstore's `contract/`; the field names are pinned on the `Adoption` side only
   (`A::test_an_adoption_holds_a_turn_and_is_frozen`). Milestone 4, card 03.4.6.5 (checkpoint hooks), whose code builds
   an `Adoption` from a saved floor.
2. **`RunDeps` and `current_run` are in `domain/`, not `adapters/`.** They import no outside package, and a file of
   `workflow/adapters/` must import one, or `infra/` or a `contract/` (`parts.adapters.imports.must`); `take_adoption`
   is a state transition of the value, which is `domain/`'s litmus. None, by design.

## Where each class went

| `am` name | `unlit` place |
|---|---|
| `runtime/state.py`: `Adoption` | `unlit/modules/workflow/domain/adoption.py` |
| `runtime/state.py`: `RunDeps`, `RunDeps.take_adoption`, `current_run` | `unlit/modules/workflow/domain/run_state.py` |

## Tests

`A` is `tests/modules/workflow/domain/test_adoption.py`; `R` is `tests/modules/workflow/domain/test_run_state.py`.

| `am` test | verdict | `unlit` test | note |
|---|---|---|---|
| `test_an_adoption_is_built_from_a_turn_floor_and_is_frozen:18` | reshaped | `A::test_an_adoption_holds_a_turn_and_is_frozen` | built by its own values, not from a `TurnFloor`, and its field names are pinned instead (Finding 1) |
| `test_run_deps_start_with_no_adoption:26` | moved | `R::test_run_deps_start_with_no_adoption` | also pins the other defaults, and that `warnings` and `skipped` are not shared |
| `test_take_adoption_returns_a_match_once:30` | moved | `R::test_take_adoption_returns_a_match_once` | |
| `test_take_adoption_clears_on_a_mismatch:40` | moved | `R::test_take_adoption_clears_on_a_mismatch[the same phase on another loop is a mismatch, another phase on the same loop is a mismatch]` | the same 2 rows, each with an id |
| `test_take_adoption_with_nothing_carried_returns_none:47` | moved | `R::test_take_adoption_with_nothing_carried_returns_none` | |

## Added

- `R::test_a_task_sees_the_run_set_before_it_starts`: `current_run` is unset in a fresh context, and a task started
  after a `set` reads the value set; untested in `am`.
````

- [ ] **Step 7: Write the map of `test_context.py`**

Create `docs/project/engine-test-map/test_context.md`:

````markdown
# Test map: `am` `tests/runtime/test_context.py`

Source: `am` at `74cc2a0`, `tests/runtime/test_context.py`, which tests `src/agent_manager/runtime/context.py`. Card
`efdcbfa8`.

## Findings

1. **A `$model` tag names `unlit`'s module path.** The tag of an `ExploreResult` is
   `unlit.modules.workflow.domain.results:ExploreResult`, not `am`'s, so a checkpoint `unlit` writes differs in text
   from one `am` wrote, and `unlit` cannot decode a model `am` tagged. Milestone 5: a replay that compares stored
   checkpoint state expects `unlit` module paths.
2. **`decode` imports nothing.** A `$model` tag is looked up among the modules already loaded, so a checkpoint cannot
   make the engine import a module; a model whose module the engine has not loaded is refused
   ([engine-deviations.md](../engine-deviations.md#a-model-tag-that-names-no-loaded-model-is-an-engineerror)). None,
   by design.
3. **The codec and the pool helpers are static methods of `ContextCodec` and `PoolCodec`.** A file of `domain/` or
   `adapters/` defines classes, never a public function at the top level (`parts.domain.holds`,
   `parts.adapters.holds`). None, by design.

## Where each class went

| `am` name | `unlit` place |
|---|---|
| `runtime/context.py`: `encode`, `decode` | `ContextCodec.encode`, `ContextCodec.decode` (and `ContextCodec.model`, the tag lookup) in `unlit/modules/workflow/domain/context_codec.py` |
| `runtime/context.py`: `SUBTASK`, `SKIPPED`, `seed_item`, `binding_table` | `SUBTASK`, `SKIPPED`, `PoolCodec.seed_item`, `PoolCodec.binding_table` in `unlit/modules/workflow/adapters/pool_codec.py` |

## Tests

`C` is `tests/modules/workflow/domain/test_context_codec.py`; `P` is `tests/modules/workflow/adapters/test_pool_codec.py`.

| `am` test | verdict | `unlit` test | note |
|---|---|---|---|
| `test_round_trip_through_json:17` | moved | `C::test_round_trip_through_json` | |
| `test_binding_table_rebuilds_seed_results_and_feedback:36` | moved | `P::test_binding_table_rebuilds_seed_results_and_feedback` | a plain test that runs its body with `asyncio.run` |
| `test_binding_table_excludes_the_skipped_item:64` | moved | `P::test_binding_table_excludes_the_skipped_item` | a plain test that runs its body with `asyncio.run` |
| `test_binding_table_ignores_non_mapping_queue_items:76` | moved | `P::test_binding_table_ignores_non_mapping_queue_items` | a plain test that runs its body with `asyncio.run` |
| `test_seed_item_is_the_reserved_subtask_item:87` | moved | `P::test_seed_item_is_the_reserved_subtask_item` | |
| `test_only_runtime_imports_pygents:95` | left | — | held by `xarch check --strict`'s `pygents-only-in-workflow` check (`architecture/unlit/unlit.yaml:393`) |

## Added

- `C::test_encode_tags_each_non_json_type`: the exact tag of each non-JSON type, a model dumped by field name, a tuple
  as a list and a non-`str` key as its `str`; untested in `am`.
- `C::test_decode_leaves_plain_json_alone`: scalars, `None` and untagged nested dicts and lists decode to themselves.
- `C::test_a_strict_model_with_path_datetime_and_tuple_fields_round_trips`: the pin of
  [A model is decoded in JSON mode](../engine-deviations.md#a-model-is-decoded-in-json-mode).
- `C::test_decode_refuses_a_tag_that_names_no_model`: the pin of
  [A model tag that names no loaded model is an `EngineError`](../engine-deviations.md#a-model-tag-that-names-no-loaded-model-is-an-engineerror).
- `C::test_decode_lets_invalid_model_data_fail_validation`: a tag that names a model whose data does not validate raises
  pydantic's `ValidationError`.
- `P::test_a_pooled_result_under_a_reserved_key_never_replaces_the_seed`: the rule `am`'s docstring states and no `am`
  test proves.
- `P::test_binding_table_without_a_seed_raises_key_error`: a pool without the `SUBTASK` item raises `KeyError`.
````

The two links to `engine-deviations.md` use the GitHub anchors of Task 2's headings
(`#a-model-is-decoded-in-json-mode`, `#a-model-tag-that-names-no-loaded-model-is-an-engineerror`). Neither map is added
to `README.md`.

- [ ] **Step 8: Run the map guards**

Run: `timeout 300 uv run pytest -q tests/architecture/test_map_rows_name_real_tests.py tests/architecture/test_findings_name_their_closing.py tests/architecture/test_no_wall_clock.py`
Expected: all pass (every non-`left` row names a defined test; every finding ends in `Milestone 4, ...`,
`Milestone 5: ...` or `None, by design.`).

- [ ] **Step 9: Run the gates**

Run: `timeout 600 uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all pass; `OK: no violations` with no `strict:` line.

- [ ] **Step 10: Check nothing out of scope changed and no comment slipped in**

Run: `git diff --stat 07df4df..HEAD -- unlit tests docs`
Expected: only the eleven files of the File structure table (plus the spec and plan, committed by the workflow).

Run: `git diff 07df4df..HEAD -- unlit tests | grep -nE '^\+.*(^|\s)#( |$)' | grep -vE '# (noqa|type: ignore|pragma:)'`
Expected: no output.

- [ ] **Step 11: Commit**

```bash
git add unlit/modules/workflow/adapters/pool_codec.py tests/modules/workflow/adapters/test_pool_codec.py docs/project/engine-test-map/test_state.md docs/project/engine-test-map/test_context.md
git commit -m "feat(workflow): PoolCodec seeds the pool and reads the binding table; map am's state and context tests"
```

---

## Self-review against the spec

- §1.1 `Adoption` → Task 1 (fields, order, equality, frozen: `test_an_adoption_holds_a_turn_and_is_frozen`).
- §1.2/§4.2 `RunDeps`, `take_adoption`, `current_run` → Task 1: the twelve fields in the spec's order and defaults
  (`warnings`/`skipped` by `default_factory`), `take_adoption` clears in all three cases, `ContextVar("current_run")`
  with no default (`LookupError` in a fresh context, seen by a task created after `set`). Placed in `domain/`, not
  `adapters/` (departure 2).
- §1.3/§4.3 codec → Task 2: every row of both tables, the check order, D1 (`model_validate_json`), D2 (every listed
  refusal, plus `json:dumps`, a function), `ValidationError` unchanged for bad data. Static methods (departure 1); no
  import (departure 3).
- §1.4/§4.4 pool → Task 3: `SUBTASK`, `SKIPPED`, `seed_item` (id, description, encoded content), `binding_table` steps
  1-3 (seed first, `KeyError` without it, reserved ids never replace the seed and stay in the pool, feedback copies of
  mapping items for `phase` only).
- §5 D1, D2 → Task 2 Step 8, in the file's five-bullet style, `Commit` filled from Task 2's code commit.
- §6 every listed test exists with the spec's name: 1 in 6.1, 5 in 6.2 (in `domain/` per departure 2), 6 in 6.3, 6 in
  6.4. `test_only_runtime_imports_pygents` is `left`.
- §7 maps: `test_state.md` 5 rows (1 reshaped, 4 moved), Finding 1 as the spec says plus Finding 2 (departure 2);
  `test_context.md` 6 rows (5 moved, 1 left with the spec's note), Finding 1 as the spec, Finding 2 rewritten
  (departure 3), Finding 3 (departure 1); `## Added` bullets, D1/D2 pins linking their sections.
- §2 out of scope: no port, fake, service, controller, `contract/`, bootstrap or README change (Task 3 Step 10).
- Names used across tasks: `Adoption`, `RunDeps`, `current_run`, `ContextCodec.encode/.decode/.model`,
  `PoolCodec.seed_item/.binding_table`, `SUBTASK`, `SKIPPED` are defined once and used with the same signatures; every
  test the maps name is defined in Tasks 1-3.
- Verified before writing: the code, tests, deviation text and maps of Tasks 1-3 were put in this worktree on base
  `07df4df` and run (9742 passed, `ruff` clean, `xarch check --strict` `OK: no violations`), then removed, so only the
  plan is delivered.
<!-- task-pipeline: validated -->
