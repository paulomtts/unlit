import asyncio
from collections.abc import Callable, Mapping, Sequence, Set
from dataclasses import dataclass, field
from datetime import UTC, datetime
from functools import partial
from pathlib import Path
from typing import Any

from tests.fakes.fake_clock import FakeClock
from tests.fakes.fake_graph_runner import FakeGraphRunner
from tests.fakes.fake_isolation_probe import Answer, FakeIsolationProbe
from tests.fakes.fake_outbox_records import FakeOutboxRecords
from tests.fakes.fake_run_detacher import FakeRunDetacher
from tests.fakes.fake_run_records import FakeRunRecords
from tests.fakes.fake_run_settings import FakeRunSettings
from tests.fakes.fake_runs_board import FakeRunsBoard
from tests.fakes.fake_subtask_driver import FakeSubtaskDriver
from tests.fakes.fake_subtask_walker import FakeSubtaskWalker
from tests.fakes.fake_workflow_steps import FakeWorkflowSteps
from tests.modules.runs.application.services.board_seeds import MILESTONE, PREFIX, seed_milestone, seed_story
from tests.modules.runs.builders import a_plan_id
from unlit.modules.runs.application.logic.base_branch import CHECKED_OUT, LOCAL_BRANCHES, ORIGIN_HEAD, branch_probes
from unlit.modules.runs.application.logic.comments import compose_run_end
from unlit.modules.runs.application.logic.integration_order import integration_branch
from unlit.modules.runs.application.logic.run_id import mint_run_id
from unlit.modules.runs.application.logic.stack_geometry import subtask_branch
from unlit.modules.runs.application.logic.worktree_path import worktree_for
from unlit.modules.runs.application.services.base_branch_service import BaseBranchService
from unlit.modules.runs.application.services.base_only_lane_service import BaseOnlyLaneService
from unlit.modules.runs.application.services.bases_service import BasesService
from unlit.modules.runs.application.services.board_preflight_service import BoardPreflightService
from unlit.modules.runs.application.services.board_run_service import BoardRunService, MilestoneRun
from unlit.modules.runs.application.services.card_branch_service import CardBranchService
from unlit.modules.runs.application.services.card_preflight_service import CardPreflightService
from unlit.modules.runs.application.services.card_run_service import CardRunService, DriverFactory
from unlit.modules.runs.application.services.comment_outbox_service import CommentOutboxService
from unlit.modules.runs.application.services.detach_board_service import DetachBoardService
from unlit.modules.runs.application.services.detach_run_service import DetachRunService
from unlit.modules.runs.application.services.dry_run_service import DryRunService
from unlit.modules.runs.application.services.hand_off_service import HandOffService
from unlit.modules.runs.application.services.integration_service import IntegrationService
from unlit.modules.runs.application.services.lane_service import LaneService
from unlit.modules.runs.application.services.milestone_engine_service import MilestoneEngineService
from unlit.modules.runs.application.services.milestone_preflight_service import MilestonePreflightService
from unlit.modules.runs.application.services.milestone_resume_service import MilestoneResumeService
from unlit.modules.runs.application.services.milestone_run_service import MilestoneRunService
from unlit.modules.runs.application.services.plan_record_service import PlanRecordService
from unlit.modules.runs.application.services.repository_upkeep_service import RepositoryUpkeepService
from unlit.modules.runs.application.services.resume_service import ResumeService
from unlit.modules.runs.application.services.run_comment_service import RunCommentService
from unlit.modules.runs.application.services.run_flags_service import RunFlagsService
from unlit.modules.runs.application.services.run_settings_service import RunSettingsService
from unlit.modules.runs.application.services.story_census_service import StoryCensusService
from unlit.modules.runs.application.services.story_preflight_service import StoryPreflightService
from unlit.modules.runs.application.services.story_recorder_service import StoryRecorderService
from unlit.modules.runs.application.services.story_run_service import StoryRunService
from unlit.modules.runs.application.services.supervise_service import SuperviseService
from unlit.modules.runs.application.services.task_resume_service import TaskResumeService
from unlit.modules.runs.domain.census import SubtaskPlan
from unlit.modules.runs.domain.comment import Comment
from unlit.modules.runs.domain.errors import InvalidWorkflowError, RecordsRefusedError
from unlit.modules.runs.domain.models import PhaseRun, Run, RunConfig, StoryRun, SubtaskRun
from unlit.modules.runs.domain.preflight import MilestonePreflight
from unlit.modules.runs.domain.resume import CARD_WORKFLOW, MILESTONE_WORKFLOW, RunCheckpoint
from unlit.modules.runs.domain.settings import AgentPhases, ProfileValues
from unlit.modules.runs.domain.steps import TipMerge, WalkEnd

