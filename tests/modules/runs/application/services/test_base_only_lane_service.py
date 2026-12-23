from collections.abc import Iterator, Mapping, Sequence
from contextlib import contextmanager
from dataclasses import dataclass

import pytest

from tests.fakes.edges import REPO
from tests.fakes.fake_command_runner import a_result
from tests.fakes.scripted_agent import Play, Stops
from tests.modules.runs.application.wired import CardSeed, Wired, a_repository, git, wired
from tests.modules.runs.builders import a_card_uuid, a_run, a_story_plan
from unlit.kernel.stop import StopSignal
from unlit.modules.runs.application.logic.comments import compose_base_failed
from unlit.modules.runs.application.logic.merged_base import no_tips_message, resolver_card_id
from unlit.modules.runs.application.logic.worktree_path import worktree_for
from unlit.modules.runs.application.services.base_only_lane_service import BaseOnlyLaneService
from unlit.modules.runs.application.services.bases_service import BasesService
from unlit.modules.runs.application.services.comment_outbox_service import CommentOutboxService
from unlit.modules.runs.application.services.run_comment_service import RunCommentService
from unlit.modules.runs.domain.errors import BaseFailed, WorkflowStepError
from unlit.modules.runs.domain.lane import LaneEscalated, LaneOutcome, LaneStopped
from unlit.modules.runs.domain.models import Run
from unlit.modules.runs.domain.resume import RunCheckpoint
from unlit.modules.runs.domain.stack import RootPlan
from unlit.modules.runs.domain.supervisor_plan import SupervisorPlan

OTHER_STORY = "k"
STORY_TITLE = "story j"
BRANCH = "m7/base-j"
ROOT = RootPlan(kind="merged", branch=BRANCH, blockers=("a", "b"))
WT = worktree_for(REPO, BRANCH)
A, B, D = "m7/a", "m7/b", "m7/d"
GONE = "m7/gone"
J_TIP = "m7/j-tip"
BRANCHES = {
    A: ["src/app.py=a\n", "README.md=a\n"],
    B: ["src/app.py=b\n", "README.md=b\n"],
    D: ["d.txt=d\n"],
}
SUITE = ("uv run pytest",)
RED = a_result("1 failed", 1)
RED_DETAIL = "verification failed: uv run pytest — exit 1 — 1 failed"
RED_BASE = f"the merged base {BRANCH} failed its verification in {WT}: {RED_DETAIL}"
MISSING = a_card_uuid("ffffffff")
OTHER_CHECKPOINT = RunCheckpoint(
    run_id=a_run().id, card_id="base-other", seq=0, workflow="integrate", digest="0" * 64, reason="parked", agent={},
)
NO_RESOLVER = (
    f"conflict merging {B} into the merged base {BRANCH} (README.md, src/app.py): no resolver is available, so the merge"
    f" is left in progress in {WT} for a human"
)
FAILED_ENSURE = (
    f"WorkflowStepError: Preparing worktree (new branch '{BRANCH}')\nfatal: '{WT}' already exists"
    f" (argv=['-C', '{REPO}', 'worktree', 'add', '{WT}', '-b', '{BRANCH}', '{A}'], exit_code=128)"
)
OTHERS_OUTCOME = LaneOutcome(kind="done", story=OTHER_STORY, level=0)


@dataclass(frozen=True)
class Seen:
    """What the lane left: whether the base's worktree exists, the tips the base's branch holds a merge commit of
    (oldest first), the agent phases launched in order, the subtasks recorded under the story `bases`, and the folders
    the suite ran in."""

    cut: bool
    merges: tuple[str, ...]
    phases: tuple[str, ...]
    recorded: tuple[str, ...]
    suites: tuple[str, ...]


NOTHING = Seen(False, (), (), (), ())
CLEAN = Seen(True, (D,), (), (), (str(WT),))
CUT = Seen(True, (), (), (), ())


def resolved(j: str) -> Seen:
    """A base whose conflict with `B` the resolver finished and the suite verified, twice: the resolver's and the
    base's."""
    return Seen(True, (B,), ("resolve",), (resolver_card_id(j),), (str(WT), str(WT)))


