import pytest

from tests.modules.runs.builders import a_board_milestone, a_plan_id
from unlit.kernel.logic.short_id import short_id
from unlit.modules.runs.application.logic.board_levels import board_levels
from unlit.modules.runs.application.logic.board_prefixes import board_prefixes, prefix_cards
from unlit.modules.runs.application.logic.milestone_bases import bases_lookups, closed_blockers, milestone_bases
from unlit.modules.runs.domain.errors import MilestoneBlockersError
from unlit.modules.runs.domain.published import CardNode

CHAIN = "a milestone stacks on at most one: chain them (A <- B <- C)"


def prefixes_of(*ns: int) -> dict[str, str]:
    return {a_plan_id(n): f"p{n}" for n in ns}


def title_prefix(card: CardNode) -> str:
    return f"m{card.title.split()[-1]}-{short_id(card.id)}"


def test_unblocked_open_milestones_stack_on_the_base_in_input_order():
    two, one, done = a_board_milestone(2), a_board_milestone(1), a_board_milestone(3, status="done")
    milestones, prefixes = [two, one, done], prefixes_of(1, 2, 3)

    assert (bases_lookups(milestones, prefixes), list(milestone_bases(milestones, prefixes, set(), "main").items())) == (
        [], [(two.id, "main"), (one.id, "main")],
    )


def test_no_open_milestones_give_no_bases():
    done = [a_board_milestone(1, status="done")]

    assert (
        bases_lookups([], {}), milestone_bases([], {}, set(), "main"),
        bases_lookups(done, prefixes_of(1)), milestone_bases(done, prefixes_of(1), set(), "main"),
    ) == ([], {}, [], {})


@pytest.mark.parametrize("status, done_children", [
    pytest.param("merged", True, id="merged"),
    pytest.param("canceled", False, id="canceled with open work"),
    pytest.param("archived", False, id="archived with open work"),
])
def test_a_landed_blocker_is_ignored_without_a_lookup(status, done_children):
    blocker = a_board_milestone(1, status=status, done_children=done_children)
    blocked = a_board_milestone(2, blocked_by=(1,))
    milestones, prefixes = [blocker, blocked], prefixes_of(1, 2)

    assert (bases_lookups(milestones, prefixes), milestone_bases(milestones, prefixes, {"p1-integrate"}, "main")) == (
        [], {blocked.id: "main"},
    )


def test_one_open_blocker_is_stacked_on_without_a_lookup():
    blocker, blocked = a_board_milestone(1), a_board_milestone(2, blocked_by=(1,))
    milestones, prefixes = [blocker, blocked], prefixes_of(1, 2)

    assert (bases_lookups(milestones, prefixes), milestone_bases(milestones, prefixes, set(), "main")) == (
        [], {blocker.id: "main", blocked.id: "p1-integrate"},
    )


def test_a_done_blocker_whose_integrate_branch_exists_is_stacked_on():
    blocker = a_board_milestone(1, status="done", done_children=True)
    blocked = a_board_milestone(2, blocked_by=(1,))
    milestones, prefixes = [blocker, blocked], prefixes_of(1, 2)

    assert (bases_lookups(milestones, prefixes), milestone_bases(milestones, prefixes, {"p1-integrate"}, "main")) == (
        ["p1-integrate"], {blocked.id: "p1-integrate"},
    )


def test_a_done_blocker_without_its_branch_counts_as_landed():
    blocker = a_board_milestone(1, status="done", done_children=True)
    blocked = a_board_milestone(2, blocked_by=(1,))
    milestones, prefixes = [blocker, blocked], prefixes_of(1, 2)

    assert (bases_lookups(milestones, prefixes), milestone_bases(milestones, prefixes, set(), "main")) == (
        ["p1-integrate"], {blocked.id: "main"},
    )


