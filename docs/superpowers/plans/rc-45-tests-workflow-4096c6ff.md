# RC.45 tests(workflow): step_runner runs the real code — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** `tests/modules/workflow/application/services/test_step_runner.py` runs `StepRunnerService` over the real run journal of a run held in the sandbox and the real attempt folders of a `wired(...)` program, in place of `Mock(spec=StepJournal)`, `FakeDispatchFiles` and `FakeSuiteLogs`; 50 of its 52 ids are kept and two are dropped by name and replaced.

**Architecture:** Each test builds a new wired program (`wired(now=FIXED, folders=[WT], commands=...)`), holds the run `RUN_ID` with `running(w, RUN_ID)` inside a per-test `ExitStack` fixture (the pattern `services/test_checkpoint_service.py` uses since RC.43), and builds `StepRunnerService` from `w.app.ports.workflow.journal` and `AttemptService(w.app.ports.workflow.dispatch_files)`. Every mocked-journal assertion becomes a read of the run's real events (`w.app.ports.runstore.events_reader.read_run(...)`, as `tests/modules/workflow/application/task_walk.py` reads them). Fake-disk assertions become reads of the real run folder. The runner keeps a `FakeClock` of its own: the run store reads the wired clock on every write, so only a clock of its own counts the runner's two reads.

**Tech Stack:** Python 3.13, pytest, `uv`, `ruff`, `xarch`.

**Spec:** this flow has no spec file. The card is the brief; the milestone spec and plan live on the local branch `docs/real-code-tests-spec` (commit `f649c345`):
`git show docs/real-code-tests-spec:docs/superpowers/specs/2026-12-09-real-code-tests-design.md` (sections 4, 5, 7, 8) and
`git show docs/real-code-tests-spec:docs/superpowers/plans/2026-12-09-real-code-tests.md` (Story F, Task 45, "The migration recipe").

### The card's work (prepended as the spec of this plan)

- Files (`tests/modules/workflow/application/`): `services/test_step_runner.py` (551 lines).
- Deliverable: the file runs the real code over `wired(...)`, with its ids kept or named under `Dropped:`; a fake or
  helper with no user left is deleted with its port test and its `LEGACY_WORKFLOW` entry.
- Recipe (verbatim intent): record the ids; read; swap the wiring to `wired`; see each test fail for the right reason
  with its outcome flipped; move assertions from own-code fakes to the `Result`, real reads, or edge fakes
  (`FakeCommandRunner.calls`); inject failures at the edge or as a real sandbox condition, else drop the case by name
  (`Dropped: <id>: fake-only` / `moved to <test id>`); delete what nothing names; check ids and durations; gates; commit.
- An assertion on a mocked journal becomes a read of the recorded run.
- A row of `docs/project/engine-test-map/` that names a test this card renames or removes is updated in this card.
- Out of scope: the other Story F files, `tests/fakes/*`, `tests/scenario/`, `tests/soak/`, any change in `unlit/`.

## Global Constraints