@dataclass(frozen=True)
class Rig:
    w: Wired
    run: Run
    j: str
    bases: BasesService
    lane: BaseOnlyLaneService


@contextmanager
def a_rig(
    *,
    suite: object = None,
    plays: Mapping[str, Sequence[Play]] | None = None,
    walker: bool = True,
    story: str | None = None,
) -> Iterator[Rig]:
    """`REPO` with `BRANCHES`, the story card `STORY_TITLE` on the board, a run recorded and held in the real store,
    the suite answering `suite` (passing when `None`) in the base's worktree, and the agent playing `plays`; the lane's
    story is `story`, or the story card's id when `None`."""
    a_repository(BRANCHES)
    w = wired(
        cards=[CardSeed(STORY_TITLE)], plays=plays,
        commands=[(["pytest"], a_result() if suite is None else suite)], directories=[str(WT)],
    )
    run = a_run().model_copy(update={"repo_dir": REPO})
    ports = w.app.ports.runs
    ports.records.locate(REPO)
    with ports.records.hold(run.id, ()) as token:
        ports.records.record_run(run)
        poster = RunCommentService(
            CommentOutboxService(ports.outbox, ports.board, w.fakes.clock), w.fakes.clock, run.id, token,
        )
        bases = BasesService(ports.steps, ports.walker(run) if walker else None, ports.records)
        j = w.ids[STORY_TITLE] if story is None else story
        yield Rig(w, run, j, bases, BaseOnlyLaneService(bases, ports.records, poster))


def run(
    rig: Rig,
    stop: StopSignal,
    finished: dict[str, LaneOutcome],
    *,
    tips: Sequence[str] = (A, D),
    checkpoints: Mapping[str, RunCheckpoint] | None = None,
) -> str:
    story = a_story_plan(rig.j, ["a", "b"], "todo", [])
    plan = SupervisorPlan(
        stories=(story,), levels=(), roots={rig.j: ROOT}, tips={rig.j: J_TIP, "a": A, "b": B}, rows={},
        checkpoints=dict(checkpoints or {}),
    )
    return rig.lane.run(
        story, ROOT, tips, plan=plan, repo_dir=REPO, commands=list(SUITE), allow_no_verification=False, stop=stop,
        finished=finished,
    )


def merges() -> tuple[str, ...]:
    """The tips merged into `BRANCH`, oldest first, read from its merge commits; empty when `BRANCH` does not exist."""
    if not git(REPO, "branch", "--list", BRANCH).strip():
        return ()
    subjects = git(REPO, "log", "--merges", "--reverse", "--format=%s", BRANCH).splitlines()
    return tuple(subject.split("'")[1] for subject in subjects)


def seen(rig: Rig) -> Seen:
    loaded = rig.w.app.ports.runs.records.load_run(rig.run.id)
    assert loaded is not None
    bases = [story for story in loaded.stories if story.card_id == "bases"]
    return Seen(
        WT.is_dir(),
        merges(),
        tuple(launch.phase for launch in rig.w.agent.launches),
        tuple(subtask.card_id for story in bases for subtask in story.subtasks),
        tuple(cwd for argv, cwd, _env in rig.w.fakes.commands.calls if "pytest" in argv),
    )


def queued(w: Wired) -> int:
    """How many comments the store's outbox holds, in any state."""
    with w.app.run_store.connect() as connection:
        return connection.execute("SELECT count(*) FROM board_comments").fetchone()[0]


def parked(rig: Rig) -> RunCheckpoint:
    """A first build of tips `A`, `B` stopped before its resolver ran: its conflict is left in progress in `WT`.
    Answers the checkpoint it parked, and forgets the launches and suite runs it made."""
    stop = StopSignal()
    stop.trigger(OTHER_STORY)
    with pytest.raises(BaseFailed):
        rig.bases.build(
            ROOT, (A, B), repo_dir=REPO, commands=list(SUITE), allow_no_verification=False, story_id=rig.j, stop=stop,
            resume_from=None,
        )
    rig.w.agent.launches.clear()
    rig.w.fakes.commands.calls.clear()
    checkpoint = rig.w.app.ports.runs.records.latest_checkpoint(resolver_card_id(rig.j))
    assert checkpoint is not None
    return checkpoint


