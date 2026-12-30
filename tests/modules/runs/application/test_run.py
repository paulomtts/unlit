"""Integration: one fresh run of a card, a story, a milestone or the board, answered as a result through the
controller."""

import asyncio
import dataclasses
import os
import sqlite3
from collections.abc import Callable, Sequence
from contextlib import closing
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from tests.fakes.edges import DATA, HERE, REPO, SANDBOX
from tests.fakes.fake_command_runner import a_result
from tests.fakes.scripted_agent import AgentLaunch, Answers, Garbles, Passes
from tests.modules.runs.application.services import milestone_program as program
from tests.modules.runs.application.services.board_seeds import MILESTONE_TITLE, PREFIX, shape_refusal
from tests.modules.runs.application.wired import (
    SPREAD_UUIDS,
    TASK_PHASES,
    CardSeed,
    Wired,
    blocked_into_a_cycle,
    git,
    wired,
)
from tests.modules.runs.graph_works import Killed
from unlit.kernel.logic.project_digest import project_digest
from unlit.modules.runs.application.logic.board_prefix_of import board_prefix_of
from unlit.modules.runs.application.logic.board_stem import board_stem
from unlit.modules.runs.application.logic.claim_keys import card_claim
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
    RunResult,
    RunStory,
    SiblingsUnordered,
    StartRun,
    StoryBlocked,
    StoryNotFound,
    WalkFailed,
    WorkflowStepFailed,
)
from unlit.modules.runs.domain.census import SubtaskPlan
from unlit.modules.runs.domain.errors import BoardLogExistsError, DetachRefusedError
from unlit.modules.runs.domain.models import Run

NOW = datetime(2026, 9, 30, 8, 0, 30, tzinfo=UTC)
OTHER_RUN = "20260930T075900Z-0000beef"
BEAT = NOW - timedelta(seconds=12.9)
WEAK = "isolation: none (bwrap and unshare are unavailable): agents can signal the engine"
CHECK = CheckConfig(commands=["uv run pytest -q"], max_fixes=3, protected=["tests/x.py"])
EDITS = {"name": "task", "remove": ["validate_plan"]}


def card(n: int) -> str:
    """The id of the `n`th card of a board `wired` makes over `SPREAD_UUIDS`, whose first id the board itself takes."""
    return str(SPREAD_UUIDS[n])


def branch(n: int, title: str, prefix: str = PREFIX) -> str:
    """The branch of the open subtask `title`, the `n`th card of its board, under `prefix`."""
    return subtask_branch(prefix, SubtaskPlan(card(n), title, "todo"))


def open_prefix(branch_prefix: str | None = None) -> str:
    """The prefix a board run given `branch_prefix` derives for `Milestone 901`, the second card of its board."""
    return board_prefix_of(branch_prefix)(CardNode(id=card(2), title="Milestone 901", status="todo"))


def worktree(name: str) -> str:
    return str(worktree_for(REPO, name))


MILESTONE_CARD, STORY_1, STORY_1_FIRST, STORY_1_SECOND, STORY_2, STORY_2_FIRST = (card(n) for n in range(1, 7))
"""The ids of the cards of `a_board`, in order; `card(7)` is the first one it is given after them."""
FIRST_BRANCH, STORY_1_TIP = branch(3, "Story 1 subtask 1"), branch(4, "Story 1 subtask 2")
STORY_2_TIP = branch(6, "Story 2 subtask 1")
M_901, STORY_51, STORY_51_FIRST = card(2), card(3), card(4)
"""The ids of `Milestone 901`, its story and its subtask on the board of `one_open_milestone`."""
CARD_RUN, STORY_RUN, WHOLE_RUN, RUN_901 = (
    mint_run_id(each, NOW) for each in (STORY_1_FIRST, STORY_1, MILESTONE_CARD, M_901)
)
PID = 4242
"""The pid `FakeDetacher` gives a child."""
UNRESOLVED = {"name": "task", "remove": ["no-such-step"]}
"""Task edits the workflow refuses: they remove a step it does not have."""
GIT_LOCK = DATA / "unlit" / "locks" / f"{project_digest(REPO)}.git.lock"
STORE = DATA / "unlit" / "runs.db"
RUNS, BOARDS = DATA / "unlit" / "runs", DATA / "unlit" / "boards"
NO_ORIGIN = SANDBOX / "missing.git"


def tip_901(branch_prefix: str | None = None) -> str:
    return branch(4, "Story 51 subtask 1", open_prefix(branch_prefix))


WORKTREES = [worktree(name) for name in (
    FIRST_BRANCH, STORY_1_TIP, STORY_2_TIP, integration_branch(PREFIX),
    *(name for given in (None, "sprint9") for name in (tip_901(given), integration_branch(open_prefix(given)))),
)]
"""The worktrees a clean run of any row cuts."""


