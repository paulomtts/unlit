import contextlib
import json
import sqlite3
from collections.abc import Callable, Iterator, Mapping, Sequence
from dataclasses import dataclass, field, replace
from datetime import UTC, datetime
from functools import partial
from pathlib import Path
from typing import Any

import pytest
from typer.testing import CliRunner

from tests.fakes.edges import fresh_sandbox
from tests.fakes.fake_clock import FakeClock
from tests.fakes.fake_outbox_records import FakeOutboxRecords
from tests.fakes.fake_run_records import FakeRunRecords
from tests.fakes.fake_runs_board import FakeRunsBoard
from tests.fakes.fake_subtask_driver import FakeSubtaskDriver
from tests.fakes.fake_subtask_walker import FakeSubtaskWalker
from tests.fakes.fake_workflow_steps import FakeWorkflowSteps
from tests.fakes.scripted_agent import Answers, Play, ScriptedAgent
from tests.modules.runs.application.wired import SPREAD_UUIDS, TASK_PHASES, CardSeed, Wired, git, wired
from tests.modules.runs.builders import a_story_plan, a_subtask_plan
from unlit.kernel.stop import StopSignal
from unlit.kernel.time import Clock
from unlit.modules.runs.application.logic.comments import compose_base_failed, compose_done, compose_escalated
from unlit.modules.runs.application.logic.supervisor_plan import supervisor_plan
from unlit.modules.runs.application.services.base_only_lane_service import BaseOnlyLaneService
from unlit.modules.runs.application.services.bases_service import BasesService
from unlit.modules.runs.application.services.comment_outbox_service import CommentOutboxService
from unlit.modules.runs.application.services.lane_service import LaneService
from unlit.modules.runs.application.services.run_comment_service import RunCommentService
from unlit.modules.runs.application.services.story_recorder_service import StoryRecorderService
from unlit.modules.runs.domain.comment import Comment
from unlit.modules.runs.domain.errors import (
    BaseFailed,
    BoardError,
    BoardLockError,
    RecordsRefusedError,
    WorkflowStepError,
)
from unlit.modules.runs.domain.lane import LaneEscalated, LaneOutcome, LaneStopped
from unlit.modules.runs.domain.models import StoryRun, SubtaskRun
from unlit.modules.runs.domain.resume import RunCheckpoint
from unlit.modules.runs.domain.stack import RootPlan
from unlit.modules.runs.domain.steps import SubtaskDrive, SuiteVerdict, TipMerge, WalkEnd
from unlit.modules.runs.domain.supervisor_plan import PlannedStory, SupervisorPlan

REPO = Path("/w/repo")
SUITE = ("uv run pytest",)
TASK_DIGEST = "task-digest-1"
S, J, J0, DONE_STORY, CLOSED_MERGED, OTHER_STORY = "S", "J", "J0", "D", "C", "K"
A, B = "m7/a", "m7/b"
BRANCH, BRANCH0 = "m7/base-j", "m7/base-j0"
WT = Path("/w/repo/.claude/worktrees/m7/base-j")
WT0 = Path("/w/repo/.claude/worktrees/m7/base-j0")
TIP_ROOT = RootPlan(kind="tip", branch=A, blockers=("a",))
ROOT = RootPlan(kind="merged", branch=BRANCH, blockers=("b", "a"))
ROOT0 = RootPlan(kind="merged", branch=BRANCH0, blockers=("a", "b"))
CLOSED_ROOT = RootPlan(kind="merged", branch="m7/base-c", blockers=("a", "b"))
STORY_S = a_story_plan(S, ["a"], "todo", [a_subtask_plan("s1"), a_subtask_plan("s2")])
STORY_J = a_story_plan(J, ["b", "a"], "todo", [a_subtask_plan("j1")])
STORY_J0 = a_story_plan(J0, ["a", "b"], "todo", [])
STORY_D = a_story_plan(DONE_STORY, ["a"], "done", [a_subtask_plan("d1", "done")])
STORY_C = a_story_plan(CLOSED_MERGED, ["a", "b"], "done", [])
S_TIP, J_TIP, J0_TIP, D_TIP, C_TIP = "m7/s2", "m7/j1", "m7/j0-tip", "m7/d1", "m7/c-tip"
S_ROW = StoryRun(card_id=S, title="story S", level=0, status="pending")
S1_ROW = SubtaskRun(card_id="s1", branch="m7/s1", base_branch=A, status="pending")
S2_ROW = SubtaskRun(card_id="s2", branch="m7/s2", base_branch="m7/s1", status="pending")
J_ROW = StoryRun(card_id=J, title="story J", level=1, status="pending")
J1_ROW = SubtaskRun(card_id="j1", branch="m7/j1", base_branch=BRANCH, status="pending")
PLANNED_S = PlannedStory(story=STORY_S, level=0, bases={"s1": A, "s2": "m7/s1"}, tip=S_TIP)
PLANNED_J = PlannedStory(story=STORY_J, level=1, bases={"j1": BRANCH}, tip=J_TIP)
CARDS = {S: ("s1", "s2"), J: ("j1",), J0: ()}
OTHERS_OUTCOME = LaneOutcome(kind="done", story=OTHER_STORY, level=0)
PLAN_CHECKPOINT = "checkpoint 9 of s1"
CLEAN = TipMerge(conflict=False, files=(), already_merged=False)
CONFLICT = TipMerge(conflict=True, files=("src/app.py",), already_merged=False)
DONE = WalkEnd("done")
PARKED = WalkEnd("stopped", None, "stopped before verify")
RED = "verification failed: uv run pytest — exit 1 — 1 failed"
RESOLVER_CHECKPOINT = "checkpoint 7 of base-J"
OTHER_RESOLVER_CHECKPOINT = "checkpoint 3 of base-K"
RESUMED = "the tip it was resolving"
BASES = StoryRun(card_id="bases", title="Merged bases", level=0, status="started")
RESOLVER = SubtaskRun(card_id="base-J", branch=BRANCH, base_branch=B, status="started", worktree_path=WT)
CUT = [("ref_exists", REPO, B), ("ref_exists", REPO, A), ("ensure_worktree", BRANCH, B, WT, REPO)]
MERGE_A = ("merge_tip", REPO, WT, BRANCH, B, A)
VERIFY = ("verify_suite", WT, SUITE, False)
HEAD = ("resolve_ref", WT, "MERGE_HEAD")
CUT0 = [("ref_exists", REPO, A), ("ref_exists", REPO, B), ("ensure_worktree", BRANCH0, A, WT0, REPO)]
MERGE0 = ("merge_tip", REPO, WT0, BRANCH0, A, B)
VERIFY0 = ("verify_suite", WT0, SUITE, False)
NOW = datetime(2026, 9, 30, 8, 0, 30, tzinfo=UTC)
RUN_ID = "20260930T080030Z-0000000a"
TOKEN = "lease-token"
SECOND_TOKEN = "lease-token-2"
LOCK_BUSY = BoardLockError("the board lock is busy", kind="LockTimeoutError")
POSTED = ["enqueue_comment", "pending_comments", "mark_comment_posted"]


