import pytest

from tests.modules.runs.builders import a_card, a_milestone_root
from unlit.modules.runs.application.logic.failed_milestones import failed_milestones
from unlit.modules.runs.domain.own_runs import OwnRun, OwnRuns


def a_run(id: str, status: str, prefix: str = "p", live: bool = False) -> OwnRun:
    return OwnRun(id=id, milestone_id="a", branch_prefix=prefix, status=status, leased=live, live=live)


@pytest.mark.parametrize("status, child, runs, started, expected", [
    pytest.param("done", "done", [a_run("r2", "escalated", "new"), a_run("r1", "done", "old")], (), {"a": "new"},
                 id="done with a newest run that escalated"),
    pytest.param("in_progress", "done", [a_run("r1", "stopped")], (), {"a": "p"}, id="every card done, its own not"),
    pytest.param("done", "todo", [a_run("r1", "escalated")], (), {"a": "p"}, id="done over an open card"),
    pytest.param("done", "done", [a_run("r2", "done"), a_run("r1", "escalated")], (), {}, id="a newer run ended done"),
    pytest.param("done", "done", [], (), {}, id="no own run"),
    pytest.param("done", "done", [a_run("r2", "escalated"), a_run("r1", "started", live=True)], (), {},
                 id="an older run is live"),
    pytest.param("done", "done", [a_run("r1", "escalated")], ("a",), {}, id="started by this board run"),
    pytest.param("todo", "todo", [a_run("r1", "escalated")], (), {}, id="open by its cards"),
    pytest.param("todo", "canceled", [a_run("r1", "canceled")], (), {}, id="nothing in play under it"),
    pytest.param("merged", "done", [a_run("r1", "escalated")], (), {}, id="merged"),
    pytest.param("canceled", "done", [a_run("r1", "escalated")], (), {}, id="canceled"),
    pytest.param("archived", "done", [a_run("r1", "escalated")], (), {}, id="archived"),
])
def test_a_closed_milestone_whose_newest_run_failed_is_run_again(status, child, runs, started, expected):
    root = a_milestone_root("a", status=status, children=[a_card("a1", child)])

    assert failed_milestones([root], OwnRuns(tuple(runs)), started) == expected
