from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from pathlib import Path
from types import MappingProxyType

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
from tests.modules.runs.application.services.story_rig import fitting_branches
from tests.modules.runs.builders import a_plan_id
from unlit.modules.runs.application.logic.card_branch import lacks_base
from unlit.modules.runs.application.logic.run_id import mint_run_id
from unlit.modules.runs.application.logic.worktree_path import worktree_for
from unlit.modules.runs.application.services.card_branch_service import CardBranchService
from unlit.modules.runs.application.services.card_preflight_service import CardPreflightService
from unlit.modules.runs.domain.claims import ClaimHolder
from unlit.modules.runs.domain.errors import (
    BoardError,
    CardBranchError,
    CardShapeError,
    ClaimedError,
    ClosedCardError,
    ParentlessCardError,
)
from unlit.modules.runs.domain.models import CheckConfig, Run, RunConfig, StoryRun, SubtaskRun
from unlit.modules.runs.domain.preflight import CardPreflight
from unlit.modules.runs.domain.resume import CARD_WORKFLOW

ROOT = Path("/w/repo")
NOW = datetime(2026, 9, 30, 8, 0, 30, tzinfo=UTC)
OTHER_RUN = "20260930T075900Z-0000beef"
FALLBACK_WARNING = "isolation unavailable: bwrap not found; running direct"
STORY = a_plan_id(1)
SUBTASK = a_plan_id(11)
CHECK = CheckConfig(commands=["uv run pytest -q"], max_fixes=3, protected=["tests/x.py"])
EDITS = {"name": "task", "remove": ["validate_plan"]}
DEEP = a_plan_id(111)
DEEPER = a_plan_id(1111)


@dataclass
class Rig:
    board: FakeRunsBoard
    records: FakeRunRecords
    clock: FakeClock
    branches: CardBranchService = field(default_factory=fitting_branches)

    def service(self) -> CardPreflightService:
        return CardPreflightService(self.records, self.board, self.clock, self.branches)

    def run(self, card_id: str = SUBTASK, **overrides: object) -> CardPreflight:
        given: dict[str, object] = {"root": ROOT, "branch_prefix": PREFIX, "base_branch": "main"}
        given.update(overrides)
        return self.service().preflight(card_id, **given)

    def behind(self) -> tuple[list[tuple], list[tuple[str, ...]], int]:
        return self.records.journal, self.board.board.writes, self.clock.reads

    def shown(self) -> list[str]:
        return [name for name, _held in self.board.board.calls]


def a_rig() -> Rig:
    rig = Rig(FakeRunsBoard(), FakeRunRecords(settled=True), FakeClock(NOW))
    seed_story(rig.board.board, seed_milestone(rig.board.board), 1)
    return rig


def a_holder(key: str, run_id: str = OTHER_RUN) -> ClaimHolder:
    return ClaimHolder(key=key, run_id=run_id, pid=4242, host="box", heartbeat_at=NOW - timedelta(seconds=12.9))


def a_blank_parent(rig: Rig) -> str:
    rig.board.board.cards[SUBTASK].parent_id = ""
    return SUBTASK


def forget_the_parent(rig: Rig) -> None:
    del rig.board.board.cards[STORY]


def forget_the_milestone(rig: Rig) -> None:
    del rig.board.board.cards[MILESTONE]


def a_card_below(rig: Rig) -> str:
    return rig.board.board.add_card("Deep card", parent_id=SUBTASK, card_id=DEEP)


def a_card_two_below(rig: Rig) -> str:
    a_card_below(rig)
    return rig.board.board.add_card("Deeper card", parent_id=DEEP, card_id=DEEPER)


def a_story_with_no_subtask(rig: Rig) -> str:
    story, _chain = seed_story(rig.board.board, MILESTONE, 2, subtasks=0)
    return story


def a_milestone_with_an_empty_parent(rig: Rig) -> str:
    rig.board.board.cards[MILESTONE].parent_id = ""
    return STORY


def story_refusal(card_id: str, title: str) -> str:
    return (
        f'card shape: card "{title}" ({card_id}) is a story of milestone "{MILESTONE_TITLE}" ({MILESTONE}), not a subtask'
        " — `run --card` drives a subtask of a story; run it with `unlit run --story`, or give the card a story for a parent"
    )


