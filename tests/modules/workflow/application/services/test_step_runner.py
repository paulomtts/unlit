"""Integration: `StepRunnerService` driven through its ports: a mocked journal, fake files and a fake clock."""

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from functools import partial
from pathlib import Path
from unittest.mock import Mock, call

import pytest

from tests.fakes.fake_clock import FakeClock
from tests.fakes.fake_command_runner import FakeCommandRunner
from tests.fakes.fake_dispatch_files import FakeDispatchFiles
from tests.fakes.fake_suite_logs import FakeSuiteLogs
from unlit.modules.workflow.application.logic.gates import verification_passed_gate
from unlit.modules.workflow.application.ports.step_journal import StepJournal
from unlit.modules.workflow.application.services.attempt_service import AttemptService
from unlit.modules.workflow.application.services.gate_evaluation import GateEvaluationService
from unlit.modules.workflow.application.services.step_runner import StepRunnerService
from unlit.modules.workflow.application.services.verify import VerifyService
from unlit.modules.workflow.domain.command_result import CommandResult
from unlit.modules.workflow.domain.errors import JournalBusy, WalkCancelled
from unlit.modules.workflow.domain.journal import PhaseRecord
from unlit.modules.workflow.domain.phases import Step
from unlit.modules.workflow.domain.step_run import RunPlace, StepSettings
from unlit.modules.workflow.domain.subtask_summary import SubtaskSummary

RUN_ID = "run-2026-09-30-01"
STORY_ID = "223f9973"
CARD_ID = "4957ac74"
FIXED = datetime(2026, 9, 30, tzinfo=UTC)
RUN_FOLDER = Path("/d/unlit/runs") / RUN_ID
WT = "/wt"
NON_MAPPING_GATE = (
    "EngineError: phase 'a', function 'chatty': gate returned int; a gate returns None to pass or a mapping verdict to "
    "fail, and anything else would be read as a pass by accident"
)


@dataclass(frozen=True)
class Subtask:
    card_id: str
    branch: str
    base_branch: str
    worktree_path: Path | None


SUBTASK = Subtask(CARD_ID, f"m13/task-add-gateverdict-and-the-{CARD_ID}", "m13/story-base", Path("/w"))
PLACE = RunPlace(RUN_ID, RUN_FOLDER)


def attempt(n, phase="verify"):
    return RUN_FOLDER / CARD_ID / f"{phase}.{n}"


@dataclass
class Rig:
    runner: StepRunnerService
    journal: Mock
    disk: FakeDispatchFiles
    clock: FakeClock


def a_rig(run=PLACE, *, folders=(), files=None, cancelled=None):
    disk = FakeDispatchFiles(folders, files)
    journal = Mock(spec=StepJournal)
    clock = FakeClock(FIXED)
    runner = StepRunnerService(journal=journal, attempts=AttemptService(disk), gates=GateEvaluationService(), clock=clock,
                               settings=StepSettings(STORY_ID, SUBTASK, run), cancelled=cancelled)
    return Rig(runner, journal, disk, clock)


def phase_rows(journal):
    calls = journal.record_phase.call_args_list
    assert all(c.args[:2] == (STORY_ID, CARD_ID) for c in calls)
    return [(c.args[2].name, c.args[2].status, c.args[2].detail) for c in calls]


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


def test_a_clean_step_is_recorded_started_then_done():
    rig = a_rig()

    def step():
        rig.clock.advance(5)
        return {"ok": True}

    outcome = rig.runner.run(Step("verify", step), {})
    assert (outcome.ok, outcome.result, outcome.detail, outcome.warnings, outcome.skip_to) == (
        True, {"ok": True}, None, [], None)
    assert rig.journal.record_phase.call_args_list == [
        call(STORY_ID, CARD_ID, PhaseRecord("verify", "deterministic", "started", FIXED, None, None)),
        call(STORY_ID, CARD_ID, PhaseRecord("verify", "deterministic", "done", FIXED, FIXED + timedelta(seconds=5), None)),
    ]
    assert rig.clock.reads == 2


