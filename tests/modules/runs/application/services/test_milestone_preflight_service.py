from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from tests.fakes.fake_clock import FakeClock
from tests.fakes.fake_run_records import FakeRunRecords
from tests.fakes.fake_runs_board import FakeRunsBoard
from tests.fakes.fake_workflow_steps import FakeWorkflowSteps
from tests.modules.runs.application.services.board_seeds import (
    MILESTONE,
    MILESTONE_TITLE,
    PREFIX,
    branch_of,
    seed_milestone,
    seed_misshapen_story,
    seed_story,
    shape_problem,
    shape_refusal,
)
from tests.modules.runs.builders import a_plan_id
from unlit.modules.runs.application.logic.run_id import mint_run_id
from unlit.modules.runs.application.services.milestone_preflight_service import MilestonePreflightService
from unlit.modules.runs.application.services.milestone_resume_service import MilestoneResumeService
from unlit.modules.runs.application.services.repository_upkeep_service import RepositoryUpkeepService
from unlit.modules.runs.application.services.story_census_service import StoryCensusService
from unlit.modules.runs.domain.census import Census
from unlit.modules.runs.domain.claims import ClaimHolder
from unlit.modules.runs.domain.errors import (
    BoardError,
    CardShapeError,
    CensusOrderError,
    ClaimedError,
    MilestoneNotFoundError,
    NotResumableError,
    RepositoryBusyError,
    StoryBlockedError,
    UnknownRunError,
    WorkflowStepError,
)
from unlit.modules.runs.domain.models import CheckConfig, Run, RunConfig
from unlit.modules.runs.domain.preflight import MilestonePreflight
from unlit.modules.runs.domain.supervisor_plan import PlannedStory

ROOT = Path("/w/repo")
NOW = datetime(2026, 9, 30, 8, 0, 30, tzinfo=UTC)
OTHER_RUN = "20260930T075900Z-0000beef"
RESUME_RUN_ID = "20260924T120000Z-00000384"
FALLBACK_WARNING = "isolation unavailable: bwrap not found; running direct"
REFRESHED = [("refresh_repository", ROOT)]
CHECK = CheckConfig(commands=["uv run pytest -q"], max_fixes=3, protected=["tests/x.py"])
OTHER = CheckConfig(commands=["uv run ruff check"])
EDITS = {"name": "task", "remove": ["validate_plan"]}
OTHER_EDITS = {"name": "task", "remove": ["review"]}


@dataclass
class Rig:
    board: FakeRunsBoard
    records: FakeRunRecords
    steps: FakeWorkflowSteps
    clock: FakeClock

    def service(self) -> MilestonePreflightService:
        return MilestonePreflightService(
            self.records,
            self.board,
            self.clock,
            MilestoneResumeService(self.records),
            RepositoryUpkeepService(self.steps),
            StoryCensusService(self.steps),
        )

    def fresh(self, milestone: str | None = MILESTONE, **overrides: object) -> MilestonePreflight:
        given: dict[str, object] = {"root": ROOT, "base_branch": "main", "branch_prefix": PREFIX, "max_concurrent": 1}
        given.update(overrides)
        return self.service().preflight(milestone, **given)

    def resume(self, milestone: str | None = None, **overrides: object) -> MilestonePreflight:
        return self.service().preflight(milestone, root=ROOT, resume_run_id=RESUME_RUN_ID, **overrides)

    def behind(self) -> tuple[list[tuple], list[tuple], int]:
        return self.steps.journal, self.records.journal, self.clock.reads


def a_rig() -> Rig:
    return Rig(FakeRunsBoard(), FakeRunRecords(settled=True), FakeWorkflowSteps(), FakeClock(NOW))


def a_seeded_rig() -> Rig:
    rig = a_rig()
    seed_story(rig.board.board, seed_milestone(rig.board.board), 1, subtasks=2)
    return rig


def a_recorded_run(*, base_branch: str = "main", status: str = "escalated", milestone_id: str | None = MILESTONE,
                   **config: object) -> Run:
    return Run(
        id=RESUME_RUN_ID,
        workflow="milestone",
        repo_dir=ROOT,
        base_branch=base_branch,
        branch_prefix=PREFIX,
        status=status,
        config=RunConfig(max_concurrent_stories=3, **config),
        milestone_id=milestone_id,
    )