def a_story(title: str, *, under: str = MILESTONE_TITLE, subtasks: int = 1, blocked_by: str | None = None) -> list[CardSeed]:
    """The seeds of the story `title` of the milestone `under`, blocked by the card `blocked_by` names, with its
    subtasks `<title> subtask <k>`, each blocked by the one before it."""
    return [
        CardSeed(title, parent=under, blocked_by=[] if blocked_by is None else [blocked_by]),
        *(CardSeed(f"{title} subtask {k}", parent=title, blocked_by=[f"{title} subtask {k - 1}"] if k > 1 else [])
          for k in range(1, subtasks + 1)),
    ]


def boarded(*seeds: CardSeed, now: datetime = NOW, directories: Sequence[str] = WORKTREES) -> Wired:
    """The program at `now` over `REPO` with the milestone `MILESTONE_TITLE` and then `seeds` on its board, each card
    with its own short id, and the worktrees `directories` held (`WORKTREES` unless given); `REPO` is located."""
    w = wired(cards=[CardSeed(MILESTONE_TITLE), *seeds], uuids=SPREAD_UUIDS, directories=directories, now=now)
    w.app.ports.runs.records.locate(REPO)
    return w


def a_board(*seeds: CardSeed, now: datetime = NOW) -> Wired:
    """`boarded` with `Story 1` of two subtasks and `Story 2` of one, then `seeds`."""
    return boarded(*a_story("Story 1", subtasks=2), *a_story("Story 2"), *seeds, now=now)


def a_milestone(n: int, story: int, blocked_by: Sequence[str] = ()) -> list[CardSeed]:
    """The seeds of `Milestone <n>`, blocked by the milestones `blocked_by` names, with `Story <story>` and its one
    subtask."""
    return [
        CardSeed(f"Milestone {n}", blocked_by=blocked_by), *a_story(f"Story {story}", under=f"Milestone {n}"),
    ]


def one_open_milestone() -> Wired:
    """`MILESTONE_TITLE` with no story, so nothing of it is open, and `Milestone 901`."""
    return boarded(*a_milestone(901, 51))


def held_by(run_id: str, *claims: str) -> Callable[[], Wired]:
    """`a_board` at `NOW` with the run `run_id` live in this process on the cards `claims`, its last heartbeat at
    `BEAT`."""

    def given() -> Wired:
        w = a_board(now=BEAT)
        records = w.app.ports.runs.records
        with records.hold(run_id, tuple(card_claim(each) for each in claims)) as token:
            records.hand_off(token)
        w.fakes.clock.advance((NOW - BEAT).total_seconds())
        return w

    return given


def stories_in_a_cycle() -> Wired:
    w = a_board(*a_story("Story 3"), *a_story("Story 4", blocked_by="Story 3"))
    blocked_into_a_cycle(w, "Story 3", "Story 4")
    return w


def milestones_in_a_cycle() -> Wired:
    w = boarded(*a_milestone(901, 51), *a_milestone(902, 52, ["Milestone 901"]))
    blocked_into_a_cycle(w, "Milestone 901", "Milestone 902")
    return w


def a_store_of_a_newer_unlit() -> Wired:
    w = a_board()
    with closing(sqlite3.connect(STORE)) as connection:
        connection.execute("PRAGMA user_version = 1000")
    return w


def a_git_lock_that_is_refused() -> Wired:
    """`a_board` with a folder where `REPO`'s git lock file goes, so no take of it succeeds."""
    w = a_board()
    GIT_LOCK.unlink(missing_ok=True)
    GIT_LOCK.mkdir(parents=True)
    return w


def an_origin_that_is_gone() -> Wired:
    w = a_board()
    git(REPO, "remote", "add", "origin", str(NO_ORIGIN))
    return w


def asked(target: RunCard | RunStory | RunMilestone | RunBoard, **changes: object) -> StartRun:
    """A run of `target` in `REPO` from `main`, verified by `true`, its fields updated with `changes`."""
    given: dict[str, object] = {"root": REPO, "base_branch": "main", "commands": ("true",)}
    given.update(changes)
    return StartRun(target, **given)


CARD, STORY = RunCard(STORY_1_FIRST, PREFIX), RunStory(STORY_1, PREFIX)
WHOLE = RunMilestone(MILESTONE_CARD, PREFIX)
NOTHING_OPEN = {"ok": True, "board": True, "levels": [], "milestones": [], "changes": []}
CARD_REPORT = {
    "run_id": CARD_RUN,
    "card_id": STORY_1_FIRST,
    "story_id": STORY_1,
    "branch": FIRST_BRANCH,
    "base_branch": "main",
    "worktree": worktree(FIRST_BRANCH),
    "status": "done",
    "failed_phase": None,
    "detail": None,
    "skipped": [],
    "warnings": [],
}
STORY_REPORT = {
    "done": True,
    "run_id": STORY_RUN,
    "levels": [{"level": 0, "stories": [STORY_1]}],
    "completed": [STORY_1_FIRST, STORY_1_SECOND],
    "tips": [{"story": STORY_1, "tip": STORY_1_TIP}],
    "warnings": [],
}
MILESTONE_REPORT = {
    "done": True,
    "run_id": WHOLE_RUN,
    "levels": [{"level": 0, "stories": [STORY_1, STORY_2]}],
    "completed": [STORY_1_FIRST, STORY_1_SECOND, STORY_2_FIRST],
    "tips": [{"story": STORY_1, "tip": STORY_1_TIP}, {"story": STORY_2, "tip": STORY_2_TIP}],
    "warnings": [],
    "integrated": {
        "branch": integration_branch(PREFIX), "worktree": worktree(integration_branch(PREFIX)),
        "merged": [STORY_1, STORY_2], "resolved": [STORY_2],
    },
}
"""The report of a clean run of `a_board`'s milestone: the agents of both stories write `IMPLEMENTATION.md`, so the
resolver finishes the merge of `Story 2`."""


