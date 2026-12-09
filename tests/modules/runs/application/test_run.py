"""Integration: one fresh run of a card, a story, a milestone or the board, answered as a result through the
controller."""

import asyncio
import dataclasses
from datetime import timedelta
from pathlib import Path

import pytest

from tests.modules.runs.application.helpers import controller
from tests.modules.runs.application.services.board_seeds import (
    MILESTONE,
    MILESTONE_TITLE,
    PREFIX,
    seed_board_milestone,
    seed_misshapen_board_milestone,
    seed_misshapen_story,
    seed_story,
    shape_problem,
    shape_refusal,
)
from tests.modules.runs.application.services.story_rig import (
    A1,
    A1_BRANCH,
    A2,
    A2_BRANCH,
    B1,
    B1_BRANCH,
    CLEAN_MERGE,
    INTEGRATION,
    INTEGRATION_WORKTREE,
    MILESTONE_CLEAN,
    MILESTONE_RUN_ID,
    NOW,
    ROOT,
    RUN_ID,
    A,
    B,
    Rig,
    a_bare_rig,
    a_milestone_rig,
    a_rig,
)
from tests.modules.runs.builders import a_plan_id
from tests.modules.runs.graph_works import Killed
from unlit.modules.runs.application.logic.board_prefix_of import board_prefix_of
from unlit.modules.runs.application.logic.board_stem import board_stem
from unlit.modules.runs.application.logic.integration_order import integration_branch
from unlit.modules.runs.application.logic.run_id import mint_run_id
from unlit.modules.runs.application.logic.stack_geometry import subtask_branch
from unlit.modules.runs.application.logic.worktree_path import worktree_for
from unlit.modules.runs.contract import (
    BlockerCycle,
    BoardFailed,
    CardNode,
    CheckConfig,
    CheckpointMismatched,
    Claimed,
    MilestoneBlockers,
    MilestoneNotFound,
    ParentlessCard,
    RecordsRefused,
    RepositoryBusy,
    RunBoard,
    RunCard,
    RunDetached,
    RunIsLive,
    RunMilestone,
    RunPreviewed,
    RunRefused,
    RunReported,
    RunStory,
    SiblingsUnordered,
    StartRun,
    StoryBlocked,
    StoryNotFound,
    WalkFailed,
    WorkflowStepFailed,
)
from unlit.modules.runs.domain.census import SubtaskPlan
from unlit.modules.runs.domain.claims import ClaimHolder, LeaseHolder
from unlit.modules.runs.domain.errors import (
    BoardLogExistsError,
    CheckpointMismatchError,
    DetachRefusedError,
    RecordsRefusedError,
    RepositoryBusyError,
    SubtaskWalkError,
    WorkflowStepError,
)
from unlit.modules.runs.domain.steps import SubtaskDrive, TipMerge

C, D = a_plan_id(3), a_plan_id(4)
M1, M2, M3 = a_plan_id(901), a_plan_id(902), a_plan_id(903)
S1 = a_plan_id(511)
DEEP = a_plan_id(111)
OTHER_RUN = "20260930T075900Z-0000beef"
BEAT = NOW - timedelta(seconds=12.9)
CONFLICT = TipMerge(conflict=True, already_merged=False, files=("src/app.py",))
CARD_RUN_ID = mint_run_id(A1, NOW)
M1_RUN_ID = mint_run_id(M1, NOW)
NOTHING_OPEN = {"ok": True, "board": True, "levels": [], "milestones": []}
WEAK = "isolation: none (bwrap and unshare are unavailable): agents can signal the engine"


def m1_prefix(branch_prefix: str | None = None) -> str:
    return board_prefix_of(branch_prefix)(CardNode(id=M1, title="Milestone 901", status="todo"))


def m1_tip(rig: Rig, branch_prefix: str | None = None) -> str:
    card = rig.board.board.cards[S1]
    return subtask_branch(m1_prefix(branch_prefix), SubtaskPlan(card.id, card.title, card.status))


CARD_DONE = {
    "run_id": CARD_RUN_ID,
    "card_id": A1,
    "story_id": A,
    "branch": A1_BRANCH,
    "base_branch": "main",
    "worktree": str(worktree_for(ROOT, A1_BRANCH)),
    "status": "done",
    "failed_phase": None,
    "detail": None,
    "skipped": [],
    "warnings": [],
}
STORY_DONE = {
    "done": True,
    "run_id": RUN_ID,
    "levels": [{"level": 0, "stories": [A]}],
    "completed": [A1, A2],
    "tips": [{"story": A, "tip": A2_BRANCH}],
    "warnings": [],
}


