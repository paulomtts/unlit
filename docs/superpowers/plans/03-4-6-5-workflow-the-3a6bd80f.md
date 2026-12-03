# 03.4.6.5 workflow: the checkpoint hooks Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Bring `am`'s `runtime/checkpoint.py` over to `unlit`: `Parked`, the floor rule, a `CheckpointService` that writes through a new `CheckpointJournal` port, the `pygents` hooks `save`/`before_turn`/`on_pause`, and `runstore` saving a checkpoint through its own contract (`SaveCheckpoint`).

**Architecture (one amendment to the spec's §4.7, forced by the profile: `adapters/` holds classes only, so the hooks are static members of `CheckpointHooks`, not bare module-level functions; the names, behaviour and registration are the spec's):** Pure values (`Parked`, `NextTurn`, `CheckpointRecord`) live in `workflow/domain/`; the floor rule `floor_turn` in `application/logic/`; the save sequence (floor, wall-clock stamp, write) in `application/services/checkpoint_service.py` behind the port `CheckpointJournal`, whose adapter `RunstoreJournal.save_checkpoint` sends `runstore`'s new `SaveCheckpoint` command. The `pygents` hooks are static members of `CheckpointHooks` in `workflow/adapters/checkpoint_hooks.py`; they reach the run's `CheckpointService` only through the new `RunDeps.checkpoints` field, since an adapter may not import a service. `runstore` gains `FloorEntry`/`CheckpointEntry` (published values), the command and result, `RunJournal.save_checkpoint`, `JournalService.save_checkpoint`, `RunstoreController.save_checkpoint`, and both journal adapters, mirroring `RecordPhase` (commit `b8b5855`).

**Tech Stack:** Python ≥ 3.13, `pygents` (only in `workflow/adapters/`), `pytest`, `unittest.mock`, `uv`, `ruff`, `xarch`.

**Spec:** `docs/superpowers/specs/03-4-6-5-workflow-the-3a6bd80f.md` (reproduced in full below, headings demoted two levels).

## Global Constraints

- Gates, all green at the end of every task: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`.
- No `#` comments in `unlit/` or `tests/`; tool directives (`# noqa`, `# type: ignore`, `# pragma:`) stay.
- Docstrings state the contract only (what a caller can rely on), not history, implementation or a comparison with `am`.
- `tests/scenario/` is frozen: never edit it. `docs/project/engine-test-map/README.md` is not edited.
- The pinned `am` checkout `/home/mtts/Code/agent-manager-pin` (commit `74cc2a0`) is read, never edited, never imported.
- Never loosen the profile, a guard, a gate or an existing test; never skip or `xfail` a test.
- No test asserts on the wall clock, sleeps, or waits on a deadline; no test reaches a private name (`_x`) of the code under test.
- `pygents` is imported only by `unlit/modules/workflow/adapters/checkpoint_hooks.py` (and its test).
- Run `uv run xarch where <path>` before creating each new file; if `xarch check --strict` reports a violation or a `weak` finding, follow its `fix:` line; if the fix would loosen a rule, stop and say so.
- Unit-tier tests (`domain/`, `application/logic/`, `adapters/`) import nothing from `tests/fakes/`.
- A fire-only port is a `Mock(spec=<Port>)`; a port read back is a `Fake<Port>` from `tests/fakes/`.
- Every deviation from `am` gets a section in `docs/project/engine-deviations.md`.

## Review Focus

1. **An agent not tagged `subtask` runs under a live run.** Its turns must never be saved (the hooks are global and filtered by tag). Pinned by Task 6 `test_an_agent_not_tagged_subtask_is_not_saved`.
2. **A carried adoption across two saves of the same turn.** `deps.adopt` is read, never consumed, so the second `turn` save of the same `(phase, loop)` still carries the adoption, and each save reads the wall clock once. Pinned by Task 4 `test_a_carried_adoption_stays_for_the_next_save`.
3. **The `parked` save fails at a stop.** The writer's error (`JournalBusy`) must come out of `agent.run()` instead of `Parked`, so the engine sees a failed write, not a clean stop. Pinned by Task 6 `test_a_failed_parked_save_propagates_instead_of_parked`.
4. **`on_pause` fired on an agent with no turn left.** After the save it raises `EngineError("paused with no turn to run")`, never `Parked` and never `IndexError`. Pinned by Task 6 `test_a_pause_with_no_turn_to_run_is_an_engine_error`.
5. **A walk with no run but a carried adoption.** No run means no floor, even when an adoption for the very turn is carried. Pinned by Task 4 `test_a_walk_without_a_run_ignores_a_carried_adoption`.

---

## The spec

### 03.4.6.5 workflow: the checkpoint hooks

Card `3a6bd80f`, story S6 (the runtime) of phase 03 milestone 4. The fifth of the story's eight cards; it follows
`ce03275f` (03.4.6.4, walk: gates and one step) and precedes 03.4.6.6 (compile, `5334e07d`), 03.4.6.7 (engine entry,
`e12a99f9`) and 03.4.6.8 (engine loop, resume and exactly-once, `6215a331`).

Parent designs, read first:

- `docs/superpowers/specs/2026-12-03-phase-03-milestone-4-workflow-design.md` (the **milestone design**). Sections 3
  to 7 bind this card. In particular: §2, l. 35 (`runtime/... checkpoint ...` is brought over); §3, l. 55-56 (pure
  rules are `application/logic/` or `domain/`); §3, l. 57-58 (what touches the world goes behind a port with an
  adapter); §3, l. 66 (a sequence over ports is an `application/services/` service); §3, l. 69-73 (`pygents` only in
  `workflow/adapters/`; the "checkpoint hooks" are named among what *is* pygents and so are `adapters/`; "recording a
  phase" below pygents is `application/`); §3, l. 74-75 (a port lands in the card whose code first uses it); §3,
  l. 76-78 and §8, l. 154-155 (no workflow controller use case in this card); §6, l. 113-124 (a checkpoint per turn;
  fake harness, real `pygents`; no wall clock in tests; a defect is fixed and recorded); §7, l. 126-136 (how tests come
  over; one map per `am` test file; findings end with their closing).
- `docs/superpowers/specs/2026-11-30-phase-03-engine-design.md` (the **phase design**): §5, l. 112-116 (the engine
  speaks as `unlit`; no other word changes), §6, l. 121-139 (the four modules: `workflow` → `runstore` "records
  everything: runs, events, checkpoints"; an arrow is a call through an adapter over the other module's controller),
  §6, l. 138-140 (pure code, ports, services; failures become results in the controller), §7, l. 176-199 (tests
  reshaped to the tier rules, the test map, no test reaches a private name).
- `CLAUDE.md`, `AGENTS.md`, `docs/project/testing.md`, `docs/project/engine-test-map/README.md` (map format),
  `docs/project/engine-deviations.md` (section style), `docs/superpowers/specs/03-4-6-4-workflow-walk-ce03275f.md` §5
  (how `runstore` gained `RecordPhase`/`RecordSubtask`; this card mirrors it for checkpoints).

The `am` source is the pinned checkout `/home/mtts/Code/agent-manager-pin` (commit `74cc2a0`):
`src/agent_manager/runtime/checkpoint.py` (113 lines) and `tests/runtime/test_checkpoint.py` (22 test functions).
Read them; never edit them, never import them.

#### 1. What this card delivers

`am`'s `runtime/checkpoint.py` holds four things: `Parked`, `save(agent, reason)`, the private floor rule `_floor`,
and two module-level `pygents` hooks `before_turn` (`BEFORE_TURN`, writes `turn`) and `on_pause` (`ON_PAUSE`, writes
`parked` and raises `Parked`). It writes through `deps.store.save_checkpoint`, reading `saved_at` from the wall clock
and never from the run's injected clock (G10).

In `unlit` that becomes:

1. **`Parked`**, a domain error (§4.1).
2. **`NextTurn`** and **`CheckpointRecord`**, domain values (§4.2): which turn an agent's saved state runs next, and
   one checkpoint as `workflow` writes it.
3. **The floor rule** `floor_turn`, pure logic (§4.3).
4. **`CheckpointJournal`**, the port the save writes through (§4.4), and **`CheckpointService`**, the save sequence:
   the floor (with the attempt count on disk and a carried adoption), the wall-clock stamp, the write (§4.5).
5. **`RunDeps.checkpoints`**, the one new field through which the module-level hooks reach the run's
   `CheckpointService` (§4.6).
6. **The hooks** `save`, `before_turn`, `on_pause` in `workflow/adapters/checkpoint_hooks.py` (§4.7).
7. **`runstore` gains saving a checkpoint through its contract**: a `SaveCheckpoint` command with its published values
   `CheckpointEntry` and `FloorEntry`, `RunJournal.save_checkpoint`, `JournalService.save_checkpoint`,
   `RunstoreController.save_checkpoint`, and both journal adapters (§5). `RunstoreJournal` (workflow) gains
   `save_checkpoint` over it (§4.8). **This addition to `runstore`'s contract is reported in the card's final report**
   (the card says "through `runstore`'s contract", and that contract has no checkpoint write today).
8. The test map `docs/project/engine-test-map/test_checkpoint.md` (new, 22 rows), `test_state.md` Finding 1 closed,
   `test_checkpoints.md` Finding 1 updated, and the deviation sections of §7.

#### 2. Out of scope

- **The engine** that builds `RunDeps` with a `CheckpointService`, tags its agent `subtask`, writes the after-run rows
  `done` and `escalated` through `checkpoint_hooks.save`, and turns `Parked` into a `stopped` summary: cards 03.4.6.7
  (`e12a99f9`) and 03.4.6.8 (`6215a331`). After this card nothing outside tests sets `RunDeps.checkpoints`, and the
  hooks have no production caller beyond their registration on import.
- **Compile** (03.4.6.6): the turns' `kwargs` (`phase`, `loop`) and timeouts are its; this card reads them as `am`
  does.
- **Reading checkpoints back and adopting a floor on resume** (`latest_open_checkpoint`, building an `Adoption` from a
  saved floor): 03.4.6.8. `runstore`'s contract gains no read here.
- **Opening a run's live store.** As in 03.4.6.4 §2: no code here opens a `DbRunStore`; the command-line app's journal
  stays `ClosedRunJournal`, which now refuses checkpoints too.
- **The workflow controller and contract**: no use case added (milestone design §8, l. 154-155).
- **No step seam replay**: this card brings no step, so there is no `steps_seam_*.md`.
- `docs/project/engine-test-map/README.md` is not edited (story S7 owns milestone 4's section). Nothing under
  `tests/scenario/` is touched.

#### 3. Placement (checked with `uv run xarch where`; re-run before creating each file)

| File | Part | Test (tier) |
|---|---|---|
| `unlit/modules/workflow/domain/errors.py` (edit: `Parked`) | `domain/` | `tests/modules/workflow/domain/test_errors.py` (unit, edit) |
| `unlit/modules/workflow/domain/checkpoint.py` (new: `CheckpointReason`, `NextTurn`, `CheckpointRecord`) | `domain/` | `tests/modules/workflow/domain/test_checkpoint.py` (unit) |
| `unlit/modules/workflow/domain/run_state.py` (edit: `RunDeps.checkpoints`) | `domain/` | `tests/modules/workflow/domain/test_run_state.py` (unit, edit) |
| `unlit/modules/workflow/application/logic/checkpoint_floor.py` (new: `floor_turn`) | `application/logic/` | `tests/modules/workflow/application/logic/test_checkpoint_floor.py` (unit) |
| `unlit/modules/workflow/application/ports/checkpoint_journal.py` (new: `CheckpointJournal`) | `application/ports/` | none of its own (a Protocol) |
| `unlit/modules/workflow/application/services/checkpoint_service.py` (new: `CheckpointService`) | `application/services/` | `tests/modules/workflow/application/services/test_checkpoint_service.py` (integration) |
| `unlit/modules/workflow/adapters/checkpoint_hooks.py` (new: `save`, `before_turn`, `on_pause`) | `adapters/` | `tests/modules/workflow/adapters/test_checkpoint_hooks.py` (unit) |
| `unlit/modules/workflow/adapters/runstore_journal.py` (edit: `save_checkpoint`) | `adapters/` | `tests/modules/workflow/adapters/test_runstore_journal.py` (unit, edit) |
| `unlit/modules/runstore/domain/published.py` (edit: `FloorEntry`, `CheckpointEntry`) | `domain/` | through the tests below |
| `unlit/modules/runstore/contract/commands.py`, `results.py`, `__init__.py` (edit) | `contract/` | through the controller tests |
| `unlit/modules/runstore/application/ports/run_journal.py` (edit) | `application/ports/` | none of its own |
| `unlit/modules/runstore/application/services/journal_service.py` (edit) | `application/services/` | through the controller tests |
| `unlit/modules/runstore/application/controller.py` (edit) | controller | `tests/modules/runstore/application/test_save_checkpoint.py` (integration, new) |
| `unlit/modules/runstore/adapters/store_run_journal.py` (edit) | `adapters/` | `tests/modules/runstore/adapters/test_store_run_journal.py` (unit, edit) |
| `unlit/modules/runstore/adapters/closed_run_journal.py` (edit) | `adapters/` | `tests/modules/runstore/adapters/test_closed_run_journal.py` (unit, edit) |

Why the split runs this way (the profile's own rules, checked): an `adapters/` file may import its module's
`adapters/`, `application/ports/`, `domain/`, `kernel/` and any `contract/`, but **not** `application/logic/` or
`application/services/`. So the hooks reach the save sequence only through the `RunDeps` value (§4.6), and the one rule
the hooks need themselves (which turn is next) is a domain value (`NextTurn`), which the logic reuses. `pygents` is
imported only by `checkpoint_hooks.py`.

`bootstrap/app.py` needs no edit: `JournalService(ClosedRunJournal())` already wires the journal; it gains a method,
not a dependency.

If `xarch check --strict` refuses a placement or reports a weak finding, follow its `fix:` line; if the fix would loosen
a rule, stop and say so.

#### 4. Behaviour: `workflow`

##### 4.1 `Parked` (`domain/errors.py`)

```python
class Parked(Exception):
    def __init__(self, before_phase: str) -> None: ...
```

`before_phase` as given; `str(error) == f"stopped before {before_phase}"`; a subclass of `Exception` (not
`RuntimeError`, as `am`: the engine distinguishes it from failures by its class, not by a base). Docstring: the run's
stop parked the subtask before the phase `before_phase`; nothing of that phase ran.

##### 4.2 `domain/checkpoint.py`

- `CheckpointReason = Literal["turn", "parked", "done", "escalated"]`: why a checkpoint was written (the four reasons
  the store accepts).
- `NextTurn(phase: str, loop: int)`, frozen dataclass, with
  `@classmethod of(cls, state: Mapping[str, Any]) -> NextTurn | None`: `state` is an agent's saved state as
  `pygents`' `Agent.to_dict()` gives it. The next turn is `state["current_turn"]` when that key holds a truthy value,
  else the first element of `state["queue"]` when that key holds a non-empty sequence, else there is none (`None`).
  A missing key counts as empty (`state.get`). The turn's `phase` and `loop` are `turn["kwargs"]["phase"]` and
  `turn["kwargs"]["loop"]`; a turn without them raises `KeyError` (the compiled tools always set both; a malformed
  state is a bug, not an input).
- `CheckpointRecord`, frozen dataclass: `workflow: str` (the workflow's name), `digest: str`,
  `reason: CheckpointReason`, `agent: dict[str, Any]` (the agent's state as handed in), `saved_at: datetime`,
  `floor: Adoption | None`. Docstring: one checkpoint of a subtask's agent as written; `floor` names the agent-phase
  turn still to run, and its attempt floor, and is set only on `turn` and `parked` rows.

`Adoption` (`domain/adoption.py`, unchanged) is the floor's type: its four fields (`phase`, `loop`, `source_run`,
`floor`) are exactly `runstore`'s `TurnFloor`'s, which §6.6 pins.

##### 4.3 `floor_turn` (`application/logic/checkpoint_floor.py`)

```python
def floor_turn(state: Mapping[str, Any], reason: CheckpointReason, workflow: Workflow) -> NextTurn | None
```

The agent-phase turn a checkpoint of `reason` must carry a floor for, or `None`:

1. `reason` not `turn` or `parked` → `None` (an after-run row names no turn still to run); `state` is not read.
2. `NextTurn.of(state)` is `None` → `None`.
3. The workflow has no phase that is an `AgentPhase` with that name (a `Step` of that name, or no phase of that name)
   → `None`.
4. Otherwise the `NextTurn`.

`Workflow` and `AgentPhase` are those of `domain/phases.py`. The turn in flight wins over the queue head even when the
in-flight one is a step (then `None`, though the queue head is an agent phase), as `am`.

##### 4.4 `CheckpointJournal` (`application/ports/checkpoint_journal.py`)

```python
class CheckpointJournal(Protocol):
    def save_checkpoint(self, card_id: str, checkpoint: CheckpointRecord) -> None: ...
```

Docstring (contract only): save `checkpoint` as the next checkpoint of the card `card_id` in the run this process
holds. `JournalBusy` when the journal gave up after its own retries (nothing was written); any other error propagates.

##### 4.5 `CheckpointService` (`application/services/checkpoint_service.py`)

```python
class CheckpointService:
    def __init__(self, *, journal: CheckpointJournal, attempts: AttemptService, wall_clock: Clock,
                 run: RunPlace | None) -> None: ...
    def save(self, deps: RunDeps, state: Mapping[str, Any], reason: CheckpointReason) -> None: ...
```

`Clock` is `unlit.kernel.time.Clock`; `AttemptService` the existing service; `RunPlace` the existing
`domain/step_run.py` value (`run_id`, `folder`); `run` is `None` when the walk has no run.

`save(deps, state, reason)`:

1. `turn = floor_turn(state, reason, deps.workflow)`.
2. The floor:
   - `turn is None` → `None`.
   - `self.run is None` → `None` (no run, no attempts to count; `am`'s "a store with no `run_id`").
   - `deps.adopt` is not `None` and `(deps.adopt.phase, deps.adopt.loop) == (turn.phase, turn.loop)` → `deps.adopt`
     itself, unchanged (its `source_run` and `floor` kept, so the floor survives a chain of resumes). `deps.adopt` is
     **read, never consumed**: it is the same object after the call.
   - Otherwise `Adoption(turn.phase, turn.loop, run.run_id, attempts.next_attempt(run.folder / deps.subtask.card_id,
     turn.phase) - 1)`: the highest attempt the run's folder holds for the phase, counted as `next_attempt` counts
     (folders `<phase>.1`, `<phase>.2`, ... in a row; 0 when there is none). Nothing is created.
3. `saved_at = wall_clock.now()`: read exactly once per `save`. **`deps.clock` is never called** (the run's injected
   clock stamps phase rows only; a checkpoint that read it would shift every later phase-row stamp, `am` G10).
4. `journal.save_checkpoint(deps.subtask.card_id, CheckpointRecord(deps.workflow.name, deps.workflow.digest(),
   reason, dict(state), saved_at, floor))`. Its errors (`JournalBusy`, `EngineError`, anything else) propagate
   unchanged; nothing is retried.

`state` is read only through `floor_turn` (so for `done`/`escalated` only to copy it). Nothing else in `deps` is changed.

##### 4.6 `RunDeps.checkpoints` (`domain/run_state.py`)

A new field, last, `checkpoints: Any = None`, with the attribute docstring: "The run's checkpoint writer: an object with
`save(deps, state, reason)`, the run's `CheckpointService`; `None` writes no checkpoint." Typed `Any` because `domain/`
may not name an application service (as `workflow` and `store` already are). The class docstring's list of what the
compiled tools read gains "checkpoint writer". `RunDeps.store` is not used by this card and stays as it is.

##### 4.7 The hooks (`adapters/checkpoint_hooks.py`)

Module-level functions, on purpose: `pygents`' `HookRegistry` is process-wide and keyed on the function's name, so a
closure from a factory would collide in it. The module docstring says so (contract only: "registered on import; fire
for every agent tagged `subtask`; find their run through `current_run`; do nothing when none is set").

```python
def save(agent: Any, reason: CheckpointReason) -> None

@hook(AgentHook.BEFORE_TURN, tags={"subtask"})
async def before_turn(agent: Any) -> None

@hook(AgentHook.ON_PAUSE, tags={"subtask"})
async def on_pause(agent: Any) -> None
```

- `save(agent, reason)`: `deps = current_run.get(None)`. When `deps` is `None` or `deps.checkpoints` is `None`:
  returns, and **`agent` is not read** (no `to_dict()` call). Otherwise
  `deps.checkpoints.save(deps, agent.to_dict(), reason)`; errors propagate. This is the entry the engine (03.4.6.7)
  uses for the `done` and `escalated` rows.
- `before_turn(agent)`: `save(agent, "turn")`. It fires before every turn of an agent tagged `subtask`, before the turn
  runs, so the saved state's next turn is the turn about to run.
- `on_pause(agent)`: `deps = current_run.get(None)`; `None` → returns (nothing read, nothing raised). Otherwise:
  `head = NextTurn.of(agent.to_dict())`; `save(agent, "parked")`; raise `Parked(head.phase)`. `ON_PAUSE` fires at the
  top of `pygents`' loop only while a turn is still to run, so `head` is never `None` there; if it is (a caller firing
  the hook by hand on an empty agent), `Parked` is not raised and an `EngineError("paused with no turn to run")` is
  raised after the save. The raise is what ends `agent.run()`: pausing alone would leave it waiting for a resume.
  With `deps` set and `deps.checkpoints` `None`, nothing is saved and `Parked` is still raised.
- The hooks' own errors (a `JournalBusy` from the save, say) propagate out of `agent.run()`; the engine decides what
  they mean (03.4.6.7).

##### 4.8 `RunstoreJournal.save_checkpoint` (`adapters/runstore_journal.py`)

The private `_Runstore` Protocol gains `save_checkpoint(self, cmd: SaveCheckpoint) -> SaveCheckpointResult`.
`RunstoreJournal` gains:

```python
def save_checkpoint(self, card_id: str, checkpoint: CheckpointRecord) -> None
```

It sends `SaveCheckpoint(card_id, CheckpointEntry(checkpoint.workflow, checkpoint.digest, checkpoint.reason,
checkpoint.agent, checkpoint.saved_at, floor))`, `floor` being `None` or `FloorEntry(f.phase, f.loop, f.source_run,
f.floor)` of `checkpoint.floor`. The result is settled as the other two writes are (the existing `_settle`):
`Recorded` → returns; `RecordRefused("StoreBusyError", m)` → `JournalBusy(m)`; any other `RecordRefused(k, m)` →
`EngineError(f"the run journal refused the write: {k}: {m}")`. The class docstring becomes "`StepJournal` and
`CheckpointJournal` over the run store: ...".

#### 5. Behaviour: `runstore` gains saving a checkpoint

Mirrors `RecordPhase` (03.4.6.4 §5.1, commit `b8b5855`).

- **Published values** (`runstore/domain/published.py`, re-exported by `contract/__init__.py`):
  - `FloorEntry(phase: str, loop: int, source_run: str, floor: int)`, frozen: the agent-phase turn a checkpoint names
    and the run and attempt count its floor came from. Same field names, order and types as `TurnFloor`.
  - `CheckpointEntry(workflow: str, digest: str, reason: str, agent: dict, saved_at: datetime,
    floor: FloorEntry | None)`, frozen: one checkpoint as written; `reason` is `turn`, `parked`, `done` or
    `escalated`.
- **Command** (`contract/commands.py`): `SaveCheckpoint(card_id: str, checkpoint: CheckpointEntry)`, frozen. Docstring:
  save `checkpoint` as the next checkpoint of `card_id` in the run this process holds.
- **Result** (`contract/results.py`): `SaveCheckpointResult = Recorded | RecordRefused` (reusing both).
- **Port** `RunJournal` gains `save_checkpoint(self, card_id: str, checkpoint: CheckpointEntry) -> None`, raising
  `StoreBusyError` / `NoRunOpenError` as the other two; anything else propagates.
- **Service** `JournalService.save_checkpoint(cmd: SaveCheckpoint) -> None`: `journal.save_checkpoint(cmd.card_id,
  cmd.checkpoint)`; errors propagate.
- **Controller** `RunstoreController.save_checkpoint(cmd) -> SaveCheckpointResult`: `Recorded()` after the write;
  `RecordRefused(type(e).__name__, str(e))` for `StoreBusyError` and `NoRunOpenError`, caught explicitly; any other
  exception propagates (the store's `TypeError` for an agent JSON cannot encode, its `sqlite3.IntegrityError` for an
  unknown reason or a negative floor, `LeaseLostError`).
- **`StoreRunJournal.save_checkpoint`**: `store.save_checkpoint(card_id, workflow=..., digest=..., reason=...,
  agent=..., saved_at=..., floor=None or TurnFloor(f.phase, f.loop, f.source_run, f.floor))`; the returned
  `Checkpoint` is dropped; the store's errors propagate unchanged. (`TurnFloor` is runstore's own domain value, which
  its adapter may import.)
- **`ClosedRunJournal.save_checkpoint`**: raises `NoRunOpenError()`; nothing is written.

#### 6. Tests

Names are suggestions; the meaning is fixed. No test asserts on the wall clock, sleeps, reaches a private name,
skips or `xfail`s; nothing waits on a deadline. Shared data from `am` `test_checkpoint.py:30-34`:
`RUN_ID = "run-2026-09-26-02"`, `STORY_ID = "a6c7bff3"`, `CARD_ID = "921ed349"`,
`FIXED = datetime(2026, 9, 26, tzinfo=UTC)`; a subtask value satisfying `SubtaskFacts` with `card_id=CARD_ID`,
`branch=f"m6/task-checkpoint-every-turn-{CARD_ID}"`, `base_branch="m6/story-base"`, `worktree_path=Path("/w")`;
`RUN_FOLDER = Path("/d/unlit/runs") / RUN_ID`; the floor workflow `Workflow("floors", (AgentPhase("explore",
"explorer", (), None), Step("commit", commit)))` (build `AgentPhase`/`Step` as `domain/phases.py` requires); a turn as a
saved state holds it: `turn(phase, loop=0) = {"kwargs": {"phase": phase, "loop": loop}}`.

##### 6.1 `tests/modules/workflow/domain/test_errors.py` (unit, edit)

- `test_parked_names_the_phase_it_stopped_before` (`am`:71): `Parked("b")` is an `Exception`, `.before_phase == "b"`,
  `str == "stopped before b"`.

##### 6.2 `tests/modules/workflow/domain/test_checkpoint.py` (unit)

- `test_next_turn_of_a_state` table: current turn set → it (even with a queue); no current turn → queue head; neither
  → `None`; keys missing → `None`; `current_turn: None` with a queue → the queue head.
- `test_a_turn_without_its_phase_is_a_key_error`.
- `test_a_checkpoint_record_is_frozen` (assigning a field raises `FrozenInstanceError`).

##### 6.3 `tests/modules/workflow/application/logic/test_checkpoint_floor.py` (unit)

One table test `test_floor_turn` over `(state, reason) → expected`, with the floor workflow:

| id | state | reason | expected |
|---|---|---|---|
| an agent turn in flight | current `explore`/0 | `turn` | `NextTurn("explore", 0)` |
| a parked queue head | queue (`explore`/1, `commit`/1) | `parked` | `NextTurn("explore", 1)` |
| the turn in flight wins over the queue head | current `commit`, queue `explore` | `turn` | `None` |
| a step head | queue `commit` | `parked` | `None` |
| an unknown phase | current `gone` | `turn` | `None` |
| no next turn, turn | `{current_turn: None, queue: []}` | `turn` | `None` |
| no next turn, parked | same | `parked` | `None` |
| an after-run row, done | current `explore` | `done` | `None` |
| an after-run row, escalated | current `explore` | `escalated` | `None` |

Plus `test_an_after_run_row_never_reads_the_state` (a `Mapping` whose `__getitem__`/`get` raise `AssertionError`,
reason `done` → `None`).

##### 6.4 `tests/modules/workflow/application/services/test_checkpoint_service.py` (integration)

Built with `journal = Mock(spec=CheckpointJournal)` (fire-only port), `AttemptService(FakeDispatchFiles(folders=...))`
seeded with attempt folders `RUN_FOLDER / CARD_ID / "explore.N"`, `wall = FakeClock(FIXED)`, and
`RunPlace(RUN_ID, RUN_FOLDER)` unless a test says `run=None`; `deps = RunDeps(workflow=<floor workflow>, store=None,
story_id=STORY_ID, subtask=<subtask>, agent_runner=None, clock=<a callable counting its calls>, adopt=...)`. A helper
returns the one `CheckpointRecord` handed to the journal and asserts the card id was `CARD_ID`.

Proving `am` rows (§8 names each):

- `test_an_agent_turn_records_the_highest_attempt_on_disk` (453): folders `explore.1`, `explore.2`; `turn`, current
  `explore`/0 → floor `Adoption("explore", 0, RUN_ID, 2)`.
- `test_an_agent_turn_with_no_attempts_records_floor_zero` (461) → `Adoption("explore", 0, RUN_ID, 0)`.
- `test_a_gap_stops_the_attempt_count` (added): folders `explore.1`, `explore.3` → floor 1.
- `test_a_parked_row_records_the_floor_of_its_queue_head` (467): folder `explore.1`; `parked`, queue `explore`/1,
  `commit`/1 → `Adoption("explore", 1, RUN_ID, 1)`.
- `test_no_floor_for_a_turn_the_rule_refuses` (475, 481, 487, 494×2): parametrized over the five states/reasons of
  §6.3 that give `None` (in-flight step, step head, unknown phase, no next turn × 2) → record's `floor is None`, and the
  record is still written with that reason.
- `test_after_run_rows_record_no_floor` (501×2): folders `explore.1-2`; `done` and `escalated` with current
  `explore` → `reason` as given, `floor None`.
- `test_a_walk_without_a_run_records_no_floor` (520): `run=None` → exactly one record written, `floor None`.
- `test_a_matching_adoption_is_carried_unchanged` (529): folders `explore.1-2`; `adopt = Adoption("explore", 1,
  "run-earlier", 7)`; `turn`, current `explore`/1 → floor `Adoption("explore", 1, "run-earlier", 7)`; afterwards
  `deps.adopt is` the same object (read, never consumed).
- `test_a_non_matching_adoption_is_recomputed` (547×2): adoption `("explore", 0, ...)` and `("commit", 1, ...)`;
  current `explore`/1 → `Adoption("explore", 1, RUN_ID, 2)`; `deps.adopt` unchanged.
- `test_a_checkpoint_is_stamped_by_the_wall_clock_never_the_run_clock` (reshapes 282): one `turn` save →
  `saved_at == FIXED`, `wall.reads == 1`, the run clock called 0 times.
- `test_the_record_carries_the_workflow_and_the_state` (added): `workflow == "floors"`, `digest == <floor
  workflow>.digest()`, `agent` equal to the state handed in, `reason` as given.
- `test_a_busy_journal_propagates` (added): `journal.save_checkpoint.side_effect = JournalBusy("busy")` → the same
  object raised.

##### 6.5 `tests/modules/workflow/adapters/test_checkpoint_hooks.py` (unit: real `pygents`, a stub writer)

The writer is a small local stub class with `save(deps, state, reason)` appending `(reason, NextTurn.of(state),
list(ran))` (`ran` the list the tools append to, copied at save time), set as `RunDeps.checkpoints`. No `tests/fakes/`
import (unit tier). `current_run` is set with `token = current_run.set(deps)` inside the coroutine driven by
`asyncio.run` and reset in `finally`. Tools are made with `pygents.tool` over module-level async functions with names
unique to this file (the `ToolRegistry` is process-wide), taking `phase: str, loop: int`; turns are
`Turn(<tool>, kwargs={"phase": p, "loop": 0})`; agents are `Agent(<name>, "t", [<tools>], tags=["subtask"])`.

- `test_hook_without_a_run_does_nothing` (79): no `current_run`; one turn runs; `ran == [<it>]`; no exception.
- `test_save_without_a_run_does_nothing` (97): `save(<object whose to_dict raises AssertionError>, "turn")` with no
  run, and again with `deps` set but `checkpoints=None`: returns, `to_dict` never called.
- `test_save_hands_the_writer_the_agents_state` (added): with a run, `save(agent, "done")` → the stub got
  `(deps, agent.to_dict(), "done")` (the same `deps` object).
- `test_every_turn_is_saved_before_it_runs` (reshapes the hook part of 123): three turns `a`, `b`, `c` → the stub
  holds `[("turn", a, []), ("turn", b, [a]), ("turn", c, [a, b])]` (each saved state's next turn is the one about to
  run, and it has not run yet).
- `test_a_pause_saves_parked_and_raises_parked_before_the_next_turn` (reshapes the hook part of 233): tool `b` calls
  `agent.pause()`; running the agent raises `Parked` with `before_phase == "c"`; `ran == [a, b]`; the stub holds
  `[("turn", a), ("turn", b), ("parked", c)]` (one `parked`, written by `on_pause`, after `b`).
- `test_a_pause_with_no_writer_still_parks` (added): `checkpoints=None`, paused before the first turn → `Parked("a")`,
  nothing ran.
- `test_on_pause_without_a_run_does_nothing` (added): no `current_run`; `asyncio.run(on_pause(<object whose to_dict
  raises AssertionError>))` returns `None` (a `pygents` `Hook` is directly awaitable).
- `test_a_restored_turn_in_flight_is_the_one_parked_before` (added; the §7.2 deviation): build an agent with turns
  `a`, `b`; `state = agent.to_dict()`; move the queue head into `state["current_turn"]`; `Agent.from_dict(state)`,
  `pause()` it, run under a run → `Parked("a")` and the `parked` state's next turn is `a`.
- `test_a_hook_error_propagates_out_of_the_run` (added): the stub raises `JournalBusy` on its first save → running the
  agent raises it; no tool ran.

No test here waits on a clock: the pause is triggered synchronously from inside a tool, and `Parked` ends the run.

##### 6.6 `tests/modules/workflow/adapters/test_runstore_journal.py` (unit, edit)

Following the file's existing stub of `_Runstore`'s methods:

- `test_a_checkpoint_is_sent_as_a_save_checkpoint_command`: parametrized floor `None` / `Adoption("explore", 1,
  RUN_ID, 2)` → the stub received `SaveCheckpoint(CARD_ID, CheckpointEntry(..., FloorEntry("explore", 1, RUN_ID, 2) or
  None))`.
- `test_a_refused_checkpoint_raises`: `RecordRefused("StoreBusyError", "m")` → `JournalBusy("m")`;
  `RecordRefused("NoRunOpenError", "m")` → `EngineError` with text `"the run journal refused the write: NoRunOpenError:
  m"`.
- `test_an_adoption_has_the_floor_entrys_fields` (closes `test_state.md` Finding 1, workflow side):
  `[(f.name, f.type) for f in fields(Adoption)] == [(f.name, f.type) for f in fields(FloorEntry)]`.

##### 6.7 `runstore` tests

- `tests/modules/runstore/application/test_save_checkpoint.py` (integration, the shape of `test_record_phase.py`):
  `test_save_checkpoint_result` table (`recorded`, `refused busy`, `refused no run`, each asserting the journal call
  `call(CARD_ID, ENTRY)`), and `test_a_type_error_from_the_journal_propagates`.
- `tests/modules/runstore/adapters/test_store_run_journal.py` (edit): `test_a_checkpoint_is_handed_to_the_store`
  parametrized floor `None` / a `FloorEntry` → `store.save_checkpoint` called with the keywords of §5 and `floor=None` /
  `TurnFloor(...)`; `test_a_floor_entry_has_the_turn_floors_fields` (closes `test_state.md` Finding 1, runstore side:
  the `(name, type)` lists of `FloorEntry` and `TurnFloor` are equal).
- `tests/modules/runstore/adapters/test_closed_run_journal.py` (edit): a third row `a checkpoint` in
  `test_the_closed_journal_refuses_every_write`.
- `tests/modules/runstore/application/helpers.py` needs no change (the journal is already a `Mock(spec=RunJournal)`
  default); if it does, it only gains, never loosens.

##### 6.8 `tests/modules/workflow/domain/test_run_state.py` (unit, edit)

`test_run_deps_start_with_no_adoption` also asserts `first.checkpoints is None` (a strengthening; nothing loosened).

#### 7. Deviations (`docs/project/engine-deviations.md`, one section each, in the file's style, with the commit)

1. **Checkpoints are saved through `runstore`'s contract.** `am`: `save` calls `deps.store.save_checkpoint` on the
   run's store object. `unlit`: `CheckpointService` writes through `CheckpointJournal`, whose adapter sends
   `runstore`'s `SaveCheckpoint`; a refusal is `JournalBusy` or `EngineError`; a process with no run refuses
   (`NoRunOpenError`). Differs from `am` `runtime/checkpoint.py:52-60`. Milestone 5: the rows written are the same.
2. **`Parked` names the turn in flight when there is one.** `am`'s `on_pause` reads `queue[0]` only; an agent restored
   with a turn in flight (`Agent.from_dict` keeps `current_turn`) and paused before it runs is parked "before" the
   wrong phase, or raises `IndexError` when its queue is empty. `unlit` names the next turn by the same rule as the
   floor (`NextTurn.of`). Pin: `test_a_restored_turn_in_flight_is_the_one_parked_before`. Milestone 5: the replay need
   expect nothing: no recording under `tests/scenario/recordings/` holds a `"parked"` row (checked with
   `grep -rl '"parked"' tests/scenario/recordings`, which finds no file).
3. **The checkpoint's wall clock is injected.** `am` reads `walk._utcnow()`; `unlit` injects a second `Clock` into
   `CheckpointService` (`wall_clock`), separate from the run's `clock`, so tests can pin it without the wall clock.
   Same stamp in production (`unlit.infra.clock.SystemClock`, composed by 03.4.6.7). Milestone 5: nothing to expect.
4. **The hooks reach the run's writer through `RunDeps.checkpoints`.** `am`'s hooks read `deps.store`, `deps.workflow`
   and `paths` directly; `unlit`'s hooks hand the state to `deps.checkpoints`, and a run with no writer saves nothing
   but still parks. Milestone 5: nothing to expect.

The attempt count uses folders only (the existing section "`next_attempt` counts attempt folders only" covers it; add
one line there naming the checkpoint floor as a second user).

#### 8. The test map `docs/project/engine-test-map/test_checkpoint.md` (new)

`Source:` `am` at `74cc2a0`, `tests/runtime/test_checkpoint.py`, which tests `src/agent_manager/runtime/checkpoint.py`.
Card `3a6bd80f`. (Not to be confused with `test_checkpoints.md`, the store's.)

`## Where each class went`: `Parked` → `domain/errors.py`; `save` → `adapters/checkpoint_hooks.py::save` with
`CheckpointService.save`; `_floor` → `application/logic/checkpoint_floor.py::floor_turn` and `CheckpointService.save`;
`before_turn`, `on_pause` → `adapters/checkpoint_hooks.py`; `Store.save_checkpoint` → `runstore`'s `SaveCheckpoint`.

`## Tests`, one row per `am` test function (22):

| `am` test | verdict |
|---|---|
| `test_parked_names_the_phase_it_stopped_before:71` | moved |
| `test_hook_without_a_run_does_nothing:79` | moved |
| `test_save_without_a_run_does_nothing:97` | reshaped (also with a run and no writer) |
| `test_every_turn_is_checkpointed_before_it_runs:123` | `left` with "card 03.4.6.7 (`e12a99f9`)", naming `test_every_turn_is_saved_before_it_runs` as the part proved; the `done` row and the summary are the engine's |
| `test_an_escalation_writes_an_escalated_row:150` | `left`, card 03.4.6.7 |
| `test_an_error_outside_a_phase_writes_an_escalated_row:201` | `left`, card 03.4.6.7 (`test_a_hook_error_propagates_out_of_the_run` proves the hook half) |
| `test_before_turn_saves_every_turn_and_only_on_pause_parks:233` | `left`, card 03.4.6.8 (`6215a331`), naming `test_a_pause_saves_parked_and_raises_parked_before_the_next_turn` as the part proved; the `stopped` summary is the engine loop's |
| `test_a_checkpoint_never_reads_the_injected_clock:282` | reshaped: `test_a_checkpoint_is_stamped_by_the_wall_clock_never_the_run_clock` (the six phase-row reads are 03.4.6.4's, already pinned) |
| `test_an_engine_error_writes_no_after_run_row:307` | `left`, card 03.4.6.7 |
| `test_the_turn_checkpoint_records_the_runners_derived_timeout:359` | `left`, card 03.4.6.7 |
| `test_a_runner_without_timeout_for_keeps_the_declared_timeout:381` | `left`, card 03.4.6.7 |
| `453`, `461`, `467`, `501`, `520`, `529`, `547` | moved or reshaped to the §6.4 tests named there |
| `475`, `481`, `487`, `494` | reshaped: rows of `test_floor_turn` and `test_no_floor_for_a_turn_the_rule_refuses` |

A `left` row that names an `unlit` test proves it in part and counts as `Left` (README rule). `## Added` lists the
`added` tests of §6. `## Findings`, each ending with its closing (the meta-test checks it):

1. The after-run rows (`done`, `escalated`), the escalation of a hook error, an engine error leaving the `turn` row
   newest, and the derived turn timeouts in saved turns are not proved: no engine yet. Closed by card 03.4.6.7
   (`e12a99f9`).
2. A stop turning into a `stopped` summary with `before_phase` from `Parked`. Closed by card 03.4.6.8 (`6215a331`).
3. Nothing outside tests sets `RunDeps.checkpoints` or composes `CheckpointService` with `RunstoreJournal` and
   `SystemClock`. Closed by card 03.4.6.7 (`e12a99f9`).
4. `StoreRunJournal.save_checkpoint` is tested against a `Mock(spec=DbRunStore)`; no test saves a checkpoint end to end
   through the controller into a real run database, since no process holds a run yet. Milestone 5.

Also: `test_state.md` Finding 1 is rewritten to say it is closed by card `3a6bd80f` and names the two field-equality
tests of §6.6 and §6.7 (and still ends with its closing); `test_checkpoints.md` Finding 1 gains that the store's
checkpoint write is now reached through `RunJournal.save_checkpoint` (`StoreRunJournal`) over
`DbRunStore.save_checkpoint` (keep its closing). `test_cancellation.md` Finding 2 is left as it is (it is about the
engine's agents, 03.4.6.8).

#### 9. Error paths, summed up

| Where | Condition | Outcome |
|---|---|---|
| `save` hook | no `current_run`, or no writer | returns; agent not read |
| `on_pause` | no `current_run` | returns; nothing raised |
| `on_pause` | run set | `parked` saved (if a writer), then `Parked(<next turn's phase>)` |
| `on_pause` | run set, no next turn | `EngineError("paused with no turn to run")` after the save |
| `NextTurn.of` | a turn without `kwargs.phase`/`kwargs.loop` | `KeyError` propagates |
| `CheckpointService.save` | journal busy | `JournalBusy` propagates; nothing written |
| `RunstoreJournal.save_checkpoint` | `RecordRefused` of another kind | `EngineError("the run journal refused the write: <k>: <m>")` |
| `RunstoreController.save_checkpoint` | `StoreBusyError` / `NoRunOpenError` | `RecordRefused(kind, message)` |
| `RunstoreController.save_checkpoint` | anything else (`TypeError`, `IntegrityError`, `LeaseLostError`) | propagates |

#### 10. Gates

`uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`, all green. The three meta-tests (map rows name
real tests, findings name their closing, no wall clock) run inside the first.

---

## File Structure

| File | Responsibility | Task |
|---|---|---|
| `unlit/modules/runstore/domain/published.py` (edit) | `FloorEntry`, `CheckpointEntry` | 1 |
| `unlit/modules/runstore/contract/commands.py`, `results.py`, `__init__.py` (edit) | `SaveCheckpoint`, `SaveCheckpointResult`, re-exports | 1 |
| `unlit/modules/runstore/application/ports/run_journal.py` (edit) | `RunJournal.save_checkpoint` | 1 |
| `unlit/modules/runstore/application/services/journal_service.py` (edit) | `JournalService.save_checkpoint` | 1 |
| `unlit/modules/runstore/application/controller.py` (edit) | `RunstoreController.save_checkpoint` | 1 |
| `unlit/modules/runstore/adapters/store_run_journal.py` (edit) | `StoreRunJournal.save_checkpoint` | 1 |
| `unlit/modules/runstore/adapters/closed_run_journal.py` (edit) | `ClosedRunJournal.save_checkpoint` | 1 |
| `unlit/modules/workflow/domain/errors.py` (edit) | `Parked` | 2 |
| `unlit/modules/workflow/domain/checkpoint.py` (new) | `CheckpointReason`, `NextTurn`, `CheckpointRecord` | 2 |
| `unlit/modules/workflow/domain/run_state.py` (edit) | `RunDeps.checkpoints` | 2 |
| `unlit/modules/workflow/application/logic/checkpoint_floor.py` (new) | `floor_turn` | 3 |
| `unlit/modules/workflow/application/ports/checkpoint_journal.py` (new) | `CheckpointJournal` | 4 |
| `unlit/modules/workflow/application/services/checkpoint_service.py` (new) | `CheckpointService` | 4 |
| `unlit/modules/workflow/adapters/runstore_journal.py` (edit) | `RunstoreJournal.save_checkpoint` | 5 |
| `unlit/modules/workflow/adapters/checkpoint_hooks.py` (new) | `CheckpointHooks`: `save`, `before_turn`, `on_pause` | 6 |
| `docs/project/engine-test-map/test_checkpoint.md` (new), `test_state.md`, `test_checkpoints.md`, `docs/project/engine-deviations.md` (edit) | the map, findings, deviations | 7 |

Tests: one test file per row above as the spec's §3 table names them.

`bootstrap/app.py` needs no edit (it already wires `JournalService(ClosedRunJournal())`).

---

### Task 1: `runstore` saves a checkpoint through its contract

**Files:**
- Modify: `unlit/modules/runstore/domain/published.py`
- Modify: `unlit/modules/runstore/contract/commands.py`
- Modify: `unlit/modules/runstore/contract/results.py`
- Modify: `unlit/modules/runstore/contract/__init__.py`
- Modify: `unlit/modules/runstore/application/ports/run_journal.py`
- Modify: `unlit/modules/runstore/application/services/journal_service.py`
- Modify: `unlit/modules/runstore/application/controller.py:11-63` (imports), `:170-188` (methods)
- Modify: `unlit/modules/runstore/adapters/store_run_journal.py`
- Modify: `unlit/modules/runstore/adapters/closed_run_journal.py`
- Create test: `tests/modules/runstore/application/test_save_checkpoint.py`
- Modify test: `tests/modules/runstore/adapters/test_store_run_journal.py`
- Modify test: `tests/modules/runstore/adapters/test_closed_run_journal.py`

**Interfaces:**
- Consumes: `TurnFloor` (`unlit/modules/runstore/domain/checkpoint_row.py`: `phase: str, loop: int, source_run: str, floor: int`); `DbRunStore.save_checkpoint(card_id, *, workflow, digest, reason, agent, saved_at, floor=None) -> Checkpoint`; `Recorded`, `RecordRefused` (`contract/results.py`); `StoreBusyError`, `NoRunOpenError` (`runstore/domain/errors.py`).
- Produces (all importable from `unlit.modules.runstore.contract`):
  - `FloorEntry(phase: str, loop: int, source_run: str, floor: int)`, frozen.
  - `CheckpointEntry(workflow: str, digest: str, reason: str, agent: dict, saved_at: datetime, floor: FloorEntry | None)`, frozen.
  - `SaveCheckpoint(card_id: str, checkpoint: CheckpointEntry)`, frozen.
  - `SaveCheckpointResult = Recorded | RecordRefused`.
  - `RunstoreController.save_checkpoint(cmd: SaveCheckpoint) -> SaveCheckpointResult`.

- [ ] **Step 1: Write the failing controller test**

Create `tests/modules/runstore/application/test_save_checkpoint.py`:

```python
"""Use case: save one checkpoint of a subtask of the run this process holds."""
from datetime import UTC, datetime
from unittest.mock import Mock, call

import pytest

from tests.modules.runstore.application.helpers import controller
from unlit.modules.runstore.application.ports.run_journal import RunJournal
from unlit.modules.runstore.contract import CheckpointEntry, FloorEntry, Recorded, RecordRefused, SaveCheckpoint
from unlit.modules.runstore.domain.errors import NoRunOpenError, StoreBusyError

CARD_ID = "921ed349"
AT = datetime(2026, 9, 26, tzinfo=UTC)
ENTRY = CheckpointEntry(
    "floors", "d1", "turn", {"name": "subtask-921ed349"}, AT, FloorEntry("explore", 0, "run-2026-09-26-02", 2)
)
BUSY = StoreBusyError("save_checkpoint", 5, 10.0)
NO_RUN = "this process holds no run to record into: a run's records are written by the process that runs it"


@pytest.mark.parametrize("given, when, then", [
    pytest.param(None, SaveCheckpoint(CARD_ID, ENTRY), Recorded(), id="recorded"),
    pytest.param(BUSY, SaveCheckpoint(CARD_ID, ENTRY), RecordRefused("StoreBusyError", str(BUSY)), id="refused busy"),
    pytest.param(
        NoRunOpenError(), SaveCheckpoint(CARD_ID, ENTRY), RecordRefused("NoRunOpenError", NO_RUN), id="refused no run",
    ),
])
def test_save_checkpoint_result(given, when, then):
    journal = Mock(spec=RunJournal)
    journal.save_checkpoint.side_effect = given
    result = controller(journal=journal).save_checkpoint(when)
    assert (result, journal.save_checkpoint.call_args_list) == (then, [call(CARD_ID, ENTRY)])


def test_a_type_error_from_the_journal_propagates():
    journal = Mock(spec=RunJournal)
    journal.save_checkpoint.side_effect = TypeError("Object of type set is not JSON serializable")
    with pytest.raises(TypeError, match="not JSON serializable"):
        controller(journal=journal).save_checkpoint(SaveCheckpoint(CARD_ID, ENTRY))
```

- [ ] **Step 2: Write the failing adapter tests**

In `tests/modules/runstore/adapters/test_store_run_journal.py`:

Replace the imports block with:

```python
from dataclasses import fields
from datetime import UTC, datetime, timedelta
from pathlib import Path
from unittest.mock import Mock, call

import pytest
from pydantic import ValidationError

from unlit.modules.runs.contract import PhaseRun, SubtaskRun
from unlit.modules.runstore.adapters.db_run_store import DbRunStore
from unlit.modules.runstore.adapters.store_run_journal import StoreRunJournal
from unlit.modules.runstore.domain.checkpoint_row import TurnFloor
from unlit.modules.runstore.domain.errors import StoreBusyError
from unlit.modules.runstore.domain.published import CheckpointEntry, FloorEntry, PhaseEntry, SubtaskEntry
```

Below `BRANCH = ...` add:

```python
AGENT = {"name": "subtask-921ed349", "queue": []}
CHECKPOINT = CheckpointEntry("floors", "d1", "parked", AGENT, AT, None)
```

After `test_a_subtask_is_handed_to_the_store_as_its_record` add:

```python
@pytest.mark.parametrize("floor, turn_floor", [
    pytest.param(None, None, id="no floor"),
    pytest.param(
        FloorEntry("explore", 1, "run-2026-09-26-02", 2), TurnFloor("explore", 1, "run-2026-09-26-02", 2), id="a floor",
    ),
])
def test_a_checkpoint_is_handed_to_the_store(floor, turn_floor):
    store = Mock(spec=DbRunStore)
    StoreRunJournal(store).save_checkpoint("921ed349", CheckpointEntry("floors", "d1", "parked", AGENT, AT, floor))
    assert store.save_checkpoint.call_args_list == [call(
        "921ed349", workflow="floors", digest="d1", reason="parked", agent=AGENT, saved_at=AT, floor=turn_floor,
    )]


def test_a_floor_entry_has_the_turn_floors_fields():
    assert [(f.name, f.type) for f in fields(FloorEntry)] == [(f.name, f.type) for f in fields(TurnFloor)]
```

In `test_a_busy_store_error_propagates_as_the_same_object`'s parametrize list, add a third row after the `a subtask` row:

```python
    pytest.param("save_checkpoint", lambda journal: journal.save_checkpoint("921ed349", CHECKPOINT), id="a checkpoint"),
```

In `tests/modules/runstore/adapters/test_closed_run_journal.py`, replace the imports and constants with:

```python
from datetime import UTC, datetime

import pytest

from unlit.modules.runstore.adapters.closed_run_journal import ClosedRunJournal
from unlit.modules.runstore.domain.errors import NoRunOpenError
from unlit.modules.runstore.domain.published import CheckpointEntry, PhaseEntry, SubtaskEntry

NO_RUN = "this process holds no run to record into: a run's records are written by the process that runs it"
PHASE = PhaseEntry("verify", "deterministic", "started", datetime(2026, 9, 30, tzinfo=UTC), None, None)
SUBTASK = SubtaskEntry("4957ac74", "m13/task-add-gateverdict-and-the-4957ac74", "m13/story-base", "done", None)
CHECKPOINT = CheckpointEntry("floors", "d1", "turn", {"name": "a"}, datetime(2026, 9, 26, tzinfo=UTC), None)
```

and add a third row to the parametrize list of `test_the_closed_journal_refuses_every_write`:

```python
    pytest.param(lambda journal: journal.save_checkpoint("921ed349", CHECKPOINT), id="a checkpoint"),
```

- [ ] **Step 3: Run the tests to verify they fail**

Run: `uv run pytest -q tests/modules/runstore/application/test_save_checkpoint.py tests/modules/runstore/adapters/test_store_run_journal.py tests/modules/runstore/adapters/test_closed_run_journal.py`
Expected: collection errors, `ImportError: cannot import name 'CheckpointEntry'`.

- [ ] **Step 4: Add the published values**

Append to `unlit/modules/runstore/domain/published.py`:

```python


@dataclass(frozen=True)
class FloorEntry:
    """The agent-phase turn a checkpoint names, `phase` on loop `loop`, and the run `source_run` and attempt count
    `floor` its floor came from."""

    phase: str
    loop: int
    source_run: str
    floor: int


@dataclass(frozen=True)
class CheckpointEntry:
    """One checkpoint of a subtask's agent as written: the workflow's name and digest, `reason` (`turn`, `parked`,
    `done` or `escalated`), the agent's state, when it was saved, and its floor, `None` when it names none."""

    workflow: str
    digest: str
    reason: str
    agent: dict
    saved_at: datetime
    floor: FloorEntry | None
```

- [ ] **Step 5: Add the command, the result and the re-exports**

In `unlit/modules/runstore/contract/commands.py`, change the published import to:

```python
from unlit.modules.runstore.domain.published import CheckpointEntry, PhaseEntry, SubtaskEntry
```

and append:

```python


@dataclass(frozen=True)
class SaveCheckpoint:
    """Save `checkpoint` as the next checkpoint of the card `card_id` in the run this process holds."""

    card_id: str
    checkpoint: CheckpointEntry
```

Append to `unlit/modules/runstore/contract/results.py`:

```python

SaveCheckpointResult = Recorded | RecordRefused
```

In `unlit/modules/runstore/contract/__init__.py`: add `SaveCheckpoint` to the `commands` import (alphabetical: after `RecordSubtask`), `SaveCheckpointResult` to the `results` import (after `RunsShown`), change the published import to `from unlit.modules.runstore.domain.published import CheckpointEntry, FloorEntry, PhaseEntry, SubtaskEntry`, and append to `__all__` after `"RecordSubtaskResult",`:

```python
    "FloorEntry",
    "CheckpointEntry",
    "SaveCheckpoint",
    "SaveCheckpointResult",
```

- [ ] **Step 6: Add the port method and the service method**

In `unlit/modules/runstore/application/ports/run_journal.py`, change the import to
`from unlit.modules.runstore.domain.published import CheckpointEntry, PhaseEntry, SubtaskEntry` and append to `RunJournal`:

```python

    def save_checkpoint(self, card_id: str, checkpoint: CheckpointEntry) -> None:
        """Write `checkpoint` as the next checkpoint of the card `card_id`, with its floor when it has one.
        `StoreBusyError` when the store gave up after its retries, `NoRunOpenError` when there is no run to record into;
        anything else propagates."""
        ...
```

In `unlit/modules/runstore/application/services/journal_service.py`, change the contract import to
`from unlit.modules.runstore.contract import RecordPhase, RecordSubtask, SaveCheckpoint` and append to `JournalService`:

```python

    def save_checkpoint(self, cmd: SaveCheckpoint) -> None:
        """Write the command's checkpoint; the journal's errors propagate."""
        self._journal.save_checkpoint(cmd.card_id, cmd.checkpoint)
```

- [ ] **Step 7: Add the controller method**

In `unlit/modules/runstore/application/controller.py`, add `SaveCheckpoint` and `SaveCheckpointResult` to the `unlit.modules.runstore.contract` import (after `RunsShown`, keeping the list sorted), and after `record_subtask` (ends at line 188) add:

```python

    def save_checkpoint(self, cmd: SaveCheckpoint) -> SaveCheckpointResult:
        """`Recorded()` once the checkpoint is saved; `RecordRefused` with the error's class name and text when the
        store gave up after its retries (`StoreBusyError`) or this process holds no run (`NoRunOpenError`). Any other
        exception propagates."""
        try:
            self._journal.save_checkpoint(cmd)
        except (StoreBusyError, NoRunOpenError) as error:
            return RecordRefused(kind=type(error).__name__, message=str(error))
        return Recorded()
```

- [ ] **Step 8: Add the two adapter methods**

In `unlit/modules/runstore/adapters/store_run_journal.py`, replace the imports with:

```python
from unlit.modules.runs.contract import PhaseRun, SubtaskRun
from unlit.modules.runstore.adapters.db_run_store import DbRunStore
from unlit.modules.runstore.domain.checkpoint_row import TurnFloor
from unlit.modules.runstore.domain.published import CheckpointEntry, PhaseEntry, SubtaskEntry
```

and append to `StoreRunJournal`:

```python

    def save_checkpoint(self, card_id: str, checkpoint: CheckpointEntry) -> None:
        """Write `checkpoint` as the store's next checkpoint of `card_id`, its floor as the store's `TurnFloor`. The
        store's errors propagate unchanged."""
        floor = checkpoint.floor
        self._store.save_checkpoint(
            card_id,
            workflow=checkpoint.workflow,
            digest=checkpoint.digest,
            reason=checkpoint.reason,
            agent=checkpoint.agent,
            saved_at=checkpoint.saved_at,
            floor=None if floor is None else TurnFloor(floor.phase, floor.loop, floor.source_run, floor.floor),
        )
```

In `unlit/modules/runstore/adapters/closed_run_journal.py`, change the first import to
`from unlit.modules.runstore.contract import CheckpointEntry, PhaseEntry, SubtaskEntry` and append:

```python

    def save_checkpoint(self, card_id: str, checkpoint: CheckpointEntry) -> None:
        """Raises `NoRunOpenError`; nothing is written."""
        raise NoRunOpenError()
```

- [ ] **Step 9: Run the tests to verify they pass**

Run: `uv run pytest -q tests/modules/runstore/application/test_save_checkpoint.py tests/modules/runstore/adapters/test_store_run_journal.py tests/modules/runstore/adapters/test_closed_run_journal.py`
Expected: all PASS.

- [ ] **Step 10: Run the gates**

Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green. If `xarch` reports a finding, follow its `fix:` line (never loosen the profile).

- [ ] **Step 11: Commit**

```bash
git add unlit/modules/runstore tests/modules/runstore
git commit -m "feat(runstore): save a checkpoint: SaveCheckpoint, CheckpointEntry, FloorEntry, RunJournal.save_checkpoint"
```

---

### Task 2: `workflow` domain: `Parked`, `NextTurn`, `CheckpointRecord`, `RunDeps.checkpoints`

**Files:**
- Modify: `unlit/modules/workflow/domain/errors.py` (append `Parked`)
- Create: `unlit/modules/workflow/domain/checkpoint.py`
- Modify: `unlit/modules/workflow/domain/run_state.py`
- Modify test: `tests/modules/workflow/domain/test_errors.py`
- Create test: `tests/modules/workflow/domain/test_checkpoint.py`
- Modify test: `tests/modules/workflow/domain/test_run_state.py`

**Interfaces:**
- Consumes: `Adoption(phase: str, loop: int, source_run: str, floor: int)` (`domain/adoption.py`).
- Produces:
  - `Parked(before_phase: str)`, an `Exception` (not `RuntimeError`); `.before_phase`; `str == f"stopped before {before_phase}"`.
  - `CheckpointReason = Literal["turn", "parked", "done", "escalated"]`.
  - `NextTurn(phase: str, loop: int)`, frozen; `NextTurn.of(state: Mapping[str, Any]) -> NextTurn | None`.
  - `CheckpointRecord(workflow: str, digest: str, reason: CheckpointReason, agent: dict[str, Any], saved_at: datetime, floor: Adoption | None)`, frozen.
  - `RunDeps.checkpoints: Any = None` (last field): an object with `save(deps, state, reason)`.

- [ ] **Step 1: Write the failing tests**

In `tests/modules/workflow/domain/test_errors.py`, add `Parked,` to the import list (after `MergeInProgressError,`), and append:

```python


def test_parked_names_the_phase_it_stopped_before():
    parked = Parked("b")

    assert (isinstance(parked, Exception), isinstance(parked, RuntimeError)) == (True, False)
    assert (parked.before_phase, str(parked)) == ("b", "stopped before b")
```

Create `tests/modules/workflow/domain/test_checkpoint.py`:

```python
"""Unit: which turn a saved agent state runs next, and one checkpoint as written."""
import dataclasses
from datetime import UTC, datetime

import pytest

from unlit.modules.workflow.domain.adoption import Adoption
from unlit.modules.workflow.domain.checkpoint import CheckpointRecord, NextTurn


def turn(phase, loop=0):
    return {"kwargs": {"phase": phase, "loop": loop}}


@pytest.mark.parametrize("state, expected", [
    pytest.param({"current_turn": turn("b", 1), "queue": [turn("c")]}, NextTurn("b", 1),
                 id="the turn in flight, even with a queue"),
    pytest.param({"current_turn": None, "queue": [turn("c", 2), turn("d")]}, NextTurn("c", 2),
                 id="no turn in flight is the queue head"),
    pytest.param({"current_turn": None, "queue": []}, None, id="neither is none"),
    pytest.param({}, None, id="missing keys are empty"),
    pytest.param({"queue": [turn("c")]}, NextTurn("c", 0), id="a missing current turn is the queue head"),
])
def test_next_turn_of_a_state(state, expected):
    assert NextTurn.of(state) == expected


@pytest.mark.parametrize("state", [
    pytest.param({"current_turn": {"kwargs": {"loop": 0}}}, id="no phase"),
    pytest.param({"current_turn": None, "queue": [{"kwargs": {"phase": "a"}}]}, id="no loop"),
    pytest.param({"current_turn": {"tool_name": "a"}}, id="no kwargs"),
])
def test_a_turn_without_its_phase_is_a_key_error(state):
    with pytest.raises(KeyError):
        NextTurn.of(state)


def test_a_checkpoint_record_is_frozen():
    record = CheckpointRecord(
        "floors", "d1", "turn", {"name": "a"}, datetime(2026, 9, 26, tzinfo=UTC), Adoption("explore", 0, "r", 1)
    )

    with pytest.raises(dataclasses.FrozenInstanceError):
        record.reason = "parked"  # type: ignore[misc]
```

In `tests/modules/workflow/domain/test_run_state.py`, in `test_run_deps_start_with_no_adoption`, replace

```python
    assert (first.stop, first.running, first.compiled) == (None, None, None)
```

with

```python
    assert (first.stop, first.running, first.compiled, first.checkpoints) == (None, None, None, None)
```

- [ ] **Step 2: Run the tests to verify they fail**

Run: `uv run pytest -q tests/modules/workflow/domain/test_errors.py tests/modules/workflow/domain/test_checkpoint.py tests/modules/workflow/domain/test_run_state.py`
Expected: FAIL / collection errors: `cannot import name 'Parked'`, `No module named 'unlit.modules.workflow.domain.checkpoint'`, `'RunDeps' object has no attribute 'checkpoints'`.

- [ ] **Step 3: Add `Parked`**

Run `uv run xarch where unlit/modules/workflow/domain/checkpoint.py` (it must say `domain/`, tested by `tests/modules/workflow/domain/test_checkpoint.py`).

Append to `unlit/modules/workflow/domain/errors.py`:

```python


class Parked(Exception):
    """The run's stop parked the subtask before the phase `before_phase`; nothing of that phase ran. The text is
    `"stopped before <before_phase>"`."""

    def __init__(self, before_phase: str) -> None:
        self.before_phase = before_phase
        super().__init__(f"stopped before {before_phase}")
```

- [ ] **Step 4: Create `domain/checkpoint.py`**

```python
"""Which turn an agent's saved state runs next, and one checkpoint of a subtask's agent as written."""

from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime
from typing import Any, Literal, Self

from unlit.modules.workflow.domain.adoption import Adoption

CheckpointReason = Literal["turn", "parked", "done", "escalated"]
"""Why a checkpoint was written: before a turn, at a stop, or after the run, done or escalated."""


@dataclass(frozen=True)
class NextTurn:
    """The turn an agent's saved state runs next: its phase and its loop."""

    phase: str
    loop: int

    @classmethod
    def of(cls, state: Mapping[str, Any]) -> Self | None:
        """The next turn of `state`, an agent's state as `Agent.to_dict()` gives it: the turn in flight
        (`current_turn`) when set, else the head of `queue`, else `None`; a missing key counts as empty. A turn without
        `kwargs.phase` or `kwargs.loop` raises `KeyError`."""
        turn = state.get("current_turn") or next(iter(state.get("queue") or ()), None)
        if turn is None:
            return None
        return cls(turn["kwargs"]["phase"], turn["kwargs"]["loop"])


@dataclass(frozen=True)
class CheckpointRecord:
    """One checkpoint of a subtask's agent as written: the workflow's name and digest, why it was written, the agent's
    state, when it was saved, and `floor`, the agent-phase turn still to run with its attempt floor. `floor` is `None`
    on `done` and `escalated` rows, and on any row that names no agent-phase turn."""

    workflow: str
    digest: str
    reason: CheckpointReason
    agent: dict[str, Any]
    saved_at: datetime
    floor: Adoption | None
```

- [ ] **Step 5: Add `RunDeps.checkpoints`**

In `unlit/modules/workflow/domain/run_state.py`, change the class docstring's first line to:

```python
    """What the compiled tools of a running subtask read: its workflow, store, story, subtask, agent runner, clock and
    checkpoint writer.
```

(the rest of the docstring, the `warnings`/`skipped` sentence, stays), and add after the `compiled` field and its docstring:

```python
    checkpoints: Any = None
    """The run's checkpoint writer: an object with `save(deps, state, reason)`, the run's `CheckpointService`; `None`
    writes no checkpoint."""
```

- [ ] **Step 6: Run the tests to verify they pass**

Run: `uv run pytest -q tests/modules/workflow/domain/`
Expected: all PASS.

- [ ] **Step 7: Run the gates**

Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green.

- [ ] **Step 8: Commit**

```bash
git add unlit/modules/workflow/domain tests/modules/workflow/domain
git commit -m "feat(workflow): Parked, NextTurn, CheckpointRecord and RunDeps.checkpoints"
```

---

### Task 3: `floor_turn`, the turn a checkpoint carries a floor for

**Files:**
- Create: `unlit/modules/workflow/application/logic/checkpoint_floor.py`
- Create test: `tests/modules/workflow/application/logic/test_checkpoint_floor.py`

**Interfaces:**
- Consumes: `CheckpointReason`, `NextTurn` (Task 2); `Workflow`, `AgentPhase`, `Step` (`domain/phases.py`).
- Produces: `floor_turn(state: Mapping[str, Any], reason: CheckpointReason, workflow: Workflow) -> NextTurn | None`.

- [ ] **Step 1: Write the failing test**

Run `uv run xarch where unlit/modules/workflow/application/logic/checkpoint_floor.py` first. Then create `tests/modules/workflow/application/logic/test_checkpoint_floor.py`:

```python
"""Unit: which agent-phase turn a checkpoint carries a floor for."""
from collections.abc import Mapping

import pytest

from unlit.modules.workflow.application.logic.checkpoint_floor import floor_turn
from unlit.modules.workflow.domain.checkpoint import NextTurn
from unlit.modules.workflow.domain.phases import AgentPhase, Step, Workflow


def commit():
    return {}


FLOORS = Workflow("floors", (AgentPhase("explore", "explorer", (), None), Step("commit", commit)))


def turn(phase, loop=0):
    return {"kwargs": {"phase": phase, "loop": loop}}


def current(phase, loop=0):
    return {"current_turn": turn(phase, loop), "queue": []}


EMPTY = {"current_turn": None, "queue": []}


@pytest.mark.parametrize("state, reason, expected", [
    pytest.param(current("explore"), "turn", NextTurn("explore", 0), id="an agent turn in flight"),
    pytest.param({"current_turn": None, "queue": [turn("explore", 1), turn("commit", 1)]}, "parked",
                 NextTurn("explore", 1), id="a parked queue head"),
    pytest.param({"current_turn": turn("commit"), "queue": [turn("explore")]}, "turn", None,
                 id="the turn in flight wins over the queue head"),
    pytest.param({"current_turn": None, "queue": [turn("commit")]}, "parked", None, id="a step head"),
    pytest.param(current("gone"), "turn", None, id="an unknown phase"),
    pytest.param(EMPTY, "turn", None, id="no next turn, turn"),
    pytest.param(EMPTY, "parked", None, id="no next turn, parked"),
    pytest.param(current("explore"), "done", None, id="an after-run row, done"),
    pytest.param(current("explore"), "escalated", None, id="an after-run row, escalated"),
])
def test_floor_turn(state, reason, expected):
    assert floor_turn(state, reason, FLOORS) == expected


class Unreadable(Mapping):
    def __getitem__(self, key):
        raise AssertionError(f"the state was read: {key!r}")

    def __iter__(self):
        raise AssertionError("the state was iterated")

    def __len__(self):
        raise AssertionError("the state was measured")


def test_an_after_run_row_never_reads_the_state():
    assert floor_turn(Unreadable(), "done", FLOORS) is None
```

- [ ] **Step 2: Run the test to verify it fails**

Run: `uv run pytest -q tests/modules/workflow/application/logic/test_checkpoint_floor.py`
Expected: collection error, `No module named 'unlit.modules.workflow.application.logic.checkpoint_floor'`.

- [ ] **Step 3: Write the implementation**

Create `unlit/modules/workflow/application/logic/checkpoint_floor.py`:

```python
"""Which agent-phase turn a checkpoint carries a floor for."""

from collections.abc import Mapping
from typing import Any

from unlit.modules.workflow.domain.checkpoint import CheckpointReason, NextTurn
from unlit.modules.workflow.domain.phases import AgentPhase, Workflow

_FLOORED: frozenset[str] = frozenset({"turn", "parked"})


def floor_turn(state: Mapping[str, Any], reason: CheckpointReason, workflow: Workflow) -> NextTurn | None:
    """The agent-phase turn a checkpoint of `reason` names still to run, or `None`.

    Only `turn` and `parked` rows name one; for any other reason `state` is not read. The turn is `NextTurn.of(state)`
    (the turn in flight wins over the queue head); it is `None` when there is no next turn, or when `workflow` has no
    agent phase of that turn's name (the phase is a step, or there is no phase of that name).
    """
    if reason not in _FLOORED:
        return None
    turn = NextTurn.of(state)
    if turn is None:
        return None
    if not any(isinstance(phase, AgentPhase) and phase.name == turn.phase for phase in workflow.phases):
        return None
    return turn
```

- [ ] **Step 4: Run the test to verify it passes**

Run: `uv run pytest -q tests/modules/workflow/application/logic/test_checkpoint_floor.py`
Expected: 10 passed.

- [ ] **Step 5: Run the gates**

Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green.

- [ ] **Step 6: Commit**

```bash
git add unlit/modules/workflow/application/logic/checkpoint_floor.py tests/modules/workflow/application/logic/test_checkpoint_floor.py
git commit -m "feat(workflow): floor_turn, the turn a checkpoint carries a floor for"
```

---

### Task 4: `CheckpointJournal` and `CheckpointService`

**Files:**
- Create: `unlit/modules/workflow/application/ports/checkpoint_journal.py`
- Create: `unlit/modules/workflow/application/services/checkpoint_service.py`
- Create test: `tests/modules/workflow/application/services/test_checkpoint_service.py`

**Interfaces:**
- Consumes: `floor_turn` (Task 3); `CheckpointReason`, `CheckpointRecord`, `NextTurn` (Task 2); `RunDeps` (`domain/run_state.py`, fields used: `workflow`, `subtask.card_id`, `adopt`); `Adoption`; `AttemptService.next_attempt(card_folder: Path, phase: str) -> int` (`application/services/attempt_service.py`); `RunPlace(run_id: str, folder: Path)` (`domain/step_run.py`); `Clock` (`unlit.kernel.time`, `now() -> datetime`).
- Produces:
  - `CheckpointJournal` Protocol: `save_checkpoint(self, card_id: str, checkpoint: CheckpointRecord) -> None`.
  - `CheckpointService(*, journal: CheckpointJournal, attempts: AttemptService, wall_clock: Clock, run: RunPlace | None)` with `save(self, deps: RunDeps, state: Mapping[str, Any], reason: CheckpointReason) -> None`.

- [ ] **Step 1: Write the failing test**

Run `uv run xarch where` on both new `unlit/` paths first. Then create `tests/modules/workflow/application/services/test_checkpoint_service.py`:

```python
"""Integration: `CheckpointService` driven through its ports: a mocked journal, fake attempt folders and a fake clock."""

from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from unittest.mock import Mock

import pytest

from tests.fakes.fake_clock import FakeClock
from tests.fakes.fake_dispatch_files import FakeDispatchFiles
from unlit.modules.workflow.application.ports.checkpoint_journal import CheckpointJournal
from unlit.modules.workflow.application.services.attempt_service import AttemptService
from unlit.modules.workflow.application.services.checkpoint_service import CheckpointService
from unlit.modules.workflow.domain.adoption import Adoption
from unlit.modules.workflow.domain.checkpoint import CheckpointRecord
from unlit.modules.workflow.domain.errors import JournalBusy
from unlit.modules.workflow.domain.phases import AgentPhase, Step, Workflow
from unlit.modules.workflow.domain.run_state import RunDeps
from unlit.modules.workflow.domain.step_run import RunPlace

RUN_ID = "run-2026-09-26-02"
STORY_ID = "a6c7bff3"
CARD_ID = "921ed349"
FIXED = datetime(2026, 9, 26, tzinfo=UTC)
RUN_FOLDER = Path("/d/unlit/runs") / RUN_ID
PLACE = RunPlace(RUN_ID, RUN_FOLDER)


@dataclass(frozen=True)
class Subtask:
    card_id: str
    branch: str
    base_branch: str
    worktree_path: Path | None


SUBTASK = Subtask(CARD_ID, f"m6/task-checkpoint-every-turn-{CARD_ID}", "m6/story-base", Path("/w"))


def commit():
    return {}


FLOORS = Workflow("floors", (AgentPhase("explore", "explorer", (), None), Step("commit", commit)))


def turn(phase, loop=0):
    return {"kwargs": {"phase": phase, "loop": loop}}


def current(phase, loop=0):
    return {"current_turn": turn(phase, loop), "queue": []}


def explore(n):
    return RUN_FOLDER / CARD_ID / f"explore.{n}"


class RunClock:
    """The run's own clock; counts its calls."""

    def __init__(self) -> None:
        self.calls = 0

    def __call__(self) -> datetime:
        self.calls += 1
        return FIXED


@dataclass
class Rig:
    service: CheckpointService
    journal: Mock
    wall: FakeClock
    run_clock: RunClock
    deps: RunDeps


def a_rig(*, folders=(), run=PLACE, adopt=None):
    journal = Mock(spec=CheckpointJournal)
    wall = FakeClock(FIXED)
    run_clock = RunClock()
    service = CheckpointService(
        journal=journal, attempts=AttemptService(FakeDispatchFiles(folders)), wall_clock=wall, run=run
    )
    deps = RunDeps(workflow=FLOORS, store=None, story_id=STORY_ID, subtask=SUBTASK, agent_runner=None, clock=run_clock,
                   adopt=adopt)
    return Rig(service, journal, wall, run_clock, deps)


def written(journal) -> list[CheckpointRecord]:
    calls = [c.args for c in journal.save_checkpoint.call_args_list]
    assert all(card_id == CARD_ID for card_id, _ in calls)
    return [record for _, record in calls]


def the_one_written(journal) -> CheckpointRecord:
    [record] = written(journal)
    return record


def test_an_agent_turn_records_the_highest_attempt_on_disk():
    rig = a_rig(folders=[explore(1), explore(2)])

    rig.service.save(rig.deps, current("explore", 0), "turn")

    assert the_one_written(rig.journal).floor == Adoption("explore", 0, RUN_ID, 2)


def test_an_agent_turn_with_no_attempts_records_floor_zero():
    rig = a_rig()

    rig.service.save(rig.deps, current("explore", 0), "turn")

    assert the_one_written(rig.journal).floor == Adoption("explore", 0, RUN_ID, 0)


def test_a_gap_stops_the_attempt_count():
    rig = a_rig(folders=[explore(1), explore(3)])

    rig.service.save(rig.deps, current("explore", 0), "turn")

    assert the_one_written(rig.journal).floor == Adoption("explore", 0, RUN_ID, 1)


def test_a_parked_row_records_the_floor_of_its_queue_head():
    rig = a_rig(folders=[explore(1)])

    rig.service.save(rig.deps, {"current_turn": None, "queue": [turn("explore", 1), turn("commit", 1)]}, "parked")

    record = the_one_written(rig.journal)
    assert (record.reason, record.floor) == ("parked", Adoption("explore", 1, RUN_ID, 1))


@pytest.mark.parametrize("state, reason", [
    pytest.param({"current_turn": turn("commit"), "queue": [turn("explore")]}, "turn", id="an in-flight step"),
    pytest.param({"current_turn": None, "queue": [turn("commit")]}, "parked", id="a step head"),
    pytest.param(current("gone"), "turn", id="an unknown phase"),
    pytest.param({"current_turn": None, "queue": []}, "turn", id="no next turn, turn"),
    pytest.param({"current_turn": None, "queue": []}, "parked", id="no next turn, parked"),
])
def test_no_floor_for_a_turn_the_rule_refuses(state, reason):
    rig = a_rig(folders=[explore(1), explore(2)])

    rig.service.save(rig.deps, state, reason)

    record = the_one_written(rig.journal)
    assert (record.reason, record.floor) == (reason, None)


@pytest.mark.parametrize("reason", [pytest.param("done", id="done"), pytest.param("escalated", id="escalated")])
def test_after_run_rows_record_no_floor(reason):
    rig = a_rig(folders=[explore(1), explore(2)])

    rig.service.save(rig.deps, current("explore"), reason)

    record = the_one_written(rig.journal)
    assert (record.reason, record.floor) == (reason, None)


def test_a_walk_without_a_run_records_no_floor():
    rig = a_rig(folders=[explore(1), explore(2)], run=None)

    rig.service.save(rig.deps, current("explore"), "turn")

    assert [record.floor for record in written(rig.journal)] == [None]


def test_a_walk_without_a_run_ignores_a_carried_adoption():
    adoption = Adoption("explore", 0, "run-earlier", 7)
    rig = a_rig(run=None, adopt=adoption)

    rig.service.save(rig.deps, current("explore", 0), "turn")

    assert (the_one_written(rig.journal).floor, rig.deps.adopt) == (None, adoption)


def test_a_matching_adoption_is_carried_unchanged():
    adoption = Adoption("explore", 1, "run-earlier", 7)
    rig = a_rig(folders=[explore(1), explore(2)], adopt=adoption)

    rig.service.save(rig.deps, current("explore", 1), "turn")

    assert the_one_written(rig.journal).floor == Adoption("explore", 1, "run-earlier", 7)
    assert rig.deps.adopt is adoption


def test_a_carried_adoption_stays_for_the_next_save():
    adoption = Adoption("explore", 1, "run-earlier", 7)
    rig = a_rig(folders=[explore(1), explore(2)], adopt=adoption)

    rig.service.save(rig.deps, current("explore", 1), "turn")
    rig.service.save(rig.deps, current("explore", 1), "turn")

    assert [record.floor for record in written(rig.journal)] == [adoption, adoption]
    assert (rig.deps.adopt is adoption, rig.wall.reads) == (True, 2)


@pytest.mark.parametrize("adoption", [
    pytest.param(Adoption("explore", 0, "run-earlier", 7), id="another loop"),
    pytest.param(Adoption("commit", 1, "run-earlier", 7), id="another phase"),
])
def test_a_non_matching_adoption_is_recomputed(adoption):
    rig = a_rig(folders=[explore(1), explore(2)], adopt=adoption)

    rig.service.save(rig.deps, current("explore", 1), "turn")

    assert the_one_written(rig.journal).floor == Adoption("explore", 1, RUN_ID, 2)
    assert rig.deps.adopt is adoption


def test_a_checkpoint_is_stamped_by_the_wall_clock_never_the_run_clock():
    rig = a_rig()

    rig.service.save(rig.deps, current("explore"), "turn")

    assert (the_one_written(rig.journal).saved_at, rig.wall.reads, rig.run_clock.calls) == (FIXED, 1, 0)


def test_the_record_carries_the_workflow_and_the_state():
    rig = a_rig()
    state = {"name": "subtask-921ed349", "current_turn": turn("explore"), "queue": [turn("commit")]}

    rig.service.save(rig.deps, state, "turn")

    record = the_one_written(rig.journal)
    assert (record.workflow, record.digest, record.agent, record.reason) == ("floors", FLOORS.digest(), state, "turn")


def test_a_busy_journal_propagates():
    rig = a_rig()
    busy = JournalBusy("busy")
    rig.journal.save_checkpoint.side_effect = busy

    with pytest.raises(JournalBusy) as caught:
        rig.service.save(rig.deps, current("explore"), "turn")

    assert caught.value is busy
```

- [ ] **Step 2: Run the test to verify it fails**

Run: `uv run pytest -q tests/modules/workflow/application/services/test_checkpoint_service.py`
Expected: collection error, `No module named 'unlit.modules.workflow.application.ports.checkpoint_journal'`.

- [ ] **Step 3: Create the port**

Create `unlit/modules/workflow/application/ports/checkpoint_journal.py`:

```python
from typing import Protocol

from unlit.modules.workflow.domain.checkpoint import CheckpointRecord


class CheckpointJournal(Protocol):
    """Where the checkpoints of a running subtask's agent are saved."""

    def save_checkpoint(self, card_id: str, checkpoint: CheckpointRecord) -> None:
        """Save `checkpoint` as the next checkpoint of the card `card_id` in the run this process holds. `JournalBusy`
        when the journal gave up after its own retries (nothing was written); any other error propagates."""
        ...
```

- [ ] **Step 4: Create the service**

Create `unlit/modules/workflow/application/services/checkpoint_service.py`:

```python
from collections.abc import Mapping
from typing import Any

from unlit.kernel.time import Clock
from unlit.modules.workflow.application.logic.checkpoint_floor import floor_turn
from unlit.modules.workflow.application.ports.checkpoint_journal import CheckpointJournal
from unlit.modules.workflow.application.services.attempt_service import AttemptService
from unlit.modules.workflow.domain.adoption import Adoption
from unlit.modules.workflow.domain.checkpoint import CheckpointReason, CheckpointRecord, NextTurn
from unlit.modules.workflow.domain.run_state import RunDeps
from unlit.modules.workflow.domain.step_run import RunPlace


class CheckpointService:
    """Saves the checkpoints of a running subtask's agent, each with the floor of the agent-phase turn it names,
    stamped by the wall clock. `run` is `None` when the walk has no run."""

    def __init__(
        self,
        *,
        journal: CheckpointJournal,
        attempts: AttemptService,
        wall_clock: Clock,
        run: RunPlace | None,
    ) -> None:
        self._journal = journal
        self._attempts = attempts
        self._wall_clock = wall_clock
        self._run = run

    def save(self, deps: RunDeps, state: Mapping[str, Any], reason: CheckpointReason) -> None:
        """Save `state`, the subtask's agent as `Agent.to_dict()` gives it, as the next checkpoint of
        `deps.subtask.card_id`, for `reason`.

        The floor is that of `floor_turn(state, reason, deps.workflow)`: `None` when there is no such turn or no run;
        `deps.adopt` itself when it is for the same `(phase, loop)` (read, never consumed); otherwise the highest attempt
        the run's folder holds for the phase (`AttemptService.next_attempt` less one), from this run. `saved_at` is read
        once from the wall clock; `deps.clock` is never called. The journal's errors propagate; nothing is retried.
        """
        turn = floor_turn(state, reason, deps.workflow)
        floor = None if turn is None else self._floor(deps, turn)
        saved_at = self._wall_clock.now()
        record = CheckpointRecord(deps.workflow.name, deps.workflow.digest(), reason, dict(state), saved_at, floor)
        self._journal.save_checkpoint(deps.subtask.card_id, record)

    def _floor(self, deps: RunDeps, turn: NextTurn) -> Adoption | None:
        if self._run is None:
            return None
        carried = deps.adopt
        if carried is not None and (carried.phase, carried.loop) == (turn.phase, turn.loop):
            return carried
        highest = self._attempts.next_attempt(self._run.folder / deps.subtask.card_id, turn.phase) - 1
        return Adoption(turn.phase, turn.loop, self._run.run_id, highest)
```

- [ ] **Step 5: Run the test to verify it passes**

Run: `uv run pytest -q tests/modules/workflow/application/services/test_checkpoint_service.py`
Expected: 20 passed.

- [ ] **Step 6: Run the gates**

Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green.

- [ ] **Step 7: Commit**

```bash
git add unlit/modules/workflow/application/ports/checkpoint_journal.py unlit/modules/workflow/application/services/checkpoint_service.py tests/modules/workflow/application/services/test_checkpoint_service.py
git commit -m "feat(workflow): CheckpointService saves a checkpoint with its floor through CheckpointJournal"
```

---

### Task 5: `RunstoreJournal.save_checkpoint`

**Files:**
- Modify: `unlit/modules/workflow/adapters/runstore_journal.py`
- Modify test: `tests/modules/workflow/adapters/test_runstore_journal.py`

**Interfaces:**
- Consumes: `SaveCheckpoint`, `SaveCheckpointResult`, `CheckpointEntry`, `FloorEntry` (Task 1, `unlit.modules.runstore.contract`); `CheckpointRecord` (Task 2); `Adoption`.
- Produces: `RunstoreJournal.save_checkpoint(self, card_id: str, checkpoint: CheckpointRecord) -> None` — `RunstoreJournal` now satisfies both `StepJournal` and `CheckpointJournal`.

- [ ] **Step 1: Write the failing tests**

In `tests/modules/workflow/adapters/test_runstore_journal.py`, replace the imports with:

```python
from dataclasses import dataclass, field, fields
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from unlit.modules.runstore.contract import (
    CheckpointEntry,
    FloorEntry,
    PhaseEntry,
    Recorded,
    RecordPhase,
    RecordRefused,
    RecordSubtask,
    SaveCheckpoint,
    SubtaskEntry,
)
from unlit.modules.workflow.adapters.runstore_journal import RunstoreJournal
from unlit.modules.workflow.domain.adoption import Adoption
from unlit.modules.workflow.domain.checkpoint import CheckpointRecord
from unlit.modules.workflow.domain.errors import EngineError, JournalBusy
from unlit.modules.workflow.domain.journal import PhaseRecord
```

Add to `StubRunstore`:

```python

    def save_checkpoint(self, cmd):
        self.sent.append(cmd)
        return self.answer
```

Below `BRANCH = ...` add:

```python
AGENT = {"name": "subtask-921ed349", "queue": []}
```

Add a third row to `WRITES` (so `test_a_recorded_write_returns_nothing`, `test_a_busy_refusal_is_journal_busy` and `test_any_other_refusal_is_an_engine_error` cover the checkpoint too):

```python
    pytest.param(lambda journal: journal.save_checkpoint(
        "921ed349", CheckpointRecord("floors", "d1", "turn", AGENT, AT, None)), id="a checkpoint"),
```

Append:

```python


@pytest.mark.parametrize("floor, entry", [
    pytest.param(None, None, id="no floor"),
    pytest.param(Adoption("explore", 1, "run-2026-09-26-02", 2), FloorEntry("explore", 1, "run-2026-09-26-02", 2),
                 id="a floor"),
])
def test_a_checkpoint_is_sent_as_a_save_checkpoint_command(floor, entry):
    runstore = StubRunstore(Recorded())
    RunstoreJournal(runstore).save_checkpoint("921ed349", CheckpointRecord("floors", "d1", "parked", AGENT, AT, floor))
    assert runstore.sent == [SaveCheckpoint("921ed349", CheckpointEntry("floors", "d1", "parked", AGENT, AT, entry))]


def test_an_adoption_has_the_floor_entrys_fields():
    assert [(f.name, f.type) for f in fields(Adoption)] == [(f.name, f.type) for f in fields(FloorEntry)]
```

- [ ] **Step 2: Run the tests to verify they fail**

Run: `uv run pytest -q tests/modules/workflow/adapters/test_runstore_journal.py`
Expected: FAIL, `AttributeError: 'RunstoreJournal' object has no attribute 'save_checkpoint'` on the checkpoint rows; the field test passes already (it pins the two values, which Task 1 made equal).

- [ ] **Step 3: Write the implementation**

Replace `unlit/modules/workflow/adapters/runstore_journal.py` with:

```python
from typing import Protocol

from unlit.modules.runstore.contract import (
    CheckpointEntry,
    FloorEntry,
    PhaseEntry,
    RecordPhase,
    RecordPhaseResult,
    RecordRefused,
    RecordSubtask,
    RecordSubtaskResult,
    SaveCheckpoint,
    SaveCheckpointResult,
    SubtaskEntry,
)
from unlit.modules.workflow.domain.checkpoint import CheckpointRecord
from unlit.modules.workflow.domain.errors import EngineError, JournalBusy
from unlit.modules.workflow.domain.journal import PhaseRecord
from unlit.modules.workflow.domain.subtask import SubtaskFacts
from unlit.modules.workflow.domain.subtask_summary import SubtaskStatus


class _Runstore(Protocol):
    def record_phase(self, cmd: RecordPhase) -> RecordPhaseResult: ...

    def record_subtask(self, cmd: RecordSubtask) -> RecordSubtaskResult: ...

    def save_checkpoint(self, cmd: SaveCheckpoint) -> SaveCheckpointResult: ...


class RunstoreJournal:
    """`StepJournal` and `CheckpointJournal` over the run store: each write is a `runstore` command, and a refusal is
    raised."""

    def __init__(self, runstore: _Runstore) -> None:
        self._runstore = runstore

    def record_phase(self, story_id: str, card_id: str, phase: PhaseRecord) -> None:
        """Record `phase` of `card_id` in `story_id`. `JournalBusy` with the store's text when the store gave up after
        its retries; `EngineError` naming the refusal for any other."""
        entry = PhaseEntry(phase.name, phase.kind, phase.status, phase.started_at, phase.ended_at, phase.detail)
        _settle(self._runstore.record_phase(RecordPhase(story_id, card_id, entry)))

    def record_subtask(self, story_id: str, subtask: SubtaskFacts, status: SubtaskStatus) -> None:
        """Record `subtask` of `story_id` with `status`. `JournalBusy` with the store's text when the store gave up
        after its retries; `EngineError` naming the refusal for any other."""
        entry = SubtaskEntry(subtask.card_id, subtask.branch, subtask.base_branch, status, subtask.worktree_path)
        _settle(self._runstore.record_subtask(RecordSubtask(story_id, entry)))

    def save_checkpoint(self, card_id: str, checkpoint: CheckpointRecord) -> None:
        """Save `checkpoint` as the next checkpoint of `card_id`, its floor as a `FloorEntry`. `JournalBusy` with the
        store's text when the store gave up after its retries; `EngineError` naming the refusal for any other."""
        floor = checkpoint.floor
        entry = CheckpointEntry(
            checkpoint.workflow,
            checkpoint.digest,
            checkpoint.reason,
            checkpoint.agent,
            checkpoint.saved_at,
            None if floor is None else FloorEntry(floor.phase, floor.loop, floor.source_run, floor.floor),
        )
        _settle(self._runstore.save_checkpoint(SaveCheckpoint(card_id, entry)))


def _settle(result: RecordPhaseResult | RecordSubtaskResult | SaveCheckpointResult) -> None:
    if not isinstance(result, RecordRefused):
        return
    if result.kind == "StoreBusyError":
        raise JournalBusy(result.message)
    raise EngineError(f"the run journal refused the write: {result.kind}: {result.message}")
```

- [ ] **Step 4: Run the tests to verify they pass**

Run: `uv run pytest -q tests/modules/workflow/adapters/test_runstore_journal.py`
Expected: all PASS.

- [ ] **Step 5: Run the gates**

Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green.

- [ ] **Step 6: Commit**

```bash
git add unlit/modules/workflow/adapters/runstore_journal.py tests/modules/workflow/adapters/test_runstore_journal.py
git commit -m "feat(workflow): RunstoreJournal saves checkpoints through runstore's SaveCheckpoint"
```

---

### Task 6: the checkpoint hooks `save`, `before_turn`, `on_pause`

**Files:**
- Create: `unlit/modules/workflow/adapters/checkpoint_hooks.py` (class `CheckpointHooks`)
- Create test: `tests/modules/workflow/adapters/test_checkpoint_hooks.py`

**Interfaces:**
- Consumes: `current_run`, `RunDeps.checkpoints` (Task 2: an object with `save(deps, state, reason)`); `NextTurn`, `CheckpointReason` (Task 2); `Parked`, `EngineError`; `pygents.hook`, `pygents.AgentHook`.
- Produces:
  - `CheckpointHooks.save(agent: Any, reason: CheckpointReason) -> None` (static; the engine, card 03.4.6.7, calls it for `done`/`escalated`).
  - `CheckpointHooks.before_turn`, `CheckpointHooks.on_pause`: static `pygents` `Hook` objects, registered globally on import for agents tagged `subtask`; each is directly awaitable as `await CheckpointHooks.on_pause(agent)`.

`pygents` facts the test relies on (read from the installed package): `Agent.run()` fires `ON_PAUSE` at the top of its loop when paused and a turn is left, then `BEFORE_TURN` before each turn (the turn about to run is still `current_turn` or the queue head at that moment); a hook's exception propagates out of `agent.run()`; agent names and tool names are process-wide registry keys and must be unique (`AgentRegistry`/`ToolRegistry` raise `ValueError` on a duplicate), so every agent here gets a fresh name and every tool function a name unique to this file; `Agent.from_dict` keeps `current_turn`.

- [ ] **Step 1: Write the failing test**

Run `uv run xarch where unlit/modules/workflow/adapters/checkpoint_hooks.py` first. Then create `tests/modules/workflow/adapters/test_checkpoint_hooks.py`:

```python
"""Unit: the checkpoint hooks, driven by real `pygents` agents, saving through a stub writer."""

import asyncio
import contextvars
import itertools
from dataclasses import dataclass, field
from typing import Any

import pytest
from pygents import Agent, Turn, tool

from unlit.modules.workflow.adapters import checkpoint_hooks
from unlit.modules.workflow.domain.checkpoint import NextTurn
from unlit.modules.workflow.domain.errors import EngineError, JournalBusy, Parked
from unlit.modules.workflow.domain.run_state import RunDeps, current_run

NAMES = itertools.count()


@dataclass
class Scene:
    """What the tools see: the phases that ran, in order, and the agent a pausing tool pauses."""

    ran: list[str] = field(default_factory=list)
    agent: Any = None


SCENE = Scene()


@pytest.fixture(autouse=True)
def fresh_scene():
    SCENE.ran.clear()
    SCENE.agent = None


async def checkpoint_hooks_test_step(phase: str, loop: int) -> str:
    SCENE.ran.append(phase)
    return phase


async def checkpoint_hooks_test_pausing_step(phase: str, loop: int) -> str:
    SCENE.ran.append(phase)
    SCENE.agent.pause()
    return phase


STEP = tool(checkpoint_hooks_test_step)
PAUSING_STEP = tool(checkpoint_hooks_test_pausing_step)


@dataclass
class StubWriter:
    """Keeps each save as `(reason, next turn, phases ran so far)`; raises `fail[reason]` when set."""

    saved: list[tuple[str, NextTurn | None, list[str]]] = field(default_factory=list)
    calls: list[tuple[Any, dict, str]] = field(default_factory=list)
    fail: dict[str, Exception] = field(default_factory=dict)

    def save(self, deps, state, reason):
        self.calls.append((deps, state, reason))
        if reason in self.fail:
            raise self.fail[reason]
        self.saved.append((reason, NextTurn.of(state), list(SCENE.ran)))


class Unreadable:
    def to_dict(self) -> dict:
        raise AssertionError("the agent was read")


def a_run(writer) -> RunDeps:
    return RunDeps(workflow=None, store=None, story_id="a6c7bff3", subtask=None, agent_runner=None, clock=lambda: None,
                   checkpoints=writer)


def a_name() -> str:
    return f"checkpoint-hooks-{next(NAMES)}"


async def queued(phases, *, pausing=(), tags=("subtask",)) -> Agent:
    agent = Agent(a_name(), "t", [STEP, PAUSING_STEP], tags=list(tags))
    for phase in phases:
        await agent.put(Turn(PAUSING_STEP if phase in pausing else STEP, kwargs={"phase": phase, "loop": 0}))
    SCENE.agent = agent
    return agent


async def drain(agent: Agent) -> None:
    async for _ in agent.run():
        pass


def under(deps, scenario):
    """Run the coroutine function `scenario` in a fresh context, with `current_run` set to `deps` unless it is `None`."""

    async def main():
        if deps is None:
            return await scenario()
        token = current_run.set(deps)
        try:
            return await scenario()
        finally:
            current_run.reset(token)

    return contextvars.Context().run(asyncio.run, main())


def with_run(deps, fn, *args):
    """Call `fn(*args)` in a fresh context, with `current_run` set to `deps` unless it is `None`."""

    def inside():
        if deps is not None:
            current_run.set(deps)
        return fn(*args)

    return contextvars.Context().run(inside)


def test_hook_without_a_run_does_nothing():
    async def scenario():
        await drain(await queued(["a"]))

    under(None, scenario)

    assert SCENE.ran == ["a"]


def test_save_without_a_run_does_nothing():
    assert with_run(None, checkpoint_hooks.CheckpointHooks.save, Unreadable(), "turn") is None
    assert with_run(a_run(None), checkpoint_hooks.CheckpointHooks.save, Unreadable(), "turn") is None


def test_save_hands_the_writer_the_agents_state():
    writer = StubWriter()
    deps = a_run(writer)
    agent = Agent(a_name(), "t", [STEP], tags=["subtask"])

    with_run(deps, checkpoint_hooks.CheckpointHooks.save, agent, "done")

    assert writer.calls == [(deps, agent.to_dict(), "done")]
    assert writer.calls[0][0] is deps


def test_every_turn_is_saved_before_it_runs():
    writer = StubWriter()

    async def scenario():
        await drain(await queued(["a", "b", "c"]))

    under(a_run(writer), scenario)

    assert SCENE.ran == ["a", "b", "c"]
    assert writer.saved == [
        ("turn", NextTurn("a", 0), []),
        ("turn", NextTurn("b", 0), ["a"]),
        ("turn", NextTurn("c", 0), ["a", "b"]),
    ]


def test_an_agent_not_tagged_subtask_is_not_saved():
    writer = StubWriter()

    async def scenario():
        await drain(await queued(["a"], tags=()))

    under(a_run(writer), scenario)

    assert (SCENE.ran, writer.calls) == (["a"], [])


def test_a_pause_saves_parked_and_raises_parked_before_the_next_turn():
    writer = StubWriter()

    async def scenario():
        await drain(await queued(["a", "b", "c"], pausing=("b",)))

    with pytest.raises(Parked) as caught:
        under(a_run(writer), scenario)

    assert (caught.value.before_phase, SCENE.ran) == ("c", ["a", "b"])
    assert writer.saved == [
        ("turn", NextTurn("a", 0), []),
        ("turn", NextTurn("b", 0), ["a"]),
        ("parked", NextTurn("c", 0), ["a", "b"]),
    ]


def test_a_pause_with_no_writer_still_parks():
    async def scenario():
        agent = await queued(["a"])
        agent.pause()
        await drain(agent)

    with pytest.raises(Parked) as caught:
        under(a_run(None), scenario)

    assert (caught.value.before_phase, SCENE.ran) == ("a", [])


def test_on_pause_without_a_run_does_nothing():
    assert contextvars.Context().run(asyncio.run, checkpoint_hooks.CheckpointHooks.on_pause(Unreadable())) is None


def test_a_pause_with_no_turn_to_run_is_an_engine_error():
    writer = StubWriter()

    async def scenario():
        await checkpoint_hooks.CheckpointHooks.on_pause(Agent(a_name(), "t", [STEP], tags=["subtask"]))

    with pytest.raises(EngineError) as caught:
        under(a_run(writer), scenario)

    assert str(caught.value) == "paused with no turn to run"
    assert writer.saved == [("parked", None, [])]


def test_a_restored_turn_in_flight_is_the_one_parked_before():
    writer = StubWriter()

    async def scenario():
        state = (await queued(["a", "b"])).to_dict()
        state["current_turn"] = state["queue"].pop(0)
        state["name"] = a_name()
        restored = Agent.from_dict(state)
        SCENE.agent = restored
        restored.pause()
        await drain(restored)

    with pytest.raises(Parked) as caught:
        under(a_run(writer), scenario)

    assert (caught.value.before_phase, SCENE.ran) == ("a", [])
    assert writer.saved == [("parked", NextTurn("a", 0), [])]


def test_a_hook_error_propagates_out_of_the_run():
    busy = JournalBusy("busy")
    writer = StubWriter(fail={"turn": busy})

    async def scenario():
        await drain(await queued(["a", "b"]))

    with pytest.raises(JournalBusy) as caught:
        under(a_run(writer), scenario)

    assert (caught.value is busy, SCENE.ran) == (True, [])


def test_a_failed_parked_save_propagates_instead_of_parked():
    busy = JournalBusy("busy")
    writer = StubWriter(fail={"parked": busy})

    async def scenario():
        await drain(await queued(["a", "b"], pausing=("a",)))

    with pytest.raises(JournalBusy) as caught:
        under(a_run(writer), scenario)

    assert (caught.value is busy, SCENE.ran) == (True, ["a"])
```

- [ ] **Step 2: Run the test to verify it fails**

Run: `uv run pytest -q tests/modules/workflow/adapters/test_checkpoint_hooks.py`
Expected: collection error, `cannot import name 'checkpoint_hooks' from 'unlit.modules.workflow.adapters'`.

- [ ] **Step 3: Write the implementation**

Create `unlit/modules/workflow/adapters/checkpoint_hooks.py`. The profile's `adapters/` part holds classes only (a public top-level function there is a `weak` finding that fails `xarch check --strict`, fix: "make it a method of a class"), so the three hooks are static members of one class, as `PoolCodec` does; `pygents` registers `before_turn` and `on_pause` at class creation, by function name, once:

```python
"""The checkpoint hooks of a running subtask's agent.

`before_turn` and `on_pause` are registered on import and fire for every agent tagged `subtask`. They find their run
through `current_run` and do nothing when none is set. They are static members of one class because `pygents`' hook
registry is process-wide and keyed on the function's name.
"""

from typing import Any

from pygents import AgentHook, hook

from unlit.modules.workflow.domain.checkpoint import CheckpointReason, NextTurn
from unlit.modules.workflow.domain.errors import EngineError, Parked
from unlit.modules.workflow.domain.run_state import current_run


class CheckpointHooks:
    """The checkpoint writer's entry, `save`, and the two `pygents` hooks that call it."""

    @staticmethod
    def save(agent: Any, reason: CheckpointReason) -> None:
        """Save `agent`'s state (`agent.to_dict()`) for `reason` through the running subtask's checkpoint writer. With
        no run set, or a run with no writer, nothing is saved and `agent` is not read. The writer's errors propagate."""
        deps = current_run.get(None)
        if deps is None or deps.checkpoints is None:
            return
        deps.checkpoints.save(deps, agent.to_dict(), reason)

    @staticmethod
    @hook(AgentHook.BEFORE_TURN, tags={"subtask"})
    async def before_turn(agent: Any) -> None:
        """Save the agent as a `turn` checkpoint before each turn runs: its saved next turn is the turn about to run."""
        CheckpointHooks.save(agent, "turn")

    @staticmethod
    @hook(AgentHook.ON_PAUSE, tags={"subtask"})
    async def on_pause(agent: Any) -> None:
        """With a run set: save the agent as a `parked` checkpoint, then raise `Parked` naming the phase of its next
        turn, which did not run; the raise ends `agent.run()`. With no turn to run, `EngineError("paused with no turn
        to run")` after the save. With no run set: nothing is read, saved or raised."""
        if current_run.get(None) is None:
            return
        head = NextTurn.of(agent.to_dict())
        CheckpointHooks.save(agent, "parked")
        if head is None:
            raise EngineError("paused with no turn to run")
        raise Parked(head.phase)
```

- [ ] **Step 4: Run the test to verify it passes**

Run: `uv run pytest -q tests/modules/workflow/adapters/test_checkpoint_hooks.py`
Expected: 12 passed.

- [ ] **Step 5: Run the gates**

Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green (this class shape was run against `xarch check --strict` and `pygents` and passes; a bare top-level `def save` would fail it). If `xarch` still reports a finding, follow its `fix:` line; do not loosen anything.

- [ ] **Step 6: Commit**

```bash
git add unlit/modules/workflow/adapters/checkpoint_hooks.py tests/modules/workflow/adapters/test_checkpoint_hooks.py
git commit -m "feat(workflow): the checkpoint hooks save, before_turn and on_pause"
```

---

### Task 7: the test map, the findings and the deviations

**Files:**
- Create: `docs/project/engine-test-map/test_checkpoint.md`
- Modify: `docs/project/engine-test-map/test_state.md` (Finding 1)
- Modify: `docs/project/engine-test-map/test_checkpoints.md` (Finding 1)
- Modify: `docs/project/engine-deviations.md` (four new sections at the end; one line in "`next_attempt` counts attempt folders only")

**Interfaces:**
- Consumes: the test names of Tasks 1-6 (exactly as written there).
- Produces: nothing code uses. The meta-tests `tests/architecture/test_map_rows_name_real_tests.py` and `tests/architecture/test_findings_name_their_closing.py` check it.

- [ ] **Step 1: Create the map**

Create `docs/project/engine-test-map/test_checkpoint.md`:

```markdown
# Test map: `am` `tests/runtime/test_checkpoint.py`

Source: `am` at `74cc2a0`, `tests/runtime/test_checkpoint.py`, which tests `src/agent_manager/runtime/checkpoint.py`.
Card `3a6bd80f`. Not to be confused with [test_checkpoints.md](test_checkpoints.md), the store's.

## Findings

1. The after-run rows (`done`, `escalated`), the escalation of a hook error, an engine error leaving the `turn` row
   newest, and the derived turn timeouts in saved turns are not proved: there is no engine yet. Closed by card
   `e12a99f9` (03.4.6.7).
2. A stop turning into a `stopped` summary with `before_phase` from `Parked` is not proved. Closed by card `6215a331`
   (03.4.6.8).
3. Nothing outside tests sets `RunDeps.checkpoints` or composes `CheckpointService` with `RunstoreJournal` and
   `SystemClock`. Closed by card `e12a99f9` (03.4.6.7).
4. `StoreRunJournal.save_checkpoint` is tested against a `Mock(spec=DbRunStore)`; no test saves a checkpoint end to end
   through the controller into a real run database, since no process holds a run yet. Milestone 5.

## Where each name went

| `am` name (`am:runtime/checkpoint.py`) | `unlit` place |
|---|---|
| `Parked` | `unlit/modules/workflow/domain/errors.py` |
| `save` | `unlit/modules/workflow/adapters/checkpoint_hooks.py::CheckpointHooks.save`, with `CheckpointService.save` (`unlit/modules/workflow/application/services/checkpoint_service.py`) |
| `_floor` | `floor_turn` (`unlit/modules/workflow/application/logic/checkpoint_floor.py`) and `CheckpointService.save` |
| the next turn (`current_turn` or `queue[0]`) | `NextTurn.of` (`unlit/modules/workflow/domain/checkpoint.py`) |
| `before_turn`, `on_pause` | `unlit/modules/workflow/adapters/checkpoint_hooks.py::CheckpointHooks` |
| `walk._utcnow()` for `saved_at` | the `wall_clock` `Clock` injected into `CheckpointService` |
| `deps.store.save_checkpoint` | the `CheckpointJournal` port, with the `RunstoreJournal` adapter over `runstore`'s `SaveCheckpoint` (`RunJournal.save_checkpoint`, `StoreRunJournal`, `ClosedRunJournal`) |

## Tests

`E` is `tests/modules/workflow/domain/test_errors.py`; `C` is `tests/modules/workflow/domain/test_checkpoint.py`; `F`
is `tests/modules/workflow/application/logic/test_checkpoint_floor.py`; `S` is
`tests/modules/workflow/application/services/test_checkpoint_service.py`; `H` is
`tests/modules/workflow/adapters/test_checkpoint_hooks.py`; `J` is `tests/modules/workflow/adapters/test_runstore_journal.py`;
`RS` is `tests/modules/runstore/application/test_save_checkpoint.py`; `SJ` is
`tests/modules/runstore/adapters/test_store_run_journal.py`; `CJ` is
`tests/modules/runstore/adapters/test_closed_run_journal.py`; `D` is `tests/modules/workflow/domain/test_run_state.py`.

| `am` test | verdict | `unlit` test | note |
|---|---|---|---|
| `test_parked_names_the_phase_it_stopped_before:71` | moved | `E::test_parked_names_the_phase_it_stopped_before` | also pins that it is not a `RuntimeError` |
| `test_hook_without_a_run_does_nothing:79` | moved | `H::test_hook_without_a_run_does_nothing` | no run, so no writer to look at: the turn ran and nothing raised |
| `test_save_without_a_run_does_nothing:97` | reshaped | `H::test_save_without_a_run_does_nothing` | also with a run and no writer; the agent is never read |
| `test_every_turn_is_checkpointed_before_it_runs:123` | `left` | `H::test_every_turn_is_saved_before_it_runs` | the hook part is proved; the `done` row and the summary are the engine's: card 03.4.6.7 (`e12a99f9`) |
| `test_an_escalation_writes_an_escalated_row:150` | `left` | — | the engine writes the row: card 03.4.6.7 (`e12a99f9`) |
| `test_an_error_outside_a_phase_writes_an_escalated_row:201` | `left` | `H::test_a_hook_error_propagates_out_of_the_run` | the hook half is proved; the `escalated` row is the engine's: card 03.4.6.7 (`e12a99f9`) |
| `test_before_turn_saves_every_turn_and_only_on_pause_parks:233` | `left` | `H::test_a_pause_saves_parked_and_raises_parked_before_the_next_turn` | the hook part is proved; the `stopped` summary is the engine loop's: card 03.4.6.8 (`6215a331`) |
| `test_a_checkpoint_never_reads_the_injected_clock:282` | reshaped | `S::test_a_checkpoint_is_stamped_by_the_wall_clock_never_the_run_clock` | the six phase-row reads are 03.4.6.4's, already pinned |
| `test_an_engine_error_writes_no_after_run_row:307` | `left` | — | card 03.4.6.7 (`e12a99f9`) |
| `test_the_turn_checkpoint_records_the_runners_derived_timeout:359` | `left` | — | the turns' timeouts are compile's and the engine's: card 03.4.6.7 (`e12a99f9`) |
| `test_a_runner_without_timeout_for_keeps_the_declared_timeout:381` | `left` | — | card 03.4.6.7 (`e12a99f9`) |
| `test_an_agent_turn_records_the_highest_attempt_on_disk:453` | moved | `S::test_an_agent_turn_records_the_highest_attempt_on_disk` | |
| `test_an_agent_turn_with_no_attempts_records_floor_zero:461` | moved | `S::test_an_agent_turn_with_no_attempts_records_floor_zero` | |
| `test_a_parked_row_records_the_floor_of_its_queue_head:467` | moved | `S::test_a_parked_row_records_the_floor_of_its_queue_head` | |
| `test_the_turn_in_flight_wins_over_the_queue_head:475` | reshaped | `F::test_floor_turn[the turn in flight wins over the queue head]`, `S::test_no_floor_for_a_turn_the_rule_refuses[an in-flight step]` | |
| `test_a_step_head_records_no_floor:481` | reshaped | `F::test_floor_turn[a step head]`, `S::test_no_floor_for_a_turn_the_rule_refuses[a step head]` | |
| `test_an_unknown_phase_records_no_floor:487` | reshaped | `F::test_floor_turn[an unknown phase]`, `S::test_no_floor_for_a_turn_the_rule_refuses[an unknown phase]` | |
| `test_an_agent_with_no_next_turn_records_no_floor:494` | reshaped | `F::test_floor_turn[no next turn, turn, no next turn, parked]`, `S::test_no_floor_for_a_turn_the_rule_refuses[no next turn, turn, no next turn, parked]` | the same 2 rows |
| `test_after_run_rows_record_no_floor:501` | moved | `S::test_after_run_rows_record_no_floor[done, escalated]` | the rule's half is `F::test_floor_turn[an after-run row, done, an after-run row, escalated]` |
| `test_a_store_without_a_run_records_no_floor:520` | reshaped | `S::test_a_walk_without_a_run_records_no_floor` | "a store with no `run_id`" is a `CheckpointService` built with `run=None` |
| `test_a_matching_adoption_is_carried_unchanged:529` | moved | `S::test_a_matching_adoption_is_carried_unchanged` | also pins that `deps.adopt` is the same object after the save |
| `test_a_non_matching_adoption_is_recomputed:547` | moved | `S::test_a_non_matching_adoption_is_recomputed[another loop, another phase]` | the same 2 rows |

## Added

- `C::test_next_turn_of_a_state`, `C::test_a_turn_without_its_phase_is_a_key_error`,
  `C::test_a_checkpoint_record_is_frozen`: the next-turn rule and the record, on their own.
- `F::test_an_after_run_row_never_reads_the_state`: a `done` row does not look at the state.
- `S::test_a_gap_stops_the_attempt_count`: the floor counts attempt folders in a row only.
- `S::test_a_walk_without_a_run_ignores_a_carried_adoption`: no run, no floor, even with an adoption for the turn.
- `S::test_a_carried_adoption_stays_for_the_next_save`: the adoption is read, never consumed.
- `S::test_the_record_carries_the_workflow_and_the_state`, `S::test_a_busy_journal_propagates`.
- `H::test_save_hands_the_writer_the_agents_state`, `H::test_an_agent_not_tagged_subtask_is_not_saved`,
  `H::test_a_pause_with_no_writer_still_parks`, `H::test_on_pause_without_a_run_does_nothing`,
  `H::test_a_pause_with_no_turn_to_run_is_an_engine_error`, `H::test_a_restored_turn_in_flight_is_the_one_parked_before`,
  `H::test_a_hook_error_propagates_out_of_the_run`, `H::test_a_failed_parked_save_propagates_instead_of_parked`.
- `J::test_a_checkpoint_is_sent_as_a_save_checkpoint_command`, `J::test_an_adoption_has_the_floor_entrys_fields`, and
  the `a checkpoint` rows of `J::test_a_recorded_write_returns_nothing`, `J::test_a_busy_refusal_is_journal_busy` and
  `J::test_any_other_refusal_is_an_engine_error`.
- `RS::test_save_checkpoint_result`, `RS::test_a_type_error_from_the_journal_propagates`.
- `SJ::test_a_checkpoint_is_handed_to_the_store`, `SJ::test_a_floor_entry_has_the_turn_floors_fields`, and the
  `a checkpoint` row of `SJ::test_a_busy_store_error_propagates_as_the_same_object`.
- `CJ::test_the_closed_journal_refuses_every_write[a checkpoint]`.
- `D::test_run_deps_start_with_no_adoption` also pins `checkpoints is None`.
```

- [ ] **Step 2: Close `test_state.md` Finding 1 and update `test_checkpoints.md` Finding 1**

In `docs/project/engine-test-map/test_state.md`, replace Finding 1 (the three lines from `1. **No test proves that` to `an `Adoption` from a saved floor.`) with:

```markdown
1. **That `Adoption`'s fields are runstore's `TurnFloor`'s is proved through `FloorEntry`.** `workflow` may not import
   runstore's `domain/`, and `TurnFloor` is not in runstore's `contract/`; runstore's published `FloorEntry` stands
   between them. `tests/modules/workflow/adapters/test_runstore_journal.py::test_an_adoption_has_the_floor_entrys_fields`
   pins `Adoption` against `FloorEntry`, and
   `tests/modules/runstore/adapters/test_store_run_journal.py::test_a_floor_entry_has_the_turn_floors_fields` pins
   `FloorEntry` against `TurnFloor`. Closed by card `3a6bd80f`.
```

In `docs/project/engine-test-map/test_checkpoints.md`, replace Finding 1 (the three lines from `1. No production code uses `DbCheckpoints` yet` to `the card that first uses it adds one. None, by design.`) with:

```markdown
1. No production code uses `DbCheckpoints` directly: in `am` its callers are `store/writer.py` and the runtime. The
   store's checkpoint write is reached through `runstore`'s `RunJournal.save_checkpoint` (`StoreRunJournal`) over
   `DbRunStore.save_checkpoint` (card `3a6bd80f`); `DbCheckpoints` has no port of its own. None, by design.
```

- [ ] **Step 3: Add the deviation sections**

In `docs/project/engine-deviations.md`, in the section `## \`next_attempt\` counts attempt folders only`, insert after the `- **\`unlit\`.**` bullet (before `- **Differs from.**`):

```markdown
- **Second user.** The checkpoint floor (`CheckpointService.save`) counts a phase's attempts by the same rule:
  `next_attempt` less one.
```

Append at the end of the file:

```markdown

## Checkpoints are saved through `runstore`'s contract

- **`am`.** `runtime/checkpoint.py`'s `save` calls `deps.store.save_checkpoint` on the run's store object.
- **`unlit`.** `CheckpointService` (`unlit/modules/workflow/application/services/checkpoint_service.py`) writes through
  the `CheckpointJournal` port, whose adapter `RunstoreJournal.save_checkpoint` sends `runstore`'s `SaveCheckpoint`;
  a `StoreBusyError` refusal is `JournalBusy`, any other refusal an `EngineError`; a process with no run refuses
  (`NoRunOpenError`, from `ClosedRunJournal`).
- **Differs from.** `am`'s `runtime/checkpoint.py:50-63`. The `unlit` pins are
  `tests/modules/workflow/adapters/test_runstore_journal.py::test_a_checkpoint_is_sent_as_a_save_checkpoint_command`
  and `tests/modules/runstore/application/test_save_checkpoint.py::test_save_checkpoint_result`.
- **Commit.** `@T1@`, `@T5@`.
- **Milestone 5.** The rows written are the same.

## `Parked` names the turn in flight when there is one

- **`am`.** `on_pause` reads `queue[0]` only. An agent restored with a turn in flight (`Agent.from_dict` keeps
  `current_turn`) and paused before it runs is parked "before" the queue's next phase, the wrong one, or raises
  `IndexError` when its queue is empty.
- **`unlit`.** `on_pause` (`unlit/modules/workflow/adapters/checkpoint_hooks.py`) names the next turn by the same rule as
  the floor, `NextTurn.of`: the turn in flight, else the queue head. With no turn at all it raises
  `EngineError("paused with no turn to run")` after the save.
- **Differs from.** `am`'s `runtime/checkpoint.py:104-113`; no `am` test covers it. The `unlit` pins are
  `tests/modules/workflow/adapters/test_checkpoint_hooks.py::test_a_restored_turn_in_flight_is_the_one_parked_before`
  and `tests/modules/workflow/adapters/test_checkpoint_hooks.py::test_a_pause_with_no_turn_to_run_is_an_engine_error`.
- **Commit.** `@T6@`.
- **Milestone 5.** The replay need expect nothing: no recording under `tests/scenario/recordings/` holds a `"parked"`
  row.

## The checkpoint's wall clock is injected

- **`am`.** `save` reads `walk._utcnow()` for `saved_at`.
- **`unlit`.** `CheckpointService` is given a second `Clock`, `wall_clock`, separate from the run's `clock`, and reads it
  once per save; the run's `clock` is never called. In production it is `unlit.infra.clock.SystemClock`, the same
  stamp.
- **Differs from.** `am`'s `runtime/checkpoint.py:61`. The `unlit` pin is
  `tests/modules/workflow/application/services/test_checkpoint_service.py::test_a_checkpoint_is_stamped_by_the_wall_clock_never_the_run_clock`.
- **Commit.** `@T4@`.
- **Milestone 5.** The replay need expect nothing.

## The hooks reach the run's writer through `RunDeps.checkpoints`

- **`am`.** The hooks read `deps.store`, `deps.workflow` and `paths` directly.
- **`unlit`.** The hooks hand the agent's state to `deps.checkpoints`, the run's `CheckpointService`; a run with no
  writer (`checkpoints` `None`) saves nothing but still parks. They are static members of `CheckpointHooks`
  (`save`, `before_turn`, `on_pause`), because the profile's `adapters/` holds classes, not bare functions.
- **Differs from.** `am`'s `runtime/checkpoint.py:50-113`. The `unlit` pins are
  `tests/modules/workflow/adapters/test_checkpoint_hooks.py::test_save_without_a_run_does_nothing` and
  `tests/modules/workflow/adapters/test_checkpoint_hooks.py::test_a_pause_with_no_writer_still_parks`.
- **Commit.** `@T6@`.
- **Milestone 5.** The replay need expect nothing.
```

- [ ] **Step 4: Fill in the commit hashes**

Run (from the repository root):

```bash
T1=$(git log --format=%h -1 --grep='^feat(runstore): save a checkpoint')
T4=$(git log --format=%h -1 --grep='^feat(workflow): CheckpointService saves a checkpoint')
T5=$(git log --format=%h -1 --grep='^feat(workflow): RunstoreJournal saves checkpoints')
T6=$(git log --format=%h -1 --grep='^feat(workflow): the checkpoint hooks')
echo "$T1 $T4 $T5 $T6"
sed -i "s/@T1@/$T1/g; s/@T4@/$T4/g; s/@T5@/$T5/g; s/@T6@/$T6/g" docs/project/engine-deviations.md
grep -c '@T[0-9]@' docs/project/engine-deviations.md
```

Expected: four non-empty short hashes echoed, and `grep -c` prints `0`.

- [ ] **Step 5: Check the recordings hold no parked row**

Run: `grep -rl '"parked"' tests/scenario/recordings || echo none`
Expected: `none`. (If a file is listed, change the second section's `Milestone 5.` bullet to name that file and say the replay must expect the parked phase named by `NextTurn.of`.)

- [ ] **Step 6: Run the meta-tests and the gates**

Run: `uv run pytest -q tests/architecture/test_map_rows_name_real_tests.py tests/architecture/test_findings_name_their_closing.py tests/architecture/test_no_wall_clock.py`
Expected: all PASS.

Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green.

- [ ] **Step 7: Commit**

```bash
git add docs/project/engine-test-map/test_checkpoint.md docs/project/engine-test-map/test_state.md docs/project/engine-test-map/test_checkpoints.md docs/project/engine-deviations.md
git commit -m "docs: map am's test_checkpoint.py; record the checkpoint deviations; close test_state.md Finding 1"
```

---

## Final report (for the engineer's last message)

State, in the card's final report, that **`runstore`'s contract gained a checkpoint write** (`SaveCheckpoint`,
`CheckpointEntry`, `FloorEntry`, `SaveCheckpointResult`, `RunstoreController.save_checkpoint`), because the card says
"through `runstore`'s contract" and that contract had no checkpoint write before.
<!-- task-pipeline: validated -->
