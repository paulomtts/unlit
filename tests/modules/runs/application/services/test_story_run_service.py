import asyncio
import threading
from collections.abc import Callable, Mapping, Sequence
from typing import Any

import pytest

from tests.fakes.edges import NOW, REPO
from tests.fakes.scripted_agent import Garbles, Play
from tests.modules.runs.application.services.milestone_program import HANG_GUARD, Steered, Steering
from tests.modules.runs.application.wired import (
    SPREAD_UUIDS,
    VERIFIED_PROFILE,
    CardSeed,
    Wired,
    a_repository,
    a_tip,
    git,
    wired,
)
from unlit.modules.runs.application.logic.comments import compose_canceled, compose_run_end
from unlit.modules.runs.application.logic.integration_order import integration_branch
from unlit.modules.runs.application.logic.run_id import mint_run_id
from unlit.modules.runs.application.logic.stack_geometry import subtask_branch
from unlit.modules.runs.application.logic.worktree_path import worktree_for
from unlit.modules.runs.contract import CancelRun, ControlRequested
from unlit.modules.runs.domain.census import SubtaskPlan
from unlit.modules.runs.domain.errors import StoryBlockedError
from unlit.modules.runs.domain.models import CheckConfig, Run, RunConfig
from unlit.modules.runs.domain.resume import MILESTONE_WORKFLOW

PREFIX = "m3"
A, A1, A2 = "Story 1", "Story 1 subtask 1", "Story 1 subtask 2"
B, B1 = "Story 2", "Story 2 subtask 1"
GARBLED: Mapping[str, Sequence[Play]] = {"explore": [Garbles("not json")]}
FALLBACK_WARNING = "isolation unavailable: bwrap not found; running direct"
CHECK = CheckConfig(commands=["uv run pytest -q"], max_fixes=3, protected=["tests/x.py"])
EDITS = {"name": "task", "remove": ["validate_plan"]}


class Canceling:
    """A cancel of the held run of `w`, asked once through the real controller; `ask` returns only once the run's stop
    `steer` holds has taken it."""

    def __init__(self, w: Wired, steer: Steering) -> None:
        self.w = w
        self.steer = steer
        self.answers: list[Any] = []
        self.taken = threading.Event()

    def pause(self) -> None:
        self.taken.set()

    def ask(self) -> None:
        if not self.answers:
            self.answers.append(self.w.runs.cancel(CancelRun(run_id(self.w), REPO)))
            self.steer.stop.register(self)
        assert self.taken.wait(HANG_GUARD)


def cancel_before_the_first_subtask_starts(w: Wired, canceling: Canceling, monkeypatch: pytest.MonkeyPatch) -> None:
    """The cancel is taken before any lane starts."""
    real = Steered.supervise

    async def supervise(self: Steered, plan: Any, *, stop: Any, **given: Any) -> Any:
        self.stops.append(stop)
        await asyncio.to_thread(canceling.ask)
        return await real(self, plan, stop=stop, **given)

    monkeypatch.setattr(Steered, "supervise", supervise)


def cancel_as_the_first_subtask_starts(w: Wired, canceling: Canceling, monkeypatch: pytest.MonkeyPatch) -> None:
    """The cancel is taken as the lane reads the first subtask's card, after its check for a stop and before the walk's."""
    board = w.app.ports.runs.board
    real = board.show

    def show(card_id: str, *args: Any, **kwargs: Any) -> Any:
        if card_id == w.ids[A1]:
            canceling.ask()
        return real(card_id, *args, **kwargs)

    monkeypatch.setattr(board, "show", show)


def story_cards(
    story: str | None = None, subtasks: str | None = None, b_blocked_by: Sequence[str] = (),
) -> list[CardSeed]:
    return [
        CardSeed("M"),
        CardSeed(A, parent="M", status=story),
        CardSeed(A1, parent=A, status=subtasks),
        CardSeed(A2, parent=A, blocked_by=[A1], status=subtasks),
        CardSeed(B, parent="M", blocked_by=b_blocked_by),
        CardSeed(B1, parent=B),
    ]