def board_report(branch_prefix: str | None = None) -> dict[str, object]:
    """The report of a clean board run of `one_open_milestone`, given `branch_prefix`."""
    integration = integration_branch(open_prefix(branch_prefix))
    return {
        "ok": True,
        "board": True,
        "levels": [{"level": 0, "milestones": [M_901]}],
        "milestones": [{
            "milestone_id": M_901,
            "status": "done",
            "done": True,
            "run_id": RUN_901,
            "levels": [{"level": 0, "stories": [STORY_51]}],
            "completed": [STORY_51_FIRST],
            "tips": [{"story": STORY_51, "tip": tip_901(branch_prefix)}],
            "warnings": [],
            "integrated": {
                "branch": integration, "worktree": worktree(integration), "merged": [STORY_51], "resolved": [],
            },
        }],
        "changes": [],
    }


def subtask_row(card_id: str, title: str, name: str, base: str) -> dict[str, str]:
    return {"id": card_id, "title": title, "status": "todo", "branch": name, "base": base}


STORY_1_ROW = {"story": STORY_1, "title": "Story 1", "root": "main", "subtasks": [
    subtask_row(STORY_1_FIRST, "Story 1 subtask 1", FIRST_BRANCH, "main"),
    subtask_row(STORY_1_SECOND, "Story 1 subtask 2", STORY_1_TIP, FIRST_BRANCH),
]}
STORY_2_ROW = {"story": STORY_2, "title": "Story 2", "root": "main", "subtasks": [
    subtask_row(STORY_2_FIRST, "Story 2 subtask 1", STORY_2_TIP, "main"),
]}
STORY_51_ROW = {"story": STORY_51, "title": "Story 51", "root": "main", "subtasks": [
    subtask_row(STORY_51_FIRST, "Story 51 subtask 1", tip_901(), "main"),
]}


def a_plan(*rows: dict[str, object], integrate: dict[str, object] | None) -> dict[str, object]:
    """The preview of one level holding the stories `rows`, one at a time, then `integrate`."""
    return {
        "max_concurrent": 1, "levels": [{"level": 0, "concurrent": 1, "stories": list(rows)}], "already_done": [],
        "integrate": integrate,
    }


def integrating(prefix: str, *tips: tuple[str, str]) -> dict[str, object]:
    """The integrate step of a preview under `prefix`, merging each `(story, tip)` of `tips` in order."""
    name = integration_branch(prefix)
    return {"branch": name, "worktree": worktree(name), "order": [{"story": story, "tip": tip} for story, tip in tips]}


STORY_PLAN = a_plan(STORY_1_ROW, integrate=None)
MILESTONE_PLAN = a_plan(
    STORY_1_ROW, STORY_2_ROW, integrate=integrating(PREFIX, (STORY_1, STORY_1_TIP), (STORY_2, STORY_2_TIP)),
)
BOARD_PLAN = {
    "board": True,
    "max_concurrent": 1,
    "levels": [{"level": 0, "milestones": [{
        "milestone_id": M_901, "title": "Milestone 901", "branch_prefix": open_prefix(), "base_branch": "main",
        "plan": a_plan(STORY_51_ROW, integrate=integrating(open_prefix(), (STORY_51, tip_901()))),
    }]}],
}


def hand_off(run_id: str) -> dict[str, object]:
    return {"run_id": run_id, "pid": PID, "log": str(DATA / "unlit" / "runs" / run_id / "run.log"), "detached": True}


def board_hand_off(*levels: dict[str, object]) -> dict[str, object]:
    files = DATA / "unlit" / "boards" / board_stem(NOW, REPO)
    return {
        "board": True, "detached": True, "pid": PID, "log": f"{files}.log", "report": f"{files}.report.json",
        "levels": list(levels),
    }


DETACHED_DRY_RUN = "a dry run writes nothing and cannot be detached"
CARD_DRY_RUN = "a dry run previews a milestone, a story or the board and does not apply to a card"
NO_BOARD = f"no registered project at or above {REPO}; run `unlit init` there"


def driven(card_id: str) -> str:
    """The refusal of a run whose card `card_id` `OTHER_RUN` claims."""
    return (
        f"card {card_id} is being driven by run {OTHER_RUN} (pid {os.getpid()} on {HERE}, heartbeat 12s ago); wait for"
        f" it, or `unlit pause {OTHER_RUN}`"
    )


