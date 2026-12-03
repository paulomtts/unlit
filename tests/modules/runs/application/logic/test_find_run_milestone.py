import pytest

from tests.modules.runs.builders import a_milestone_run, a_plan_id
from unlit.kernel.logic.short_id import short_id
from unlit.modules.runs.application.logic.find_run_milestone import find_run_milestone
from unlit.modules.runs.domain.errors import NotResumableError
from unlit.modules.runs.domain.published import CardNode

RUN_ID = "20260924T120000Z-00000009"


def a_root(card_id: str, title: str) -> CardNode:
    return CardNode(id=card_id, title=title, status="todo")


def test_a_resumed_run_names_its_milestone_by_the_short_id_in_its_run_id():
    wanted, other = a_root(a_plan_id(9), "Milestone 9"), a_root(a_plan_id(8), "Milestone 8")
    missing = "20260924T120000Z-00000007"

    found = find_run_milestone([other, wanted], a_milestone_run(RUN_ID))
    with pytest.raises(NotResumableError) as raised:
        find_run_milestone([other, wanted], a_milestone_run(missing))

    assert found is wanted
    assert str(raised.value) == (
        f"run {missing!r} belongs to milestone 00000007, and 0 root cards on the board have that short id"
    )


def test_two_milestones_whose_short_ids_collide_each_resume_by_their_recorded_id():
    first = a_root("00000009-0000-4000-8000-000000000001", "Milestone 9a")
    second = a_root("00000009-0000-4000-8000-000000000002", "Milestone 9b")
    roots = [first, second]

    with pytest.raises(NotResumableError) as raised:
        find_run_milestone(roots, a_milestone_run(RUN_ID))

    assert short_id(first.id) == short_id(second.id) == "00000009"
    assert find_run_milestone(roots, a_milestone_run(RUN_ID, first.id)) is first
    assert find_run_milestone(roots, a_milestone_run("20260924T130000Z-00000009", second.id)) is second
    assert str(raised.value) == (
        f"run {RUN_ID!r} belongs to milestone 00000009, and 2 root cards on the board have that short id"
    )


def test_a_recorded_milestone_id_no_root_carries_is_refused_without_the_short_id_fallback():
    lookalike = a_root(a_plan_id(9), "Milestone 9")
    gone = "00000009-0000-4000-8000-00000000dead"
    run = a_milestone_run(RUN_ID, gone)
    refusal = f"run {RUN_ID!r} belongs to milestone {gone}, and no root card on the board has that id"

    with pytest.raises(NotResumableError) as among_roots:
        find_run_milestone([lookalike], run)
    with pytest.raises(NotResumableError) as with_no_roots:
        find_run_milestone(None, run)

    assert (str(among_roots.value), str(with_no_roots.value)) == (refusal, refusal)
