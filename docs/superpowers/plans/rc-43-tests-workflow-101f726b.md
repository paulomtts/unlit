# RC.43 tests(workflow): checkpoint_service, docs_backfill_service run the real code — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** `services/test_checkpoint_service.py` and `services/test_docs_backfill_service.py` run `CheckpointService` and `DocsBackfillService` over the real run journal, real attempt folders, real run records and real scratch of a `wired(...)` program in the sandbox, with their ids kept or named under `Dropped:`.

**Architecture:** Each test builds a wired program (`tests/modules/workflow/application/wired.py`). The checkpoint tests hold a real run with `running(w, RUN_ID)` (kept open for the test by an `ExitStack` fixture), make the attempt folders under the run's real folder, build `CheckpointService` from `w.app.ports.workflow.journal` / `.dispatch_files` and the wired clock, and read every save back through `w.app.ports.runs.records.run_checkpoint(...)` in place of the `Mock(spec=CheckpointJournal)`. The backfill tests build `DocsBackfillService` over `Scratched(w.fakes.git)` (already in `services/docs_commit_answers.py`, used by RC.42), the real `w.app.ports.workflow.scratch` (`TempScratch`) and `w.fakes.clock`; `FakeScratch`'s `hold`/`release` journal becomes a check that each real scratch file existed while git read it and is gone afterwards.

**Tech Stack:** Python 3.13, pytest, `uv`, `ruff`, `xarch`.

**Spec:** this flow has no spec file. The card is the brief; the milestone spec and plan live on the local branch `docs/real-code-tests-spec` (commit `f649c345`):
`git show docs/real-code-tests-spec:docs/superpowers/specs/2026-12-09-real-code-tests-design.md` (sections 4, 5, 7, 8) and
`git show docs/real-code-tests-spec:docs/superpowers/plans/2026-12-09-real-code-tests.md` (Story F, Task 43, "The migration recipe").

### The card's work (prepended as the spec of this plan)

- Files (`tests/modules/workflow/application/`): `services/test_checkpoint_service.py`, `services/test_docs_backfill_service.py` (500 lines).
- Deliverable: the files run the real code over `wired(...)`, ids kept or named under `Dropped:`; a fake or helper with no user left is deleted with its port test and its `LEGACY_WORKFLOW` entry.
- The migration recipe, steps 1–9: record the ids; read; swap the wiring (`wired`, paths under `SANDBOX`); see each test fail for the right reason (flip one row per outcome); move assertions off own-code fakes onto the result, a real read, or an edge fake; inject failures at the edge or as a real sandbox condition, drop by name what cannot survive; delete what nothing names; check (`--durations=10`, collect-only diff, `tests/architecture`); gates and commit.
- "An assertion on a mocked journal becomes a read of the recorded run."

### What the code says (code wins over the card)