STILL_RUNNING = (
    f"run {WHOLE_RUN} is still running in pid {os.getpid()} on {HERE} (heartbeat 12s ago); wait for it to exit, or"
    f" `unlit status {WHOLE_RUN}`"
)
BEHIND_STORY_1 = (
    f'story "Story 3" ({card(7)}) is blocked by "Story 1" ({STORY_1}) — run them first, or run the milestone'
)
BEHIND_TWO = (
    f"milestone {card(8)} is blocked by 2 milestones that are not landed ({card(2)}, {card(5)}); a milestone stacks on"
    " at most one: chain them (A <- B <- C)"
)
NO_PARENT = (
    f"card {MILESTONE_CARD} ({MILESTONE_TITLE!r}) has no parent card; `run --card` drives a subtask of a story, and the"
    " story is what every run record is keyed by"
)
A_STORY_CARD = (
    f'card shape: card "Story 1" ({STORY_1}) is a story of milestone "{MILESTONE_TITLE}" ({MILESTONE_CARD}), not a'
    " subtask — `run --card` drives a subtask of a story; run it with `unlit run --story`, or give the card a story for a"
    " parent"
)
UNDER_A_SUBTASK = (
    f'card shape: card "Deep card" ({card(7)}) sits under subtask "Story 1 subtask 1" ({STORY_1_FIRST})'
    " — `run --card` drives a subtask of a story; move the card under a story and run again"
)
NO_SUBTASK = shape_refusal(MILESTONE_CARD, MILESTONE_TITLE, f'story "Story 3" ({card(7)}) has no subtask')
UNCHAINED = shape_refusal(
    MILESTONE_CARD, MILESTONE_TITLE,
    f'subtasks "Story 3 subtask 1" ({card(8)}) and "Story 3 subtask 2" ({card(9)}) of story "Story 3" ({card(7)})'
    " can run at the same time; block one of them by the other so the story is one chain",
)
TOO_DEEP = shape_refusal(
    M_901, "Milestone 901",
    f'card "Deep card" ({card(5)}) sits under subtask "Story 51 subtask 1" ({STORY_51_FIRST})',
)
NEWER_STORE = (
    f"{STORE} has schema version 1000, but this unlit only knows schema version 1: this unlit is older than the database."
    " Upgrade unlit; nothing has been changed"
)
REFUSED_LOCK = f"IsADirectoryError: [Errno 21] Is a directory: '{GIT_LOCK}'"
FAILED_FETCH = (
    f"fatal: '{NO_ORIGIN}' does not appear to be a git repository\nfatal: Could not read from remote repository.\n\nPlease"
    " make sure you have the correct access rights\nand the repository exists."
    f" (argv=['-C', '{REPO}', 'fetch', 'origin'], exit_code=128)"
)
NO_SUCH_STEP = f"remove[0]: names no built-in step; they are: {', '.join(TASK_PHASES)}"
UNRESOLVED_WALK = f"the run's recorded flow no longer resolves: {NO_SUCH_STEP}"
UNRESOLVED_RUN = (
    f"the workflow run '{WHOLE_RUN}' recorded no longer resolves ({NO_SUCH_STEP}); start new work with unlit run --milestone"
)