def test_a_raising_gate_is_recorded_failed_with_its_error_text():
    later_calls = []

    def exploding(result):
        raise ValueError("gate blew up")

    def later(result):
        later_calls.append(result)

    rig = a_rig()
    outcome = rig.runner.run(Step("verify", lambda: {"ok": True}, gates=(exploding, later)), {})
    assert (outcome.ok, outcome.detail, later_calls) == (False, "ValueError: gate blew up", [])
    assert phase_rows(rig.journal) == [("verify", "started", None), ("verify", "failed", "ValueError: gate blew up")]


def test_a_busy_journal_error_from_the_step_propagates():
    busy = JournalBusy("the store stayed busy")

    def step():
        raise busy

    rig = a_rig()
    with pytest.raises(JournalBusy) as caught:
        rig.runner.run(Step("verify", step), {})
    assert caught.value is busy
    assert phase_rows(rig.journal) == [("verify", "started", None)]


BUSY = JournalBusy("the store stayed busy")


def busy_gate(result):
    raise BUSY


def busy_when(result):
    raise BUSY


@pytest.mark.parametrize("phase", [
    pytest.param(Step("verify", lambda: {}, gates=(busy_gate,)), id="from a gate"),
    pytest.param(Step("verify", lambda: {}, when=busy_when, skip_to="c"), id="from the predicate"),
])
def test_a_busy_journal_error_from_a_gate_or_the_predicate_propagates(phase):
    rig = a_rig()
    with pytest.raises(JournalBusy) as caught:
        rig.runner.run(phase, {})
    assert (caught.value is BUSY, phase_rows(rig.journal)) == (True, [("verify", "started", None)])


def test_a_non_mapping_gate_is_recorded_failed_as_an_engine_error():
    def chatty(result):
        return 3

    rig = a_rig()
    outcome = rig.runner.run(Step("a", lambda: {}, gates=(chatty,)), {})
    assert (outcome.ok, outcome.detail) == (False, NON_MAPPING_GATE)
    assert phase_rows(rig.journal)[-1] == ("a", "failed", NON_MAPPING_GATE)


def test_earlier_warnings_stay_when_a_later_gate_breaks():
    def first(result):
        return {"warn": "one"}

    def second(result):
        return {"warn": "two"}

    def exploding(result):
        raise OSError("disk went away")

    rig = a_rig()
    outcome = rig.runner.run(Step("a", lambda: {}, gates=(first, second, exploding)), {})
    assert (outcome.ok, outcome.detail, outcome.warnings) == (
        False, "OSError: disk went away", ["phase 'a' gate 'first' warned: one", "phase 'a' gate 'second' warned: two"])


def test_a_fail_verdict_is_recorded_with_its_message():
    def g(result):
        return {"k": "v"}

    rig = a_rig()
    outcome = rig.runner.run(Step("a", lambda: {}, gates=(g,)), {})
    assert (outcome.ok, outcome.detail, outcome.result) == (False, "phase 'a' gate 'g' failed: k=v", None)
    assert phase_rows(rig.journal)[-1] == ("a", "failed", "phase 'a' gate 'g' failed: k=v")


def test_warnings_before_a_failing_gate_stay_on_the_outcome():
    def first(result):
        return {"warn": "one"}

    def blocked(result):
        return {"k": "v"}

    rig = a_rig()
    outcome = rig.runner.run(Step("a", lambda: {}, gates=(first, blocked)), {})
    assert (outcome.ok, outcome.detail, outcome.warnings) == (
        False, "phase 'a' gate 'blocked' failed: k=v", ["phase 'a' gate 'first' warned: one"])


def test_a_broken_verdict_goes_through_the_catch_all():
    def gone(result):
        raise KeyError("gone")

    rig = a_rig()
    outcome = rig.runner.run(Step("a", lambda: {}, gates=(gone,)), {})
    assert (outcome.ok, outcome.detail) == (False, "KeyError: 'gone'")
    assert phase_rows(rig.journal)[-1] == ("a", "failed", "KeyError: 'gone'")


def test_a_warning_gate_passes_with_its_warning():
    def careful(result):
        return {"warn": "slow"}

    rig = a_rig()
    outcome = rig.runner.run(Step("a", lambda: {}, gates=(careful,)), {})
    assert (outcome.ok, outcome.warnings) == (True, ["phase 'a' gate 'careful' warned: slow"])
    assert phase_rows(rig.journal)[-1] == ("a", "done", None)