- The ids before: 57 (`test_checkpoint_service.py` 20, `test_docs_backfill_service.py` 37). After: 58.
- **One id is dropped:** `test_checkpoint_service.py::test_a_busy_journal_propagates`. Its `JournalBusy` came from a mock's `side_effect`; the real journal answers busy only after SQLite contention outlasts the store's wall-clock retry deadline, which no edge fake reaches. It is `moved to tests/modules/workflow/adapters/test_runstore_journal.py::test_a_busy_refusal_is_journal_busy[a checkpoint]` (the same move an earlier Story F card made for the walk's busy row). The propagation of a real journal error is pinned by one new test, `test_a_save_outside_a_held_run_propagates_the_journals_refusal` (the real `NoRunOpenError` refusal, as `EngineError`).
- **One test is added:** `test_a_carried_adoption_whose_source_run_is_not_recorded_is_recomputed` builds the service with `recorded=w.app.ports.workflow.recorded`, as `bootstrap/` does, over a source run the store never recorded. The other rows build it without `recorded` (the constructor's default `None`), exactly as the old rig did, so their carried adoption is adoptable without a recorded source run.
- The real journal saves only "in the run this process holds": every checkpoint test holds `RUN_ID` with `running(w, RUN_ID)`, the two "without a run" rows included (they give the service `run=None`, as before).
- The run records give the latest checkpoint of a card only (`run_checkpoint`), with its `seq`. "Exactly one written" becomes "latest `seq == 0`". `test_a_carried_adoption_stays_for_the_next_save` reads after each save (`seq` 0, then 1).
- The wired `FakeClock` is shared with the run store (the hold reads it), so wall-clock reads are counted as the difference across the `save` calls.
- The backfill service never touches the worktree on disk (git is all `FakeGitPort`), so `WT` stays `docs_commit_answers.WT` (`/abs/wt`), as in `test_docs_commit_service.py`; no path is moved into the sandbox.
- The real `TempScratch` makes `<system temp>/unlit-docs-commit-<random>/commit` and removes the folder on leaving; `Scratched` passes the `hash-object` to `FakeGitPort` as `SCRATCH`, so every `calls` table stays as it is.
- `wired.py` and `docs_commit_answers.py` already have everything; no keyword or helper is added to them. The only new helper is the test-local `GitPort` pass-through `Overlap` in `test_docs_backfill_service.py`.
- Fakes after this card: `FakeScratch` keeps users (`test_docs_commit_service.py`, `declared_workflows.py`, `ports/test_scratch.py`); `FakeDispatchFiles` keeps users (`helpers.py`, `test_agent_runner.py`, `test_step_runner.py`, `ports/test_dispatch_files.py`); `Mock(spec=CheckpointJournal)` keeps a user (`helpers.py`), so `CheckpointJournal` stays in `LEGACY_MOCKS`. **Nothing is deleted**; `tests/architecture/test_fakes_are_edges.py` is not touched.
- `docs/project/engine-test-map/test_checkpoint.md` line 68 names `S::test_a_busy_journal_propagates` under "Added"; it is updated to the two new tests.
- The checkpoint tests take about 0.4 s each (the wired app and a real run hold), under the 1 s bar; the file runs in about 9 s.

## Global Constraints

- Tests run real code and fake only the edges (spec 4.1: `FakeClock`, `FakeIdSource`, `FakeSleeper`, `FakePolls`, `FakeGitPort`, `FakeCommandRunner`, `FakeProcessLauncher`, `FakeProbeRunner`, `FakeDetacher`, `FakeProcesses`, plus `Mock(spec=Reexec)`). Disk and SQLite are real, in the sandbox. No fake is added for `unlit`'s own code, disk or SQLite. (`Scratched` and `Overlap` are pass-throughs over the `FakeGitPort` edge; `RunClock` is the `RunDeps.clock` callable the service must never call, not a fake of a port.)
- No `#` comments in `unlit/` or `tests/`; tool directives (`# noqa`, `# type: ignore`, `# pragma:`) stay. Docstrings state the contract only.
- A test keeps its path, its function name and its row ids. An id that goes is named in the commit body under `Dropped:` as `<id>: fake-only` or `<id>: moved to <test id>`.
- A row of `docs/project/engine-test-map/` that names a renamed or removed test is updated in the same card.
- No test outside `tests/scenario/` reads or asserts on the wall clock.
- `tests/scenario/`, `tests/soak/`, `tests/acceptance/`, `tests/fakes/edges.py`, `tests/fakes/scripted_agent.py`, `architecture/unlit/unlit.yaml` and `tests/architecture/test_rules.py` are not edited. Never loosen a guard, gate or test.
- Run `uv run xarch where <path>` before creating any file (no file is created in this card).
- No private name or personal path in code, tests or docs.
- A card starts no run, pushes nothing.
- Gates, all green at the end: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`.
- Stop a stuck test with `timeout 300 uv run pytest ...`; never `pkill`/`killall`.

## Review Focus

1. **A floor counted from folders the real run does not own.** The attempt folders must be made under the real run folder `running(...)` yields, at `<run folder>/<CARD_ID>/explore.<n>`; folders made anywhere else leave every floor at 0. Pinned: `test_an_agent_turn_records_the_highest_attempt_on_disk` expects floor 2 and `test_an_agent_turn_with_no_attempts_records_floor_zero` floor 0; Task 1 Step 4 flips the first.
2. **A carried adoption the program would not carry.** `bootstrap/` builds the service with `recorded`; a carried floor whose source run the store does not hold must be recomputed, or the next resume adopts nothing. Pinned: the new `test_a_carried_adoption_whose_source_run_is_not_recorded_is_recomputed` (Task 1); Step 4 shows it fails with `recorded` left out.
3. **A save with no held run.** The real journal refuses it; the service must not swallow that. Pinned: the new `test_a_save_outside_a_held_run_propagates_the_journals_refusal` (Task 1) asserts the whole `EngineError` text.
4. **A scratch file left behind, or read after release.** `TempScratch` removes each folder on leaving. Pinned: `test_backfill` asserts every held path is a `commit` that no longer exists, including the `hash-object` failure row; `test_each_scratch_file_is_released_before_the_next_is_held` asserts each file existed during its git call and every earlier one was gone, in three distinct folders (Task 2).
5. **A wall-clock read counted for the wrong holder.** The run hold reads the same `FakeClock`; a test that asserted the absolute `reads` would pass or fail for the store's reasons. Pinned: the checkpoint clock assertions count the difference across `save` only (Task 1); the backfill tests hold no run, so `reads` there is the service's alone and stays 0 or 1 (Task 2).

---

### Task 1: `test_checkpoint_service.py` runs the real journal, attempt folders and run records

**Files:**
- Modify: `tests/modules/workflow/application/services/test_checkpoint_service.py` (whole file)
- Modify: `docs/project/engine-test-map/test_checkpoint.md:68`
- Read only: `unlit/modules/workflow/application/services/checkpoint_service.py`, `unlit/modules/workflow/adapters/runstore_journal.py`, `unlit/modules/runs/application/ports/run_records.py:101-105`, `tests/modules/workflow/application/wired.py` (`wired`, `running`), `tests/modules/workflow/application/task_walk.py:233-252` (`saved`, the same read)

**Interfaces:**
- Consumes: `wired(now=...) -> Wired`; `running(w: Wired, run_id: str) -> ContextManager[RunPlace]`; `Wired.app.ports.workflow.journal` / `.dispatch_files` / `.recorded`; `Wired.app.ports.runs.records.run_checkpoint(run_id, card_id) -> RunCheckpoint | None` (fields `seq`, `workflow`, `digest`, `reason`, `agent`, `saved_at`, `floor` with `phase`, `loop`, `source_run`, `floor`); `Wired.fakes.clock: FakeClock` (`reads`).
- Produces: nothing other tasks use. Test-local: fixture `stack`, `a_rig(stack, *, folders=(), run=True, adopt=None, recorded=False) -> Rig`, `latest(rig) -> tuple[int, CheckpointRecord]`, `the_one_written(rig) -> CheckpointRecord`.

- [ ] **Step 1: Record the ids**

Run: `uv run pytest --collect-only -q tests/modules/workflow/application/services/test_checkpoint_service.py tests/modules/workflow/application/services/test_docs_backfill_service.py > /tmp/before.txt; tail -1 /tmp/before.txt`
Expected: `57 tests collected`.

- [ ] **Step 2: Read**

Read `test_checkpoint_service.py`. It reaches `Mock(spec=CheckpointJournal)` (asserted through `journal.save_checkpoint.call_args_list`), `FakeDispatchFiles` (the attempt folders) and `FakeClock` (edge, kept). Run `uv run xarch where tests/modules/workflow/application/services/test_checkpoint_service.py`; it may import `bootstrap/`, `tests/fakes/` and `tests/modules/workflow/`.

- [ ] **Step 3: Swap the wiring (write the file)**

Replace the whole file with:

```python
"""Integration: `CheckpointService` over the real run journal of a run held in the sandbox, the run's real attempt
folders and the wired clock; each save read back through the real run records."""

from collections.abc import Iterator
from contextlib import ExitStack
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

import pytest

from tests.fakes.fake_clock import FakeClock
from tests.modules.workflow.application.wired import Wired, running, wired
from unlit.modules.workflow.application.services.attempt_service import AttemptService
from unlit.modules.workflow.application.services.checkpoint_service import CheckpointService
from unlit.modules.workflow.domain.adoption import Adoption
from unlit.modules.workflow.domain.checkpoint import CheckpointRecord
from unlit.modules.workflow.domain.errors import EngineError
from unlit.modules.workflow.domain.phases import AgentPhase, Step, Workflow
from unlit.modules.workflow.domain.run_state import RunDeps

RUN_ID = "run-2026-09-26-02"
STORY_ID = "a6c7bff3"
CARD_ID = "921ed349"
FIXED = datetime(2026, 9, 26, tzinfo=UTC)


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
    return Path(CARD_ID) / f"explore.{n}"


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
    w: Wired
    wall: FakeClock
    run_clock: RunClock
    deps: RunDeps


@pytest.fixture
def stack() -> Iterator[ExitStack]:
    with ExitStack() as held:
        yield held


def a_rig(stack, *, folders=(), run=True, adopt=None, recorded=False):
    w = wired(now=FIXED)
    place = stack.enter_context(running(w, RUN_ID))
    for each in folders:
        (place.folder / each).mkdir(parents=True)
    ports = w.app.ports.workflow
    run_clock = RunClock()
    service = CheckpointService(
        journal=ports.journal, attempts=AttemptService(ports.dispatch_files), wall_clock=w.fakes.clock,
        run=place if run else None, **({"recorded": ports.recorded} if recorded else {}),
    )
    deps = RunDeps(workflow=FLOORS, store=None, story_id=STORY_ID, subtask=SUBTASK, agent_runner=None, clock=run_clock,
                   adopt=adopt)
    return Rig(service, w, w.fakes.clock, run_clock, deps)


def latest(rig) -> tuple[int, CheckpointRecord]:
    found = rig.w.app.ports.runs.records.run_checkpoint(RUN_ID, CARD_ID)
    assert found is not None
    floor = found.floor
    return found.seq, CheckpointRecord(
        found.workflow, found.digest, found.reason, dict(found.agent), found.saved_at,
        None if floor is None else Adoption(floor.phase, floor.loop, floor.source_run, floor.floor),
    )


def the_one_written(rig) -> CheckpointRecord:
    seq, record = latest(rig)
    assert seq == 0
    return record


def test_an_agent_turn_records_the_highest_attempt_on_disk(stack):
    rig = a_rig(stack, folders=[explore(1), explore(2)])

    rig.service.save(rig.deps, current("explore", 0), "turn")

    assert the_one_written(rig).floor == Adoption("explore", 0, RUN_ID, 2)


def test_an_agent_turn_with_no_attempts_records_floor_zero(stack):
    rig = a_rig(stack)

    rig.service.save(rig.deps, current("explore", 0), "turn")

    assert the_one_written(rig).floor == Adoption("explore", 0, RUN_ID, 0)


def test_a_gap_stops_the_attempt_count(stack):
    rig = a_rig(stack, folders=[explore(1), explore(3)])

    rig.service.save(rig.deps, current("explore", 0), "turn")

    assert the_one_written(rig).floor == Adoption("explore", 0, RUN_ID, 1)


def test_a_parked_row_records_the_floor_of_its_queue_head(stack):
    rig = a_rig(stack, folders=[explore(1)])

    rig.service.save(rig.deps, {"current_turn": None, "queue": [turn("explore", 1), turn("commit", 1)]}, "parked")

    record = the_one_written(rig)
    assert (record.reason, record.floor) == ("parked", Adoption("explore", 1, RUN_ID, 1))


@pytest.mark.parametrize("state, reason", [
    pytest.param({"current_turn": turn("commit"), "queue": [turn("explore")]}, "turn", id="an in-flight step"),
    pytest.param({"current_turn": None, "queue": [turn("commit")]}, "parked", id="a step head"),
    pytest.param(current("gone"), "turn", id="an unknown phase"),
    pytest.param({"current_turn": None, "queue": []}, "turn", id="no next turn, turn"),
    pytest.param({"current_turn": None, "queue": []}, "parked", id="no next turn, parked"),
])
def test_no_floor_for_a_turn_the_rule_refuses(stack, state, reason):
    rig = a_rig(stack, folders=[explore(1), explore(2)])

    rig.service.save(rig.deps, state, reason)

    record = the_one_written(rig)
    assert (record.reason, record.floor) == (reason, None)


@pytest.mark.parametrize("reason", [pytest.param("done", id="done"), pytest.param("escalated", id="escalated")])
def test_after_run_rows_record_no_floor(stack, reason):
    rig = a_rig(stack, folders=[explore(1), explore(2)])

    rig.service.save(rig.deps, current("explore"), reason)

    record = the_one_written(rig)
    assert (record.reason, record.floor) == (reason, None)


def test_a_walk_without_a_run_records_no_floor(stack):
    rig = a_rig(stack, folders=[explore(1), explore(2)], run=False)

    rig.service.save(rig.deps, current("explore"), "turn")

    assert the_one_written(rig).floor is None


def test_a_walk_without_a_run_ignores_a_carried_adoption(stack):
    adoption = Adoption("explore", 0, "run-earlier", 7)
    rig = a_rig(stack, run=False, adopt=adoption)

    rig.service.save(rig.deps, current("explore", 0), "turn")

    assert (the_one_written(rig).floor, rig.deps.adopt) == (None, adoption)


def test_a_matching_adoption_is_carried_unchanged(stack):
    adoption = Adoption("explore", 1, "run-earlier", 7)
    rig = a_rig(stack, folders=[explore(1), explore(2)], adopt=adoption)

    rig.service.save(rig.deps, current("explore", 1), "turn")

    assert the_one_written(rig).floor == Adoption("explore", 1, "run-earlier", 7)
    assert rig.deps.adopt is adoption


def test_a_carried_adoption_stays_for_the_next_save(stack):
    adoption = Adoption("explore", 1, "run-earlier", 7)
    rig = a_rig(stack, folders=[explore(1), explore(2)], adopt=adoption)
    reads = rig.wall.reads

    rig.service.save(rig.deps, current("explore", 1), "turn")
    first = latest(rig)
    rig.service.save(rig.deps, current("explore", 1), "turn")
    second = latest(rig)

    assert [(seq, record.floor) for seq, record in (first, second)] == [(0, adoption), (1, adoption)]
    assert (rig.deps.adopt is adoption, rig.wall.reads - reads) == (True, 2)


@pytest.mark.parametrize("adoption", [
    pytest.param(Adoption("explore", 0, "run-earlier", 7), id="another loop"),
    pytest.param(Adoption("commit", 1, "run-earlier", 7), id="another phase"),
])
def test_a_non_matching_adoption_is_recomputed(stack, adoption):
    rig = a_rig(stack, folders=[explore(1), explore(2)], adopt=adoption)

    rig.service.save(rig.deps, current("explore", 1), "turn")

    assert the_one_written(rig).floor == Adoption("explore", 1, RUN_ID, 2)
    assert rig.deps.adopt is adoption


def test_a_carried_adoption_whose_source_run_is_not_recorded_is_recomputed(stack):
    adoption = Adoption("explore", 1, "run-earlier", 7)
    rig = a_rig(stack, folders=[explore(1), explore(2)], adopt=adoption, recorded=True)

    rig.service.save(rig.deps, current("explore", 1), "turn")

    assert the_one_written(rig).floor == Adoption("explore", 1, RUN_ID, 2)
    assert rig.deps.adopt is adoption


def test_a_checkpoint_is_stamped_by_the_wall_clock_never_the_run_clock(stack):
    rig = a_rig(stack)
    reads = rig.wall.reads

    rig.service.save(rig.deps, current("explore"), "turn")

    assert (the_one_written(rig).saved_at, rig.wall.reads - reads, rig.run_clock.calls) == (FIXED, 1, 0)


def test_the_record_carries_the_workflow_and_the_state(stack):
    rig = a_rig(stack)
    state = {"name": "subtask-921ed349", "current_turn": turn("explore"), "queue": [turn("commit")]}

    rig.service.save(rig.deps, state, "turn")

    record = the_one_written(rig)
    assert (record.workflow, record.digest, record.agent, record.reason) == ("floors", FLOORS.digest(), state, "turn")


def test_a_save_outside_a_held_run_propagates_the_journals_refusal():
    w = wired(now=FIXED)
    ports = w.app.ports.workflow
    service = CheckpointService(journal=ports.journal, attempts=AttemptService(ports.dispatch_files),
                                wall_clock=w.fakes.clock, run=None)
    deps = RunDeps(workflow=FLOORS, store=None, story_id=STORY_ID, subtask=SUBTASK, agent_runner=None, clock=RunClock())

    with pytest.raises(EngineError) as caught:
        service.save(deps, current("explore"), "turn")

    assert str(caught.value) == (
        "the run journal refused the write: NoRunOpenError: this process holds no run to record into: a run's records"
        " are written by the process that runs it"
    )
```

Run: `timeout 300 uv run pytest -q tests/modules/workflow/application/services/test_checkpoint_service.py`
Expected: `21 passed`.

- [ ] **Step 4: See each test fail for the right reason**

Flip, one at a time, run, read the failure, put it back:
1. In `test_an_agent_turn_records_the_highest_attempt_on_disk`, change `folders=[explore(1), explore(2)]` to `folders=[]`. Run `-k highest_attempt_on_disk`. Expected: FAIL, `Adoption(... floor=0) == Adoption(... floor=2)` (the real folders decide the floor).
2. In `test_a_carried_adoption_whose_source_run_is_not_recorded_is_recomputed`, delete `, recorded=True`. Run `-k not_recorded`. Expected: FAIL, the saved floor is the carried `Adoption(... 'run-earlier', floor=7)`, not `Adoption(... 'run-2026-09-26-02', floor=2)`.
3. In `test_no_floor_for_a_turn_the_rule_refuses`, change `(reason, None)` to `(reason, Adoption("explore", 0, RUN_ID, 2))`. Run `-k rule_refuses`. Expected: 5 FAIL, each showing the real saved floor `None`.
4. In `test_a_checkpoint_is_stamped_by_the_wall_clock_never_the_run_clock`, change `(FIXED, 1, 0)` to `(FIXED, 0, 0)`. Expected: FAIL showing one wall-clock read by `save`.
5. In `test_a_save_outside_a_held_run_propagates_the_journals_refusal`, change `pytest.raises(EngineError)` to `pytest.raises(KeyError)`. Expected: FAIL with the real `EngineError` naming `NoRunOpenError`.

- [ ] **Step 5: Move the assertions**

Done in Step 3: every `journal.save_checkpoint.call_args_list` read is now `run_checkpoint(RUN_ID, CARD_ID)` through the real run records (`latest`, `the_one_written`); `rig.wall.reads` is the edge `FakeClock`.

- [ ] **Step 6: Failures and cases that do not survive**

`test_a_busy_journal_propagates` is dropped: `Dropped: tests/modules/workflow/application/services/test_checkpoint_service.py::test_a_busy_journal_propagates: moved to tests/modules/workflow/adapters/test_runstore_journal.py::test_a_busy_refusal_is_journal_busy[a checkpoint]`. Its propagation half is pinned on real code by `test_a_save_outside_a_held_run_propagates_the_journals_refusal`.

Update the test map. In `docs/project/engine-test-map/test_checkpoint.md`, replace line 68:

```markdown
- `S::test_the_record_carries_the_workflow_and_the_state`, `S::test_a_busy_journal_propagates`.
```

with:

```markdown
- `S::test_the_record_carries_the_workflow_and_the_state`, `S::test_a_save_outside_a_held_run_propagates_the_journals_refusal`.
- `S::test_a_carried_adoption_whose_source_run_is_not_recorded_is_recomputed`: a carried floor the source run cannot
  back is recomputed from this run.
```

Run: `grep -rn "test_a_busy_journal_propagates" docs tests`
Expected: no line names `test_checkpoint_service.py`'s test (`test_dispatch.md` and `test_walk.md` name other tests whose names only start the same).

- [ ] **Step 7: Delete what nothing names**

Run: `grep -rlw FakeDispatchFiles tests; grep -rln "spec=CheckpointJournal" tests`
Expected: `FakeDispatchFiles` still in `helpers.py`, `test_agent_runner.py`, `test_step_runner.py`, `ports/test_dispatch_files.py` (and its own file, `test_fakes_are_edges.py`); `spec=CheckpointJournal` still in `helpers.py`. Nothing is deleted.

- [ ] **Step 8: Check**

Run: `timeout 300 uv run pytest -q --durations=10 tests/modules/workflow/application/services/test_checkpoint_service.py`
Expected: `21 passed`; each test about 0.4 s, none over 1 s.

Run: `uv run ruff check tests/modules/workflow/application/services/test_checkpoint_service.py`
Expected: `All checks passed!`

Run: `timeout 300 uv run pytest -q tests/architecture`
Expected: all pass (the map rows and `test_fakes_are_edges.py`).

- [ ] **Step 9: Commit**

```bash
git add tests/modules/workflow/application/services/test_checkpoint_service.py docs/project/engine-test-map/test_checkpoint.md
git commit -m "tests(workflow): checkpoint_service runs the real code" \
  -m "CheckpointService is built over the wired app's real run journal and attempt folders, in a run held with running(); each save is read back through the real run records, not a mocked journal. Added: a carried floor whose source run is not recorded is recomputed (recorded given, as bootstrap does); a save outside a held run propagates the journal's real refusal." \
  -m "Dropped: tests/modules/workflow/application/services/test_checkpoint_service.py::test_a_busy_journal_propagates: moved to tests/modules/workflow/adapters/test_runstore_journal.py::test_a_busy_refusal_is_journal_busy[a checkpoint]" \
  -m "FakeDispatchFiles and the CheckpointJournal mock keep users outside this card, so neither is deleted." \
  -m "Plan-Hash: <the plan hash this card's docs commit carries>"
```

(Take the `Plan-Hash` value from the trailer of this plan's `docs:` commit: `git log -1 --format=%B -- docs/superpowers/plans/rc-43-tests-workflow-101f726b.md | grep Plan-Hash`.)

---

### Task 2: `test_docs_backfill_service.py` runs the real scratch

**Files:**
- Modify: `tests/modules/workflow/application/services/test_docs_backfill_service.py` (imports lines 1–56, `HELD` line 62, `ran` line 135, `test_backfill` line 154, `test_each_scratch_file_is_released_before_the_next_is_held` line 164, `test_a_stale_branch_holding_another_branchs_commits_is_refused_and_left_as_it_is` line 242, `test_retire_stale_branch` line 255)
- Read only: `unlit/modules/workflow/application/services/docs_backfill_service.py`, `unlit/modules/workflow/adapters/temp_scratch.py`, `tests/modules/workflow/application/services/docs_commit_answers.py:299-315` (`Scratched`)

**Interfaces:**
- Consumes: `wired(git=..., now=...) -> Wired`; `Wired.app.ports.workflow.scratch: Scratch` (real `TempScratch`); `Wired.fakes.git: FakeGitPort`; `Wired.fakes.clock: FakeClock`; `Scratched(git)` with `held: list[Path]`, `written: list[bytes]` from `docs_commit_answers`.
- Produces: nothing other tasks use. Test-local: `ran(answers, call) -> tuple[object, Wired, Scratched]`, class `Overlap(scratched)` with `alive: list[list[bool]]`.

- [ ] **Step 1: Read**

Read the file. It reaches `FakeScratch` (asserted on `written` and its `hold`/`release` `journal`, once interleaved with `git.calls`), `FakeGitPort` and `FakeClock` (edges, kept). Run `uv run xarch where tests/modules/workflow/application/services/test_docs_backfill_service.py`.

- [ ] **Step 2: Swap the wiring**

Replace lines 1–7:

```python
from datetime import datetime, timezone

import pytest

from tests.fakes.fake_clock import FakeClock
from tests.fakes.fake_git import FakeGitPort
from tests.fakes.fake_scratch import FakeScratch
```

with:

```python
"""Integration: `DocsBackfillService` over `FakeGitPort`, the real scratch and the clock of a wired program; git sees
each scratch file at the fixed `SCRATCH` path through `Scratched`."""
from collections.abc import Sequence
from datetime import datetime, timezone
from pathlib import Path

import pytest
```

In the `docs_commit_answers` import list, insert `    Scratched,` directly after `    C,` (ruff's isort order). After the closing `)` of that import, insert:

```python
from tests.modules.workflow.application.wired import Wired, wired
```

Delete the line:

```python
HELD = [["hold", SCRATCH], ["release", SCRATCH]]
```

Replace `ran`:

```python
def ran(answers: dict, call) -> tuple[object, FakeGitPort, FakeScratch, FakeClock]:
    git = FakeGitPort(answers)
    scratch = FakeScratch()
    clock = FakeClock(NOW)
    try:
        outcome: object = call(DocsBackfillService(git, scratch, clock))
    except (GitError, LookupError) as error:
        outcome = error
    return outcome, git, scratch, clock
```

with:

```python
def ran(answers: dict, call) -> tuple[object, Wired, Scratched]:
    w = wired(git=answers, now=NOW)
    git = Scratched(w.fakes.git)
    try:
        outcome: object = call(DocsBackfillService(git, w.app.ports.workflow.scratch, w.fakes.clock))
    except (GitError, LookupError) as error:
        outcome = error
    return outcome, w, git
```

- [ ] **Step 3: Move the assertions**

Replace the body of `test_backfill`:

```python
    outcome, git, scratch, clock = ran(given, lambda service: service.backfill(WT, "main", DIGEST))

    judged(outcome, then)
    assert git.calls == [list(argv) for argv in calls]
    assert scratch.written == written
    assert scratch.journal == HELD * len(written)
    assert clock.reads == 0
```

with:

```python
    outcome, w, git = ran(given, lambda service: service.backfill(WT, "main", DIGEST))

    judged(outcome, then)
    assert w.fakes.git.calls == [list(argv) for argv in calls]
    assert git.written == written
    assert [(path.name, path.exists()) for path in git.held] == [("commit", False)] * len(written)
    assert w.fakes.clock.reads == 0
```

Replace the whole of `test_each_scratch_file_is_released_before_the_next_is_held` (from its `def` to the line before `def stale(`) with:

```python
class Overlap:
    """`GitPort` over `scratched`: before each scratch `hash-object` is passed on, notes whether each file held so far,
    this call's included, still exists."""

    def __init__(self, scratched: Scratched) -> None:
        self._scratched = scratched
        self.alive: list[list[bool]] = []

    def run(self, argv: Sequence[str], *, timeout: float | None = None) -> str:
        if list(argv[2:6]) == ["hash-object", "-t", "commit", "-w"]:
            self.alive.append([path.exists() for path in [*self._scratched.held, Path(argv[6])]])
        return self._scratched.run(argv, timeout=timeout)


def test_each_scratch_file_is_released_before_the_next_is_held():
    w = wired(git=drafted(), now=NOW)
    scratched = Scratched(w.fakes.git)
    overlap = Overlap(scratched)

    DocsBackfillService(overlap, w.app.ports.workflow.scratch, w.fakes.clock).backfill(WT, "main", DIGEST)

    assert overlap.alive == [[True], [False, True], [False, False, True]]
    assert len({path.parent for path in scratched.held}) == 3
    assert w.fakes.git.calls == [list(argv) for argv in [*backfill_probes(C), cat(A), cat(B), cat(C), hashed(SCRATCH),
                                                         hashed(SCRATCH), hashed(SCRATCH), moved(TASK, C2, C)]]
```

Replace the body of `test_a_stale_branch_holding_another_branchs_commits_is_refused_and_left_as_it_is`:

```python
    git = FakeGitPort(stale(changes={under_head(): listed}))
    clock = FakeClock(NOW)

    with pytest.raises(SharedStaleBranchError) as raised:
        DocsBackfillService(git, FakeScratch(), clock).retire_stale_branch(WT, "main", DIGEST, (SPEC, PLAN))

    assert (raised.value.branch, raised.value.base_branch, raised.value.others, clock.reads) == ("task", "main", others, 0)
    assert git.calls == [list(argv) for argv in [*retire_probes(), cat(OLD), dirty(), under_head()]]
```

with:

```python
    w = wired(git=stale(changes={under_head(): listed}), now=NOW)
    git = Scratched(w.fakes.git)

    with pytest.raises(SharedStaleBranchError) as raised:
        DocsBackfillService(git, w.app.ports.workflow.scratch, w.fakes.clock).retire_stale_branch(WT, "main", DIGEST, (SPEC, PLAN))

    assert (raised.value.branch, raised.value.base_branch, raised.value.others, w.fakes.clock.reads) == ("task", "main", others, 0)
    assert (git.held, git.written) == ([], [])
    assert w.fakes.git.calls == [list(argv) for argv in [*retire_probes(), cat(OLD), dirty(), under_head()]]
```

(the last line of that test, the `--base-branch` message assertion, stays.)

Replace the body of `test_retire_stale_branch`:

```python
    outcome, git, scratch, clock = ran(given, lambda service: service.retire_stale_branch(WT, "main", DIGEST, (SPEC, PLAN)))

    judged(outcome, then)
    assert git.calls == [list(argv) for argv in calls]
    assert clock.reads == reads
    assert (scratch.written, scratch.journal) == ([], [])
```

with:

```python
    outcome, w, git = ran(given, lambda service: service.retire_stale_branch(WT, "main", DIGEST, (SPEC, PLAN)))

    judged(outcome, then)
    assert w.fakes.git.calls == [list(argv) for argv in calls]
    assert w.fakes.clock.reads == reads
    assert (git.held, git.written) == ([], [])
```

`BACKFILLS`, `RETIREMENTS`, `single`, `rewritten`, `stale`, `restoring`, `retired` and `judged` stay as they are.

Run: `uv run ruff check tests/modules/workflow/application/services/test_docs_backfill_service.py && timeout 300 uv run pytest -q tests/modules/workflow/application/services/test_docs_backfill_service.py`
Expected: `All checks passed!` and `37 passed`. (If ruff reports `I001`, `Scratched` is out of place: run `uv run ruff check --fix` on the file.)

- [ ] **Step 4: See each test fail for the right reason**

Flip, one at a time, run, read the failure, put it back:
1. In `test_backfill`, change `[("commit", False)]` to `[("commit", True)]`. Run `-k test_backfill`. Expected: every row whose `written` is not empty FAILS showing the real `("commit", False)` (the real scratch removed each file, the `hash-object` failure row included); the rows that write nothing still pass (both lists empty).
2. In `test_each_scratch_file_is_released_before_the_next_is_held`, change `[[True], [False, True], [False, False, True]]` to `[[True], [True, True], [True, True, True]]`. Expected: FAIL showing the earlier files gone.
3. In `test_retire_stale_branch`, change `assert w.fakes.clock.reads == reads` to `assert w.fakes.clock.reads == 1 - reads`. Run `-k test_retire_stale_branch`. Expected: every row FAILS, showing the real read count (1 for a retirement, 0 otherwise).
4. In `test_a_stale_branch_holding_another_branchs_commits_is_refused_and_left_as_it_is`, change `("task", "main", others, 0)` to `("task", "main", (), 0)`. Expected: 2 FAIL showing the real `others`.

- [ ] **Step 5: Failures and cases that do not survive**

None: every git failure is scripted on `FakeGitPort` (an edge), the scratch is real. No id of this file is dropped.

- [ ] **Step 6: Delete what nothing names**

Run: `grep -rlw FakeScratch tests`
Expected: `tests/fakes/fake_scratch.py`, `tests/architecture/test_fakes_are_edges.py`, `services/test_docs_commit_service.py`, `services/declared_workflows.py`, `ports/test_scratch.py`. Users remain; nothing is deleted.

- [ ] **Step 7: Check**

Run: `timeout 300 uv run pytest -q --durations=10 tests/modules/workflow/application/services/test_docs_backfill_service.py`
Expected: `37 passed`, every test far under 1 s.

Run: `uv run pytest --collect-only -q tests/modules/workflow/application/services/test_checkpoint_service.py tests/modules/workflow/application/services/test_docs_backfill_service.py > /tmp/after.txt; diff /tmp/before.txt /tmp/after.txt`
Expected: exactly these differences: `> ...test_checkpoint_service.py::test_a_carried_adoption_whose_source_run_is_not_recorded_is_recomputed`, `< ...test_checkpoint_service.py::test_a_busy_journal_propagates`, `> ...test_checkpoint_service.py::test_a_save_outside_a_held_run_propagates_the_journals_refusal`, and the count line `57` → `58`. The one line gone is in Task 1's `Dropped:`.

Run: `timeout 300 uv run pytest -q tests/architecture`
Expected: all pass.

- [ ] **Step 8: Gates and commit**

Run: `timeout 600 uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all three green.

```bash
git add tests/modules/workflow/application/services/test_docs_backfill_service.py
git commit -m "tests(workflow): docs_backfill_service runs the real code" \
  -m "DocsBackfillService is built over FakeGitPort through Scratched, the wired app's real scratch and its clock. FakeScratch's hold/release journal becomes a check on the real files: each existed while git hashed it, every earlier one was gone, each in its own folder, none left after." \
  -m "No id dropped. FakeScratch keeps users outside this card, so it is not deleted." \
  -m "Plan-Hash: <the plan hash this card's docs commit carries>"
```

(Take the `Plan-Hash` value as in Task 1.)

---

## Self-review

- Card coverage: both files migrated (Task 1, Task 2); recipe steps 1–9 each have a step; the mocked journal becomes a read of the recorded run (Task 1 `latest`); the one id that goes is named under `Dropped:`; the test-map row naming it is updated; nothing is deleted because every fake keeps users (checked by grep in both tasks).
- Placeholders: none, apart from the `Plan-Hash` value, which only exists once the workflow's docs commit is made, with the command that reads it.
- Names: `Scratched.held` / `.written`, `running`, `wired`, `run_checkpoint`, `FakeClock.reads` match the landed code (checked by a prototype run: 58 passed, ruff, `xarch check --strict` and `tests/architecture` green).
