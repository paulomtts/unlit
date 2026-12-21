import asyncio
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest

from tests.fakes.edges import DATA, NOW, REPO, fresh_sandbox
from tests.modules.runs.application.wired import (
    SPREAD_UUIDS,
    CardSeed,
    Wired,
    blocked_into_a_cycle,
    events,
    git,
    wired,
)
from unlit.modules.runs.application.logic.claim_keys import card_claim
from unlit.modules.runs.application.logic.integration_order import integration_branch
from unlit.modules.runs.application.logic.report_text import ok_report
from unlit.modules.runs.application.logic.run_id import mint_run_id
from unlit.modules.runs.application.logic.stack_geometry import subtask_branch
from unlit.modules.runs.application.logic.worktree_path import worktree_for
from unlit.modules.runs.domain.census import SubtaskPlan
from unlit.modules.runs.domain.errors import (
    CardShapeError,
    CensusOrderError,
    ClaimedError,
    ClaimHeldError,
    DetachRefusedError,
    LeaseHeldError,
    MilestoneNotFoundError,
    ParentlessCardError,
    StoryBlockedError,
    StoryNotFoundError,
)
from unlit.modules.runs.domain.models import CheckConfig, Run

PREFIX = "m3"
M = "M"
A, A1, A2 = "Story 1", "Story 1 subtask 1", "Story 1 subtask 2"
B, B1 = "Story 2", "Story 2 subtask 1"
C, D = "Story 3", "Story 4"
PID = 4242
"""The pid `FakeDetacher` gives a child."""
OTHER_RUN = "20260930T075900Z-0000beef"
REFUSED = PermissionError(13, "Permission denied")
CHECK = CheckConfig(commands=["uv run pytest -q"], max_fixes=3, protected=["tests/x.py"])
EDITS = {"name": "task", "remove": ["validate_plan"]}
EVERY_ARGUMENT: dict[str, Any] = {
    "commands": ["uv run pytest"],
    "allow_no_verification": True,
    "launcher": "bwrap",
    "isolation_warning": "isolation unavailable: bwrap not found; running direct",
    "harness_timeout": 600.0,
    "harness_timeouts": {"review": 900.0},
    "max_limit_wait_hours": 6.0,
    "checks": CHECK,
    "task_edits": EDITS,
}
RUNS = DATA / "unlit" / "runs"


def milestone_cards(*extra: CardSeed) -> list[CardSeed]:
    """`M` with `Story 1` (two chained subtasks) and `Story 2` (one subtask), then `extra`."""
    return [
        CardSeed(M),
        CardSeed(A, parent=M),
        CardSeed(A1, parent=A),
        CardSeed(A2, parent=A, blocked_by=[A1]),
        CardSeed(B, parent=M),
        CardSeed(B1, parent=B),
        *extra,
    ]


def a_board(*extra: CardSeed) -> Wired:
    """The program over `REPO` with `milestone_cards(*extra)` on its board, each card with its own short id, `PID`
    alive, the worktrees of the subtasks and of the integration held; `REPO` is located."""
    w = wired(cards=milestone_cards(*extra), uuids=SPREAD_UUIDS, alive={PID: True})
    w.fakes.commands.directories.update(
        str(worktree_for(REPO, branch)) for branch in (*(branch_of(w, title) for title in (A1, A2, B1)),
                                                       integration_branch(PREFIX))
    )
    w.app.ports.runs.records.locate(REPO)
    return w


def a_claimed_card() -> Wired:
    w = a_board()
    records = w.app.ports.runs.records
    with records.hold(OTHER_RUN, (card_claim(w.ids[A1]),)) as token:
        records.hand_off(token)
    return w


def a_blocked_story() -> Wired:
    return a_board(CardSeed(C, parent=M, blocked_by=[A]), CardSeed(f"{C} subtask 1", parent=C))


def a_sibling_cycle() -> Wired:
    w = a_board(
        CardSeed(C, parent=M), CardSeed(f"{C} subtask 1", parent=C),
        CardSeed(D, parent=M, blocked_by=[C]), CardSeed(f"{D} subtask 1", parent=D),
    )
    blocked_into_a_cycle(w, C, D)
    return w


def branch_of(w: Wired, title: str) -> str:
    return subtask_branch(PREFIX, SubtaskPlan(w.ids[title], title, "todo"))


def run_id(w: Wired, title: str) -> str:
    return mint_run_id(w.ids[title], NOW)


def log_of(run: str) -> Path:
    return RUNS / run / "run.log"