def a_plan(*pending: PlannedStory, checkpoints: Mapping[str, object] | None = None, resuming: bool = False) -> SupervisorPlan:
    return SupervisorPlan(
        stories=(STORY_S, STORY_J, STORY_J0, STORY_D, STORY_C),
        levels=tuple((each,) for each in pending),
        roots={S: TIP_ROOT, J: ROOT, J0: ROOT0, DONE_STORY: TIP_ROOT, CLOSED_MERGED: CLOSED_ROOT},
        tips={"a": A, "b": B, S: S_TIP, J: J_TIP, J0: J0_TIP, DONE_STORY: D_TIP, CLOSED_MERGED: C_TIP},
        rows={S: (S_ROW, {"s1": S1_ROW, "s2": S2_ROW}), J: (J_ROW, {"j1": J1_ROW})},
        checkpoints=dict(checkpoints or {}),
        resuming=resuming,
    )


@dataclass
class LaneRig:
    journal: list[tuple]
    records: FakeRunRecords
    board: FakeRunsBoard
    bases: BasesService
    driver: FakeSubtaskDriver
    outbox: FakeOutboxRecords
    comments: CommentOutboxService
    lane: LaneService = field(init=False)

    def __post_init__(self) -> None:
        self.lane = self.relaunched(TOKEN)

    def relaunched(self, token: str) -> LaneService:
        poster = RunCommentService(self.comments, FakeClock(NOW), RUN_ID, token)
        return LaneService(
            self.records, self.board, self.bases, BaseOnlyLaneService(self.bases, self.records, poster), self.driver,
            StoryRecorderService, poster,
        )

    def posts(self) -> list[tuple]:
        return [write for write in self.board.board.writes if write[0] == "comment_add"]

    def timeline(self) -> list[str]:
        names = [entry[0] for entry in self.journal]
        for offset, (name, _key, witnessed) in enumerate(self.outbox.calls):
            names.insert(int(witnessed) + offset, name)
        return names


def a_lane_rig(
    *,
    drives: Mapping[str, SubtaskDrive | BaseException] | None = None,
    open_checkpoints: Mapping[tuple[str, str], RunCheckpoint | Exception] | None = None,
    refs: Mapping[str, bool] | None = None,
    resolved: Mapping[str, str | None] | None = None,
    ensured: BaseException | None = None,
    merges: Mapping[str, TipMerge] | None = None,
    verdict: SuiteVerdict = SuiteVerdict("verified"),
    ends: Sequence[WalkEnd | Exception] = (),
) -> LaneRig:
    journal: list[tuple] = []
    records = FakeRunRecords(journal, open_checkpoints=open_checkpoints, caller_holds=True)
    board = FakeRunsBoard(journal=journal)
    for story_id, subtask_ids in CARDS.items():
        board.board.add_card(f"story {story_id}", card_id=story_id)
        for subtask_id in subtask_ids:
            board.board.add_card(f"subtask {subtask_id}", card_id=subtask_id, parent_id=story_id)
    steps = FakeWorkflowSteps(
        refs={A: True, B: True} if refs is None else refs, resolved=resolved, ensured=ensured,
        merges={A: CLEAN, B: CLEAN} if merges is None else merges, verdict=verdict, journal=journal,
    )
    bases = BasesService(steps, FakeSubtaskWalker(ends, journal), records)
    driver = FakeSubtaskDriver(drives, journal)
    outbox = FakeOutboxRecords(witness=lambda: len(journal), records=records)
    comments = CommentOutboxService(outbox, board, FakeClock(NOW))
    return LaneRig(journal, records, board, bases, driver, outbox, comments)


def a_lane(**given) -> tuple[LaneService, list[tuple]]:
    rig = a_lane_rig(**given)
    return rig.lane, rig.journal


def run(lane: LaneService, story, plan: SupervisorPlan, stop: StopSignal, finished: dict[str, LaneOutcome]) -> str:
    return lane.run(
        story, plan=plan, repo_dir=REPO, commands=list(SUITE), allow_no_verification=False, task_digest=TASK_DIGEST,
        stop=stop, finished=finished,
    )


def story_written(row: StoryRun, status: str) -> tuple:
    return ("record_story", row.model_copy(update={"status": status}))


def subtask_written(story_id: str, row: SubtaskRun, status: str) -> tuple:
    return ("record_subtask", story_id, row.model_copy(update={"status": status}))


def started(story_row: StoryRun, row: SubtaskRun, stop: StopSignal, *, first: bool, resume_from: object = None) -> list[tuple]:
    story_id = story_row.card_id
    story = [story_written(story_row, "started")] if first else []
    drive = ("drive", row.card_id, story_id, row.model_copy(update={"status": "started"}), REPO, SUITE, False, stop, resume_from)
    return [("show", row.card_id, REPO), ("show", story_id, REPO), subtask_written(story_id, row, "started"), *story, drive]


def clean(story_row: StoryRun, row: SubtaskRun, stop: StopSignal, *, first: bool, resume_from: object = None) -> list[tuple]:
    return [*started(story_row, row, stop, first=first, resume_from=resume_from), subtask_written(story_row.card_id, row, "done")]


def walk(tip: str, files: Sequence[str], stop: StopSignal, resume_from: object | None = None) -> tuple:
    context = {
        "merge_tip": tip, "conflict_files": list(files), "suite_cmds": list(SUITE), "allow_no_verification": False,
        "caller_provided": False, "provided_verification": None,
    }
    return ("walk_integrate", "bases", RESOLVER, REPO, SUITE, context, stop, resume_from)


def post(comment: Comment) -> tuple:
    return ("comment_add", comment.card_id, comment.body, "unlit")


def done_on(card_id: str, branch: str, resumed_at: str | None = None) -> Comment:
    return compose_done(run_id=RUN_ID, card_id=card_id, results={}, branch=branch, resumed_at=resumed_at)


def escalated_on(
    card_id: str, token: str = TOKEN, *, phase: str = "review", detail: str = "gave up", reason: str | None = None,
) -> Comment:
    return compose_escalated(run_id=RUN_ID, card_id=card_id, token=token, failed_phase=phase, detail=detail, reason=reason)