def test_a_step_returning_a_non_mapping_fails_with_the_engine_error():
    def step():
        return []

    rig = a_rig()
    outcome = rig.runner.run(Step("verify", step), {})
    assert (outcome.ok, outcome.detail) == (False, (
        "EngineError: phase 'verify', function 'step': returned list, but a deterministic phase must return a mapping: "
        "a gate or a later `when` would read anything else as closed and the run would branch wrongly"))


def test_an_unbindable_step_fails_before_it_is_called():
    called = []

    def step(missing):
        called.append(missing)
        return {}

    rig = a_rig()
    outcome = rig.runner.run(Step("verify", step), {})
    assert (outcome.ok, outcome.detail) == (False, (
        "EngineError: phase 'verify', function 'step', parameter 'missing': no value for a required parameter "
        "(available: nothing)"))
    assert (called, rig.disk.calls) == ([], [])


def test_a_callable_with_no_name_is_labelled_by_its_repr():
    def needs(missing, extra):
        return {}

    run = partial(needs, extra=1)
    rig = a_rig()
    outcome = rig.runner.run(Step("verify", run), {})
    assert outcome.detail == (
        f"EngineError: phase 'verify', function {repr(run)!r}, parameter 'missing': no value for a required parameter "
        "(available: nothing)")


def test_a_base_exception_from_the_step_propagates_unrecorded():
    class Halt(BaseException):
        pass

    def step():
        raise Halt()

    rig = a_rig()
    with pytest.raises(Halt):
        rig.runner.run(Step("verify", step), {})
    assert (phase_rows(rig.journal), rig.clock.reads) == ([("verify", "started", None)], 1)


def test_a_busy_started_write_stops_before_the_step():
    called = []
    rig = a_rig()
    rig.journal.record_phase.side_effect = JournalBusy("b")
    with pytest.raises(JournalBusy):
        rig.runner.run(Step("verify", lambda: called.append(1) or {}), {})
    assert called == []


def test_a_failing_done_write_propagates():
    rig = a_rig()
    rig.journal.record_phase.side_effect = [None, JournalBusy("b")]
    with pytest.raises(JournalBusy):
        rig.runner.run(Step("verify", lambda: {}), {})


@pytest.mark.parametrize("answer, skip_to, declared, then, asked", [
    pytest.param(True, "c", True, "c", 1, id="a true when jumps to skip_to"),
    pytest.param(False, "c", True, None, 1, id="a false when falls through"),
    pytest.param(True, None, True, None, 0, id="a when with no skip_to is never asked"),
    pytest.param(True, "c", False, None, 0, id="a skip_to with no when does not jump"),
])
def test_skip_to(answer, skip_to, declared, then, asked):
    seen = []

    def when(result):
        seen.append(result)
        return answer

    rig = a_rig()
    outcome = rig.runner.run(Step("a", lambda: {"x": 1}, when=when if declared else None, skip_to=skip_to), {})
    assert (outcome.ok, outcome.skip_to, seen) == (True, then, [{"x": 1}] * asked)


def test_a_raising_predicate_is_recorded_failed():
    def when(result):
        raise RuntimeError("x")

    rig = a_rig()
    outcome = rig.runner.run(Step("a", lambda: {}, when=when, skip_to="c"), {})
    assert (outcome.ok, outcome.detail) == (False, "RuntimeError: x")
    assert phase_rows(rig.journal)[-1] == ("a", "failed", "RuntimeError: x")


def test_a_failed_outcome_carries_no_result_and_no_skip():
    def blocked(result):
        return {"k": "v"}

    rig = a_rig()
    outcome = rig.runner.run(Step("a", lambda: {"x": 1}, gates=(blocked,), when=lambda: True, skip_to="c"), {})
    assert (outcome.ok, outcome.result, outcome.skip_to) == (False, None, None)


def test_a_declaring_step_gets_a_fresh_attempt_folder_each_call():
    seen = []
    rig = a_rig()
    step = Step("verify", logging_step(seen))
    first, second = rig.runner.run(step, {}), rig.runner.run(step, {})
    assert (first.ok, second.ok, seen) == (True, True, [attempt(1), attempt(2)])
    assert {attempt(1), attempt(2)} <= rig.disk.folders