def a_one_milestone_board(branch_prefix: str | None = None) -> Rig:
    rig = a_bare_rig()
    seed_board_milestone(rig.board.board, 901, 51)
    rig.steps.merges[m1_tip(rig, branch_prefix)] = CLEAN_MERGE
    return rig


def board_done(rig: Rig, branch_prefix: str | None = None) -> dict[str, object]:
    tip = m1_tip(rig, branch_prefix)
    integration = integration_branch(m1_prefix(branch_prefix))
    report = {
        "done": True,
        "run_id": M1_RUN_ID,
        "levels": [{"level": 0, "stories": [a_plan_id(51)]}],
        "completed": [S1],
        "tips": [{"story": a_plan_id(51), "tip": tip}],
        "warnings": [],
        "integrated": {
            "branch": integration, "worktree": str(worktree_for(ROOT, integration)), "merged": [a_plan_id(51)],
            "resolved": [],
        },
    }
    return {
        "ok": True,
        "board": True,
        "levels": [{"level": 0, "milestones": [M1]}],
        "milestones": [{"milestone_id": M1, "status": "done", **report}],
    }


A_ROW = {
    "story": A,
    "title": "Story 1",
    "root": "main",
    "subtasks": [
        {"id": A1, "title": "Story 1 subtask 1", "status": "todo", "branch": A1_BRANCH, "base": "main"},
        {"id": A2, "title": "Story 1 subtask 2", "status": "todo", "branch": A2_BRANCH, "base": A1_BRANCH},
    ],
}
MILESTONE_PREVIEW = {
    "max_concurrent": 1,
    "levels": [{"level": 0, "concurrent": 1, "stories": [
        A_ROW,
        {"story": B, "title": "Story 2", "root": "main", "subtasks": [
            {"id": B1, "title": "Story 2 subtask 1", "status": "todo", "branch": B1_BRANCH, "base": "main"},
        ]},
    ]}],
    "already_done": [],
    "integrate": {
        "branch": INTEGRATION,
        "worktree": str(INTEGRATION_WORKTREE),
        "order": [{"story": A, "tip": A2_BRANCH}, {"story": B, "tip": B1_BRANCH}],
    },
}
STORY_PREVIEW = {
    "max_concurrent": 1,
    "levels": [{"level": 0, "concurrent": 1, "stories": [A_ROW]}],
    "already_done": [],
    "integrate": None,
}
DETACHED_DRY_RUN = "a dry run writes nothing and cannot be detached"
CARD_DRY_RUN = "a dry run previews a milestone, a story or the board and does not apply to a card"


def board_previewed(rig: Rig, branch_prefix: str | None = None) -> dict[str, object]:
    tip = m1_tip(rig, branch_prefix)
    integration = integration_branch(m1_prefix(branch_prefix))
    plan = {
        "max_concurrent": 1,
        "levels": [{"level": 0, "concurrent": 1, "stories": [{
            "story": a_plan_id(51), "title": "Story 51", "root": "main", "subtasks": [
                {"id": S1, "title": "Story 51 subtask 1", "status": "todo", "branch": tip, "base": "main"},
            ],
        }]}],
        "already_done": [],
        "integrate": {
            "branch": integration, "worktree": str(worktree_for(ROOT, integration)),
            "order": [{"story": a_plan_id(51), "tip": tip}],
        },
    }
    return {
        "board": True,
        "max_concurrent": 1,
        "levels": [{"level": 0, "milestones": [{
            "milestone_id": M1, "title": "Milestone 901", "branch_prefix": m1_prefix(branch_prefix),
            "base_branch": "main", "plan": plan,
        }]}],
    }


def handed(run_id: str) -> dict[str, object]:
    return {"run_id": run_id, "pid": 4242, "log": f"/data/runs/{run_id}/run.log", "detached": True}


def board_handed(levels: list[dict[str, object]]) -> dict[str, object]:
    stem = board_stem(NOW, ROOT)
    return {
        "board": True, "detached": True, "pid": 4242, "log": f"/data/boards/{stem}.log",
        "report": f"/data/boards/{stem}.report.json", "levels": levels,
    }