def a_story_board(cards: Sequence[CardSeed], plays: Mapping[str, Sequence[Play]] | None = None) -> Wired:
    a_repository(profile=VERIFIED_PROFILE)
    w = wired(cards=cards, plays=plays, uuids=SPREAD_UUIDS)
    w.fakes.commands.directories.update(str(worktree_for(REPO, branch(w, title))) for title in (A1, A2, B1))
    w.app.ports.runs.records.locate(REPO)
    return w


def branch(w: Wired, title: str) -> str:
    return subtask_branch(PREFIX, SubtaskPlan(w.ids[title], title, "todo"))


def run_id(w: Wired, title: str = A) -> str:
    return mint_run_id(w.ids[title], NOW)


def stored(w: Wired, title: str = A) -> Run:
    run = w.run(run_id(w, title))
    assert run is not None
    return run


def run_story(w: Wired, title: str = A, **overrides: Any) -> dict[str, Any]:
    given: dict[str, Any] = {"commands": ["true"], **overrides}
    return asyncio.run(w.story_runs().run(w.ids[title], root=REPO, base_branch="main", branch_prefix=PREFIX, **given))


def test_a_preflight_refusal_propagates_with_nothing_held_or_driven():
    w = a_story_board(story_cards(b_blocked_by=[A]))

    with pytest.raises(StoryBlockedError):
        run_story(w, B)

    assert (
        w.agent.launches, w.run(run_id(w, B)), w.run(run_id(w, A)), w.app.ports.runs.records.live_lease(run_id(w, B)),
        sorted({len(bodies) for bodies in w.posts().values()}),
    ) == ([], None, None, None, [0])


def test_only_the_selected_storys_subtasks_are_driven_in_order_each_on_the_one_before():
    w = a_story_board(story_cards())

    run_story(w)

    run = stored(w)
    worktrees = [worktree_for(REPO, branch(w, title)) for title in (A1, A2)]
    assert (
        [story.card_id for story in run.stories],
        [row.card_id for row in run.stories[0].subtasks],
        [row.base_branch for row in run.stories[0].subtasks],
        list(dict.fromkeys(launch.cwd for launch in w.agent.launches)),
    ) == ([w.ids[A]], [w.ids[A1], w.ids[A2]], ["main", branch(w, A1)], worktrees)


def test_a_clean_story_run_reports_and_records_a_milestone_run_without_integrate():
    w = a_story_board(story_cards())

    report = run_story(w)

    run = stored(w)
    assert list(report.items()) == [
        ("done", True),
        ("run_id", run_id(w)),
        ("levels", [{"level": 0, "stories": [w.ids[A]]}]),
        ("completed", [w.ids[A1], w.ids[A2]]),
        ("tips", [{"story": w.ids[A], "tip": branch(w, A2)}]),
        ("warnings", []),
    ]
    assert (
        run.status, run.workflow, run.milestone_id, run.config.story_id, run.config.max_concurrent_stories,
        w.statuses(), w.app.ports.runs.records.live_lease(run_id(w)),
        git(REPO, "branch", "--list", integration_branch(PREFIX)),
    ) == (
        "done", MILESTONE_WORKFLOW, w.ids["M"], w.ids[A], 1,
        {"M": "in_progress", A: "done", A1: "done", A2: "done", B: "todo", B1: "todo"}, None, "",
    )


@pytest.mark.parametrize("story_status, subtask_status, tipped", [
    pytest.param("todo", "done", [(A, A2)], id="finished"),
    pytest.param("canceled", "todo", [], id="out-of-play"),
])
def test_a_story_with_nothing_to_run_drives_nothing_and_is_recorded_done(story_status, subtask_status, tipped):
    w = a_story_board(story_cards(story=story_status, subtasks=subtask_status))

    report = run_story(w)

    run = stored(w)
    assert (
        report["done"], report["levels"], report["completed"], report["tips"], w.agent.launches, run.status,
        run.config.story_id,
    ) == (
        True, [], [], [{"story": w.ids[story], "tip": branch(w, tip)} for story, tip in tipped], [], "done", w.ids[A],
    )