RUN = [
    pytest.param(a_board, asked(CARD), RunReported(CARD_REPORT), id="a clean card run is reported"),
    pytest.param(a_board, asked(STORY), RunReported(STORY_REPORT), id="a clean story run is reported"),
    pytest.param(a_board, asked(WHOLE), RunReported(MILESTONE_REPORT), id="a clean milestone run is reported"),
    pytest.param(boarded, asked(RunBoard()), RunReported(NOTHING_OPEN), id="a board with nothing open is reported"),
    pytest.param(one_open_milestone, asked(RunBoard()), RunReported(board_report()),
                 id="a board run with one milestone done is reported"),
    pytest.param(a_board, asked(CARD, detach=True), RunDetached(hand_off(CARD_RUN)),
                 id="a detached card run is handed off"),
    pytest.param(a_board, asked(STORY, detach=True), RunDetached(hand_off(STORY_RUN)),
                 id="a detached story run is handed off"),
    pytest.param(a_board, asked(WHOLE, detach=True), RunDetached(hand_off(WHOLE_RUN)),
                 id="a detached milestone run is handed off"),
    pytest.param(one_open_milestone, asked(RunBoard(), detach=True),
                 RunDetached(board_hand_off({"level": 0, "milestones": [M_901]})), id="a detached board run is handed off"),
    pytest.param(boarded, asked(RunBoard(), detach=True), RunDetached(board_hand_off()),
                 id="a detached board with nothing open is handed off"),
    pytest.param(a_board, asked(WHOLE, dry_run=True), RunPreviewed(MILESTONE_PLAN), id="a milestone is previewed"),
    pytest.param(a_board, asked(STORY, dry_run=True), RunPreviewed(STORY_PLAN), id="a story is previewed"),
    pytest.param(one_open_milestone, asked(RunBoard(), dry_run=True), RunPreviewed(BOARD_PLAN), id="a board is previewed"),
    pytest.param(a_board, asked(WHOLE, dry_run=True, detach=True), RunRefused(DETACHED_DRY_RUN),
                 id="a detached dry run is refused"),
    pytest.param(a_board, asked(CARD, dry_run=True), RunRefused(CARD_DRY_RUN), id="a card dry run is refused"),
    pytest.param(a_board, asked(RunStory("no such story", PREFIX)),
                 StoryNotFound('no story card matching "no such story" — stories are: Story 1, Story 2'),
                 id="an unknown story"),
    pytest.param(lambda: a_board(*a_story("Story 3", blocked_by="Story 1")), asked(RunStory(card(7), PREFIX)),
                 StoryBlocked(card(7), (STORY_1,), BEHIND_STORY_1), id="a story behind an open blocker"),
    pytest.param(a_board, asked(RunMilestone("no such milestone", PREFIX)),
                 MilestoneNotFound(f'no milestone card matching "no such milestone" — root cards are: {MILESTONE_TITLE}'),
                 id="an unknown milestone"),
    pytest.param(stories_in_a_cycle, asked(WHOLE),
                 SiblingsUnordered(
                     f"census: 2 card(s) could not be ordered — cyclic blocked_by among siblings: {card(7)}, {card(9)}",
                 ), id="stories that block each other"),
    pytest.param(milestones_in_a_cycle, asked(RunBoard()),
                 BlockerCycle(f"dag: dependency cycle among milestones #{card(2)}, #{card(5)}"),
                 id="milestones that block each other"),
    pytest.param(
        lambda: boarded(
            *a_milestone(901, 51), *a_milestone(902, 52), *a_milestone(903, 53, ["Milestone 901", "Milestone 902"]),
        ),
        asked(RunBoard()), MilestoneBlockers(BEHIND_TWO), id="a milestone behind two open milestones",
    ),
    pytest.param(lambda: a_board(*a_story("Story 3", subtasks=0)), asked(RunStory(card(7), PREFIX)),
                 RunRefused(NO_SUBTASK, "CardShapeError"), id="a misshapen story"),
    pytest.param(lambda: a_board(*a_story("Story 3"), CardSeed("Story 3 subtask 2", parent="Story 3")), asked(WHOLE),
                 RunRefused(UNCHAINED, "CardShapeError"), id="a misshapen milestone"),
    pytest.param(lambda: boarded(*a_milestone(901, 51), CardSeed("Deep card", parent="Story 51 subtask 1")),
                 asked(RunBoard()), RunRefused(TOO_DEEP, "CardShapeError"), id="a misshapen board milestone"),
    pytest.param(a_board, asked(RunMilestone(MILESTONE_CARD, PREFIX, max_concurrent=0)),
                 RunRefused("max_concurrent must be at least 1, got 0"), id="milestone-bound-zero"),
    pytest.param(boarded, asked(RunBoard(), base_branch=""), RunRefused("a board run needs a base branch"),
                 id="board-blank-base"),
    pytest.param(a_board, asked(CARD, root=Path("repo")),
                 RunRefused("preflight needs an absolute root, got PosixPath('repo')"), id="relative-root"),
    pytest.param(a_board, asked(RunCard(MILESTONE_CARD, PREFIX)), ParentlessCard(NO_PARENT), id="a card with no parent"),
    pytest.param(a_board, asked(RunCard(STORY_1, PREFIX)), RunRefused(A_STORY_CARD, "CardShapeError"),
                 id="a card run of a story"),
    pytest.param(lambda: a_board(CardSeed("Deep card", parent="Story 1 subtask 1")), asked(RunCard(card(7), PREFIX)),
                 RunRefused(UNDER_A_SUBTASK, "CardShapeError"), id="a card run of a card below a subtask"),
    pytest.param(held_by(OTHER_RUN, STORY_1_FIRST), asked(CARD),
                 Claimed(card_claim(STORY_1_FIRST), OTHER_RUN, driven(STORY_1_FIRST)), id="a card another run claims"),
    pytest.param(held_by(OTHER_RUN, MILESTONE_CARD), asked(WHOLE),
                 Claimed(card_claim(MILESTONE_CARD), OTHER_RUN, driven(MILESTONE_CARD)),
                 id="a milestone another run claims"),
    pytest.param(held_by(WHOLE_RUN), asked(WHOLE), RunIsLive(WHOLE_RUN, STILL_RUNNING),
                 id="a run another live process holds"),
    pytest.param(wired, asked(WHOLE), BoardFailed(NO_BOARD, "ProjectNotFoundError"), id="a board that is down"),
    pytest.param(a_store_of_a_newer_unlit, asked(WHOLE), RecordsRefused("StoreSchemaError", NEWER_STORE),
                 id="a run store of a newer unlit"),
    pytest.param(a_git_lock_that_is_refused, asked(WHOLE), RepositoryBusy(str(REPO), REFUSED_LOCK),
                 id="a busy repository"),
    pytest.param(an_origin_that_is_gone, asked(WHOLE), WorkflowStepFailed(FAILED_FETCH), id="a failed fetch"),
    pytest.param(a_board, asked(CARD, task_edits=UNRESOLVED), WalkFailed(UNRESOLVED_WALK),
                 id="a card walk whose task edits do not resolve"),
    pytest.param(a_board, asked(WHOLE, task_edits=UNRESOLVED), CheckpointMismatched(UNRESOLVED_RUN),
                 id="a milestone whose task edits do not resolve"),
    pytest.param(one_open_milestone, asked(RunBoard("sprint9")), RunReported(board_report("sprint9")),
                 id="a-board-prefix-is-derived-per-milestone"),
    pytest.param(a_board, asked(CARD, isolation_warning=WEAK), RunReported({**CARD_REPORT, "warnings": [WEAK]}),
                 id="an-isolation-warning-ends-a-reported-run"),
    pytest.param(a_board, asked(CARD, detach=True, isolation_warning=WEAK),
                 RunDetached({**hand_off(CARD_RUN), "warnings": [WEAK]}),
                 id="an-isolation-warning-ends-a-detached-hand-off"),
    pytest.param(a_board, asked(WHOLE, dry_run=True, isolation_warning=WEAK), RunPreviewed(MILESTONE_PLAN),
                 id="a-preview-gets-no-isolation-warning"),
    pytest.param(one_open_milestone, asked(RunBoard(), isolation_warning=WEAK),
                 RunReported({**board_report(), "warnings": [WEAK]}), id="a-board-run-s-warning-is-top-level-only"),
]