def a_claimed_card() -> Rig:
    rig = a_rig()
    rig.records.claims = (ClaimHolder(key=f"card:{A1}", run_id=OTHER_RUN, pid=4242, host="box", heartbeat_at=BEAT),)
    return rig


def a_card_below_a_subtask() -> Rig:
    rig = a_rig()
    rig.board.board.add_card("Deep card", parent_id=A1, card_id=DEEP)
    return rig


def a_blocked_story() -> Rig:
    rig = a_rig()
    seed_story(rig.board.board, MILESTONE, 3, subtasks=1, blocked_by=[A])
    return rig


def a_misshapen_story() -> Rig:
    rig = a_rig()
    seed_misshapen_story(rig.board.board, MILESTONE, 3, "no subtask")
    return rig


def a_misshapen_milestone() -> Rig:
    rig = a_milestone_rig()
    seed_misshapen_story(rig.board.board, MILESTONE, 3, "unchained")
    return rig


def a_misshapen_board_milestone() -> Rig:
    rig = a_bare_rig()
    seed_misshapen_board_milestone(rig.board.board, 901, 51, "deep card")
    return rig


def a_sibling_cycle() -> Rig:
    rig = a_milestone_rig()
    seed_story(rig.board.board, MILESTONE, 3, subtasks=1, blocked_by=[D])
    seed_story(rig.board.board, MILESTONE, 4, subtasks=1, blocked_by=[C])
    return rig


def a_milestone_cycle() -> Rig:
    rig = a_bare_rig()
    seed_board_milestone(rig.board.board, 901, 51, blocked_by=(902,))
    seed_board_milestone(rig.board.board, 902, 52, blocked_by=(901,))
    return rig


def two_open_blockers() -> Rig:
    rig = a_bare_rig()
    seed_board_milestone(rig.board.board, 901, 51)
    seed_board_milestone(rig.board.board, 902, 52)
    seed_board_milestone(rig.board.board, 903, 53, blocked_by=(901, 902))
    return rig


def a_claimed_milestone() -> Rig:
    rig = a_milestone_rig()
    rig.records.claims = (ClaimHolder(key=f"card:{MILESTONE}", run_id=OTHER_RUN, pid=4242, host="box", heartbeat_at=BEAT),)
    return rig


def a_live_milestone_run() -> Rig:
    rig = a_milestone_rig()
    rig.records.refusal = LeaseHolder(run_id=MILESTONE_RUN_ID, pid=4242, host="box", heartbeat_at=BEAT)
    return rig


def a_board_that_is_down() -> Rig:
    rig = a_milestone_rig()
    rig.board.down = True
    return rig


def a_busy_store() -> Rig:
    rig = a_milestone_rig()
    rig.outbox.errors["pending_comments"] = [RecordsRefusedError("StoreBusyError", "the store is busy")]
    return rig


def a_busy_repository() -> Rig:
    rig = a_milestone_rig()
    rig.steps.refreshed = RepositoryBusyError(str(ROOT), f"the git lock of {ROOT} is held by another holder")
    return rig


def a_failed_fetch() -> Rig:
    rig = a_milestone_rig()
    rig.steps.refreshed = WorkflowStepError("fatal: could not fetch origin")
    return rig


def an_integrate_walk_ending(error: Exception) -> Rig:
    rig = a_milestone_rig()
    rig.steps.merges[A2_BRANCH] = CONFLICT
    rig.integrate_ends.append(error)
    return rig


def start(target: RunCard | RunStory | RunMilestone | RunBoard, **changes: object) -> StartRun:
    given: dict[str, object] = {"root": ROOT, "base_branch": "main"}
    given.update(changes)
    return StartRun(target, **given)