def refused(key: str, card_id: str) -> str:
    return f"board comment {key} on card {card_id} not posted (attempt 1 of 3), will retry: the board lock is busy"


def ended(lane: LaneService, story, plan: SupervisorPlan) -> LaneOutcome:
    finished: dict[str, LaneOutcome] = {}
    try:
        run(lane, story, plan, StopSignal(), finished)
    except (LaneEscalated, LaneStopped) as raised:
        return raised.outcome
    return finished[story.id]


VERIFIED = ("true",)
BLOCKED = Answers({"unresolved_blockers": ["b1"]})
"""The review that leaves a blocker, so its subtask's walk escalates."""
BLOCKED_DETAIL = (
    "phase 'review' gate 'review_blockers_gate' failed: blocked=review, detail=review left 1 unresolved blocker(s): b1"
)
STARTED = [("s1", "started"), (S, "started")]
"""What the lane writes as it starts its first subtask."""
Call = Callable[[], object]
Arrange = Callable[[Wired], object]


class CallingAgent(ScriptedAgent):
    """A scripted agent that calls `calls[n]`, when there is one, before it plays the launch that `n` others precede;
    what the call raises ends that launch, which is then not in `launches`. The launch that `dying` others precede exits
    1 once played."""

    def __init__(
        self,
        plays: Mapping[str, Sequence[Play]] | None = None,
        calls: Mapping[int, Call] | None = None,
        dying: int | None = None,
    ) -> None:
        super().__init__(plays)
        self.calls = dict(calls or {})
        self.dying = dying

    def play(self, argv: list[str], cwd: Path, stdout_path: Path) -> Any:
        launch = len(self.launches)
        self.calls.get(launch, lambda: None)()
        played = super().play(argv, cwd, stdout_path)
        return replace(played, exit_code=1) if launch == self.dying else played


class StoppingClock(FakeClock):
    """A clock at `NOW` that triggers `stop` for the story `OTHER_STORY` whenever it is read."""

    def __init__(self, stop: StopSignal) -> None:
        super().__init__(NOW)
        self.stop = stop

    def now(self) -> datetime:
        self.stop.trigger(OTHER_STORY)
        return super().now()


@dataclass(frozen=True)
class HeldLane:
    """The lane of the story `S` of one recorded run, not started."""

    w: Wired
    service: LaneService
    plan: SupervisorPlan
    digest: str
    run_id: str

    def run(self, stop: StopSignal, finished: dict[str, LaneOutcome]) -> str:
        [story] = self.plan.stories
        return self.service.run(
            story, plan=self.plan, repo_dir=self.w.repository, commands=list(VERIFIED), allow_no_verification=False,
            task_digest=self.digest, stop=stop, finished=finished,
        )

    def written(self) -> list[tuple[str, str]]:
        """The title and the status of each story and subtask row the store took for this run after its plan, in the
        order of its events."""
        with self.w.app.run_store.connect() as connection:
            rows = connection.execute(
                "SELECT payload FROM events WHERE run_id = ? AND kind IN ('story_upsert', 'subtask_upsert')"
                " ORDER BY seq", (self.run_id,),
            ).fetchall()
        titles = {card: title for title, card in self.w.ids.items()}
        payloads = [json.loads(row["payload"]) for row in rows]
        return [(titles[each["card_id"]], each["status"]) for each in payloads if each["status"] != "pending"]

    def stored(self) -> dict[str, str]:
        """The title of the story and of each subtask with its status as the store holds it now."""
        titles = {card: title for title, card in self.w.ids.items()}
        run = self.w.run(self.run_id)
        assert run is not None
        return {titles[row.card_id]: row.status for story in run.stories for row in (story, *story.subtasks)}


def a_board() -> Wired:
    """The program at `NOW` with the story `S` of the milestone `M` on its board, its subtask `s2` blocked by `s1`."""
    w = wired(
        cards=[CardSeed("M"), CardSeed(S, parent="M"), CardSeed("s1", parent=S), CardSeed("s2", parent=S, blocked_by=["s1"])],
        now=NOW, uuids=SPREAD_UUIDS,
    )
    w.app.ports.runs.records.locate(w.repository)
    return w


def playing(
    w: Wired,
    plays: Mapping[str, Sequence[Play]] | None = None,
    calls: Mapping[int, Call] | None = None,
    dying: int | None = None,
) -> CallingAgent:
    """The agent `w` launches from now on."""
    agent = CallingAgent(plays, calls, dying)
    w.fakes.launcher.agent = agent
    return agent


def launch_at(subtask: str, phase: str) -> int:
    """How many launches precede the first one of `phase` of `subtask` in a lane whose every launch passes."""
    return ("s1", "s2").index(subtask) * len(TASK_PHASES) + TASK_PHASES.index(phase)


@contextlib.contextmanager
def held_lane(w: Wired, clock: Clock | None = None) -> Iterator[HeldLane]:
    """The lane of a fresh run of `M`, as the engine builds it: the run is held and its plan recorded in the real store.
    Its comments are queued at the time of `clock`, the program's clock when none is given."""
    pre = w.milestone_preflights().preflight(
        w.ids["M"], root=w.repository, base_branch="main", branch_prefix="m7", max_concurrent=3, commands=VERIFIED,
    )
    ports = w.app.ports.runs
    with w.engine().recorded(pre) as held:
        poster = RunCommentService(
            CommentOutboxService(ports.outbox, ports.board, w.fakes.clock), w.fakes.clock if clock is None else clock,
            pre.run_id, held.token,
        )
        plan = supervisor_plan(pre.plan.stories, pre.levels, held.rows, branch_prefix="m7", base_branch="main")
        w.fakes.commands.directories.update(str(row.worktree_path) for row in subtasks_of(w, plan).values())
        digest = ports.steps.workflow_digests(None, None)["task"]
        yield HeldLane(w, w.lanes(pre.run_record, poster), plan, digest, pre.run_id)


def subtasks_of(w: Wired, plan: SupervisorPlan) -> dict[str, SubtaskRun]:
    """The planned row of each subtask of `S` by its title."""
    _, rows = plan.rows[w.ids[S]]
    return {title: rows[w.ids[title]] for title in ("s1", "s2")}


def launched(w: Wired, agent: ScriptedAgent) -> list[tuple[str, str]]:
    """The subtask's title and the phase of each launch `agent` played, in order."""
    titles = {card: title for title, card in w.ids.items()}
    return [(titles[launch.brief.parent.parent.name], launch.phase) for launch in agent.launches]


def phases(subtask: str, names: Sequence[str] = TASK_PHASES) -> list[tuple[str, str]]:
    return [(subtask, phase) for phase in names]