def test_two_open_blockers_are_refused():
    one, two = a_board_milestone(1), a_board_milestone(2)
    blocked = a_board_milestone(3, blocked_by=(1, 2))
    milestones, prefixes = [one, two, blocked], prefixes_of(1, 2, 3)

    with pytest.raises(MilestoneBlockersError) as caught:
        milestone_bases(milestones, prefixes, set(), "main")

    message = str(caught.value)
    assert (
        bases_lookups(milestones, prefixes), isinstance(caught.value, ValueError), blocked.id in message,
        one.id in message, two.id in message, "chain" in message, "merged" in message,
    ) == ([], True, True, True, True, True, False)


def test_an_open_blocker_and_a_done_one_with_its_branch_are_refused():
    one = a_board_milestone(1)
    two = a_board_milestone(2, status="done", done_children=True)
    blocked = a_board_milestone(3, blocked_by=(1, 2))

    with pytest.raises(MilestoneBlockersError) as caught:
        milestone_bases([one, two, blocked], prefixes_of(1, 2, 3), {"p2-integrate"}, "main")

    message = str(caught.value)
    assert (blocked.id in message, "chain" in message, "merged" in message, message.count(two.id), message.count(one.id)) == (
        True, True, True, 2, 1,
    )


def test_the_one_open_blocker_is_stacked_on_when_the_others_are_satisfied():
    one = a_board_milestone(1)
    two = a_board_milestone(2, status="done", done_children=True)
    three = a_board_milestone(3, status="merged", done_children=True)
    blocked = a_board_milestone(4, blocked_by=(1, 2, 3))
    milestones, prefixes = [one, two, three, blocked], prefixes_of(1, 2, 3, 4)

    assert (bases_lookups(milestones, prefixes), milestone_bases(milestones, prefixes, set(), "main")) == (
        ["p2-integrate"], {one.id: "main", blocked.id: "p1-integrate"},
    )


def test_an_open_chain_stacks_each_on_the_one_before():
    a = a_board_milestone(1)
    b = a_board_milestone(2, blocked_by=(1,))
    c = a_board_milestone(3, blocked_by=(2,))

    bases = milestone_bases([a, b, c], prefixes_of(1, 2, 3), set(), "main")

    assert list(bases.items()) == [(a.id, "main"), (b.id, "p1-integrate"), (c.id, "p2-integrate")]


def test_a_chain_whose_head_is_done_with_its_branch_stacks_on_it():
    a = a_board_milestone(1, status="done", done_children=True)
    b = a_board_milestone(2, blocked_by=(1,))
    c = a_board_milestone(3, blocked_by=(2,))

    bases = milestone_bases([a, b, c], prefixes_of(1, 2, 3), {"p1-integrate"}, "main")

    assert list(bases.items()) == [(b.id, "p1-integrate"), (c.id, "p2-integrate")]


def test_a_blocker_that_is_not_a_milestone_is_ignored():
    blocked = a_board_milestone(1, blocked_by=(99,))

    assert (bases_lookups([blocked], prefixes_of(1)), milestone_bases([blocked], prefixes_of(1), set(), "main")) == (
        [], {blocked.id: "main"},
    )


def test_a_duplicated_blocker_counts_once():
    blocker, blocked = a_board_milestone(1), a_board_milestone(2, blocked_by=(1, 1))

    bases = milestone_bases([blocker, blocked], prefixes_of(1, 2), set(), "main")

    assert bases[blocked.id] == "p1-integrate"


def test_blocker_statuses_are_read_in_any_case():
    merged = a_board_milestone(1, status="MERGED", done_children=True)
    done = a_board_milestone(1, status="Done", done_children=True)
    blocked = a_board_milestone(2, blocked_by=(1,))
    prefixes = prefixes_of(1, 2)

    assert (
        bases_lookups([merged, blocked], prefixes), milestone_bases([merged, blocked], prefixes, {"p1-integrate"}, "main"),
        bases_lookups([done, blocked], prefixes), milestone_bases([done, blocked], prefixes, {"p1-integrate"}, "main"),
    ) == ([], {blocked.id: "main"}, ["p1-integrate"], {blocked.id: "p1-integrate"})


