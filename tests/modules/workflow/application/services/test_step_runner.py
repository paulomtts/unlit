"""Integration: `StepRunnerService` over the real run journal of a run held in the sandbox and the run's real attempt
folders, its clock a `FakeClock` of its own; every record is read back from the run's real events."""

from collections.abc import Iterator
from contextlib import ExitStack
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from functools import partial
from pathlib import Path

import pytest

from tests.fakes.edges import DATA, wired_app
from tests.fakes.fake_clock import FakeClock
from tests.fakes.fake_command_runner import FakeCommandRunner
from tests.fakes.fake_sleeper import FakeSleeper
from tests.modules.workflow.application.services.governed_host import BROKEN, adaptive, fixed
from tests.modules.workflow.application.wired import WT, Wired, running, wired
from unlit.kernel.stop import StopSignal
from unlit.modules.workflow.application.logic.gates import verification_passed_gate
from unlit.modules.workflow.application.logic.slot_wait import SLOT_INTERRUPTED_DETAIL
from unlit.modules.workflow.application.services.attempt_service import AttemptService
from unlit.modules.workflow.application.services.gate_evaluation import GateEvaluationService
from unlit.modules.workflow.application.services.slot_wait import SlotWaitService
from unlit.modules.workflow.application.services.step_runner import StepRunnerService
from unlit.modules.workflow.application.services.verify import VerifyService
from unlit.modules.workflow.domain.command_result import CommandResult
from unlit.modules.workflow.domain.errors import EngineError, JournalBusy, SlotWaitInterrupted, WalkCancelled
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


def a_rig(stack, *, run=True, folders=(), files=None, cancelled=None, commands=(), governed=None, stop=None,
          gates_max=None, sleeper=None, gate_nice=None):
    w = wired(now=FIXED, folders=[WT], commands=commands, governed=governed, sleeper=sleeper)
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
                               settings=StepSettings(STORY_ID, SUBTASK, place if run else None, gates_max, gate_nice),
                               slots=SlotWaitService(ports.slots, ports.journal, w.fakes.sleeper),
                               cancelled=cancelled, stop=stop)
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
    suite = VerifyService(rig.w.fakes.commands, rig.w.app.ports.workflow.logs, rig.w.app.ports.workflow.journal)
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


GATE_SLOTS = DATA / "unlit" / "governor" / "slots" / "gate"
WITHHELD = "waiting for a gate slot: 1 running, limit 1 (limit)"
GREEN = [(["uv"], CommandResult(0, "1 passed\n", ""))]
SUITE = {"commands": ["uv run pytest"], "worktree": str(WT)}


class CountingSleeper(FakeSleeper):
    """A sleeper that notes, at each pause, how many calls `commands` had received; the test sets `clock` and
    `commands` once the rig is built."""

    def __init__(self) -> None:
        super().__init__()
        self.commands = FakeCommandRunner()
        self.ran: list[int] = []

    def sleep(self, seconds: float) -> None:
        super().sleep(seconds)
        self.ran.append(len(self.commands.calls))


def heavy_verify_step(rig):
    suite = VerifyService(rig.w.fakes.commands, rig.w.app.ports.workflow.logs, rig.w.app.ports.workflow.journal)
    return Step("verify", suite.run_suite, gates=(verification_passed_gate,), heavy=True)


def gate_held_elsewhere(rig):
    """A second governed app over the rig's fakes (another controller on the same machine) holding one gate slot, and
    the hold it was granted."""
    other = wired_app(rig.w.fakes, governed=True)
    answer = other.ports.workflow.slots.claim("gate", None)
    assert answer.hold is not None
    return other, answer.hold


def gates_free(rig) -> bool:
    """Whether a gate claim through the rig's own app is granted now; a granted slot is given back at once."""
    slots = rig.w.app.ports.workflow.slots
    answer = slots.claim("gate", None)
    if answer.hold is None:
        return False
    slots.release(answer.hold)
    return True