def recorded(rig: Rig, run: Run) -> Run:
    rig.records.runs[run.id] = run
    return run


def a_holder(key: str, run_id: str = OTHER_RUN) -> ClaimHolder:
    return ClaimHolder(key=key, run_id=run_id, pid=4242, host="box", heartbeat_at=NOW - timedelta(seconds=12.9))


def driven(what: str) -> str:
    return f"{what} is being driven by run {OTHER_RUN} (pid 4242 on box, heartbeat 12s ago); wait for it, or `unlit pause {OTHER_RUN}`"


def edges(census: Census) -> list[tuple[str, list[str]]]:
    return [(story.id, story.blocked_by) for story in census.stories]


def wave_ids(levels: list[list[PlannedStory]]) -> list[list[str]]:
    return [[planned.story.id for planned in level] for level in levels]


def lookup(branch: str) -> tuple[str, Path, str]:
    return ("ref_exists", ROOT, f"refs/heads/{branch}")


def two_milestone_threes(rig: Rig) -> None:
    seed_milestone(rig.board.board, 901, "Milestone 3: integration")


def a_sibling_cycle(rig: Rig) -> None:
    seed_story(rig.board.board, MILESTONE, 2, blocked_by=[a_plan_id(3)])
    seed_story(rig.board.board, MILESTONE, 3, blocked_by=[a_plan_id(2)])


def test_a_fresh_run_refreshes_git_once_after_every_refusal_then_builds_its_record():
    rig = a_seeded_rig()

    pre = rig.fresh()

    assert (
        pre.root, pre.resumed, pre.milestone_card.id, pre.run_id, pre.run_record,
        (pre.base_branch, pre.branch_prefix, pre.max_concurrent), pre.keys, rig.behind(),
    ) == (
        ROOT, None, MILESTONE, mint_run_id(MILESTONE, NOW),
        Run(
            id=mint_run_id(MILESTONE, NOW), workflow="milestone", repo_dir=ROOT, base_branch="main", branch_prefix=PREFIX,
            status="started", started_at=NOW, config=RunConfig(max_concurrent_stories=1), milestone_id=MILESTONE,
        ),
        ("main", PREFIX, 1),
        [f"card:{MILESTONE}", f"card:{a_plan_id(11)}", f"card:{a_plan_id(12)}", f"branch:{PREFIX}-integrate"],
        (REFRESHED, [], 1),
    )


def test_a_fresh_run_records_the_suite_and_the_opt_out():
    rig = a_seeded_rig()

    pre = rig.fresh(commands=("x",), allow_no_verification=True)
    default = rig.fresh()

    assert (pre.run_record.config, default.run_record.config) == (
        RunConfig(max_concurrent_stories=1, verify=["x"], allow_no_verification=True),
        RunConfig(max_concurrent_stories=1),
    )


def test_a_fresh_run_records_the_launcher_and_its_warning():
    rig = a_seeded_rig()

    fallback = rig.fresh(launcher="direct", isolation_warning=FALLBACK_WARNING)
    isolated = rig.fresh(launcher="bwrap")
    default = rig.fresh()

    assert (fallback.run_record.config, isolated.run_record.config, default.run_record.config) == (
        RunConfig(max_concurrent_stories=1, launcher="direct", isolation_warning=FALLBACK_WARNING),
        RunConfig(max_concurrent_stories=1, launcher="bwrap"),
        RunConfig(max_concurrent_stories=1),
    )


def test_a_fresh_run_records_its_harness_timeouts_and_ignores_an_override():
    rig = a_seeded_rig()

    pre = rig.fresh(harness_timeout=600.0, harness_timeouts={"review": 900.0}, harness_override=(1.0, {"plan": 2.0}))

    assert (pre.run_record.config.harness_timeout, pre.run_record.config.harness_timeouts) == (600.0, {"review": 900.0})


def test_a_fresh_run_records_its_limit_wait():
    assert a_seeded_rig().fresh(max_limit_wait_hours=6.0).run_record.config.max_limit_wait_hours == 6.0


def test_a_resume_keeps_the_recorded_limit_wait():
    rig = a_seeded_rig()
    recorded(rig, a_recorded_run(max_limit_wait_hours=2.0))

    pre = rig.resume(max_limit_wait_hours=6.0)

    assert pre.run_record.config.max_limit_wait_hours == 2.0