def report_of(run: str) -> Path:
    return RUNS / run / "report.json"


def handed(run: str) -> dict[str, Any]:
    return {"run_id": run, "pid": PID, "log": str(log_of(run)), "detached": True}


def stored(w: Wired, title: str) -> Run:
    run = w.run(run_id(w, title))
    assert run is not None
    return run


def holder(w: Wired, title: str) -> int | None:
    lease = w.app.ports.runs.records.live_lease(run_id(w, title))
    return lease.pid if lease else None


def released(w: Wired, title: str, claimed: str) -> bool:
    """Whether the lease of `title`'s run and the claim on `claimed` are free: a new hold of both is taken."""
    try:
        with w.app.ports.runs.records.hold(run_id(w, title), (card_claim(w.ids[claimed]),)):
            return True
    except (LeaseHeldError, ClaimHeldError):
        return False


def the_child(w: Wired) -> None:
    ((body, _log),) = w.fakes.detacher.spawns
    body()


def card_given(w: Wired, **overrides: Any) -> dict[str, Any]:
    return {"root": REPO, "branch_prefix": PREFIX, "base_branch": "main", "commands": ["true"], **overrides}


def detach_card(w: Wired, title: str = A1, **overrides: Any) -> dict[str, Any]:
    return w.detach_runs().card(w.ids.get(title, title), **card_given(w, **overrides))


def run_card(w: Wired, title: str = A1, **overrides: Any) -> dict[str, Any]:
    return w.card_runs().run(w.ids[title], **card_given(w, **overrides))


def detach_story(w: Wired, story: str = A, **overrides: Any) -> dict[str, Any]:
    given: dict[str, Any] = {"root": REPO, "base_branch": "main", "branch_prefix": PREFIX, "commands": ["true"]}
    given.update(overrides)
    return w.detach_runs().story(w.ids.get(story, story), **given)


def run_story(w: Wired, story: str = A) -> dict[str, Any]:
    return asyncio.run(
        w.story_runs().run(w.ids[story], root=REPO, base_branch="main", branch_prefix=PREFIX, commands=["true"]),
    )


def milestone_given(**overrides: Any) -> dict[str, Any]:
    given: dict[str, Any] = {"root": REPO, "base_branch": "main", "branch_prefix": PREFIX, "commands": ["true"]}
    given.update(overrides)
    return given


def detach_milestone(w: Wired, milestone: str | None = M, **overrides: Any) -> dict[str, Any]:
    return w.detach_runs().milestone(w.ids.get(milestone, milestone), **milestone_given(**overrides))


def run_milestone(w: Wired) -> dict[str, Any]:
    return w.milestone_runs().run(w.ids[M], **milestone_given())


def launched(w: Wired) -> list[Path]:
    return list(dict.fromkeys(launch.cwd for launch in w.agent.launches))


def worktrees(w: Wired, *titles: str) -> list[Path]:
    return [worktree_for(REPO, branch_of(w, title)) for title in titles]


def test_a_detached_card_run_records_holds_opens_hands_off_and_detaches_driving_nothing():
    w = a_board()
    before = w.statuses()

    payload = detach_card(w)

    run = stored(w, A1)
    assert (
        list(payload.items()), run.status, [story.card_id for story in run.stories],
        [[row.status for row in story.subtasks] for story in run.stories], log_of(run.id).read_text(encoding="utf-8"),
        [log for _body, log in w.fakes.detacher.spawns], w.fakes.detacher.signals, holder(w, A1),
        w.agent.launches, w.statuses(), w.posts()[A1],
    ) == (
        list(handed(run.id).items()), "started", [w.ids[A]], [["started"]], "", [log_of(run.id)], ["go"], PID,
        [], before, [],
    )


def test_the_detached_card_child_reports_the_foreground_payload_then_releases():
    answer = run_card(a_board())
    fresh_sandbox()
    w = a_board()
    detach_card(w)

    the_child(w)

    assert (
        report_of(run_id(w, A1)).read_text(encoding="utf-8"), launched(w), stored(w, A1).status, holder(w, A1),
        released(w, A1, A1),
    ) == (ok_report(answer) + "\n", worktrees(w, A1), "done", None, True)