@pytest.mark.parametrize("given, when, then", RUN)
def test_run(given: Callable[[], Wired], when: StartRun, then: RunResult):
    assert given().runs.run(when) == then


CARD_TARGET = pytest.param(a_board, CARD, CARD_RUN, id="card")
STORY_TARGET = pytest.param(a_board, STORY, STORY_RUN, id="story")
MILESTONE_TARGET = pytest.param(a_board, WHOLE, WHOLE_RUN, id="milestone")
BOARD_TARGET = pytest.param(one_open_milestone, RunBoard(), RUN_901, id="board")
EVERY_TARGET = [CARD_TARGET, STORY_TARGET, MILESTONE_TARGET, BOARD_TARGET]
"""Each target of a run with the board it runs on and the id of the run it records."""
ONE_RUN_TARGETS = [CARD_TARGET, STORY_TARGET, MILESTONE_TARGET]
"""The targets whose detached run is recorded before the child starts."""


def refused_row(row: str) -> tuple[Callable[[], Wired], StartRun, RunResult]:
    """The values of the row `row` of `RUN`."""
    return next(each.values for each in RUN if each.id == row)


def stored(w: Wired) -> list[str]:
    """Every row and table of `w`'s run store, as SQL."""
    with w.app.run_store.connect() as connection:
        return list(connection.iterdump())


def left_behind(w: Wired) -> tuple[object, ...]:
    """What a run could leave: the run store's rows, the board's statuses and comments, the agent's launches, the
    detached children, the branches of `REPO`, and the files of the runs and boards folders."""
    return (
        stored(w), w.statuses(), w.posts(), list(w.agent.launches), list(w.fakes.detacher.spawns),
        git(REPO, "for-each-ref"), opened(),
    )


def opened() -> list[str]:
    """The files under the runs and the boards folders."""
    return sorted(str(path) for folder in (RUNS, BOARDS) for path in folder.rglob("*"))


def recorded(w: Wired, run_id: str) -> Run:
    run = w.run(run_id)
    assert run is not None
    return run


def checking(w: Wired) -> Wired:
    """`w` with `CHECK`'s command printing a findings document with no finding."""
    w.fakes.commands.answers.append((["uv", "run", "pytest", "-q"], a_result('{"findings": []}')))
    return w


def test_a_base_exception_propagates_from_run():
    w = a_board()
    killed = Killed()
    w.fakes.commands.answers.append((["true"], killed))

    with pytest.raises(Killed) as caught:
        w.runs.run(asked(WHOLE))

    assert caught.value is killed


def test_a_board_run_with_a_failed_milestone_is_still_reported():
    w = one_open_milestone()
    w.agent.plays["review"] = [Answers({"ok": False})]

    answer = w.runs.run(asked(RunBoard()))

    assert (type(answer), answer.report["ok"], answer.report["milestones"][0]["status"]) == (
        RunReported, False, "escalated",
    )