MILESTONE_RUN = RunMilestone(MILESTONE, PREFIX)
CHECK = CheckConfig(commands=["uv run pytest -q"], max_fixes=3, protected=["tests/x.py"])
EDITS = {"name": "task", "remove": ["validate_plan"]}
STORY_3_BLOCKED = f'story "Story 3" ({C}) is blocked by "Story 1" ({A}) — run them first, or run the milestone'
CARD_CLAIMED = (
    f"card {A1} is being driven by run {OTHER_RUN} (pid 4242 on box, heartbeat 12s ago); wait for it, or"
    f" `unlit pause {OTHER_RUN}`"
)
CLAIMED = (
    f"card {MILESTONE} is being driven by run {OTHER_RUN} (pid 4242 on box, heartbeat 12s ago); wait for it, or"
    f" `unlit pause {OTHER_RUN}`"
)
LIVE = (
    f"run {MILESTONE_RUN_ID} is still running in pid 4242 on box (heartbeat 12s ago); wait for it to exit, or"
    f" `unlit status {MILESTONE_RUN_ID}`"
)
TWO_BLOCKERS = (
    f"milestone {M3} is blocked by 2 milestones that are not landed ({M1}, {M2}); a milestone stacks on at most one:"
    " chain them (A <- B <- C)"
)
PARENTLESS = (
    f"card {MILESTONE} ({MILESTONE_TITLE!r}) has no parent card; `run --card` drives a subtask of a story, and the story"
    " is what every run record is keyed by"
)
STORY_CARD = (
    f'card shape: card "Story 1" ({A}) is a story of milestone "{MILESTONE_TITLE}" ({MILESTONE}), not a subtask'
    " — `run --card` drives a subtask of a story; run it with `unlit run --story`, or give the card a story for a parent"
)
BELOW_A_SUBTASK = (
    f'card shape: card "Deep card" ({DEEP}) sits under subtask "Story 1 subtask 1" ({A1})'
    " — `run --card` drives a subtask of a story; move the card under a story and run again"
)
MISSHAPEN_STORY = shape_refusal(MILESTONE, MILESTONE_TITLE, shape_problem(3, "no subtask"))
MISSHAPEN_MILESTONE = shape_refusal(MILESTONE, MILESTONE_TITLE, shape_problem(3, "unchained"))
MISSHAPEN_BOARD = shape_refusal(M1, "Milestone 901", shape_problem(51, "deep card"))