def test_behind_a_done_blocker_the_report_names_only_its_own_story_and_roots_on_the_blockers_tip():
    w = a_story_board(story_cards(story="done", subtasks="done", b_blocked_by=[A]))
    a_tip(branch(w, A2))

    report = run_story(w, B)

    run = stored(w, B)
    assert (
        [story.card_id for story in run.stories],
        [(row.card_id, row.base_branch) for row in run.stories[0].subtasks],
        report["levels"], report["tips"], report["completed"],
    ) == (
        [w.ids[B]],
        [(w.ids[B1], branch(w, A2))],
        [{"level": 0, "stories": [w.ids[B]]}], [{"story": w.ids[B], "tip": branch(w, B1)}], [w.ids[B1]],
    )


def test_behind_a_blocker_left_in_progress_with_every_subtask_done_the_blocker_is_rolled_up_and_stacked_on():
    w = a_story_board(story_cards(story="in_progress", subtasks="done", b_blocked_by=[A]))
    a_tip(branch(w, A2))

    report = run_story(w, B)

    run = stored(w, B)
    assert (
        report["done"], [(row.card_id, row.base_branch) for row in run.stories[0].subtasks], w.statuses(),
    ) == (
        True,
        [(w.ids[B1], branch(w, A2))],
        {"M": "done", A: "done", A1: "done", A2: "done", B: "done", B1: "done"},
    )


def test_behind_a_blocker_left_in_progress_whose_last_branch_is_not_local_the_run_is_refused():
    w = a_story_board(story_cards(story="in_progress", subtasks="done", b_blocked_by=[A]))

    with pytest.raises(StoryBlockedError) as raised:
        run_story(w, B)

    assert (
        raised.value.blockers, f"branch {branch(w, A2)} is not a local branch" in str(raised.value), w.agent.launches,
        w.run(run_id(w, B)), w.statuses()[A],
    ) == ((w.ids[A],), True, [], None, "in_progress")


def test_behind_a_done_blocker_already_merged_into_the_base_the_story_roots_on_the_base():
    w = a_story_board(story_cards(story="done", subtasks="done", b_blocked_by=[A]))
    git(REPO, "merge", "-q", "--no-ff", "-m", "merge the blocker", a_tip(branch(w, A2)))
    git(REPO, "commit", "-q", "--allow-empty", "-m", "a later fix round")

    run_story(w, B)

    assert [(row.card_id, row.base_branch) for row in stored(w, B).stories[0].subtasks] == [(w.ids[B1], "main")]


def test_behind_a_blocker_left_in_progress_already_merged_into_the_base_the_story_roots_on_the_base_and_the_card_stays():
    w = a_story_board(story_cards(story="in_progress", subtasks="done", b_blocked_by=[A]))
    git(REPO, "merge", "-q", "--no-ff", "-m", "merge the blocker", a_tip(branch(w, A2)))

    run_story(w, B)

    assert (
        [(row.card_id, row.base_branch) for row in stored(w, B).stories[0].subtasks], w.statuses()[A],
    ) == ([(w.ids[B1], "main")], "in_progress")


