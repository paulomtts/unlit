from tests.modules.planning.builders import milestone, proposal, story, subtask
from unlit.modules.planning.application.logic.apply_plan import apply_plan
from unlit.modules.planning.application.logic.card_text import card_text
from unlit.modules.planning.application.logic.plan_key import keyed, with_plan_key
from unlit.modules.planning.domain.board_card import BoardCard
from unlit.modules.planning.domain.published import PlannedCard, PlannedEdge

ORDER = ("m", "s1", "s2", "a1", "a2", "b1")


def _given():
    return proposal(milestone(), story("s2", blocked_by=("s1",)), story("s1"),
                    subtask("a2", "s1", blocked_by=("a1",)), subtask("a1", "s1"), subtask("b1", "s2"))


def _on_board(key, blocked_by=(), text=None):
    return BoardCard(f"id-{key}", with_plan_key(text or f"The card {key}.", f"x/{key}"),
                     tuple(f"id-{each}" for each in blocked_by))


def _linked(given, *keys):
    return [_on_board(key, given.card(key).blocked_by) for key in keys]


def _planned(given, key):
    card = given.card(key)
    return PlannedCard(key=key, title=card.title, text=card_text(given, card), parent=card.parent,
                       blocked_by=card.blocked_by)


def test_an_empty_board_gets_every_card_blockers_first():
    given = _given()

    result = apply_plan(given, {})

    assert result.steps == tuple(_planned(given, key) for key in ORDER)
    assert result.steps[2] == PlannedCard("s2", "Story s2", "The story s2.\n\nPlan-Key: x/s2", "m", ("s1",))
    assert (result.kept, result.unplanned) == ((), ())


def test_a_board_that_has_every_card_gets_no_step():
    given = _given()

    result = apply_plan(given, keyed(_linked(given, *ORDER)))

    assert (result.steps, result.kept, result.unplanned) == ((), tuple(f"x/{key}" for key in ORDER), ())


def test_only_the_missing_cards_are_planned():
    given = _given()

    result = apply_plan(given, keyed(_linked(given, "m", "s1", "a1")))

    assert result.steps == tuple(_planned(given, key) for key in ("s2", "a2", "b1"))
    assert result.kept == ("x/m", "x/s1", "x/a1")


def test_a_kept_card_missing_an_edge_gets_the_edge():
    given = _given()
    board = [*_linked(given, "m", "s1", "a2", "b1"), _on_board("s2")]

    result = apply_plan(given, keyed(board))

    assert result.steps == (PlannedEdge("s2", "s1"), _planned(given, "a1"), PlannedEdge("a2", "a1"))
    assert result.kept == ("x/m", "x/s1", "x/s2", "x/a2", "x/b1")


def test_an_edge_to_another_card_is_not_the_edge_and_an_extra_edge_is_left_alone():
    given = _given()
    board = [*_linked(given, "m", "a1", "a2", "b1"), _on_board("s1", ("b1",)), _on_board("s2", ("gone",))]

    result = apply_plan(given, keyed(board))

    assert result.steps == (PlannedEdge("s2", "s1"),)


def test_a_kept_card_is_never_planned_again_whatever_its_title():
    given = _given()
    board = [*_linked(given, "m", "s2", "a1", "a2", "b1"), _on_board("s1", text="Another title and text.")]

    result = apply_plan(given, keyed(board))

    assert result.steps == ()
    assert "x/s1" in result.kept


def test_a_card_the_file_no_longer_has_is_unplanned():
    given = _given()

    result = apply_plan(given, keyed([_on_board("gone")]))

    assert result.unplanned == ("x/gone",)
    assert result.steps == tuple(_planned(given, key) for key in ORDER)


def test_another_proposal_s_cards_are_ignored():
    given = _given()
    board = {"y/a1": BoardCard("c1", "Plan-Key: y/a1", ()), "xy/a1": BoardCard("c2", "Plan-Key: xy/a1", ())}

    result = apply_plan(given, board)

    assert result.steps == tuple(_planned(given, key) for key in ORDER)
    assert (result.kept, result.unplanned) == ((), ())


def test_a_proposal_without_stories_plans_only_its_milestone():
    given = proposal(milestone())

    assert apply_plan(given, {}).steps == (_planned(given, "m"),)
