import asyncio
import threading
from collections.abc import Callable
from typing import Any

import pytest

from tests.modules.runs.application.services.board_seeds import MILESTONE, PREFIX, branch_of, seed_story
from tests.modules.runs.application.services.story_rig import (
    A1,
    A1_BRANCH,
    A2,
    A2_BRANCH,
    B1,
    B1_BRANCH,
    CLEAN_MERGE,
    INTEGRATED,
    INTEGRATION,
    MILESTONE_CLEAN,
    MILESTONE_RUN_ID,
    ROOT,
    RUN_ID,
    TASK_DIGEST,
    TOKEN,
    A,
    B,
    Rig,
    a_bare_rig,
    a_milestone_rig,
    a_recorded_milestone_run,
    post,
    run_end,
    started_run,
)
from tests.modules.runs.builders import a_checkpoint, a_plan_id
from tests.modules.runs.graph_works import Killed
from unlit.kernel.stop import Command, StopSignal
from unlit.modules.runs.application.logic.comments import compose_canceled, compose_escalated, compose_run_end
from unlit.modules.runs.domain.errors import BoardLockError
from unlit.modules.runs.domain.models import CheckConfig
from unlit.modules.runs.domain.steps import SubtaskDrive, SuiteVerdict, TipMerge, WalkEnd

C, C1 = a_plan_id(3), a_plan_id(31)
CHECK = CheckConfig(commands=["uv run pytest -q"], max_fixes=3, protected=["tests/x.py"])
EDITS = {"name": "task", "remove": ["validate_plan"]}
ESCALATED = SubtaskDrive("escalated", "review", "gave up")
STOPPED_AT_IMPLEMENT = SubtaskDrive("stopped", before_phase="implement")
STOPPED_AT_REVIEW = SubtaskDrive("stopped", before_phase="review")
CONFLICT = TipMerge(conflict=True, already_merged=False, files=("src/app.py",))
GAVE_UP = WalkEnd("escalated", "resolve", "could not finish the merge")
RED = SuiteVerdict("failed", "verification failed: uv run pytest — exit 1 — 1 failed")
LOCK_BUSY = BoardLockError("the board lock is busy", kind="LockTimeoutError")
RELAUNCH = f"unlit run --milestone {MILESTONE} --branch-prefix {PREFIX} --base-branch main"
INTEGRATE_NAMES = frozenset({"integrations", "merge_tip", "verify_suite"})
TURN_A1 = a_checkpoint(A1, 4, "turn", phase="review", digest=TASK_DIGEST, run_id=MILESTONE_RUN_ID)
STALE_A1 = a_checkpoint(A1, 4, "turn", phase="review", digest="task-digest-0", run_id=MILESTONE_RUN_ID)
CLEAN_ORDER = frozenset({
    "refresh_repository", "hold", "record_run", "controlled", "drive", "closed", "merge_tip", "verify_suite", "release",
})


def requesting(*commands: Command, answer: SubtaskDrive) -> Callable[[StopSignal], SubtaskDrive]:
    def drive(stop: StopSignal) -> SubtaskDrive:
        for command in commands:
            stop.request(command)
        return answer

    return drive


def a_based_rig() -> Rig:
    rig = a_milestone_rig()
    seed_story(rig.board.board, MILESTONE, 3, subtasks=1, blocked_by=[A, B])
    rig.steps.refs.update({A2_BRANCH: True, B1_BRANCH: True})
    rig.steps.merges[branch_of(rig.board.board, C1)] = CLEAN_MERGE
    return rig


def base_of_c(rig: Rig) -> dict[str, Any]:
    return {"story": C, "branch": f"{PREFIX}/base-{C[:8]}", "blockers": [A, B]}


def turning_red(rig: Rig) -> Callable[[StopSignal], SubtaskDrive]:
    def drive(stop: StopSignal) -> SubtaskDrive:
        rig.steps.verdict = RED
        return SubtaskDrive("done")

    return drive


def refused(key: str, card: str) -> str:
    return f"board comment {key} on card {card} not posted (attempt 1 of 3), will retry: the board lock is busy"


