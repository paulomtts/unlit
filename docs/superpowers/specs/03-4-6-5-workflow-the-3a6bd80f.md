# 03.4.6.5 workflow: the checkpoint hooks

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

## 1. What this card delivers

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

## 2. Out of scope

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

## 3. Placement (checked with `uv run xarch where`; re-run before creating each file)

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

## 4. Behaviour: `workflow`

### 4.1 `Parked` (`domain/errors.py`)

```python
class Parked(Exception):
    def __init__(self, before_phase: str) -> None: ...
```

`before_phase` as given; `str(error) == f"stopped before {before_phase}"`; a subclass of `Exception` (not
`RuntimeError`, as `am`: the engine distinguishes it from failures by its class, not by a base). Docstring: the run's
stop parked the subtask before the phase `before_phase`; nothing of that phase ran.

### 4.2 `domain/checkpoint.py`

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

### 4.3 `floor_turn` (`application/logic/checkpoint_floor.py`)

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

### 4.4 `CheckpointJournal` (`application/ports/checkpoint_journal.py`)

```python
class CheckpointJournal(Protocol):
    def save_checkpoint(self, card_id: str, checkpoint: CheckpointRecord) -> None: ...
```

Docstring (contract only): save `checkpoint` as the next checkpoint of the card `card_id` in the run this process
holds. `JournalBusy` when the journal gave up after its own retries (nothing was written); any other error propagates.

### 4.5 `CheckpointService` (`application/services/checkpoint_service.py`)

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

### 4.6 `RunDeps.checkpoints` (`domain/run_state.py`)

A new field, last, `checkpoints: Any = None`, with the attribute docstring: "The run's checkpoint writer: an object with
`save(deps, state, reason)`, the run's `CheckpointService`; `None` writes no checkpoint." Typed `Any` because `domain/`
may not name an application service (as `workflow` and `store` already are). The class docstring's list of what the
compiled tools read gains "checkpoint writer". `RunDeps.store` is not used by this card and stays as it is.

### 4.7 The hooks (`adapters/checkpoint_hooks.py`)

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

### 4.8 `RunstoreJournal.save_checkpoint` (`adapters/runstore_journal.py`)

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

## 5. Behaviour: `runstore` gains saving a checkpoint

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

## 6. Tests

Names are suggestions; the meaning is fixed. No test asserts on the wall clock, sleeps, reaches a private name,
skips or `xfail`s; nothing waits on a deadline. Shared data from `am` `test_checkpoint.py:30-34`:
`RUN_ID = "run-2026-09-26-02"`, `STORY_ID = "a6c7bff3"`, `CARD_ID = "921ed349"`,
`FIXED = datetime(2026, 9, 26, tzinfo=UTC)`; a subtask value satisfying `SubtaskFacts` with `card_id=CARD_ID`,
`branch=f"m6/task-checkpoint-every-turn-{CARD_ID}"`, `base_branch="m6/story-base"`, `worktree_path=Path("/w")`;
`RUN_FOLDER = Path("/d/unlit/runs") / RUN_ID`; the floor workflow `Workflow("floors", (AgentPhase("explore",
"explorer", (), None), Step("commit", commit)))` (build `AgentPhase`/`Step` as `domain/phases.py` requires); a turn as a
saved state holds it: `turn(phase, loop=0) = {"kwargs": {"phase": phase, "loop": loop}}`.

### 6.1 `tests/modules/workflow/domain/test_errors.py` (unit, edit)

- `test_parked_names_the_phase_it_stopped_before` (`am`:71): `Parked("b")` is an `Exception`, `.before_phase == "b"`,
  `str == "stopped before b"`.

### 6.2 `tests/modules/workflow/domain/test_checkpoint.py` (unit)

- `test_next_turn_of_a_state` table: current turn set → it (even with a queue); no current turn → queue head; neither
  → `None`; keys missing → `None`; `current_turn: None` with a queue → the queue head.
- `test_a_turn_without_its_phase_is_a_key_error`.
- `test_a_checkpoint_record_is_frozen` (assigning a field raises `FrozenInstanceError`).

### 6.3 `tests/modules/workflow/application/logic/test_checkpoint_floor.py` (unit)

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

### 6.4 `tests/modules/workflow/application/services/test_checkpoint_service.py` (integration)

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

### 6.5 `tests/modules/workflow/adapters/test_checkpoint_hooks.py` (unit: real `pygents`, a stub writer)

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

### 6.6 `tests/modules/workflow/adapters/test_runstore_journal.py` (unit, edit)

Following the file's existing stub of `_Runstore`'s methods:

- `test_a_checkpoint_is_sent_as_a_save_checkpoint_command`: parametrized floor `None` / `Adoption("explore", 1,
  RUN_ID, 2)` → the stub received `SaveCheckpoint(CARD_ID, CheckpointEntry(..., FloorEntry("explore", 1, RUN_ID, 2) or
  None))`.
- `test_a_refused_checkpoint_raises`: `RecordRefused("StoreBusyError", "m")` → `JournalBusy("m")`;
  `RecordRefused("NoRunOpenError", "m")` → `EngineError` with text `"the run journal refused the write: NoRunOpenError:
  m"`.
- `test_an_adoption_has_the_floor_entrys_fields` (closes `test_state.md` Finding 1, workflow side):
  `[(f.name, f.type) for f in fields(Adoption)] == [(f.name, f.type) for f in fields(FloorEntry)]`.

### 6.7 `runstore` tests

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

### 6.8 `tests/modules/workflow/domain/test_run_state.py` (unit, edit)

`test_run_deps_start_with_no_adoption` also asserts `first.checkpoints is None` (a strengthening; nothing loosened).

## 7. Deviations (`docs/project/engine-deviations.md`, one section each, in the file's style, with the commit)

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

## 8. The test map `docs/project/engine-test-map/test_checkpoint.md` (new)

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

## 9. Error paths, summed up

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

## 10. Gates

`uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`, all green. The three meta-tests (map rows name
real tests, findings name their closing, no wall clock) run inside the first.