- Tests run real code and fake only the edges (the ten edge fakes of spec section 4.1 plus `Mock(spec=Reexec)`); disk and SQLite are real, in the sandbox. No fake is added for `unlit`'s own code.
- No `#` comments in `unlit/` or `tests/` (tool directives stay). Docstrings state the contract only.
- A test keeps its path, its function name and its row ids; an id that goes is named in the commit body under `Dropped:` as `<id>: fake-only` or `<id>: moved to <test id>`.
- Never loosen the profile, a guard, a gate or an existing test's strength; `tests/architecture/test_rules.py` is not edited; `guards.dead-code.known` is not extended.
- `tests/scenario/` and `tests/soak/` are not edited.
- No test outside `tests/scenario/` reads or asserts on the wall clock.
- Where the card, the spec or the plan and the code disagree, the code wins; say so in the commit message.
- The repository is public: no private name, personal path or personal detail in code, tests or docs.
- The card starts no run, pushes nothing.
- Gates, all green at the end: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`.

## Review Focus

1. **A busy journal has no real path in a test.** The real store raises `StoreBusyError` (the port's `JournalBusy`) only after `BusyRetry` gives up on real `time.sleep`/`time.monotonic` (`unlit/bootstrap/app.py:447`), so a scripted busy write cannot be reproduced without wall-clock waits. The two tests that scripted it (`test_a_busy_started_write_stops_before_the_step`, `test_a_busy_subtask_write_propagates_after_the_summary_changed`) are dropped by name and replaced by tests with the journal's real refusal (no run held: `EngineError` "the run journal refused the write: NoRunOpenError ..."), which proves the same contract (the write's error propagates; the step is not called; the summary was already changed). The busy-to-`JournalBusy` mapping stays proved by `tests/modules/workflow/adapters/test_runstore_journal.py::test_a_busy_refusal_is_journal_busy[a phase]` and `[a subtask]`. Pinned in Task 1, Step 2 (`test_a_refused_started_write_stops_before_the_step`, `test_a_refused_subtask_write_propagates_after_the_summary_changed`) and in the commit body.
2. **A `given` that no longer reaches its path.** The "attempt folder cannot be made" rows must fail on the real `FileExistsError` of the real disk, not on something earlier (for example a binding error when `log_dir` has no default). Pinned by the exact detail text in `test_an_attempt_folder_that_cannot_be_made_fails_the_phase` (real path in the message) and by Step 3's flips.
3. **The clock count coupled to the store.** The run store reads the wired `FakeClock` on every write (seen: 4 reads for one started+done step), so `reads == 2` on the wired clock would assert the store's internals. The runner gets its own `FakeClock(FIXED)`; pinned by `test_a_clean_step_is_recorded_started_then_done` (`rig.clock.reads == 2`) and `test_a_base_exception_from_the_step_propagates_unrecorded` (`reads == 1`).
4. **A run hold leaking between tests.** Every rig's hold is entered on the `stack` fixture's `ExitStack`, closed when the test ends (or earlier, by the test, to make the journal refuse); the sandbox is emptied before every test by `tests/modules/workflow/application/conftest.py`. Pinned by every test reusing the same `RUN_ID` (a leaked hold would raise `LeaseHeldError` in the next test).
5. **The suite growing slow.** Each test builds a wired app and holds a run (about 0.35 s per test; the file about 18 s). No test is over 1 s; Step 4 checks `--durations=10` and the report names the file's total.

---

## File Structure

- Modify (rewrite): `tests/modules/workflow/application/services/test_step_runner.py` — the 52 tests over the real journal and disk. `uv run xarch where` on it: integration tier; may import its own module's `application/services/`, `application/logic/`, `domain/`, `contract/`, `kernel/`, `bootstrap/` and `tests/fakes/`; test code from `tests/modules/workflow/` only. The new file imports only `tests.fakes.fake_clock`, `tests.modules.workflow.application.wired` and `unlit.modules.workflow.*`.
- Modify: `docs/project/engine-test-map/test_walk.md` lines 68, 71, 73, 118, 123 — the two renamed tests and three notes that said "a fake".
- Nothing is deleted: `FakeDispatchFiles` keeps users (`tests/fakes/fake_agent_launcher.py`, `helpers.py`, `services/test_agent_runner.py`, its port tests), `FakeSuiteLogs` keeps users (`helpers.py`, `services/declared_workflows.py`, `services/test_check_service.py`), and `Mock(spec=StepJournal)` stays in `helpers.py`, so `StepJournal` stays in `LEGACY_MOCKS` and both fakes in `LEGACY_WORKFLOW`.

### Task 1: `test_step_runner.py` runs the real code

**Files:**
- Modify: `tests/modules/workflow/application/services/test_step_runner.py` (whole file)
- Modify: `docs/project/engine-test-map/test_walk.md:68,71,73,118,123`

**Interfaces:**
- Consumes: `tests/modules/workflow/application/wired.py`: `wired(git=None, files=None, folders=(), links=None, commands=(), unresolvable=(), plays=None, cards=(), now=NOW, sleeper=None, busy=()) -> Wired`; `running(w: Wired, run_id: str = "run-1") -> ContextManager[RunPlace]` (holds the run, makes its folder, yields `RunPlace(run_id, folder)`); `WT: Path` (`REPO / ".claude/worktrees/m1/task-9"`); `Wired.app.ports.workflow.{journal, dispatch_files, logs}`; `Wired.app.ports.runstore.events_reader.read_run(run_id, None, None, None, None).rows` (each row has `.kind`, `.story_id`, `.card_id`, `.payload`); `Wired.fakes.commands` (`FakeCommandRunner`, `.calls` as `(argv: list[str], cwd: str, env: dict[str, str])`). `tests/fakes/fake_clock.FakeClock(now)` with `.advance(seconds)` and `.reads`.
- Produces: nothing other files use.

Facts checked against the code while planning (the code wins):
- A `phase_upsert` event's payload is `{"name", "kind", "status", "started_at", "ended_at", "detail"}`, times as `"2026-09-30T00:00:00Z"`; a `subtask_upsert` payload is `{"card_id", "branch", "base_branch", "status", "worktree_path"}` with the worktree as a string.
- With no run held, `record_phase`/`record_subtask` raise `EngineError("the run journal refused the write: NoRunOpenError: this process holds no run to record into: ...")`.
- A file at `<run folder>/<card>/verify.1` makes `open_attempt` fail with `FileExistsError: [Errno 17] File exists: '<that path>'`.
- `VerifyService(w.fakes.commands, w.app.ports.workflow.logs)` writes `stdout.log`/`stderr.log` into the attempt folder and passes `{"UNLIT_RUN_ID": ..., "UNLIT_CARD_ID": ...}` to the runner.

- [ ] **Step 1: Record the ids**

Run:
```bash
uv run pytest --collect-only -q tests/modules/workflow/application/services/test_step_runner.py > /tmp/before.txt
tail -1 /tmp/before.txt
```
Expected: `52 tests collected`.

- [ ] **Step 2: Swap the wiring — replace the whole file with this**

Write `tests/modules/workflow/application/services/test_step_runner.py` with exactly this content:

```python
"""Integration: `StepRunnerService` over the real run journal of a run held in the sandbox and the run's real attempt
folders, its clock a `FakeClock` of its own; every record is read back from the run's real events."""

from collections.abc import Iterator
from contextlib import ExitStack
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from functools import partial
from pathlib import Path

import pytest

from tests.fakes.fake_clock import FakeClock
from tests.modules.workflow.application.wired import WT, Wired, running, wired
from unlit.modules.workflow.application.logic.gates import verification_passed_gate
from unlit.modules.workflow.application.services.attempt_service import AttemptService
from unlit.modules.workflow.application.services.gate_evaluation import GateEvaluationService
from unlit.modules.workflow.application.services.step_runner import StepRunnerService
from unlit.modules.workflow.application.services.verify import VerifyService
from unlit.modules.workflow.domain.command_result import CommandResult
from unlit.modules.workflow.domain.errors import EngineError, JournalBusy, WalkCancelled
from unlit.modules.workflow.domain.journal import PhaseRecord
from unlit.modules.workflow.domain.phases import Step
from unlit.modules.workflow.domain.step_run import RunPlace, StepSettings
from unlit.modules.workflow.domain.subtask_summary import SubtaskSummary