def walked(subtask: str, status: str) -> list[tuple[str, str]]:
    """What the store takes when the walk of `subtask` ends `status`: the walk's row, then the lane's."""
    return [(subtask, status), (subtask, status)]


def outcome(w: Wired, kind: str, subtask: str | None = None, completed: Sequence[str] = (), **fields: object) -> LaneOutcome:
    """The outcome of `S`, its subtasks given by title."""
    return LaneOutcome(
        kind=kind, story=w.ids[S], level=0, subtask=None if subtask is None else w.ids[subtask],
        completed=tuple(w.ids[title] for title in completed), **fields,
    )


def test_a_clean_lane_drives_each_subtask_in_order_and_answers_its_tip():
    w = a_board()
    agent = playing(w)
    stop = StopSignal()
    finished = {OTHER_STORY: OTHERS_OUTCOME}

    with held_lane(w) as lane:
        tip = lane.run(stop, finished)

    rows = subtasks_of(w, lane.plan)
    assert tip == rows["s2"].branch
    assert lane.written() == [
        *STARTED, *walked("s1", "done"), ("s2", "started"), *walked("s2", "done"), (S, "done"),
    ]
    assert launched(w, agent) == [*phases("s1"), *phases("s2")]
    assert [(argv, cwd) for argv, cwd, _ in w.fakes.commands.calls] == [
        (["true"], str(rows["s1"].worktree_path)), (["true"], str(rows["s2"].worktree_path)),
    ]
    assert git(w.repository, "merge-base", rows["s1"].branch, tip) == git(w.repository, "rev-parse", rows["s1"].branch)
    assert finished == {OTHER_STORY: OTHERS_OUTCOME, w.ids[S]: outcome(w, "done", completed=["s1", "s2"])}
    assert finished[OTHER_STORY] is OTHERS_OUTCOME
    assert (stop.triggered, stop.primary) == (False, None)


def misreported(w: Wired, plan: SupervisorPlan, subtask: str, reported: str) -> str:
    """The warning of the review of `subtask` that answered the plan hash `reported`."""
    branch = subtasks_of(w, plan)[subtask].branch
    recorded = git(w.repository, "log", "-1", "--format=%(trailers:key=Plan-Hash,valueonly)", branch).strip()
    return (
        f"phase 'review' gate 'plan_hash_gate_adapter' warned: review reported plan_hash {reported}, but docs_commit"
        f" recorded {recorded}; the recorded value is authoritative and the report is ignored (the plan file may have"
        " changed after its trailers were written)."
    )


def warned_lane(last_review: Mapping[str, object]) -> tuple[Wired, LaneOutcome, list[str]]:
    """The program and the outcome of a lane in a new sandbox whose `s1` review misreports its plan hash, whose first
    agent of `s2` dies once and whose `s2` review misreports its plan hash and answers `last_review`; and the three
    warnings of these, in order."""
    fresh_sandbox()
    w = a_board()
    reviews = [Answers({"plan_hash": "fffffff1"}), Answers({"plan_hash": "fffffff2", **last_review})]
    playing(w, {"review": reviews}, dying=launch_at("s2", "explore"))
    finished: dict[str, LaneOutcome] = {}
    with held_lane(w) as lane:
        try:
            lane.run(StopSignal(), finished)
        except LaneEscalated as escalated:
            finished[w.ids[S]] = escalated.outcome
    return w, finished[w.ids[S]], [
        misreported(w, lane.plan, "s1", "fffffff1"),
        "phase 'explore': attempt 1 ended harness_error (the harness exited 1); dispatching once more",
        misreported(w, lane.plan, "s2", "fffffff2"),
    ]


def test_the_warnings_of_every_drive_ride_on_the_outcome_in_order():
    w, done, warnings = warned_lane({})
    assert done == outcome(w, "done", completed=["s1", "s2"], warnings=tuple(warnings))

    w, escalated, until_the_blocker = warned_lane({"unresolved_blockers": ["b1"]})
    assert escalated == outcome(
        w, "escalated", "s2", completed=["s1"], failed_phase="review", detail=BLOCKED_DETAIL,
        warnings=tuple(until_the_blocker[:2]),
    )


def test_an_escalated_drive_triggers_the_stop_and_escalates_at_its_phase():
    w = a_board()
    agent = playing(w, {"review": [BLOCKED]})
    stop = StopSignal()
    finished = {OTHER_STORY: OTHERS_OUTCOME}

    with held_lane(w) as lane, pytest.raises(LaneEscalated) as caught:
        lane.run(stop, finished)

    assert caught.value.outcome == outcome(w, "escalated", "s1", failed_phase="review", detail=BLOCKED_DETAIL)
    assert lane.written() == [*STARTED, *walked("s1", "escalated"), (S, "escalated")]
    assert lane.stored() == {S: "escalated", "s1": "escalated", "s2": "pending"}
    assert launched(w, agent) == phases("s1")
    assert (stop.triggered, stop.primary) == (True, w.ids[S])
    assert finished == {OTHER_STORY: OTHERS_OUTCOME}


def test_a_stopped_drive_parks_the_lane_without_triggering_the_stop():
    w = a_board()
    stop = StopSignal()
    agent = playing(w, calls={launch_at("s1", "review"): partial(stop.request, "pause")})
    finished = {OTHER_STORY: OTHERS_OUTCOME}

    with held_lane(w) as lane, pytest.raises(LaneStopped) as caught:
        lane.run(stop, finished)

    assert caught.value.outcome == outcome(w, "stopped", "s1", before_phase="verify")
    assert lane.written() == [*STARTED, *walked("s1", "stopped"), (S, "stopped")]
    assert lane.stored() == {S: "stopped", "s1": "stopped", "s2": "pending"}
    assert launched(w, agent) == phases("s1")
    assert (stop.requested, stop.primary) == ("pause", None)
    assert finished == {OTHER_STORY: OTHERS_OUTCOME}


def test_a_lane_between_subtasks_sees_the_stop_and_never_drives_the_next():
    w = a_board()
    agent = playing(w)
    stop = StopSignal()
    finished = {OTHER_STORY: OTHERS_OUTCOME}

    with held_lane(w, clock=StoppingClock(stop)) as lane, pytest.raises(LaneStopped) as caught:
        lane.run(stop, finished)

    assert caught.value.outcome == outcome(w, "stopped", "s2", completed=["s1"])
    assert caught.value.outcome.before_phase is None
    assert lane.written() == [*STARTED, *walked("s1", "done"), (S, "stopped")]
    assert lane.stored() == {S: "stopped", "s1": "done", "s2": "pending"}
    assert launched(w, agent) == phases("s1")
    assert (stop.triggered, stop.primary) == (True, OTHER_STORY)
    assert finished == {OTHER_STORY: OTHERS_OUTCOME}


