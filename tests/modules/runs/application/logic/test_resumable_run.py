from pathlib import Path

import pytest

from tests.modules.runs.builders import a_milestone_run
from unlit.modules.runs.application.logic.resumable_run import resumable_run
from unlit.modules.runs.domain.errors import NotResumableError, UnknownRunError
from unlit.modules.runs.domain.models import RunConfig

ROOT = Path("/repo")
RUN_ID = "20260924T120000Z-00000009"
RELAUNCH = "start new work with unlit run --milestone"
A_TASK_RUN = f"run '{RUN_ID}' is a 'task' run, not a 'milestone' run"
A_STORY_RUN = a_milestone_run(RUN_ID).model_copy(update={"config": RunConfig(story_id="s1")})


def test_a_resumable_milestone_run_is_the_run_given():
    run = a_milestone_run(RUN_ID)

    assert resumable_run(run, RUN_ID, ROOT) is run


@pytest.mark.parametrize("run_id, run, error, message", [
    pytest.param("no-such-run", None, UnknownRunError,
                 "run 'no-such-run' is not in the projection for /repo (`unlit runs` lists the ones that are)",
                 id="an unknown run is refused naming unlit runs"),
    pytest.param(RUN_ID, a_milestone_run(RUN_ID, status="started", workflow="task"), NotResumableError, A_TASK_RUN,
                 id="a task run is refused naming its workflow"),
    pytest.param(RUN_ID, a_milestone_run(RUN_ID, status="done"), NotResumableError, f"run {RUN_ID} finished; {RELAUNCH}",
                 id="a finished run is refused with the relaunch remedy"),
    pytest.param(RUN_ID, a_milestone_run(RUN_ID, status="canceled"), NotResumableError,
                 f"run {RUN_ID} was canceled; {RELAUNCH}", id="a canceled run is refused"),
    pytest.param(RUN_ID, a_milestone_run(RUN_ID).model_copy(update={"status": "cancelled"}), NotResumableError,
                 f"run {RUN_ID} was canceled; {RELAUNCH}", id="a cancelled run is refused"),
    pytest.param(RUN_ID, a_milestone_run(RUN_ID, status="canceled", workflow="task"), NotResumableError, A_TASK_RUN,
                 id="a canceled task run is refused as a task run"),
    pytest.param(RUN_ID, a_milestone_run(RUN_ID, status="done", workflow="task"), NotResumableError, A_TASK_RUN,
                 id="a finished task run is refused as a task run"),
    pytest.param(RUN_ID, A_STORY_RUN.model_copy(update={"status": "canceled"}), NotResumableError,
                 f"run {RUN_ID} was canceled; start new work with unlit run --story", id="a canceled story run"),
    pytest.param(RUN_ID, A_STORY_RUN.model_copy(update={"status": "done"}), NotResumableError,
                 f"run {RUN_ID} finished; start new work with unlit run --story", id="a finished story run"),
])
def test_resumable_run(run_id, run, error, message):
    with pytest.raises(error) as raised:
        resumable_run(run, run_id, ROOT)

    assert (type(raised.value), str(raised.value)) == (error, message)
