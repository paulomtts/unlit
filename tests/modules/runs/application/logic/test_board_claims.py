from tests.modules.runs.builders import a_board_milestone, a_plan_id
from unlit.modules.runs.application.logic.board_claims import board_claims
from unlit.modules.runs.application.logic.claim_keys import milestone_claims
from unlit.modules.runs.application.logic.flatten_milestone import flatten_milestone


def test_each_milestones_claims_are_unioned_first_occurrence_first():
    one, two = a_board_milestone(1), a_board_milestone(2)

    keys = board_claims([one, two, one], {one.id: "pa", two.id: "pb"})

    assert keys == [
        f"card:{one.id}",
        f"card:{a_plan_id(101)}",
        f"card:{a_plan_id(102)}",
        "branch:pa-integrate",
        f"card:{two.id}",
        f"card:{a_plan_id(201)}",
        f"card:{a_plan_id(202)}",
        "branch:pb-integrate",
    ]


def test_one_milestones_keys_are_its_milestone_claims():
    one = a_board_milestone(1)

    assert board_claims([one], {one.id: "pa"}) == milestone_claims(one.id, flatten_milestone(one).stories, "pa")
