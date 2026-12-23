"""Use case: a step waits for its governor slot, says what it waits for, ends the wait on a stop and gives the slot
back."""
import pytest

from tests.fakes.edges import DATA, REPO, FakeEdges, fake_edges, wired_app
from tests.fakes.scripted_agent import ScriptedAgent
from tests.modules.workflow.application.services.governed_host import BROKEN, adaptive, fixed, write_machine
from tests.modules.workflow.application.wired import Wired, running
from unlit.bootstrap.app import App
from unlit.kernel.stop import StopSignal
from unlit.modules.workflow.application.logic.slot_wait import SLOT_INTERRUPTED_DETAIL
from unlit.modules.workflow.application.services.slot_wait import SlotWaitService
from unlit.modules.workflow.domain.errors import SlotsRefused, SlotWaitInterrupted
from unlit.modules.workflow.domain.slots import Seat

SEAT = Seat(attempt=2, phase="implement", card_id="card-1", story_id="story-1")
WITHHELD = "waiting for a gate slot: 1 running, limit 1 (limit)"


def governed(config: str) -> tuple[FakeEdges, App]:
    """New edge fakes and the governed app over them, on a calm machine with the machine file `config`."""
    write_machine(config)
    fakes = fake_edges()
    return fakes, wired_app(fakes, governed=True)


def service(app: App, fakes: FakeEdges) -> SlotWaitService:
    """The slot wait over the app's own slots port and journal, sleeping on the fake sleeper."""
    return SlotWaitService(app.ports.workflow.slots, app.ports.workflow.journal, fakes.sleeper)


def busy_gate(fakes: FakeEdges) -> tuple[App, int]:
    """A second governed app over the same fakes (another controller on the same machine) holding one gate slot, with
    the hold it was granted."""
    other = wired_app(fakes, governed=True)
    answer = other.ports.workflow.slots.claim("gate", None)
    assert answer.hold is not None
    return other, answer.hold


def gates_running(app: App) -> int:
    """The gate slots running as a claim through `app` counts them under a gate limit of 1: the withheld claim's count,
    or 0 when the claim is granted, whose slot is given back at once."""
    answer = app.ports.workflow.slots.claim("gate", None)
    if answer.hold is not None:
        app.ports.workflow.slots.release(answer.hold)
        return 0
    return answer.running


def released_holds(app: App, monkeypatch: pytest.MonkeyPatch) -> list[int]:
    """The holds given back through `app`'s own slots port from now on, in order; each is still given back."""
    released: list[int] = []
    slots = app.ports.workflow.slots
    release = slots.release

    def recorded(hold: int) -> None:
        released.append(hold)
        release(hold)

    monkeypatch.setattr(slots, "release", recorded)
    return released


def asked() -> StopSignal:
    """A stop already asked."""
    stop = StopSignal()
    stop.trigger("story-1")
    return stop


@pytest.mark.parametrize("stop", [pytest.param(None, id="no stop"), pytest.param(asked(), id="a stop already asked")])
def test_a_free_slot_is_held_for_the_block_and_given_back(stop):
    fakes, app = governed(fixed(2, 1))
    told: list[str | None] = []

    with service(app, fakes).holding("gate", SEAT, ceiling=1, stop=stop, waiting=told.append):
        inside = gates_running(app)

    assert (inside, gates_running(app)) == (1, 0)
    assert (told, fakes.sleeper.sleeps) == ([], [])


def test_a_withheld_step_polls_every_five_seconds_until_the_limit_rises():
    fakes, app = governed(adaptive())
    other, hold = busy_gate(fakes)
    told: list[str | None] = []
    ran: list[bool] = []

    with service(app, fakes).holding("gate", SEAT, ceiling=None, stop=None, waiting=told.append):
        ran.append(True)

    assert fakes.sleeper.sleeps == [5.0] * 9
    assert ran == [True]
    assert told == [WITHHELD, None]
    other.ports.workflow.slots.release(hold)


def test_each_limit_change_is_recorded_on_the_run():
    fakes, app = governed(adaptive())
    other, hold = busy_gate(fakes)
    REPO.mkdir(parents=True, exist_ok=True)

    with (
        running(Wired(app.workflow, app, fakes, ScriptedAgent(None))),
        service(app, fakes).holding("gate", SEAT, ceiling=None, stop=None, waiting=lambda detail: None),
    ):
        pass

    other.ports.workflow.slots.release(hold)
    rows = app.ports.runstore.events_reader.read_run("run-1", None, None, None, None).rows
    limits = [
        (row.payload["old"], row.payload["new"], row.payload["reason"], row.story_id, row.card_id, row.phase, row.attempt)
        for row in rows
        if row.kind == "governor_limit" and row.payload["class"] == "gate"
    ]
    assert limits == [
        (None, 1, "start", "story-1", "card-1", "implement", 2),
        (1, 2, "calm", "story-1", "card-1", "implement", 2),
    ]


