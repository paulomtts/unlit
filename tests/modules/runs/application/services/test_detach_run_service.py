import asyncio
from datetime import timedelta
from pathlib import Path
from typing import Any

import pytest

from tests.modules.runs.application.services.board_seeds import MILESTONE, PREFIX, seed_story
from tests.modules.runs.application.services.story_rig import (
    A1,
    A2,
    B1,
    MILESTONE_CLEAN,
    MILESTONE_RUN_ID,
    NOW,
    ROOT,
    RUN_ID,
    TOKEN,
    A,
    B,
    Rig,
    a_milestone_rig,
    a_rig,
    started_run,
)
from tests.modules.runs.builders import a_plan_id
from unlit.modules.runs.application.logic.report_text import ok_report
from unlit.modules.runs.application.logic.run_id import mint_run_id
from unlit.modules.runs.domain.claims import ClaimHolder
from unlit.modules.runs.domain.errors import (
    CardShapeError,
    CensusOrderError,
    ClaimedError,
    DetachRefusedError,
    MilestoneNotFoundError,
    ParentlessCardError,
    StoryBlockedError,
    StoryNotFoundError,
)
from unlit.modules.runs.domain.models import CheckConfig

C, D = a_plan_id(3), a_plan_id(4)
PID = 4242
CARD_RUN_ID = mint_run_id(A1, NOW)
OTHER_RUN = "20260930T075900Z-0000beef"
REFUSED = DetachRefusedError("PermissionError", "[Errno 13] Permission denied")
HELD = frozenset({"hold", "open_run_log", "detach", "go"})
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


def log_of(run_id: str) -> Path:
    return Path(f"/data/runs/{run_id}/run.log")


def report_of(run_id: str) -> Path:
    return Path(f"/data/runs/{run_id}/report.json")


def handed(run_id: str) -> dict[str, Any]:
    return {"run_id": run_id, "pid": PID, "log": str(log_of(run_id)), "detached": True}


def names(rig: Rig) -> list[str]:
    return [entry[0] for entry in rig.journal]


def detach_card(rig: Rig, card_id: str = A1, **overrides: Any) -> dict[str, Any]:
    return rig.detach_runs().card(card_id, root=ROOT, branch_prefix=PREFIX, base_branch="main", **overrides)


def run_card(rig: Rig, card_id: str = A1, **overrides: Any) -> dict[str, Any]:
    return rig.card_runs().run(card_id, root=ROOT, branch_prefix=PREFIX, base_branch="main", **overrides)


def detach_story(rig: Rig, story: str = A, **overrides: Any) -> dict[str, Any]:
    return rig.detach_runs().story(story, root=ROOT, base_branch="main", branch_prefix=PREFIX, **overrides)


def detach_milestone(rig: Rig, milestone: str | None = MILESTONE, **overrides: Any) -> dict[str, Any]:
    given: dict[str, Any] = {"root": ROOT, "base_branch": "main", "branch_prefix": PREFIX}
    given.update(overrides)
    return rig.detach_runs().milestone(milestone, **given)


def a_claimed_card() -> Rig:
    rig = a_rig()
    rig.records.claims = (
        ClaimHolder(key=f"card:{A1}", run_id=OTHER_RUN, pid=PID, host="box", heartbeat_at=NOW - timedelta(seconds=5)),
    )
    return rig


def a_blocked_story() -> Rig:
    rig = a_rig()
    seed_story(rig.board.board, MILESTONE, 3, subtasks=1, blocked_by=[A])
    return rig


def a_sibling_cycle() -> Rig:
    rig = a_milestone_rig()
    seed_story(rig.board.board, MILESTONE, 3, subtasks=1, blocked_by=[D])
    seed_story(rig.board.board, MILESTONE, 4, subtasks=1, blocked_by=[C])
    return rig


def test_a_detached_card_run_records_holds_opens_hands_off_and_detaches_driving_nothing():
    rig = a_rig()

    payload = detach_card(rig)

    assert (list(payload.items()), names(rig), rig.outbox.calls, [run.status for run in rig.runs()]) == (
        list(handed(CARD_RUN_ID).items()),
        [
            "hold", "record_run", "record_story", "record_subtask", "open_run_log", "hand_off", "close", "detach",
            "set_holder", "go",
        ],
        [],
        ["started"],
    )
    assert rig.journal[-3:] == [("detach", log_of(CARD_RUN_ID)), ("set_holder", CARD_RUN_ID, TOKEN, PID), ("go", PID)]


