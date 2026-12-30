"""The places of this process in the slot line, kept by `LineService` over the line `bootstrap/` wires."""
from tests.fakes.edges import DATA, wired_app
from unlit.modules.resources.application.ports.slot_line import SlotLine
from unlit.modules.resources.application.services.line_service import LineService
from unlit.modules.resources.contract import NEW_PLACE

GOVERNOR = DATA / "unlit" / "governor"
"""The governor's folder under the data folder of `wired_app()`."""


def line() -> SlotLine:
    """The line of a new program as `bootstrap/` wires it, the governor on: a process of its own."""
    return wired_app(governed=True).ports.resources.line


def service() -> LineService:
    """A `LineService` over the line of a new program: a process of its own."""
    return LineService(line())


def test_a_step_that_names_no_place_stands_nowhere_and_touches_no_file():
    places = service()

    assert places.standing("gate", None) == (0, 0)
    assert places.refused("gate", None, "limit") is None
    assert places.leave(None) is False
    assert not (GOVERNOR / "line").exists()
    assert places.fault("gate") is None


def test_a_first_refusal_gives_a_place_and_a_ticket_others_see():
    place = service().refused("gate", NEW_PLACE, "limit")
    other = line()

    assert place is not None and place >= 1
    assert other.ahead("gate", None) == 1
    assert other.ahead("agent", None) == 0


def test_a_place_sees_only_those_refused_before_it():
    first, second = service(), service()
    a = first.refused("gate", NEW_PLACE, "limit")
    b = second.refused("gate", NEW_PLACE, "limit")

    assert first.standing("gate", a) == (0, 0)
    assert second.standing("gate", b) == (1, 0)
    assert service().standing("gate", NEW_PLACE) == (2, 0)


def test_a_place_is_kept_from_ask_to_ask():
    places = service()
    place = places.refused("gate", NEW_PLACE, "limit")

    assert places.refused("gate", place, "memory") == place
    assert places.refused("gate", place, "memory") == place
    assert line().ahead("gate", None) == 1


def test_each_line_refusal_in_a_row_is_counted_and_another_reason_starts_again():
    places = service()
    place = places.refused("gate", NEW_PLACE, "line")
    places.refused("gate", place, "line")
    places.refused("gate", place, "line")

    assert places.standing("gate", place) == (0, 3)
    places.refused("gate", place, "limit")
    assert places.standing("gate", place) == (0, 0)


def test_the_count_starts_again_when_the_number_ahead_falls():
    x, y, z = service(), service(), service()
    x_place = x.refused("gate", NEW_PLACE, "limit")
    y.refused("gate", NEW_PLACE, "limit")
    place = z.refused("gate", NEW_PLACE, "limit")

    assert z.standing("gate", place) == (2, 0)
    z.refused("gate", place, "line")
    assert z.standing("gate", place) == (2, 1)
    assert x.leave(x_place) is True
    assert z.standing("gate", place) == (1, 0)


def test_a_place_left_holds_nobody_back_and_leaving_twice_changes_nothing():
    first, second = service(), service()
    a = first.refused("gate", NEW_PLACE, "limit")
    b = second.refused("gate", NEW_PLACE, "limit")

    assert first.leave(a) is True
    assert second.standing("gate", b) == (0, 0)
    assert first.leave(a) is False
    assert first.leave(NEW_PLACE) is False
    assert first.leave(999) is False
    assert second.standing("gate", b) == (0, 0)


def test_leaving_a_place_twice_never_drops_a_later_place():
    places = service()
    first = places.refused("gate", NEW_PLACE, "limit")
    places.leave(first)
    second = places.refused("gate", NEW_PLACE, "limit")

    assert second != first
    assert places.leave(first) is False
    assert line().ahead("gate", None) == 1


def test_counting_a_number_not_held_records_no_place():
    places = service()

    assert places.standing("gate", NEW_PLACE) == (0, 0)
    assert places.standing("gate", 5) == (0, 0)
    assert places.refused("gate", NEW_PLACE, "limit") == 1
    assert places.refused("gate", 5, "line") == 2
    assert places.standing("gate", 2) == (1, 1)


def test_a_line_that_cannot_be_read_counts_nobody():
    GOVERNOR.mkdir(parents=True, exist_ok=True)
    (GOVERNOR / "line").write_text("not a folder")
    places = service()

    assert places.standing("gate", NEW_PLACE) == (0, 0)
    assert places.fault("gate")
    assert places.fault("agent") is None
    place = places.refused("gate", NEW_PLACE, "limit")
    assert isinstance(place, int)
    assert places.standing("gate", place) == (0, 0)

    (GOVERNOR / "line").unlink()
    assert places.standing("gate", place) == (0, 0)
    assert places.fault("gate") is None


def test_a_place_taken_while_the_line_was_broken_is_left_without_a_ticket():
    GOVERNOR.mkdir(parents=True, exist_ok=True)
    (GOVERNOR / "line").write_text("not a folder")
    places = service()
    place = places.refused("gate", NEW_PLACE, "limit")

    (GOVERNOR / "line").unlink()
    assert places.leave(place) is True
    assert places.leave(place) is False
    assert line().ahead("gate", None) == 0


def test_a_count_that_works_clears_only_its_own_class_s_fault():
    (GOVERNOR / "line").mkdir(parents=True)
    (GOVERNOR / "line" / "agent").write_text("not a folder")
    places = service()

    assert places.standing("agent", NEW_PLACE) == (0, 0)
    assert places.standing("gate", NEW_PLACE) == (0, 0)
    assert places.fault("gate") is None
    assert places.fault("agent")


def test_a_place_left_while_its_ticket_is_taken_leaves_no_ticket_behind(monkeypatch):
    wired = line()
    places = LineService(wired)
    take = wired.take

    def take_after_the_place_was_left(kind):
        places.leave(1)
        return take(kind)

    monkeypatch.setattr(wired, "take", take_after_the_place_was_left)

    assert places.refused("gate", NEW_PLACE, "limit") is None
    assert places.leave(1) is False
    assert line().ahead("gate", None) == 0