def test_non_open_milestones_get_no_key():
    done = a_board_milestone(1, status="done")
    finished_tree = a_board_milestone(2, done_children=True)
    live = a_board_milestone(3)

    bases = milestone_bases([done, finished_tree, live], prefixes_of(1, 2, 3), set(), "main")

    assert (list(bases), [card.id for level in board_levels([done, finished_tree, live]) for card in level]) == (
        [live.id], [live.id],
    )


@pytest.mark.parametrize("blocker", [
    pytest.param(a_board_milestone(1), id="open"),
    pytest.param(a_board_milestone(1, status="done", done_children=True), id="done"),
])
def test_a_needed_blocker_with_no_prefix_is_a_value_error(blocker):
    blocked = a_board_milestone(2, blocked_by=(1,))
    milestones = [blocker, blocked]

    with pytest.raises(ValueError, match="has no branch prefix") as looked_up:
        bases_lookups(milestones, prefixes_of(2))
    with pytest.raises(ValueError, match="has no branch prefix") as based:
        milestone_bases(milestones, prefixes_of(2), set(), "main")

    message = f"milestone {blocked.id}'s blocker {blocker.id} has no branch prefix (got None)"
    assert (str(looked_up.value), str(based.value), isinstance(based.value, MilestoneBlockersError)) == (
        message, message, False,
    )


@pytest.mark.parametrize("prefix", [
    pytest.param("", id="empty"),
    pytest.param("   ", id="blank"),
    pytest.param(None, id="none"),
])
def test_a_blank_prefix_for_a_needed_blocker_is_a_value_error(prefix):
    blocker, blocked = a_board_milestone(1), a_board_milestone(2, blocked_by=(1,))
    milestones, prefixes = [blocker, blocked], {blocker.id: prefix, blocked.id: "p2"}

    with pytest.raises(ValueError, match="has no branch prefix") as looked_up:
        bases_lookups(milestones, prefixes)
    with pytest.raises(ValueError, match="has no branch prefix") as based:
        milestone_bases(milestones, prefixes, set(), "main")

    message = f"milestone {blocked.id}'s blocker {blocker.id} has no branch prefix (got {prefix!r})"
    assert (str(looked_up.value), str(based.value), isinstance(based.value, MilestoneBlockersError)) == (
        message, message, False,
    )


def test_a_landed_blocker_needs_no_prefix():
    blocker = a_board_milestone(1, status="merged", done_children=True)
    blocked = a_board_milestone(2, blocked_by=(1,))
    milestones = [blocker, blocked]

    assert (bases_lookups(milestones, prefixes_of(2)), milestone_bases(milestones, prefixes_of(2), set(), "main")) == (
        [], {blocked.id: "main"},
    )


@pytest.mark.parametrize("local, expected", [
    pytest.param({"p1-integrate"}, "p1-integrate", id="branch present"),
    pytest.param(set(), "main", id="branch absent"),
])
def test_a_todo_blocker_with_nothing_open_counts_as_done(local, expected):
    blocker = a_board_milestone(1, status="todo", done_children=True)
    blocked = a_board_milestone(2, blocked_by=(1,))
    milestones, prefixes = [blocker, blocked], prefixes_of(1, 2)

    assert (bases_lookups(milestones, prefixes), milestone_bases(milestones, prefixes, local, "main")) == (
        ["p1-integrate"], {blocked.id: expected},
    )


def test_a_repeated_milestone_looks_its_blocker_up_once():
    blocker = a_board_milestone(1, status="done", done_children=True)
    blocked = a_board_milestone(2, blocked_by=(1,))
    milestones, prefixes = [blocker, blocked, blocked], prefixes_of(1, 2)

    assert (bases_lookups(milestones, prefixes), milestone_bases(milestones, prefixes, {"p1-integrate"}, "main")) == (
        ["p1-integrate"], {blocked.id: "p1-integrate"},
    )


