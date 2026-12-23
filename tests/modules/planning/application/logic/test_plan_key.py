from unlit.modules.planning.application.logic.plan_key import keyed, plan_key, plan_key_of, with_plan_key
from unlit.modules.planning.domain.board_card import BoardCard


def test_a_key_written_is_the_key_read():
    texts = ("Do it.", "Do it.\n\n  \n", "Do it.\nPlan-Key: x/old\nThen more.")

    assert [plan_key_of(with_plan_key(text, plan_key("x", "a1"))) for text in texts] == ["x/a1", "x/a1", "x/a1"]
    assert with_plan_key("Do it.\n\n", "x/a1") == "Do it.\n\nPlan-Key: x/a1"


def test_a_text_with_no_line_to_keep_is_the_trailer_alone():
    assert [with_plan_key(text, "x/a1") for text in ("", "\n", " \t\n\n")] == ["Plan-Key: x/a1"] * 3
    assert with_plan_key("Do it.\r\nNow.\r\n\t\r\n", "x/a1") == "Do it.\r\nNow.\n\nPlan-Key: x/a1"


def test_a_description_without_a_trailer_has_no_key():
    assert [plan_key_of(each) for each in (None, "", "Do it.\nThen more.")] == [None, None, None]


def test_a_trailer_inside_the_text_is_not_the_key():
    lines = ("see Plan-Key: x/a in the text", "  Plan-Key: x/a", "Plan-Key:x/a", "Plan-Key: ", "Plan-Key: x/a ",
             "Plan-Key: x/a more", "plan-key: x/a")

    assert [plan_key_of(f"Do it.\n\n{line}") for line in lines] == [None] * 7


def test_the_last_trailer_wins():
    assert plan_key_of("Plan-Key: x/a\nDo it.\n\nPlan-Key: x/b") == "x/b"
    assert plan_key_of("Plan-Key: x/a\r\nDo it.\r\n\r\nPlan-Key: x/b\r\n\r\n  \r\n") == "x/b"


def test_cards_are_keyed_and_the_first_of_two_wins():
    first = BoardCard("c1", with_plan_key("One.", "x/a"), ())
    second = BoardCard("c2", with_plan_key("Two.", "x/a"), ("c1",))
    bare = BoardCard("c3", "No trailer here.", ())
    empty = BoardCard("c4", None, ())

    assert keyed([bare, first, empty, second]) == {"x/a": first}
