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
    seed_story,
)
from tests.modules.runs.builders import a_plan_id
from unlit.modules.runs.application.logic.claim_keys import story_claims
from unlit.modules.runs.application.logic.run_id import mint_run_id
from unlit.modules.runs.application.logic.stack_geometry import story_root
from unlit.modules.runs.application.logic.story_doneness import remaining_subtasks
from unlit.modules.runs.application.services.repository_upkeep_service import RepositoryUpkeepService
from unlit.modules.runs.application.services.story_census_service import StoryCensusService
from unlit.modules.runs.application.services.story_preflight_service import StoryPreflightService
from unlit.modules.runs.domain.census import Census
from unlit.modules.runs.domain.claims import ClaimHolder
from unlit.modules.runs.domain.errors import (
    BoardError,
    CensusOrderError,
    ClaimedError,
    RepositoryBusyError,
    StoryNotFoundError,
    WorkflowStepError,
)
from unlit.modules.runs.domain.models import Run, RunConfig
from unlit.modules.runs.domain.preflight import MilestonePreflight
from unlit.modules.runs.domain.resume import MILESTONE_WORKFLOW
from unlit.modules.runs.domain.stack import RootPlan
from unlit.modules.runs.domain.supervisor_plan import PlannedStory

ROOT = Path("/w/repo")
NOW = datetime(2026, 9, 30, 8, 0, 30, tzinfo=UTC)
OTHER_RUN = "20260930T075900Z-0000beef"
FALLBACK_WARNING = "isolation unavailable: bwrap not found; running direct"
REFRESHED = [("refresh_repository", ROOT)]
STORY = a_plan_id(1)


@dataclass
class Rig:
    board: FakeRunsBoard
    records: FakeRunRecords
    steps: FakeWorkflowSteps
    clock: FakeClock

    def service(self) -> StoryPreflightService:
        return StoryPreflightService(
            self.records,
            self.board,
            self.clock,
            RepositoryUpkeepService(self.steps),
            StoryCensusService(self.steps),
        )

    def run(self, story: str = STORY, **overrides: object) -> MilestonePreflight:
        given: dict[str, object] = {"root": ROOT, "base_branch": "main", "branch_prefix": PREFIX}
        given.update(overrides)
        return self.service().preflight(story, **given)

    def behind(self) -> tuple[list[tuple], list[tuple], int]:
        return self.steps.journal, self.records.journal, self.clock.reads

    def lookups(self) -> list[tuple]:
        return [entry for entry in self.steps.journal if entry[0] == "ref_exists"]

    def script_tip(self, card_id: str, present: bool = True) -> str:
        branch = branch_of(self.board.board, card_id)
        self.steps.refs[f"refs/heads/{branch}"] = present
        return branch


def a_rig() -> Rig:
    rig = Rig(FakeRunsBoard(), FakeRunRecords(), FakeWorkflowSteps(), FakeClock(NOW))
    seed_milestone(rig.board.board)
    return rig


def a_seeded_rig() -> Rig:
    rig = a_rig()
    seed_story(rig.board.board, MILESTONE, 1, subtasks=2)
    return rig


def a_holder(key: str, run_id: str = OTHER_RUN) -> ClaimHolder:
    return ClaimHolder(key=key, run_id=run_id, pid=4242, host="box", heartbeat_at=NOW - timedelta(seconds=12.9))


def edges(census: Census) -> list[tuple[str, list[str]]]:
    return [(story.id, story.blocked_by) for story in census.stories]


def wave_ids(levels: list[list[PlannedStory]]) -> list[list[str]]:
    return [[planned.story.id for planned in level] for level in levels]


def lookup(branch: str) -> tuple[str, Path, str]:
    return ("ref_exists", ROOT, f"refs/heads/{branch}")


def root_of(pre: MilestonePreflight, story: str) -> RootPlan:
    by_id = {each.id: each for each in pre.plan.stories}
    return story_root(by_id[story], by_id, PREFIX, "main")


def test_a_story_selected_by_its_exact_id_is_planned_as_a_one_story_milestone_run():
    rig = a_seeded_rig()

    pre = rig.run(STORY)

    assert (
        pre.root, pre.resumed, pre.milestone_card.id, pre.plan.milestone_title, pre.plan.stories[-1].id, pre.run_id,
        pre.run_record, (pre.base_branch, pre.branch_prefix, pre.max_concurrent),
    ) == (
        ROOT, None, MILESTONE, MILESTONE_TITLE, STORY, mint_run_id(STORY, NOW),
        Run(
            id=mint_run_id(STORY, NOW), workflow=MILESTONE_WORKFLOW, repo_dir=ROOT, base_branch="main",
            branch_prefix=PREFIX, status="started", started_at=NOW,
            config=RunConfig(max_concurrent_stories=1, story_id=STORY), milestone_id=MILESTONE,
        ),
        ("main", PREFIX, 1),
    )