@pytest.mark.parametrize("target, built, launches", [
    pytest.param(RunMilestone, ["a1", "a2", "a3"], 1, id="a milestone run builds it"),
    pytest.param(RunStory, ["a1", "a2"], 0, id="a story run plans once"),
])
def test_a_card_added_while_a_run_runs(target: type[RunMilestone] | type[RunStory], built: list[str], launches: int):
    w = program.a_board(program.a_story("A", "a1", "a2"))
    program.playing(w, calls={
        ("a1", "implement"): lambda: program.joined(w, CardSeed("a3", parent="A", blocked_by=["a2"])),
    })
    given = w.ids["M"] if target is RunMilestone else w.ids["A"]

    answer = w.runs.run(StartRun(target(given, program.PREFIX), root=REPO, base_branch="main", commands=("true",)))

    assert isinstance(answer, RunReported)
    assert (answer.report["completed"], program.phases(w).count(("a3", "implement"))) == (
        [w.ids[title] for title in built], launches,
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
    given, when, then = refused_row(row)
    w = given()

    answer = w.runs.run(dataclasses.replace(when, detach=True))

    assert (answer, opened(), w.fakes.detacher.spawns) == (then, [], [])


def test_an_existing_board_log_is_a_refused_run_naming_its_class():
    w = one_open_milestone()
    log = BOARDS / f"{board_stem(NOW, REPO)}.log"
    log.parent.mkdir(parents=True)
    log.write_text("an earlier board\n", encoding="utf-8")

    answer = w.runs.run(asked(RunBoard(), detach=True))

    assert (answer, log.read_text(encoding="utf-8"), w.fakes.detacher.spawns) == (
        RunRefused(str(BoardLogExistsError(log)), "BoardLogExistsError"), "an earlier board\n", [],
    )


def test_a_refused_detach_propagates_from_run():
    w = a_board()
    w.fakes.detacher.refusal = BlockingIOError(11, "Resource temporarily unavailable")

    with pytest.raises(DetachRefusedError) as caught:
        w.runs.run(asked(CARD, detach=True))

    with w.app.ports.runs.records.hold(CARD_RUN, (card_claim(STORY_1_FIRST),)):
        assert (caught.value.kind, caught.value.message, w.fakes.detacher.signals) == (
            "BlockingIOError", "[Errno 11] Resource temporarily unavailable", [],
        )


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
    given, when, then = refused_row(row)
    w = given()
    before = left_behind(w)

    answer = w.runs.run(dataclasses.replace(when, dry_run=True))

    assert (answer, left_behind(w), GIT_LOCK.exists()) == (then, before, False)


@pytest.mark.parametrize("row", [
    pytest.param("a misshapen milestone", id="a misshapen milestone run records nothing and launches nothing"),
    pytest.param("a misshapen story", id="a misshapen story run records nothing and launches nothing"),
    pytest.param("a misshapen board milestone", id="a misshapen board run records nothing and launches nothing"),
])
def test_a_misshapen_run_records_nothing_and_launches_nothing(row):
    given, when, then = refused_row(row)
    w = given()
    before, reads = left_behind(w), w.fakes.clock.reads

    answer = w.runs.run(when)

    assert (answer, left_behind(w), w.fakes.clock.reads) == (then, before, reads)


@pytest.mark.parametrize("branch_prefix, prefix", [
    pytest.param(None, "milestone-901-00000003", id="the-stem-alone"),
    pytest.param("sprint9", "sprint9-milestone-901-00000003", id="the-prefix-then-the-stem"),
])
def test_a_board_milestone_runs_on_its_stem_or_the_given_prefix_then_its_stem(branch_prefix, prefix):
    answer = one_open_milestone().runs.run(asked(RunBoard(branch_prefix), dry_run=True))

    assert answer.preview["levels"][0]["milestones"][0]["branch_prefix"] == prefix


@pytest.mark.parametrize("given, target, run_id", EVERY_TARGET)
def test_the_limit_wait_reaches_the_recorded_run(given, target, run_id):
    w = given()

    w.runs.run(asked(target, max_limit_wait_hours=6.0))

    run = recorded(w, run_id)
    assert (run.status, run.config.max_limit_wait_hours) == ("done", 6.0)


@pytest.mark.parametrize("given, target, run_id", ONE_RUN_TARGETS)
def test_the_limit_wait_reaches_a_detached_run_s_record(given, target, run_id):
    w = given()

    w.runs.run(asked(target, max_limit_wait_hours=6.0, detach=True))

    run = recorded(w, run_id)
    assert (run.status, run.config.max_limit_wait_hours) == ("started", 6.0)


@pytest.mark.parametrize("given, target, run_id", EVERY_TARGET)
def test_the_checker_reaches_the_recorded_run(given, target, run_id):
    w = checking(given())

    w.runs.run(asked(target, checks=CHECK))

    run = recorded(w, run_id)
    assert (run.status, run.config.check) == ("done", CHECK)


@pytest.mark.parametrize("given, target, run_id", ONE_RUN_TARGETS)
def test_the_checker_reaches_a_detached_run_s_record(given, target, run_id):
    w = given()

    w.runs.run(asked(target, checks=CHECK, detach=True))

    run = recorded(w, run_id)
    assert (run.status, run.config.check) == ("started", CHECK)


@pytest.mark.parametrize("given, target, run_id", EVERY_TARGET)
def test_a_run_without_a_checker_records_no_check_key(given, target, run_id):
    w = given()

    w.runs.run(asked(target))

    config = recorded(w, run_id).config
    assert (config.check, "check" in config.model_dump(mode="json")) == (None, False)


@pytest.mark.parametrize("given, target, run_id", EVERY_TARGET)
def test_the_task_edits_reach_the_recorded_run(given, target, run_id):
    w = given()

    w.runs.run(asked(target, task_edits=EDITS))

    run = recorded(w, run_id)
    assert (run.status, run.config.task_edits) == ("done", EDITS)


@pytest.mark.parametrize("given, target, run_id", ONE_RUN_TARGETS)
def test_the_task_edits_reach_a_detached_run_s_record(given, target, run_id):
    w = given()

    w.runs.run(asked(target, task_edits=EDITS, detach=True))

    run = recorded(w, run_id)
    assert (run.status, run.config.task_edits) == ("started", EDITS)


@pytest.mark.parametrize("given, target, run_id", EVERY_TARGET)
def test_a_run_without_task_edits_records_no_task_edits_key(given, target, run_id):
    w = given()

    w.runs.run(asked(target))

    config = recorded(w, run_id).config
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
    pytest.param(a_board, WHOLE, id="milestone"),
    pytest.param(a_board, STORY, id="story"),
    pytest.param(one_open_milestone, RunBoard(), id="board"),
])
def test_a_dry_run_reads_no_run_only_value(given, target):
    w = given()
    plain = w.runs.run(asked(target, commands=(), dry_run=True))

    loaded = w.runs.run(asked(target, dry_run=True, **RUN_ONLY))

    assert (type(plain), loaded) == (RunPreviewed, plain)


