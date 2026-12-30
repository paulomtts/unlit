"""The places of this process kept by `LineService` when the line `bootstrap/` wires is broken or its code makes a
mistake."""
import pytest

from tests.fakes.edges import DATA, wired_app
from unlit.modules.resources.application.ports.slot_line import SlotLine
from unlit.modules.resources.application.services.line_service import LineService
from unlit.modules.resources.contract import NEW_PLACE
from unlit.modules.resources.domain.errors import SlotLineUnavailable

GOVERNOR = DATA / "unlit" / "governor"
"""The governor's folder under the data folder of `wired_app()`."""


def line() -> SlotLine:
    """The line of a new program as `bootstrap/` wires it, the governor on: a process of its own."""
    return wired_app(governed=True).ports.resources.line


def service() -> LineService:
    """A `LineService` over the line of a new program: a process of its own."""
    return LineService(line())


def break_the_gate_line() -> None:
    """Put a file where the folder of the `gate` line belongs."""
    (GOVERNOR / "line").mkdir(parents=True, exist_ok=True)
    (GOVERNOR / "line" / "gate").write_text("not a folder")


def repair_the_gate_line() -> None:
    """Remove the file put by `break_the_gate_line`."""
    (GOVERNOR / "line" / "gate").unlink()


def raising(*args, **kwargs):
    """Stands for a mistake in the line's code."""
    raise RuntimeError("boom")


def test_a_line_that_cannot_be_read_says_why_and_stops_saying_it_once_it_works():
    break_the_gate_line()
    places = service()

    assert places.standing("gate", NEW_PLACE) == (0, 0)
    with pytest.raises(SlotLineUnavailable) as raised:
        line().ahead("gate", None)
    assert places.fault("gate") == str(raised.value)
    assert places.fault("agent") is None

    repair_the_gate_line()
    assert places.standing("gate", NEW_PLACE) == (0, 0)
    assert places.fault("gate") is None


def test_a_place_without_a_ticket_has_every_ticket_ahead_and_counts_its_refusals():
    break_the_gate_line()
    first = service()
    place = first.refused("gate", NEW_PLACE, "line")

    assert place == 1
    assert first.fault("gate")
    assert first.refused("gate", place, "line") == place
    assert first.standing("gate", place) == (0, 0)

    repair_the_gate_line()
    second = service()
    assert second.refused("gate", NEW_PLACE, "limit") == 1
    assert first.standing("gate", place) == (1, 2)
    assert first.fault("gate") is None


def test_a_place_without_a_ticket_takes_one_once_it_can():
    break_the_gate_line()
    places = service()
    place = places.refused("gate", NEW_PLACE, "limit")

    repair_the_gate_line()
    assert places.refused("gate", place, "limit") == place
    assert service().standing("gate", NEW_PLACE) == (1, 0)
    assert places.leave(place) is True
    assert line().ahead("gate", None) == 0


def test_a_mistake_in_the_count_counts_nobody_and_is_named(monkeypatch):
    wired = line()
    places = LineService(wired)
    place = places.refused("gate", NEW_PLACE, "line")
    monkeypatch.setattr(wired, "ahead", raising)

    assert places.standing("gate", place) == (0, 0)
    assert places.fault("gate") == "RuntimeError: boom"
    assert places.fault("agent") is None

    monkeypatch.undo()
    assert places.standing("gate", place) == (0, 1)
    assert places.fault("gate") is None


def test_a_mistake_in_taking_a_ticket_answers_no_place_and_leaves_none_behind(monkeypatch):
    wired = line()
    places = LineService(wired)
    monkeypatch.setattr(wired, "take", raising)

    assert places.refused("gate", NEW_PLACE, "limit") is None
    assert places.fault("gate") == "RuntimeError: boom"
    assert service().standing("gate", NEW_PLACE) == (0, 0)
    assert line().ahead("gate", None) == 0
    assert places.leave(1) is False


def test_a_mistake_while_a_named_place_is_refused_gives_that_place_up(monkeypatch):
    break_the_gate_line()
    wired = line()
    places = LineService(wired)
    place = places.refused("gate", NEW_PLACE, "limit")
    monkeypatch.setattr(wired, "take", raising)

    assert places.refused("gate", place, "limit") is None
    assert places.fault("gate") == "RuntimeError: boom"

    monkeypatch.undo()
    repair_the_gate_line()
    again = places.refused("gate", place, "limit")
    assert isinstance(again, int) and again != place
    assert line().ahead("gate", None) == 1
    assert places.leave(place) is False


def test_a_mistake_in_dropping_a_ticket_is_no_error_of_leave(monkeypatch):
    wired = line()
    places = LineService(wired)
    place = places.refused("gate", NEW_PLACE, "limit")
    monkeypatch.setattr(wired, "drop", raising)

    assert places.leave(place) is False

    monkeypatch.undo()
    assert places.leave(place) is False


def test_a_place_this_service_never_gave_is_a_new_one():
    places = service()

    assert places.refused("gate", 7, "limit") == 1
    assert places.refused("gate", NEW_PLACE, "limit") == 2
    assert places.standing("gate", 7) == (2, 0)
    assert places.leave(7) is False
    assert line().ahead("gate", None) == 2


def test_the_two_classes_keep_their_lines_apart():
    s = service()
    g = s.refused("gate", NEW_PLACE, "line")
    a = s.refused("agent", NEW_PLACE, "limit")

    assert g == 1
    assert a == 2

    t = service()
    tg = t.refused("gate", NEW_PLACE, "limit")
    assert t.standing("gate", tg) == (1, 0)
    assert t.standing("agent", NEW_PLACE) == (1, 0)
    assert s.standing("gate", g) == (0, 1)
    assert s.standing("agent", a) == (0, 0)

    assert s.leave(g) is True
    assert t.standing("gate", tg) == (0, 0)
    assert t.standing("agent", NEW_PLACE) == (1, 0)