def test_a_fresh_run_records_its_checker():
    rig = a_seeded_rig()

    pre = rig.fresh(checks=CHECK)
    default = rig.fresh()

    assert (pre.run_record.config.check, default.run_record.config.check) == (CHECK, None)


def test_a_resume_keeps_the_recorded_checker():
    rig = a_seeded_rig()
    recorded(rig, a_recorded_run(check=CHECK))

    given = rig.resume(checks=OTHER)
    omitted = rig.resume()

    assert (given.run_record.config.check, omitted.run_record.config.check) == (CHECK, CHECK)


def test_a_resume_of_a_run_without_a_checker_stays_without_one():
    rig = a_seeded_rig()
    recorded(rig, a_recorded_run())

    pre = rig.resume(checks=CHECK)

    assert pre.run_record.config.check is None
    assert "check" not in pre.run_record.model_dump(mode="json", exclude={"stories"})["config"]


def test_a_fresh_run_records_its_task_edits():
    rig = a_seeded_rig()

    pre = rig.fresh(task_edits=EDITS)
    default = rig.fresh()

    assert (pre.run_record.config.task_edits, default.run_record.config.task_edits) == (EDITS, None)
    assert "task_edits" not in default.run_record.model_dump(mode="json", exclude={"stories"})["config"]


def test_a_resume_keeps_the_recorded_task_edits():
    rig = a_seeded_rig()
    recorded(rig, a_recorded_run(task_edits=EDITS))

    given = rig.resume(task_edits=OTHER_EDITS)
    omitted = rig.resume()

    assert (given.run_record.config.task_edits, omitted.run_record.config.task_edits) == (EDITS, EDITS)


def test_a_resume_of_a_run_without_task_edits_stays_without_them():
    rig = a_seeded_rig()
    recorded(rig, a_recorded_run())

    pre = rig.resume(task_edits=EDITS)

    assert pre.run_record.config.task_edits is None
    assert "task_edits" not in pre.run_record.model_dump(mode="json", exclude={"stories"})["config"]


def test_a_resume_with_a_launcher_and_a_harness_override_keeps_the_recorded_checker():
    rig = a_seeded_rig()
    recorded(rig, a_recorded_run(check=CHECK))

    pre = rig.resume(
        checks=OTHER, launcher="bwrap", isolation_warning=FALLBACK_WARNING, commands=["uv run pytest -q"],
        harness_override=(None, {"implement": 1200.0}),
    )

    assert (pre.run_record.config.check, pre.run_record.config.launcher, pre.run_record.config.harness_timeouts) == (
        CHECK, "bwrap", {"implement": 1200.0},
    )


def test_a_fresh_run_of_an_empty_milestone_plans_nothing_and_claims_the_milestone_and_its_integration_branch():
    rig = a_rig()
    seed_milestone(rig.board.board)

    pre = rig.fresh()

    assert (pre.plan, pre.levels, pre.tips, pre.keys, pre.run_record.milestone_id, rig.behind()) == (
        Census(MILESTONE_TITLE, []), [], [], [f"card:{MILESTONE}", f"branch:{PREFIX}-integrate"], MILESTONE,
        (REFRESHED, [], 1),
    )


@pytest.mark.parametrize("key, message", [
    pytest.param(f"card:{MILESTONE}", driven(f"card {MILESTONE}"), id="a live claim on the milestone card"),
    pytest.param(f"card:{a_plan_id(12)}", driven(f"card {a_plan_id(12)}"), id="a live claim on a remaining subtask"),
    pytest.param(f"branch:{PREFIX}-integrate", driven(f"branch {PREFIX}-integrate"),
                 id="a live claim on the integration branch"),
])
def test_a_live_claim_refuses_before_git_naming_its_holder(key, message):
    rig = a_seeded_rig()
    rig.records.claims = (a_holder(key),)

    with pytest.raises(ClaimedError) as raised:
        rig.fresh()

    assert (raised.value.key, raised.value.run_id, str(raised.value), rig.behind()) == (key, OTHER_RUN, message, ([], [], 1))


def test_a_live_claim_on_a_done_subtask_does_not_refuse_a_fresh_run():
    rig = a_seeded_rig()
    rig.board.board.set_status(a_plan_id(11), "done")
    rig.records.claims = (a_holder(f"card:{a_plan_id(11)}"),)

    pre = rig.fresh()

    assert (pre.keys, rig.steps.journal) == (
        [f"card:{MILESTONE}", f"card:{a_plan_id(12)}", f"branch:{PREFIX}-integrate"], REFRESHED,
    )