def finish_on_board(rig: Rig, *card_ids: str) -> None:
    for card_id in card_ids:
        rig.board.board.cards[card_id].status = "done"


def driven_on(rig: Rig) -> list[tuple[str, str]]:
    return [(entry[1], entry[3].base_branch) for entry in rig.driven()]


def run_ends(rig: Rig) -> list[str]:
    return [write[2] for write in rig.posts() if write[1] == MILESTONE]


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
    rig = a_milestone_rig()

    with pytest.raises(ValueError, match="max_concurrent|a fresh milestone run") as caught:
        rig.run_milestone(**overrides)

    assert (str(caught.value), rig.journal, rig.board.board.calls, rig.clock.reads, rig.outbox.calls) == (
        message, [], [], 0, [],
    )


def test_bad_arguments_are_refused_inside_a_running_loop_without_starting_one():
    rig = a_milestone_rig()

    async def inside() -> str:
        with pytest.raises(ValueError, match="max_concurrent") as caught:
            rig.run_milestone(max_concurrent=0)
        return str(caught.value)

    assert (asyncio.run(inside()), rig.journal) == ("max_concurrent must be at least 1, got 0", [])


def test_a_clean_milestone_run_drives_in_order_integrates_and_reports():
    rig = a_milestone_rig()

    report = rig.run_milestone()

    assert list(report.items()) == list(MILESTONE_CLEAN.items())
    assert driven_on(rig) == [(A1, "main"), (A2, A1_BRANCH), (B1, "main")]
    assert rig.names(CLEAN_ORDER) == [
        "refresh_repository", "hold", "record_run", "controlled", "drive", "drive", "drive", "closed", "merge_tip",
        "merge_tip", "verify_suite", "record_run", "release",
    ]
    assert [(run.id, run.milestone_id, run.status) for run in rig.runs()] == [
        (MILESTONE_RUN_ID, MILESTONE, "started"), (MILESTONE_RUN_ID, MILESTONE, "done"),
    ]
    assert run_ends(rig) == [run_end(report, total=3, run_id=MILESTONE_RUN_ID).body]


@pytest.mark.parametrize("overrides, config, handed", [
    pytest.param({"commands": ["uv run pytest", "uv run ruff check"]},
                 {"verify": ["uv run pytest", "uv run ruff check"]}, (("uv run pytest", "uv run ruff check"), False),
                 id="suite"),
    pytest.param({"allow_no_verification": True}, {"allow_no_verification": True}, ((), True), id="opt-out"),
    pytest.param({"launcher": "bwrap", "isolation_warning": "bwrap is old"},
                 {"launcher": "bwrap", "isolation_warning": "bwrap is old"}, ((), False), id="launcher"),
    pytest.param({"max_concurrent": 3}, {"max_concurrent_stories": 3}, ((), False), id="bound"),
    pytest.param({"harness_timeout": 600.0, "harness_timeouts": {"review": 900.0}},
                 {"harness_timeout": 600.0, "harness_timeouts": {"review": 900.0}}, ((), False), id="harness-timeouts"),
    pytest.param({"max_limit_wait_hours": 6.0}, {"max_limit_wait_hours": 6.0}, ((), False), id="max-limit-wait"),
    pytest.param({}, {"max_limit_wait_hours": 0.0}, ((), False), id="max-limit-wait-omitted"),
    pytest.param({"checks": CHECK}, {"check": CHECK.model_dump()}, ((), False), id="checker"),
    pytest.param({"task_edits": EDITS}, {"task_edits": EDITS}, ((), False), id="task-edits"),
])
def test_every_run_input_reaches_the_recorded_run(overrides, config, handed):
    rig = a_milestone_rig()

    rig.run_milestone(**overrides)

    recorded = rig.runs()[0].config.model_dump(include=set(config))
    assert (recorded, {(entry[5], entry[6]) for entry in rig.driven()}) == (config, {handed})


def test_a_run_without_task_edits_records_no_task_edits_key():
    rig = a_milestone_rig()

    rig.run_milestone()

    config = rig.runs()[0].config
    assert (config.task_edits, "task_edits" in config.model_dump(mode="json")) == (None, False)