def test_the_detached_card_child_reports_the_foreground_payload_then_releases():
    rig, foreground = a_rig(), a_rig()
    detach_card(rig)
    handed_off = len(rig.journal)

    rig.detacher.bodies[0]()

    child = rig.journal[handed_off:]
    assert (child[0], [entry[0] for entry in child][1:4], child[-2:], len(rig.driven())) == (
        ("adopt", CARD_RUN_ID, TOKEN),
        ["drivers", "controlled", "drive"],
        [("write_report", report_of(CARD_RUN_ID), ok_report(run_card(foreground))), ("release", TOKEN)],
        1,
    )


@pytest.mark.parametrize("make, card_id, error", [
    pytest.param(a_rig, MILESTONE, ParentlessCardError, id="parentless"),
    pytest.param(a_claimed_card, A1, ClaimedError, id="claimed"),
    pytest.param(a_rig, A, CardShapeError, id="a story"),
])
def test_a_card_preflight_refusal_opens_and_detaches_nothing(make, card_id, error):
    rig, foreground = make(), make()
    with pytest.raises(error) as expected:
        run_card(foreground, card_id)

    with pytest.raises(error) as caught:
        detach_card(rig, card_id)

    assert (str(caught.value), set(names(rig)) & HELD, rig.detacher.bodies) == (str(expected.value), set(), [])


def test_a_run_log_that_cannot_be_opened_releases_through_the_recorded_stage():
    rig = a_rig()
    rig.detacher.refusals["open_run_log"] = REFUSED

    with pytest.raises(DetachRefusedError) as caught:
        detach_card(rig)

    assert (caught.value, names(rig), [run.status for run in rig.runs()]) == (
        REFUSED,
        ["hold", "record_run", "record_story", "record_subtask", "open_run_log", "release"],
        ["started"],
    )


def test_a_failed_detach_releases_the_claims_and_lease():
    rig = a_rig()
    rig.detacher.refusals["detach"] = REFUSED

    with pytest.raises(DetachRefusedError) as caught:
        detach_card(rig)

    assert (caught.value, names(rig)[4:], rig.journal[-1]) == (
        REFUSED,
        ["open_run_log", "hand_off", "close", "detach", "release_handed_off"],
        ("release_handed_off", CARD_RUN_ID, TOKEN),
    )


def test_every_run_argument_reaches_the_card_preflight():
    rig, foreground = a_rig(), a_rig()

    detach_card(rig, **EVERY_ARGUMENT)
    run_card(foreground, **EVERY_ARGUMENT)

    recorded = rig.runs()[0]
    assert (
        recorded, recorded.config.launcher, recorded.config.verify, recorded.config.harness_timeouts,
        recorded.config.max_limit_wait_hours, recorded.config.check, recorded.config.task_edits,
    ) == (foreground.runs()[0], "bwrap", ["uv run pytest"], {"review": 900.0}, 6.0, CHECK, EDITS)


@pytest.mark.parametrize("detach", [
    pytest.param(lambda rig: detach_card(rig, max_limit_wait_hours=6.0), id="card"),
    pytest.param(lambda rig: detach_story(rig, max_limit_wait_hours=6.0), id="story"),
    pytest.param(lambda rig: detach_milestone(rig, max_limit_wait_hours=6.0), id="milestone"),
])
def test_a_detached_run_records_its_limit_wait_in_the_parent(detach):
    rig = a_milestone_rig()

    detach(rig)

    assert rig.runs()[0].config.max_limit_wait_hours == 6.0


@pytest.mark.parametrize("detach", [
    pytest.param(lambda rig: detach_card(rig, checks=CHECK), id="card"),
    pytest.param(lambda rig: detach_story(rig, checks=CHECK), id="story"),
    pytest.param(lambda rig: detach_milestone(rig, checks=CHECK), id="milestone"),
])
def test_a_detached_run_records_its_checker_in_the_parent(detach):
    rig = a_milestone_rig()

    detach(rig)

    assert rig.runs()[0].config.check == CHECK


@pytest.mark.parametrize("detach", [
    pytest.param(lambda rig: detach_card(rig, task_edits=EDITS), id="card"),
    pytest.param(lambda rig: detach_story(rig, task_edits=EDITS), id="story"),
    pytest.param(lambda rig: detach_milestone(rig, task_edits=EDITS), id="milestone"),
])
def test_a_detached_run_records_its_task_edits_in_the_parent(detach):
    rig = a_milestone_rig()

    detach(rig)

    assert rig.runs()[0].config.task_edits == EDITS


@pytest.mark.parametrize("detach", [
    pytest.param(lambda rig: detach_card(rig), id="card"),
    pytest.param(lambda rig: detach_story(rig), id="story"),
    pytest.param(lambda rig: detach_milestone(rig), id="milestone"),
])
def test_a_detached_run_without_task_edits_records_no_task_edits_key(detach):
    rig = a_milestone_rig()

    detach(rig)

    config = rig.runs()[0].config
    assert (config.task_edits, "task_edits" in config.model_dump(mode="json")) == (None, False)