def test_a_misshapen_milestone_is_refused_leaving_nothing_behind():
    rig = a_seeded_rig()
    seed_misshapen_story(rig.board.board, MILESTONE, 2, "unchained")
    rig.records.claims = (a_holder(f"card:{MILESTONE}"),)

    with pytest.raises(CardShapeError) as raised:
        rig.fresh()

    assert (str(raised.value), rig.behind()) == (
        shape_refusal(MILESTONE, MILESTONE_TITLE, shape_problem(2, "unchained")), ([], [], 0),
    )


def test_a_sibling_cycle_is_refused_before_a_misshapen_story():
    rig = a_seeded_rig()
    a_sibling_cycle(rig)
    seed_misshapen_story(rig.board.board, MILESTONE, 4, "unchained")

    with pytest.raises(CensusOrderError, match="could not be ordered"):
        rig.fresh()

    assert rig.behind() == ([], [], 0)


def test_a_resumed_milestone_run_is_refused_when_its_milestone_became_misshapen():
    rig = a_seeded_rig()
    loaded = recorded(rig, a_recorded_run())
    seed_misshapen_story(rig.board.board, MILESTONE, 2, "deep card")

    with pytest.raises(CardShapeError) as raised:
        rig.resume()

    assert (str(raised.value), rig.behind(), loaded.status) == (
        shape_refusal(MILESTONE, MILESTONE_TITLE, shape_problem(2, "deep card")), ([], [], 0), "escalated",
    )


def test_an_out_of_play_misshapen_story_is_not_judged():
    rig = a_seeded_rig()
    story, _chain = seed_story(rig.board.board, MILESTONE, 2, status="canceled")
    rig.board.board.add_card("Story 2 subtask 2", parent_id=story, card_id=a_plan_id(22))

    pre = rig.fresh()

    assert (pre.run_id, rig.behind()) == (mint_run_id(MILESTONE, NOW), (REFRESHED, [], 1))


@pytest.mark.parametrize("arrange, act, error, match", [
    pytest.param(lambda rig: None, lambda rig: rig.fresh("Milestone 9"), MilestoneNotFoundError,
                 "no milestone card matching", id="an unknown milestone"),
    pytest.param(two_milestone_threes, lambda rig: rig.fresh("Milestone 3"), MilestoneNotFoundError,
                 "ambiguous milestone", id="an ambiguous needle"),
    pytest.param(a_sibling_cycle, lambda rig: rig.fresh(), CensusOrderError, "could not be ordered",
                 id="a sibling cycle"),
    pytest.param(lambda rig: setattr(rig.board, "down", True), lambda rig: rig.fresh(), BoardError, "the board is down",
                 id="the board down"),
    pytest.param(lambda rig: None, lambda rig: rig.resume(), UnknownRunError, "is not in the projection",
                 id="a resume of an unknown run"),
    pytest.param(lambda rig: recorded(rig, a_recorded_run(status="done")), lambda rig: rig.resume(), NotResumableError,
                 "finished", id="a resume of a finished run"),
    pytest.param(lambda rig: recorded(rig, a_recorded_run(milestone_id=a_plan_id(902))), lambda rig: rig.resume(),
                 NotResumableError, "no root card on the board has that id", id="a resume whose milestone left the board"),
])
def test_a_refusal_leaves_nothing_behind(arrange, act, error, match):
    rig = a_seeded_rig()
    arrange(rig)

    with pytest.raises(error, match=match):
        act(rig)

    assert rig.behind() == ([], [], 0)


@pytest.mark.parametrize("milestone, overrides, match", [
    pytest.param(None, {}, "needs milestone", id="no milestone"),
    pytest.param(MILESTONE, {"base_branch": None}, "needs base_branch", id="no base branch"),
    pytest.param(MILESTONE, {"branch_prefix": None}, "needs branch_prefix", id="no branch prefix"),
    pytest.param(None, {"base_branch": None}, "needs milestone, base_branch", id="two missing, both named"),
    pytest.param(MILESTONE, {"root": Path("repo")}, "needs an absolute root", id="a relative root"),
])
def test_a_fresh_run_missing_an_input_or_with_a_relative_root_is_refused_before_anything(milestone, overrides, match):
    rig = a_seeded_rig()

    with pytest.raises(ValueError, match=match):
        rig.fresh(milestone, **overrides)

    assert (rig.behind(), rig.board.board.calls) == (([], [], 0), [])