def test_a_done_subtask_is_skipped_but_anchors_the_next_and_a_done_story_roots_its_dependent():
    rig = a_bare_rig()
    seed_story(rig.board.board, MILESTONE, 1, subtasks=2)
    finish_on_board(rig, A1)
    seed_story(rig.board.board, MILESTONE, 2, subtasks=1, status="done")
    seed_story(rig.board.board, MILESTONE, 3, subtasks=1, blocked_by=[B])
    c1_branch = branch_of(rig.board.board, C1)
    rig.steps.merges.update({A2_BRANCH: CLEAN_MERGE, B1_BRANCH: CLEAN_MERGE, c1_branch: CLEAN_MERGE})

    report = rig.run_milestone()

    assert (driven_on(rig), report["completed"], report["done"]) == (
        [(A2, A1_BRANCH), (C1, B1_BRANCH)], [A2, C1], True,
    )


def test_every_drives_warnings_reach_the_report_in_census_order():
    rig = a_bare_rig()
    seed_story(rig.board.board, MILESTONE, 1, subtasks=1)
    seed_story(rig.board.board, MILESTONE, 2, subtasks=1)
    rig.steps.merges.update({A1_BRANCH: CLEAN_MERGE, B1_BRANCH: CLEAN_MERGE})
    second_done = threading.Event()

    def first(stop: StopSignal) -> SubtaskDrive:
        second_done.wait()
        return SubtaskDrive("done", warnings=("from a1",))

    def second(stop: StopSignal) -> SubtaskDrive:
        second_done.set()
        return SubtaskDrive("done", warnings=("from b1",))

    rig.driver.drives.update({A1: first, B1: second})

    report = rig.run_milestone(max_concurrent=2)

    assert (report["warnings"], report["completed"]) == (["from a1", "from b1"], [A1, B1])


@pytest.mark.parametrize("failing, driven, level, story", [
    pytest.param(A1, [A1], 0, A, id="first-level"),
    pytest.param(B1, [A1, A2, B1], 1, B, id="later-level"),
])
def test_an_escalation_stops_the_run_and_reports_its_level(failing, driven, level, story):
    rig = a_bare_rig()
    seed_story(rig.board.board, MILESTONE, 1, subtasks=2)
    seed_story(rig.board.board, MILESTONE, 2, subtasks=1, blocked_by=[A])
    rig.driver.drives[failing] = ESCALATED

    report = rig.run_milestone()

    assert (
        [entry[1] for entry in rig.driven()], report["escalated"], report["level"], report["story"],
        report["subtask"], rig.names(INTEGRATE_NAMES), rig.runs()[-1].status,
    ) == (driven, True, level, story, failing, [], "escalated")


def test_two_escalations_in_one_tick_give_one_primary():
    rig = a_bare_rig()
    seed_story(rig.board.board, MILESTONE, 1, subtasks=1)
    seed_story(rig.board.board, MILESTONE, 2, subtasks=1)
    together = threading.Barrier(2)

    def escalating(stop: StopSignal) -> SubtaskDrive:
        together.wait()
        return ESCALATED

    rig.driver.drives.update({A1: escalating, B1: escalating})

    report = rig.run_milestone(max_concurrent=2)

    named = [report["story"], *(each["story"] for each in report["also_escalated"])]
    assert (report["escalated"], sorted(named), len(report["also_escalated"])) == (True, sorted([A, B]), 1)


@pytest.mark.parametrize("arrange, story, files", [
    pytest.param(lambda rig: (rig.steps.merges.update({branch_of(rig.board.board, C1): CONFLICT}),
                              rig.integrate_ends.append(GAVE_UP)), C, ["src/app.py"], id="conflict"),
    pytest.param(lambda rig: rig.driver.drives.update({C1: turning_red(rig)}), None, [], id="final-verification"),
])
def test_an_integrate_escalation_is_recorded_reported_and_commented(arrange, story, files):
    rig = a_based_rig()
    arrange(rig)

    report = rig.run_milestone()

    assert (
        report["escalated"], report["phase"], report["story"], report["files"], report["bases"],
        rig.runs()[-1].status,
    ) == (True, "integrate", story, files, [base_of_c(rig)], "escalated")
    assert run_ends(rig) == [run_end(report, total=4, run_id=MILESTONE_RUN_ID).body]


