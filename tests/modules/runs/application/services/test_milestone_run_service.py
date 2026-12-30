import asyncio
import contextlib
import fcntl
import shlex
import shutil
import sqlite3
import subprocess
import threading
from collections.abc import Callable, Iterator, Sequence
from functools import partial
from pathlib import Path
from typing import Any, Literal

import pytest
from typer.testing import CliRunner

from tests.fakes.edges import DATA, REPO
from tests.fakes.fake_command_runner import a_result
from tests.fakes.scripted_agent import Answers, Garbles, Passes
from tests.modules.runs.application.services.milestone_program import (
    BLOCKED,
    BLOCKED_DETAIL,
    BOTH_WRITE,
    CHECK,
    GREEN_SUITE,
    HANG_GUARD,
    INTEGRATED_BRANCH,
    INTEGRATED_WORKTREE,
    NO_FINDINGS,
    PREFIX,
    RED_SUITE,
    CallingAgent,
    DoneClock,
    Held,
    Steering,
    a_board,
    a_leftover_comment,
    a_story,
    base,
    blocked_at_the_review,
    board_lock,
    board_lock_refused,
    branch,
    data_files,
    ended,
    finished,
    followed,
    integrated,
    joined,
    launched,
    lease_rows,
    merged_into_the_integration,
    misreported,
    phases,
    playing,
    posted,
    refused,
    run_id,
    run_rows,
    stored,
    suites,
    tokens,
    two_stories,
    two_stories_and_their_dependent,
    verifying,
    written,
)
from tests.modules.runs.application.wired import (
    TASK_PHASES,
    TEMPLATE,
    CardSeed,
    Wired,
    deleted,
    git,
    marked,
    moved,
    rechained,
    retitled,
    unscripted,
    wired,
)
from tests.modules.runs.graph_works import Killed
from unlit.kernel.stop import Command
from unlit.modules.runs.application.logic.comments import compose_canceled, compose_escalated
from unlit.modules.runs.application.logic.in_hand_comments import (
    compose_canceled_while_running,
    compose_edited_while_running,
)
from unlit.modules.runs.application.logic.stack_geometry import subtask_branch
from unlit.modules.runs.application.logic.worktree_path import worktree_for
from unlit.modules.runs.application.services.milestone_engine_service import SuperviseFactory
from unlit.modules.runs.application.services.plan_watch_service import PlanWatchService
from unlit.modules.runs.application.services.replan_service import BOARD_WAIT_POLLS, ReplanService
from unlit.modules.runs.application.services.run_comment_service import RunCommentService
from unlit.modules.runs.application.services.story_run_service import StoryRunService
from unlit.modules.runs.application.services.supervise_service import SuperviseService
from unlit.modules.runs.contract import CancelRun, ControlRequested, PauseRun
from unlit.modules.runs.domain.census import SubtaskPlan
from unlit.modules.runs.domain.comment import Comment
from unlit.modules.runs.domain.errors import CardShapeError, CheckpointMismatchError, WorkflowStepError
from unlit.modules.runs.domain.models import Run
from unlit.modules.runs.domain.preflight import MilestonePreflight

EDITS = {"name": "task", "remove": ["validate_plan"]}


class Tripwire:
    """An agent registered with a stop: `paused` is set once the stop fires."""

    def __init__(self) -> None:
        self.paused = threading.Event()

    def pause(self) -> None:
        self.paused.set()


def run_of_m(w: Wired) -> dict[str, Any]:
    """What a fresh run of `M` is asked with: `REPO`, `main`, `PREFIX` and the suite `true`."""
    return {"milestone": w.ids.get("M", "M"), "root": REPO, "base_branch": "main", "branch_prefix": PREFIX, "commands": ["true"]}


def run_milestone(
    w: Wired, supervisors: SuperviseFactory | None = None, *, replans: ReplanService | None | Literal["wired"] = "wired",
    **overrides: Any,
) -> dict[str, Any]:
    """The report of a fresh run of `M`, its arguments updated with `overrides`, planned again by `replans`: the replan
    `bootstrap/` builds for `"wired"`, the default; the given replan; or, for `None`, no replan, so the run plans
    once."""
    return w.milestone_runs(supervisors, replans).run(**{**run_of_m(w), **overrides})


def ask(w: Wired, *commands: Command) -> None:
    """Ask each of `commands` of the held run of `M` through the real controller, in order."""
    for command in commands:
        answer = w.runs.cancel(CancelRun(run_id(w), REPO)) if command == "cancel" else w.runs.pause(PauseRun(run_id(w), REPO))
        assert isinstance(answer, ControlRequested), answer


def signaling_a_comment_on(w: Wired, card: str, monkeypatch: pytest.MonkeyPatch) -> threading.Event:
    """An event set when the board of `w` is about to take a comment on `card`, which a lane posts only after it
    recorded what the comment tells."""
    commented = threading.Event()
    board = w.app.ports.runs.board
    real = board.comment_add

    def comment_add(card_id: str, *args: Any, **kwargs: Any) -> Any:
        if card_id == card:
            commented.set()
        return real(card_id, *args, **kwargs)

    monkeypatch.setattr(board, "comment_add", comment_add)
    return commented


def run_asked_at_the_start(w: Wired, *commands: Command) -> dict[str, Any]:
    """The report of a fresh run of `M` that `commands` were asked of after it was recorded and before any lane
    started."""

    def supervisors(run: Run, poster: RunCommentService) -> SuperviseService:
        ask(w, *commands)
        return w.supervisors(run, poster)

    return w.milestone_runs(supervisors).run(**run_of_m(w))


def run_asked_during_a_blocked_review(w: Wired, *commands: Command) -> dict[str, Any]:
    """The report of a fresh run of `M` that `commands` were asked of while the review of `a1`, which leaves a blocker,
    ran; the review ends only once the run's stop holds the last of them."""
    steer = Steering(w)
    tripwire = Tripwire()

    def review() -> None:
        steer.stop.register(tripwire)
        ask(w, *commands)
        assert tripwire.paused.wait(HANG_GUARD)

    playing(w, {"review": [BLOCKED]}, {("a1", "review"): review})
    return run_milestone(w, steer.supervisors)


def run_asked_after_the_last_drive(w: Wired, *commands: Command) -> dict[str, Any]:
    """The report of a fresh run of `M` that `commands` were asked of after the walk of `b1`, the last one, ended and
    before its lane did."""
    w.fakes.clock = DoneClock(w, "b1", partial(ask, w, *commands))
    return run_milestone(w)


def driven(w: Wired) -> list[tuple[str, str]]:
    """Each subtask of `launched` with the branch the store says it is based on."""
    bases = {row.card_id: row.base_branch for story in stored(w).stories for row in story.subtasks}
    return [(title, bases[w.ids[title]]) for title in launched(w)]


def the_base_of_c(w: Wired) -> dict[str, Any]:
    return {"story": w.ids["C"], "branch": base(w, "C"), "blockers": [w.ids["A"], w.ids["B"]]}


def resume_milestone(
    w: Wired, supervisors: SuperviseFactory | None = None, *, run: str | None = None,
    replans: ReplanService | None | Literal["wired"] = "wired", **overrides: Any,
) -> dict[str, Any]:
    """The report of the resume of the run `run`, the run of `M` at `NOW` when none is given, with the suite `true` and
    `overrides`, planned again by `replans`: the replan `bootstrap/` builds for `"wired"`, the default; the given
    replan; or, for `None`, no replan, so the run plans once."""
    given = {"root": REPO, "commands": ["true"], "resume_run_id": run_id(w) if run is None else run, **overrides}
    return w.milestone_runs(supervisors, replans).run(None, **given)


def run_story(w: Wired, title: str, supervisors: SuperviseFactory) -> dict[str, Any]:
    """The report of a fresh run of the story `title`, with the arguments of `run_of_m`."""
    given = {key: value for key, value in run_of_m(w).items() if key != "milestone"}
    return asyncio.run(StoryRunService(w.preflights(), w.engine(supervisors)).run(w.ids[title], **given))


def paused_during(w: Wired, title: str, phase: str) -> None:
    """A fresh run of `M` that a pause stopped while the agent of `phase` worked for the subtask `title`."""
    steer = Steering(w)
    playing(w, calls={(title, phase): lambda: steer.stop.request("pause")})
    assert run_milestone(w, steer.supervisors)["paused"] is True


def updated_by_hand(w: Wired, title: str, *options: str) -> None:
    """The card `title` updated on the board with the `update` options `options`, as a person does; the command
    exits 0."""
    with contextlib.chdir(REPO):
        result = CliRunner().invoke(w.app.cli, ["update", w.ids[title], *options], obj=w.app)
        assert result.exit_code == 0, result.output


def finished_by_hand(w: Wired, *titles: str) -> None:
    """Each of `titles` set `done` on the board, as a person does."""
    for title in titles:
        updated_by_hand(w, title, "--status", "done")


def described(w: Wired, title: str, text: str) -> None:
    """The description of the card `title` set to `text` on the board, as a person does."""
    updated_by_hand(w, title, "--description", text)


def saved_under_another_digest(w: Wired, title: str) -> None:
    """Every checkpoint of the subtask `title` rewritten as saved under a digest no workflow has."""
    with w.app.run_store.connect() as connection:
        connection.execute("UPDATE checkpoints SET digest = 'task-digest-0' WHERE card_id = ?", (w.ids[title],))
        connection.commit()