RUN_ID = "run-2026-09-30-01"
STORY_ID = "223f9973"
CARD_ID = "4957ac74"
FIXED = datetime(2026, 9, 30, tzinfo=UTC)
NON_MAPPING_GATE = (
    "EngineError: phase 'a', function 'chatty': gate returned int; a gate returns None to pass or a mapping verdict to "
    "fail, and anything else would be read as a pass by accident"
)
REFUSED = "the run journal refused the write: NoRunOpenError"


@dataclass(frozen=True)
class Subtask:
    card_id: str
    branch: str
    base_branch: str
    worktree_path: Path | None


SUBTASK = Subtask(CARD_ID, f"m13/task-add-gateverdict-and-the-{CARD_ID}", "m13/story-base", Path("/w"))


def attempt(n, phase="verify") -> Path:
    return Path(CARD_ID) / f"{phase}.{n}"


@dataclass
class Rig:
    runner: StepRunnerService
    w: Wired
    clock: FakeClock
    place: RunPlace

    def at(self, relative: Path) -> Path:
        return self.place.folder / relative


@pytest.fixture
def stack() -> Iterator[ExitStack]:
    with ExitStack() as held:
        yield held


def a_rig(stack, *, run=True, folders=(), files=None, cancelled=None, commands=()):
    w = wired(now=FIXED, folders=[WT], commands=commands)
    place = stack.enter_context(running(w, RUN_ID))
    for each in folders:
        (place.folder / each).mkdir(parents=True)
    for each, data in (files or {}).items():
        (place.folder / each).parent.mkdir(parents=True, exist_ok=True)
        (place.folder / each).write_bytes(data)
    ports = w.app.ports.workflow
    clock = FakeClock(FIXED)
    runner = StepRunnerService(journal=ports.journal, attempts=AttemptService(ports.dispatch_files),
                               gates=GateEvaluationService(), clock=clock,
                               settings=StepSettings(STORY_ID, SUBTASK, place if run else None), cancelled=cancelled)
    return Rig(runner, w, clock, place)


def _events(rig, kind):
    rows = rig.w.app.ports.runstore.events_reader.read_run(RUN_ID, None, None, None, None).rows
    return [row for row in rows if row.kind == kind]


def _at(text):
    return None if text is None else datetime.fromisoformat(text)


def phase_records(rig):
    rows = _events(rig, "phase_upsert")
    assert all((row.story_id, row.card_id) == (STORY_ID, CARD_ID) for row in rows)
    return [PhaseRecord(p["name"], p["kind"], p["status"], _at(p["started_at"]), _at(p["ended_at"]), p["detail"])
            for p in (row.payload for row in rows)]


def phase_rows(rig):
    return [(record.name, record.status, record.detail) for record in phase_records(rig)]


def subtask_rows(rig):
    return [(row.story_id, row.payload) for row in _events(rig, "subtask_upsert")]


def subtask_row(status):
    return (STORY_ID, {"card_id": CARD_ID, "branch": SUBTASK.branch, "base_branch": SUBTASK.base_branch,
                       "status": status, "worktree_path": str(SUBTASK.worktree_path)})


def verify_step(rig):
    suite = VerifyService(rig.w.fakes.commands, rig.w.app.ports.workflow.logs)
    return Step("verify", suite.run_suite, gates=(verification_passed_gate,))


def logging_step(seen):
    def logging_step(log_dir=None):
        seen.append(log_dir)
        return {}

    return logging_step


def run_id_step(seen):
    def run_id_step(run_id=None):
        seen.append(run_id)
        return {}

    return run_id_step


def test_a_clean_step_is_recorded_started_then_done(stack):
    rig = a_rig(stack)

    def step():
        rig.clock.advance(5)
        return {"ok": True}

    outcome = rig.runner.run(Step("verify", step), {})
    assert (outcome.ok, outcome.result, outcome.detail, outcome.warnings, outcome.skip_to) == (
        True, {"ok": True}, None, [], None)
    assert phase_records(rig) == [
        PhaseRecord("verify", "deterministic", "started", FIXED, None, None),
        PhaseRecord("verify", "deterministic", "done", FIXED, FIXED + timedelta(seconds=5), None),
    ]
    assert rig.clock.reads == 2


def test_a_raising_gate_is_recorded_failed_with_its_error_text(stack):
    later_calls = []

    def exploding(result):
        raise ValueError("gate blew up")

    def later(result):
        later_calls.append(result)

    rig = a_rig(stack)
    outcome = rig.runner.run(Step("verify", lambda: {"ok": True}, gates=(exploding, later)), {})
    assert (outcome.ok, outcome.detail, later_calls) == (False, "ValueError: gate blew up", [])
    assert phase_rows(rig) == [("verify", "started", None), ("verify", "failed", "ValueError: gate blew up")]


def test_a_busy_journal_error_from_the_step_propagates(stack):
    busy = JournalBusy("the store stayed busy")

    def step():
        raise busy

    rig = a_rig(stack)
    with pytest.raises(JournalBusy) as caught:
        rig.runner.run(Step("verify", step), {})
    assert caught.value is busy
    assert phase_rows(rig) == [("verify", "started", None)]


BUSY = JournalBusy("the store stayed busy")


def busy_gate(result):
    raise BUSY


def busy_when(result):
    raise BUSY