def test_an_integrate_that_raises_propagates_and_the_run_is_never_done():
    rig = a_milestone_rig()
    raised = RuntimeError("git fell over")
    rig.steps.merges[A2_BRANCH] = raised

    with pytest.raises(RuntimeError) as caught:
        rig.run_milestone()

    assert (caught.value, [run.status for run in rig.runs()], run_ends(rig), rig.journal[-1]) == (
        raised, ["started"], [], ("release", TOKEN),
    )


def test_a_milestone_with_nothing_left_records_done_and_still_integrates():
    rig = a_bare_rig()
    seed_story(rig.board.board, MILESTONE, 1, subtasks=2, status="done")
    rig.steps.merges[A2_BRANCH] = CLEAN_MERGE

    report = rig.run_milestone()

    assert (
        report["done"], report["levels"], report["completed"], report["integrated"]["merged"], rig.driven(),
        [run.status for run in rig.runs()],
    ) == (True, [], [], [A], [], ["started", "done"])


def test_a_relaunch_after_an_integrate_escalation_retries_integrate():
    rig = a_milestone_rig()
    rig.steps.verdict = RED
    first = rig.run_milestone()
    rig.steps.verdict = SuiteVerdict("verified")
    rig.clock.advance(60)

    again = rig.run_milestone()

    assert (first["escalated"], first["phase"], again["done"], again["integrated"], again["run_id"] != first["run_id"]) == (
        True, "integrate", True, INTEGRATED, True,
    )
    assert [run.status for run in rig.runs()] == ["started", "escalated", "started", "done"]


def test_relaunching_an_integrated_milestone_integrates_again_from_its_tip():
    rig = a_milestone_rig()
    first = rig.run_milestone()
    rig.clock.advance(60)

    again = rig.run_milestone()

    merged = [entry[3:] for entry in rig.journal if entry[0] == "merge_tip"]
    assert (first["integrated"], again["integrated"]) == (INTEGRATED, INTEGRATED)
    assert merged == [(INTEGRATION, "main", A2_BRANCH), (INTEGRATION, "main", B1_BRANCH)] * 2


def test_a_lane_that_escalates_after_building_its_base_still_lists_it():
    rig = a_based_rig()
    rig.driver.drives[C1] = ESCALATED

    report = rig.run_milestone()

    assert (report["escalated"], report["story"], report["bases"], rig.names(frozenset({"verify_suite"}))) == (
        True, C, [base_of_c(rig)], ["verify_suite"],
    )


def pause_after_the_last_drive(rig: Rig) -> None:
    def drive(stop: StopSignal) -> SubtaskDrive:
        if len(rig.driven()) == 3:
            stop.request("pause")
        return SubtaskDrive("done")

    rig.driver.drives.update({A1: drive, A2: drive, B1: drive})


@pytest.mark.parametrize("arrange, status, shape", [
    pytest.param(lambda rig: setattr(rig.records, "controls", ("pause",)), "stopped", {"paused": True}, id="pause"),
    pytest.param(pause_after_the_last_drive, "stopped", {"paused": True}, id="pause-after-last-lane"),
    pytest.param(lambda rig: rig.driver.drives.update({A1: requesting("cancel", answer=STOPPED_AT_IMPLEMENT)}),
                 "canceled", {"canceled": True}, id="cancel"),
    pytest.param(lambda rig: rig.driver.drives.update({A1: requesting("pause", "cancel", answer=STOPPED_AT_IMPLEMENT)}),
                 "canceled", {"canceled": True}, id="cancel-after-pause"),
    pytest.param(lambda rig: rig.driver.drives.update({A1: requesting("pause", answer=ESCALATED)}),
                 "escalated", {"escalated": True, "control": "pause"}, id="escalation-under-pause"),
    pytest.param(lambda rig: rig.driver.drives.update({A1: requesting("cancel", answer=ESCALATED)}),
                 "canceled", {"canceled": True}, id="cancel-with-an-escalated-lane"),
])
def test_a_pause_or_cancel_ends_the_run_before_integrate(arrange, status, shape):
    rig = a_milestone_rig()
    arrange(rig)

    report = rig.run_milestone()

    assert (
        {key: report.get(key) for key in shape}, [run.status for run in rig.runs()], rig.names(INTEGRATE_NAMES),
        "integrated" in report, run_ends(rig),
    ) == (shape, ["started", status], [], False, [run_end(report, total=3, run_id=MILESTONE_RUN_ID).body])


