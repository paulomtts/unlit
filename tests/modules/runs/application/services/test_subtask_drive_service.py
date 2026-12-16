import dataclasses
from collections.abc import Callable, Iterator, Mapping, Sequence
from contextlib import contextmanager
from typing import Any

import pytest

from tests.fakes.edges import DATA, REPO
from tests.fakes.scripted_agent import Garbles, Play
from tests.modules.runs.application.wired import CardSeed, Wired, a_repository, git, wired
from tests.modules.runs.builders import a_run
from unlit.kernel.stop import StopSignal
from unlit.modules.runs.application.logic.worktree_path import worktree_for
from unlit.modules.runs.application.ports.subtask_driver import SubtaskDriver
from unlit.modules.runs.domain.errors import CheckpointMismatchError, SubtaskWalkError
from unlit.modules.runs.domain.models import Run, RunConfig, StoryRun, SubtaskRun
from unlit.modules.runs.domain.resume import RunCheckpoint
from unlit.modules.runs.domain.steps import SubtaskDrive

STORY, CARD, OTHER = "story one", "card one", "card two"
BRANCHES = {CARD: "m3/task-card-one", OTHER: "m3/task-card-two"}
WORKTREES = {title: worktree_for(REPO, branch) for title, branch in BRANCHES.items()}
GARBLED: Mapping[str, Sequence[Play]] = {"explore": [Garbles("not json")]}
OTHER_DIGEST = "0" * 64
UNRESOLVABLE = {"name": "task", "remove": ["nope"]}


@contextmanager
def a_lane(
    plays: Mapping[str, Sequence[Play]] | None = None, task_edits: dict[str, Any] | None = None,
) -> Iterator[tuple[Wired, Run]]:
    a_repository()
    w = wired(
        cards=[CardSeed(STORY), CardSeed(CARD, parent=STORY), CardSeed(OTHER, parent=STORY)],
        plays=plays,
        directories=[str(path) for path in WORKTREES.values()],
    )
    rows = [
        SubtaskRun(
            card_id=w.ids[title], branch=BRANCHES[title], base_branch="main", status="started",
            worktree_path=WORKTREES[title],
        )
        for title in (CARD, OTHER)
    ]
    story = StoryRun(card_id=w.ids[STORY], title=STORY, level=0, subtasks=rows)
    run = a_run([story], config=RunConfig(task_edits=task_edits)).model_copy(update={"repo_dir": REPO})
    records = w.app.ports.runs.records
    records.locate(REPO)
    with records.hold(run.id, ()):
        records.record_run(run)
        records.record_story(story)
        for row in rows:
            records.record_subtask(story.card_id, row)
        yield w, run


def drive(
    w: Wired,
    run: Run,
    driver: SubtaskDriver,
    stop: StopSignal,
    *,
    title: str = CARD,
    commands: Sequence[str] = ("true",),
    allow_no_verification: bool = False,
    resume_from: RunCheckpoint | None = None,
) -> SubtaskDrive:
    board = w.app.ports.runs.board
    return driver.drive(
        card=board.show(w.ids[title], repo_dir=REPO),
        parent=board.show(w.ids[STORY], repo_dir=REPO),
        subtask=next(row for row in run.stories[0].subtasks if row.card_id == w.ids[title]),
        repo_dir=REPO,
        commands=commands,
        allow_no_verification=allow_no_verification,
        stop=stop,
        resume_from=resume_from,
    )


def a_triggered_stop() -> StopSignal:
    stop = StopSignal()
    stop.trigger("s1")
    return stop


def parked(w: Wired, run: Run) -> RunCheckpoint:
    drive(w, run, w.drivers(run), a_triggered_stop())
    saved = w.app.ports.runs.records.latest_checkpoint(w.ids[CARD])
    assert saved is not None
    return saved


@pytest.mark.parametrize("commands, allow, ran", [
    pytest.param(("true",), False, [(["true"], str(WORKTREES[CARD]))], id="with-suite"),
    pytest.param((), True, [], id="opted-out"),
])
def test_the_drive_walks_task_with_the_gate_parameters(commands, allow, ran):
    with a_lane() as (w, run):
        drove = drive(w, run, w.drivers(run), StopSignal(), commands=commands, allow_no_verification=allow)

    assert (drove.status, [(argv, cwd) for argv, cwd, _env in w.fakes.commands.calls]) == ("done", ran)