@pytest.mark.parametrize("phase", [
    pytest.param(Step("verify", lambda: {}, gates=(busy_gate,)), id="from a gate"),
    pytest.param(Step("verify", lambda: {}, when=busy_when, skip_to="c"), id="from the predicate"),
])
def test_a_busy_journal_error_from_a_gate_or_the_predicate_propagates(stack, phase):
    rig = a_rig(stack)
    with pytest.raises(JournalBusy) as caught:
        rig.runner.run(phase, {})
    assert (caught.value is BUSY, phase_rows(rig)) == (True, [("verify", "started", None)])


def test_a_non_mapping_gate_is_recorded_failed_as_an_engine_error(stack):
    def chatty(result):
        return 3

    rig = a_rig(stack)
    outcome = rig.runner.run(Step("a", lambda: {}, gates=(chatty,)), {})
    assert (outcome.ok, outcome.detail) == (False, NON_MAPPING_GATE)
    assert phase_rows(rig)[-1] == ("a", "failed", NON_MAPPING_GATE)


def test_earlier_warnings_stay_when_a_later_gate_breaks(stack):
    def first(result):
        return {"warn": "one"}

    def second(result):
        return {"warn": "two"}

    def exploding(result):
        raise OSError("disk went away")

    rig = a_rig(stack)
    outcome = rig.runner.run(Step("a", lambda: {}, gates=(first, second, exploding)), {})
    assert (outcome.ok, outcome.detail, outcome.warnings) == (
        False, "OSError: disk went away", ["phase 'a' gate 'first' warned: one", "phase 'a' gate 'second' warned: two"])


def test_a_fail_verdict_is_recorded_with_its_message(stack):
    def g(result):
        return {"k": "v"}

    rig = a_rig(stack)
    outcome = rig.runner.run(Step("a", lambda: {}, gates=(g,)), {})
    assert (outcome.ok, outcome.detail, outcome.result) == (False, "phase 'a' gate 'g' failed: k=v", None)
    assert phase_rows(rig)[-1] == ("a", "failed", "phase 'a' gate 'g' failed: k=v")


def test_warnings_before_a_failing_gate_stay_on_the_outcome(stack):
    def first(result):
        return {"warn": "one"}

    def blocked(result):
        return {"k": "v"}

    rig = a_rig(stack)
    outcome = rig.runner.run(Step("a", lambda: {}, gates=(first, blocked)), {})
    assert (outcome.ok, outcome.detail, outcome.warnings) == (
        False, "phase 'a' gate 'blocked' failed: k=v", ["phase 'a' gate 'first' warned: one"])


def test_a_broken_verdict_goes_through_the_catch_all(stack):
    def gone(result):
        raise KeyError("gone")

    rig = a_rig(stack)
    outcome = rig.runner.run(Step("a", lambda: {}, gates=(gone,)), {})
    assert (outcome.ok, outcome.detail) == (False, "KeyError: 'gone'")
    assert phase_rows(rig)[-1] == ("a", "failed", "KeyError: 'gone'")


def test_a_warning_gate_passes_with_its_warning(stack):
    def careful(result):
        return {"warn": "slow"}

    rig = a_rig(stack)
    outcome = rig.runner.run(Step("a", lambda: {}, gates=(careful,)), {})
    assert (outcome.ok, outcome.warnings) == (True, ["phase 'a' gate 'careful' warned: slow"])
    assert phase_rows(rig)[-1] == ("a", "done", None)


def test_a_step_returning_a_non_mapping_fails_with_the_engine_error(stack):
    def step():
        return []

    rig = a_rig(stack)
    outcome = rig.runner.run(Step("verify", step), {})
    assert (outcome.ok, outcome.detail) == (False, (
        "EngineError: phase 'verify', function 'step': returned list, but a deterministic phase must return a mapping: "
        "a gate or a later `when` would read anything else as closed and the run would branch wrongly"))


def test_an_unbindable_step_fails_before_it_is_called(stack):
    called = []

    def step(missing):
        called.append(missing)
        return {}

    rig = a_rig(stack)
    outcome = rig.runner.run(Step("verify", step), {})
    assert (outcome.ok, outcome.detail) == (False, (
        "EngineError: phase 'verify', function 'step', parameter 'missing': no value for a required parameter "
        "(available: nothing)"))
    assert (called, rig.at(Path(CARD_ID)).exists()) == ([], False)


def test_a_callable_with_no_name_is_labelled_by_its_repr(stack):
    def needs(missing, extra):
        return {}

    run = partial(needs, extra=1)
    rig = a_rig(stack)
    outcome = rig.runner.run(Step("verify", run), {})
    assert outcome.detail == (
        f"EngineError: phase 'verify', function {repr(run)!r}, parameter 'missing': no value for a required parameter "
        "(available: nothing)")


def test_a_base_exception_from_the_step_propagates_unrecorded(stack):
    class Halt(BaseException):
        pass

    def step():
        raise Halt()

    rig = a_rig(stack)
    with pytest.raises(Halt):
        rig.runner.run(Step("verify", step), {})
    assert (phase_rows(rig), rig.clock.reads) == ([("verify", "started", None)], 1)


def test_a_refused_started_write_stops_before_the_step(stack):
    called = []
    rig = a_rig(stack)
    stack.close()
    with pytest.raises(EngineError, match=REFUSED):
        rig.runner.run(Step("verify", lambda: called.append(1) or {}), {})
    assert (called, phase_rows(rig)) == ([], [])


def test_a_failing_done_write_propagates(stack):
    rig = a_rig(stack)

    def step():
        stack.close()
        return {}

    with pytest.raises(EngineError, match=REFUSED):
        rig.runner.run(Step("verify", step), {})
    assert phase_rows(rig) == [("verify", "started", None)]


