from collections.abc import Sequence

import pytest

from unlit.modules.runs.application.logic.checkpoint_resume_phase import checkpoint_resume_phase
from unlit.modules.runs.domain.errors import CheckpointMismatchError, NotResumableError
from unlit.modules.runs.domain.resume import RunCheckpoint

CARD = "card-1"
RUN = "r1"
DIGEST = "task-digest"
FRESH = "start a fresh run with `unlit run --card`"


def turn(phase: str) -> dict[str, object]:
    return {"kwargs": {"phase": phase, "loop": 0}}


def a_row(reason: str, *, current: str | None = None, queue: Sequence[str] = (), digest: str = DIGEST) -> RunCheckpoint:
    agent = {"current_turn": None if current is None else turn(current), "queue": [turn(each) for each in queue]}
    return RunCheckpoint(run_id=RUN, card_id=CARD, seq=4, workflow="task", digest=digest, reason=reason, agent=agent)


def judged(checkpoint: RunCheckpoint | None) -> object:
    try:
        return checkpoint_resume_phase(checkpoint, card_id=CARD, run_id=RUN, task_digest=DIGEST)
    except (NotResumableError, CheckpointMismatchError) as error:
        return type(error).__name__, str(error)


@pytest.mark.parametrize("checkpoint, answer", [
    pytest.param(a_row("parked", queue=["plan", "implement"]), "plan", id="parked-queue-head"),
    pytest.param(a_row("turn", current="implement", queue=["plan"]), "implement", id="turn-in-flight-wins"),
    pytest.param(a_row("escalated", current="review"), "review", id="escalated-with-a-turn"),
    pytest.param(
        None,
        ("NotResumableError", f"card card-1 in run 'r1' has no checkpoint to resume from: the run died before its first"
                              f" turn, or it predates checkpoints; {FRESH}"),
        id="no-checkpoint",
    ),
    pytest.param(
        a_row("done", digest="another-digest"),
        ("NotResumableError", f"the newest checkpoint of card card-1 in run 'r1' is 'done', so there is no turn to"
                              f" continue -- only the final status write was lost; {FRESH} if the card still needs work"),
        id="done-before-digest",
    ),
    pytest.param(
        a_row("turn", queue=["plan"], digest="old-digest"),
        ("CheckpointMismatchError", f"workflow changed since checkpoint: checkpoint #4 of card card-1 in run 'r1' was"
                                    f" saved under digest old-digest, but workflow 'task' now has digest task-digest;"
                                    f" {FRESH}"),
        id="changed-workflow",
    ),
    pytest.param(
        a_row("escalated"),
        ("NotResumableError", f"the newest checkpoint of card card-1 in run 'r1' is 'escalated' with no turn left to"
                              f" run: a phase escalated and ended the walk; {FRESH}"),
        id="escalated-no-turn",
    ),
])
def test_checkpoint_resume_phase(checkpoint, answer):
    assert judged(checkpoint) == answer
