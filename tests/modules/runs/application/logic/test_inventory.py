"""Unit: what a joined result lacks and what it holds against the board."""

from datetime import UTC, datetime

import pytest

from tests.modules.runs.builders import a_card, a_phase_run, a_plan_id, a_run, a_story_run, a_subtask_run
from unlit.kernel.logic.short_id import short_id
from unlit.modules.runs.application.logic.inventory import (
    held_text,
    kept_again,
    missing_work,
    stands_on,
    stopped_text,
    with_judged,
    wrong_builds,
)
from unlit.modules.runs.application.logic.stack_geometry import subtask_branch
from unlit.modules.runs.domain.bases import BASES_STORY_ID
from unlit.modules.runs.domain.build_history import Build, BuildHistory
from unlit.modules.runs.domain.census import SubtaskPlan
from unlit.modules.runs.domain.integration import INTEGRATE_STORY_ID, LeftOut
from unlit.modules.runs.domain.published import CardNode

CARDS = {f"t{n}": a_plan_id(n) for n in range(1, 6)}
ROOT = a_card("m", "in_progress", [
    a_card("s1", "in_progress", [a_card(CARDS["t1"], "done"), a_card(CARDS["t2"], "canceled"), a_card(CARDS["t3"], "Archived")]),
    a_card("s2", "canceled", [a_card(CARDS["t4"], "done")]),
])


ROOT_WITHOUT_CARDS = a_card("m", "in_progress", [])


def apart(*names: str) -> BuildHistory:
    """The branches `names`, each one commit of its own ahead of the base, newest first."""
    return BuildHistory(heads={name: f"c-{name}" for name in names}, stale=(), found=(), commits={f"c-{name}": () for name in names})


def test_the_finished_rows_are_those_of_the_cards_whose_branch_is_listed():
    closing = [a_phase_run("mark_done", "started").model_copy(update={"started_at": datetime(2026, 12, 27, 9, 0, tzinfo=UTC)})]
    run = a_run([
        a_story_run("s1", [a_subtask_run("t1", "done"), a_subtask_run("t2", "started"), a_subtask_run("t3", "done")]),
        a_story_run(BASES_STORY_ID, [a_subtask_run("base", "done")]),
        a_story_run(INTEGRATE_STORY_ID, [a_subtask_run("s1", "done")]),
        a_story_run("s2", [a_subtask_run("t4", "started").model_copy(update={"phases": closing})]),
    ])
    history = apart(*(f"m1/task-{card}" for card in ("t1", "t2", "t4", "base", "s1")))

    found = missing_work(ROOT_WITHOUT_CARDS, run, {}, "m1-integrate", set(), history)

    assert [text.split()[4] for text in found.warnings] == ["t1", "t4"]


@pytest.mark.parametrize("card, expected", [
    pytest.param("t1", LeftOut(missing=(
        "card t1 is finished and m1-integrate does not hold its branch m1/task-t1, because m1/task-t9, the tip of its story,"
        " does not; merge m1/task-t1 into m1/task-t9, or cancel card t1 to leave its work out, then `unlit resume r1`",
    )), id="a_card_in_play_is_missing"),
    pytest.param("t2", LeftOut(warnings=(
        "the work of card t2 is left out: it is canceled, and m1-integrate does not hold its branch m1/task-t2",
    )), id="a_canceled_card_is_a_warning"),
    pytest.param("t3", LeftOut(warnings=(
        "the work of card t3 is left out: it is archived, and m1-integrate does not hold its branch m1/task-t3",
    )), id="an_archived_card_is_a_warning"),
    pytest.param("t4", LeftOut(warnings=(
        "the work of card t4 is left out: its story s2 is canceled, and m1-integrate does not hold its branch m1/task-t4",
    )), id="a_card_of_a_canceled_story_is_a_warning"),
    pytest.param("t5", LeftOut(warnings=(
        "the work of card t5 is left out: it is no longer on the milestone, and m1-integrate does not hold its branch m1/task-t5",
    )), id="a_deleted_card_is_a_warning"),
])
def test_missing_work_tells_what_the_branch_does_not_hold(card, expected):
    run = a_run([a_story_run("s1", [a_subtask_run(CARDS[card], "done")])]).model_copy(update={"id": "r1"})

    found = missing_work(ROOT, run, {"s1": "m1/task-t9"}, "m1-integrate", set(), apart(f"m1/task-{CARDS[card]}"))

    assert LeftOut(*(tuple(text.replace(CARDS[card], card) for text in texts) for texts in (found.missing, found.warnings))) == expected


CARD, BUILT = a_plan_id(7), a_plan_id(8)
HELD = subtask_branch("m1", SubtaskPlan(CARD, "a card", "done"))
RUN_ID = a_run().id