def test_a_branch_two_milestones_need_is_looked_up_once():
    blocker = a_board_milestone(1, status="done", done_children=True)
    two = a_board_milestone(2, blocked_by=(1,))
    three = a_board_milestone(3, blocked_by=(1,))
    milestones, prefixes = [blocker, two, three], prefixes_of(1, 2, 3)

    assert (bases_lookups(milestones, prefixes), milestone_bases(milestones, prefixes, {"p1-integrate"}, "main")) == (
        ["p1-integrate"], {two.id: "p1-integrate", three.id: "p1-integrate"},
    )


def test_classification_does_not_depend_on_input_order():
    a = a_board_milestone(1)
    b = a_board_milestone(2, blocked_by=(1,))
    c = a_board_milestone(3, blocked_by=(2,))

    bases = milestone_bases([c, b, a], prefixes_of(1, 2, 3), set(), "main")

    assert list(bases.items()) == [(c.id, "p2-integrate"), (b.id, "p1-integrate"), (a.id, "main")]


def test_the_first_offending_milestone_is_refused_naming_its_blockers_in_blocked_by_order():
    one, two = a_board_milestone(1), a_board_milestone(2)
    first = a_board_milestone(3, blocked_by=(2, 1))
    second = a_board_milestone(4, blocked_by=(1, 2))

    with pytest.raises(MilestoneBlockersError) as caught:
        milestone_bases([one, two, first, second], prefixes_of(1, 2, 3, 4), set(), "main")

    message = str(caught.value)
    assert (first.id in message, second.id in message, message.index(two.id) < message.index(one.id)) == (True, False, True)


def test_the_inputs_are_left_alone():
    a = a_board_milestone(1, status="done", done_children=True)
    b = a_board_milestone(2, blocked_by=(1, 1))
    milestones = [a, b]
    before = [card.model_copy(deep=True) for card in milestones]
    prefixes = prefixes_of(1, 2)
    local = {"p1-integrate"}

    bases_lookups(milestones, prefixes)
    milestone_bases(milestones, prefixes, local, "main")

    assert (milestones, prefixes, local) == (before, prefixes_of(1, 2), {"p1-integrate"})


@pytest.mark.parametrize("second, local, tail", [
    pytest.param(a_board_milestone(2), set(), "", id="two open blockers"),
    pytest.param(
        a_board_milestone(2, status="done", done_children=True), {"p2-integrate"},
        f", or mark {a_plan_id(2)} merged if that work has already landed",
        id="an open blocker and an unlanded one with its branch",
    ),
])
def test_the_refusal_message_is_exact(second, local, tail):
    first = a_board_milestone(1)
    blocked = a_board_milestone(3, blocked_by=(1, 2))

    with pytest.raises(MilestoneBlockersError) as caught:
        milestone_bases([first, second, blocked], prefixes_of(1, 2, 3), local, "main")

    assert str(caught.value) == (
        f"milestone {blocked.id} is blocked by 2 milestones that are not landed ({first.id}, {second.id}); {CHAIN}{tail}"
    )


def test_a_blocker_keeps_its_prefix_once_done_and_its_dependent_stacks_on_it():
    open_blocker = a_board_milestone(1)
    done_blocker = a_board_milestone(1, status="done", done_children=True)
    blocked = a_board_milestone(2, blocked_by=(1,))

    while_open = board_prefixes([(card.id, title_prefix(card)) for card in prefix_cards([open_blocker, blocked])])
    once_done = board_prefixes([(card.id, title_prefix(card)) for card in prefix_cards([blocked], [done_blocker, blocked])])
    lookups = bases_lookups([done_blocker, blocked], once_done)
    bases = milestone_bases([done_blocker, blocked], once_done, set(lookups), "main")

    assert (
        (done_blocker.id, done_blocker.title) == (open_blocker.id, open_blocker.title),
        while_open[open_blocker.id], once_done[done_blocker.id], lookups, bases,
    ) == (True, "m1-00000001", "m1-00000001", ["m1-00000001-integrate"], {blocked.id: "m1-00000001-integrate"})