@pytest.mark.parametrize("make, title, error", [
    pytest.param(a_board, M, ParentlessCardError, id="parentless"),
    pytest.param(a_claimed_card, A1, ClaimedError, id="claimed"),
    pytest.param(a_board, A, CardShapeError, id="a story"),
])
def test_a_card_preflight_refusal_opens_and_detaches_nothing(make, title, error):
    w = make()
    written = events(w)
    with pytest.raises(error) as expected:
        w.card_preflights().preflight(w.ids[title], **card_given(w))

    with pytest.raises(error) as caught:
        detach_card(w, title)

    assert (
        str(caught.value), w.run(run_id(w, title)), holder(w, title), log_of(run_id(w, title)).exists(),
        w.fakes.detacher.spawns, w.fakes.detacher.signals, events(w),
    ) == (str(expected.value), None, None, False, [], [], written)


def test_a_run_log_that_cannot_be_opened_releases_through_the_recorded_stage():
    w = a_board()
    log_of(run_id(w, A1)).mkdir(parents=True)

    with pytest.raises(DetachRefusedError) as caught:
        detach_card(w)

    assert (
        caught.value.kind, stored(w, A1).status, released(w, A1, A1), w.fakes.detacher.spawns,
        w.fakes.detacher.signals,
    ) == ("IsADirectoryError", "started", True, [], [])


def test_a_failed_detach_releases_the_claims_and_lease():
    w = a_board()
    w.fakes.detacher.refusal = REFUSED

    with pytest.raises(DetachRefusedError) as caught:
        detach_card(w)

    assert (
        (caught.value.kind, caught.value.message), [log for _body, log in w.fakes.detacher.spawns],
        w.fakes.detacher.signals, stored(w, A1).status, released(w, A1, A1),
    ) == (
        ("PermissionError", "[Errno 13] Permission denied"), [log_of(run_id(w, A1))], [], "started", True,
    )


def test_every_run_argument_reaches_the_card_preflight():
    w = a_board()
    pre = w.card_preflights().preflight(w.ids[A1], **card_given(w, **EVERY_ARGUMENT))

    detach_card(w, **EVERY_ARGUMENT)

    recorded = stored(w, A1)
    assert (
        recorded.model_copy(update={"stories": []}), [story.card_id for story in recorded.stories],
        recorded.config.launcher, recorded.config.verify, recorded.config.harness_timeouts,
        recorded.config.max_limit_wait_hours, recorded.config.check, recorded.config.task_edits,
    ) == (pre.run_record, [pre.story.card_id], "bwrap", ["uv run pytest"], {"review": 900.0}, 6.0, CHECK, EDITS)


def detached(kind: str, **overrides: Any) -> Callable[[Wired], str]:
    """Detach a run of `kind` (`card` of `Story 1 subtask 1`, `story` of `Story 1`, `milestone` of `M`) with
    `overrides`, answering the title its run is minted from."""

    def detach(w: Wired) -> str:
        if kind == "card":
            detach_card(w, **overrides)
            return A1
        if kind == "story":
            detach_story(w, **overrides)
            return A
        detach_milestone(w, **overrides)
        return M

    return detach


@pytest.mark.parametrize("detach", [
    pytest.param(detached("card", max_limit_wait_hours=6.0), id="card"),
    pytest.param(detached("story", max_limit_wait_hours=6.0), id="story"),
    pytest.param(detached("milestone", max_limit_wait_hours=6.0), id="milestone"),
])
def test_a_detached_run_records_its_limit_wait_in_the_parent(detach):
    w = a_board()

    title = detach(w)

    assert stored(w, title).config.max_limit_wait_hours == 6.0


@pytest.mark.parametrize("detach", [
    pytest.param(detached("card", checks=CHECK), id="card"),
    pytest.param(detached("story", checks=CHECK), id="story"),
    pytest.param(detached("milestone", checks=CHECK), id="milestone"),
])
def test_a_detached_run_records_its_checker_in_the_parent(detach):
    w = a_board()

    title = detach(w)

    assert stored(w, title).config.check == CHECK


@pytest.mark.parametrize("detach", [
    pytest.param(detached("card", task_edits=EDITS), id="card"),
    pytest.param(detached("story", task_edits=EDITS), id="story"),
    pytest.param(detached("milestone", task_edits=EDITS), id="milestone"),
])
def test_a_detached_run_records_its_task_edits_in_the_parent(detach):
    w = a_board()

    title = detach(w)

    assert stored(w, title).config.task_edits == EDITS


@pytest.mark.parametrize("detach", [
    pytest.param(detached("card"), id="card"),
    pytest.param(detached("story"), id="story"),
    pytest.param(detached("milestone"), id="milestone"),
])
def test_a_detached_run_without_task_edits_records_no_task_edits_key(detach):
    w = a_board()

    title = detach(w)

    config = stored(w, title).config
    assert (config.task_edits, "task_edits" in config.model_dump(mode="json")) == (None, False)