def a_file_at_the_worktree() -> None:
    WT.parent.mkdir(parents=True)
    WT.write_text("not a worktree\n", encoding="utf-8")


def done(j: str) -> LaneOutcome:
    return LaneOutcome(kind="done", story=j, level=None, base=ROOT)


def test_a_built_base_answers_the_storys_tip_and_finishes_done_with_its_base():
    stop = StopSignal()
    finished = {OTHER_STORY: OTHERS_OUTCOME}
    with a_rig() as rig:
        tip = run(rig, stop, finished)

        assert tip == J_TIP
        assert tip != ROOT.branch
        assert seen(rig) == CLEAN
        assert finished == {OTHER_STORY: OTHERS_OUTCOME, rig.j: done(rig.j)}
        assert finished[OTHER_STORY] is OTHERS_OUTCOME
        assert (stop.triggered, stop.primary) == (False, None)


def test_a_lane_that_finds_the_stop_fired_builds_nothing():
    stop = StopSignal()
    stop.trigger(OTHER_STORY)
    finished = {OTHER_STORY: OTHERS_OUTCOME}
    with a_rig() as rig:
        with pytest.raises(LaneStopped) as caught:
            run(rig, stop, finished)

        assert caught.value.outcome == LaneOutcome(kind="stopped", story=rig.j, level=None)
        assert (caught.value.outcome.before_phase, caught.value.outcome.base) == (None, None)
        assert (seen(rig), rig.w.posts()) == (NOTHING, {STORY_TITLE: []})
        assert (stop.triggered, stop.primary) == (True, OTHER_STORY)
        assert finished == {OTHER_STORY: OTHERS_OUTCOME}


@pytest.mark.parametrize("given, tips, detail, left", [
    pytest.param({}, (A, GONE), f"cannot build the merged base {BRANCH}: blocker tip {GONE} does not exist in {REPO}",
                 NOTHING, id="a missing tip"),
    pytest.param({"suite": RED}, (A, D), RED_BASE, CLEAN, id="a red suite"),
    pytest.param({"walker": False}, (A, B), NO_RESOLVER, CUT, id="a conflict with no resolver"),
])
def test_a_failed_base_escalates_at_base_and_leaves_the_stop_alone(given, tips, detail, left):
    stop = StopSignal()
    finished = {OTHER_STORY: OTHERS_OUTCOME}
    with a_rig(**given) as rig:
        with pytest.raises(LaneEscalated) as caught:
            run(rig, stop, finished, tips=tips)

        assert caught.value.outcome == LaneOutcome(
            kind="escalated", story=rig.j, level=None, failed_phase="base", detail=detail,
        )
        assert (caught.value.outcome.subtask, caught.value.outcome.warnings) == (None, ())
        cause = caught.value.__cause__
        assert isinstance(cause, BaseFailed)
        assert (cause.detail, cause.stopped) == (detail, False)
        assert (stop.triggered, stop.primary) == (False, None)
        assert finished == {OTHER_STORY: OTHERS_OUTCOME}
        assert seen(rig) == left


def test_a_parked_resolver_stops_the_lane_without_triggering_the_stop():
    stop = StopSignal()
    finished = {OTHER_STORY: OTHERS_OUTCOME}
    with a_rig(plays={"resolve": [Stops(stop, OTHER_STORY)]}) as rig:
        with pytest.raises(LaneStopped) as caught:
            run(rig, stop, finished, tips=(A, B))

        assert caught.value.outcome == LaneOutcome(kind="stopped", story=rig.j, level=None)
        cause = caught.value.__cause__
        assert isinstance(cause, BaseFailed)
        assert cause.stopped is True
        assert (stop.triggered, stop.primary) == (True, OTHER_STORY)
        assert seen(rig) == Seen(True, (B,), ("resolve",), (resolver_card_id(rig.j),), ())
        assert finished == {OTHER_STORY: OTHERS_OUTCOME}


