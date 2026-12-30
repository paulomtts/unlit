import pytest

from tests.modules.runs.builders import a_card_node, an_id
from unlit.modules.runs.application.logic.unjoined_work import unjoined_work
from unlit.modules.runs.domain.published import CardNode

ONE, TWO = "p/task-one-30000000", "p/task-two-40000000"
A = an_id(1)
JOIN = f"join it with `unlit run --milestone {A} --branch-prefix p`, or cancel the card to leave its work out,"
LANDED = f"or mark {A} merged if its work has landed"


def a_milestone(story: str = "done", one: str = "done", two: str = "done") -> CardNode:
    first = a_card_node(3, "one", status=one)
    second = a_card_node(4, "two", status=two, blocked_by=[first.id])
    return a_card_node(1, "A", status="done", children=[a_card_node(2, "S", status=story, children=[first, second])])


def of_card(branch: str, n: int, merge: str = "") -> str:
    return f"whose branch p-integrate does not hold the branch {branch} of its finished card {an_id(n)}: {merge}{JOIN} {LANDED}"


@pytest.mark.parametrize("root, unheld, expected", [
    pytest.param(a_milestone(), set(), None, id="nothing is missing"),
    pytest.param(a_milestone(), {"p/task-other-50000000", "p/base-20000000"}, None, id="no branch of a card"),
    pytest.param(a_milestone(), {TWO}, of_card(TWO, 4), id="the tip of its story"),
    pytest.param(a_milestone(), {ONE, TWO}, of_card(ONE, 3), id="a card under a tip that is missing too"),
    pytest.param(a_milestone(), {ONE}, of_card(ONE, 3, f"merge {ONE} into {TWO}, the tip of its story, then "),
                 id="a card the tip of its story does not hold"),
    pytest.param(a_milestone(two="canceled"), {ONE}, of_card(ONE, 3), id="the last card in play"),
    pytest.param(a_milestone(two="canceled"), {TWO}, None, id="a canceled card"),
    pytest.param(a_milestone(story="archived"), {TWO}, None, id="an archived story"),
    pytest.param(a_milestone(two="todo"), {TWO}, None, id="an unfinished card"),
    pytest.param(a_milestone(), None, "and git could not list the branches p-integrate does not hold: run the board again"
                 f" once git answers, {LANDED}", id="git could not answer"),
])
def test_finished_work_the_integrate_branch_does_not_hold_is_told_with_its_way_out(root, unheld, expected):
    assert unjoined_work(root, unheld, "p") == expected


@pytest.mark.parametrize("unheld, expected", [
    pytest.param({"p/task-old-40000000"}, of_card(
        "p/task-old-40000000", 4, "give the card the title it had when that branch was built, then ",
    ), id="its earlier branch is missing"),
    pytest.param(set(), None, id="its earlier branch is held"),
    pytest.param({"p/task-old-40000000", ONE}, of_card(ONE, 3, f"merge {ONE} into {TWO}, the tip of its story, then "),
                 id="another card is told first"),
])
def test_a_card_renamed_after_it_was_built_is_told_by_the_branch_it_was_built_on(unheld, expected):
    assert unjoined_work(a_milestone(), unheld, "p", {an_id(4): "p/task-old-40000000"}) == expected