def below_refusal(card_id: str, title: str, parent_id: str, parent_title: str) -> str:
    return (
        f'card shape: card "{title}" ({card_id}) sits under subtask "{parent_title}" ({parent_id})'
        " — `run --card` drives a subtask of a story; move the card under a story and run again"
    )


def test_a_card_run_returns_the_run_it_would_record_and_writes_nothing():
    rig = a_rig()
    branch = branch_of(rig.board.board, SUBTASK)
    worktree = worktree_for(ROOT, branch)
    run_id = mint_run_id(SUBTASK, NOW)

    pre = rig.run()

    assert (
        pre.root, pre.card.id, pre.parent.id, pre.branch, pre.worktree, pre.base_branch, pre.claims, pre.run_id,
        pre.run_record, pre.story, pre.subtask, CARD_WORKFLOW, rig.behind(), rig.shown(), rig.board.board.call_dirs,
    ) == (
        ROOT, SUBTASK, STORY, branch, worktree, "main", [f"card:{SUBTASK}"], run_id,
        Run(
            id=run_id, workflow="task", repo_dir=ROOT, base_branch="main", branch_prefix=PREFIX, status="started",
            started_at=NOW, config=RunConfig(),
        ),
        StoryRun(card_id=STORY, title="Story 1", level=0, status="started", tip_branch=branch),
        SubtaskRun(card_id=SUBTASK, branch=branch, base_branch="main", status="started", worktree_path=worktree),
        "task", ([], [], 1), ["show", "show", "show"], [ROOT, ROOT, ROOT],
    )


@pytest.mark.parametrize("arrange", [
    pytest.param(lambda rig: MILESTONE, id="a root card"),
    pytest.param(a_blank_parent, id="a card whose parent id is empty"),
])
def test_a_parentless_card_is_refused_before_its_parent_or_the_clock_is_read(arrange):
    rig = a_rig()
    card_id = arrange(rig)
    title = rig.board.board.cards[card_id].title

    with pytest.raises(ParentlessCardError) as raised:
        rig.run(card_id)

    assert (str(raised.value), rig.behind(), rig.shown()) == (
        f"card {card_id} ({title!r}) has no parent card; `run --card` drives a subtask of a story, and the story is"
        " what every run record is keyed by",
        ([], [], 0),
        ["show"],
    )


@pytest.mark.parametrize("holder_run", [
    pytest.param(OTHER_RUN, id="another run"),
    pytest.param(mint_run_id(SUBTASK, NOW), id="a run with the id this run would mint"),
])
def test_a_card_another_live_run_claims_is_refused_leaving_nothing_written(holder_run):
    rig = a_rig()
    rig.records.claims = (a_holder(f"card:{SUBTASK}", holder_run),)

    with pytest.raises(ClaimedError) as raised:
        rig.run()

    assert (raised.value.key, raised.value.run_id, rig.behind()) == (f"card:{SUBTASK}", holder_run, ([], [], 1))


def test_a_card_run_records_the_suite_and_the_opt_out():
    rig = a_rig()

    pre = rig.run(commands=("a", "b"), allow_no_verification=True)
    default = rig.run()

    assert (pre.run_record.config, default.run_record.config) == (
        RunConfig(verify=["a", "b"], allow_no_verification=True), RunConfig(),
    )


def test_a_card_run_records_the_launcher_and_its_warning():
    rig = a_rig()

    fallback = rig.run(launcher="direct", isolation_warning=FALLBACK_WARNING)
    isolated = rig.run(launcher="unshare")
    default = rig.run()

    assert (fallback.run_record.config, isolated.run_record.config, default.run_record.config) == (
        RunConfig(launcher="direct", isolation_warning=FALLBACK_WARNING), RunConfig(launcher="unshare"), RunConfig(),
    )


