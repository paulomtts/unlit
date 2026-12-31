import pytest

from tests.modules.runs.builders import a_card, a_milestone_root
from unlit.modules.runs.application.logic.unusable_blockers import unusable_blockers
from unlit.modules.runs.domain.own_runs import OwnRun, OwnRuns


def a_run(id: str, status: str, live: bool = False) -> OwnRun:
    return OwnRun(id=id, milestone_id="a", branch_prefix="p", status=status, live=live)


NO_END = "whose run r2 recorded no end and is not live: `unlit resume r2`, or mark a merged if its work has landed"
OPEN_CARDS = (
    "which is done over open cards (a1) while its last run r2 ended {}: build them with `unlit run --milestone a"
    " --branch-prefix p`, or cancel them, or mark a merged if its work has landed"
)


@pytest.mark.parametrize("status, child, runs, expected", [
    pytest.param("done", "done", [a_run("r2", "started"), a_run("r1", "done")], {"a": NO_END}, id="its newest run recorded no end"),
    pytest.param("done", "todo", [a_run("r2", "started")], {"a": NO_END}, id="no end over an open card"),
    pytest.param("done", "todo", [a_run("r2", "stopped")], {"a": OPEN_CARDS.format("stopped")}, id="failed over an open card"),
    pytest.param("done", "done", [a_run("r2", "stopped")], {}, id="failed with every card done"),
    pytest.param("done", "todo", [a_run("r2", "done")], {"a": OPEN_CARDS.format("done")}, id="done over an open card"),
    pytest.param("done", "done", [a_run("r2", "started"), a_run("r1", "started", live=True)], {}, id="an older run is live"),
    pytest.param("done", "done", [], {}, id="no own run"),
    pytest.param("merged", "done", [a_run("r2", "started")], {}, id="merged"),
    pytest.param("todo", "todo", [a_run("r2", "started")], {}, id="open by its cards"),
])
def test_a_closed_milestone_is_unusable_by_its_newest_run(status, child, runs, expected):
    root = a_milestone_root("a", status=status, children=[a_card("a1", child)])

    assert unusable_blockers([root], OwnRuns(tuple(runs)), {}) == expected


@pytest.mark.parametrize("run, expected", [("r2", {}), ("r1", {"a": NO_END})])
def test_a_milestone_whose_newest_run_was_waited_for_is_left_out(run, expected):
    root = a_milestone_root("a", status="done", children=[a_card("a1", "done")])

    assert unusable_blockers([root], OwnRuns((a_run("r2", "started"), a_run("r1", "done"))), {"a": run}) == expected


@pytest.mark.parametrize("status, child, run_status, expected", [
    pytest.param("done", "done", "escalated", (
        "whose run r1 ended escalated after this board run had built it: run it again with `unlit run --milestone a"
        " --branch-prefix p`, or mark a merged if its work has landed"
    ), id="its newest run failed"),
    pytest.param("todo", "todo", "done", (
        "which is todo over open cards (a1) while its last run r1 ended done: build them with `unlit run --milestone a"
        " --branch-prefix p`, or cancel them, or mark a merged if its work has landed"
    ), id="open again by its cards"),
    pytest.param("done", "done", "done", None, id="untouched"),
    pytest.param("merged", "todo", "escalated", None, id="merged"),
])
def test_a_milestone_this_board_run_finished_is_judged_open_or_not(status, child, run_status, expected):
    root = a_milestone_root("a", status=status, children=[a_card("a1", child)])

    unusable = unusable_blockers([root], OwnRuns((a_run("r1", run_status),)), {}, {"a"})

    assert unusable == ({} if expected is None else {"a": expected})