@pytest.mark.parametrize("run", [
    pytest.param(PLACE, id="with a run"),
    pytest.param(None, id="with no run"),
])
def test_no_attempt_folder_is_made_for_a_step_that_does_not_declare_log_dir(run):
    rig = a_rig(run)
    outcome = rig.runner.run(Step("verify", lambda: {}), {})
    assert (outcome.ok, rig.disk.calls) == (True, [])


def test_the_engines_log_dir_wins_over_args_and_the_table():
    seen = []
    rig = a_rig()
    rig.runner.run(Step("verify", logging_step(seen), args={"log_dir": "/elsewhere"}), {"log_dir": "/from-the-table"})
    assert seen == [attempt(1)]


def test_an_earlier_attempt_folder_is_never_reused():
    evidence = attempt(1) / "stdout.log"
    seen = []
    rig = a_rig(folders=[attempt(1)], files={evidence: b"the first run's evidence\n"})
    rig.runner.run(Step("verify", logging_step(seen)), {})
    assert (seen, rig.disk.files[evidence], rig.disk.writes) == ([attempt(2)], b"the first run's evidence\n", [])


def test_with_no_run_the_step_keeps_its_log_dir_default():
    seen = []
    rig = a_rig(None)
    outcome = rig.runner.run(Step("verify", logging_step(seen), args={"log_dir": "/elsewhere"}), {})
    assert (outcome.ok, seen) == (True, [None])
    assert phase_rows(rig.journal) == [("verify", "started", None), ("verify", "done", None)]


def test_with_no_run_a_declaring_step_touches_no_files():
    rig = a_rig(None)
    rig.runner.run(Step("verify", logging_step([])), {})
    assert rig.disk.calls == []


def test_an_attempt_folder_that_cannot_be_made_fails_the_phase():
    seen = []
    rig = a_rig(files={attempt(1): b"in the way"})
    outcome = rig.runner.run(Step("verify", logging_step(seen)), {})
    assert (outcome.ok, outcome.detail, seen) == (False, (
        f"EngineError: phase 'verify': cannot make the attempt folder {attempt(1)}: FileExistsError: [Errno 17] File "
        f"exists: '{attempt(1)}'"), [])
    assert phase_rows(rig.journal)[-1][:2] == ("verify", "failed")


def test_a_red_verify_leaves_its_logs_in_the_attempt_folder():
    runner = FakeCommandRunner([(["boom"], CommandResult(1, "7 passed\n", "E boom\n"))], directories=[WT])
    logs = FakeSuiteLogs([attempt(1)])
    rig = a_rig()
    step = Step("verify", VerifyService(runner, logs).run_suite, gates=(verification_passed_gate,))
    outcome = rig.runner.run(step, {"commands": ["boom"], "worktree": WT})
    assert (outcome.ok, phase_rows(rig.journal)[-1][:2]) == (False, ("verify", "failed"))
    assert logs.files[attempt(1) / "stdout.log"] == "==> boom (exit 1)\n7 passed\n"
    assert logs.files[attempt(1) / "stderr.log"] == "==> boom (exit 1)\nE boom\n"


def test_a_declaring_step_gets_the_runs_id():
    seen = []
    a_rig().runner.run(Step("verify", run_id_step(seen)), {})
    assert seen == [RUN_ID]


def test_the_engines_run_id_wins_over_args_and_the_table():
    seen = []
    outcome = a_rig().runner.run(Step("verify", run_id_step(seen), args={"run_id": "other"}), {"run_id": "from-the-table"})
    assert (outcome.ok, seen) == (True, [RUN_ID])


def test_with_no_run_the_step_keeps_its_run_id_default():
    seen = []
    outcome = a_rig(None).runner.run(Step("verify", run_id_step(seen), args={"run_id": "other"}), {"run_id": "from-the-table"})
    assert (outcome.ok, seen) == (True, [None])


def test_a_step_that_does_not_declare_run_id_is_called_without_it():
    seen = []

    def step(**kwargs):
        seen.append(kwargs)
        return {}

    def plain(card):
        seen.append({"card": card})
        return {}

    rig = a_rig()
    first = rig.runner.run(Step("verify", step), {"run_id": "from-the-table"})
    second = rig.runner.run(Step("verify", plain), {"run_id": "x", "card": CARD_ID})
    assert (first.ok, second.ok, seen) == (True, True, [{}, {"card": CARD_ID}])