def board_is_locked() -> bool:
    """Whether someone holds the board's write lock."""
    for lock in DATA.rglob("*.board.lock"):
        with lock.open() as file:
            try:
                fcntl.flock(file, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                return True
    return False


def relaunch(w: Wired) -> str:
    return f"unlit run --milestone {w.ids['M']} --branch-prefix {PREFIX} --base-branch main"


@pytest.mark.parametrize("overrides, message", [
    pytest.param({"max_concurrent": 0}, "max_concurrent must be at least 1, got 0", id="bound-zero"),
    pytest.param({"max_concurrent": -1}, "max_concurrent must be at least 1, got -1", id="bound-negative"),
    pytest.param({"milestone": None}, "a fresh milestone run needs a milestone, a base branch and a branch prefix",
                 id="no-milestone"),
    pytest.param({"base_branch": None}, "a fresh milestone run needs a milestone, a base branch and a branch prefix",
                 id="no-base"),
    pytest.param({"branch_prefix": None}, "a fresh milestone run needs a milestone, a base branch and a branch prefix",
                 id="no-prefix"),
])
def test_a_fresh_run_with_bad_arguments_is_refused_before_anything(overrides, message):
    w = wired()
    before = data_files()

    with pytest.raises(ValueError, match="max_concurrent|a fresh milestone run") as caught:
        run_milestone(w, **overrides)

    assert (str(caught.value), data_files(), w.fakes.clock.reads, w.agent.launches) == (message, before, 0, [])


def test_bad_arguments_are_refused_inside_a_running_loop_without_starting_one():
    w = wired()
    before = data_files()

    async def inside() -> str:
        with pytest.raises(ValueError, match="max_concurrent") as caught:
            run_milestone(w, max_concurrent=0)
        return str(caught.value)

    assert (asyncio.run(inside()), data_files()) == ("max_concurrent must be at least 1, got 0", before)


def test_a_clean_milestone_run_drives_in_order_integrates_and_reports():
    w = two_stories()

    report = run_milestone(w)

    assert list(report.items()) == [
        ("done", True),
        ("run_id", run_id(w)),
        ("levels", [{"level": 0, "stories": [w.ids["A"], w.ids["B"]]}]),
        ("completed", [w.ids["a1"], w.ids["a2"], w.ids["b1"]]),
        ("tips", [{"story": w.ids["A"], "tip": branch(w, "a2")}, {"story": w.ids["B"], "tip": branch(w, "b1")}]),
        ("warnings", []),
        ("integrated", integrated(w, resolved=["B"])),
    ]
    assert driven(w) == [("a1", "main"), ("a2", branch(w, "a1")), ("b1", "main")]
    assert merged_into_the_integration(w) == [branch(w, "a2"), branch(w, "b1")]
    assert list(dict.fromkeys(suites(w))) == [
        str(worktree_for(REPO, name)) for name in (branch(w, "a1"), branch(w, "a2"), branch(w, "b1"), INTEGRATED_BRANCH)
    ]
    assert [(row["id"], row["milestone_id"], row["status"]) for row in written(w, "run_upsert")] == [
        (run_id(w), w.ids["M"], "started"), (run_id(w), w.ids["M"], "done"),
    ]
    assert [(row.get("card_id"), row["status"]) for row in written(w, "run_upsert", "story_upsert")[-2:]] == [
        ("integrate", "done"), (None, "done"),
    ]
    assert w.app.ports.runs.records.live_lease(run_id(w)) is None
    assert w.posts()["M"] == [ended(w, report, total=3)]


@pytest.mark.parametrize("overrides, config, ran", [
    pytest.param({"commands": ["uv run pytest", "uv run ruff check"]},
                 {"verify": ["uv run pytest", "uv run ruff check"], "allow_no_verification": False},
                 {"uv run pytest", "uv run ruff check"}, id="suite"),
    pytest.param({"commands": [], "allow_no_verification": True}, {"verify": [], "allow_no_verification": True}, set(),
                 id="opt-out"),
    pytest.param({"launcher": "bwrap", "isolation_warning": "bwrap is old"},
                 {"launcher": "bwrap", "isolation_warning": "bwrap is old"}, {"true"}, id="launcher"),
    pytest.param({"max_concurrent": 3}, {"max_concurrent_stories": 3}, {"true"}, id="bound"),
    pytest.param({"harness_timeout": 600.0, "harness_timeouts": {"review": 900.0}},
                 {"harness_timeout": 600.0, "harness_timeouts": {"review": 900.0}}, {"true"}, id="harness-timeouts"),
    pytest.param({"max_limit_wait_hours": 6.0}, {"max_limit_wait_hours": 6.0}, {"true"}, id="max-limit-wait"),
    pytest.param({}, {"max_limit_wait_hours": 0.0}, {"true"}, id="max-limit-wait-omitted"),
    pytest.param({"checks": CHECK}, {"check": CHECK.model_dump()}, {"true", "uv run pytest -q"}, id="checker"),
    pytest.param({"task_edits": EDITS}, {"task_edits": EDITS}, {"true"}, id="task-edits"),
])
def test_every_run_input_reaches_the_recorded_run(overrides, config, ran):
    w = a_board(a_story("A", "a1"))
    w.fakes.commands.answers = [NO_FINDINGS]
    w.fakes.commands.passing += [["uv", "run", "pytest"], ["uv", "run", "ruff", "check"]]

    report = run_milestone(w, **overrides)

    started = Run.model_validate(written(w, "run_upsert")[0])
    assert (report.get("done"), started.config.model_dump(include=set(config))) == (True, config)
    assert {shlex.join(argv) for argv, _, _ in w.fakes.commands.calls} == ran


def test_a_run_without_task_edits_records_no_task_edits_key():
    w = a_board(a_story("A", "a1"))

    run_milestone(w)

    assert ["task_edits" in row["config"] for row in written(w, "run_upsert")] == [False, False]
    assert stored(w).config.task_edits is None


def test_a_done_subtask_is_skipped_but_anchors_the_next_and_a_done_story_roots_its_dependent():
    w = a_board(
        a_story("A", "a1", "a2", done=["a1"]),
        a_story("B", "b1", done=["B", "b1"]),
        a_story("C", "c1", blocked_by=["B"]),
    )
    finished(w, "a1", "b1")

    report = run_milestone(w)

    assert (driven(w), report["completed"], report["done"]) == (
        [("a2", branch(w, "a1")), ("c1", branch(w, "b1"))], [w.ids["a2"], w.ids["c1"]], True,
    )
    assert [git(REPO, "show", f"{branch(w, title)}:{parent}.txt") for title, parent in (("a2", "a1"), ("c1", "b1"))] == [
        "a1\n", "b1\n",
    ]


def test_every_drives_warnings_reach_the_report_in_census_order():
    w = a_board(a_story("A", "a1"), a_story("B", "b1"))
    second_done = threading.Event()

    def until_the_second_is_done() -> None:
        assert second_done.wait(HANG_GUARD)

    w.fakes.clock = DoneClock(w, "b1", second_done.set)
    playing(
        w, {"review": [Answers({"plan_hash": "bbbbbbbb"}), Answers({"plan_hash": "aaaaaaaa"})]},
        {("a1", "explore"): until_the_second_is_done},
    )

    report = run_milestone(w, max_concurrent=2)

    assert (report["warnings"], report["completed"]) == (
        [misreported(w, "a1", "aaaaaaaa"), misreported(w, "b1", "bbbbbbbb")], [w.ids["a1"], w.ids["b1"]],
    )


@pytest.mark.parametrize("reviews, walked, level, story", [
    pytest.param([BLOCKED], ["a1"], 0, "A", id="first-level"),
    pytest.param([Passes(), Passes(), BLOCKED], ["a1", "a2", "b1"], 1, "B", id="later-level"),
])
def test_an_escalation_stops_the_run_and_reports_its_level(reviews, walked, level, story):
    w = a_board(a_story("A", "a1", "a2"), a_story("B", "b1", blocked_by=["A"]))
    playing(w, {"review": reviews})

    report = run_milestone(w)

    assert (
        launched(w), report["escalated"], report["level"], report["story"], report["subtask"], report["detail"],
        merged_into_the_integration(w), run_rows(w),
    ) == (walked, True, level, w.ids[story], w.ids[walked[-1]], BLOCKED_DETAIL, [], ["started", "escalated"])


def test_two_escalations_in_one_tick_give_one_primary():
    w = a_board(a_story("A", "a1"), a_story("B", "b1"))
    together = partial(threading.Barrier(2).wait, HANG_GUARD)
    playing(w, {"review": [BLOCKED]}, {("a1", "review"): together, ("b1", "review"): together})

    report = run_milestone(w, max_concurrent=2)

    named = [report["story"], *(each["story"] for each in report["also_escalated"])]
    assert (report["escalated"], sorted(named), len(report["also_escalated"])) == (
        True, [w.ids["A"], w.ids["B"]], 1,
    )


def an_unresolved_conflict(w: Wired) -> None:
    """The resolver finishes the merges of the base of `C` and of `B`, and not the one of `C`."""
    playing(w, {"resolve": [Passes(), Passes(), Garbles("not json")]})


def a_red_final_verification(w: Wired) -> None:
    """The suite fails in its ninth run, the last one of a clean run of `two_stories_and_their_dependent`."""
    verifying(w, *[GREEN_SUITE] * 8, RED_SUITE)


@pytest.mark.parametrize("arrange, story, files", [
    pytest.param(an_unresolved_conflict, "C", [BOTH_WRITE], id="conflict"),
    pytest.param(a_red_final_verification, None, [], id="final-verification"),
])
def test_an_integrate_escalation_is_recorded_reported_and_commented(arrange, story, files):
    w = two_stories_and_their_dependent()
    arrange(w)

    report = run_milestone(w)

    assert (
        report["escalated"], report["phase"], report["story"], report["files"], report["bases"], run_rows(w),
    ) == (True, "integrate", story and w.ids[story], files, [the_base_of_c(w)], ["started", "escalated"])
    assert merged_into_the_integration(w) == [branch(w, title) for title in (["a2", "b1"] if story else ["a2", "b1", "c1"])]
    assert w.posts()["M"] == [ended(w, report, total=4)]


def test_an_integrate_that_raises_propagates_and_the_run_is_never_done():
    w = two_stories()
    INTEGRATED_WORKTREE.parent.mkdir(parents=True)
    INTEGRATED_WORKTREE.write_text("not a worktree\n", encoding="utf-8")

    with pytest.raises(WorkflowStepError, match=f"'{INTEGRATED_WORKTREE}' already exists"):
        run_milestone(w)

    assert (launched(w), run_rows(w), w.posts()["M"], w.app.ports.runs.records.live_lease(run_id(w))) == (
        ["a1", "a2", "b1"], ["started"], [], None,
    )


def test_a_milestone_with_nothing_left_records_done_and_still_integrates():
    w = a_board(a_story("A", "a1", "a2", done=["A", "a1", "a2"]))
    finished(w, "a2")

    report = run_milestone(w)

    assert (
        report["done"], report["levels"], report["completed"], report["integrated"]["merged"], launched(w), run_rows(w),
    ) == (True, [], [], [w.ids["A"]], [], ["started", "done"])
    assert (merged_into_the_integration(w), suites(w)) == ([branch(w, "a2")], [str(INTEGRATED_WORKTREE)])


def test_a_relaunch_after_an_integrate_escalation_retries_integrate():
    w = two_stories()
    verifying(w, *[GREEN_SUITE] * 4, RED_SUITE, GREEN_SUITE)
    first = run_milestone(w)
    w.fakes.clock.advance(60)

    again = run_milestone(w)

    assert (first["escalated"], first["phase"], first["story"]) == (True, "integrate", None)
    assert (again["done"], again["completed"], again["integrated"], again["run_id"] != first["run_id"]) == (
        True, [], integrated(w, resolved=[]), True,
    )
    assert (launched(w), run_rows(w)) == (["a1", "a2", "b1"], ["started", "escalated", "started", "done"])


def test_relaunching_an_integrated_milestone_integrates_again_from_its_tip():
    w = two_stories()
    first = run_milestone(w)
    tip = git(REPO, "rev-parse", INTEGRATED_BRANCH)
    verified = len(suites(w))
    w.fakes.clock.advance(60)

    again = run_milestone(w)

    assert (first["integrated"], again["integrated"]) == (integrated(w, resolved=["B"]), integrated(w, resolved=[]))
    assert (git(REPO, "rev-parse", INTEGRATED_BRANCH), suites(w)[verified:]) == (tip, [str(INTEGRATED_WORKTREE)])
    assert run_rows(w) == ["started", "done"] * 2


def test_a_lane_that_escalates_after_building_its_base_still_lists_it():
    w = two_stories_and_their_dependent()
    playing(w, {"review": [Passes(), Passes(), Passes(), BLOCKED]})

    report = run_milestone(w)

    assert (report["escalated"], report["story"], report["bases"], merged_into_the_integration(w)) == (
        True, w.ids["C"], [the_base_of_c(w)], [],
    )
    assert suites(w)[-1] == str(worktree_for(REPO, base(w, "C")))


@pytest.mark.parametrize("run, commands, status, shape, walked", [
    pytest.param(run_asked_at_the_start, ["pause"], "stopped", {"paused": True}, [], id="pause"),
    pytest.param(run_asked_after_the_last_drive, ["pause"], "stopped", {"paused": True, "stopped": []},
                 ["a1", "a2", "b1"], id="pause-after-last-lane"),
    pytest.param(run_asked_at_the_start, ["cancel"], "canceled", {"canceled": True}, [], id="cancel"),
    pytest.param(run_asked_at_the_start, ["pause", "cancel"], "canceled", {"canceled": True}, [],
                 id="cancel-after-pause"),
    pytest.param(run_asked_during_a_blocked_review, ["pause"], "escalated", {"escalated": True, "control": "pause"},
                 ["a1"], id="escalation-under-pause"),
    pytest.param(run_asked_during_a_blocked_review, ["cancel"], "canceled", {"canceled": True}, ["a1"],
                 id="cancel-with-an-escalated-lane"),
])
def test_a_pause_or_cancel_ends_the_run_before_integrate(run, commands, status, shape, walked):
    w = two_stories()

    report = run(w, *commands)

    assert ({key: report.get(key) for key in shape}, launched(w), run_rows(w)) == (shape, walked, ["started", status])
    assert ("integrated" in report, merged_into_the_integration(w)) == (False, [])
    assert w.posts()["M"] == [ended(w, report, total=3)]


def test_a_cancel_with_an_escalated_lane_lists_its_escalation():
    w = two_stories()

    report = run_asked_during_a_blocked_review(w, "cancel")

    assert report["escalations"] == [
        {"level": 0, "story": w.ids["A"], "subtask": w.ids["a1"], "failed_phase": "review", "detail": BLOCKED_DETAIL},
    ]


def test_a_lane_crash_after_a_pause_propagates_releases_and_records_neither():
    w = two_stories()
    steer = Steering(w)

    def crashing() -> None:
        steer.stop.request("pause")
        raise Killed()

    playing(w, calls={("a1", "implement"): crashing})

    with pytest.raises(Killed):
        run_milestone(w, steer.supervisors)

    assert (run_rows(w), stored(w).status, w.posts()["M"], w.app.ports.runs.records.live_lease(run_id(w))) == (
        ["started"], "started", [], None,
    )
    assert (steer.stop.requested, launched(w), merged_into_the_integration(w)) == ("pause", ["a1"], [])


def a_parked_story() -> tuple[Wired, Steering]:
    """One story whose first subtask a cancel parks before `mark_validated`."""
    w = a_board(a_story("A", "a1", "a2"))
    return w, a_cancel_during_the_plan_check(w)


def a_parked_lane_and_a_waiting_one() -> tuple[Wired, Steering]:
    """Two stories, the first subtask of the first parked before `mark_validated` by a cancel."""
    w = two_stories()
    return w, a_cancel_during_the_plan_check(w)


def a_cancel_during_the_plan_check(w: Wired) -> Steering:
    steer = Steering(w)
    playing(w, calls={("a1", "validate_plan"): lambda: steer.stop.request("cancel")})
    return steer


def a_parked_lane_beside_an_escalated_one() -> tuple[Wired, Steering]:
    """Two stories side by side: the review of `a1` leaves a blocker while a cancel is asked, and `b1`, its implementer
    still running then, is parked before `review`."""
    w = two_stories()
    steer = Steering(w)
    b1_works, canceled = threading.Event(), threading.Event()

    def review() -> None:
        assert b1_works.wait(HANG_GUARD)
        steer.stop.request("cancel")
        canceled.set()

    def implement() -> None:
        b1_works.set()
        assert canceled.wait(HANG_GUARD)

    playing(w, {"review": [BLOCKED]}, {("a1", "review"): review, ("b1", "implement"): implement})
    return w, steer


def canceled_on(title: str, before_phase: str | None) -> Callable[[Wired], Comment]:
    return lambda w: compose_canceled(
        run_id=run_id(w), card_id=w.ids[title], before_phase=before_phase, branch=branch(w, title), relaunch=relaunch(w),
    )


def escalated_on(title: str) -> Callable[[Wired], Comment]:
    return lambda w: compose_escalated(
        run_id=run_id(w), card_id=w.ids[title], token=tokens(w)[-1], failed_phase="review", detail=BLOCKED_DETAIL,
        reason="b1",
    )


@pytest.mark.parametrize("given, bound, total, comments", [
    pytest.param(a_parked_story, 1, 2, [canceled_on("a1", "mark_validated")], id="parked"),
    pytest.param(a_parked_lane_beside_an_escalated_one, 2, 3, [escalated_on("a1"), canceled_on("b1", "review")],
                 id="beside-an-escalated-lane"),
    pytest.param(a_parked_lane_and_a_waiting_one, 1, 3, [canceled_on("a1", "mark_validated"), canceled_on("b1", None)],
                 id="waiting-for-a-slot"),
])
def test_a_cancel_comments_each_parked_subtask_and_the_milestone(given, bound, total, comments):
    w, steer = given()

    report = run_milestone(w, steer.supervisors, max_concurrent=bound)

    assert (report["canceled"], stored(w).status) == (True, "canceled")
    assert posted(w) == [
        *((comment.card_id, comment.body) for comment in (compose(w) for compose in comments)),
        (w.ids["M"], ended(w, report, total=total)),
    ]


def test_a_cancel_whose_comments_the_board_refuses_is_still_canceled_with_warnings():
    w = a_board(a_story("A", "a1", "a2"))
    steer = Steering(w)

    def cancel_with_the_board_refused() -> None:
        board_lock_refused(w)
        steer.stop.request("cancel")

    playing(w, calls={("a1", "validate_plan"): cancel_with_the_board_refused})

    report = run_milestone(w, steer.supervisors)

    assert (report["canceled"], stored(w).status, posted(w), report["warnings"]) == (True, "canceled", [], [
        refused(canceled_on("a1", "mark_validated")(w).key, w.ids["a1"]),
        refused(f"{run_id(w)}/{w.ids['M']}/run-end:{tokens(w)[-1]}", w.ids["M"]),
    ])


def test_a_board_that_is_down_changes_only_warnings_and_a_relaunch_posts_the_rows():
    w = two_stories()
    board_lock_refused(w)
    first = run_milestone(w)
    while_down = posted(w)
    board_lock().rmdir()
    w.fakes.clock.advance(60)

    again = run_milestone(w)

    order = [w.ids[title] for title in ("a1", "a2", "b1", "M")]
    assert {**first, "warnings": []} == {
        "done": True, "run_id": run_id(w), "levels": [{"level": 0, "stories": [w.ids["A"], w.ids["B"]]}],
        "completed": order[:3],
        "tips": [{"story": w.ids["A"], "tip": branch(w, "a2")}, {"story": w.ids["B"], "tip": branch(w, "b1")}],
        "warnings": [], "integrated": integrated(w, resolved=["B"]),
    }
    assert [warning for warning in first["warnings"] if warning.startswith("board comment")] == [
        refused(f"{run_id(w)}/{card}/{event}", card)
        for card, event in zip(order, ["done", "done", "done", f"run-end:{tokens(w)[0]}"], strict=True)
    ]
    assert (while_down, again["escalated"], again["warnings"]) == ([], True, [])
    assert [card for card, _body in posted(w)] == [*order, *order]


def test_the_engine_runs_under_the_recorded_stages_token():
    w = two_stories()
    posters: list[tuple[str, str, str]] = []
    leases: list[tuple] = []

    def supervisors(run: Run, poster: RunCommentService) -> SuperviseService:
        posters.append((run.id, poster.run_id, poster.token))
        return w.supervisors(run, poster)

    launches = [("a1", "explore"), ("a2", "explore"), ("b1", "explore"), ("B", "resolve")]
    playing(w, calls=dict.fromkeys(launches, lambda: leases.extend(lease_rows(w))))

    report = run_milestone(w, supervisors)

    [token] = tokens(w)
    assert (posters, leases, lease_rows(w), report["run_id"]) == (
        [(run_id(w), run_id(w), token)], [*[(run_id(w), token, 1)] * 3, (run_id(w), token, 0)], [], run_id(w),
    )
    assert w.posts()["M"] == [ended(w, report, total=3)]


def test_the_lanes_share_the_callers_slots():
    w = two_stories()
    seen: list[bool] = []
    slots = asyncio.Semaphore(1)
    playing(w, calls={(title, "explore"): lambda: seen.append(slots.locked()) for title in ("a1", "a2", "b1")})

    report = asyncio.run(w.milestone_runs().run_async(**run_of_m(w), max_concurrent=3, slots=slots))

    assert (report["done"], seen, stored(w).config.max_concurrent_stories, slots.locked()) == (
        True, [True, True, True], 3, False,
    )


def test_a_lane_escalation_comments_its_subtask_and_its_sibling_runs_to_done(monkeypatch):
    w = two_stories()
    b1_works = threading.Event()
    a_commented = signaling_a_comment_on(w, w.ids["a1"], monkeypatch)

    def review() -> None:
        assert b1_works.wait(HANG_GUARD)

    def b1_review() -> None:
        assert a_commented.wait(HANG_GUARD)

    playing(
        w, {"review": [BLOCKED, Passes()]},
        {("a1", "review"): review, ("b1", "implement"): b1_works.set, ("b1", "review"): b1_review},
    )

    report = run_milestone(w, max_concurrent=2)

    end = ended(w, report, total=3)
    escalation = escalated_on("a1")(w)
    comments = posted(w)
    [b1_done] = [body for card, body in comments[:-1] if card == w.ids["b1"]]
    assert (report["escalated"], "stopped" in report, sorted(launched(w))) == (True, False, ["a1", "b1"])
    assert [phase for title, phase in phases(w) if title == "b1"] == list(TASK_PHASES)
    assert comments[-1] == (w.ids["M"], end)
    assert sorted(card for card, _ in comments[:-1]) == sorted([w.ids["a1"], w.ids["b1"]])
    assert (escalation.card_id, escalation.body) in comments[:-1]
    assert b1_done.splitlines()[:2] == [f"unlit · done · run {run_id(w)}", f"branch: {branch(w, 'b1')}"]
    assert not [line for line in end.splitlines() if line.startswith("parked:")]


def test_a_resume_reuses_the_recorded_settings_and_hands_each_open_checkpoint_on():
    w = two_stories()
    paused_during(w, "a1", "implement")
    playing(w)

    report = resume_milestone(w, base_branch="trunk", branch_prefix="other", max_concurrent=0)

    recorded = stored(w)
    assert (recorded.base_branch, recorded.branch_prefix, recorded.config.max_concurrent_stories) == ("main", PREFIX, 1)
    assert (phases(w), report["resumed"], report["done"]) == (
        [("a1", "review"), *((title, phase) for title in ("a2", "b1") for phase in TASK_PHASES), ("B", "resolve")],
        True, True,
    )


def test_a_resume_hands_its_launcher_and_warning_to_the_preflight():
    w = two_stories()
    paused_during(w, "a1", "implement")
    before = stored(w).config

    resume_milestone(w, launcher="bwrap", isolation_warning="bwrap is old")

    after = stored(w).config
    assert [(config.launcher, config.isolation_warning) for config in (before, after)] == [
        ("direct", None), ("bwrap", "bwrap is old"),
    ]


def test_a_resume_reuses_the_interrupted_runs_merged_base():
    w = two_stories_and_their_dependent()
    playing(w, {"review": [Passes(), Passes(), Passes(), BLOCKED]})
    first = run_milestone(w)
    tip = git(REPO, "rev-parse", base(w, "C"))
    playing(w)

    again = resume_milestone(w)

    assert (first["escalated"], first["bases"]) == (True, [the_base_of_c(w)])
    assert (again["done"], again["resumed"], again["completed"], driven(w), again["bases"]) == (
        True, True, [w.ids["c1"]], [("c1", base(w, "C"))], [the_base_of_c(w)],
    )
    assert git(REPO, "rev-parse", base(w, "C")) == tip


def test_a_card_renamed_while_it_is_built_keeps_its_branch_for_the_next_card_after_a_replan():
    w = a_board(a_story("A", "a1", "a2"))

    def renamed_then_joined() -> None:
        retitled(w, "a1", "a1 renamed")
        joined(w, CardSeed("a3", parent="A", blocked_by=["a2"]))

    playing(w, calls={("a1", "implement"): renamed_then_joined})

    report = run_milestone(w)

    assert (report["done"], report["completed"], launched(w), phases(w).count(("a1", "implement"))) == (
        True, [w.ids[title] for title in ("a1", "a2", "a3")], ["a1", "a2", "a3"], 1,
    )
    assert driven(w) == [("a1", "main"), ("a2", branch(w, "a1")), ("a3", branch(w, "a2"))]
    assert git(REPO, "branch", "--list", f"{PREFIX}/task-a1-renamed-*") == ""
    assert git(REPO, "merge-base", "--is-ancestor", branch(w, "a1"), branch(w, "a3")) == ""


def test_a_story_on_a_merged_base_is_planned_again_without_building_its_base_twice():
    w = two_stories_and_their_dependent()
    tips: list[str] = []
    built = str(worktree_for(REPO, base(w, "C")))
    suites_at_c1: list[int] = []

    def tip_kept_then_joined() -> None:
        tips.append(git(REPO, "rev-parse", base(w, "C")))
        suites_at_c1.append(suites(w).count(built))
        joined(w, CardSeed("c2", parent="C", blocked_by=["c1"]))

    playing(w, calls={("c1", "implement"): tip_kept_then_joined})

    report = run_milestone(w)

    assert (report["done"], report["bases"]) == (True, [the_base_of_c(w)])
    assert (phases(w).count(("c1", "implement")), phases(w).count(("c2", "implement"))) == (1, 1)
    assert driven(w)[-2:] == [("c1", base(w, "C")), ("c2", branch(w, "c1"))]
    assert git(REPO, "rev-list", "--merges", "--count", f"main..{base(w, 'C')}") == "1\n"
    assert [git(REPO, "rev-parse", base(w, "C"))] == tips
    assert suites(w).count(built) == suites_at_c1[0] > 0


def test_a_card_finished_by_hand_since_the_interrupt_is_neither_checked_nor_driven():
    w = a_board(a_story("A", "a1", "a2"))
    paused_during(w, "a1", "implement")
    saved_under_another_digest(w, "a1")
    playing(w)
    with pytest.raises(CheckpointMismatchError):
        resume_milestone(w)
    finished_by_hand(w, "a1")

    report = resume_milestone(w)

    assert (report["done"], report["resumed"], launched(w), report["completed"]) == (
        True, True, ["a2"], [w.ids["a2"]],
    )


def test_a_resume_after_an_integrate_escalation_retries_integrate():
    w = a_board(a_story("A", "a1"))
    verifying(w, GREEN_SUITE, RED_SUITE, GREEN_SUITE)
    first = run_milestone(w)

    again = resume_milestone(w)

    assert (first["phase"], again["done"], again["resumed"], again["completed"], again["run_id"]) == (
        "integrate", True, True, [], first["run_id"],
    )
    assert (phases(w).count(("a1", "implement")), suites(w), run_rows(w)) == (
        1, [str(worktree_for(REPO, branch(w, "a1"))), *[str(INTEGRATED_WORKTREE)] * 2],
        ["started", "escalated", "started", "done"],
    )


def red_at_the_join(w: Wired) -> None:
    """The suite fails in the integration worktree alone, once."""
    commands = w.fakes.commands
    real, reds = commands.run, [RED_SUITE]

    def run(argv: list[str], cwd: str, *rest: Any, **given: Any) -> Any:
        answer = real(argv, cwd, *rest, **given)
        return reds.pop() if reds and cwd == str(INTEGRATED_WORKTREE) else answer

    commands.run = run


def a_red_join(*stories: Sequence[CardSeed]) -> Wired:
    """The run of `M` with `stories`, escalated because the suite was red in the integration worktree; it is green from
    then on."""
    w = a_board(*stories)
    walks = sum(len(seeds) - 1 for seeds in stories)
    resolved = sum(not seeds[0].blocked_by for seeds in stories) - 1
    verifying(w, *[GREEN_SUITE] * (walks + resolved), RED_SUITE, GREEN_SUITE)
    report = run_milestone(w)
    assert (report["phase"], report["story"]) == ("integrate", None), report
    return w


def commit_of(ref: str) -> str:
    return git(REPO, "rev-parse", ref).strip()


OLD = f"{INTEGRATED_BRANCH}-old"
OLD_WORKTREE = worktree_for(REPO, OLD)


def kept(card: str) -> str:
    return f" To keep that work instead, skip steps 1 and 2, set {card} to `done` again and do step 3."


def holds_taken_out(w: Wired, *held: str, run: str | None = None, old: str = OLD, keep: str | None = None) -> str:
    """The detail of a run that stopped because the integration branch holds the work `held` tells; `keep` is the title of
    the story to set `done` again to keep it."""
    git_in = f"git -C {REPO}"
    return (
        f"Nothing is lost, and nothing was changed on {INTEGRATED_BRANCH}. The run stopped because {INTEGRATED_BRANCH}, the"
        f" branch the stories are joined on, still holds {' and '.join(held)}, so the result would hold it too. When git refuses"
        " step 1 below, for a locked worktree or one with a submodule, do not do step 2: read \"When git does not move the"
        f" worktree\" in the README. To join the stories again without it, do these steps in order. 1. If the folder"
        f" {INTEGRATED_WORKTREE} exists: `{git_in} worktree move {INTEGRATED_WORKTREE} {worktree_for(REPO, old)}`. 2. `{git_in}"
        f" branch -m {INTEGRATED_BRANCH} {old}`. 3. `unlit resume {run_id(w) if run is None else run}`, or run the milestone"
        f" again. What was done by hand on the old branch stays on {old}."
    ) + ("" if keep is None else kept(f"story {w.ids[keep]}"))


def out(w: Wired, title: str, reason: str) -> str:
    return f"the work of card {w.ids[title]} ({reason}, branch {branch(w, title)})"


def left_as_it_was() -> tuple[str, str, str]:
    """Every ref of `REPO`, and what the integration worktree has checked out and holds uncommitted."""
    return (
        git(REPO, "for-each-ref"), git(INTEGRATED_WORKTREE, "rev-parse", "HEAD"), git(INTEGRATED_WORKTREE, "status", "--porcelain"),
    )


def held_commits(ref: str = INTEGRATED_BRANCH) -> list[str]:
    return git(REPO, "rev-list", ref).split()


def resumed_afresh(w: Wired, held: str) -> dict[str, Any]:
    """The report of the resume after the one that stops because the integration branch holds the work `held` tells, the
    old result set aside as its detail says."""
    refused = resume_milestone(w)
    assert refused["detail"] == holds_taken_out(w, held)
    followed(refused["detail"])
    return resume_milestone(w)


def test_a_canceled_story_already_joined_stops_the_resume_until_the_old_result_is_set_aside():
    w = a_red_join(a_story("A", "a1"), a_story("B", "b1"))
    marked(w, "B", "canceled")
    before = left_as_it_was()

    refused = resume_milestone(w)
    after = left_as_it_was()
    followed(refused["detail"])
    report = resume_milestone(w)

    assert (refused["escalated"], refused["phase"], refused["story"], after) == (True, "integrate", None, before)
    assert refused["detail"] == holds_taken_out(w, out(w, "b1", f"its story {w.ids['B']} is canceled"), keep="B")
    assert (report["done"], report["integrated"]["merged"], held_by_the_integration([branch(w, "a1"), branch(w, "b1")])) == (
        True, [w.ids["A"]], [True, False],
    )
    assert left_out_warnings(report) == [left_out_text(w, "b1", f"its story {w.ids['B']} is canceled")]


@pytest.mark.parametrize("deleted_first", [
    pytest.param(False, id="its branch cut again"), pytest.param(True, id="its branch deleted before"),
])
def test_the_first_build_of_a_card_built_again_stops_the_resume_until_the_old_result_is_set_aside(deleted_first):
    w = a_red_join(a_story("A", "a1"))
    first = commit_of(branch(w, "a1"))
    if deleted_first:
        branch_deleted(w, "a1")
    retitled(w, "a1", "a1 told otherwise")
    marked(w, "a1", "todo")
    before = commit_of(INTEGRATED_BRANCH)

    refused = resume_milestone(w)
    after = commit_of(INTEGRATED_BRANCH)
    followed(refused["detail"])
    report = resume_milestone(w)

    held = held_commits()
    assert (refused["detail"], after) == (
        holds_taken_out(w, f"another build of card {w.ids['a1']} (commit {first[:8]})"), before,
    )
    assert (report["done"], commit_of(branch(w, "a1")) in held, first in held) == (True, True, False)


def stays_joined(w: Wired, title: str, reason: str, above: str) -> str:
    """The warning that the joined result still holds the work of `title`, because the card `above` stands on it."""
    return (
        f"card {w.ids[title]} is out of the milestone ({reason}), but {INTEGRATED_BRANCH} still holds its work, because card"
        f" {w.ids[above]} stands on it; only a later card that reverts its commits drops that work"
    )


@pytest.mark.parametrize("take_out, reason", [
    pytest.param("A", "its story {A} is canceled", id="its story canceled"),
    pytest.param("a2", "it is canceled", id="the card canceled"),
])
@pytest.mark.parametrize("live", [pytest.param(False, id="on a resume"), pytest.param(True, id="while the run is live")])
def test_work_taken_out_that_a_card_in_play_stands_on_stays_joined_with_a_warning(take_out, reason, live):
    stories = (a_story("A", "a1", "a2"), a_story("B", "b1", blocked_by=["A"]))
    if live:
        w = a_board(*stories)
        playing(w, calls={("b1", "implement"): lambda: marked(w, take_out, "canceled")})
        report = run_milestone(w)
    else:
        w = a_red_join(*stories)
        marked(w, take_out, "canceled")
        report = resume_milestone(w)

    said = reason.format(A=w.ids["A"])
    assert (report["done"], held_by_the_integration([branch(w, title) for title in ("a1", "a2", "b1")])) == (True, [True] * 3)
    assert report["warnings"] == [stays_joined(w, title, said, "b1") for title in (("a1", "a2") if take_out == "A" else ("a2",))]


def test_a_card_built_again_on_top_of_its_first_build_under_another_story_is_noticed_and_not_reported():
    w = a_board(a_story("A", "a1"), a_story("B", "b1", blocked_by=["A"]))

    def again() -> None:
        marked(w, "a1", "todo")
        joined(w, CardSeed("b2", parent="B", blocked_by=["b1"]))

    playing(w, calls={("b1", "implement"): again})

    report = run_milestone(w)

    assert (report["done"], phases(w).count(("a1", "implement")), len(noticed(w, "card_built_again")), report["warnings"]) == (
        True, 2, 1, [],
    )


def test_a_card_built_again_on_top_of_its_first_build_joins_without_a_word():
    w = a_red_join(a_story("A", "a1"))
    first = commit_of(branch(w, "a1"))
    marked(w, "a1", "todo")

    report = resume_milestone(w)

    second = commit_of(branch(w, "a1"))
    assert (report.get("done"), report["warnings"], phases(w).count(("a1", "implement"))) == (True, [], 2), report
    assert (first != second, first in held_commits(second), second in held_commits()) == (True, True, True)


def test_a_card_built_again_that_the_joined_branch_never_held_joins_without_a_stop():
    w = a_board(a_story("A", "a1"))
    assert run_milestone(w)["done"] is True
    joined(w, *a_story("C", "c1"), *a_story("D", "d1", blocked_by=["C"]))
    w.fakes.clock.advance(60)
    playing(w, {"review": [Passes(), BLOCKED]})
    stopped = run_milestone(w)
    playing(w)
    first = commit_of(branch(w, "c1"))
    marked(w, "D", "canceled")
    retitled(w, "c1", "c1 told otherwise")
    marked(w, "c1", "todo")

    report = resume_milestone(w, run=stopped["run_id"])

    held = held_commits()
    assert (stopped["subtask"], report.get("done")) == (w.ids["d1"], True), report
    assert git(REPO, "for-each-ref", "--format=%(objectname)", f"refs/unlit/stale/{branch(w, 'c1')}").split() == [first]
    assert (commit_of(branch(w, "a1")) in held, commit_of(branch(w, "c1")) in held, first in held) == (True, True, False)


def test_a_conflict_settled_by_hand_stays_on_the_branch_set_aside():
    w = a_board(a_story("A", "a1"), a_story("B", "b1"), a_story("C", "c1"))
    playing(w, {"resolve": [Garbles("not json")]})
    stopped = run_milestone(w)
    (INTEGRATED_WORKTREE / BOTH_WRITE).write_text("settled by hand\n", encoding="utf-8")
    git(INTEGRATED_WORKTREE, "commit", "-q", "-a", "--no-edit")
    settled = commit_of(INTEGRATED_BRANCH)
    playing(w)
    verifying(w, GREEN_SUITE, RED_SUITE, GREEN_SUITE)
    red = resume_milestone(w)
    marked(w, "C", "canceled")

    refused = resume_milestone(w)
    followed(refused["detail"])
    report = resume_milestone(w)

    assert (stopped["files"], red["phase"], refused["detail"]) == (
        [BOTH_WRITE], "integrate", holds_taken_out(w, out(w, "c1", f"its story {w.ids['C']} is canceled"), keep="C"),
    )
    assert (report["done"], report["integrated"]["merged"], report["integrated"]["resolved"]) == (
        True, [w.ids["A"], w.ids["B"]], [w.ids["B"]],
    )
    assert (settled in held_commits(OLD), settled in held_commits()) == (True, False)
    assert held_by_the_integration([branch(w, title) for title in ("a1", "b1", "c1")]) == [True, True, False]


def test_a_relaunch_of_a_done_run_stops_on_a_card_archived_since_until_the_old_result_is_set_aside():
    w = two_stories()
    first = run_milestone(w)
    git(REPO, "branch", OLD, "main")
    marked(w, "B", "archived")
    w.fakes.clock.advance(60)

    refused = run_milestone(w)
    followed(refused["detail"])
    w.fakes.clock.advance(60)
    report = run_milestone(w)

    assert (first["done"], refused["detail"]) == (True, holds_taken_out(
        w, out(w, "b1", f"its story {w.ids['B']} is archived"), run=refused["run_id"], old=f"{OLD}-2",
        keep="B",
    ))
    assert (report["done"], held_by_the_integration([branch(w, "a2"), branch(w, "b1")])) == (True, [True, False])


def test_a_run_started_by_a_board_stops_on_a_card_taken_out_and_leaves_the_branch():
    w = two_stories()
    given = {"root": REPO, "base_branch": "main", "branch_prefix_of": lambda _card: PREFIX, "commands": ["true"]}
    first = w.board_runs().run(**given)
    tip = commit_of(INTEGRATED_BRANCH)
    marked(w, "B", "archived")
    joined(w, CardSeed("C", parent="M"), CardSeed("c1", parent="C"))
    marked(w, "M", "todo")
    w.fakes.clock.advance(60)

    [entry] = w.board_runs().run(**given)["milestones"]

    assert (first["ok"], entry["status"], commit_of(INTEGRATED_BRANCH)) == (True, "escalated", tip), entry
    assert entry["detail"] == holds_taken_out(
        w, out(w, "b1", f"its story {w.ids['B']} is archived"), run=entry["run_id"], keep="B",
    )


def test_a_finished_card_in_play_that_no_tip_holds_stays_joined():
    w = a_board(a_story("A", "a1"), a_story("B", "b1"))
    first = run_milestone(w)
    joined(w, CardSeed("a2", parent="A", blocked_by=["a1"]))
    finished(w, "a2")
    marked(w, "a2", "done")
    w.fakes.clock.advance(60)

    report = run_milestone(w)

    assert (first["done"], report.get("done")) == (True, True), report
    assert held_by_the_integration([branch(w, title) for title in ("a1", "a2", "b1")]) == [True, True, True]


def test_a_merge_of_the_base_and_a_commit_made_by_hand_stay_on_the_joined_branch():
    w = a_red_join(a_story("A", "a1"), a_story("B", "b1"))
    git(REPO, "commit", "-q", "--allow-empty", "-m", "the base went on")
    git(INTEGRATED_WORKTREE, "merge", "-q", "--no-edit", "main")
    git(INTEGRATED_WORKTREE, "commit", "-q", "--allow-empty", "-m", "fix by hand")
    tip = commit_of(INTEGRATED_BRANCH)

    report = resume_milestone(w)

    assert (report["done"], commit_of(INTEGRATED_BRANCH)) == (True, tip)


def reopened(w: Wired, *titles: str) -> None:
    for title in titles:
        marked(w, title, "todo")
    w.fakes.clock.advance(60)


def named(w: Wired, card: str, title: str) -> str:
    """The branch the card `card` has under `title`."""
    return subtask_branch(PREFIX, SubtaskPlan(w.ids[card], title, "done"))


def to_build_again(w: Wired, title: str) -> None:
    """`a1` renamed to `title` and set back to `todo` with its story and milestone, the folder of its new branch ready."""
    retitled(w, "a1", title)
    w.fakes.commands.directories.add(str(worktree_for(REPO, named(w, "a1", title))))
    reopened(w, "a1", "A", "M")


def held_by_the_joined(ref: str) -> bool:
    return commit_of(ref) in held_commits()


def test_a_card_built_again_under_new_titles_stops_a_relaunch_and_the_way_out_joins_only_the_last_build():
    w = a_red_join(a_story("A", "a1"))
    builds = [commit_of(branch(w, "a1"))]
    to_build_again(w, "second title")
    second = run_milestone(w)
    builds.append(commit_of(named(w, "a1", "second title")))
    git(INTEGRATED_WORKTREE, "merge", "-q", "-X", "ours", "--no-edit", named(w, "a1", "second title"))
    to_build_again(w, "third title")

    third = run_milestone(w)
    builds.append(commit_of(named(w, "a1", "third title")))
    followed(third["detail"])
    report = resume_milestone(w, run=third["run_id"])

    others = [f"another build of card {w.ids['a1']} (commit {build[:8]})" for build in builds]
    assert [each in second["detail"] for each in others] == [True, False, False]
    assert [each in third["detail"] for each in others] == [True, True, False]
    assert (report["done"], [build in held_commits() for build in builds]) == (True, [False, False, True])


def test_a_board_run_starts_no_dependent_on_a_result_that_holds_two_builds_of_a_card():
    w = a_red_join(a_story("A", "a1"))
    joined(w, CardSeed("N", blocked_by=["M"]), CardSeed("NS", parent="N"), CardSeed("n1", parent="NS"), prefix="n")
    to_build_again(w, "second title")

    report = w.board_runs().run(
        root=REPO, base_branch="main", commands=["true"],
        branch_prefix_of=lambda card: PREFIX if card.id == w.ids["M"] else "n",
    )

    entries = {entry["milestone_id"]: entry for entry in report["milestones"]}
    assert f"another build of card {w.ids['a1']}" in entries[w.ids["M"]]["detail"]
    assert (entries[w.ids["N"]]["status"], "n1" in launched(w)) == ("blocked", False)


def test_a_new_build_under_a_new_title_that_holds_the_first_one_joins_without_a_word():
    w = a_red_join(a_story("A", "a1"))
    new = named(w, "a1", "a new title")
    git(REPO, "branch", new, branch(w, "a1"))
    git(REPO, "worktree", "add", "-q", str(REPO.parent / "new"), new)
    git(REPO.parent / "new", "commit", "-q", "--allow-empty", "-m", "a fix on top")
    retitled(w, "a1", "a new title")
    w.fakes.clock.advance(60)

    report = run_milestone(w)

    assert (report.get("done"), report["warnings"], held_by_the_joined(new)) == (True, [], True), report


def test_a_finished_card_only_renamed_never_stops_a_relaunch():
    w = a_board(a_story("A", "a1"))
    assert run_milestone(w)["done"] is True
    joined(w, CardSeed("a2", parent="A", blocked_by=["a1"]))
    finished(w, "a2")
    marked(w, "a2", "done")
    retitled(w, "a1", "a new title")
    w.fakes.clock.advance(60)

    report = run_milestone(w)

    assert (report.get("done"), held_by_the_joined(branch(w, "a1"))) == (True, True), report


def test_the_last_card_of_a_story_only_renamed_is_named_with_its_old_branch_and_the_old_title_back_works():
    w = a_red_join(a_story("A", "a1"))
    retitled(w, "a1", "a new title")
    w.fakes.clock.advance(60)

    refused = run_milestone(w)
    retitled(w, "a1", "a1")
    report = resume_milestone(w, run=refused["run_id"])

    assert refused["detail"] == (
        f"cannot integrate into {INTEGRATED_BRANCH}: story tip {named(w, 'a1', 'a new title')} does not exist in {REPO}; card"
        f" {w.ids['a1']} was renamed after it was built, and its work is on branch {branch(w, 'a1')}: give the card the title it"
        f" had then, or set it to `todo` to build it again under its new title, then `unlit resume {refused['run_id']}`"
    )
    assert (report["done"], held_by_the_joined(branch(w, "a1")), phases(w).count(("a1", "implement"))) == (True, True, 1)


@pytest.mark.parametrize("dependent", [pytest.param(True, id="under another story"), pytest.param(False, id="as a tip")])
def test_an_open_card_forgotten_under_a_done_story_ends_the_run_with_the_way_out(dependent):
    w = a_board(a_story("A", "a1"), *([a_story("B", "b1", blocked_by=["A"])] if dependent else []))
    finished(w, "a1")
    joined(w, CardSeed("a2", parent="A", blocked_by=["a1"]))
    marked(w, "a1", "done")
    marked(w, "A", "done")

    refused = run_milestone(w)
    marked(w, "A", "todo")
    report = resume_milestone(w)

    assert refused["detail"].endswith(
        f"; card {w.ids['a2']} is open and was never built, because its story {w.ids['A']} is done: set the story to `todo`,"
        f" then `unlit resume {run_id(w)}`"
    )
    assert (report.get("done"), held_by_the_integration([branch(w, "a2")])) == (True, [True]), report


@pytest.mark.parametrize("name", [f"{PREFIX}/task-hotfix-readme", f"{PREFIX}/task-a1-backup", f"{PREFIX}/task-a1-0000000g"])
def test_a_branch_that_only_looks_like_the_one_of_a_card_never_stops_a_run(name):
    w = a_red_join(a_story("A", "a1"), a_story("B", "b1"))
    git(REPO, "branch", name, "main")
    git(REPO, "worktree", "add", "-q", str(REPO.parent / "hand"), name)
    git(REPO.parent / "hand", "commit", "-q", "--allow-empty", "-m", "by hand")
    git(INTEGRATED_WORKTREE, "merge", "-q", "--no-ff", "--no-edit", name)
    tip = commit_of(INTEGRATED_BRANCH)

    report = resume_milestone(w)

    assert (report.get("done"), commit_of(INTEGRATED_BRANCH)) == (True, tip), report


@pytest.mark.parametrize("title, status, kind", [
    pytest.param("a2", "canceled", "card", id="a canceled card"), pytest.param("a2", "archived", "card", id="an archived card"),
    pytest.param("B", "canceled", "story", id="a canceled story"),
])
def test_a_relaunch_stops_on_a_canceled_built_card_that_a_resume_keeps_and_done_again_keeps_it(title, status, kind):
    w = two_stories()
    assert run_milestone(w)["done"] is True
    tip = commit_of(INTEGRATED_BRANCH)
    marked(w, title, status)
    w.fakes.clock.advance(60)

    refused = run_milestone(w)
    marked(w, title, "done")
    report = resume_milestone(w, run=refused["run_id"])

    assert refused["detail"].endswith(kept(f"{kind} {w.ids[title]}"))
    assert (report["done"], commit_of(INTEGRATED_BRANCH)) == (True, tip)


def test_a_resume_of_the_run_that_built_a_card_keeps_it_joined_when_it_is_canceled():
    w = a_red_join(a_story("A", "a1", "a2"))
    marked(w, "a2", "canceled")

    report = resume_milestone(w)

    assert (report["done"], held_by_the_joined(branch(w, "a2"))) == (True, True)


def test_keeping_a_canceled_card_is_not_offered_when_another_card_took_its_place():
    w = a_board(a_story("A", "a1", "a2"))
    assert run_milestone(w)["done"] is True
    marked(w, "a2", "canceled")
    joined(w, CardSeed("n", parent="A", blocked_by=["a1"]))
    reopened(w, "A", "M")

    refused = run_milestone(w)

    assert "To keep that work" not in refused["detail"]
    assert out(w, "a2", "it is canceled") in refused["detail"]


def test_the_name_the_way_out_gives_is_free_as_a_folder_too():
    w = a_red_join(a_story("A", "a1"), a_story("B", "b1"))
    OLD_WORKTREE.mkdir()
    marked(w, "B", "canceled")

    refused = resume_milestone(w)
    followed(refused["detail"])

    assert f"branch -m {INTEGRATED_BRANCH} {OLD}-2`" in refused["detail"]
    assert (list(OLD_WORKTREE.iterdir()), worktree_for(REPO, f"{OLD}-2").is_dir()) == ([], True)
    assert resume_milestone(w)["done"] is True


def test_a_flow_without_a_planning_step_is_judged_by_branches_and_merges_with_no_alarm():
    w = a_board(a_story("A", "a1", "a2"), a_story("B", "b1", blocked_by=["A"]), a_story("C", "c1"))
    unplanned = {"name": "task", "remove": ["explore", "spec", "validate_spec", "plan", "validate_plan"]}
    first = run_milestone(w, task_edits=unplanned)
    w.fakes.clock.advance(60)
    second = run_milestone(w, task_edits=unplanned)
    marked(w, "C", "canceled")
    w.fakes.clock.advance(60)

    refused = run_milestone(w, task_edits=unplanned)

    assert git(REPO, "log", "--format=%H", INTEGRATED_BRANCH, "--", "docs/superpowers/plans") == ""
    assert (first["done"], second["done"], left_out_warnings(second), "still holds" in str(second["warnings"])) == (True, True, [], False)
    assert out(w, "c1", f"its story {w.ids['C']} is canceled") in refused["detail"]


def signing(tmp: Path) -> None:
    """`REPO` signs every commit from now on, and its owner has each setting that changes what `git log` prints."""
    key = tmp / "key"
    subprocess.run(["ssh-keygen", "-q", "-t", "ed25519", "-N", "", "-f", str(key)], check=True)
    signers = tmp / "signers"
    signers.write_text(f"tester@example.invalid {key.with_suffix('.pub').read_text(encoding='utf-8')}", encoding="utf-8")
    for name, value in {
        "gpg.format": "ssh", "user.signingkey": str(key), "commit.gpgsign": "true", "gpg.ssh.allowedSignersFile": str(signers),
        "log.showSignature": "true", "log.follow": "true", "log.showRoot": "false", "log.decorate": "full", "log.date": "relative",
        "log.abbrevCommit": "true", "core.abbrev": "4", "color.ui": "always", "color.diff": "always", "diff.renames": "copies",
        "diff.relative": "true", "diff.noprefix": "true", "core.quotepath": "true", "i18n.logOutputEncoding": "latin1",
        "format.pretty": "oneline", "log.diffMerges": "first-parent",
    }.items():
        git(REPO, "config", name, value)


def test_a_join_is_judged_whatever_the_owner_of_the_repository_has_git_print(tmp_path):
    w = a_board(a_story("A", "a1"), a_story("B", "b1", blocked_by=["A"]))
    signing(tmp_path)
    red_at_the_join(w)
    red = run_milestone(w)
    marked(w, "A", "canceled")
    rechained(w, "B")

    report = resume_milestone(w)

    assert red["phase"] == "integrate"
    assert (report.get("done"), report["warnings"]) == (
        True, [stays_joined(w, "a1", f"its story {w.ids['A']} is canceled", "b1")],
    ), report


@pytest.mark.parametrize("take_out", ["renamed by hand", "deleted"])
@pytest.mark.parametrize("dependents", [pytest.param(False, id="under one story"), pytest.param(True, id="through a merged base")])
def test_a_first_build_that_only_its_plan_commit_tells_of_is_told_under_the_card_that_stands_on_it(take_out, dependents):
    stories = [a_story("A", "a1"), a_story("B", "b1", blocked_by=[] if dependents else ["A"])]
    w = a_board(*stories, *([a_story("C", "c1", blocked_by=["A", "B"])] if dependents else []))
    red_at_the_join(w)
    assert run_milestone(w)["phase"] == "integrate"
    name = branch(w, "a1")
    first = commit_of(name)
    git(REPO, "worktree", "remove", "--force", str(worktree_for(REPO, name)))
    git(REPO, "branch", *(["-D", name] if take_out == "deleted" else ["-m", name, "a1-by-hand"]))
    git(REPO, "worktree", "remove", "--force", str(INTEGRATED_WORKTREE))
    git(REPO, "branch", "-D", INTEGRATED_BRANCH)
    retitled(w, "a1", "a1 told otherwise")
    w.fakes.commands.directories.add(str(worktree_for(REPO, named(w, "a1", "a1 told otherwise"))))
    reopened(w, "a1", "A", "M")

    report = run_milestone(w)

    assert (report.get("done"), first in held_commits()) == (True, True), report
    assert [text for text in report["warnings"] if f"card {w.ids['a1']} was built again" in text] != []


def test_a_message_amended_in_the_middle_of_a_stack_is_no_missing_work():
    w = a_red_join(a_story("A", "a1", "a2"))
    folder = worktree_for(REPO, branch(w, "a2"))
    below, tip = commit_of(branch(w, "a1")), commit_of(branch(w, "a2"))
    git(REPO, "worktree", "remove", "--force", str(INTEGRATED_WORKTREE))
    git(REPO, "branch", "-D", INTEGRATED_BRANCH)
    git(folder, "checkout", "-q", "--detach", below)
    git(folder, "commit", "-q", "--amend", "--allow-empty", "-m", "another message")
    git(folder, "cherry-pick", f"{below}..{tip}")
    amended = git(folder, "rev-parse", "HEAD").strip()
    git(folder, "checkout", "-q", "-B", branch(w, "a2"), amended)

    report = resume_milestone(w)

    assert (report.get("done"), report["warnings"], below in held_commits()) == (True, [], False), report


def moved_to_a_milestone_of_its_own(w: Wired, title: str) -> None:
    """The story `title` moved under the new milestone `N`."""
    joined(w, CardSeed("N"))
    moved(w, title, "N")


def test_a_story_moved_to_another_milestone_after_a_red_join_stops_the_relaunch_and_the_way_out_drops_it():
    w = a_red_join(a_story("A", "a1"), a_story("B", "b1", "b2"))
    moved_to_a_milestone_of_its_own(w, "B")
    w.fakes.clock.advance(60)

    refused = run_milestone(w)
    followed(refused["detail"])
    report = resume_milestone(w, run=refused["run_id"])

    assert out(w, "b2", "it is on another milestone now") in refused["detail"]
    assert (report["done"], held_by_the_joined(branch(w, "a1")), held_by_the_joined(branch(w, "b2"))) == (True, True, False)


def test_a_moved_card_a_card_in_play_stands_on_stays_joined_with_a_warning():
    w = a_red_join(a_story("A", "a1"), a_story("B", "b1", blocked_by=["A"]))
    moved_to_a_milestone_of_its_own(w, "A")
    rechained(w, "B")
    marked(w, "A", "done")
    w.fakes.clock.advance(60)

    report = run_milestone(w)

    assert (report.get("done"), report["warnings"]) == (True, [stays_joined(w, "a1", "it is on another milestone now", "b1")]), report


def test_two_milestones_under_one_prefix_are_joined_one_after_the_other_with_a_warning_for_the_first():
    w = a_board(a_story("A", "a1"))
    assert run_milestone(w)["done"] is True
    joined(w, CardSeed("N"), CardSeed("NS", parent="N"), CardSeed("n1", parent="NS"))
    w.fakes.clock.advance(60)

    report = run_milestone(w, milestone=w.ids["N"])

    assert (report.get("done"), report["warnings"]) == (True, [
        f"card {w.ids['a1']} is out of the milestone (it is on another milestone now), but {INTEGRATED_BRANCH} still holds its"
        " work; set that branch aside and run the milestone again to drop it",
    ]), report


def red_on_the_base(w: Wired) -> None:
    """The suite is red once on the merged base, its conflict resolved and that verified."""
    verifying(w, *[GREEN_SUITE] * 4, RED_SUITE, GREEN_SUITE)


def red_for_the_resolver(w: Wired) -> None:
    """The suite is red once in the resolver's walk, after it finished the merge."""
    verifying(w, *[GREEN_SUITE] * 3, RED_SUITE, GREEN_SUITE)


def resolver_that_leaves_the_merge(w: Wired) -> None:
    """The resolver answers nothing it should, and leaves the merge of the second blocker in progress."""
    playing(w, {"resolve": [Garbles("not json"), Garbles("not json"), Passes()]})


@pytest.mark.parametrize("arrange", [
    pytest.param(red_on_the_base, id="its suite was red"), pytest.param(red_for_the_resolver, id="its resolver is to go on"),
    pytest.param(resolver_that_leaves_the_merge, id="its merge is in progress"),
])
def test_a_merged_base_of_an_earlier_try_that_holds_another_build_is_not_used_again_until_it_is_set_aside(arrange):
    w = two_stories_and_their_dependent()
    arrange(w)
    red = run_milestone(w)
    first = commit_of(branch(w, "b1"))
    leftover = commit_of(base(w, "C"))
    retitled(w, "b1", "b1 told otherwise")
    marked(w, "b1", "todo")

    refused = resume_milestone(w)
    left = commit_of(base(w, "C"))
    for command in [shlex.split(each) for each in refused["detail"].split("`") if each.startswith("git ")]:
        git(REPO, *command[3:])
    report = resume_milestone(w)

    assert (red["failed_phase"], refused["failed_phase"], refused["story"]) == ("base", "base", w.ids["C"])
    assert (left == leftover) is (arrange is not resolver_that_leaves_the_merge)
    assert f"still holds a build of card {w.ids['b1'][:8]} (commit {first[:8]})" in refused["detail"]
    assert (report.get("done"), [text for text in report["warnings"] if "still holds" in text]) == (True, []), report
    assert (first in held_commits(), held_by_the_joined(branch(w, "b1"))) == (False, True)


@pytest.mark.parametrize("card", ["a2", "b1"])
def test_a_canceled_last_card_its_run_keeps_does_not_stop_a_merged_base_and_is_told(card):
    w = two_stories_and_their_dependent()
    red_for_the_resolver(w)
    red = run_milestone(w)
    marked(w, card, "canceled")

    report = resume_milestone(w)

    assert (red["failed_phase"], report.get("done")) == ("base", True), report
    assert (stays_joined(w, card, "it is canceled", "c1") in report["warnings"], held_by_the_joined(branch(w, card))) == (True, True)


@pytest.mark.parametrize("card", ["a2", "b1"])
def test_a_canceled_last_card_in_a_merged_base_stops_a_new_run_which_plans_without_it(card):
    w = two_stories_and_their_dependent()
    red_for_the_resolver(w)
    red = run_milestone(w)
    built = commit_of(branch(w, card))
    marked(w, card, "canceled")
    w.fakes.clock.advance(60)

    refused = run_milestone(w)
    for command in [shlex.split(each) for each in refused["detail"].split("`") if each.startswith("git ")]:
        git(REPO, *command[3:])
    w.fakes.clock.advance(60)
    report = run_milestone(w)

    assert (red["failed_phase"], refused["failed_phase"]) == ("base", "base")
    assert f"still holds a build of card {w.ids[card][:8]} (commit {built[:8]})" in refused["detail"]
    assert (report.get("done"), built in held_commits()) == (True, False), report


def test_a_merged_base_of_an_earlier_try_takes_in_the_card_its_first_blocker_gained():
    w = two_stories_and_their_dependent()
    red_on_the_base(w)
    red = run_milestone(w)
    joined(w, CardSeed("a3", parent="A", blocked_by=["a2"]))

    report = resume_milestone(w)

    held = git(REPO, "branch", "--merged", branch(w, "c1"), "--format=%(refname:short)").split()
    assert (red["failed_phase"], report.get("done")) == ("base", True), report
    assert {branch(w, title) for title in ("a2", "a3", "b1")} <= set(held)


def test_a_merged_base_that_holds_a_finished_card_in_play_its_story_waits_for_no_more_is_used_again():
    w = a_board(a_story("A", "a1", "a2"), a_story("B", "b1"), a_story("C", "c1", blocked_by=["A", "B"]))
    verifying(w, *[GREEN_SUITE] * 4, RED_SUITE, GREEN_SUITE)
    red = run_milestone(w)
    joined(w, CardSeed("D", parent="M"))
    moved(w, "a2", "D")
    rechained(w, "a2")
    w.fakes.clock.advance(60)

    report = run_milestone(w)

    assert red["failed_phase"] == "base"
    assert (report.get("done"), [text for text in report["warnings"] if "still holds" in text]) == (True, []), report
    assert held_by_the_integration([branch(w, title) for title in ("a1", "a2", "b1", "c1")]) == [True] * 4


def test_a_card_canceled_while_the_card_put_before_it_was_built_is_told_with_its_first_build():
    w = a_red_join(a_story("A", "a1", "a2"), a_story("B", "b1", blocked_by=["A"]))
    joined(w, CardSeed("n", parent="A", blocked_by=["a1"]))
    rechained(w, "a2", "n")
    marked(w, "a2", "todo")
    marked(w, "A", "todo")
    w.fakes.clock.advance(60)

    def canceled() -> None:
        marked(w, "a2", "canceled")

    playing(w, calls={("n", "implement"): canceled})

    report = run_milestone(w)

    assert stays_joined(w, "a2", "it is canceled", "b1") in report["warnings"], report
    assert report["done"] is True


@pytest.mark.parametrize("built_by_the_run", [pytest.param(False, id="by an earlier run"), pytest.param(True, id="by the run")])
def test_a_finished_renamed_card_that_was_never_joined_is_told(built_by_the_run):
    w = a_board(a_story("A", "a1", "a2", *(["a3"] if built_by_the_run else []), done=["a1", "a2"]), a_story("B", "b1"))
    finished(w, "a1", "a2")
    retitled(w, "a1", "a new title")

    report = run_milestone(w)

    told = report["detail"] if built_by_the_run else " ".join(report["warnings"])
    assert (f"card {w.ids['a1']} is finished" in told, branch(w, "a1") in told) == (True, True), report
    assert report.get("done", False) is not built_by_the_run


def detached() -> None:
    git(INTEGRATED_WORKTREE, "checkout", "-q", "--detach")


def merging() -> None:
    git(REPO, "checkout", "-q", "-b", "side", "main")
    (REPO / BOTH_WRITE).write_text("another side\n", encoding="utf-8")
    git(REPO, "add", BOTH_WRITE)
    git(REPO, "commit", "-q", "-m", "side")
    git(REPO, "checkout", "-q", "main")
    with pytest.raises(subprocess.CalledProcessError):
        git(INTEGRATED_WORKTREE, "merge", "--no-edit", "side")


def index_locked() -> None:
    (Path(git(INTEGRATED_WORKTREE, "rev-parse", "--absolute-git-dir").strip()) / "index.lock").touch()


def folder_deleted() -> None:
    shutil.rmtree(INTEGRATED_WORKTREE)


@pytest.mark.parametrize("state", [
    pytest.param(detached, id="a detached HEAD"), pytest.param(merging, id="a merge in progress"),
    pytest.param(index_locked, id="an index.lock"), pytest.param(folder_deleted, id="its folder deleted"),
])
def test_work_taken_out_is_told_whatever_the_state_of_the_worktree_and_the_way_out_works(state):
    w = a_red_join(a_story("A", "a1"), a_story("B", "b1"))
    marked(w, "B", "canceled")
    state()

    refused = resume_milestone(w)
    followed(refused["detail"])
    report = resume_milestone(w)

    assert refused["detail"] == holds_taken_out(w, out(w, "b1", f"its story {w.ids['B']} is canceled"), keep="B")
    assert (report["done"], held_by_the_integration([branch(w, "a1"), branch(w, "b1")])) == (True, [True, False])


def test_after_the_old_result_is_set_aside_no_resume_goes_back_to_the_repair_of_it():
    w = a_board(a_story("A", "a1"), a_story("B", "b1"))
    playing(w, {"fix": [Garbles("not json")]})
    checker = ["uv", "run", "pytest", "-q"]
    found = a_result('{"findings": [{"file": "a", "line": 1, "message": "m"}]}', 1)
    w.fakes.commands.answers = [(["true"], [GREEN_SUITE]), (checker, [NO_FINDINGS[1]] * 2 + [found])]
    unrepaired = run_milestone(w, checks=CHECK)
    marked(w, "B", "canceled")
    refused = resume_milestone(w)
    followed(refused["detail"])
    playing(w)
    spent = [(["spent"], GREEN_SUITE)] * len(w.fakes.commands.answers)
    w.fakes.commands.answers = [*spent, (["true"], [RED_SUITE, GREEN_SUITE]), (checker, NO_FINDINGS[1])]

    red = resume_milestone(w)
    report = resume_milestone(w)

    agent = w.fakes.launcher.agent
    assert agent is not None
    assert "phase 'fix' ended escalated" in unrepaired["detail"], unrepaired
    assert (refused["detail"], "failed its final verification" in red["detail"]) == (
        holds_taken_out(w, out(w, "b1", f"its story {w.ids['B']} is canceled"), keep="B"), True,
    )
    assert (report["done"], [launch.phase for launch in agent.launches]) == (True, [])


def test_a_built_card_set_back_to_todo_under_a_built_card_of_another_story_refuses_the_resume():
    w = a_red_join(a_story("A", "a1"), a_story("B", "b1", blocked_by=["A"]))
    retitled(w, "a1", "a1 told otherwise")
    marked(w, "a1", "todo")
    before = len(phases(w))

    with pytest.raises(CardShapeError) as raised:
        resume_milestone(w)

    assert str(raised.value) == (
        f"built work: card {w.ids['a1']} is open and card {w.ids['b1']} of story {w.ids['B']}, which this run already built,"
        f" stands on it; set card {w.ids['a1']} done again to keep its work, and put what is to change in a new card after"
        f" card {w.ids['b1']}"
    )
    marked(w, "a1", "done")
    assert (resume_milestone(w)["done"], len(phases(w))) == (True, before)


@pytest.mark.parametrize("card", ["a2", "b1"])
def test_a_built_card_set_back_to_todo_under_a_merged_base_a_resolver_finished_refuses_the_resume(card):
    w = two_stories_and_their_dependent()
    a_red_final_verification(w)
    assert run_milestone(w)["phase"] == "integrate"
    marked(w, card, "todo")

    with pytest.raises(CardShapeError) as raised:
        resume_milestone(w)

    assert f"card {w.ids[card]} is open and card {w.ids['c1']} of story {w.ids['C']}, which this run already built" in str(raised.value)


@pytest.mark.parametrize("card, story", [pytest.param("a2", "A", id="the first blocker"), pytest.param("b1", "B", id="the second")])
def test_a_live_run_says_that_it_builds_a_card_again_under_a_merged_base_a_resolver_finished(card, story):
    w = two_stories_and_their_dependent()

    def again() -> None:
        marked(w, card, "todo")
        joined(w, CardSeed("c2", parent="C", blocked_by=["c1"]))

    playing(w, calls={("c1", "implement"): again})

    report = run_milestone(w)

    assert report["done"] is True
    assert [notice["text"] for notice in noticed(w, "card_built_again")] == [built_again_under(w, card, ["c1"], ["C"], story)]


def test_the_first_card_moved_out_from_under_a_merged_base_is_refused_as_work_that_stays():
    w = two_stories_and_their_dependent()
    a_red_final_verification(w)
    assert run_milestone(w)["phase"] == "integrate"
    joined(w, CardSeed("D", parent="M"))
    moved(w, "b1", "D")
    joined(w, CardSeed("b2", parent="B"))

    with pytest.raises(CardShapeError) as raised:
        resume_milestone(w)

    assert f"or cancel it: its work stays all the same, because card {w.ids['c1']} stands on it" in str(raised.value)


def built_again_under(w: Wired, card: str, above: Sequence[str], stories: Sequence[str], waits_for: str) -> str:
    """The warning that `card`, of the story `waits_for`, is built again under the cards `above` of `stories`."""
    return (
        f"card {w.ids[card]} is built again while {', '.join(f'card {w.ids[each]}' for each in above)}"
        f" {'stands' if len(above) == 1 else 'stand'} on its earlier build, so the joined result holds both builds;"
        " to have that work stand on the new build alone, pause the run,"
        f" cancel {', '.join(f'story {w.ids[each]}' for each in stories)}, add their cards again as new stories blocked by"
        f" story {w.ids[waits_for]}, then `unlit resume {run_id(w)}`"
    )


def a1_opened_under_b1_and_c1(calls: Callable[[Wired], dict[tuple[str, str], Callable[[], object]]]) -> tuple[Wired, list[str]]:
    """The board of `A` (`a1`), `B` (`b1`) after it and `C` (`c1`) after that one, where, a minute into the building of
    `c1`, `a1` is retitled and set back to `todo` and `c2` joins `C`; its agent makes `calls` from then on. The commit of
    the first build of `a1` is put into the list."""
    w = a_board(a_story("A", "a1"), a_story("B", "b1", blocked_by=["A"]), a_story("C", "c1", blocked_by=["B"]))
    first: list[str] = []

    def again() -> None:
        w.fakes.clock.advance(60)
        first.append(commit_of(branch(w, "a1")))
        retitled(w, "a1", "a1 told otherwise")
        marked(w, "a1", "todo")
        joined(w, CardSeed("c2", parent="C", blocked_by=["c1"]))
        agent = w.fakes.launcher.agent
        assert isinstance(agent, CallingAgent)
        agent.calls.update({(w.ids[title], phase): call for (title, phase), call in calls(w).items()})

    playing(w, calls={("c1", "implement"): again})
    return w, first


def said_built_again(report: dict[str, Any]) -> list[str]:
    return [text for text in report["warnings"] if "is built again while" in text]


def test_a_live_run_that_builds_a_card_again_under_cards_of_other_stories_says_so_once():
    w, first = a1_opened_under_b1_and_c1(
        lambda w: {("a1", "review"): lambda: joined(w, CardSeed("c3", parent="C", blocked_by=["c2"]))},
    )

    report = run_milestone(w)

    text = built_again_under(w, "a1", ["b1", "c1"], ["B", "C"], "A")
    held = git(REPO, "rev-list", INTEGRATED_BRANCH).split()
    assert (report["done"], len(noticed(w, "board_replan")), said_built_again(report)) == (True, 2, [text])
    assert [notice["text"] for notice in noticed(w, "card_built_again")] == [text]
    assert (first[0] in held, commit_of(branch(w, "a1")) in held) == (True, True)
    assert first[0] not in git(REPO, "rev-list", branch(w, "a1")).split()


@pytest.mark.parametrize("stopped_at, above", [
    pytest.param(("a1", "review"), ["b1", "c1"], id="while it is built again"),
    pytest.param(("c2", "implement"), ["b1", "c1", "c2"], id="once it is built again"),
])
def test_a_resume_reports_the_card_built_again_with_no_second_notice_and_the_way_out_drops_the_first_build(stopped_at, above):
    steers: list[Steering] = []
    w, first = a1_opened_under_b1_and_c1(lambda w: {stopped_at: lambda: steers[-1].stop.request("pause")})
    steers.append(Steering(w))
    paused = run_milestone(w, steers[-1].supervisors)
    [told, said] = [built_again_under(w, "a1", cards, ["B", "C"], "A") for cards in (["b1", "c1"], above)]
    steers.append(Steering(w))
    playing(w, calls={("c2", "review"): lambda: steers[-1].stop.request("pause")})

    resumed = resume_milestone(w, steers[-1].supervisors)
    marked(w, "B", "canceled")
    marked(w, "C", "canceled")
    joined(w, CardSeed("D", parent="M", blocked_by=["A"]), CardSeed("d1", parent="D"))
    playing(w)
    report = resume_milestone(w)

    held = git(REPO, "rev-list", INTEGRATED_BRANCH).split()
    assert (paused["paused"], resumed["paused"], said_built_again(resumed)) == (True, True, [said])
    assert [notice["text"] for notice in noticed(w, "card_built_again")] == [told]
    assert (report["done"], said_built_again(report)) == (True, [])
    assert (first[0] in held, commit_of(branch(w, "a1")) in held) == (False, True)


@pytest.mark.parametrize("stopped_at, above", [
    pytest.param(("a1", "review"), ["b1", "c1"], id="while it is built again"),
    pytest.param(("c2", "implement"), ["b1", "c1", "c2"], id="once it is built again"),
])
def test_a_resumed_run_that_plans_again_does_not_tell_of_a_card_built_again_a_second_time(stopped_at, above):
    steers: list[Steering] = []
    w, _first = a1_opened_under_b1_and_c1(lambda w: {stopped_at: lambda: steers[-1].stop.request("pause")})
    steers.append(Steering(w))
    assert run_milestone(w, steers[-1].supervisors)["paused"] is True
    planned = len(noticed(w, "board_replan"))
    playing(w, calls={("c2", "review"): lambda: joined(w, CardSeed("c3", parent="C", blocked_by=["c2"]))})

    report = resume_milestone(w)

    [told, said] = [built_again_under(w, "a1", cards, ["B", "C"], "A") for cards in (["b1", "c1"], above)]
    assert (report["done"], len(noticed(w, "board_replan")) - planned, "c3" in launched(w)) == (True, 1, True)
    assert [notice["text"] for notice in noticed(w, "card_built_again")] == [told]
    assert said_built_again(report) == [said]


def branch_deleted(w: Wired, title: str) -> None:
    """The branch of the subtask `title` and its worktree deleted by hand."""
    git(REPO, "worktree", "remove", "--force", str(worktree_for(REPO, branch(w, title))))
    git(REPO, "branch", "-D", branch(w, title))


def lost_branch(w: Wired, title: str, leave: str = "cancel it") -> str:
    """What to do about the card `title`, whose branch is gone; `leave` is how to go on without it."""
    return (
        f"branch {branch(w, title)} of card {w.ids[title]} is gone: bring it back, or set the card to `todo` to build it"
        f" again, or {leave} to go on without it, then `unlit resume {run_id(w)}`"
    )


@pytest.mark.parametrize("cards, left", [
    pytest.param(("a1", "a2"), ["B", "A"], id="the last card of a story"),
    pytest.param(("a2",), ["B"], id="the only card of a story"),
])
def test_a_canceled_built_card_whose_branch_is_gone_drops_out_of_its_stack(cards, left):
    w = a_red_join(a_story("B", "b1"), a_story("A", *cards))
    name = branch(w, "a2")
    branch_deleted(w, "a2")
    marked(w, "a2", "canceled")

    report = resumed_afresh(w, out(w, "a2", "it is canceled"))

    assert (report.get("done"), report["integrated"]["merged"]) == (True, [w.ids[title] for title in left]), report
    assert report["warnings"][0] == (
        f"card {w.ids['a2']} is out of its story's stack: it is canceled, and its branch {name} does not exist; "
        "a card built on it may still hold its work"
    )
    assert w.statuses()["a2"] == "canceled"


def test_a_built_card_canceled_and_its_branch_deleted_while_the_milestone_runs_is_named_once_as_left_out():
    w = a_board(a_story("A", "a1", "a2"), a_story("B", "b1", "b2"))

    def dropped() -> None:
        branch_deleted(w, "a2")
        marked(w, "a2", "canceled")
        joined(w, CardSeed("b3", parent="B", blocked_by=["b2"]))

    playing(w, calls={("b1", "implement"): dropped})

    report = run_milestone(w)

    text = (
        f"card {w.ids['a2']} is out of its story's stack: it is canceled, and its branch {branch(w, 'a2')} does not exist; "
        "a card built on it may still hold its work"
    )
    assert (report["done"], left_out_warnings(report), held_by_the_integration([branch(w, "a1")])) == (True, [text], [True])
    assert [notice["text"] for notice in noticed(w, "board_fault_known")] == [text]


def test_a_resumed_run_that_plans_again_does_not_tell_of_a_lost_branch_a_second_time():
    w = a_board(a_story("A", "a1", "a2"), a_story("B", "b1", "b2"))
    steer = Steering(w)

    def dropped() -> None:
        branch_deleted(w, "a2")
        marked(w, "a2", "canceled")
        joined(w, CardSeed("b3", parent="B", blocked_by=["b2"]))

    playing(w, calls={("b1", "implement"): dropped, ("b2", "implement"): lambda: steer.stop.request("pause")})
    paused = run_milestone(w, steer.supervisors)
    planned = len(noticed(w, "board_replan"))
    playing(w, calls={("b2", "review"): lambda: joined(w, CardSeed("b4", parent="B", blocked_by=["b3"]))})

    report = resume_milestone(w)

    text = (
        f"card {w.ids['a2']} is out of its story's stack: it is canceled, and its branch {branch(w, 'a2')} does not exist; "
        "a card built on it may still hold its work"
    )
    assert (paused["paused"], planned, len(noticed(w, "board_replan"))) == (True, 1, 2)
    assert (report["done"], "b4" in launched(w), left_out_warnings(report)) == (True, True, [text])
    assert [notice["text"] for notice in noticed(w, "board_fault_known")] == [text]


def test_a_built_card_canceled_with_its_branch_deleted_that_no_replan_saw_is_left_out_by_the_next_resume():
    w = a_board(a_story("A", "a1", "a2"), a_story("B", "b1"))

    def dropped() -> None:
        branch_deleted(w, "a2")
        marked(w, "a2", "canceled")

    playing(w, calls={("b1", "implement"): dropped})

    first = run_milestone(w)
    report = resume_milestone(w)

    way = lost_branch(w, "a2", "when `origin` does not hold it either, leave it canceled")
    assert (first["phase"], first["detail"].endswith(f"; {way}")) == ("integrate", True), first
    assert (report["done"], len(left_out_warnings(report))) == (True, 1)


@pytest.mark.parametrize("follow, twice", [
    pytest.param("todo", 2, id="built again"), pytest.param("canceled", 1, id="canceled"),
])
def test_a_built_card_whose_branch_is_gone_ends_the_run_with_the_ways_out(follow, twice):
    w = a_red_join(a_story("A", "a1", "a2"))
    built = commit_of(branch(w, "a2"))
    branch_deleted(w, "a2")

    refused = resume_milestone(w)
    marked(w, "a2", follow)
    earlier = f"another build of card {w.ids['a2']} (commit {built[:8]})"
    report = resumed_afresh(w, earlier if follow == "todo" else out(w, "a2", "it is canceled"))

    assert (refused["phase"], refused["story"], refused["detail"]) == (
        "integrate", w.ids["A"],
        f"cannot integrate into {INTEGRATED_BRANCH}: story tip {branch(w, 'a2')} does not exist in {REPO}; "
        f"{lost_branch(w, 'a2')}",
    )
    assert (report.get("done"), phases(w).count(("a2", "implement"))) == (True, twice), report


def built_once_more(w: Wired) -> None:
    marked(w, "a1", "todo")


def gone_on_without(w: Wired) -> None:
    marked(w, "a1", "canceled")
    rechained(w, "a2")


@pytest.mark.parametrize("status, leave", [
    pytest.param("done", "cancel it and block the next card by the one before it instead", id="done"),
    pytest.param("canceled", "block the next card by the one before it instead", id="canceled"),
])
@pytest.mark.parametrize("follow, held", [
    pytest.param(built_once_more, ["a1", "a2"], id="built again"), pytest.param(gone_on_without, ["a2"], id="left out"),
])
def test_a_new_card_after_a_built_card_whose_branch_is_gone_ends_the_run_with_the_ways_out(status, leave, follow, held):
    w = a_red_join(a_story("A", "a1"))
    built = commit_of(branch(w, "a1"))
    branch_deleted(w, "a1")
    marked(w, "a1", status)
    joined(w, CardSeed("a2", parent="A", blocked_by=["a1"]))

    refused = resume_milestone(w)
    follow(w)
    earlier = f"another build of card {w.ids['a1']} (commit {built[:8]})"
    report = resumed_afresh(w, earlier if follow is built_once_more else out(w, "a1", "it is canceled"))

    assert (refused["escalated"], refused["subtask"], refused["failed_phase"]) == (True, w.ids["a2"], "worktree")
    assert refused["detail"].endswith(f"; {lost_branch(w, 'a1', leave)}")
    assert (report.get("done"), all(held_by_the_integration([branch(w, title) for title in held]))) == (True, True), report
    assert phases(w).count(("a1", "implement")) == len(held)


def escalated_again(w: Wired) -> Steering:
    playing(w, {"review": [BLOCKED]})
    return Steering(w)


def paused_after_the_base(w: Wired) -> Steering:
    steer = Steering(w)
    playing(w, calls={("c1", "implement"): lambda: steer.stop.request("pause")})
    return steer


@pytest.mark.parametrize("arrange, shape", [
    pytest.param(escalated_again, {"escalated": True, "detail": BLOCKED_DETAIL}, id="escalated"),
    pytest.param(paused_after_the_base, {"paused": True}, id="paused"),
])
def test_every_resumed_report_says_resumed(arrange, shape):
    w = two_stories_and_their_dependent()
    paused_during(w, "c1", "validate_spec")
    steer = arrange(w)

    report = resume_milestone(w, steer.supervisors)

    assert ({key: report[key] for key in shape}, report["resumed"], report["run_id"], report["bases"]) == (
        shape, True, run_id(w), [the_base_of_c(w)],
    )
    assert list(report)[-2:] == ["resumed", "bases"]


def test_resuming_a_run_recorded_before_milestone_id_stamps_it():
    w = two_stories()
    paused_during(w, "a1", "implement")
    records = w.app.ports.runs.records
    with records.hold(run_id(w), ()):
        records.record_run(stored(w).model_copy(update={"milestone_id": None}))
    before = stored(w).milestone_id
    earlier = len(written(w, "run_upsert"))

    resume_milestone(w)

    assert (before, [row["milestone_id"] for row in written(w, "run_upsert")[earlier:]]) == (None, [w.ids["M"]] * 2)


def test_a_paused_then_resumed_run_leaves_a_paused_then_a_done_run_end():
    w = two_stories()
    first = run_asked_at_the_start(w, "pause")

    again = resume_milestone(w)

    assert (first["paused"], again["done"], len(set(tokens(w)))) == (True, True, 2)
    assert w.posts()["M"] == [
        ended(w, report, total=3, token=token) for report, token in zip((first, again), tokens(w), strict=True)
    ]


def paused_in_the_implementation(w: Wired) -> Steering:
    """A pause parks `a1` once its implementer ends."""
    steer = Steering(w)
    playing(w, calls={("a1", "implement"): lambda: steer.stop.request("pause")})
    return steer


@pytest.mark.parametrize("arrange, status, by_hand, walked", [
    pytest.param(blocked_at_the_review, "escalated", (), ["a1", "a2"], id="escalated"),
    pytest.param(paused_in_the_implementation, "stopped", (), ["a1", "a2"], id="paused"),
    pytest.param(blocked_at_the_review, "escalated", ("a1", "a2"), [], id="finished-by-hand"),
])
def test_resuming_a_story_run_finishes_only_that_story(arrange, status, by_hand, walked):
    w = two_stories()
    story = run_story(w, "A", arrange(w).supervisors)["run_id"]
    interrupted = stored(w, story).status
    finished_by_hand(w, *by_hand)
    playing(w)

    report = resume_milestone(w, run=story)

    assert (interrupted, report["done"], report["resumed"], report["run_id"], launched(w), report["completed"]) == (
        status, True, True, story, walked, [w.ids[title] for title in walked],
    )
    assert ("integrated" in report, merged_into_the_integration(w), stored(w, story).status) == (False, [], "done")


REPLAN_WRITES = ("the claim swap", "the preparation", "the notice", "the refusal comment")


def held_in_a_replan(w: Wired, where: str, monkeypatch: pytest.MonkeyPatch) -> Held:
    """A `Held` on the write `where` names of the replan that `a3`, joining `A` while `a1` is implemented, causes:
    `the claim swap`, the program's `records.reclaim` once `a3` joined; `the preparation`, the program's
    `board.write_lock` call once a `records.reclaim` returned after `a3` joined; `the notice`, the program's
    `records.record_notice` of the `board_replan` notice; `the refusal comment`, the program's
    `board.comment_add` on `M` once `a3`, joined with no blocker, has the replan's read refused."""
    chained = [] if where == "the refusal comment" else ["a1"]
    playing(w, calls={("a1", "implement"): lambda: joined(w, CardSeed("a3", parent="A", blocked_by=chained))})
    records, board = w.app.ports.runs.records, w.app.ports.runs.board
    if where == "the claim swap":
        held = Held(lambda *_: "a3" in w.ids)
        monkeypatch.setattr(records, "reclaim", held.before(records.reclaim))
        return held
    if where == "the preparation":
        swapped = threading.Event()
        real = records.reclaim

        def reclaim(*args: Any, **kwargs: Any) -> Any:
            answer = real(*args, **kwargs)
            if "a3" in w.ids:
                swapped.set()
            return answer

        monkeypatch.setattr(records, "reclaim", reclaim)
        held = Held(lambda *_: swapped.is_set())
        monkeypatch.setattr(board, "write_lock", held.before(board.write_lock))
        return held
    if where == "the notice":
        held = Held(lambda _kind, payload, *_: payload.get("code") == "board_replan")
        monkeypatch.setattr(records, "record_notice", held.before(records.record_notice))
        return held
    held = Held(lambda card, *_: card == w.ids["M"] and "a3" in w.ids)
    monkeypatch.setattr(board, "comment_add", held.before(board.comment_add))
    return held


def a_board_held_in(where: str, monkeypatch: pytest.MonkeyPatch) -> tuple[Wired, Held]:
    """A board of `M` whose run is held in `where`: at `git fetch origin`; at the reading of the clock made while the
    board call `where` names is under way (`the start flush`, `the re-roll`, `the run-end comment`); or, for
    `the claim swap`, `the preparation`, `the notice` and `the refusal comment`, in that write of the replan the join of `a3` causes
    (`held_in_a_replan`)."""
    if where == "the re-roll":
        w = a_board(a_story("A", "a1", "a2", done=["a1", "a2"]))
        finished(w, "a2")
    else:
        w = a_board(a_story("A", "a1"))
    if where in REPLAN_WRITES:
        return w, held_in_a_replan(w, where, monkeypatch)
    if where == "the fetch":
        git(REPO, "remote", "add", "origin", str(TEMPLATE))
        held = Held(lambda argv, *_: "fetch" in argv)
        monkeypatch.setattr(w.fakes.git, "run", held.before(w.fakes.git.run))
        return w, held
    if where == "the start flush":
        a_leftover_comment(w)
    reached = {
        "the start flush": lambda: bool(w.posts()["M"]),
        "the re-roll": board_is_locked,
        "the run-end comment": lambda: bool(w.posts()["M"]),
    }[where]
    held = Held(reached)
    monkeypatch.setattr(w.fakes.clock, "now", held.before(w.fakes.clock.now))
    return w, held


@pytest.mark.parametrize("where", ["the fetch", "the start flush", "the re-roll", "the run-end comment"])
def test_the_loop_keeps_turning_while_a_milestones_board_or_git_call_blocks(where, monkeypatch):
    w, held = a_board_held_in(where, monkeypatch)

    async def beside_a_sibling() -> dict[str, Any]:
        task = asyncio.create_task(w.milestone_runs().run_async(**run_of_m(w)))
        assert await asyncio.to_thread(held.entered.wait, HANG_GUARD)
        held.go.set()
        return await task

    report = asyncio.run(beside_a_sibling())

    assert (report["done"], held.released) == (True, [True])


@pytest.mark.parametrize("where, rows", [
    pytest.param("the start flush", ["started"], id="the start flush"),
    pytest.param("the re-roll", ["started"], id="the re-roll"),
    pytest.param("the run-end comment", ["started", "done"], id="the run-end comment"),
])
def test_a_cancel_during_a_call_under_the_hold_waits_for_it_before_the_hold_is_released(where, rows, monkeypatch):
    w, held = a_board_held_in(where, monkeypatch)

    async def cancelled() -> tuple[bool, int]:
        task = asyncio.create_task(w.milestone_runs().run_async(**run_of_m(w)))
        assert await asyncio.to_thread(held.entered.wait, HANG_GUARD)
        task.cancel()
        for _ in range(100):
            await asyncio.sleep(0)
        waiting = (task.done(), len(lease_rows(w)))
        held.go.set()
        with pytest.raises(asyncio.CancelledError):
            await task
        return waiting

    waiting = asyncio.run(cancelled())

    assert (waiting, held.released, lease_rows(w), run_rows(w)) == ((False, 1), [True], [], rows)


class EndsNoted(ReplanService):
    """The replan `w.replans()` builds, adding `("the replan", held.returned)` to `ends` when a `replan` ends, however it
    ends, and each watch it made to `watches`."""

    def __init__(self, w: Wired, held: Held, ends: list[tuple[str, bool]]) -> None:
        ports = w.app.ports.runs
        super().__init__(
            w.milestone_preflights(), ports.board, ports.records, unscripted(w), PlanWatchService, w.fakes.clock,
        )
        self.held, self.ends = held, ends
        self.watches: list[PlanWatchService] = []

    def watch(self, pre: MilestonePreflight) -> PlanWatchService:
        self.watches.append(super().watch(pre))
        return self.watches[-1]

    async def replan(self, *args: Any, **given: Any) -> Any:
        try:
            return await super().replan(*args, **given)
        finally:
            self.ends.append(("the replan", self.held.returned.is_set()))


def noting_the_release(w: Wired, held: Held, ends: list[tuple[str, bool]], monkeypatch: pytest.MonkeyPatch) -> None:
    """From now on `("the hold", held.returned)` is added to `ends` whenever a hold of `w`'s records was released."""
    records = w.app.ports.runs.records
    real = records.hold

    @contextlib.contextmanager
    def hold(*args: Any) -> Iterator[str]:
        try:
            with real(*args) as token:
                yield token
        finally:
            ends.append(("the hold", held.returned.is_set()))

    monkeypatch.setattr(records, "hold", hold)


@pytest.mark.parametrize("where, codes", [
    pytest.param("the claim swap", [], id="the claim swap"),
    pytest.param("the preparation", [], id="the preparation"),
    pytest.param("the notice", ["board_replan"], id="the notice"),
    pytest.param("the refusal comment", ["board_change_refused"], id="the refusal comment"),
])
def test_a_cancel_during_a_write_of_a_replan_waits_for_it_before_the_hold_is_released(where, codes, monkeypatch):
    """A cancel reaches the replan on the loop alone, no thread between, so a replan that does not wait ends within the
    loop turns made here, while its write is still held."""
    w, held = a_board_held_in(where, monkeypatch)
    ends: list[tuple[str, bool]] = []
    replans = EndsNoted(w, held, ends)
    noting_the_release(w, held, ends, monkeypatch)

    async def cancelled() -> tuple[bool, int]:
        task = asyncio.create_task(w.milestone_runs(replans=replans).run_async(**run_of_m(w)))
        assert await asyncio.to_thread(held.entered.wait, HANG_GUARD)
        task.cancel()
        for _ in range(100):
            await asyncio.sleep(0)
        waiting = (task.done(), len(lease_rows(w)))
        held.go.set()
        with pytest.raises(asyncio.CancelledError):
            await task
        return waiting

    waiting = asyncio.run(cancelled())

    assert ends == [("the replan", True), ("the hold", True)]
    assert (waiting, held.released, lease_rows(w), run_rows(w)) == ((False, 1), [True], [], ["started"])
    assert ([payload["code"] for payload in written(w, "warning")], [watch.asked for watch in replans.watches]) == (
        codes, [True],
    )


def one_run_with_one_replan(
    w: Wired, report: dict[str, Any], built: list[tuple[str, str]], *, added: Sequence[str] = (),
    removed: Sequence[str] = (),
) -> None:
    """Assert that `report` is of one run of `M` that ended `done` under one run id and one lease, its run rows
    `started` then `done`; that the run completed and launched the subtasks `built` names, in its order, each launched
    for `implement` once and on the base `built` gives it; that `a1` is `done` on the board; that the run recorded
    exactly one `board_replan` notice, whose `added` and `removed` are the ids of the titles `added` and `removed`; and
    that the integration merged only the story `A` and holds the branch of the last subtask of `built`."""
    titles = [title for title, _ in built]
    notices = [payload for payload in written(w, "warning") if payload.get("code") == "board_replan"]
    assert (report["done"], report["run_id"], len(tokens(w)), run_rows(w)) == (True, run_id(w), 1, ["started", "done"])
    assert (report["completed"], launched(w), driven(w)) == ([w.ids[title] for title in titles], titles, built)
    assert [phases(w).count((title, "implement")) for title in titles] == [1] * len(titles)
    assert w.statuses()["a1"] == "done"
    assert [(notice["added"], notice["removed"]) for notice in notices] == [
        ([w.ids[title] for title in added], [w.ids[title] for title in removed]),
    ]
    assert report["integrated"]["merged"] == [w.ids["A"]]
    assert git(REPO, "merge-base", "--is-ancestor", branch(w, titles[-1]), INTEGRATED_BRANCH) == ""


def test_behaviour_1_a_card_added_while_the_milestone_runs_is_built_by_the_same_run():
    w = a_board(a_story("A", "a1", "a2"))
    playing(w, calls={("a1", "implement"): lambda: joined(w, CardSeed("a3", parent="A", blocked_by=["a2"]))})

    report = run_milestone(w)

    one_run_with_one_replan(w, report, [("a1", "main"), ("a2", branch(w, "a1")), ("a3", branch(w, "a2"))], added=["a3"])


def test_behaviour_1_a_card_canceled_before_it_starts_is_never_built():
    w = a_board(a_story("A", "a1", "a2", "a3"))

    def canceled_and_rechained() -> None:
        marked(w, "a2", "canceled")
        rechained(w, "a3", "a1")

    playing(w, calls={("a1", "implement"): canceled_and_rechained})

    report = run_milestone(w)

    one_run_with_one_replan(w, report, [("a1", "main"), ("a3", branch(w, "a1"))], removed=["a2"])
    assert ([title for title, _ in phases(w) if title == "a2"], w.statuses()["a2"]) == ([], "canceled")
    assert git(REPO, "branch", "--list", branch(w, "a2")) == ""


def test_behaviour_1_cards_reordered_before_they_start_are_built_in_the_new_order():
    w = a_board(a_story("A", "a1", "a2", "a3"))

    def reordered() -> None:
        rechained(w, "a3", "a1")
        rechained(w, "a2", "a3")

    playing(w, calls={("a1", "implement"): reordered})

    report = run_milestone(w)

    one_run_with_one_replan(w, report, [("a1", "main"), ("a3", branch(w, "a1")), ("a2", branch(w, "a3"))])


def first_brief(w: Wired, title: str) -> str:
    """The text of the brief of the first launch of an agent for the card `title`."""
    agent = w.fakes.launcher.agent
    assert agent is not None
    briefs = [launch.brief for launch in agent.launches if launch.brief.parent.parent.name == w.ids[title]]
    assert briefs, f"no launch for {title}"
    return briefs[0].read_text()


def noticed(w: Wired, code: str) -> list[dict[str, Any]]:
    """The payload of each `warning` event of `code` the store took, oldest first."""
    return [payload for payload in written(w, "warning") if payload.get("code") == code]


def comments_on(w: Wired, title: str, first_line: str) -> list[str]:
    """The body of each comment `unlit` put on the card `title` whose first line is `first_line`, in the order the
    board added them."""
    return [body for card, body in posted(w) if card == w.ids[title] and body.splitlines()[0] == first_line]


def test_behaviour_2_a_card_edited_before_it_starts_is_built_from_the_new_text():
    w = a_board(a_story("A", "a1", "a2"))
    described(w, "a2", "the old text of a2")
    playing(w, calls={("a1", "implement"): lambda: described(w, "a2", "the new text of a2")})

    report = run_milestone(w)

    assert (report["done"], launched(w)) == (True, ["a1", "a2"])
    brief = first_brief(w, "a2")
    assert ("the new text of a2" in brief, "the old text of a2" in brief) == (True, False)
    assert (noticed(w, "board_replan"), noticed(w, "card_edited_while_running")) == ([], [])


def test_behaviour_3_the_card_in_hand_edited_is_not_interrupted_and_gets_a_review_comment():
    w = a_board(a_story("A", "a1", "a2"))
    playing(w, calls={("a1", "implement"): lambda: described(w, "a1", "the new text of a1")})

    report = run_milestone(w)

    expected = compose_edited_while_running(
        run_id=report["run_id"], card_id=w.ids["a1"], fields=("description",), title="a1",
        description="the new text of a1",
    )
    assert report["done"] is True
    assert [phases(w).count(("a1", phase)) for phase in TASK_PHASES] == [1] * len(TASK_PHASES)
    assert w.statuses()["a1"] == "done"
    assert comments_on(w, "a1", "unlit: review needed, this card was edited while it was built") == [expected.body]
    assert expected.body.splitlines()[1] == "changed: description"
    assert [(notice["fields"], notice["text"]) for notice in noticed(w, "card_edited_while_running")] == [(
        ["description"], f"card {w.ids['a1']} was edited while it was built: its description changed; it needs review",
    )]
    assert launched(w) == ["a1", "a2"]
    assert driven(w) == [("a1", "main"), ("a2", branch(w, "a1"))]


def test_behaviour_4_the_card_in_hand_canceled_keeps_its_work_in_the_stack_and_says_how_to_drop_it():
    w = a_board(a_story("A", "a1", "a2"))

    def canceled_then_joined() -> None:
        marked(w, "a1", "canceled")
        joined(w, CardSeed("a3", parent="A", blocked_by=["a2"]))

    playing(w, calls={("a1", "implement"): canceled_then_joined})

    report = run_milestone(w)

    expected = compose_canceled_while_running(
        run_id=report["run_id"], card_id=w.ids["a1"], status="canceled", branch=branch(w, "a1"),
    )
    assert (report["done"], phases(w).count(("a1", "implement")), w.statuses()["a1"]) == (True, 1, "canceled")
    assert [notice["added"] for notice in noticed(w, "board_replan")] == [[w.ids["a3"]]]
    assert launched(w) == ["a1", "a2", "a3"]
    assert driven(w) == [("a1", "main"), ("a2", branch(w, "a1")), ("a3", branch(w, "a2"))]
    assert git(REPO, "merge-base", "--is-ancestor", branch(w, "a1"), INTEGRATED_BRANCH) == ""
    assert report["integrated"]["merged"] == [w.ids["A"]]
    assert comments_on(
        w, "a1", "unlit: this card is canceled, but it was already being built, so it was finished",
    ) == [expected.body]
    assert f"its work is kept on branch {branch(w, 'a1')}" in expected.body
    assert "to drop the work, revert its commits in a later card" in expected.body
    assert [(notice["status"], notice["branch"]) for notice in noticed(w, "card_canceled_while_running")] == [
        ("canceled", branch(w, "a1")),
    ]


def test_a_card_that_replaces_the_last_open_card_of_a_story_is_built():
    w = a_board(a_story("A", "a1", "a2"), a_story("B", "b1", blocked_by=["A"]))
    playing(w, calls={
        ("a1", "implement"): lambda: marked(w, "a2", "canceled"),
        ("b1", "implement"): lambda: joined(w, CardSeed("a3", parent="A", blocked_by=["a1"])),
    })

    report = run_milestone(w)

    assert (report["done"], run_rows(w)) == (True, ["started", "done"])
    assert (launched(w), w.statuses()["a2"]) == (["a1", "b1", "a3"], "canceled")
    assert git(REPO, "branch", "--list", branch(w, "a2")) == ""
    assert phases(w).count(("a3", "implement")) == 1
    assert driven(w) == [("a1", "main"), ("b1", branch(w, "a1")), ("a3", branch(w, "a1"))]
    assert [(notice["added"], notice["removed"]) for notice in noticed(w, "board_replan")] == [
        ([], [w.ids["a2"]]), ([w.ids["a3"]], []),
    ]
    assert (w.statuses()["a3"], w.statuses()["A"]) == ("done", "done")
    assert git(REPO, "merge-base", "--is-ancestor", branch(w, "a3"), INTEGRATED_BRANCH) == ""
    assert report["integrated"]["merged"] == [w.ids["A"], w.ids["B"]]


def test_two_replans_in_a_row_over_a_reopened_story_build_its_card():
    w = a_board(
        a_story("A", "a1"), a_story("C", "c1", blocked_by=["A"]), a_story("B", "b1", blocked_by=["C"], done=["B", "b1"]),
    )
    finished(w, "b1")
    playing(w, calls={
        ("a1", "implement"): lambda: joined(w, CardSeed("b2", parent="B", blocked_by=["b1"])),
        ("c1", "implement"): lambda: joined(w, CardSeed("c2", parent="C", blocked_by=["c1"])),
    })

    report = run_milestone(w)

    assert (report["done"], run_rows(w)) == (True, ["started", "done"])
    assert launched(w) == ["a1", "c1", "c2", "b2"]
    assert phases(w).count(("b2", "implement")) == 1
    assert driven(w) == [("a1", "main"), ("c1", branch(w, "a1")), ("c2", branch(w, "c1")), ("b2", branch(w, "b1"))]
    assert [(notice["added"], notice["removed"]) for notice in noticed(w, "board_replan")] == [
        ([w.ids["b2"]], []), ([w.ids["c2"]], []),
    ]
    assert (w.statuses()["b2"], w.statuses()["B"]) == ("done", "done")
    assert git(REPO, "merge-base", "--is-ancestor", branch(w, "b2"), INTEGRATED_BRANCH) == ""
    assert report["integrated"]["merged"] == [w.ids["A"], w.ids["C"], w.ids["B"]]


def test_a_card_under_a_story_finished_before_the_run_is_built_with_the_story_in_progress_before_its_lane_starts():
    w = a_board(a_story("A", "a1"), a_story("B", "b1", done=["B", "b1"]))
    finished(w, "b1")
    seen: list[str] = []

    def add_b2() -> None:
        joined(w, CardSeed("b2", parent="B", blocked_by=["b1"]))
        agent = w.fakes.launcher.agent
        assert isinstance(agent, CallingAgent)
        agent.calls[(w.ids["b2"], "explore")] = lambda: seen.append(w.statuses()["B"])

    playing(w, calls={("a1", "implement"): add_b2})

    report = run_milestone(w)

    assert seen == ["in_progress"]
    assert (report["done"], run_rows(w)) == (True, ["started", "done"])
    assert (launched(w), w.ids["b2"] in report["completed"]) == (["a1", "b2"], True)
    assert [phase for title, phase in phases(w) if title == "b2"] == list(TASK_PHASES)
    assert driven(w) == [("a1", "main"), ("b2", branch(w, "b1"))]
    assert [(notice["added"], notice["removed"]) for notice in noticed(w, "board_replan")] == [([w.ids["b2"]], [])]
    assert (w.statuses()["b2"], w.statuses()["B"]) == ("done", "done")
    assert git(REPO, "merge-base", "--is-ancestor", branch(w, "b2"), INTEGRATED_BRANCH) == ""
    assert report["integrated"]["merged"] == [w.ids["A"], w.ids["B"]]


def test_a_new_card_put_before_the_card_in_hand_is_refused_until_it_is_moved_after_it():
    w = a_board(a_story("A", "a1", "a2"))
    waited: list[float] = []

    def put_before_a1() -> None:
        joined(w, CardSeed("a0", parent="A"))
        rechained(w, "a1", "a0")

    async def pause(seconds: float) -> None:
        waited.append(seconds)
        if len(waited) == 1:
            rechained(w, "a1")
            rechained(w, "a0", "a1")
            rechained(w, "a2", "a0")

    playing(w, calls={("a1", "implement"): put_before_a1})

    report = run_milestone(w, replans=w.replans(pause))

    refusal = (
        f"CardShapeError: built work: card {w.ids['a0']} is open and stands before card {w.ids['a1']}, which this run "
        "already built; set it done again, or move it after the built cards"
    )
    assert (report["done"], run_rows(w), waited) == (True, ["started", "done"], [60.0])
    assert [notice["text"] for notice in noticed(w, "board_change_refused")] == [refusal]
    assert [phases(w).count(("a1", phase)) for phase in TASK_PHASES] == [1] * len(TASK_PHASES)
    assert launched(w) == ["a1", "a0", "a2"]
    assert driven(w) == [("a1", "main"), ("a0", branch(w, "a1")), ("a2", branch(w, "a0"))]
    assert [(notice["added"], notice["removed"]) for notice in noticed(w, "board_replan")] == [([w.ids["a0"]], [])]
    assert (w.statuses()["a0"], w.statuses()["a1"]) == ("done", "done")
    assert git(REPO, "merge-base", "--is-ancestor", branch(w, "a2"), INTEGRATED_BRANCH) == ""
    assert report["integrated"]["merged"] == [w.ids["A"]]


def cut(w: Wired, title: str, start: str) -> None:
    """The branch of the subtask `title` made, pointing at one new commit whose parent is `start` and whose tree is
    `start`'s; the working directory of `REPO` is not touched."""
    tree = git(REPO, "rev-parse", f"{start}^{{tree}}").strip()
    commit = git(REPO, "commit-tree", tree, "-p", start, "-m", f"finish {title}").strip()
    git(REPO, "branch", branch(w, title), commit)


def test_a_card_built_on_main_by_another_run_while_the_milestone_ran_ends_it_escalated_and_starts_nothing_on_it():
    w = a_board(a_story("A", "a1", "a2"))
    waited: list[float] = []

    def built_on_main() -> None:
        joined(
            w, CardSeed("a3", parent="A", blocked_by=["a2"], status="done"), CardSeed("a4", parent="A", blocked_by=["a3"]),
        )
        cut(w, "a3", "main")

    async def pause(seconds: float) -> None:
        waited.append(seconds)

    playing(w, calls={("a2", "review"): built_on_main})

    report = run_milestone(w, replans=w.replans(pause))

    refusal = (
        f"CardShapeError: stack: branch {branch(w, 'a3')} of done card {w.ids['a3']}, which this run did not build, "
        f"does not hold {branch(w, 'a2')}, the branch of the card before it; merge {branch(w, 'a2')} into "
        f"{branch(w, 'a3')}, or cancel card {w.ids['a3']}"
    )
    assert (report["escalated"], report["phase"], report["story"], report["files"], report["detail"]) == (
        True, "replan", None, [], refusal,
    )
    assert "done" not in report
    assert report["completed"] == [w.ids["a1"], w.ids["a2"]]
    assert run_rows(w) == ["started", "escalated"]
    assert waited == [60.0] * (BOARD_WAIT_POLLS - 1)
    assert [notice["text"] for notice in noticed(w, "board_change_refused")] == [refusal]
    assert noticed(w, "board_replan") == []
    assert launched(w) == ["a1", "a2"]
    assert phases(w).count(("a4", "implement")) == 0
    assert git(REPO, "branch", "--list", branch(w, "a4")) == ""
    assert merged_into_the_integration(w) == []
    assert git(REPO, "branch", "--list", INTEGRATED_BRANCH) == ""
    assert (w.statuses()["a3"], w.statuses()["a4"]) == ("done", "todo")


def test_a_card_added_and_built_by_another_run_between_two_picks_is_integrated():
    w = a_board(a_story("A", "a1", "a2"))

    def built_on_a2() -> None:
        joined(w, CardSeed("a3", parent="A", blocked_by=["a2"], status="done"))
        cut(w, "a3", branch(w, "a2"))

    playing(w, calls={("a2", "review"): built_on_a2})

    report = run_milestone(w)

    assert (report["done"], run_rows(w)) == (True, ["started", "done"])
    assert [(notice["added"], notice["removed"]) for notice in noticed(w, "board_replan")] == [([], [])]
    assert noticed(w, "board_change_refused") == []
    assert launched(w) == ["a1", "a2"]
    assert phases(w).count(("a3", "implement")) == 0
    assert driven(w) == [("a1", "main"), ("a2", branch(w, "a1"))]
    assert (w.statuses()["a3"], w.statuses()["A"]) == ("done", "done")
    assert git(REPO, "merge-base", "--is-ancestor", branch(w, "a3"), INTEGRATED_BRANCH) == ""
    assert report["integrated"]["merged"] == [w.ids["A"]]


def test_a_card_set_done_by_hand_is_refused_until_it_is_canceled_and_the_next_one_re_chained():
    w = a_board(a_story("A", "a1", "a2", "a3"))
    waited: list[float] = []

    async def pause(seconds: float) -> None:
        waited.append(seconds)
        if len(waited) == 1:
            marked(w, "a2", "canceled")
            rechained(w, "a3", "a1")

    playing(w, calls={("a1", "implement"): lambda: marked(w, "a2", "done")})

    report = run_milestone(w, replans=w.replans(pause))

    refusal = (
        f"CardShapeError: stack: card {w.ids['a2']} is done, this run did not build it, and its branch "
        f"{branch(w, 'a2')} does not exist; cancel the card to leave it out of the stack"
    )
    assert (report["done"], run_rows(w), waited) == (True, ["started", "done"], [60.0])
    assert [notice["text"] for notice in noticed(w, "board_change_refused")] == [refusal]
    assert [phases(w).count(("a1", phase)) for phase in TASK_PHASES] == [1] * len(TASK_PHASES)
    assert launched(w) == ["a1", "a3"]
    assert driven(w) == [("a1", "main"), ("a3", branch(w, "a1"))]
    assert [(notice["added"], notice["removed"]) for notice in noticed(w, "board_replan")] == [([], [w.ids["a2"]])]
    assert w.statuses()["a2"] == "canceled"
    assert git(REPO, "branch", "--list", branch(w, "a2")) == ""
    assert git(REPO, "merge-base", "--is-ancestor", branch(w, "a3"), INTEGRATED_BRANCH) == ""
    assert report["integrated"]["merged"] == [w.ids["A"]]


BOARD_DB = DATA / "unlit" / "unlit.db"
"""The board's database under the sandbox data folder, where `a_board` puts it."""


def on_the_board(statement: str) -> None:
    """Run `statement` on the board's database through a connection of its own, closed after it."""
    with contextlib.closing(sqlite3.connect(BOARD_DB, isolation_level=None)) as connection:
        connection.execute(statement)


def refusing(w: Wired, title: str) -> str:
    """The statement that makes the trigger `refuse_the_mark` of the board's database, which aborts every write of the
    status `done` on the card `title` with the message `the board refuses the mark`, and nothing else."""
    return (
        "CREATE TRIGGER refuse_the_mark BEFORE UPDATE OF status ON cards"
        f" WHEN NEW.status = 'done' AND OLD.id = '{w.ids[title]}' BEGIN SELECT RAISE(ABORT, 'the board refuses the mark'); END"
    )


def a_then_b() -> Wired:
    """A board of the story `A` with `a1` then `a2`, and the story `B` with `b1`, blocked by `A`."""
    return a_board(a_story("A", "a1", "a2"), a_story("B", "b1", blocked_by=["A"]))


def a_then_b_built_once(w: Wired, report: dict[str, Any], merged: Sequence[str]) -> None:
    """Assert that `report` is of one run of `M` that ended `done`, its run rows `started` then `done`; that it launched
    `a1`, `a2`, `b1` and `b2` in that order, each for `implement` once and each on the branch of the one before it,
    `a1` on `main`; and that the integration merged the stories `merged`, in that order."""
    titles = ("a1", "a2", "b1", "b2")
    assert (report["done"], run_rows(w)) == (True, ["started", "done"])
    assert launched(w) == list(titles)
    assert [phases(w).count((title, "implement")) for title in titles] == [1, 1, 1, 1]
    assert driven(w) == [("a1", "main"), ("a2", branch(w, "a1")), ("b1", branch(w, "a2")), ("b2", branch(w, "b1"))]
    assert report["integrated"]["merged"] == [w.ids[title] for title in merged]


def test_a_built_card_set_back_to_todo_while_its_lane_runs_is_marked_done_again_and_built_once():
    w = a_board(a_story("A", "a1", "a2"))
    playing(w, calls={("a2", "implement"): lambda: marked(w, "a1", "todo")})

    report = run_milestone(w)

    repaired = f"re-applied the mark 'done' on {w.ids['a1']}: the board said 'todo'"
    assert (report["done"], run_rows(w)) == (True, ["started", "done"])
    assert [notice["text"] for notice in noticed(w, "mark_repaired")] == [repaired]
    assert report["warnings"] == [repaired]
    assert noticed(w, "board_replan") == []
    assert noticed(w, "board_change_refused") == []
    assert [phases(w).count(("a1", phase)) for phase in TASK_PHASES] == [1] * len(TASK_PHASES)
    assert launched(w) == ["a1", "a2"]
    assert driven(w) == [("a1", "main"), ("a2", branch(w, "a1"))]
    assert (w.statuses()["a1"], w.statuses()["A"]) == ("done", "done")
    assert git(REPO, "merge-base", "--is-ancestor", branch(w, "a2"), INTEGRATED_BRANCH) == ""
    assert report["integrated"]["merged"] == [w.ids["A"]]


def test_a_built_card_set_back_to_todo_under_a_built_one_after_its_lane_ended_is_refused_and_not_built_again():
    w = a_then_b()
    waited: list[float] = []

    def set_back_and_added() -> None:
        marked(w, "a1", "todo")
        joined(w, CardSeed("b2", parent="B", blocked_by=["b1"]))

    async def pause(seconds: float) -> None:
        waited.append(seconds)
        if len(waited) == 1:
            marked(w, "a1", "done")

    playing(w, calls={("b1", "implement"): set_back_and_added})

    report = run_milestone(w, replans=w.replans(pause))

    refusal = (
        f"CardShapeError: built work: card {w.ids['a1']} is open and stands before card {w.ids['a2']}, which this run "
        "already built; set it done again, or move it after the built cards"
    )
    a_then_b_built_once(w, report, ["A", "B"])
    assert waited == [60.0]
    assert [notice["text"] for notice in noticed(w, "board_change_refused")] == [refusal]
    assert [(notice["added"], notice["removed"]) for notice in noticed(w, "board_replan")] == [([w.ids["b2"]], [])]
    assert [phases(w).count(("a1", phase)) for phase in TASK_PHASES] == [1] * len(TASK_PHASES)
    assert w.statuses()["a1"] == "done"
    assert git(REPO, "merge-base", "--is-ancestor", branch(w, "b2"), INTEGRATED_BRANCH) == ""


def test_a_built_card_planned_again_and_then_canceled_is_not_built_a_second_time():
    w = a_then_b()

    def planned_again() -> None:
        marked(w, "a2", "todo")
        joined(w, CardSeed("b2", parent="B", blocked_by=["b1"]))
        rechained(w, "B")
        rechained(w, "A", "B")
        agent = w.fakes.launcher.agent
        assert isinstance(agent, CallingAgent)
        agent.calls[(w.ids["b2"], "implement")] = lambda: marked(w, "a2", "canceled")

    playing(w, calls={("b1", "implement"): planned_again})

    report = run_milestone(w)

    a_then_b_built_once(w, report, ["B", "A"])
    assert w.statuses()["a2"] == "canceled"
    assert [(notice["added"], notice["removed"]) for notice in noticed(w, "board_replan")] == [
        ([w.ids["b2"]], []), ([], []),
    ]
    assert noticed(w, "board_change_refused") == []
    assert [phases(w).count(("a2", phase)) for phase in TASK_PHASES] == [1] * len(TASK_PHASES)
    assert git(REPO, "merge-base", "--is-ancestor", branch(w, "a2"), INTEGRATED_BRANCH) == ""


def test_a_card_whose_done_mark_was_missed_is_built_once():
    w = a_then_b()
    on_the_board(refusing(w, "a1"))

    def mark_allowed_and_added() -> None:
        on_the_board("DROP TRIGGER refuse_the_mark")
        joined(w, CardSeed("b2", parent="B", blocked_by=["b1"]))

    playing(w, calls={("b1", "implement"): mark_allowed_and_added})

    report = run_milestone(w)

    repaired = f"re-applied the mark 'done' on {w.ids['a1']}: the board said 'in_progress'"
    a_then_b_built_once(w, report, ["A", "B"])
    assert [notice["text"] for notice in noticed(w, "mark_repaired")] == [repaired]
    assert repaired in report["warnings"]
    assert any(
        "best-effort phase 'mark_done' failed" in each and "the board refuses the mark" in each for each in report["warnings"]
    )
    assert [(notice["added"], notice["removed"]) for notice in noticed(w, "board_replan")] == [([w.ids["b2"]], [])]
    assert noticed(w, "board_change_refused") == []
    assert [phases(w).count(("a1", phase)) for phase in TASK_PHASES] == [1] * len(TASK_PHASES)
    assert w.statuses()["a1"] == "done"


def put_before_a1_while_it_is_built(w: Wired) -> None:
    """From now on `w` launches an agent that, while `a1`'s `implement` runs, adds `a0` under `A` and chains `a1` after
    it."""

    def put_before_a1() -> None:
        joined(w, CardSeed("a0", parent="A"))
        rechained(w, "a1", "a0")

    playing(w, calls={("a1", "implement"): put_before_a1})


def built_work_refusal(w: Wired) -> str:
    """The refusal text of a plan in which the open `a0` stands before the built `a1`."""
    return (
        f"CardShapeError: built work: card {w.ids['a0']} is open and stands before card {w.ids['a1']}, which this run "
        "already built; set it done again, or move it after the built cards"
    )


def test_a_run_killed_while_it_waits_for_the_board_resumes_from_the_board():
    w = a_board(a_story("A", "a1", "a2"))
    waited: list[float] = []

    async def killing(seconds: float) -> None:
        waited.append(seconds)
        raise Killed()

    put_before_a1_while_it_is_built(w)

    with pytest.raises(Killed):
        run_milestone(w, replans=w.replans(killing))

    refusal = built_work_refusal(w)
    assert waited == [60.0]
    assert (run_rows(w), stored(w).status, lease_rows(w)) == (["started"], "started", [])
    assert [notice["text"] for notice in noticed(w, "board_change_refused")] == [refusal]
    assert noticed(w, "board_replan") == []
    assert launched(w) == ["a1"]

    rechained(w, "a1")
    rechained(w, "a0", "a1")
    rechained(w, "a2", "a0")
    report = resume_milestone(w)

    titles = ("a1", "a0", "a2")
    assert (report["done"], report["resumed"], run_rows(w)) == (True, True, ["started", "started", "done"])
    assert report["completed"] == [w.ids["a0"], w.ids["a2"]]
    assert launched(w) == list(titles)
    assert [phases(w).count((title, phase)) for title in titles for phase in TASK_PHASES] == (
        [1] * (len(titles) * len(TASK_PHASES))
    )
    assert driven(w) == [("a1", "main"), ("a0", branch(w, "a1")), ("a2", branch(w, "a0"))]
    assert lease_rows(w) == []
    assert [notice["text"] for notice in noticed(w, "board_change_refused")] == [refusal]
    assert git(REPO, "merge-base", "--is-ancestor", branch(w, "a2"), INTEGRATED_BRANCH) == ""
    assert report["integrated"]["merged"] == [w.ids["A"]]


def test_a_run_killed_as_it_posts_the_comments_of_an_edited_card_posts_the_rest_when_it_is_resumed(monkeypatch):
    w = a_board(a_story("A", "a1", "a2"))
    board = w.app.ports.runs.board
    real = board.comment_add
    playing(w, calls={("a1", "implement"): lambda: retitled(w, "a1", "a1 with another title")})

    def dying(*_args: object, **_given: object) -> str:
        raise Killed()

    monkeypatch.setattr(board, "comment_add", dying)
    with pytest.raises(Killed):
        run_milestone(w)
    monkeypatch.setattr(board, "comment_add", real)

    report = resume_milestone(w)

    assert report["done"] is True
    assert len(comments_on(w, "a1", "unlit: review needed, this card was edited while it was built")) == 1


def test_a_story_whose_last_open_card_is_canceled_after_a_replan_is_recorded_done():
    w = a_board(a_story("A", "a1", "a2"), a_story("B", "b1"))
    playing(w, calls={
        ("a1", "implement"): lambda: rechained(w, "A", "B"), ("b1", "implement"): lambda: marked(w, "a2", "canceled"),
    })

    report = run_milestone(w)

    assert (report["done"], launched(w), len(noticed(w, "board_replan"))) == (True, ["a1", "b1"], 2)
    assert {story.title: story.status for story in stored(w).stories if story.title in ("A", "B")} == {"A": "done", "B": "done"}


def test_the_report_names_the_card_of_a_story_that_did_not_start_again_after_a_replan():
    w = a_board(a_story("A", "a1", "a2"), a_story("B", "b1", "b2"))
    playing(w, calls={
        ("a1", "implement"): lambda: rechained(w, "A", "B"), ("b1", "implement"): lambda: marked(w, "a2", "canceled"),
    })

    report = run_milestone(w)

    assert (report["done"], sorted(report["completed"])) == (True, sorted(w.ids[title] for title in ("a1", "b1", "b2")))


def test_an_open_card_renamed_and_then_built_by_hand_is_taken_on_the_branch_of_its_new_title():
    w = a_board(a_story("A", "a1"), a_story("B", "b1", "b2", "b3", blocked_by=["A"], done=["b1"]))
    finished(w, "b1")

    def renamed_and_built() -> None:
        retitled(w, "b2", "b2 with another title")
        git(REPO, "branch", subtask_branch(PREFIX, SubtaskPlan(w.ids["b2"], "b2 with another title", "done")), branch(w, "b1"))
        marked(w, "b2", "done")

    playing(w, calls={("a1", "implement"): renamed_and_built})

    report = run_milestone(w)

    assert (report["done"], sorted(launched(w)), noticed(w, "board_change_refused")) == (True, ["a1", "b3"], [])


def test_a_card_an_earlier_run_finished_keeps_its_branch_when_it_is_renamed_during_the_run():
    w = a_board(a_story("A", "a1"), a_story("B", "b1", "b2", blocked_by=["A"], done=["b1"]))
    finished(w, "b1")
    held = branch(w, "b1")

    def renamed_and_added() -> None:
        retitled(w, "b1", "b1 with another title")
        joined(w, CardSeed("a2", parent="A", blocked_by=["a1"]))

    playing(w, calls={("a1", "implement"): renamed_and_added})

    report = run_milestone(w)

    assert (report["done"], len(noticed(w, "board_replan")), noticed(w, "board_fault_known")) == (True, 1, [])
    assert ("b2", held) in driven(w)
    assert held_by_the_integration([held, branch(w, "b2")]) == [True, True]


def rebuilt_elsewhere(w: Wired, title: str, new_title: str, onto: str) -> str:
    """The branch the card `title`, renamed to `new_title`, has when it is built again outside the run: cut from `onto`
    when it does not exist, with one commit more, the card set `todo` before and `done` after."""
    retitled(w, title, new_title)
    marked(w, title, "todo")
    name = subtask_branch(PREFIX, SubtaskPlan(w.ids[title], new_title, "done"))
    if git(REPO, "branch", "--list", name) == "":
        git(REPO, "branch", name, onto)
    tree = git(REPO, "rev-parse", f"{name}^{{tree}}").strip()
    commit = git(REPO, "commit-tree", tree, "-p", name, "-m", f"build {title} again").strip()
    git(REPO, "update-ref", f"refs/heads/{name}", commit)
    marked(w, title, "done")
    return name


def test_a_finished_card_renamed_and_built_again_elsewhere_is_taken_on_its_new_branch_when_the_run_plans_again():
    w = a_board(a_story("A", "a1"), a_story("B", "b1", "b2", blocked_by=["A"], done=["b1"]))
    finished(w, "b1")
    names: list[str] = []

    def again() -> None:
        names.append(rebuilt_elsewhere(w, "b1", "b1 with another title", "main"))
        joined(w, CardSeed("a2", parent="A", blocked_by=["a1"]))

    playing(w, calls={("a1", "implement"): again})

    report = run_milestone(w)

    assert (report["done"], noticed(w, "board_change_refused")) == (True, [])
    assert ("b2", names[0]) in driven(w)
    assert held_by_the_integration([names[0], branch(w, "b2")]) == [True, True]


def test_a_finished_card_whose_wrong_title_is_put_right_during_the_run_is_taken_on_the_branch_it_has():
    w = a_board(a_story("A", "a1"), a_story("B", "b1", "b2", blocked_by=["A"], done=["b1"]))
    finished(w, "b1")
    retitled(w, "b1", "a wrong title")

    def put_right() -> None:
        retitled(w, "b1", "b1")
        joined(w, CardSeed("b3", parent="B", blocked_by=["b2"]))

    playing(w, calls={("a1", "implement"): put_right})

    report = run_milestone(w)

    assert (report["done"], launched(w), noticed(w, "board_change_refused")) == (True, ["a1", "b2", "b3"], [])
    assert ("b2", branch(w, "b1")) in driven(w)


@pytest.mark.parametrize("new_title", [
    pytest.param("b1 with another title", id="renamed"), pytest.param("b1", id="under-its-old-title"),
])
def test_a_run_never_ends_done_without_the_work_of_a_finished_card_built_again_elsewhere(new_title):
    w = a_board(a_story("A", "a1"), a_story("B", "b1", "b2", blocked_by=["A"], done=["b1"]))
    finished(w, "b1")
    names: list[str] = []

    def again() -> None:
        names.append(rebuilt_elsewhere(w, "b1", new_title, "main"))

    playing(w, calls={("b2", "implement"): again})

    report = run_milestone(w)

    tip = branch(w, "b2")
    assert (report.get("done"), report["escalated"], run_rows(w)) == (None, True, ["started", "escalated"])
    assert report["detail"] == (
        f"card {w.ids['b1']} is finished and {INTEGRATED_BRANCH} does not hold its branch {names[0]}, because {tip}, the tip "
        f"of its story, does not; merge {names[0]} into {tip}, or cancel card {w.ids['b1']} to leave its work out, then "
        f"`unlit resume {run_id(w)}`"
    )

    git(REPO, "update-ref", f"refs/heads/{tip}", git(
        REPO, "commit-tree", git(REPO, "rev-parse", f"{tip}^{{tree}}").strip(), "-p", tip, "-p", names[0], "-m", "merge b1",
    ).strip())
    playing(w)

    assert resume_milestone(w)["done"] is True
    assert held_by_the_integration([names[0], tip]) == [True, True]


def test_a_board_whose_database_stays_locked_while_a_round_is_prepared_does_not_end_the_run(monkeypatch):
    monkeypatch.setattr("unlit.infra.sql.client._BUSY_TIMEOUT", 0.05)
    w = a_board(a_story("A", "a1"), a_story("B", "b1", "b2"))
    locked: list[sqlite3.Connection] = []
    real = w.app.ports.runs.records.reclaim

    def locking(*args: Any, **given: Any) -> Any:
        answer = real(*args, **given)
        locked.append(sqlite3.connect(BOARD_DB, isolation_level=None, check_same_thread=False))
        locked[0].execute("BEGIN IMMEDIATE")
        return answer

    monkeypatch.setattr(w.app.ports.runs.records, "reclaim", locking)

    def set_back_and_added() -> None:
        marked(w, "a1", "in_progress")
        joined(w, CardSeed("b3", parent="B", blocked_by=["b2"]))

    playing(w, calls={("b1", "implement"): set_back_and_added, ("b2", "explore"): lambda: locked[0].close()})

    report = run_milestone(w)

    failed = f"could not re-apply the mark 'done' on {w.ids['a1']}: the board's database cannot be used: database is locked"
    assert (report["done"], len(locked), failed in report["warnings"]) == (True, 1, True)
    assert launched(w) == ["a1", "b1", "b2", "b3"]


def test_a_mark_repaired_before_the_board_refused_the_next_story_is_warned_of(monkeypatch):
    w = a_board(a_story("A", "a1"), a_story("C", "c1"), a_story("B", "b1"))
    board = w.app.ports.runs.board
    real = board.show
    refused_once: list[str] = []

    def set_back_and_added() -> None:
        marked(w, "a1", "in_progress")
        marked(w, "c1", "in_progress")
        joined(w, CardSeed("b2", parent="B", blocked_by=["b1"]))

        def without_its_cards_at_c1(card_id: str, **given: Any) -> Any:
            if card_id == w.ids["c1"] and not refused_once:
                refused_once.append(card_id)
                on_the_board("ALTER TABLE cards RENAME TO cards_away")
            return real(card_id, **given)

        monkeypatch.setattr(board, "show", without_its_cards_at_c1)

    async def pause(_seconds: float) -> None:
        on_the_board("ALTER TABLE cards_away RENAME TO cards")

    playing(w, calls={("b1", "implement"): set_back_and_added})

    report = run_milestone(w, replans=w.replans(pause))

    repaired = [f"re-applied the mark 'done' on {w.ids[title]}: the board said 'in_progress'" for title in ("a1", "c1")]
    assert (report["done"], refused_once) == (True, [w.ids["c1"]])
    assert ["no such table: cards" in notice["text"] for notice in noticed(w, "board_change_refused")] == [True]
    assert [text for text in report["warnings"] if text.startswith("re-applied")] == repaired


def test_after_an_escalation_no_card_of_a_story_canceled_since_is_built(monkeypatch):
    w = a_board(a_story("A", "a1"), a_story("B", "b1", "b2"))
    escalated = threading.Event()

    def canceled_after_the_escalation() -> None:
        assert escalated.wait(HANG_GUARD)
        marked(w, "B", "canceled")

    playing(w, {"review": [BLOCKED, Passes()]}, {("b1", "implement"): canceled_after_the_escalation})
    settle = PlanWatchService.settle

    def settling(watch: PlanWatchService) -> None:
        settle(watch)
        escalated.set()

    monkeypatch.setattr(PlanWatchService, "settle", settling)

    report = run_milestone(w, max_concurrent=2)

    assert (report["escalated"], sorted(launched(w)), w.statuses()["b1"]) == (True, ["a1", "b1"], "done")


def test_a_run_killed_right_after_a_replan_recorded_its_plan_resumes_and_builds_the_added_card():
    w = a_board(a_story("A", "a1"), a_story("B", "b1", done=["B", "b1"]))
    finished(w, "b1")

    def killed() -> None:
        raise Killed()

    def added_under_b() -> None:
        joined(w, CardSeed("b2", parent="B", blocked_by=["b1"]))
        agent = w.fakes.launcher.agent
        assert isinstance(agent, CallingAgent)
        agent.calls[(w.ids["b2"], "explore")] = killed

    playing(w, calls={("a1", "implement"): added_under_b})

    with pytest.raises(Killed):
        run_milestone(w)

    replanned = [([w.ids["b2"]], [])]
    assert (run_rows(w), stored(w).status, lease_rows(w)) == (["started"], "started", [])
    assert [(notice["added"], notice["removed"]) for notice in noticed(w, "board_replan")] == replanned
    assert launched(w) == ["a1"]
    assert (w.statuses()["B"], w.statuses()["b2"]) == ("in_progress", "todo")

    agent = w.fakes.launcher.agent
    assert isinstance(agent, CallingAgent)
    agent.calls.pop((w.ids["b2"], "explore"))
    report = resume_milestone(w)

    titles = ("a1", "b2")
    assert (report["done"], report["resumed"], run_rows(w)) == (True, True, ["started", "started", "done"])
    assert report["completed"] == [w.ids["b2"]]
    assert launched(w) == list(titles)
    assert [phases(w).count((title, phase)) for title in titles for phase in TASK_PHASES] == (
        [1] * (len(titles) * len(TASK_PHASES))
    )
    assert driven(w) == [("a1", "main"), ("b2", branch(w, "b1"))]
    assert (w.statuses()["b2"], w.statuses()["B"]) == ("done", "done")
    assert lease_rows(w) == []
    assert [(notice["added"], notice["removed"]) for notice in noticed(w, "board_replan")] == replanned
    assert git(REPO, "merge-base", "--is-ancestor", branch(w, "b2"), INTEGRATED_BRANCH) == ""
    assert report["integrated"]["merged"] == [w.ids["A"], w.ids["B"]]


def test_a_resume_after_a_refused_board_that_nobody_fixed_refuses_with_the_same_text():
    w = a_board(a_story("A", "a1", "a2"))
    waited: list[float] = []

    async def pause(seconds: float) -> None:
        waited.append(seconds)

    put_before_a1_while_it_is_built(w)

    first = run_milestone(w, replans=w.replans(pause))

    refusal = built_work_refusal(w)
    assert (first["escalated"], first["phase"], first["detail"]) == (True, "replan", refusal)
    assert run_rows(w) == ["started", "escalated"]
    assert waited == [60.0] * (BOARD_WAIT_POLLS - 1)

    with pytest.raises(CardShapeError) as refused_again:
        resume_milestone(w, replans=w.replans(pause))

    assert f"CardShapeError: {refused_again.value}" == first["detail"]
    assert waited == [60.0] * (BOARD_WAIT_POLLS - 1)
    assert (run_rows(w), stored(w).status, lease_rows(w)) == (["started", "escalated"], "escalated", [])
    assert [notice["text"] for notice in noticed(w, "board_change_refused")] == [refusal]
    assert launched(w) == ["a1"]


def test_swapped_built_cards_end_the_run_escalated_and_lose_nothing():
    w = a_then_b()
    waited: list[float] = []

    def swapped_and_added() -> None:
        rechained(w, "a2")
        rechained(w, "a1", "a2")
        joined(w, CardSeed("b2", parent="B", blocked_by=["b1"]))

    async def pause(seconds: float) -> None:
        waited.append(seconds)

    playing(w, calls={("b1", "implement"): swapped_and_added})

    first = run_milestone(w, replans=w.replans(pause))

    refusal = (
        f"CardShapeError: built work: card {w.ids['a1']} was built on main and the board now puts it after card "
        f"{w.ids['a2']}; put the cards before it back as they were"
    )
    assert (first["escalated"], first["phase"], first["detail"]) == (True, "replan", refusal)
    assert (run_rows(w), lease_rows(w)) == (["started", "escalated"], [])
    assert waited == [60.0] * (BOARD_WAIT_POLLS - 1)
    assert [notice["text"] for notice in noticed(w, "board_change_refused")] == [refusal]
    assert noticed(w, "board_replan") == []
    assert launched(w) == ["a1", "a2", "b1"]

    rechained(w, "a1")
    rechained(w, "a2", "a1")
    report = resume_milestone(w)

    titles = ("a1", "a2", "b1", "b2")
    assert (report["done"], report["resumed"], run_rows(w)) == (True, True, ["started", "escalated", "started", "done"])
    assert report["completed"] == [w.ids["b2"]]
    assert launched(w) == list(titles)
    assert [phases(w).count((title, phase)) for title in titles for phase in TASK_PHASES] == (
        [1] * (len(titles) * len(TASK_PHASES))
    )
    assert driven(w) == [("a1", "main"), ("a2", branch(w, "a1")), ("b1", branch(w, "a2")), ("b2", branch(w, "b1"))]
    assert [git(REPO, "merge-base", "--is-ancestor", branch(w, title), INTEGRATED_BRANCH) for title in ("a1", "a2")] == ["", ""]
    assert report["integrated"]["merged"] == [w.ids["A"], w.ids["B"]]
    assert lease_rows(w) == []
    assert waited == [60.0] * (BOARD_WAIT_POLLS - 1)
    assert [notice["text"] for notice in noticed(w, "board_change_refused")] == [refusal]


def test_a_resumed_run_plans_again_and_still_reports_resumed():
    w = a_board(a_story("A", "a1", "a2"))
    seed = Run(id=run_id(w), workflow="milestone", repo_dir=REPO, base_branch="main", branch_prefix=PREFIX, status="escalated")
    records = w.app.ports.runs.records
    with records.hold(seed.id, ()):
        records.record_run(seed)
    playing(w, calls={("a1", "implement"): lambda: joined(w, CardSeed("a3", parent="A", blocked_by=["a2"]))})

    report = resume_milestone(w)

    titles = ("a1", "a2", "a3")
    assert (report["done"], report["resumed"], report["run_id"]) == (True, True, run_id(w))
    assert run_rows(w) == ["escalated", "started", "done"]
    assert [(notice["added"], notice["removed"]) for notice in noticed(w, "board_replan")] == [([w.ids["a3"]], [])]
    assert noticed(w, "board_change_refused") == []
    assert report["completed"] == [w.ids[title] for title in titles]
    assert launched(w) == list(titles)
    assert [phases(w).count((title, phase)) for title in titles for phase in TASK_PHASES] == (
        [1] * (len(titles) * len(TASK_PHASES))
    )
    assert driven(w) == [("a1", "main"), ("a2", branch(w, "a1")), ("a3", branch(w, "a2"))]
    assert (stored(w).status, stored(w).milestone_id, lease_rows(w)) == ("done", w.ids["M"], [])
    assert git(REPO, "merge-base", "--is-ancestor", branch(w, "a3"), INTEGRATED_BRANCH) == ""
    assert report["integrated"]["merged"] == [w.ids["A"]]


def test_a_resume_that_repaired_a_mark_does_not_plan_again_for_it():
    w = a_board(a_story("A", "a1", "a2"))
    on_the_board(refusing(w, "a1"))

    paused_during(w, "a2", "implement")

    assert (run_rows(w), lease_rows(w)) == (["started", "stopped"], [])
    assert w.statuses()["a1"] == "in_progress"
    assert noticed(w, "mark_repaired") == []

    on_the_board("DROP TRIGGER refuse_the_mark")
    report = resume_milestone(w)

    repaired = f"re-applied the mark 'done' on {w.ids['a1']}: the board said 'in_progress'"
    titles = ("a1", "a2")
    assert (report["done"], report["resumed"], run_rows(w)) == (True, True, ["started", "stopped", "started", "done"])
    assert [notice["text"] for notice in noticed(w, "mark_repaired")] == [repaired]
    assert report["warnings"] == [repaired]
    assert noticed(w, "board_replan") == []
    assert noticed(w, "board_change_refused") == []
    assert report["completed"] == [w.ids["a2"]]
    assert launched(w) == list(titles)
    assert [phases(w).count((title, phase)) for title in titles for phase in TASK_PHASES] == (
        [1] * (len(titles) * len(TASK_PHASES))
    )
    assert (w.statuses()["a1"], w.statuses()["a2"], w.statuses()["A"]) == ("done", "done", "done")
    assert lease_rows(w) == []
    assert report["integrated"]["merged"] == [w.ids["A"]]


def left_out_warnings(report: dict[str, Any]) -> list[str]:
    """The warnings of `report` that tell of work left out or of a card out of its story's stack, in the order of the
    report."""
    return [text for text in report["warnings"] if text.startswith("the work of card ") or " is out of its story's stack: " in text]


def held_by_the_integration(branches: Sequence[str]) -> list[bool]:
    """For each of `branches`, in order, whether `INTEGRATED_BRANCH` holds it, as `git branch --merged` lists it."""
    held = git(REPO, "branch", "--merged", INTEGRATED_BRANCH, "--format=%(refname:short)").split()
    return [name in held for name in branches]


def left_out_text(w: Wired, title: str, reason: str) -> str:
    """The warning that the work of the card `title` is left out for `reason` and that `INTEGRATED_BRANCH` does not hold
    the card's branch."""
    return (
        f"the work of card {w.ids[title]} is left out: {reason}, and {INTEGRATED_BRANCH} does not hold its branch "
        f"{branch(w, title)}"
    )


def test_a_story_canceled_while_its_card_is_built_is_not_merged_and_its_work_is_named_as_left_out():
    w = a_board(a_story("A", "a1", "a2"), a_story("B", "b1"))
    playing(w, calls={("a1", "implement"): lambda: marked(w, "A", "canceled")})

    report = run_milestone(w)

    assert (report["done"], run_rows(w)) == (True, ["started", "done"])
    assert phases(w).count(("a1", "implement")) == 1
    assert (w.statuses()["a1"], w.statuses()["A"]) == ("done", "canceled")
    assert "a2" not in launched(w)
    assert sorted(launched(w)) == ["a1", "b1"]
    assert len(noticed(w, "board_replan")) == 1
    assert report["integrated"]["merged"] == [w.ids["B"]]
    assert held_by_the_integration([branch(w, "b1"), branch(w, "a1")]) == [True, False]
    assert left_out_warnings(report) == [left_out_text(w, "a1", f"its story {w.ids['A']} is canceled")]


def test_a_story_canceled_after_its_cards_were_built_is_left_out_with_a_warning():
    w = a_board(a_story("A", "a1", "a2"), a_story("B", "b1"))
    built = threading.Event()

    def canceled_once_built() -> None:
        assert built.wait(HANG_GUARD)
        marked(w, "A", "canceled")

    playing(w, calls={("b1", "implement"): canceled_once_built})
    w.fakes.clock = DoneClock(w, "A", built.set)

    report = run_milestone(w, max_concurrent=2)

    reason = f"its story {w.ids['A']} is canceled"
    assert (report["done"], run_rows(w)) == (True, ["started", "done"])
    assert [phases(w).count((title, "implement")) for title in ("a1", "a2", "b1")] == [1, 1, 1]
    assert ("a2", branch(w, "a1")) in driven(w)
    assert len(noticed(w, "board_replan")) == 1
    assert w.statuses()["A"] == "canceled"
    assert report["integrated"]["merged"] == [w.ids["B"]]
    assert held_by_the_integration([branch(w, "b1"), branch(w, "a1"), branch(w, "a2")]) == [True, False, False]
    assert left_out_warnings(report) == [left_out_text(w, "a1", reason), left_out_text(w, "a2", reason)]


def test_a_card_canceled_in_hand_as_the_last_of_its_story_is_integrated_and_not_named():
    w = a_board(a_story("A", "a1", "a2"), a_story("B", "b1"))
    playing(w, calls={("a2", "implement"): lambda: marked(w, "a2", "canceled")})

    report = run_milestone(w)

    expected = compose_canceled_while_running(
        run_id=report["run_id"], card_id=w.ids["a2"], status="canceled", branch=branch(w, "a2"),
    )
    assert (report["done"], run_rows(w)) == (True, ["started", "done"])
    assert phases(w).count(("a2", "implement")) == 1
    assert w.statuses()["a2"] == "canceled"
    assert comments_on(
        w, "a2", "unlit: this card is canceled, but it was already being built, so it was finished",
    ) == [expected.body]
    assert sorted(report["integrated"]["merged"]) == sorted([w.ids["A"], w.ids["B"]])
    assert held_by_the_integration([branch(w, "a2"), branch(w, "b1")]) == [True, True]
    assert left_out_warnings(report) == []


def test_a_built_card_deleted_while_the_milestone_runs_is_named_as_left_out(monkeypatch):
    w = a_board(a_story("A", "a1", "a2", "a3"), a_story("B", "b1"))
    board = w.app.ports.runs.board
    held = Held(lambda card, *_: card == w.ids["a2"])
    monkeypatch.setattr(board, "comment_add", held.before(board.comment_add))

    def deleted_once_built() -> None:
        assert held.entered.wait(HANG_GUARD)
        marked(w, "a3", "canceled")
        deleted(w, "a2")
        held.go.set()

    playing(w, calls={("b1", "implement"): deleted_once_built})

    report = run_milestone(w, max_concurrent=2)

    assert held.released == [True]
    assert (report["done"], run_rows(w)) == (True, ["started", "done"])
    assert [phases(w).count((title, "implement")) for title in ("a1", "a2", "b1")] == [1, 1, 1]
    assert sorted(launched(w)) == ["a1", "a2", "b1"]
    assert len(noticed(w, "board_replan")) == 1
    assert sorted(report["integrated"]["merged"]) == sorted([w.ids["A"], w.ids["B"]])
    assert held_by_the_integration([branch(w, title) for title in ("a1", "b1", "a2")]) == [True, True, False]
    assert left_out_warnings(report) == [left_out_text(w, "a2", "it is no longer on the milestone")]


def edited_once_a2_is_built(w: Wired, monkeypatch: pytest.MonkeyPatch, edit: Callable[[], None]) -> Held:
    """While lane `A` is held between the end of `a2` and its next pick, the building of `b1` makes `edit` of the board."""
    board = w.app.ports.runs.board
    held = Held(lambda card, *_: card == w.ids["a2"])
    monkeypatch.setattr(board, "comment_add", held.before(board.comment_add))

    def edited() -> None:
        assert held.entered.wait(HANG_GUARD)
        edit()
        held.go.set()

    playing(w, calls={("b1", "implement"): edited})
    return held


def test_a_built_card_deleted_while_the_next_one_is_blocked_by_the_one_before_is_left_out(monkeypatch):
    w = a_board(a_story("A", "a1", "a2", "a3"), a_story("B", "b1"))

    def dropped() -> None:
        rechained(w, "a3", "a1")
        deleted(w, "a2")

    held = edited_once_a2_is_built(w, monkeypatch, dropped)

    report = run_milestone(w, max_concurrent=2)

    assert (held.released, report["done"], run_rows(w)) == ([True], True, ["started", "done"])
    assert [phases(w).count((title, "implement")) for title in ("a1", "a2", "a3", "b1")] == [1, 1, 1, 1]
    assert ("a3", branch(w, "a1")) in driven(w)
    assert len(noticed(w, "board_replan")) == 1
    assert held_by_the_integration([branch(w, title) for title in ("a1", "a3", "b1", "a2")]) == [True, True, True, False]
    assert left_out_warnings(report) == [left_out_text(w, "a2", "it is no longer on the milestone")]


def test_the_last_built_card_of_a_story_is_left_out_when_it_is_deleted_after_the_story_ended():
    w = a_board(a_story("A", "a1", "a2"), a_story("B", "b1"))
    playing(w, calls={("b1", "implement"): lambda: deleted(w, "a2")})

    report = run_milestone(w)

    assert (report["done"], len(noticed(w, "board_replan"))) == (True, 1)
    assert held_by_the_integration([branch(w, title) for title in ("a1", "b1", "a2")]) == [True, True, False]
    assert left_out_warnings(report) == [left_out_text(w, "a2", "it is no longer on the milestone")]


def test_a_built_card_deleted_under_a_built_one_keeps_its_work():
    w = a_then_b()
    playing(w, calls={("b1", "implement"): lambda: deleted(w, "a1")})

    report = run_milestone(w)

    assert (report["done"], len(noticed(w, "board_replan"))) == (True, 1)
    assert [phases(w).count((title, "implement")) for title in ("a1", "a2", "b1")] == [1, 1, 1]
    assert held_by_the_integration([branch(w, title) for title in ("a1", "a2", "b1")]) == [True, True, True]
    assert left_out_warnings(report) == []


def test_a_built_card_moved_to_another_milestone_is_waited_for_by_name_until_it_is_back():
    w = a_board(a_story("A", "a1", "a2"), a_story("B", "b1"))
    joined(w, CardSeed("N"), CardSeed("NS", parent="N"))
    waited: list[float] = []

    async def pause(seconds: float) -> None:
        waited.append(seconds)
        moved(w, "a2", "A")

    playing(w, calls={("b1", "implement"): lambda: moved(w, "a2", "NS")})

    report = run_milestone(w, replans=w.replans(pause))

    refusal = (
        f"CardShapeError: built work: card {w.ids['a2']}, which this run built under story {w.ids['A']}, is now under "
        "another milestone; move it back, or cancel it to leave its work out"
    )
    assert (report["done"], waited) == (True, [60.0])
    assert [notice["text"] for notice in noticed(w, "board_change_refused")] == [refusal]
    assert held_by_the_integration([branch(w, title) for title in ("a1", "a2", "b1")]) == [True, True, True]


KNOWN = "on the board since the run started: "


def test_an_edit_elsewhere_does_not_refuse_a_finished_story_whose_link_is_broken_from_the_start():
    w = a_board(a_story("A", "a1", "a2", done=["A", "a1", "a2"]), a_story("B", "b1"))
    finished(w, "a1", "a2")
    playing(w, calls={("b1", "implement"): lambda: joined(w, CardSeed("b2", parent="B", blocked_by=["b1"]))})

    report = run_milestone(w)

    unlinked = (
        f"branch {branch(w, 'a2')} of done card {w.ids['a2']}, which this run did not build, does not hold "
        f"{branch(w, 'a1')}, the branch of the card before it; merge {branch(w, 'a1')} into {branch(w, 'a2')}, "
        f"or cancel card {w.ids['a2']}"
    )
    assert (report["done"], run_rows(w)) == (True, ["started", "done"])
    assert (launched(w), phases(w).count(("b2", "implement"))) == (["b1", "b2"], 1)
    assert driven(w) == [("b1", "main"), ("b2", branch(w, "b1"))]
    assert [(notice["added"], notice["removed"]) for notice in noticed(w, "board_replan")] == [([w.ids["b2"]], [])]
    assert noticed(w, "board_change_refused") == []
    [told] = noticed(w, "board_fault_known")
    assert told["text"] == KNOWN + unlinked
    assert report["warnings"].count(told["text"]) == 1
    assert (w.statuses()["A"], w.statuses()["a2"]) == ("done", "done")
    assert w.ids["B"] in report["integrated"]["merged"]
    assert held_by_the_integration([branch(w, "b2")]) == [True]


def test_an_edit_elsewhere_does_not_open_a_done_story_that_held_an_open_card_from_the_start():
    w = a_board(a_story("A", "a1", "a2", done=["A", "a1"]), a_story("B", "b1"))
    finished(w, "a1", "a2")
    playing(w, calls={("b1", "implement"): lambda: joined(w, CardSeed("b2", parent="B", blocked_by=["b1"]))})

    report = run_milestone(w)

    assert (report["done"], run_rows(w)) == (True, ["started", "done"])
    assert (launched(w), [title for title, _ in phases(w) if title == "a2"]) == (["b1", "b2"], [])
    assert (w.statuses()["A"], w.statuses()["a2"]) == ("done", "todo")
    assert [(notice["added"], notice["removed"]) for notice in noticed(w, "board_replan")] == [([w.ids["b2"]], [])]
    assert noticed(w, "board_change_refused") == []
    assert phases(w).count(("b2", "implement")) == 1
    assert held_by_the_integration([branch(w, "b2")]) == [True]


def test_a_card_added_to_that_story_opens_it_again_and_both_cards_are_built():
    w = a_board(a_story("A", "a1", "a2", done=["A", "a1"]), a_story("B", "b1"))
    finished(w, "a1")
    playing(w, calls={("b1", "implement"): lambda: joined(w, CardSeed("a3", parent="A", blocked_by=["a2"]))})

    report = run_milestone(w)

    assert (report["done"], run_rows(w)) == (True, ["started", "done"])
    assert launched(w) == ["b1", "a2", "a3"]
    assert [phases(w).count((title, "implement")) for title in ("a2", "a3")] == [1, 1]
    assert driven(w) == [("b1", "main"), ("a2", branch(w, "a1")), ("a3", branch(w, "a2"))]
    assert [(notice["added"], notice["removed"]) for notice in noticed(w, "board_replan")] == [([w.ids["a3"]], [])]
    assert (noticed(w, "board_change_refused"), noticed(w, "board_fault_known")) == ([], [])
    assert (w.statuses()["a2"], w.statuses()["a3"], w.statuses()["A"]) == ("done", "done", "done")
    assert sorted(report["integrated"]["merged"]) == sorted([w.ids["A"], w.ids["B"]])
    assert held_by_the_integration([branch(w, "a3"), branch(w, "b1")]) == [True, True]


def test_a_story_the_run_closed_whose_canceled_card_is_set_back_is_opened_and_the_card_built(monkeypatch):
    w = a_board(a_story("A", "a1", "a2"), a_story("B", "b1", "b2"))
    board = w.app.ports.runs.board
    held = Held(lambda card, *_: card == w.ids["a1"])
    monkeypatch.setattr(board, "comment_add", held.before(board.comment_add))
    seen: list[str] = []

    def canceled_once_a1_is_built() -> None:
        assert held.entered.wait(HANG_GUARD)
        marked(w, "a2", "canceled")
        held.go.set()

    def set_back() -> None:
        seen.append(w.statuses()["A"])
        marked(w, "a2", "todo")

    playing(w, calls={("b1", "implement"): canceled_once_a1_is_built, ("b2", "implement"): set_back})

    report = run_milestone(w, max_concurrent=2)

    assert (held.released, seen) == ([True], ["done"])
    assert (report["done"], run_rows(w)) == (True, ["started", "done"])
    assert (phases(w).count(("a2", "implement")), launched(w)[-1]) == (1, "a2")
    assert (w.statuses()["a2"], w.statuses()["A"]) == ("done", "done")
    assert ("a2", branch(w, "a1")) in driven(w)
    assert [phases(w).count((title, "implement")) for title in ("a1", "b1", "b2")] == [1, 1, 1]
    assert (noticed(w, "board_change_refused"), noticed(w, "board_fault_known")) == ([], [])
    assert sorted(report["integrated"]["merged"]) == sorted([w.ids["A"], w.ids["B"]])
    assert held_by_the_integration([branch(w, "a2"), branch(w, "b2")]) == [True, True]
