"""Integration: a verification suite judged in a worktree, answered as a result through the controller."""

from collections.abc import Callable
from pathlib import Path

import pytest

from tests.fakes.edges import DATA, wired_app
from tests.fakes.fake_command_runner import FakeCommandRunner
from tests.fakes.fake_sleeper import FakeSleeper
from tests.modules.workflow.application.services.governed_host import BROKEN, adaptive, fixed
from tests.modules.workflow.application.wired import REPO, WT, Wired, wired
from unlit.kernel.stop import StopSignal
from unlit.modules.workflow.application.logic.slot_wait import SLOT_INTERRUPTED_DETAIL
from unlit.modules.workflow.contract import (
    StepRefused,
    SuiteFailed,
    SuiteMissing,
    SuiteStopped,
    SuiteUnrunnable,
    SuiteVerified,
    VerifySuite,
)
from unlit.modules.workflow.domain.command_result import CommandResult
from unlit.modules.workflow.domain.errors import SlotsRefused
from unlit.modules.workflow.domain.slots import NEW_PLACE

CWD = str(WT)
MISSING = REPO / "missing"
GATE_SLOTS = DATA / "unlit" / "governor" / "slots" / "gate"
GREEN = CommandResult(0, "1 passed\n", "")
RED = CommandResult(1, "", "1 failed\n")
CALLER_EMPTY = (
    "no full-suite command is available for this repo, so nothing downstream could verify this subtask — Ship would run"
    " zero commands and still report success. The caller passed an empty verification.fullSuite; the orchestrator"
    " discovers these from origin/<baseBranch>, so check that the base branch actually documents its test commands."
    " Document the command, pass verification.fullSuite explicitly, or set allowNoVerification: true to proceed"
    " unverified on purpose."
)

ROWS = [
    pytest.param([(["ruff"], GREEN), (["pytest"], GREEN)], VerifySuite(WT, ("ruff check", "pytest"), False),
                 SuiteVerified(), [(["ruff", "check"], CWD), (["pytest"], CWD)], id="a green suite is verified"),
    pytest.param([(["ruff"], GREEN), (["pytest"], RED)], VerifySuite(WT, ("ruff check", "pytest"), False),
                 SuiteFailed("verification failed: pytest — exit 1 — 1 failed"), [(["ruff", "check"], CWD), (["pytest"], CWD)],
                 id="a red command fails with the suite's detail"),
    pytest.param([(["pytest"], RED)], VerifySuite(WT, ("pytest",), True),
                 SuiteFailed("verification failed: pytest — exit 1 — 1 failed"), [(["pytest"], CWD)],
                 id="an opt-out does not skip a given suite"),
    pytest.param([], VerifySuite(WT, (), False), SuiteMissing(CALLER_EMPTY), [],
                 id="an empty suite not allowed is missing and runs nothing"),
    pytest.param([], VerifySuite(WT, (), True), SuiteVerified(), [],
                 id="an empty suite allowed is verified and runs nothing"),
    pytest.param([(["nope"], FileNotFoundError(2, "No such file or directory", "nope"))],
                 VerifySuite(WT, ("nope",), False),
                 SuiteUnrunnable("could not run nope: [Errno 2] No such file or directory: 'nope' (argv=['nope'])"),
                 [(["nope"], CWD)], id="a command that cannot start is unrunnable naming it"),
    pytest.param([], VerifySuite(MISSING, ("pytest",), False),
                 StepRefused(f"verify.run_suite needs an existing absolute worktree directory, got {MISSING!r}"),
                 [], id="a worktree that does not exist is refused"),
    pytest.param([], VerifySuite(Path("wt"), ("pytest",), False),
                 StepRefused("verify.run_suite needs an existing absolute worktree directory, got PosixPath('wt')"),
                 [], id="a relative worktree is refused"),
]


@pytest.mark.parametrize("given, when, then, ran", ROWS)
def test_verify_suite(given, when, then, ran):
    w = wired(commands=given, folders=[WT])

    result = w.workflow.verify_suite(when)

    assert (result, [(argv, cwd) for argv, cwd, _env in w.fakes.commands.calls]) == (then, ran)


UNSTARTABLE = FileNotFoundError(2, "No such file or directory", "nope")


