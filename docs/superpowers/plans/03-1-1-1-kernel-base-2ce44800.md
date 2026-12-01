# 03.1.1.1 kernel: base errors, the stop signal and the usage-limit value — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Bring `am`'s `runtime/stop.py` and the `LimitHit` half of `harness/limits.py` into `unlit/kernel/`, and `am`'s six exception classes into the `domain/errors.py` of `workflow`, `runs` and `harness` (each a new, empty module skeleton), with their unit tests and the test map, behaviour unchanged.

**Architecture:** Two kernel files (`unlit/kernel/stop.py`, `unlit/kernel/limits.py`) are copied from `am` with their design-history docstrings dropped and `am pause`/`am cancel` reworded to `unlit pause`/`unlit cancel`. The errors land in the module whose thing each names; each new module gets the minimal skeleton `xarch check --strict` demands (empty packages plus an empty `application/controller.py`). No `unlit/kernel/errors.py` is created. Every test is unit tier; the test map lives in `docs/project/engine-test-map/`.

**Tech Stack:** Python 3.13, pytest, ruff (line length 140), xarch (`uv run xarch`), stdlib `dataclasses` only. The `am` source is the read-only checkout `/home/mtts/Code/agent-manager-pin` (never edited, imported or installed; you do not need to open it, every line you need is in this plan).

**Spec:** `docs/superpowers/specs/03-1-1-1-kernel-base-2ce44800.md` (prepended in full below, under "The spec").

**How this plan was made:** every file below was written and run before it was put here, in a scratch git copy of this worktree at `9c21d28`: with all five tasks applied, `uv run pytest -q` gave `3379 passed`, `uv run ruff check` gave `All checks passed!` and `uv run xarch check --strict` gave `OK: no violations`. A local `FakeAgent` class in `tests/kernel/test_stop.py` was checked to pass `xarch check --strict`.

## The spec (prepended verbatim)

The whole spec follows, unchanged, between the two rules. The plan does not depart from it.

---

# 03.1.1.1 kernel: base errors, the stop signal and the usage-limit value — spec

Card `2ce44800`, milestone 1 (inner rings) of phase 03, the first subtask of its first story. Built on `9c21d28`.
Parent design: `docs/superpowers/specs/2026-11-30-phase-03-engine-design.md` (cited as *design*, by line). Source:
`am` at `74cc2a0`, the read-only checkout `/home/mtts/Code/agent-manager-pin` (cited as `am:<path>:<line>`, paths
under `src/agent_manager/` and `tests/`). Never edited, imported or installed.

## Intent

Four small `am` files come over: `errors.py`, `runtime/errors.py`, `runtime/stop.py` and `harness/limits.py`, with
their 15 tests. Each class lands where the profile's litmus puts it. The cooperative stop signal and the usage-limit
value go to `kernel/`, which is what the design asks. Each error lands in the `domain/` of the module whose thing it
names. The behaviour does not change: the same classes, attributes, bases and messages. The test map records where
each of the 15 `am` tests went, or why it was left.

The card also asks for "a base that names no module's thing in `kernel/`". `am` has no such base: each of its six
exception classes subclasses `RuntimeError` or `ValueError` directly (`am:errors.py:11,43,55,60,81`,
`am:runtime/errors.py:11`). Writing one would add code `am` does not have, and a base nothing raises would be a file
that no behaviour reaches. So **no `unlit/kernel/errors.py` is created**. The test map for `test_errors.py` says so.

## Inherited constraints

