from dataclasses import replace

from tests.modules.runs.builders import a_lane_outcome, a_plan_id, a_plan_story, a_plan_subtask
from unlit.modules.runs.application.logic.collect_outcomes import collect_outcomes
from unlit.modules.runs.application.logic.plan_levels import plan_levels
from unlit.modules.runs.application.logic.supervisor_plan import supervisor_plan
from unlit.modules.runs.domain.census import StoryPlan
from unlit.modules.runs.domain.lane import LaneEscalated, LaneOutcome, LaneStopped
from unlit.modules.runs.domain.supervisor_plan import SupervisorPlan


def a_supervisor_plan(stories: list[StoryPlan]) -> SupervisorPlan:
    levels = plan_levels(stories, branch_prefix="m3", base_branch="main")
    return supervisor_plan(stories, levels, {}, branch_prefix="m3", base_branch="main")


def test_outcomes_follow_the_lanes_in_wave_order():
    a = a_plan_story(1, [a_plan_subtask(11)])
    b = a_plan_story(2, [a_plan_subtask(21)])
    c = a_plan_story(3, [a_plan_subtask(31)])
    e = a_plan_story(5, [a_plan_subtask(51)])
    d = a_plan_story(4, [a_plan_subtask(41)], blocked_by=[a.id])
    plan = a_supervisor_plan([a, b, c, d, e])
    done_a = a_lane_outcome("done", a.id, completed=(a_plan_id(11),))
    b_escalated = a_lane_outcome("escalated", b.id, subtask=a_plan_id(21), failed_phase="review", detail="b")
    c_escalated = a_lane_outcome("escalated", c.id, subtask=a_plan_id(31), failed_phase="verify", detail="c")
    e_stopped = a_lane_outcome("stopped", e.id, subtask=a_plan_id(51), before_phase="implement")
    errors = [LaneEscalated(c_escalated), LaneStopped(e_stopped), LaneEscalated(b_escalated)]

    outcomes = collect_outcomes(plan, {a.id}, errors, {a.id: done_a})

    assert outcomes == [
        done_a,
        b_escalated,
        replace(c_escalated, primary=True),
        e_stopped,
        LaneOutcome(kind="pending", story=d.id, level=1),
    ]


def test_an_error_that_is_no_lane_error_is_escalated_with_its_type_and_message():
    a = a_plan_story(1, [a_plan_subtask(11)])
    plan = a_supervisor_plan([a])

    outcomes = collect_outcomes(plan, set(), [RuntimeError("grafo broke")], {})

    assert outcomes == [
        LaneOutcome(kind="pending", story=a.id, level=0),
        LaneOutcome(kind="escalated", story=None, level=None, detail="RuntimeError: grafo broke"),
    ]


def test_a_base_only_lanes_outcome_follows_the_waves_in_census_order():
    a = a_plan_story(1, [a_plan_subtask(11)])
    b = a_plan_story(2, [a_plan_subtask(21)])
    joined = a_plan_story(3, [], blocked_by=[a.id, b.id])
    d = a_plan_story(4, [a_plan_subtask(41)], blocked_by=[joined.id])
    plan = a_supervisor_plan([a, b, joined, d])
    done_a = a_lane_outcome("done", a.id)
    done_b = a_lane_outcome("done", b.id)
    done_d = a_lane_outcome("done", d.id)
    built = a_lane_outcome("done", joined.id, level=None, base=plan.roots[joined.id])
    every = {a.id, b.id, joined.id, d.id}

    assert collect_outcomes(plan, every, [], {a.id: done_a, b.id: done_b, d.id: done_d, joined.id: built}) == [
        done_a, done_b, done_d, built,
    ]

    failed = a_lane_outcome("escalated", joined.id, level=None, failed_phase="base", detail="broke")

    assert collect_outcomes(plan, {a.id, b.id}, [LaneEscalated(failed)], {a.id: done_a, b.id: done_b}) == [
        done_a,
        done_b,
        LaneOutcome(kind="pending", story=d.id, level=0),
        replace(failed, primary=True),
    ]


def test_a_finished_outcome_without_a_node_output_is_not_done():
    a = a_plan_story(1, [a_plan_subtask(11)])
    plan = a_supervisor_plan([a])

    outcomes = collect_outcomes(plan, set(), [], {a.id: a_lane_outcome("done", a.id)})

    assert outcomes == [LaneOutcome(kind="pending", story=a.id, level=0)]


def test_the_primary_mark_does_not_change_the_raised_outcome():
    a = a_plan_story(1, [a_plan_subtask(11)])
    plan = a_supervisor_plan([a])
    raised = LaneEscalated(a_lane_outcome("escalated", a.id, subtask=a_plan_id(11), failed_phase="verify", detail="red"))

    outcomes = collect_outcomes(plan, set(), [raised], {})

    assert outcomes[0].primary is True
    assert raised.outcome.primary is False


def test_a_story_escalated_twice_keeps_its_first_outcome():
    a = a_plan_story(1, [a_plan_subtask(11)])
    b = a_plan_story(2, [a_plan_subtask(21)])
    plan = a_supervisor_plan([a, b])
    first = a_lane_outcome("escalated", b.id, subtask=a_plan_id(21), failed_phase="review", detail="first")
    again = a_lane_outcome("escalated", b.id, subtask=a_plan_id(21), failed_phase="verify", detail="again")
    later = a_lane_outcome("escalated", a.id, subtask=a_plan_id(11), failed_phase="verify", detail="later")

    outcomes = collect_outcomes(plan, set(), [LaneEscalated(first), LaneEscalated(again), LaneEscalated(later)], {})

    assert outcomes == [later, replace(first, primary=True)]


def test_a_story_stopped_twice_keeps_its_first_outcome():
    a = a_plan_story(1, [a_plan_subtask(11), a_plan_subtask(12)])
    plan = a_supervisor_plan([a])
    first = a_lane_outcome("stopped", a.id, subtask=a_plan_id(11), before_phase="plan")
    again = a_lane_outcome("stopped", a.id, subtask=a_plan_id(12), before_phase="implement")

    outcomes = collect_outcomes(plan, set(), [LaneStopped(first), LaneStopped(again)], {})

    assert outcomes == [first]

def test_a_base_only_lanes_finished_outcome_counts_without_a_node_output():
    a = a_plan_story(1, [a_plan_subtask(11)])
    b = a_plan_story(2, [a_plan_subtask(21)])
    joined = a_plan_story(3, [], blocked_by=[a.id, b.id])
    plan = a_supervisor_plan([a, b, joined])
    done_a = a_lane_outcome("done", a.id)
    done_b = a_lane_outcome("done", b.id)
    built = a_lane_outcome("done", joined.id, level=None, base=plan.roots[joined.id])

    outcomes = collect_outcomes(plan, {a.id, b.id}, [], {a.id: done_a, b.id: done_b, joined.id: built})

    assert outcomes == [done_a, done_b, built]