class CountingSleeper(FakeSleeper):
    """A sleeper that notes, at each pause, how many calls `commands` had received; the test sets `clock` and
    `commands` once `wired` has built them."""

    def __init__(self) -> None:
        super().__init__()
        self.commands = FakeCommandRunner()
        self.ran: list[int] = []

    def sleep(self, seconds: float) -> None:
        super().sleep(seconds)
        self.ran.append(len(self.commands.calls))


def gates_free(w: Wired) -> bool:
    """Whether a gate claim through `w`'s own app is granted now; a granted slot is given back at once."""
    slots = w.app.ports.workflow.slots
    answer = slots.claim("gate", None)
    if answer.hold is None:
        return False
    slots.release(answer.hold)
    return True


def ran(w: Wired) -> list[tuple[list[str], str]]:
    return [(argv, cwd) for argv, cwd, _env in w.fakes.commands.calls]


GOVERNED_ROWS = [
    pytest.param([(["ruff"], GREEN), (["pytest"], GREEN)], VerifySuite(WT, ("ruff check", "pytest"), False),
                 SuiteVerified(), [(["ruff", "check"], CWD), (["pytest"], CWD)],
                 id="the suite takes a gate slot and gives it back"),
    pytest.param([(["ruff"], GREEN), (["pytest"], RED)], VerifySuite(WT, ("ruff check", "pytest"), False),
                 SuiteFailed("verification failed: pytest — exit 1 — 1 failed"), [(["ruff", "check"], CWD), (["pytest"], CWD)],
                 id="a red suite gives the slot back"),
    pytest.param([], VerifySuite(MISSING, ("pytest",), False),
                 StepRefused(f"verify.run_suite needs an existing absolute worktree directory, got {MISSING!r}"),
                 [], id="a missing worktree is refused and gives the slot back"),
]


@pytest.mark.parametrize("given, when, then, commands", GOVERNED_ROWS)
def test_a_governed_suite_holds_a_gate_slot_and_gives_it_back(given, when, then, commands):
    w = wired(commands=given, folders=[WT], governed=fixed(2, 1))

    result = w.workflow.verify_suite(when)

    assert (result, ran(w)) == (then, commands)
    assert ((GATE_SLOTS / "1.lock").exists(), gates_free(w), w.fakes.sleeper.sleeps) == (True, True, [])


def test_a_command_that_cannot_start_gives_the_slot_back():
    w = wired(commands=[(["nope"], UNSTARTABLE)], folders=[WT], governed=fixed(2, 1))

    result = w.workflow.verify_suite(VerifySuite(WT, ("nope",), False))

    assert result == SuiteUnrunnable(
        "could not run nope: [Errno 2] No such file or directory: 'nope' (argv=['nope'])")
    assert ((GATE_SLOTS / "1.lock").exists(), gates_free(w)) == (True, True)


@pytest.mark.parametrize("allowed, then", [
    pytest.param(True, SuiteVerified(), id="allowed"),
    pytest.param(False, SuiteMissing(CALLER_EMPTY), id="not allowed"),
])
def test_an_empty_suite_takes_no_slot(allowed, then):
    w = wired(folders=[WT], governed=fixed(2, 1))

    result = w.workflow.verify_suite(VerifySuite(WT, (), allowed))

    assert (result, ran(w), GATE_SLOTS.exists()) == (then, [], False)


def test_a_suite_that_finds_the_slots_full_waits_for_the_limit_to_rise():
    sleeper = CountingSleeper()
    w = wired(commands=[(["pytest"], GREEN)], folders=[WT], governed=adaptive(), sleeper=sleeper)
    sleeper.clock, sleeper.commands = w.fakes.clock, w.fakes.commands
    other = wired_app(w.fakes, governed=True)
    hold = other.ports.workflow.slots.claim("gate", None).hold
    assert hold is not None

    result = w.workflow.verify_suite(VerifySuite(WT, ("pytest",), False))

    other.ports.workflow.slots.release(hold)
    assert (result, ran(w)) == (SuiteVerified(), [(["pytest"], CWD)])
    assert (sleeper.sleeps, sleeper.ran) == ([5.0] * 9, [0] * 9)


def test_a_broken_machine_file_refuses_the_suite():
    w = wired(commands=[(["pytest"], GREEN)], folders=[WT], governed=BROKEN)

    with pytest.raises(SlotsRefused):
        w.workflow.verify_suite(VerifySuite(WT, ("pytest",), False))

    assert ran(w) == []


