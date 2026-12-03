"""Integration: what the walk service raises, which the controller turns into results."""

import pytest

from tests.fakes.fake_subtask_engine import FakeSubtaskEngine
from tests.modules.workflow.application.helpers import a_command, a_saved, walk_parts
from unlit.modules.workflow.domain.errors import CheckpointMismatch, EngineError, JournalBusy


@pytest.mark.parametrize("engine, changes, raised", [
    pytest.param(None, {"extra_context": {"worktree": "/x"}}, EngineError, id="a reserved key raises an engine error"),
    pytest.param(None, {"resume_from": a_saved(digest="0" * 64)}, CheckpointMismatch,
                 id="another digest raises a checkpoint mismatch"),
    pytest.param(FakeSubtaskEngine(JournalBusy("busy")), {}, JournalBusy, id="the engine's busy journal propagates"),
])
def test_the_service_raises_what_the_controller_turns_into_results(engine, changes, raised):
    walk = walk_parts(engine=engine)

    with pytest.raises(raised):
        walk.service.walk(a_command(**changes))


def test_a_walk_returns_the_engines_summary_with_where_it_resumed():
    walk = walk_parts()

    summary = walk.service.walk(a_command(resume_from=a_saved()))

    assert (summary.status, summary.resumed_at) == ("done", "plan")