@pytest.mark.parametrize("needle", [
    pytest.param("cols", id="a piece of the title"),
    pytest.param("  COLS  ", id="a piece in another case with spaces around it"),
    pytest.param("story 1: COLS", id="the whole title in another case"),
])
def test_a_story_selected_by_its_title_is_the_same_story(needle):
    rig = a_seeded_rig()
    rig.board.board.cards[STORY].title = "Story 1: cols"
    seed_story(rig.board.board, MILESTONE, 2)

    pre = rig.run(needle)

    assert (pre.run_record.config.story_id, pre.plan.stories[-1].id, pre.run_id) == (
        STORY, STORY, mint_run_id(STORY, NOW),
    )


@pytest.mark.parametrize("needle, match", [
    pytest.param("Story", "ambiguous story", id="an ambiguous needle"),
    pytest.param(MILESTONE, "is a milestone, not a story", id="a milestone id"),
    pytest.param(a_plan_id(11), "is a subtask, not a story", id="a subtask id"),
    pytest.param("Story 9", "no story card matching", id="no story at all"),
])
def test_a_needle_that_is_not_one_story_is_refused_leaving_nothing_behind(needle, match):
    rig = a_seeded_rig()
    seed_story(rig.board.board, MILESTONE, 2)

    with pytest.raises(StoryNotFoundError, match=match):
        rig.run(needle)

    assert rig.behind() == ([], [], 0)


def test_a_blocker_cycle_elsewhere_in_the_milestone_is_refused_leaving_nothing_behind():
    rig = a_seeded_rig()
    seed_story(rig.board.board, MILESTONE, 2, blocked_by=[a_plan_id(3)])
    seed_story(rig.board.board, MILESTONE, 3, blocked_by=[a_plan_id(2)])

    with pytest.raises(CensusOrderError, match="could not be ordered"):
        rig.run(STORY)

    assert rig.behind() == ([], [], 0)


def test_a_story_run_records_the_suite_and_the_opt_out():
    rig = a_seeded_rig()

    pre = rig.run(commands=("x",), allow_no_verification=True)
    default = rig.run()

    assert (pre.run_record.config, default.run_record.config) == (
        RunConfig(max_concurrent_stories=1, story_id=STORY, verify=["x"], allow_no_verification=True),
        RunConfig(max_concurrent_stories=1, story_id=STORY),
    )


def test_a_story_run_records_the_launcher_and_its_warning():
    rig = a_seeded_rig()

    fallback = rig.run(launcher="direct", isolation_warning=FALLBACK_WARNING)
    isolated = rig.run(launcher="bwrap")
    default = rig.run()

    assert (fallback.run_record.config, isolated.run_record.config, default.run_record.config) == (
        RunConfig(max_concurrent_stories=1, story_id=STORY, launcher="direct", isolation_warning=FALLBACK_WARNING),
        RunConfig(max_concurrent_stories=1, story_id=STORY, launcher="bwrap"),
        RunConfig(max_concurrent_stories=1, story_id=STORY),
    )


def test_a_story_run_records_its_harness_timeouts():
    rig = a_seeded_rig()

    pre = rig.run(harness_timeout=600.0, harness_timeouts={"review": 900.0})
    default = rig.run()

    assert (
        (pre.run_record.config.harness_timeout, pre.run_record.config.harness_timeouts),
        (default.run_record.config.harness_timeout, default.run_record.config.harness_timeouts),
    ) == ((600.0, {"review": 900.0}), (None, {}))


def test_the_plan_levels_and_tips_are_cut_to_the_selected_story():
    rig = a_rig()
    board = rig.board.board
    seed_story(board, MILESTONE, 1)
    story, (s1, s2) = seed_story(board, MILESTONE, 2, subtasks=2)
    seed_story(board, MILESTONE, 3)

    pre = rig.run(story)

    assert (
        edges(pre.plan), wave_ids(pre.levels), [each.id for each in remaining_subtasks(pre.levels[0][0].story)],
        pre.tips,
    ) == (
        [(story, [])], [[story]], [s1, s2], [{"story": story, "tip": branch_of(board, s2)}],
    )


def test_a_story_with_no_blockers_roots_its_first_subtask_on_the_base_branch():
    rig = a_seeded_rig()
    s1, s2 = a_plan_id(11), a_plan_id(12)

    pre = rig.run()

    assert (root_of(pre, STORY), pre.levels[0][0].bases[s1], pre.levels[0][0].bases[s2]) == (
        RootPlan("base", "main", ()), "main", branch_of(rig.board.board, s1),
    )