@pytest.mark.parametrize("answer, skip_to, declared, then, asked", [
    pytest.param(True, "c", True, "c", 1, id="a true when jumps to skip_to"),
    pytest.param(False, "c", True, None, 1, id="a false when falls through"),
    pytest.param(True, None, True, None, 0, id="a when with no skip_to is never asked"),
    pytest.param(True, "c", False, None, 0, id="a skip_to with no when does not jump"),
])
def test_skip_to(stack, answer, skip_to, declared, then, asked):
    seen = []

    def when(result):
        seen.append(result)
        return answer

    rig = a_rig(stack)
    outcome = rig.runner.run(Step("a", lambda: {"x": 1}, when=when if declared else None, skip_to=skip_to), {})
    assert (outcome.ok, outcome.skip_to, seen) == (True, then, [{"x": 1}] * asked)


def test_a_raising_predicate_is_recorded_failed(stack):
    def when(result):
        raise RuntimeError("x")

    rig = a_rig(stack)
    outcome = rig.runner.run(Step("a", lambda: {}, when=when, skip_to="c"), {})
    assert (outcome.ok, outcome.detail) == (False, "RuntimeError: x")
    assert phase_rows(rig)[-1] == ("a", "failed", "RuntimeError: x")


def test_a_failed_outcome_carries_no_result_and_no_skip(stack):
    def blocked(result):
        return {"k": "v"}

    rig = a_rig(stack)
    outcome = rig.runner.run(Step("a", lambda: {"x": 1}, gates=(blocked,), when=lambda: True, skip_to="c"), {})
    assert (outcome.ok, outcome.result, outcome.skip_to) == (False, None, None)


def test_a_declaring_step_gets_a_fresh_attempt_folder_each_call(stack):
    seen = []
    rig = a_rig(stack)
    step = Step("verify", logging_step(seen))
    first, second = rig.runner.run(step, {}), rig.runner.run(step, {})
    assert (first.ok, second.ok, seen) == (True, True, [rig.at(attempt(1)), rig.at(attempt(2))])
    assert (rig.at(attempt(1)).is_dir(), rig.at(attempt(2)).is_dir()) == (True, True)


@pytest.mark.parametrize("run", [
    pytest.param(True, id="with a run"),
    pytest.param(False, id="with no run"),
])
def test_no_attempt_folder_is_made_for_a_step_that_does_not_declare_log_dir(stack, run):
    rig = a_rig(stack, run=run)
    outcome = rig.runner.run(Step("verify", lambda: {}), {})
    assert (outcome.ok, rig.at(Path(CARD_ID)).exists()) == (True, False)


def test_the_engines_log_dir_wins_over_args_and_the_table(stack):
    seen = []
    rig = a_rig(stack)
    rig.runner.run(Step("verify", logging_step(seen), args={"log_dir": "/elsewhere"}), {"log_dir": "/from-the-table"})
    assert seen == [rig.at(attempt(1))]


def test_an_earlier_attempt_folder_is_never_reused(stack):
    evidence = attempt(1) / "stdout.log"
    seen = []
    rig = a_rig(stack, folders=[attempt(1)], files={evidence: b"the first run's evidence\n"})
    rig.runner.run(Step("verify", logging_step(seen)), {})
    assert (seen, rig.at(evidence).read_bytes(), sorted(rig.at(attempt(1)).iterdir())) == (
        [rig.at(attempt(2))], b"the first run's evidence\n", [rig.at(evidence)])
    assert sorted(rig.at(attempt(2)).iterdir()) == []


def test_with_no_run_the_step_keeps_its_log_dir_default(stack):
    seen = []
    rig = a_rig(stack, run=False)
    outcome = rig.runner.run(Step("verify", logging_step(seen), args={"log_dir": "/elsewhere"}), {})
    assert (outcome.ok, seen) == (True, [None])
    assert phase_rows(rig) == [("verify", "started", None), ("verify", "done", None)]


def test_with_no_run_a_declaring_step_touches_no_files(stack):
    rig = a_rig(stack, run=False)
    rig.runner.run(Step("verify", logging_step([])), {})
    assert rig.at(Path(CARD_ID)).exists() is False


def test_an_attempt_folder_that_cannot_be_made_fails_the_phase(stack):
    seen = []
    rig = a_rig(stack, files={attempt(1): b"in the way"})
    outcome = rig.runner.run(Step("verify", logging_step(seen)), {})
    blocked = rig.at(attempt(1))
    assert (outcome.ok, outcome.detail, seen) == (False, (
        f"EngineError: phase 'verify': cannot make the attempt folder {blocked}: FileExistsError: [Errno 17] File "
        f"exists: '{blocked}'"), [])
    assert phase_rows(rig)[-1][:2] == ("verify", "failed")


def test_a_red_verify_leaves_its_logs_in_the_attempt_folder(stack):
    rig = a_rig(stack, commands=[(["boom"], CommandResult(1, "7 passed\n", "E boom\n"))])
    outcome = rig.runner.run(verify_step(rig), {"commands": ["boom"], "worktree": str(WT)})
    assert (outcome.ok, phase_rows(rig)[-1][:2]) == (False, ("verify", "failed"))
    assert rig.at(attempt(1) / "stdout.log").read_text(encoding="utf-8") == "==> boom (exit 1)\n7 passed\n"
    assert rig.at(attempt(1) / "stderr.log").read_text(encoding="utf-8") == "==> boom (exit 1)\nE boom\n"