def test_a_detached_story_run_records_the_plan_and_drives_nothing_here():
    rig, foreground = a_rig(), a_rig()
    foreground.run_story()

    payload = detach_story(rig)

    hold = next(entry for entry in rig.journal if entry[0] == "hold")
    assert (
        list(payload.items()), rig.runs(), rig.statuses(), hold,
        [entry for entry in rig.journal if entry[0] == "refresh_repository"], rig.driven(), rig.built,
        names(rig).count("detach"), names(rig).count("go"),
    ) == (
        list(handed(RUN_ID).items()),
        [started_run()],
        {"run": "started", A: "pending", A1: "pending", A2: "pending"},
        next(entry for entry in foreground.journal if entry[0] == "hold"),
        [("refresh_repository", ROOT)],
        [],
        [],
        1,
        1,
    )


def test_the_detached_story_child_drives_only_the_story_and_reports_no_integrate():
    rig, foreground = a_rig(), a_rig()
    report = foreground.run_story()
    detach_story(rig)

    rig.detacher.bodies[0]()

    assert (
        [entry[1] for entry in rig.driven()], "integrations" in names(rig), rig.detacher.reports, rig.runs()[-1].status,
        rig.journal[-1], "integrated" in report,
    ) == (
        [A1, A2], False, {report_of(RUN_ID): ok_report(report)}, "done", ("release", TOKEN), False,
    )


@pytest.mark.parametrize("make, story, error", [
    pytest.param(a_blocked_story, C, StoryBlockedError, id="blocked"),
    pytest.param(a_rig, "no such story", StoryNotFoundError, id="unknown"),
])
def test_a_refused_detached_story_run_forks_nothing(make, story, error):
    rig = make()

    with pytest.raises(error):
        detach_story(rig, story)

    assert (set(names(rig)) & HELD, rig.detacher.bodies, rig.outbox.calls) == (set(), [], [])


def test_a_detached_milestone_run_records_and_leases_the_plan_and_drives_nothing_here():
    rig, foreground = a_milestone_rig(), a_milestone_rig()
    foreground.run_milestone()

    async def inside() -> dict[str, Any]:
        return detach_milestone(rig)

    payload = asyncio.run(inside())

    hold = next(entry for entry in rig.journal if entry[0] == "hold")
    assert (
        list(payload.items()), [run.status for run in rig.runs()], rig.statuses(), hold, rig.driven(), rig.built,
        names(rig)[-6:],
    ) == (
        list(handed(MILESTONE_RUN_ID).items()),
        ["started"],
        {"run": "started", A: "pending", A1: "pending", A2: "pending", B: "pending", B1: "pending"},
        next(entry for entry in foreground.journal if entry[0] == "hold"),
        [],
        [],
        ["open_run_log", "hand_off", "close", "detach", "set_holder", "go"],
    )


def test_the_detached_milestone_child_drives_the_recorded_plan_and_reports_it():
    rig = a_milestone_rig()
    detach_milestone(rig)

    rig.detacher.bodies[0]()

    assert (
        [entry[1] for entry in rig.driven()], names(rig).count("integrations"), rig.detacher.reports,
        rig.runs()[-1].status, rig.journal[-1], names(rig).count("hold"), names(rig).count("adopt"),
    ) == (
        [A1, A2, B1], 1, {report_of(MILESTONE_RUN_ID): ok_report(MILESTONE_CLEAN)}, "done", ("release", TOKEN), 1, 1,
    )


@pytest.mark.parametrize("make, milestone, overrides, error", [
    pytest.param(a_milestone_rig, "no such milestone", {}, MilestoneNotFoundError, id="unknown"),
    pytest.param(a_sibling_cycle, MILESTONE, {}, CensusOrderError, id="sibling-cycle"),
    pytest.param(a_milestone_rig, MILESTONE, {"max_concurrent": 0}, ValueError, id="bound-zero"),
    pytest.param(a_milestone_rig, MILESTONE, {"branch_prefix": None}, ValueError, id="missing-prefix"),
])
def test_a_refused_detached_milestone_run_forks_nothing(make, milestone, overrides, error):
    rig, foreground = make(), make()
    with pytest.raises(error) as expected:
        foreground.run_milestone(milestone, **overrides)

    with pytest.raises(error) as caught:
        detach_milestone(rig, milestone, **overrides)

    assert (type(caught.value), str(caught.value), set(names(rig)) & HELD, rig.detacher.bodies) == (
        type(expected.value), str(expected.value), set(), [],
    )