@pytest.mark.parametrize("failure", [
    pytest.param(WorkflowStepError("fatal: unable to access 'https://example.invalid/repo.git/'"), id="a git failure"),
    pytest.param(RepositoryBusyError("/w/repo", "the git lock of /w/repo is held by another holder"), id="a busy lock"),
])
def test_a_failed_refresh_propagates_with_no_clock_read_and_no_record(failure):
    rig = a_seeded_rig()
    rig.steps.refreshed = failure

    with pytest.raises(type(failure)) as raised:
        rig.fresh()

    assert (raised.value is failure, rig.behind()) == (True, (REFRESHED, [], 0))


def test_a_resume_refreshes_no_git_and_takes_its_base_prefix_and_bound_from_the_record():
    rig = a_seeded_rig()
    loaded = recorded(rig, a_recorded_run())

    pre = rig.resume()

    assert (
        pre.run_id, pre.base_branch, pre.branch_prefix, pre.max_concurrent, pre.resumed is loaded,
        pre.run_record.status, pre.run_record.milestone_id, rig.behind(),
    ) == (RESUME_RUN_ID, "main", PREFIX, 3, True, "started", MILESTONE, ([], [], 0))


def test_a_resume_keeps_its_recorded_stacked_base_and_ignores_the_passed_inputs():
    rig = a_seeded_rig()
    recorded(rig, a_recorded_run(base_branch="pstack-integrate"))

    pre = rig.resume("Milestone 9", base_branch="main", branch_prefix="zz", max_concurrent=9)

    assert (pre.base_branch, pre.branch_prefix, pre.max_concurrent, pre.milestone_card.id) == (
        "pstack-integrate", PREFIX, 3, MILESTONE,
    )


def test_a_resume_writes_the_passed_suite_into_the_record():
    rig = a_seeded_rig()
    recorded(rig, a_recorded_run(verify=["old"]))

    pre = rig.resume(commands=("new",), allow_no_verification=True)

    assert (pre.run_record.config, pre.max_concurrent) == (
        RunConfig(max_concurrent_stories=3, verify=["new"], allow_no_verification=True), 3,
    )


def test_a_resume_applies_a_passed_launcher_and_keeps_the_record_otherwise():
    rig = a_seeded_rig()
    recorded(rig, a_recorded_run(launcher="direct", isolation_warning=FALLBACK_WARNING))

    kept = rig.resume()
    replaced = rig.resume(launcher="unshare", isolation_warning=None)

    assert ((kept.run_record.config.launcher, kept.run_record.config.isolation_warning), replaced.run_record.config) == (
        ("direct", FALLBACK_WARNING), RunConfig(max_concurrent_stories=3, launcher="unshare"),
    )


def test_a_resume_with_a_harness_override_replaces_both_timeouts_and_leaves_the_loaded_run_unchanged():
    rig = a_seeded_rig()
    loaded = recorded(rig, a_recorded_run(harness_timeout=600.0, harness_timeouts={"review": 900.0}))
    before = loaded.model_copy(deep=True)

    pre = rig.resume(harness_override=(None, {"implement": 1200.0}))

    assert (
        pre.run_record.config.harness_timeout, pre.run_record.config.harness_timeouts, pre.resumed is loaded,
        loaded == before,
    ) == (None, {"implement": 1200.0}, True, True)


def test_a_resume_stamps_the_milestone_on_a_run_recorded_without_one():
    rig = a_seeded_rig()
    recorded(rig, a_recorded_run(milestone_id=None))

    pre = rig.resume()

    assert (pre.run_record.milestone_id, pre.resumed.milestone_id) == (MILESTONE, None)


def test_a_resume_is_not_refused_by_its_own_claims():
    rig = a_seeded_rig()
    recorded(rig, a_recorded_run())
    rig.records.claims = (a_holder(f"card:{a_plan_id(11)}", run_id=RESUME_RUN_ID),)

    assert rig.resume().run_id == RESUME_RUN_ID