@pytest.mark.parametrize("overrides, config", [
    pytest.param({}, {}, id="defaults"),
    pytest.param({"launcher": "bwrap", "isolation_warning": FALLBACK_WARNING},
                 {"launcher": "bwrap", "isolation_warning": FALLBACK_WARNING}, id="launcher-and-warning"),
    pytest.param({"harness_timeout": 600.0, "harness_timeouts": {"review": 900.0}},
                 {"harness_timeout": 600.0, "harness_timeouts": {"review": 900.0}}, id="harness-timeouts"),
    pytest.param({"max_limit_wait_hours": 6.0}, {"max_limit_wait_hours": 6.0}, id="max-limit-wait"),
    pytest.param({"checks": CHECK}, {"check": CHECK}, id="checker"),
    pytest.param({"task_edits": EDITS}, {"task_edits": EDITS}, id="task-edits"),
])
def test_the_supervisor_is_built_once_from_the_recorded_started_run_row(overrides, config):
    w = a_story_board(story_cards(), plays=GARBLED)

    run_story(w, **overrides)

    run = stored(w)
    assert (run.config, run.milestone_id, run.branch_prefix, run.base_branch, run.started_at, run.status) == (
        RunConfig(max_concurrent_stories=1, story_id=w.ids[A], verify=["true"], **{"max_limit_wait_hours": 0.0, **config}),
        w.ids["M"], PREFIX, "main", NOW, "escalated",
    )


def test_commands_given_as_a_list_reach_the_lanes_as_a_tuple_and_the_run_row_as_a_list():
    w = a_story_board(story_cards(), plays=GARBLED)

    run_story(w, commands=["pytest", "ruff check"], allow_no_verification=True)

    config = stored(w).config
    brief = w.agent.launches[0].brief.read_text(encoding="utf-8")
    assert (config.verify, config.allow_no_verification, '## verification\n[\n  "pytest",\n  "ruff check"\n]' in brief) == (
        ["pytest", "ruff check"], True, True,
    )


@pytest.mark.parametrize("cancel, parked, warned", [
    pytest.param(cancel_before_the_first_subtask_starts, None, False, id="before-it-starts"),
    pytest.param(cancel_as_the_first_subtask_starts, "worktree", True, id="as-it-starts"),
])
def test_a_cancel_during_the_first_subtask_records_canceled_and_comments_the_parked_subtask(
    cancel: Callable[[Wired, Canceling, pytest.MonkeyPatch], None], parked: str | None, warned: bool,
    monkeypatch: pytest.MonkeyPatch,
):
    w = a_story_board(story_cards())
    pre = w.preflights().preflight(w.ids[A], root=REPO, base_branch="main", branch_prefix=PREFIX, commands=["true"])
    steer = Steering(w)
    canceling = Canceling(w, steer)
    engine = w.engine(steer.supervisors)
    cancel(w, canceling, monkeypatch)

    with engine.recorded(pre) as recorded:
        report = asyncio.run(engine.run(pre, recorded, commands=["true"]))

    remarked = f"re-applied the mark 'in_progress' on {w.ids[A1]}: the board said 'todo'"
    relaunch = f"unlit run --story {w.ids[A]} --branch-prefix {PREFIX} --base-branch main"
    canceled = compose_canceled(
        run_id=run_id(w), card_id=w.ids[A1], before_phase=parked, branch=branch(w, A1), relaunch=relaunch,
    )
    run_end = compose_run_end(
        run_id=run_id(w), milestone_id=w.ids["M"], token=recorded.token, payload={**report, "total": 2},
        story_id=w.ids[A], branch_prefix=PREFIX, base_branch="main",
    )
    assert canceling.answers == [ControlRequested({
        "run_id": run_id(w), "command": "cancel", "effective": "cancel", "requested_at": NOW.isoformat(),
        "already_requested": False,
        "message": f"cancel requested for run {run_id(w)}; it stops at its next phase boundary and cannot be resumed",
    })]
    assert list(report.items()) == [
        ("canceled", True),
        ("run_id", run_id(w)),
        ("stopped", [{"story": w.ids[A], "subtask": w.ids[A1], "before_phase": parked}]),
        ("completed", []),
        ("pending", []),
        ("warnings", [remarked] if warned else []),
    ]
    posts = w.posts()
    assert (stored(w).status, w.agent.launches, posts[A1], posts["M"], posts[A2]) == (
        "canceled", [], [canceled.body], [run_end.body], [],
    )
