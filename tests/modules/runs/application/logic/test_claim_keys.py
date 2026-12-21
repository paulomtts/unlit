from tests.modules.runs.builders import a_plan_id, a_plan_story, a_plan_subtask
from unlit.modules.runs.application.logic.claim_keys import branch_claim, card_claim, milestone_claims, story_claims
from unlit.modules.runs.application.logic.stack_geometry import subtask_branch
from unlit.modules.runs.domain.census import SubtaskPlan


def branch_of(subtask: SubtaskPlan) -> str:
    return subtask_branch("m3", subtask)


def test_the_claim_keys_are_card_and_branch_texts():
    assert (card_claim("c1"), branch_claim("m3-integrate")) == ("card:c1", "branch:m3-integrate")


def test_milestone_claims_lists_the_milestone_every_story_the_remaining_subtasks_then_the_integration_branch():
    a = a_plan_story(1, [a_plan_subtask(11, "done"), a_plan_subtask(12)])
    closed = a_plan_story(2, [a_plan_subtask(21)], status="done")
    c = a_plan_story(3, [a_plan_subtask(31), a_plan_subtask(32)], blocked_by=[a.id])
    empty = a_plan_story(4, [])

    keys = milestone_claims(a_plan_id(99), [a, closed, c, empty], "m3")

    assert keys == [
        f"card:{a_plan_id(99)}",
        f"card:{a_plan_id(1)}",
        f"card:{a_plan_id(2)}",
        f"card:{a_plan_id(3)}",
        f"card:{a_plan_id(4)}",
        f"card:{a_plan_id(12)}",
        f"card:{a_plan_id(31)}",
        f"card:{a_plan_id(32)}",
        "branch:m3-integrate",
    ]


def test_milestone_claims_has_no_duplicates():
    shared = a_plan_subtask(11)
    a = a_plan_story(1, [shared, a_plan_subtask(12)])
    b = a_plan_story(2, [shared])

    keys = milestone_claims(a_plan_id(99), [a, b], "m3")

    assert keys == [
        f"card:{a_plan_id(99)}",
        f"card:{a_plan_id(1)}",
        f"card:{a_plan_id(2)}",
        f"card:{a_plan_id(11)}",
        f"card:{a_plan_id(12)}",
        "branch:m3-integrate",
    ]


def test_story_claims_lists_the_story_the_remaining_subtasks_then_their_branches_and_never_the_milestone():
    story = a_plan_story(1, [a_plan_subtask(11, "done"), a_plan_subtask(12), a_plan_subtask(13, "canceled"), a_plan_subtask(14)])

    keys = story_claims(story, "m3")

    assert (keys, "branch:m3-integrate" in keys) == (
        [
            f"card:{a_plan_id(1)}",
            f"card:{a_plan_id(12)}",
            f"card:{a_plan_id(14)}",
            f"branch:{branch_of(story.subtasks[1])}",
            f"branch:{branch_of(story.subtasks[3])}",
        ],
        False,
    )


def test_story_claims_of_a_closed_or_finished_story_are_the_story_card_only():
    closed = a_plan_story(1, [a_plan_subtask(11), a_plan_subtask(12)], status="done")
    finished = a_plan_story(2, [a_plan_subtask(21, "done"), a_plan_subtask(22, "merged")])

    assert (story_claims(closed, "m3"), story_claims(finished, "m3")) == ([f"card:{a_plan_id(1)}"], [f"card:{a_plan_id(2)}"])


def test_two_stories_of_one_milestone_share_no_key_and_each_shares_its_card_with_the_milestone_run():
    a = a_plan_story(1, [a_plan_subtask(11), a_plan_subtask(12, "done")])
    b = a_plan_story(2, [a_plan_subtask(21, "done")])
    milestone = set(milestone_claims(a_plan_id(99), [a, b], "m3"))

    shared = set(story_claims(a, "m3")) & set(story_claims(b, "m3"))

    assert (shared, set(story_claims(a, "m3")) & milestone, set(story_claims(b, "m3")) & milestone) == (
        set(), {f"card:{a_plan_id(1)}", f"card:{a_plan_id(11)}"}, {f"card:{a_plan_id(2)}"},
    )


def test_story_claims_has_no_duplicates():
    shared = a_plan_subtask(11)
    story = a_plan_story(1, [shared, a_plan_subtask(12), shared])

    keys = story_claims(story, "m3")

    assert keys == [
        f"card:{a_plan_id(1)}",
        f"card:{a_plan_id(11)}",
        f"card:{a_plan_id(12)}",
        f"branch:{branch_of(shared)}",
        f"branch:{branch_of(story.subtasks[1])}",
    ]
