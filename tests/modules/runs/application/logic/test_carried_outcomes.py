import copy
from dataclasses import replace

from tests.modules.runs.builders import a_lane_outcome, a_story_plan, a_subtask_plan
from unlit.modules.runs.application.logic.carried_outcomes import carried_outcomes
from unlit.modules.runs.domain.stack import RootPlan


def test_no_earlier_round():
    latest = [a_lane_outcome("done", "a", completed=("a1",)), a_lane_outcome("pending", "b"), a_lane_outcome("escalated", None, None)]

    answer = carried_outcomes([], latest, [a_story_plan("a"), a_story_plan("b")])

    assert (answer, [mine is given for mine, given in zip(answer, latest, strict=True)]) == (latest, [True, True, True])


def test_a_story_that_yielded_then_finished():
    earlier = [a_lane_outcome("stopped", "a", subtask="a2", before_phase="code", completed=("a1",), warnings=("w1",))]
    latest = [a_lane_outcome("done", "a", completed=("a1", "a2"), warnings=("w2",))]
    stories = [a_story_plan("a", subtasks=[a_subtask_plan("a1", "done"), a_subtask_plan("a2", "done")])]

    answer = carried_outcomes(earlier, latest, stories)

    assert answer == [a_lane_outcome("done", "a", completed=("a1", "a2"), warnings=("w1", "w2"))]


def test_a_story_finished_in_the_first_round():
    done_a = a_lane_outcome("done", "a", completed=("a1",))
    earlier = [done_a, a_lane_outcome("stopped", "b", subtask="b1", before_phase="code")]
    latest = [a_lane_outcome("done", "b", completed=("b1",))]

    answer = carried_outcomes(earlier, latest, [a_story_plan("a", status="done"), a_story_plan("b")])

    assert answer == [a_lane_outcome("done", "b", completed=("b1",)), done_a]


def test_a_story_that_yielded_and_has_nothing_left():
    earlier = [a_lane_outcome("stopped", "a", subtask="a2", before_phase="code", completed=("a1",))]
    latest = [a_lane_outcome("done", "b", completed=("b1",))]
    stories = [a_story_plan("a", subtasks=[a_subtask_plan("a1", "done"), a_subtask_plan("a2", "done")]), a_story_plan("b")]

    answer = carried_outcomes(earlier, latest, stories)

    assert answer == [latest[0], a_lane_outcome("done", "a", completed=("a1",))]


def test_a_story_whose_remaining_subtasks_are_out_of_play_has_nothing_left():
    earlier = [a_lane_outcome("stopped", "a", subtask="a2", before_phase="code", completed=("a1",))]
    latest = [a_lane_outcome("done", "b", completed=("b1",))]
    stories = [a_story_plan("a", subtasks=[a_subtask_plan("a1", "done"), a_subtask_plan("a2", "canceled")]), a_story_plan("b")]

    answer = carried_outcomes(earlier, latest, stories)

    assert answer == [latest[0], a_lane_outcome("done", "a", completed=("a1",))]


def test_an_earlier_pending_story_is_dropped():
    earlier = [a_lane_outcome("pending", "a")]
    latest = [a_lane_outcome("done", "b", completed=("b1",))]

    answer = carried_outcomes(earlier, latest, [a_story_plan("a"), a_story_plan("b")])

    assert answer == latest


def test_a_story_that_left_the_plan_and_completed_nothing_is_dropped():
    earlier = [a_lane_outcome("stopped", "a", subtask="a1", before_phase="code")]
    latest = [a_lane_outcome("done", "b", completed=("b1",))]

    answer = carried_outcomes(earlier, latest, [a_story_plan("b")])

    assert answer == latest


def test_a_story_that_left_the_plan_keeps_what_it_completed():
    earlier = [a_lane_outcome("stopped", "a", subtask="a2", before_phase="code", completed=("a1",), warnings=("w1",))]
    latest = [a_lane_outcome("done", "b", completed=("b1",))]

    answer = carried_outcomes(earlier, latest, [a_story_plan("b")])

    assert answer == [latest[0], a_lane_outcome("done", "a", completed=("a1",), warnings=("w1",))]