def elsewhere(status: str, *, row: str = "done", story: str = "in_progress") -> LeftOut:
    """What is said of a card of the story `s1`, `status` on the board, whose branch is not held, when the run's row of the
    card before it is `row` and the story is `story`."""
    card = a_card(CARD, status).model_copy(update={"title": "a card"})
    root = a_card("m", "in_progress", [a_card("s1", story, [a_card(BUILT, "done"), card])])
    run = a_run([a_story_run("s1", [a_subtask_run(BUILT, row)])])
    return missing_work(root, run, {"s1": "m1/tip"}, "m1-integrate", set(), apart(HELD))


@pytest.mark.parametrize("row, expected", [
    pytest.param("done", LeftOut(missing=(
        f"card {CARD} is finished and m1-integrate does not hold its branch {HELD}, because m1/tip, the tip of its story, "
        f"does not; merge {HELD} into m1/tip, or cancel card {CARD} to leave its work out, then `unlit resume {RUN_ID}`",
    )), id="in_a_story_the_run_built_a_card_of"),
    pytest.param("pending", LeftOut(warnings=(
        f"card {CARD} is finished, this run did not build it, and m1-integrate does not hold its branch {HELD}; "
        f"merge {HELD} into m1/tip, the tip of its story, if that work is needed",
    )), id="in_a_story_the_run_built_nothing_of"),
])
def test_a_finished_card_the_run_did_not_build_is_told_when_its_branch_is_not_held(row, expected):
    assert elsewhere("done", row=row) == expected


@pytest.mark.parametrize("status, story", [
    pytest.param("todo", "in_progress", id="an_open_card"),
    pytest.param("canceled", "in_progress", id="a_canceled_card"),
    pytest.param("done", "canceled", id="a_card_of_a_canceled_story"),
])
def test_a_card_that_is_not_finished_or_out_of_play_is_not_told(status, story):
    assert elsewhere(status, story=story) == LeftOut()


def test_a_card_of_a_story_that_was_not_integrated_is_not_told():
    card = a_card(CARD, "done").model_copy(update={"title": "a card"})
    root = a_card("m", "in_progress", [a_card("s1", "in_progress", [card])])

    assert missing_work(root, a_run(), {"s2": "m1/tip"}, "m1-integrate", set(), apart(HELD)) == LeftOut()


def on(n: int, title: str = "") -> str:
    return f"m1/task-{title}{short_id(a_plan_id(n))}"


def a_root(story: str, **cards: str) -> CardNode:
    children = [a_card(a_plan_id(int(n[1:])), status).model_copy(update={"title": ""}) for n, status in cards.items()]
    return a_card("m", "in_progress", [a_card(a_plan_id(1), story, children)])


def test_a_finished_card_without_a_branch_of_its_title_is_missing_when_the_one_it_goes_by_is_not_held():
    run = a_run([a_story_run(a_plan_id(1), [])])
    newer, older = on(11, "newer-"), on(11, "older-")
    root, tips = a_root("done", c11="done"), {a_plan_id(1): "m1/tip"}

    def told(held: str, planned: tuple[str, ...] = ()) -> list[bool]:
        found = missing_work(root, run, tips, "m1-integrate", {f"c-{held}"}, apart(newer, older), planned)
        return [newer in text for text in found.warnings]

    assert (told(older), told(newer), told(older, (older,))) == ([True], [], [])


FOREIGN = {short_id(a_plan_id(12)): a_plan_id(12)}


@pytest.mark.parametrize("root, heads, planned, built, expected", [
    pytest.param(a_root("done", c11="done"), {on(11): "x"}, (), (), [], id="the build a card goes by"),
    pytest.param(a_root("done", c11="done"), {on(11): "y"}, (), (), [], id="a build the current one stands on"),
    pytest.param(a_root("done", c11="done"), {on(11): "z"}, (), (), [(a_plan_id(11), None)], id="another build"),
    pytest.param(a_root("done", c11="done"), {}, (), (), [], id="the build of a card whose branch is gone"),
    pytest.param(a_root("done", c11="done"), {on(11): "z", on(11, "new-"): "y"}, (on(11, "new-"),), (), [],
                 id="the branch of the plan before the one of the title"),
    pytest.param(a_root("done", c11="Canceled"), {on(11): "x"}, (), (), [(a_plan_id(11), "it is canceled")], id="a canceled card"),
    pytest.param(a_root("archived", c11="done"), {on(11): "x"}, (), (), [(a_plan_id(11), f"its story {a_plan_id(1)} is archived")],
                 id="a card of an archived story"),
    pytest.param(a_root("done"), {on(11): "x"}, (), (), [(short_id(a_plan_id(11)), "it is no longer on the milestone")],
                 id="a card that is gone"),
    pytest.param(a_root("done", c11="todo"), {on(11): "x"}, (), (), [(a_plan_id(11), "is open again")], id="an open card"),
    pytest.param(a_root("done", c11="in_progress"), {on(11): "x"}, (), (a_plan_id(11),), [], id="a card that missed its mark"),
    pytest.param(a_root("done", c11="canceled", c13="done"), {on(11): "x", on(13): "x"}, (), (), [],
                 id="a branch with nothing of its own at the commit of another card"),
])
def test_wrong_builds(root, heads, planned, built, expected):
    history = BuildHistory(heads=heads, stale=(Build(on(11), "x"),), found=(), commits={"x": (), "y": ("x",), "z": ()})

    found = wrong_builds(root, {"x"}, history, planned, "m1", {}, built)

    assert [(card, reason) for _, card, reason in found] == expected