def test_a_card_run_records_its_harness_timeouts():
    rig = a_rig()

    pre = rig.run(harness_timeout=900.0, harness_timeouts={"implement": 3600.0})
    default = rig.run()

    assert (
        (pre.run_record.config.harness_timeout, pre.run_record.config.harness_timeouts),
        (default.run_record.config.harness_timeout, default.run_record.config.harness_timeouts),
    ) == ((900.0, {"implement": 3600.0}), (None, {}))


def test_a_card_run_records_its_limit_wait():
    rig = a_rig()

    pre = rig.run(max_limit_wait_hours=6.0)
    default = rig.run()

    assert (pre.run_record.config.max_limit_wait_hours, default.run_record.config.max_limit_wait_hours) == (6.0, 0.0)


def test_a_card_run_records_its_checker():
    rig = a_rig()

    pre = rig.run(checks=CHECK)
    default = rig.run()

    assert (pre.run_record.config.check, default.run_record.config.check) == (CHECK, None)


def test_a_card_run_records_its_task_edits():
    rig = a_rig()

    pre = rig.run(task_edits=EDITS)
    default = rig.run()

    assert (pre.run_record.config.task_edits, default.run_record.config.task_edits) == (EDITS, None)
    assert "task_edits" not in default.run_record.model_dump(mode="json")["config"]


def test_a_card_run_records_a_plain_dict_of_a_read_only_mapping():
    pre = a_rig().run(task_edits=MappingProxyType(EDITS))

    edits = pre.run_record.config.task_edits
    assert (type(edits), edits) == (dict, EDITS)


@pytest.mark.parametrize("arrange, card_id, message, shown", [
    pytest.param(lambda rig: None, a_plan_id(99), f"no card, issue, or document with id {a_plan_id(99)}", ["show"],
                 id="an unknown card"),
    pytest.param(forget_the_parent, SUBTASK, f"no card, issue, or document with id {STORY}", ["show", "show"],
                 id="a parent the board does not know"),
    pytest.param(lambda rig: setattr(rig.board, "down", True), SUBTASK, "the board is down", [],
                 id="the board down"),
])
def test_a_board_refusal_leaves_nothing_behind(arrange, card_id, message, shown):
    rig = a_rig()
    arrange(rig)

    with pytest.raises(BoardError) as raised:
        rig.run(card_id)

    assert (raised.value.message, rig.behind(), rig.shown()) == (message, ([], [], 0), shown)


def test_a_relative_root_is_refused_before_the_board_is_asked():
    rig = a_rig()

    with pytest.raises(ValueError, match="needs an absolute root"):
        rig.run(root=Path("repo"))

    assert (rig.behind(), rig.shown()) == (([], [], 0), [])


def test_an_omitted_base_branch_is_master_on_the_record_the_subtask_and_the_preflight():
    rig = a_rig()

    pre = rig.service().preflight(SUBTASK, root=ROOT, branch_prefix=PREFIX)

    assert (pre.base_branch, pre.run_record.base_branch, pre.subtask.base_branch) == ("master", "master", "master")


@pytest.mark.parametrize("arrange, title", [
    pytest.param(lambda rig: STORY, "Story 1", id="a story with a subtask"),
    pytest.param(a_story_with_no_subtask, "Story 2", id="a story with no subtask"),
    pytest.param(a_milestone_with_an_empty_parent, "Story 1", id="a story whose milestone's parent id is empty"),
])
def test_a_story_is_refused_before_a_third_card_or_the_clock_is_read(arrange, title):
    rig = a_rig()
    card_id = arrange(rig)

    with pytest.raises(CardShapeError) as raised:
        rig.run(card_id)

    assert (str(raised.value), rig.behind(), rig.shown()) == (
        story_refusal(card_id, title), ([], [], 0), ["show", "show"],
    )


@pytest.mark.parametrize("arrange, title, parent_id, parent_title", [
    pytest.param(a_card_below, "Deep card", SUBTASK, "Story 1 subtask 1", id="a card one level below a subtask"),
    pytest.param(a_card_two_below, "Deeper card", DEEP, "Deep card",
                 id="a card two levels below a subtask names its own parent"),
])
def test_a_card_below_a_subtask_is_refused_leaving_nothing_written(arrange, title, parent_id, parent_title):
    rig = a_rig()
    card_id = arrange(rig)

    with pytest.raises(CardShapeError) as raised:
        rig.run(card_id)

    assert (str(raised.value), rig.behind(), rig.shown()) == (
        below_refusal(card_id, title, parent_id, parent_title), ([], [], 0), ["show", "show", "show"],
    )