| Constraint | Source |
|---|---|
| `kernel/` takes `errors` bases, `runtime/stop`, `harness/limits`: only what two or more modules need and that carries no module's meaning | design l. 148 |
| Pure code goes to `domain/` or `application/logic/`; code that touches the outside goes behind a port in `adapters/` | design l. 138-140 |
| `harness` owns isolation and usage limits; `workflow` owns phases, the runtime, `dispatch`, `prompt`, `results`; `runs` owns `census` and `orchestrate` | design l. 126-131, 145-147 |
| The engine speaks as `unlit`: where `am` writes `am`/`brd`/`AM_`/`am-key:` in text a person, agent or repository sees, write `unlit`/`UNLIT_`/`unlit-key:`. No other word changes | design l. 112-119 |
| No `#` comments, contract-only docstrings, every guard on | design l. 60 |
| `pydantic` only where records need it; `pygents` and `grafo` not used in this milestone | design l. 57-59; card |
| Tests are reshaped into this repository's tiers and shapes, no private names, no exemption, no new tier | design l. 177-181, 89-93 |
| The test map: every `am` test against the `unlit` test that proves the same thing, or `left` with the reason; an unproved behaviour is a finding | design l. 186-191 |
| Milestone 0's recordings (`tests/scenario/`) are frozen | design l. 192 |
| A move may change layout, never behaviour | design l. 161-162; card |
| Gates: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`, all green at the end of this card | design l. 54-56; card |
| Kernel and every `domain/` are held to `uses.never` (no clock, no `open`, no environment) | `uv run xarch where unlit/kernel/limits.py` |
| Unit tier: build the object and ask it; no I/O, no clock, no fakes; a rule's cases are a table with an `id` per row | `docs/project/testing.md` l. 37, 70, 179, 190 |
| A test imports only what the part it mirrors may import: `tests/kernel/` imports `kernel/` only; `tests/modules/<m>/domain/` imports that module's `domain/` and `kernel/` | `docs/project/testing.md` l. 65; `xarch where` |

## Placement (verified with `uv run xarch where`)

| `am` name | Goes to | Why |
|---|---|---|
| `runtime/stop.py`: `Command`, `StopSignal` | `unlit/kernel/stop.py` | design l. 148 names it. It is pure, has no clock and no I/O, and both `runs` and `workflow` use it |
| `harness/limits.py`: `LimitKind`, `LimitHit` | `unlit/kernel/limits.py` | design l. 148 names it. `harness` adapters and `workflow` dispatch both use it. A frozen stdlib `dataclass`, as in `am`, not pydantic |
| `harness/limits.py`: `TAIL_BYTES`, `read_tail` | **left** for milestone 3 (`harness`, "usage limits", design l. 173) | `read_tail` opens a file, and kernel `uses.never` forbids `builtins.open`. Its only caller is the Claude adapter (`am:harness/claude_limits.py`) |
| `errors.py`: `AgentPhaseFailed`, `LimitWaitInterrupted` | `unlit/modules/workflow/domain/errors.py` | Each names an agent phase. `walk` and `dispatch` raise them, and both belong to `workflow` |
| `runtime/errors.py`: `EngineError` | `unlit/modules/workflow/domain/errors.py` | It names the phase, function and parameter of a workflow document. `prompt`, `results` and `walk` raise it, all in `workflow` |
| `errors.py`: `StoryNotFoundError`, `StoryBlockedError` | `unlit/modules/runs/domain/errors.py` | Each names a story. `census` and `orchestrate` raise them, both in `runs` |
| `errors.py`: `IsolationUnavailableError` | `unlit/modules/harness/domain/errors.py` | It names an isolation mode. The launcher raises it, in `harness` |

The modules `runs`, `harness` and `workflow` do not exist yet. `xarch check --strict` makes a module folder carry its
whole skeleton. A trial on a scratch worktree showed that `missing application/services/`,
`application/controller.py`, `application/logic/`, `application/ports/`, `adapters/` and `contract/` are all
violations. The same trial showed that a skeleton of empty packages plus an empty `application/controller.py` passes
all three gates. So each of the three modules gets exactly that skeleton:

```
unlit/modules/<m>/__init__.py
unlit/modules/<m>/domain/__init__.py
unlit/modules/<m>/domain/errors.py
unlit/modules/<m>/application/__init__.py
unlit/modules/<m>/application/controller.py        (empty file)
unlit/modules/<m>/application/services/__init__.py
unlit/modules/<m>/application/logic/__init__.py
unlit/modules/<m>/application/ports/__init__.py
unlit/modules/<m>/adapters/__init__.py
unlit/modules/<m>/contract/__init__.py
tests/modules/<m>/__init__.py
tests/modules/<m>/domain/__init__.py
tests/modules/<m>/domain/test_errors.py
```

All empty files are zero bytes. Sibling cards of this milestone may create the same empty files. Identical additions
merge cleanly. `contract/` does not re-export the errors yet: no other module consumes them in this milestone, and
the milestone that adds the first consumer adds the re-export.

## Behaviour

### B1. `unlit.kernel.stop`

- `Command` is `Literal["pause", "cancel"]`.
- `StopSignal()` starts with `triggered is False`, `primary is None` and `requested is None`, and no agents.
- `trigger(story_id) -> bool`: sets `triggered` and pauses every registered agent. It returns `True` only when
  `primary` was `None`, and then sets `primary = story_id`. A later trigger leaves `primary` as it is and returns
  `False`. A request before the trigger does not make the first trigger return `False`.
- `request(command) -> bool`:
  - A command that is not in `Command` raises `ValueError(f"unknown control command: {command!r}")` **before** any
    effect: no agent is paused, and `triggered` and `requested` are unchanged.
  - Otherwise it sets `triggered` and pauses every registered agent, each time it is called.
  - It returns `False` and leaves `requested` unchanged when `requested` is already `"cancel"` or equals `command`.
    Otherwise it sets `requested = command` and returns `True`.
  - It never touches `primary`.
- `register(agent)`: tracks the agent and calls `agent.pause()` at once if `triggered` is already set. An agent is
  any object with a `pause()` method.
- `unregister(agent)`: stops tracking the agent. It is a no-op for an agent that was never registered.
- An agent registered twice is tracked once (set semantics, as `am`).
- The docstrings name the commands `unlit pause` and `unlit cancel`, where `am:runtime/stop.py:8` writes
  `am pause`/`am cancel`. That is the only wording change in this card (design l. 112-116). Docstrings state the
  contract only. `am`'s design-history references (`supervisor-tree design T5`, `runtime/checkpoint.py`,
  pygents) are dropped.
- The private helper stays private, under any name. No test calls it.

### B2. `unlit.kernel.limits`

- `LimitKind` is `Literal["session", "weekly", "other"]`.
- `LimitHit` is a frozen `dataclass` with the fields `kind: LimitKind`, `resets_at: datetime | None` and `raw: str`,
  in that order. It compares by value, and assigning a field raises `dataclasses.FrozenInstanceError`.
- There is no `read_tail` and no `TAIL_BYTES`: see Placement.

### B3. `unlit.modules.workflow.domain.errors`

- `AgentPhaseFailed(phase, *, outcome, detail, result=None)` is a `RuntimeError`. It has the attributes `phase`,
  `outcome`, `detail` and `result`, and `str()` is `f"phase {phase!r} ended {outcome}: {detail}"`.
- `LimitWaitInterrupted(phase)` is a `RuntimeError` with the attribute `phase`, and `str()` is
  `f"phase {phase!r}: the usage-limit wait was interrupted by a stop"`.
- `EngineError(reason, *, phase=None, function=None, parameter=None)` is a `RuntimeError` with all four attributes.
  `str()` is `reason` when all three coordinates are `None`. Otherwise it is
  `"<prefix>: <reason>"`, where the prefix joins, with `", "` and in this order, those of `phase {phase!r}`,
  `function {function!r}` and `parameter {parameter!r}` that are not `None`.

### B4. `unlit.modules.runs.domain.errors`

- `StoryNotFoundError` is a `ValueError` subclass with no body of its own. It is built from a message.
- `StoryBlockedError(story_id, story_title, blockers)`, where `blockers` is a sequence of `(id, title)` pairs, is a
  `ValueError`. Its attributes are `story_id`, and `blockers`, a `tuple` of the blocker ids in the order given.
  `str()` is `f'story "{story_title}" ({story_id}) is blocked by {named} — run them first, or run the milestone'`,
  where `named` is `", ".join(f'"{title}" ({id})' ...)`. The dash is U+2014, byte-identical to `am:errors.py:77`.

### B5. `unlit.modules.harness.domain.errors`

- `IsolationUnavailableError(mode, detail)` is a `ValueError` with the attributes `mode` and `detail`. `str()` is
  `f"isolation {mode} is unavailable: {detail} — pass --isolation none to run without it"` (U+2014). `--isolation`
  is a flag name, not a tool name, so it stays unchanged.

### Error paths

The only refusal in these files is `StopSignal.request` with an unknown command (B1). The rest are value objects:
they validate nothing, and none of them raises on construction.

## Tests

Every test is **unit tier**: each lives under `tests/kernel/` or `tests/modules/<m>/domain/`, which `xarch where`
gives the unit tier. Each builds an object and asks it, with no I/O, no clock and no fakes
(`docs/project/testing.md` l. 37, 70). Rows that share a shape are one parametrized table with an `id` per row
(l. 179, 190). A case whose shape stands apart is its own function. `datetime(...)` built from literals is not a
clock read and is allowed.

### `tests/kernel/test_stop.py`, the 9 `am` tests one for one

The tests keep `am`'s names and assertions. A local `FakeAgent` class in the file counts `pause()` calls, the way
`tests/kernel/test_time.py` defines local stubs. It is not a port fake, so it does not belong in `tests/fakes/`. The
`# Review Focus 1.` and `# type: ignore[arg-type]` comments are dropped.

1. `test_first_trigger_is_primary`
2. `test_trigger_pauses_registered_agents_and_late_registrations`
3. `test_unregistered_agents_are_not_paused`
4. `test_request_pauses_registered_agents_and_leaves_primary_unset`
5. `test_request_returns_whether_requested_changed`
6. `test_cancel_overrides_pause_and_pause_after_cancel_is_a_noop`
7. `test_agent_registered_after_request_is_paused_at_once`
8. `test_first_trigger_after_a_request_becomes_primary`
9. `test_an_unknown_command_is_refused_before_any_effect`: `pytest.raises(ValueError, match="stop")` on
   `request("stop")`, then `agent.paused == 0`, `not triggered`, `requested is None`.

Added, for the Review Focus below:

10. `test_unregistering_an_agent_never_registered_is_a_no_op`: `StopSignal().unregister(FakeAgent())` raises
    nothing, and a later `trigger` still pauses the agents that were registered.
11. `test_an_agent_registered_twice_is_paused_once_per_stop`: register the same agent twice, trigger once, and
    `paused == 1`.

### `tests/kernel/test_limits.py`

1. `test_a_limit_hit_is_plain_data`: from `am`. `LimitHit("other", datetime(2026, 10, 7, tzinfo=UTC), "raw")` has
   `(kind, raw) == ("other", "raw")`, and `resets_at` is the datetime it was given.
2. `test_a_limit_hit_is_frozen_and_compares_by_value` (added): two equal `LimitHit`s are `==`, and assigning
   `hit.raw` raises `dataclasses.FrozenInstanceError`. A `LimitHit` with `resets_at=None` is accepted.

### `tests/modules/harness/domain/test_errors.py`

1. `test_isolation_unavailable_names_the_mode_the_probe_and_the_way_out`: from `am`, with the same assertions:
   `mode`, `detail`, the message contains `bwrap`, the detail and `--isolation none`, and it is a `ValueError`. It also
   asserts the full message string, to pin B5 byte for byte.

### `tests/modules/workflow/domain/test_errors.py` (new; `am` has no test for these classes)