def test_a_base_built_in_the_first_round_is_kept():
    merged = RootPlan("merged", "m3/a-base", ("x", "y"))
    b_first = RootPlan("tip", "m3/x", ("x",))
    b_last = RootPlan("base", "main", ())
    earlier = [
        a_lane_outcome("stopped", "a", subtask="a2", before_phase="code", completed=("a1",), base=merged),
        a_lane_outcome("stopped", "b", subtask="b2", before_phase="code", completed=("b1",), base=b_first),
    ]
    latest = [a_lane_outcome("done", "a", completed=("a2",)), a_lane_outcome("done", "b", completed=("b2",), base=b_last)]

    answer = carried_outcomes(earlier, latest, [a_story_plan("a"), a_story_plan("b")])

    assert answer == [
        a_lane_outcome("done", "a", completed=("a1", "a2"), base=merged),
        a_lane_outcome("done", "b", completed=("b1", "b2"), base=b_last),
    ]


def test_an_escalation_in_the_last_round_keeps_what_was_completed_before():
    earlier = [a_lane_outcome("stopped", "a", subtask="a2", before_phase="code", completed=("a1",))]
    escalated = a_lane_outcome("escalated", "a", subtask="a2", failed_phase="verify", detail="red", primary=True)

    answer = carried_outcomes(earlier, [escalated], [a_story_plan("a")])

    assert answer == [replace(escalated, completed=("a1",))]


def test_an_earlier_story_held_twice_gives_its_first_outcome():
    earlier = [
        a_lane_outcome("stopped", "a", subtask="a2", before_phase="code", completed=("a1",)),
        a_lane_outcome("stopped", "a", subtask="a3", before_phase="code", completed=("a9",)),
    ]

    answer = carried_outcomes(earlier, [a_lane_outcome("done", "a", completed=("a2",))], [a_story_plan("a")])

    assert answer == [a_lane_outcome("done", "a", completed=("a1", "a2"))]


def test_outcomes_tied_to_no_story_are_never_merged():
    first = a_lane_outcome("escalated", None, None, detail="first", warnings=("w1",))
    last = a_lane_outcome("escalated", None, None, detail="last", warnings=("w2",))

    answer = carried_outcomes([first], [last], [a_story_plan("a")])

    assert answer == [last, first]


def test_inputs_are_not_changed():
    earlier = [
        a_lane_outcome("stopped", "a", subtask="a2", before_phase="code", completed=("a1",), warnings=("w1",)),
        a_lane_outcome("pending", "c"),
        a_lane_outcome("stopped", "d", subtask="d1", before_phase="code"),
    ]
    latest = [a_lane_outcome("done", "a", completed=("a2",), warnings=("w2",))]
    stories = [a_story_plan("a", subtasks=[a_subtask_plan("a1", "done"), a_subtask_plan("a2", "done")]), a_story_plan("c")]
    snapshot = copy.deepcopy((earlier, latest, stories))

    carried_outcomes(earlier, latest, stories)

    assert (earlier, latest, stories) == snapshot


def test_an_earlier_escalation_and_a_story_with_work_left_are_kept_unchanged():
    escalated = a_lane_outcome("escalated", "c", subtask="c2", completed=("c1",))
    earlier = [escalated, a_lane_outcome("stopped", "a", subtask="a2", completed=("a1",))]
    latest = [a_lane_outcome("done", "b", completed=("b1",))]

    answer = carried_outcomes(earlier, latest, [a_story_plan("a", subtasks=[a_subtask_plan("a1", "done"), a_subtask_plan("a2")])])

    assert answer == [*latest, *earlier]


def test_a_story_not_started_in_the_last_round_keeps_the_cards_it_completed_before():
    base = RootPlan("base", "p/base-a", ())
    earlier = [a_lane_outcome("pending", "a", completed=("a1",), warnings=("w1",), base=base)]
    latest = [a_lane_outcome("done", "b", completed=("b1",))]
    done = a_story_plan("a", subtasks=[a_subtask_plan("a1", "done")])
    still_open = a_story_plan("a", subtasks=[a_subtask_plan("a1", "done"), a_subtask_plan("a2")])

    assert carried_outcomes(earlier, latest, [done]) == [
        latest[0], a_lane_outcome("done", "a", completed=("a1",), warnings=("w1",), base=base),
    ]
    assert carried_outcomes(earlier, latest, [still_open]) == [latest[0], earlier[0]]
    assert carried_outcomes([a_lane_outcome("pending", "a")], latest, [still_open]) == latest