class ReleasingSleeper(FakeSleeper):
    """A sleeper that calls `release` on its first sleep only; the test sets `release` once `wired` has built the app."""

    def __init__(self) -> None:
        super().__init__()
        self.release: Callable[[], None] = lambda: None

    def sleep(self, seconds: float) -> None:
        super().sleep(seconds)
        release, self.release = self.release, lambda: None
        release()


def test_the_worktree_s_gates_max_is_the_ceiling_of_its_verification():
    sleeper = ReleasingSleeper()
    w = wired(commands=[(["pytest"], GREEN)], folders=[WT], governed=fixed(2, 4), sleeper=sleeper,
              files={WT / "unlit.toml": "[resources]\ngates_max = 1\n"})
    slots = w.app.ports.workflow.slots
    hold = slots.claim("gate", None).hold
    assert hold is not None
    sleeper.release = lambda: slots.release(hold)

    result = w.workflow.verify_suite(VerifySuite(WT, ("pytest",), False))

    assert (result, ran(w), sleeper.sleeps) == (SuiteVerified(), [(["pytest"], CWD)], [5.0])


def test_a_worktree_whose_profile_cannot_be_read_is_verified_with_no_ceiling():
    w = wired(commands=[(["pytest"], GREEN)], folders=[WT], governed=fixed(2, 4), files={WT / "unlit.toml": "[resources\n"})
    slots = w.app.ports.workflow.slots
    hold = slots.claim("gate", None).hold
    assert hold is not None

    result = w.workflow.verify_suite(VerifySuite(WT, ("pytest",), False))

    slots.release(hold)
    assert (result, ran(w), w.fakes.sleeper.sleeps) == (SuiteVerified(), [(["pytest"], CWD)], [])


def test_a_stop_while_the_slots_are_full_is_suite_stopped_with_nothing_run():
    sleeper = ReleasingSleeper()
    w = wired(commands=[(["pytest"], GREEN)], folders=[WT], governed=fixed(2, 1), sleeper=sleeper)
    slots = w.app.ports.workflow.slots
    hold = slots.claim("gate", None).hold
    assert hold is not None
    stop = StopSignal()
    sleeper.release = lambda: stop.request("pause")

    result = w.workflow.verify_suite(VerifySuite(WT, ("pytest",), False, stop))

    full = not gates_free(w)
    slots.release(hold)
    assert (result, ran(w), sleeper.sleeps, full) == (SuiteStopped(SLOT_INTERRUPTED_DETAIL), [], [5.0], True)
    assert gates_free(w)


def test_a_stop_is_not_asked_when_a_slot_is_free():
    stop = StopSignal()
    stop.request("cancel")
    w = wired(commands=[(["pytest"], GREEN)], folders=[WT], governed=fixed(2, 1))

    result = w.workflow.verify_suite(VerifySuite(WT, ("pytest",), False, stop))

    assert (result, ran(w), w.fakes.sleeper.sleeps) == (SuiteVerified(), [(["pytest"], CWD)], [])


def test_a_suite_waits_in_line_behind_a_step_that_asked_first():
    sleeper = ReleasingSleeper()
    w = wired(commands=[(["pytest"], GREEN)], folders=[WT], governed=fixed(2, 1), sleeper=sleeper)
    holder = wired_app(w.fakes, governed=True).ports.workflow.slots
    held = holder.claim("gate", None).hold
    assert held is not None
    step = wired_app(w.fakes, governed=True).ports.workflow.slots
    first = step.claim("gate", None, NEW_PLACE)
    assert (first.hold, first.reason, bool(first.place)) == (None, "limit", True)
    starts: list[tuple[bool, list[tuple[list[str], str]]]] = []

    def step_starts() -> None:
        answer = step.claim("gate", None, first.place)
        starts.append((answer.hold is not None, ran(w)))
        if answer.hold is not None:
            hold = answer.hold
            sleeper.release = lambda: step.release(hold)

    def holder_leaves() -> None:
        holder.release(held)
        sleeper.release = step_starts

    sleeper.release = holder_leaves

    result = w.workflow.verify_suite(VerifySuite(WT, ("pytest",), False))

    assert starts == [(True, [])]
    assert (result, ran(w), sleeper.sleeps) == (SuiteVerified(), [(["pytest"], CWD)], [5.0] * 3)
    assert gates_free(w)
