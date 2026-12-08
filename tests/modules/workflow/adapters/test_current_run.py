import asyncio
import contextvars

import pytest

from unlit.modules.workflow.adapters.current_run import current_run
from unlit.modules.workflow.domain.run_state import RunDeps


def deps() -> RunDeps:
    return RunDeps(workflow=None, store=None, story_id="story", subtask=None, agent_runner=None, clock=lambda: None)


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