1. `test_an_agent_phase_failure_carries_its_coordinates`: the attributes, the message
   `"phase 'review' ended gate_failed: 2 blockers"`, `result` defaults to `None` and keeps what it is given, and it is
   a `RuntimeError`.
2. `test_an_interrupted_limit_wait_names_its_phase`: the attribute `phase`, the exact message, and it is a
   `RuntimeError`.
3. `test_an_engine_error_message_names_the_coordinates_it_has`: a table, one row per shape, with ids:
   - `reason only` → `"bad"`
   - `phase only` → `"phase 'p': bad"`
   - `function only` → `"function 'f': bad"`
   - `parameter only` → `"parameter 'x': bad"`
   - `phase and parameter` → `"phase 'p', parameter 'x': bad"`
   - `all three` → `"phase 'p', function 'f', parameter 'x': bad"`
4. `test_an_engine_error_keeps_its_reason_and_coordinates`: the attributes are as given, and it is a
   `RuntimeError`.

### `tests/modules/runs/domain/test_errors.py` (new; `am` has no test for these classes)

1. `test_a_blocked_story_names_each_blocker_and_keeps_their_ids`: a table with ids:
   - `one blocker` → the message `'story "S" (s1) is blocked by "B" (b1) — run them first, or run the milestone'`,
     and `blockers == ("b1",)`
   - `two blockers in order` → `"B" (b1), "C" (c1)` in the message, and `blockers == ("b1", "c1")`

   Each row also asserts `story_id` and that the error is a `ValueError`.
2. `test_a_story_not_found_is_a_value_error_with_its_message`: `str(StoryNotFoundError("no story x")) == "no story x"`,
   and it is a `ValueError`.

## The test map (`docs/project/engine-test-map/`, new folder)

There is one file per `am` test file, each with a `Findings` heading at the top, then a "where each class went"
table, then one row for each of that file's `am` test functions. Columns: `am` test (`name:line`), verdict
(`moved` / `added` / `left`), `unlit` test (`path::name` or `path::name[row id]`), and a note.

- **`test_errors.md`**:
  - Where-went table for the six classes, covering `errors.py` and `runtime/errors.py`. It states that no
    `kernel/errors.py` was made, and why (Intent).
  - `test_isolation_unavailable_names_the_mode_the_probe_and_the_way_out` → `moved`.
  - `test_isolation_unavailable_is_an_envelope_and_exit_3_not_a_traceback` → `left`. It asserts membership in
    `am`'s `cli.HANDLED`, and no command is added in this milestone. The CLI's error handling comes with milestone 5
    (`runs`, design l. 175). The `ValueError` base it relies on is proved by the moved test.
  - `test_errors_imports_nothing_from_the_package` → `left`. Its rule, that the errors sit below every layer, is now
    `xarch check --strict`'s: a `domain/` may import only its own `domain/` and `kernel/`, and the guard test
    `tests/architecture/test_rules.py` runs that check.
  - `Findings`: none, if the tests above land. The four untested `am` classes are now proved by the new tests listed
    in their own rows of the where-went table.
- **`test_stop.md`**: the where-went line (`unlit/kernel/stop.py`), then the 9 rows, all `moved`, plus the 2 `added`
  tests. `Findings`: none.
- **`test_limits.md`**: the where-went line (`LimitHit`, `LimitKind` → `unlit/kernel/limits.py`; `read_tail`,
  `TAIL_BYTES` → left for milestone 3), then:
  - `test_a_limit_hit_is_plain_data` → `moved`.
  - `test_read_tail_returns_only_the_end_and_none_for_a_missing_file` → `left`: `read_tail` reads a file, and it
    comes over with the Claude adapter in milestone 3 (`harness`, design l. 173).
  - `test_generic_modules_neither_import_nor_quote_the_claude_limit_parser` → `left`: it guards the Claude adapter
    seam, which does not exist until milestone 3. It also reads the source tree and `README.md`, which is not a unit
    test.

  `Findings`: "`read_tail` (the last 16384 bytes of a log, `None` when unreadable) has no `unlit` test until
  milestone 3 brings it over."

## Out of scope

- `kernel/errors.py` or any base exception that `am` does not have (Intent).
- `read_tail` and `TAIL_BYTES` (milestone 3), and every caller of these classes: `census`, `orchestrate`, the
  launcher, `walk`, `dispatch`, `prompt` and `results`. Those belong to sibling cards and later milestones.
- The run and card records of `am:models.py`, which the design also gives to `kernel/` (design l. 148). That is a
  sibling card.
- Any `contract/` re-export, controller body, service, port or adapter in `runs`, `harness` or `workflow`.
- Anything in `unlit/cli/` or `unlit/bootstrap/`. No command is added.
- `tests/scenario/`, the profile, the guard test, and any existing test.

## Calls flagged for the maintainer

1. **No kernel base error.** The card asks for one, but `am` has none, so none is invented.
2. **Empty module skeletons.** Placing the errors where the litmus says forces three new modules, and `xarch` makes
   each carry its whole skeleton, so three empty skeletons land in this card.
3. **`LimitHit` in `kernel/`** follows design l. 148. The kernel litmus ("no business meaning") is arguable for a
   usage-limit hit. The design's table decides it here.

## Review Focus