ROOT = Path("/w/repo")
NOW = datetime(2026, 9, 30, 8, 0, 30, tzinfo=UTC)
TOKEN = "lease-token"
TASK_DIGEST = "task-digest-1"
A, B = a_plan_id(1), a_plan_id(2)
A1, A2, B1 = a_plan_id(11), a_plan_id(12), a_plan_id(21)
A1_BRANCH = subtask_branch(PREFIX, SubtaskPlan(A1, "Story 1 subtask 1", "todo"))
A2_BRANCH = subtask_branch(PREFIX, SubtaskPlan(A2, "Story 1 subtask 2", "todo"))
B1_BRANCH = subtask_branch(PREFIX, SubtaskPlan(B1, "Story 2 subtask 1", "todo"))
RUN_ID = mint_run_id(A, NOW)
MILESTONE_RUN_ID = mint_run_id(MILESTONE, NOW)
TASK_RUN_ID = mint_run_id(A1, NOW)
A1_WORKTREE = worktree_for(ROOT, A1_BRANCH)
DIGESTS = {"task": TASK_DIGEST, "integrate": "integrate-digest-1"}
INTEGRATION = integration_branch(PREFIX)
INTEGRATION_WORKTREE = worktree_for(ROOT, INTEGRATION)
CLEAN_MERGE = TipMerge(conflict=False, already_merged=False, files=())
INTEGRATED = {"branch": INTEGRATION, "worktree": str(INTEGRATION_WORKTREE), "merged": [A, B], "resolved": []}
MILESTONE_CLEAN = {
    "done": True,
    "run_id": MILESTONE_RUN_ID,
    "levels": [{"level": 0, "stories": [A, B]}],
    "completed": [A1, A2, B1],
    "tips": [{"story": A, "tip": A2_BRANCH}, {"story": B, "tip": B1_BRANCH}],
    "warnings": [],
    "integrated": INTEGRATED,
}
RECORDS = frozenset({"hold", "record_run", "record_story", "record_subtask", "supervisors", "controlled", "closed", "release"})

TASK_PHASES = ("explore", "spec", "validate_spec", "plan", "validate_plan", "implement", "review")
PHASES = AgentPhases(task=TASK_PHASES, milestone=(*TASK_PHASES, "resolve"))
SHA = "a" * 40 + "\n"
SETTLE_GIT: dict[tuple[str, ...], str | None] = {
    ORIGIN_HEAD: None,
    CHECKED_OUT: "main\n",
    branch_probes("main")[0]: SHA,
    branch_probes("trunk")[0]: SHA,
    branch_probes("nope")[0]: None,
    branch_probes("nope")[1]: None,
    LOCAL_BRANCHES: "main\ntrunk\n",
}


def a_silent_profile() -> FakeRunSettings:
    return FakeRunSettings({ROOT: ProfileValues()})


WorkflowDigests = Callable[[int | None, Mapping[str, object] | None], Mapping[str, str]]
EDITS: dict[str, object] = {"remove": ["validate_plan"]}
PROBLEMS = (("add[0].step", "names no step"), ("", "phase 'x': bad"))
NO_LONGER_RESOLVES = "add[0].step: names no step; phase 'x': bad"


def checked_task_digest(cap: int) -> str:
    return f"task-digest-checked-{cap}"