def test_a_cancel_with_an_escalated_lane_lists_its_escalation():
    rig = a_milestone_rig()
    rig.driver.drives[A1] = requesting("cancel", answer=ESCALATED)

    report = rig.run_milestone()

    assert report["escalations"] == [
        {"level": 0, "story": A, "subtask": A1, "failed_phase": "review", "detail": "gave up"},
    ]


def test_a_lane_crash_after_a_pause_propagates_releases_and_records_neither():
    rig = a_milestone_rig()

    def crashing(stop: StopSignal) -> SubtaskDrive:
        stop.request("pause")
        raise Killed()

    rig.driver.drives[A1] = crashing

    with pytest.raises(Killed):
        rig.run_milestone()

    assert ([run.status for run in rig.runs()], run_ends(rig), rig.journal[-1]) == (
        ["started"], [], ("release", TOKEN),
    )


def canceled_on(card_id: str, before_phase: str | None, branch: str) -> tuple:
    return post(compose_canceled(
        run_id=MILESTONE_RUN_ID, card_id=card_id, before_phase=before_phase, branch=branch, relaunch=RELAUNCH,
    ))


def beside_an_escalated_lane(rig: Rig) -> None:
    together = threading.Barrier(2)

    def escalating(stop: StopSignal) -> SubtaskDrive:
        together.wait()
        stop.request("cancel")
        return ESCALATED

    def parked(stop: StopSignal) -> SubtaskDrive:
        together.wait()
        return STOPPED_AT_REVIEW

    rig.driver.drives.update({A1: escalating, B1: parked})


def a_parked_story() -> Rig:
    rig = a_bare_rig()
    seed_story(rig.board.board, MILESTONE, 1, subtasks=2)
    rig.driver.drives[A1] = requesting("cancel", answer=STOPPED_AT_IMPLEMENT)
    return rig


def a_parked_lane_and_a_waiting_one() -> Rig:
    rig = a_milestone_rig()
    rig.driver.drives[A1] = requesting("cancel", answer=STOPPED_AT_IMPLEMENT)
    return rig


def a_parked_lane_beside_an_escalated_one() -> Rig:
    rig = a_milestone_rig()
    beside_an_escalated_lane(rig)
    return rig


ESCALATION_A1 = post(compose_escalated(
    run_id=MILESTONE_RUN_ID, card_id=A1, token=TOKEN, failed_phase="review", detail="gave up", reason=None,
))


@pytest.mark.parametrize("given, bound, total, comments", [
    pytest.param(a_parked_story, 1, 2, [canceled_on(A1, "implement", A1_BRANCH)], id="parked"),
    pytest.param(a_parked_lane_beside_an_escalated_one, 2, 3, [ESCALATION_A1, canceled_on(B1, "review", B1_BRANCH)],
                 id="beside-an-escalated-lane"),
    pytest.param(a_parked_lane_and_a_waiting_one, 1, 3,
                 [canceled_on(A1, "implement", A1_BRANCH), canceled_on(B1, None, B1_BRANCH)], id="waiting-for-a-slot"),
])
def test_a_cancel_comments_each_parked_subtask_and_the_milestone(given, bound, total, comments):
    rig = given()

    report = rig.run_milestone(max_concurrent=bound)

    assert (report["canceled"], rig.runs()[-1].status, rig.posts()) == (
        True, "canceled", [*comments, post(run_end(report, total=total, run_id=MILESTONE_RUN_ID))],
    )