1. `request` with an unknown command must have no effect, not even a partial pause (`test_stop.py` #9).
2. Unregistering an agent that was never registered must not raise (`test_stop.py` #10).
3. An agent registered twice must be paused once per stop, not twice (`test_stop.py` #11).
4. The em dash (U+2014) in the two `ValueError` messages must stay byte-identical, because operators and the
   recordings read these strings (full-string asserts in the harness and runs tests).
5. `EngineError` with no coordinates must print the bare reason, with no `": "` prefix (the `reason only` row).

## Verification

```
uv run pytest -q
uv run ruff check
uv run xarch check --strict
```

All three must pass. `xarch check --strict` must report no `strict:` finding: each new source file is reached by its
unit test.

---

## Global Constraints

- No `#` comments in any file you write (this includes `# noqa` and `# type: ignore`); docstrings state the contract only, with no design history.
- The engine speaks as `unlit`: the only wording change in this card is `am pause`/`am cancel` → `unlit pause`/`unlit cancel` in `StopSignal`'s docstring. Every other message string is byte-identical to `am`.
- The em dash in the `StoryBlockedError` and `IsolationUnavailableError` messages is U+2014 (`—`), not a hyphen or en dash.
- `pydantic`, `pygents` and `grafo` are not used. `LimitHit` is a frozen stdlib `dataclass`.
- Kernel and every `domain/` are held to `uses.never`: no clock, no `open`, no environment. `datetime(...)` built from literals in a test is allowed.
- Tests are unit tier only: build the object and ask it; no I/O, no clock, no fakes from `tests/fakes/`. A table is `pytest.mark.parametrize` with `pytest.param(..., id="...")` rows.
- `tests/kernel/` imports only `unlit.kernel`; `tests/modules/<m>/domain/` imports only that module's `domain/` and `unlit.kernel`.
- Do not touch `tests/scenario/`, the profile (`architecture/unlit/unlit.yaml`), `tests/architecture/test_rules.py`, `unlit/cli/`, `unlit/bootstrap/`, or any existing test.
- No `unlit/kernel/errors.py`. No `contract/` re-export. All new empty files are zero bytes.
- Gates, all green at the end of every task: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`.

## Review Focus

1. `StopSignal.request` with an unknown command must have no effect at all: no agent paused, `triggered` and `requested` unchanged — `tests/kernel/test_stop.py::test_an_unknown_command_is_refused_before_any_effect` (Task 1).
2. Unregistering an agent that was never registered must not raise, and must not disturb the registered ones — `tests/kernel/test_stop.py::test_unregistering_an_agent_never_registered_is_a_no_op` (Task 1).
3. An agent registered twice must be paused once per stop, not twice — `tests/kernel/test_stop.py::test_an_agent_registered_twice_is_paused_once_per_stop` (Task 1).
4. The U+2014 dash in the two `ValueError` messages must stay byte-identical, because operators and the recordings read these strings — full-string asserts in `tests/modules/runs/domain/test_errors.py` (Task 4) and `tests/modules/harness/domain/test_errors.py` (Task 5).
5. `EngineError` with no coordinates must print the bare reason, with no `": "` prefix — the `reason only` row of `tests/modules/workflow/domain/test_errors.py::test_an_engine_error_message_names_the_coordinates_it_has` (Task 3).

## File structure

| File | Task | Responsibility |
|---|---|---|
| `unlit/kernel/stop.py` | 1 | `Command`, `StopSignal`: the run's cooperative stop |
| `tests/kernel/test_stop.py` | 1 | 9 moved + 2 added unit tests |
| `docs/project/engine-test-map/test_stop.md` | 1 | test map for `am:tests/runtime/test_stop.py` |
| `unlit/kernel/limits.py` | 2 | `LimitKind`, `LimitHit` |
| `tests/kernel/test_limits.py` | 2 | 1 moved + 1 added unit test |
| `docs/project/engine-test-map/test_limits.md` | 2 | test map for `am:tests/harness/test_limits.py` |
| `unlit/modules/workflow/**` (skeleton) + `domain/errors.py` | 3 | `AgentPhaseFailed`, `LimitWaitInterrupted`, `EngineError` |
| `tests/modules/workflow/**` | 3 | new unit tests for the three classes |
| `unlit/modules/runs/**` (skeleton) + `domain/errors.py` | 4 | `StoryNotFoundError`, `StoryBlockedError` |
| `tests/modules/runs/**` | 4 | new unit tests for the two classes |
| `unlit/modules/harness/**` (skeleton) + `domain/errors.py` | 5 | `IsolationUnavailableError` |
| `tests/modules/harness/**` | 5 | the moved unit test |
| `docs/project/engine-test-map/test_errors.md` | 5 | test map for `am:tests/test_errors.py`, where all six classes went |

---

### Task 1: The stop signal in `kernel/`

**Files:**
- Create: `unlit/kernel/stop.py`
- Create: `tests/kernel/test_stop.py`
- Create: `docs/project/engine-test-map/test_stop.md`

**Interfaces:**
- Consumes: nothing.
- Produces: `unlit.kernel.stop.Command = Literal["pause", "cancel"]`; `unlit.kernel.stop.StopSignal` with attributes `triggered: bool`, `primary: str | None`, `requested: Command | None` and methods `trigger(story_id: str) -> bool`, `request(command: Command) -> bool`, `register(agent: Any) -> None`, `unregister(agent: Any) -> None`. Later milestones (`runs`, `workflow`) import these names.

- [ ] **Step 1: Write the failing test**

Create `tests/kernel/test_stop.py` with exactly this content:

```python
import pytest

from unlit.kernel.stop import StopSignal


class FakeAgent:
    def __init__(self) -> None:
        self.paused = 0

    def pause(self) -> None:
        self.paused += 1


def test_first_trigger_is_primary():
    stop = StopSignal()
    assert stop.trigger("A") is True and stop.trigger("B") is False
    assert stop.primary == "A" and stop.triggered


def test_trigger_pauses_registered_agents_and_late_registrations():
    stop, early, late = StopSignal(), FakeAgent(), FakeAgent()
    stop.register(early)
    stop.trigger("A")
    stop.register(late)
    assert early.paused == 1 and late.paused == 1


def test_unregistered_agents_are_not_paused():
    stop, agent = StopSignal(), FakeAgent()
    stop.register(agent)
    stop.unregister(agent)
    stop.trigger("A")
    assert agent.paused == 0


def test_request_pauses_registered_agents_and_leaves_primary_unset():
    stop, agent = StopSignal(), FakeAgent()
    stop.register(agent)
    stop.request("pause")
    assert agent.paused == 1 and stop.triggered
    assert stop.primary is None and stop.requested == "pause"
    stop.request("pause")
    assert agent.paused == 2


def test_request_returns_whether_requested_changed():
    stop = StopSignal()
    assert stop.request("pause") is True
    assert stop.request("pause") is False
    assert stop.request("cancel") is True
    assert stop.request("pause") is False
    assert stop.request("cancel") is False
    assert stop.requested == "cancel"


def test_cancel_overrides_pause_and_pause_after_cancel_is_a_noop():
    paused_first = StopSignal()
    paused_first.request("pause")
    paused_first.request("cancel")
    assert paused_first.requested == "cancel"

    cancelled_first = StopSignal()
    assert cancelled_first.request("cancel") is True
    assert cancelled_first.request("pause") is False
    assert cancelled_first.requested == "cancel"


def test_agent_registered_after_request_is_paused_at_once():
    stop, late = StopSignal(), FakeAgent()
    stop.request("pause")
    stop.register(late)
    assert late.paused == 1


def test_first_trigger_after_a_request_becomes_primary():
    stop = StopSignal()
    stop.request("pause")
    assert stop.trigger("A") is True and stop.trigger("B") is False
    assert stop.primary == "A" and stop.requested == "pause" and stop.triggered


def test_an_unknown_command_is_refused_before_any_effect():
    stop, agent = StopSignal(), FakeAgent()
    stop.register(agent)
    with pytest.raises(ValueError, match="stop"):
        stop.request("stop")
    assert agent.paused == 0 and not stop.triggered and stop.requested is None


def test_unregistering_an_agent_never_registered_is_a_no_op():
    stop, registered = StopSignal(), FakeAgent()
    stop.register(registered)
    stop.unregister(FakeAgent())
    stop.trigger("A")
    assert registered.paused == 1


def test_an_agent_registered_twice_is_paused_once_per_stop():
    stop, agent = StopSignal(), FakeAgent()
    stop.register(agent)
    stop.register(agent)
    stop.trigger("A")
    assert agent.paused == 1
```

`FakeAgent` is a local stub that counts `pause()` calls, like the local stubs in `tests/kernel/test_time.py`. It is not a port fake: do not move it to `tests/fakes/`.

- [ ] **Step 2: Run the test to verify it fails**

Run: `uv run pytest tests/kernel/test_stop.py -q`
Expected: collection ERROR, `ModuleNotFoundError: No module named 'unlit.kernel.stop'`.

- [ ] **Step 3: Write the implementation**

Create `unlit/kernel/stop.py` with exactly this content:

```python
from typing import Any, Literal, get_args

Command = Literal["pause", "cancel"]


class StopSignal:
    """A run's cooperative stop: once it fires, every registered agent is paused.

    `trigger(story_id)` is an escalation, and the first story to escalate becomes `primary`.
    `request(command)` is a live control, `unlit pause` or `unlit cancel`: it records `requested`
    and never touches `primary`. An agent is any object with a `pause()` method.
    """

    def __init__(self) -> None:
        self.triggered = False
        self.primary: str | None = None
        self.requested: Command | None = None
        self._agents: set[Any] = set()

    def trigger(self, story_id: str) -> bool:
        """Pause every registered agent; True only for the first escalation, which becomes `primary`."""
        first = self.primary is None
        self.triggered = True
        if first:
            self.primary = story_id
        self._pause_all()
        return first

    def request(self, command: Command) -> bool:
        """Pause every registered agent for a control; True iff `requested` changed.

        `cancel` overrides `pause`; `pause` after `cancel` and a repeated command leave `requested`
        as it was. `primary` is never touched. An unknown command raises `ValueError` before any effect.
        """
        if command not in get_args(Command):
            raise ValueError(f"unknown control command: {command!r}")
        self.triggered = True
        self._pause_all()
        if self.requested == "cancel" or self.requested == command:
            return False
        self.requested = command
        return True

    def register(self, agent: Any) -> None:
        """Track `agent`; pause it at once if the signal already fired."""
        self._agents.add(agent)
        if self.triggered:
            agent.pause()

    def unregister(self, agent: Any) -> None:
        """Stop tracking `agent`. A no-op for an agent never registered."""
        self._agents.discard(agent)

    def _pause_all(self) -> None:
        for agent in list(self._agents):
            agent.pause()
```

The order inside `request` matters: the `get_args` check comes first, so an unknown command raises before `triggered` is set or any agent is paused (Review Focus 1).

- [ ] **Step 4: Run the test to verify it passes**

Run: `uv run pytest tests/kernel/test_stop.py -q`
Expected: `11 passed`.

- [ ] **Step 5: Write the test map for `am`'s `test_stop.py`**

Create `docs/project/engine-test-map/test_stop.md` with exactly this content:

````markdown
# Test map: `am` `tests/runtime/test_stop.py`

Source: `am` at `74cc2a0`, `tests/runtime/test_stop.py`. Card `2ce44800`.

## Findings

None. Every `am` test of this file has an `unlit` test that proves the same thing.

## Where each class went

| `am` name | `unlit` place |
|---|---|
| `runtime/stop.py`: `Command`, `StopSignal` | `unlit/kernel/stop.py` |

## Tests

| `am` test | verdict | `unlit` test | note |
|---|---|---|---|
| `test_first_trigger_is_primary:20` | moved | `tests/kernel/test_stop.py::test_first_trigger_is_primary` | |
| `test_trigger_pauses_registered_agents_and_late_registrations:26` | moved | `tests/kernel/test_stop.py::test_trigger_pauses_registered_agents_and_late_registrations` | |
| `test_unregistered_agents_are_not_paused:34` | moved | `tests/kernel/test_stop.py::test_unregistered_agents_are_not_paused` | |
| `test_request_pauses_registered_agents_and_leaves_primary_unset:42` | moved | `tests/kernel/test_stop.py::test_request_pauses_registered_agents_and_leaves_primary_unset` | |
| `test_request_returns_whether_requested_changed:52` | moved | `tests/kernel/test_stop.py::test_request_returns_whether_requested_changed` | |
| `test_cancel_overrides_pause_and_pause_after_cancel_is_a_noop:62` | moved | `tests/kernel/test_stop.py::test_cancel_overrides_pause_and_pause_after_cancel_is_a_noop` | |
| `test_agent_registered_after_request_is_paused_at_once:74` | moved | `tests/kernel/test_stop.py::test_agent_registered_after_request_is_paused_at_once` | |
| `test_first_trigger_after_a_request_becomes_primary:81` | moved | `tests/kernel/test_stop.py::test_first_trigger_after_a_request_becomes_primary` | |
| `test_an_unknown_command_is_refused_before_any_effect:88` | moved | `tests/kernel/test_stop.py::test_an_unknown_command_is_refused_before_any_effect` | |
| — | added | `tests/kernel/test_stop.py::test_unregistering_an_agent_never_registered_is_a_no_op` | `am` states it in a docstring and tests it nowhere |
| — | added | `tests/kernel/test_stop.py::test_an_agent_registered_twice_is_paused_once_per_stop` | the set semantics `am` relies on, untested there |
````

- [ ] **Step 6: Run the gates**

Run: `uv run ruff check && uv run xarch check --strict && uv run pytest -q`
Expected: `All checks passed!`, `OK: no violations`, and pytest ending in `passed` with no failures or errors.

- [ ] **Step 7: Commit**

```bash
git add unlit/kernel/stop.py tests/kernel/test_stop.py docs/project/engine-test-map/test_stop.md
git commit -m "kernel: the cooperative stop signal, from am's runtime/stop.py"
```

---

### Task 2: The usage-limit value in `kernel/`

**Files:**
- Create: `unlit/kernel/limits.py`
- Create: `tests/kernel/test_limits.py`
- Create: `docs/project/engine-test-map/test_limits.md`

**Interfaces:**
- Consumes: nothing.
- Produces: `unlit.kernel.limits.LimitKind = Literal["session", "weekly", "other"]`; `unlit.kernel.limits.LimitHit`, a frozen dataclass `LimitHit(kind: LimitKind, resets_at: datetime | None, raw: str)`. There is no `read_tail` and no `TAIL_BYTES` (they open a file; milestone 3 brings them).

- [ ] **Step 1: Write the failing test**

Create `tests/kernel/test_limits.py` with exactly this content:

```python
import dataclasses
from datetime import UTC, datetime

import pytest

from unlit.kernel.limits import LimitHit


def test_a_limit_hit_is_plain_data():
    resets_at = datetime(2026, 10, 7, tzinfo=UTC)
    hit = LimitHit("other", resets_at, "raw")
    assert (hit.kind, hit.raw) == ("other", "raw")
    assert hit.resets_at == resets_at


def test_a_limit_hit_is_frozen_and_compares_by_value():
    hit = LimitHit("session", None, "raw")
    assert hit == LimitHit("session", None, "raw")
    assert hit.resets_at is None
    with pytest.raises(dataclasses.FrozenInstanceError):
        hit.raw = "other"
```

- [ ] **Step 2: Run the test to verify it fails**

Run: `uv run pytest tests/kernel/test_limits.py -q`
Expected: collection ERROR, `ModuleNotFoundError: No module named 'unlit.kernel.limits'`.

- [ ] **Step 3: Write the implementation**

Create `unlit/kernel/limits.py` with exactly this content:

```python
from dataclasses import dataclass
from datetime import datetime
from typing import Literal

LimitKind = Literal["session", "weekly", "other"]


@dataclass(frozen=True)
class LimitHit:
    """A usage-limit hit.

    `resets_at` is timezone-aware, or `None` when the adapter could not tell when the limit resets.
    `raw` is the adapter's own text for the hit.
    """

    kind: LimitKind
    resets_at: datetime | None
    raw: str
```

The field order (`kind`, `resets_at`, `raw`) is part of the contract: callers build it positionally.

- [ ] **Step 4: Run the test to verify it passes**

Run: `uv run pytest tests/kernel/test_limits.py -q`
Expected: `2 passed`.

- [ ] **Step 5: Write the test map for `am`'s `test_limits.py`**

Create `docs/project/engine-test-map/test_limits.md` with exactly this content:

````markdown
# Test map: `am` `tests/harness/test_limits.py`

Source: `am` at `74cc2a0`, `tests/harness/test_limits.py`. Card `2ce44800`.

## Findings

- `read_tail` (the last 16384 bytes of a log, `None` when unreadable) has no `unlit` test until milestone 3 brings it
  over.

## Where each class went

| `am` name | `unlit` place |
|---|---|
| `harness/limits.py`: `LimitKind`, `LimitHit` | `unlit/kernel/limits.py` |
| `harness/limits.py`: `TAIL_BYTES`, `read_tail` | left for milestone 3 (`harness`, usage limits): `read_tail` opens a file, which `kernel/` may not do, and its only caller is the Claude adapter |

## Tests

| `am` test | verdict | `unlit` test | note |
|---|---|---|---|
| `test_generic_modules_neither_import_nor_quote_the_claude_limit_parser:12` | left | — | it guards the Claude adapter seam, which does not exist until milestone 3; it also reads the source tree and `README.md`, which is not a unit test |
| `test_read_tail_returns_only_the_end_and_none_for_a_missing_file:25` | left | — | `read_tail` reads a file; it comes over with the Claude adapter in milestone 3 (`harness`) |
| `test_a_limit_hit_is_plain_data:36` | moved | `tests/kernel/test_limits.py::test_a_limit_hit_is_plain_data` | |
| — | added | `tests/kernel/test_limits.py::test_a_limit_hit_is_frozen_and_compares_by_value` | the frozen dataclass's value semantics and a `None` reset time, untested in `am` |
````

- [ ] **Step 6: Run the gates**

Run: `uv run ruff check && uv run xarch check --strict && uv run pytest -q`
Expected: `All checks passed!`, `OK: no violations`, and pytest ending in `passed` with no failures or errors.

- [ ] **Step 7: Commit**

```bash
git add unlit/kernel/limits.py tests/kernel/test_limits.py docs/project/engine-test-map/test_limits.md
git commit -m "kernel: the usage-limit value, from am's harness/limits.py"
```

---

### Task 3: The `workflow` module skeleton and its errors

**Files:**
- Create (zero bytes each): `unlit/modules/workflow/__init__.py`, `unlit/modules/workflow/domain/__init__.py`, `unlit/modules/workflow/application/__init__.py`, `unlit/modules/workflow/application/controller.py`, `unlit/modules/workflow/application/services/__init__.py`, `unlit/modules/workflow/application/logic/__init__.py`, `unlit/modules/workflow/application/ports/__init__.py`, `unlit/modules/workflow/adapters/__init__.py`, `unlit/modules/workflow/contract/__init__.py`, `tests/modules/workflow/__init__.py`, `tests/modules/workflow/domain/__init__.py`
- Create: `unlit/modules/workflow/domain/errors.py`
- Create: `tests/modules/workflow/domain/test_errors.py`

**Interfaces:**
- Consumes: nothing.
- Produces: in `unlit.modules.workflow.domain.errors`:
  - `AgentPhaseFailed(phase: str, *, outcome: str, detail: str, result: Any = None)`, a `RuntimeError` with attributes `phase`, `outcome`, `detail`, `result`.
  - `LimitWaitInterrupted(phase: str)`, a `RuntimeError` with attribute `phase`.
  - `EngineError(reason: str, *, phase: str | None = None, function: str | None = None, parameter: str | None = None)`, a `RuntimeError` with attributes `reason`, `phase`, `function`, `parameter`.

- [ ] **Step 1: Create the empty skeleton**

Run, from the repository root:

```bash
m=workflow
for d in "" domain application application/services application/logic application/ports adapters contract; do
  mkdir -p "unlit/modules/$m/$d" && : > "unlit/modules/$m/$d/__init__.py"
done
: > "unlit/modules/$m/application/controller.py"
mkdir -p "tests/modules/$m/domain"
: > "tests/modules/$m/__init__.py"
: > "tests/modules/$m/domain/__init__.py"
```

Expected: 11 new zero-byte files (`find unlit/modules/workflow tests/modules/workflow -type f -size 0 | wc -l` prints `11`). If a sibling card already created any of them as zero-byte files, that is fine: the result is identical.

- [ ] **Step 2: Write the failing test**

Create `tests/modules/workflow/domain/test_errors.py` with exactly this content:

```python
import pytest

from unlit.modules.workflow.domain.errors import AgentPhaseFailed, EngineError, LimitWaitInterrupted


def test_an_agent_phase_failure_carries_its_coordinates():
    error = AgentPhaseFailed("review", outcome="gate_failed", detail="2 blockers")
    assert (error.phase, error.outcome, error.detail, error.result) == ("review", "gate_failed", "2 blockers", None)
    assert str(error) == "phase 'review' ended gate_failed: 2 blockers"
    assert isinstance(error, RuntimeError)
    payload = {"unresolved_blockers": ["b1", "b2"]}
    assert AgentPhaseFailed("review", outcome="gate_failed", detail="2 blockers", result=payload).result == payload


def test_an_interrupted_limit_wait_names_its_phase():
    error = LimitWaitInterrupted("build")
    assert error.phase == "build"
    assert str(error) == "phase 'build': the usage-limit wait was interrupted by a stop"
    assert isinstance(error, RuntimeError)


@pytest.mark.parametrize("coordinates, message", [
    pytest.param({}, "bad", id="reason only"),
    pytest.param({"phase": "p"}, "phase 'p': bad", id="phase only"),
    pytest.param({"function": "f"}, "function 'f': bad", id="function only"),
    pytest.param({"parameter": "x"}, "parameter 'x': bad", id="parameter only"),
    pytest.param({"phase": "p", "parameter": "x"}, "phase 'p', parameter 'x': bad", id="phase and parameter"),
    pytest.param({"phase": "p", "function": "f", "parameter": "x"}, "phase 'p', function 'f', parameter 'x': bad",
                 id="all three"),
])
def test_an_engine_error_message_names_the_coordinates_it_has(coordinates, message):
    assert str(EngineError("bad", **coordinates)) == message


def test_an_engine_error_keeps_its_reason_and_coordinates():
    error = EngineError("bad", phase="p", function="f", parameter="x")
    assert (error.reason, error.phase, error.function, error.parameter) == ("bad", "p", "f", "x")
    assert isinstance(error, RuntimeError)
    bare = EngineError("bad")
    assert (bare.reason, bare.phase, bare.function, bare.parameter) == ("bad", None, None, None)
```

- [ ] **Step 3: Run the test to verify it fails**

Run: `uv run pytest tests/modules/workflow -q`
Expected: collection ERROR, `ModuleNotFoundError: No module named 'unlit.modules.workflow.domain.errors'`.

- [ ] **Step 4: Write the implementation**

Create `unlit/modules/workflow/domain/errors.py` with exactly this content:

```python
from typing import Any


class AgentPhaseFailed(RuntimeError):
    """An agent phase ended on a terminal failure.

    `outcome` names how it ended; `detail` says why. `result` is the agent's own decoded payload when a
    dispatch succeeded but a gate then failed it, and `None` when nothing was produced.
    """

    def __init__(self, phase: str, *, outcome: str, detail: str, result: Any = None) -> None:
        self.phase = phase
        self.outcome = outcome
        self.detail = detail
        self.result = result
        super().__init__(f"phase {phase!r} ended {outcome}: {detail}")


class LimitWaitInterrupted(RuntimeError):
    """A stop was requested while an agent phase waited out a usage limit: the phase is neither failed nor done."""

    def __init__(self, phase: str) -> None:
        self.phase = phase
        super().__init__(f"phase {phase!r}: the usage-limit wait was interrupted by a stop")


class EngineError(RuntimeError):
    """The engine refused to run, or could not make sense of, a phase.

    `phase`, `function` and `parameter` locate the offending line of the workflow document; each is
    `None` when it does not apply. The message is the reason, prefixed by the coordinates that are set.
    """

    def __init__(
        self,
        reason: str,
        *,
        phase: str | None = None,
        function: str | None = None,
        parameter: str | None = None,
    ) -> None:
        self.reason = reason
        self.phase = phase
        self.function = function
        self.parameter = parameter
        parts = []
        if phase is not None:
            parts.append(f"phase {phase!r}")
        if function is not None:
            parts.append(f"function {function!r}")
        if parameter is not None:
            parts.append(f"parameter {parameter!r}")
        prefix = ", ".join(parts)
        super().__init__(f"{prefix}: {reason}" if prefix else reason)
```

- [ ] **Step 5: Run the test to verify it passes**

Run: `uv run pytest tests/modules/workflow -q`
Expected: `9 passed`.

- [ ] **Step 6: Run the gates**

Run: `uv run ruff check && uv run xarch check --strict && uv run pytest -q`
Expected: `All checks passed!`, `OK: no violations`, and pytest ending in `passed` with no failures or errors. If `xarch check --strict` reports a missing skeleton part, re-run Step 1: every listed file must exist.

- [ ] **Step 7: Commit**

```bash
git add unlit/modules/workflow tests/modules/workflow
git commit -m "workflow: module skeleton and its domain errors, from am's errors.py and runtime/errors.py"
```

---

### Task 4: The `runs` module skeleton and its errors

**Files:**
- Create (zero bytes each): `unlit/modules/runs/__init__.py`, `unlit/modules/runs/domain/__init__.py`, `unlit/modules/runs/application/__init__.py`, `unlit/modules/runs/application/controller.py`, `unlit/modules/runs/application/services/__init__.py`, `unlit/modules/runs/application/logic/__init__.py`, `unlit/modules/runs/application/ports/__init__.py`, `unlit/modules/runs/adapters/__init__.py`, `unlit/modules/runs/contract/__init__.py`, `tests/modules/runs/__init__.py`, `tests/modules/runs/domain/__init__.py`
- Create: `unlit/modules/runs/domain/errors.py`
- Create: `tests/modules/runs/domain/test_errors.py`

**Interfaces:**
- Consumes: nothing.
- Produces: in `unlit.modules.runs.domain.errors`:
  - `StoryNotFoundError(message)`, a bare `ValueError` subclass.
  - `StoryBlockedError(story_id: str, story_title: str, blockers: Sequence[tuple[str, str]])`, a `ValueError` with attributes `story_id: str` and `blockers: tuple[str, ...]` (the blocker ids, in order).

- [ ] **Step 1: Create the empty skeleton**

Run, from the repository root:

```bash
m=runs
for d in "" domain application application/services application/logic application/ports adapters contract; do
  mkdir -p "unlit/modules/$m/$d" && : > "unlit/modules/$m/$d/__init__.py"
done
: > "unlit/modules/$m/application/controller.py"
mkdir -p "tests/modules/$m/domain"
: > "tests/modules/$m/__init__.py"
: > "tests/modules/$m/domain/__init__.py"
```

Expected: `find unlit/modules/runs tests/modules/runs -type f -size 0 | wc -l` prints `11`.

- [ ] **Step 2: Write the failing test**

Create `tests/modules/runs/domain/test_errors.py` with exactly this content. The `—` in both messages is U+2014 EM DASH; type or paste it as that character, not a hyphen:

```python
import pytest

from unlit.modules.runs.domain.errors import StoryBlockedError, StoryNotFoundError


@pytest.mark.parametrize("blockers, message, ids", [
    pytest.param([("b1", "B")], 'story "S" (s1) is blocked by "B" (b1) — run them first, or run the milestone', ("b1",),
                 id="one blocker"),
    pytest.param([("b1", "B"), ("c1", "C")],
                 'story "S" (s1) is blocked by "B" (b1), "C" (c1) — run them first, or run the milestone', ("b1", "c1"),
                 id="two blockers in order"),
])
def test_a_blocked_story_names_each_blocker_and_keeps_their_ids(blockers, message, ids):
    error = StoryBlockedError("s1", "S", blockers)
    assert str(error) == message
    assert error.blockers == ids
    assert error.story_id == "s1"
    assert isinstance(error, ValueError)


def test_a_story_not_found_is_a_value_error_with_its_message():
    error = StoryNotFoundError("no story x")
    assert str(error) == "no story x"
    assert isinstance(error, ValueError)
```

- [ ] **Step 3: Run the test to verify it fails**

Run: `uv run pytest tests/modules/runs -q`
Expected: collection ERROR, `ModuleNotFoundError: No module named 'unlit.modules.runs.domain.errors'`.

- [ ] **Step 4: Write the implementation**

Create `unlit/modules/runs/domain/errors.py` with exactly this content (the `—` is U+2014):

```python
from collections.abc import Sequence


class StoryNotFoundError(ValueError):
    """No story card, or more than one, matches what the caller typed, or the card it names is not a story."""


class StoryBlockedError(ValueError):
    """A story run refused because a direct blocker of the story is still open.

    `blockers` are `(id, title)` pairs; only their ids are kept, as `blockers`, in the order given.
    """

    def __init__(self, story_id: str, story_title: str, blockers: Sequence[tuple[str, str]]) -> None:
        self.story_id = story_id
        self.blockers = tuple(blocker_id for blocker_id, _title in blockers)
        named = ", ".join(f'"{title}" ({blocker_id})' for blocker_id, title in blockers)
        super().__init__(
            f'story "{story_title}" ({story_id}) is blocked by {named}'
            " — run them first, or run the milestone"
        )
```

- [ ] **Step 5: Run the test to verify it passes, and check the dash**

Run: `uv run pytest tests/modules/runs -q && grep -c $'—' unlit/modules/runs/domain/errors.py tests/modules/runs/domain/test_errors.py`
Expected: `3 passed`, then `unlit/modules/runs/domain/errors.py:1` and `tests/modules/runs/domain/test_errors.py:2`.

- [ ] **Step 6: Run the gates**

Run: `uv run ruff check && uv run xarch check --strict && uv run pytest -q`
Expected: `All checks passed!`, `OK: no violations`, and pytest ending in `passed` with no failures or errors.

- [ ] **Step 7: Commit**

```bash
git add unlit/modules/runs tests/modules/runs
git commit -m "runs: module skeleton and its domain errors, from am's errors.py"
```

---

### Task 5: The `harness` module skeleton, its error, and the errors test map

**Files:**
- Create (zero bytes each): `unlit/modules/harness/__init__.py`, `unlit/modules/harness/domain/__init__.py`, `unlit/modules/harness/application/__init__.py`, `unlit/modules/harness/application/controller.py`, `unlit/modules/harness/application/services/__init__.py`, `unlit/modules/harness/application/logic/__init__.py`, `unlit/modules/harness/application/ports/__init__.py`, `unlit/modules/harness/adapters/__init__.py`, `unlit/modules/harness/contract/__init__.py`, `tests/modules/harness/__init__.py`, `tests/modules/harness/domain/__init__.py`
- Create: `unlit/modules/harness/domain/errors.py`
- Create: `tests/modules/harness/domain/test_errors.py`
- Create: `docs/project/engine-test-map/test_errors.md`

**Interfaces:**
- Consumes: the test names from Task 3 (`tests/modules/workflow/domain/test_errors.py`) and Task 4 (`tests/modules/runs/domain/test_errors.py`), cited in the test map.
- Produces: `unlit.modules.harness.domain.errors.IsolationUnavailableError(mode: str, detail: str)`, a `ValueError` with attributes `mode` and `detail`.

- [ ] **Step 1: Create the empty skeleton**

Run, from the repository root:

```bash
m=harness
for d in "" domain application application/services application/logic application/ports adapters contract; do
  mkdir -p "unlit/modules/$m/$d" && : > "unlit/modules/$m/$d/__init__.py"
done
: > "unlit/modules/$m/application/controller.py"
mkdir -p "tests/modules/$m/domain"
: > "tests/modules/$m/__init__.py"
: > "tests/modules/$m/domain/__init__.py"
```

Expected: `find unlit/modules/harness tests/modules/harness -type f -size 0 | wc -l` prints `11`.

- [ ] **Step 2: Write the failing test**

Create `tests/modules/harness/domain/test_errors.py` with exactly this content (the full-string assert spells the dash as the escape `—`, so the test pins the code point whatever the editor does):

```python
from unlit.modules.harness.domain.errors import IsolationUnavailableError


def test_isolation_unavailable_names_the_mode_the_probe_and_the_way_out():
    detail = "bwrap --bind / / --new-session true exited 1"
    error = IsolationUnavailableError("bwrap", detail)
    assert error.mode == "bwrap"
    assert error.detail == detail
    message = str(error)
    assert "bwrap" in message
    assert detail in message
    assert "--isolation none" in message
    assert isinstance(error, ValueError)
    assert message == (
        "isolation bwrap is unavailable: bwrap --bind / / --new-session true exited 1"
        " — pass --isolation none to run without it"
    )
```

- [ ] **Step 3: Run the test to verify it fails**

Run: `uv run pytest tests/modules/harness -q`
Expected: collection ERROR, `ModuleNotFoundError: No module named 'unlit.modules.harness.domain.errors'`.

- [ ] **Step 4: Write the implementation**

Create `unlit/modules/harness/domain/errors.py` with exactly this content (the `—` is U+2014):

```python
class IsolationUnavailableError(ValueError):
    """An explicitly requested isolation mode cannot start on this host.

    `mode` is the isolation mode; `detail` is the failed probe's reason, which starts with the probe's
    exact argv, so the operator can rerun it by hand.
    """

    def __init__(self, mode: str, detail: str) -> None:
        self.mode = mode
        self.detail = detail
        super().__init__(
            f"isolation {mode} is unavailable: {detail}"
            " — pass --isolation none to run without it"
        )
```

- [ ] **Step 5: Run the test to verify it passes**

Run: `uv run pytest tests/modules/harness -q`
Expected: `1 passed`.

- [ ] **Step 6: Write the test map for `am`'s `test_errors.py`**

Create `docs/project/engine-test-map/test_errors.md` with exactly this content:

````markdown
# Test map: `am` `tests/test_errors.py`

Source: `am` at `74cc2a0`, `tests/test_errors.py`, which tests `src/agent_manager/errors.py`. This map also covers
`src/agent_manager/runtime/errors.py`, which has no test file of its own in `am`. Card `2ce44800`.

## Findings

None. The five `am` classes that `am` never tested (`AgentPhaseFailed`, `LimitWaitInterrupted`, `EngineError`,
`StoryBlockedError` and `StoryNotFoundError`) are now proved by the new tests named in the table below.

## Where each class went

No `unlit/kernel/errors.py` was made. `am` has no base exception: each of its six classes subclasses `RuntimeError` or
`ValueError` directly. Writing one would add code `am` does not have, and a base nothing raises would be a file no
behaviour reaches.

| `am` class | `unlit` place | proved by |
|---|---|---|
| `errors.py`: `AgentPhaseFailed` | `unlit/modules/workflow/domain/errors.py` | `tests/modules/workflow/domain/test_errors.py::test_an_agent_phase_failure_carries_its_coordinates` (added) |
| `errors.py`: `LimitWaitInterrupted` | `unlit/modules/workflow/domain/errors.py` | `tests/modules/workflow/domain/test_errors.py::test_an_interrupted_limit_wait_names_its_phase` (added) |
| `runtime/errors.py`: `EngineError` | `unlit/modules/workflow/domain/errors.py` | `tests/modules/workflow/domain/test_errors.py::test_an_engine_error_message_names_the_coordinates_it_has` and `::test_an_engine_error_keeps_its_reason_and_coordinates` (added) |
| `errors.py`: `StoryNotFoundError` | `unlit/modules/runs/domain/errors.py` | `tests/modules/runs/domain/test_errors.py::test_a_story_not_found_is_a_value_error_with_its_message` (added) |
| `errors.py`: `StoryBlockedError` | `unlit/modules/runs/domain/errors.py` | `tests/modules/runs/domain/test_errors.py::test_a_blocked_story_names_each_blocker_and_keeps_their_ids` (added) |
| `errors.py`: `IsolationUnavailableError` | `unlit/modules/harness/domain/errors.py` | `tests/modules/harness/domain/test_errors.py::test_isolation_unavailable_names_the_mode_the_probe_and_the_way_out` (moved) |

## Tests

| `am` test | verdict | `unlit` test | note |
|---|---|---|---|
| `test_isolation_unavailable_names_the_mode_the_probe_and_the_way_out:13` | moved | `tests/modules/harness/domain/test_errors.py::test_isolation_unavailable_names_the_mode_the_probe_and_the_way_out` | also asserts the full message, to pin it byte for byte |
| `test_isolation_unavailable_is_an_envelope_and_exit_3_not_a_traceback:25` | left | — | it asserts membership in `am`'s `cli.HANDLED`, and no command is added in this milestone; the CLI's error handling comes with milestone 5 (`runs`). The `ValueError` base it relies on is proved by the moved test |
| `test_errors_imports_nothing_from_the_package:30` | left | — | its rule, that the errors sit below every layer, is now `xarch check --strict`'s: a `domain/` may import only its own `domain/` and `kernel/`, and the guard test `tests/architecture/test_rules.py` runs that check |
| — | added | `tests/modules/workflow/domain/test_errors.py::test_an_agent_phase_failure_carries_its_coordinates` | |
| — | added | `tests/modules/workflow/domain/test_errors.py::test_an_interrupted_limit_wait_names_its_phase` | |
| — | added | `tests/modules/workflow/domain/test_errors.py::test_an_engine_error_message_names_the_coordinates_it_has[reason only]` | and the rows `phase only`, `function only`, `parameter only`, `phase and parameter`, `all three` |
| — | added | `tests/modules/workflow/domain/test_errors.py::test_an_engine_error_keeps_its_reason_and_coordinates` | |
| — | added | `tests/modules/runs/domain/test_errors.py::test_a_blocked_story_names_each_blocker_and_keeps_their_ids[one blocker]` | and the row `two blockers in order` |
| — | added | `tests/modules/runs/domain/test_errors.py::test_a_story_not_found_is_a_value_error_with_its_message` | |
````

- [ ] **Step 7: Run all three gates**

Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: pytest ending in `passed` with no failures or errors (the scratch run of this plan gave `3379 passed`), `All checks passed!`, `OK: no violations` with no `strict:` finding.

- [ ] **Step 8: Commit**

```bash
git add unlit/modules/harness tests/modules/harness docs/project/engine-test-map/test_errors.md
git commit -m "harness: module skeleton and its domain error; the errors test map"
```

---

## Self-review against the spec

- **Intent / no kernel base:** no task creates `unlit/kernel/errors.py`; `test_errors.md` says why (Task 5).
- **Placement table:** `stop.py` → Task 1; `LimitHit`/`LimitKind` → Task 2; `read_tail`/`TAIL_BYTES` left, recorded in `test_limits.md` (Task 2); workflow errors → Task 3; runs errors → Task 4; harness error → Task 5. Skeletons: the 13 listed paths per module in Tasks 3-5 (11 zero-byte files + `errors.py` + `test_errors.py`).
- **B1:** every bullet is in Task 1's code; the `unlit pause`/`unlit cancel` wording is in the class docstring; design-history references dropped; `_pause_all` stays private and untested.
- **B2-B5:** Tasks 2-5, messages copied byte for byte from `am` (verified in the scratch run).
- **Tests:** test_stop 9 moved + 2 added; test_limits 1 moved + 1 added; harness 1 moved with full-string assert; workflow 4 functions (6-row table); runs 2 functions (2-row table). Row ids match the spec.
- **Test map:** three files in `docs/project/engine-test-map/`, each Findings first, then where-went, then rows with `name:line`, verdict, `unlit` test, note.
- **Review Focus:** each of the five lines is pinned by a named test in its owning task.
- **Gates:** each task ends with all three; the scratch run gave `3379 passed`, ruff clean, xarch `OK: no violations`.
<!-- task-pipeline: validated -->