def test_a_resume_is_refused_by_another_live_runs_claim():
    rig = a_seeded_rig()
    loaded = recorded(rig, a_recorded_run())
    rig.records.claims = (a_holder(f"card:{a_plan_id(11)}"),)

    with pytest.raises(ClaimedError) as raised:
        rig.resume()

    assert (raised.value.key, raised.value.run_id, rig.behind(), rig.records.runs[RESUME_RUN_ID] is loaded) == (
        f"card:{a_plan_id(11)}", OTHER_RUN, ([], [], 1), True,
    )


def test_a_resumed_run_without_a_story_keeps_the_whole_milestone_plan():
    rig = a_rig()
    seed_milestone(rig.board.board)
    seed_story(rig.board.board, MILESTONE, 1)
    seed_story(rig.board.board, MILESTONE, 2)
    recorded(rig, a_recorded_run())

    pre = rig.resume()

    assert (edges(pre.plan), pre.keys, pre.run_record.config.story_id, rig.steps.journal) == (
        [(a_plan_id(1), []), (a_plan_id(2), [])],
        [f"card:{MILESTONE}", f"card:{a_plan_id(11)}", f"card:{a_plan_id(21)}", f"branch:{PREFIX}-integrate"],
        None,
        [],
    )


def test_a_resumed_story_run_cuts_its_plan_to_the_recorded_story():
    rig = a_rig()
    board = rig.board.board
    seed_milestone(board)
    blocker, (_b1, b2) = seed_story(board, MILESTONE, 1, subtasks=2, status="done")
    story, (s1, s2) = seed_story(board, MILESTONE, 2, subtasks=2, blocked_by=[blocker])
    seed_story(board, MILESTONE, 3)
    tip = branch_of(board, b2)
    rig.steps.refs[f"refs/heads/{tip}"] = True
    loaded = recorded(rig, a_recorded_run(story_id=story))

    pre = rig.resume()

    assert (
        edges(pre.plan), wave_ids(pre.levels), pre.levels[0][0].bases[s1], pre.tips, pre.keys, pre.run_id,
        pre.resumed is loaded, pre.run_record.config.story_id, (pre.run_record.status, pre.run_record.milestone_id),
        rig.behind(),
    ) == (
        [(blocker, []), (story, [blocker])],
        [[story]],
        tip,
        [{"story": story, "tip": branch_of(board, s2)}],
        [
            f"card:{MILESTONE}", f"card:{story}", f"card:{s1}", f"card:{s2}",
            f"branch:{branch_of(board, s1)}", f"branch:{branch_of(board, s2)}",
        ],
        RESUME_RUN_ID,
        True,
        story,
        ("started", MILESTONE),
        ([lookup(tip)], [], 0),
    )


def test_a_resumed_story_run_writes_the_passed_suite_and_keeps_its_story():
    rig = a_rig()
    seed_milestone(rig.board.board)
    story, _subtasks = seed_story(rig.board.board, MILESTONE, 1)
    recorded(rig, a_recorded_run(story_id=story, verify=["old"]))

    pre = rig.resume(commands=["new"], allow_no_verification=False)

    assert pre.run_record.config == RunConfig(max_concurrent_stories=3, story_id=story, verify=["new"])


def test_a_resumed_story_run_roots_on_the_base_when_its_blockers_tip_is_gone():
    rig = a_rig()
    board = rig.board.board
    seed_milestone(board)
    blocker, (b1,) = seed_story(board, MILESTONE, 1, status="done")
    story, (s1,) = seed_story(board, MILESTONE, 2, blocked_by=[blocker])
    rig.steps.refs[f"refs/heads/{branch_of(board, b1)}"] = False
    recorded(rig, a_recorded_run(story_id=story))

    pre = rig.resume()

    assert (edges(pre.plan), pre.levels[0][0].bases[s1]) == ([(story, [])], "main")


@pytest.mark.parametrize("story", [
    pytest.param(a_plan_id(0xDEAD), id="deleted"),
    pytest.param(a_plan_id(5), id="reparented"),
])
def test_a_resumed_story_run_whose_story_left_the_milestone_is_not_resumable(story):
    rig = a_seeded_rig()
    seed_story(rig.board.board, seed_milestone(rig.board.board, 901, "Milestone 4: elsewhere"), 5)
    loaded = recorded(rig, a_recorded_run(story_id=story))

    with pytest.raises(NotResumableError) as raised:
        rig.resume()

    assert (str(raised.value), rig.behind(), loaded.status) == (
        f"run {RESUME_RUN_ID!r} runs story {story}, and milestone {MILESTONE} has no story card with that id",
        ([], [], 0),
        "escalated",
    )


