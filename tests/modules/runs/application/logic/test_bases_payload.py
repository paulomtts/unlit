from tests.modules.runs.builders import a_lane_outcome, a_plan_id
from unlit.modules.runs.application.logic.bases_payload import bases_payload, with_bases
from unlit.modules.runs.domain.stack import RootPlan


def test_the_bases_payload_lists_every_built_base_in_outcome_order():
    first = RootPlan("merged", "m3/base-00000003", (a_plan_id(2), a_plan_id(1)))
    second = RootPlan("merged", "m3/base-00000005", (a_plan_id(4), a_plan_id(3)))
    outcomes = [
        a_lane_outcome("done", a_plan_id(1)),
        a_lane_outcome("done", a_plan_id(3), level=1, base=first),
        a_lane_outcome("escalated", a_plan_id(5), level=2, subtask=a_plan_id(51), base=second),
        a_lane_outcome("pending", a_plan_id(6), level=2),
    ]

    assert bases_payload(outcomes) == [
        {"story": a_plan_id(3), "branch": "m3/base-00000003", "blockers": [a_plan_id(2), a_plan_id(1)]},
        {"story": a_plan_id(5), "branch": "m3/base-00000005", "blockers": [a_plan_id(4), a_plan_id(3)]},
    ]
    assert bases_payload([]) == []


def test_the_bases_key_is_added_only_when_a_base_was_built():
    entry = {"story": a_plan_id(3), "branch": "m3/base-00000003", "blockers": [a_plan_id(1)]}

    assert with_bases({"done": True}, []) == {"done": True}
    assert with_bases({"done": True}, [entry]) == {"done": True, "bases": [entry]}