def test_a_stop_ends_the_wait():
    fakes, app = governed(fixed(2, 1))
    other, hold = busy_gate(fakes)
    told: list[str | None] = []
    ran: list[bool] = []

    with (
        pytest.raises(SlotWaitInterrupted) as raised,
        service(app, fakes).holding("gate", SEAT, ceiling=1, stop=asked(), waiting=told.append),
    ):
        ran.append(True)

    assert told == [WITHHELD, SLOT_INTERRUPTED_DETAIL]
    assert (raised.value.phase, str(raised.value)) == ("implement", "phase 'implement': the slot wait was interrupted by a stop")
    assert (ran, fakes.sleeper.sleeps) == ([], [])
    assert gates_running(app) == 1
    other.ports.workflow.slots.release(hold)


@pytest.mark.parametrize("failure", [
    pytest.param(RuntimeError("the gate command crashed"), id="an error"),
    pytest.param(KeyboardInterrupt(), id="an interrupt"),
])
def test_the_block_raising_still_gives_the_slot_back(failure):
    fakes, app = governed(fixed(2, 1))

    with (
        pytest.raises(type(failure)) as raised,
        service(app, fakes).holding("gate", SEAT, ceiling=None, stop=None, waiting=lambda detail: None),
    ):
        raise failure

    assert raised.value is failure
    assert gates_running(app) == 0


@pytest.mark.parametrize("failure", [
    pytest.param(RuntimeError("the journal lost its lease"), id="an error"),
    pytest.param(KeyboardInterrupt(), id="an interrupt"),
])
def test_the_wait_record_raising_after_a_grant_gives_the_slot_back_once(failure, monkeypatch):
    fakes, app = governed(adaptive())
    other, hold = busy_gate(fakes)
    released = released_holds(app, monkeypatch)
    told: list[str | None] = []
    ran: list[bool] = []

    def waiting(detail: str | None) -> None:
        told.append(detail)
        if detail is None:
            raise failure

    with (
        pytest.raises(type(failure)) as raised,
        service(app, fakes).holding(
            "gate", SEAT, ceiling=None, stop=None, waiting=waiting,
        ),
    ):
        ran.append(True)

    assert raised.value is failure
    assert (ran, told) == ([], [WITHHELD, None])
    assert len(released) == 1
    other.ports.workflow.slots.release(hold)
    assert gates_running(app) == 0


@pytest.mark.parametrize("failure", [
    pytest.param(RuntimeError("the journal lost its lease"), id="an error"),
    pytest.param(KeyboardInterrupt(), id="an interrupt"),
])
def test_a_limit_notice_raising_after_a_grant_gives_the_slot_back_once(failure, monkeypatch):
    fakes, app = governed(adaptive())
    released = released_holds(app, monkeypatch)
    notices: list[str] = []

    def record_notice(kind: str, *args: object, **kwargs: object) -> None:
        notices.append(kind)
        raise failure

    monkeypatch.setattr(app.ports.workflow.journal, "record_notice", record_notice)
    ran: list[bool] = []

    with (
        pytest.raises(type(failure)) as raised,
        service(app, fakes).holding(
            "gate", SEAT, ceiling=None, stop=None, waiting=lambda detail: None,
        ),
    ):
        ran.append(True)

    assert raised.value is failure
    assert ran == []
    assert notices == ["governor_limit"]
    assert len(released) == 1
    assert gates_running(app) == 0


def test_with_the_governor_off_nothing_is_claimed_or_slept():
    fakes = fake_edges()
    app = wired_app(fakes)
    told: list[str | None] = []
    ran: list[bool] = []

    with service(app, fakes).holding("gate", SEAT, ceiling=1, stop=None, waiting=told.append):
        ran.append(True)

    assert (ran, told, fakes.sleeper.sleeps) == ([True], [], [])
    assert not (DATA / "unlit" / "governor").exists()


@pytest.mark.parametrize("config, kind, error, match", [
    pytest.param(BROKEN, "gate", SlotsRefused, "gates_max", id="a machine file that breaks a rule"),
    pytest.param(fixed(2, 1), "heavy", ValueError, "'heavy'", id="a kind that is no slot class"),
])
def test_a_claim_that_cannot_be_decided_fails_before_any_wait(config, kind, error, match):
    fakes, app = governed(config)
    told: list[str | None] = []
    ran: list[bool] = []

    with pytest.raises(error, match=match), service(app, fakes).holding(kind, SEAT, ceiling=None, stop=None, waiting=told.append):
        ran.append(True)

    assert (ran, told, fakes.sleeper.sleeps) == ([], [], [])


@pytest.mark.parametrize("config, nice", [
    pytest.param(fixed(2, 1) + "gate_nice = 7\n", 7, id="a niceness above 0"),
    pytest.param(fixed(2, 1) + "gate_nice = 0\n", None, id="a niceness of 0 lowers nothing"),
    pytest.param(BROKEN, None, id="a machine file that cannot be read"),
])
def test_the_machines_niceness_is_answered_only_when_it_lowers_priority(config, nice):
    fakes, app = governed(config)

    assert service(app, fakes).gate_nice() == nice


def test_with_the_governor_off_the_machine_sets_no_niceness():
    fakes = fake_edges()

    assert service(wired_app(fakes), fakes).gate_nice() is None