def asked() -> StopSignal:
    stop = StopSignal()
    stop.trigger(STORY_ID)
    return stop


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
    before = sorted(rig.place.folder.rglob("*"))
    rig.runner.run(Step("verify", logging_step([])), {})
    assert (sorted(rig.place.folder.rglob("*")), rig.at(Path(CARD_ID)).exists()) == (before, False)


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


def test_a_heavy_step_takes_a_gate_slot_and_gives_it_back(stack):
    rig = a_rig(stack, governed=fixed(2, 1), commands=GREEN, stop=asked())

    outcome = rig.runner.run(heavy_verify_step(rig), SUITE)

    assert (outcome.ok, (GATE_SLOTS / "1.lock").exists(), gates_free(rig)) == (True, True, True)
    assert (phase_rows(rig), rig.w.fakes.sleeper.sleeps) == ([("verify", "started", None), ("verify", "done", None)], [])


def test_a_light_step_takes_none(stack):
    rig = a_rig(stack, governed=fixed(2, 1), commands=GREEN)

    outcome = rig.runner.run(verify_step(rig), SUITE)

    assert (outcome.ok, GATE_SLOTS.exists()) == (True, False)


def test_a_withheld_suite_waits_and_the_phase_says_so(stack):
    sleeper = CountingSleeper()
    rig = a_rig(stack, governed=adaptive(), commands=GREEN, sleeper=sleeper)
    sleeper.clock, sleeper.commands = rig.w.fakes.clock, rig.w.fakes.commands
    other, hold = gate_held_elsewhere(rig)

    outcome = rig.runner.run(heavy_verify_step(rig), SUITE)

    other.ports.workflow.slots.release(hold)
    assert outcome.ok is True
    assert phase_rows(rig) == [
        ("verify", "started", None), ("verify", "started", WITHHELD), ("verify", "started", None), ("verify", "done", None)]
    assert [record.started_at for record in phase_records(rig)] == [FIXED] * 4
    assert (sleeper.sleeps, sleeper.ran, len(rig.w.fakes.commands.calls)) == ([5.0] * 9, [0] * 9, 1)


@pytest.mark.parametrize("config, gates_max, elsewhere, detail", [
    pytest.param(fixed(1, 1), None, True, WITHHELD, id="the machine's limit"),
    pytest.param(fixed(2, 2), 1, False, "waiting for a gate slot: 1 running, limit 2 (project ceiling)",
                 id="the step runner's gates_max"),
])
def test_a_stop_during_the_wait_records_the_interruption_and_raises(stack, config, gates_max, elsewhere, detail):
    rig = a_rig(stack, governed=config, commands=GREEN, stop=asked(), gates_max=gates_max)
    holder = wired_app(rig.w.fakes, governed=True) if elsewhere else rig.w.app
    hold = holder.ports.workflow.slots.claim("gate", None).hold
    assert hold is not None

    with pytest.raises(SlotWaitInterrupted) as raised:
        rig.runner.run(heavy_verify_step(rig), SUITE)

    holder.ports.workflow.slots.release(hold)
    assert (raised.value.phase, rig.w.fakes.commands.calls, rig.w.fakes.sleeper.sleeps) == ("verify", [], [])
    assert phase_rows(rig) == [
        ("verify", "started", None), ("verify", "started", detail), ("verify", "started", SLOT_INTERRUPTED_DETAIL)]


def test_a_cancel_during_the_wait_raises_and_records_nothing_more(stack):
    answers = iter([False])
    rig = a_rig(stack, governed=fixed(2, 1), commands=GREEN, cancelled=lambda: next(answers, True))
    other, hold = gate_held_elsewhere(rig)

    with pytest.raises(WalkCancelled):
        rig.runner.run(heavy_verify_step(rig), SUITE)

    other.ports.workflow.slots.release(hold)
    assert (phase_rows(rig), rig.w.fakes.commands.calls, rig.w.fakes.sleeper.sleeps) == ([("verify", "started", None)], [], [])