@pytest.mark.parametrize("before, tips, error, detail", [
    pytest.param(a_file_at_the_worktree, (A, D), WorkflowStepError, FAILED_ENSURE, id="a workflow step failure"),
    pytest.param(None, (), ValueError, "ValueError: " + no_tips_message(BRANCH), id="no tips"),
])
def test_any_other_error_escalates_with_its_type_and_message_and_no_phase(before, tips, error, detail):
    stop = StopSignal()
    finished = {OTHER_STORY: OTHERS_OUTCOME}
    with a_rig() as rig:
        if before is not None:
            before()
        with pytest.raises(LaneEscalated) as caught:
            run(rig, stop, finished, tips=tips)

        assert caught.value.outcome == LaneOutcome(kind="escalated", story=rig.j, level=None, detail=detail)
        assert caught.value.outcome.failed_phase is None
        assert type(caught.value.__cause__) is error
        assert detail == f"{error.__name__}: {caught.value.__cause__}"
        assert (stop.triggered, stop.primary) == (True, rig.j)
        assert finished == {OTHER_STORY: OTHERS_OUTCOME}


def test_a_keyboard_interrupt_is_not_swallowed():
    interrupt = KeyboardInterrupt()
    stop = StopSignal()
    finished = {OTHER_STORY: OTHERS_OUTCOME}
    with a_rig(suite=interrupt) as rig:
        with pytest.raises(KeyboardInterrupt) as caught:
            run(rig, stop, finished)

        assert caught.value is interrupt
        assert seen(rig) == CLEAN
        assert (stop.triggered, stop.primary) == (False, None)
        assert finished == {OTHER_STORY: OTHERS_OUTCOME}


@pytest.mark.parametrize("resumed", [
    pytest.param(True, id="the storys checkpoint"),
    pytest.param(False, id="only another cards checkpoint"),
])
def test_the_plans_resolver_checkpoint_of_the_story_resumes_its_base(resumed):
    stop = StopSignal()
    finished: dict[str, LaneOutcome] = {}
    with a_rig() as rig:
        checkpoints: dict[str, RunCheckpoint] = {"base-other": OTHER_CHECKPOINT}
        if resumed:
            checkpoints[resolver_card_id(rig.j)] = parked(rig)

        tip = run(rig, stop, finished, tips=(A, B), checkpoints=checkpoints)

        assert seen(rig) == resolved(rig.j)
        assert (tip, finished) == (J_TIP, {rig.j: done(rig.j)})


def test_a_conflicting_tip_is_resolved_through_the_walker_the_bases_were_built_with():
    stop = StopSignal()
    finished: dict[str, LaneOutcome] = {}
    with a_rig() as rig:
        tip = run(rig, stop, finished, tips=(A, B))

        assert seen(rig) == resolved(rig.j)
        assert (tip, finished) == (J_TIP, {rig.j: done(rig.j)})
        assert (stop.triggered, stop.primary) == (False, None)


def test_a_failed_base_posts_a_base_failed_comment_on_the_story():
    with a_rig(suite=RED) as rig:
        with pytest.raises(LaneEscalated) as caught:
            run(rig, StopSignal(), {})

        comment = compose_base_failed(run_id=rig.run.id, story_id=rig.j, base_branch=BRANCH, detail=RED_BASE)
        authors = [found.author for found in rig.w.app.ports.runs.board.comment_list(rig.j, repo_dir=REPO)]
        assert (rig.w.posts(), authors, caught.value.outcome.warnings) == (
            {STORY_TITLE: [comment.body]}, ["unlit"], (),
        )


def test_a_refused_base_failed_comment_is_a_warning_on_the_outcome():
    with a_rig(suite=RED, story=MISSING) as rig:
        with pytest.raises(LaneEscalated) as caught:
            run(rig, StopSignal(), {})

        assert (caught.value.outcome.warnings, rig.w.posts()) == (
            (f"board comment {rig.run.id}/{MISSING}/base-failed on card {MISSING} not posted (attempt 1 of 3), will"
             f" retry: no entity with id {MISSING}",),
            {STORY_TITLE: []},
        )


def test_a_stopped_resolver_posts_no_comment():
    stop = StopSignal()
    with a_rig(plays={"resolve": [Stops(stop, OTHER_STORY)]}) as rig:
        with pytest.raises(LaneStopped):
            run(rig, stop, {}, tips=(A, B))

        assert (rig.w.posts(), queued(rig.w)) == ({STORY_TITLE: []}, 0)