RUN = [
    pytest.param(a_rig, start(RunCard(A1, PREFIX)), RunReported(CARD_DONE), id="a clean card run is reported"),
    pytest.param(a_rig, start(RunStory(A, PREFIX)), RunReported(STORY_DONE), id="a clean story run is reported"),
    pytest.param(a_milestone_rig, start(MILESTONE_RUN), RunReported(MILESTONE_CLEAN),
                 id="a clean milestone run is reported"),
    pytest.param(a_bare_rig, start(RunBoard()), RunReported(NOTHING_OPEN),
                 id="a board with nothing open is reported"),
    pytest.param(a_one_milestone_board, start(RunBoard()), RunReported(board_done(a_one_milestone_board())),
                 id="a board run with one milestone done is reported"),
    pytest.param(a_rig, start(RunCard(A1, PREFIX), detach=True), RunDetached(handed(CARD_RUN_ID)),
                 id="a detached card run is handed off"),
    pytest.param(a_rig, start(RunStory(A, PREFIX), detach=True), RunDetached(handed(RUN_ID)),
                 id="a detached story run is handed off"),
    pytest.param(a_milestone_rig, start(MILESTONE_RUN, detach=True), RunDetached(handed(MILESTONE_RUN_ID)),
                 id="a detached milestone run is handed off"),
    pytest.param(a_one_milestone_board, start(RunBoard(), detach=True),
                 RunDetached(board_handed([{"level": 0, "milestones": [M1]}])),
                 id="a detached board run is handed off"),
    pytest.param(a_bare_rig, start(RunBoard(), detach=True), RunDetached(board_handed([])),
                 id="a detached board with nothing open is handed off"),
    pytest.param(a_milestone_rig, start(MILESTONE_RUN, dry_run=True), RunPreviewed(MILESTONE_PREVIEW),
                 id="a milestone is previewed"),
    pytest.param(a_rig, start(RunStory(A, PREFIX), dry_run=True), RunPreviewed(STORY_PREVIEW), id="a story is previewed"),
    pytest.param(a_one_milestone_board, start(RunBoard(), dry_run=True),
                 RunPreviewed(board_previewed(a_one_milestone_board())), id="a board is previewed"),
    pytest.param(a_milestone_rig, start(MILESTONE_RUN, dry_run=True, detach=True), RunRefused(DETACHED_DRY_RUN),
                 id="a detached dry run is refused"),
    pytest.param(a_rig, start(RunCard(A1, PREFIX), dry_run=True), RunRefused(CARD_DRY_RUN), id="a card dry run is refused"),
    pytest.param(a_rig, start(RunStory("no such story", PREFIX)),
                 StoryNotFound('no story card matching "no such story" — stories are: Story 1, Story 2'),
                 id="an unknown story"),
    pytest.param(a_blocked_story, start(RunStory(C, PREFIX)), StoryBlocked(C, (A,), STORY_3_BLOCKED),
                 id="a story behind an open blocker"),
    pytest.param(a_rig, start(RunMilestone("no such milestone", PREFIX)),
                 MilestoneNotFound(f'no milestone card matching "no such milestone" — root cards are: {MILESTONE_TITLE}'),
                 id="an unknown milestone"),
    pytest.param(a_sibling_cycle, start(MILESTONE_RUN),
                 SiblingsUnordered(f"census: 2 card(s) could not be ordered — cyclic blocked_by among siblings: {C}, {D}"),
                 id="stories that block each other"),
    pytest.param(a_milestone_cycle, start(RunBoard()),
                 BlockerCycle(f"dag: dependency cycle among milestones #{M1}, #{M2}"),
                 id="milestones that block each other"),
    pytest.param(two_open_blockers, start(RunBoard()), MilestoneBlockers(TWO_BLOCKERS),
                 id="a milestone behind two open milestones"),
    pytest.param(a_misshapen_story, start(RunStory(C, PREFIX)), RunRefused(MISSHAPEN_STORY, "CardShapeError"),
                 id="a misshapen story"),
    pytest.param(a_misshapen_milestone, start(MILESTONE_RUN), RunRefused(MISSHAPEN_MILESTONE, "CardShapeError"),
                 id="a misshapen milestone"),
    pytest.param(a_misshapen_board_milestone, start(RunBoard()), RunRefused(MISSHAPEN_BOARD, "CardShapeError"),
                 id="a misshapen board milestone"),
    pytest.param(a_milestone_rig, start(RunMilestone(MILESTONE, PREFIX, max_concurrent=0)),
                 RunRefused("max_concurrent must be at least 1, got 0"), id="milestone-bound-zero"),
    pytest.param(a_bare_rig, start(RunBoard(), base_branch=""),
                 RunRefused("a board run needs a base branch"), id="board-blank-base"),
    pytest.param(a_rig, start(RunCard(A1, PREFIX), root=Path("repo")),
                 RunRefused("preflight needs an absolute root, got PosixPath('repo')"), id="relative-root"),
    pytest.param(a_rig, start(RunCard(MILESTONE, PREFIX)), ParentlessCard(PARENTLESS), id="a card with no parent"),
    pytest.param(a_rig, start(RunCard(A, PREFIX)), RunRefused(STORY_CARD, "CardShapeError"), id="a card run of a story"),
    pytest.param(a_card_below_a_subtask, start(RunCard(DEEP, PREFIX)), RunRefused(BELOW_A_SUBTASK, "CardShapeError"),
                 id="a card run of a card below a subtask"),
    pytest.param(a_claimed_card, start(RunCard(A1, PREFIX)), Claimed(f"card:{A1}", OTHER_RUN, CARD_CLAIMED),
                 id="a card another run claims"),
    pytest.param(a_claimed_milestone, start(MILESTONE_RUN), Claimed(f"card:{MILESTONE}", OTHER_RUN, CLAIMED),
                 id="a milestone another run claims"),
    pytest.param(a_live_milestone_run, start(MILESTONE_RUN), RunIsLive(MILESTONE_RUN_ID, LIVE),
                 id="a run another live process holds"),
    pytest.param(a_board_that_is_down, start(MILESTONE_RUN), BoardFailed("the board is down", None),
                 id="a board that is down"),
    pytest.param(a_busy_store, start(MILESTONE_RUN),
                 RecordsRefused("StoreBusyError", "the store is busy"), id="a busy run store"),
    pytest.param(a_busy_repository, start(MILESTONE_RUN),
                 RepositoryBusy(str(ROOT), f"the git lock of {ROOT} is held by another holder"),
                 id="a busy repository"),
    pytest.param(a_failed_fetch, start(MILESTONE_RUN), WorkflowStepFailed("fatal: could not fetch origin"),
                 id="a failed fetch"),
    pytest.param(lambda: an_integrate_walk_ending(SubtaskWalkError("the workflow refused the walk")),
                 start(MILESTONE_RUN), WalkFailed("the workflow refused the walk"), id="a refused integrate walk"),
    pytest.param(lambda: an_integrate_walk_ending(CheckpointMismatchError("saved under another digest")),
                 start(MILESTONE_RUN), CheckpointMismatched("saved under another digest"),
                 id="a mismatched integrate checkpoint"),
    pytest.param(lambda: a_one_milestone_board("sprint9"), start(RunBoard("sprint9")),
                 RunReported(board_done(a_one_milestone_board("sprint9"), "sprint9")),
                 id="a-board-prefix-is-derived-per-milestone"),
    pytest.param(a_rig, start(RunCard(A1, PREFIX), isolation_warning=WEAK),
                 RunReported({**CARD_DONE, "warnings": [WEAK]}), id="an-isolation-warning-ends-a-reported-run"),
    pytest.param(a_rig, start(RunCard(A1, PREFIX), detach=True, isolation_warning=WEAK),
                 RunDetached({**handed(CARD_RUN_ID), "warnings": [WEAK]}),
                 id="an-isolation-warning-ends-a-detached-hand-off"),
    pytest.param(a_milestone_rig, start(MILESTONE_RUN, dry_run=True, isolation_warning=WEAK),
                 RunPreviewed(MILESTONE_PREVIEW), id="a-preview-gets-no-isolation-warning"),
    pytest.param(a_one_milestone_board, start(RunBoard(), isolation_warning=WEAK),
                 RunReported({**board_done(a_one_milestone_board()), "warnings": [WEAK]}),
                 id="a-board-run-s-warning-is-top-level-only"),
]