def test_a_cancel_whose_comments_the_board_refuses_is_still_canceled_with_warnings():
    rig = a_parked_story()
    rig.board.lock_error = LOCK_BUSY
    cancel = compose_canceled(
        run_id=MILESTONE_RUN_ID, card_id=A1, before_phase="implement", branch=A1_BRANCH, relaunch=RELAUNCH,
    )

    report = rig.run_milestone()

    assert (report["canceled"], rig.runs()[-1].status, rig.posts(), report["warnings"]) == (
        True, "canceled", [], [refused(cancel.key, A1), refused(f"{MILESTONE_RUN_ID}/{MILESTONE}/run-end:{TOKEN}", MILESTONE)],
    )


def test_a_board_that_is_down_changes_only_warnings_and_a_relaunch_posts_the_rows():
    rig = a_milestone_rig()
    rig.board.lock_error = LOCK_BUSY
    first = rig.run_milestone()
    rig.board.lock_error = None
    rig.clock.advance(60)

    again = rig.run_milestone()

    assert (first["done"], first["completed"], len(first["warnings"]), again["done"], again["warnings"]) == (
        True, [A1, A2, B1], 4, True, [],
    )
    assert [write[1] for write in rig.posts()] == [A1, A2, B1, MILESTONE, A1, A2, B1, MILESTONE]


def test_the_engine_runs_under_the_recorded_stages_token():
    rig = a_milestone_rig()
    rig.records.token = "token-9"

    report = rig.run_milestone()

    assert (
        rig.names(frozenset({"hold", "controlled", "closed", "release"})),
        [entry[1] for entry in rig.journal if entry[0] in {"controlled", "closed", "release"}],
        [(poster.run_id, poster.token) for poster in rig.posters], report["run_id"], rig.runs()[0].id,
    ) == (
        ["hold", "controlled", "closed", "release"], ["token-9"] * 3, [(MILESTONE_RUN_ID, "token-9")],
        MILESTONE_RUN_ID, MILESTONE_RUN_ID,
    )


def test_the_lanes_share_the_callers_slots():
    rig = a_milestone_rig()
    seen: list[bool] = []
    slots = asyncio.Semaphore(1)

    def holding(stop: StopSignal) -> SubtaskDrive:
        seen.append(slots.locked())
        return SubtaskDrive("done")

    rig.driver.drives.update({A1: holding, A2: holding, B1: holding})

    async def shared() -> dict[str, Any]:
        return await rig.milestone_runs().run_async(
            MILESTONE, root=ROOT, base_branch="main", branch_prefix=PREFIX, max_concurrent=3, slots=slots,
        )

    report = asyncio.run(shared())

    assert (report["done"], seen, rig.runs()[0].config.max_concurrent_stories, slots.locked()) == (
        True, [True, True, True], 3, False,
    )


def test_a_lane_escalation_comments_its_subtask_and_the_run_end_names_the_parked():
    rig = a_milestone_rig()
    together = threading.Barrier(2)

    def escalating(stop: StopSignal) -> SubtaskDrive:
        together.wait()
        return ESCALATED

    def parked(stop: StopSignal) -> SubtaskDrive:
        together.wait()
        return STOPPED_AT_REVIEW

    rig.driver.drives.update({A1: escalating, B1: parked})

    report = rig.run_milestone(max_concurrent=2)

    end = run_end(report, total=3, run_id=MILESTONE_RUN_ID)
    assert (report["escalated"], report["stopped"], rig.posts()) == (
        True, [{"story": B, "subtask": B1, "before_phase": "review"}], [ESCALATION_A1, post(end)],
    )
    assert f"parked: [[{B1}]]" in end.body.splitlines()


def test_a_resume_reuses_the_recorded_settings_and_hands_each_open_checkpoint_on():
    rig = a_milestone_rig()
    rig.records.checkpoints = (TURN_A1,)

    report = rig.resume_milestone(
        a_recorded_milestone_run(), base_branch="trunk", branch_prefix="other", max_concurrent=0,
    )

    recorded = rig.runs()[0]
    assert (recorded.base_branch, recorded.branch_prefix, recorded.config.max_concurrent_stories) == ("main", PREFIX, 1)
    assert ([(entry[1], entry[-1]) for entry in rig.driven()], report["resumed"], report["done"]) == (
        [(A1, TURN_A1), (A2, None), (B1, None)], True, True,
    )


