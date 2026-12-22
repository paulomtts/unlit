"""Use cases: record the run, a story, a subtask row, an attempt and a notice of the run this process holds."""
import pytest

from tests.fakes.edges import NOW, REPO
from tests.modules.runstore.application.wired import RecordedRunSeed, controller
from unlit.modules.runstore.contract import (
    CommentsPending,
    EnqueueComment,
    HoldRun,
    LoadRun,
    MarkCommentPosted,
    PendingComments,
    PhaseEntry,
    QueuedEntry,
    ReadRecordedRun,
    RecordAttempt,
    Recorded,
    RecordNotice,
    RecordPhase,
    RecordRefused,
    RecordRun,
    RecordStory,
    RecordSubtaskRow,
    ReleaseRun,
    RunHeld,
    RunLoaded,
    RunRecorded,
)

NO_RUN = "this process holds no run to record into: a run's records are written by the process that runs it"
RUN = RecordedRunSeed("r1", status="escalated").run_row()
STORY = {"card_id": "s1", "title": "Story", "level": 0}
SUBTASK = {"card_id": "c1", "branch": "t/c1", "base_branch": "main"}
ATTEMPT = {
    "n": 1,
    "dispatch": {
        "harness": "claude", "model": "m", "role": "explore", "cwd": "/w", "prompt_path": "/w/p", "result_path": "/w/r",
    },
}
PHASE = RecordPhase("s1", "c1", PhaseEntry("explore", "agent", "started", NOW, None, None))
QUEUE = EnqueueComment("r1", "k1", "c1", NOW, "hello")
POSTED = MarkCommentPosted("k1", "cm-1", NOW)
NOTICE = RecordNotice("warning", {"code": "x", "text": "t"})
CONTROLLER_METHOD = {
    RecordRun: "record_run",
    RecordStory: "record_story",
    RecordSubtaskRow: "record_subtask_row",
    RecordAttempt: "record_attempt",
    EnqueueComment: "enqueue_comment",
    MarkCommentPosted: "mark_comment_posted",
    RecordPhase: "record_phase",
    RecordNotice: "record_notice",
}
BEFORE = {
    RecordRun: (),
    RecordStory: (),
    RecordSubtaskRow: (RecordStory(STORY),),
    RecordAttempt: (RecordStory(STORY), RecordSubtaskRow("s1", SUBTASK), PHASE),
    EnqueueComment: (),
    MarkCommentPosted: (QUEUE,),
    RecordNotice: (),
}


def _send(runstore, when):
    return getattr(runstore, CONTROLLER_METHOD[type(when)])(when)


def _held(runstore, step):
    hold = runstore.hold_run(HoldRun(REPO, "r1"))
    assert isinstance(hold, RunHeld), hold
    try:
        for before in BEFORE[type(step)]:
            assert _send(runstore, before) == Recorded(), before
        return _send(runstore, step)
    finally:
        runstore.release_run(ReleaseRun(hold.token))


def _record(held, when):
    runstore = controller(runs=[RecordedRunSeed("r1")])
    if not held:
        return _send(runstore, when)
    return _held(runstore, when)


@pytest.mark.parametrize("given, when, then", [
    pytest.param(True, RecordRun(RUN), Recorded(), id="recorded run"),
    pytest.param(True, RecordStory(STORY), Recorded(), id="recorded story"),
    pytest.param(True, RecordSubtaskRow("s1", SUBTASK), Recorded(), id="recorded subtask row"),
    pytest.param(True, RecordAttempt("s1", "c1", "explore", ATTEMPT), Recorded(), id="recorded attempt"),
    pytest.param(True, QUEUE, Recorded(), id="recorded comment"),
    pytest.param(True, POSTED, Recorded(), id="recorded posted"),
    pytest.param(False, QUEUE, RecordRefused("NoRunOpenError", NO_RUN), id="refused no run comment"),
    pytest.param(False, POSTED, RecordRefused("NoRunOpenError", NO_RUN), id="refused no run posted"),
    pytest.param(False, RecordRun(RUN), RecordRefused("NoRunOpenError", NO_RUN), id="refused no run"),
    pytest.param(False, RecordStory(STORY), RecordRefused("NoRunOpenError", NO_RUN), id="refused no run story"),
    pytest.param(
        False, RecordAttempt("s1", "c1", "explore", ATTEMPT), RecordRefused("NoRunOpenError", NO_RUN),
        id="refused no run attempt",
    ),
    pytest.param(True, NOTICE, Recorded(), id="a notice is recorded"),
    pytest.param(False, NOTICE, RecordRefused("NoRunOpenError", NO_RUN), id="a notice with no run held is refused"),
])
def test_record_row_result(given, when, then):
    assert _record(given, when) == then


def test_a_kind_that_is_not_a_notice_propagates_out_of_the_controller():
    with pytest.raises(ValueError, match="^'run_upsert' is not a notice kind"):
        _record(True, RecordNotice("run_upsert", {}))


def _run(runstore):
    loaded = runstore.load_run(LoadRun(REPO, "r1"))
    assert isinstance(loaded, RunLoaded) and loaded.run is not None, loaded
    return {key: loaded.run[key] for key in ("id", "repo_dir", "status")}


def _stories(runstore):
    recorded = runstore.read_recorded_run(ReadRecordedRun("r1"))
    assert isinstance(recorded, RunRecorded), recorded
    return recorded.run["stories"]


def _story(runstore):
    (story,) = _stories(runstore)
    return {key: story[key] for key in ("card_id", "title", "level")}


def _subtask(runstore):
    ((subtask,),) = [story["subtasks"] for story in _stories(runstore)]
    return {key: subtask[key] for key in ("card_id", "branch", "base_branch")}


def _attempt(runstore):
    ((subtask,),) = [story["subtasks"] for story in _stories(runstore)]
    ((attempt,),) = [phase["attempts"] for phase in subtask["phases"] if phase["name"] == "explore"]
    return attempt["n"], attempt["dispatch"]["role"]


def _pending(runstore):
    return runstore.pending_comments(PendingComments("r1", ("c1",)))


@pytest.mark.parametrize("when, read, written", [
    pytest.param(RecordRun(RUN), _run, {"id": "r1", "repo_dir": str(REPO), "status": "escalated"}, id="run"),
    pytest.param(RecordStory(STORY), _story, STORY, id="story"),
    pytest.param(RecordSubtaskRow("s1", SUBTASK), _subtask, SUBTASK, id="subtask row"),
    pytest.param(RecordAttempt("s1", "c1", "explore", ATTEMPT), _attempt, (1, "explore"), id="attempt"),
    pytest.param(QUEUE, _pending, CommentsPending((QueuedEntry("r1", "c1", "k1", "hello", 0),)), id="comment"),
    pytest.param(POSTED, _pending, CommentsPending(()), id="posted"),
])
def test_each_row_is_written_as_given(when, read, written) -> None:
    runstore = controller(runs=[RecordedRunSeed("r1")])
    assert _held(runstore, when) == Recorded()
    assert read(runstore) == written