def test_the_verify_step_hands_its_runner_the_run_and_card_ids():
    runner = FakeCommandRunner([(["uv"], CommandResult(0, "ok\n", ""))], directories=[WT])
    rig = a_rig()
    step = Step("verify", VerifyService(runner, FakeSuiteLogs([attempt(1)])).run_suite, gates=(verification_passed_gate,))
    outcome = rig.runner.run(step, {"commands": ["uv run pytest"], "worktree": WT, "card": CARD_ID})
    assert (outcome.ok, set(outcome.result)) == (True, {"passed", "verified", "detail"})
    assert runner.calls == [(["uv", "run", "pytest"], WT, {"UNLIT_RUN_ID": RUN_ID, "UNLIT_CARD_ID": CARD_ID})]


def test_escalate_marks_the_summary_and_records_the_subtask():
    rig = a_rig()
    summary = SubtaskSummary(results={"a": 1}, warnings=["w"])
    returned = rig.runner.escalate(summary, "verify", "boom")
    assert returned is summary
    assert (summary.status, summary.failed_phase, summary.detail, summary.results, summary.warnings) == (
        "escalated", "verify", "boom", {"a": 1}, ["w"])
    assert rig.journal.record_subtask.call_args_list == [call(STORY_ID, SUBTASK, "escalated")]


def test_stop_marks_the_summary_and_leaves_failed_phase_alone():
    rig = a_rig()
    summary = SubtaskSummary(results={"a": 1}, warnings=["w"], failed_phase="review")
    returned = rig.runner.stop(summary, "integrate")
    assert returned is summary
    assert (summary.status, summary.before_phase, summary.detail, summary.failed_phase, summary.results) == (
        "stopped", "integrate", "stopped before integrate", "review", {"a": 1})
    assert rig.journal.record_subtask.call_args_list == [call(STORY_ID, SUBTASK, "stopped")]


def test_record_status_records_the_subtask():
    rig = a_rig()
    rig.runner.record_status("done")
    assert rig.journal.record_subtask.call_args_list == [call(STORY_ID, SUBTASK, "done")]


def test_a_busy_subtask_write_propagates_after_the_summary_changed():
    rig = a_rig()
    rig.journal.record_subtask.side_effect = JournalBusy("b")
    summary = SubtaskSummary()
    with pytest.raises(JournalBusy):
        rig.runner.escalate(summary, "verify", "boom")
    assert summary.status == "escalated"


@pytest.mark.parametrize("cancelled_before_the_step, rows", [
    pytest.param(True, [], id="a step cancelled before it started records nothing and is not run"),
    pytest.param(False, [("verify", "started", None)], id="a step cancelled while it ran records nothing more"),
])
def test_a_cancelled_step_writes_nothing_after_the_cancel(cancelled_before_the_step, rows):
    state = {"cancelled": cancelled_before_the_step}
    ran: list[str] = []

    def step():
        ran.append("ran")
        state["cancelled"] = True
        return {"ok": True}

    rig = a_rig(cancelled=lambda: state["cancelled"])

    with pytest.raises(WalkCancelled):
        rig.runner.run(Step("verify", step), {})

    assert (phase_rows(rig.journal), ran == ["ran"]) == (rows, not cancelled_before_the_step)


def test_a_failing_gate_marks_the_outcome_a_gate_failure():
    def g(result):
        return {"k": "v"}

    rig = a_rig()
    outcome = rig.runner.run(Step("a", lambda: {}, gates=(g,)), {})
    assert (outcome.ok, outcome.gate_failed, outcome.detail) == (False, True, "phase 'a' gate 'g' failed: k=v")
    assert phase_rows(rig.journal) == [("a", "started", None), ("a", "failed", "phase 'a' gate 'g' failed: k=v")]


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
def test_only_a_gate_verdict_marks_a_gate_failure(phase, files, ok):
    outcome = a_rig(files=files).runner.run(phase, {})
    assert (outcome.ok, outcome.gate_failed) == (ok, False)
