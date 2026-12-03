import asyncio
import contextvars

import pytest

from unlit.kernel.stop import StopSignal
from unlit.modules.workflow.domain.adoption import Adoption
from unlit.modules.workflow.domain.run_state import RunDeps, current_run


def deps(adopt: Adoption | None = None) -> RunDeps:
    return RunDeps(
        workflow=None, store=None, story_id="story", subtask=None, agent_runner=None, clock=lambda: None, adopt=adopt
    )


def test_run_deps_start_with_no_adoption():
    first, second = deps(), deps()

    assert first.adopt is None
    assert (first.stop, first.running, first.compiled, first.checkpoints) == (None, None, None, None)
    assert (first.steps, first.render, first.turn_allowance) == (None, None, 0.0)
    assert (first.warnings, first.skipped) == ([], [])
    first.warnings.append("w")
    first.skipped.append("critic")
    assert (second.warnings, second.skipped) == ([], [])


def test_take_adoption_returns_a_match_once():
    adoption = Adoption("explore", 0, "run-earlier", 3)
    carried = deps(adopt=adoption)

    assert carried.take_adoption("explore", 0) == adoption
    assert carried.adopt is None
    assert carried.take_adoption("explore", 0) is None


@pytest.mark.parametrize("phase, loop", [
    pytest.param("explore", 1, id="the same phase on another loop is a mismatch"),
    pytest.param("commit", 0, id="another phase on the same loop is a mismatch"),
])
def test_take_adoption_clears_on_a_mismatch(phase, loop):
    carried = deps(adopt=Adoption("explore", 0, "run-earlier", 3))

    assert carried.take_adoption(phase, loop) is None
    assert carried.adopt is None


def test_take_adoption_with_nothing_carried_returns_none():
    empty = deps()

    assert empty.take_adoption("explore", 0) is None
    assert empty.adopt is None


def test_a_task_sees_the_run_set_before_it_starts():
    running = deps()

    async def read() -> RunDeps:
        return current_run.get()

    async def scenario() -> RunDeps:
        current_run.set(running)
        return await asyncio.create_task(read())

    def isolated() -> tuple[bool, RunDeps]:
        with pytest.raises(LookupError):
            current_run.get()
        return True, asyncio.run(scenario())

    assert contextvars.Context().run(isolated) == (True, running)


def test_run_deps_binds_the_stop_signal_seventh():
    stop = StopSignal()

    deps = RunDeps("workflow", "store", "story", "subtask", None, lambda: None, stop)

    assert deps.stop is stop