def test_a_resumed_story_run_whose_blocker_was_reopened_is_refused_before_git():
    rig = a_rig()
    seed_milestone(rig.board.board)
    blocker, _chain = seed_story(rig.board.board, MILESTONE, 1, status="started")
    story, _subtasks = seed_story(rig.board.board, MILESTONE, 2, blocked_by=[blocker])
    recorded(rig, a_recorded_run(story_id=story))

    with pytest.raises(StoryBlockedError) as raised:
        rig.resume()

    assert (raised.value.story_id, raised.value.blockers, rig.behind()) == (story, (blocker,), ([], [], 0))


def test_a_resumed_story_run_whose_story_was_canceled_plans_nothing_and_claims_only_its_cards():
    rig = a_rig()
    seed_milestone(rig.board.board)
    story, _subtasks = seed_story(rig.board.board, MILESTONE, 1, status="canceled")
    seed_story(rig.board.board, MILESTONE, 2)
    recorded(rig, a_recorded_run(story_id=story))

    pre = rig.resume()

    assert (pre.plan, pre.levels, pre.tips, pre.keys, rig.behind()) == (
        Census(MILESTONE_TITLE, []), [], [], [f"card:{MILESTONE}", f"card:{story}"], ([], [], 0),
    )


def test_a_resumed_story_run_judges_only_its_story():
    rig = a_rig()
    board = rig.board.board
    seed_milestone(board)
    story, (s1,) = seed_story(board, MILESTONE, 1)
    seed_misshapen_story(board, MILESTONE, 2, "unchained")
    recorded(rig, a_recorded_run(story_id=story))

    pre = rig.resume()

    assert (edges(pre.plan), pre.keys, rig.behind()) == (
        [(story, [])],
        [f"card:{MILESTONE}", f"card:{story}", f"card:{s1}", f"branch:{branch_of(board, s1)}"],
        ([], [], 0),
    )


def test_a_resumed_story_run_is_refused_for_its_own_story_alone():
    rig = a_rig()
    board = rig.board.board
    seed_milestone(board)
    seed_misshapen_story(board, MILESTONE, 1, "no subtask")
    story = seed_misshapen_story(board, MILESTONE, 2, "unchained")
    loaded = recorded(rig, a_recorded_run(story_id=story))

    with pytest.raises(CardShapeError) as raised:
        rig.resume()

    assert (str(raised.value), rig.behind(), loaded.status) == (
        shape_refusal(MILESTONE, MILESTONE_TITLE, shape_problem(2, "unchained")), ([], [], 0), "escalated",
    )


def test_a_resumed_story_run_is_refused_for_its_shape_before_an_open_blocker():
    rig = a_rig()
    board = rig.board.board
    seed_milestone(board)
    blocker, _chain = seed_story(board, MILESTONE, 1, status="started")
    story = seed_misshapen_story(board, MILESTONE, 2, "deep card", blocked_by=[blocker])
    recorded(rig, a_recorded_run(story_id=story))

    with pytest.raises(CardShapeError) as raised:
        rig.resume()

    assert (str(raised.value), rig.behind()) == (
        shape_refusal(MILESTONE, MILESTONE_TITLE, shape_problem(2, "deep card")), ([], [], 0),
    )


@pytest.mark.parametrize("story, override, timeouts", [
    pytest.param(False, None, (600.0, {"review": 900.0}), id="milestone-kept"),
    pytest.param(False, (None, {"implement": 1200.0}), (None, {"implement": 1200.0}), id="milestone-replaced"),
    pytest.param(True, None, (600.0, {"review": 900.0}), id="story-kept"),
    pytest.param(True, (None, {"implement": 1200.0}), (None, {"implement": 1200.0}), id="story-replaced"),
])
def test_a_resume_keeps_or_replaces_the_recorded_harness_timeouts(story, override, timeouts):
    rig = a_rig()
    seed_milestone(rig.board.board)
    story_id, _subtasks = seed_story(rig.board.board, MILESTONE, 1)
    recorded(rig, a_recorded_run(story_id=story_id if story else None, harness_timeout=600.0,
                                 harness_timeouts={"review": 900.0}))

    pre = rig.resume(harness_override=override)

    assert (pre.run_record.config.harness_timeout, pre.run_record.config.harness_timeouts) == timeouts