def test_a_parents_parent_the_board_does_not_show_is_a_board_error():
    rig = a_rig()
    forget_the_milestone(rig)

    with pytest.raises(BoardError) as raised:
        rig.run()

    assert (raised.value.message, rig.behind(), rig.shown()) == (
        f"no card, issue, or document with id {MILESTONE}", ([], [], 0), ["show", "show", "show"],
    )


@pytest.mark.parametrize("arrange", [
    pytest.param(lambda rig: STORY, id="a story"),
    pytest.param(a_card_below, id="a card below a subtask"),
])
def test_a_misplaced_card_is_refused_before_a_claim_is_asked(arrange):
    rig = a_rig()
    card_id = arrange(rig)
    rig.records.claims = (a_holder(f"card:{card_id}"),)

    with pytest.raises(CardShapeError):
        rig.run(card_id)

    assert rig.behind() == ([], [], 0)


def test_a_closed_story_is_refused_as_closed_before_its_shape_is_judged():
    rig = a_rig()
    rig.board.board.cards[STORY].status = "merged"

    with pytest.raises(ClosedCardError) as raised:
        rig.run(STORY)

    assert (str(raised.value), rig.behind(), rig.shown()) == (
        f"card {STORY} is merged, so `run --card` does not run it; set its status to todo to run it again",
        ([], [], 0), ["show"],
    )


def test_a_subtask_runs_whatever_status_its_story_and_milestone_show():
    rig = a_rig()
    rig.board.board.cards[STORY].status = "merged"
    rig.board.board.cards[MILESTONE].status = "archived"

    pre = rig.run()

    assert (pre.card.id, pre.parent.id, rig.shown()) == (SUBTASK, STORY, ["show", "show", "show"])


def test_a_card_whose_title_gives_no_slug_runs_on_its_short_id_branch():
    rig = a_rig()
    bare = rig.board.board.add_card("!!!", parent_id=STORY, card_id=a_plan_id(13))

    pre = rig.run(bare)

    assert (pre.branch, pre.worktree, pre.subtask.branch) == (
        f"{PREFIX}/task-0000000d", ROOT / ".claude" / "worktrees" / PREFIX / "task-0000000d", f"{PREFIX}/task-0000000d",
    )


def test_a_card_whose_branch_does_not_fit_the_base_is_refused_before_the_clock_is_read():
    rig = a_rig()
    branch = branch_of(rig.board.board, SUBTASK)
    ref, base = f"refs/heads/{branch}", f"{PREFIX}/task-b"
    unmerged = ("for-each-ref", "--format=%(refname)", "--merged", ref, "--no-merged", base, "refs/heads/")
    rig.branches = CardBranchService(FakeWorkflowSteps(
        {unmerged: "", ("merge-base", "--is-ancestor", base, ref): None},
        refs={ref: True, base: True, f"origin/{base}": False},
    ))

    with pytest.raises(CardBranchError) as raised:
        rig.run(base_branch=base)

    assert (str(raised.value), rig.behind()) == (
        lacks_base(branch, base, worktree_for(ROOT, branch)), ([], [], 0),
    )

@pytest.mark.parametrize("status", ["merged", "canceled", "archived", "Merged"])
def test_a_card_a_person_has_closed_is_refused_before_its_parent_or_the_clock_is_read(status):
    rig = a_rig()
    rig.board.board.cards[SUBTASK].status = status

    with pytest.raises(ClosedCardError) as raised:
        rig.run()

    assert (str(raised.value), rig.behind(), rig.shown()) == (
        f"card {SUBTASK} is {status}, so `run --card` does not run it; set its status to todo to run it again",
        ([], [], 0), ["show"],
    )


def test_a_done_card_can_be_run_again():
    rig = a_rig()
    rig.board.board.cards[SUBTASK].status = "done"

    assert rig.run().card.id == SUBTASK