@pytest.mark.parametrize("given, when, then", RUN)
def test_run(given, when, then):
    assert controller(given()).run(when) == then


def test_a_base_exception_propagates_from_run():
    rig = a_milestone_rig()
    killed = Killed()
    rig.driver.drives[A1] = killed

    with pytest.raises(Killed) as caught:
        controller(rig).run(start(MILESTONE_RUN))

    assert caught.value is killed


def test_a_board_run_with_a_failed_milestone_is_still_reported():
    rig = a_one_milestone_board()
    rig.driver.drives[S1] = SubtaskDrive("escalated", "review", "gave up")

    answer = controller(rig).run(start(RunBoard()))

    assert (type(answer), answer.report["ok"], answer.report["milestones"][0]["status"]) == (
        RunReported, False, "escalated",
    )


REFUSED_BEFORE_THE_HAND_OFF = [
    "an unknown story",
    "a story behind an open blocker",
    "an unknown milestone",
    "stories that block each other",
    "milestones that block each other",
    "a milestone behind two open milestones",
    "milestone-bound-zero",
    "board-blank-base",
    "relative-root",
    "a card with no parent",
    "a card run of a story",
    "a card run of a card below a subtask",
    "a card another run claims",
    "a milestone another run claims",
    "a run another live process holds",
    "a board that is down",
    "a busy repository",
    "a failed fetch",
    "a misshapen story",
    "a misshapen milestone",
    "a misshapen board milestone",
]
"""The ids of the `RUN` rows whose refusal comes before anything is opened or detached."""


@pytest.mark.parametrize("row", REFUSED_BEFORE_THE_HAND_OFF)
def test_a_refusal_is_the_same_with_or_without_detach(row):
    given, when, then = next(each.values for each in RUN if each.id == row)
    rig = given()

    answer = controller(rig).run(dataclasses.replace(when, detach=True))

    assert (answer, {"open_run_log", "open_board_log", "detach"} & {entry[0] for entry in rig.journal}) == (then, set())


def test_an_existing_board_log_is_a_refused_run_naming_its_class():
    rig = a_one_milestone_board()
    rig.detacher.taken.add(board_stem(NOW, ROOT))

    answer = controller(rig).run(start(RunBoard(), detach=True))

    assert answer == RunRefused(
        str(BoardLogExistsError(Path(f"/data/boards/{board_stem(NOW, ROOT)}.log"))), "BoardLogExistsError",
    )


def test_a_refused_detach_propagates_from_run():
    rig = a_rig()
    refused = DetachRefusedError("BlockingIOError", "[Errno 11] Resource temporarily unavailable")
    rig.detacher.refusals["detach"] = refused

    with pytest.raises(DetachRefusedError) as caught:
        controller(rig).run(start(RunCard(A1, PREFIX), detach=True))

    assert (caught.value, rig.journal[-1]) == (refused, ("release_handed_off", CARD_RUN_ID, "lease-token"))


