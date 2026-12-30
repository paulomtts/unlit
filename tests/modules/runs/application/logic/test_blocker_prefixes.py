import pytest

from tests.modules.runs.builders import a_milestone_root
from unlit.modules.runs.application.logic.blocker_prefixes import recorded_prefixes, standing_prefixes
from unlit.modules.runs.domain.own_runs import OwnRun, OwnRuns


def a_run(id: str, milestone: str, prefix: str) -> OwnRun:
    return OwnRun(id=id, milestone_id=milestone, branch_prefix=prefix, status="done", leased=False, live=False)


def test_a_closed_milestone_takes_the_prefix_of_its_newest_run_and_an_open_one_keeps_its_own():
    cards = [a_milestone_root(id, status=status) for id, status in (
        ("open", "todo"), ("live", "done"), ("closed", "done"), ("runless", "done"), ("unnamed", "done"), ("unknown", "done"),
    )]
    own = OwnRuns((
        a_run("r5", "closed", "new"), a_run("r4", "closed", "old"), a_run("r3", "open", "x"), a_run("r2", "live", "y"),
        a_run("r1", "unnamed", "z"),
    ))
    prefixes = {"open": "o", "live": "l", "closed": "c", "runless": "r"}

    assert list(recorded_prefixes(cards, prefixes, own, also_open={"live"}).items()) == [
        ("open", "o"), ("live", "l"), ("closed", "new"), ("runless", "r"), ("unnamed", "z"),
    ]


@pytest.mark.parametrize("local, runs, expected", [
    pytest.param({"new-integrate", "c-integrate"}, [("r1", "new")], "new", id="both branches"),
    pytest.param({"c-integrate"}, [("r1", "new")], "c", id="only one no run recorded"),
    pytest.param({"c-integrate"}, [("r2", "new"), ("r1", "c")], "new", id="only one an older run left"),
    pytest.param(set(), [("r1", "new")], "new", id="neither branch"),
])
def test_the_recorded_prefix_stands_unless_only_a_branch_no_run_recorded_exists(local, runs, expected):
    own = OwnRuns(tuple(a_run(id, "closed", prefix) for id, prefix in runs))

    assert standing_prefixes({"closed": "c"}, {"closed": "new"}, own, local) == {"closed": expected}