def edited_task_digest(cap: int | None, edits: Mapping[str, object]) -> str:
    return f"task-digest-edited-{cap}-{edits!r}"


def repair_digest(cap: int) -> str:
    return f"repair-digest-{cap}"


def digests_by_run(digests: Mapping[str, str]) -> WorkflowDigests:
    """The digests of a run's workflows by its cap and its task edits: `digests` for a run with neither; for a checked
    run, `repair` answered by `repair_digest(cap)`; with no edits, `task` answered by `checked_task_digest(cap)` for a
    checked run; with edits, `task` answered by `edited_task_digest(cap, edits)`."""

    def by_run(cap: int | None, edits: Mapping[str, object] | None) -> Mapping[str, str]:
        answer = dict(digests) if cap is None else {**digests, "repair": repair_digest(cap)}
        if edits is not None:
            return {**answer, "task": edited_task_digest(cap, edits)}
        return answer if cap is None else {**answer, "task": checked_task_digest(cap)}

    return by_run


RUN_DIGESTS = digests_by_run(DIGESTS)


def refusing_edits(cap: int | None, edits: Mapping[str, object] | None) -> Mapping[str, str]:
    """`RUN_DIGESTS`'s answer for a run with no edits; a run's edits refused with `PROBLEMS`."""
    if edits is not None:
        raise InvalidWorkflowError(PROBLEMS)
    return RUN_DIGESTS(cap, None)


@dataclass
class AskedDigests:
    """A digest seam answering as `answer`, keeping every `(cap, edits)` it is asked in `calls`, in order."""

    answer: WorkflowDigests
    calls: list[tuple[int | None, Mapping[str, object] | None]] = field(default_factory=list)

    def __call__(self, cap: int | None, edits: Mapping[str, object] | None) -> Mapping[str, str]:
        self.calls.append((cap, edits))
        return self.answer(cap, edits)