def test_a_detached_story_run_records_the_plan_and_drives_nothing_here():
    w = a_board()
    before = w.statuses()

    payload = detach_story(w)

    run = stored(w, A)
    assert (
        list(payload.items()), run.status, run.milestone_id, run.config.story_id,
        [story.card_id for story in run.stories], [row.card_id for row in run.stories[0].subtasks],
        [log for _body, log in w.fakes.detacher.spawns], w.fakes.detacher.signals, holder(w, A), released(w, B, A1),
        w.agent.launches, w.statuses(),
    ) == (
        list(handed(run.id).items()), "started", w.ids[M], w.ids[A], [w.ids[A]], [w.ids[A1], w.ids[A2]],
        [log_of(run.id)], ["go"], PID, False, [], before,
    )


def test_the_detached_story_child_drives_only_the_story_and_reports_no_integrate():
    report = run_story(a_board())
    fresh_sandbox()
    w = a_board()
    detach_story(w)

    the_child(w)

    assert (
        launched(w), report_of(run_id(w, A)).read_text(encoding="utf-8"), stored(w, A).status, holder(w, A),
        git(REPO, "branch", "--list", integration_branch(PREFIX)), "integrated" in report,
    ) == (worktrees(w, A1, A2), ok_report(report) + "\n", "done", None, "", False)


@pytest.mark.parametrize("make, story, error", [
    pytest.param(a_blocked_story, C, StoryBlockedError, id="blocked"),
    pytest.param(a_board, "no such story", StoryNotFoundError, id="unknown"),
])
def test_a_refused_detached_story_run_forks_nothing(make, story, error):
    w = make()
    written = events(w)

    with pytest.raises(error):
        detach_story(w, story)

    assert (
        RUNS.exists(), w.fakes.detacher.spawns, w.fakes.detacher.signals, events(w),
        sorted({len(bodies) for bodies in w.posts().values()}),
    ) == (False, [], [], written, [0])


def test_a_detached_milestone_run_records_and_leases_the_plan_and_drives_nothing_here():
    w = a_board()
    before = w.statuses()

    async def inside() -> dict[str, Any]:
        return detach_milestone(w)

    payload = asyncio.run(inside())

    run = stored(w, M)
    assert (
        list(payload.items()), run.status, [story.card_id for story in run.stories],
        [log for _body, log in w.fakes.detacher.spawns], w.fakes.detacher.signals, holder(w, M), released(w, A, B1),
        w.agent.launches, w.statuses(),
    ) == (
        list(handed(run.id).items()), "started", [w.ids[A], w.ids[B]], [log_of(run.id)], ["go"], PID, False, [],
        before,
    )


def test_the_detached_milestone_child_drives_the_recorded_plan_and_reports_it():
    answer = run_milestone(a_board())
    fresh_sandbox()
    w = a_board()
    detach_milestone(w)

    the_child(w)

    assert (
        launched(w), report_of(run_id(w, M)).read_text(encoding="utf-8"), stored(w, M).status, holder(w, M),
        integration_branch(PREFIX) in git(REPO, "branch", "--list", integration_branch(PREFIX)), answer["done"],
    ) == (
        [*worktrees(w, A1, A2, B1), worktree_for(REPO, integration_branch(PREFIX))], ok_report(answer) + "\n", "done",
        None, True, True,
    )


@pytest.mark.parametrize("make, milestone, overrides, error", [
    pytest.param(a_board, "no such milestone", {}, MilestoneNotFoundError, id="unknown"),
    pytest.param(a_sibling_cycle, M, {}, CensusOrderError, id="sibling-cycle"),
    pytest.param(a_board, M, {"max_concurrent": 0}, ValueError, id="bound-zero"),
    pytest.param(a_board, M, {"branch_prefix": None}, ValueError, id="missing-prefix"),
])
def test_a_refused_detached_milestone_run_forks_nothing(make, milestone, overrides, error):
    w = make()
    written = events(w)
    with pytest.raises(error) as expected:
        w.milestone_runs().run(w.ids.get(milestone, milestone), **milestone_given(**overrides))

    with pytest.raises(error) as caught:
        detach_milestone(w, milestone, **overrides)

    assert (
        type(caught.value), str(caught.value), RUNS.exists(), w.fakes.detacher.spawns, w.fakes.detacher.signals,
        events(w),
    ) == (type(expected.value), str(expected.value), False, [], [], written)
