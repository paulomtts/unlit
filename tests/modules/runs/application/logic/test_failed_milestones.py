import pytest

from tests.modules.runs.builders import a_card, a_milestone_root
from unlit.modules.runs.application.logic.failed_milestones import failed_milestones
from unlit.modules.runs.domain.own_runs import OwnRun, OwnRuns
from unlit.modules.runs.domain.published import CardNode


def a_run(id: str, status: str, prefix: str = "p", live: bool = False) -> OwnRun:
    return OwnRun(id=id, milestone_id="a", branch_prefix=prefix, status=status, live=live)


@pytest.mark.parametrize("status, child, runs, started, expected", [
    pytest.param("done", "done", [a_run("r2", "escalated", "new"), a_run("r1", "done", "old")], (), {"a": "new"},
                 id="done with a newest run that escalated"),
    pytest.param("in_progress", "done", [a_run("r1", "stopped")], (), {"a": "p"}, id="every card done, its own not"),
    pytest.param("done", "todo", [a_run("r1", "escalated")], (), {}, id="done over an open card"),
    pytest.param("done", "done", [a_run("r2", "done"), a_run("r1", "escalated")], (), {}, id="a newer run ended done"),
    pytest.param("done", "done", [], (), {}, id="no own run"),
    pytest.param("done", "done", [a_run("r1", "started")], (), {}, id="its run recorded no end"),
    pytest.param("done", "done", [a_run("r2", "escalated"), a_run("r1", "started", live=True)], (), {},
                 id="an older run is live"),
    pytest.param("done", "done", [a_run("r1", "escalated")], ("a",), {}, id="started by this board run"),
    pytest.param("todo", "todo", [a_run("r1", "escalated")], (), {}, id="open by its cards"),
    pytest.param("todo", "canceled", [a_run("r1", "canceled")], (), {}, id="nothing in play under it"),
    pytest.param("merged", "done", [a_run("r1", "escalated")], (), {}, id="merged"),
    pytest.param("canceled", "done", [a_run("r1", "escalated")], (), {}, id="canceled"),
    pytest.param("archived", "done", [a_run("r1", "escalated")], (), {}, id="archived"),
])
def test_a_closed_blocker_whose_newest_run_failed_is_run_again(status, child, runs, started, expected):
    root = a_milestone_root("a", status=status, children=[a_card("a1", child)])

    waiting = a_milestone_root("b", blocked_by=["a"])

    assert failed_milestones([root, waiting], OwnRuns(tuple(runs)), started) == expected


def closed(id: str, *blocked_by: str) -> CardNode:
    return a_milestone_root(id, blocked_by=list(blocked_by), status="done", children=[a_card(f"{id}1", "done")])


def failed_run(milestone: str) -> OwnRun:
    return OwnRun(id=f"r-{milestone}", milestone_id=milestone, branch_prefix=f"p-{milestone}", status="escalated", live=False)


@pytest.mark.parametrize("roots, runs, started, expected", [
    pytest.param([closed("a")], [failed_run("a")], (), [], id="nothing waits"),
    pytest.param([closed("a"), closed("b", "a")], [failed_run("a"), failed_run("b")], (), [], id="only a closed one waits"),
    pytest.param([closed("a"), closed("b", "a"), a_milestone_root("c", ["b"])], [failed_run("a"), failed_run("b")], (),
                 ["a", "b"], id="an open one waits through another failed one"),
    pytest.param([closed("a"), closed("b", "a"), a_milestone_root("c", ["b"])], [failed_run("a")], (), [],
                 id="an open one waits through one that did not fail"),
    pytest.param([closed("a"), a_milestone_root("b", ["a"])], [failed_run("a")], ("b",), [], id="the one waiting is started"),
    pytest.param([closed("a"), a_milestone_root("b", ["a"])],
                 [failed_run("a"), OwnRun("r-b", "b", "p", "started", live=True)], (), [],
                 id="the one waiting has a live run"),
    pytest.param([a_milestone_root("b", ["gone"])], [failed_run("gone")], (), [], id="a blocker off the board"),
])
def test_a_failed_milestone_is_run_again_only_when_an_open_one_waits_for_it(roots, runs, started, expected):
    assert failed_milestones(roots, OwnRuns(tuple(runs)), started) == {each: f"p-{each}" for each in expected}