def test_a_heavy_step_that_raises_gives_its_slot_back_and_is_recorded_failed(stack):
    rig = a_rig(stack, governed=fixed(2, 1))

    outcome = rig.runner.run(Step("verify", raising_step, heavy=True), {})

    assert (outcome.ok, outcome.detail, (GATE_SLOTS / "1.lock").exists(), gates_free(rig)) == (
        False, "RuntimeError: boom", True, True)
    assert phase_rows(rig) == [("verify", "started", None), ("verify", "failed", "RuntimeError: boom")]


def test_a_heavy_step_whose_claim_cannot_be_decided_fails_unrun(stack):
    called = []
    rig = a_rig(stack, governed=BROKEN)

    outcome = rig.runner.run(Step("verify", lambda: called.append(1) or {}, heavy=True), {})

    assert (outcome.ok, outcome.detail.startswith("SlotsRefused: "), "gates_max" in outcome.detail, called) == (
        False, True, True, [])
    assert phase_rows(rig)[-1][:2] == ("verify", "failed")


NICE_MACHINE = fixed(2, 1) + "gate_nice = 7\n"


def nice_step(seen):
    def nice_step(nice=0):
        seen.append(nice)
        return {}

    return nice_step


def test_a_suite_step_gets_the_repositorys_niceness(stack):
    rig = a_rig(stack, commands=GREEN, gate_nice=10)

    outcome = rig.runner.run(verify_step(rig), SUITE)

    assert (outcome.ok, rig.w.fakes.commands.niceness) == (True, [10])


def test_a_suite_step_with_no_niceness_runs_at_its_default(stack):
    rig = a_rig(stack, commands=GREEN)

    outcome = rig.runner.run(verify_step(rig), SUITE)

    assert (outcome.ok, rig.w.fakes.commands.niceness) == (True, [0])


def test_a_suite_step_with_no_repository_value_gets_the_machines_niceness(stack):
    rig = a_rig(stack, commands=GREEN, governed=NICE_MACHINE)

    outcome = rig.runner.run(verify_step(rig), SUITE)

    assert (outcome.ok, rig.w.fakes.commands.niceness) == (True, [7])


@pytest.mark.parametrize("gate_nice", [15, 0])
def test_the_repositorys_niceness_wins_over_the_machines(stack, gate_nice):
    rig = a_rig(stack, commands=GREEN, governed=NICE_MACHINE, gate_nice=gate_nice)

    outcome = rig.runner.run(verify_step(rig), SUITE)

    assert (outcome.ok, rig.w.fakes.commands.niceness) == (True, [gate_nice])


def test_a_broken_machine_file_runs_the_suite_at_its_default_niceness(stack):
    rig = a_rig(stack, commands=GREEN, governed=BROKEN)

    outcome = rig.runner.run(verify_step(rig), SUITE)

    assert (outcome.ok, rig.w.fakes.commands.niceness) == (True, [0])


@pytest.mark.parametrize("gate_nice, seen", [
    pytest.param(10, [10], id="the engine's value"),
    pytest.param(None, [0], id="no value leaves the step's default"),
])
def test_the_engines_niceness_wins_over_args_and_the_table(stack, gate_nice, seen):
    found = []
    outcome = a_rig(stack, gate_nice=gate_nice).runner.run(Step("verify", nice_step(found), args={"nice": 3}), {"nice": 4})
    assert (outcome.ok, found) == (True, seen)


def test_a_step_that_does_not_declare_nice_is_called_without_it(stack):
    seen = []

    def step(**kwargs):
        seen.append(kwargs)
        return {}

    outcome = a_rig(stack, governed=NICE_MACHINE, gate_nice=15).runner.run(Step("verify", step), {"nice": 3})
    assert (outcome.ok, seen) == (True, [{}])