def test_a_card_of_another_milestone_is_named_whole():
    history = BuildHistory(heads={on(12): "x"}, stale=(), found=(), commits={"x": ()})

    assert wrong_builds(a_root("done"), {"x"}, history, (), "m1", FOREIGN) == [
        (Build(on(12), "x"), a_plan_id(12), "it is on another milestone now"),
    ]


def test_the_card_that_stands_on_a_build_is_the_first_in_play_whose_held_branch_does():
    history = BuildHistory(
        heads={on(11): "x", on(12): "y", on(13): "z", on(14): "z"}, stale=(), found=(), commits={"x": (), "y": ("x",), "z": ("x",)},
    )
    root = a_root("done", c11="done", c12="done", c13="canceled", c14="done")

    assert [stands_on(root, Build(on(11), "x"), held, history) for held in ({"x", "y", "z"}, {"x", "z"}, {"x"})] == [
        a_plan_id(12), a_plan_id(14), None,
    ]


@pytest.mark.parametrize("reason, above, text", [
    pytest.param("it is canceled", "y", "card x is out of the milestone (it is canceled), but i still holds its work, because card y"
                 " stands on it; only a later card that reverts its commits drops that work", id="out of play"),
    pytest.param(None, None, "card x was built again after commit 01234567, but i still holds its work of then; set that branch"
                 " aside and run the milestone again to drop it", id="built again"),
    pytest.param("is open again", None, "card x is open again, but i still holds its work; set that branch aside and run the"
                 " milestone again to drop it", id="open"),
])
def test_held_text(reason, above, text):
    assert held_text(Build("m1/task-x", "0123456789"), "x", reason, above, "i") == text


def test_a_card_built_again_is_told_once_and_only_when_the_end_finds_two_builds():
    live = [f"card {card} is built again while card z stands on its earlier build" for card in "xy"]
    judged = ["card x was built again after commit 1", "card w was built again after commit 2", "card v is open again"]

    assert with_judged(["first", *live], judged) == ["first", live[0], *judged[1:]]


@pytest.mark.parametrize("reason, text", [
    pytest.param("it is canceled", "the work of card x (it is canceled, branch m1/task-x)", id="out of play"),
    pytest.param(None, "another build of card x (commit 01234567)", id="built again"),
])
def test_stopped_text(reason, text):
    assert stopped_text(Build("m1/task-x", "0123456789"), "x", reason) == text


def a_kept_root(story: str, **cards: tuple[str, int | None]) -> CardNode:
    """A milestone with one story, each card `c<n>` with its status and the number of the card that blocks it."""
    children = [
        CardNode(id=a_plan_id(int(n[1:])), title="", status=status, blocked_by=[] if before is None else [a_plan_id(before)])
        for n, (status, before) in cards.items()
    ]
    return a_card("m", "in_progress", [a_card(a_plan_id(1), story, children)])


def the_branch(root: CardNode, n: int) -> str:
    [card] = [each for each in root.children[0].children if each.id == a_plan_id(n)]
    return subtask_branch("m1", SubtaskPlan(card.id, card.title, card.status))


@pytest.mark.parametrize("root, joined, shas, keep", [
    pytest.param(a_kept_root("done", c11=("done", None), c12=("canceled", 11)), [12], {12: "s12"}, f"card {a_plan_id(12)}",
                 id="the last card"),
    pytest.param(a_kept_root("done", c11=("done", None), c12=("canceled", 11), c13=("done", 11)), [12], {12: "s12"}, None,
                 id="a card another took the place of"),
    pytest.param(a_kept_root("canceled", c11=("done", None), c12=("done", 11)), [11, 12], {11: "s11", 12: "s12"},
                 f"story {a_plan_id(1)}", id="a whole story"),
    pytest.param(a_kept_root("canceled", c11=("done", None), c12=("todo", 11)), [11], {11: "s11"}, None,
                 id="a story with an open card"),
    pytest.param(a_kept_root("done", c11=("canceled", None), c12=("canceled", 11)), [11, 12], {11: "s11", 12: "s12"}, None,
                 id="two canceled cards"),
    pytest.param(a_kept_root("done", c12=("canceled", None)), [12], {}, None, id="a card whose branch is gone"),
    pytest.param(a_kept_root("done", c12=("canceled", None)), [12], {12: "later"}, None, id="a card built once more since"),
    pytest.param(a_kept_root("done", c12=("canceled", None)), [12, 13], {12: "s12"}, None, id="a card that is gone too"),
])
def test_kept_again(root, joined, shas, keep):
    builds = [Build(on(n), f"s{n}") for n in joined]
    heads = {the_branch(root, n): sha for n, sha in shas.items()}

    assert kept_again(root, builds, heads, "m1") == keep