def unlit(w: Wired, *args: str) -> None:
    """Run the command line of `w` in its repository, as a person does beside the run."""
    with contextlib.chdir(w.repository):
        result = CliRunner().invoke(w.app.cli, list(args), obj=w.app)
    assert result.exit_code == 0, result.output


def without_the_subtask(w: Wired) -> None:
    """The card `s1` deleted from the board."""
    unlit(w, "delete", w.ids["s1"])


def without_the_story(w: Wired) -> None:
    """The card `s1` moved out of its story, and the story deleted from the board."""
    unlit(w, "update", w.ids["s1"], "--parent", w.ids["M"])
    unlit(w, "delete", w.ids[S], "--cascade")


def without_checkpoints(w: Wired) -> None:
    """The store's checkpoints table replaced by one with none of its columns, which no read or write can use."""
    with w.app.run_store.connect() as connection:
        connection.execute("ALTER TABLE checkpoints RENAME TO lost_checkpoints")
        connection.execute("CREATE TABLE checkpoints (unusable TEXT)")
        connection.commit()


def losing_checkpoints_at(subtask: str) -> Arrange:
    """The store's checkpoints unusable once the first agent of `subtask` runs, so its walk cannot save its next turn."""
    return lambda w: playing(w, calls={launch_at(subtask, "explore"): partial(without_checkpoints, w)})


def test_a_lane_that_finds_the_stop_fired_drives_nothing():
    w = a_board()
    agent = playing(w)
    stop = StopSignal()
    stop.trigger(OTHER_STORY)
    finished = {OTHER_STORY: OTHERS_OUTCOME}

    with held_lane(w) as lane:
        without_the_subtask(w)
        with pytest.raises(LaneStopped) as caught:
            lane.run(stop, finished)

    assert caught.value.outcome == outcome(w, "stopped", "s1")
    assert lane.written() == [(S, "stopped")]
    assert launched(w, agent) == []
    assert (stop.triggered, stop.primary) == (True, OTHER_STORY)
    assert finished == {OTHER_STORY: OTHERS_OUTCOME}


UNSAVED = "no such column: seq"
UNREAD = "lacks columns this unlit needs: checkpoints.agent"
NO_CARD = "no card, issue, or document with id"


@pytest.mark.parametrize("arrange, error, message, before, subtask, completed", [
    pytest.param(losing_checkpoints_at("s1"), sqlite3.OperationalError, UNSAVED, STARTED, "s1", (),
                 id="the driver raises"),
    pytest.param(without_the_subtask, BoardError, f"{NO_CARD} {{s1}}", [], "s1", (), id="the subtasks board read fails"),
    pytest.param(without_the_story, BoardError, f"{NO_CARD} {{S}}", [], "s1", (), id="the storys board read fails"),
    pytest.param(without_checkpoints, RecordsRefusedError, UNREAD, STARTED, "s1", (), id="the checkpoint read fails"),
    pytest.param(losing_checkpoints_at("s2"), sqlite3.OperationalError, UNSAVED,
                 [*STARTED, *walked("s1", "done"), ("s2", "started")], "s2", ("s1",), id="the second subtasks driver raises"),
])
def test_any_error_inside_a_subtask_escalates_that_subtask_with_its_type_and_message(
    arrange, error, message, before, subtask, completed,
):
    w = a_board()
    stop = StopSignal()
    finished = {OTHER_STORY: OTHERS_OUTCOME}

    with held_lane(w) as lane:
        arrange(w)
        with pytest.raises(LaneEscalated) as caught:
            lane.run(stop, finished)

    cause = caught.value.__cause__
    assert type(cause) is error
    assert message.format_map(w.ids) in str(cause)
    assert caught.value.outcome == outcome(w, "escalated", subtask, completed, detail=f"{error.__name__}: {cause}")
    assert caught.value.outcome.failed_phase is None
    assert lane.written() == [*before, (subtask, "escalated"), (S, "escalated")]
    assert (stop.triggered, stop.primary) == (True, w.ids[S])
    assert finished == {OTHER_STORY: OTHERS_OUTCOME}


def raising(error: BaseException) -> Call:
    def call() -> None:
        raise error

    return call


def test_a_keyboard_interrupt_from_the_driver_is_not_swallowed():
    interrupt = KeyboardInterrupt()
    w = a_board()
    playing(w, calls={launch_at("s1", "explore"): raising(interrupt)})
    stop = StopSignal()
    finished = {OTHER_STORY: OTHERS_OUTCOME}

    with held_lane(w) as lane, pytest.raises(KeyboardInterrupt) as caught:
        lane.run(stop, finished)

    assert caught.value is interrupt
    assert lane.written() == STARTED
    assert w.posts()["s1"] == []
    assert (stop.triggered, stop.primary) == (False, None)
    assert finished == {OTHER_STORY: OTHERS_OUTCOME}


def killed_at_implement(w: Wired) -> None:
    """A first run of `M` whose process died while the agent implementing `s1` ran, a second ago: the newest checkpoint
    of `s1` is its `implement` turn."""
    playing(w, calls={launch_at("s1", "implement"): raising(KeyboardInterrupt())})
    with held_lane(w) as lane, pytest.raises(KeyboardInterrupt):
        lane.run(StopSignal(), {})
    w.fakes.clock.advance(1)


AFRESH = ("explore", "implement", "review")
"""The agents of a walk from the first phase of a branch whose spec and plan are committed."""
NO_TURN = "reason = 'parked', agent = json_set(agent, '$.current_turn', NULL, '$.queue', json('[]'))"


@pytest.mark.parametrize("change, agents, resumed_at", [
    pytest.param(None, ("implement", "review"), "implement", id="a turn under the task digest"),
    pytest.param("UPDATE checkpoints SET digest = 'task-digest-0'", AFRESH, None, id="another digest"),
    pytest.param(f"UPDATE checkpoints SET {NO_TURN}", AFRESH, None, id="no turn left"),
    pytest.param("UPDATE checkpoints SET workflow = 'integrate'", AFRESH, None, id="only an integrate checkpoint"),
    pytest.param("DELETE FROM checkpoints", AFRESH, None, id="none"),
])
def test_a_relaunch_continues_a_matching_open_checkpoint_and_starts_the_rest_fresh(change, agents, resumed_at):
    w = a_board()
    killed_at_implement(w)
    if change is not None:
        with w.app.run_store.connect() as connection:
            assert connection.execute(change).rowcount > 0
            connection.commit()
    agent = playing(w)
    finished: dict[str, LaneOutcome] = {}

    with held_lane(w) as held:
        lane = replace(held, plan=replace(held.plan, checkpoints={w.ids["s1"]: PLAN_CHECKPOINT}))
        tip = lane.run(StopSignal(), finished)

    [comment] = w.posts()["s1"]
    assert launched(w, agent) == [*phases("s1", agents), *phases("s2")]
    assert [line for line in comment.splitlines() if "resumed" in line] == (
        [] if resumed_at is None else [f"(resumed at {resumed_at})"]
    )
    assert lane.written() == [
        *STARTED, *walked("s1", "done"), ("s2", "started"), *walked("s2", "done"), (S, "done"),
    ]
    assert (tip, finished) == (
        subtasks_of(w, lane.plan)["s2"].branch, {w.ids[S]: outcome(w, "done", completed=["s1", "s2"])},
    )