def test_a_declaring_step_gets_the_runs_id(stack):
    seen = []
    a_rig(stack).runner.run(Step("verify", run_id_step(seen)), {})
    assert seen == [RUN_ID]


def test_the_engines_run_id_wins_over_args_and_the_table(stack):
    seen = []
    outcome = a_rig(stack).runner.run(
        Step("verify", run_id_step(seen), args={"run_id": "other"}), {"run_id": "from-the-table"})
    assert (outcome.ok, seen) == (True, [RUN_ID])


def test_with_no_run_the_step_keeps_its_run_id_default(stack):
    seen = []
    outcome = a_rig(stack, run=False).runner.run(
        Step("verify", run_id_step(seen), args={"run_id": "other"}), {"run_id": "from-the-table"})
    assert (outcome.ok, seen) == (True, [None])


def test_a_step_that_does_not_declare_run_id_is_called_without_it(stack):
    seen = []

    def step(**kwargs):
        seen.append(kwargs)
        return {}

    def plain(card):
        seen.append({"card": card})
        return {}

    rig = a_rig(stack)
    first = rig.runner.run(Step("verify", step), {"run_id": "from-the-table"})
    second = rig.runner.run(Step("verify", plain), {"run_id": "x", "card": CARD_ID})
    assert (first.ok, second.ok, seen) == (True, True, [{}, {"card": CARD_ID}])


def test_the_verify_step_hands_its_runner_the_run_and_card_ids(stack):
    rig = a_rig(stack, commands=[(["uv"], CommandResult(0, "ok\n", ""))])
    outcome = rig.runner.run(verify_step(rig), {"commands": ["uv run pytest"], "worktree": str(WT), "card": CARD_ID})
    assert (outcome.ok, set(outcome.result)) == (True, {"passed", "verified", "detail"})
    assert rig.w.fakes.commands.calls == [
        (["uv", "run", "pytest"], str(WT), {"UNLIT_RUN_ID": RUN_ID, "UNLIT_CARD_ID": CARD_ID})]


def test_escalate_marks_the_summary_and_records_the_subtask(stack):
    rig = a_rig(stack)
    summary = SubtaskSummary(results={"a": 1}, warnings=["w"])
    returned = rig.runner.escalate(summary, "verify", "boom")
    assert returned is summary
    assert (summary.status, summary.failed_phase, summary.detail, summary.results, summary.warnings) == (
        "escalated", "verify", "boom", {"a": 1}, ["w"])
    assert subtask_rows(rig) == [subtask_row("escalated")]


def test_stop_marks_the_summary_and_leaves_failed_phase_alone(stack):
    rig = a_rig(stack)
    summary = SubtaskSummary(results={"a": 1}, warnings=["w"], failed_phase="review")
    returned = rig.runner.stop(summary, "integrate")
    assert returned is summary
    assert (summary.status, summary.before_phase, summary.detail, summary.failed_phase, summary.results) == (
        "stopped", "integrate", "stopped before integrate", "review", {"a": 1})
    assert subtask_rows(rig) == [subtask_row("stopped")]


def test_record_status_records_the_subtask(stack):
    rig = a_rig(stack)
    rig.runner.record_status("done")
    assert subtask_rows(rig) == [subtask_row("done")]


def test_a_refused_subtask_write_propagates_after_the_summary_changed(stack):
    rig = a_rig(stack)
    stack.close()
    summary = SubtaskSummary()
    with pytest.raises(EngineError, match=REFUSED):
        rig.runner.escalate(summary, "verify", "boom")
    assert (summary.status, subtask_rows(rig)) == ("escalated", [])


@pytest.mark.parametrize("cancelled_before_the_step, rows", [
    pytest.param(True, [], id="a step cancelled before it started records nothing and is not run"),
    pytest.param(False, [("verify", "started", None)], id="a step cancelled while it ran records nothing more"),
])
def test_a_cancelled_step_writes_nothing_after_the_cancel(stack, cancelled_before_the_step, rows):
    state = {"cancelled": cancelled_before_the_step}
    ran: list[str] = []

    def step():
        ran.append("ran")
        state["cancelled"] = True
        return {"ok": True}

    rig = a_rig(stack, cancelled=lambda: state["cancelled"])

    with pytest.raises(WalkCancelled):
        rig.runner.run(Step("verify", step), {})

    assert (phase_rows(rig), ran == ["ran"]) == (rows, not cancelled_before_the_step)


def test_a_failing_gate_marks_the_outcome_a_gate_failure(stack):
    def g(result):
        return {"k": "v"}

    rig = a_rig(stack)
    outcome = rig.runner.run(Step("a", lambda: {}, gates=(g,)), {})
    assert (outcome.ok, outcome.gate_failed, outcome.detail) == (False, True, "phase 'a' gate 'g' failed: k=v")
    assert phase_rows(rig) == [("a", "started", None), ("a", "failed", "phase 'a' gate 'g' failed: k=v")]


def raising_step():
    raise RuntimeError("boom")


def raising_gate(result):
    raise ValueError("gate blew up")


def chatty_gate(result):
    return 3


def unbindable_step(missing):
    return {}


def listing_step():
    return []


def raising_when(result):
    raise RuntimeError("x")