@dataclass
class Rig:
    journal: list[tuple]
    board: FakeRunsBoard
    records: FakeRunRecords
    steps: FakeWorkflowSteps
    driver: FakeSubtaskDriver
    outbox: FakeOutboxRecords
    clock: FakeClock
    graph: FakeGraphRunner = field(default_factory=FakeGraphRunner)
    detacher: FakeRunDetacher = field(default_factory=FakeRunDetacher)
    built: list[Run] = field(default_factory=list)
    factory_error: BaseException | None = None
    posters: list[RunCommentService] = field(default_factory=list)
    integrate_ends: list[WalkEnd | Exception] = field(default_factory=list)
    integrate_repairs: list[WalkEnd | Exception] = field(default_factory=list)
    integration_error: BaseException | None = None
    driven_from: list[Run] = field(default_factory=list)
    isolation: FakeIsolationProbe = field(default_factory=FakeIsolationProbe)
    profiles: FakeRunSettings = field(default_factory=a_silent_profile)
    phases: AgentPhases = PHASES
    workflow_digests: WorkflowDigests = RUN_DIGESTS

    def supervisors(self, run: Run, poster: RunCommentService) -> SuperviseService:
        self.journal.append(("supervisors", run.id))
        if self.factory_error is not None:
            raise self.factory_error
        self.built.append(run)
        self.posters.append(poster)
        bases = BasesService(self.steps, FakeSubtaskWalker((), self.journal), self.records)
        lane = LaneService(
            self.records, self.board, bases, BaseOnlyLaneService(bases, self.records, poster), self.driver,
            StoryRecorderService, poster,
        )
        return SuperviseService(self.graph, lane)

    def integrations(self, run: Run) -> IntegrationService:
        self.journal.append(("integrations", run.id))
        if self.integration_error is not None:
            raise self.integration_error
        walker = FakeSubtaskWalker(self.integrate_ends, self.journal, repairs=self.integrate_repairs)
        return IntegrationService(self.steps, walker, self.records)

    def preflights(self) -> StoryPreflightService:
        return StoryPreflightService(
            self.records, self.board, self.clock, RepositoryUpkeepService(self.steps), StoryCensusService(self.steps),
        )

    def engine(self, workflow_digests: WorkflowDigests | None = None) -> MilestoneEngineService:
        return MilestoneEngineService(
            self.records,
            PlanRecordService(self.records),
            RepositoryUpkeepService(self.steps),
            MilestoneResumeService(self.records),
            CommentOutboxService(self.outbox, self.board, self.clock),
            partial(RunCommentService, CommentOutboxService(self.outbox, self.board, self.clock), self.clock),
            self.supervisors,
            self.integrations,
            self.clock,
            self.workflow_digests if workflow_digests is None else workflow_digests,
        )

    def milestone_preflights(self) -> MilestonePreflightService:
        return MilestonePreflightService(
            self.records, self.board, self.clock, MilestoneResumeService(self.records),
            RepositoryUpkeepService(self.steps), StoryCensusService(self.steps),
        )

    def milestone_preflight(self, **overrides: Any) -> MilestonePreflight:
        given: dict[str, Any] = {"root": ROOT, "base_branch": "main", "branch_prefix": PREFIX}
        given.update(overrides)
        return self.milestone_preflights().preflight(MILESTONE, **given)

    def milestone_runs(self) -> MilestoneRunService:
        return MilestoneRunService(self.milestone_preflights(), self.engine())

    def run_milestone(self, milestone: str | None = MILESTONE, **overrides: Any) -> dict[str, Any]:
        given: dict[str, Any] = {"root": ROOT, "base_branch": "main", "branch_prefix": PREFIX}
        given.update(overrides)
        return self.milestone_runs().run(milestone, **given)

    def board_preflights(self) -> BoardPreflightService:
        return BoardPreflightService(self.records, self.board, self.steps, self.clock)

    def dry_runs(self) -> DryRunService:
        return DryRunService(self.board, StoryCensusService(self.steps), self.board_preflights())

    def board_runs(self, milestones: MilestoneRun | None = None) -> BoardRunService:
        run = self.milestone_runs().run_async if milestones is None else milestones
        return BoardRunService(self.board_preflights(), run, self.graph)

    def drivers(self, run: Run) -> FakeSubtaskDriver:
        self.journal.append(("drivers", run.id))
        self.driven_from.append(run)
        return self.driver

    def card_runs(self) -> CardRunService:
        return card_run_service(self.records, self.board, self.drivers, self.outbox, self.clock)

    def task_resumes(self) -> TaskResumeService:
        return TaskResumeService(
            self.records, self.board, self.drivers, CommentOutboxService(self.outbox, self.board, self.clock),
            self.clock, self.workflow_digests,
        )

    def resumes(self, isolation: FakeIsolationProbe | None = None) -> ResumeService:
        return ResumeService(
            self.records, self.clock, self.isolation if isolation is None else isolation, self.task_resumes(),
            self.milestone_runs(), phases=self.phases,
        )

    def flags(self) -> RunFlagsService:
        return RunFlagsService(
            self.records, RunSettingsService(self.profiles), self.phases, isolation=self.isolation,
            base=BaseBranchService(self.steps), workflows=self.steps,
        )

    def detach_boards(self, milestones: MilestoneRun | None = None) -> DetachBoardService:
        return DetachBoardService(self.board_preflights(), self.board_runs(milestones), self.detacher, self.clock)

    def hand_offs(self) -> HandOffService:
        return HandOffService(self.records, self.detacher)

    def detach_runs(self) -> DetachRunService:
        return DetachRunService(
            self.card_runs(),
            CardPreflightService(self.records, self.board, self.clock, fitting_branches()),
            self.preflights(),
            self.milestone_preflights(),
            self.engine(),
            self.records,
            self.detacher,
            self.hand_offs(),
        )

    def resume_milestone(self, run: Run, **overrides: Any) -> dict[str, Any]:
        self.records.runs[run.id] = run
        return self.milestone_runs().run(None, root=ROOT, resume_run_id=run.id, **overrides)

    def resumed_preflight(self, run: Run) -> MilestonePreflight:
        self.records.runs[run.id] = run
        return self.milestone_preflights().preflight(None, root=ROOT, resume_run_id=run.id)

    def preflight(self, story: str = A, **overrides: Any) -> MilestonePreflight:
        given: dict[str, Any] = {"root": ROOT, "base_branch": "main", "branch_prefix": PREFIX}
        given.update(overrides)
        return self.preflights().preflight(story, **given)

    def run_engine(self, pre: MilestonePreflight | None = None, **given: Any) -> dict[str, Any]:
        preflight = self.preflight() if pre is None else pre
        engine = self.engine()

        async def whole() -> dict[str, Any]:
            with engine.recorded(preflight) as recorded:
                return await engine.run(preflight, recorded, **given)

        return asyncio.run(whole())

    def run_story(self, story: str = A, **overrides: Any) -> dict[str, Any]:
        given: dict[str, Any] = {"root": ROOT, "base_branch": "main", "branch_prefix": PREFIX}
        given.update(overrides)
        return asyncio.run(StoryRunService(self.preflights(), self.engine()).run(story, **given))

    def names(self, kept: Set[str]) -> list[str]:
        return [entry[0] for entry in self.journal if entry[0] in kept]

    def timeline(self, kept: Set[str]) -> list[str]:
        names = [entry[0] for entry in self.journal]
        for offset, (name, _key, witnessed) in enumerate(self.outbox.calls):
            names.insert(int(witnessed) + offset, name)
        return [name for name in names if name in kept]

    def driven(self) -> list[tuple]:
        return [entry for entry in self.journal if entry[0] == "drive"]

    def runs(self) -> list[Run]:
        return [entry[1] for entry in self.journal if entry[0] == "record_run"]

    def statuses(self) -> dict[str, str]:
        found: dict[str, str] = {}
        for entry in self.journal:
            if entry[0] == "record_run":
                found["run"] = entry[1].status
            elif entry[0] == "record_story":
                found[entry[1].card_id] = entry[1].status
            elif entry[0] == "record_subtask":
                found[entry[2].card_id] = entry[2].status
        return found

    def posts(self) -> list[tuple]:
        return [write for write in self.board.board.writes if write[0] == "comment_add"]