def test_a_resume_hands_on_the_plans_checkpoint_and_never_reads_the_open_one():
    unread = RuntimeError("the open checkpoints are never read on a resume")
    lane, journal = a_lane(open_checkpoints={("s1", "task"): unread, ("s2", "task"): unread})
    stop = StopSignal()
    finished: dict[str, LaneOutcome] = {}

    tip = run(lane, STORY_S, a_plan(PLANNED_S, checkpoints={"s1": PLAN_CHECKPOINT}, resuming=True), stop, finished)

    assert journal == [
        *clean(S_ROW, S1_ROW, stop, first=True, resume_from=PLAN_CHECKPOINT), *clean(S_ROW, S2_ROW, stop, first=False),
        story_written(S_ROW, "done"),
    ]
    assert (tip, finished) == (S_TIP, {S: LaneOutcome(kind="done", story=S, level=0, completed=("s1", "s2"))})
    assert (stop.triggered, stop.primary) == (False, None)


@pytest.mark.parametrize("story, broken", [
    pytest.param(STORY_S, lambda plan: plan.roots.pop(S), id="a story missing from the roots"),
    pytest.param(STORY_J, lambda plan: plan.tips.pop("a"), id="a blocker missing from the tips"),
    pytest.param(STORY_S, lambda plan: plan.rows.pop(S), id="a story missing from the rows"),
])
def test_a_plan_missing_the_storys_entry_raises_key_error_before_anything_is_written(story, broken):
    lane, journal = a_lane()
    stop = StopSignal()
    finished = {OTHER_STORY: OTHERS_OUTCOME}
    plan = a_plan(PLANNED_S, PLANNED_J)
    broken(plan)

    with pytest.raises(KeyError):
        run(lane, story, plan, stop, finished)

    assert journal == []
    assert (stop.triggered, stop.primary) == (False, None)
    assert finished == {OTHER_STORY: OTHERS_OUTCOME}


@pytest.mark.parametrize("story, tip", [
    pytest.param(STORY_D, D_TIP, id="a done story on a tip root"),
    pytest.param(STORY_C, C_TIP, id="a closed subtask-less story on a merged root"),
])
def test_a_story_with_nothing_left_answers_its_tip_and_does_nothing(story, tip):
    lane, journal = a_lane()
    stop = StopSignal()
    finished = {OTHER_STORY: OTHERS_OUTCOME}

    answer = run(lane, story, a_plan(PLANNED_S), stop, finished)

    assert (answer, journal) == (tip, [])
    assert (stop.triggered, stop.primary) == (False, None)
    assert finished == {OTHER_STORY: OTHERS_OUTCOME}


@pytest.mark.parametrize("checkpoints, resumed", [
    pytest.param({}, False, id="no resolver checkpoint"),
    pytest.param({"base-J": RESOLVER_CHECKPOINT, "base-K": OTHER_RESOLVER_CHECKPOINT}, True, id="the storys resolver checkpoint"),
    pytest.param({"base-K": OTHER_RESOLVER_CHECKPOINT}, False, id="only another cards resolver checkpoint"),
])
def test_a_merged_story_builds_its_base_from_the_blockers_tips_before_its_first_subtask(checkpoints, resumed):
    lane, journal = a_lane(resolved={"MERGE_HEAD": None}, ends=[DONE])
    stop = StopSignal()
    finished = {OTHER_STORY: OTHERS_OUTCOME}

    tip = run(lane, STORY_J, a_plan(PLANNED_J, checkpoints=checkpoints), stop, finished)

    resume = [HEAD, ("record_story", BASES), ("record_subtask", "bases", RESOLVER), walk(RESUMED, (), stop, RESOLVER_CHECKPOINT)]
    assert journal == [
        *CUT, *(resume if resumed else []), MERGE_A, VERIFY, *clean(J_ROW, J1_ROW, stop, first=True),
        story_written(J_ROW, "done"),
    ]
    assert all(entry[-1] != OTHER_RESOLVER_CHECKPOINT for entry in journal if entry[0] == "walk_integrate")
    assert tip == J_TIP
    assert finished == {
        OTHER_STORY: OTHERS_OUTCOME, J: LaneOutcome(kind="done", story=J, level=1, completed=("j1",), base=ROOT),
    }
    assert (stop.triggered, stop.primary) == (False, None)


def test_a_merged_lane_that_finds_the_stop_fired_never_builds_its_base():
    lane, journal = a_lane()
    stop = StopSignal()
    stop.trigger(OTHER_STORY)
    finished = {OTHER_STORY: OTHERS_OUTCOME}

    with pytest.raises(LaneStopped) as caught:
        run(lane, STORY_J, a_plan(PLANNED_J), stop, finished)

    assert caught.value.outcome == LaneOutcome(kind="stopped", story=J, level=1, subtask="j1")
    assert caught.value.outcome.base is None
    assert journal == [story_written(J_ROW, "stopped")]
    assert (stop.triggered, stop.primary) == (True, OTHER_STORY)
    assert finished == {OTHER_STORY: OTHERS_OUTCOME}