def test_the_walk_s_drive_comes_back_unchanged():
    with a_lane(GARBLED) as (w, run):
        drove = drive(w, run, w.drivers(run), StopSignal())

    result = DATA / "unlit" / "runs" / run.id / w.ids[CARD] / "explore.2" / "result.json"
    assert (dataclasses.replace(drove, results={}), list(drove.results)) == (
        SubtaskDrive(
            "escalated", failed_phase="explore",
            detail=f"{result} is not valid JSON: Expecting value: line 1 column 1 (char 0)",
        ),
        ["worktree"],
    )


@pytest.mark.parametrize("triggered", [
    pytest.param(False, id="untriggered"),
    pytest.param(True, id="triggered"),
])
def test_the_stop_handed_to_the_walk_is_the_one_given(triggered):
    stop = a_triggered_stop() if triggered else StopSignal()

    with a_lane(GARBLED) as (w, run):
        drove = drive(w, run, w.drivers(run), stop)

    assert (drove.status, bool(w.agent.launches), stop.triggered) == (
        ("stopped", False, True) if triggered else ("escalated", True, False)
    )


def test_two_drives_each_hand_their_own_stop():
    first, second = a_triggered_stop(), StopSignal()

    with a_lane(GARBLED) as (w, run):
        driver = w.drivers(run)
        first_drive = drive(w, run, driver, first)
        launched_by_first = len(w.agent.launches)
        second_drive = drive(w, run, driver, second)

    assert (first_drive.status, launched_by_first, second_drive.status, len(w.agent.launches), second.triggered) == (
        "stopped", 0, "escalated", 2, False,
    )


@pytest.mark.parametrize("saved, resumed_at", [
    pytest.param(True, "worktree", id="checkpoint"),
    pytest.param(False, None, id="none"),
])
def test_a_checkpoint_reaches_the_walk_beside_the_stop(saved, resumed_at):
    stop = StopSignal()

    with a_lane(GARBLED) as (w, run):
        resume_from = None
        if saved:
            resume_from = parked(w, run)
            git(REPO, "worktree", "add", "-q", "-b", BRANCHES[CARD], str(WORKTREES[CARD]), "main")
        drove = drive(w, run, w.drivers(run), stop, resume_from=resume_from)

    assert (drove.resumed_at, drove.status, stop.triggered) == (resumed_at, "escalated", False)


def test_two_subtasks_each_walk_their_own_row_and_card():
    with a_lane(GARBLED) as (w, run):
        driver, stop = w.drivers(run), StopSignal()
        drive(w, run, driver, stop)
        drive(w, run, driver, stop, title=OTHER)

    assert [(launch.cwd, launch.brief.parent.parent.name) for launch in w.agent.launches] == [
        (WORKTREES[CARD], w.ids[CARD]), (WORKTREES[CARD], w.ids[CARD]),
        (WORKTREES[OTHER], w.ids[OTHER]), (WORKTREES[OTHER], w.ids[OTHER]),
    ]


def a_resume_saved_under_another_digest(w: Wired, run: Run) -> RunCheckpoint | None:
    return dataclasses.replace(parked(w, run), digest=OTHER_DIGEST)


def no_resume(w: Wired, run: Run) -> RunCheckpoint | None:
    return None


@pytest.mark.parametrize("task_edits, resume, raised, message", [
    pytest.param(None, a_resume_saved_under_another_digest, CheckpointMismatchError,
                 rf"was saved under digest {OTHER_DIGEST}, but workflow 'task' has digest", id="checkpoint-mismatch"),
    pytest.param(UNRESOLVABLE, no_resume, SubtaskWalkError, "the run's recorded flow no longer resolves",
                 id="walk-refused"),
])
def test_a_walk_failure_propagates_as_the_same_object(
    task_edits: dict[str, Any] | None,
    resume: Callable[[Wired, Run], RunCheckpoint | None],
    raised: type[Exception],
    message: str,
):
    with a_lane(task_edits=task_edits) as (w, run):
        resume_from = resume(w, run)
        with pytest.raises(raised, match=message):
            drive(w, run, w.drivers(run), StopSignal(), resume_from=resume_from)

    assert w.agent.launches == []