REFUSED_ALIKE_BY_A_DRY_RUN = [
    "an unknown story",
    "a story behind an open blocker",
    "an unknown milestone",
    "stories that block each other",
    "milestones that block each other",
    "a milestone behind two open milestones",
    "milestone-bound-zero",
    "board-blank-base",
    "a board that is down",
    "a misshapen story",
    "a misshapen board milestone",
]
"""The ids of the `RUN` rows whose refusal a preview of the same target gives too."""


@pytest.mark.parametrize("row", REFUSED_ALIKE_BY_A_DRY_RUN)
def test_a_refusal_is_the_same_with_or_without_dry_run(row):
    given, when, then = next(each.values for each in RUN if each.id == row)
    rig = given()

    answer = controller(rig).run(dataclasses.replace(when, dry_run=True))

    assert (answer, {"hold", "record_run", "refresh_repository"} & {entry[0] for entry in rig.journal}) == (then, set())


@pytest.mark.parametrize("given, target, then", [
    pytest.param(a_misshapen_milestone, MILESTONE_RUN, RunRefused(MISSHAPEN_MILESTONE, "CardShapeError"),
                 id="a misshapen milestone run records nothing and launches nothing"),
    pytest.param(a_misshapen_story, RunStory(C, PREFIX), RunRefused(MISSHAPEN_STORY, "CardShapeError"),
                 id="a misshapen story run records nothing and launches nothing"),
    pytest.param(a_misshapen_board_milestone, RunBoard(), RunRefused(MISSHAPEN_BOARD, "CardShapeError"),
                 id="a misshapen board run records nothing and launches nothing"),
])
def test_a_misshapen_run_records_nothing_and_launches_nothing(given, target, then):
    rig = given()

    answer = controller(rig).run(start(target))

    assert (answer, rig.journal, rig.outbox.calls, rig.board.board.writes, rig.clock.reads) == (then, [], [], [], 0)


@pytest.mark.parametrize("branch_prefix, prefix", [
    pytest.param(None, "milestone-901-00000385", id="the-stem-alone"),
    pytest.param("sprint9", "sprint9-milestone-901-00000385", id="the-prefix-then-the-stem"),
])
def test_a_board_milestone_runs_on_its_stem_or_the_given_prefix_then_its_stem(branch_prefix, prefix):
    answer = controller(a_one_milestone_board(branch_prefix)).run(start(RunBoard(branch_prefix), dry_run=True))

    assert answer.preview["levels"][0]["milestones"][0]["branch_prefix"] == prefix


@pytest.mark.parametrize("given, target", [
    pytest.param(a_rig, RunCard(A1, PREFIX), id="card"),
    pytest.param(a_rig, RunStory(A, PREFIX), id="story"),
    pytest.param(a_milestone_rig, MILESTONE_RUN, id="milestone"),
    pytest.param(a_one_milestone_board, RunBoard(), id="board"),
])
def test_the_limit_wait_reaches_the_recorded_run(given, target):
    rig = given()

    controller(rig).run(start(target, max_limit_wait_hours=6.0))

    assert rig.runs()[0].config.max_limit_wait_hours == 6.0


@pytest.mark.parametrize("given, target", [
    pytest.param(a_rig, RunCard(A1, PREFIX), id="card"),
    pytest.param(a_rig, RunStory(A, PREFIX), id="story"),
    pytest.param(a_milestone_rig, MILESTONE_RUN, id="milestone"),
])
def test_the_limit_wait_reaches_a_detached_run_s_record(given, target):
    rig = given()

    controller(rig).run(start(target, max_limit_wait_hours=6.0, detach=True))

    assert rig.runs()[0].config.max_limit_wait_hours == 6.0


@pytest.mark.parametrize("given, target", [
    pytest.param(a_rig, RunCard(A1, PREFIX), id="card"),
    pytest.param(a_rig, RunStory(A, PREFIX), id="story"),
    pytest.param(a_milestone_rig, MILESTONE_RUN, id="milestone"),
    pytest.param(a_one_milestone_board, RunBoard(), id="board"),
])
def test_the_checker_reaches_the_recorded_run(given, target):
    rig = given()

    controller(rig).run(start(target, checks=CHECK))

    assert rig.runs()[0].config.check == CHECK