@pytest.mark.parametrize("phase, files, ok", [
    pytest.param(Step("a", lambda: {}), None, True, id="a passing step"),
    pytest.param(Step("a", raising_step), None, False, id="a raising step"),
    pytest.param(Step("a", lambda: {}, gates=(raising_gate,)), None, False, id="a raising gate"),
    pytest.param(Step("a", lambda: {}, gates=(chatty_gate,)), None, False, id="a gate returning a non-mapping"),
    pytest.param(Step("a", unbindable_step), None, False, id="an unbindable step"),
    pytest.param(Step("a", listing_step), None, False, id="a non-mapping result"),
    pytest.param(Step("a", lambda: {}, when=raising_when, skip_to="c"), None, False, id="a raising predicate"),
    pytest.param(Step("a", logging_step([])), {attempt(1, "a"): b"in the way"}, False,
                 id="an attempt folder that cannot be made"),
])
def test_only_a_gate_verdict_marks_a_gate_failure(stack, phase, files, ok):
    outcome = a_rig(stack, files=files).runner.run(phase, {})
    assert (outcome.ok, outcome.gate_failed) == (ok, False)
```

What changed, row by row (for the reviewer; nothing to type):
- `a_rig(run=PLACE|None, ...)` became `a_rig(stack, *, run=True|False, folders, files, cancelled, commands)`; `folders`/`files` are paths relative to the held run's folder and are written to the real disk; `attempt(n, phase)` is relative (`<card>/<phase>.<n>`) and `rig.at(...)` makes it absolute.
- `rig.journal.record_phase.call_args_list` became `phase_records(rig)`/`phase_rows(rig)` over the run's `phase_upsert` events (each checked to carry `STORY_ID`/`CARD_ID`); `record_subtask.call_args_list` became `subtask_rows(rig)` over `subtask_upsert` events.
- `rig.disk.calls == []` became "the card folder does not exist"; `rig.disk.folders`/`.files`/`.writes` became `is_dir()`, `read_bytes()` and `iterdir()` on the run folder.
- `FakeSuiteLogs.files[...]` became `read_text` of the real `stdout.log`/`stderr.log`; `FakeCommandRunner` is the wired one, its working folder `str(WT)` in place of `"/wt"`.
- `test_a_failing_done_write_propagates`: the step closes the hold, so the real `done` write is refused (`EngineError`, was a scripted `JournalBusy`); the name still holds.
- `test_a_busy_started_write_stops_before_the_step` → `test_a_refused_started_write_stops_before_the_step`; `test_a_busy_subtask_write_propagates_after_the_summary_changed` → `test_a_refused_subtask_write_propagates_after_the_summary_changed` (Review Focus 1).

- [ ] **Step 3: See each test fail for the right reason**

Flip one expectation per kind of outcome, run, read the failure, put it back. Each must fail showing the real outcome:

| Test | Flip | Expected failure shows |
|---|---|---|
| `test_a_clean_step_is_recorded_started_then_done` | `"done"` → `"failed"` in the second `PhaseRecord` | the real record with status `'done'` and `ended_at` `FIXED + 5 s` |
| `test_a_fail_verdict_is_recorded_with_its_message` | `False` → `True` | `ok` is `False` with `"phase 'a' gate 'g' failed: k=v"` |
| `test_an_attempt_folder_that_cannot_be_made_fails_the_phase` | `[]` → `[None]` for `seen` | the real `FileExistsError` detail naming the sandbox path |
| `test_a_refused_started_write_stops_before_the_step` | `([], [])` → `([1], [])` | `called == []` |
| `test_a_failing_done_write_propagates` | `[("verify", "started", None)]` → `[]` | the real started row |
| `test_escalate_marks_the_summary_and_records_the_subtask` | `subtask_row("escalated")` → `subtask_row("done")` | the real `subtask_upsert` payload with `'escalated'` |
| `test_the_verify_step_hands_its_runner_the_run_and_card_ids` | `CARD_ID` → `"x"` in the env | the real call with `UNLIT_CARD_ID: '4957ac74'` |
| `test_an_earlier_attempt_folder_is_never_reused` | `attempt(2)` → `attempt(1)` in `seen` | `.../verify.2` was handed to the step |

Run each: `uv run pytest -q tests/modules/workflow/application/services/test_step_runner.py::<test name>`.
Expected while flipped: FAIL as in the table. After putting the expectation back: PASS.

- [ ] **Step 4: Run the file, compare ids, check durations**

Run:
```bash
timeout 300 uv run pytest -q --durations=10 tests/modules/workflow/application/services/test_step_runner.py
uv run pytest --collect-only -q tests/modules/workflow/application/services/test_step_runner.py > /tmp/after.txt
diff /tmp/before.txt /tmp/after.txt
```
Expected: `52 passed` (about 18 s; each test under 1 s, the slowest about 0.4 s). The diff is exactly:
```
< tests/modules/workflow/application/services/test_step_runner.py::test_a_busy_started_write_stops_before_the_step
> tests/modules/workflow/application/services/test_step_runner.py::test_a_refused_started_write_stops_before_the_step
< tests/modules/workflow/application/services/test_step_runner.py::test_a_busy_subtask_write_propagates_after_the_summary_changed
> tests/modules/workflow/application/services/test_step_runner.py::test_a_refused_subtask_write_propagates_after_the_summary_changed
```

- [ ] **Step 5: See the map meta-test fail, then update the map rows**

Run: `uv run pytest -q tests/architecture/test_map_rows_name_real_tests.py`
Expected: FAIL in `test_every_map_row_names_a_test_that_exists`, naming `test_a_busy_started_write_stops_before_the_step` and `test_a_busy_subtask_write_propagates_after_the_summary_changed`.

In `docs/project/engine-test-map/test_walk.md`, replace these five lines exactly.

Line 68, from:
```
| `test_run_one_step_hands_a_declaring_step_a_fresh_attempt_dir_each_call:436` | reshaped | `R::test_a_declaring_step_gets_a_fresh_attempt_folder_each_call` | folders in a fake |
```
to:
```
| `test_run_one_step_hands_a_declaring_step_a_fresh_attempt_dir_each_call:436` | reshaped | `R::test_a_declaring_step_gets_a_fresh_attempt_folder_each_call` | real folders in the held run's folder |
```

Line 71, from:
```
| `test_run_one_step_never_overwrites_an_earlier_attempt_directory:467` | reshaped | `R::test_an_earlier_attempt_folder_is_never_reused` | folders in a fake |
```
to:
```
| `test_run_one_step_never_overwrites_an_earlier_attempt_directory:467` | reshaped | `R::test_an_earlier_attempt_folder_is_never_reused` | real folders in the held run's folder |
```

Line 73, from:
```
| `test_a_red_verify_through_run_one_step_leaves_its_logs_under_the_run_dir:506` | reshaped | `R::test_a_red_verify_leaves_its_logs_in_the_attempt_folder` | fake runner and logs; the real process is `VerifyService`'s and its adapters' tests' |
```
to:
```
| `test_a_red_verify_through_run_one_step_leaves_its_logs_under_the_run_dir:506` | reshaped | `R::test_a_red_verify_leaves_its_logs_in_the_attempt_folder` | `FakeCommandRunner` and the real suite logs; the real process is `VerifyService`'s and its adapters' tests' |
```

Line 118, from:
```
| — | added | `R::test_a_busy_started_write_stops_before_the_step` | |
```
to:
```
| — | added | `R::test_a_refused_started_write_stops_before_the_step` | the journal's real refusal (no run held); busy is `test_runstore_journal.py::test_a_busy_refusal_is_journal_busy` |
```

Line 123, from:
```
| — | added | `R::test_a_busy_subtask_write_propagates_after_the_summary_changed` | |
```
to:
```
| — | added | `R::test_a_refused_subtask_write_propagates_after_the_summary_changed` | the journal's real refusal (no run held); busy is `test_runstore_journal.py::test_a_busy_refusal_is_journal_busy` |
```

Run: `uv run pytest -q tests/architecture`
Expected: all pass.

- [ ] **Step 6: Delete what nothing names (expected: nothing)**

Run:
```bash
for f in FakeDispatchFiles FakeSuiteLogs; do echo "$f:"; grep -rlw $f tests; done
grep -rln "spec=StepJournal" tests
```
Expected: `FakeDispatchFiles` still in `tests/fakes/fake_agent_launcher.py`, `tests/modules/workflow/application/helpers.py`, `services/test_agent_runner.py` and its port tests; `FakeSuiteLogs` still in `helpers.py`, `services/declared_workflows.py`, `services/test_check_service.py`; `spec=StepJournal` still in `helpers.py`; none of them in `test_step_runner.py`. So nothing is deleted and `tests/architecture/test_fakes_are_edges.py` is not edited. If a name has no user left besides its own file, its port test and the `LEGACY` tuple, delete the fake and its port test and remove it from the tuple.

- [ ] **Step 7: Gates**

Run:
```bash
timeout 900 uv run pytest -q && uv run ruff check && uv run xarch check --strict
```
Expected: all green.

- [ ] **Step 8: Commit**

```bash
git add -A tests docs/project/engine-test-map
git commit -m "tests(workflow): step_runner runs the real code" \
  -m "StepRunnerService runs over the wired app's real run journal, in a run held with running() on a per-test ExitStack, and its real attempt folders; every mocked-journal assertion is a read of the run's phase_upsert and subtask_upsert events, every FakeDispatchFiles/FakeSuiteLogs assertion a read of the run folder. FakeCommandRunner is the wired one. The runner keeps a FakeClock of its own, as the run store reads the wired clock on each write. test_a_failing_done_write_propagates now meets the journal's real refusal (the step lets go of the hold) and expects EngineError.