@pytest.mark.parametrize("lane_given, detail, before", [
    pytest.param({"refs": {A: False, B: True}},
                 "cannot build the merged base m7/base-j: blocker tip m7/a does not exist in /w/repo",
                 [("ref_exists", REPO, B), ("ref_exists", REPO, A)], id="a missing tip"),
    pytest.param({"verdict": SuiteVerdict("failed", RED)}, f"the merged base m7/base-j failed its verification in {WT}: {RED}",
                 [*CUT, MERGE_A, VERIFY], id="a red suite"),
])
def test_a_failed_base_escalates_the_story_at_base(lane_given, detail, before):
    lane, journal = a_lane(**lane_given)
    stop = StopSignal()
    finished = {OTHER_STORY: OTHERS_OUTCOME}

    with pytest.raises(LaneEscalated) as caught:
        run(lane, STORY_J, a_plan(PLANNED_J), stop, finished)

    assert caught.value.outcome == LaneOutcome(kind="escalated", story=J, level=1, failed_phase="base", detail=detail)
    assert (caught.value.outcome.subtask, caught.value.outcome.base) == (None, None)
    cause = caught.value.__cause__
    assert isinstance(cause, BaseFailed)
    assert (cause.detail, cause.stopped) == (detail, False)
    assert journal == [*before, story_written(J_ROW, "escalated")]
    assert (stop.triggered, stop.primary) == (True, J)
    assert finished == {OTHER_STORY: OTHERS_OUTCOME}


def test_a_base_whose_resolver_was_stopped_ends_stopped_not_escalated():
    lane, journal = a_lane(merges={A: CONFLICT}, ends=[PARKED])
    stop = StopSignal()
    finished = {OTHER_STORY: OTHERS_OUTCOME}

    with pytest.raises(LaneStopped) as caught:
        run(lane, STORY_J, a_plan(PLANNED_J), stop, finished)

    assert caught.value.outcome == LaneOutcome(kind="stopped", story=J, level=1)
    cause = caught.value.__cause__
    assert isinstance(cause, BaseFailed)
    assert cause.stopped is True
    assert journal == [
        *CUT, MERGE_A, ("record_story", BASES), ("record_subtask", "bases", RESOLVER), walk(A, CONFLICT.files, stop),
        story_written(J_ROW, "stopped"),
    ]
    assert (stop.triggered, stop.primary) == (False, None)
    assert finished == {OTHER_STORY: OTHERS_OUTCOME}


def test_any_other_error_from_the_base_is_a_lane_escalation_with_no_subtask():
    lane, journal = a_lane(ensured=WorkflowStepError("git fell over"))
    stop = StopSignal()
    finished = {OTHER_STORY: OTHERS_OUTCOME}

    with pytest.raises(LaneEscalated) as caught:
        run(lane, STORY_J, a_plan(PLANNED_J), stop, finished)

    assert caught.value.outcome == LaneOutcome(kind="escalated", story=J, level=1, detail="WorkflowStepError: git fell over")
    assert (caught.value.outcome.subtask, caught.value.outcome.failed_phase) == (None, None)
    assert type(caught.value.__cause__) is WorkflowStepError
    assert journal == [*CUT, story_written(J_ROW, "escalated")]
    assert (stop.triggered, stop.primary) == (True, J)
    assert finished == {OTHER_STORY: OTHERS_OUTCOME}


def test_an_escalation_after_the_base_keeps_the_base_on_its_outcome():
    lane, journal = a_lane(drives={"j1": SubtaskDrive("escalated", "verify", "red suite")})
    stop = StopSignal()
    finished = {OTHER_STORY: OTHERS_OUTCOME}

    with pytest.raises(LaneEscalated) as caught:
        run(lane, STORY_J, a_plan(PLANNED_J), stop, finished)

    assert caught.value.outcome == LaneOutcome(
        kind="escalated", story=J, level=1, subtask="j1", failed_phase="verify", detail="red suite", base=ROOT,
    )
    assert journal == [
        *CUT, MERGE_A, VERIFY, *started(J_ROW, J1_ROW, stop, first=True), subtask_written(J, J1_ROW, "escalated"),
        story_written(J_ROW, "escalated"),
    ]
    assert (stop.triggered, stop.primary) == (True, J)
    assert finished == {OTHER_STORY: OTHERS_OUTCOME}


def test_an_open_subtask_less_merged_story_runs_the_base_only_lane():
    lane, journal = a_lane()
    failing, _ = a_lane(verdict=SuiteVerdict("failed", RED))
    stop = StopSignal()
    finished = {OTHER_STORY: OTHERS_OUTCOME}

    tip = run(lane, STORY_J0, a_plan(PLANNED_S), stop, finished)
    with pytest.raises(LaneEscalated) as caught:
        run(failing, STORY_J0, a_plan(PLANNED_S), StopSignal(), {})

    assert tip == J0_TIP
    assert journal == [*CUT0, MERGE0, VERIFY0]
    assert finished == {OTHER_STORY: OTHERS_OUTCOME, J0: LaneOutcome(kind="done", story=J0, level=None, base=ROOT0)}
    assert caught.value.outcome == LaneOutcome(
        kind="escalated", story=J0, level=None, failed_phase="base",
        detail=f"the merged base {BRANCH0} failed its verification in {WT0}: {RED}",
    )
    assert (stop.triggered, stop.primary) == (False, None)


def test_a_clean_lane_posts_one_done_comment_per_subtask_and_none_on_its_story():
    rig = a_lane_rig()

    run(rig.lane, STORY_S, a_plan(PLANNED_S), StopSignal(), {})

    assert rig.posts() == [post(done_on("s1", "m7/s1")), post(done_on("s2", "m7/s2"))]


def test_an_escalated_drive_posts_one_escalation_comment_on_that_subtask_only():
    results = {"review": {"unresolved_blockers": ["the suite is red", ""]}}
    rig = a_lane_rig(drives={"s1": SubtaskDrive("escalated", "review", "gave up after 3 attempts", results=results)})

    with pytest.raises(LaneEscalated):
        run(rig.lane, STORY_S, a_plan(PLANNED_S), StopSignal(), {})

    body = rig.posts()[0][2].splitlines()
    assert rig.posts() == [post(escalated_on("s1", detail="gave up after 3 attempts", reason="the suite is red"))]
    assert all(line in body for line in [
        "phase: review", "detail: gave up after 3 attempts", 'reason: "the suite is red"',
        f"next: `unlit resume {RUN_ID}`",
    ])


def test_a_second_lease_escalating_at_the_same_phase_posts_a_second_comment():
    rig = a_lane_rig(drives={"s1": SubtaskDrive("escalated", "review", "gave up")})

    for lane in (rig.lane, rig.relaunched(SECOND_TOKEN), rig.relaunched(TOKEN)):
        with pytest.raises(LaneEscalated):
            run(lane, STORY_S, a_plan(PLANNED_S), StopSignal(), {})

    assert rig.posts() == [post(escalated_on("s1", TOKEN)), post(escalated_on("s1", SECOND_TOKEN))]