@pytest.mark.parametrize("given, target", [
    pytest.param(a_rig, RunCard(A1, PREFIX), id="card"),
    pytest.param(a_rig, RunStory(A, PREFIX), id="story"),
    pytest.param(a_milestone_rig, MILESTONE_RUN, id="milestone"),
])
def test_the_checker_reaches_a_detached_run_s_record(given, target):
    rig = given()

    controller(rig).run(start(target, checks=CHECK, detach=True))

    assert rig.runs()[0].config.check == CHECK


@pytest.mark.parametrize("given, target", [
    pytest.param(a_rig, RunCard(A1, PREFIX), id="card"),
    pytest.param(a_rig, RunStory(A, PREFIX), id="story"),
    pytest.param(a_milestone_rig, MILESTONE_RUN, id="milestone"),
    pytest.param(a_one_milestone_board, RunBoard(), id="board"),
])
def test_a_run_without_a_checker_records_no_check_key(given, target):
    rig = given()

    controller(rig).run(start(target))

    config = rig.runs()[0].config
    assert (config.check, "check" in config.model_dump(mode="json")) == (None, False)


@pytest.mark.parametrize("given, target", [
    pytest.param(a_rig, RunCard(A1, PREFIX), id="card"),
    pytest.param(a_rig, RunStory(A, PREFIX), id="story"),
    pytest.param(a_milestone_rig, MILESTONE_RUN, id="milestone"),
    pytest.param(a_one_milestone_board, RunBoard(), id="board"),
])
def test_the_task_edits_reach_the_recorded_run(given, target):
    rig = given()

    controller(rig).run(start(target, task_edits=EDITS))

    assert rig.runs()[0].config.task_edits == EDITS


@pytest.mark.parametrize("given, target", [
    pytest.param(a_rig, RunCard(A1, PREFIX), id="card"),
    pytest.param(a_rig, RunStory(A, PREFIX), id="story"),
    pytest.param(a_milestone_rig, MILESTONE_RUN, id="milestone"),
])
def test_the_task_edits_reach_a_detached_run_s_record(given, target):
    rig = given()

    controller(rig).run(start(target, task_edits=EDITS, detach=True))

    assert rig.runs()[0].config.task_edits == EDITS


@pytest.mark.parametrize("given, target", [
    pytest.param(a_rig, RunCard(A1, PREFIX), id="card"),
    pytest.param(a_rig, RunStory(A, PREFIX), id="story"),
    pytest.param(a_milestone_rig, MILESTONE_RUN, id="milestone"),
    pytest.param(a_one_milestone_board, RunBoard(), id="board"),
])
def test_a_run_without_task_edits_records_no_task_edits_key(given, target):
    rig = given()

    controller(rig).run(start(target))

    config = rig.runs()[0].config
    assert (config.task_edits, "task_edits" in config.model_dump(mode="json")) == (None, False)


RUN_ONLY = {
    "commands": ("pytest",),
    "allow_no_verification": True,
    "launcher": "bwrap",
    "isolation_warning": "weak",
    "harness_timeout": 60.0,
    "harness_timeouts": {"review": 90.0},
    "checks": CHECK,
    "task_edits": EDITS,
}


@pytest.mark.parametrize("given, target", [
    pytest.param(a_milestone_rig, MILESTONE_RUN, id="milestone"),
    pytest.param(a_rig, RunStory(A, PREFIX), id="story"),
    pytest.param(a_one_milestone_board, RunBoard(), id="board"),
])
def test_a_dry_run_reads_no_run_only_value(given, target):
    plain = controller(given()).run(start(target, dry_run=True))

    loaded = controller(given()).run(start(target, dry_run=True, **RUN_ONLY))

    assert (type(plain), loaded) == (RunPreviewed, plain)


def test_a_dry_run_of_a_claimed_milestone_is_previewed():
    rig = a_claimed_milestone()

    answer = controller(rig).run(start(MILESTONE_RUN, dry_run=True))

    assert (answer, rig.clock.reads) == (RunPreviewed(MILESTONE_PREVIEW), 0)


def test_a_story_dry_run_starts_no_event_loop():
    async def inside_a_loop() -> object:
        return controller(a_rig()).run(start(RunStory(A, PREFIX), dry_run=True))

    assert asyncio.run(inside_a_loop()) == RunPreviewed(STORY_PREVIEW)