def test_a_resume_hands_its_launcher_and_warning_to_the_preflight():
    rig = a_milestone_rig()

    rig.resume_milestone(a_recorded_milestone_run(), launcher="bwrap", isolation_warning="bwrap is old")

    assert rig.runs()[0].config.model_dump(include={"launcher", "isolation_warning"}) == {
        "launcher": "bwrap", "isolation_warning": "bwrap is old",
    }


def test_a_resume_reuses_the_interrupted_runs_merged_base():
    rig = a_based_rig()
    rig.driver.drives[C1] = ESCALATED
    first = rig.run_milestone()
    finish_on_board(rig, A1, A2, A, B1, B)
    rig.driver.drives[C1] = SubtaskDrive("done")
    before = len(rig.journal)

    again = rig.resume_milestone(rig.runs()[-1])

    assert (first["bases"], again["done"], again["resumed"], again["completed"], driven_on(rig)[-1:], again["bases"]) == (
        [base_of_c(rig)], True, True, [C1], [(C1, base_of_c(rig)["branch"])], [base_of_c(rig)],
    )
    assert [entry[1:3] for entry in rig.journal[before:] if entry[0] == "ensure_worktree"] == [
        (base_of_c(rig)["branch"], A2_BRANCH),
    ]


def test_a_card_finished_by_hand_since_the_interrupt_is_neither_checked_nor_driven():
    rig = a_bare_rig()
    seed_story(rig.board.board, MILESTONE, 1, subtasks=2)
    rig.steps.merges[A2_BRANCH] = CLEAN_MERGE
    rig.records.checkpoints = (STALE_A1,)
    finish_on_board(rig, A1)

    report = rig.resume_milestone(a_recorded_milestone_run())

    assert (report["done"], report["resumed"], [entry[1] for entry in rig.driven()], report["completed"]) == (
        True, True, [A2], [A2],
    )


def test_a_resume_after_an_integrate_escalation_retries_integrate():
    rig = a_bare_rig()
    seed_story(rig.board.board, MILESTONE, 1, subtasks=1)
    rig.steps.merges[A1_BRANCH] = CLEAN_MERGE
    rig.steps.verdict = RED
    first = rig.run_milestone()
    finish_on_board(rig, A1, A)
    rig.steps.verdict = SuiteVerdict("verified")

    again = rig.resume_milestone(rig.runs()[-1])

    assert (first["phase"], again["done"], again["resumed"], again["completed"], again["run_id"]) == (
        "integrate", True, True, [], first["run_id"],
    )
    assert (len(rig.driven()), rig.names(frozenset({"integrations"})), rig.runs()[-1].status) == (
        1, ["integrations", "integrations"], "done",
    )


def pause_after_the_base(rig: Rig) -> None:
    rig.driver.drives[C1] = requesting("pause", answer=STOPPED_AT_REVIEW)


@pytest.mark.parametrize("arrange, shape", [
    pytest.param(lambda rig: rig.driver.drives.update({C1: ESCALATED}), {"escalated": True, "detail": "gave up"},
                 id="escalated"),
    pytest.param(pause_after_the_base, {"paused": True}, id="paused"),
])
def test_every_resumed_report_says_resumed(arrange, shape):
    rig = a_based_rig()
    arrange(rig)

    report = rig.resume_milestone(a_recorded_milestone_run())

    assert ({key: report[key] for key in shape}, report["resumed"], report["run_id"], report["bases"]) == (
        shape, True, MILESTONE_RUN_ID, [base_of_c(rig)],
    )
    assert list(report)[-2:] == ["resumed", "bases"]


def test_resuming_a_run_recorded_before_milestone_id_stamps_it():
    rig = a_milestone_rig()

    rig.resume_milestone(a_recorded_milestone_run().model_copy(update={"milestone_id": None}))

    assert [run.milestone_id for run in rig.runs()] == [MILESTONE, MILESTONE]