def fitting_branches() -> CardBranchService:
    """A `CardBranchService` over a repository that has no card branch yet, so every card is fit to run."""
    return CardBranchService(FakeWorkflowSteps(no_other_refs=True))


def card_run_service(
    records: FakeRunRecords, board: FakeRunsBoard, drivers: DriverFactory, outbox: FakeOutboxRecords, clock: FakeClock,
) -> CardRunService:
    return CardRunService(
        CardPreflightService(records, board, clock, fitting_branches()), records, drivers,
        CommentOutboxService(outbox, board, clock), clock,
    )


def a_bare_rig() -> Rig:
    journal: list[tuple] = []
    board = FakeRunsBoard()
    seed_milestone(board.board)
    records = FakeRunRecords(journal, settled=True)
    return Rig(
        journal,
        board,
        records,
        FakeWorkflowSteps(journal=journal),
        FakeSubtaskDriver({}, journal),
        FakeOutboxRecords(witness=lambda: len(journal), records=records),
        FakeClock(NOW),
        detacher=FakeRunDetacher(journal),
    )


def a_rig() -> Rig:
    rig = a_bare_rig()
    seed_story(rig.board.board, MILESTONE, 1, subtasks=2)
    seed_story(rig.board.board, MILESTONE, 2, subtasks=1)
    return rig


def a_milestone_rig() -> Rig:
    rig = a_rig()
    rig.steps.merges.update({A2_BRANCH: CLEAN_MERGE, B1_BRANCH: CLEAN_MERGE})
    return rig


def started_run(story: str = A, config: RunConfig | None = None) -> Run:
    return Run(
        id=mint_run_id(story, NOW),
        workflow=MILESTONE_WORKFLOW,
        repo_dir=ROOT,
        base_branch="main",
        branch_prefix=PREFIX,
        status="started",
        started_at=NOW,
        config=RunConfig(max_concurrent_stories=1, story_id=story) if config is None else config,
        milestone_id=MILESTONE,
    )