@pytest.mark.parametrize("status, subtask_status", [
    pytest.param("done", "done", id="done/done"),
    pytest.param("merged", "merged", id="merged/merged"),
    pytest.param("todo", "done", id="todo/done"),
])
def test_a_finished_story_has_nothing_to_run_and_claims_only_its_cards(status, subtask_status):
    rig = a_rig()
    story, _subtasks = seed_story(
        rig.board.board, MILESTONE, 1, subtasks=2, status=status, subtask_status=subtask_status,
    )

    pre = rig.run(story)

    assert (pre.levels, [each.id for each in pre.plan.stories], pre.keys, rig.behind()) == (
        [], [story], [f"card:{MILESTONE}", f"card:{story}"], (REFRESHED, [], 1),
    )


@pytest.mark.parametrize("status", ["canceled", "archived"])
def test_an_out_of_play_story_plans_nothing_and_still_records_its_story(status):
    rig = a_rig()
    story, _subtasks = seed_story(rig.board.board, MILESTONE, 1, status=status)
    seed_story(rig.board.board, MILESTONE, 2)

    pre = rig.run(story)

    assert (pre.plan, pre.levels, pre.tips, pre.keys, pre.run_record.config.story_id, rig.behind()) == (
        Census(MILESTONE_TITLE, []), [], [], [f"card:{MILESTONE}", f"card:{story}"], story, (REFRESHED, [], 1),
    )


def test_the_keys_are_the_story_claims_and_never_the_integration_branch():
    rig = a_seeded_rig()
    board = rig.board.board
    s1, s2 = a_plan_id(11), a_plan_id(12)

    pre = rig.run()

    assert (
        pre.keys, pre.keys == story_claims(MILESTONE, pre.plan.stories[-1], PREFIX), f"branch:{PREFIX}-integrate" in pre.keys,
    ) == (
        [
            f"card:{MILESTONE}", f"card:{STORY}", f"card:{s1}", f"card:{s2}",
            f"branch:{branch_of(board, s1)}", f"branch:{branch_of(board, s2)}",
        ],
        True,
        False,
    )


@pytest.mark.parametrize("key_of", [
    pytest.param(lambda board: f"card:{MILESTONE}", id="the milestone card"),
    pytest.param(lambda board: f"card:{a_plan_id(12)}", id="a subtask card"),
    pytest.param(lambda board: f"branch:{branch_of(board, a_plan_id(11))}", id="a subtask branch"),
])
def test_a_live_claim_on_one_of_its_keys_refuses_before_git_naming_its_holder(key_of):
    rig = a_seeded_rig()
    key = key_of(rig.board.board)
    rig.records.claims = (a_holder(key),)

    with pytest.raises(ClaimedError) as raised:
        rig.run()

    assert (raised.value.key, raised.value.run_id, rig.behind()) == (key, OTHER_RUN, ([], [], 1))


def test_a_live_claim_on_a_sibling_storys_cards_does_not_refuse_the_story():
    rig = a_seeded_rig()
    sibling, (t1,) = seed_story(rig.board.board, MILESTONE, 2)
    rig.records.claims = (
        a_holder(f"card:{sibling}"), a_holder(f"card:{t1}"), a_holder(f"branch:{PREFIX}-integrate"),
    )

    pre = rig.run()

    assert (pre.run_id, rig.behind()) == (mint_run_id(STORY, NOW), (REFRESHED, [], 1))


def test_a_story_run_refreshes_git_once_after_every_refusal_then_builds_its_record():
    rig = a_seeded_rig()

    pre = rig.run()

    assert (pre.run_record.started_at, pre.run_record.status, rig.behind()) == (NOW, "started", (REFRESHED, [], 1))


@pytest.mark.parametrize("failure", [
    pytest.param(WorkflowStepError("fatal: unable to access 'https://example.invalid/repo.git/'"), id="a git failure"),
    pytest.param(RepositoryBusyError("/w/repo", "the git lock of /w/repo is held by another holder"), id="a busy lock"),
])
def test_a_failed_refresh_propagates_with_no_clock_read_and_no_record(failure):
    rig = a_seeded_rig()
    rig.steps.refreshed = failure

    with pytest.raises(type(failure)) as raised:
        rig.run()

    assert (raised.value is failure, rig.behind()) == (True, (REFRESHED, [], 0))


def test_a_board_that_is_down_is_refused_leaving_nothing_behind():
    rig = a_seeded_rig()
    rig.board.down = True

    with pytest.raises(BoardError, match="the board is down"):
        rig.run()

    assert rig.behind() == ([], [], 0)


def test_a_relative_root_is_refused_before_the_board_is_asked():
    rig = a_seeded_rig()

    with pytest.raises(ValueError, match="needs an absolute root"):
        rig.run(root=Path("repo"))

    assert (rig.behind(), rig.board.board.calls) == (([], [], 0), [])