def test_a_done_blocker_named_also_open_is_an_open_blocker_stacked_on_without_a_lookup():
    blocker = a_board_milestone(1, status="done", done_children=True)
    blocked = a_board_milestone(2, blocked_by=(1,))
    milestones, prefixes = [blocker, blocked], prefixes_of(1, 2)
    live = {blocker.id}

    assert (
        bases_lookups(milestones, prefixes, also_open=live),
        milestone_bases(milestones, prefixes, set(), "main", also_open=live),
    ) == ([], {blocker.id: "main", blocked.id: "p1-integrate"})


def test_a_merged_blocker_named_also_open_stays_landed():
    blocker = a_board_milestone(1, status="merged", done_children=True)
    blocked = a_board_milestone(2, blocked_by=(1,))
    milestones, prefixes = [blocker, blocked], prefixes_of(1, 2)
    live = {blocker.id}

    assert (
        bases_lookups(milestones, prefixes, also_open=live),
        milestone_bases(milestones, prefixes, {"p1-integrate"}, "main", also_open=live),
    ) == ([], {blocked.id: "main"})


def test_a_built_blocker_without_its_branch_refuses_its_dependent():
    blocker = a_board_milestone(1, status="done", done_children=True)
    blocked = a_board_milestone(2, blocked_by=(1,))

    with pytest.raises(MilestoneBlockersError) as caught:
        milestone_bases([blocker, blocked], prefixes_of(1, 2), set(), "main", built={blocker.id})

    assert str(caught.value) == (
        f"milestone {blocked.id} is blocked by milestone {blocker.id}, which was built and is not marked merged, and its"
        f" branch p1-integrate does not exist: mark {blocker.id} merged if its work has landed, or, when the branches of its"
        f" cards still exist, join them again with `unlit run --milestone {blocker.id} --branch-prefix p1`"
    )


@pytest.mark.parametrize("status, local, base", [
    pytest.param("done", {"p1-integrate"}, "p1-integrate", id="its branch exists"),
    pytest.param("merged", set(), "main", id="it is merged"),
])
def test_a_built_blocker_with_its_branch_or_landed_refuses_nothing(status, local, base):
    blocker = a_board_milestone(1, status=status, done_children=True)
    blocked = a_board_milestone(2, blocked_by=(1,))

    assert milestone_bases([blocker, blocked], prefixes_of(1, 2), local, "main", built={blocker.id}) == {blocked.id: base}


@pytest.mark.parametrize("local, running, expected", [
    pytest.param({"p1-integrate"}, False, None, id="its branch exists"),
    pytest.param(set(), False, None, id="its branch is gone"),
    pytest.param({"p1-integrate"}, True, "p1-integrate", id="the dependent already runs"),
    pytest.param(set(), True, "main", id="the dependent already runs and the branch is gone"),
])
def test_an_unusable_blocker_refuses_a_dependent_that_does_not_run_yet(local, running, expected):
    blocker = a_board_milestone(1, status="done", done_children=True)
    blocked = a_board_milestone(2, blocked_by=(1,))
    given = {
        "built": {blocker.id}, "unusable": {blocker.id: "which is no base"}, "running": {blocked.id} if running else (),
    }

    if expected is not None:
        assert milestone_bases([blocker, blocked], prefixes_of(1, 2), local, "main", **given) == {blocked.id: expected}
        return
    with pytest.raises(MilestoneBlockersError) as caught:
        milestone_bases([blocker, blocked], prefixes_of(1, 2), local, "main", **given)
    assert str(caught.value) == f"milestone {blocked.id} is blocked by milestone {blocker.id}, which is no base"


def test_closed_blockers_are_the_finished_unlanded_ones_an_open_milestone_that_does_not_run_needs():
    done, merged, unneeded, held, still_open = (
        a_board_milestone(n, status=status, done_children=status != "todo")
        for n, status in ((1, "done"), (2, "merged"), (3, "done"), (4, "done"), (5, "todo"))
    )
    first, second = a_board_milestone(6, blocked_by=(1, 2, 5)), a_board_milestone(7, blocked_by=(1,))
    running = a_board_milestone(8, blocked_by=(4,))
    milestones = [done, merged, unneeded, held, still_open, first, second, running]

    assert closed_blockers(milestones, running={running.id}) == [done]