def a_recorded_milestone_run(stories: Sequence[StoryRun] = ()) -> Run:
    return Run(
        id=MILESTONE_RUN_ID,
        workflow=MILESTONE_WORKFLOW,
        repo_dir=ROOT,
        base_branch="main",
        branch_prefix=PREFIX,
        status="escalated",
        started_at=NOW,
        config=RunConfig(max_concurrent_stories=1),
        milestone_id=MILESTONE,
        stories=list(stories),
    )


def an_in_flight_subtask(
    status: str = "stopped", *, phases: Sequence[PhaseRun] = (), worktree: Path | None = A1_WORKTREE,
) -> SubtaskRun:
    return SubtaskRun(
        card_id=A1, branch=A1_BRANCH, base_branch="main", status=status, worktree_path=worktree, phases=list(phases),
    )


def a_recorded_task_run(
    subtasks: Sequence[SubtaskRun] | None = None, *, status: str = "stopped", config: RunConfig | None = None,
) -> Run:
    story = StoryRun(
        card_id=A, title="Story 1", level=0, status="started",
        subtasks=[an_in_flight_subtask()] if subtasks is None else list(subtasks),
    )
    return Run(
        id=TASK_RUN_ID,
        workflow=CARD_WORKFLOW,
        repo_dir=ROOT,
        base_branch="main",
        branch_prefix=PREFIX,
        status=status,
        started_at=NOW,
        config=RunConfig() if config is None else config,
        stories=[story],
    )


def a_task_checkpoint(
    reason: str = "turn",
    *,
    current: str | None = "implement",
    queue: Sequence[str] = (),
    digest: str = TASK_DIGEST,
    kept: Sequence[str] | None = None,
) -> RunCheckpoint:
    agent: dict[str, Any] = {
        "current_turn": None if current is None else {"kwargs": {"phase": current, "loop": 0}},
        "queue": [{"kwargs": {"phase": phase, "loop": 0}} for phase in queue],
    }
    if kept is not None:
        agent["context_pool"] = {"items": [{"id": "subtask", "content": {"commands": list(kept)}}]}
    return RunCheckpoint(
        run_id=TASK_RUN_ID, card_id=A1, seq=3, workflow=CARD_WORKFLOW, digest=digest, reason=reason, agent=agent,
    )


def a_task_resume_rig(**settings: Any) -> Rig:
    rig = a_rig()
    run = a_recorded_task_run(config=RunConfig(**settings))
    rig.records.runs[run.id] = run
    rig.records.checkpoints = (a_task_checkpoint(),)
    rig.records.located = ROOT
    return rig


def a_milestone_resume_rig(**settings: Any) -> Rig:
    rig = a_milestone_rig()
    run = a_recorded_milestone_run()
    rig.records.runs[run.id] = run.model_copy(update={"config": run.config.model_copy(update=settings)})
    rig.records.located = ROOT
    return rig


def post(comment: Comment) -> tuple:
    return ("comment_add", comment.card_id, comment.body, "unlit")


def run_end(report: dict[str, Any], total: int = 2, run_id: str = RUN_ID, story_id: str | None = None) -> Comment:
    return compose_run_end(
        run_id=run_id, milestone_id=MILESTONE, token=TOKEN, payload={**report, "total": total}, story_id=story_id,
        branch_prefix=PREFIX, base_branch="main",
    )


def a_settle_rig(
    profile: ProfileValues | Exception | None = None,
    located: Path | RecordsRefusedError = ROOT,
    isolation: Mapping[str, Answer] | None = None,
    git: Mapping[tuple[str, ...], str | None] | None = None,
) -> Rig:
    rig = a_bare_rig()
    rig.records.located = located
    rig.steps.answers.update({**SETTLE_GIT, **(git or {})})
    rig.isolation.answers.update(isolation or {})
    if profile is not None:
        rig.profiles.answers[ROOT] = profile
    return rig