def test_a_dry_run_of_a_claimed_milestone_is_previewed():
    w = held_by(OTHER_RUN, MILESTONE_CARD)()
    before, reads = left_behind(w), w.fakes.clock.reads

    answer = w.runs.run(asked(WHOLE, dry_run=True))

    assert (answer, left_behind(w), w.fakes.clock.reads) == (RunPreviewed(MILESTONE_PLAN), before, reads)


def test_a_story_dry_run_starts_no_event_loop():
    w = a_board()

    async def inside_a_loop() -> RunResult:
        return w.runs.run(asked(STORY, dry_run=True))

    assert asyncio.run(inside_a_loop()) == RunPreviewed(STORY_PLAN)


STORY_A, STORY_A_FIRST, STORY_B, STORY_C = (card(n) for n in (2, 3, 4, 6))
"""The ids of the stories `A`, `B` and `C` of `a_stuck_story`, and of `A`'s one subtask."""
STUCK_LANES = {
    worktree(branch(3, "A subtask 1")): "A",
    worktree(branch(5, "B subtask 1")): "B",
    worktree(branch(7, "C subtask 1")): "C",
    worktree(integration_branch(PREFIX)): "integrate",
}
"""Each worktree a run of `a_stuck_story`'s milestone cuts, with the story whose lane runs in it, or `integrate`."""
STUCK = {"implement": [Garbles("not json"), Passes()]}
"""The plays where the first `implement` launch garbles its result and every later launch passes; a garbled result
escalates its subtask at once."""
UP_TO_IMPLEMENT = TASK_PHASES[:TASK_PHASES.index("implement") + 1]
"""The agent phases of the `task` workflow up to and including `implement`."""
GARBLED_IMPLEMENT = (
    f"{RUNS}/{WHOLE_RUN}/{STORY_A_FIRST}/implement.1/result.json is not valid JSON: Expecting value: line 1 column 1"
    " (char 0)"
)
"""The detail of the escalation of `A subtask 1` at its first `implement`."""


def a_stuck_story() -> Wired:
    """`boarded` with the stories `A`, `B` and `C`, in that order, each of one subtask, `C` blocked by `A`, the
    worktrees of `STUCK_LANES` held, and the agent playing `STUCK`."""
    w = boarded(*a_story("A"), *a_story("B"), *a_story("C", blocked_by="A"), directories=list(STUCK_LANES))
    w.agent.plays = dict(STUCK)
    return w


def lanes_of(launches: Sequence[AgentLaunch]) -> list[tuple[str, str]]:
    """Each launch as `(story, phase)`, the story read from `STUCK_LANES` by the launch's `cwd`; an unknown `cwd` is
    kept as its own text."""
    return [(STUCK_LANES.get(str(launch.cwd), str(launch.cwd)), launch.phase) for launch in launches]


def test_a_stuck_story_stops_alone_and_the_run_ends_when_nothing_can_start():
    w = a_stuck_story()

    answer = w.runs.run(asked(WHOLE))

    run = recorded(w, WHOLE_RUN)
    statuses = w.statuses()
    assert (
        answer, run.status, {story.card_id: story.status for story in run.stories},
        {title: statuses[title] for title in ("A", "B", "C")}, lanes_of(w.agent.launches),
    ) == (
        RunReported({
            "escalated": True, "run_id": WHOLE_RUN, "level": 0, "story": STORY_A, "subtask": STORY_A_FIRST,
            "failed_phase": "implement", "detail": GARBLED_IMPLEMENT, "warnings": [],
        }),
        "escalated",
        {STORY_A: "escalated", STORY_B: "done", STORY_C: "pending"},
        {"A": "in_progress", "B": "done", "C": "blocked"},
        [*(("A", phase) for phase in UP_TO_IMPLEMENT), *(("B", phase) for phase in TASK_PHASES)],
    )