Code wins: the run folder and the worktree are under the sandbox in place of /d/unlit/runs and /wt; an attempt folder that cannot be made names the real path.
Dropped: tests/modules/workflow/application/services/test_step_runner.py::test_a_busy_started_write_stops_before_the_step: moved to tests/modules/workflow/application/services/test_step_runner.py::test_a_refused_started_write_stops_before_the_step (busy itself: tests/modules/workflow/adapters/test_runstore_journal.py::test_a_busy_refusal_is_journal_busy[a phase])
Dropped: tests/modules/workflow/application/services/test_step_runner.py::test_a_busy_subtask_write_propagates_after_the_summary_changed: moved to tests/modules/workflow/application/services/test_step_runner.py::test_a_refused_subtask_write_propagates_after_the_summary_changed (busy itself: tests/modules/workflow/adapters/test_runstore_journal.py::test_a_busy_refusal_is_journal_busy[a subtask])
FakeDispatchFiles, FakeSuiteLogs and the StepJournal mock keep users outside this card, so none is deleted."
```

## Self-review

- Spec coverage: the one file (recipe steps 1–9 → Steps 1–8); assertions on the mocked journal → run events; fakes of own code (`FakeDispatchFiles`, `FakeSuiteLogs`) → real disk; edge fake kept (`FakeCommandRunner`, `FakeClock`); drops named; map rows updated; deletion checked.
- Placeholders: none; the whole file is in Step 2 and was run green over the current code (52 passed, ruff clean) while planning.
- Names: `a_rig`, `Rig.at`, `attempt`, `phase_records`, `phase_rows`, `subtask_rows`, `subtask_row`, `verify_step`, `REFUSED` are defined in the file and used consistently.