@pytest.mark.parametrize("drive, resumed_at", [
    pytest.param(SubtaskDrive("done", resumed_at="review"), "review", id="resumed-at-review"),
    pytest.param(SubtaskDrive("done"), None, id="declined"),
])
def test_a_done_drive_resumed_at_a_phase_names_it_and_one_that_declined_its_checkpoint_does_not(drive, resumed_at):
    rig = a_lane_rig(drives={"s1": drive})

    run(rig.lane, STORY_S, a_plan(PLANNED_S, checkpoints={"s1": PLAN_CHECKPOINT}, resuming=True), StopSignal(), {})

    first = rig.posts()[0]
    assert (first, "(resumed at review)" in first[2].splitlines()) == (
        post(done_on("s1", "m7/s1", resumed_at)), resumed_at is not None,
    )


def test_a_failed_merged_base_posts_a_base_failed_comment_on_its_story():
    rig = a_lane_rig(verdict=SuiteVerdict("failed", RED))

    with pytest.raises(LaneEscalated):
        run(rig.lane, STORY_J, a_plan(PLANNED_J), StopSignal(), {})

    detail = f"the merged base m7/base-j failed its verification in {WT}: {RED}"
    assert rig.posts() == [post(compose_base_failed(run_id=RUN_ID, story_id=J, base_branch=BRANCH, detail=detail))]


def test_a_base_whose_resolver_a_stop_parked_posts_no_comment():
    rig = a_lane_rig(merges={A: CONFLICT}, ends=[PARKED])

    with pytest.raises(LaneStopped):
        run(rig.lane, STORY_J, a_plan(PLANNED_J), StopSignal(), {})

    assert (rig.posts(), rig.outbox.rows) == ([], {})


def test_an_escalated_drive_with_no_phase_still_posts_its_comment():
    rig = a_lane_rig(drives={"s1": SubtaskDrive("escalated", None, "the walk ended")})

    with pytest.raises(LaneEscalated) as caught:
        run(rig.lane, STORY_S, a_plan(PLANNED_S), StopSignal(), {})

    assert (caught.value.outcome.failed_phase, rig.posts(), "phase: " in rig.posts()[0][2].splitlines()) == (
        None, [post(escalated_on("s1", phase="", detail="the walk ended"))], True,
    )


@pytest.mark.parametrize("given, story, warnings", [
    pytest.param({"drives": {"s1": SubtaskDrive("escalated", "review", "gave up", warnings=("w1",))}}, STORY_S,
                 ("w1", refused(f"{RUN_ID}/s1/escalated:{TOKEN}", "s1")), id="escalation"),
    pytest.param({"verdict": SuiteVerdict("failed", RED)}, STORY_J,
                 (refused(f"{RUN_ID}/{J}/base-failed", J),), id="base-failed"),
    pytest.param({"drives": {"s1": SubtaskDrive("done", warnings=("w1",))}}, STORY_S,
                 ("w1", refused(f"{RUN_ID}/s1/done", "s1"), refused(f"{RUN_ID}/s2/done", "s2")), id="done"),
])
def test_a_comment_the_board_refuses_is_a_warning_on_the_outcome(given, story, warnings):
    rig = a_lane_rig(**given)
    rig.board.lock_error = LOCK_BUSY

    outcome = ended(rig.lane, story, a_plan(PLANNED_S, PLANNED_J))

    assert (outcome.warnings, rig.posts()) == (warnings, [])


@pytest.mark.parametrize("drives, expected", [
    pytest.param({}, [
        "show", "show", "record_subtask", "record_story", "drive", "record_subtask", *POSTED,
        "show", "show", "record_subtask", "drive", "record_subtask", *POSTED, "record_story",
    ], id="done"),
    pytest.param({"s1": SubtaskDrive("escalated", "review", "gave up")}, [
        "show", "show", "record_subtask", "record_story", "drive", "record_subtask", "record_story", *POSTED,
    ], id="escalated"),
])
def test_the_outcome_is_recorded_before_its_comment_is_posted(drives, expected):
    rig = a_lane_rig(drives=drives)

    ended(rig.lane, STORY_S, a_plan(PLANNED_S))

    assert rig.timeline() == expected


def test_a_comment_flush_failing_other_than_on_the_board_escalates_the_lane_with_no_phase():
    rig = a_lane_rig()
    rig.outbox.errors["pending_comments"] = [RuntimeError("the outbox is gone")]

    with pytest.raises(LaneEscalated) as caught:
        run(rig.lane, STORY_S, a_plan(PLANNED_S), StopSignal(), {})

    outcome = caught.value.outcome
    assert (outcome.subtask, outcome.failed_phase, outcome.detail, type(caught.value.__cause__)) == (
        None, None, "RuntimeError: the outbox is gone", RuntimeError,
    )
    assert [row.state for row in rig.outbox.rows.values()] == ["pending"]


def subtask_statuses(journal: list[tuple]) -> list[tuple[str, str]]:
    return [(entry[2].card_id, entry[2].status) for entry in journal if entry[0] == "record_subtask"]


def story_statuses(journal: list[tuple]) -> list[str]:
    return [entry[1].status for entry in journal if entry[0] == "record_story"]


@pytest.mark.parametrize("method, completed, written", [
    pytest.param("pending_comments", ("s1",), [("s1", "started"), ("s1", "done")], id="the done comment"),
    pytest.param(
        "enqueue_comment", ("s1",), [("s1", "started"), ("s1", "done")], id="the done comment's queueing",
    ),
    pytest.param(
        "mark_comment_posted", ("s1",), [("s1", "started"), ("s1", "done")], id="the done comment's mark",
    ),
])
def test_a_failure_after_a_subtask_is_recorded_done_leaves_it_done(method, completed, written):
    rig = a_lane_rig()
    rig.outbox.errors[method] = [RuntimeError("the outbox is gone")]

    with pytest.raises(LaneEscalated) as caught:
        run(rig.lane, STORY_S, a_plan(PLANNED_S), StopSignal(), {})

    assert (caught.value.outcome.completed, caught.value.outcome.subtask) == (completed, None)
    assert (subtask_statuses(rig.journal), story_statuses(rig.journal)) == (written, ["started", "escalated"])


def test_a_story_row_failing_after_the_last_subtask_leaves_every_subtask_done():
    rig = a_lane_rig()
    recorded = rig.records.record_story

    def refusing_done(story: StoryRun) -> None:
        if story.status == "done":
            raise RuntimeError("the journal is gone")
        recorded(story)

    rig.records.record_story = refusing_done

    with pytest.raises(LaneEscalated) as caught:
        run(rig.lane, STORY_S, a_plan(PLANNED_S), StopSignal(), {})

    assert (caught.value.outcome.subtask, [status for _, status in subtask_statuses(rig.journal)][-1]) == (None, "done")
    assert "escalated" not in [status for _, status in subtask_statuses(rig.journal)]

