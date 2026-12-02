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