def test_a_paused_then_resumed_run_leaves_a_paused_then_a_done_run_end():
    rig = a_milestone_rig()
    rig.records.controls = ("pause",)
    first = rig.run_milestone()
    rig.records.controls = ()
    rig.records.token = "lease-token-2"

    again = rig.resume_milestone(rig.runs()[-1])

    first_end = run_end(first, total=3, run_id=MILESTONE_RUN_ID)
    again_end = compose_run_end(
        run_id=MILESTONE_RUN_ID, milestone_id=MILESTONE, token="lease-token-2", payload={**again, "total": 3},
        branch_prefix=PREFIX, base_branch="main",
    )
    assert (first["paused"], again["done"], run_ends(rig)) == (True, True, [first_end.body, again_end.body])


@pytest.mark.parametrize("status, finished, driven", [
    pytest.param("escalated", (), [A1, A2], id="escalated"),
    pytest.param("stopped", (), [A1, A2], id="paused"),
    pytest.param("escalated", (A1, A2), [], id="finished-by-hand"),
])
def test_resuming_a_story_run_finishes_only_that_story(status, finished, driven):
    rig = a_milestone_rig()
    finish_on_board(rig, *finished)

    report = rig.resume_milestone(started_run(A).model_copy(update={"status": status}))

    assert (
        report["done"], report["resumed"], report["run_id"], [entry[1] for entry in rig.driven()], report["completed"],
        "integrated" in report, rig.names(INTEGRATE_NAMES), rig.runs()[-1].status,
    ) == (True, True, RUN_ID, driven, driven, False, [], "done")


HANG_GUARD = 30.0


def holding_up(rig: Rig, where: str, entered: threading.Event, go: threading.Event, released: list[bool]) -> None:
    owner, name, wanted = {
        "the fetch": (rig.steps, "refresh_repository", lambda args: True),
        "the start flush": (rig.outbox, "pending_comments", lambda args: True),
        "the re-roll": (rig.steps, "set_card_status", lambda args: True),
        "the run-end comment": (rig.board, "comment_add", lambda args: args[0] == MILESTONE),
    }[where]
    real = getattr(owner, name)

    def held(*args: Any, **kwargs: Any) -> Any:
        if not entered.is_set() and wanted(args):
            entered.set()
            released.append(go.wait(HANG_GUARD))
        return real(*args, **kwargs)

    setattr(owner, name, held)


def a_rig_for(where: str) -> Rig:
    if where != "the re-roll":
        return a_milestone_rig()
    rig = a_bare_rig()
    seed_story(rig.board.board, MILESTONE, 1, subtasks=2, subtask_status="done")
    rig.steps.merges[A2_BRANCH] = CLEAN_MERGE
    return rig


def running(rig: Rig):
    return rig.milestone_runs().run_async(MILESTONE, root=ROOT, base_branch="main", branch_prefix=PREFIX)


@pytest.mark.parametrize("where", ["the fetch", "the start flush", "the re-roll", "the run-end comment"])
def test_the_loop_keeps_turning_while_a_milestones_board_or_git_call_blocks(where):
    rig = a_rig_for(where)
    entered, go = threading.Event(), threading.Event()
    released: list[bool] = []
    holding_up(rig, where, entered, go, released)

    async def beside_a_sibling() -> None:
        task = asyncio.create_task(running(rig))
        assert await asyncio.to_thread(entered.wait, HANG_GUARD)
        go.set()
        await task

    asyncio.run(beside_a_sibling())

    assert released == [True]


@pytest.mark.parametrize("where", ["the start flush", "the re-roll", "the run-end comment"])
def test_a_cancel_during_a_call_under_the_hold_waits_for_it_before_the_hold_is_released(where):
    rig = a_rig_for(where)
    entered, go = threading.Event(), threading.Event()
    released: list[bool] = []
    holding_up(rig, where, entered, go, released)

    async def cancelled() -> tuple[bool, bool]:
        task = asyncio.create_task(running(rig))
        assert await asyncio.to_thread(entered.wait, HANG_GUARD)
        task.cancel()
        for _ in range(100):
            await asyncio.sleep(0)
        held = (task.done(), ("release", TOKEN) in rig.journal)
        go.set()
        with pytest.raises(asyncio.CancelledError):
            await task
        return held

    held = asyncio.run(cancelled())

    assert (held, released, rig.journal[-1]) == ((False, False), [True], ("release", TOKEN))

